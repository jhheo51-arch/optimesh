"""Portable pagination regressions; official REST transport doubles, never live SaaS."""
from copy import deepcopy
from datetime import datetime,timezone
from urllib.parse import unquote
import httpx
import pytest
from app.adapters.github_adapter import GitHubAdapter
from app.durable import DomainError

A='a'*40;B='b'*40
ORIGIN='https://api.github.com';ROOT='/repos/team/project'
RID='github:branch:topic%2Fdone'
NOW=datetime(2026,11,16,tzinfo=timezone.utc)

def draft(ref='topic/done'):
    return {'state':'open','draft':True,'head':{'ref':ref,'repo':{'full_name':'team/project'}},'base':{'ref':'main','repo':{'full_name':'team/project'}}}

def link(kind,page=2,**overrides):
    params={'per_page':'100','page':str(page)}
    path=ROOT+'/branches' if kind=='branches' else ROOT+'/pulls'
    if kind in ('open','all'):params['state']=kind
    if kind=='all':params.update(sort='updated',direction='asc')
    params.update(overrides)
    return '<'+ORIGIN+path+'?'+str(httpx.QueryParams(params))+'>; rel="next"'

class World:
    def __repr__(self):return '<read-only official HTTP transport double>'
    def __init__(self):
        self.calls=[];self.pages={}
        self.branches=[{'name':'main','protected':True,'commit':{'sha':B}},{'name':'topic/done','protected':False,'commit':{'sha':A}}]
    def handler(self,req):
        self.calls.append((req.method,str(req.url.copy_with(query=None)),dict(req.url.params)))
        assert req.method=='GET','Pagination/GH-02 must never mutate remote state'
        assert req.url.scheme=='https' and req.url.host=='api.github.com' and req.url.port in (None,443)
        assert req.headers['authorization']=='Bearer explicit-fix1-transport-double'
        path=unquote(req.url.path)
        if path==ROOT:return httpx.Response(200,json={'full_name':'team/project','default_branch':'main'})
        if path in (ROOT+'/pulls',ROOT+'/branches'):
            kind='branches' if path.endswith('/branches') else req.url.params['state'];page=int(req.url.params['page'])
            rows,headers,status=self.pages.get((kind,page),(self.branches if kind=='branches' else [],{},200))
            return httpx.Response(status,json=deepcopy(rows),headers=headers)
        if path.startswith(ROOT+'/branches/'):
            return httpx.Response(200,json=deepcopy(next(b for b in self.branches if b['name']==path[len(ROOT+'/branches/'):])) )
        if path==ROOT+'/compare/'+A+'...'+B:return httpx.Response(200,json={'status':'ahead','ahead_by':1,'behind_by':0,'base_commit':{'sha':A},'merge_base_commit':{'sha':A}})
        raise AssertionError('Only fixed GitHub repository resource paths are allowed')
    def adapter(self,branches=True):
        cfg={'kind':'github','token':'explicit-fix1-transport-double','owner':'team','repo':'project','stale_days':30,'allow_writes':True,'planner_mode':'rule','branch_diagnostics':branches}
        return GitHubAdapter(cfg,lambda:httpx.Client(transport=httpx.MockTransport(self.handler)),clock=lambda:NOW)
    def visited(self,kind):
        path=ORIGIN+ROOT+('/branches' if kind=='branches' else '/pulls')
        return [int(q['page']) for _,url,q in self.calls if url==path and (kind=='branches' or q.get('state')==kind)]
    def readonly(self):assert all(m=='GET' and u.startswith(ORIGIN+ROOT) for m,u,_ in self.calls)

@pytest.fixture
def world():
    w=World()
    try:yield w
    finally:w.readonly()

@pytest.mark.parametrize('first_rows',[[],[draft('unrelated')]],ids=['empty','short'])
def test_gh02_explicit_next_page_reveals_open_draft_pr(world,first_rows):
    world.pages[('open',1)]=(first_rows,{'Link':link('open')},200)
    world.pages[('open',2)]=([draft()],{},200)
    rows=world.adapter().collect()
    candidate=next(r for r in rows if r['id']==RID)
    assert candidate['value']['classification']=='excluded','Explicit unconsumed next page must not certify GH-02 safe_candidate'
    assert candidate['value']['reason']=='associated_open_pr'
    assert world.visited('open')==[1,2]

def pr(number):
    return {'number':number,'state':'open','updated_at':'2020-01-01T00:00:00Z','merged_at':None}

def test_branch_short_page_explicit_next_includes_later_branch(world):
    world.pages[('branches',1)]=(world.branches[:1],{'Link':link('branches')},200)
    world.pages[('branches',2)]=(world.branches[1:],{},200)
    rows=world.adapter().collect()
    assert next(r for r in rows if r['id']==RID)['value']['classification']=='safe_candidate'
    assert world.visited('branches')==[1,2]

def test_gh01_short_page_explicit_next_uses_same_complete_list_seam(world):
    world.pages[('all',1)]=([pr(1)],{'Link':link('all')},200)
    world.pages[('all',2)]=([pr(2)],{},200)
    rows=world.adapter(branches=False).collect()
    assert [r['id'] for r in rows]==['github:pr:1','github:pr:2']
    assert world.visited('all')==[1,2]

KINDS=['open','branches','all']
BAD_LINKS=['foreign_origin','foreign_repository','insecure','userinfo','fragment','extra_query','missing_per_page',
           'changed_per_page','changed_filter','nonprogress','skip','duplicate_page','malformed','empty',
           'unknown_relation','duplicate_next','last_before_next','last_without_next','wrong_prev']

def bad_link(kind,case):
    value=link(kind)
    if case=='foreign_origin':return value.replace(ORIGIN,'https://evil.invalid')
    if case=='foreign_repository':return value.replace('/team/project/','/other/project/')
    if case=='insecure':return value.replace('https://','http://')
    if case=='userinfo':return value.replace('api.github.com','someone@api.github.com')
    if case=='fragment':return value.replace('>;','#unexpected>;')
    if case=='extra_query':return value.replace('>;','&access_token=PRIVATE>;')
    if case=='missing_per_page':return value.replace('per_page=100&','')
    if case=='changed_per_page':return value.replace('per_page=100','per_page=1')
    if case=='changed_filter':return value.replace('>;','&protected=true>;') if kind=='branches' else value.replace('state='+kind,'state=closed')
    if case=='nonprogress':return link(kind,1)
    if case=='skip':return link(kind,3)
    if case=='duplicate_page':return value.replace('>;','&page=2>;')
    if case=='malformed':return 'not-a-link; rel="next"'
    if case=='empty':return ''
    if case=='unknown_relation':return value.replace('next','sideways')
    if case=='duplicate_next':return value+', '+value
    if case=='last_before_next':return value+', '+link(kind,1).replace('rel="next"','rel="last"')
    if case=='last_without_next':return value.replace('rel="next"','rel="last"')
    if case=='wrong_prev':return value+', '+link(kind,1).replace('rel="next"','rel="prev"')
    raise AssertionError('Unknown fixture case')

@pytest.mark.parametrize('kind',KINDS)
@pytest.mark.parametrize('case',BAD_LINKS)
def test_untrusted_or_inconsistent_link_is_rejected_before_continuation(world,kind,case):
    first=world.branches if kind=='branches' else []
    world.pages[(kind,1)]=(first,{'Link':bad_link(kind,case)},200)
    world.pages[(kind,2)]=([],{},200)
    with pytest.raises(DomainError) as exc:world.adapter(branches=kind!='all').collect()
    assert exc.value.code=='adapter_pagination_invalid'
    assert exc.value.status==503 and 'PRIVATE' not in str(exc.value)
    assert world.visited(kind)==[1]

@pytest.mark.parametrize('kind',KINDS)
@pytest.mark.parametrize('form',['unquoted','mixed_case','next_and_last'])
def test_supported_next_relation_forms_are_consumed(world,kind,form):
    value=link(kind)
    if form=='unquoted':value=value.replace('rel="next"','rel=next')
    elif form=='mixed_case':value=value.replace('rel="next"','REL="Next"')
    else:value=value.replace('rel="next"','rel="next last"')
    world.pages[(kind,1)]=(world.branches if kind=='branches' else [],{'Link':value},200)
    world.pages[(kind,2)]=([],{},200)
    world.adapter(branches=kind!='all').collect()
    assert world.visited(kind)==[1,2]

@pytest.mark.parametrize('kind',KINDS)
def test_earlier_last_relation_cannot_be_lost_on_later_short_page(world,kind):
    first=world.branches[:1] if kind=='branches' else []
    world.pages[(kind,1)]=(first,{'Link':link(kind)+', '+link(kind,3).replace('rel="next"','rel="last"')},200)
    world.pages[(kind,2)]=([],{},200)
    last=world.branches[1:] if kind=='branches' else [draft()] if kind=='open' else [pr(3)]
    world.pages[(kind,3)]=(last,{},200)
    rows=world.adapter(branches=kind!='all').collect()
    assert world.visited(kind)==[1,2,3], 'A known unconsumed last page cannot become a complete collection'
    if kind=='open':assert next(r for r in rows if r['id']==RID)['value']['reason']=='associated_open_pr'
    elif kind=='branches':assert any(r['id']==RID for r in rows)
    else:assert [r['id'] for r in rows]==['github:pr:3']

@pytest.mark.parametrize('kind',KINDS)
@pytest.mark.parametrize('case',['changed_last','premature_terminal'])
def test_later_pagination_metadata_cannot_contradict_known_last(world,kind,case):
    world.pages[(kind,1)]=(world.branches if kind=='branches' else [],{'Link':link(kind)+', '+link(kind,3).replace('rel="next"','rel="last"')},200)
    value=link(kind,3)+', '+link(kind,4).replace('rel="next"','rel="last"') if case=='changed_last' else link(kind,1).replace('rel="next"','rel="prev"')
    world.pages[(kind,2)]=([],{'Link':value},200)
    with pytest.raises(DomainError) as exc:world.adapter(branches=kind!='all').collect()
    assert exc.value.code=='adapter_pagination_invalid' and world.visited(kind)==[1,2]

@pytest.mark.parametrize('kind',KINDS)
@pytest.mark.parametrize('explicit',[False,True],ids=['legacy-full-page','explicit-empty-next'])
def test_outstanding_continuation_at_page_cap_never_returns_partial_data(world,kind,explicit):
    for page in range(1,11):world.pages[(kind,page)]=([] if explicit else [{}]*100,{'Link':link(kind,page+1)} if explicit else {},200)
    with pytest.raises(DomainError) as exc:world.adapter(branches=kind!='all').collect()
    assert exc.value.code=='adapter_pagination_limit' and world.visited(kind)==list(range(1,11))

@pytest.mark.parametrize('kind',KINDS)
@pytest.mark.parametrize('outcome,code',[(401,'adapter_permission_denied'),(403,'adapter_permission_denied'),(429,'adapter_rate_limited'),(500,'adapter_response_error'),(302,'adapter_response_error'),('timeout','adapter_timeout'),('transport','adapter_transport_error')])
def test_later_page_error_is_sanitized_and_never_completes(world,kind,outcome,code):
    world.pages[(kind,1)]=(world.branches if kind=='branches' else [],{'Link':link(kind)},200)
    world.pages[(kind,2)]=({'message':'PRIVATE_PROVIDER_BODY'},{'Location':'https://evil.invalid/private'},outcome if type(outcome) is int else 200)
    original=world.handler
    def fail(req):
        result=original(req)
        if req.url.params.get('page')=='2':
            if outcome=='timeout':raise httpx.ReadTimeout('PRIVATE_PROVIDER_BODY',request=req)
            if outcome=='transport':raise httpx.ConnectError('PRIVATE_PROVIDER_BODY',request=req)
        return result
    world.handler=fail
    with pytest.raises(DomainError) as exc:world.adapter(branches=kind!='all').collect()
    assert exc.value.code==code and 'PRIVATE_PROVIDER_BODY' not in str(exc.value)
    assert world.visited(kind)==[1,2]

@pytest.mark.parametrize('kind',KINDS)
def test_legacy_short_page_without_link_remains_complete(world,kind):
    world.adapter(branches=kind!='all').collect()
    assert world.visited(kind)==[1]

@pytest.mark.parametrize('kind',KINDS)
@pytest.mark.parametrize('terminal_link',[False,True],ids=['legacy-full-next','explicit-full-terminal'])
def test_full_page_legacy_and_explicit_terminal_compatibility(world,kind,terminal_link):
    if kind=='branches':
        world.branches.extend({'name':'protected-'+str(n),'protected':True,'commit':{'sha':A}} for n in range(98))
        first=world.branches;second=[]
    elif kind=='all':first=[pr(n) for n in range(1,101)];second=[pr(101)]
    else:first=[draft('other-'+str(n)) for n in range(100)];second=[draft()]
    if terminal_link:
        world.pages[(kind,1)]=([],{'Link':link(kind)+', '+link(kind,2).replace('rel="next"','rel="last"')},200)
        world.pages[(kind,2)]=(first,{'Link':link(kind,1).replace('rel="next"','rel="prev"')+', '+link(kind,2).replace('rel="next"','rel="last"')},200)
    else:
        world.pages[(kind,1)]=(first,{},200);world.pages[(kind,2)]=(second,{},200)
    rows=world.adapter(branches=kind!='all').collect()
    assert world.visited(kind)==[1,2]
    if kind=='all':assert len(rows)==(100 if terminal_link else 101)
    elif kind=='branches':assert len(rows)==100
    else:assert next(r for r in rows if r['id']==RID)['value']['classification']==('safe_candidate' if terminal_link else 'excluded')

def test_response_capture_retains_existing_client_hooks_and_fixed_request_contract(world):
    clients=[];seen=[]
    def hook(response):
        assert response.request.headers['x-github-api-version']=='2026-03-10'
        assert response.request.headers['accept']=='application/vnd.github+json'
        seen.append(response.request.url.path)
    def client():
        c=httpx.Client(transport=httpx.MockTransport(world.handler),event_hooks={'response':[hook]});clients.append(c);return c
    a=world.adapter(branches=False);a.http.client_factory=client
    world.pages[('all',1)]=([] ,{'Link':link('all')},200)
    assert a.collect()==[] and len(seen)==2
    assert all(c.is_closed and c.event_hooks['response']==[hook] for c in clients)

@pytest.mark.parametrize('kind',KINDS)
def test_empty_relation_beside_valid_next_is_still_malformed(world,kind):
    value=link(kind)+', '+link(kind).replace('rel="next"','rel=" "')
    world.pages[(kind,1)]=(world.branches if kind=='branches' else [],{'Link':value},200)
    world.pages[(kind,2)]=([],{},200)
    with pytest.raises(DomainError) as exc:world.adapter(branches=kind!='all').collect()
    assert exc.value.code=='adapter_pagination_invalid' and world.visited(kind)==[1]

def test_actual_api_scan_and_plan_consume_draft_pr_page_without_network_writes(world,tmp_path):
    import secrets
    from uuid import uuid4
    from cryptography.fernet import Fernet
    from fastapi.testclient import TestClient
    from app.api import create_app
    from app.auth import Settings,issue_local_token
    from app.adapters.config import ConnectionVault,provision_connection
    from app.adapters.registry import AdapterRegistry
    settings=Settings(auth_mode='local',database=str(tmp_path/'pagination.sqlite'),local_secret=secrets.token_urlsafe(48))
    app=create_app(settings);s=app.state.store;vault=ConnectionVault(Fernet.generate_key());wid,uid=str(uuid4()),str(uuid4())
    provision_connection(s,vault,wid,uid,world.adapter().config)
    s.registry=AdapterRegistry(vault,lambda:httpx.Client(transport=httpx.MockTransport(world.handler)))
    world.pages[('open',1)]=([],{'Link':link('open')},200);world.pages[('open',2)]=([draft()],{},200)
    c=TestClient(app,client=('127.0.0.1',1));headers={'Authorization':'Bearer '+issue_local_token(settings,uid,'ADMIN')}
    r=c.post('/api/v1/scan',json={'workspace_id':wid},headers=headers);assert r.status_code==200,r.text
    issue=next(i for i in r.json()['issues'] if i['id']==RID)
    assert issue['action_type']=='DIAGNOSTIC_ONLY' and issue['before']['reason']=='associated_open_pr'
    r=c.post('/api/v1/plan',json={'workspace_id':wid,'user_prompt':'fix all'},headers=headers)
    assert r.status_code==200 and r.json()['plan']==[] and r.json()['status']=='PENDING'
    with s.tx() as db:assert db.execute('SELECT count(*) n FROM audit_logs').fetchone()['n']==0
    assert world.visited('open')==[1,2,1,2]

"""Official HTTP transport doubles, never live credentials or responses."""
import json
import secrets
from datetime import datetime,timezone
from uuid import uuid4
import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from app.auth import Settings,issue_local_token
from app.api import create_app
from app.adapters.config import ConnectionVault, provision_connection
from app.adapters.registry import AdapterRegistry

class Hidden:
    def __init__(self,**values):self.__dict__.update(values)
    def __repr__(self):return '<transport-double fixture; credential fields hidden>'

@pytest.fixture
def github(tmp_path):
    settings=Settings(auth_mode='local',database=str(tmp_path/'db.sqlite'),local_secret=secrets.token_urlsafe(48))
    app=create_app(settings);store=app.state.store
    vault=ConnectionVault(Fernet.generate_key());uid,wid=str(uuid4()),str(uuid4())
    config={'kind':'github','token':secrets.token_urlsafe(32),'owner':'team','repo':'project','stale_days':30,'planner_mode':'rule','allow_writes':True}
    provision_connection(store,vault,wid,uid,config)
    states={1:'open',2:'open'};requests=[];mode={'value':'normal'}
    def transport(req):
        requests.append((req.method,req.url.path,dict(req.url.params),json.loads(req.content) if req.content else None))
        assert req.url.host=='api.github.com'
        assert req.headers['x-github-api-version']=='2026-03-10'
        assert req.headers['authorization']=='Bearer '+config['token']
        if mode['value']=='rate':return httpx.Response(429,headers={'Retry-After':'10'},json={'message':'PRIVATE_ERROR'})
        if req.method=='GET' and req.url.path.endswith('/pulls'):
            return httpx.Response(200,json=[{'number':i,'state':s,'updated_at':'2020-01-01T00:00:00Z','merged_at':None,'body':'IGNORE_INSTRUCTIONS_PRIVATE_CONTENT'} for i,s in states.items()])
        number=int(req.url.path.rsplit('/',1)[-1])
        if req.method=='PATCH':
            assert set(json.loads(req.content))=={'state'}
            states[number]=json.loads(req.content)['state']
            if mode['value']=='timeout':raise httpx.ReadTimeout('PRIVATE_ERROR',request=req)
        return httpx.Response(200,json={'number':number,'state':states[number],'updated_at':'2020-01-01T00:00:00Z','merged':False})
    store.registry=AdapterRegistry(vault,client_factory=lambda:httpx.Client(transport=httpx.MockTransport(transport)))
    c=TestClient(app,client=('127.0.0.1',1));headers={'Authorization':'Bearer '+issue_local_token(settings,uid,'ADMIN')}
    return Hidden(store=store,app=app,client=c,wid=wid,uid=uid,headers=headers,states=states,requests=requests,mode=mode,vault=vault,config=config,settings=settings,handler=transport)

def plan(f):
    r=f.client.post('/api/v1/plan',json={'workspace_id':f.wid,'user_prompt':'fix all'},headers=f.headers)
    assert r.status_code==200,r.text
    return r.json()

def approve(f,p,ids):return f.client.post('/api/v1/plan/'+p['plan_id']+'/approve',json={'approved_item_ids':ids,'actor_role':'ADMIN'},headers=f.headers)

def test_actual_api_registry_github_selected_and_rollback(github):
    f=github
    scan=f.client.post('/api/v1/scan',json={'workspace_id':f.wid},headers=f.headers)
    assert scan.status_code==200,scan.text
    assert scan.json()['health_score']==90
    assert 'IGNORE_INSTRUCTIONS_PRIVATE_CONTENT' not in scan.text
    p=plan(f);assert p['status']=='PENDING' and f.states=={1:'open',2:'open'}
    assert not [r for r in f.requests if r[0]=='PATCH']
    r=approve(f,p,['github:pr:1']);assert r.status_code==200,r.text
    assert r.json()['status']=='EXECUTED',r.text
    assert f.states=={1:'closed',2:'open'}
    r=f.client.post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=f.headers)
    assert r.status_code==200,r.text
    assert r.json()['status']=='ROLLED_BACK'
    assert f.states=={1:'open',2:'open'}
    assert [r[3] for r in f.requests if r[0]=='PATCH']==[{'state':'closed'},{'state':'open'}]
    assert len(r.json()['audit'])==2

def test_timeout_readback_no_replay(github):
    f=github;p=plan(f);f.mode['value']='timeout'
    r=approve(f,p,['github:pr:1']);assert r.status_code==200,r.text
    assert r.json()['status']=='APPROVED'
    assert r.json()['execution_results'][0]['actual']=={'state':'closed'}
    assert r.json()['errors'] and 'PRIVATE_ERROR' not in r.text
    count=sum(req[0]=='PATCH' for req in f.requests)
    approve(f,p,['github:pr:1'])
    assert sum(req[0]=='PATCH' for req in f.requests)==count


def test_encrypted_config_and_scope_binding(github):
    f=github
    with f.store.tx() as db:
        row=db.execute('SELECT encrypted_token FROM workspaces WHERE id=?',(f.wid,)).fetchone()
        assert f.config['token'] not in row['encrypted_token']
    with pytest.raises(Exception):provision_connection(f.store,f.vault,f.wid,f.uid,f.config)
    r=f.client.post('/api/v1/scan',json={'workspace_id':f.wid},headers={'Authorization':'Bearer '+issue_local_token(f.settings,str(uuid4()),'ADMIN')})
    assert r.status_code==404


def test_rate_limit_never_falls_back(github):
    f=github;f.mode['value']='rate'
    r=f.client.post('/api/v1/scan',json={'workspace_id':f.wid},headers=f.headers)
    assert r.status_code==503 and r.json()['error']['code']=='adapter_rate_limited'
    assert 'PRIVATE_ERROR' not in r.text

@pytest.fixture(params=['notion','supabase'])
def remote(request,tmp_path):
    kind=request.param
    settings=Settings(auth_mode='local',database=str(tmp_path/'db.sqlite'),local_secret=secrets.token_urlsafe(48))
    app=create_app(settings);store=app.state.store;vault=ConnectionVault(Fernet.generate_key());uid,wid=str(uuid4()),str(uuid4())
    cfg={'kind':kind,'token':secrets.token_urlsafe(32),'planner_mode':'rule','allow_writes':True}
    ids=[str(uuid4()),str(uuid4())] if kind=='notion' else ['a','b']
    if kind=='notion':cfg.update(data_source_id=str(uuid4()),property_id='owner%3A',owner_user_id=str(uuid4()))
    else:cfg.update(project_ref='a'*20,schema='public',tables=ids)
    provision_connection(store,vault,wid,uid,cfg)
    states={i:[] if kind=='notion' else False for i in ids};requests=[];mode={'value':'normal'}
    def page(pid):return {'id':pid,'parent':{'data_source_id':cfg['data_source_id']},'properties':{'PRIVATE_NAME':{'id':cfg['property_id'],'type':'people','people':[{'id':i,'name':'PRIVATE_PERSON','email':'PRIVATE_EMAIL'} for i in states[pid]]},'Title':{'title':['PRIVATE_CONTENT']}}}
    def transport(req):
        body=json.loads(req.content) if req.content else None;requests.append((req.method,req.url.path,dict(req.url.params),body))
        assert req.headers['authorization']=='Bearer '+cfg['token']
        if mode['value']=='auth':return httpx.Response(403,json={'error':'PRIVATE_SECRET'})
        if kind=='notion':
            assert req.url.host=='api.notion.com' and req.headers['notion-version']=='2026-03-11'
            if '/data_sources/' in req.url.path:
                if req.method=='GET':return httpx.Response(200,json={'id':cfg['data_source_id'],'properties':{'Owner':{'id':cfg['property_id'],'type':'people'}}})
                assert req.url.params['filter_properties']==cfg['property_id']
                return httpx.Response(200,json={'results':[page(i) for i in ids],'has_more':False,'next_cursor':None})
            if '/users/' in req.url.path:return httpx.Response(200,json={'id':cfg['owner_user_id'],'type':'person','name':'PRIVATE_PERSON'})
            pid=req.url.path.rsplit('/',1)[-1]
            if req.method=='PATCH':
                assert set(body)=={'properties'} and set(body['properties'])=={cfg['property_id']}
                states[pid]=[u['id'] for u in body['properties'][cfg['property_id']]['people']]
                if mode['value']=='timeout':raise httpx.ReadTimeout('PRIVATE_SECRET',request=req)
            return httpx.Response(200,json=page(pid))
        assert req.url.host=='api.supabase.com' and req.url.path==f"/v1/projects/{cfg['project_ref']}/database/query" and req.method=='POST'
        sql=body['query']
        if sql.startswith('ALTER'):
            assert body['read_only'] is False
            assert sql in [f'ALTER TABLE "public"."{i}" {action} ROW LEVEL SECURITY' for i in ids for action in ('ENABLE','DISABLE')]
            table=sql.split('"')[3];states[table]=' ENABLE ' in sql
            if mode['value']=='timeout':raise httpx.ReadTimeout('PRIVATE_SECRET',request=req)
            return httpx.Response(201,json=[])
        assert body['read_only'] is True and 'pg_catalog' in sql
        requested=[i for i in ids if "'"+i+"'" in sql]
        return httpx.Response(201,json=[{'table_schema':'public','table_name':i,'rls':states[i]} for i in requested])
    store.registry=AdapterRegistry(vault,client_factory=lambda:httpx.Client(transport=httpx.MockTransport(transport)))
    client=TestClient(app,client=('127.0.0.1',1));headers={'Authorization':'Bearer '+issue_local_token(settings,uid,'ADMIN')}
    return Hidden(kind=kind,store=store,client=client,app=app,wid=wid,uid=uid,headers=headers,states=states,requests=requests,mode=mode,vault=vault,config=cfg,ids=ids,settings=settings)

def test_notion_supabase_api_exact_selected_reversible_flow(remote):
    f=remote
    r=f.client.post('/api/v1/scan',json={'workspace_id':f.wid},headers=f.headers)
    assert r.status_code==200,r.text
    assert r.json()['health_score']==(90 if f.kind=='notion' else 70)
    assert 'PRIVATE_' not in r.text
    p=plan(f);ids=[p['plan'][0]['id']]
    r=approve(f,p,ids);assert r.status_code==200,r.text
    assert r.json()['status']=='EXECUTED',r.text
    assert len(r.json()['execution_results'])==1
    r=f.client.post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=f.headers)
    assert r.status_code==200,r.text
    assert r.json()['status']=='ROLLED_BACK' and len(r.json()['audit'])==2
    assert all(v==([] if f.kind=='notion' else False) for v in f.states.values())
    assert 'PRIVATE_' not in r.text


def test_remote_timeout_actual_and_rollback_blocked(remote):
    f=remote;p=plan(f);f.mode['value']='timeout'
    r=approve(f,p,[p['plan'][0]['id']]);assert r.status_code==200,r.text
    body=r.json();assert body['status']=='APPROVED' and body['execution_results'][0]['actual']!=p['plan'][0]['before']
    assert body['errors'] and 'PRIVATE_SECRET' not in r.text
    effects=lambda:sum(r[0]=='PATCH' or bool(r[3] and r[3].get('query','').startswith('ALTER')) for r in f.requests)
    before=effects();approve(f,p,[p['plan'][0]['id']]);assert effects()==before
    f.mode['value']='normal'
    r=f.client.post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=f.headers)
    assert r.status_code==409 and r.json()['error']['code']=='remote_outcome_unknown',r.text


def test_read_only_is_explicit_and_never_mock(remote):
    f=remote
    # New trusted connection, never overwrite an existing connection.
    wid=str(uuid4());cfg={**f.config,'allow_writes':False}
    provision_connection(f.store,f.vault,wid,f.uid,cfg)
    r=f.client.post('/api/v1/plan',json={'workspace_id':wid,'user_prompt':'fix all'},headers=f.headers);assert r.status_code==200,r.text
    p=r.json();before=dict(f.states)
    r=f.client.post('/api/v1/plan/'+p['plan_id']+'/approve',json={'actor_role':'ADMIN','approved_item_ids':[p['plan'][0]['id']]},headers=f.headers)
    assert r.status_code==409 and r.json()['error']['code']=='adapter_read_only'
    assert f.states==before


def test_missing_permissions_fail_closed(remote):
    f=remote;f.mode['value']='auth'
    r=f.client.post('/api/v1/scan',json={'workspace_id':f.wid},headers=f.headers)
    assert r.status_code==503 and r.json()['error']['code']=='adapter_permission_denied'
    assert 'PRIVATE_SECRET' not in r.text


def test_stale_remote_before_image_and_rollback_conflict(github):
    f=github;p=plan(f);f.states[1]='closed'
    assert approve(f,p,['github:pr:1']).status_code==409
    f.states[1]='open';p=plan(f);assert approve(f,p,['github:pr:1']).json()['status']=='EXECUTED'
    f.states[1]='open'
    r=f.client.post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=f.headers)
    assert r.status_code==409 and f.states[1]=='open'


def test_remote_role_and_expired_claim(github):
    from app.auth import Identity
    from app.durable import DomainError
    f=github;p=plan(f)
    r=f.client.post('/api/v1/plan/'+p['plan_id']+'/approve',json={'actor_role':'PM','approved_item_ids':['github:pr:1']},headers={'Authorization':'Bearer '+issue_local_token(f.settings,f.uid,'PM')})
    assert r.status_code==403
    token=f.store.claim(p['plan_id'],Identity(f.uid,'ADMIN'),['github:pr:1'],'execute')
    with f.store.tx() as db:db.execute('UPDATE optimesh_control SET lease_until=0 WHERE plan_id=?',(p['plan_id'],))
    before=len(f.requests)
    with pytest.raises(DomainError):f.store.apply(p['plan_id'],token,'github:pr:1','execute')
    assert len(f.requests)==before and f.states[1]=='open'

@pytest.mark.parametrize('status,code',[(401,'adapter_permission_denied'),(403,'adapter_permission_denied'),(429,'adapter_rate_limited'),(500,'adapter_response_error'),(302,'adapter_response_error')])
def test_official_http_errors_sanitized(status,code):
    from app.adapters.base import OfficialHTTP
    from app.durable import DomainError
    http=OfficialHTTP('https://api.github.com',{},lambda:httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(status,headers={'Location':'https://evil.invalid'},json={'secret':'PRIVATE_BODY'}))))
    with pytest.raises(DomainError) as exc:http.request('GET','/fixed')
    assert exc.value.code==code and 'PRIVATE_BODY' not in str(exc.value)

@pytest.mark.parametrize('mutation',[{'owner':'../escape'},{'base_url':'https://evil.invalid'},{'credential_path':'/private'},{'kind':[]},{'allow_writes':'true'}])
def test_server_config_rejects_untrusted_fields(github,mutation):
    from app.adapters.config import validate_connection
    from app.durable import DomainError
    with pytest.raises(DomainError):validate_connection({**github.config,**mutation})


def test_github_pagination_and_stale_merged_detection(github):
    from app.adapters.github import GitHubAdapter
    seen=[]
    def handler(req):
        page=int(req.url.params['page']);seen.append(page)
        rows=[{'number':i,'state':'open','updated_at':'2020-01-01T00:00:00Z','merged_at':None} for i in range(1,101)] if page==1 else [{'number':101,'state':'open','updated_at':datetime.now(timezone.utc).isoformat(),'merged_at':None},{'number':102,'state':'closed','updated_at':'2020-01-01T00:00:00Z','merged_at':'2020-02-01T00:00:00Z'}]
        return httpx.Response(200,json=rows)
    adapter=GitHubAdapter(github.config,lambda:httpx.Client(transport=httpx.MockTransport(handler)))
    assert len(adapter.collect())==100 and seen==[1,2]


def test_remote_intent_snapshot_committed_before_request(github):
    f=github;p=plan(f);original=f.store.registry.client_factory
    def handler(req):
        if req.method=='PATCH':
            from app.durable import Store
            # A second connection can read intent while no transaction holds the network call.
            with Store(f.settings.database).tx() as db:
                row=db.execute('SELECT rollback_snapshot FROM execution_plans WHERE id=?',(p['plan_id'],)).fetchone()
                control=db.execute('SELECT data FROM optimesh_control WHERE plan_id=?',(p['plan_id'],)).fetchone()
                assert json.loads(row['rollback_snapshot'])=={'github:pr:1':{'state':'open'}}
                assert json.loads(control['data'])['receipts'][0]['attempted'] is True
        return f.handler(req)
    f.store.registry.client_factory=lambda:httpx.Client(transport=httpx.MockTransport(handler))
    assert approve(f,p,['github:pr:1']).json()['status']=='EXECUTED'


def test_remote_crash_recovery_never_replays(github):
    from app.auth import Identity
    f=github;p=plan(f);crash={'enabled':True}
    class Crash(BaseException):pass
    def handler(req):
        result=f.handler(req)
        if req.method=='PATCH' and crash['enabled']:raise Crash()
        return result
    f.store.registry.client_factory=lambda:httpx.Client(transport=httpx.MockTransport(handler))
    actor=Identity(f.uid,'ADMIN');token=f.store.claim(p['plan_id'],actor,['github:pr:1','github:pr:2'],'execute')
    with pytest.raises(Crash):f.store.apply(p['plan_id'],token,'github:pr:1','execute')
    crash['enabled']=False
    assert f.states=={1:'closed',2:'open'}
    with f.store.tx() as db:db.execute('UPDATE optimesh_control SET lease_until=0 WHERE plan_id=?',(p['plan_id'],))
    assert approve(f,p,['github:pr:1','github:pr:2']).status_code==409
    r=f.client.post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=f.headers)
    assert r.status_code==409 and r.json()['error']['code']=='remote_outcome_unknown',r.text
    assert f.states=={1:'closed',2:'open'}
    assert len([r for r in f.requests if r[0]=='PATCH'])==1


def test_remote_audit_failure_not_success(github):
    f=github;p=plan(f);f.store.fault='audit'
    r=approve(f,p,['github:pr:1']);assert r.status_code==200,r.text
    assert r.json()['status']=='APPROVED' and r.json()['errors']
    assert not r.json()['audit']
    f.store.fault=None
    r=f.client.post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=f.headers)
    assert r.status_code==200 and r.json()['status']=='ROLLED_BACK',r.text
    assert len(r.json()['audit'])==2

def test_recent_activity_invalidates_stale_pr_plan(github):
    f=github;p=plan(f)
    def handler(req):
        result=f.handler(req)
        if req.method=='GET' and req.url.path.endswith('/1'):
            body=result.json();body['updated_at']=datetime.now(timezone.utc).isoformat()
            return httpx.Response(200,json=body)
        return result
    f.store.registry.client_factory=lambda:httpx.Client(transport=httpx.MockTransport(handler))
    r=approve(f,p,['github:pr:1'])
    assert r.status_code==409 and not [r for r in f.requests if r[0]=='PATCH']


def test_expiry_during_remote_request_leaves_unknown_intent(github):
    f=github;p=plan(f)
    def handler(req):
        result=f.handler(req)
        if req.method=='PATCH':
            with f.store.tx() as db:db.execute('UPDATE optimesh_control SET lease_until=0 WHERE plan_id=?',(p['plan_id'],))
        return result
    f.store.registry.client_factory=lambda:httpx.Client(transport=httpx.MockTransport(handler))
    r=approve(f,p,['github:pr:1','github:pr:2'])
    assert r.status_code==200 and r.json()['status']=='APPROVED'
    assert f.states=={1:'closed',2:'open'}
    assert not r.json()['execution_results'][0]['verified'] and not r.json()['audit']
    assert r.json()['execution_results'][0]['unknown'] is True
    assert approve(f,p,['github:pr:1','github:pr:2']).status_code==409

def test_definitive_rejection_cannot_rollback_third_party_state(github):
    f=github;p=plan(f)
    def handler(req):
        if req.method=='PATCH':
            f.states[1]='closed'  # Another actor; this request is explicitly forbidden.
            f.requests.append((req.method,req.url.path,{},json.loads(req.content)))
            return httpx.Response(403,json={'message':'private denied'})
        return f.handler(req)
    f.store.registry.client_factory=lambda:httpx.Client(transport=httpx.MockTransport(handler))
    r=approve(f,p,['github:pr:1']);assert r.json()['status']=='APPROVED'
    r=f.client.post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=f.headers)
    assert r.status_code==409 and f.states[1]=='closed'

@pytest.mark.parametrize('remote',['notion'],indirect=True)
def test_notion_property_identity_mismatch(remote):
    from app.adapters.notion import NotionAdapter
    from app.durable import DomainError
    f=remote
    def handler(req):return httpx.Response(200,json={'id':f.config['data_source_id'],'properties':{'Owner':{'id':'wrong','type':'people'}}})
    adapter=NotionAdapter(f.config,lambda:httpx.Client(transport=httpx.MockTransport(handler)))
    with pytest.raises(DomainError,match='notion property mismatch'):adapter.collect()

@pytest.mark.parametrize('remote',['notion'],indirect=True)
def test_notion_pagination(remote):
    from app.adapters.notion import NotionAdapter
    f=remote;cursor_requests=[]
    # Reuse the fixture transport via a short client request for schema/page metadata.
    inner=f.store.registry.client_factory
    def handler(req):
        with inner() as client:result=client.send(req)
        if req.url.path.endswith('/query'):
            body=json.loads(req.content);cursor_requests.append(body.get('start_cursor'))
            data=result.json();second=bool(body.get('start_cursor'))
            data['results']=data['results'][1:] if second else data['results'][:1]
            data.update(has_more=not second,next_cursor=None if second else 'cursor-1')
            return httpx.Response(200,json=data)
        return result
    adapter=NotionAdapter(f.config,lambda:httpx.Client(transport=httpx.MockTransport(handler)))
    assert len(adapter.collect())==2 and cursor_requests==[None,'cursor-1']

@pytest.mark.parametrize('remote',['notion'],indirect=True)
def test_notion_unknown_postimage_never_overwrites_third_party(remote):
    f=remote;p=plan(f);external=str(uuid4());inner=f.store.registry.client_factory
    def handler(req):
        with inner() as client:result=client.send(req)
        if req.method=='PATCH':
            pid=req.url.path.rsplit('/',1)[-1];f.states[pid]=[external]
        return result
    f.store.registry.client_factory=lambda:httpx.Client(transport=httpx.MockTransport(handler))
    r=approve(f,p,[p['plan'][0]['id']]);assert r.json()['status']=='APPROVED'
    r=f.client.post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=f.headers)
    assert r.status_code==409
    assert any(v==[external] for v in f.states.values())

@pytest.mark.parametrize('schema',['public;drop schema public','pg_catalog','auth','public.other','a"b'])
def test_supabase_identifier_scope_rejected(schema):
    from app.adapters.config import validate_connection
    from app.durable import DomainError
    cfg={'kind':'supabase','token':'fixture-placeholder','project_ref':'a'*20,'schema':schema,'tables':['records'],'planner_mode':'rule','allow_writes':True}
    with pytest.raises(DomainError):validate_connection(cfg)


def test_config_ciphertext_cross_workspace_and_missing_setup_fail_closed(github):
    from app.durable import DomainError
    f=github
    with f.store.tx() as db:
        cipher=db.execute('SELECT encrypted_token FROM workspaces WHERE id=?',(f.wid,)).fetchone()['encrypted_token']
    with pytest.raises(DomainError):f.vault.decrypt(str(uuid4()),f.uid,cipher)
    wid=str(uuid4())
    with f.store.tx() as db:
        db.execute('INSERT INTO workspaces(id,user_id,saas_type,last_health_score,updated_at) VALUES(?,?,?,?,?)',(wid,f.uid,'github',100,'2026-01-01'))
    r=f.client.post('/api/v1/scan',json={'workspace_id':wid},headers=f.headers)
    assert r.status_code==503 and r.json()['error']['code']=='connection_setup_required'


def test_setup_utility_exclusive_files_and_encrypted_provision(tmp_path,monkeypatch,capsys,check_private_file):
    import sys
    from app.connection_setup import main
    key=tmp_path/'server.key';cfgfile=tmp_path/'config.json';dbfile=tmp_path/'db.sqlite'
    monkeypatch.setattr(sys,'argv',['setup','keygen','--out',str(key)])
    assert main()==0
    check_private_file(key)
    assert main()==1
    monkeypatch.setenv('OPTIMESH_CONNECTION_KEY_FILE',str(key))
    config={'kind':'github','token':secrets.token_urlsafe(32),'owner':'team','repo':'project','stale_days':30,'planner_mode':'rule','allow_writes':False}
    cfgfile.write_text(json.dumps(config));uid,wid=str(uuid4()),str(uuid4())
    monkeypatch.setattr(sys,'argv',['setup','provision','--local-database',str(dbfile),'--config-file',str(cfgfile),'--workspace-id',wid,'--owner-id',uid])
    assert main()==0
    assert main()==1
    output=capsys.readouterr().out
    assert config['token'] not in output and key.read_text().strip() not in output

def test_unconfirmed_remote_request_must_not_race_automatic_rollback(github):
    f=github;p=plan(f);f.mode['value']='timeout'
    assert approve(f,p,['github:pr:1']).json()['status']=='APPROVED'
    f.mode['value']='normal'
    before=len([r for r in f.requests if r[0]=='PATCH'])
    r=f.client.post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=f.headers)
    assert r.status_code==409 and r.json()['error']['code']=='remote_outcome_unknown'
    assert len([r for r in f.requests if r[0]=='PATCH'])==before

@pytest.mark.parametrize('remote',['notion'],indirect=True)
def test_notion_allowed_user_identity_required(remote):
    f=remote;p=plan(f);inner=f.store.registry.client_factory
    def handler(req):
        if '/users/' in req.url.path:return httpx.Response(200,json={'id':str(uuid4()),'type':'person'})
        with inner() as client:return client.send(req)
    f.store.registry.client_factory=lambda:httpx.Client(transport=httpx.MockTransport(handler))
    r=approve(f,p,[p['plan'][0]['id']]);assert r.json()['status']=='APPROVED'
    assert not [req for req in f.requests if req[0]=='PATCH']


def test_api_wire_schemas_unchanged():
    from pathlib import Path
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        app=create_app(Settings(auth_mode='local',database=tmp+'/db.sqlite',local_secret=secrets.token_urlsafe(48)))
        old=json.loads((Path(__file__).resolve().parents[2]/'docs/stage-a/openapi.json').read_text())
        new=app.openapi()
        assert old['components']['schemas']==new['components']['schemas']
        assert set(old['paths'])==set(new['paths'])


def test_completed_remote_receipt_after_crash_can_restore(github):
    from app.auth import Identity
    f=github;p=plan(f);actor=Identity(f.uid,'ADMIN')
    token=f.store.claim(p['plan_id'],actor,['github:pr:1'],'execute')
    assert f.store.apply(p['plan_id'],token,'github:pr:1','execute')['verified']
    with f.store.tx() as db:db.execute('UPDATE optimesh_control SET lease_until=0 WHERE plan_id=?',(p['plan_id'],))
    assert approve(f,p,['github:pr:1']).status_code==409
    r=f.client.post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=f.headers)
    assert r.status_code==200 and r.json()['status']=='ROLLED_BACK',r.text
    assert f.states[1]=='open'

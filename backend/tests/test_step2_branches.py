"""GH-02 diagnostic-only official REST double. Every branch test asserts zero writes."""
from copy import deepcopy
from datetime import datetime,timezone
from urllib.parse import unquote
import httpx
import pytest
from app.adapters.github_adapter import GitHubAdapter
from app.durable import DomainError

A='a'*40;B='b'*40;NOW=datetime(2026,11,16,tzinfo=timezone.utc)
class GitHubDouble:
    def __init__(self):
        self.calls=[]
        self.branches={'main':{'name':'main','protected':True,'commit':{'sha':B}},'feature/done':{'name':'feature/done','protected':False,'commit':{'sha':A}}}
        self.open_prs=[]
        self.comparison={'status':'ahead','ahead_by':2,'behind_by':0,'base_commit':{'sha':A},'merge_base_commit':{'sha':A}}
    def __call__(self,req):
        self.calls.append((req.method,req.url.path,dict(req.url.params)))
        assert req.method=='GET','GH-02 may never send an HTTP mutation'
        assert req.url.host=='api.github.com'
        root='/repos/team/project';path=unquote(req.url.path)
        if path==root:return httpx.Response(200,json={'full_name':'team/project','default_branch':'main'})
        if path==root+'/pulls':return httpx.Response(200,json=self.open_prs if req.url.params.get('state')=='open' else [])
        if path==root+'/branches':return httpx.Response(200,json=list(self.branches.values()))
        if path.startswith(root+'/branches/'):return httpx.Response(200,json=self.branches[path[len(root+'/branches/'):]])
        if path==root+'/compare/'+A+'...'+B:return httpx.Response(200,json=self.comparison)
        raise AssertionError('Unexpected fixed GitHub endpoint')
    def assert_read_only(self):assert all(method=='GET' for method,_,_ in self.calls)

def cfg(enabled=True):return {'kind':'github','token':'local-transport-double-only','owner':'team','repo':'project','stale_days':30,'planner_mode':'rule','allow_writes':True,'branch_diagnostics':enabled}
def adapter(double,enabled=True):return GitHubAdapter(cfg(enabled),lambda:httpx.Client(transport=httpx.MockTransport(double)),clock=lambda:NOW)

def test_gh02_confirms_safe_candidate_without_proposing_branch_mutation():
    d=GitHubDouble()
    try:
        rows=adapter(d).fetch_metadata()
        branch=next((r for r in rows if r['id']=='github:branch:feature%2Fdone'),None)
        assert branch is not None,'Enabled GH-02 must actually fetch branch metadata'
        assert branch['diagnostic_only'] is True and branch['value']['classification']=='safe_candidate'
        assert branch['value']==branch['desired'] and 'closed' not in branch['value']
        default=next(r for r in rows if r['id']=='github:branch:main')
        assert default['value']['reason']=='default_branch'
    finally:d.assert_read_only()

@pytest.mark.parametrize('change,classification,reason',[
    ('protected','excluded','protected_branch'),('unknown_protection','unconfirmed','protection_unknown'),
    ('open_pr','excluded','associated_open_pr'),('bad_pr','unconfirmed','pr_data_invalid'),
    ('unmerged','excluded','not_merged_into_default'),('bad_compare','unconfirmed','ancestry_invalid'),
    ('bad_tip','unconfirmed','tip_invalid'),('detail_protected','unconfirmed','branch_changed_or_unprotected_unconfirmed'),
    ('compare_denied','unconfirmed','adapter_permission_denied'),('compare_timeout','unconfirmed','adapter_timeout'),
    ('moving_tip','unconfirmed','metadata_changed')])
def test_gh02_excludes_or_records_uncertain_evidence(change,classification,reason):
    d=GitHubDouble();inner=d.__call__;detail_calls=[]
    if change=='protected':d.branches['feature/done']['protected']=True
    if change=='unknown_protection':d.branches['feature/done'].pop('protected')
    if change=='open_pr':d.open_prs=[{'state':'open','head':{'ref':'feature/done','repo':{'full_name':'team/project'}},'base':{'ref':'main','repo':{'full_name':'team/project'}}}]
    if change=='bad_pr':d.open_prs=[{'state':'open','head':None}]
    if change=='unmerged':d.comparison['status']='diverged'
    if change=='bad_compare':d.comparison.pop('merge_base_commit')
    if change=='bad_tip':d.branches['feature/done']['commit']['sha']='bad'
    def handler(req):
        response=inner(req)
        path=unquote(req.url.path)
        if path.endswith('/branches/feature/done'):
            detail_calls.append(1);row=response.json()
            if change=='detail_protected':row['protected']=True
            if change=='moving_tip' and len(detail_calls)==2:row['commit']['sha']='c'*40
            response=httpx.Response(200,json=row)
        if '/compare/' in path:
            if change=='compare_denied':return httpx.Response(403,json={'message':'PRIVATE'})
            if change=='compare_timeout':raise httpx.ReadTimeout('PRIVATE',request=req)
        return response
    try:
        rows=adapter(handler).collect()
        row=next(r for r in rows if r['id']=='github:branch:feature%2Fdone')
        assert (row['value']['classification'],row['value']['reason'])==(classification,reason)
        assert row['desired']==row['value']
        assert 'PRIVATE' not in repr(rows)
    finally:d.assert_read_only()

@pytest.mark.parametrize('part',['repo','default_detail','candidate_detail','candidate_reread','default_reread'])
def test_gh02_malformed_objects_fail_closed_sanitized(part):
    d=GitHubDouble();counts={}
    def handler(req):
        response=d(req);path=unquote(req.url.path);counts[path]=counts.get(path,0)+1
        if (part=='repo' and path=='/repos/team/project'):return httpx.Response(200,json={'full_name':42,'default_branch':'main'})
        if part=='default_detail' and path.endswith('/branches/main'):return httpx.Response(200,json=[])
        if part=='candidate_detail' and path.endswith('/branches/feature/done'):return httpx.Response(200,json=[])
        if part=='candidate_reread' and path.endswith('/branches/feature/done') and counts[path]==2:return httpx.Response(200,json=[])
        if part=='default_reread' and path.endswith('/branches/main') and counts[path]==2:return httpx.Response(200,json=[])
        return response
    try:
        try:rows=adapter(handler).collect()
        except DomainError as exc:assert exc.code=='adapter_response_invalid'
        else:assert not any(r.get('diagnostic_only') and r['value']['classification']=='safe_candidate' for r in rows)
    finally:d.assert_read_only()

@pytest.mark.parametrize('operation',['write','restore'])
def test_gh02_forged_branch_effect_and_restore_blocked_before_http(operation):
    d=GitHubDouble()
    try:
        with pytest.raises(DomainError,match='adapter target invalid'):getattr(adapter(d),operation)('github:branch:feature%2Fdone',{'state':'closed'})
        assert d.calls==[]
    finally:d.assert_read_only()

def test_gh02_legacy_opt_out_makes_only_pr_collection_request():
    d=GitHubDouble()
    try:
        assert adapter(d,enabled=False).collect()==[]
        assert len(d.calls)==1 and d.calls[0][1].endswith('/pulls')
    finally:d.assert_read_only()

@pytest.mark.parametrize('part',['branches','open_prs'])
def test_gh02_partial_pagination_is_not_reported_complete(part):
    d=GitHubDouble()
    def handler(req):
        response=d(req);path=unquote(req.url.path)
        applies=(part=='branches' and path.endswith('/branches')) or (part=='open_prs' and path.endswith('/pulls') and req.url.params['state']=='open')
        if applies:
            if req.url.params['page']=='2':return httpx.Response(429,json={'message':'PRIVATE'})
            row=d.branches['feature/done'] if part=='branches' else {'state':'open'}
            return httpx.Response(200,json=[deepcopy(row) for _ in range(100)])
        return response
    try:
        with pytest.raises(DomainError) as exc:adapter(handler).collect()
        assert exc.value.code=='adapter_rate_limited'
        assert any(c[2].get('page')=='2' for c in d.calls)
    finally:d.assert_read_only()

@pytest.mark.parametrize('part',['branches','open_prs'])
def test_gh02_full_page_bound_is_explicit(part):
    d=GitHubDouble()
    def handler(req):
        response=d(req);path=unquote(req.url.path)
        if (part=='branches' and path.endswith('/branches')) or (part=='open_prs' and path.endswith('/pulls') and req.url.params['state']=='open'):
            return httpx.Response(200,json=[{}]*100)
        return response
    try:
        with pytest.raises(DomainError) as exc:adapter(handler).collect()
        assert exc.value.code=='adapter_pagination_limit'
        assert max(int(c[2].get('page',0)) for c in d.calls)==10
    finally:d.assert_read_only()

def test_diagnostic_only_is_never_a_rule_plan_even_if_desired_is_forged():
    from app.service import ReferencedPlanner
    d=GitHubDouble()
    try:
        rows=adapter(d).collect();rows[0]['desired']={'state':'deleted'}
        assert ReferencedPlanner('workspace').plan({'resources':rows},'diagnose')==[]
    finally:d.assert_read_only()

@pytest.mark.parametrize('enabled',[True,False,'true',1,None])
def test_branch_opt_in_is_typed_and_legacy_default_is_unchanged(enabled):
    from app.adapters.config import validate_connection
    legacy=cfg();legacy.pop('branch_diagnostics')
    assert validate_connection(legacy)==legacy
    if type(enabled) is bool:assert validate_connection(cfg(enabled))==cfg(enabled)
    else:
        with pytest.raises(DomainError):validate_connection(cfg(enabled))

def test_actual_registry_api_branch_diagnostics_never_enter_approval(tmp_path):
    import secrets
    from uuid import uuid4
    from cryptography.fernet import Fernet
    from fastapi.testclient import TestClient
    from app.api import create_app
    from app.auth import Settings,Identity,issue_local_token
    from app.adapters.config import ConnectionVault,provision_connection
    from app.adapters.registry import AdapterRegistry
    d=GitHubDouble()
    try:
        settings=Settings(auth_mode='local',database=str(tmp_path/'branches.sqlite'),local_secret=secrets.token_urlsafe(48))
        app=create_app(settings);s=app.state.store;wid,uid=str(uuid4()),str(uuid4());v=ConnectionVault(Fernet.generate_key())
        provision_connection(s,v,wid,uid,cfg())
        s.registry=AdapterRegistry(v,lambda:httpx.Client(transport=httpx.MockTransport(d)))
        c=TestClient(app,client=('127.0.0.1',1));h={'Authorization':'Bearer '+issue_local_token(settings,uid,'ADMIN')}
        scan=c.post('/api/v1/scan',json={'workspace_id':wid},headers=h)
        assert scan.status_code==200,scan.text
        issues=scan.json()['issues'];assert len(issues)==2 and scan.json()['health_score']==100
        assert all(i['action_type']=='DIAGNOSTIC_ONLY' and i['before']==i['after'] for i in issues)
        p=c.post('/api/v1/plan',json={'workspace_id':wid,'user_prompt':'fix all'},headers=h)
        assert p.status_code==200 and p.json()['plan']==[] and p.json()['status']=='PENDING',p.text
        pid=p.json()['plan_id'];rid='github:branch:feature%2Fdone'
        r=c.post('/api/v1/plan/'+pid+'/approve',json={'actor_role':'ADMIN','approved_item_ids':[rid]},headers=h)
        assert r.status_code==409
        with s.tx() as db:a=s.registry.resolve(s,db,wid)
        with pytest.raises(DomainError):a.create_snapshot([rid],Identity(uid,'ADMIN'))
        # Direct internal forged plan is rejected too, before persisting a plan/snapshot.
        with pytest.raises(DomainError):s.save_plan(wid,Identity(uid,'ADMIN'),'forged',[{'id':rid,'target_resource':rid,'action_type':'REMEDIATE','before':{},'after':{'state':'closed'}}],str(uuid4()))
        assert c.post('/api/v1/scan',json={'workspace_id':wid},headers=h).json()['health_score']==100
        with s.tx() as db:assert db.execute('SELECT count(*) n FROM audit_logs').fetchone()['n']==0
    finally:d.assert_read_only()

@pytest.mark.parametrize('case',['foreign_pr_base','missing_default'])
def test_gh02_inconsistent_repository_evidence_never_confirms_candidate(case):
    d=GitHubDouble()
    if case=='foreign_pr_base':d.open_prs=[{'state':'open','head':{'ref':'feature/done','repo':{'full_name':'fork/project'}},'base':{'ref':'main','repo':{'full_name':'other/project'}}}]
    def handler(req):
        result=d(req)
        if case=='missing_default' and req.url.path.endswith('/branches'):return httpx.Response(200,json=[d.branches['feature/done']])
        return result
    try:
        try:rows=adapter(handler).collect()
        except DomainError as exc:assert exc.code=='adapter_response_invalid'
        else:assert not any(r.get('diagnostic_only') and r['value']['classification']=='safe_candidate' for r in rows)
    finally:d.assert_read_only()

@pytest.mark.parametrize('case',['identical','inconsistent_identical','inconsistent_ahead'])
def test_gh02_compare_identity_must_match_immutable_tips(case):
    d=GitHubDouble()
    if case in ('identical','inconsistent_ahead'):d.branches['main']['commit']['sha']=A
    if case in ('identical','inconsistent_identical'):d.comparison.update(status='identical',ahead_by=0)
    def handler(req):
        if '/compare/' in req.url.path and req.url.path.endswith(A+'...'+A):
            d.calls.append((req.method,req.url.path,dict(req.url.params)))
            assert req.method=='GET'
            return httpx.Response(200,json=d.comparison)
        return d(req)
    try:
        row=next(r for r in adapter(handler).collect() if r['id']=='github:branch:feature%2Fdone')
        assert (row['value']['classification']=='safe_candidate')==(case=='identical')
    finally:d.assert_read_only()

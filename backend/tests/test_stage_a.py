from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import secrets
import time
from uuid import uuid4
import jwt
import pytest
from fastapi.testclient import TestClient
from app.api import create_app
from app.auth import Settings, Identity, issue_local_token
from app.durable import Store, DomainError

@pytest.fixture
def env(tmp_path):
    settings = Settings(auth_mode='local', database=str(tmp_path/'db.sqlite'), local_secret=secrets.token_urlsafe(48))
    app = create_app(settings)
    store = app.state.store
    uid, other, wid, wid2 = [str(uuid4()) for _ in range(4)]
    store.create_workspace(uid, wid)
    store.create_workspace(other, wid2)
    client = TestClient(app, client=('127.0.0.1',1234))
    def headers(role='ADMIN', user=uid, **kw):
        return {'Authorization':'Bearer '+issue_local_token(settings,user,role,**kw)}
    return settings,app,store,client,uid,other,wid,wid2,headers

def plan(env):
    *_,wid,wid2,h = env
    r=env[3].post('/api/v1/plan',json={'workspace_id':wid,'user_prompt':'fix all'},headers=h())
    assert r.status_code==200,r.text
    return r.json()

def approve(env,p,ids=None,role='ADMIN',headers=None):
    return env[3].post('/api/v1/plan/'+p['plan_id']+'/approve',json={'approved_item_ids':ids or [i['id'] for i in p['plan']], 'actor_role':role},headers=env[-1](role) if headers is None else headers)

def scan(env):
    r=env[3].post('/api/v1/scan',json={'workspace_id':env[6]},headers=env[-1]())
    assert r.status_code==200,r.text
    return r.json()

def test_http_full_and_partial_restart_rollback(env):
    assert scan(env)['health_score']==55
    p=plan(env)
    assert p['status']=='PENDING' and p['audit']==[]
    assert scan(env)['health_score']==55
    issue=scan(env)['issues'][0]
    assert issue['resource_ref']['workspace_id']==env[6]
    assert 'before' in issue and 'after' in issue
    assert approve(env,p,['pr-1']).json()['status']=='EXECUTED'
    assert scan(env)['health_score']==60
    # New application + MemorySaver; durable database is the source of truth.
    restarted=TestClient(create_app(env[0]),client=('127.0.0.1',1234))
    r=restarted.post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=env[-1]())
    assert r.status_code==200,r.text
    assert r.json()['status']=='ROLLED_BACK'
    assert scan(env)['health_score']==55
    assert len(r.json()['audit'])==2
    p=plan(env)
    assert approve(env,p).json()['status']=='EXECUTED'
    assert scan(env)['health_score']==100
    assert env[3].post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=env[-1]()).json()['status']=='ROLLED_BACK'
    assert scan(env)['health_score']==55

def test_pending_restart_exact_plan_no_replan(env):
    p=plan(env)
    new=create_app(env[0])
    r=TestClient(new,client=('127.0.0.1',1)).post('/api/v1/plan/'+p['plan_id']+'/approve',json={'approved_item_ids':['pr-1'],'actor_role':'ADMIN'},headers=env[-1]())
    assert r.status_code==200,r.text
    assert r.json()['plan']==p['plan']
    assert scan(env)['health_score']==60

@pytest.mark.parametrize('kind',['missing','tamper','expired','wrong_issuer','wrong_audience','no_role','body_role'])
def test_auth_denials(env,kind):
    p=plan(env); h=env[-1]()
    if kind=='missing': h={}
    if kind=='tamper': h={'Authorization':h['Authorization'][:-8]+'abcdefgh'}
    if kind=='expired': h=env[-1](expires_in=-10)
    if kind in ('wrong_issuer','wrong_audience'):
        h=env[-1](**({'issuer':'evil'} if kind=='wrong_issuer' else {'audience':'evil'}))
    if kind=='no_role': h=env[-1](role=None)
    if kind=='body_role': h=env[-1](role='PM')
    r=approve(env,p,['pr-1'],headers=h)
    assert r.status_code in (401,403),r.text
    assert scan(env)['health_score']==55

@pytest.mark.parametrize('endpoint',['scan','plan','approve','rollback'])
def test_two_user_cross_tenant(env,endpoint):
    p=plan(env); h=env[-1](user=env[5])
    paths={'scan':'/api/v1/scan','plan':'/api/v1/plan','approve':'/api/v1/plan/'+p['plan_id']+'/approve','rollback':'/api/v1/plan/'+p['plan_id']+'/rollback'}
    bodies={'scan':{'workspace_id':env[6]},'plan':{'workspace_id':env[6],'user_prompt':'x'},'approve':{'approved_item_ids':['pr-1'],'actor_role':'ADMIN'},'rollback':{'actor_role':'ADMIN'}}
    r=env[3].post(paths[endpoint],json=bodies[endpoint],headers=h)
    assert r.status_code==404,r.text
    assert scan(env)['health_score']==55

@pytest.mark.parametrize('role,ids,expected',[('PM',['page-1'],200),('PM',['pr-1'],403),('DEV',['table-1','pr-1'],200),('DEV',['page-1'],403),('ADMIN',['page-1','table-1'],200)])
def test_scope_policy(env,role,ids,expected):
    p=plan(env)
    assert approve(env,p,ids,role).status_code==expected

@pytest.mark.parametrize('ids',[[],['unknown'],['pr-1','pr-1'],[True]])
def test_bad_selected(env,ids):
    p=plan(env)
    r=env[3].post('/api/v1/plan/'+p['plan_id']+'/approve',json={'approved_item_ids':ids,'actor_role':'ADMIN'},headers=env[-1]())
    assert r.status_code in (409,422),r.text
    assert scan(env)['health_score']==55

def test_stale_diff_and_plan_integrity(env):
    p=plan(env)
    env[2].external_edit(env[6],'pr-1',{'closed':False,'other':1})
    assert approve(env,p,['pr-1']).status_code==409
    p=plan(env)
    with env[2].tx() as db:
        db.execute('UPDATE execution_plans SET plan_json=? WHERE id=?',(json.dumps([]),p['plan_id']))
    assert approve(env,p,['pr-1']).status_code==409

def test_duplicate_concurrent_approval_and_rollback(env):
    p=plan(env)
    # Independent Store/app instances share only the database.
    clients=[TestClient(create_app(env[0]),client=('127.0.0.1',1)) for _ in range(4)]
    body={'approved_item_ids':['pr-1'],'actor_role':'ADMIN'}
    path='/api/v1/plan/'+p['plan_id']
    with ThreadPoolExecutor(4) as pool:
        replies=list(pool.map(lambda c:c.post(path+'/approve',json=body,headers=env[-1]()),clients))
    assert all(r.status_code in (200,409) for r in replies)
    assert scan(env)['health_score']==60
    state=env[2].view(p['plan_id'])
    assert len(state['audit'])==1
    assert len(state['execution_results'])==1
    assert approve(env,p,['pr-2']).status_code==409
    with ThreadPoolExecutor(4) as pool:
        replies=list(pool.map(lambda c:c.post(path+'/rollback',json={'actor_role':'ADMIN'},headers=env[-1]()),clients))
    assert all(r.status_code in (200,409) for r in replies)
    assert scan(env)['health_score']==55
    assert len(env[2].view(p['plan_id'])['audit'])==2

@pytest.mark.parametrize('fault',['snapshot','write','timeout_after_write','verification','audit'])
def test_failure_paths(env,fault):
    p=plan(env); env[2].fault=fault
    r=approve(env,p,['pr-1'])
    assert r.status_code in (200,409,503),r.text
    state=env[2].view(p['plan_id'])
    assert state['status']!='EXECUTED'
    assert state['errors']
    if fault=='snapshot': assert scan(env)['health_score']==55
    if fault=='timeout_after_write':
        assert state['execution_results'][0]['actual']=={'closed':True}
    env[2].fault=None
    if fault!='snapshot':
        count=len(state['execution_results'])
        approve(env,p,['pr-1'])
        assert len(env[2].view(p['plan_id'])['execution_results'])==count

def test_rollback_refuses_subsequent_edits_and_corrupt_snapshot(env):
    p=plan(env); approve(env,p,['pr-1'])
    env[2].external_edit(env[6],'pr-1',{'closed':True,'later':True})
    path='/api/v1/plan/'+p['plan_id']+'/rollback'
    assert env[3].post(path,json={'actor_role':'ADMIN'},headers=env[-1]()).status_code==409
    env[2].external_edit(env[6],'pr-1',{'closed':True})
    with env[2].tx() as db:
        db.execute('UPDATE execution_plans SET rollback_snapshot=? WHERE id=?',('{}',p['plan_id']))
    assert env[3].post(path,json={'actor_role':'ADMIN'},headers=env[-1]()).status_code==409

def test_unknown_crash_reconcile_no_replay_partial_rollback(env):
    p=plan(env)
    actor=Identity(env[4],'ADMIN')
    token=env[2].claim(p['plan_id'],actor,['pr-1','pr-2'],'execute')
    env[2].apply(p['plan_id'],token,'pr-1','execute')
    # Simulate lost process after one committed item; expire lease explicitly.
    with env[2].tx() as db:
        db.execute('UPDATE optimesh_control SET lease_until=0 WHERE plan_id=?',(p['plan_id'],))
    restarted=TestClient(create_app(env[0]),client=('127.0.0.1',1))
    r=restarted.post('/api/v1/plan/'+p['plan_id']+'/approve',json={'approved_item_ids':['pr-1','pr-2'],'actor_role':'ADMIN'},headers=env[-1]())
    assert r.status_code==409
    assert scan(env)['health_score']==60
    r=restarted.post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=env[-1]())
    assert r.status_code==200,r.text
    assert r.json()['status']=='ROLLED_BACK'
    assert scan(env)['health_score']==55
    assert len(r.json()['execution_results'])==1

def test_openapi_and_local_loopback_only(env):
    spec=env[3].get('/openapi.json').json()
    assert len([p for p in spec['paths'] if p.startswith('/api/v1/')])==4
    assert spec['components']['securitySchemes']
    remote=TestClient(env[1],client=('192.0.2.10',1))
    assert remote.post('/api/v1/scan',json={'workspace_id':env[6]},headers=env[-1]()).status_code==403
    with pytest.raises(ValueError):
        create_app(Settings())

def test_failed_compare_cannot_rollback_another_plans_change(env):
    first=plan(env); second=plan(env)
    actor=Identity(env[4],'ADMIN')
    token=env[2].claim(second['plan_id'],actor,['pr-1'],'execute')
    assert approve(env,first,['pr-1']).status_code==200
    result=env[2].apply(second['plan_id'],token,'pr-1','execute')
    assert not result['verified']
    env[2].finish(second['plan_id'],token,'execute')
    r=env[3].post('/api/v1/plan/'+second['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=env[-1]())
    assert r.status_code==409
    assert scan(env)['health_score']==60

def test_real_audit_sql_failure_is_recorded_and_repaired_before_rollback(env):
    p=plan(env)
    with env[2].tx() as db:
        db.execute("CREATE TRIGGER fail_audit_insert BEFORE INSERT ON audit_logs BEGIN SELECT RAISE(ABORT,'unavailable'); END")
    r=approve(env,p,['pr-1'])
    state=env[2].view(p['plan_id'])
    assert state['status']=='APPROVED'
    assert any(e['code']=='audit_insert_failed' for e in state['errors'])
    with env[2].tx() as db: db.execute('DROP TRIGGER fail_audit_insert')
    r=env[3].post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=env[-1]())
    assert r.status_code==200,r.text
    assert len(r.json()['audit'])==2

def test_claim_cross_processes(env):
    import subprocess
    import sys
    p=plan(env)
    workers=[subprocess.Popen([sys.executable,'scripts/stage_a_claim_worker.py',env[0].database,p['plan_id'],env[4]],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env={**__import__('os').environ,'PYTHONPATH':'.'}) for _ in range(3)]
    outputs=[]
    for worker in workers:
        out,err=worker.communicate(timeout=20)
        assert worker.returncode==0,err
        outputs.append(out.strip())
    assert outputs.count('CLAIMED')==1,outputs
    assert outputs.count('execution_in_progress')==2,outputs
    assert scan(env)['health_score']==55

def test_partial_execution_rollback_preserves_nonmutated_and_nonselected(env,monkeypatch):
    p=plan(env); original=env[2].apply
    def partial(pid,token,item,operation):
        env[2].fault='write' if operation=='execute' and item=='pr-2' else None
        return original(pid,token,item,operation)
    monkeypatch.setattr(env[2],'apply',partial)
    r=approve(env,p,['pr-1','pr-2'])
    assert r.json()['status']=='APPROVED'
    assert scan(env)['health_score']==60
    r=env[3].post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=env[-1]())
    assert r.status_code==200,r.text
    assert r.json()['status']=='ROLLED_BACK'
    assert len(r.json()['rollback_results'])==1
    assert len(r.json()['audit'])==3
    assert scan(env)['health_score']==55

@pytest.mark.parametrize('endpoint',['scan','plan','approve','rollback'])
def test_anonymous_every_endpoint(env,endpoint):
    p=plan(env)
    path='/api/v1/'+endpoint if endpoint in ('scan','plan') else '/api/v1/plan/'+p['plan_id']+'/'+endpoint
    body={'workspace_id':env[6],'user_prompt':'x'} if endpoint=='plan' else {'workspace_id':env[6]} if endpoint=='scan' else {'actor_role':'ADMIN','approved_item_ids':['pr-1']} if endpoint=='approve' else {'actor_role':'ADMIN'}
    assert env[3].post(path,json=body).status_code==401

def test_rollback_roles_and_append_only_and_no_client_identity(env):
    p=plan(env);approve(env,p,['page-1'])
    r=env[3].post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'DEV'},headers=env[-1]('DEV'))
    assert r.status_code==403
    with pytest.raises(Exception):
        with env[2].tx() as db: db.execute('DELETE FROM audit_logs')
    with pytest.raises(Exception):
        with env[2].tx() as db: db.execute("UPDATE audit_logs SET result_status='forged'")
    q=plan(env)
    r=env[3].post('/api/v1/plan/'+q['plan_id']+'/approve',json={'actor_id':str(uuid4()),'actor_role':'ADMIN','approved_item_ids':['pr-1']},headers=env[-1]())
    assert r.status_code==422

def test_actual_process_crash_and_fenced_recovery(env):
    import subprocess
    import sys
    import os
    p=plan(env)
    child=subprocess.run([sys.executable,'scripts/stage_a_claim_worker.py',env[0].database,p['plan_id'],env[4],'--crash'],capture_output=True,text=True,env={**os.environ,'PYTHONPATH':'.'},timeout=20)
    assert child.returncode==17
    assert scan(env)['health_score']==60
    with env[2].tx() as db:
        token=db.execute('SELECT token FROM optimesh_control WHERE plan_id=?',(p['plan_id'],)).fetchone()['token']
        db.execute('UPDATE optimesh_control SET lease_until=0 WHERE plan_id=?',(p['plan_id'],))
    actor=Identity(env[4],'ADMIN')
    env[2].recover(p['plan_id'],actor)
    with pytest.raises(DomainError): env[2].apply(p['plan_id'],token,'pr-2','execute')
    r=env[3].post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=env[-1]())
    assert r.status_code==200,r.text
    assert scan(env)['health_score']==55
    print('EXPECTED_CRASH_WORKER_RC=17; expired claim fenced; second selected item not replayed; rollback55')

def test_recovery_fences_even_when_audit_storage_unavailable(env):
    p=plan(env);actor=Identity(env[4],'ADMIN')
    token=env[2].claim(p['plan_id'],actor,['pr-1','pr-2'],'execute')
    env[2].apply(p['plan_id'],token,'pr-1','execute')
    with env[2].tx() as db:
        db.execute('UPDATE optimesh_control SET lease_until=0 WHERE plan_id=?',(p['plan_id'],))
        db.execute("CREATE TRIGGER fail_recovery_audit BEFORE INSERT ON audit_logs BEGIN SELECT RAISE(ABORT,'unavailable'); END")
    env[2].recover(p['plan_id'],actor)
    with pytest.raises(DomainError): env[2].apply(p['plan_id'],token,'pr-2','execute')
    state=env[2].view(p['plan_id'])
    assert {'unknown_crash_outcome','audit_insert_failed'} <= {e['code'] for e in state['errors']}
    with env[2].tx() as db: db.execute('DROP TRIGGER fail_recovery_audit')
    assert approve(env,p,['pr-1','pr-2']).status_code==409
    r=env[3].post('/api/v1/plan/'+p['plan_id']+'/rollback',json={'actor_role':'ADMIN'},headers=env[-1]())
    assert r.status_code==200,r.text
    assert len(r.json()['audit'])==2
    assert scan(env)['health_score']==55

def test_durable_snapshot_visible_to_separate_connection_before_write(env,monkeypatch):
    p=plan(env);original=env[2].apply;seen=[]
    def inspect_snapshot(pid,token,item,operation):
        with Store(env[0].database).tx() as db:
            row=db.execute('SELECT rollback_snapshot,status FROM execution_plans WHERE id=?',(pid,)).fetchone()
            assert row['status']=='APPROVED'
            assert json.loads(row['rollback_snapshot'])=={'pr-1':{'closed':False},'pr-2':{'closed':False}}
        seen.append(item)
        return original(pid,token,item,operation)
    monkeypatch.setattr(env[2],'apply',inspect_snapshot)
    assert approve(env,p,['pr-1','pr-2']).json()['status']=='EXECUTED'
    assert seen==['pr-1','pr-2']

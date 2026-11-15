"""Focused parent policy clarification: business roles and strict authoritative expiry."""
from copy import deepcopy
import json
import secrets
import sqlite3
import time
from types import SimpleNamespace
from uuid import uuid4
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from app.api import create_app
from app.auth import Identity,Settings,Verifier,issue_local_token
from app.durable import DomainError,Store

TABLES=('workspaces','execution_plans','audit_logs','optimesh_control','optimesh_resources')
def snapshot(store):
    with store.tx() as db:
        return {table:[dict(r) for r in db.execute('SELECT * FROM '+table+' ORDER BY 1,2').fetchall()] for table in TABLES}

@pytest.fixture(scope='module')
def rsa_key(): return rsa.generate_private_key(public_exponent=65537,key_size=2048)

class PrivateFixture(tuple):
    def __repr__(self): return '<local fixture; credential fields omitted>'

@pytest.fixture
def local(tmp_path):
    s=Settings(auth_mode='local',database=str(tmp_path/'repair.sqlite'),local_secret=secrets.token_urlsafe(48))
    app=create_app(s);store=app.state.store;uid,wid=str(uuid4()),str(uuid4())
    store.create_workspace(uid,wid)
    c=TestClient(app,client=('127.0.0.1',123))
    h={'Authorization':'Bearer '+issue_local_token(s,uid,'ADMIN')}
    p=c.post('/api/v1/plan',json={'workspace_id':wid,'user_prompt':'fix'},headers=h).json()
    return PrivateFixture((s,store,uid,wid,c,h,p))

BAD_METADATA=[
    ('absent',None),('null',None),('string','UNTRUSTED_ROLE_MARKER'),('array',[]),('bool',True),
    ('missing_role',{}),('null_role',{'optimesh_role':None}),('unknown_role',{'optimesh_role':'OWNER'}),
    ('array_role',{'optimesh_role':['ADMIN']}),('dict_role',{'optimesh_role':{'role':'ADMIN'}}),
    ('bool_role',{'optimesh_role':True}),('number_role',{'optimesh_role':1}),
]
@pytest.mark.parametrize('mode',['local','asymmetric'])
@pytest.mark.parametrize('endpoint',['scan','plan','approve','rollback'])
@pytest.mark.parametrize('case,metadata',BAD_METADATA,ids=[x[0] for x in BAD_METADATA])
def test_all_business_endpoints_require_server_role(local,rsa_key,monkeypatch,mode,endpoint,case,metadata):
    settings,store,uid,wid,client,headers,p=local
    now=int(time.time())
    claims={'sub':uid,'iss':'optimesh-local','aud':'optimesh-local','iat':now,'nbf':now,'exp':now+300,
            'user_metadata':{'optimesh_role':'ADMIN'}}
    if case!='absent':claims['app_metadata']=metadata
    if mode=='asymmetric':
        import app.api as api
        production=Settings(database='postgresql://unconfigured.invalid/db',issuer='https://example.invalid/auth/v1',jwks_url='https://example.invalid/auth/v1/.well-known/jwks.json')
        original=Verifier.__init__
        def with_fixture_keys(self,s):
            original(self,s)
            self.jwks=SimpleNamespace(get_signing_key_from_jwt=lambda token:SimpleNamespace(key=rsa_key.public_key()))
        monkeypatch.setattr(Verifier,'__init__',with_fixture_keys)
        # Only repository transport is the existing local fixture; JWT branch is genuinely asymmetric.
        monkeypatch.setattr(api,'Store',lambda *args:store)
        client=TestClient(create_app(production),client=('127.0.0.1',123))
        claims.update(iss=production.issuer,aud=production.audience)
        token=jwt.encode(claims,rsa_key,algorithm='RS256')
    else:token=jwt.encode(claims,settings.local_secret,algorithm='HS256')
    headers={'Authorization':'Bearer '+token}
    if endpoint in ('scan','plan'):
        path='/api/v1/'+endpoint;body={'workspace_id':wid}
        if endpoint=='plan':body['user_prompt']='fix'
    else:
        path='/api/v1/plan/'+p['plan_id']+'/'+endpoint;body={'actor_role':'ADMIN'}
        if endpoint=='approve':body['approved_item_ids']=['pr-1']
    before=snapshot(store)
    r=client.post(path,json=body,headers=headers)
    assert r.status_code in (401,403),r.text
    assert set(r.json())=={'error'}
    assert 'UNTRUSTED_ROLE_MARKER' not in r.text and 'OWNER' not in r.text
    assert snapshot(store)==before


def prepare_claim(local,operation):
    settings,store,uid,wid,client,headers,p=local
    actor=Identity(uid,'ADMIN')
    if operation=='rollback':
        result=client.post('/api/v1/plan/'+p['plan_id']+'/approve',json={'actor_role':'ADMIN','approved_item_ids':['pr-1']},headers=headers)
        assert result.json()['status']=='EXECUTED'
    token=store.claim(p['plan_id'],actor,['pr-1'] if operation=='execute' else None,operation)
    return store,p['plan_id'],token

@pytest.mark.parametrize('operation',['execute','rollback'])
@pytest.mark.parametrize('offset',[-1,0])
@pytest.mark.parametrize('method',['apply','finish'])
def test_expired_claim_rejected_before_any_durable_change(local,monkeypatch,operation,offset,method):
    store,pid,token=prepare_claim(local,operation)
    import app.durable as durable
    monkeypatch.setattr(durable,'time',SimpleNamespace(time=lambda:1000.0))
    with store.tx() as db:db.execute('UPDATE optimesh_control SET lease_until=? WHERE plan_id=?',(1000.0+offset,pid))
    before=snapshot(store)
    with pytest.raises(DomainError,match='claim expired') as exc:
        if method=='apply':store.apply(pid,token,'pr-1',operation)
        else:store.finish(pid,token,operation)
    assert exc.value.code=='claim_expired'
    assert snapshot(store)==before

@pytest.mark.parametrize('operation',['execute','rollback'])
def test_valid_claim_may_renew(local,monkeypatch,operation):
    store,pid,token=prepare_claim(local,operation)
    import app.durable as durable
    monkeypatch.setattr(durable,'time',SimpleNamespace(time=lambda:1000.0))
    with store.tx() as db:db.execute('UPDATE optimesh_control SET lease_until=? WHERE plan_id=?',(1001.0,pid))
    assert store.apply(pid,token,'pr-1',operation)['verified']
    with store.tx() as db:
        assert db.execute('SELECT lease_until FROM optimesh_control WHERE plan_id=?',(pid,)).fetchone()['lease_until']==1060.0

@pytest.mark.parametrize('operation',['execute','rollback'])
def test_expiry_between_marker_and_resource_write_rechecked(local,monkeypatch,operation):
    store,pid,token=prepare_claim(local,operation)
    original=store._save;observed={}
    def expire_after_valid_marker(db,pid,data,**fields):
        original(db,pid,data,**fields)
        db.execute('UPDATE optimesh_control SET lease_until=0 WHERE plan_id=?',(pid,))
        observed.update({t:[dict(r) for r in db.execute('SELECT * FROM '+t+' ORDER BY 1,2').fetchall()] for t in TABLES})
    monkeypatch.setattr(store,'_save',expire_after_valid_marker)
    with pytest.raises(DomainError,match='claim expired'):
        store.apply(pid,token,'pr-1',operation)
    assert observed and snapshot(store)==observed

"""IntegratedStore/psycopg over isolated PostgreSQL WASM; SaaS HTTP is a double."""
import json
import os
from uuid import uuid4
import httpx
import psycopg
from psycopg.rows import dict_row
from cryptography.fernet import Fernet
from app.integration import IntegratedStore
from app.adapters.config import ConnectionVault,provision_connection
from app.adapters.registry import AdapterRegistry
from app.auth import Identity
from app.service import Service
class NoClose:
    def __init__(self,conn):self.conn=conn
    def __getattr__(self,name):return getattr(self.conn,name)
    def close(self):pass
class LocalWireStore(IntegratedStore):
    def connect(self):
        if not hasattr(self,'wire'):self.wire=NoClose(psycopg.connect(self.database,sslmode='disable',row_factory=dict_row,prepare_threshold=None))
        return self.wire
store=LocalWireStore(os.environ['PGLITE_TEST_DSN']);uid,wid=str(uuid4()),str(uuid4())
try:
    admin=store.connect();admin.execute('INSERT INTO auth.users(id) VALUES(%s)',(uid,));admin.commit()
    vault=ConnectionVault(Fernet.generate_key())
    provision_connection(store,vault,wid,uid,{'kind':'github','token':'explicit-local-transport-double','owner':'team','repo':'project','stale_days':30,'planner_mode':'rule','allow_writes':True})
    state={'state':'open'};effects=[]
    def handler(req):
        assert req.url.host=='api.github.com'
        if req.method=='PATCH':state.update(json.loads(req.content));effects.append(dict(state))
        row={'number':1,'state':state['state'],'updated_at':'2020-01-01T00:00:00Z','merged':False,'merged_at':None}
        return httpx.Response(200,json=[row] if req.url.path.endswith('/pulls') else row)
    store.registry=AdapterRegistry(vault,lambda:httpx.Client(transport=httpx.MockTransport(handler)))
    service=Service(store);actor=Identity(uid,'ADMIN')
    assert service.scan(wid,actor)['health_score']==95
    p=service.plan(wid,'fix all',actor);assert p['status']=='PENDING' and not effects
    r=service.execute(p['plan_id'],actor,['github:pr:1'],'ADMIN');assert r['status']=='EXECUTED',r
    r=service.rollback(p['plan_id'],actor,'ADMIN');assert r['status']=='ROLLED_BACK',r
    assert effects==[{'state':'closed'},{'state':'open'}] and len(r['audit'])==2
    print('PASS psycopg IntegratedStore + encrypted connection + real LangGraph + GitHub HTTP double write/read-back/rollback; 2 audits')
    print('LIMIT single reused non-TLS PGlite session; no live SaaS, TLS or PostgreSQL multi-session claim')
finally:
    if hasattr(store,'wire'):store.wire.conn.close()

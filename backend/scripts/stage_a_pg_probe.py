"""Actual psycopg repository over isolated PGlite wire protocol (TLS substituted only)."""
import os
import sys
from uuid import uuid4
import psycopg
from psycopg.rows import dict_row
from app.auth import Identity
from app.durable import Store
from app.service import Service

class KeepWireConnection:
    def __init__(self,conn): self.conn=conn
    def __getattr__(self,name): return getattr(self.conn,name)
    def close(self): pass

class IsolatedNoTLS(Store):
    def connect(self):
        # PGlite loopback transport has no TLS. Production Store requires TLS.
        if not hasattr(self,'wire'):
            self.wire=KeepWireConnection(psycopg.connect(self.database,sslmode='disable',row_factory=dict_row,connect_timeout=5,prepare_threshold=None))
        return self.wire

store=IsolatedNoTLS(os.environ['PGLITE_TEST_DSN'])
uid,wid=str(uuid4()),str(uuid4())
admin=store.connect()
admin.execute('INSERT INTO auth.users(id) VALUES(%s)',(uid,));admin.commit()
store.create_workspace(uid,wid)
service=Service(store);actor=Identity(uid,'ADMIN')
assert service.scan(wid,actor)['health_score']==55
p=service.plan(wid,'fix all',actor)
assert service.scan(wid,actor)['health_score']==55
r=service.execute(p['plan_id'],actor,[i['id'] for i in p['plan']],'ADMIN')
assert r['status']=='EXECUTED',r
assert len(r['audit'])==5
assert service.scan(wid,actor)['health_score']==100
# Recreate repository/service to prove authoritative PostgreSQL reads.
replacement=IsolatedNoTLS(os.environ['PGLITE_TEST_DSN']);replacement.wire=store.wire
service=Service(replacement)
r=service.rollback(p['plan_id'],actor,'ADMIN')
assert r['status']=='ROLLED_BACK' and len(r['audit'])==10,r
assert service.scan(wid,actor)['health_score']==55
print('PASS psycopg actual SQL repository + real LangGraph: 55 -> PENDING55 -> 100 -> reconstructed service -> rollback55; 10 audits')
print('LIMIT: PGlite transport uses one reused non-TLS loopback connection; not a live Supabase or full multi-backend PostgreSQL concurrency test')
store.wire.conn.close()

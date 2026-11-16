"""Real registry/API/DB mock lifecycle; local auth is explicit, no SaaS credential."""
from copy import deepcopy
from collections import Counter
import importlib
import secrets
from uuid import uuid4
from fastapi.testclient import TestClient
import pytest
from app.api import create_app
from app.auth import Settings,Identity,issue_local_token
from app.adapters.base import BaseSaaSAdapter

class Hidden(tuple):
    def __repr__(self):return '<local fixture; credentials omitted>'
@pytest.fixture
def local(tmp_path):
    settings=Settings(auth_mode='local',database=str(tmp_path/'mock.sqlite'),local_secret=secrets.token_urlsafe(48))
    app=create_app(settings);s=app.state.store;uid,wid=str(uuid4()),str(uuid4());s.create_workspace(uid,wid)
    with s.tx() as db:adapter=s.registry.resolve(s,db,wid)
    c=TestClient(app,client=('127.0.0.1',1));h={'Authorization':'Bearer '+issue_local_token(settings,uid,'ADMIN')}
    return Hidden((s,adapter,c,h,Identity(uid,'ADMIN'),wid))

def test_mock_requested_lifecycle_is_actual_registry_path(local):
    s,adapter,c,h,actor,wid=local
    assert isinstance(adapter,BaseSaaSAdapter), 'Registry must return the requested concrete ABC adapter'
    cls=importlib.import_module('app.adapters.mock_adapter').MockSandboxAdapter
    assert isinstance(adapter,cls)
    resources=adapter.fetch_metadata()
    assert len(resources)==5 and Counter(r['severity'] for r in resources)=={'Medium':3,'Critical':2}
    assert len(adapter.run_diagnostics())==5
    original=deepcopy(resources)
    p=c.post('/api/v1/plan',json={'workspace_id':wid,'user_prompt':'fix all'},headers=h).json()
    assert p['status']=='PENDING' and not p['audit']
    preview=adapter.create_snapshot([r['id'] for r in resources],actor)
    preview['pr-1']['closed']=True  # Caller preview must not become rollback authority.
    with s.tx() as db:
        assert db.execute('SELECT rollback_snapshot FROM execution_plans WHERE id=?',(p['plan_id'],)).fetchone()['rollback_snapshot'] is None
    assert adapter.fetch_metadata()==original
    r=adapter.execute_plan(p['plan_id'],actor,[i['id'] for i in p['plan']],'ADMIN')
    assert r['status']=='EXECUTED'
    assert c.post('/api/v1/scan',json={'workspace_id':wid},headers=h).json()['health_score']==100
    assert adapter.restore_snapshot(p['plan_id'],actor,'ADMIN')['status']=='ROLLED_BACK'
    assert c.post('/api/v1/scan',json={'workspace_id':wid},headers=h).json()['health_score']==55
    assert adapter.fetch_metadata()==original

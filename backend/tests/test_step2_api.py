import importlib
import json
from pathlib import Path
import secrets
from fastapi.testclient import TestClient
import app.api as api
from app.auth import Settings
from app.durable import Store

def test_routes_package_preserves_wire_and_store_injection(tmp_path,monkeypatch):
    assert hasattr(api,'__path__'), 'app.api must be a compatible package, not a shadowing api.py'
    routes=importlib.import_module('app.api.routes')
    assert api.create_app is routes.create_app
    settings=Settings(auth_mode='local',database=str(tmp_path/'api.sqlite'),local_secret=secrets.token_urlsafe(48))
    injected=Store(settings.database)
    monkeypatch.setattr(api,'Store',lambda *args:injected)
    app=api.create_app(settings)
    assert app.state.store is injected
    endpoints=[r for r in app.routes if getattr(r,'path','').startswith('/api/v1/')]
    assert len(endpoints)==4 and all(r.endpoint.__module__=='app.api.routes' for r in endpoints)
    old=json.loads((Path(__file__).resolve().parents[2]/'docs/stage-a/openapi.json').read_text())
    assert app.openapi()['components']['schemas']==old['components']['schemas']
    assert set(app.openapi()['paths'])==set(old['paths'])
    client=TestClient(app,client=('127.0.0.1',1))
    assert client.post('/api/v1/scan',json={'workspace_id':'00000000-0000-0000-0000-000000000001'}).status_code==401

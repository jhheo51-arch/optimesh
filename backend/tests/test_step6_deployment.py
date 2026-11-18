import json
from pathlib import Path
import secrets

from fastapi.testclient import TestClient
import pytest
import yaml

from app.api import create_app
from app.auth import Settings
from app.cors import frontend_origin
from app import production

ROOT = Path(__file__).resolve().parents[2]


def test_exact_cors_preflight_and_auth_remain_independent(tmp_path, monkeypatch):
    monkeypatch.setenv('FRONTEND_URL', 'https://console.example.test')
    settings = Settings(auth_mode='local', database=str(tmp_path/'test.sqlite'), local_secret=secrets.token_urlsafe(48))
    app = create_app(settings)
    client = TestClient(app, client=('127.0.0.1', 1))
    headers = {'Origin':'https://console.example.test', 'Access-Control-Request-Method':'POST',
               'Access-Control-Request-Headers':'authorization,content-type'}
    allowed = client.options('/api/v1/scan', headers=headers)
    assert allowed.status_code == 200
    assert allowed.headers['access-control-allow-origin'] == headers['Origin']
    assert 'access-control-allow-credentials' not in allowed.headers
    for origin in ('https://evil.example', 'https://console.example.test.evil.example', 'null'):
        denied = client.options('/api/v1/scan', headers={**headers,'Origin':origin})
        assert denied.status_code == 400 and 'access-control-allow-origin' not in denied.headers
    for patch in ({'Access-Control-Request-Method':'DELETE'}, {'Access-Control-Request-Headers':'x-admin-role'}):
        assert client.options('/api/v1/scan', headers={**headers,**patch}).status_code == 400
    # CORS is a browser response policy, never authentication or role authorization.
    response = client.post('/api/v1/scan', headers={'Origin':headers['Origin']}, json={'workspace_id':'11111111-1111-4111-8111-111111111111'})
    assert response.status_code == 401
    assert response.headers['access-control-allow-origin'] == headers['Origin']
    monkeypatch.delenv('FRONTEND_URL')
    disabled = TestClient(create_app(settings), client=('127.0.0.1', 1))
    assert 'access-control-allow-origin' not in disabled.options('/api/v1/scan', headers=headers).headers


def test_cors_rejects_ambiguous_and_unsafe_configuration(monkeypatch):
    for origin in ('*','https://*.vercel.app','http://console.example','https://console.example/path',
                   'https://user:password@console.example','https://console.example?q=1',
                   'https://console.example#fragment','https://one.example,https://two.example',
                   ' https://console.example','https://console.example:invalid',
                   'https://console.example?','https://console.example#','https://console.example\\path'):
        monkeypatch.setenv('FRONTEND_URL', origin)
        with pytest.raises(ValueError, match='one exact HTTPS origin'):
            frontend_origin()
    monkeypatch.setenv('FRONTEND_URL', 'https://console.example/')
    assert frontend_origin() == 'https://console.example'


def test_production_workers_and_shutdown_validate_before_listening(monkeypatch):
    import uvicorn
    monkeypatch.setenv('OPTIMESH_AUTH_MODE','supabase')
    monkeypatch.setenv('OPTIMESH_DATABASE_URL','postgresql://fixture.invalid/test')
    monkeypatch.setenv('OPTIMESH_JWT_ISSUER','https://project.supabase.co/auth/v1')
    monkeypatch.setenv('OPTIMESH_JWKS_URL','https://project.supabase.co/auth/v1/.well-known/jwks.json')
    monkeypatch.delenv('OPTIMESH_CONNECTION_KEY',raising=False)
    monkeypatch.setenv('WEB_CONCURRENCY','2')
    monkeypatch.setenv('OPTIMESH_GRACEFUL_TIMEOUT','45')
    seen=[]
    monkeypatch.setattr(uvicorn,'run',lambda app,**kwargs:seen.append(kwargs))
    production.main()
    assert seen[0]['workers']==2 and seen[0]['timeout_graceful_shutdown']==45
    assert seen[0]['server_header'] is False and seen[0]['proxy_headers'] is False
    for name in ('WEB_CONCURRENCY','OPTIMESH_GRACEFUL_TIMEOUT'):
        original = '2' if name=='WEB_CONCURRENCY' else '45'
        for value in ('0','-1','not-a-number'):
            monkeypatch.setenv(name,value)
            with pytest.raises(ValueError): production.main()
        monkeypatch.setenv(name,original)
    monkeypatch.setenv('FRONTEND_URL','*')
    with pytest.raises(ValueError,match='one exact HTTPS origin'): production.main()
    assert len(seen)==1


def test_hosting_configs_resolve_same_private_image_and_secret_inputs():
    service=yaml.safe_load((ROOT/'render.yaml').read_text())['services'][0]
    assert (ROOT/service['dockerfilePath']).is_file()
    assert (ROOT/service['dockerContext']/'requirements.lock').is_file()
    assert service['runtime']=='docker' and service['healthCheckPath']=='/openapi.json'
    variables={entry['key']:entry for entry in service['envVars']}
    for key in ('OPTIMESH_DATABASE_URL','OPTIMESH_CONNECTION_KEY','OPTIMESH_JWT_ISSUER','OPTIMESH_JWKS_URL','FRONTEND_URL'):
        assert variables[key]=={'key':key,'sync':False}
    railway=json.loads((ROOT/'backend/railway.json').read_text())
    assert (ROOT/'backend'/railway['build']['dockerfilePath']).is_file()
    assert railway['deploy']['startCommand']=='python -m app.production'
    assert railway['deploy']['healthcheckPath']==service['healthCheckPath']
    vercel=json.loads((ROOT/'frontend/vercel.json').read_text())
    assert vercel['framework']=='nextjs' and 'rewrites' not in vercel
    assert 'NEXT_PUBLIC_API_URL' not in (ROOT/'frontend/.env.example').read_text()

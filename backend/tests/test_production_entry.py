import os
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from app import production


def test_cloud_entry_rejects_local_auth_before_listening(monkeypatch):
    monkeypatch.setenv('OPTIMESH_AUTH_MODE', 'local')
    with pytest.raises(ValueError, match='production authentication'):
        production.main()


def test_cloud_entry_stages_private_stable_key_without_printing_or_migrating(monkeypatch, capsys, check_private_file):
    import uvicorn
    monkeypatch.setenv('OPTIMESH_AUTH_MODE', 'supabase')
    monkeypatch.setenv('OPTIMESH_DATABASE_URL', 'postgresql://fixture.invalid/test')
    monkeypatch.setenv('OPTIMESH_JWT_ISSUER', 'https://project.supabase.co/auth/v1')
    monkeypatch.setenv('OPTIMESH_JWKS_URL', 'https://project.supabase.co/auth/v1/.well-known/jwks.json')
    monkeypatch.setenv('OPTIMESH_CONNECTION_KEY', Fernet.generate_key().decode())
    monkeypatch.delenv('OPTIMESH_CONNECTION_KEY_FILE', raising=False)
    monkeypatch.setenv('PORT', '18080')
    paths=[]
    def run(app, **kwargs):
        assert app == 'app.api:create_app' and kwargs['factory'] is True
        assert kwargs['host'] == '0.0.0.0' and kwargs['port'] == 18080
        assert kwargs['proxy_headers'] is False and kwargs['access_log'] is False
        assert 'OPTIMESH_CONNECTION_KEY' not in os.environ
        path=Path(os.environ['OPTIMESH_CONNECTION_KEY_FILE']);check_private_file(path)
        Fernet(path.read_bytes());paths.append(path)
    monkeypatch.setattr(uvicorn, 'run', run)
    production.main()
    assert paths and not paths[0].exists()
    assert capsys.readouterr().out == ''
    monkeypatch.delenv('OPTIMESH_CONNECTION_KEY_FILE', raising=False)

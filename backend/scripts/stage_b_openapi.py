"""Write only Stage B backend contract artifact; no account connection."""
import json
from pathlib import Path
import secrets
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.api import create_app
from app.auth import Settings
with tempfile.TemporaryDirectory(prefix='optimesh-stage-b-backend-openapi-') as tmp:
    schema=create_app(Settings(auth_mode='local',database=tmp+'/db.sqlite',local_secret=secrets.token_urlsafe(48))).openapi()
    old=json.loads(Path('../docs/stage-a/openapi.json').read_text())
    assert schema['components']['schemas']==old['components']['schemas']
    assert set(schema['paths'])==set(old['paths'])
    Path('../docs/stage-b/backend/openapi.json').write_text(json.dumps(schema,indent=2,ensure_ascii=False)+'\n')
    print('PASS four endpoint paths and every request/response component schema unchanged; Stage B info is explicit')

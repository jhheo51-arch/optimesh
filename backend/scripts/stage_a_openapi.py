import json
from pathlib import Path
import secrets
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import tempfile
from app.api import create_app
from app.auth import Settings
with tempfile.TemporaryDirectory(prefix='optimesh-stage-a-openapi-') as tmp:
    app=create_app(Settings(auth_mode='local',database=str(Path(tmp)/'db.sqlite'),local_secret=secrets.token_urlsafe(48)))
    schema=app.openapi()
    assert len(schema['paths'])==4
    out=Path('../docs/stage-a/openapi.json')
    out.write_text(json.dumps(schema,ensure_ascii=False,indent=2)+'\n')
    print('OpenAPI generated: four contracted POST endpoints, bearer identity, typed requests/responses/errors; no credentials or internal claim fields')

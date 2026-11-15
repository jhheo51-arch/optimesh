"""Backend-component-only baseline checks; never hash the concurrent frontend/root state."""
import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
candidate=root/'docs/stage-a-qa/candidate-2.json'
old=json.loads(candidate.read_text())
allowed={'backend/app/api.py','backend/app/durable.py','backend/app/service.py','backend/pyproject.toml'}
unchanged=[];changed=[]
for e in old['files']:
    path=e['path']
    if not path.startswith('backend/'):continue
    actual=hashlib.sha256((root/path).read_bytes()).hexdigest()
    if actual!=e['sha256']:
        assert path in allowed,path
        changed.append(path)
    else:unchanged.append(path)
assert set(changed)==allowed,changed
for name in ('001_init_optimesh.sql','002_stage_a_durable_internals.sql'):
    path='supabase/migrations/'+name
    entry=next(e for e in old['files'] if e['path']==path)
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==entry['sha256'],path
incomplete=root/'docs/stage-b/backend/evidence/b18-integrated-postgres.txt'
assert incomplete.stat().st_size==0
print('PASS backend-only baseline:',len(unchanged),'unchanged prior files;',len(changed),'expected source changes')
print('PASS 001/002 unchanged; b18 remains empty and incomplete; no frontend/root-state hashes read')
for name in ('langgraph','fastapi','uvicorn','httpx','cryptography','pydantic','pytest','psycopg'):
    print(name,metadata.version(name))
print('Parent candidate-2 manifest lineage SHA256',hashlib.sha256(candidate.read_bytes()).hexdigest())

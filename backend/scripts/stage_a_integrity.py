from pathlib import Path
import hashlib
import importlib.metadata as m
import json
import platform
import sys
root=Path(__file__).resolve().parents[2]
manifest=root/'docs/evidence/step1/artifacts.txt'
checked=0
for line in manifest.read_text().splitlines()[1:]:
    expected,name=line.split('  ',1)
    if name.startswith('docs/evidence/step1/') or name=='supabase/migrations/001_init_optimesh.sql':
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected,name
        checked+=1
assert hashlib.sha256((root/'CONTRACTS.json').read_bytes()).hexdigest()=='0520624708af4bf8cdc1691d43e1f88dd5d62e0b1e43043341cf36b59879335a'
assert hashlib.sha256((root/'docs/STEP1_IMPLEMENTATION_BRIEF.md').read_bytes()).hexdigest()=='89e5bea0359932fc92b0f2fd729c96aa34046c233ba50c61637e302bf7ac5c07'
patterns=(root/'.gitignore').read_text().splitlines()
for pattern in ['.env','.env.*','!.env.example','.next/','coverage/','.DS_Store','*.py[cod]','.venv/','node_modules/','backend/.venv/','backend/node_modules/','__pycache__/','.pytest_cache/','*.pyc']:
    assert pattern in patterns,pattern
print('PASS immutable Step1 evidence + 001:',checked,'historical hashes; CONTRACTS/brief preserved; original ignore patterns retained')
print('Step1 historical manifest SHA256:',hashlib.sha256(manifest.read_bytes()).hexdigest())
print('Python',platform.python_version())
for name in ['langgraph','langgraph-checkpoint','fastapi','starlette','uvicorn','PyJWT','cryptography','psycopg','psycopg-binary','pytest','pglast']:
    print(name,m.version(name))

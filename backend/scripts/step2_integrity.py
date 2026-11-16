"""Verify the fixed pre-edit protected list; never mutate historical evidence."""
import hashlib
import json
from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[2]
baseline=json.loads((root/'docs/step2/evidence/protected-before.json').read_text())
mismatches=[p for p,h in baseline.items() if not (root/p).is_file() or hashlib.sha256((root/p).read_bytes()).hexdigest()!=h]
ignored=subprocess.run(['git','check-ignore','docs/step2/evidence/manifest.json'],cwd=root,text=True,capture_output=True)
unchanged=['backend/app/auth.py','backend/app/durable.py','backend/app/integration.py','backend/app/planning.py',
           'backend/app/core','backend/tests','supabase/migrations','backend/requirements.lock','backend/pyproject.toml']
diff=subprocess.run(['git','diff','--name-only','HEAD','--',*unchanged],cwd=root,check=True,text=True,capture_output=True)
immutable_diff=diff.stdout.splitlines()
print('PROTECTED_FILES='+str(len(baseline)))
print('PROTECTED_MISMATCHES='+json.dumps(mismatches))
print('EVIDENCE_IGNORED='+str(ignored.returncode==0))
print('TRACKED_IMMUTABLE_DIFF='+json.dumps(immutable_diff))
print('CONTRACTS_SHA256='+hashlib.sha256((root/'CONTRACTS.json').read_bytes()).hexdigest())
print('MIGRATION_001_SHA256='+hashlib.sha256((root/'supabase/migrations/001_init_optimesh.sql').read_bytes()).hexdigest())
raise SystemExit(int(bool(mismatches) or bool(immutable_diff) or ignored.returncode!=0))

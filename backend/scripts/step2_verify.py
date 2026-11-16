"""Bounded Step 2 checks only; no installs, old QA writes, or remote targets."""
import json
from pathlib import Path
import subprocess
import sys
root=Path(__file__).resolve().parents[1]
label=sys.argv[1]
py=str(root/'.venv/bin/python')
checks=[
 ('focused',[py,'-m','pytest','tests/test_step2_contract.py','tests/test_step2_mock.py','tests/test_step2_api.py','tests/test_step2_github.py','tests/test_step2_branches.py','-q','--tb=short','-p','no:cacheprovider']),
 ('regression',[py,'-m','pytest','tests','-q','--tb=short','-p','no:cacheprovider','--ignore-glob=tests/test_step2_*.py']),
 ('sql14',['node','verify_sql.mjs']),
 ('http',[py,'scripts/stage_a_http_e2e.py']),
]
summary=root.parent/'docs/step2/evidence'/f'{label}-summary.json'
if summary.exists():raise SystemExit('Refusing to overwrite evidence')
results=[]
for name,command in checks:
    r=subprocess.run([py,'scripts/step2_record.py',label+'-'+name,*command],cwd=root,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    results.append({'component':name,'return_code':r.returncode,'evidence':f'docs/step2/evidence/{label}-{name}.txt'})
    print(name,'RETURN_CODE='+str(r.returncode),flush=True)
    print(r.stdout if r.returncode else '\n'.join(r.stdout.splitlines()[-6:]),flush=True)
with summary.open('x') as f:json.dump(results,f,indent=2)
sys.exit(int(any(r['return_code'] for r in results)))

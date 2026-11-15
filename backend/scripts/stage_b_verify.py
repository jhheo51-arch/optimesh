"""Single bounded local verification pass; each component return code is retained."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
p=argparse.ArgumentParser();p.add_argument('label');args=p.parse_args()
root=Path(__file__).resolve().parents[1]
py=str(root/'.venv/bin/python')
base=['env','PYTHONDONTWRITEBYTECODE=1',py]
commands=[
 ('focused',base+['-m','pytest','tests/test_stage_b_adapters.py','tests/test_stage_b_planning.py','-q','--tb=short','-p','no:cacheprovider']),
 ('regression',base+['-m','pytest','tests','-q','--tb=short','-p','no:cacheprovider','--ignore=tests/test_stage_b_adapters.py','--ignore=tests/test_stage_b_planning.py']),
 ('prior-qa',base+['-m','pytest','../docs/stage-a-qa/run-1/test_independent.py','../docs/stage-a-qa/run-2/test_boundary.py','-q','--tb=short','-p','no:cacheprovider','--import-mode=importlib']),
 ('mock-http',base+['scripts/stage_a_http_e2e.py']),
 ('sql',['env','PYTHONDONTWRITEBYTECODE=1','node','scripts/stage_b_sql.mjs']),
 ('wire',base+['scripts/stage_b_openapi.py']),
 ('integrity',base+['scripts/stage_b_integrity.py']),
]
results=[]
for name,command in commands:
    r=subprocess.run([py,'scripts/stage_b_record.py',args.label+'-'+name,*command],cwd=root,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    results.append({'component':name,'return_code':r.returncode})
    print(name,'RETURN_CODE='+str(r.returncode),flush=True)
    if r.returncode:print(r.stdout,flush=True)
with (root.parent/'docs/stage-b/backend/evidence'/f'{args.label}-summary.json').open('x') as f:json.dump(results,f,indent=2)
sys.exit(1 if any(r['return_code'] for r in results) else 0)

"""Bounded sequential verification, preserves every return code and never hides earlier failures."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
parser=argparse.ArgumentParser();parser.add_argument('label');args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
commands=[
 ('regression',[sys.executable,'-m','pytest','tests/test_graph.py','tests/test_score_state.py','tests/test_schema.py','-q']),
 ('stage-a',[sys.executable,'-m','pytest','tests/test_stage_a.py','tests/test_stage_a_auth.py','-q']),
 ('http',[sys.executable,'scripts/stage_a_http_e2e.py']),
 ('core-demo',[sys.executable,'demo.py']),
 ('sql-001',['node','verify_sql.mjs']),
 ('sql-stage-a',['node','scripts/stage_a_sql.mjs']),
 ('openapi',[sys.executable,'scripts/stage_a_openapi.py']),
]
results=[]
for name,command in commands:
    run=subprocess.run([sys.executable,'scripts/stage_a_record.py',args.label+'-'+name,*command],cwd=root,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    results.append({'suite':name,'return_code':run.returncode})
    print(name,'RETURN_CODE='+str(run.returncode),flush=True)
    if run.returncode: print(run.stdout,flush=True)
summary=root.parent/'docs/stage-a/evidence'/f'{args.label}-summary.json'
with summary.open('x') as f: json.dump(results,f,indent=2)
sys.exit(1 if any(r['return_code'] for r in results) else 0)

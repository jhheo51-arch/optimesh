"""One bounded post-fix verification pass, writes exclusively repair evidence."""
from pathlib import Path
import subprocess
import sys
root=Path(__file__).resolve().parents[2]
recorder=root/'docs/stage-a-repair-1/record.py'
python=root/'backend/.venv/bin/python'
commands=[
 ('r03-existing-regression',['env','PYTHONDONTWRITEBYTECODE=1',str(python),'-m','pytest','-q','-p','no:cacheprovider','--ignore=tests/test_stage_a_repair_1.py']),
 ('r04-original-qa',['env','PYTHONDONTWRITEBYTECODE=1',str(python),'-m','pytest',str(root/'docs/stage-a-qa/run-1/test_independent.py'),'-q','-p','no:cacheprovider','--import-mode=importlib']),
 ('r05-loopback-restart',['env','PYTHONDONTWRITEBYTECODE=1',str(python),'scripts/stage_a_http_e2e.py']),
 ('r06-postgres-sql-wire',['env','PYTHONDONTWRITEBYTECODE=1','node','scripts/stage_a_sql.mjs']),
]
results=[]
for label,command in commands:
    r=subprocess.run([str(python),str(recorder),label,*command],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    results.append(r.returncode)
    print(label,'RETURN_CODE='+str(r.returncode),flush=True)
    if r.returncode: print(r.stdout,flush=True)
sys.exit(1 if any(results) else 0)

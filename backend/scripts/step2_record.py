"""Fresh ignored evidence, bounded owned process group, no historical overwrites."""
import datetime
import os
from pathlib import Path
import shlex
import re
import signal
import subprocess
import sys
root=Path(__file__).resolve().parents[2]
label,*command=sys.argv[1:]
if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,100}',label) or not command:raise SystemExit('A fresh bounded evidence label and command are required')
out=root/'docs/step2/evidence'/f'{label}.txt'
out.parent.mkdir(parents=True,exist_ok=True)
if out.exists():raise SystemExit('Evidence label already exists')
proc=subprocess.Popen(command,cwd=root/'backend',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
timed_out=False
try:output,_=proc.communicate(timeout=180)
except subprocess.TimeoutExpired:
    timed_out=True;os.killpg(proc.pid,signal.SIGTERM)
    try:output,_=proc.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid,signal.SIGKILL);output,_=proc.communicate()
code=124 if timed_out else proc.returncode
body=f'UTC={datetime.datetime.now(datetime.timezone.utc).isoformat()}\nCWD={root / "backend"}\n$ {shlex.join(command)}\n{output}\nOWNED_GROUP_TIMEOUT={timed_out}\nRETURN_CODE={code}\n'
with out.open('x') as f:f.write(body)
print(body)
sys.exit(code)

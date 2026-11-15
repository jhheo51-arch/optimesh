"""Bounded command evidence; only this recorder's new process group is cleaned up."""
import datetime
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
label,*command=sys.argv[1:]
out=Path(__file__).resolve().parents[2]/'docs/stage-b/backend/evidence'
out.mkdir(parents=True,exist_ok=True)
target=out/f'{label}.txt'
if target.exists():raise SystemExit('Refusing to reuse an evidence label')
proc=subprocess.Popen(command,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
timed_out=False
try:
    output,_=proc.communicate(timeout=120)
except subprocess.TimeoutExpired:
    timed_out=True
    os.killpg(proc.pid,signal.SIGTERM)
    try:output,_=proc.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid,signal.SIGKILL);output,_=proc.communicate()
code=124 if timed_out else proc.returncode
report=(f'UTC: {datetime.datetime.now(datetime.timezone.utc).isoformat()}\n'
        f'CWD: {Path.cwd()}\n$ {shlex.join(command)}\n{output}\n'
        f'OWNED_GROUP_TIMEOUT_CLEANUP={timed_out}\nRETURN_CODE={code}\n')
with target.open('x') as f:f.write(report)
print(report)
sys.exit(code)

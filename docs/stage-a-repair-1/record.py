"""Exclusive repair evidence; commands run in backend, every return code retained."""
import datetime
from pathlib import Path
import shlex
import subprocess
import sys
root=Path(__file__).resolve().parents[2]
label,*command=sys.argv[1:]
target=root/'docs/stage-a-repair-1/evidence'/f'{label}.txt'
if target.exists(): raise SystemExit('Refusing to overwrite evidence')
r=subprocess.run(command,cwd=root/'backend',stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
body=f'UTC={datetime.datetime.now(datetime.timezone.utc).isoformat()}\nCWD={root / "backend"}\n$ {shlex.join(command)}\n{r.stdout}\nRETURN_CODE={r.returncode}\n'
with target.open('x') as f:f.write(body)
print(body)
sys.exit(r.returncode)

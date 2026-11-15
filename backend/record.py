"""Run a command from backend and preserve exact stdout/stderr and return code."""
import datetime
import pathlib
import shlex
import subprocess
import sys

label, *command = sys.argv[1:]
result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
report = (f"UTC: {datetime.datetime.now(datetime.timezone.utc).isoformat()}\n"
          f"CWD: {pathlib.Path.cwd()}\n$ {shlex.join(command)}\n"
          f"{result.stdout}\nRETURN_CODE={result.returncode}\n")
out = pathlib.Path("../docs/evidence/step1")
out.mkdir(parents=True, exist_ok=True)
(out / f"{label}.txt").write_text(report)
print(report)
sys.exit(result.returncode)

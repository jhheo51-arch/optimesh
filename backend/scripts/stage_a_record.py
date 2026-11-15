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
out = pathlib.Path(__file__).resolve().parents[2] / "docs/stage-a/evidence"
out.mkdir(parents=True, exist_ok=True)
target = out / f"{label}.txt"
with target.open("x") as f:
    f.write(report)
print(report)
sys.exit(result.returncode)

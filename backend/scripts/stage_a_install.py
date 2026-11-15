from pathlib import Path
import subprocess
import sys
root = Path(__file__).resolve().parents[1]
assert (root / ".venv/bin/python").exists()
# Existing pip only installs into the explicit project interpreter.
command = [str(Path.home()/".local/share/oh-my-wiki/venv/bin/pip"), "--python", str(root/".venv/bin/python"), "install", "-r", str(root/"requirements.lock")]
sys.exit(subprocess.call(command))

import os
from pathlib import Path
import subprocess
import sys


root = Path(__file__).resolve().parent
env = {**os.environ, "PYTHONPATH": str(root / "snapshot")}
command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"]
raise SystemExit(subprocess.call(command, cwd=root, env=env))

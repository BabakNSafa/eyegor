"""Run every test at the same time: python tests/run_all.py   (needs only Python; Pillow for test_look.py)"""
import glob
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
runs = [(os.path.basename(f), subprocess.Popen([sys.executable, f], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                               env=dict(os.environ, PYTHONIOENCODING="utf-8")))
        for f in sorted(glob.glob(os.path.join(here, "test_*.py")))]
bad = 0
for name, p in runs:
    try:
        out = p.communicate(timeout=180)[0].decode("utf-8", "replace").strip()
    except subprocess.TimeoutExpired:
        p.kill()
        out = "FAIL timed out"
    ok = p.returncode == 0
    bad += not ok
    print(f"===== {name}: {'ok' if ok else 'FAILED'}\n{out}\n", flush=True)
    if os.environ.get("GITHUB_ACTIONS"):        # a short public note on the run's page
        lines = [x for x in out.splitlines() if x.startswith(("FAIL", "NOTE", "Traceback"))] or [out[-300:]]
        text = "%0A".join(lines).replace("\r", "")[:3000]
        print(f"::{'notice' if ok else 'error'} title={name} on {sys.platform}::{text}")
sys.exit(1 if bad else 0)

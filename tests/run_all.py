"""Run every test at the same time: python tests/run_all.py   (needs only Python; Pillow for test_look.py)"""
import glob
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))


def command(k, f):
    """With EYEGOR_XVFB=1 (GitHub's Linux machines) every test gets a virtual screen of its own."""
    if not os.environ.get("EYEGOR_XVFB"):
        return [sys.executable, f]
    return ["xvfb-run", "-n", str(120 + k), "-s", "-screen 0 1280x800x24", "sh", "-c",
            'openbox >/dev/null 2>&1 & sleep 1; exec "$@"', "test", sys.executable, f]


def start(k, f):
    return os.path.basename(f), subprocess.Popen(command(k, f), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                                 env=dict(os.environ, PYTHONIOENCODING="utf-8"))


files = sorted(glob.glob(os.path.join(here, "test_*.py")))
# test_look.py compares pictures of the screen, so it runs after the others have closed their windows
look = [] if os.environ.get("EYEGOR_XVFB") else [f for f in files if f.endswith("test_look.py")]
bad = 0


def report(name, p):
    global bad
    try:
        out = p.communicate(timeout=180)[0].decode("utf-8", "replace").strip()
    except subprocess.TimeoutExpired:
        p.kill()
        out = "FAIL timed out"
    ok = p.returncode == 0
    bad += not ok
    print(f"===== {name}: {'ok' if ok else 'FAILED'}\n{out}\n", flush=True)
    if os.environ.get("GITHUB_ACTIONS"):        # a short public note on the run's page
        lines = [x for x in out.splitlines() if x.startswith(("FAIL", "NOTE", "Traceback"))]
        text = "%0A".join(lines if ok else lines + [out[-900:]]).replace("\r", "").replace("\n", "%0A")[:3000]
        print(f"::{'notice' if ok else 'error'} title={name} on {sys.platform}::{text}")


for run in [start(k, f) for k, f in enumerate(files) if f not in look]:
    report(*run)
for f in look:
    report(*start(0, f))
sys.exit(1 if bad else 0)

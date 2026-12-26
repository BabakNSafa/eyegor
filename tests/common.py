"""Shared by the tests: loads eyegor.pyw with throwaway settings, so your own Eyegor is never touched."""
import importlib.machinery
import importlib.util
import os
import shutil
import sys
import tempfile
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("eyegor", os.path.join(ROOT, "eyegor.pyw"))
spec = importlib.util.spec_from_loader("eyegor", loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
D = tempfile.mkdtemp(prefix="eyegor-test-")
m.DATA_FILE, m.LOG_FILE, m.SHOW_FILE = (os.path.join(D, n) for n in ("data.json", "errors.log", "show"))
m.FACTS_DIR = os.path.join(D, "facts")
m.FACTS_FILE = os.path.join(m.FACTS_DIR, "eyegor_facts.json")
m.DATA_DIR = D                                 # the Mac and Linux lock file lives here
m.HISTORY_FILE = os.path.join(m.FACTS_DIR, "eyegor_log.csv")
m.MUTEX_NAME = "Local\\EyegorDesktopPetTest"
m.DEFAULTS["occasions"] = False                # results must not depend on today's date
m.set_startup = lambda on: True
real_busy = m.screen_is_busy
m.screen_is_busy = lambda full: False           # so a full-screen window here doesn't change the results
results = []


def check(name, ok, extra=""):
    results.append(bool(ok))
    print("PASS" if ok else "FAIL", name, extra if not ok else "", flush=True)


def new_pet():
    pet = m.Eyegor()
    pet.root.report_callback_exception = lambda *e: m.log_error("".join(traceback.format_exception(*e)))
    return pet


def finish():
    log = open(m.LOG_FILE, encoding="utf-8").read() if os.path.exists(m.LOG_FILE) else ""
    check("no errors logged", not log, log[:1500])
    shutil.rmtree(D, ignore_errors=True)
    print("FAILED:", results.count(False), "of", len(results))
    sys.exit(1 if False in results else 0)

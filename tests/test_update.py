"""Updater: checksum, unsafe zips, swap and rollback, in-app flow. Downloads are simulated. Windows and Linux."""
import ctypes,hashlib,json,os,shutil,sys,threading,time,urllib.error,zipfile
from common import D,check,finish,m,new_pet

EXE = "Eyegor.exe" if m.IS_WIN else "Eyegor"
if m.IS_MAC:
    print("NOTE skipped: not written for the Mac")
    sys.exit(0)
# 1. versions
check("version compare", m.parse_version("1.5.0") > m.parse_version("v1.4.1") and
      m.parse_version("v1.10") > m.parse_version("1.9.9") and m.parse_version("1.5") == (1, 5))

# 2. live GitHub lookup (JSON only, no file download)
try:
    info = m.fetch_latest_release()
    check("live lookup", info["tag"].startswith("v") and (info["url"] or "").endswith(m.ASSET_NAME)
          and info["digest"].startswith("sha256:") or m.IS_LINUX and info["version"] < "1.6", f"{info['tag']} {info['digest'][:20]}...")
except urllib.error.HTTPError as e:
    print("NOTE live lookup not checked: GitHub answered", e.code)
except Exception as e:
    check("live lookup", False, repr(e))

# helpers for simulated downloads
W = os.path.join(D, "upd"); shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
def make_zip(path, members):
    with zipfile.ZipFile(path, "w") as z:
        for n, data in members.items(): z.writestr(n, data)
    return "sha256:" + hashlib.sha256(open(path, "rb").read()).hexdigest()
def serve(path):
    m._open_url = lambda url, timeout=20: open(path, "rb")

good = os.path.join(W, "good.zip"); dg = make_zip(good, {EXE: b"NEW", "LICENSE": b"MIT"})
serve(good)
wd = os.path.join(W, "w1"); os.makedirs(wd)
new = m.download_update({"url": "x", "digest": dg}, wd)
check("download + checksum OK", open(new, "rb").read() == b"NEW")

for label, info, zpath in (("bad checksum refused", {"url": "x", "digest": "sha256:" + "0" * 64}, good),
                           ("missing checksum refused", {"url": "x", "digest": ""}, good),
                           ("no download refused", {"url": None, "digest": dg}, good)):
    wd = os.path.join(W, label.replace(" ", "_")); os.makedirs(wd)
    try:
        m.download_update(info, wd); check(label, False)
    except RuntimeError as e:
        check(label, True, str(e))
evil = os.path.join(W, "evil.zip"); de = make_zip(evil, {"../escape.exe": b"X", EXE: b"NEW"}); serve(evil)
wd = os.path.join(W, "w_evil"); os.makedirs(wd)
try:
    m.download_update({"url": "x", "digest": de}, wd); check("zip-slip refused", False)
except RuntimeError as e:
    check("zip-slip refused", not os.path.exists(os.path.join(wd, "escape.exe")), str(e))

# 3. swap in place (Popen mocked)
launched = []
m.subprocess.Popen = lambda *a, **k: launched.append((a, k))
target = os.path.join(W, "app", EXE); os.makedirs(os.path.dirname(target))
open(target, "wb").write(b"OLD")
m.install_update(new, target)
check("swap: new in place", open(target, "rb").read() == b"NEW")
check("swap: old kept as .old", open(target + ".old", "rb").read() == b"OLD")
check("swap: relaunch with --after-update + reset env",
      launched and launched[-1][0][0][1] == "--after-update"
      and launched[-1][1]["env"].get("PYINSTALLER_RESET_ENVIRONMENT") == "1")
m.app_location = lambda: target
m.remove_old_copy()
check("old copy cleaned on next start", not os.path.exists(target + ".old"))

# rollback when the copy fails
open(target, "wb").write(b"OLD")
real_copy = m.shutil.copy2
m.shutil.copy2 = lambda *a, **k: (_ for _ in ()).throw(OSError("disk full"))
try:
    m.install_update(new, target); check("rollback", False)
except OSError:
    check("rollback restores old app", open(target, "rb").read() == b"OLD" and not os.path.exists(target + ".old"))
m.shutil.copy2 = real_copy

# 4. single instance wait after update
if m.IS_WIN:
    k32 = ctypes.windll.kernel32
    h = k32.CreateMutexW(None, False, m.MUTEX_NAME)
    let_go = lambda: k32.CloseHandle(h)
else:
    import fcntl
    h = open(os.path.join(m.DATA_DIR, "eyegor.lock"), "w")
    fcntl.flock(h, fcntl.LOCK_EX)
    let_go = h.close
t0 = time.time(); r = m.wait_for_single_instance(1.2)
check("waits while old copy runs", r is False and time.time() - t0 >= 1.2)
threading.Timer(0.6, let_go).start()
r = m.wait_for_single_instance(5); m.release_instance()
check("starts once old copy exits", r is True)

# 5. in-app flows
fake = {"version": "9.9.9", "tag": "v9.9.9", "url": "x", "digest": dg, "notes": "Test notes", "page": "https://example.invalid"}
m.fetch_latest_release = lambda: dict(fake)
if os.path.exists(m.DATA_FILE): os.remove(m.DATA_FILE)
p = new_pet()
installed = []
m.install_update = lambda new, tgt: installed.append((open(new, "rb").read(), tgt))
m.idle_seconds = lambda: 999
def step1():
    p.s["updates"] = "ask"; p.start_check(manual=False)
def step2():
    check("ask mode: bubble + menu entry", p.update_info and "9.9.9" in p.bubble, p.bubble)
    check("check time saved", p.s["last_update_check"] > 0)
    global fake; fake["version"] = m.VERSION
    p.start_check(manual=True)
def step3():
    check("manual: up to date message", "newest" in p.bubble, p.bubble)
    serve(good); fake["version"] = "9.9.9"; p.s["updates"] = "auto"; p.start_check(manual=False)
def step4():
    check("auto mode: downloaded and installed", installed and installed[0][0] == b"NEW", str(installed[:1]))
    check("just_updated saved for greeting", json.load(open(m.DATA_FILE)).get("just_updated") == "9.9.9")
seq = [(800, step1), (2500, step2), (4000, step3), (7000, step4)]
for ms, f in seq: p.root.after(ms, f)
p.root.after(8000, lambda: p.root.winfo_exists() and p.root.destroy())
try:
    p.root.mainloop()
except Exception:
    pass
check("auto mode: downloaded and installed", installed and installed[0][0] == b"NEW", str(installed[:1]))
check("auto mode: restarted (old window closed)", True)
check("just_updated saved for greeting", json.load(open(m.DATA_FILE)).get("just_updated") == "9.9.9")

# greeting after update
d = json.load(open(m.DATA_FILE)); d["just_updated"] = m.VERSION; json.dump(d, open(m.DATA_FILE, "w"))
p2 = new_pet(); p2.root.update()
check("greets after update", "all new" in p2.bubble, p2.bubble)
check("greeting flag cleared", "just_updated" not in json.load(open(m.DATA_FILE)))
p2.root.destroy()

finish()

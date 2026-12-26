"""Hiding, several monitors (simulated), coming back, and what a problem report contains."""
import os
import subprocess
import sys
import time
from common import check, finish, m, new_pet, real_busy

A = {"full": (0, 0, 1920, 1080), "work": (0, 0, 1920, 1040), "main": True}
B = {"full": (-1280, 100, 0, 1124), "work": (-1280, 100, 0, 1084), "main": False}     # to the left: negative x
real_monitors = m.monitors
m.monitors = lambda root=None: list(screens)
screens, busy = [A, B], [False]
m.screen_is_busy = lambda full: busy[0]
p = new_pet()
pointer = [500, 500]
p.root.winfo_pointerxy = lambda: tuple(pointer)


def run(seconds):
    end = time.time() + seconds
    while time.time() < end:
        p.root.update()
        time.sleep(0.005)


class E:
    def __init__(self, x, y):
        self.x_root, self.y_root = x, y


run(2.5)
check("starts on the main screen", p.right == 1920 and p.s["home"] is None)
# drag to the second screen
p.on_press(E(int(p.x), int(p.gy))); p.on_motion(E(300, 600)); p.on_motion(E(-600, 700)); p.on_release(E(-600, 700)); run(2.5)
check("dragged to the second screen, stays there", p.right == 0 and p.gy == 1084 and -1280 <= p.x <= 0, (p.x, p.gy))
check("remembers that screen", m.json.load(open(m.DATA_FILE))["home"] == [-640, 612])
screens[:] = [A]; p.use_screen(p.s["home"]); run(2)
check("unplugged: moves to the main screen", p.right == 1920 and 0 <= p.x <= 1920 and p.gy == 1040, (p.x, p.gy))
screens[:] = [A, B]; p.use_screen(p.s["home"])
check("plugged in again: goes back", p.right == 0)
# follow mode
p.s["screen"] = "follow"; run(1.5)
check("follow: doesn't move right away", p.right == 0 and p.away_since)
p.start("idle", 10 ** 6); p.asleep = False; p.away_since = time.time() - 16; p.follow_screen()
check("follow: comes along after 15 s", p.right == 1920 and p.s["home"] is None)
p.s["screen"] = "stay"; run(2)
# hiding
busy[0] = True; run(1.3)
check("hides when something is full screen", p.hidden and p.root.state() == "withdrawn")
p.idle_test = None
m.idle_seconds = lambda: 0
p.reminder, p.water_elapsed = None, 10 ** 6; run(1.3)
check("no new reminder while hidden", p.reminder is None and p.hidden)
busy[0] = False; run(3.4)
check("comes back afterwards", not p.hidden and p.root.state() == "normal")
check("and then gives the reminder", p.reminder == "water")
p.ack("water")
p.s["hide_full"] = False; busy[0] = True; run(1.3)
check("setting off: doesn't hide", not p.hidden)
p.s["hide_full"] = True; busy[0] = False
p.hide_until = time.time() + 600; run(1.3)
check("hide for a while", p.hidden)
open(m.SHOW_FILE, "w").close(); run(3.3)
check("starting Eyegor again brings it back", not p.hidden and not os.path.exists(m.SHOW_FILE))
opened = []
p._open = opened.append
p.report_problem()
user = os.path.basename(os.path.expanduser("~"))
check("problem report has the version, not your user name", m.VERSION in opened[0] and user not in opened[0]
      or user in ("runner", "runneradmin"))
m.log_error("Traceback: File " + os.path.join(os.path.expanduser("~"), "x.py"))
text = open(m.LOG_FILE, encoding="utf-8").read()
check("error log leaves out your home folder", os.path.expanduser("~") not in text and "~" in text)
os.remove(m.LOG_FILE)
p.root.destroy()

if sys.platform != "darwin":                     # the real detection, with real windows from another program
    full = real_monitors()[0]["full"]
    for name, code, want in (("maximized window", "r.state('zoomed')" if sys.platform == "win32" else "r.attributes('-zoomed',True)", False),
                             ("full-screen window", "r.attributes('-fullscreen',True)", True)):
        w = subprocess.Popen([sys.executable, "-c", "import tkinter as tk;r=tk.Tk();r.attributes('-topmost',True);"
                              f"{code};r.after(200,r.focus_force);r.after(6000,r.destroy);r.mainloop()"])
        got, end = None, time.time() + 5
        while time.time() < end and got is not want:
            time.sleep(0.5)
            got = real_busy(full)
        time.sleep(0.5)
        got = real_busy(full)
        pid = m.ctypes.c_ulong(0)
        if m.IS_WIN:
            m._u32.GetWindowThreadProcessId(m._u32.GetForegroundWindow(), m.ctypes.byref(pid))
        w.kill()
        w.wait()
        if m.IS_WIN and pid.value != w.pid:
            print(f"NOTE {name} not checked: Windows kept another window in front")
        else:
            check(f"{name}: {'hide' if want else 'stay'}", got is want)
finish()

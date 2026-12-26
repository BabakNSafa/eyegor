"""Reminders, staying put, taskbar and roam modes, speech bubble."""
import json
import time
from common import check, finish, m, new_pet

json.dump({"roam": True, "water_min": 30}, open(m.DATA_FILE, "w"))      # settings from version 1.3
p = new_pet()


class E:
    x_root = y_root = 0


def run(seconds):
    end = time.time() + seconds
    while time.time() < end:
        p.root.update()
        time.sleep(0.005)


def click():
    p.press = (0, 0, 0, 0)
    p.on_release(E)


run(1)
check("old settings keep working, taskbar mode by default", p.s["roam"] is False and p.s["water_min"] == 30)
xs = []
for _ in range(20):
    run(0.5)
    xs.append(p.x)
check("calm: moves little in 10 s", sum(abs(b - a) for a, b in zip(xs, xs[1:])) < 900)
click(); p.on_double(E); p.on_release(E); run(0.6)
check("double-click: stays put, no boop", p.s["pinned"] and p.action != "boop")
p.remind("water"); run(0.2); click(); run(0.6)
check("click during a reminder: done, still staying put", p.reminder is None and p.s["pinned"] and p.s["water_today"] == 1)
check("drinks after a water break", p.action == "sip", p.action)
click(); run(0.6)
check("one click sets it free", not p.s["pinned"])
p.remind("walk"); run(0.2); p.ack("walk"); check("celebrates a walk", p.action == "celebrate" and p.s["walks_today"] == 1)
p.s["roam"] = True
p.x, p.gy, p.z, p.airborne = p.left + 600, p.top + 400, 0, False
p.start("idle", 10 ** 6); run(0.3)
check("roam mode: stands anywhere", abs(p.gy - (p.top + 400)) < 2)
p.s["roam"] = False; run(3)
check("taskbar mode: drops back to the taskbar", p.gy == p.bottom and not p.airborne)
p.last_fact = None; p.start("idle", 10 ** 6); p.tell_fact()
check("reads while telling a finding", p.action == "read" and p.last_fact)
p.s.update(look="daily", outfit="daily")
check("surprise look is the same all day", len({p.look[0] for _ in range(20)}) == 1 and p.outfit in m.OUTFITS)
p.s.update(look="gone", outfit="gone")
check("unknown look falls back to classic", p.look[0] == "Classic Eyegor" and p.outfit == "none")
p.root.destroy()
finish()

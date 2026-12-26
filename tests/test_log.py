"""The permanent water and walk log: new days, updates, new installs, hand edits, a locked file."""
import os
import time
from datetime import date, timedelta
from common import check, finish, m, new_pet

today, yesterday = date.today().isoformat(), (date.today() - timedelta(days=1)).isoformat()
m.json.dump({"day": yesterday, "water_today": 5, "walks_today": 2, "log": {yesterday: [5, 2]}}, open(m.DATA_FILE, "w"))


def rows():
    for _ in range(40):                         # give a file briefly held by Windows time to be written
        if not p.log_waiting:
            break
        time.sleep(0.05)
        p.log_today()
    return open(m.HISTORY_FILE, encoding="utf-8").read().splitlines()


p = new_pet()
check("a new day starts at 0, yesterday stays in the log", p.s["water_today"] == 0 and f"{yesterday},5,2" in rows(), rows())
p.ack("water"); p.ack("water"); p.ack("walk")
check("today is written right away", rows()[-1] == f"{today},2,1", rows())
p.root.destroy()
os.remove(m.DATA_FILE)                          # reinstalled in another folder: settings are gone, the log isn't
p = new_pet()
check("a new install picks the log up", p.s["water_today"] == 2 and p.s["log"][yesterday] == [5, 2], p.s["log"])
p.ack("water")
check("and carries on counting", rows()[-1] == f"{today},3,1" and len(rows()) == 3, rows())
text = open(m.HISTORY_FILE, encoding="utf-8").read().replace(f"{yesterday},5,2", f"{yesterday},7,2") + "1/2/2026,4,4\n"
open(m.HISTORY_FILE, "w", encoding="utf-8", newline="").write(text)
p.ack("water")
check("hand edits are kept, also rows Eyegor can't read", f"{yesterday},7,2" in rows() and "1/2/2026,4,4" in rows()
      and f"{today},4,1" in rows(), rows())
real = m.os.replace


def locked(a, b):
    raise PermissionError("open in Excel")


m.os.replace = locked; p.ack("water"); m.os.replace = real
check("file locked: nothing lost", p.log_waiting and p.s["water_today"] == 5 and p.s["log"][today] == [5, 1])
p.s["walks_today"] += 1
end = time.time() + 10
while p.log_waiting and time.time() < end:      # Windows itself may hold the file for a moment
    p.next_reload = 0
    p.root.update()
    time.sleep(0.05)
check("written by itself once the file is free", f"{today},5,2" in rows() and not p.log_waiting, rows())
p.open_log(); p.root.update()
check("log window opens", p.log_win.winfo_exists())
p.root.destroy()
finish()

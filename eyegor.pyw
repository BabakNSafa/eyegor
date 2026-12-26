"""
Eyegor - a little walking eyeball that wanders your desktop and reminds you
to drink water and take walking breaks when you've been working too hard.
Made by Babak Safa (Safa Lab). AI assistance: Claude Opus 5.5 and 5.6.

Run:  pythonw eyegor.pyw      (Windows, no console window)
      python3 eyegor.pyw      (macOS / with console, for debugging)

Left-click  : boop Eyegor (or say "done!" when it is reminding you)
Drag        : pick Eyegor up and throw it
Right-click : menu (stats, snooze, research, settings, about, quit)
              (on a Mac: Control-click or two-finger click)

Only standard-library Python (tkinter + ctypes). Windows, macOS and Linux.
Eyegor only asks the operating system *when* the keyboard or mouse was last
used (Windows: GetLastInputInfo, macOS: CGEventSourceSecondsSinceLastEventType,
Linux: XScreenSaverQueryInfo, or GNOME's idle monitor under Wayland).
It never sees *what* you type.
"""

import csv
import ctypes
import json
import math
import os
import hashlib
import io
import platform
import plistlib
import queue
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
import tkinter as tk
import traceback
from collections import deque
from datetime import date, timedelta

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")
VERSION = "1.6.0"
MAKER = "Babak Safa (Safa Lab)"
AI_HELP = "Claude Opus 5.5 and 5.6 (Anthropic)"
MUTEX_NAME = "Local\\EyegorDesktopPet"
FROZEN = getattr(sys, "frozen", False)
RES_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def resource(*parts):
    return os.path.join(RES_DIR, *parts)


# ================================================================ Windows
if IS_WIN:
    import ctypes.wintypes as wt

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]

    def last_input_tick():
        lii = LASTINPUTINFO()
        lii.cbSize = ctypes.sizeof(lii)
        ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii))
        return lii.dwTime

    def idle_seconds():
        now = ctypes.windll.kernel32.GetTickCount()
        return ((now - last_input_tick()) & 0xFFFFFFFF) / 1000.0

    def work_area(root=None):
        r = wt.RECT()
        ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)
        return r.left, r.top, r.right, r.bottom

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT), ("dwFlags", wt.DWORD)]

    def monitors(root=None):
        """Every screen as {"full": (l, t, r, b), "work": (l, t, r, b), "main": bool}, main one first."""
        found = []
        proc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HMONITOR, wt.HDC, ctypes.POINTER(wt.RECT), wt.LPARAM)

        def each(handle, _dc, _rect, _data):
            mi = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
            if ctypes.windll.user32.GetMonitorInfoW(wt.HMONITOR(handle), ctypes.byref(mi)):
                f, w = mi.rcMonitor, mi.rcWork
                found.append({"full": (f.left, f.top, f.right, f.bottom),
                              "work": (w.left, w.top, w.right, w.bottom), "main": bool(mi.dwFlags & 1)})
            return True
        ctypes.windll.user32.EnumDisplayMonitors(None, None, proc(each), 0)
        found.sort(key=lambda m: not m["main"])
        area = work_area()
        return found or [{"full": area, "work": area, "main": True}]

    _u32 = ctypes.WinDLL("user32")
    _u32.GetForegroundWindow.restype = _u32.FindWindowW.restype = wt.HWND
    _u32.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
    SHELL_WINDOWS = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "MultitaskingViewFrame",
                     "XamlExplorerHostIslandWindow", "ForegroundStaging", "Windows.UI.Core.CoreWindow"}

    def screen_is_busy(full):
        """True while something is presented or shown full screen on the screen `full`."""
        state = ctypes.c_int(0)
        if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) == 0 and state.value in (3, 4):
            return True                         # full-screen game, or Windows presentation mode
        show = _u32.FindWindowW("screenClass", None)            # a PowerPoint slide show, on any screen
        if show and _u32.IsWindowVisible(wt.HWND(show)):
            return True
        top = _u32.GetForegroundWindow()
        if not top:
            return False
        top, pid, rect = wt.HWND(top), wt.DWORD(0), wt.RECT()
        _u32.GetWindowThreadProcessId(top, ctypes.byref(pid))
        name = ctypes.create_unicode_buffer(100)
        _u32.GetClassNameW(top, name, 100)
        if pid.value == os.getpid() or name.value in SHELL_WINDOWS or not _u32.IsWindowVisible(top):
            return False
        if _u32.GetWindowLongW(top, -16) & 0x00C00000 == 0x00C00000:    # has a title bar: just maximized
            return False
        _u32.GetWindowRect(top, ctypes.byref(rect))
        return (rect.left <= full[0] + 2 and rect.top <= full[1] + 2
                and rect.right >= full[2] - 2 and rect.bottom >= full[3] - 2)

    def documents_dir():
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
            return buf.value
        return os.path.join(os.path.expanduser("~"), "Documents")

    DATA_DIR = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
    UI_FONT, SYMBOL_FONT = "Segoe UI", "Segoe UI Symbol"
    STARTUP_FILE = os.path.join(os.environ.get("APPDATA", ""),
                                r"Microsoft\Windows\Start Menu\Programs\Startup\Eyegor.lnk")

    def _launch_command():
        if FROZEN:
            return sys.executable, ""
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        return pyw, f'"{os.path.abspath(__file__)}"'

    def set_startup(on):
        """Add or remove a shortcut in the Windows Startup folder."""
        if not on:
            try:
                os.remove(STARTUP_FILE)
            except FileNotFoundError:
                pass
            return True
        target, args = _launch_command()
        ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK);"
              "$s.TargetPath=$env:TGT;$s.Arguments=$env:ARG;$s.WorkingDirectory=$env:WD;$s.Save()")
        env = dict(os.environ, LNK=STARTUP_FILE, TGT=target, ARG=args, WD=os.path.dirname(target))
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env,
                           creationflags=0x08000000, capture_output=True)
        return r.returncode == 0 and startup_enabled()

    def already_running():
        """Only one Eyegor at a time (e.g. startup copy + manual launch)."""
        global _mutex
        _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, MUTEX_NAME)
        return ctypes.windll.kernel32.GetLastError() == 183

    def release_instance():
        global _mutex
        if globals().get("_mutex"):
            ctypes.windll.kernel32.CloseHandle(_mutex)
            _mutex = None

# ================================================================ macOS
elif IS_MAC:
    _cg = ctypes.cdll.LoadLibrary(
        "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
    _cg.CGEventSourceSecondsSinceLastEventType.restype = ctypes.c_double
    _cg.CGEventSourceSecondsSinceLastEventType.argtypes = [ctypes.c_int32, ctypes.c_uint32]

    def idle_seconds():
        # kCGEventSourceStateCombinedSessionState = 0, kCGAnyInputEventType = ~0
        return float(_cg.CGEventSourceSecondsSinceLastEventType(0, 0xFFFFFFFF))

    def last_input_tick():
        return None

    def work_area(root=None):
        if root is None:
            return 0, 25, 1440, 820
        w, h = root.winfo_screenwidth(), root.winfo_screenheight()
        return 0, 25, w, h - 75          # leave room for the menu bar and the Dock

    def monitors(root=None):             # the Mac version uses the main screen only
        area = work_area(root)
        return [{"full": (0, 0, area[2], area[3] + 75), "work": area, "main": True}]

    def screen_is_busy(full):            # not detected on the Mac: use "Hide for a while"
        return False

    def documents_dir():
        return os.path.join(os.path.expanduser("~"), "Documents")

    DATA_DIR = os.path.join(os.path.expanduser("~"), "Library", "Application Support", "Eyegor")
    UI_FONT, SYMBOL_FONT = "Helvetica Neue", "Apple Symbols"
    STARTUP_FILE = os.path.join(os.path.expanduser("~"), "Library", "LaunchAgents", "org.safalab.eyegor.plist")

    def _launch_command():
        if FROZEN:
            return [sys.executable]
        return [sys.executable, os.path.abspath(__file__)]

    def set_startup(on):
        """Add or remove a LaunchAgent so Eyegor starts when you log in."""
        if not on:
            try:
                os.remove(STARTUP_FILE)
            except FileNotFoundError:
                pass
            return True
        try:
            os.makedirs(os.path.dirname(STARTUP_FILE), exist_ok=True)
            with open(STARTUP_FILE, "wb") as f:
                plistlib.dump({"Label": "org.safalab.eyegor", "ProgramArguments": _launch_command(),
                               "RunAtLoad": True, "ProcessType": "Interactive"}, f)
            return True
        except Exception:
            return False

# ================================================================ Linux
elif IS_LINUX:
    # The window work below talks to X11, which Wayland desktops also provide (XWayland).
    if FROZEN:                                  # programs Eyegor starts need the system's own libraries
        if "LD_LIBRARY_PATH_ORIG" in os.environ:
            os.environ["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH_ORIG"]
        else:
            os.environ.pop("LD_LIBRARY_PATH", None)

    HOME = os.path.expanduser("~")
    DATA_DIR = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.join(HOME, ".local", "share"), "Eyegor")
    UI_FONT, SYMBOL_FONT = "sans-serif", "DejaVu Sans"
    CONFIG_DIR = os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config")
    STARTUP_FILE = os.path.join(CONFIG_DIR, "autostart", "eyegor.desktop")
    WAYLAND = bool(os.environ.get("WAYLAND_DISPLAY")) or os.environ.get("XDG_SESSION_TYPE") == "wayland"

    class XPoint(ctypes.Structure):
        _fields_ = [("x", ctypes.c_short), ("y", ctypes.c_short)]

    class XScreenSaverInfo(ctypes.Structure):
        _fields_ = [("window", ctypes.c_ulong), ("state", ctypes.c_int), ("kind", ctypes.c_int),
                    ("til_or_since", ctypes.c_ulong), ("idle", ctypes.c_ulong), ("event_mask", ctypes.c_ulong)]

    class XRRMonitorInfo(ctypes.Structure):
        _fields_ = [("name", ctypes.c_ulong), ("primary", ctypes.c_int), ("automatic", ctypes.c_int),
                    ("noutput", ctypes.c_int), ("x", ctypes.c_int), ("y", ctypes.c_int),
                    ("width", ctypes.c_int), ("height", ctypes.c_int), ("mwidth", ctypes.c_int),
                    ("mheight", ctypes.c_int), ("outputs", ctypes.c_void_p)]

    class X11:
        """A small connection of our own to the X server (None in _x when there isn't one)."""

        def __init__(self):
            self.x = ctypes.CDLL("libX11.so.6")
            self.ext = ctypes.CDLL("libXext.so.6")
            self.ss = self.rr = None
            try:
                self.ss = ctypes.CDLL("libXss.so.1")
            except OSError:
                pass
            try:
                self.rr = ctypes.CDLL("libXrandr.so.2")
            except OSError:
                pass
            P, L, I, U = ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_uint
            ptr = ctypes.POINTER

            def sig(lib, name, res, *args):
                f = getattr(lib, name)
                f.restype, f.argtypes = res, args
            for name, res, *args in (
                    ("XOpenDisplay", P, ctypes.c_char_p), ("XDefaultRootWindow", L, P), ("XSync", I, P, I),
                    ("XFree", I, P), ("XInternAtom", L, P, ctypes.c_char_p, I),
                    ("XQueryTree", I, P, L, ptr(L), ptr(L), ptr(P), ptr(U)),
                    ("XGetWindowProperty", I, P, L, L, ctypes.c_long, ctypes.c_long, I, L, ptr(L), ptr(I), ptr(L),
                     ptr(L), ptr(P)),
                    ("XGetGeometry", I, P, L, ptr(L), ptr(I), ptr(I), ptr(U), ptr(U), ptr(U), ptr(U)),
                    ("XTranslateCoordinates", I, P, L, L, I, I, ptr(I), ptr(I), ptr(L)),
                    ("XCreatePixmap", L, P, L, U, U, U), ("XCreateGC", P, P, L, L, P),
                    ("XSetForeground", I, P, P, L), ("XSetLineAttributes", I, P, P, U, I, I, I),
                    ("XFillRectangle", I, P, L, P, I, I, U, U), ("XFillArc", I, P, L, P, I, I, U, U, I, I),
                    ("XDrawArc", I, P, L, P, I, I, U, U, I, I), ("XFillPolygon", I, P, L, P, P, I, I, I),
                    ("XDrawLines", I, P, L, P, P, I, I), ("XSetErrorHandler", P, P)):
                sig(self.x, name, res, *args)
            sig(self.ext, "XShapeCombineMask", None, P, L, I, I, I, L, I)
            if self.ss:
                sig(self.ss, "XScreenSaverAllocInfo", ptr(XScreenSaverInfo))
                sig(self.ss, "XScreenSaverQueryInfo", I, P, L, ptr(XScreenSaverInfo))
            if self.rr:
                sig(self.rr, "XRRGetMonitors", ptr(XRRMonitorInfo), P, L, I, ptr(I))
                sig(self.rr, "XRRFreeMonitors", None, ptr(XRRMonitorInfo))
            self.d = self.x.XOpenDisplay(None)
            if not self.d:
                raise OSError("no X display")
            self.root = self.x.XDefaultRootWindow(self.d)
            self.info = self.ss.XScreenSaverAllocInfo() if self.ss else None
            # A window can close while we ask about it. X would end the program; carry on instead.
            kind = ctypes.CFUNCTYPE(I, P, P)

            def on_error(display, event):
                return 0 if display == self.d or not self._before else self._before(display, event)
            self._handler = kind(on_error)
            before = self.x.XSetErrorHandler(ctypes.cast(self._handler, P))
            self._before = kind(before) if before else None

        def prop(self, win, name):
            """A window property as a list of numbers."""
            kind, fmt, n, left, data = (ctypes.c_ulong(), ctypes.c_int(), ctypes.c_ulong(), ctypes.c_ulong(),
                                        ctypes.c_void_p())
            atom = self.x.XInternAtom(self.d, name.encode(), 0)
            r = self.x.XGetWindowProperty(self.d, win, atom, 0, 64, 0, 0, ctypes.byref(kind), ctypes.byref(fmt),
                                          ctypes.byref(n), ctypes.byref(left), ctypes.byref(data))
            if r or not data.value:
                return []
            out = list(ctypes.cast(data, ctypes.POINTER(ctypes.c_ulong))[:n.value]) if fmt.value == 32 else []
            self.x.XFree(data)
            return out

        def rect(self, win):
            """(left, top, right, bottom) of a window on the desktop."""
            r, c = ctypes.c_ulong(), ctypes.c_ulong()
            x, y = ctypes.c_int(), ctypes.c_int()
            w, h, b, depth = (ctypes.c_uint() for _ in range(4))
            ref = ctypes.byref
            if not self.x.XGetGeometry(self.d, win, ref(r), ref(x), ref(y), ref(w), ref(h), ref(b), ref(depth)):
                return None
            self.x.XTranslateCoordinates(self.d, win, self.root, 0, 0, ref(x), ref(y), ref(c))
            return x.value, y.value, x.value + w.value, y.value + h.value

        def outermost(self, win):
            """Tk puts a window of its own around ours: find the one that sits on the desktop."""
            for _ in range(6):
                r, parent, kids, n = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.c_void_p(), ctypes.c_uint()
                if not self.x.XQueryTree(self.d, win, ctypes.byref(r), ctypes.byref(parent), ctypes.byref(kids),
                                         ctypes.byref(n)):
                    return None
                if kids.value:
                    self.x.XFree(kids)
                if parent.value in (0, r.value):
                    return win
                win = parent.value
            return None

    try:
        _x = X11()
    except (OSError, AttributeError):
        _x = None

    class WindowShape:
        """Linux has no see-through colour, so the window is cut to the outline of what is drawn on it.
        Clicks outside the outline reach the windows below."""

        def __init__(self, root, canvas, w, h):
            self.tk, self.c, self.w, self.h, self.win = root, canvas, w, h, None
            if _x:
                self.mask = _x.x.XCreatePixmap(_x.d, _x.root, w, h, 1)
                self.gc = _x.x.XCreateGC(_x.d, self.mask, 0, None)

        @staticmethod
        def curve(pts, closed):
            """The points of a smooth Tk line or polygon."""
            n = len(pts)
            if n < 3:
                return pts
            mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            out = [] if closed else [pts[0]]
            for i in range(n) if closed else range(1, n - 1):
                a = mid(pts[i - 1], pts[i]) if closed or i > 1 else pts[0]
                b = mid(pts[i], pts[(i + 1) % n]) if closed or i < n - 2 else pts[-1]
                for k in range(1, 7):
                    u = k / 6
                    out.append(tuple((1 - u) ** 2 * a[q] + 2 * u * (1 - u) * pts[i][q] + u * u * b[q] for q in (0, 1)))
            return out

        def apply(self):
            if not _x:
                return
            if self.win is None:
                self.win = _x.outermost(self.tk.winfo_id())
                if self.win is None:
                    return
            x, d, m, gc, c = _x.x, _x.d, self.mask, self.gc, self.c
            x.XSetForeground(d, gc, 0)
            x.XFillRectangle(d, m, gc, 0, 0, self.w, self.h)
            x.XSetForeground(d, gc, 1)
            for item in c.find_all():
                kind, co = c.type(item), c.coords(item)
                if kind == "text":                  # a small round label behind loose letters
                    x1, y1, x2, y2 = c.bbox(item) or (0, 0, 0, 0)
                    x.XFillArc(d, m, gc, x1 - 2, y1 - 1, x2 - x1 + 4, y2 - y1 + 2, 0, 360 * 64)
                    continue
                fill = c.itemcget(item, "fill")
                edge = fill if kind == "line" else c.itemcget(item, "outline")
                if edge:
                    width = max(1, round(float(c.itemcget(item, "width"))))
                    x.XSetLineAttributes(d, gc, width, 0, 2 if kind == "line" else 1, 1)
                if kind in ("oval", "arc", "rectangle"):
                    x1, y1, x2, y2 = (round(v) for v in co)
                    if kind == "rectangle":
                        x.XFillRectangle(d, m, gc, x1, y1, max(1, x2 - x1), max(1, y2 - y1))
                        continue
                    if kind == "arc":               # eyelids: always inside the eyeball
                        continue
                    if fill:
                        x.XFillArc(d, m, gc, x1, y1, x2 - x1, y2 - y1, 0, 360 * 64)
                    if edge:
                        x.XDrawArc(d, m, gc, x1, y1, x2 - x1, y2 - y1, 0, 360 * 64)
                    continue
                pts = list(zip(co[::2], co[1::2]))
                if c.itemcget(item, "smooth") not in ("0", "", "false"):
                    pts = self.curve(pts, kind == "polygon")
                if kind == "polygon":
                    pts.append(pts[0])
                xy = (XPoint * len(pts))(*[(round(a), round(b)) for a, b in pts])
                if kind == "polygon" and fill:
                    x.XFillPolygon(d, m, gc, xy, len(pts), 0, 0)
                if edge:
                    x.XDrawLines(d, m, gc, xy, len(pts), 0)
            _x.ext.XShapeCombineMask(d, self.win, 0, 0, 0, m, 0)
            x.XSync(d, 0)

    _wayland_idle = [None]

    def _watch_wayland_idle():
        """Under Wayland only the desktop knows when you last typed. GNOME tells; ask it once a second."""
        cmd = ["gdbus", "call", "--session", "--dest", "org.gnome.Mutter.IdleMonitor", "--object-path",
               "/org/gnome/Mutter/IdleMonitor/Core", "--method", "org.gnome.Mutter.IdleMonitor.GetIdletime"]
        while True:
            try:
                out = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
                n = re.search(r"uint64 (\d+)", out.stdout)
                if not n:
                    return                      # not GNOME
                _wayland_idle[0] = int(n.group(1)) / 1000
            except (OSError, subprocess.SubprocessError):
                return
            time.sleep(1)

    if WAYLAND:
        threading.Thread(target=_watch_wayland_idle, daemon=True).start()

    def idle_seconds():
        if _wayland_idle[0] is not None:
            return _wayland_idle[0]
        if _x and _x.info and _x.ss.XScreenSaverQueryInfo(_x.d, _x.root, _x.info):
            return _x.info.contents.idle / 1000
        return 0.0

    def last_input_tick():
        return None

    def monitors(root=None):
        found, n = [], ctypes.c_int(0)
        if _x and _x.rr:
            info = _x.rr.XRRGetMonitors(_x.d, _x.root, 1, ctypes.byref(n))
            for m in info[:n.value] if info and n.value > 0 else []:
                found.append({"full": (m.x, m.y, m.x + m.width, m.y + m.height), "main": bool(m.primary)})
            if info:
                _x.rr.XRRFreeMonitors(info)
        if not found:
            r = (_x and _x.rect(_x.root)) or (0, 0, 1280, 800)
            found = [{"full": r, "main": True}]
        found.sort(key=lambda m: not m["main"])
        found[0]["main"] = True
        area = _x.prop(_x.root, "_NET_WORKAREA")[:4] if _x else []      # one box around all screens
        for m in found:
            l, t, r, b = m["full"]
            if len(area) == 4:
                l, t = max(l, area[0]), max(t, area[1])
                r, b = min(r, area[0] + area[2]), min(b, area[1] + area[3])
            m["work"] = (l, t, r, b) if r - l > 300 and b - t > 300 else m["full"]
        return found

    def work_area(root=None):
        return monitors(root)[0]["work"]

    def screen_is_busy(full):
        """True while the window in front is full screen on the screen `full`."""
        if not _x:
            return False
        top = (_x.prop(_x.root, "_NET_ACTIVE_WINDOW") or [0])[0]
        if not top or _x.x.XInternAtom(_x.d, b"_NET_WM_STATE_FULLSCREEN", 0) not in _x.prop(top, "_NET_WM_STATE"):
            return False
        r = _x.rect(top)
        return bool(r and r[0] <= full[0] + 2 and r[1] <= full[1] + 2 and r[2] >= full[2] - 2 and r[3] >= full[3] - 2)

    def documents_dir():
        try:
            with open(os.path.join(CONFIG_DIR, "user-dirs.dirs"), encoding="utf-8") as f:
                m = re.search(r'^XDG_DOCUMENTS_DIR="(.+)"', f.read(), re.M)
            if m:
                return m.group(1).replace("$HOME", HOME)
        except OSError:
            pass
        return os.path.join(HOME, "Documents")

    def set_startup(on):
        """Add or remove an autostart entry so Eyegor starts when you log in."""
        try:
            if not on:
                if os.path.exists(STARTUP_FILE):
                    os.remove(STARTUP_FILE)
                return True
            cmd = [sys.executable] if FROZEN else [sys.executable, os.path.abspath(__file__)]
            quote = lambda a: '"' + re.sub(r'(["`$\\])', r"\\\1", a).replace("\\", "\\\\").replace("%", "%%") + '"'
            os.makedirs(os.path.dirname(STARTUP_FILE), exist_ok=True)
            with open(STARTUP_FILE, "w", encoding="utf-8") as f:
                f.write("[Desktop Entry]\nType=Application\nName=Eyegor\nComment=Walking-eyeball break buddy\n"
                        f"Exec={' '.join(map(quote, cmd))}\nTerminal=false\n")
            return True
        except OSError:
            return False

else:
    sys.exit("Eyegor runs on Windows, macOS and Linux.")


if not IS_WIN:                                  # Mac and Linux: a lock file, so only one Eyegor runs
    import fcntl

    def already_running():
        global _lock
        os.makedirs(DATA_DIR, exist_ok=True)
        _lock = open(os.path.join(DATA_DIR, "eyegor.lock"), "w")
        try:
            fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return False
        except OSError:
            return True

    def release_instance():
        global _lock
        if globals().get("_lock"):
            _lock.close()
            _lock = None


def startup_enabled():
    return os.path.exists(STARTUP_FILE)


# ================================================================ updates
# Eyegor asks GitHub for the latest release. It sends no personal data, only a
# normal web request with the user agent "Eyegor-updater". Downloads are checked
# against the SHA-256 digest that GitHub publishes for each release file.
REPO = "BabakNSafa/eyegor"
RELEASES_URL = f"https://github.com/{REPO}/releases"
API_LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
ASSET_NAME = "Eyegor-Windows.zip" if IS_WIN else "Eyegor-macOS.zip" if IS_MAC else "Eyegor-Linux.zip"


def parse_version(text):
    return tuple(int(n) for n in re.findall(r"\d+", str(text))[:4])


def _ssl_context():
    import ssl
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def _open_url(url, timeout=20, agent="Eyegor-updater", accept="application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"User-Agent": agent, "Accept": accept})
    return urllib.request.urlopen(req, timeout=timeout, context=_ssl_context())


def fetch_latest_release():
    """Return {version, tag, url, digest, notes, page} for the newest GitHub release."""
    with _open_url(API_LATEST) as r:
        rel = json.load(r)
    asset = next((a for a in rel.get("assets", []) if a.get("name") == ASSET_NAME), {})
    return {"version": rel["tag_name"].lstrip("vV"), "tag": rel["tag_name"],
            "url": asset.get("browser_download_url"), "digest": asset.get("digest") or "",
            "notes": rel.get("body") or "", "page": rel.get("html_url") or RELEASES_URL}


def app_location():
    """The file or bundle that an update replaces (None when running from source)."""
    if not FROZEN:
        return None
    if not IS_MAC:
        return sys.executable
    app = os.path.abspath(os.path.join(os.path.dirname(sys.executable), "..", ".."))
    return app if app.endswith(".app") else None


def download_update(info, workdir):
    """Download the release zip, check its SHA-256 and unpack it. Returns the new app path."""
    if not info.get("url"):
        raise RuntimeError("This release has no download for your computer.")
    algo, _, want = info.get("digest", "").partition(":")
    if algo != "sha256" or len(want) != 64:
        raise RuntimeError("GitHub didn't publish a checksum for this download, so I won't install it.")
    zpath = os.path.join(workdir, ASSET_NAME)
    h = hashlib.sha256()
    with _open_url(info["url"], timeout=120) as r, open(zpath, "wb") as f:
        for chunk in iter(lambda: r.read(1 << 16), b""):
            h.update(chunk)
            f.write(chunk)
    if h.hexdigest().lower() != want.lower():
        raise RuntimeError("The download didn't match GitHub's checksum, so I didn't install it.")
    out = os.path.join(workdir, "new")
    os.makedirs(out, exist_ok=True)
    if IS_MAC:     # ditto keeps the app bundle's links and permissions
        subprocess.run(["ditto", "-x", "-k", zpath, out], check=True, capture_output=True)
        new = os.path.join(out, "Eyegor.app")
    else:
        with zipfile.ZipFile(zpath) as z:
            for name in z.namelist():
                dest = os.path.realpath(os.path.join(out, name))
                if not dest.startswith(os.path.realpath(out) + os.sep):
                    raise RuntimeError("The download looks wrong, so I didn't install it.")
            z.extractall(out)
        new = os.path.join(out, "Eyegor.exe" if IS_WIN else "Eyegor")
    if not os.path.exists(new):
        raise RuntimeError("The download didn't contain Eyegor.")
    if IS_LINUX:
        os.chmod(new, 0o755)                    # unpacking a zip drops the "may run" mark
    return new


def install_update(new, target):
    """Swap the running app for the new one and start it. The old copy is kept as *.old
    until the next start, and put back if anything goes wrong."""
    old = target + ".old"
    if os.path.isdir(old):
        shutil.rmtree(old, ignore_errors=True)
    elif os.path.exists(old):
        os.remove(old)
    os.replace(target, old)                    # Windows allows renaming a running exe
    try:
        if IS_MAC:
            shutil.move(new, target)
        else:
            shutil.copy2(new, target)
    except Exception:
        if os.path.isdir(target):
            shutil.rmtree(target, ignore_errors=True)
        elif os.path.exists(target):
            os.remove(target)
        os.replace(old, target)
        raise
    release_instance()
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")   # new copy unpacks its own files
    if IS_MAC:
        subprocess.Popen(["open", "-n", target, "--args", "--after-update"], env=env)
    elif IS_LINUX:
        subprocess.Popen([target, "--after-update"], cwd=os.path.dirname(target), env=env, start_new_session=True)
    else:
        subprocess.Popen([target, "--after-update"], cwd=os.path.dirname(target), env=env,
                         creationflags=0x00000008 | 0x00000200)   # detached, new process group


def remove_old_copy():
    target = app_location()
    if not target:
        return
    old = target + ".old"
    try:
        if os.path.isdir(old):
            shutil.rmtree(old)
        elif os.path.exists(old):
            os.remove(old)
    except OSError:
        pass


os.makedirs(DATA_DIR, exist_ok=True)
DATA_FILE = os.path.join(DATA_DIR, "eyegor_data.json")

# Research facts live in a JSON file that the daily refresh task adds to.
# New papers are accepted by themselves once PubMed confirms the record and shows no retraction.
SHOW_FILE = os.path.join(DATA_DIR, "eyegor.show")          # written by a second launch: "come back"
LOG_FILE = os.path.join(DATA_DIR, "eyegor_errors.log")
_logged = set()


def log_error(text):
    """Keep errors in a local file. Each one is written once per run, without your home folder's name."""
    text = text.replace(os.path.expanduser("~"), "~")
    if text in _logged or len(_logged) > 50:
        return
    _logged.add(text)
    try:
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 200_000:
            os.replace(LOG_FILE, LOG_FILE + ".old")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')}  Eyegor {VERSION}  {platform.platform()}\n{text}\n")
    except OSError:
        pass


FACTS_DIR = os.path.join(documents_dir(), "Eyegor")
FACTS_FILE = os.path.join(FACTS_DIR, "eyegor_facts.json")
HISTORY_FILE = os.path.join(FACTS_DIR, "eyegor_log.csv")    # one row per day; updates never touch it
DEFAULTS = {
    "water_min": 30,   # active minutes between water reminders
    "walk_min": 50,    # continuous working minutes before a walk reminder
    "break_min": 5,    # this many idle minutes counts as a real break
    "chatter": "normal",   # quiet | normal | chatty
    "research": True,      # share research findings
    "intense_boost": True, # walk reminder comes sooner when working intensely
    "eye_breaks": False,   # 20-20-20 look-away nudges
    "roam": False,         # True = wander the whole desktop, False = stay on the taskbar
    "pinned": False,       # double-click: stay put
    "hide_full": True,     # hide while something is full screen or being presented
    "screen": "stay",      # stay = the screen you put me on | follow = the screen you're using
    "home": None,          # a point on the screen Eyegor lives on (None = main screen)
    "look": "classic",     # see LOOKS ("daily" = a different one each day)
    "outfit": "none",      # see OUTFITS and COSTUMES
    "occasions": True,     # dress up around holidays
    "outfit_day": "",      # you chose an outfit on this day: no costume until tomorrow
    "greeted": "",         # last day with a holiday greeting
    "updates": "ask",      # auto = install by itself | ask = tell me first | off = never check
    "last_update_check": 0,
    "last_paper_check": 0,
    "skip_version": "",
    "settings_v": 2,
    "day": "",
    "water_today": 0,
    "walks_today": 0,
    "log": {},             # {"2026-12-26": [glasses, walks]}, also kept in HISTORY_FILE
}

# ---------------------------------------------------------------- look
W, H = 360, 320
GROUND = H - 6
KEY = "#ff00fe"              # transparent colour
FRAME_MS = 33
BALL = "#fdfdff"
BALL_LINE = "#7d7f99"
VEIN = "#f28ca0"
IRIS = "#3fa7d6"
IRIS_DARK = "#1f6f99"
IRIS_LIGHT = "#8fd3f2"
LID = "#f9cfd6"
LEG = "#5a5a6e"
SHOE = "#ff6b6b"
SHOE_DARK = "#b23b3b"
BLUSH = "#ffb7c5"
INK = "#2d2d2d"
WATER = "#5bc0eb"

# Characters: iris, dark rim, light ring, eyeball, shoes, shoe outline, pupil shape
LOOKS = {
    "classic": ("Classic Eyegor", IRIS, IRIS_DARK, IRIS_LIGHT, BALL, SHOE, SHOE_DARK, "round"),
    "hazel": ("Hazel", "#a9743a", "#6b4423", "#d9b06f", BALL, "#4f9d69", "#2f6b45", "round"),
    "emerald": ("Emerald", "#3fae72", "#1f7048", "#93dfb4", BALL, "#f2a03d", "#a8661b", "round"),
    "violet": ("Violet", "#8d6bd1", "#573a96", "#c7b3f0", BALL, "#3fb5a3", "#227467", "round"),
    "cat": ("Cat eye", "#e3b729", "#94700d", "#f7e08a", BALL, "#444a5c", "#23262f", "slit"),
    "goat": ("Goat eye", "#d9a441", "#8a6118", "#f3d594", BALL, "#8a5a3b", "#573520", "bar"),
    "robot": ("Robot", "#ff5b4d", "#9c241a", "#ffb0a8", "#dfe6ee", "#7c8aa0", "#4d586a", "square"),
    "zombie": ("Up all night", "#b7c94a", "#6f7c20", "#dfe99a", "#f4f1d2", "#7a6f8f", "#4a4259", "small"),
}
OUTFITS = {"none": "Nothing", "glasses": "Glasses", "grad": "Graduation cap", "tophat": "Top hat",
           "party": "Party hat", "bow": "Bow tie", "scarf": "Scarf"}
# Holiday costumes: name, greeting on the day itself
COSTUMES = {
    "newyear": ("New Year", "Happy New Year!"),
    "valentine": ("Valentine's Day", "Happy Valentine's Day! You're a sight for sore eyes."),
    "patrick": ("St. Patrick's Day", "Happy St. Patrick's Day!"),
    "nowruz": ("Nowruz", "Nowruz Mobarak! Happy new year!"),
    "easter": ("Easter", "Happy Easter!"),
    "earth": ("Earth Day", "Happy Earth Day!"),
    "july4": ("Independence Day", "Happy Fourth of July!"),
    "sight": ("World Sight Day", "It's World Sight Day! When was your last eye exam?"),
    "halloween": ("Halloween", "Happy Halloween! Eye see you..."),
    "thanksgiving": ("Thanksgiving", "Happy Thanksgiving! Gobble gobble."),
    "christmas": ("Christmas", "Merry Christmas!"),
}
HATS = ("grad", "tophat", "party", "newyear", "valentine", "patrick", "nowruz", "easter", "earth", "july4",
        "halloween", "christmas")


def easter_sunday(y):
    """Western Easter (the anonymous Gregorian algorithm)."""
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    n = h + k - 7 * m + 114
    return date(y, n // 31, n % 31 + 1)


def occasion(d):
    """(costume, True on the day itself) for the date d, or (None, False)."""
    thursday = lambda month, nth: date(d.year, month, 1 + (3 - date(d.year, month, 1).weekday()) % 7 + 7 * (nth - 1))
    for key, day, before, after in (
            ("newyear", date(d.year, 1, 1), 0, 1), ("newyear", date(d.year + 1, 1, 1), 1, 0),
            ("valentine", date(d.year, 2, 14), 1, 0), ("patrick", date(d.year, 3, 17), 0, 0),
            ("nowruz", date(d.year, 3, 20), 1, 2),          # the spring equinox: March 19, 20 or 21
            ("easter", easter_sunday(d.year), 2, 0), ("earth", date(d.year, 4, 22), 0, 0),
            ("july4", date(d.year, 7, 4), 1, 0), ("sight", thursday(10, 2), 0, 0),
            ("halloween", date(d.year, 10, 31), 6, 0), ("thanksgiving", thursday(11, 4), 3, 0),
            ("christmas", date(d.year, 12, 25), 7, 1)):
        if -before <= (d - day).days <= after:
            return key, d == day
    return None, False
FONT = (UI_FONT, 10)

QUIPS = [
    "I'm a very busy eyeball.",
    "I've got my eye on you.",
    "Don't forget to blink!",
    "Eye see you working hard.",
    "Look at something far away for a bit. Your eyes will thank you.",
    "I'm all eyes.",
    "*hums a tiny song*",
    "Is it snack o'clock?",
    "I believe in you!",
    "Psst... how's your posture?",
    "Blink! Your eyes like breaks too.",
    "Bloop.",
    "I am guarding your taskbar.",
    "Nice work today!",
    "Do you think clouds are soft?",
    "My legs are tiny but mighty.",
    "Wiggle wiggle.",
]
# Seed facts. Each was checked against its PubMed record (title, authors, year, DOI)
# on 2026-12-26. The wording summarises the abstract; the papers were not read in full.
SEED_FACTS = [
    # ---- vision
    {"topic": "eyes", "text": "Blink rate dropped about 5-fold while people used a screen.",
     "cite": "Patel et al., Optom Vis Sci 1991", "doi": "10.1097/00006324-199111000-00010"},
    {"topic": "eyes", "text": "Two weeks of 20-20-20 break reminders reduced digital eye strain and dry eye symptoms.",
     "cite": "Talens-Estarelles et al., Cont Lens Anterior Eye 2023", "doi": "10.1016/j.clae.2022.101744"},
    {"topic": "eyes", "text": "Digital eye strain may affect 50% or more of computer users. Regular screen breaks are one way to manage it.",
     "cite": "Sheppard & Wolffsohn, BMJ Open Ophthalmol 2018", "doi": "10.1136/bmjophth-2018-000146"},
    {"topic": "eyes", "text": "An extra 40 min outdoors each school day lowered new myopia in 6-year-olds over 3 years (30% vs 40%).",
     "cite": "He et al., JAMA 2015", "doi": "10.1001/jama.2015.10803"},
    # ---- water
    {"topic": "water", "text": "Mild dehydration (~1.6% of body mass) increased errors on a visual vigilance task in young men.",
     "cite": "Ganio et al., Br J Nutr 2011", "doi": "10.1017/S0007114511002005"},
    {"topic": "water", "text": "In young women, ~1.4% dehydration lowered mood and concentration and brought on headaches.",
     "cite": "Armstrong et al., J Nutr 2012", "doi": "10.3945/jn.111.142000"},
    # ---- walking and breaks
    {"topic": "walk", "text": "2-min walks every 20 min lowered blood sugar and insulin after a meal, compared with sitting still.",
     "cite": "Dunstan et al., Diabetes Care 2012", "doi": "10.2337/dc11-1931"},
    {"topic": "walk", "text": "Walking boosted creative idea generation, and the boost lingered after sitting back down.",
     "cite": "Oppezzo & Schwartz, J Exp Psychol LMC 2014", "doi": "10.1037/a0036577"},
    {"topic": "walk", "text": "A meta-analysis found micro-breaks boost vigor and reduce fatigue (small effects).",
     "cite": "Albulescu et al., PLoS One 2022", "doi": "10.1371/journal.pone.0272460"},
]
for _f in SEED_FACTS:
    _f.update(status="approved", source="built-in", added="2026-12-26",
              checked="PubMed record matched (title, authors, year, DOI) on 2026-12-26")
TOPIC_NAMES = {"eyes": "Eyes and screens", "water": "Water", "walk": "Walking and breaks"}


def read_facts_file():
    try:
        with open(FACTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("facts"), list):
            return data
    except Exception:
        pass
    return {"version": 1, "last_refresh": None, "facts": []}


def write_facts_file(data):
    os.makedirs(FACTS_DIR, exist_ok=True)
    tmp = FACTS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, FACTS_FILE)


def merge_history(log, today):
    """Combine the counts Eyegor remembers with the log file, and write the file.
    The file wins for past days, so you can correct them there. Rows it can't read are kept as they are."""
    merged, other, old = dict(log), [], None
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, newline="", encoding="utf-8-sig") as f:
            old = f.read()
        for row in list(csv.reader(old.splitlines()))[1:]:
            try:
                day = date.fromisoformat(row[0]).isoformat()
                counts = [int(row[1]), int(row[2])]
            except (ValueError, IndexError):
                if row:
                    other.append(row)
                continue
            if day != today or day not in log:
                merged[day] = counts
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\r\n")
    w.writerow(["date", "glasses_of_water", "walks"])
    w.writerows([d] + merged[d] for d in sorted(merged))
    w.writerows(other)
    if out.getvalue() != old:
        os.makedirs(FACTS_DIR, exist_ok=True)
        with open(HISTORY_FILE + ".tmp", "w", newline="", encoding="utf-8") as f:
            f.write(out.getvalue())
        os.replace(HISTORY_FILE + ".tmp", HISTORY_FILE)
    return merged


def ensure_facts_file():
    data = read_facts_file()
    have = {f.get("doi", "").lower() for f in data["facts"]}
    missing = [dict(f) for f in SEED_FACTS if f["doi"].lower() not in have]
    if missing or not os.path.exists(FACTS_FILE):
        data["facts"] = missing + data["facts"]
        try:
            write_facts_file(data)
        except Exception:
            pass
    return data


# ---------------------------------------------------------------- manual PubMed search
# "Look for new research now" asks PubMed (NCBI E-utilities) for recent trials and reviews. Only the fixed
# search terms below, and the IDs of papers on file, are sent. Eyegor writes no summaries: it
# offers the paper's own title. Every paper on file is re-checked weekly: retracted ones are
# dropped, and corrected or republished ones are replaced by PubMed's current record.
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
SEARCH_TERMS = {
    "eyes": '("digital eye strain"[ti] OR "computer vision syndrome"[ti] OR "20-20-20"[ti] '
            'OR (myopia[ti] AND outdoor[ti]) OR (blink*[ti] AND (screen*[ti] OR computer*[ti] OR digital[ti])))',
    "water": '((hydration[ti] OR dehydration[ti] OR "water intake"[ti] OR "drinking water"[ti]) '
             'AND (cognit*[ti] OR mood[ti] OR attention[ti] OR memory[ti] OR fatigue[ti]) '
             'NOT (arsenic[ti] OR fluorid*[ti] OR lead[ti] OR manganese[ti] OR nitrate*[ti] '
             'OR contamin*[ti] OR pollut*[ti] OR parenteral[ti] OR subcutaneous[ti]))',
    "walk": '("sedentary breaks"[ti] OR "breaking up sitting"[ti] OR "micro-breaks"[ti] OR microbreaks[ti] '
            'OR "interrupting sitting"[ti] '
            'OR ("prolonged sitting"[ti] AND (interrupt*[ti] OR break*[ti])) OR (walking[ti] AND creativ*[ti]))',
}
SEARCH_FILTER = (' AND ("randomized controlled trial"[pt] OR "meta-analysis"[pt] OR "systematic review"[pt]'
                 ' OR randomized[ti] OR randomised[ti] OR "meta-analysis"[ti] OR "systematic review"[ti])'
                 ' AND hasabstract AND english[la] NOT (animals[mh] NOT humans[mh])'
                 ' NOT (mice[ti] OR mouse[ti] OR rats[ti] OR rat[ti])'
                 ' NOT "retracted publication"[pt] NOT preprint[pt]')
SKIP_TYPES = {"retracted publication", "retraction of publication", "expression of concern", "preprint",
              "letter", "editorial", "comment", "case reports", "news", "published erratum",
              "clinical trial protocol"}
MAX_TITLE = 170          # longer titles don't fit the speech bubble, and are skipped rather than cut
PER_TOPIC = 2


def _pubmed(tool, **params):
    params.update(db="pubmed", tool="eyegor")
    url = EUTILS + tool + "?" + urllib.parse.urlencode(params)
    with _open_url(url, timeout=30, agent="Eyegor", accept="*/*") as r:
        return r.read()


def _plain(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def pubmed_record(art):
    """The parts of one PubMed record that Eyegor uses, exactly as PubMed has them today."""
    a = art.find("MedlineCitation/Article")
    if a is None:
        return None
    names = [_plain(x.find("LastName")) or _plain(x.find("CollectiveName"))
             for x in a.findall("AuthorList/Author")]
    names = [n for n in names if n]
    who = (names[0] if len(names) == 1 else " & ".join(names) if len(names) == 2
           else names[0] + " et al." if names else "")
    journal = _plain(a.find("Journal/ISOAbbreviation"))
    y = re.search(r"\d{4}", _plain(a.find("Journal/JournalIssue/PubDate")))
    notes = {}
    for c in art.iter("CommentsCorrections"):
        notes.setdefault(c.get("RefType", ""), []).append((_plain(c.find("PMID")), _plain(c.find("RefSource"))))
    return {
        "pmid": _plain(art.find("MedlineCitation/PMID")),
        "doi": next((_plain(i) for i in art.findall("PubmedData/ArticleIdList/ArticleId")
                     if i.get("IdType") == "doi"), ""),
        "title": _plain(a.find("ArticleTitle")).rstrip("."),
        "cite": f"{who}, {journal} {y.group()}" if who and journal and y else "",
        "types": {_plain(t).lower() for t in a.iter("PublicationType")},
        "notes": notes, "abstract": bool(a.findall("Abstract/AbstractText"))}


def is_retracted(rec):
    return ("RetractionIn" in rec["notes"] or "retracted publication" in rec["types"]
            or rec["title"].lower().startswith("retracted"))


def paper_fields(rec):
    return {"kind": "paper", "text": f'Worth a read: "{rec["title"]}"', "cite": rec["cite"],
            "doi": rec["doi"], "pmid": rec["pmid"],
            "corrections": [src for _, src in rec["notes"].get("ErratumIn", []) if src],
            "checked": "Title, authors, journal, year and DOI copied from the current PubMed record; "
                       "not marked as retracted. Eyegor wrote no summary."}


def parse_pubmed(xml_bytes, topic):
    """Turn search results into findings, skipping any that fail a check."""
    out = []
    for art in ET.fromstring(xml_bytes).iter("PubmedArticle"):
        rec = pubmed_record(art)
        if (not rec or is_retracted(rec) or rec["types"] & SKIP_TYPES or "ExpressionOfConcernIn" in rec["notes"]
                or not (rec["title"] and rec["doi"] and rec["cite"] and rec["abstract"])
                or rec["title"].startswith("[") or "protocol" in rec["title"].lower()
                or len(rec["title"]) > MAX_TITLE):
            continue
        out.append(dict(paper_fields(rec), topic=topic, status="approved", source="manual-search",
                        added=date.today().isoformat()))
    return out


def fetch_records(pmids):
    out, pmids = {}, list(dict.fromkeys(pmids))
    for i in range(0, len(pmids), 100):
        time.sleep(0.4)
        for art in ET.fromstring(_pubmed("efetch.fcgi", id=",".join(pmids[i:i + 100]),
                                         retmode="xml")).iter("PubmedArticle"):
            rec = pubmed_record(art)
            if rec:
                out[rec["pmid"]] = rec
    return out


def check_papers(facts):
    """Look up papers on file. Returns {doi: record}, where record is PubMed's current version
    (following links to republished or updated versions), or {"retracted": True}."""
    nodoi = [f["doi"] for f in facts if not f.get("pmid")]
    pmids = [f["pmid"] for f in facts if f.get("pmid")]
    for i in range(0, len(nodoi), 20):
        time.sleep(0.4)
        term = " OR ".join(f'"{d}"[aid]' for d in nodoi[i:i + 20])
        pmids += json.loads(_pubmed("esearch.fcgi", term=term, retmode="json",
                                    retmax=60))["esearchresult"]["idlist"]
    recs = fetch_records(pmids) if pmids else {}
    by_doi = {r["doi"].lower(): r for r in recs.values() if r["doi"]}

    def newer(rec):
        for kind in ("RepublishedIn", "CorrectedandRepublishedIn", "RetractedandRepublishedIn", "UpdateIn"):
            for pmid, _ in rec["notes"].get(kind, []):
                if pmid:
                    return pmid
        return None

    for _ in range(3):                          # a new version can itself have a newer version
        want = [n for n in map(newer, recs.values()) if n and n not in recs]
        if not want:
            break
        recs.update(fetch_records(want))
    result = {}
    for f in facts:
        rec, seen = by_doi.get(f["doi"].lower()), set()
        if not rec:
            continue                            # not found, or the DOI doesn't match: leave as it is
        while newer(rec) in recs and newer(rec) not in seen:
            seen.add(rec["pmid"])
            nxt = recs[newer(rec)]
            if not (nxt["doi"] and nxt["title"] and nxt["cite"]):
                break
            rec = nxt
        if is_retracted(rec):
            result[f["doi"].lower()] = {"retracted": True}
        elif rec["title"] and rec["cite"] and rec["doi"]:
            result[f["doi"].lower()] = rec
    return result


def apply_checks(data, result):
    """Update the facts file's contents. Returns the papers dropped because of a retraction."""
    dropped, today = [], date.today().isoformat()
    have = {f.get("doi", "").lower() for f in data["facts"]}
    for f in list(data["facts"]):
        rec = result.get(f.get("doi", "").lower())
        if not rec or f.get("status") not in ("approved", "pending"):
            continue
        f["last_checked"] = today
        if rec.get("retracted"):
            f["status"] = "retracted"
            dropped.append(f)
            continue
        new = paper_fields(rec)
        if new["doi"].lower() != f["doi"].lower():      # republished: use the new version instead
            f.update(status="superseded", replaced_by=new["doi"])
            if new["doi"].lower() not in have:
                have.add(new["doi"].lower())
                data["facts"].append(dict(new, topic=f.get("topic"), status="approved", last_checked=today,
                                          source=f.get("source"), added=today))
            continue
        # A one-line summary may rest on something the correction changed, and notices rarely say
        # what that was. So a corrected paper is shown by its current title instead of a summary.
        if f.get("kind") == "paper" or f["status"] == "pending" or new["corrections"]:
            f.update(new, status="approved")
        else:
            f["pmid"] = new["pmid"]
    return dropped


def search_pubmed(topics, known_dois):
    """Newest papers from the last 5 years that aren't in the facts file yet."""
    found, seen = [], {d.lower() for d in known_dois}
    for n, topic in enumerate(topics):
        if n:
            time.sleep(0.5)                     # NCBI allows 3 requests a second
        ids = json.loads(_pubmed("esearch.fcgi", term=SEARCH_TERMS[topic] + SEARCH_FILTER, retmode="json",
                                 retmax=60, sort="pub_date", datetype="pdat",
                                 reldate=5 * 365))["esearchresult"]["idlist"]
        if not ids:
            continue
        time.sleep(0.5)
        new = [f for f in parse_pubmed(_pubmed("efetch.fcgi", id=",".join(ids), retmode="xml"), topic)
               if f["doi"].lower() not in seen][:PER_TOPIC]
        seen.update(f["doi"].lower() for f in new)
        found += new
    return found


CHATTER_GAP = {"quiet": None, "normal": (180, 420), "chatty": (60, 150)}

BOOPS = ["Boop!", "Hehe!", "That tickles!", "Hi hi!", "Eyegor!", "<3", "Again! Again!"]
THROWN = ["Wheee!", "Weeeee!", "I can fly!", "Aaaah!"]
WATER_MSGS = [
    "Sip sip! Time for some water.",
    "Hydration check! Grab a glass of water.",
    "Brains love water. Go get some!",
    "Glug glug o'clock!",
]
WALK_MSGS = [
    "You've been at it for {m} min. Stretch those legs!",
    "{m} minutes straight! Walk time, even 5 minutes helps.",
    "Up you get! Let's take a little walk ({m} min of work).",
]
BEG_MSGS = ["Pleeease?", "I'll keep following you...", "Pretty please?", "Don't make me do the eyes..."]


class Eyegor:
    def __init__(self):
        self.root = tk.Tk()
        r = self.root
        r.title("Eyegor")
        r.overrideredirect(True)
        r.attributes("-topmost", True)
        if IS_MAC:
            bg = "systemTransparent"
            r.attributes("-transparent", True)
        elif IS_LINUX:                          # cut to shape after each drawing, see WindowShape
            bg = "white"
            r.geometry("+-3000+-3000")          # out of sight until the first drawing
        else:
            bg = KEY
            r.attributes("-transparentcolor", KEY)
        r.config(bg=bg)
        self.c = tk.Canvas(r, width=W, height=H, bg=bg, highlightthickness=0, bd=0)
        self.c.pack()
        self.shape = WindowShape(r, self.c, W, H) if IS_LINUX else None

        r.report_callback_exception = lambda *exc: log_error("".join(traceback.format_exception(*exc)))
        self.load()
        self.hidden, self.hide_until, self.clear_checks = False, 0, 0
        self.away_since = None           # when the mouse left Eyegor's screen
        self.use_screen(self.s["home"])

        # body physics (x = centre, y = feet, screen coords)
        self.x = random.uniform(self.left + W / 2, self.right - W / 2)
        self.gy = self.bottom if not self.s["roam"] else random.uniform(self.top + 200, self.bottom)
        self.z = self.gy - self.top - 40          # drop in from the top of the screen
        self.vx, self.vg, self.vz = 0.0, 0.0, 0.0
        self.target = None
        self.pcx, self.pgy = W / 2, GROUND
        self.about_win = None
        self.log_win = None
        self.log_waiting = False
        self.airborne = True
        self.facing = 1
        self.squash = 1.0
        self._click_job = None
        self._dbl = False
        self.dragging = False
        self.press = None

        # animation / behaviour
        self.t = 0
        self.action, self.at, self.adur = "idle", 0, 60
        self.blink_at = 90
        self.bubble, self.bubble_until = "", 0
        self.next_quip = time.time() + random.uniform(120, 300)
        self.last_fact = None
        self.facts_data = ensure_facts_file()
        self.facts_mtime = self.file_mtime()
        self.next_reload = 0
        self.eye_elapsed = 0
        self._menu_vars = []
        self.update_q = queue.Queue()
        self.search_q = queue.Queue()
        self.search_busy = False
        self.update_busy = False
        self.update_info = None          # newest release, when it is newer than this copy
        self.update_manual = False

        # activity tracking
        self.streak = 0          # seconds of continuous work
        self.water_elapsed = 0   # active seconds since last water
        self.on_break = False
        self.asleep = False
        self.samples = deque(maxlen=5 * 60 * 4)   # 5 min of 4 Hz input samples
        self.prev_tick = last_input_tick()
        self.reminder = None     # None | "water" | "walk"
        self.rem_since = 0
        self.snooze_until = 0

        c = self.c
        c.bind("<ButtonPress-1>", self.on_press)
        c.bind("<B1-Motion>", self.on_motion)
        c.bind("<ButtonRelease-1>", self.on_release)
        c.bind("<Double-Button-1>", self.on_double)
        c.bind("<Button-3>", self.on_menu)
        if IS_MAC:
            c.bind("<Button-2>", self.on_menu)
            c.bind("<Control-Button-1>", self.on_menu)

        if self.s.pop("just_updated", None) == VERSION:
            self.say(f"I'm all new: Eyegor {VERSION}! (Right-click > About to see what changed.)", 6)
            self.save()
        else:
            self.say("Hi! I'm Eyegor. I'll keep an eye on you!", 5)
        remove_old_copy()
        self.root.after(60 * 1000, self.update_tick)
        self.root.after(30 * 1000, self.research_tick)
        self.frame()
        self.sample_input()
        self.activity_tick()
        self.keep_on_top()
        if self.s["day"] not in (self.s.get("log") or {}):
            self.restore_today()
        self.log_today()
        self.start("wave", 90)
        self.screen_tick()

    # ------------------------------------------------------------ persistence
    def load(self):
        self.s = dict(DEFAULTS)
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
            self.s.update(saved)
            if self.s.pop("quiet", False):
                self.s["chatter"] = "quiet"
            if saved.get("settings_v", 1) < 2:       # 1.4: taskbar-only is the calmer default
                self.s.update(roam=False, settings_v=2)
        except Exception:
            pass
        self.roll_day()

    def save(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(self.s, f, indent=2)
        except Exception:
            pass

    def roll_day(self):
        today = date.today().isoformat()
        if self.s.get("day") != today:
            self.s.update(day=today, water_today=0, walks_today=0)
            log = self.s.get("log") or {}
            if today in log:                    # the clock went back and forth: carry on counting
                self.s.update(water_today=log[today][0], walks_today=log[today][1])
            self.save()

    def restore_today(self):
        """A new install, or a new folder: pick up today's counts from the log file."""
        try:
            n = merge_history({}, "").get(self.s["day"])
        except (OSError, ValueError, csv.Error):
            return
        if n and not (self.s["water_today"] or self.s["walks_today"]):
            self.s.update(water_today=n[0], walks_today=n[1])

    def log_today(self):
        """Put today's counts in the permanent log."""
        today = self.s["day"]
        log = dict(self.s.get("log") or {})
        if self.s["water_today"] or self.s["walks_today"] or today in log:
            log[today] = [self.s["water_today"], self.s["walks_today"]]
        try:
            log = merge_history(log, today)
            self.log_waiting = False
        except (OSError, ValueError, csv.Error):
            self.log_waiting = True             # e.g. open in Excel: kept here, tried again every minute
        self.s["log"] = log
        self.save()

    # ------------------------------------------------------------ speech
    def say(self, text, secs=4.0):
        self.bubble = text
        self.bubble_until = time.time() + secs

    # ------------------------------------------------------------ activity
    def sample_input(self):
        if IS_WIN:
            tick = last_input_tick()
            self.samples.append(1 if tick != self.prev_tick else 0)
            self.prev_tick = tick
        else:
            self.samples.append(1 if idle_seconds() < 0.3 else 0)
        self.root.after(250, self.sample_input)

    @property
    def intensity(self):
        if len(self.samples) < 240:      # need ~1 min of data
            return 0.0
        return sum(self.samples) / len(self.samples)

    @property
    def intense(self):
        return self.intensity > 0.45

    def activity_tick(self):
        self.roll_day()
        idle = idle_seconds()
        now = time.time()
        brk = self.s["break_min"] * 60

        if idle >= brk:
            if self.streak > 0 or self.reminder == "walk":
                self.on_break = True
            self.streak = 0
            if self.reminder == "walk":
                self.reminder = None
        else:
            if self.on_break:
                self.on_break = False
                self.reminder = None if self.reminder == "walk" else self.reminder
                self.say("Welcome back! Good break!", 5)
                self.start("celebrate", 90)
            self.streak += 1
            self.water_elapsed += 1

        # sleep while you're away for a bit
        if idle > 120 and not self.reminder:
            if not self.asleep:
                self.asleep = True
                self.start("sleep", 10**9)
        elif self.asleep:
            self.asleep = False
            if not self.on_break:
                self.say("!! Oh, you're back!", 3)
            self.start("wake", 30)

        # reminders
        if self.hidden:
            if self.reminder:
                self.rem_since = now            # wait: nobody can see me
        elif self.reminder is None and now >= self.snooze_until and idle < brk:
            boost = 0.75 if (self.intense and self.s["intense_boost"]) else 1.0
            walk_limit = self.s["walk_min"] * 60 * boost
            if self.streak >= walk_limit:
                self.remind("walk")
            elif self.water_elapsed >= self.s["water_min"] * 60:
                self.remind("water")
        elif self.reminder:
            waited = now - self.rem_since
            if waited > 6 * 60:
                self.reminder = None
                self.snooze_until = now + 10 * 60
                self.say("Okay... I'll ask again in 10 minutes.", 5)
                self.start("sad", 90)
            elif waited > 90 and int(waited) % 20 == 0:
                self.say(random.choice(BEG_MSGS) + "\n(click me when done)", 30)

        if now >= self.next_reload:
            self.next_reload = now + 60
            if self.log_waiting:
                self.log_today()
            self.reload_facts()

        # a holiday greeting, once, when you're there to see it
        if (self.s["occasions"] and self.s["greeted"] != self.s["day"] and idle < 60 and not self.reminder
                and not self.asleep and not self.hidden and now > self.bubble_until):
            costume, today = occasion(date.fromisoformat(self.s["day"]))
            self.s["greeted"] = self.s["day"]
            self.save()
            if today:
                self.say(COSTUMES[costume][1], 6)
                self.start("celebrate", 120)

        # 20-20-20 nudge (optional)
        if idle < brk:
            self.eye_elapsed += 1
        if (self.s["eye_breaks"] and self.eye_elapsed >= 20 * 60 and not self.reminder
                and not self.asleep and not self.hidden):
            self.eye_elapsed = 0
            self.say("20-20-20! Look at something about 20 feet away for 20 seconds.", 20)
            self.start("look", 90)

        # random chatter
        gap = CHATTER_GAP.get(self.s["chatter"])
        if (gap and not self.reminder and not self.asleep and not self.hidden
                and now > self.next_quip and now > self.bubble_until):
            r = random.random()
            if self.intense and r < 0.3:
                self.say("Whoa, you're working so hard! Remember to breathe.", 5)
            elif self.s["research"] and r < 0.6:
                self.tell_fact()
            else:
                self.say(random.choice(QUIPS), 4)
            self.next_quip = now + random.uniform(*gap)

        self.root.after(1000, self.activity_tick)

    @property
    def y(self):                      # feet position on screen
        return self.gy - self.z

    def fact_text(self, f):
        return f"{f['text']}\n({f['cite']})"

    def file_mtime(self):
        try:
            return os.path.getmtime(FACTS_FILE)
        except OSError:
            return 0

    def reload_facts(self):
        m = self.file_mtime()
        if m != self.facts_mtime:
            self.facts_mtime = m
            self.facts_data = ensure_facts_file()

    def approved(self, topic=None):
        ok = [f for f in self.facts_data["facts"] if f.get("status") == "approved"
              and f.get("text") and f.get("cite") and f.get("doi")]
        pool = [f for f in ok if topic is None or f.get("topic") == topic]
        return pool or ok or SEED_FACTS

    def forget_last(self):
        """Menu: never show the last paper again."""
        data = read_facts_file()
        for f in data["facts"]:
            if self.last_fact and f.get("doi", "").lower() == self.last_fact["doi"].lower():
                f["status"] = "rejected"
        write_facts_file(data)
        self.facts_data, self.facts_mtime, self.last_fact = data, self.file_mtime(), None
        self.say("Okay, I'll forget that one.", 3)

    def tell_fact(self, topic=None):
        pool = self.approved(topic)
        f = random.choice([x for x in pool if x is not self.last_fact] or pool)
        self.last_fact = f
        if not self.reminder and not self.airborne:
            self.start("read", 330)
        self.say(("" if f.get("kind") == "paper" else "Research says: ") + self.fact_text(f), 12)

    def search_now(self, topic=None):
        """Menu: look for new papers on PubMed, and re-check the ones on file."""
        if self.search_busy:
            self.say("I'm still looking!", 2)
            return
        self.say("Let me look through PubMed...", 20)
        self.start_search([topic] if topic else list(SEARCH_TERMS), manual=True)

    def research_tick(self):
        """Check papers on file once a week, or soon after the daily refresh adds one."""
        self.reload_facts()
        facts = self.facts_data["facts"]
        waiting = any(f.get("status") == "pending" for f in facts)
        gap = 6 * 3600 if waiting else 7 * 86400
        if (self.s["research"] and not self.search_busy
                and time.time() - self.s.get("last_paper_check", 0) > gap):
            self.start_search([], manual=False)
        self.root.after(30 * 60 * 1000, self.research_tick)

    def start_search(self, topics, manual):
        self.search_busy = True
        self.reload_facts()
        facts = [dict(f) for f in self.facts_data["facts"]]

        def work():
            try:
                found = search_pubmed(topics, [f.get("doi", "") for f in facts])
                active = [f for f in facts if f.get("status") in ("approved", "pending") and f.get("doi")]
                self.search_q.put((manual, found, check_papers(active + found)))
            except Exception:
                self.search_q.put((manual, None, None))
        threading.Thread(target=work, daemon=True).start()
        self.root.after(300, self.poll_search)

    def poll_search(self):
        try:
            manual, found, checks = self.search_q.get_nowait()
        except queue.Empty:
            self.root.after(300, self.poll_search)
            return
        self.search_busy = False
        self.s["last_paper_check"] = time.time()
        self.save()
        if found is None:
            if manual:
                self.say("I couldn't reach PubMed. Maybe later?", 4)
            return
        data = read_facts_file()                # re-read: the daily refresh may have written meanwhile
        have = {f.get("doi", "").lower() for f in data["facts"]}
        found = [f for f in found if f["doi"].lower() not in have]
        data["facts"] += found
        dropped = [f for f in apply_checks(data, checks) if f not in found]
        added = sum(f["status"] != "retracted" for f in found)
        if manual:
            data["last_refresh"] = date.today().isoformat()
        try:
            write_facts_file(data)
        except OSError:
            if manual:
                self.say("I found something but couldn't save it.", 4)
            return
        self.facts_data, self.facts_mtime = data, self.file_mtime()
        if self.last_fact and any(f["doi"] == self.last_fact["doi"] for f in dropped):
            self.last_fact = None
        msg = []
        if manual:
            msg.append(f"I added {added} new paper{'s' if added != 1 else ''}!" if added
                       else "Nothing new on PubMed right now.")
        if dropped:
            msg.append(f"I dropped {len(dropped)} retracted paper{'s' if len(dropped) != 1 else ''}.")
        if msg and (manual or not self.reminder):
            self.say("\n".join(msg), 6)

    def open_source(self):
        if self.last_fact:
            import webbrowser
            webbrowser.open("https://doi.org/" + self.last_fact["doi"])

    def remind(self, kind):
        self.reminder = kind
        self.rem_since = time.time()
        if kind == "water":
            msg = random.choice(WATER_MSGS)
        else:
            msg = random.choice(WALK_MSGS).format(m=self.streak // 60)
            if self.intense:
                msg += "\nYou've been going extra hard!"
        if self.s["research"]:
            f = random.choice(self.approved(kind))
            self.last_fact = f
            msg += "\n" + self.fact_text(f)
        self.say(msg + "\n(click me when done)", 90)
        self.start("alert", 10**9)
        self.vz, self.airborne = 9, True

    def ack(self, kind):
        if kind == "water":
            self.water_elapsed = 0
            self.s["water_today"] += 1
            n = self.s["water_today"]
            self.say(f"Yay! Glass #{n} today!", 4)
            self.start("sip", 110)
        else:
            self.streak = 0
            self.water_elapsed = 0 if self.reminder == "walk" else self.water_elapsed
            self.s["walks_today"] += 1
            self.say("Go go go! I'll guard your desk.", 4)
        if self.reminder == kind:
            self.reminder = None
        self.log_today()
        if kind != "water":
            self.start("celebrate", 90)

    def snooze(self, minutes):
        self.reminder = None
        self.snooze_until = time.time() + minutes * 60
        self.say(f"Fine... {minutes} more minutes.", 3)
        self.start("sad", 60)

    # ------------------------------------------------------------ input
    def on_press(self, e):
        self.press = (e.x_root, e.y_root, e.x_root - self.x, e.y_root - self.y)
        self.last_drag = (e.x_root, e.y_root)
        self.drag_v = (0, 0)

    def on_motion(self, e):
        if not self.press:
            return
        px, py, ox, oy = self.press
        if not self.dragging and math.hypot(e.x_root - px, e.y_root - py) > 4:
            self.dragging = True
            self.say("Hey! Put me down!", 2)
        if self.dragging:
            lx, ly = self.last_drag
            self.drag_v = (e.x_root - lx, e.y_root - ly)
            self.last_drag = (e.x_root, e.y_root)
            self.use_screen((e.x_root, e.y_root))       # you can carry Eyegor to another screen
            self.x = e.x_root - ox
            self.gy = min(e.y_root - oy, self.bottom)
            self.z = 0

    def on_release(self, e):
        if self.dragging:
            self.dragging = False
            self.airborne = True
            self.save()
            self.vx = max(-18, min(18, self.drag_v[0]))
            up = max(0, -self.drag_v[1])
            if self.s["roam"]:
                # land where dropped, with a little hop if thrown upward
                self.vz = min(14, 3 + up * 0.6)
                self.vg = max(-8, min(8, self.drag_v[1] * 0.4))
            else:
                # fall back down to the taskbar
                self.z, self.gy = self.bottom - self.gy, self.bottom
                self.vz, self.vg = min(14, up * 0.6), 0
            self.say(random.choice(THROWN), 2)
        elif self._dbl:                 # second release of a double-click
            self._dbl = False
        else:                           # wait a moment in case a second click follows
            self._click_job = self.root.after(260, self.on_click)
        self.press = None

    def on_double(self, e):
        if self._click_job:
            self.root.after_cancel(self._click_job)
            self._click_job = None
        self._dbl = True
        self.set_pinned(True)

    def set_pinned(self, on):
        self.s["pinned"] = on
        self.save()
        self.target = None
        if on:
            self.say("Okay, I'll stay right here!\n(click me once to set me free)", 4)
            self.start("idle", 200)
        else:
            self.say("Free to wander!", 2)
            self.start("boop", 40)

    def on_click(self):
        self._click_job = None
        if self.reminder:
            self.ack(self.reminder)
            return
        if self.s["pinned"]:
            self.set_pinned(False)
            return
        if self.asleep:
            self.say("Mmh... five more minutes...", 3)
            return
        self.say(random.choice(BOOPS), 2)
        self.start("boop", 40)
        if not self.airborne:
            self.vz, self.airborne = 7, True

    def var(self, cls, value):
        v = cls(value=value)
        self._menu_vars.append(v)      # keep tk variables alive while the menu is open
        return v

    def on_menu(self, e):
        self._menu_vars = []
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label=f"Working streak: {self.streak // 60} min", state="disabled")
        m.add_command(label=f"Water today: {self.s['water_today']}    Walks today: {self.s['walks_today']}",
                      state="disabled")
        level = "intense!" if self.intense else "normal"
        m.add_command(label=f"Work intensity: {level} ({self.intensity:.0%})", state="disabled")
        m.add_separator()
        m.add_command(label="I drank water", command=lambda: self.ack("water"))
        m.add_command(label="I took a walk", command=lambda: self.ack("walk"))
        m.add_command(label="My log...", command=self.open_log)

        snooze = tk.Menu(m, tearoff=0)
        for mins, label in ((15, "15 minutes"), (30, "30 minutes"), (60, "1 hour"), (120, "2 hours")):
            snooze.add_command(label=label, command=lambda v=mins: self.snooze(v))
        m.add_cascade(label="Snooze reminders", menu=snooze)
        hide = tk.Menu(m, tearoff=0)
        for mins, label in ((30, "30 minutes"), (60, "1 hour"), (120, "2 hours")):
            hide.add_command(label=label, command=lambda v=mins: self.hide_for(v))
        m.add_cascade(label="Hide for a while", menu=hide)
        m.add_separator()

        sci = tk.Menu(m, tearoff=0)
        for topic, label in (("eyes", "About eyes and screens"), ("water", "About water"),
                             ("walk", "About walking and breaks"), (None, "Surprise me")):
            sci.add_command(label=label, command=lambda t=topic: self.tell_fact(t))
        sci.add_separator()
        look = tk.Menu(sci, tearoff=0)
        for topic, label in ((None, "All topics"), ("eyes", "Eyes and screens"), ("water", "Water"),
                             ("walk", "Walking and breaks")):
            look.add_command(label=label, command=lambda t=topic: self.search_now(t))
        sci.add_cascade(label="Look for new research now (PubMed)", menu=look)
        sci.add_command(label="See all research (About page)", command=self.open_about)
        src = f"Open source: {self.last_fact['cite']}" if self.last_fact else "Open source of the last fact"
        sci.add_command(label=src, command=self.open_source,
                        state="normal" if self.last_fact else "disabled")
        sci.add_command(label="Don't show the last one again", command=self.forget_last,
                        state="normal" if self.last_fact else "disabled")
        m.add_cascade(label="Tell me some research", menu=sci)
        pv = self.var(tk.BooleanVar, self.s["pinned"])
        m.add_checkbutton(label="Stay put (double-click me)", variable=pv,
                          command=lambda: self.set_pinned(pv.get()))
        m.add_command(label="Do something silly!", command=self.do_silly)
        m.add_separator()
        m.add_cascade(label="Settings", menu=self.settings_menu(m))
        if self.update_info:
            m.add_command(label=f"Update to Eyegor {self.update_info['version']}...",
                          command=lambda: self.offer_update(self.update_info))
        m.add_command(label="About Eyegor...", command=self.open_about)
        m.add_command(label="Report a problem...", command=self.report_problem)
        m.add_command(label="Bye Eyegor (quit)", command=self.quit)
        m.tk_popup(e.x_root, e.y_root)

    def settings_menu(self, parent):
        st = tk.Menu(parent, tearoff=0)

        def radio_menu(title, key, choices, fmt):
            sub = tk.Menu(st, tearoff=0)
            v = self.var(tk.IntVar, self.s[key])
            for c in choices:
                sub.add_radiobutton(label=fmt(c), value=c, variable=v,
                                    command=lambda c=c: self.set(key, c, f"{title}: {fmt(c)}"))
            st.add_cascade(label=f"{title}   ({fmt(self.s[key])})", menu=sub)

        radio_menu("Water reminder", "water_min", [15, 20, 30, 45, 60, 90],
                   lambda c: f"every {c} min")
        radio_menu("Walk reminder", "walk_min", [25, 30, 45, 50, 60, 90],
                   lambda c: f"after {c} min of work")
        radio_menu("A break counts after", "break_min", [2, 3, 5, 10, 15],
                   lambda c: f"{c} min away")
        where = tk.Menu(st, tearoff=0)
        rv = self.var(tk.BooleanVar, self.s["roam"])
        where.add_radiobutton(label="Anywhere on the desktop", value=True, variable=rv,
                              command=lambda: self.set("roam", True, "Adventure time!"))
        where.add_radiobutton(label="Only on the taskbar", value=False, variable=rv,
                              command=lambda: self.set("roam", False, "Heading home to the taskbar."))
        st.add_cascade(label="Where I walk   (" + ("anywhere" if self.s["roam"] else "taskbar") + ")",
                       menu=where)
        if len(monitors(self.root)) > 1:
            scr = tk.Menu(st, tearoff=0)
            cv = self.var(tk.StringVar, self.s["screen"])
            scr.add_radiobutton(label="The one you drag me to", value="stay", variable=cv,
                                command=lambda: self.set("screen", "stay", "I'll stay on this screen."))
            scr.add_radiobutton(label="The one you're using", value="follow", variable=cv,
                                command=lambda: self.set("screen", "follow", "I'll come along!"))
            st.add_cascade(label="Which screen", menu=scr)

        def style_menu(title, key, options):
            sub = tk.Menu(st, tearoff=0)
            v = self.var(tk.StringVar, self.s[key])
            for val, label in list(options.items()) + [("daily", "Surprise me every day")]:
                sub.add_radiobutton(label=label, value=val, variable=v,
                                    command=lambda val=val: self.set(key, val, "How do I look?"))
            st.add_cascade(label=title, menu=sub)
        style_menu("My look", "look", {k: v[0] for k, v in LOOKS.items()})
        wear, wv = tk.Menu(st, tearoff=0), self.var(tk.StringVar, self.outfit if self.outfit in COSTUMES
                                                    else self.s["outfit"])
        holiday = tk.Menu(wear, tearoff=0)
        for sub, options in ((wear, list(OUTFITS.items()) + [("daily", "Surprise me every day")]),
                             (holiday, [(k, v[0]) for k, v in COSTUMES.items()])):
            for val, label in options:
                sub.add_radiobutton(label=label, value=val, variable=wv, command=lambda val=val: self.set_outfit(val))
        wear.add_cascade(label="Holiday costumes", menu=holiday)
        st.add_cascade(label="What I wear", menu=wear)
        st.add_separator()

        talk = tk.Menu(st, tearoff=0)
        tv = self.var(tk.StringVar, self.s["chatter"])
        for val, label in (("quiet", "Quiet (reminders only)"), ("normal", "Normal"),
                           ("chatty", "Chatty")):
            talk.add_radiobutton(label=label, value=val, variable=tv,
                                 command=lambda v=val, l=label: self.set("chatter", v, f"Talking: {l}"))
        st.add_cascade(label=f"How much I talk   ({self.s['chatter'].title()})", menu=talk)

        for key, label, msg_on, msg_off in (
                ("occasions", "Dress up for holidays", "I love dressing up!", "No costumes, got it."),
                ("research", "Share research findings", "I'll share research findings!",
                 "Okay, no more research."),
                ("eye_breaks", "20-20-20 eye-break nudges (every 20 min)", "I'll remind you to look far away.",
                 "No more eye-break nudges."),
                ("intense_boost", "Remind me sooner when I work intensely", "I'll watch for intense work.",
                 "Same timing no matter what."),
                *((("hide_full", "Hide during presentations and full screen", "I'll stay out of the way.",
                    "I'll stay where I am, even on top of slides."),) if not IS_MAC else ())):
            v = self.var(tk.BooleanVar, self.s[key])
            st.add_checkbutton(label=label, variable=v,
                               command=lambda k=key, v=v, a=msg_on, b=msg_off:
                               self.set(k, v.get(), a if v.get() else b))
        sv = self.var(tk.BooleanVar, startup_enabled())
        st.add_checkbutton(label="Start Eyegor " + ("with Windows" if IS_WIN else "at login"), variable=sv,
                           command=lambda: self.toggle_startup(sv.get()))
        up = tk.Menu(st, tearoff=0)
        uv = self.var(tk.StringVar, self.s["updates"])
        for val, label in (("auto", "Install updates automatically"),
                           ("ask", "Tell me about updates, I'll decide"),
                           ("off", "Never check (I'll update myself)")):
            up.add_radiobutton(label=label, value=val, variable=uv,
                               command=lambda v=val, l=label: self.set("updates", v, l + "."))
        up.add_separator()
        up.add_command(label="Check for updates now", command=self.check_updates_now)
        up.add_command(label="See all releases and notes", command=lambda: self._open(RELEASES_URL))
        names = {"auto": "automatic", "ask": "ask first", "off": "off"}
        st.add_cascade(label=f"Updates   ({names.get(self.s['updates'], 'ask first')})", menu=up)
        st.add_separator()
        st.add_command(label="Reset today's water and walk counts", command=self.reset_today)
        return st

    # ------------------------------------------------------------ windows
    def _window(self, attr, title, size):
        win = getattr(self, attr)
        if win is not None and win.winfo_exists():
            win.destroy()
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry(size)
        win.configure(bg="white")
        win.attributes("-topmost", True)
        setattr(self, attr, win)
        return win

    def _text(self, win):
        frame = tk.Frame(win, bg="white")
        frame.pack(fill="both", expand=True)
        sb = tk.Scrollbar(frame)
        sb.pack(side="right", fill="y")
        t = tk.Text(frame, wrap="word", bd=0, padx=22, pady=10, bg="white", fg="#333",
                    font=(UI_FONT, 10), yscrollcommand=sb.set, cursor="arrow", spacing1=2, spacing3=2)
        t.pack(side="left", fill="both", expand=True)
        sb.config(command=t.yview)
        t.tag_config("h1", font=(UI_FONT, 20, "bold"), foreground=IRIS_DARK)
        t.tag_config("tag", font=(UI_FONT, 11, "italic"), foreground="#777")
        t.tag_config("h2", font=(UI_FONT, 13, "bold"), foreground=IRIS_DARK, spacing1=14, spacing3=4)
        t.tag_config("h3", font=(UI_FONT, 10, "bold"), foreground="#444", spacing1=8)
        t.tag_config("small", font=(UI_FONT, 9), foreground="#777")
        t.tag_config("cite", font=(UI_FONT, 9), foreground="#555")
        t.tag_config("bullet", lmargin1=8, lmargin2=22)
        t.tag_config("link", foreground="#1f6fd6", underline=True)
        t.tag_bind("link", "<Enter>", lambda e: t.config(cursor="hand2"))
        t.tag_bind("link", "<Leave>", lambda e: t.config(cursor="arrow"))
        self._links = 0
        return t

    def _link(self, t, label, url):
        import webbrowser
        self._links += 1
        tag = f"link{self._links}"
        t.insert("end", label, ("link", tag))
        t.tag_bind(tag, "<Button-1>", lambda e, u=url: webbrowser.open(u))

    def _header(self, win, subtitle):
        hc = tk.Canvas(win, width=520, height=124, bg="#eef7fc", highlightthickness=0)
        hc.pack(fill="x")
        cx, cy = 60, 46
        hc.create_oval(cx - 32, cy - 32, cx + 32, cy + 32, fill=BALL, outline=BALL_LINE, width=3)
        hc.create_oval(cx - 7, cy - 15, cx + 23, cy + 15, fill=IRIS, outline=IRIS_DARK, width=2)
        hc.create_oval(cx + 1, cy - 7, cx + 15, cy + 7, fill=INK, outline="")
        hc.create_oval(cx - 2, cy - 12, cx + 5, cy - 5, fill="white", outline="")
        for k in (-1, 1):
            hc.create_line(cx + k * 9, cy + 32, cx + k * 11, cy + 44, fill=LEG, width=3)
            hc.create_oval(cx + k * 11 - 6, cy + 41, cx + k * 11 + 8, cy + 48, fill=SHOE, outline=SHOE_DARK)
        hc.create_text(112, 32, text="Eyegor", anchor="w", font=(UI_FONT, 22, "bold"), fill=IRIS_DARK)
        hc.create_text(114, 64, text=subtitle, anchor="w", font=(UI_FONT, 10, "italic"), fill="#666")
        hc.create_text(114, 87, text="Made by " + MAKER, anchor="w", font=(UI_FONT, 9, "bold"), fill="#3a7ca5")
        hc.create_text(114, 104, text="AI assistance: " + AI_HELP, anchor="w", font=(UI_FONT, 8), fill="#9aa5ad")
        try:
            if not getattr(self, "_logo", None):
                self._logo = tk.PhotoImage(file=resource("assets", "safa-lab-logo-small.png"))
            hc.bind("<Configure>", lambda e: hc.coords("logo", e.width - 12, 52))
            hc.create_image(588, 52, image=self._logo, anchor="e", tags="logo")
        except Exception:
            pass

    def open_log(self):
        """The last 14 days as bars, plus totals."""
        self.log_today()
        log = self.s["log"]
        k_ = max(1.0, float(self.root.tk.call("tk", "scaling")) / (96 / 72))     # grow with the text
        win = self._window("log_win", "My water and walk log", f"{int(560 * k_)}x{int(375 * k_)}")
        c = tk.Canvas(win, bg="white", highlightthickness=0, width=560 * k_, height=315 * k_)
        c.pack(fill="both", expand=True)
        today = date.fromisoformat(self.s["day"])
        days = [today - timedelta(days=k) for k in range(13, -1, -1)]
        rows = [log.get(d.isoformat(), [0, 0]) for d in days]
        week = [sum(r[k] for r in rows[-7:]) for k in (0, 1)]
        total = [sum(r[k] for r in log.values()) for k in (0, 1)]
        c.create_text(24, 24, anchor="w", text="Last 14 days", font=(UI_FONT, 14, "bold"), fill=IRIS_DARK)
        c.create_rectangle(330, 18, 342, 30, fill=IRIS, outline="")
        c.create_text(348, 24, anchor="w", text="glasses of water", font=(UI_FONT, 10), fill=INK)
        c.create_rectangle(470, 18, 482, 30, fill=SHOE, outline="")
        c.create_text(488, 24, anchor="w", text="walks", font=(UI_FONT, 10), fill=INK)
        top = max(4, max(max(r) for r in rows))
        for i, (d, r) in enumerate(zip(days, rows)):
            x = 28 + i * 36.5
            for k, col in ((0, IRIS), (1, SHOE)):
                h = 170 * r[k] / top
                if r[k]:
                    c.create_rectangle(x + k * 14, 240 - h, x + 12 + k * 14, 240, fill=col, outline="")
                    c.create_text(x + 6 + k * 14, 232 - h, text=str(r[k]), font=(UI_FONT, 8), fill=INK)
            c.create_text(x + 13, 252, text="today" if d == today else f"{d.month}/{d.day}", font=(UI_FONT, 8), fill="#666")
        c.create_line(20, 240, 540, 240, fill="#c9d3dc")
        c.create_text(24, 284, anchor="w", font=(UI_FONT, 10), fill=INK,
                      text=f"Last 7 days: {week[0]} glasses, {week[1]} walks\n"
                           f"Since {min(log, default=self.s['day'])}: {total[0]} glasses, {total[1]} walks")
        c.scale("all", 0, 0, k_, k_)
        tk.Button(win, text="Open the log folder", font=(UI_FONT, 10), command=self.open_log_folder).pack(pady=(0, 12))

    def open_log_folder(self):
        try:
            if IS_WIN:
                os.startfile(FACTS_DIR)
            else:
                subprocess.Popen(["open" if IS_MAC else "xdg-open", FACTS_DIR])
        except OSError:
            self.say("I couldn't open the folder.", 3)

    def open_about(self):
        self.reload_facts()
        win = self._window("about_win", "About Eyegor", "680x720")
        self._header(win, f"Your walking-eyeball break buddy  -  v{VERSION}")
        t = self._text(win)
        s = self.s
        B = lambda txt: t.insert("end", "\u2022  " + txt + "\n", "bullet")

        t.insert("end", "What Eyegor does\n", "h2")
        B(f"Reminds you to drink water every {s['water_min']} minutes of active work.")
        B(f"Reminds you to get up and walk after {s['walk_min']} minutes of non-stop work.")
        B("Notices intense work (almost constant typing or clicking for 5 minutes) and, if you allow it, "
          "asks for a walk sooner (after 75% of the usual time).")
        B(f"Counts {s['break_min']} minutes away from the computer as a real break and welcomes you back.")
        B("Optional 20-20-20 nudges: every 20 minutes, look at something about 20 feet away for 20 seconds.")
        B("Shares short research findings about eyes, water and breaks, with the source.")
        B("Strolls along your taskbar, rests a lot, has the odd silly moment and naps when you're away.")

        t.insert("end", "How to play with Eyegor\n", "h2")
        B("Click: boop! When Eyegor is reminding you, a click means \"done\".")
        B("Double-click: Eyegor stays put (red pin) but still reminds you. Click once to set it free.")
        B("Drag: pick Eyegor up and throw it. It lands where you drop it (or falls to the taskbar "
          "in taskbar-only mode).")
        B("Hiding: " + ("Eyegor disappears during slide shows, full-screen video and games, and saves its "
                       "reminders for afterwards. " if not IS_MAC else "")
          + "Before sharing your screen, use Hide for a while. Start Eyegor again to bring it back.")
        B("Right-click: today's stats, snooze, research, settings and this page.")
        B("Ignore a reminder and after 90 seconds Eyegor follows your cursor with puppy eyes. "
          "After 6 minutes it gives up and asks again 10 minutes later.")

        t.insert("end", "Your settings right now\n", "h2")
        B(f"Water reminder: every {s['water_min']} min   |   Walk reminder: after {s['walk_min']} min")
        B(f"A break counts after: {s['break_min']} min away   |   Talking: {s['chatter']}")
        B("Where I walk: " + ("anywhere on the desktop" if s["roam"] else "only on the taskbar"))
        B("Research findings: " + ("on" if s["research"] else "off") + "   |   20-20-20 nudges: "
          + ("on" if s["eye_breaks"] else "off") + "   |   Start with Windows: "
          + ("on" if startup_enabled() else "off"))
        B(f"Today: {s['water_today']} glasses of water, {s['walks_today']} walks.")

        t.insert("end", "Privacy\n", "h2")
        B("Eyegor only asks the operating system when the keyboard or mouse was last used. "
          "It never sees what you type, which apps you use, or anything on screen.")
        B("Nothing about you is sent anywhere. Eyegor goes online only to check GitHub for a new "
          "version (at most once a day, and never if you set Settings > Updates to \"Never check\"), "
          "to download an update you allow, to look up papers on PubMed (when you search, and about "
          "once a week to check for retractions and corrections, unless you turn research off; only fixed "
          "search terms and paper IDs are sent), and when you click a link, which opens in your browser.")
        B(f"If something goes wrong, the error is saved only on this computer: {LOG_FILE}")
        B(f"Your water and walk log, one row per day, kept when Eyegor updates: {HISTORY_FILE}")
        B(f"Settings: {DATA_FILE}")
        B(f"Research facts: {FACTS_FILE}")

        facts = self.approved()
        t.insert("end", f"The research behind Eyegor ({len(facts)} findings)\n", "h2")
        t.insert("end", "Each reference was checked against its PubMed record (title, authors, year and DOI). "
                 "The built-in findings summarise each paper's abstract; the full papers were not read. Newer "
                 "ones show the paper's own title. Eyegor checks PubMed weekly, drops retracted papers and "
                 "uses the corrected version when there is one.\n", "small")
        for topic, name in TOPIC_NAMES.items():
            group = [f for f in facts if f.get("topic") == topic]
            if not group:
                continue
            t.insert("end", name + "\n", "h3")
            for f in group:
                t.insert("end", "\u2022  " + f["text"] + "\n", "bullet")
                t.insert("end", "     " + f["cite"] + "  ", ("cite", "bullet"))
                self._link(t, "doi:" + f["doi"], "https://doi.org/" + f["doi"])
                t.insert("end", "\n")
                for src in f.get("corrections") or []:
                    t.insert("end", "     Correction published: " + src + "\n", ("cite", "bullet"))
        last = self.facts_data.get("last_refresh") or "not yet"
        t.insert("end", f"\nLast research refresh: {last}.\n", "small")

        t.insert("end", "Good to know\n", "h2")
        B("Eyegor is a friendly nudge, not medical advice. If your eyes or body hurt, see a professional.")
        B("Only one Eyegor runs at a time. To stop it starting at login, untick "
          "Settings > Start Eyegor " + ("with Windows." if IS_WIN else "at login."))
        t.insert("end", "Credits\n", "h2")
        t.insert("end", f"Made by {MAKER}.\n")
        t.insert("end", f"AI assistance: {AI_HELP}, used to write the code and docs and to draft the "
                 "research summaries, which were checked against PubMed. Babak Safa designed, directed "
                 "and tested Eyegor; the AI is a tool, not an author.\n", "small")
        t.insert("end", "License: MIT. The Safa Lab logo is excluded (all rights reserved).\n", "small")
        t.config(state="disabled")

    def set(self, key, value, msg):
        self.s[key] = value
        self.save()
        self.say(msg, 3)

    def reset_today(self):
        self.s.update(water_today=0, walks_today=0)
        self.log_today()
        self.save()
        self.say("Counts reset. Fresh start!", 3)

    def toggle_startup(self, on):
        ok = set_startup(on)
        if on:
            self.say("Yay! I'll be here every time you log in." if ok else "Hmm, I couldn't set that up.", 4)
        else:
            self.say("Okay, I won't start with Windows.", 3)

    # ------------------------------------------------------------ updates
    def _open(self, url):
        import webbrowser
        webbrowser.open(url)

    def update_tick(self):
        """Check GitHub about once a day, unless updates are off."""
        if self.s["updates"] != "off" and time.time() - self.s.get("last_update_check", 0) > 20 * 3600:
            self.start_check(manual=False)
        self.root.after(30 * 60 * 1000, self.update_tick)

    def check_updates_now(self):
        self.say("Let me look for a new version...", 3)
        self.start_check(manual=True)

    def start_check(self, manual):
        if self.update_busy:
            return
        self.update_busy, self.update_manual = True, manual

        def work():
            try:
                self.update_q.put(("checked", fetch_latest_release()))
            except Exception as ex:
                self.update_q.put(("check_failed", str(ex)))
        threading.Thread(target=work, daemon=True).start()
        self.root.after(500, self.poll_updates)

    def poll_updates(self):
        try:
            kind, data = self.update_q.get_nowait()
        except queue.Empty:
            self.root.after(500, self.poll_updates)
            return
        self.update_busy = False
        if kind == "checked":
            self.s["last_update_check"] = time.time()
            self.save()
            newer = parse_version(data["version"]) > parse_version(VERSION)
            self.update_info = data if newer else None
            if not newer:
                if self.update_manual:
                    self.say(f"You have the newest Eyegor ({VERSION}).", 4)
            elif self.update_manual:
                self.offer_update(data)
            elif self.s["updates"] == "auto" and app_location():
                self.auto_install(data)
            elif data["version"] != self.s.get("skip_version"):
                self.say(f"Eyegor {data['version']} is out! Right-click me to update.", 6)
        elif kind == "check_failed":
            if self.update_manual:
                self.say("I couldn't reach GitHub to check. Maybe later?", 4)
        elif kind == "downloaded":
            self.finish_install(*data)
        elif kind == "download_failed":
            self.say(data, 6)

    def offer_update(self, info):
        from tkinter import messagebox
        notes = info["notes"].strip()
        if len(notes) > 900:
            notes = notes[:900].rsplit("\n", 1)[0] + "\n..."
        if not app_location():
            if messagebox.askyesno("Eyegor update",
                                   f"Eyegor {info['version']} is available (you have {VERSION}).\n\n"
                                   "You're running Eyegor from source, so update with git pull. "
                                   "Open the release page?", parent=self.root):
                self._open(info["page"])
            return
        answer = messagebox.askyesnocancel(
            "Eyegor update",
            f"Eyegor {info['version']} is available (you have {VERSION}).\n\n{notes}\n\n"
            "Install it now? Eyegor will restart. Your settings and counts are kept.\n\n"
            "Yes = install now    No = skip this version    Cancel = later",
            parent=self.root)
        if answer:
            self.begin_install(info)
        elif answer is False:
            self.s["skip_version"] = info["version"]
            self.update_info = None
            self.save()
            self.say(f"Okay, I'll skip {info['version']}.", 3)

    def auto_install(self, info):
        # wait for a quiet moment: no reminder showing and you away for 2+ minutes
        if self.reminder or self.hidden or idle_seconds() < 120:
            self.root.after(60 * 1000, lambda: self.auto_install(info))
            return
        self.begin_install(info)

    def begin_install(self, info):
        if self.update_busy:
            return
        self.update_busy = True
        self.say(f"Fetching Eyegor {info['version']}...", 4)

        def work():
            try:
                workdir = tempfile.mkdtemp(prefix="eyegor-update-")
                self.update_q.put(("downloaded", (info, download_update(info, workdir))))
            except Exception as ex:
                msg = str(ex) if isinstance(ex, RuntimeError) else "The download didn't work. Maybe later?"
                self.update_q.put(("download_failed", msg))
        threading.Thread(target=work, daemon=True).start()
        self.root.after(500, self.poll_updates)

    def finish_install(self, info, new):
        try:
            self.s["just_updated"] = info["version"]
            self.save()
            install_update(new, app_location())
        except Exception:
            self.s.pop("just_updated", None)
            self.save()
            self.say("I couldn't replace myself (is the folder read-only?). "
                     "You can download the update from the Releases page.", 6)
            return
        self.say("See you in a second!", 2)
        self.root.after(800, self.root.destroy)

    def quit(self):
        self.save()
        self.say("Bye bye!", 2)
        self.root.after(700, self.root.destroy)

    # ------------------------------------------------------------ screens and hiding
    def use_screen(self, point):
        """Live on the screen that contains `point`, or on the main one if there isn't any."""
        screens = monitors(self.root)
        scr = next((m for m in screens if point and m["full"][0] <= point[0] < m["full"][2]
                    and m["full"][1] <= point[1] < m["full"][3]), None)
        if scr is None and point and getattr(self, "screen", None) in screens:
            return                              # pointer between screens: stay on the current one
        self.screen = scr or screens[0]
        self.left, self.top, self.right, self.bottom = self.screen["work"]
        if scr is None:                         # that screen was unplugged: remember it for later
            return
        full = self.screen["full"]
        self.s["home"] = None if self.screen["main"] else [(full[0] + full[2]) // 2, (full[1] + full[3]) // 2]

    def follow_screen(self):
        """In "follow" mode, move to the screen you've been using for a while."""
        px, py = self.root.winfo_pointerxy()
        l, t, r, b = self.screen["full"]
        if l <= px < r and t <= py < b:
            self.away_since = None
            return
        self.away_since = self.away_since or time.time()
        if (time.time() - self.away_since < 15 or self.s["pinned"] or self.dragging or self.airborne
                or self.hidden or self.asleep):
            return
        self.away_since = None
        before = self.screen
        self.use_screen((px, py))
        if self.screen is before or self.screen["full"] == before["full"]:
            return
        self.x = max(self.left + 60, min(self.right - 60, px))
        self.gy, self.target = self.bottom, None
        self.z, self.vz, self.vx, self.vg, self.airborne = (self.bottom - self.top) * 0.6, 0, 0, 0, True
        self.save()
        if not self.reminder:
            self.say("Wait for me!", 3)

    def screen_tick(self):
        """Once a second: hide during presentations and full-screen apps, come back afterwards."""
        if os.path.exists(SHOW_FILE):           # Eyegor was started again: come back now
            try:
                os.remove(SHOW_FILE)
            except OSError:
                pass
            self.hide_until = 0
        busy = time.time() < self.hide_until or (self.s["hide_full"] and screen_is_busy(self.screen["full"]))
        self.clear_checks = 0 if busy else self.clear_checks + 1
        if busy and not self.hidden and not self.dragging:
            self.hidden = True
            self.root.withdraw()
        elif self.hidden and self.clear_checks >= 2:
            self.hidden = False
            if self.reminder:
                self.rem_since = time.time()
            else:
                self.bubble = ""
            self.root.deiconify()
            self.root.lift()
        if self.s["screen"] == "follow":
            self.follow_screen()
        self.root.after(1000, self.screen_tick)

    def hide_for(self, minutes):
        self.say("Shh, I'm hiding!\nStart Eyegor again to bring me back sooner.", 4)
        self.root.after(3500, lambda: setattr(self, "hide_until", time.time() + minutes * 60))

    def report_problem(self):
        """Open a GitHub issue form with the version filled in. Nothing is sent until you submit it."""
        body = ("**What happened?**\n\n\n**What did you expect?**\n\n\n"
                f"Eyegor {VERSION}, {platform.platform()}\n")
        if os.path.exists(LOG_FILE):
            body += "\n(If you can, paste the last entry of eyegor_errors.log here. Check it for anything private first.)\n"
        self._open(f"https://github.com/{REPO}/issues/new?" + urllib.parse.urlencode({"body": body}))

    def keep_on_top(self):
        if not self.hidden:
            self.root.attributes("-topmost", True)
            self.root.lift()
        self.use_screen(self.s["home"])
        self.root.after(5000, self.keep_on_top)

    # ------------------------------------------------------------ behaviour
    def start(self, action, dur):
        self.action, self.at, self.adur = action, 0, dur

    def do_silly(self):
        self.pick_next(silly_only=True)

    def pick_next(self, silly_only=False):
        pinned = self.s["pinned"]
        if silly_only:
            options = [("jump", 3), ("spin", 3), ("dance", 3), ("sneeze", 2), ("look", 2), ("juggle", 3),
                       ("stretch", 2)]
            if not pinned:
                options += [("trip", 2), ("chase", 2), ("roll", 2), ("skate", 3)]
        elif pinned:                    # staying put: rest and look around in place
            options = [("idle", 80), ("look", 15), ("spin", 3), ("dance", 2), ("juggle", 2),
                       ("stretch", 3)]
        else:                           # calm: mostly resting, short strolls, rare antics
            options = [("idle", 60), ("walk", 20), ("look", 10), ("jump", 3), ("spin", 2),
                       ("dance", 2), ("sneeze", 2), ("trip", 1), ("juggle", 1), ("stretch", 3), ("skate", 1)]
        names, weights = zip(*options)
        a = random.choices(names, weights)[0]
        dur = {"walk": 900, "idle": random.randint(150, 450),
               "jump": 40, "spin": 36, "dance": 150, "trip": 110, "chase": 200,
               "sneeze": 50, "look": 90, "roll": 90, "juggle": 150, "stretch": 100, "skate": 130}[a]
        self.start(a, dur)
        if a == "walk":
            self.target = None
        elif a == "jump":
            self.vz, self.airborne = 10, True
            self.vx = 0 if pinned else self.facing * random.uniform(0, 2)
        elif a == "dance":
            self.say(random.choice(["Dance party!", "*boogie*", "Shake shake!"]), 3)
        elif a == "look":
            self.say(random.choice(["Hmm?", "What was that?", "?"]), 2)

    def bounds(self):
        top = self.top + 110 if self.s["roam"] else self.bottom
        return self.left + 25, self.right - 25, top, self.bottom

    def move_toward(self, tx, ty, speed):
        """Walk toward (tx, ty) on the desktop. True when arrived."""
        if not self.s["roam"]:
            ty = self.bottom
        dx, dy = tx - self.x, ty - self.gy
        d = math.hypot(dx, dy)
        if abs(dx) > 2:
            self.facing = 1 if dx > 0 else -1
        if d <= speed:
            self.x, self.gy = tx, ty
            return True
        self.x += dx / d * speed
        self.gy += dy / d * speed
        return False

    def random_spot(self):
        """A short stroll from where Eyegor is now."""
        x0, x1, y0, y1 = self.bounds()
        dx = random.choice([-1, 1]) * random.uniform(60, 220)
        dy = random.uniform(-120, 120) if self.s["roam"] else 0
        return max(x0, min(x1, self.x + dx)), max(y0, min(y1, self.gy + dy))

    def update_physics(self):
        if self.dragging:
            return
        x0, x1, y0, y1 = self.bounds()
        if self.airborne:
            self.vz -= 0.8
            self.z += self.vz
            self.x += self.vx
            self.gy += self.vg
            if not x0 <= self.x <= x1:
                self.x = max(x0, min(x1, self.x))
                self.vx = -self.vx * 0.6
            if not y0 <= self.gy <= y1:
                self.gy = max(y0, min(y1, self.gy))
                self.vg = -self.vg * 0.6
            if self.z <= 0:
                self.z = 0
                if self.vz < -6:
                    self.squash = max(0.55, 1 + self.vz / 30)
                    self.vz = min(-self.vz * 0.35, 7)
                    self.vx *= 0.7
                    self.vg *= 0.7
                else:
                    self.vz = self.vx = self.vg = 0
                    self.airborne = False
                    if self.action == "jump":
                        self.at = self.adur
        self.squash += (1 - self.squash) * 0.18
        # stay on screen if the taskbar, resolution or roam setting changed
        self.x = max(x0, min(x1, self.x))
        if self.gy > y1:
            self.gy = y1
        elif self.gy < y0 and not self.airborne:
            if self.s["roam"]:
                self.gy = y0
            else:                       # taskbar mode: drop down to it
                self.z, self.gy, self.vz, self.airborne = y0 - self.gy, y0, 0, True

    def update_action(self):
        self.at += 1
        a = self.action
        if self.dragging or self.airborne:
            return
        x0, x1, _, _ = self.bounds()
        px, py = self.root.winfo_pointerxy()

        if self.reminder:
            waited = time.time() - self.rem_since
            if waited > 90:
                self.action = "beg"
                if not self.s["pinned"] and math.hypot(px - self.x, py + 30 - self.gy) > 70:
                    self.move_toward(px, py + 30, 3.2)
            else:
                self.action = "alert"
                if self.at % 45 == 0:
                    self.vz, self.airborne = 6, True
            return

        if a == "walk":
            if self.target is None:
                self.target = self.random_spot()
            if self.move_toward(*self.target, 1.1):
                self.target = None
                self.at = self.adur
        elif a == "chase":
            if math.hypot(px - self.x, py + 30 - self.gy) > 35:
                self.move_toward(px, py + 30, 3.5)
            elif self.at < self.adur - 30:
                self.say("Got you!", 2)
                self.at = self.adur - 30
        elif a == "trip":
            if self.at < 30:
                self.x += self.facing * 2.5
            elif self.at == 30:
                self.squash = 0.5
                self.say("Oof!", 2)
        elif a == "sneeze":
            if self.at == 5:
                self.say("Ah... ah...", 2)
            if self.at == 35:
                self.say("ACHOO!", 2)
                self.vx = 0 if self.s["pinned"] else -self.facing * 5
                self.vz, self.airborne = 6, True
        elif a == "roll":
            self.x += self.facing * 3
            if self.x <= x0 or self.x >= x1:
                self.facing *= -1
        elif a == "skate":
            self.x += self.facing * 3.2
            if self.x <= x0 or self.x >= x1:
                self.facing *= -1
        elif a == "sleep":
            return

        if self.at >= self.adur and a not in ("sleep",):
            self.target = None
            self.pick_next()

    def place(self):
        fx, fy = self.x, self.y
        wx = int(max(self.left, min(self.right - W, fx - W / 2)))
        wy = int(max(self.top, fy - GROUND))
        self.pcx, self.pgy = fx - wx, fy - wy
        self.root.geometry(f"{W}x{H}+{wx}+{wy}")

    # ------------------------------------------------------------ drawing
    def frame(self):
        self.t += 1
        try:
            self.update_physics()
            self.update_action()
            if not self.hidden:
                self.place()
                self.draw()
        except Exception:
            log_error(traceback.format_exc())
        try:
            self.root.after(200 if self.hidden else FRAME_MS, self.frame)
        except tk.TclError:
            pass                                # the window is gone: quitting

    def draw(self):
        c = self.c
        c.delete("all")
        # Tk repaints only the area it thinks the old shapes covered, and it underestimates the
        # eyeball's outline, which left a trail. Re-applying an option repaints the whole canvas.
        c.configure(bg=c["bg"])
        t, a, p = self.t, self.action, self.at
        cx, gy = self.pcx, self.pgy
        sx = sy = 1.0
        bob = 0.0
        tilt = 0.0
        step = 0.0
        eyes, mouth = "open", "smile"
        sy *= 1 + 0.025 * math.sin(t * 0.12)          # breathing

        if a in ("walk", "chase", "beg") and not self.airborne:
            step = math.sin(t * (0.45 if a == "walk" else 0.8))
            bob = abs(step) * 2.5
        if a == "spin":
            sx *= math.cos(p / self.adur * 4 * math.pi)
            eyes = "happy"
        elif a == "dance":
            bob = abs(math.sin(t * 0.3)) * 8
            tilt = math.sin(t * 0.15) * 8
            eyes, mouth = "happy", "open"
        elif a == "celebrate":
            bob = abs(math.sin(t * 0.35)) * 10
            eyes, mouth = "happy", "open"
        elif a == "trip" and p >= 30:
            sy *= 0.55
            sx *= 1.3
            eyes, mouth = "x", "o"
            if p > 80:
                sy, sx = 0.55 + (p - 80) / 30 * 0.45, 1.3 - (p - 80) / 30 * 0.3
                eyes = "open"
        elif a == "sneeze":
            eyes = "squeeze" if p < 35 else "x"
            mouth = "o"
            sy *= 1 + (min(p, 35) / 35) * 0.1
        elif a == "roll":
            tilt = (p * 12) % 360 * self.facing
            eyes = "x" if p % 40 < 20 else "happy"
        elif a == "look":
            eyes = "wide"
            mouth = "o"
        elif a == "sleep":
            eyes, mouth = "sleep", "flat"
            sy *= 0.9 + 0.04 * math.sin(t * 0.07)
        elif a == "wake":
            eyes, mouth = "wide", "o"
        elif a == "boop":
            eyes, mouth = "happy", "open"
        elif a == "sad":
            eyes, mouth = "sad", "flat"
        elif a == "read":
            eyes = "read"
        elif a in ("sip", "wave"):
            eyes = "happy"
        elif a == "juggle":
            eyes = "wide"
            tilt = math.sin(t * 0.25) * 4
        elif a == "stretch":
            k = math.sin(min(1, p / max(1, self.adur)) * math.pi)
            sy *= 1 + 0.22 * k
            sx *= 1 - 0.10 * k
            eyes = "squeeze" if k > 0.6 else "open"
        elif a == "skate" and not self.airborne:
            tilt = self.facing * (6 + math.sin(t * 0.2) * 3)
            bob = 9
        elif a == "alert":
            eyes, mouth = "wide", "open"
        elif a == "beg":
            eyes, mouth = "puppy", "flat"
        if self.dragging:
            eyes, mouth = "wide", "open"
            step = math.sin(t * 1.2)
        if self.blink_at <= t < self.blink_at + 4 and eyes in ("open", "wide", "puppy"):
            eyes = "blink"
        if t >= self.blink_at + 4:
            self.blink_at = t + random.randint(60, 160)

        sy *= self.squash
        sx *= 2 - self.squash

        self.draw_pet(cx, gy - bob, sx, sy, tilt, step, eyes, mouth)
        self.draw_extras(cx, gy - bob, sy)
        hat = 12 if self.outfit in HATS else 0
        self.draw_bubble(cx, gy - bob - 56 * abs(sy) - 42 - hat, gy)
        if self.shape:
            self.shape.apply()

    def rot(self, pts, ox, oy, deg):
        if not deg:
            return pts
        r = math.radians(deg)
        cs, sn = math.cos(r), math.sin(r)
        out = []
        for i in range(0, len(pts), 2):
            x, y = pts[i] - ox, pts[i + 1] - oy
            out += [ox + x * cs - y * sn, oy + x * sn + y * cs]
        return out

    def oval(self, x, y, rx, ry, ox, oy, deg, **kw):
        if not deg:
            return self.c.create_oval(x - rx, y - ry, x + rx, y + ry, **kw)
        pts = []
        for i in range(24):
            th = i / 24 * 2 * math.pi
            pts += [x + rx * math.cos(th), y + ry * math.sin(th)]
        return self.c.create_polygon(self.rot(pts, ox, oy, deg), smooth=True, **kw)

    def _choice(self, key, options):
        """The chosen character or outfit; "daily" picks a different one each day."""
        name = self.s[key]
        if name == "daily":
            return random.Random(f"{key}{self.s['day']}").choice(list(options))
        return name if name in options else next(iter(options))

    @property
    def look(self):
        return LOOKS[self._choice("look", LOOKS)]

    @property
    def outfit(self):
        if self.s["occasions"] and self.s["outfit_day"] != self.s["day"]:
            costume = occasion(date.fromisoformat(self.s["day"]))[0]
            if costume:
                return costume
        if self.s["outfit"] in COSTUMES:
            return self.s["outfit"]
        return self._choice("outfit", OUTFITS)

    def set_outfit(self, name):
        self.s["outfit_day"] = self.s["day"]
        self.set("outfit", name, "How do I look?")

    def draw_outfit(self, cx, by, rx, ry, rot, back):
        c, o, f = self.c, self.outfit, self.facing
        P = lambda *xy: rot([v for i in range(0, len(xy), 2) for v in (cx + xy[i] * rx / 28, by + xy[i + 1])])
        t = -ry                                 # top of the eyeball
        if o == "grad":
            c.create_polygon(*P(-13, t + 7, 13, t + 7, 13, t - 3, -13, t - 3), fill="#2b2f3a", outline="")
            c.create_polygon(*P(-24, t - 4, 0, t - 12, 24, t - 4, 0, t + 3), fill="#3a3f4d", outline="#1c1f27")
            c.create_line(*P(0, t - 5, 18, t - 2, 19, t + 9), fill="#e8b931", width=2)
        elif o == "tophat":
            c.create_polygon(*P(-12, t + 4, 12, t + 4, 14, t - 17, -14, t - 17), fill="#2b2b35", outline="")
            c.create_polygon(*P(-12, t + 2, 12, t + 2, 13, t - 4, -13, t - 4), fill="#c0392b", outline="")
            c.create_line(*P(-21, t + 4, 21, t + 4), fill="#2b2b35", width=4, capstyle="round")
        elif o == "party":
            c.create_polygon(*P(-13, t + 4, 13, t + 4, 0, t - 20), fill="#ff8fb1", outline="#c75a80")
            c.create_line(*P(-9, t - 2, 9, t - 5), fill="#ffe66d", width=3)
            x, y = P(0, t - 20)
            c.create_oval(x - 4, y - 4, x + 4, y + 4, fill="#ffe66d", outline="")
        elif o in COSTUMES:
            self.draw_costume(o, P, t, ry, f, back)
        elif o == "bow":
            y = ry * 0.86
            c.create_polygon(*P(0, y, -13, y - 7, -13, y + 7), fill="#c0392b", outline="#7e1f15")
            c.create_polygon(*P(0, y, 13, y - 7, 13, y + 7), fill="#c0392b", outline="#7e1f15")
            x, yy = P(0, y)
            c.create_oval(x - 3, yy - 3, x + 3, yy + 3, fill="#7e1f15", outline="")
        elif o == "scarf":
            y = ry * 0.78
            c.create_line(*P(-19, y - 2, 0, y + 6, 19, y - 2), fill="#3a7ca5", width=8, smooth=True, capstyle="round")
            c.create_line(*P(-12 * f, y + 3, -17 * f, y + 17), fill="#2c6186", width=7, capstyle="round")
        elif o == "glasses" and not back:
            x, y = P(f * 5, -1)
            w = 17 * rx / 28
            c.create_oval(x - w, y - 17, x + w, y + 17, fill="", outline="#33363f", width=3)
            c.create_line(*P(f * 5 - f * 17, -2, -f * 27, -6), fill="#33363f", width=3)

    def draw_costume(self, o, P, t, ry, f, back):
        c = self.c

        def dot(x, y, r, col, line=""):
            x, y = P(x, y)
            c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline=line)

        def heart(x, y, r, col):
            c.create_polygon(*P(x, y + r, x - r * 1.5, y - r * 0.4, x - r * 0.9, y - r * 1.5, x, y - r * 0.5,
                                x + r * 0.9, y - r * 1.5, x + r * 1.5, y - r * 0.4), fill=col, outline="", smooth=True)

        def star(x, y, r, col):
            pts = []
            for k in range(10):
                q = r if k % 2 == 0 else r * 0.45
                pts += [x + q * math.sin(k * math.pi / 5), y - q * math.cos(k * math.pi / 5)]
            c.create_polygon(*P(*pts), fill=col, outline="")

        if o == "newyear":
            c.create_polygon(*P(-14, t + 4, 14, t + 4, 0, t - 24), fill="#f4c542", outline="#a9821a")
            c.create_line(*P(-10, t - 3, 10, t - 3), fill="#2b2b35", width=3)
            star(0, t - 25, 7, "#fff3b0")
            for k, col in enumerate(("#ff6b6b", "#5bc0eb", "#8d6bd1", "#3fae72", "#ff8fb1", "#f4c542")):
                x = -45 + k * 18
                dot(x, t - 12 + (self.t * 0.6 + k * 23) % 48, 2.5, col)
        elif o == "valentine":
            for s in (-1, 1):
                c.create_line(*P(s * 9, t + 3, s * 14, t - 11), fill="#c0392b", width=2)
                heart(s * 15, t - 14, 6, "#e8415c")
            if not back:
                heart(-f * 14, ry * 0.52, 6, "#e8415c")
        elif o == "patrick":
            c.create_polygon(*P(-13, t + 4, 13, t + 4, 14, t - 17, -14, t - 17), fill="#2e8b57", outline="")
            c.create_polygon(*P(-13, t + 2, 13, t + 2, 13, t - 5, -13, t - 5), fill="#1c4d32", outline="")
            c.create_polygon(*P(-5, t + 2, 5, t + 2, 5, t - 6, -5, t - 6), fill="", outline="#f4c542", width=2)
            c.create_line(*P(-22, t + 4, 22, t + 4), fill="#2e8b57", width=4, capstyle="round")
            for x, y in ((0, -7), (-4, -1), (4, -1)):
                dot(16 + x, t - 12 + y, 4, "#5fd38d")
            c.create_line(*P(16, t - 12, 18, t - 3), fill="#5fd38d", width=2)
        elif o == "nowruz":                     # sabzeh (sprouts with a red ribbon) and a goldfish
            for k in range(-6, 7):
                c.create_line(*P(k * 2.2, t, k * 3.0 + math.sin(self.t * 0.05 + k) * 1.2, t - 20 + abs(k) * 0.8),
                              fill="#4caf50" if k % 2 else "#2f8f3f", width=2.5, capstyle="round")
            c.create_polygon(*P(-16, t - 6, 16, t - 6, 13, t + 5, -13, t + 5), fill="#3a9fbf", outline="#22687f")
            c.create_line(*P(-15, t - 5, 15, t - 5), fill="#d62f3c", width=4)
            c.create_polygon(*P(0, t - 5, -8, t - 10, -8, t), fill="#d62f3c", outline="#8f1c26")
            c.create_polygon(*P(0, t - 5, 8, t - 10, 8, t), fill="#d62f3c", outline="#8f1c26")
            x, y = P(-f * 36, ry * 0.9)
            c.create_oval(x - 13, y - 12, x + 13, y + 12, fill="#d8f0fa", outline="#7d9fb0", width=1.5)
            x += math.sin(self.t * 0.06) * 3
            c.create_polygon(x + 4, y + 1, x + 10, y - 4, x + 10, y + 6, fill="#f0662a", outline="")
            c.create_oval(x - 6, y - 3, x + 5, y + 5, fill="#ff8a3c", outline="")
            c.create_oval(x - 4, y - 1, x - 2, y + 1, fill=INK, outline="")
        elif o == "easter":
            for s in (-1, 1):
                c.create_polygon(*P(s * 5, t + 5, s * 2, t - 16, s * 9, t - 30, s * 17, t - 16, s * 15, t + 6), fill="white",
                                 outline=BALL_LINE, width=2, smooth=True)
                c.create_polygon(*P(s * 8, t + 1, s * 6, t - 13, s * 9, t - 22, s * 13, t - 13, s * 12, t + 1),
                                 fill=BLUSH, outline="", smooth=True)
            x, y = P(-f * 31, ry * 0.95)
            c.create_oval(x - 8, y - 11, x + 8, y + 11, fill="#a98be0", outline="#6d53a3")
            c.create_line(x - 7, y - 2, x - 3, y + 2, x + 1, y - 2, x + 6, y + 2, fill="#ffe66d", width=2)
        elif o == "earth":
            c.create_line(*P(0, t + 2, 0, t - 14), fill="#3c8d4f", width=3, capstyle="round")
            for s in (-1, 1):
                c.create_polygon(*P(0, t - 11, s * 6, t - 23, s * 21, t - 21, s * 14, t - 9), fill="#58b368",
                                 outline="#2f7a40", smooth=True)
        elif o == "july4":
            c.create_polygon(*P(-12, t + 4, 12, t + 4, 14, t - 22, -14, t - 22), fill="white", outline="#888")
            for x in (-9, -1.5, 6):
                c.create_polygon(*P(x, t - 2, x + 4, t - 2, x + 4.4, t - 22, x - 0.4, t - 22), fill="#c8323c", outline="")
            c.create_polygon(*P(-13, t + 4, 13, t + 4, 13, t - 5, -13, t - 5), fill="#2f4b9b", outline="")
            star(0, t - 1, 5, "white")
            c.create_line(*P(-21, t + 4, 21, t + 4), fill="#2f4b9b", width=4, capstyle="round")
        elif o == "sight":
            s = -f
            c.create_line(*P(s * 41, ry * 0.2, s * 41, ry + 14), fill="#8a5a3b", width=3)
            c.create_polygon(*P(s * 41 - 14, -26, s * 41 + 14, -26, s * 41 + 14, 14, s * 41 - 14, 14), fill="white",
                             outline="#555", width=1.5)
            for y, size, text in ((-16, 11, "E"), (-3, 7, "F P"), (7, 5, "T O Z")):
                x, yy = P(s * 41, y)
                c.create_text(x, yy, text=text, font=(UI_FONT, size, "bold"), fill=INK)
        elif o == "halloween":
            c.create_polygon(*P(-13, t + 3, 13, t + 3, 6, t - 14, 12, t - 25, -3, t - 19), fill="#3b2a4d", outline="")
            c.create_polygon(*P(-13, t + 3, 13, t + 3, 11, t - 3, -11, t - 3), fill="#f08a24", outline="")
            c.create_line(*P(-24, t + 5, 24, t + 5), fill="#3b2a4d", width=5, capstyle="round")
            x, y = P(-f * 33, ry * 0.95)
            c.create_line(x, y - 8, x + 2, y - 13, fill="#3c8d4f", width=3)
            for dx in (-6, 6, 0):
                c.create_oval(x + dx - 7, y - 9, x + dx + 7, y + 10, fill="#f08a24", outline="#b8600f")
            for dx in (-5, 5):
                c.create_polygon(x + dx - 3, y - 1, x + dx + 3, y - 1, x + dx, y - 6, fill=INK, outline="")
            c.create_line(x - 6, y + 4, x - 2, y + 6, x + 2, y + 4, x + 6, y + 6, fill=INK, width=2)
        elif o == "thanksgiving":
            for k, col in enumerate(("#8c3b1f", "#d9822b", "#e8b931", "#c8502d", "#e8b931", "#d9822b", "#8c3b1f")):
                a = math.radians(-75 + 25 * k)
                sx_, sy_ = math.sin(a), -math.cos(a)
                pts = []
                for along, side in ((18, 0), (32, -8), (45, -7), (50, 0), (45, 7), (32, 8)):
                    pts += [sx_ * along - sy_ * side, sy_ * along + sx_ * side]
                c.tag_lower(c.create_polygon(*P(*pts), fill=col, outline="#6b3410", smooth=True))
            if not back:
                c.create_polygon(*P(f * 2, ry * 0.5, f * 12, ry * 0.5, f * 8, ry * 0.78), fill="#f4a62a", outline="#a96a10")
                c.create_polygon(*P(f * 3, ry * 0.58, -f * 2, ry * 0.95, f * 6, ry * 0.8), fill="#c8323c", outline="",
                                 smooth=True)
        elif o == "christmas":
            c.create_polygon(*P(-f * 18, t + 5, -f * 13, t - 10, -f * 3, t - 21, f * 9, t - 22, f * 21, t - 13, f * 27, t - 3,
                                f * 21, t - 6, f * 17, t - 5, f * 18, t + 5), fill="#d62f3c", outline="#8f1c26")
            c.create_line(*P(-18, t + 5, 18, t + 5), fill="#c9d3dc", width=9, capstyle="round")
            c.create_line(*P(-18, t + 5, 18, t + 5), fill="white", width=7, capstyle="round")
            dot(f * 27, t - 1, 6, "white", "#c9d3dc")

    def draw_props(self, cx, gy, by, rx, ry):
        """Things Eyegor holds or rides, and the arms that go with them."""
        c, a, t, p, f = self.c, self.action, self.t, self.at, self.facing

        def arm(side, hx, hy):
            sx_, sy_ = cx + side * rx * 0.92, by + 8
            c.create_line(sx_, sy_, (sx_ + hx) / 2 + side * 3, (sy_ + hy) / 2 + 5, hx, hy, fill=LEG, width=3,
                          smooth=True, capstyle="round")
            c.create_oval(hx - 4, hy - 4, hx + 4, hy + 4, fill="white", outline=LEG, width=1.5)
        if a == "read":
            y = by + 28 + math.sin(t * 0.08)
            c.create_polygon(cx - 21, y - 9, cx, y - 5, cx + 21, y - 9, cx + 21, y + 13, cx, y + 17, cx - 21, y + 13,
                             fill="#fffdf3", outline="#8a8f9c", width=1.5)
            c.create_line(cx, y - 5, cx, y + 17, fill="#8a8f9c")
            for k in range(3):
                c.create_line(cx - 17, y - 3 + k * 5, cx - 4, y - 1 + k * 5, fill="#b5bac6")
                c.create_line(cx + 4, y - 1 + k * 5, cx + 17, y - 3 + k * 5, fill="#b5bac6")
            arm(-1, cx - 23, y + 4)
            arm(1, cx + 23, y + 4)
        elif a == "sip":
            x, y, level = cx + f * 36, by + 12, max(0.1, 1 - p / max(1, self.adur))
            c.create_polygon(x - 8, y - 11, x + 8, y - 11, x + 6, y + 11, x - 6, y + 11, fill="#eef8fd", outline="#7d9fb0")
            top = y + 10 - 18 * level
            c.create_polygon(x - 7, top, x + 7, top, x + 6, y + 10, x - 6, y + 10, fill=WATER, outline="")
            c.create_line(x + f * 2, y + 8, x - f * 3, y - 15, x - f * 11, y - 18, fill="#ff6b6b", width=2.5)
            arm(f, x - f * 7, y + 2)
        elif a == "wave":
            swing = math.sin(t * 0.35) * 8
            arm(1, cx + 42 + swing * 0.6, by - 16 - abs(swing) * 0.4)
        elif a == "juggle":
            for k, col in enumerate(("#ff6b6b", "#ffd166", "#5bc0eb")):
                ph = (t * 0.045 + k / 3) % 1
                x, y = cx - 34 + 68 * (ph if int(t * 0.045 + k / 3) % 2 else 1 - ph), by - 8 - 120 * ph * (1 - ph)
                c.create_oval(x - 5, y - 5, x + 5, y + 5, fill=col, outline="#555")
            arm(-1, cx - 36, by + 2 + math.sin(t * 0.28) * 4)
            arm(1, cx + 36, by + 2 - math.sin(t * 0.28) * 4)
        elif a == "stretch":
            up = math.sin(min(1, p / max(1, self.adur)) * math.pi)
            arm(-1, cx - 38 + 10 * up, by + 12 - 46 * up)
            arm(1, cx + 38 - 10 * up, by + 12 - 46 * up)
        elif a == "skate":
            gy -= 9
            c.create_line(cx - 25, gy - 1, cx - 18, gy + 1, cx + 18, gy + 1, cx + 25, gy - 1, fill="#8a5a3b", width=4,
                          capstyle="round")
            for k in (-14, 14):
                c.create_oval(cx + k - 3.5, gy + 2, cx + k + 3.5, gy + 8, fill="#ffd166", outline="#555")

    def draw_pet(self, cx, gy, sx, sy, tilt, step, eyes, mouth):
        c = self.c
        _, IRIS, IRIS_DARK, IRIS_LIGHT, BALL, SHOE, SHOE_DARK, pupil = self.look
        f = self.facing
        back = sx < 0
        rx, ry = 28 * max(abs(sx), 0.08), 28 * sy
        leg = 17
        by = gy - leg - ry
        rot = lambda pts: self.rot(pts, cx, by, tilt)

        # legs with little sneakers
        for side in (-1, 1):
            lift = max(0, step * side) * 5
            hip_x = cx + side * 9 * min(1, abs(sx) + 0.4)
            foot_x = cx + side * 10 + step * side * 7
            foot_y = gy - 4 - lift
            knee_x = (hip_x + foot_x) / 2 + f * 4
            knee_y = (by + ry * 0.85 + foot_y) / 2
            pts = rot([hip_x, by + ry * 0.85, knee_x, knee_y, foot_x, foot_y])
            c.create_line(*pts, fill=LEG, width=3, smooth=True, capstyle="round")
            fx, fy = pts[4], pts[5]
            self.oval(fx + f * 3, fy, 7.5, 4.5, 0, 0, 0, fill=SHOE, outline=SHOE_DARK, width=1.5)
            c.create_line(fx + f * 3 - 6, fy + 3, fx + f * 3 + 6, fy + 3, fill="white", width=1.5)

        # optic nerve peeking out the back while spinning
        if back:
            nx, ny = rot([cx, by])
            c.create_line(nx, ny, nx + 4, ny + 10, fill=VEIN, width=6, capstyle="round")

        # the eyeball
        self.oval(cx, by, rx, ry, cx, by, tilt, fill=BALL, outline=BALL_LINE, width=2.5)
        self.oval(cx - rx * 0.45, by - ry * 0.5, rx * 0.18, ry * 0.12, cx, by, tilt,
                  fill="white", outline="")
        # little veins on the far side
        for ang, ln in ((150, 0.32), (180, 0.38), (208, 0.3)):
            a = math.radians(ang if f > 0 else 180 - ang)
            ex, ey = cx + rx * math.cos(a), by + ry * math.sin(a)
            mx, my = cx + rx * (1 - ln / 2) * math.cos(a), by + ry * (1 - ln / 2) * math.sin(a) + 2
            ix, iy = cx + rx * (1 - ln) * math.cos(a), by + ry * (1 - ln) * math.sin(a)
            c.create_line(*rot([ex, ey, mx, my, ix, iy]), fill=VEIN, width=1.5, smooth=True)
        if back:
            nx, ny = rot([cx, by])
            c.create_oval(nx - 5, ny - 5, nx + 5, ny + 5, fill=VEIN, outline="")
        if back or abs(sx) < 0.3:       # from behind, or edge-on while spinning
            self.draw_outfit(cx, by, rx, ry, rot, back)
            return

        # iris looks toward the cursor
        px, py = self.root.winfo_pointerxy()
        dx, dy = px - self.x, py - (self.y - 45)
        d = math.hypot(dx, dy) or 1
        lx, ly = dx / d * 6, dy / d * 5
        if eyes in ("x", "sleep", "blink", "squeeze"):
            lx, ly = 0, 0
        if eyes == "happy":
            lx, ly = lx * 0.5, -5
        if eyes == "read":
            lx, ly = math.sin(self.t * 0.12) * 5 - f * 4, 3
        ix, iy = rot([cx + (f * 4 + lx) * abs(sx), by + ly])
        ir = 14 if eyes == "puppy" else 13
        irx, iry = ir * abs(sx), ir * sy
        c.create_oval(ix - irx, iy - iry, ix + irx, iy + iry, fill=IRIS, outline=IRIS_DARK, width=2)
        c.create_oval(ix - irx * 0.7, iy - iry * 0.7, ix + irx * 0.7, iy + iry * 0.7,
                      fill="", outline=IRIS_LIGHT, width=1.5)
        if eyes == "x":
            c.create_line(ix - 6, iy - 6, ix + 6, iy + 6, fill=INK, width=3)
            c.create_line(ix - 6, iy + 6, ix + 6, iy - 6, fill=INK, width=3)
        else:
            pr = {"wide": 4, "puppy": 8.5, "sad": 6}.get(eyes, 6)
            pw, ph = {"slit": (0.42, 1.7), "bar": (1.6, 0.6), "small": (0.65, 0.65)}.get(pupil, (1, 1))
            shape = c.create_rectangle if pupil in ("bar", "square") else c.create_oval
            shape(ix - pr * pw * abs(sx), iy - pr * ph * sy, ix + pr * pw * abs(sx), iy + pr * ph * sy,
                  fill=INK, outline="")
            c.create_oval(ix - 6, iy - 7, ix - 1, iy - 2, fill="white", outline="")
            c.create_oval(ix + 3, iy + 2, ix + 6, iy + 5, fill="white", outline="")

        # eyelids (angle of the chord; 90 = open, 0 = half, negative = past the middle)
        top, bot = {"blink": (0, 0), "sleep": (0, 0), "squeeze": (12, 12), "happy": (90, 22),
                    "sad": (35, 90)}.get(eyes, (90, 90))
        box = (cx - rx, by - ry, cx + rx, by + ry)
        if top < 90:
            c.create_arc(*box, start=top - tilt, extent=180 - 2 * top, style="chord",
                         fill=LID, outline=BALL_LINE, width=2)
        if bot < 90:
            c.create_arc(*box, start=180 + bot - tilt, extent=180 - 2 * bot, style="chord",
                         fill=LID, outline=BALL_LINE, width=2)
        if eyes == "sleep":
            for k in (-1, 0, 1):
                lx_ = cx + k * 9
                c.create_line(lx_, by + 1, lx_ + k * 2, by + 6, fill=INK, width=1.5)

        # blush
        for side in (-1, 1):
            bx_, by_ = rot([cx + side * rx * 0.62, by + ry * 0.55])
            c.create_oval(bx_ - 5, by_ - 2.5, bx_ + 5, by_ + 2.5, fill=BLUSH, outline="")

        # a single expressive eyebrow
        bt = by - ry - 7
        self.draw_outfit(cx, by, rx, ry, rot, back)
        self.draw_props(cx, gy, by, rx, ry)
        if eyes in ("wide", "puppy", "sad") and self.outfit not in HATS:
            if eyes == "wide":
                pts = [cx - 13, bt + 1, cx, bt - 5, cx + 13, bt + 1]
            else:
                pts = [cx - 13, bt - 3, cx, bt - 1, cx + 13, bt + 4]
                if f < 0:
                    pts = [cx - 13, bt + 4, cx, bt - 1, cx + 13, bt - 3]
            c.create_line(*rot(pts), fill=INK, width=3, smooth=True, capstyle="round")

    def draw_extras(self, cx, gy, sy):
        c, t, a = self.c, self.t, self.action
        head = gy - 17 - 56 * sy
        if self.s["pinned"]:            # little push-pin: "staying put"
            px_, py_ = cx - 26, head + 2
            c.create_line(px_ + 4, py_ + 4, px_ + 9, py_ + 12, fill="#666", width=2)
            c.create_oval(px_ - 5, py_ - 5, px_ + 6, py_ + 6, fill="#e74c3c", outline="#a93226", width=1.5)
            c.create_oval(px_ - 2, py_ - 3, px_ + 1, py_, fill="#f5b7b1", outline="")
        if a == "sleep":
            for i in range(3):
                ph = (t * 0.5 + i * 25) % 75
                c.create_text(cx + 30 + ph * 0.4, head - ph * 0.5, text="z",
                              font=(UI_FONT, 9 + i * 2, "bold"), fill="#6b7fa8")
        if a in ("dance", "celebrate"):
            sym = "\u266a" if a == "dance" else "\u2665"
            col = "#7a5cff" if a == "dance" else "#ff6b8b"
            for i in range(2):
                ph = (t + i * 30) % 60
                c.create_text(cx + (-40 if i else 40) + math.sin(ph * 0.2) * 5, head + 10 - ph * 0.6,
                              text=sym, font=(SYMBOL_FONT, 13, "bold"), fill=col)
        if self.reminder == "water":
            yy = head + 18 + math.sin(t * 0.2) * 3
            c.create_polygon(cx + 48, yy - 12, cx + 41, yy, cx + 55, yy, fill=WATER, outline="")
            c.create_oval(cx + 41, yy - 6, cx + 55, yy + 7, fill=WATER, outline="")
        elif self.reminder == "walk":
            c.create_text(cx + 48, head + 15 + math.sin(t * 0.3) * 3, text="!",
                          font=(UI_FONT, 18, "bold"), fill="#ff7a3d")
        if self.intense and not self.reminder and a != "sleep":
            yy = head + 8 + (t % 40) * 0.3
            c.create_oval(cx - 34, yy, cx - 28, yy + 8, fill=WATER, outline="")
            c.create_polygon(cx - 34, yy + 3, cx - 31, yy - 4, cx - 28, yy + 3, fill=WATER, outline="")
        if a == "look":
            c.create_text(cx + 32, head - 6, text="?", font=(UI_FONT, 14, "bold"), fill="#555")

    def draw_bubble(self, cx, bottom, feet):
        if not self.bubble or (time.time() > self.bubble_until and not self.reminder):
            return
        c = self.c
        txt = c.create_text(0, 0, text=self.bubble, font=FONT, fill="#333", width=W - 40,
                            justify="center", anchor="n")
        x1, y1, x2, y2 = c.bbox(txt)
        tw, th = x2 - x1 + 20, y2 - y1 + 12
        bx = max(tw / 2 + 3, min(W - tw / 2 - 3, cx))
        below = bottom - th - 12 < 2
        top = feet + 14 if below else bottom - th - 10
        c.coords(txt, bx, top + 6)
        x1, y1, x2, y2 = bx - tw / 2, top, bx + tw / 2, top + th
        tx = max(x1 + 14, min(x2 - 14, cx))
        r = 10
        if below:
            pts = [x1 + r, y1, tx - 7, y1, tx, y1 - 10, tx + 7, y1, x2 - r, y1, x2, y1, x2, y1 + r,
                   x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        else:
            pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
                   x2 - r, y2, tx + 7, y2, tx, y2 + 10, tx - 7, y2,
                   x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        b = c.create_polygon(pts, smooth=True, fill="white", outline="#888", width=1.5)
        c.tag_raise(txt, b)

    def run(self):
        self.root.mainloop()


def wait_for_single_instance(seconds):
    """After an update the old copy may still be closing: wait for it."""
    end = time.time() + seconds
    while already_running():
        release_instance()
        if time.time() > end:
            return False
        time.sleep(0.5)
    return True


def self_test(report):
    """Run the real app for a few seconds with throwaway data and draw everything once.
    GitHub runs this on Windows, a Mac and Linux before each release. Returns the number of failures."""
    global DATA_FILE, FACTS_DIR, FACTS_FILE, HISTORY_FILE, LOG_FILE, SHOW_FILE
    tmp = tempfile.mkdtemp(prefix="eyegor-test-")
    DATA_FILE, LOG_FILE = os.path.join(tmp, "data.json"), os.path.join(tmp, "errors.log")
    FACTS_DIR, SHOW_FILE = os.path.join(tmp, "facts"), os.path.join(tmp, "show")
    FACTS_FILE, HISTORY_FILE = os.path.join(FACTS_DIR, "eyegor_facts.json"), os.path.join(FACTS_DIR, "eyegor_log.csv")
    lines, failed = [f"Eyegor {VERSION} on {platform.platform()}"], 0

    def check(name, fn):
        nonlocal failed
        try:
            result = fn()
            ok = result is not False
        except Exception:
            ok, result = False, traceback.format_exc()
        failed += not ok
        lines.append(f"{'PASS' if ok else 'FAIL'} {name}" + (f": {result}" if not isinstance(result, bool) else ""))

    def web():
        try:
            return f"latest release {fetch_latest_release()['tag']}"
        except urllib.error.HTTPError as ex:    # reached GitHub securely, but over its hourly limit
            return f"reached GitHub, HTTP {ex.code}"

    pet = []
    check("starts", lambda: pet.append(Eyegor()) or True)
    if pet:
        e = pet[0]

        def run(seconds):
            end = time.time() + seconds
            while time.time() < end:
                e.root.update()
                time.sleep(0.01)

        def draw_all():
            n = 0
            for look in LOOKS:
                for outfit in [*OUTFITS, *COSTUMES]:
                    e.s.update(look=look, outfit=outfit, occasions=False)
                    for a in ("idle", "walk", "spin", "dance", "celebrate", "trip", "sneeze", "roll", "look",
                              "sleep", "wake", "boop", "sad", "alert", "beg", "read", "sip", "wave", "juggle",
                              "stretch", "skate"):
                        e.start(a, 100)
                        e.at = 40
                        e.draw()
                        n += 1
            e.s.update(look="classic", outfit="none")
            e.start("idle", 200)
            return f"{n} drawings"

        def hide_and_show():
            e.hide_until = time.time() + 1.5
            run(2.2)
            gone = e.root.state() == "withdrawn"
            run(3.5)
            return gone and e.root.state() == "normal"
        check("runs for 3 seconds", lambda: run(3))
        check("is on screen", lambda: e.root.winfo_viewable() == 1 and f"{e.root.geometry()}, screens {len(monitors(e.root))}")
        check("draws every character, outfit and action", draw_all)
        check("reads idle time", lambda: f"{idle_seconds():.1f} s")
        check("water reminder and done", lambda: (e.remind("water"), run(1), e.ack("water"), e.s["water_today"] == 1)[-1])
        check("hides and comes back", hide_and_show)
        check("menus", lambda: e.settings_menu(e.root) is not None)
        check("About window", lambda: (e.open_about(), run(0.5), bool(e.about_win.winfo_exists()))[-1])
        check("log window and file", lambda: (e.open_log(), run(0.3), os.path.exists(HISTORY_FILE))[-1])
        check("logo", lambda: getattr(e, "_logo", None) is not None)
        check("saves settings", lambda: (e.save(), os.path.exists(DATA_FILE))[-1])
        check("secure connection to GitHub", web)
        check("no errors logged", lambda: not os.path.exists(LOG_FILE) or open(LOG_FILE, encoding="utf-8").read() and False)
        e.root.destroy()
    lines.append(f"{failed} failed")
    with open(report, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    shutil.rmtree(tmp, ignore_errors=True)
    return failed


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(min(1, self_test(sys.argv[sys.argv.index("--self-test") + 1])))
    ok = wait_for_single_instance(20) if "--after-update" in sys.argv else not already_running()
    if ok:
        Eyegor().run()
    else:                                       # already running: ask that one to come out of hiding
        open(SHOW_FILE, "w").close()

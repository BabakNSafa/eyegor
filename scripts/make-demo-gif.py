"""Render a demo GIF of Eyegor without any screen capture.

Eyegor's own draw() code paints onto its Tk canvas (window kept hidden); this script reads
the canvas shapes back and re-draws them with Pillow onto a made-up desktop and taskbar.
Windows only (uses Segoe UI fonts). Usage:
    python scripts/make-demo-gif.py eyegor.pyw <temp folder> docs/images/eyegor-demo.gif
It also writes eyegor-looks.png (all characters and outfits) and eyegor-banner.png (eleven Eyegors for eleven occasions) next to the GIF.
"""
import importlib.util
import math
import os
import random
import sys
import tkinter.font as tkfont

from PIL import Image, ImageDraw, ImageFont

SRC, SCRATCH, OUT = sys.argv[1:4]
random.seed(7)
spec = importlib.util.spec_from_file_location("eg", SRC)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.DATA_FILE = os.path.join(SCRATCH, "gif_data.json")
m.FACTS_DIR = os.path.join(SCRATCH, "giffacts")
m.FACTS_FILE = os.path.join(m.FACTS_DIR, "eyegor_facts.json")
m.set_startup = lambda on: True
m.remove_old_copy = lambda: None
for name in ("frame", "sample_input", "activity_tick", "keep_on_top", "update_tick", "research_tick", "screen_tick"):
    setattr(m.Eyegor, name, lambda self: None)       # we drive everything by hand
m.Eyegor.save = lambda self: None
p = m.Eyegor()
p.root.withdraw()
p.s.update(pinned=False, research=False, occasions=False)
c = p.root.nametowidget(p.c)
SCALE_PT = float(p.root.tk.call("tk", "scaling"))     # pixels per point

# ------------------------------------------------------------------ scene
DW, DH, TASKBAR = 720, 300, 40
SS = 3                                                # supersampling
GROUND_Y = DH - TASKBAR - 2                           # feet stand on the taskbar


def background():
    img = Image.new("RGB", (DW * SS, DH * SS))
    d = ImageDraw.Draw(img)
    top = bot = (222, 239, 251)          # flat sky: no banding in the GIF palette
    for y in range((DH - TASKBAR) * SS):
        k = y / ((DH - TASKBAR) * SS)
        d.line([(0, y), (DW * SS, y)], fill=tuple(int(a + (b - a) * k) for a, b in zip(top, bot)))
    # soft made-up hills, nothing from a real desktop
    d.ellipse([-200 * SS, 170 * SS, 380 * SS, 420 * SS], fill=(196, 226, 205))
    d.ellipse([300 * SS, 185 * SS, 960 * SS, 460 * SS], fill=(183, 218, 194))
    d.rectangle([0, (DH - TASKBAR) * SS, DW * SS, DH * SS], fill=(40, 44, 52))
    return img


BG = background()
FONT_FILES = {("segoe ui", "normal"): "segoeui.ttf", ("segoe ui", "bold"): "segoeuib.ttf",
              ("segoe ui symbol", "normal"): "seguisym.ttf", ("segoe ui symbol", "bold"): "seguisym.ttf"}
_fonts = {}


def pil_font(spec, scale=SS):
    f = tkfont.Font(root=p.root, font=spec)
    a = f.actual()
    size = a["size"]
    px = abs(size) if size < 0 else size * SCALE_PT
    key = (a["family"].lower(), a["weight"], round(px * scale))
    if key not in _fonts:
        fname = FONT_FILES.get((key[0], key[1]), "segoeui.ttf")
        _fonts[key] = ImageFont.truetype(os.path.join(os.environ["WINDIR"], "Fonts", fname), key[2])
    return _fonts[key], f.metrics("ascent"), f.metrics("linespace")


def smooth(pts, closed):
    """Tk-style smoothing: quadratic curves through the midpoints, controlled by the vertices."""
    pts = [(pts[i], pts[i + 1]) for i in range(0, len(pts), 2)]
    if len(pts) < 3:
        return pts
    out = []
    n = len(pts)
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    rng = range(n) if closed else range(1, n - 1)
    if not closed:
        out.append(pts[0])
    for i in rng:
        a = pts[i - 1] if closed or i > 1 else pts[0]
        b = pts[(i + 1) % n] if closed or i < n - 2 else pts[-1]
        s = mid(a, pts[i]) if closed or i > 1 else pts[0]
        e = mid(pts[i], b) if closed or i < n - 2 else pts[-1]
        for k in range(1, 13):
            u = k / 12
            out.append(((1 - u) ** 2 * s[0] + 2 * (1 - u) * u * pts[i][0] + u * u * e[0],
                        (1 - u) ** 2 * s[1] + 2 * (1 - u) * u * pts[i][1] + u * u * e[1]))
    return out


def copy_canvas(img, ox, oy):
    d = ImageDraw.Draw(img)
    T = lambda x, y: ((x + ox) * SS, (y + oy) * SS)
    for item in c.find_all():
        kind = c.type(item)
        co = c.coords(item)
        opt = lambda k: c.itemcget(item, k)
        if kind in ("oval", "rectangle", "arc", "polygon", "line"):
            width = float(opt("width") or 1) * SS
        if kind == "oval":
            x1, y1 = T(co[0], co[1]); x2, y2 = T(co[2], co[3])
            d.ellipse([x1, y1, x2, y2], fill=opt("fill") or None, outline=opt("outline") or None,
                      width=max(1, round(width)) if opt("outline") else 0)
        elif kind == "rectangle":
            d.rectangle([*T(co[0], co[1]), *T(co[2], co[3])], fill=opt("fill") or None)
        elif kind == "arc":
            x1, y1 = T(co[0], co[1]); x2, y2 = T(co[2], co[3])
            st, ex = float(opt("start")), float(opt("extent"))
            d.chord([x1, y1, x2, y2], -(st + ex), -st, fill=opt("fill") or None,
                    outline=opt("outline") or None, width=max(1, round(width)) if opt("outline") else 0)
        elif kind == "polygon":
            pts = smooth(co, True) if opt("smooth") in ("1", "true", "bezier") else \
                [(co[i], co[i + 1]) for i in range(0, len(co), 2)]
            pts = [T(*q) for q in pts]
            if opt("fill"):
                d.polygon(pts, fill=opt("fill"))
            if opt("outline"):
                d.line(pts + [pts[0]], fill=opt("outline"), width=max(1, round(width)), joint="curve")
        elif kind == "line":
            pts = smooth(co, False) if opt("smooth") in ("1", "true", "bezier") else \
                [(co[i], co[i + 1]) for i in range(0, len(co), 2)]
            pts = [T(*q) for q in pts]
            col = opt("fill")
            d.line(pts, fill=col, width=max(1, round(width)), joint="curve")
            if opt("capstyle") == "round":
                r = width / 2
                for q in (pts[0], pts[-1]):
                    d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=col)
        elif kind == "text":
            text = opt("text")
            font, ascent, line = pil_font(opt("font"))
            bx1, by1, bx2, by2 = c.bbox(item)
            tkf = tkfont.Font(root=p.root, font=opt("font"))
            wrap = float(opt("width") or 0)
            lines = []
            for para in text.split("\n"):          # wrap words the way Tk does
                cur = ""
                for word in para.split(" "):
                    trial = (cur + " " + word) if cur else word
                    if wrap and cur and tkf.measure(trial) > wrap:
                        lines.append(cur)
                        cur = word
                    else:
                        cur = trial
                lines.append(cur)
            for k, ln in enumerate(lines):
                w = d.textlength(ln, font=font) / SS
                if opt("justify") == "center":
                    lx = (bx1 + bx2) / 2 - w / 2
                else:
                    lx = bx1
                x, y = T(lx, by1 + ascent + k * line)
                d.text((x, y), ln, font=font, fill=opt("fill"), anchor="ls")


def caption(img, text):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(os.path.join(os.environ["WINDIR"], "Fonts", "segoeuib.ttf"), 15 * SS)
    w = d.textlength(text, font=f)
    x, y = 14 * SS, (DH - TASKBAR + 5) * SS         # on the taskbar, clear of the speech bubble
    d.rounded_rectangle([x, y, x + w + 24 * SS, y + 30 * SS], radius=15 * SS, fill=(255, 255, 255),
                        outline=(63, 167, 214), width=2 * SS)
    d.text((x + 12 * SS, y + 15 * SS), text, font=f, fill=(31, 95, 135), anchor="lm")


def cursor(img, x, y, clicks=0, phase=0.0):
    d = ImageDraw.Draw(img)
    if clicks:
        for k in range(clicks):
            r = (10 + 14 * phase + k * 8) * SS
            d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], outline=(255, 122, 61), width=2 * SS)
    arrow = [(0, 0), (0, 17), (4.5, 13), (8, 20), (10.5, 19), (7, 12.5), (12.5, 12.5)]
    pts = [((x + a) * SS, (y + b) * SS) for a, b in arrow]
    d.polygon(pts, fill="white")
    d.line(pts + [pts[0]], fill="black", width=SS)


# ------------------------------------------------------------------ story
WATER = m.WATER_MSGS[0] + "\n(click me when done)"
frames = []
x, z, vz = 170.0, 0.0, 0.0
p.facing = 1


def shot(cap, mouse=None):
    global z, vz
    if z > 0 or vz:
        vz -= 1.6
        z = max(0.0, z + vz)
        if z == 0:
            vz = 0.0
    p.t += 2
    p.at += 2
    p.pcx, p.pgy = m.W / 2, m.GROUND - z
    p.airborne = z > 0
    p.draw()
    img = BG.copy()
    copy_canvas(img, x - m.W / 2, GROUND_Y - m.GROUND)
    caption(img, cap)
    if mouse:
        cursor(img, *mouse)
    frames.append(img.resize((DW, DH), Image.LANCZOS))


def say(text):
    p.bubble, p.bubble_until = text, 10**12


def act(a):
    p.action, p.at, p.adur = a, 0, 10**9


act("idle"); say("Hi! I'm Eyegor. I'll keep an eye on you!")
for _ in range(28):
    shot("Eyegor lives on your taskbar")
p.bubble = ""; act("walk")
for _ in range(50):
    x += 2.4
    shot("It strolls around and rests a lot")
act("look")
for _ in range(12):
    shot("It strolls around and rests a lot")
p.reminder = "water"; act("alert"); say(WATER); vz = 9.0; z = 0.1
for i in range(66):
    if i % 22 == 0 and i:
        vz, z = 7.0, 0.1
    shot("It reminds you to drink water and walk")
for i in range(10):
    shot("Click Eyegor = done", (x + 6, GROUND_Y - 60, 1, i / 10))
p.reminder = None; act("sip"); p.adur = 72; say("Yay! Glass #1 today!")
for i in range(36):
    shot("Click Eyegor = done", (x + 6, GROUND_Y - 60) if i < 10 else None)
p.bubble = ""; act("idle")
for i in range(10):
    shot("Double-click = stay put", (x + 6, GROUND_Y - 60, 2, i / 10))
p.s["pinned"] = True; say("Okay, I'll stay right here!\n(click me once to set me free)")
for i in range(40):
    shot("Double-click = stay put (red pin)", (x + 6, GROUND_Y - 60) if i < 10 else None)
p.bubble = ""; act("dance")
for _ in range(40):
    shot("...with the odd silly moment")
act("idle")
for i in range(10):
    shot("One click = free again", (x + 6, GROUND_Y - 60, 1, i / 10))
p.s["pinned"] = False; act("boop"); say("Free to wander!")
for i in range(26):
    shot("One click = free again", (x + 6, GROUND_Y - 60) if i < 10 else None)

fact = min(m.SEED_FACTS, key=lambda f: len(f["text"]))
p.s["outfit"] = "glasses"; p.bubble = ""; act("read"); say("Research says: " + fact["text"] + "\n(" + fact["cite"] + ")")
for _ in range(56):
    shot("It reads up on the research")
p.bubble = ""; act("juggle")
for lk, o, name in (("cat", "bow", "Cat eye"), ("robot", "tophat", "Robot"), ("violet", "grad", "Violet")):
    p.s.update(look=lk, outfit=o)
    for _ in range(16):
        shot("8 characters, 6 outfits: " + name)
p.s.update(look="classic", outfit="none")

# ------------------------------------------------------------------ picture of every look
CW, CH = 120, 130
cells = [(k, "none", v[0]) for k, v in m.LOOKS.items()] + \
        [("classic", k, v) for k, v in m.OUTFITS.items() if k != "none"]
COLS = 7
sheet = Image.new("RGB", (CW * COLS * SS, CH * 2 * SS), (222, 239, 251))
label = ImageFont.truetype(os.path.join(os.environ["WINDIR"], "Fonts", "segoeui.ttf"), 12 * SS)
p.bubble, p.reminder, z = "", None, 0
for i, (lk, o, name) in enumerate(cells):
    p.s.update(look=lk, outfit=o)
    act("idle"); p.t, p.facing, p.pcx, p.pgy = 40, 1, m.W / 2, m.GROUND
    p.draw()
    cell = Image.new("RGB", (CW * SS, CH * SS), (222, 239, 251))
    copy_canvas(cell, CW / 2 - m.W / 2, CH - 28 - m.GROUND)
    ImageDraw.Draw(cell).text((CW * SS / 2, (CH - 10) * SS), name, font=label, fill=(31, 95, 135), anchor="mm")
    sheet.paste(cell, ((i % COLS) * CW * SS, (i // COLS) * CH * SS))
sheet.resize((CW * COLS, CH * 2), Image.LANCZOS).save(os.path.join(os.path.dirname(OUT), "eyegor-looks.png"), optimize=True)

# ------------------------------------------------------------------ banner: eleven occasions, January to December
BW, BH, BAR = 1408, 220, 34
PARTY = [("classic", "newyear", "celebrate", 44, 1), ("violet", "valentine", "wave", 40, 1),
       ("emerald", "patrick", "dance", 40, 1), ("violet", "nowruz", "idle", 40, 1), ("hazel", "easter", "boop", 40, 1),
       ("emerald", "earth", "sip", 40, 1), ("classic", "july4", "skate", 40, 1),
       ("violet", "sight", "idle", 40, 1), ("cat", "halloween", "idle", 40, 1),
       ("hazel", "thanksgiving", "idle", 40, 1), ("classic", "christmas", "wave", 40, 1)]
label = ImageFont.truetype(os.path.join(os.environ["WINDIR"], "Fonts", "segoeuib.ttf"), 12 * SS)
banner = Image.new("RGB", (BW * SS, BH * SS), (222, 239, 251))
d = ImageDraw.Draw(banner)
d.ellipse([-260 * SS, 110 * SS, 620 * SS, 420 * SS], fill=(196, 226, 205))
d.ellipse([420 * SS, 125 * SS, 1640 * SS, 460 * SS], fill=(183, 218, 194))
d.rectangle([0, (BH - BAR) * SS, BW * SS, BH * SS], fill=(40, 44, 52))
for i, (lk, o, a, at, face) in enumerate(PARTY):
    p.s.update(look=lk, outfit=o)
    act(a)
    p.t, p.at, p.adur, p.facing, p.blink_at = 40 + at, at, 100, face, 10 ** 6
    p.pcx, p.pgy, p.airborne = m.W / 2, m.GROUND - (14 if a == "celebrate" else 0), a == "celebrate"
    p.draw()
    copy_canvas(banner, (i + 0.5) * BW / len(PARTY) - m.W / 2, BH - BAR - 2 - m.GROUND)
    d.text(((i + 0.5) * BW / len(PARTY) * SS, (BH - BAR / 2) * SS), m.COSTUMES[o][0], font=label, fill=(235, 240, 245), anchor="mm")
banner.resize((BW, BH), Image.LANCZOS).save(os.path.join(os.path.dirname(OUT), "eyegor-banner.png"), optimize=True)

p.root.destroy()
# one shared palette built from many frames, so small coloured bits (pin, hearts) keep their colour
picks = frames[:: max(1, len(frames) // 8)][:8] + [frames[-40], frames[-24], frames[-8]]
sample = Image.new("RGB", (DW, DH * len(picks)))
for k, f in enumerate(picks):
    sample.paste(f, (0, DH * k))
palette = sample.quantize(colors=255, method=Image.Quantize.FASTOCTREE)
pal = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
pal[0].save(OUT, save_all=True, append_images=pal[1:], duration=66, loop=0, optimize=True, disposal=1)
print(len(frames), "frames,", round(os.path.getsize(OUT) / 1e6, 2), "MB")

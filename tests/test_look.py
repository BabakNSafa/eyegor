"""Is Eyegor really drawn, with a see-through background? Compares the screen with and without it."""
import sys
import time
from common import check, finish, m, new_pet

try:
    from PIL import ImageGrab
except ImportError:
    print("NOTE skipped: needs Pillow")
    sys.exit(0)
p = new_pet()


def run(seconds):
    end = time.time() + seconds
    while time.time() < end:
        p.root.update()
        time.sleep(0.005)


run(3)
p.start("idle", 10 ** 6)
p.bubble = ""
run(0.5)
x, y = p.root.winfo_rootx(), p.root.winfo_rooty()
wide = p.root.winfo_screenwidth()


def grab():
    im = ImageGrab.grab().convert("RGB")
    k = im.width / wide                         # Retina screens have more pixels than points
    return im, k


shown, k = grab()
p.root.withdraw(); run(0.7)
empty, _ = grab()
p.root.deiconify(); run(0.3)
cx, cy = int((x + p.pcx) * k), int((y + p.pgy - 45) * k)
diff = lambda a, b: sum(abs(i - j) for i, j in zip(a, b)) > 40
body = [(cx + int(dx * k), cy + int(dy * k)) for dx in range(-20, 21, 5) for dy in range(-20, 21, 5)]
corner = [(int((x + dx) * k), int((y + dy) * k)) for dx in (6, 20, m.W - 20) for dy in (6, 40, 80)]
inside = lambda pts: [q for q in pts if 0 <= q[0] < shown.width and 0 <= q[1] < shown.height]
seen = [diff(shown.getpixel(q), empty.getpixel(q)) for q in inside(body)]
back = [diff(shown.getpixel(q), empty.getpixel(q)) for q in inside(corner)]
colours = {shown.getpixel(q) for q in inside(body)}
print(f"NOTE body pixels drawn {sum(seen)}/{len(seen)}, {len(colours)} colours; background pixels changed {sum(back)}/{len(back)}")
check("Eyegor is visible", sum(seen) >= 0.5 * len(seen) and len(colours) >= 3)
check("background is see-through", sum(back) <= 0.25 * len(back))
p.root.destroy()
finish()

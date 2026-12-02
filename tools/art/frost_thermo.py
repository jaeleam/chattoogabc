"""Free UI pieces for the cold system.

  frost_overlay.png  1920x1080 RGBA: frost crystals in from the screen edges,
                     heaviest in the corners, centre clear.
  frost_reach.png    1920x1080 greyscale: how early each pixel frosts (255 =
                     first, at the edges). Shader: show overlay where
                     reach/255 > 1 - cold, with a soft 0.08 edge.
  thermometer.png    the HUD meter channel stood on end, with a faded
                     cold-to-warm scale painted into the channel.
  thermo_marker.png  gold notch the build slides up and down the scale.

usage: python3 frost_thermo.py KIT_DIR
"""
import sys, os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

kit = sys.argv[1]
hud = os.path.join(kit, 'hud')
rng = random.Random(7)
np.random.seed(7)
W, H = 1920, 1080
S = 2  # supersample


def value_noise(w, h, cell, seed):
    r = np.random.RandomState(seed)
    gw, gh = w // cell + 2, h // cell + 2
    g = r.rand(gh, gw)
    img = Image.fromarray((g * 255).astype(np.uint8)).resize((gw * cell, gh * cell), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32)[:h, :w] / 255.0


# ---- reach map: distance from edge, corners pushed, warped by noise
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
dx = np.minimum(xx, W - 1 - xx) / (W / 2)
dy = np.minimum(yy, H - 1 - yy) / (H / 2)
edge = np.minimum(dx * 1.25, dy)              # 0 at the edge, ~1 at centre
corner = np.sqrt(dx * dx + dy * dy)           # small in corners
base = np.minimum(edge * 1.35, corner * 0.62)
noise = 0.6 * value_noise(W, H, 180, 1) + 0.3 * value_noise(W, H, 60, 2) + 0.1 * value_noise(W, H, 15, 3)
reach = np.clip(1.0 - (base + (noise - 0.5) * 0.35) / 0.72, 0, 1)
Image.fromarray((reach * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)).save(os.path.join(hud, 'frost_reach.png'))

# ---- crystals: branching dendrites grown inward from the edges
lines = Image.new('L', (W * S, H * S), 0)
dr = ImageDraw.Draw(lines)


def grow(x, y, ang, length, width, depth):
    """Fern-like dendrite: a main spine with short side feathers on both sides."""
    step = 4
    n = int(length / step)
    for i in range(n):
        ang += rng.gauss(0, 0.035)
        nx, ny = x + math.cos(ang) * step, y + math.sin(ang) * step
        if not (0 <= nx < W and 0 <= ny < H):
            return
        r = reach[int(ny), int(nx)]
        if r < 0.15:
            return
        taper = 1 - i / max(n, 1)
        a = int(255 * min(1.0, 0.25 + 0.6 * r) * (0.5 + 0.5 * taper))
        dr.line([(x * S, y * S), (nx * S, ny * S)], fill=a, width=max(1, round(width * S * (0.4 + 0.6 * taper))))
        x, y = nx, ny
        if depth > 0 and i % 3 == 2:
            f = (length - i * step) * (0.18 if depth == 1 else 0.3) * rng.uniform(0.6, 1.1)
            if f > 6:
                for side in (-1, 1):
                    if rng.random() < 0.85:
                        grow(x, y, ang + side * math.radians(60 + rng.gauss(0, 5)), f, width * 0.55, depth - 1)


roots = []
corners = [(0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)]
for _ in range(300):
    if rng.random() < 0.6:                       # most crystals start near a corner
        cx, cy = rng.choice(corners)
        if rng.random() < 0.5:
            x, y = abs(cx - rng.expovariate(1 / 260)), cy
        else:
            x, y = cx, abs(cy - rng.expovariate(1 / 200))
        x, y = min(max(x, 0), W - 1), min(max(y, 0), H - 1)
    else:
        e = rng.random()
        x, y = (rng.uniform(0, W), 0) if e < 0.25 else (rng.uniform(0, W), H - 1) if e < 0.5 else \
               (0, rng.uniform(0, H)) if e < 0.75 else (W - 1, rng.uniform(0, H))
    a = math.atan2(H / 2 - y, W / 2 - x)
    roots.append((x, y, a + rng.gauss(0, 0.6)))
for x, y, a in roots:
    grow(x, y, a, rng.uniform(80, 340), rng.uniform(2.0, 3.4), 2)

lines = lines.resize((W, H), Image.LANCZOS)
L = np.asarray(lines, dtype=np.float32) / 255.0
glow = np.asarray(lines.filter(ImageFilter.GaussianBlur(3)), dtype=np.float32) / 255.0
speck = (value_noise(W, H, 3, 9) > 0.78).astype(np.float32) * value_noise(W, H, 40, 10)
haze = np.clip(reach * 1.4 - 0.3, 0, 1) ** 1.3 * (0.75 + 0.5 * value_noise(W, H, 90, 11))

alpha = np.clip(L * 0.95 + glow * 0.55 + speck * reach * 0.4 + haze * 0.62, 0, 1) * np.clip(reach * 2.2, 0, 1)
rgb = np.zeros((H, W, 3), np.float32)
tint = np.array([214, 232, 248], np.float32)
white = np.array([250, 253, 255], np.float32)
k = np.clip(L + speck * 0.6, 0, 1)[..., None]
rgb[:] = tint * (1 - k) + white * k
out = np.dstack([rgb, alpha * 255]).astype(np.uint8)
Image.fromarray(out, 'RGBA').save(os.path.join(hud, 'frost_overlay.png'), optimize=True)

# ---- thermometer from the meter channel
ch = Image.open(os.path.join(hud, 'meter_channel.png')).convert('RGBA')
Wc = ch.size[0]
th = ch.rotate(90, expand=True)              # medallion ends up at the bottom
# fill area x160-622, y52-106 in the channel -> x52-106, y13-475 after rotating
x0, x1, y0, y1 = 52, 106, Wc - 1 - 622, Wc - 1 - 160
stops = [(0.0, (210, 98, 42)), (0.35, (200, 150, 46)), (0.6, (196, 190, 170)),
         (0.8, (120, 165, 205)), (1.0, (42, 79, 168))]   # top hot -> bottom cold


def col(t):
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            return [c0[i] + (c1[i] - c0[i]) * u for i in range(3)]
    return list(stops[-1][1])


arr = np.asarray(th, dtype=np.float32).copy()
region = arr[y0:y1 + 1, x0:x1 + 1, :3]
lum = region.mean(axis=2, keepdims=True) / 255.0
grad = np.array([col((y - y0) / (y1 - y0)) for y in range(y0, y1 + 1)], np.float32)[:, None, :]
fade = 0.5 + 0.15 * (value_noise(x1 - x0 + 1, y1 - y0 + 1, 8, 4)[..., None] - 0.5)
painted = grad * (0.55 + 0.75 * lum)          # keep the stone's grain and the dividers' shading
arr[y0:y1 + 1, x0:x1 + 1, :3] = np.clip(region * (1 - fade) + painted * fade, 0, 255)
Image.fromarray(arr.astype(np.uint8), 'RGBA').save(os.path.join(hud, 'thermometer.png'), optimize=True)

# marker: small gold wedge pointing left at the scale, with a dark edge
mk = Image.new('RGBA', (64 * S, 40 * S), (0, 0, 0, 0))
d = ImageDraw.Draw(mk)
pts = [(2 * S, 20 * S), (40 * S, 3 * S), (62 * S, 3 * S), (62 * S, 37 * S), (40 * S, 37 * S)]
d.polygon(pts, fill=(59, 42, 26, 255))
inner = [(8 * S, 20 * S), (41 * S, 7 * S), (58 * S, 7 * S), (58 * S, 33 * S), (41 * S, 33 * S)]
d.polygon(inner, fill=(196, 150, 70, 255))
d.polygon([(8 * S, 20 * S), (41 * S, 7 * S), (58 * S, 7 * S), (58 * S, 18 * S), (41 * S, 18 * S)], fill=(232, 196, 118, 255))
mk.resize((64, 40), Image.LANCZOS).save(os.path.join(hud, 'thermo_marker.png'))
print('thermo fill', dict(x=[x0, x1], y=[y0, y1]), 'bulb centre', (78, Wc - 1 - 78), 'size', th.size)

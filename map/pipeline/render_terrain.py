"""Terrain preview: shaded relief, water, the escarpment bluff, the ways up and waterfalls."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
from paths import WORK
MAP = sys.argv[1]
g = np.load(f'{WORK}/carved.npy'); wa = np.load(f'{WORK}/water.npy'); bar = np.load(f'{WORK}/escarpment_barrier.npy')
esc = json.load(open(f'{MAP}/terrain/chattooga_escarpment.json'))
f = 1600 / g.shape[1]; s = ndimage.zoom(g, f, order=1); cell = 2 / f; W, H = s.shape[1], s.shape[0]
gy, gx = np.gradient(s, cell); sl = np.pi / 2 - np.arctan(np.hypot(gx, gy)); asp = np.arctan2(-gx, gy)
hs = np.clip(np.sin(np.radians(40)) * np.sin(sl) + np.cos(np.radians(40)) * np.cos(sl) * np.cos(np.radians(315) - asp), 0, 1)
zn = (s / s.max())[..., None]
lo, mid, hi = np.array([0.42, 0.55, 0.30]), np.array([0.55, 0.58, 0.36]), np.array([0.78, 0.72, 0.55])
col = np.where(zn < 0.4, lo + (mid - lo) * (zn / 0.4), mid + (hi - mid) * ((zn - 0.4) / 0.6)) * (0.3 + 0.7 * hs[..., None])
w = np.array(Image.fromarray(wa.astype('uint8') * 255).resize((W, H), Image.BILINEAR)) > 40
b = np.array(Image.fromarray(bar.astype('uint8') * 255).resize((W, H), Image.BILINEAR)) > 40
col[w] = (0.2, 0.42, 0.7); col[b] = (0.35, 0.12, 0.1)
img = Image.fromarray((np.clip(col, 0, 1) * 255).astype('uint8')); dr = ImageDraw.Draw(img)
sm = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14); bd = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
ppk = 1000 / cell; k = 0
while k * ppk < W: x = k * ppk; dr.line([(x, 0), (x, H)], fill=(255, 255, 255)); dr.text((x + 3, 3), f'{k} km', font=sm, fill='white'); k += 1
import os
sa = np.load(f'{WORK}/sanctuary_px.npy') if os.path.exists(f'{WORK}/sanctuary_px.npy') else None
if sa is not None:
    sz = np.array(Image.fromarray(sa.astype('uint8') * 255).resize((W, H), Image.BILINEAR)) > 30
    arr = np.array(img); arr[sz] = (240, 200, 70); img = Image.fromarray(arr); dr = ImageDraw.Draw(img)
fa = f'{MAP}/fauna/chattooga_fauna.json'
if os.path.exists(fa):
    for rl in json.load(open(fa)).get('ridgelines', []):
        dr.line([(p[0] / cell, p[2] / cell) for p in rl['points_xyz']], fill=(255, 140, 40), width=2)
bj = f'{MAP}/terrain/chattooga_bounds.json'
if os.path.exists(bj):
    poly = [(x / cell, z / cell) for x, z in json.load(open(bj))['playable_polygon_xz']]
    for i in range(len(poly) - 1):
        a, b = poly[i], poly[i + 1]; n = max(1, int(np.hypot(b[0] - a[0], b[1] - a[1]) / 8))
        for k in range(0, n, 2):
            t0, t1 = k / n, min(1, (k + 1) / n)
            dr.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill='white', width=3)
for rt in esc['routes']:
    pts = [(p[0] / cell, p[2] / cell) for p in rt['points_xyz']]
    dr.line(pts, fill=(255, 210, 40), width=5)
    x, _, z = rt['top_xyz']; dr.text((x / cell - 70, z / cell - 22), f"Way up {rt['id']}", font=bd, fill=(255, 230, 120), stroke_width=3, stroke_fill='black')
for x, _, z in esc['waterfalls_xyz']:
    px, py = x / cell, z / cell; dr.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(120, 200, 255), outline='white', width=2)
dr.rectangle([8, H - 110, 520, H - 6], fill=(25, 25, 25))
dr.text((16, H - 104), 'white dashes = playable edge   orange = ridgeline paths', font=sm, fill='white')
dr.text((16, H - 84), 'gold patches = sanctuary tops (flatter than real)', font=sm, fill='white')
dr.text((16, H - 64), 'dark red = caprock bluff (not climbable)   yellow = way up', font=sm, fill='white')
dr.text((16, H - 44), 'light blue dot = waterfall off the bluff', font=sm, fill='white')
dr.text((16, H - 24), 'rotated 32°: real north is up-left', font=sm, fill='white')
img.save(f'{MAP}/terrain/chattooga_terrain_preview.png')

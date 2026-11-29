"""Preview of camps over the terrain."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
from paths import WORK
OUT = sys.argv[1]; MAP = os.path.dirname(os.path.abspath(OUT.rstrip('/')))
g = np.load(f'{WORK}/carved.npy'); wa = np.load(f'{WORK}/water.npy')
d = json.load(open(f'{OUT}/chattooga_camps.json'))
f = 1600 / g.shape[1]; s = ndimage.zoom(g, f, order=1); cell = 2 / f; W, H = s.shape[1], s.shape[0]
gy, gx = np.gradient(s, cell); sl = np.pi / 2 - np.arctan(np.hypot(gx, gy)); asp = np.arctan2(-gx, gy)
hs = np.clip(np.sin(np.radians(35)) * np.sin(sl) + np.cos(np.radians(35)) * np.cos(sl) * np.cos(np.radians(315) - asp), 0, 1)
zn = (s / s.max())[..., None]
col = (np.array([.45, .55, .33]) * (1 - zn) + np.array([.80, .74, .58]) * zn) * (.35 + .65 * hs[..., None])
w = np.array(Image.fromarray(wa.astype('uint8') * 255).resize((W, H), Image.BILINEAR)) > 40; col[w] = (.2, .42, .72)
img = Image.fromarray((np.clip(col, 0, 1) * 255).astype('uint8')); dr = ImageDraw.Draw(img)
bj = f'{MAP}/terrain/chattooga_bounds.json'
if os.path.exists(bj):
    poly = [(x / cell, z / cell) for x, z in json.load(open(bj))['playable_polygon_xz']]
    dr.line(poly, fill=(255, 255, 255), width=2)
esc = f'{MAP}/terrain/chattooga_escarpment.json'
if os.path.exists(esc):
    for rt in json.load(open(esc))['routes']: dr.line([(p[0] / cell, p[2] / cell) for p in rt['points_xyz']], fill=(255, 210, 40), width=4)
bd = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 13); sm = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
for c in d['camps']:
    x, _, z = c['pos_xyz']; px, py = x / cell, z / cell
    if c['type'] == 'settled_camp':
        dr.ellipse([px - 13, py - 13, px + 13, py + 13], fill=(255, 140, 30), outline='white', width=3); lab = 'SETTLED CAMP'
    elif c['type'] == 'nomadic_camp':
        dr.ellipse([px - 8, py - 8, px + 8, py + 8], fill=(255, 230, 120), outline='black', width=2); lab = c['role']
    else:
        dr.polygon([(px, py - 11), (px + 10, py + 8), (px - 10, py + 8)], fill=(200, 20, 20), outline='white'); lab = 'hostile'
    dr.text((px + 14, py - 8), lab, font=bd, fill='white', stroke_width=3, stroke_fill='black')
dr.rectangle([8, H - 90, 470, H - 6], fill=(25, 25, 25))
dr.text((16, H - 84), 'orange = settled camp (25-60 people)', font=sm, fill='white')
dr.text((16, H - 64), 'yellow = small nomadic camp   red = hostile camp (pops up)', font=sm, fill='white')
dr.text((16, H - 44), 'yellow line = way up Lookout   white = playable edge', font=sm, fill='white')
dr.text((16, H - 24), 'Fall, ~12,500 years ago. Rotated 32 deg: real north is up-left', font=sm, fill='white')
img.save(f'{OUT}/chattooga_camps_preview.png')

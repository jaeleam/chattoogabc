"""Preview: vegetation backdrop + trails, springs, licks, grazing grounds, fords, dens."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
from paths import WORK
OUT = sys.argv[1]
g = np.load(f'{WORK}/carved.npy'); veg = np.load(f'{WORK}/veg.npy'); tr = np.load(f'{WORK}/trails.npy')
d = json.load(open(f'{OUT}/chattooga_fauna.json'))
f = 1600 / g.shape[1]; s = ndimage.zoom(g, f, order=1); cell = 2 / f
W, H = s.shape[1], s.shape[0]
vz = np.array(Image.fromarray(veg).resize((W, H), Image.NEAREST))
tz = np.array(Image.fromarray(tr.astype('uint8') * 255).resize((W, H), Image.BILINEAR)) > 60
gy, gx = np.gradient(s, cell); sl = np.pi / 2 - np.arctan(np.hypot(gx, gy)); asp = np.arctan2(-gx, gy)
hs = np.clip(np.sin(np.radians(40)) * np.sin(sl) + np.cos(np.radians(40)) * np.cos(sl) * np.cos(np.radians(315) - asp), 0, 1)
pal = {1: (214, 200, 120), 2: (176, 120, 70), 3: (60, 105, 70), 4: (120, 150, 80), 5: (110, 160, 140), 6: (80, 140, 160), 7: (150, 140, 130), 8: (50, 100, 180), 9: (140, 120, 90), 10: (196, 178, 110)}
col = np.zeros((H, W, 3))
for k, v in pal.items(): col[vz == k] = np.array(v) / 255
col = (col * 0.6 + 0.4) * (0.45 + 0.55 * hs[..., None])          # faded backdrop
col[vz == 8] = (0.2, 0.42, 0.75)
col[tz] = (0.45, 0.25, 0.1)
img = Image.fromarray((np.clip(col, 0, 1) * 255).astype('uint8')); dr = ImageDraw.Draw(img)
sm = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
bd = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 11)
for ft in d['features']:
    x, _, z = ft['pos_xyz']; px, py = x / cell, z / cell; t = ft['type']
    if t == 'spring': dr.ellipse([px - 6, py - 6, px + 6, py + 6], fill=(40, 120, 255), outline='white', width=2)
    elif t == 'mineral_lick': dr.rectangle([px - 7, py - 7, px + 7, py + 7], fill=(240, 240, 240), outline='black', width=2)
    elif t == 'grazing_ground': dr.ellipse([px - 9, py - 9, px + 9, py + 9], outline=(120, 70, 20), width=3)
    elif t == 'ford': dr.polygon([(px - 8, py), (px, py - 8), (px + 8, py), (px, py + 8)], fill=(255, 220, 60), outline='black')
    elif t == 'den':
        dr.polygon([(px, py - 10), (px - 10, py + 9), (px + 10, py + 9)], fill=(150, 0, 0), outline='white')
        dr.text((px + 12, py - 6), ft['species'].replace('_', ' '), font=bd, fill='white', stroke_width=2, stroke_fill='black')
x0, y0 = W - 300, H - 150; dr.rectangle([x0 - 10, y0 - 10, W - 5, H - 5], fill=(25, 25, 25))
items = [('brown line', 'game trail'), ('blue dot', 'spring'), ('white square', 'mineral lick (gamified)'), ('brown ring', 'grazing ground'), ('yellow diamond', 'ford'), ('red triangle', 'den (in a cave)')]
for i, (a, b) in enumerate(items): dr.text((x0, y0 + i * 20), f'{a} = {b}', font=sm, fill='white')
img.save(f'{OUT}/chattooga_fauna_preview.png')

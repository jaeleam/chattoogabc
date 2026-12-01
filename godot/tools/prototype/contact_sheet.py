"""Lays PNGs from a folder out as a labelled grid: rows by item, columns by pose.  python3 contact_sheet.py DIR OUT.png"""
import sys, os
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]
W = int(sys.argv[3]) if len(sys.argv) > 3 else 320
files = sorted(f for f in os.listdir(d) if f.endswith(".png"))
rows = {}
for f in files:
    item, pose = f[:-4].rsplit("_", 1)
    rows.setdefault(item, {})[pose] = f
cols = sorted({p for r in rows.values() for p in r}, key=lambda p: (p != "rest", p != "block", p))
w, h = W, W * 9 // 16
sheet = Image.new("RGB", (w * len(cols) + 140, h * len(rows) + 20), (30, 30, 30))
dr = ImageDraw.Draw(sheet)
for ci, c in enumerate(cols):
    dr.text((140 + ci * w + 4, 4), c, fill=(255, 255, 255))
for ri, (item, r) in enumerate(sorted(rows.items())):
    dr.text((4, 20 + ri * h + h // 2), item, fill=(255, 255, 255))
    for ci, c in enumerate(cols):
        if c in r:
            im = Image.open(os.path.join(d, r[c])).convert("RGB").resize((w, h))
            sheet.paste(im, (140 + ci * w, 20 + ri * h))
sheet.save(out)
print(out, sheet.size)

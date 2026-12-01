"""Cut every element off a UI sprite sheet drawn on a plain flat background into its own transparent PNG,
numbered row by row, plus a numbered contact sheet to name them from.
usage: cut_ui_sheet.py sheet.png out_dir [min_area=1500] [key_lo=10] [key_hi=34]"""
import sys, os, numpy as np, cv2
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]
MIN = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
LO = float(sys.argv[4]) if len(sys.argv) > 4 else 10; HI = float(sys.argv[5]) if len(sys.argv) > 5 else 34
os.makedirs(out, exist_ok=True)
a = np.array(Image.open(src).convert('RGB')).astype(float); H, W = a.shape[:2]
border = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
bg = np.median(border, 0)
d = np.abs(a - bg).max(2)
alpha = np.clip((d - LO) / (HI - LO), 0, 1)
m = (alpha > 0.2).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(m, np.ones((15, 15), np.uint8)))
items = [i for i in range(1, n) if st[i, 4] > MIN]
med_h = np.median([st[i, 3] for i in items])
items.sort(key=lambda i: (int((st[i, 1] + st[i, 3] / 2) // (H / 6)), st[i, 0]))
boxes = []
for k, i in enumerate(items):
    x, y, w, h, _ = st[i]
    A = np.where(lab[y:y+h, x:x+w] == i, alpha[y:y+h, x:x+w], 0)
    rgb = np.clip((a[y:y+h, x:x+w] - (1 - A[..., None]) * bg) / np.maximum(A[..., None], 0.2), 0, 255)
    ys, xs = np.where(A > 0.03)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    px = np.dstack([rgb, A * 255])[y0:y1, x0:x1].astype(np.uint8)
    Image.fromarray(px, 'RGBA').save(f'{out}/{k:02d}.png'); boxes.append((k, x + x0, y + y0, x1 - x0, y1 - y0))
cs = Image.open(src).convert('RGB'); dr = ImageDraw.Draw(cs)
for k, x, y, w, h in boxes:
    dr.rectangle([x, y, x + w, y + h], outline=(255, 0, 255), width=3); dr.text((x + 6, y + 4), str(k), fill=(255, 0, 255))
cs.resize((W // 2, H // 2)).save(f'{out}/_contact.jpg', quality=80)
print(len(boxes), 'elements', [(k, w, h) for k, x, y, w, h in boxes])

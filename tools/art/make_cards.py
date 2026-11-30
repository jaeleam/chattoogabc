"""Cut plant clumps off a sheet's top row into transparent alpha-card PNGs (soft edge, base at the bottom).
usage: make_cards.py sheet.png prefix top_fraction"""
import sys, numpy as np, cv2
from PIL import Image
src, pre, frac = sys.argv[1], sys.argv[2], float(sys.argv[3])
a = np.array(Image.open(src).convert('RGB')); H, W = a.shape[:2]; a = a[:int(H * frac)]; H = a.shape[0]
bg = np.median(np.concatenate([a[:8].reshape(-1, 3), a[:, :8].reshape(-1, 3)]), 0)
d = np.abs(a.astype(int) - bg).max(2)
alpha = np.clip((d - 8) / 22, 0, 1)                     # soft key: keeps fine dry blades semi-transparent
gl = (d < 30) & (np.arange(H)[:, None] > H * .6)        # the faint ground line
rows = gl.mean(1) > .2
rows = np.convolve(rows.astype(float), np.ones(5), 'same') > 0; alpha[rows] = 0
m = (alpha > .15).astype(np.uint8)
grp = cv2.dilate(m, np.ones((31, 31), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(grp)
items = sorted([i for i in range(1, n) if st[i, 4] > 4000 and st[i, 3] > 60], key=lambda i: st[i, 0])
for k, i in enumerate(items):
    x, y, w, h, _ = st[i]
    A = np.where(lab[y:y+h, x:x+w] == i, alpha[y:y+h, x:x+w], 0)
    rgb = a[y:y+h, x:x+w].astype(float)
    # un-premultiply the grey background out of the soft edge so blades don't get a grey halo
    rgb = np.clip((rgb - (1 - A[..., None]) * bg) / np.maximum(A[..., None], .15), 0, 255)
    ys, xs = np.where(A > .05); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    out = np.dstack([rgb[y0:y1, x0:x1], A[y0:y1, x0:x1] * 255]).astype(np.uint8)
    Image.fromarray(out, 'RGBA').save(f'{pre}_{k}.png'); print(pre, k, out.shape)

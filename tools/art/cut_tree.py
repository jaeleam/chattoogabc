"""Cut a plant sheet where each plant is drawn twice (view A, and view B turned 90 deg) into Tripo multiview inputs.
mode 'rows': top row = A views, bottom row = B views, matched by column order.
mode 'pairs': one row, items in A,B,A,B order.
Outputs <prefix><k>_{front,left,back,right}.png: front=A, left=B, back=mirror(A), right=mirror(B), all at one scale.
usage: python3 cut_tree.py sheet.png prefix rows|pairs"""
import sys, numpy as np, cv2
from PIL import Image, ImageOps
src, pre, mode = sys.argv[1], sys.argv[2], sys.argv[3]
a = np.array(Image.open(src).convert('RGB')); H, W = a.shape[:2]
bg = np.median(np.concatenate([a[:10].reshape(-1, 3), a[:, :10].reshape(-1, 3)]), 0)
ff = (np.abs(a.astype(int) - bg).max(2) < 16).astype(np.uint8); m = np.zeros((H + 2, W + 2), np.uint8)
for p in [(0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)]:
    if ff[p[1], p[0]] == 1: cv2.floodFill(ff, m, p, 2)
_n, _l, _s, _ = cv2.connectedComponentsWithStats((ff == 1).astype(np.uint8))
for i in range(1, _n):
    if _s[i, 4] > 1500: ff[_l == i] = 2
fig = cv2.morphologyEx((ff != 2).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 1), np.uint8))   # drop ground lines
grp = cv2.dilate(fig, np.ones((25, 25), np.uint8))    # group loose needles/branches with their tree
n, lab, st, _ = cv2.connectedComponentsWithStats(grp)
items = [i for i in range(1, n) if st[i, 4] > 20000]
boxes = {i: st[i, :4] for i in items}
if mode == 'rows':
    cy = np.median([boxes[i][1] + boxes[i][3] / 2 for i in items])
    top = sorted([i for i in items if boxes[i][1] + boxes[i][3] / 2 < cy], key=lambda i: boxes[i][0])
    bot = sorted([i for i in items if boxes[i][1] + boxes[i][3] / 2 >= cy], key=lambda i: boxes[i][0])
    pairs = list(zip(top, bot))
else:
    row = sorted(items, key=lambda i: boxes[i][0]); pairs = list(zip(row[0::2], row[1::2]))
def crop(i):
    x, y, w, h = boxes[i]; mk = ((lab[y:y + h, x:x + w] == i) & (fig[y:y + h, x:x + w] > 0))[..., None]
    return np.where(mk, a[y:y + h, x:x + w], 255).astype(np.uint8)
S = 1536
for k, (ia, ib) in enumerate(pairs):
    ca, cb = crop(ia), crop(ib)
    sc = S * .84 / max(ca.shape[0], cb.shape[0], ca.shape[1], cb.shape[1])
    outs = []
    for c in (ca, cb):
        im = Image.fromarray(c).resize((max(1, int(c.shape[1] * sc)), max(1, int(c.shape[0] * sc))), Image.LANCZOS)
        o = Image.new('RGB', (S, S), 'white'); o.paste(im, ((S - im.width) // 2, int(S * .92) - im.height)); outs.append(o)
    outs[0].save(f'{pre}{k}_front.png'); outs[1].save(f'{pre}{k}_left.png')
    ImageOps.mirror(outs[0]).save(f'{pre}{k}_back.png'); ImageOps.mirror(outs[1]).save(f'{pre}{k}_right.png')
    print(pre, k, boxes[ia], boxes[ib])

"""Cut a new-layout animal sheet (side view across the top, front + back below) into Tripo multiview inputs.
The side view faces the LEFT edge = Tripo 'left'; 'right' is its mirror.
Each view is scaled to the same height (the bottom-row views are drawn smaller on the sheet).
usage: python3 cut_animal.py sheet.png outname"""
import sys, numpy as np, cv2
from PIL import Image, ImageOps
src, name = sys.argv[1], sys.argv[2]
a = np.array(Image.open(src).convert('RGB')); H, W = a.shape[:2]
bg = np.median(np.concatenate([a[:10].reshape(-1, 3), a[:, :10].reshape(-1, 3)]), 0)
near = (np.abs(a.astype(int) - bg).max(2) < 16).astype(np.uint8)
ff = near.copy(); mask = np.zeros((H + 2, W + 2), np.uint8)
for x, y in [(0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)]:
    if ff[y, x] == 1: cv2.floodFill(ff, mask, (x, y), 2)
fig = (ff != 2).astype(np.uint8)
# background trapped between legs (closed off by the ground line): big bg-coloured blobs inside
_n,_l,_s,_ = cv2.connectedComponentsWithStats((ff == 1).astype(np.uint8))
for _i in range(1,_n):
    if _s[_i,4] > 1500: ff[_l == _i] = 2
fig = (ff != 2).astype(np.uint8)
fig = cv2.morphologyEx(fig, cv2.MORPH_OPEN, np.ones((9, 1), np.uint8))   # drop thin ground lines, keep legs
fig = cv2.morphologyEx(fig, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(fig)
keep = np.zeros(n, bool); keep[1:] = st[1:, 4] > 400; fig = keep[lab]
# split rows: the emptiest row band between 35% and 75% of the height
rows = fig.sum(1); lo, hi = int(H * .35), int(H * .75)
cut = lo + int(np.argmin(rows[lo:hi]))
def bbox(m, x0=0, y0=0):
    ys, xs = np.where(m); return (x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1)
side = bbox(fig[:cut])
bot = fig[cut:]; col = bot.any(0); segs = []; x = 0
while x < W:
    if col[x]:
        s = x
        while x < W and col[x]: x += 1
        segs.append((s, x))
    x += 1
segs = sorted(sorted(segs, key=lambda s: -(s[1] - s[0]))[:2]); assert len(segs) == 2, segs
front = bbox(bot[:, segs[0][0]:segs[0][1]], segs[0][0], cut)
back = bbox(bot[:, segs[1][0]:segs[1][1]], segs[1][0], cut)
S = 2048; boxes = [front, side, back]
asp = max((b[2] - b[0]) / (b[3] - b[1]) for b in boxes)
ht = min(S * .80, S * .92 / asp)
outs = []
for (x0, y0, x1, y1) in boxes:
    crop = a[y0:y1, x0:x1]; mk = cv2.GaussianBlur(fig[y0:y1, x0:x1].astype(np.float32), (3, 3), 0)[..., None]
    crop = (crop * mk + 255 * (1 - mk)).astype(np.uint8)
    sc = ht / (y1 - y0)
    im = Image.fromarray(crop).resize((max(1, int((x1 - x0) * sc)), int(ht)), Image.LANCZOS)
    out = Image.new('RGB', (S, S), 'white'); out.paste(im, ((S - im.width) // 2, int(S * .9) - im.height)); outs.append(out)
outs[0].save(name + '_front.png'); outs[1].save(name + '_left.png'); ImageOps.mirror(outs[1]).save(name + '_right.png'); outs[2].save(name + '_back.png')
print(name, 'cut row', cut, 'boxes', boxes)

"""Key every cutout on a grey sheet into its own alpha card, then pack them into one atlas.
usage: make_atlas_cards.py sheet.png out_prefix atlas_w atlas_h cols
Writes <prefix>_<i>.png cards (row by row, left to right), <prefix>_atlas.png and <prefix>_atlas.json
(UV rects, 0-1, origin top-left, plus each card's pixel aspect)."""
import sys, json, numpy as np, cv2
from PIL import Image
src, pre, AW, AH, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
a = np.array(Image.open(src).convert('RGB')); H, W = a.shape[:2]
bg = np.median(np.concatenate([a[:8].reshape(-1, 3), a[:, :8].reshape(-1, 3), a[-8:].reshape(-1, 3)]), 0)
d = np.abs(a.astype(int) - bg).max(2)
alpha = np.clip((d - 8) / 22, 0, 1)
m = (alpha > .15).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(m, np.ones((25, 25), np.uint8)))
items = [i for i in range(1, n) if st[i, 4] > 6000]
rowh = H / max(1, round(H / np.median([st[i, 3] for i in items]) / 1.2))
items.sort(key=lambda i: (int((st[i, 1] + st[i, 3] / 2) // rowh), st[i, 0]))
cards = []
for k, i in enumerate(items):
    x, y, w, h, _ = st[i]
    A = np.where(lab[y:y+h, x:x+w] == i, alpha[y:y+h, x:x+w], 0)
    rgb = np.clip((a[y:y+h, x:x+w] - (1 - A[..., None]) * bg) / np.maximum(A[..., None], .15), 0, 255)
    ys, xs = np.where(A > .05)
    c = np.dstack([rgb, A * 255])[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.uint8)
    Image.fromarray(c, 'RGBA').save(f'{pre}_{k}.png'); cards.append(c)
rows = (len(cards) + cols - 1) // cols; cw, ch = AW // cols, AH // rows
atlas = Image.new('RGBA', (AW, AH), (0, 0, 0, 0)); rects = []
for k, c in enumerate(cards):
    im = Image.fromarray(c, 'RGBA'); s = min((cw - 8) / im.width, (ch - 8) / im.height)
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    ox, oy = (k % cols) * cw + (cw - im.width) // 2, (k // cols) * ch + (ch - im.height) // 2
    atlas.paste(im, (ox, oy))
    rects.append({'card': k, 'uv': [ox / AW, oy / AH, (ox + im.width) / AW, (oy + im.height) / AH], 'aspect_w_over_h': im.width / im.height})
# bleed colour into transparent texels so mipmaps don't fringe grey/black
ar = np.array(atlas).astype(float); al = ar[..., 3] > 10
rgb = ar[..., :3].copy()
for _ in range(6):
    blur = cv2.blur(rgb * al[..., None], (5, 5)); wsum = cv2.blur(al.astype(float), (5, 5))
    fill = (~al) & (wsum > 0); rgb[fill] = blur[fill] / wsum[fill][:, None]; al = al | fill
ar[..., :3] = rgb; Image.fromarray(ar.astype(np.uint8), 'RGBA').save(f'{pre}_atlas.png')
json.dump({'source': src.split('/')[-1], 'cards': rects}, open(f'{pre}_atlas.json', 'w'), indent=1)
print(pre, len(cards), 'cards')

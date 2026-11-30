"""Split a sheet of separate items into one white-background PNG per item. usage: seg_items.py sheet.png prefix"""
import sys, numpy as np, cv2
from PIL import Image
src, pre = sys.argv[1], sys.argv[2]
a = np.array(Image.open(src).convert('RGB')); H, W = a.shape[:2]
bg = np.median(np.concatenate([a[:10].reshape(-1,3), a[:, :10].reshape(-1,3)]), 0)
ff = (np.abs(a.astype(int)-bg).max(2) < 16).astype(np.uint8); m = np.zeros((H+2,W+2),np.uint8)
cv2.floodFill(ff, m, (0,0), 2)
fig = cv2.morphologyEx((ff!=2).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7,1),np.uint8))
fig = cv2.morphologyEx(fig, cv2.MORPH_OPEN, np.ones((5,5),np.uint8))
fig = cv2.dilate(fig, np.ones((9,9),np.uint8))   # merge loose bits (leaf litter) into their rock
n, lab, st, _ = cv2.connectedComponentsWithStats(fig)
k = 0
for i in np.argsort(-st[1:,4])+1:
    x,y,w,h,ar = st[i]
    if ar < 6000: continue
    S = 1536; sc = S*.82/max(w,h)
    crop = a[y:y+h, x:x+w]; mk = (lab[y:y+h, x:x+w]==i)[...,None]
    crop = np.where(mk, crop, 255).astype(np.uint8)
    im = Image.fromarray(crop).resize((int(w*sc), int(h*sc)), Image.LANCZOS)
    o = Image.new('RGB',(S,S),'white'); o.paste(im,((S-im.width)//2,(S-im.height)//2)); o.save(f'{pre}_{k}.png')
    print(k, x, y, w, h, ar); k += 1

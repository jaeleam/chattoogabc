"""Measure ridge proportions and border visibility on the game heightmap (for comparing versions)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage
from paths import WORK
H = np.load(sys.argv[1] if len(sys.argv) > 1 else f'{WORK}/game_h.npy').astype(float); S = 2.0
GH, GW = H.shape
gb = np.load(f'{WORK}/gbrow.npy') if os.path.exists(f'{WORK}/gbrow.npy') else None
gc = np.load(f'{WORK}/gcrest.npy') if os.path.exists(f'{WORK}/gcrest.npy') else None
sl = np.degrees(np.arctan(np.hypot(*np.gradient(ndimage.gaussian_filter(H, 1), S))))
def crest_stats(r, c):
    seg = H[r]; top = seg[c]
    def width(tol):
        L = c; R = c
        while L > 0 and seg[L - 1] > top - tol: L -= 1
        while R < GW - 1 and seg[R + 1] > top - tol: R += 1
        return (R - L + 1) * S
    lo = min(seg[max(0, c - 300):c].min(), seg[c:c + 300].min())
    side = sl[r, max(0, c - 60):c + 60]
    return width(3), width(10), round(top - lo, 0), round(float(np.median(side[side > 5])) if (side > 5).any() else 0, 0), round(float(side.max()), 0)
out = {}
if gc is not None:
    rows = range(300, GH - 300, 400)
    print("Taylor's crest: (z km, top width @3m, @10m, prominence, median side slope, max side slope)")
    for r in rows:
        c0 = int(gc[r]); c = c0 - 60 + int(np.argmax(H[r, c0 - 60:c0 + 60]))
        print('  ', round(r * S / 1000, 2), crest_stats(r, c))
# inner ridges on the middle row: local maxima with prominence
r = GH // 2
seg = ndimage.gaussian_filter1d(H[r], 3)
lo_c = int(gb[r]) + 300 if gb is not None else 1500; hi_c = int(gc[r]) - 200 if gc is not None else GW - 800
pk = [c for c in range(lo_c, hi_c) if seg[c] == seg[max(0, c - 100):c + 100].max()]
print('Inner ridges on z =', round(r * S / 1000, 2), 'km: (x km, height, top width @3m, prominence, median side, max side)')
for c in pk:
    w3, w10, prom, med, mx = crest_stats(r, c)
    if prom >= 12: print('  ', round(c * S / 1000, 2), round(H[r, c], 0), w3, prom, med, mx)
# visibility of Lookout from the valley floor: sample points, cast rays west
if gb is not None:
    rng = np.random.default_rng(0); vis = []; ang = []
    cand = np.argwhere((H < np.percentile(H, 25)))
    cand = cand[(cand[:, 1] > gb[cand[:, 0]] + 250) & (cand[:, 1] < (gc[cand[:, 0]] - 250 if gc is not None else GW))]
    for i in rng.choice(len(cand), size=min(800, len(cand)), replace=False):
        rr, cc = cand[i]; eye = H[rr, cc] + 1.65
        xs = np.arange(cc - 1, 0, -3); d = (cc - xs) * S
        a = np.degrees(np.arctan((H[rr, xs] - eye) / d))
        lk = xs < gb[rr]                                      # Lookout portion of the ray
        if not lk.any(): continue
        near = a[~lk].max() if (~lk).any() else -90; far = a[lk].max()
        vis.append(far > near); ang.append(far - max(near, 0))
    print('Lookout visible from valley floor:', round(100 * np.mean(vis), 0), '% of spots; median rise above nearer ground', round(float(np.median(ang)), 1), 'deg')
print('steep (>50 deg) share of map:', round(100 * (sl > 50).mean(), 2), '%')

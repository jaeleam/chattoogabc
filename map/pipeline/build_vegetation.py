"""Ice Age (~15,000 yr BP) vegetation zones for the Chattooga map.
Rules from NW Georgia full/late-glacial pollen records: jack pine + spruce dominant, open
parkland with prairie-like openings, minor oak/hophornbeam in sheltered spots, northern-type
wetland flora. Terrain, water, swamps and rock type decide where each zone goes."""
import sys, json
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from paths import WORK
import numpy as np
from scipy import ndimage
from PIL import Image
import mapxform as M

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
T = WORK
H = np.load(f'{T}/carved.npy').astype('float64'); rock = np.load(f'{T}/rock.npy')
water = np.load(f'{T}/water.npy'); swamp = np.load(f'{T}/swamp.npy')
S = M.SPACING; GH, GW = H.shape
K = float(np.load(f'{T}/game_h.npy').max()) / 218.77          # height scale vs v1 (thresholds were tuned on v1)

rng = np.random.default_rng(7)

def fbm(scale_px, octaves=4):
    out = np.zeros((GH, GW)); amp = 1; tot = 0
    for o in range(octaves):
        s = max(2, int(scale_px / 2 ** o))
        small = rng.random((GH // s + 2, GW // s + 2))
        out += amp * ndimage.zoom(small, s, order=3)[:GH, :GW]; tot += amp; amp *= 0.5
    out /= tot
    return (out - out.mean()) / out.std()

Hs = ndimage.gaussian_filter(H, 3)
gy, gx = np.gradient(Hs, S)
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
# real north points up-left by 32 deg on the rotated map; northness = how much a slope faces real north
a = np.radians(M.ANGLE)
northness = (gy * np.cos(a) + gx * np.sin(a)) / np.maximum(np.hypot(gx, gy), 1e-6)
northness[slope < 3] = 0
hollow = Hs - ndimage.gaussian_filter(H, 40)          # negative = hollow/ravine, positive = spur/crest
dwater = ndimage.distance_transform_edt(~water) * S
n1, n2 = fbm(300), fbm(120)

ZONES = {
    1: ('Grass & sedge openings (prairie-like)', (214, 200, 120)),
    2: ('Jack pine - spruce parkland (open)', (150, 170, 90)),
    3: ('Spruce - jack pine forest (closed)', (60, 105, 70)),
    4: ('Hardwood refuge groves (oak, hophornbeam)', (196, 128, 56)),
    5: ('Bottomland thicket (alder, willow, birch, sedge)', (110, 160, 140)),
    6: ('Marsh & fen', (80, 140, 160)),
    7: ('Rocky barrens & bluffs', (150, 140, 130)),
    8: ('Water', (50, 100, 180)),
}
z = np.full((GH, GW), 2, 'uint8')                                   # default: open parkland
valley = (H < 45 * K) & (slope < 10)
z[valley & (n1 + 0.5 * n2 > -0.1)] = 1                              # grassy openings on the valley floor
z[(H < 70 * K) & (slope < 6) & (n1 + 0.5 * n2 > 0.9)] = 1               # a few openings on higher benches
plateau = (rock == 1) & (H > 90 * K)
z[plateau & (n1 > -0.6)] = 3                                        # plateau: closed spruce-pine
z[(northness > 0.35) & (slope > 12)] = 3                             # cold north-facing slopes
z[plateau & (slope < 5) & (n2 > 1.2)] = 2                           # glades in the plateau forest
grove = (hollow < -1.5 * K) & (northness < 0.1) & (H < 80 * K) & (slope > 5) & (slope < 32) & (n2 > 0.0)
z[grove] = 4                                                        # sheltered hollows: hardwood refuges
z[(slope > 38) | ((slope > 28) & (hollow > 4 * K))] = 7                 # bluffs, escarpment faces, bare crests
z[(dwater < 45) & (H - ndimage.minimum_filter(Hs, 31) < 3 * K) & (slope < 14)] = 5   # streamside thickets
z[swamp] = 6
z[water] = 8

# clean up speckle with a majority filter, keep water/marsh exact
def majority(a, size=7):
    best = np.zeros(a.shape, 'float32'); out = a.copy()
    for k in ZONES:
        c = ndimage.uniform_filter((a == k).astype('float32'), size)
        m = c > best; out[m] = k; best[m] = c[m]
    return out
z2 = majority(majority(z))
z2[swamp] = 6; z2[water] = 8
z = z2

import os
os.makedirs(OUT, exist_ok=True)
Image.fromarray(z).save(f'{OUT}/chattooga_vegetation_index.png')
pal = np.zeros((256, 3), 'uint8')
for k, v in ZONES.items(): pal[k] = v[1]
Image.fromarray(pal[z]).save(f'{OUT}/chattooga_vegetation_colors.png')
share = {ZONES[k][0]: round(float((z == k).mean() * 100), 1) for k in ZONES}
json.dump({'era': '~15,000 years ago (late glacial)', 'zones': {k: v[0] for k, v in ZONES.items()}, 'share_pct': share},
          open(f'{OUT}/chattooga_vegetation_zones.json', 'w'), indent=1)
print(share)
np.save(f'{T}/veg.npy', z)

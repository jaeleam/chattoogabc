"""Late-glacial (~12,500 yr ago) vegetation zones for the Chattooga map.
Basis: Cahaba Pond, AL (Fagus-Ostrya zone, 12,000-10,200 14C BP) and Pigeon Marsh, GA: cool, moist,
beech-dominated broadleaf forest; hemlock and white pine on the cold high ground with rare spruce relics;
fire- and grazing-kept openings; Atlantic white cedar in spring-fed swamps. Terrain, water, swamps and
rock type decide where each zone goes. Zone geometry is unchanged from the 15,000-year version;
only the names (what grows there) changed. See claude/seven-sages-plant-list.md."""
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
    1: ('Grass, sedge & burn openings', (214, 200, 120)),
    2: ('Beech - hophornbeam forest', (176, 120, 70)),
    3: ('Plateau mixed forest (hemlock, white pine, beech; rare spruce relics)', (60, 105, 70)),
    4: ('Cove forest (beech, hemlock, magnolia)', (120, 150, 80)),
    5: ('Bottomland thicket (alder, willow, birch, elm, ash, sedge)', (110, 160, 140)),
    6: ('Marsh & fen (sedge, arrowhead; Atlantic white cedar at springs)', (80, 140, 160)),
    7: ('Rocky barrens & bluffs (stunted pine, oak scrub)', (150, 140, 130)),
    8: ('Water', (50, 100, 180)),
    9: ('Open talus woodland (scattered oak, beech, boulders): Lookout lower slope', (140, 120, 90)),
    10: ('Jack pine savanna (grass, jack pine clumps, burn scars): Lookout plateau top', (196, 178, 110)),
}
z = np.full((GH, GW), 2, 'uint8')                                   # default: beech-hophornbeam forest
valley = (H < 45 * K) & (slope < 10)
z[valley & (n1 + 0.5 * n2 > -0.1)] = 1                              # grassy openings on the valley floor
z[(H < 70 * K) & (slope < 6) & (n1 + 0.5 * n2 > 0.9)] = 1               # a few openings on higher benches
plateau = (rock == 1) & (H > 90 * K)
# plateau top (Joe, Nov 30): fire-swept jack pine savanna, mostly grass with pine clumps; dense hemlock / white pine /
# beech only where it's sheltered and damp (hollows, north slopes, canyon heads, creek sides)
z[plateau] = 10
sheltered = (hollow < -2.2 * K) | ((northness > 0.5) & (slope > 10)) | (dwater < 40) | (slope > 22)
z[plateau & sheltered] = 3
z[~plateau & (northness > 0.35) & (slope > 12)] = 3                  # cold north-facing slopes (off the plateau)
clumps = plateau & (z == 10) & (fbm(25) + 0.35 * n2 > 0.75)          # jack pine clumps: ~25% of the savanna
np.save(f'{T}/savanna_clumps.npy', clumps)
grove = (hollow < -1.5 * K) & (northness < 0.1) & (H < 80 * K) & (slope > 5) & (slope < 32) & (n2 > 0.0)
z[grove] = 4                                                        # sheltered hollows: cove forest
# inner valley at the Lookout foot (Joe, Nov 29): keep its floor open so the valley and the first small ridge read,
# and thin the trees on Lookout's lower slope so the bluff shows from the valley
gfoot = np.load(f'{T}/gfoot.npy')[:, None]; ginner = np.load(f'{T}/ginner.npy')[:, None]
gbrow = np.load(f'{T}/gbrow.npy')[:, None]; cc = np.arange(GW)[None, :]
inner = (cc >= gfoot - 20) & (cc <= ginner)
low_floor = (Hs - ndimage.minimum_filter(Hs, size=(31, 301)) < 8 * K) & (slope < 7)
z[inner & low_floor & (n1 + 0.5 * n2 > -0.9)] = 1                     # open floor, a few beech islands left
z[(cc > gbrow + 30) & (cc < gfoot + 15) & (slope > 12)] = 9             # talus woodland on the lower escarpment slope
z[(slope > 38) | ((slope > 28) & (hollow > 4 * K))] = 7                 # bluffs, escarpment faces, bare crests
z[(dwater < 45) & (H - ndimage.minimum_filter(Hs, 31) < 3 * K) & (slope < 14)] = 5   # streamside thickets
# Summerville Bottoms: the low floodplain around the swamps is bottomland thicket (alder, willow, cane, cedar)
summ = np.load(f'{T}/summ_region.npy'); hand = np.load(f'{T}/hand.npy')
z[summ & (hand < 4.0 * K) & (slope < 9) & (n2 > -0.7)] = 5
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
json.dump({'era': '~12,500 years ago (late glacial, Younger Dryas onset)', 'zones': {k: v[0] for k, v in ZONES.items()}, 'share_pct': share},
          open(f'{OUT}/chattooga_vegetation_zones.json', 'w'), indent=1)
print(share)
np.save(f'{T}/veg.npy', z)

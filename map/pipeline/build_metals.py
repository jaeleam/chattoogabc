"""Metals and clay for the upper tiers (Joe, Nov 30). Runs after build_people (needs caves, dens, swamps), before build_poi.
Tiers (Joe): 3 = copper, 4 = soft iron, 5 = hard (smelted) iron.
- Tier 3 copper: deliberately video-gamey (Joe): veins deep inside two caves behind dangerous dens, plus copper items in lost sage caches to recycle (build_caches.py).
- Tier 4 "soft iron": the sky-iron crater's main mass + a strewn field of fragments (meteoritic nickel-iron, cold-hammered).
- Tier 5 hard iron: Red Mountain hematite + a smelter (charcoal + clay furnace). Tags the 3 existing hematite beds.
- Clay beds for pottery (tier 2, the sage) and the smelter.
Output: map/geology/chattooga_metals.json
Usage: python build_metals.py <map_dir>"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import WORK
import numpy as np
from scipy import ndimage
import mapxform as M

MAP = sys.argv[1]; S = M.SPACING
H = np.load(f'{WORK}/carved.npy').astype('float64'); GH, GW = H.shape
inside = np.load(f'{WORK}/inside.npy'); water = np.load(f'{WORK}/water.npy'); swamp = np.load(f'{WORK}/swamp.npy')
barrier = np.load(f'{WORK}/escarpment_barrier.npy'); summ = np.load(f'{WORK}/summ_region.npy')
crater = json.load(open(f'{WORK}/crater.json'))
res = json.load(open(f'{MAP}/geology/chattooga_resources.json'))['sites']
fauna = json.load(open(f'{MAP}/fauna/chattooga_fauna.json'))
rng = np.random.default_rng(71)
def P(r, c): r, c = int(np.clip(r, 0, GH - 1)), int(np.clip(c, 0, GW - 1)); return [round(c * S, 1), round(float(H[r, c]), 2), round(r * S, 1)]

# ---------- tier 4: soft iron strewn field ----------
cx, _, cz = crater['center_xyz']; cr, cc_ = cz / S, cx / S
ang = np.radians(160)                                        # flight path roughly NNW -> SSE along the plateau
ux, uz = np.sin(ang), np.cos(ang)
frags = []
ok = inside & ~water & ~swamp & ~ndimage.binary_dilation(barrier, iterations=4)
tries = 0
while len(frags) < 34 and tries < 5000:
    tries += 1
    along = rng.normal(250, 380)                             # most land downrange of the crater, some short of it
    across = rng.normal(0, 140)
    x = cx + along * ux + across * uz; z = cz + along * uz - across * ux
    r, c = int(z / S), int(x / S)
    if not (0 <= r < GH and 0 <= c < GW) or not ok[r, c]: continue
    if np.hypot(x - cx, z - cz) < 25: continue
    if any(np.hypot(x - f['pos_xyz'][0], z - f['pos_xyz'][2]) < 30 for f in frags): continue
    big = rng.random() < 0.15
    frags.append({'pos_xyz': P(r, c), 'size': 'head-sized, 5-15 kg' if big else 'fist-sized, 0.5-2 kg',
                  'note': 'half-buried, rust-brown crust, heavy for its size; bright metal where scraped'})
iron = {'tier': 4, 'name': 'soft iron (meteoritic nickel-iron)',
        'how_worked': 'cold-hammered and ground with hammerstones and sandstone; no smelting. Awls, blades, spear and arrow points, fish hooks.',
        'crater': crater, 'main_mass': {'pos_xyz': crater['center_xyz'], 'size': 'about 1.5 m, several hundred kg',
                                        'note': 'too big to move: chip and hammer pieces off it (slow, loud: draws animals)'},
        'fragments': frags,
        'real_basis': "Holland's Store, a IIAB iron meteorite found in Chattooga County in 1887 (12.2 kg). Real small iron falls rarely leave craters; the crater is exaggerated for gameplay."}

# ---------- copper: deep in two caves behind dangerous dens (deliberately fake, Joe) ----------
dens = {(round(f['pos_xyz'][0]), round(f['pos_xyz'][2])): f['species'] for f in fauna['features'] if f['type'] == 'den'}
caves = [s_ for s_ in res if s_['type'] == 'cave_entrance' and s_['tier'] == 'major']
def den_of(cv): return dens.get((round(cv['pos_xyz'][0]), round(cv['pos_xyz'][2])))
pick = sorted(caves, key=lambda cv: {'short_faced_bear': 0, 'dire_wolf': 1, 'jaguar': 2}.get(den_of(cv), 9))[:2]
copper = []
for k, cv in enumerate(pick):
    copper.append({'tier': 3, 'cave_entrance_xyz': cv['pos_xyz'], 'facing_dir_xz': cv.get('facing_dir_xz'), 'den_at_entrance': den_of(cv),
                   'vein_depth_m': [260, 340][k], 'passage': 'winding limestone passage with a crawl, a pit to climb down and a stream; dark: torch needed',
                   'deposit': 'native copper sheets and nuggets in a calcite vein in the last chamber; a few small nuggets in the cave-stream gravel before it',
                   'note': 'video-game placement (no real copper in this limestone); the real nearest copper is the Ducktown band ~100 km NE'})

# ---------- tier 5: hematite beds + smelter ----------
start_xz = (3440, 3000)
hem = []
for s_ in res:
    if s_['type'] == 'iron_outcrop':
        hem.append({'pos_xyz': s_['pos_xyz'], 'dist_from_start_m': round(float(np.hypot(s_['pos_xyz'][0] - start_xz[0], s_['pos_xyz'][2] - start_xz[1])))})
smelter = {'tier': 5, 'needs': ['hematite ore (Red Mountain beds)', 'charcoal (hardwood: oak, hickory, beech)', 'clay for the furnace and tuyeres', 'a bellows (hide)'],
           'note': 'a bloomery: out of period for 12,500 years ago, the sage\'s late secret. The ore bed 0.7 km from the start is visible early but useless until then.'}

# ---------- clay beds ----------
clay_mask = (ndimage.binary_dilation(swamp, iterations=4) & ~swamp) | (ndimage.binary_dilation(water, iterations=3) & ~water)
clay_mask &= inside & (np.gradient(H, S)[0] ** 2 + np.gradient(H, S)[1] ** 2 < 0.05)
pts = []
for want, m in [(4, clay_mask & summ), (4, clay_mask & ~summ)]:
    rr, cc2 = np.nonzero(m); got = 0
    for i in rng.permutation(len(rr)):
        if got >= want: break
        if all(np.hypot(rr[i] * S - p[2], cc2[i] * S - p[0]) > 600 for p in [q['pos_xyz'] for q in pts]):
            pts.append({'pos_xyz': P(rr[i], cc2[i]), 'kind': 'grey-blue plastic clay in a bank or swamp margin'}); got += 1

json.dump({'coord_note': 'Godot X east, Z south, meters, NW corner origin',
           'progression': {'tier_2': 'chert tools, fur clothing, bow, pottery (clay beds below)',
                           'tier_3': 'copper: recycled from lost sage caches, then mined deep in two caves (placement is game-y)',
                           'tier_4': 'soft iron from the sky-iron crater (cold-hammered)',
                           'tier_5': 'hard iron: hematite + charcoal + clay furnace (smelter)'},
           'soft_iron': iron, 'copper_caves': copper, 'hematite_beds': hem, 'smelter': smelter, 'clay_beds': pts},
          open(f'{MAP}/geology/chattooga_metals.json', 'w'), indent=1)
print('crater', crater['center_xyz'], '| fragments', len(frags), '| copper caves', [(c['cave_entrance_xyz'][0], c['cave_entrance_xyz'][2], c['den_at_entrance']) for c in copper],
      '| clay', len(pts))

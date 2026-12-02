"""Map v3 test patch, step 3: regions, thresholds, the coast tutorial places, burrows, the carapace shelter, start points.
DO NOT PULL. Usage: python build_patch_places.py <map_dir>"""
import sys, os, json
import numpy as np
from scipy import ndimage
from skimage import measure
from PIL import Image

MAP = sys.argv[1]; WORK = f'{MAP}/work/v3'; OUT = f'{MAP}/v3'
meta = json.load(open(f'{WORK}/patch_meta.json')); S = meta['grid_m']; Z0 = meta['z0']
H = np.load(f'{WORK}/patch_carved.npy').astype('float64'); W = np.load(f'{WORK}/patch_wsurf.npy').astype('float64')
sea = np.load(f'{WORK}/patch_sea.npy'); w_heart, w_swamp, w_coast, w_shore = np.load(f'{WORK}/patch_w.npy').astype('float64')
NZ, NX = H.shape; wet = W > -5
rng = np.random.default_rng(41)
def xz(r, c): return [round(float(c) * S, 1), round(float(r) * S + Z0, 1)]
def P(r, c): return [round(float(c) * S, 1), round(float(H[int(r), int(c)]), 2), round(float(r) * S + Z0, 1)]
gy, gx = np.gradient(ndimage.gaussian_filter(H, 1.5), S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
rr, cc = np.indices((NZ, NX))

# ---------- regions ----------
REG = {0: 'sea', 1: 'coast', 2: 'swamp', 3: 'beech_heart', 4: 'south_lookout'}
reg = np.zeros((NZ, NX), np.uint8)
reg[(w_coast + w_shore) >= np.maximum(w_swamp, w_heart)] = 1
reg[(w_swamp > w_coast + w_shore) & (w_swamp >= w_heart)] = 2
reg[(w_heart > w_swamp) & (w_heart > w_coast + w_shore)] = 3
mesa = (ndimage.gaussian_filter(H, 6) > 150) & (cc * S < 3400) & (reg == 3)
mesa = ndimage.binary_closing(mesa, iterations=10)
reg[mesa | ((reg == 3) & (cc * S < 2700) & (ndimage.gaussian_filter(H, 6) > 110))] = 4
reg[sea] = 0
reg = ndimage.median_filter(reg, 9)
np.save(f'{WORK}/patch_mesa_w.npy', ndimage.gaussian_filter((reg == 4).astype('float32'), 40).astype('float16'))   # soft mesa weight (~150 m blend)
thresholds = []
for a, b, name in [(1, 2, 'coast → swamp (the fog line)'), (2, 3, 'swamp → Beech Heart (rising onto the terraces)'),
                   (2, 4, 'swamp → South Lookout (the mesa\'s cliff nose)'), (3, 4, 'Beech Heart → South Lookout (the bluff)')]:
    m = (reg == a) & ndimage.binary_dilation(reg == b, iterations=2)
    for cont in measure.find_contours(ndimage.binary_dilation(m, iterations=2).astype(float), 0.5):
        if len(cont) < 60: continue
        thresholds.append({'from': REG[a], 'to': REG[b], 'name': name, 'line_xz': [xz(r, c) for r, c in cont[::25]]})
Image.fromarray(reg[::4, ::4]).save(f'{OUT}/poi/v3_regions.png') if os.makedirs(f'{OUT}/poi', exist_ok=True) is None else None
share = {REG[k]: round(float((reg == k).sum() * S * S / 1e6), 1) for k in REG}
print('regions km²', share)

# ---------- coast tutorial (five chapters, all within ~1.5 km of the waking spring) ----------
sx, sz = meta['spring_xz']; sr, sc = int((sz - Z0) / S), int(sx / S)
dsp = np.hypot(rr - sr, cc - sc) * S
coast = (reg == 1) & ~wet
def best(mask, score):
    sc_ = np.where(mask, score, -np.inf); i = np.unravel_index(np.argmax(sc_), sc_.shape); return i if np.isfinite(sc_[i]) else None
ridge = ndimage.gaussian_filter(H, 8) - ndimage.gaussian_filter(H, 40)
ch2 = best(coast & (dsp > 300) & (dsp < 520) & (rr < sr) & (slope < 10), ridge)                     # the scrub, up on a sand ridge
shore = (reg == 1) & ndimage.binary_dilation(sea, iterations=4) & ~sea
ch3 = best(shore & (dsp < 1100), -dsp)                                                                # the tide line, nearest beach
flat = ndimage.uniform_filter(slope, 25) < 2.5
d4 = np.hypot(cc * S - 3760, rr * S + Z0 - 8030)
ch4 = best(coast & flat & (d4 < 120), -d4)                                                   # v1: ~(3760, 8030), by Old Shell, ~250 m south of v0
TC = json.load(open(f'{OUT}/water/v3_crossings_and_deep_water.json'))['boardwalk_pool']['trade_camp_xz']
ch5 = (int((TC[1] - Z0) / S), int(TC[0] / S))
chapters = [
    {'n': 1, 'place': 'the blue spring (waking site)', 'pos_xyz': P(sr, sc), 'radius_m': 60, 'note': 'no predators within 400 m; cobbles and reeds on the spring run'},
    {'n': 2, 'place': 'the scrub', 'pos_xyz': P(*ch2), 'radius_m': 120, 'note': 'sand ridge: scrub pine (pitch) and saw palmetto'},
    {'n': 3, 'place': 'the tide line', 'pos_xyz': P(*ch3), 'radius_m': 150, 'note': 'beach: shells, crabs, tide-pool salt; the spring run meets the sea nearby'},
    {'n': 4, 'place': 'the prairie and the tortoise burrows', 'pos_xyz': P(*ch4), 'radius_m': 200, 'note': 'open wet prairie: first hunts; the glyptodont watch spot and the carapace shelter close by'},
    {'n': 5, 'place': 'the north edge: swamp trade camp and boardwalk', 'pos_xyz': P(*ch5), 'radius_m': 80, 'note': 'boardwalk overlooks the marked deep pool (gator water #1); the trader points across the swamp: two causeways and the ford'},
]
for c in chapters: c['dist_from_spring_m'] = int(np.hypot(c['pos_xyz'][0] - sx, c['pos_xyz'][2] - sz))

# ---------- gopher tortoise burrows: clusters on dry sand ridges; one cluster guaranteed near chapter 4 ----------
sand = coast & (slope < 8) & (ridge > -0.3) & (ndimage.distance_transform_edt(~wet) * S > 25)
burrows = []
def cluster(center, n):
    for _ in range(n * 6):
        if n <= 0: break
        r = int(center[0] + rng.normal(0, 25 / S)); c = int(center[1] + rng.normal(0, 25 / S))
        if 0 <= r < NZ and 0 <= c < NX and sand[r, c] and np.hypot(r - ch4[0], c - ch4[1]) * S > 30 and all(np.hypot(c * S - b['pos_xyz'][0], r * S + Z0 - b['pos_xyz'][2]) > 15 for b in burrows):
            g = np.array([gy[r, c], gx[r, c]]); g = -g / max(np.hypot(*g), 1e-6)
            burrows.append({'pos_xyz': P(r, c), 'facing_xz': [round(float(g[1]), 2), round(float(g[0]), 2)]}); n -= 1
sand_save = sand
sand = coast & (slope < 8) & (ndimage.distance_transform_edt(~wet) * S > 25) & (np.hypot(rr - ch4[0], cc - ch4[1]) * S < 150)   # around chapter 4: any dry, gentle ground
near4 = best(sand & (np.hypot(rr - ch4[0], cc - ch4[1]) * S > 50), ridge)
cluster(near4 if near4 else ch4, 6)
sand = sand_save
cands = np.argwhere(sand[::40, ::40]) * 40
for k in rng.permutation(len(cands))[:14]: cluster(tuple(cands[k]), int(rng.integers(3, 7)))

# ---------- the glyptodont carapace shelter (one), and the live herd's set-piece ground ----------
car = best(coast & flat & (np.hypot(rr - ch4[0], cc - ch4[1]) * S > 60) & (np.hypot(rr - ch4[0], cc - ch4[1]) * S < 120), -np.abs(ridge))
dsw = ndimage.distance_transform_edt(reg != 2) * S                       # distance to the swamp
BP = json.load(open(f'{OUT}/water/v3_crossings_and_deep_water.json'))['boardwalk_pool']['center_xz']
d_ch4 = np.hypot(rr - ch4[0], cc - ch4[1]) * S; d_car = np.hypot(rr - car[0], cc - car[1]) * S
d_bp = np.hypot(cc * S - BP[0], rr * S + Z0 - BP[1])
herd = best(coast & flat & (d_ch4 > 120) & (d_ch4 < 150) & (dsw > 250) & (d_bp > 350), -np.abs(d_car - 100) + 0.2 * d_bp)
watch = None
landmarks = [{'name': 'Old Shell (glyptodont carapace)', 'kind': 'shelter', 'pos_xyz': P(*car), 'size_m': [3.2, 2.2, 1.5],
              'note': 'a half-buried glyptodont carapace, enterable; rest and respawn point like the rock shelters; in sight of the live herd'},
             {'name': 'Glyptodont grazing ground', 'kind': 'set_piece_area', 'pos_xyz': P(*herd), 'radius_m': 90,
              'note': 'the live glyptodont set piece (watch it, don\'t crowd it); creature design spawns here'}]

# ---------- start points per act ----------
GB = (3415.0, 4200.0)                      # Map v2's Great Beech, carried over (v2 Z 3000 + 1200)
SPR = json.load(open(f'{OUT}/water/v3_springs.json'))['springs'][0]
dpool_s = np.hypot(rr - sr, cc - sc) * S
okw = (~wet) & (H >= SPR['water_y'] + 0.3) & (dpool_s > SPR['radius_m'] + 3) & (dpool_s < SPR['radius_m'] + 9) & (slope < 12)
wk = best(okw, -np.abs(dpool_s - (SPR['radius_m'] + 5)) - 0.05 * np.abs(rr - (sr + 10)) * S)
starts = {'act1_waking': {'pos_xyz': P(*wk), 'facing': 'toward the spring pool, the sea behind',
                          'height_above_spring_water_m': round(float(H[wk] - SPR['water_y']), 2), 'dist_from_pool_edge_m': round(float(dpool_s[wk] - SPR['radius_m']), 1)},
          'act3_start_at_base': {'pos_xyz': P(int((GB[1] - Z0) / S), int((GB[0] + 25) / S)), 'facing': '-X (west): the Great Beech, South Lookout behind',
                                 'note': 'the "Start at the base" option and the arrival point after the swamp'}}

json.dump({'coord_note': 'Godot X east, Z south, metres; v3 frame; patch covers Z 2600-10000', 'regions': REG, 'km2': share,
           'region_png': 'v3_regions.png (8 m per pixel, origin X 0, Z 2600; value = region id)', 'thresholds': thresholds},
          open(f'{OUT}/poi/v3_regions.json', 'w'), indent=1)
os.makedirs(f'{OUT}/start', exist_ok=True); os.makedirs(f'{OUT}/fauna', exist_ok=True)
json.dump({'coord_note': 'v3 frame', 'chapters': chapters, 'starts': starts}, open(f'{OUT}/start/v3_coast_tutorial.json', 'w'), indent=1)
json.dump({'coord_note': 'v3 frame', 'burrows': burrows, 'guaranteed_near_chapter_4': 6}, open(f'{OUT}/fauna/v3_burrows.json', 'w'), indent=1)
json.dump({'coord_note': 'v3 frame', 'landmarks': landmarks}, open(f'{OUT}/poi/v3_landmarks.json', 'w'), indent=1)
for c in chapters: print('  ch', c['n'], c['place'], c['dist_from_spring_m'], 'm')
n4 = sum(np.hypot(b['pos_xyz'][0] - chapters[3]['pos_xyz'][0], b['pos_xyz'][2] - chapters[3]['pos_xyz'][2]) < 150 for b in burrows)
print('burrows within 150 m of ch4', n4, '| herd ground', landmarks[1]['pos_xyz'], '| ch4-herd m', int(np.hypot(*(np.array(landmarks[1]['pos_xyz'])[[0,2]] - np.array(chapters[3]['pos_xyz'])[[0,2]]))), '| carapace-herd m', int(np.hypot(*(np.array(landmarks[1]['pos_xyz'])[[0,2]] - np.array(landmarks[0]['pos_xyz'])[[0,2]]))))
print('waking start', starts['act1_waking'])
print('burrows', len(burrows), '| thresholds', len(thresholds), '| carapace', landmarks[0]['pos_xyz'])

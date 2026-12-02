"""Map v3 test patch, step 4: ground textures, vegetation and scatter (map data, Dec 1, 2026). DO NOT PULL.
Same formats as Map v2 (ground control R base / G overlay / B blend; trees, undergrowth, pickups and keep-clear rasters;
the same species ids). The Beech Heart and South Lookout carry over v2's own layers; the coast and swamp are new.
Usage: python build_patch_ground.py <map_dir>"""
import sys, os, json
import numpy as np
from scipy import ndimage
from PIL import Image

MAP = sys.argv[1]; WORK = f'{MAP}/work/v3'; OUT = f'{MAP}/v3'
meta = json.load(open(f'{WORK}/patch_meta.json')); S = meta['grid_m']; Z0 = meta['z0']
H = np.load(f'{WORK}/patch_carved.npy').astype('float64'); W = np.load(f'{WORK}/patch_wsurf.npy').astype('float64')
sea = np.load(f'{WORK}/patch_sea.npy'); w_heart, w_swamp, w_coast, w_shore = np.load(f'{WORK}/patch_w.npy').astype('float64')
mesa_w = np.load(f'{WORK}/patch_mesa_w.npy').astype('float64'); chan = np.load(f'{WORK}/patch_chan.npy')
cw = np.load(f'{WORK}/patch_causeways.npy'); CF = json.load(open(f'{WORK}/patch_coast_features.json'))
NZ, NX = H.shape; wet = W > -5
rr, cc = np.indices((NZ, NX)); X = cc * S; Z = rr * S + Z0
gy, gx = np.gradient(ndimage.gaussian_filter(H, 1.5), S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
def fbm(scale_m, seed):
    r = np.random.default_rng(seed); n = r.standard_normal((NZ // 8 + 2, NX // 8 + 2))
    n = ndimage.gaussian_filter(n, max(scale_m / (S * 8) / 3, 0.8)); n = ndimage.zoom(n, 8, order=1)[:NZ, :NX]; return n / n.std()
n1, n2 = fbm(120, 1), fbm(30, 2)
relief = ndimage.gaussian_filter(H, 6) - ndimage.gaussian_filter(H, 60)        # + on ridges and dunes, - in hollows

# ---------- v2 layers for the Beech Heart and South Lookout (v2 Z = v3 Z - 1200) ----------
def from_v2(arr, order=0):
    src_r = (Z[:, 0] - 1200.0) / S; src_c = X[0] / S
    return ndimage.map_coordinates(arr.astype('float64'), [np.repeat(src_r[:, None], NX, 1), np.repeat(src_c[None, :], NZ, 0)], order=order, mode='nearest')
v2_idx = from_v2(np.array(Image.open(f'{MAP}/ground/chattooga_ground_index.png'))).astype(int)
v2_veg = from_v2(np.load(f'{MAP}/work/veg.npy')).astype(int)
heart_like = (w_heart > 0.5) & ~sea

# ---------- ground slots: v2's 0-10, plus the coast and swamp ----------
SLOTS = [  # id, name, texture from art (None = pending), fallback slot
    (0, 'plateau_duff', 'art/textures/ground_plateau_duff.png', None), (1, 'sandy_opening', 'art/textures/ground_sandy_opening.png', None),
    (2, 'lichen_sandstone', 'art/textures/ground_lichen_sandstone.png', None), (3, 'boulder_field', 'art/textures/ground_boulder_field.png', None),
    (4, 'seep_moss', 'art/textures/ground_seep_moss.png', None), (5, 'limestone_rubble', 'art/textures/ground_limestone_rubble.png', None),
    (6, 'beech_litter', 'art/textures/ground_beech_litter.png', None), (7, 'grass_opening', 'art/textures/ground_grass_opening.jpg', None),
    (8, 'bottomland_mud_sedge', 'art/textures/ground_bottomland_mud.jpg', None), (9, 'stream_bank_gravel', 'art/textures/ground_stream_gravel.jpg', None),
    (10, 'ridge_rock', 'art/textures/ground_ridge_rock.jpg', None),
    (11, 'beach_sand', None, 1),             # white quartz beach, shell hash at the tide line
    (12, 'scrub_sand', None, 1),             # bright sand with sand-pine needles and palmetto litter between shrubs
    (13, 'wet_prairie', None, 7),            # low sedge and grass over dark wet sand
    (14, 'swamp_muck', None, 8),             # black peat and leaf muck, cedar needles
    (15, 'dune_grass_sand', None, 1),        # dune sand under sea oats / bunchgrass
    (16, 'sea_floor', None, 1),              # rippled sand under shallow water
]
NS = len(SLOTS)
idx = np.full((NZ, NX), 6, 'uint8')
idx[heart_like] = v2_idx[heart_like]
coast_m = ((w_coast + w_shore) > 0.5) & ~sea & ~heart_like
swamp_m = (w_swamp > 0.5) & ~heart_like & ~sea
# shoreline distance
d_sea = ndimage.distance_transform_edt(~sea) * S
# coast
scrub = coast_m & ((relief > 0.25) | (H > 14) & (relief > -0.5))
prairie = coast_m & ~scrub
idx[prairie] = 13
idx[scrub] = 12
idx[coast_m & (n1 > 1.1) & (relief > 0.4)] = 1                                   # bare blowouts on the ridges
dune = coast_m & (d_sea < 320) & ((relief > 0.3) | (slope > 5))
idx[dune] = 15
idx[coast_m & (d_sea < 45) & (H < 3.0)] = 11                                     # the beach
for q in CF['pine_islands']:
    dq = np.hypot(X - q['x'], Z - q['z']) / q['radius_m']
    idx[(dq < 0.75 + 0.15 * n2) & coast_m] = 0                                    # needle duff under the island pines
for q in CF['sinkholes']:
    dq = np.hypot(X - q['x'], Z - q['z'])
    idx[(dq < q['radius_m'] * 1.15) & ~sea] = 5                                   # limestone rubble: the coast's stone (with the spring run)
# swamp
d_wet = ndimage.distance_transform_edt(~wet) * S
idx[swamp_m] = 8                                                                 # mud and sedge on most dry swamp ground
idx[swamp_m & (d_wet < 25 + 10 * n2)] = 14                                       # black muck only near the water
hammock = swamp_m & ~wet & (relief > 0.35)
idx[hammock | (swamp_m & ~wet & (n1 > 0.7) & (d_wet > 30))] = 0                  # cedar and bay duff on the hammocks and drier patches
idx[cw] = 1                                                                     # the causeways: sand ridges
idx[ndimage.binary_dilation(cw, iterations=3) & ~cw & ~wet] = 15
# water and channels
idx[chan & ~sea & ~swamp_m] = 9
spr = json.load(open(f'{OUT}/water/v3_springs.json'))['springs'][0]
dsp = np.hypot(X - spr['center_xz'][0], Z - spr['center_xz'][1])
idx[(dsp < spr['radius_m'] + 10) & ~wet] = 4                                     # seep moss round the waking spring
idx[(dsp < spr['radius_m'] + 3) & ~wet] = 5                                      # its limestone lip (the first cobbles)
idx[sea] = 16

# soft blend (as v2): top-2 slots of blurred one-hot weights; wide noisy blends between the regions' ground
best1 = np.full((NZ, NX), -1.0, 'float32'); best2 = np.full((NZ, NX), -1.0, 'float32')
id1 = np.zeros((NZ, NX), 'uint8'); id2 = np.zeros((NZ, NX), 'uint8')
WIDE = {6: 9.0, 7: 9.0, 12: 8.0, 13: 10.0, 14: 7.0, 15: 6.0, 0: 5.0}
for k in range(NS):
    m = (idx == k)
    if not m.any(): continue
    w = ndimage.gaussian_filter(m.astype('float32'), WIDE.get(k, 3.0)) * np.clip(1 + 0.35 * n2.astype('float32') + 0.2 * n1.astype('float32') * (1 if k % 2 else -1), 0.3, None)
    gt1 = w > best1; gt2 = ~gt1 & (w > best2)
    best2 = np.where(gt1, best1, np.where(gt2, w, best2)); id2 = np.where(gt1, id1, np.where(gt2, k, id2)).astype('uint8')
    best1 = np.where(gt1, w, best1); id1 = np.where(gt1, k, id1).astype('uint8')
blend = np.clip(best2 / np.maximum(best1 + best2, 1e-6), 0, 0.5) * 255
blend = np.where(best2 <= 0.02, 0, blend).astype('uint8'); id2 = np.where(blend == 0, id1, id2)
os.makedirs(f'{OUT}/ground', exist_ok=True)
Image.fromarray(np.stack([id1, id2, blend], -1)).save(f'{OUT}/ground/v3_ground_control.png')
Image.fromarray(id1).save(f'{OUT}/ground/v3_ground_index.png')
share = {SLOTS[k][1]: round(float((id1 == k).mean() * 100), 1) for k in range(NS) if (id1 == k).any()}
json.dump({'coord_note': 'v3 frame; 2 m cells; first row Z = 2600', 'format': 'as Map v2: R = base slot, G = overlay slot, B = blend 0-127 (Terrain3D: base<<27 | overlay<<22 | blend<<14)',
           'slots': [{'id': i, 'name': n, 'texture': t, 'fallback_slot': f} for i, n, t, f in SLOTS], 'share_pct': share,
           'pending_for_art': [n for i, n, t, f in SLOTS if t is None]}, open(f'{OUT}/ground/v3_ground.json', 'w'), indent=1)
print('ground share %', share)

# ---------- vegetation zones (v2 ids 1-10 carry over; 11-17 new) ----------
VZ = {11: 'Coast scrub (sand pine, scrub oak, saw palmetto)', 12: 'Wet prairie (sedge, bunchgrass, scattered slash pine)',
      13: 'Pine island (slash pine clump, palmetto, gallberry)', 14: 'Beach and dunes (sea oats, bunchgrass; no trees)',
      15: 'Swamp forest (Atlantic white cedar, bay, shrub bog)', 16: 'Canebrake (river cane)', 17: 'Sedge marsh and open water (sedge, arrowhead, pickerelweed)'}
veg = np.zeros((NZ, NX), 'uint8')
veg[heart_like] = v2_veg[heart_like]
veg[scrub] = 11; veg[prairie] = 12; veg[dune | (coast_m & (d_sea < 45))] = 14
for q in CF['pine_islands']:
    veg[(np.hypot(X - q['x'], Z - q['z']) / q['radius_m'] < 0.8 + 0.15 * n2) & coast_m] = 13
veg[swamp_m] = 15
veg[swamp_m & (wet | (ndimage.distance_transform_edt(~wet) * S < 6))] = 17
cane = (swamp_m | (coast_m & (ndimage.distance_transform_edt(~swamp_m) * S < 60))) & ~wet & (ndimage.distance_transform_edt(~wet) * S < 40) & (n1 > -0.2) & ~hammock
cane |= (swamp_m & ~wet & (ndimage.distance_transform_edt(~(chan | wet)) * S < 25) & (n2 > 0.3))
veg[cane & ~cw] = 16
veg[(sea | (wet & ~swamp_m))] = 8
os.makedirs(f'{OUT}/vegetation', exist_ok=True)
Image.fromarray(veg).save(f'{OUT}/vegetation/v3_vegetation_index.png')
v2z = json.load(open(f'{MAP}/vegetation/chattooga_vegetation_zones.json'))['zones']
json.dump({'coord_note': 'v3 frame; 2 m cells; first row Z = 2600', 'zones': {**v2z, **{str(k): v for k, v in VZ.items()}},
           'share_pct': {str(k): round(float((veg == k).mean() * 100), 1) for k in range(18) if (veg == k).any()}}, open(f'{OUT}/vegetation/v3_vegetation_zones.json', 'w'), indent=1)

# ---------- scatter (4 m rasters as v2) ----------
SPECIES_NEW = [{'id': 15, 'name': 'Sand pine', 'height_m': [5, 12], 'note': 'scrub ridges; pitch'}, {'id': 16, 'name': 'Slash pine', 'height_m': [15, 28], 'note': 'pine islands, prairie edges; pitch'},
               {'id': 17, 'name': 'Scrub oak (myrtle / sand live oak)', 'height_m': [2, 6], 'note': 'shrubby; acorns'},
               {'id': 18, 'name': 'Cabbage palm (one warm pocket by the spring; STRETCH)', 'height_m': [6, 12], 'note': 'research: later-era stretch'},
               {'id': 19, 'name': 'Red bay / sweet bay', 'height_m': [5, 14], 'note': 'swamp forest understory'}]
tree_dens = np.zeros((NZ, NX)); sp1 = np.zeros((NZ, NX), 'uint8'); sp2 = np.zeros((NZ, NX), 'uint8')
v2t = np.array(Image.open(f'{MAP}/scatter/chattooga_trees.png')).astype('float64')
def from_v2_4m(ch):
    src_r = (Z[:, 0] - 1200.0) / 4.0; src_c = X[0] / 4.0
    return ndimage.map_coordinates(ch, [np.repeat(src_r[:, None], NX, 1), np.repeat(src_c[None, :], NZ, 0)], order=0, mode='nearest')
for k, arr in enumerate((tree_dens, sp1, sp2)):
    arr[heart_like] = from_v2_4m(v2t[..., k])[heart_like] * (2.0 if k == 0 else 1)
def put(mask, dens, a, b):
    tree_dens[mask] = dens[mask] if np.ndim(dens) else dens; sp1[mask] = a; sp2[mask] = b
put(veg == 11, np.clip(90 + 60 * n1, 20, 180), 15, 17)         # scrub: sand pine over scrub oak, patchy
put(veg == 12, np.clip(6 + 8 * n1, 0, 20), 16, 16)             # wet prairie: a few slash pines
put(veg == 13, np.clip(260 + 80 * n2, 150, 380), 16, 15)       # pine islands
put(veg == 14, 0.0, 0, 0)
put(veg == 15, np.clip(320 + 120 * n1, 150, 520), 13, 19)      # cedar swamp forest
put(veg == 16, 0.0, 0, 0); put(veg == 17, 0.0, 0, 0)
spr_pocket = (dsp > 30) & (dsp < 160) & coast_m & (n1 > -0.3)
put(spr_pocket & (veg == 11), np.full((NZ, NX), 40.0), 18, 15)   # the one cabbage-palm pocket by the waking spring
tree_dens[wet | sea | cw] = 0
grass = np.zeros((NZ, NX)); shrub = np.zeros((NZ, NX)); special = np.zeros((NZ, NX))
v2u = np.array(Image.open(f'{MAP}/scatter/chattooga_undergrowth.png')).astype('float64')
grass[heart_like] = from_v2_4m(v2u[..., 0])[heart_like] * 0.5; shrub[heart_like] = from_v2_4m(v2u[..., 1])[heart_like] * 0.25
grass[veg == 12] = 60 + 20 * np.clip(n2[veg == 12], -1, 1); grass[veg == 14] = 18; grass[veg == 11] = 8; grass[veg == 17] = 70; grass[veg == 15] = 6; grass[veg == 13] = 25
shrub[veg == 11] = 22; shrub[veg == 13] = 14; shrub[veg == 15] = 18; shrub[veg == 12] = 2
special[veg == 11] = 14 + 6 * np.clip(n2[veg == 11], -1, 1)     # saw palmetto clumps per 100 m2 (the coast's fibre)
special[veg == 13] = 10; special[veg == 12] = 1.5
special[veg == 16] = 40                                          # river cane stems-clusters per 100 m2 (canebrake)
grass[wet | sea] = 0; shrub[wet | sea] = 0; special[sea | (wet & (veg != 16))] = 0
# keep-clear: causeway crests, tutorial stops, the camp and boardwalk, the spring, burrows, water
keep = np.zeros((NZ, NX), bool); keep_g = np.zeros((NZ, NX), bool)
keep |= cw | wet | sea
T = json.load(open(f'{OUT}/start/v3_coast_tutorial.json')); BW = json.load(open(f'{OUT}/water/v3_crossings_and_deep_water.json'))['boardwalk_pool']
for c in T['chapters']:
    d_ = np.hypot(X - c['pos_xyz'][0], Z - c['pos_xyz'][2]); keep |= d_ < 14; keep_g |= d_ < 4
for s_ in T['starts'].values():
    d_ = np.hypot(X - s_['pos_xyz'][0], Z - s_['pos_xyz'][2]); keep |= d_ < 10
tcx, tcz = BW['trade_camp_xz']; d_ = np.hypot(X - tcx, Z - tcz); keep |= d_ < 40; keep_g |= d_ < 15
for b in json.load(open(f'{OUT}/fauna/v3_burrows.json'))['burrows']:
    keep |= np.hypot(X - b['pos_xyz'][0], Z - b['pos_xyz'][2]) < 3
for lm in json.load(open(f'{OUT}/poi/v3_landmarks.json'))['landmarks']:
    keep |= np.hypot(X - lm['pos_xyz'][0], Z - lm['pos_xyz'][2]) < (8 if lm['kind'] == 'shelter' else 25)
keep |= dsp < spr['radius_m'] + 4
keep_g |= wet | sea | ndimage.binary_dilation(cw, iterations=1)
tree_dens[keep] = 0; shrub[keep] = 0; special[keep & (veg != 16)] = 0; grass[keep_g] = 0
# pickups: sticks under trees; stones ONLY at the spring run and the sinkholes on the coast (systems design); shells on the tide line
sticks = np.clip(tree_dens / 60, 0, 6); stones = np.zeros((NZ, NX)); shells = np.zeros((NZ, NX))
stones[heart_like] = from_v2_4m(np.array(Image.open(f'{MAP}/scatter/chattooga_pickups.png')).astype('float64')[..., 1])[heart_like] * 0.1
run = [s_ for s_ in json.load(open(f'{OUT}/water/v3_streams.json'))['streams'] if s_['kind'] == 'spring_run'][0]
rp = np.array(run['points_xyz']); runm = np.zeros((NZ, NX), bool)
runm[np.clip(((rp[:, 2] - Z0) / S).astype(int), 0, NZ - 1), np.clip((rp[:, 0] / S).astype(int), 0, NX - 1)] = True
runm = ndimage.binary_dilation(runm, iterations=3)
stones[runm] = 6.0
for q in CF['sinkholes']: stones[np.hypot(X - q['x'], Z - q['z']) < q['radius_m']] = 5.0
shells[(d_sea < 25) & coast_m] = 8.0; shells[(d_sea < 25) & coast_m & (n2 > 0.8)] = 16.0
saplings = np.where(coast_m | swamp_m, np.clip(tree_dens / 80, 0, 3), 0)
saplings[heart_like] = from_v2_4m(np.array(Image.open(f'{MAP}/scatter/chattooga_pickups.png')).astype('float64')[..., 2])[heart_like] * 0.1
def to4(a): return ndimage.zoom(a, 0.5, order=1)
os.makedirs(f'{OUT}/scatter', exist_ok=True)
u8 = lambda a: np.clip(np.round(a), 0, 255).astype('uint8')
Image.fromarray(np.stack([u8(to4(tree_dens) / 2.0), to4(sp1.astype(float)).round().astype('uint8'), to4(sp2.astype(float)).round().astype('uint8')], -1)).save(f'{OUT}/scatter/v3_trees.png')
Image.fromarray(np.stack([u8(to4(grass) / 0.5), u8(to4(shrub) / 0.25), u8(to4(special) / 0.25)], -1)).save(f'{OUT}/scatter/v3_undergrowth.png')
Image.fromarray(np.stack([u8(to4(sticks) / 0.1), u8(to4(stones) / 0.1), u8(to4(saplings) / 0.1), u8(to4(shells) / 0.1)], -1)).save(f'{OUT}/scatter/v3_pickups.png')
Image.fromarray(np.stack([keep, keep_g, np.zeros_like(keep)], -1).astype('uint8') * 255).save(f'{OUT}/scatter/v3_keep_clear.png')
v2species = json.load(open(f'{MAP}/scatter/chattooga_scatter.json'))['species']
area_ha = lambda m: m.sum() * S * S / 1e4
budget = {'trees': int((tree_dens * S * S / 1e4).sum()), 'palmetto_clumps': int((special * (veg != 16) * S * S / 100).sum()),
          'cane_clusters': int((special * (veg == 16) * S * S / 100).sum()), 'grass_sedge_tufts': int((grass * S * S / 100).sum()),
          'shrubs': int((shrub * S * S / 100).sum()), 'shells': int((shells * S * S / 100).sum()), 'coast_stones': int((stones * coast_m * S * S / 100).sum())}
json.dump({'coord_note': 'v3 frame; 4 m rasters: pixel (r, c) covers X 4c..4c+4, Z 2600+4r..; 2 m rasters as the heightmap',
           'trees_png': {'res_m': 4, 'R': 'trees per hectare = R * 2.0', 'G': 'dominant species id', 'B': 'second species id (mix ~70/30)'},
           'species': v2species + SPECIES_NEW,
           'undergrowth_png': {'res_m': 4, 'R': 'grass and sedge tufts per 100 m2 = R * 0.5', 'G': 'ferns and shrubs per 100 m2 = G * 0.25',
                               'B': 'NEW: saw palmetto clumps (coast) or river cane clusters (veg zone 16) per 100 m2 = B * 0.25'},
           'pickups_png': {'res_m': 4, 'R': 'loose sticks per 100 m2 = R * 0.1', 'G': 'loose stones per 100 m2 = G * 0.1 (on the coast ONLY at the spring run and the sinkholes)',
                           'B': 'straight saplings per 100 m2 = B * 0.1', 'A': 'NEW: shells (whelk, quahog, oyster) per 100 m2 = A * 0.1, on the tide line'},
           'keep_clear_png': {'res_m': 2, 'R': '255 = no trees, shrubs or big scatter (causeway crests, tutorial stops 14 m, starts 10 m, trade camp 40 m, burrows 3 m, the shell shelter 8 m, the herd ground 25 m, the spring, water)',
                              'G': '255 = no grass either (water, causeway crests, stop centres, camp centre)'},
           'budget_expected_counts': budget}, open(f'{OUT}/scatter/v3_scatter.json', 'w'), indent=1)
print('veg zones %', json.load(open(f'{OUT}/vegetation/v3_vegetation_zones.json'))['share_pct'])
print('budget', budget)

# ---------- preview: ground (base/overlay blend) with relief and tree density ----------
pal = np.array([(70, 52, 36), (205, 190, 150), (170, 165, 140), (140, 120, 95), (70, 150, 60), (150, 150, 150), (170, 110, 60), (190, 180, 110),
                (90, 100, 70), (120, 115, 100), (110, 100, 90), (240, 232, 205), (222, 208, 160), (150, 160, 95), (55, 60, 45), (215, 200, 150), (60, 110, 160)], 'float32')
d = 4
a1, a2, bl = id1[::d, ::d], id2[::d, ::d], blend[::d, ::d, None] / 255.0
img = pal[a1] * (1 - bl) + pal[a2] * bl
g_y, g_x = np.gradient(H[::d, ::d], S * d); sl_ = np.arctan(np.hypot(g_x, g_y) * 2); asp = np.arctan2(-g_x, g_y)
hs = np.clip(np.sin(np.radians(40)) * np.cos(sl_) + np.cos(np.radians(40)) * np.sin(sl_) * np.cos(np.radians(315) - asp), 0, 1)
img = img * (0.55 + 0.6 * hs[..., None]) * (1 - 0.35 * np.clip(tree_dens[::d, ::d] / 400, 0, 1))[..., None]
img[wet[::d, ::d] & ~sea[::d, ::d]] = (40, 95, 150)
Image.fromarray(np.clip(img, 0, 255).astype('uint8')).save(f'{OUT}/ground/v3_ground_preview.png')

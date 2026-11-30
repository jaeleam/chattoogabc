"""Scatter maps for the build chat: trees (density + species), undergrowth, small scatter per ground slot, boulders
(with real units), one combined keep-clear mask, crafting pickups, and an instance budget.
Runs last (after build_ground and build_poi).

Outputs (map/scatter/), rasters at 4 m per pixel unless noted, same frame (X east, Z south, NW corner at origin):
- chattooga_trees.png        R = trees per hectare (value * TREE_SCALE), G = dominant species id, B = second species id
- chattooga_undergrowth.png  R = grass/sedge tufts per 100 m2 (value * GRASS_SCALE), G = ferns/shrubs per 100 m2 (* FERN_SCALE)
- chattooga_pickups.png      R = loose sticks per 100 m2 (* PICK_SCALE), G = loose stones per 100 m2 (* PICK_SCALE)
- chattooga_boulders.png     2 m per pixel. R = boulders per 100 m2 (value * BOULDER_SCALE), G = max size class 1-4
- chattooga_keep_clear.png   2 m per pixel. R = 255: no trees, boulders or big scatter; G = 255: no grass/undergrowth either
- chattooga_hero_trees.json  points
- chattooga_scatter.json     scales, species table, small-scatter table per ground slot, boulder units, budget
Usage: python build_scatter.py <map_dir>"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import WORK
import numpy as np
from scipy import ndimage
from PIL import Image
import mapxform as M

MAP = sys.argv[1]; OUT = f'{MAP}/scatter'; os.makedirs(OUT, exist_ok=True)
S = M.SPACING
H = np.load(f'{WORK}/carved.npy').astype('float64'); GH, GW = H.shape
veg = np.load(f'{WORK}/veg.npy'); inside = np.load(f'{WORK}/inside.npy'); water = np.load(f'{WORK}/water.npy')
swamp = np.load(f'{WORK}/swamp.npy'); corr = np.load(f'{WORK}/escarpment_corridors.npy'); trails = np.load(f'{WORK}/trails.npy')
barrier = np.load(f'{WORK}/escarpment_barrier.npy'); sanct = np.load(f'{WORK}/sanctuary_px.npy'); crest = np.load(f'{WORK}/crest_px.npy')
bdens = np.load(f'{WORK}/boulder_dens.npy'); bsize = np.load(f'{WORK}/boulder_size.npy'); summ = np.load(f'{WORK}/summ_region.npy')
gbrow = np.load(f'{WORK}/gbrow.npy')
ctrl = np.array(Image.open(f'{MAP}/ground/chattooga_ground_index.png'))
reg = np.array(Image.open(f'{MAP}/poi/chattooga_regions.png'))
poi = json.load(open(f'{MAP}/poi/chattooga_poi.json')); camps = json.load(open(f'{MAP}/people/chattooga_camps.json'))['camps']
ground = json.load(open(f'{MAP}/ground/chattooga_ground.json')); fauna = json.load(open(f'{MAP}/fauna/chattooga_fauna.json'))
esc = json.load(open(f'{MAP}/terrain/chattooga_escarpment.json'))
rng = np.random.default_rng(53)
Hs = ndimage.gaussian_filter(H, 2); gy, gx = np.gradient(Hs, S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
a = np.radians(M.ANGLE); northness = (gy * np.cos(a) + gx * np.sin(a)) / np.maximum(np.hypot(gx, gy), 1e-6); northness[slope < 3] = 0
cc = np.arange(GW)[None, :]

def fbm(scale_px, octaves=3):
    out = np.zeros((GH, GW)); amp = 1; tot = 0
    for o in range(octaves):
        s = max(2, int(scale_px / 2 ** o))
        small = rng.random((GH // s + 2, GW // s + 2))
        out += amp * ndimage.zoom(small, s, order=1)[:GH, :GW]; tot += amp; amp *= 0.5
    out /= tot
    return (out - out.mean()) / out.std()
n1, n2, n3 = fbm(80), fbm(25), fbm(40)

def disk_mask(points, radius_m):
    m = np.zeros((GH, GW), bool)
    for x, z in points:
        r, c = int(z / S), int(x / S)
        if 0 <= r < GH and 0 <= c < GW: m[r, c] = True
    return ndimage.distance_transform_edt(~m) * S < radius_m if m.any() else m

# ---------- keep-clear (2 m) ----------
fords = [(f['pos_xyz'][0], f['pos_xyz'][2]) for f in fauna['features'] if f['type'] == 'ford']
camp_r = {'settled_camp': 60, 'nomadic_camp': 25, 'hostile_camp': 20}
kc_hard = (ndimage.binary_dilation(corr, iterations=2) | ndimage.binary_dilation(water, iterations=int(3 / S)) | swamp
           | ndimage.binary_dilation(trails, iterations=1) | disk_mask(fords, 15))
for t, rad in camp_r.items():
    kc_hard |= disk_mask([(q['pos_xyz'][0], q['pos_xyz'][2]) for q in camps if q['type'] == t], rad)
kc_hard |= disk_mask([(q['pos_xyz'][0], q['pos_xyz'][2]) for q in ground['rock_shelters']], 15)
kc_hard |= disk_mask([(l['pos_xyz'][0], l['pos_xyz'][2]) for l in poi['landmarks']], 20)
kc_hard |= disk_mask([(p['pos_xyz'][0], p['pos_xyz'][2]) for p in poi['pois']], 8)
for r_ in esc['routes']:
    kc_hard |= disk_mask([(p[0], p[2]) for p in r_['points_xyz']], 8)
kc_soft = (ndimage.binary_dilation(water, iterations=1) | disk_mask([(q['pos_xyz'][0], q['pos_xyz'][2]) for q in camps if q['type'] == 'settled_camp'], 25)
           | trails | corr)
Image.fromarray(np.stack([kc_hard.astype('uint8') * 255, kc_soft.astype('uint8') * 255, np.zeros((GH, GW), 'uint8')], -1)).save(f'{OUT}/chattooga_keep_clear.png')

# ---------- trees ----------
SPECIES = [  # id, name, height range m, notes (matches claude/seven-sages-plant-list.md)
    (1, 'American beech', (14, 28), 'signature tree; smooth grey bark, copper leaves held into winter'),
    (2, 'Hophornbeam / ironwood', (6, 14), 'understory'),
    (3, 'Oak', (15, 28), 'dry slopes, ridges, opening edges; brown leaves hanging on'),
    (4, 'Eastern hemlock', (15, 30), 'coves, north slopes, plateau; dark evergreen'),
    (5, 'Eastern white pine', (18, 35), 'plateau tops and ridges'),
    (6, 'Jack pine', (3, 15), 'plateau savanna clumps and the brow; twisted, flat-topped (art: brow sets built; parkland 4/9/15 m sheet ready)'),
    (7, 'Red spruce (relic)', (12, 22), 'rare; coldest north-facing plateau hollows (art: spruce sheet)'),
    (8, 'Hickory', (15, 26), 'scattered in beech forest'),
    (9, 'Elm / ash', (12, 25), 'banks and bottomland edges'),
    (10, 'Magnolia', (8, 18), 'cove forest'),
    (11, 'Alder / willow', (3, 10), 'shrubby; creek banks, bottomland, marsh edges'),
    (12, 'Birch', (8, 18), 'bottomland'),
    (13, 'Atlantic white cedar', (10, 20), 'dark spires in spring-fed swamps (Summerville Bottoms)'),
    (14, 'Dead snag', (6, 20), 'standing dead trunk (art: jack pine snags); burned glades, barrens'),
]
dens = np.zeros((GH, GW)); dom = np.zeros((GH, GW), 'uint8'); sec = np.zeros((GH, GW), 'uint8')
def setz(m, d, d1, s2):
    dens[m] = d; dom[m] = d1; sec[m] = s2
dry = (northness < -0.2) & (slope > 6)
setz(veg == 2, 260, 1, 2)                                                    # beech-hophornbeam forest
setz((veg == 2) & dry, 240, 1, 3)                                            # oak on dry slopes
setz((veg == 2) & (n3 > 1.0), 250, 1, 8)                                     # hickory pockets
setz(veg == 3, 300, 4, 1)                                                    # plateau mixed forest: hemlock + beech
setz((veg == 3) & (dry | (n1 > 0.4)), 280, 5, 1)                             # white pine on drier ground
setz((veg == 3) & (northness > 0.5) & (slope > 4) & (reg == 1) & (n2 > 0.9), 260, 4, 7)   # rare spruce relics
setz(veg == 4, 280, 1, 10); setz((veg == 4) & (northness > 0.2), 280, 4, 10)  # cove forest: beech/hemlock + magnolia
setz(veg == 5, 200, 11, 12); setz((veg == 5) & (n2 > 0.5), 200, 9, 11)       # bottomland
setz(veg == 6, 15, 11, 13)                                                   # marsh: a few willows
setz(veg == 7, 35, 6, 3); setz((veg == 7) & (reg != 1) & (reg != 2), 35, 3, 5)  # barrens: stunted pine / oak scrub
setz(veg == 9, 90, 3, 1); setz((veg == 9) & (northness > 0.2), 90, 4, 1)     # talus woodland: sparse so the bluff shows
setz(veg == 1, 6, 3, 1)                                                      # openings: a lone tree here and there
savanna = veg == 10; clumps = np.load(f'{WORK}/savanna_clumps.npy')
setz(savanna, 6, 6, 14)                                                      # savanna: scattered lone jack pines and snags
setz(savanna & clumps, 230, 6, 5)                                            # jack pine clumps (some white pine)
setz(savanna & ~clumps & (n3 > 1.6), 25, 14, 6)                              # burn scars: charred snags
brow_band = (ctrl == 2) & (reg == 1)
setz(brow_band, 55, 6, 5)                                                    # brow: twisted jack pines
setz((veg == 6) & summ & (n2 > 0.3), 60, 13, 11)                             # cedar spires in the Bottoms swamps
dens *= np.clip(1 + 0.3 * n1, 0.4, 1.6)                                      # natural variation
glades = disk_mask([(p['pos_xyz'][0], p['pos_xyz'][2]) for p in poi['pois'] if p['type'] == 'burned_glade'], 45)
dens[glades] = 4; dom[glades] = 14; sec[glades] = 3                          # burned glades: a few snags
dens[sanct & (n2 < 0.8)] *= 0.12                                             # sanctuary tops: mostly clear build ground
dens[ndimage.binary_dilation(barrier, iterations=2)] = 0                     # nothing on the bluff face itself
dens[kc_hard | ~inside] = 0
TREE_SCALE = 2.0                                                             # R * 2 = trees per hectare (max 510)
def down(a_, f=2, how='mean'):
    h_, w_ = a_.shape[0] // f * f, a_.shape[1] // f * f
    b_ = a_[:h_, :w_].reshape(h_ // f, f, w_ // f, f)
    return b_.mean(axis=(1, 3)) if how == 'mean' else b_[:, 0, :, 0]
trees_img = np.stack([np.clip(down(dens) / TREE_SCALE, 0, 255).astype('uint8'), down(dom, how='pick'), down(sec, how='pick')], -1)
Image.fromarray(trees_img).save(f'{OUT}/chattooga_trees.png')

hero = []
for l in poi['landmarks']:
    if l['name'] in ('Great Beech', 'Lightning Pine', 'Cedar Spring'):
        hero.append({'name': l['name'], 'pos_xyz': l['pos_xyz'], 'species': {'Great Beech': 1, 'Lightning Pine': 14, 'Cedar Spring': 13}[l['name']],
                     'height_m': {'Great Beech': 34, 'Lightning Pine': 32, 'Cedar Spring': 22}[l['name']],
                     'note': {'Great Beech': 'one enormous lone beech', 'Lightning Pine': 'huge dead pine, split and blackened',
                              'Cedar Spring': 'grove of 8-12 cedar spires around the spring'}[l['name']]})
for p in poi['pois']:
    if p['type'] == 'giant_beech':
        hero.append({'name': 'giant beech', 'pos_xyz': p['pos_xyz'], 'species': 1, 'height_m': 30, 'note': 'old giant with a hollow base'})
    elif p['type'] == 'burned_glade':
        hero.append({'name': 'burned snag', 'pos_xyz': p['pos_xyz'], 'species': 14, 'height_m': 16, 'note': 'charred standing trunk at the glade centre'})
json.dump({'coord_note': 'Godot X east, Z south, meters, NW corner origin', 'hero_trees': hero}, open(f'{OUT}/chattooga_hero_trees.json', 'w'), indent=1)

# ---------- undergrowth ----------
grass = np.zeros((GH, GW)); fern = np.zeros((GH, GW))
grass[veg == 1] = 60; grass[veg == 5] = 35; grass[veg == 6] = 70; grass[veg == 7] = 15
grass[savanna] = 55; grass[savanna & clumps] = 10; grass[veg == 2] = 3; grass[veg == 3] = 4; grass[veg == 9] = 4; grass[ctrl == 7] = 60; grass[ctrl == 1] = 25; grass[brow_band] = 20
fern[veg == 2] = 6; fern[veg == 3] = 10; fern[veg == 4] = 25; fern[veg == 9] = 8; fern[veg == 5] = 12; fern[(veg == 3) & (northness > 0.3)] = 18
grass *= np.clip(1 + 0.5 * n2, 0.2, 1.8); fern *= np.clip(1 + 0.5 * n3, 0.2, 1.8)
grass[kc_soft | water | ~inside] = 0; fern[kc_hard | ~inside] = 0
GRASS_SCALE, FERN_SCALE = 0.5, 0.25                                          # R * 0.5 = tufts / 100 m2; G * 0.25 = ferns+shrubs / 100 m2
Image.fromarray(np.stack([np.clip(down(grass) / GRASS_SCALE, 0, 255).astype('uint8'), np.clip(down(fern) / FERN_SCALE, 0, 255).astype('uint8'),
                          np.zeros((GH // 2, GW // 2), 'uint8')], -1)).save(f'{OUT}/chattooga_undergrowth.png')

# ---------- boulders (2 m) ----------
BOULDER_SCALE = 6.0 / 255                                                    # R = 255 -> 6 boulders per 100 m2 (all classes)
bd = bdens.astype('float64').copy(); bs = bsize.copy()
ridge_rock = (ctrl == 10) & np.isin(reg, [4, 6]) & (crest | (slope > 25))  # rock outcrops on ridge crests/steep flanks
bd[ridge_rock] = np.maximum(bd[ridge_rock], 0.25 * np.clip(1 + n2[ridge_rock], 0, 2)); bs[ridge_rock] = np.maximum(bs[ridge_rock], 2)
plat_rock = (reg == 1) & (ctrl == 2) & ~brow_band                            # lichen outcrops on the plateau
bd[plat_rock] = np.maximum(bd[plat_rock], 0.3); bs[plat_rock] = np.maximum(bs[plat_rock], 3)
brow_rock = brow_band
bd[brow_rock] = np.maximum(bd[brow_rock], 0.35 * np.clip(1 + n2[brow_rock], 0, 2)); bs[brow_rock] = np.maximum(bs[brow_rock], 3)
rc_ = [l for l in poi['landmarks'] if l['name'] == 'Rock City']
if rc_:
    city = disk_mask([(rc_[0]['pos_xyz'][0], rc_[0]['pos_xyz'][2])], 130)
    bd[city] = np.maximum(bd[city], 0.9); bs[city] = 4
pav = disk_mask([(p['pos_xyz'][0], p['pos_xyz'][2]) for p in poi['pois'] if p['type'] in ('caprock_pavement', 'rock_ledge_shelter', 'ledge_overlook')], 25)
bd[pav] = np.maximum(bd[pav], 0.3); bs[pav] = np.maximum(bs[pav], 2)
bd = np.clip(bd, 0, 1); bd[kc_hard | ~inside | water] = 0; bs[bd == 0] = 0
Image.fromarray(np.stack([(bd * 255).astype('uint8'), bs.astype('uint8'), np.zeros((GH, GW), 'uint8')], -1)).save(f'{OUT}/chattooga_boulders.png')

# ---------- crafting pickups ----------
sticks = dens / 300.0 * 6 + 3 * disk_mask([(p['pos_xyz'][0], p['pos_xyz'][2]) for p in poi['pois'] if p['type'] == 'deadfall_tangle'], 30)
stones = np.zeros((GH, GW))
stones[ndimage.binary_dilation(water, iterations=int(6 / S)) & ~water] = 8                      # creek gravel bars
stones[np.isin(ctrl, [2, 3, 5, 9, 10])] = np.maximum(stones[np.isin(ctrl, [2, 3, 5, 9, 10])], 4)   # rocky ground
stones[(slope > 20) & (stones == 0)] = 2
sticks *= np.clip(1 + 0.4 * n2, 0.3, 1.7); stones *= np.clip(1 + 0.4 * n3, 0.3, 1.7)
near_camp = disk_mask([(q['pos_xyz'][0], q['pos_xyz'][2]) for q in camps if q['type'] == 'settled_camp'], 400)
sticks[near_camp] = np.maximum(sticks[near_camp], 2); stones[near_camp] = np.maximum(stones[near_camp], 1)   # starter supply near camps
sticks[water | ~inside] = 0; stones[~inside] = 0
# standing saplings (spear, digging stick, frames): forest edges and gaps under the canopy, more at edges
forest = np.isin(veg, [2, 3, 4, 5, 9]) | ((veg == 10) & clumps)
edge = forest & ndimage.binary_dilation(~forest, iterations=int(20 / S))
saplings = np.where(forest, 1.5, 0.0) + np.where(edge, 3.0, 0.0)
saplings *= np.clip(1 + 0.5 * n1, 0.3, 1.8)
saplings[near_camp] = np.maximum(saplings[near_camp], 1.5)
saplings[kc_soft | water | ~inside] = 0
PICK_SCALE = 0.1                                                              # value * 0.1 = pickups per 100 m2
Image.fromarray(np.stack([np.clip(down(sticks) / PICK_SCALE, 0, 255).astype('uint8'), np.clip(down(stones) / PICK_SCALE, 0, 255).astype('uint8'),
                          np.clip(down(saplings) / PICK_SCALE, 0, 255).astype('uint8')], -1)).save(f'{OUT}/chattooga_pickups.png')

# gourd vines (systems design tier 1: the gourd water carrier). Wet ground near streams and springs; 2 charges per vine.
springs_xy = [f['pos_xyz'] for f in fauna['features'] if f['type'] == 'spring']
d_spring = ndimage.distance_transform_edt(~disk_mask([(p_[0], p_[2]) for p_ in springs_xy], 1)) * S if springs_xy else np.full((GH, GW), 1e9)
d_wat = ndimage.distance_transform_edt(~water) * S
wet = ((d_wat < 40) | (d_spring < 60) | ndimage.binary_dilation(swamp, iterations=int(20 / S))) & ~water & ~swamp & (slope < 15) & inside & ~kc_hard
gourds = []
beech = [p_ for p_ in springs_xy if True]
spj = json.load(open(f'{WORK}/spring.json')) if os.path.exists(f'{WORK}/spring.json') else None
if spj:                                                        # one guaranteed at Beech Spring
    r0, c0 = spj['spring_rc']; rr_, cc_ = np.nonzero(wet[max(0, r0 - 15):r0 + 16, max(0, c0 - 15):c0 + 16])
    if len(rr_): k = len(rr_) // 2; r1, c1 = rr_[k] + max(0, r0 - 15), cc_[k] + max(0, c0 - 15)
    else: r1, c1 = r0, c0 + 4
    gourds.append({'pos_xyz': [round(c1 * S, 1), round(float(H[r1, c1]), 2), round(r1 * S, 1)], 'charges': 2, 'note': 'Beech Spring (starting area)'})
rr_, cc_ = np.nonzero(wet[::4, ::4])
for i in rng.permutation(len(rr_)):
    if len(gourds) >= 70: break
    r1, c1 = rr_[i] * 4, cc_[i] * 4
    if all(np.hypot(c1 * S - g['pos_xyz'][0], r1 * S - g['pos_xyz'][2]) > 350 for g in gourds):
        gourds.append({'pos_xyz': [round(c1 * S, 1), round(float(H[r1, c1]), 2), round(r1 * S, 1)], 'charges': 2,
                       'note': 'near a spring' if d_spring[r1, c1] < 60 else ('swamp edge' if swamp[max(0, r1 - 10):r1 + 10, max(0, c1 - 10):c1 + 10].any() else 'creek bank')})
json.dump({'coord_note': 'Godot X east, Z south, meters, NW corner origin',
           'what': 'gourd vines (wild gourd / bottle-gourd stand-in) for the tier-1 gourd water carrier (systems design spec); 2 charges per vine',
           'vines': gourds}, open(f'{OUT}/chattooga_gourds.json', 'w'), indent=1)

# ---------- budget ----------
cell_ha = S * S / 1e4; cell_100 = S * S / 100
budget = {
    'trees': int((dens * cell_ha).sum()),
    'hero_trees': len(hero),
    'boulders_all_classes': int((bd * 6.0 * cell_100).sum()),
    'boulders_giant_class4_zone_share_pct': round(float(((bs == 4) & (bd > 0)).sum() / max((bd > 0).sum(), 1) * 100), 1),
    'grass_sedge_tufts': int((grass * cell_100).sum()),
    'ferns_shrubs': int((fern * cell_100).sum()),
    'loose_sticks': int((sticks * cell_100).sum()),
    'loose_stones': int((stones * cell_100).sum()),
    'standing_saplings': int((saplings * cell_100).sum()) if 'saplings' in dir() else None,
}
SMALL = {  # per ground slot: instances per 100 m2 (logs, branches, cones/husks, leaf-on-stone, pebbles)
    'plateau_duff': {'logs': 0.3, 'branches': 3, 'cones_husks': 8, 'small_mossy_stones': 1.5, 'note': 'fallen branches, pine/hemlock cones, beech husks'},
    'sandy_opening': {'logs': 0.05, 'branches': 0.5, 'flat_slabs': 1, 'charred_sticks': 0.5, 'note': 'bunchgrass from the undergrowth map'},
    'lichen_sandstone': {'caprock_slabs': 1.5, 'silver_deadwood': 0.4, 'small_scatter_rocks': 3, 'note': 'brow pines come from the tree map'},
    'boulder_field': {'small_scatter_rocks': 5, 'logs_jammed': 0.4, 'leaves_on_stones': 4, 'note': 'boulders from chattooga_boulders.png'},
    'seep_moss': {'mossy_stones': 3, 'note': 'sedge tussocks from the undergrowth map'},
    'limestone_rubble': {'limestone_chips': 6, 'chert_nodules_decor': 0.3, 'note': 'collectable chert stays at the geology sites'},
    'beech_litter': {'logs': 0.4, 'branches': 3, 'cones_husks': 6, 'leaves_on_stones': 1, 'note': 'leaf litter everywhere, incl. the escarpment slope'},
    'grass_opening': {'branches': 0.3, 'flat_slabs': 0.3, 'note': 'mostly grass from the undergrowth map'},
    'bottomland_mud_sedge': {'logs': 0.6, 'branches': 2, 'note': 'driftwood near streams'},
    'stream_bank_gravel': {'pebbles': 10, 'driftwood': 0.5},
    'ridge_rock': {'small_scatter_rocks': 4, 'silver_deadwood': 0.3},
}
json.dump({
    'coord_note': 'Godot X east, Z south, meters, NW corner origin. 4 m rasters: pixel (r, c) covers X 4c..4c+4, Z 4r..4r+4. 2 m rasters as the heightmap.',
    'trees_png': {'res_m': 4, 'R': f'trees per hectare = R * {TREE_SCALE}', 'G': 'dominant species id', 'B': 'second species id (mix ~70/30)'},
    'species': [{'id': i, 'name': n, 'height_m': list(h), 'note': t} for i, n, h, t in SPECIES],
    'undergrowth_png': {'res_m': 4, 'R': f'grass and sedge tufts per 100 m2 = R * {GRASS_SCALE}', 'G': f'ferns and shrubs per 100 m2 = G * {FERN_SCALE}'},
    'pickups_png': {'res_m': 4, 'R': f'loose sticks per 100 m2 = R * {PICK_SCALE}', 'G': f'loose stones per 100 m2 = G * {PICK_SCALE}',
                    'B': f'standing straight saplings per 100 m2 = B * {PICK_SCALE} (forest edges and gaps; spear, digging stick, frames)',
                    'note': 'separate from chert/iron/coal sites in geology/; a starter supply guaranteed within 400 m of each settled camp'},
    'boulders_png': {'res_m': 2, 'R': f'boulders per 100 m2 (all classes) = R * 6/255 (R = 255 -> 6)', 'G': 'max size class at this spot; mix in smaller classes below it',
                     'size_classes_m': {'1': 'small 0.4-0.8 m', '2': 'medium 0.8-1.5 m (knee to waist)', '3': 'large 1.5-4 m (car-sized)', '4': 'giant 5-12 m (house-sized and bigger)'},
                     'suggested_class_mix_at_max': {'4': '10% giant, 25% large, 35% medium, 30% small', '3': '30% large, 40% medium, 30% small', '2': '50% medium, 50% small', '1': 'all small'},
                     'where': 'Lookout boulder field (giant right under the bluff, thinning downslope); brow caprock; lichen outcrops on the plateau; Rock City (130 m, giant blocks); ridge-crest outcrops; ledges and pavements at POIs'},
    'keep_clear_png': {'res_m': 2, 'R': '255 = no trees, boulders or big scatter (ways up incl. the hidden scramble, streams +3 m, swamps, fords 15 m, game trails, camps 20-60 m, shelters 15 m, landmarks 20 m, POIs 8 m)',
                       'G': '255 = no grass or undergrowth either (water, trail treads, ways up, settled-camp centres)'},
    'small_scatter_per_ground_slot_per_100m2': SMALL,
    'budget_expected_counts_inside_bounds': budget,
    'models_from_art': {
        'note': 'branch art/animal-library, art/models/. All face +X and are normalized to ~1 m: rotate -90 deg about Y and scale to the true size given.',
        'boulders': {
            'boulder_field_and_ridge_outcrops (tumbled blocks)': {
                '4': [['rocks/sandstone_boulder_giant_upright.glb', 'rocks/sandstone_boulder_giant_wedge.glb'], '9-10 m'],
                '3': [['rocks/sandstone_boulder_large_tumbled.glb', 'rocks/sandstone_boulder_large_split.glb'], '3-3.5 m'],
                '2': [['rocks/sandstone_boulder_medium_cube.glb', 'rocks/sandstone_boulder_medium_pillar.glb'], '1-1.2 m'],
                '1': [['rocks/sandstone_boulder_small_wedge.glb', 'rocks/sandstone_boulder_small_block.glb'], '0.5 m']},
            'brow_caprock_plateau_outcrops_pavements (flat slabs)': {
                '4': [['rocks/sandstone_boulder_giant.glb'], 'about 10 m'], '3': [['rocks/sandstone_boulder_large.glb'], 'about 3 m'],
                '2': [['rocks/sandstone_boulder_medium.glb'], 'about 1 m'], '1': [['rocks/sandstone_boulder_small.glb'], 'about 0.5 m']},
            'which_set': 'use the flat slabs where the ground slot is 2 (lichen sandstone) or around Rock City and pavement POIs; tumbled blocks everywhere else',
            'rock_shelters': ['rocks/sandstone_shelter_slab.glb', 'about 11 m long']},
        'trees': {'6': [['plants/jack_pine_brow_corkscrew.glb', 'plants/jack_pine_brow_dwarf.glb', 'plants/jack_pine_brow_s_curve.glb',
                         'plants/jack_pine_brow_creeping.glb', 'plants/jack_pine_brow_split_trunk.glb', 'plants/jack_pine_brow_half_dead.glb'], '1-4 m, each on its own sandstone root slab: brow band only'],
                  '14': [['plants/jack_pine_snag_standing.glb', 'plants/jack_pine_snag_broken_top.glb'], '12 m / 7 m'],
                  '1': [['plants/beech_young.glb', 'plants/beech_mid.glb', 'plants/beech_mature.glb'], '4 / 12 / 22 m; crowns sparse: add copper leaf cards later (Joe)'],
                  '3': [['plants/oak_mid.glb', 'plants/oak_mature.glb'], '12 / 22 m; leaf cards later'],
                  '2': [['plants/hophornbeam_young.glb', 'plants/hophornbeam_mature.glb'], '5 / 10 m'],
                  '4': [['plants/hemlock_young.glb', 'plants/hemlock_mid.glb', 'plants/hemlock_mature.glb'], '4 / 14 / 25 m'],
                  '5': [['plants/white_pine_young.glb', 'plants/white_pine_mid.glb', 'plants/white_pine_mature.glb'], '5 / 15 / 28 m'],
                  'snags_general': [['plants/beech_snag.glb'], '15 m'],
                  'size_mix': 'suggested per spot: ~20% young, ~40% mid, ~40% mature; delete the ground discs/plates the models sit on',
                  'still_missing': 'hickory (8), elm/ash (9), magnolia (10), alder/willow (11), birch (12), Atlantic white cedar (13), red spruce (7; sheet ready): use the nearest built tree until made'},
        'scatter': {'mossy_log': ['scatter/mossy_log.glb', 'about 4 m'], 'chert_nodule': ['scatter/chert_nodule.glb', 'fist to head size; whole nodule'], 'chert_nodule_broken': ['scatter/chert_nodule_broken.glb', 'split nodule: the collectible pickup / knapped state']}}},
    open(f'{OUT}/chattooga_scatter.json', 'w'), indent=1)
print('scatter budget', budget)

# preview: trees per ha over a hillshade
f = 1600 / GW; W2, H2 = 1600, int(GH * f)
sh = ndimage.zoom(Hs, f, order=1); g2y, g2x = np.gradient(sh)
hs = np.clip(0.65 + 0.35 * (-g2x + g2y) / np.maximum(np.hypot(g2x, g2y), 1e-3) * np.clip(np.hypot(g2x, g2y) / 3, 0, 1), 0.35, 1.1)
dn = np.array(Image.fromarray(np.clip(dens / 2, 0, 255).astype('uint8')).resize((W2, H2), Image.BILINEAR)) / 255.0
bdn = np.array(Image.fromarray((bd * 255).astype('uint8')).resize((W2, H2), Image.BILINEAR)) / 255.0
col = np.stack([0.85 - 0.6 * dn, 0.8 - 0.35 * dn, 0.6 - 0.45 * dn], -1)
col = col * (1 - bdn[..., None] * 0.8) + np.array([0.75, 0.25, 0.2]) * bdn[..., None] * 0.8
Image.fromarray((np.clip(col * hs[..., None], 0, 1) * 255).astype('uint8')).save(f'{OUT}/chattooga_scatter_preview.png')

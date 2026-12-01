"""Ground-texture region map for Terrain3D, plus the Lookout boulder field and rock-shelter points.

Outputs (map/ground/):
- chattooga_ground_control.png  RGB, one pixel per 2 m vertex: R = base texture slot, G = overlay texture slot,
                                B = blend (0 = all base, 255 = all overlay). Terrain3D control-map style.
- chattooga_ground_index.png    8-bit, the single dominant slot per pixel (for previews or a simple splat).
- chattooga_ground_preview.png  coloured preview.
- chattooga_ground.json         slot table (texture files, fallbacks), rules, rock-shelter points.
Rules follow claude/lookout-ground-textures.md (project doc). Runs after build_vegetation / build_fauna.
Usage: python build_ground.py <map_dir>"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import WORK
import numpy as np
from scipy import ndimage
from PIL import Image
import mapxform as M

MAP = sys.argv[1]; OUT = f'{MAP}/ground'; os.makedirs(OUT, exist_ok=True)
S = M.SPACING
H = np.load(f'{WORK}/carved.npy').astype('float64'); GH, GW = H.shape
veg = np.load(f'{WORK}/veg.npy'); rock = np.load(f'{WORK}/rock.npy')
water = np.load(f'{WORK}/water.npy'); swamp = np.load(f'{WORK}/swamp.npy')
corr = np.load(f'{WORK}/escarpment_corridors.npy'); barrier = np.load(f'{WORK}/escarpment_barrier.npy')
gbrow = np.load(f'{WORK}/gbrow.npy')[:, None]
gfoot = ndimage.gaussian_filter1d(ndimage.median_filter(np.load(f'{WORK}/gfoot.npy'), 61), 30)[:, None]   # smooth the row-to-row jumps
K = float(np.load(f'{WORK}/game_h.npy').max()) / 218.77
cc = np.arange(GW)[None, :]
rng = np.random.default_rng(23)

Hs = ndimage.gaussian_filter(H, 2)
gy, gx = np.gradient(Hs, S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))

def fbm(scale_px, octaves=3):
    out = np.zeros((GH, GW)); amp = 1; tot = 0
    for o in range(octaves):
        s = max(2, int(scale_px / 2 ** o))
        small = rng.random((GH // s + 2, GW // s + 2))
        out += amp * ndimage.zoom(small, s, order=1)[:GH, :GW]; tot += amp; amp *= 0.5
    out /= tot
    return (out - out.mean()) / out.std()
n1 = fbm(60); n2 = fbm(15)

SLOTS = [  # id, name, texture file from the art chat (or None = pending), fallback slot for now
    (0, 'plateau_duff', 'art/textures/ground_plateau_duff.png', None),
    (1, 'sandy_opening', 'art/textures/ground_sandy_opening.png', None),
    (2, 'lichen_sandstone', 'art/textures/ground_lichen_sandstone.png', None),
    (3, 'boulder_field', 'art/textures/ground_boulder_field.png', None),
    (4, 'seep_moss', 'art/textures/ground_seep_moss.png', None),
    (5, 'limestone_rubble', 'art/textures/ground_limestone_rubble.png', None),
    (6, 'beech_litter', 'art/textures/ground_beech_litter.png', None),
    (7, 'grass_opening', 'art/textures/ground_grass_opening.jpg', None),
    (8, 'bottomland_mud_sedge', 'art/textures/ground_bottomland_mud.jpg', None),
    (9, 'stream_bank_gravel', 'art/textures/ground_stream_gravel.jpg', None),
    (10, 'ridge_rock', 'art/textures/ground_ridge_rock.jpg', None),            # valley ridges are limestone/chert/shale: fall back to limestone rubble, not lichen sandstone
]
NS = len(SLOTS)

# ---------- regions ----------
foot_h = np.array([Hs[r, int(np.clip(gfoot[r, 0], 0, GW - 1))] for r in range(GH)])[:, None]
brow_h = np.array([Hs[r, int(np.clip(gbrow[r, 0] - 5, 0, GW - 1))] for r in range(GH)])[:, None]
foot_h = ndimage.gaussian_filter1d(foot_h[:, 0], 30)[:, None]; brow_h = ndimage.gaussian_filter1d(brow_h[:, 0], 30)[:, None]
frac = np.clip((Hs - foot_h) / np.maximum(brow_h - foot_h, 1), 0, 1)  # 0 at the foot, 1 at the brow
west = cc <= gfoot + int(15 / S)
plateau = (cc < gbrow - 2) | (west & (Hs > brow_h - 8) & ~barrier)   # plateau top, following the real rim
escarp = west & ~plateau & ((slope > 7) | (frac > 0.06) | barrier)    # bluff + slope down to the foot (not flat floor)
lab_e, _ = ndimage.label(escarp)
keep = np.unique(lab_e[barrier & escarp]); keep = keep[keep > 0]
escarp = np.isin(lab_e, keep)                                          # only slope ground connected to the bluff
lookout = plateau | escarp
gy0, gx0 = np.gradient(H, S); steep_face = barrier & (np.degrees(np.arctan(np.hypot(gx0, gy0))) > 45)
rim = ndimage.binary_dilation(steep_face, iterations=int(12 / S))
brow_band = plateau & rim                                               # narrow lichen rim (~12 m) along the real cliff top only
near_water = ndimage.binary_dilation(water | swamp, iterations=int(10 / S))
bank = ndimage.binary_dilation(water, iterations=int(5 / S)) & ~water

idx = np.full((GH, GW), 6, 'uint8')                        # default: valley beech litter
# valley
idx[veg == 3] = 0                                          # hemlock / white pine duff on cold north slopes
idx[veg == 1] = 7
idx[veg == 5] = 8
idx[veg == 6] = 8
idx[(veg == 7) | (slope > 35)] = 10
idx[bank | water] = 9
# Lookout plateau
# plateau top (Joe): a mix of duff, sand, lichen-crusted rock and grass among the trees
idx[plateau] = 0
clumps = np.load(f'{WORK}/savanna_clumps.npy')
idx[plateau & (veg == 10)] = 7                                               # savanna: grass is the base
idx[plateau & (veg == 10) & clumps] = 0                                      # needle duff under the pine clumps
idx[plateau & (slope < 8) & (n1 > 0.6)] = 1                                  # sandy patches
idx[plateau & (veg == 1)] = 7                                                # grassy openings
idx[plateau & ((n2 > 1.6) | ((slope > 18) & (n2 > 1.0)))] = 2               # a few lichen-crusted rock outcrops (sparingly)
idx[plateau & near_water] = 4
idx[brow_band] = 2
# escarpment slope (Joe): leaves all the way up, trees and boulders standing in the litter. Leaf litter is the base;
# boulder-field gravel only in gaps right under the bluff, limestone rubble only in patches near the foot.
idx[escarp] = 6
idx[escarp & (frac > 0.72) & (n2 > 0.35)] = 3
idx[escarp & (frac < 0.18) & (n2 > 0.6)] = 5
idx[escarp & steep_face] = 2                                 # the bluff faces themselves (true rock)
idx[escarp & ~steep_face & (slope > 40)] = 3               # steep broken ground below/between faces: boulder field
idx[escarp & near_water & (slope < 30)] = 4                # seeps
idx[lookout & (slope > 45) & ~escarp] = 2

# ---------- stream-bed layer (PM Nov 30 night): gravel (slot 9) along every carved bed and its banks, painted last ----------
# bed = the water ribbon of each perennial creek and the river; bank = out to the bank top (+4 m); dry gullies get a
# thin gravel bed too. Not on the bluff faces (creek pour-offs stay rock) and not in swamps (mud).
chan_t = np.load(f'{WORK}/chan_t.npy').astype('float32'); chan_o = np.load(f'{WORK}/chan_o.npy'); chan_hw = np.load(f'{WORK}/chan_hw.npy').astype('float32')
sb_bed = (chan_t <= 1.0) & (chan_o >= 1)
sb_bank = (chan_t * chan_hw <= chan_hw * 1.15 + 4.0) & (chan_o >= 1) & ~sb_bed
sb_gully = (chan_t <= 1.0) & (chan_o == 0)
sb_skip = (escarp & steep_face) | (swamp & ~sb_bed)
sb_bed &= ~sb_skip; sb_bank &= ~sb_skip; sb_gully &= ~sb_skip
idx[sb_bed | sb_bank | sb_gully] = 9
Image.fromarray(np.stack([sb_bed, sb_bank, sb_gully], -1).astype('uint8') * 255).save(f'{MAP}/ground/chattooga_streambed_mask.png')
print('stream-bed layer px: bed', int(sb_bed.sum()), 'bank', int(sb_bank.sum()), 'gully', int(sb_gully.sum()))

# ---------- soft blend: top-2 slots of blurred one-hot weights ----------
best1 = np.full((GH, GW), -1.0, 'float32'); best2 = np.full((GH, GW), -1.0, 'float32')
id1 = np.zeros((GH, GW), 'uint8'); id2 = np.zeros((GH, GW), 'uint8')
for k in range(NS):
    m = (idx == k)
    if not m.any(): continue
    if k in (6, 7):     # valley grass <-> beech litter: wide, noisy transitions (20-40 m) so it doesn't read as camouflage
        w = ndimage.gaussian_filter(m.astype('float32'), 9.0) * (1 + 0.45 * n2.astype('float32') + 0.25 * n1.astype('float32') * (1 if k == 7 else -1))
    else:
        w = ndimage.gaussian_filter(m.astype('float32'), 3.0) * (1 + 0.15 * n2.astype('float32'))
    gt1 = w > best1
    gt2 = ~gt1 & (w > best2)
    best2 = np.where(gt1, best1, np.where(gt2, w, best2)); id2 = np.where(gt1, id1, np.where(gt2, k, id2)).astype('uint8')
    best1 = np.where(gt1, w, best1); id1 = np.where(gt1, k, id1).astype('uint8')
blend = np.clip(best2 / np.maximum(best1 + best2, 1e-6), 0, 0.5) * 255   # 0..127: base always dominates
blend = np.where(best2 <= 0.02, 0, blend).astype('uint8')
id2 = np.where(blend == 0, id1, id2)
Image.fromarray(np.stack([id1, id2, blend], -1)).save(f'{OUT}/chattooga_ground_control.png')
Image.fromarray(id1).save(f'{OUT}/chattooga_ground_index.png')
pal = np.array([(70, 52, 36), (205, 190, 150), (170, 165, 140), (140, 120, 95), (70, 150, 60), (150, 150, 150),
                (170, 110, 60), (214, 196, 120), (90, 100, 70), (120, 115, 100), (110, 100, 90)], 'uint8')
prev = pal[id1].astype('float32') * (1 - blend[..., None] / 255) + pal[id2].astype('float32') * (blend[..., None] / 255)
light = np.clip(0.6 + 0.4 * (-gx + gy) / np.maximum(np.hypot(gx, gy), 1) * np.clip(slope / 30, 0, 1), 0.4, 1.1)
prev = np.clip(prev * light[..., None], 0, 255).astype('uint8')
Image.fromarray(prev).resize((GW // 3, GH // 3), Image.BILINEAR).save(f'{OUT}/chattooga_ground_preview.png')

# ---------- boulder field (Lookout escarpment) ----------
d_brow = (cc - gbrow) * S                                  # metres east of the brow line
slope_zone = escarp & ~barrier & (idx != 4) & (slope < 50)
blocked = ndimage.binary_dilation(corr, iterations=int(12 / S)) | ndimage.binary_dilation(water, iterations=int(6 / S))
dens = np.clip(0.35 + 0.65 * np.clip((frac - 0.15) / 0.75, 0, 1), 0, 1) * (1 + 0.25 * n1)   # densest high, thinning down
dens = np.clip(dens, 0, 1) * slope_zone * ~blocked
size = np.zeros((GH, GW), 'uint8')
size[slope_zone] = 1
size[slope_zone & (frac > 0.3)] = 2
size[slope_zone & (frac > 0.55)] = 3
size[slope_zone & (frac > 0.75)] = 4                       # giant blocks right under the bluff
np.save(f'{WORK}/boulder_dens.npy', dens.astype('float32')); np.save(f'{WORK}/boulder_size.npy', size)   # final boulder map: scatter/

# ---------- rock-shelter points: giant blocks at the bluff base ----------
inside = np.load(f'{WORK}/inside.npy')
cand = slope_zone & (frac > 0.72) & ~blocked & (slope > 12) & (slope < 38) & ndimage.binary_erosion(inside, iterations=int(60 / S))
score = np.where(cand, 1 + 0.5 * n1 + 0.8 * ndimage.binary_dilation(near_water, iterations=int(150 / S)), -np.inf)
shelters = []
order = np.argsort(score[::3, ::3], axis=None)[::-1]
for i in order:
    r, c = np.unravel_index(i, score[::3, ::3].shape); r *= 3; c *= 3
    if not np.isfinite(score[r, c]) or len(shelters) >= 12: break
    if any(np.hypot(r - q[0], c - q[1]) * S < 280 for q in shelters): continue
    shelters.append((r, c))
shelters.sort()
sh_out = []
for k, (r, c) in enumerate(shelters):
    face = float(np.degrees(np.arctan2(gx[r, c], -gy[r, c])))   # downslope, in Godot yaw-ish terms (0 = +Z south)
    kind = 'rock house (big overhang, small group + fire)' if k % 4 == 0 else 'shelter slab (tilted giant block)'
    sh_out.append({'id': k + 1, 'pos_xyz': [round(c * S, 1), round(float(H[r, c]), 2), round(r * S, 1)],
                   'downslope_dir_xz': [round(float(-gx[r, c]), 3), round(float(-gy[r, c]), 3)],
                   'kind': kind, 'artifact_spot': True,
                   'dressing': 'soot ceiling decal, hearth ring, chert flake scatter decal; 1-3 lootable artifacts'})

share = {SLOTS[k][1]: round(float((id1 == k).mean() * 100), 1) for k in range(NS)}
json.dump({
    'coord_note': 'Godot X east, Z south, meters, origin at the map NW corner; every PNG is 1 px per 2 m vertex, same grid as the heightmap',
    'control_png': 'R = base slot, G = overlay slot, B = blend 0-255 (0 = base only). Base always dominates (blend <= 127).',
    'slots': [{'id': i, 'name': n, 'texture': t, 'fallback_slot_until_made': f} for i, n, t, f in SLOTS],
    'share_pct': share,
    'rules': {
        'plateau_duff': 'plateau top, default, mixed with sandy patches, lichen outcrops and grass',
        'sandy_opening': 'plateau openings and flat glades',
        'lichen_sandstone': 'sparingly (PM Nov 30): the bluff faces, a ~12 m rim along the cliff top, a few plateau outcrops, and Lookout ground steeper than 45 deg',
        'boulder_field': 'patches in the gaps right under the bluff (the boulders themselves are meshes from chattooga_boulders.png)',
        'seep_moss': 'within 10 m of water or swamp on the plateau and the slope',
        'limestone_rubble': 'patches near the foot of the escarpment',
        'beech_litter': 'valley default and the whole escarpment slope up to the bluff (leaves all the way up) ',
        'grass_opening': 'valley openings incl. the inner-valley floor (PENDING; fallback sandy_opening)',
        'bottomland_mud_sedge': 'bottomland thicket and marsh (PENDING; fallback seep_moss)',
        'stream_bank_gravel': 'every carved creek/river bed and its banks to the bank top (+4 m), and dry gully beds; see ground/chattooga_streambed_mask.png',
        'ridge_rock': 'valley barrens and anything steeper than 35 deg off Lookout (PENDING; fallback limestone_rubble)'},
    'boulders': 'moved to scatter/chattooga_boulders.png (see scatter/chattooga_scatter.json)',
    'rock_shelters': sh_out,
    'rock_shelter_note': 'Giant tilted blocks at the bluff base: place the art kit shelter slabs (rock_shelters_and_dressing.png) here. These are the artifact and scavenging spots (Joe finds artifacts in this kind of boulder field in real life).'},
    open(f'{OUT}/chattooga_ground.json', 'w'), indent=1, allow_nan=False)
print('ground share', share, '| shelters', len(sh_out), '| boulder cells', int((dens > 0).sum()))

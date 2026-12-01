"""Starting area (Joe, Nov 30: option A, the Great Beech in the Inner Valley under Lookout).
Adds a spring at the foot of Lookout just west of the start with a small spring run flowing downhill past it (the base of
Lookout is real spring country; the mapped creeks are 1.5 km+ away), guarantees starter materials within ~150 m, keeps
predators away early, and lists the first goals with walk/jog times. Runs last.

Outputs: map/start/chattooga_start.json. The spring and its run are generated and carved in build_water.py.
Usage: python build_start.py <map_dir>"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import WORK
import numpy as np
from scipy import ndimage
import mapxform as M

MAP = sys.argv[1]; OUT = f'{MAP}/start'; os.makedirs(OUT, exist_ok=True)
S = M.SPACING; WALK, JOG = 1.4, 3.25
H = np.load(f'{WORK}/carved.npy').astype('float64'); GH, GW = H.shape
veg = np.load(f'{WORK}/veg.npy'); corr = np.load(f'{WORK}/escarpment_corridors.npy'); barrier = np.load(f'{WORK}/escarpment_barrier.npy')
gfoot = ndimage.gaussian_filter1d(ndimage.median_filter(np.load(f'{WORK}/gfoot.npy'), 61), 30)
poi = json.load(open(f'{MAP}/poi/chattooga_poi.json')); camps = json.load(open(f'{MAP}/people/chattooga_camps.json'))['camps']
res = json.load(open(f'{MAP}/geology/chattooga_resources.json'))['sites']; esc = json.load(open(f'{MAP}/terrain/chattooga_escarpment.json'))
ground = json.load(open(f'{MAP}/ground/chattooga_ground.json')); fauna = json.load(open(f'{MAP}/fauna/chattooga_fauna.json'))
rng = np.random.default_rng(61)
Hs = ndimage.gaussian_filter(H, 3)
def P(r, c): return [round(c * S, 1), round(float(H[int(r), int(c)]), 2), round(r * S, 1)]

beech = [l for l in poi['landmarks'] if l['name'] == 'Great Beech'][0]['pos_xyz']
br, bc = int(beech[2] / S), int(beech[0] / S)

# ---------- spring + run: generated and carved in build_water.py (WORK/spring.json); the run is in streams.json ----------
spj = json.load(open(f'{WORK}/spring.json'))
path = np.array(spj['path_rc']); sr, scl = path[0]
pts = path[::4]
dist_run_beech = float(min(np.hypot(pts[:, 0] - br, pts[:, 1] - bc)) * S)

# ---------- spawn: ~25 m east of the beech on open ground, facing west toward the beech and Lookout ----------
sp_r, sp_c = br, bc + int(25 / S)
spawn = P(sp_r, sp_c)
yaw_note = 'face -X (west): the Great Beech in front, the Lookout bluff behind it'

# ---------- guaranteed starter materials ----------
def near_pts(mask, n, center, rad_m, min_sep_m=6):
    rr_, cc_ = np.nonzero(mask)
    dd = np.hypot(rr_ - center[0], cc_ - center[1]) * S
    keep = dd < rad_m; rr_, cc_ = rr_[keep], cc_[keep]
    out = []
    for i in rng.permutation(len(rr_)):
        if len(out) >= n: break
        if all(np.hypot(rr_[i] - a, cc_[i] - b) * S >= min_sep_m for a, b in out): out.append((rr_[i], cc_[i]))
    return [P(a, b) for a, b in out]
run_mask = np.zeros((GH, GW), bool); run_mask[path[:, 0], path[:, 1]] = True
bank = ndimage.binary_dilation(run_mask, iterations=3) & ~run_mask
near_c = (sp_r, sp_c)
cobbles = near_pts(run_mask, 6, near_c, 200)                     # creek cobbles in the run bed: the first hammerstone
reeds = near_pts(bank, 8, near_c, 220)                           # reeds/rush along the run: kilt, sandals, lashing
treed = np.isin(veg, [2, 3, 4, 9])
sticks = near_pts(treed, 10, near_c, 160) or near_pts(veg > 0, 10, near_c, 120)
saplings = near_pts(treed, 4, near_c, 180, 12)                   # straight saplings: spear, digging stick
fibre_bark = near_pts(treed, 3, near_c, 200, 15)                 # bark strips for the kilt/cape

clay_end = P(*path[-1])   # where the run meets the swamp: a clay bank for the first pots

# ---------- first goals ----------
def nearest(points):
    return min(points, key=lambda p: np.hypot(p[0] - spawn[0], p[2] - spawn[2]))
def leg(name, p, why):
    dd = float(np.hypot(p[0] - spawn[0], p[2] - spawn[2]))
    return {'name': name, 'pos_xyz': p, 'dist_m': round(dd), 'walk_min': round(dd / WALK / 60, 1), 'jog_min': round(dd / JOG / 60, 1), 'why': why}
goals = [
    leg('Beech Spring', P(sr, scl), 'water; the run below it has cobbles and reeds'),
    leg('Chelsea settled camp', nearest([q['pos_xyz'] for q in camps if q['type'] == 'settled_camp']), 'people, first quest/trade, safety at night'),
    leg('Chert quarry', nearest([s_['pos_xyz'] for s_ in res if s_['type'] == 'chert_quarry']), 'Tier 2: chert to knap with the hammerstone'),
    leg('Rock shelter', nearest([q['pos_xyz'] for q in ground['rock_shelters']]), 'first sage mark (ochre handprint) + first artifact spot in the boulder field'),
    leg('Split Rock', [l for l in poi['landmarks'] if l['name'] == 'Split Rock'][0]['pos_xyz'], 'landmark; hints at a way up Lookout'),
    leg('Clay bank (end of the spring run)', clay_end, 'clay for pottery (tier 2)'),
    leg('Nearest way up', nearest([r_['bottom_xyz'] for r_ in esc['routes'] if 'scramble' not in r_['kind']]), 'the plateau, later'),
]
# ---------- first sage mark (systems design b4369c4, opening-30min.md sec. 3): the rock shelter due west, under the bluff ----------
sh = min(ground['rock_shelters'], key=lambda q: np.hypot(q['pos_xyz'][0] - spawn[0], q['pos_xyz'][2] - spawn[2]))
dx, dz = sh['downslope_dir_xz']; nn = max(np.hypot(dx, dz), 1e-6); dx, dz = dx / nn, dz / nn
wr, wc = int((sh['pos_xyz'][2] - 2.5 * dz) / S), int((sh['pos_xyz'][0] - 2.5 * dx) / S)        # back wall, 2.5 m in from the drip line
sage_marks = [{'id': 1, 'name': 'First sage mark (placeholder; lore names it)', 'shelter_id': sh['id'], 'shelter_pos_xyz': sh['pos_xyz'],
               'mark_pos_xyz': [round(wc * S, 1), round(float(H[wr, wc]) + 1.4, 2), round(wr * S, 1)],
               'mark_faces_xz': [round(dx, 3), round(dz, 3)],
               'dist_m': leg('', sh['pos_xyz'], '')['dist_m'],
               'what': 'ochre handprint decal on the back wall of the shelter slab, ~1.4 m up, facing out (down the slope); small reward + memory at the wall',
               'reveal': 'show on the minimap when the first fire is lit',
               'owners': 'placement map-data; name and memory text lore; reward systems design'}]
danger = {
    'nearest_hostile_camp': leg('hostile camp', nearest([q['pos_xyz'] for q in camps if q['type'] == 'hostile_camp']), 'avoid early'),
    'nearest_den': leg('den', nearest([f['pos_xyz'] for f in fauna['features'] if f['type'] == 'den']), 'predator den'),
}
json.dump({
    'coord_note': 'Godot X east, Z south, meters, NW corner origin',
    'chosen': 'Option A (Joe, Nov 30): the Great Beech, Inner Valley under Lookout',
    'speeds_m_s': {'walk': WALK, 'jog': JOG, 'sprint': 6.0},
    'spawn': {'pos_xyz': spawn, 'facing': yaw_note},
    'spring': {'pos_xyz': P(sr, scl), 'note': 'new spring at the foot of Lookout (gameplay addition; real spring country)'},
    'spring_run': {'name': 'Beech Spring Run', 'length_m': round(len(path) * S * 1.2), 'closest_to_great_beech_m': round(dist_run_beech),
                   'note': 'in water/chattooga_streams.json; carved like the other creeks (order 1, ~2.6 m wide, ~0.9 m deep)'},
    'starter_pickups': {'cobbles_hammerstone': cobbles, 'reeds': reeds, 'sticks': sticks, 'straight_saplings': saplings, 'bark_strips': fibre_bark,
                        'note': 'guaranteed, within ~150-220 m of the spawn; on top of the general pickups map'},
    'safe_start': {'radius_m': 700, 'minutes': 20, 'rule': 'no predator or hostile spawns within 700 m of the spawn for the first ~20 in-game minutes; prey (deer, turkey, cottontail) welcome'},
    'first_goals': goals,
    'sage_marks': sage_marks,
    'danger_for_reference': danger},
    open(f'{OUT}/chattooga_start.json', 'w'), indent=1)
print('spawn', spawn, '| spring', P(sr, scl), '| run length m', len(path) * S, 'closest to beech m', round(dist_run_beech),
      '| pickups', len(cobbles), len(reeds), len(sticks), len(saplings), len(fibre_bark))
for g in goals: print('  ', g['name'], g['dist_m'], 'm', g['walk_min'], 'min walk', g['jog_min'], 'jog')

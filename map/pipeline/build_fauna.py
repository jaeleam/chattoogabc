"""Springs, mineral licks, game trails, river fords, animal dens/hotspots, and species spawn rules.
Usage: python build_fauna.py <out_dir>   (run after build_water / build_resources / build_vegetation)"""
import sys, os, json, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, geopandas as gpd, pandas as pd
from scipy import ndimage
from skimage.graph import MCP_Geometric
from PIL import Image
import mapxform as M
from paths import WORK, SRC

OUT = sys.argv[1]
MAP = os.path.dirname(os.path.abspath(OUT.rstrip('/'))) if len(sys.argv) < 3 else sys.argv[2]
rng = np.random.default_rng(42)
H = np.load(f'{WORK}/carved.npy').astype('float64'); rock = np.load(f'{WORK}/rock.npy'); veg = np.load(f'{WORK}/veg.npy')
water = np.load(f'{WORK}/water.npy'); swamp = np.load(f'{WORK}/swamp.npy')
S = M.SPACING; GH, GW = H.shape
K = float(np.load(f'{WORK}/game_h.npy').max()) / 218.77          # height scale vs v1 (thresholds were tuned on v1)

gy, gx = np.gradient(ndimage.gaussian_filter(H, 2), S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
res = json.load(open(f'{MAP}/geology/chattooga_resources.json'))
streams = json.load(open(f'{MAP}/water/chattooga_streams.json'))['streams']
edge = 50
_ins = np.load(f'{WORK}/inside.npy') if os.path.exists(f'{WORK}/inside.npy') else np.ones((GH, GW), bool)
def inside(r, c): return edge <= r < GH - edge and edge <= c < GW - edge and bool(_ins[r, c])
def pos(r, c): r, c = int(np.clip(r, 0, GH - 1)), int(np.clip(c, 0, GW - 1)); return [round(c * S, 1), round(float(H[r, c]), 2), round(r * S, 1)]
def far_enough(r, c, pts, m): return all((r - a) ** 2 + (c - b) ** 2 >= (m / S) ** 2 for a, b in pts)

features = []
def add(kind, r, c, **kw): features.append({'type': kind, 'pos_xyz': pos(r, c), **kw})

# ---------- springs ----------
# PM brief Nov 30 (Joe: yes): the gameplay springs are the real named GNIS springs in the play area, plus Beech Spring at
# the start (gameplay) and any USGS NHD-mapped spring not already covered. The inferred karst springs are gone.
springs = []
import glob as _glob, pandas as _pd
_gf = _glob.glob(f'{SRC}/DomesticNames_GA*.txt')
if _gf:
    _df = _pd.read_csv(_gf[0], sep='|', dtype=str)
    _df = _df[_df.feature_class == 'Spring']
    for _, g in _df.iterrows():
        lat, lon = float(g.prim_lat_dec), float(g.prim_long_dec)
        r, c = M.lonlat_to_game_px(np.array([lon]), np.array([lat])); r, c = int(r[0]), int(c[0])
        if 0 <= r < GH and 0 <= c < GW and inside(r, c) and far_enough(r, c, springs, 150):
            springs.append((r, c)); add('spring', r, c, source='real spring (USGS GNIS)', name=g.feature_name)
_sp = f'{WORK}/spring.json'
if os.path.exists(_sp):
    r, c = json.load(open(_sp))['spring_rc']
    springs.append((r, c)); add('spring', r, c, source='gameplay spring at the starting area', name='Beech Spring')
for f in [f'{SRC}/NHD_H_03150105_HU8_GPKG.gpkg', f'{SRC}/NHD_H_03150103_HU8_GPKG.gpkg']:
    p = gpd.read_file(f, layer='NHDPoint', bbox=(-85.65, 34.33, -85.12, 34.65))
    for _, s in p[p.ftype == 458].to_crs('EPSG:4326').iterrows():
        r, c = M.lonlat_to_game_px(s.geometry.x, s.geometry.y); r, c = int(r), int(c)
        if inside(r, c) and far_enough(r, c, springs, 150):
            springs.append((r, c)); add('spring', r, c, source='mapped (USGS NHD)', name=s.gnis_name if isinstance(s.gnis_name, str) else None)
print('springs', len(springs))

# ---------- mineral licks (gamified; none are mapped) ----------
licks = []
cand = np.argwhere((rock == 6) & (slope < 6) & ~water & ~swamp)
for i in rng.permutation(len(cand)):
    r, c = cand[i]
    if not inside(r, c): continue
    if min(((r - a) ** 2 + (c - b) ** 2) ** 0.5 * S for a, b in springs) < 500 and far_enough(r, c, licks, 1500):
        licks.append((r, c)); add('mineral_lick', r, c, source='gamified: clay seep on shale near a spring')
    if len(licks) >= 3: break

# ---------- grassland hubs (herd grazing centers) ----------
lab, n = ndimage.label(veg == 1)
sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
hubs = []
for k in np.argsort(sizes)[::-1][:10]:
    r, c = map(int, ndimage.center_of_mass(lab == k + 1))
    if lab[r, c] != k + 1:                                     # centroid outside the patch: snap to patch
        rr, cc = np.nonzero(lab == k + 1); j = len(rr) // 2; r, c = rr[j], cc[j]
    if inside(r, c) and far_enough(r, c, hubs, 800):
        hubs.append((r, c)); add('grazing_ground', r, c, area_ha=round(float(sizes[k]) * S * S / 1e4, 1))

# plateau glades as hubs up top
pl = (veg == 2) & (rock == 1) & (H > 90 * K)
lab2, n2 = ndimage.label(pl); s2 = ndimage.sum(np.ones_like(lab2), lab2, range(1, n2 + 1))
for k in np.argsort(s2)[::-1][:3]:
    rr, cc = np.nonzero(lab2 == k + 1); j = len(rr) // 2; r, c = rr[j], cc[j]
    if inside(r, c) and far_enough(r, c, hubs, 800): hubs.append((r, c)); add('grazing_ground', r, c, area_ha=round(float(s2[k]) * S * S / 1e4, 1), note='plateau glade')

# ---------- game trails: least-cost paths between hubs, springs, licks ----------
D = 4                                                              # work on an 8 m grid
cost = 1 + (slope / 12.0) ** 2
cost[slope > 32] = 200                                             # bluffs: nearly impassable
cost += np.where(veg == 3, 0.6, 0) + np.where(veg == 6, 2.5, 0) + np.where(veg == 5, 0.8, 0)
cost += np.where(water, 30, 0)                                     # rivers are crossed only where worthwhile
barrier = np.load(f'{WORK}/escarpment_barrier.npy')
cost[ndimage.binary_dilation(barrier, iterations=2)] = 1e4          # the bluff: trails must use the ways up
cs = cost[::D, ::D].copy()
wig = ndimage.zoom(rng.random((cs.shape[0] // 25 + 2, cs.shape[1] // 25 + 2)), 25, order=3)[:cs.shape[0], :cs.shape[1]]
cs *= 0.7 + 0.8 * wig                                              # gentle wander so trails aren't ruler-straight
rr_, cc_ = np.indices(cs.shape); er = np.minimum.reduce([rr_, cc_, cs.shape[0] - 1 - rr_, cs.shape[1] - 1 - cc_])
cs += np.where(er < 40, (40 - er) * 0.5, 0)                        # keep trails off the map edges
esc = json.load(open(f'{MAP}/terrain/chattooga_escarpment.json'))
ups = []
for rt in esc['routes']:
    for k in ('top_xyz', 'bottom_xyz'):
        x, _, z = rt[k]; ups.append((int(z / S), int(x / S)))
nodes = hubs + springs + licks + ups
trails, trail_mask = [], np.zeros(cs.shape, bool)
mcp_cache = {}
def path(a, b):
    if a not in mcp_cache:
        m = MCP_Geometric(cs); cum, _ = m.find_costs([(a[0] // D, a[1] // D)]); mcp_cache[a] = (m, cum)
    m, cum = mcp_cache[a]
    return m.traceback((b[0] // D, b[1] // D)), cum[b[0] // D, b[1] // D]
pairs = set(); N = len(nodes); C = np.zeros((N, N))
for i, a in enumerate(nodes):                                       # link each node to its 2 cheapest neighbours
    m = MCP_Geometric(cs); cum, _ = m.find_costs([(a[0] // D, a[1] // D)]); mcp_cache[a] = (m, cum)
    C[i] = [cum[b[0] // D, b[1] // D] for b in nodes]
    costs = sorted((C[i, j], j) for j in range(N) if j != i)
    for _, j in costs[:2]: pairs.add(tuple(sorted((i, j))))
from scipy.sparse.csgraph import minimum_spanning_tree             # plus a spanning tree so everything connects
mst = minimum_spanning_tree(np.triu(C + C.T) / 2).tocoo()
for i, j in zip(mst.row, mst.col): pairs.add(tuple(sorted((int(i), int(j)))))
for i, j in sorted(pairs):
    p, _ = path(nodes[i], nodes[j])
    p = np.array(p)
    trail_mask[p[:, 0], p[:, 1]] = True
    pts = p[::3] if len(p) > 6 else p
    trails.append({'from': i, 'to': j, 'points_xyz': [pos(r * D, c * D) for r, c in pts] + [pos(p[-1][0] * D, p[-1][1] * D)]})
trail_full = np.repeat(np.repeat(trail_mask, D, 0), D, 1)[:GH, :GW]
trail_full = ndimage.binary_dilation(trail_full, iterations=1)

# fords: where trails meet the river or a big creek
river_big = ndimage.binary_dilation(water, iterations=2)
hit = trail_full & river_big
lab3, n3 = ndimage.label(hit)
fords = []
for k in range(1, n3 + 1):
    r, c = map(int, ndimage.center_of_mass(lab3 == k))
    if far_enough(r, c, fords, 250): fords.append((r, c)); add('ford', r, c, note='shallow crossing where trails meet the water')
# guarantee shallow crossings along the Chattooga about every 1.3 km (the river is a real barrier; fords are the way over)
_st = json.load(open(f'{MAP}/water/chattooga_streams.json'))['streams']
_ins = np.load(f'{WORK}/inside.npy') if os.path.exists(f'{WORK}/inside.npy') else np.ones((GH, GW), bool)
_shoals = json.load(open(f'{WORK}/shoals.json'))['shoals'] if os.path.exists(f'{WORK}/shoals.json') else []
for q in _shoals:                                         # the carve shaped these: wide, knee-deep gravel shoals
    r, c = int(q['pos_xz'][1] / S), int(q['pos_xz'][0] / S)
    if 0 <= r < GH and 0 <= c < GW and _ins[r, c] and far_enough(r, c, fords, 300):
        fords.append((r, c)); add('ford', r, c, note='shoal: shallow riffle over gravel, knee-deep crossing (carved: ~0.35 m of water)')
for _s in ([] if _shoals else [x for x in _st if x['order'] >= 7]):
    acc = 1300.0; last = None
    for x_, y_, z_ in _s['points_xyz']:
        if last is not None: acc += np.hypot(x_ - last[0], z_ - last[1])
        last = (x_, z_)
        r, c = int(z_ / S), int(x_ / S)
        if acc >= 1300 and 0 <= r < GH and 0 <= c < GW and _ins[r, c] and far_enough(r, c, fords, 700):
            fords.append((r, c)); add('ford', r, c, note='shoal: shallow riffle over gravel, knee-deep crossing'); acc = 0.0

# ---------- dens and hotspots ----------
caves = [s for s in res['sites'] if s['type'] == 'cave_entrance']
den_species = ['dire_wolf', 'jaguar', 'short_faced_bear', 'flat_headed_peccary', 'dire_wolf', 'black_bear', 'flat_headed_peccary', 'jaguar', 'dire_wolf']
for cv, sp in zip(caves, den_species):
    features.append({'type': 'den', 'species': sp, 'pos_xyz': cv['pos_xyz'], 'note': f"uses the {cv['tier']} cave here"})

# ---------- species spawn rules ----------
# zone keys kept stable for the build; parkland = beech-hophornbeam forest, closed_forest = plateau mixed forest,
# hardwood_groves = cove forest (names changed for the ~12,500-yr snapshot, geometry did not)
Z = {1: 'grass_openings', 2: 'parkland', 3: 'closed_forest', 4: 'hardwood_groves', 5: 'bottomland_thicket', 6: 'marsh', 7: 'rocky_barrens', 9: 'talus_woodland', 10: 'pine_savanna'}
species = [
 # name, zones (weights), group, activity, season, threat, evidence, notes
 dict(id='white_tailed_deer', name='White-tailed deer', zones={2: 3, 4: 3, 5: 2, 1: 1, 3: 1}, group=[1, 6], active='dawn/dusk', season='all year', threat='prey',
      evidence='local: the one large mammal from these cave faunas still alive today', notes='Common everywhere along edges; early-game food and hide.'),
 dict(id='elk', name='Elk (wapiti)', zones={1: 3, 2: 3, 4: 1}, group=[6, 25], active='dawn/dusk', season='all year; bulls bugle in autumn rut', threat='low (bulls defend in rut)',
      evidence='regional: Georgia and Alabama Pleistocene finds', notes='Herds on the grassy openings; drink at springs.'),
 dict(id='caribou', name='Caribou', zones={1: 3, 2: 2, 3: 1}, group=[10, 40], active='day', season='winter migrants, through the ridge gaps',
      threat='prey', evidence='local: remains in NW Georgia caves and at Ladds; Alabama has the southernmost record', notes='Seasonal event: herds pour through the trails in cold months.'),
 dict(id='mastodon', name='American mastodon', zones={2: 3, 3: 2, 4: 2, 5: 2}, group=[3, 8], active='day', season='all year', threat='high if provoked; bulls solitary',
      evidence='regional: browsers found in spring deposits across the Southeast; dying out around 12,600 yr ago (kept common for gameplay)', notes='Family groups of cows and calves; bulls alone. Gather at springs and licks.'),
 dict(id='flat_headed_peccary', name='Flat-headed peccary', zones={2: 2, 4: 2, 7: 2, 3: 1}, group=[8, 20], active='dusk/night', season='all year', threat='medium (herd charges)',
      evidence='regional: used caves heavily in Tennessee', notes='Shelter in caves and rocky barrens; noisy herds.'),
 dict(id='tapir', name='Vero tapir', zones={5: 3, 6: 3, 4: 1}, group=[1, 2], active='night', season='all year', threat='low',
      evidence='local: Walker County (next door) record; cold-tolerant species', notes='Shy; bottomland thickets and marsh edges by the river.'),
 dict(id='ground_sloth', name="Jefferson's ground sloth", zones={4: 3, 3: 2, 5: 1}, group=[1, 1], active='day', season='all year', threat='medium (claws)',
      evidence='regional: southern Appalachian Pleistocene', notes='Rare, slow browser in the hardwood groves.'),
 dict(id='giant_beaver', name='Giant beaver', zones={6: 3, 5: 2}, group=[1, 3], active='dusk/night', season='all year', threat='low',
      evidence='regional: Georgia finds', notes='In marshes and slow river bends; lodges are landmarks.'),
 dict(id='wolf', name='Wolf (smaller pack)', zones={2: 2, 1: 2, 3: 1}, group=[2, 4], active='dusk/night', season='all year', threat='medium',
      evidence='regional: red wolf with megafauna in a Tennessee cave', notes='Low-threat early predator, per the design notes.'),
 dict(id='dire_wolf', name='Dire wolf', zones={1: 2, 2: 2, 3: 1}, group=[4, 8], active='dusk/night', season='all year', threat='high',
      evidence='regional: denned in Tennessee caves and gnawed deer bones there', notes='Packs hunt the grassy openings; den in caves (see dens).'),
 dict(id='jaguar', name='Pleistocene jaguar', zones={4: 2, 3: 2, 5: 2, 7: 1}, group=[1, 1], active='night', season='all year', threat='high (ambush)',
      evidence='local: Ladds Quarry and Kingston Saltpeter Cave, Bartow County', notes='Ambushes near water and in the groves; dens in caves.'),
 dict(id='short_faced_bear', name='Giant short-faced bear', zones={2: 2, 3: 2, 1: 1}, group=[1, 1], active='any', season='all year', threat='apex',
      evidence='regional: Tennessee cave finds', notes='Rare roaming apex predator and scavenger; drawn to carcasses.'),
 dict(id='black_bear', name='Black bear', zones={3: 3, 4: 2}, group=[1, 3], active='any', season='dens in winter', threat='medium',
      evidence='regional: Georgia Pleistocene finds', notes='Forest; dens in caves over winter.'),
 # added Nov 30 to match the art chat's built models
 dict(id='wild_turkey', name='Wild turkey', zones={2: 3, 1: 2, 4: 2, 5: 1}, group=[4, 15], active='day; roosts in trees at night', season='all year; flocks gather on beech and oak mast in fall', threat='prey',
      evidence='regional: common in southeastern Pleistocene cave faunas', notes='Scratching in the leaf litter under beech and oak; roost trees near water.'),
 dict(id='passenger_pigeon', name='Passenger pigeon', zones={2: 3, 4: 2, 3: 1}, group=[50, 500], active='day', season='fall: huge flocks follow the beech mast', threat='prey',
      evidence='historic: tied to beech and oak mast across eastern forests', notes='Render as flocks; a flock event over beech forest is a fall landmark moment.'),
 dict(id='gray_fox', name='Gray fox', zones={2: 2, 4: 2, 7: 2, 9: 2}, group=[1, 2], active='dusk/night', season='all year', threat='low',
      evidence='regional: southeastern Pleistocene faunas', notes='Climbs trees; dens in rocky ledges and the boulder field.'),
 dict(id='cottontail', name='Cottontail rabbit', zones={1: 3, 5: 2, 2: 1}, group=[1, 3], active='dawn/dusk', season='all year', threat='prey',
      evidence='regional: common in southeastern cave faunas', notes='Edges of openings and canebrakes; easy early food and snare target.'),
 dict(id='beautiful_armadillo', name='Beautiful armadillo', zones={1: 2, 2: 2, 5: 2}, group=[1, 2], active='night', season='all year', threat='low',
      evidence='regional: Dasypus bellus, late Pleistocene of the Southeast', notes='Digs in soft ground along openings and bottomland edges.'),
]
SAVANNA = {'elk': 3, 'caribou': 3, 'mastodon': 2, 'white_tailed_deer': 2, 'dire_wolf': 2, 'wolf': 2, 'short_faced_bear': 1,
           'wild_turkey': 1, 'cottontail': 2, 'flat_headed_peccary': 1, 'gray_fox': 1}   # plateau savanna (Nov 30)
for s in species:
    if s['id'] in SAVANNA: s['zones'][10] = SAVANNA[s['id']]
for s in species: s['zones'] = {Z[k]: v for k, v in s['zones'].items()}
# models from the art chat (branch art/animal-library); all face +X and are normalized to ~1 m: scale to true size
_M = 'art/models/animals/'
MODELS = {'white_tailed_deer': ([_M + 'whitetail_doe_rigged.glb', _M + 'whitetail_buck_rigged.glb'], 'shoulder 0.9 m doe / 1.0 m buck'),
          'elk': ([_M + 'elk_cow_rigged.glb', _M + 'elk_bull_rigged.glb'], 'shoulder 1.4 m cow / 1.5 m bull'),
          'mastodon': ([_M + 'mastodon_cow_rigged.glb', _M + 'mastodon_bull_rigged.glb'], 'shoulder 2.3 m cow / 2.8 m bull'),
          'flat_headed_peccary': ([_M + 'flat_headed_peccary_rigged.glb'], 'shoulder 0.75 m'),
          'ground_sloth': ([_M + 'jeffersons_ground_sloth_rigged.glb'], 'hips 1.1 m'),
          'giant_beaver': ([_M + 'giant_beaver_rigged.glb'], 'length 2 m'),
          'dire_wolf': ([_M + 'dire_wolf_rigged.glb'], 'shoulder 0.8 m'),
          'jaguar': ([_M + 'jaguar_rigged.glb'], 'shoulder 0.8 m'),
          'short_faced_bear': ([_M + 'short_faced_bear_rigged.glb'], 'shoulder 1.6 m'),
          'wild_turkey': ([_M + 'wild_turkey_gobbler_rigged.glb'], 'height 1 m'),
          'passenger_pigeon': ([_M + 'passenger_pigeon_rigged.glb'], 'length 0.4 m'),
          'gray_fox': ([_M + 'gray_fox_rigged.glb'], 'shoulder 0.4 m'),
          'cottontail': ([_M + 'cottontail_rigged.glb'], 'length 0.4 m'),
          'beautiful_armadillo': ([_M + 'beautiful_armadillo_rigged.glb'], 'length 1.2 m')}
for s in species:
    m = MODELS.get(s['id'])
    s['models'] = m[0] if m else []
    s['true_size'] = m[1] if m else None
    if not m: s['model_note'] = 'no model yet (art chat): use a stand-in or leave out of spawns until built'

inside = np.load(f'{WORK}/inside.npy') if os.path.exists(f'{WORK}/inside.npy') else np.ones((GH, GW), bool)
features = [f for f in features if inside[int(np.clip(f['pos_xyz'][2] / S, 0, GH - 1)), int(np.clip(f['pos_xyz'][0] / S, 0, GW - 1))]]
# ridgeline paths: walkable crests people used as highways. Ridges run N-S, so find ridge-top points per row
# (local max across a +-120 m window with >= 25 m prominence) and chain them row to row.
ridgelines = []
Hs3 = ndimage.gaussian_filter(H, 3)
mx = ndimage.maximum_filter1d(Hs3, size=int(240 / S), axis=1)
mn = ndimage.minimum_filter1d(Hs3, size=int(600 / S), axis=1)
K_ = float(H.max()) / 218.77
top = (Hs3 >= mx - 0.01) & (Hs3 - mn > 25 * K_) & inside & (slope < 30)
chains = []                                                    # each chain: list of (r, c)
active = []
step = 10
for r in range(0, GH, step):
    cs_ = np.nonzero(top[r])[0]
    used = set(); new_active = []
    for ch in active:
        lr, lc = ch[-1]
        if len(cs_):
            j = int(np.argmin(np.abs(cs_ - lc)))
            if abs(cs_[j] - lc) * S < 40 and j not in used:
                ch.append((r, int(cs_[j]))); used.add(j); new_active.append(ch); continue
        chains.append(ch)
    for j, c in enumerate(cs_):
        if j not in used: new_active.append([(r, int(c))])
    active = new_active
chains += active
for ch in chains:
    if (ch[-1][0] - ch[0][0]) * S < 400: continue                   # keep ridges at least 400 m long
    pts = [pos(r, c) for r, c in ch]
    ridgelines.append({'length_m': int((ch[-1][0] - ch[0][0]) * S), 'points_xyz': pts})
os.makedirs(OUT, exist_ok=True)
json.dump({'coord_note': 'Godot units: X east, Z south, Y up (terrain height); origin at map top-left; meters',
           'zone_ids': {v: k for k, v in Z.items()},
           'species': species,
           'features': features,
           'trails': trails,
           'ridgelines': ridgelines,
           'gameplay_note': 'Snapshot ~12,500 years ago, when the real megafauna were in their last centuries. Joe\'s call: keep megafauna more common than they really were, for fun. Spawn weights here are game numbers, not population estimates.',
           'ridgeline_note': 'Crest paths: people travelled, hunted and camped along ridges; ground predators patrol the valleys more. Suggest lower predator spawn weight on crests.'}, open(f'{OUT}/chattooga_fauna.json', 'w'), indent=1, allow_nan=False)
Image.fromarray(trail_full.astype('uint8') * 255).save(f'{OUT}/chattooga_trails_mask.png')
import collections
print(collections.Counter(f['type'] for f in features), 'trails', len(trails), 'ridgelines', len(ridgelines))
np.save(f'{WORK}/trails.npy', trail_full)

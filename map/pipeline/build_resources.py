"""Geology (Macrostrat) -> game grid rock map, then caves / chert / iron / coal placement.
Real geology picks the major sites; a sparser gamified scatter spreads each resource across the map."""
import sys, os, json, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from paths import WORK, SRC
import numpy as np
from shapely.geometry import shape, Polygon, MultiPolygon
from rasterio.features import rasterize
from scipy import ndimage
from PIL import Image
import mapxform as M

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
rng = np.random.default_rng(1729)
H = np.load(f'{WORK}/carved.npy').astype('float64')
water = np.load(f'{WORK}/water.npy'); swamp = np.load(f'{WORK}/swamp.npy')
GH, GW = H.shape
S = M.SPACING

# ---------- rock classes ----------
CLASSES = {  # id: (label, rgb, unit-name keywords)
    1: ('Plateau sandstone & coal measures', (196, 170, 120), ['Pottsville', 'Gizzard', 'Sewanee', 'Pennsylvanian']),
    2: ('Chert (Fort Payne / Armuchee)', (200, 80, 60), ['Fort Payne', 'Armuchee Chert']),
    3: ('Limestone (cave-forming)', (120, 160, 210), ['Bangor', 'Monteagle', 'Newala', 'Chickamauga Limestone', 'Tuscumbia', 'Moccasin', 'Maynardville', 'Limestone unit', 'Unnamed limestone', 'Limestone and shale']),
    4: ('Knox dolomite (cherty, karst)', (90, 150, 110), ['Knox', 'Shady Dolomite']),
    5: ('Red Mountain Fm (iron ore)', (150, 40, 40), ['Red Mountain']),
    6: ('Shale & mixed', (150, 140, 120), ['Shale', 'Floyd', 'Conasauga', 'Rome', 'Sequatchie', 'Hartselle', 'Pride Mountain', 'Chickamauga Group', 'Ordovician', 'Mississippian', 'Devonian', 'Lavender']),
}
def classify(name):
    for cid in (2, 5, 1, 4, 3, 6):          # chert & iron win over generic matches
        if any(k.lower() in name.lower() for k in CLASSES[cid][2]): return cid
    return 6

fc = json.load(open(f'{SRC}/macrostrat_raw.geojson'))
shapes, units = [], {}
def to_game_poly(g):
    def ring(cs):
        a = np.array(cs)[:, :2]; r, c = M.lonlat_to_game_px(a[:, 0], a[:, 1]); return np.column_stack([c, r])
    if isinstance(g, Polygon): return Polygon(ring(g.exterior.coords), [ring(i.coords) for i in g.interiors])
    return MultiPolygon([to_game_poly(p) for p in g.geoms])
for f in fc['features']:
    p = f['properties']
    if p['_layer'] != 'units' or p.get('name') in (None, '', 'water'): continue
    g = shape(f['geometry'])
    if g.geom_type not in ('Polygon', 'MultiPolygon') or g.is_empty: continue
    cid = classify(p['name'])
    units.setdefault(p['name'], cid)
    shapes.append((to_game_poly(g.buffer(0)), cid))
# draw generic first, specific (chert/iron) last so they win at overlaps
prio = {6: 0, 1: 1, 4: 2, 3: 3, 5: 4, 2: 5}
shapes.sort(key=lambda s: prio[s[1]])
rock = rasterize(shapes, out_shape=(GH, GW), fill=0, dtype='uint8')
# fill any gaps with nearest class
if (rock == 0).any():
    _, (ir, ic) = ndimage.distance_transform_edt(rock == 0, return_indices=True); rock = rock[ir, ic]
print({CLASSES[k][0]: round(float((rock == k).mean() * 100), 1) for k in CLASSES})

# ---------- terrain helpers ----------
Hs = ndimage.gaussian_filter(H, 2)
gy, gx = np.gradient(Hs, S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
edge = 60  # px margin from map edge
inner = np.zeros_like(water); inner[edge:-edge, edge:-edge] = True
if os.path.exists(f'{WORK}/inside.npy'): inner &= np.load(f'{WORK}/inside.npy')
streams = json.load(open(sys.argv[2] if len(sys.argv) > 2 else f'{OUT}/../water/chattooga_streams.json'))['streams']

def pos(r, c):
    r = int(np.clip(r, 0, GH - 1)); c = int(np.clip(c, 0, GW - 1))
    return [round(c * S, 1), round(float(H[r, c]), 2), round(r * S, 1)]

def pick_sites(score, n, min_sep_m, mask):
    """Greedy: highest score first, enforcing spacing."""
    sc = np.where(mask & inner, score, -np.inf)
    sc_small = sc[::4, ::4]
    order = np.argsort(sc_small, axis=None)[::-1]
    out = []
    for idx in order:
        if len(out) >= n: break
        r, c = np.unravel_index(idx, sc_small.shape); r *= 4; c *= 4
        if not np.isfinite(sc[r, c]): break
        if all((r - a) ** 2 + (c - b) ** 2 >= (min_sep_m / S) ** 2 for a, b in out): out.append((r, c))
    return out

def scatter(mask, n, min_sep_m):
    rr, cc = np.nonzero(mask & inner & ~water)
    out = []
    if len(rr) == 0: return out
    for i in rng.permutation(len(rr)):
        r, c = rr[i], cc[i]
        if all((r - a) ** 2 + (c - b) ** 2 >= (min_sep_m / S) ** 2 for a, b in out): out.append((r, c))
        if len(out) >= n: break
    return out

def unit_at(r, c): return CLASSES[int(rock[r, c])][0]
sites = []
def add(kind, tier, r, c, note, **kw):
    sites.append({'type': kind, 'tier': tier, 'pos_xyz': pos(r, c), 'rock': unit_at(r, c), 'note': note, **kw})

# ---------- caves ----------
# Escarpment caves: limestone/dolomite on steep slopes (bluff bases under the plateau caprock and ridge flanks).
lime = np.isin(rock, [3, 4])
near_caprock = ndimage.binary_dilation(rock == 1, iterations=int(250 / S))
cave_score = np.clip((slope - 15) / 25, 0, 1) * (1 + 1.5 * near_caprock) + rng.random(H.shape) * 0.05
for r, c in pick_sites(cave_score, 5, 900, lime & (slope > 18) & ~water):
    a = np.arctan2(-gx[r, c], -gy[r, c])   # facing downhill, in map coords
    add('cave_entrance', 'major', r, c, 'Bluff cave in limestone/dolomite below harder rock',
        facing_dir_xz=[round(float(np.sin(a)), 3), round(float(np.cos(a)), 3)])
# Valley karst: sinkhole caves on flatter limestone/Knox ground
for r, c in pick_sites(rng.random(H.shape), 4, 1200, lime & (slope < 10) & ~water & ~swamp):
    add('cave_entrance', 'sinkhole', r, c, 'Sinkhole / small cave in valley karst', facing_dir_xz=[0, 0])

# ---------- chert ----------
chert = rock == 2
# major chert pits: exposed chert outcrop (some slope, on ridges)
west = np.zeros_like(water); west[:, :GW // 2] = True
for side in (west, ~west):
  for r, c in pick_sites(np.clip(slope / 25, 0, 1) + rng.random(H.shape) * 0.2, 2, 1200, chert & (slope > 6) & ~water & side):
    add('chert_quarry', 'major', r, c, 'Major chert outcrop / quarry pit (Fort Payne or Armuchee Chert)')
_have = [(int(x['pos_xyz'][2] / S), int(x['pos_xyz'][0] / S)) for x in sites if x['type'] == 'chert_quarry']
if len(_have) < 4:                                                  # top up to 4 anywhere chert crops out in the playable area
    for r, c in pick_sites(np.clip(slope / 25, 0, 1) + rng.random(H.shape) * 0.2, 12, 900, chert & (slope > 4) & ~water):
        if len(_have) >= 4: break
        if all((r - a) ** 2 + (c - b) ** 2 >= (900 / S) ** 2 for a, b in _have):
            _have.append((r, c)); add('chert_quarry', 'major', r, c, 'Major chert outcrop / quarry pit (Fort Payne or Armuchee Chert)')
# creek nodules: points along streams, denser where the stream runs through chert or Knox
for s in streams:
    pts = np.array(s['points_xyz'])
    if len(pts) < 2: continue
    for i in range(0, len(pts), 3):
        x, _, z = pts[i]; r, c = int(z / S), int(x / S)
        if not (0 <= r < GH and 0 <= c < GW): continue
        k = rock[r, c]
        p = 0.35 if k == 2 else 0.16 if k == 4 else 0.04      # gamified: some nodules everywhere
        if rng.random() < p:
            off = rng.normal(0, 3, 2)                         # on the gravel bar beside the channel
            add('chert_nodule', 'creek', int(r + off[0]), int(c + off[1]), 'Chert nodules in creek gravel', stream=s['name'])
# Knox residuum: field nodules
for r, c in scatter(rock == 4, 25, 250): add('chert_nodule', 'field', r, c, 'Chert nodules weathered out of Knox dolomite')

# ---------- iron ----------
for side, n in ((west, 1), (~west, 2)):
  for r, c in pick_sites(np.clip(slope / 20, 0, 1) + rng.random(H.shape) * 0.3, n, 1200, (rock == 5) & ~water & side):
    add('iron_outcrop', 'major', r, c, 'Red hematite ore bed (Red Mountain Formation)')
for r, c in scatter((rock == 4) & (slope < 8), 12, 450): add('iron_nodule', 'field', r, c, 'Brown iron ore nodules in red clay residuum')

# ---------- coal ----------
coal_rock = rock == 1
for r, c in pick_sites(np.clip((slope - 10) / 25, 0, 1) + rng.random(H.shape) * 0.2, 3, 1000, coal_rock & (slope > 12) & ~water):
    add('coal_seam', 'major', r, c, 'Coal seam exposed in a bluff or creek gorge (Pennsylvanian coal measures)')
for r, c in scatter(coal_rock & (slope < 12), 8, 500): add('coal_float', 'field', r, c, 'Loose coal float washed out of a thin seam')

inside = np.load(f'{WORK}/inside.npy') if os.path.exists(f'{WORK}/inside.npy') else np.ones((GH, GW), bool)
sites = [s for s in sites if inside[int(np.clip(s['pos_xyz'][2] / S, 0, GH - 1)), int(np.clip(s['pos_xyz'][0] / S, 0, GW - 1))]]
# ---------- outputs ----------
import collections
os.makedirs(OUT, exist_ok=True)
Image.fromarray(rock).save(f'{OUT}/chattooga_rock_index.png')
pal = np.zeros((256, 3), 'uint8')
for k, v in CLASSES.items(): pal[k] = v[1]
Image.fromarray(pal[rock]).save(f'{OUT}/chattooga_rock_colors.png')
json.dump({'coord_note': 'Godot units: X east, Z south, Y up (terrain height); origin at map top-left; meters',
           'rock_classes': {k: v[0] for k, v in CLASSES.items()},
           'units_by_class': {CLASSES[c][0]: sorted(n for n, cc in units.items() if cc == c) for c in CLASSES},
           'sites': sites}, open(f'{OUT}/chattooga_resources.json', 'w'), indent=1, allow_nan=False)
print(collections.Counter((s['type'], s['tier']) for s in sites))
np.save(f'{WORK}/rock.npy', rock)

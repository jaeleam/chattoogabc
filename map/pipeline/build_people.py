"""Camps for a fall snapshot ~12,500 years ago: a few big settled camps, smaller nomadic camps, hostile spawn camps.
Placement rules from Southeastern Paleoindian settlement research:
 - sites cluster where major rivers, physiographic boundaries (here: the Lookout escarpment foot) and stone sources meet
 - shoals/fords and creek mouths (confluences) draw sites
 - bands met at a few aggregation camps; small task camps sat near game, stone and overlooks
 - limestone bluff shelters above creeks were used seasonally
Usage: python build_people.py <out_dir>   (after build_fauna)"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage
from PIL import Image
import mapxform as M
from paths import WORK

OUT = sys.argv[1]; MAP = os.path.dirname(os.path.abspath(OUT.rstrip('/')))
S = M.SPACING
rng = np.random.default_rng(15000)   # seed kept so camp positions stay put
H = np.load(f'{WORK}/carved.npy').astype('float64'); GH, GW = H.shape
water = np.load(f'{WORK}/water.npy'); swamp = np.load(f'{WORK}/swamp.npy'); rock = np.load(f'{WORK}/rock.npy')
veg = np.load(f'{WORK}/veg.npy'); inside = np.load(f'{WORK}/inside.npy'); gbrow = np.load(f'{WORK}/gbrow.npy')
K = float(H.max()) / 218.77
res = json.load(open(f'{MAP}/geology/chattooga_resources.json'))['sites']
fauna = json.load(open(f'{MAP}/fauna/chattooga_fauna.json'))
esc = json.load(open(f'{MAP}/terrain/chattooga_escarpment.json'))
streams = json.load(open(f'{MAP}/water/chattooga_streams.json'))['streams']

Hs = ndimage.gaussian_filter(H, 3)
gy, gx = np.gradient(Hs, S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
a = np.radians(M.ANGLE)
northness = (gy * np.cos(a) + gx * np.sin(a)) / np.maximum(np.hypot(gx, gy), 1e-6); northness[slope < 3] = 0
def dist_to(mask): return ndimage.distance_transform_edt(~mask) * S
def pts_mask(pts):
    m = np.zeros((GH, GW), bool)
    for x, _, z in pts:
        r, c = int(z / S), int(x / S)
        if 0 <= r < GH and 0 <= c < GW: m[r, c] = True
    return m
river = np.zeros((GH, GW), bool); bigcreek = np.zeros((GH, GW), bool)
for s in streams:
    m = pts_mask(s['points_xyz'])
    if s['order'] >= 7: river |= m
    elif s['order'] >= 4: bigcreek |= m
river = ndimage.binary_dilation(river, iterations=3) | (water & ndimage.binary_dilation(river, iterations=10))
d_river = dist_to(river); d_creek = dist_to(bigcreek | river); d_water = dist_to(water)
springs = [f for f in fauna['features'] if f['type'] == 'spring']
fords = [f for f in fauna['features'] if f['type'] == 'ford']
grazing = [f for f in fauna['features'] if f['type'] == 'grazing_ground']
d_spring = dist_to(pts_mask([f['pos_xyz'] for f in springs]))
d_ford = dist_to(pts_mask([f['pos_xyz'] for f in fords]))
d_graze = dist_to(pts_mask([f['pos_xyz'] for f in grazing]))
d_chert = dist_to((rock == 2) | pts_mask([s['pos_xyz'] for s in res if s['type'] in ('chert_quarry',)]))
d_quarry = dist_to(pts_mask([s['pos_xyz'] for s in res if s['type'] == 'chert_quarry']))
caves = [s for s in res if s['type'] == 'cave_entrance']
d_cave = dist_to(pts_mask([c['pos_xyz'] for c in caves]))
ups = [rt['bottom_xyz'] for rt in esc['routes']]
d_up = dist_to(pts_mask(ups))
d_trail = dist_to(np.load(f'{WORK}/trails.npy'))
# confluences: where two named/bigger streams meet (points of different streams within 20 m)
conf = []
big = [s for s in streams if s['order'] >= 4]
for i, s1 in enumerate(big):
    p1 = np.array(s1['points_xyz'])[:, [0, 2]]
    for s2 in big[i + 1:]:
        if s1['name'] and s1['name'] == s2['name']: continue
        p2 = np.array(s2['points_xyz'])[:, [0, 2]]
        dd = np.hypot(*(p1[:, None, :] - p2[None, :, :]).transpose(2, 0, 1))
        k = np.unravel_index(np.argmin(dd), dd.shape)
        if dd[k] < 20: conf.append([p1[k[0]][0], 0, p1[k[0]][1]])
d_conf = dist_to(pts_mask(conf)) if conf else np.full((GH, GW), 1e9)
# terrace: above the nearest water by a few metres (dry footing, out of floods), not swamp
_, (wr, wc) = ndimage.distance_transform_edt(~water, return_indices=True)
above_water = H - H[wr, wc]
cols = np.arange(GW)[None, :]
gfoot = np.load(f'{WORK}/gfoot.npy')
d_escfoot = np.abs(cols * S - gfoot[:, None] * S)                   # the escarpment foot (physiographic boundary)
ginner = np.load(f'{WORK}/ginner.npy')
inner_valley = (cols >= gfoot[:, None] - 25) & (cols <= ginner[:, None])   # floor between Lookout and the first ridge
flat_ok = (slope < 7) & ~water & ~swamp & inside & (veg != 7)
# a camp needs ~1 ha of flat ground around it
flat_area = ndimage.uniform_filter(flat_ok.astype('float32'), size=int(100 / S))
def near(d, scale): return np.exp(-d / scale)
prospect = ndimage.maximum_filter(Hs, size=int(300 / S)) - Hs           # how much higher ground is nearby (shelter)

camps = []
# counts (PM brief Nov 30: 3 settled was too few; exact numbers get tuned in balancing)
N_SETTLED, N_NOMADIC_EACH, N_HOSTILE = 5, 2, 10
SEP_SETTLED, SEP_NOMADIC, SEP_HOSTILE = 1800, 900, 700
summ = np.load(f'{WORK}/summ_region.npy')
def place(kind, score, n, sep_m, mask, why, extra=None):
    sc = np.where(mask & flat_ok & (flat_area > 0.6), score, -np.inf)[::4, ::4]
    order = np.argsort(sc, axis=None)[::-1]; got = 0
    for idx in order:
        if got >= n or not np.isfinite(sc.flat[idx]): break
        r, c = np.unravel_index(idx, sc.shape); r *= 4; c *= 4
        if all(np.hypot(r - q['_rc'][0], c - q['_rc'][1]) * S >= sep_m(q) for q in camps):
            camps.append({'type': kind, '_rc': (r, c), 'why': why(r, c), **(extra(r, c) if extra else {})}); got += 1

def fmt_near(r, c):
    out = []
    if d_river[r, c] < 300: out.append(f'Chattooga River {int(d_river[r, c])} m')
    elif d_creek[r, c] < 300: out.append(f'creek {int(d_creek[r, c])} m')
    if d_spring[r, c] < 600: out.append(f'spring {int(d_spring[r, c])} m')
    if d_ford[r, c] < 600: out.append(f'ford {int(d_ford[r, c])} m')
    if d_conf[r, c] < 600: out.append(f'creek mouth {int(d_conf[r, c])} m')
    if d_quarry[r, c] < 1500: out.append(f'chert quarry {int(d_quarry[r, c])} m')
    elif d_chert[r, c] < 800: out.append(f'chert outcrop {int(d_chert[r, c])} m')
    if d_up[r, c] < 800: out.append(f'way up Lookout {int(d_up[r, c])} m')
    if d_graze[r, c] < 800: out.append(f'grazing ground {int(d_graze[r, c])} m')
    if d_cave[r, c] < 600: out.append(f'cave {int(d_cave[r, c])} m')
    return out

# ---------- big settled camps (gathering places) ----------
terrace = np.clip((above_water - 1.5 * K) / (4 * K), 0, 1) * (above_water < 25 * K)
big_score = (2.0 * near(d_creek, 250) + 1.5 * near(d_conf, 500) + 1.2 * near(d_ford, 600) + 1.5 * near(d_chert, 1200)
             + 1.0 * near(d_spring, 500) + 1.2 * near(d_escfoot, 700) + 0.8 * near(d_graze, 800)
             + 0.6 * np.clip(-northness, 0, 1) + 0.5 * np.clip(prospect / (30 * K), 0, 1)) * terrace
big_mask = (d_creek < 400) | (d_water < 250) | (d_spring < 300)        # river, any perennial creek, or a spring
place('settled_camp', big_score, N_SETTLED, lambda q: SEP_SETTLED, big_mask, fmt_near,
      lambda r, c: {'size': 'large', 'people': '25-60 (several families)', 'structures': 'hide-and-pole lodges, drying racks, hearths, a work floor'})

# the escarpment foot is the strongest physiographic boundary: make sure one gathering camp sits in the inner valley below it
if not any(q['type'] == 'settled_camp' and inner_valley[q['_rc']] for q in camps):
    foot = (1.5 * near(d_spring, 400) + 1.5 * near(np.minimum(d_creek, d_water), 300) + 1.5 * near(d_chert, 800) + 1.0 * near(d_up, 900)
            + 0.8 * near(d_cave, 800) + 0.6 * np.clip(-northness, 0, 1) + 0.5 * near(d_graze, 900))
    place('settled_camp', foot, 1, lambda q: 2000, inner_valley & ((d_creek < 400) | (d_spring < 400) | (d_water < 200)), fmt_near,
          lambda r, c: {'size': 'large', 'people': '25-60 (several families)', 'structures': 'hide-and-pole lodges, drying racks, hearths, a work floor; a bluff shelter nearby'})

# ---------- small nomadic camps (task camps) ----------
roles = [
    ('hunting camp', 2.0 * near(d_graze, 400) + 1.0 * near(d_water, 300) + 0.8 * near(d_trail, 150) + 0.5 * np.clip(prospect / (20 * K), 0, 1),
     d_graze < 900, '3-8 hunters; brush shelters, a meat-drying rack, a lookout'),
    ('stone-working camp', 3.0 * near(d_quarry, 300) + 1.0 * near(d_water, 400) + 0.5 * near(d_trail, 300),
     d_quarry < 800, '3-6 knappers; a knapping floor, a heat-treating fire pit, chert piles'),
    ('ridge overlook camp', 2.0 * np.clip(prospect * -1 + 40 * K, 0, None) / (40 * K) + 1.5 * near(dist_to(np.load(f'{WORK}/crest_px.npy')), 60) + 0.6 * near(d_graze, 1500),
     dist_to(np.load(f'{WORK}/crest_px.npy')) < 120, '2-5 scouts/hunters; a windbreak and a small fire on a crest with a view over the grazing grounds'),
    ('plateau hunting camp', 1.5 * near(d_water, 300) + 1.0 * (veg == 10) + 0.8 * near(d_trail, 300),
     (rock == 1) & (cols < gbrow[:, None] - 50), '3-6 hunters up top; brush lean-tos at a glade edge'),
    ('nut and hide camp', 2.0 * (veg == 4) + 1.0 * near(d_water, 300) + 0.6 * np.clip(-northness, 0, 1),
     ndimage.binary_dilation(veg == 4, iterations=15), '4-8 people; gathering beechnuts and acorns in a sheltered cove, scraping hides'),
    ('fishing camp', 2.0 * near(d_river, 120) + 1.2 * near(d_ford, 400) + 0.6 * near(d_trail, 300),
     d_river < 300, '3-8 people; fish weirs and drying racks on a river bar'),
    ('cane and cattail camp', 2.0 * summ + 1.5 * near(d_water, 150) + 0.5 * near(d_trail, 300),
     summ & (d_water < 400), '4-8 people in the Bottoms; cutting cane, gathering cattail, weaving mats and baskets'),
]
for name, sc, msk, crew in roles:
    place('nomadic_camp', sc, N_NOMADIC_EACH * (2 if name == 'hunting camp' else 1), lambda q: SEP_NOMADIC if q['type'] != 'settled_camp' else 800, msk, fmt_near,
          (lambda nm, cw: (lambda r, c: {'size': 'small', 'role': nm, 'people': cw}))(name, crew))

# ---------- hostile camps (spawn points that pop up) ----------
cover = (veg == 3) | (veg == 4) | (veg == 5)
d_cover = dist_to(cover)
choke = 1.5 * near(d_ford, 300) + 1.5 * near(d_up, 300) + 1.0 * near(d_trail, 80) + 1.0 * near(d_cover, 60)
far_from_big = np.ones((GH, GW), bool)
for q in camps:
    if q['type'] == 'settled_camp':
        rr, cc = np.ogrid[:GH, :GW]
        far_from_big &= ((rr - q["_rc"][0]) ** 2 + (cc - q["_rc"][1]) ** 2) * S * S > 1000 ** 2
_rr, _cc = np.ogrid[:GH, :GW]
far_from_big &= ((_rr - 3000 / S) ** 2 + (_cc - 3440 / S) ** 2) * S * S > 1200 ** 2   # keep the starting area (Great Beech) calm
place('hostile_camp', choke, N_HOSTILE, lambda q: SEP_HOSTILE, far_from_big & (d_trail < 250), fmt_near,
      lambda r, c: {'size': 'small', 'people': '3-6 raiders', 'spawn': 'pops up and moves; reuse after cleared',
                    'tactic': 'watches a ' + ('ford' if d_ford[r, c] < 400 else 'way up Lookout' if d_up[r, c] < 400 else 'trail') + ' from cover'})

# ---------- output ----------
FALL = {
 'settled_camp': ['drying meat and hides for winter', 'rut-season elk and deer hunts', 'heat-treating and knapping chert', 'trading and meeting other bands'],
 'nomadic_camp': ['following herds before winter', 'gathering stone, nuts or hides', 'scouting for the caribou arriving with the cold'],
 'hostile_camp': ['raiding hunters and stone carriers', 'watching crossings'],
}
outc = []
for q in camps:
    r, c = q['_rc']
    item = {k: v for k, v in q.items() if k != '_rc'}
    item['pos_xyz'] = [round(c * S, 1), round(float(H[r, c]), 2), round(r * S, 1)]
    item['near'] = item.pop('why')
    item['fall_activities'] = FALL[q['type']]
    outc.append(item)
# real-world location (for comparing with known sites): game -> rotated real grid -> UTM -> lon/lat
from pyproj import Transformer
_F = M._load(); _tr = Transformer.from_crs('EPSG:26916', 'EPSG:4326', always_xy=True)
TOWNS = {'Summerville': (34.4807, -85.3477), 'Trion': (34.5434, -85.3105), 'Lyerly': (34.4037, -85.4044), 'Menlo': (34.4834, -85.4794),
         'Pennville': (34.5084, -85.3283), 'Gore': (34.4426, -85.2433), 'Teloga': (34.5856, -85.4280), 'Chelsea': (34.5170, -85.4315)}
def real_loc(x, z):
    lr = z / S / M.ZOOM_Z; r0 = int(np.clip(round(lr), 0, _F.shape[0] - 1))
    lc = float(np.interp(x, _F[r0], np.arange(_F.shape[1])))
    ur, uc = M._R @ np.array([lr + M.CROP[0], lc + M.CROP[2]]) + M._off
    lon, lat = _tr.transform(M.E0 + (uc + 0.5) * M.CELL, M.N0 - (ur + 0.5) * M.CELL)
    best = min(TOWNS.items(), key=lambda t: np.hypot((t[1][0] - lat) * 111, (t[1][1] - lon) * 92))
    dkm = np.hypot((best[1][0] - lat) * 111, (best[1][1] - lon) * 92)
    dirn = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'][int(((np.degrees(np.arctan2((lon - best[1][1]) * 92, (lat - best[1][0]) * 111)) + 22.5) % 360) // 45)]
    return round(float(lat), 5), round(float(lon), 5), f'about {dkm:.1f} km {dirn} of {best[0]}'
for item in outc:
    la, lo, desc = real_loc(item['pos_xyz'][0], item['pos_xyz'][2])
    item['real_world'] = {'lat': la, 'lon': lo, 'near': desc}
os.makedirs(OUT, exist_ok=True)
json.dump({'coord_note': 'Godot X east, Z south, Y up; origin at map top-left; meters',
           'snapshot': 'Fall, ~12,500 years ago',
           'camps': outc,
           'confluences_xyz': [[round(x, 1), round(float(H[int(z / S), int(x / S)]), 2), round(z, 1)] for x, _, z in conf]},
          open(f'{OUT}/chattooga_camps.json', 'w'), indent=1, allow_nan=False)
import collections
print(collections.Counter((c['type'], c.get('role', c['size'])) for c in outc))
for c in outc: print(c['type'], c.get('role', ''), c['pos_xyz'], c['real_world'], c['near'])

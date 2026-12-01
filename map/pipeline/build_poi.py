"""Gamification layer: gameplay regions, unique landmarks, and points of interest so something new is in view
every ~200-300 m (about a minute of walking). Real geology/vegetation decides WHAT can go where; spacing is for pacing.
Runs last (after build_people and build_ground).

Outputs (map/poi/):
- chattooga_regions.png       8-bit region id per 2 m pixel (see JSON for ids, names, gameplay notes)
- chattooga_poi.json          regions, landmarks, points of interest
- chattooga_poi_preview.png   preview
Usage: python build_poi.py <map_dir>"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import WORK
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
import mapxform as M

MAP = sys.argv[1]; OUT = f'{MAP}/poi'; os.makedirs(OUT, exist_ok=True)
S = M.SPACING
H = np.load(f'{WORK}/carved.npy').astype('float64'); GH, GW = H.shape
veg = np.load(f'{WORK}/veg.npy'); rock = np.load(f'{WORK}/rock.npy'); inside = np.load(f'{WORK}/inside.npy')
water = np.load(f'{WORK}/water.npy'); swamp = np.load(f'{WORK}/swamp.npy'); summ = np.load(f'{WORK}/summ_region.npy')
hand = np.load(f'{WORK}/hand.npy'); corr = np.load(f'{WORK}/escarpment_corridors.npy'); barrier = np.load(f'{WORK}/escarpment_barrier.npy')
gbrow = np.load(f'{WORK}/gbrow.npy'); gcrest = np.load(f'{WORK}/gcrest.npy')
gfoot = ndimage.gaussian_filter1d(ndimage.median_filter(np.load(f'{WORK}/gfoot.npy'), 61), 30)
ginner = ndimage.gaussian_filter1d(np.load(f'{WORK}/ginner.npy'), 30)
crest_px = np.load(f'{WORK}/crest_px.npy'); sanct = np.load(f'{WORK}/sanctuary_px.npy')
K = float(np.load(f'{WORK}/game_h.npy').max()) / 218.77
rng = np.random.default_rng(41)
Hs = ndimage.gaussian_filter(H, 2); gy, gx = np.gradient(Hs, S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
cc = np.arange(GW)[None, :]
fauna = json.load(open(f'{MAP}/fauna/chattooga_fauna.json')); res = json.load(open(f'{MAP}/geology/chattooga_resources.json'))
camps = json.load(open(f'{MAP}/people/chattooga_camps.json'))['camps']; ground = json.load(open(f'{MAP}/ground/chattooga_ground.json'))
esc = json.load(open(f'{MAP}/terrain/chattooga_escarpment.json'))

def rc(p): return int(np.clip(p[2] / S, 0, GH - 1)), int(np.clip(p[0] / S, 0, GW - 1))
def pos(r, c): return [round(c * S, 1), round(float(H[r, c]), 2), round(r * S, 1)]

# ---------- regions ----------
REG = {
    1: ('Lookout Plateau', 'cold, high, dangerous; hemlock and white pine, rare spruce; coal, rock city, best views; '
        'fewer people, bigger predators; weather hits hardest here', 4),
    2: ('Lookout Bluffs & Boulder Field', 'the cliff and the giant-boulder slope below it; rock shelters with artifacts, '
        'cave dens, ambush cover; only 4 ways up (plus a hidden scramble later)', 4),
    3: ('Inner Valley', 'open floor under Lookout; the Chelsea settled camp, chert quarry, grazing; the cliff wall always '
        'in view to the west', 2),
    4: ('Ridge & Valley', 'the folded middle: wooded ridges as highways and sanctuaries, beech forest, creeks, '
        'sinkholes and glades between them', 2),
    5: ('Summerville Bottoms', 'the swampiest ground in the county: marsh, sloughs, canebrake and cedar along the river; '
        'slow going and wet feet, fog at dawn, ambush predators (jaguar), tapir, giant beaver, waterfowl; rich in cane, '
        'cattail, fish and furs; two settled camps on the higher river terraces', 3),
    6: ("Taylor's Ridge", 'the long eastern wall; walkable crest highway with the view east into future ground', 2),
}
reg = np.full((GH, GW), 4, 'uint8')
reg[cc < gbrow[:, None] - 2] = 1
reg[(cc >= gbrow[:, None] - 2) & (cc <= gfoot[:, None] + 10)] = 2
reg[(cc > gfoot[:, None] + 10) & (cc <= ginner[:, None])] = 3
bott = ndimage.binary_closing(summ | (ndimage.binary_dilation(swamp, iterations=int(150 / S)) & summ), iterations=10)
bott = ndimage.binary_dilation(bott, iterations=int(120 / S)) & (hand < 7 * K) & (reg == 4)
lab, n = ndimage.label(bott); sz = ndimage.sum(bott, lab, range(1, n + 1))
bott = np.isin(lab, 1 + np.where(sz * S * S > 40000)[0])
reg[bott] = 5
reg[cc >= gcrest[:, None] - int(250 / S)] = 6
reg[~inside] = 0
Image.fromarray(reg).save(f'{OUT}/chattooga_regions.png')

# ---------- existing points that already count as "something here" ----------
exist = []
for f in fauna['features']: exist.append(rc(f['pos_xyz']))
for s_ in res['sites']:
    if s_.get('tier') == 'major': exist.append(rc(s_['pos_xyz']))
for q in camps: exist.append(rc(q['pos_xyz']))
for q in ground['rock_shelters']: exist.append(rc(q['pos_xyz']))
for r_ in esc['routes']: exist += [rc(r_['bottom_xyz']), rc(r_['top_xyz'])]

# ---------- landmarks (one-of-a-kind silhouettes to steer by) ----------
landmarks = []; taken = []
def add_lm(name, r, c, what, real, region_note, height_m):
    landmarks.append({'name': name, 'pos_xyz': pos(r, c), 'what': what, 'real_basis': real, 'note': region_note,
                      'silhouette_height_m': height_m}); taken.append((r, c)); exist.append((r, c))
def best(mask, score, min_sep=900):
    sc = np.where(mask & inside, score, -np.inf)
    for t in taken: pass
    order = np.argsort(sc[::4, ::4], axis=None)[::-1]
    for i in order[:20000]:
        r, c = np.unravel_index(i, sc[::4, ::4].shape); r *= 4; c *= 4
        if not np.isfinite(sc[r, c]): break
        if all(np.hypot(r - a, c - b) * S >= min_sep for a, b in taken): return r, c
    return None

routes = sorted(esc['routes'], key=lambda r_: r_['bottom_xyz'][2])
# 1 Split Rock: giant split boulder at the foot, a quiet hint toward the 2nd way up
br_ = rc(routes[1]['bottom_xyz'])
m = (reg == 3) & (slope < 10) & ~water & ~ndimage.binary_dilation(corr, iterations=10)
d = np.hypot(np.arange(GH)[:, None] - br_[0], cc - br_[1]) * S
p_ = best(m, -np.abs(d - 140))
if p_: add_lm('Split Rock', *p_, 'a house-sized sandstone block split clean in two, fallen far out from the bluff; you can walk through the gap',
              'giant caprock blocks do roll far out from Lookout\'s bluffs', 'stands ~140 m from the foot of a way up: a hint for players who notice', 12)
# 2 Pour-off Falls: no mapped creek crosses the main bluff, so use the deepest notch in its rim (where plateau runoff
# gathers): a wet-weather pour-off, a thin fall in the fall snapshot
notch = Hs - ndimage.gaussian_filter(H, 40)
rimpx = barrier & (np.abs(cc - gbrow[:, None]) * S < 120) & ndimage.binary_erosion(inside, iterations=40)
p_ = best(rimpx, -notch, min_sep=600)
if p_:
    r, c = p_
    add_lm('Pour-off Falls', r, c, 'a notch in the caprock bluff where runoff from the plateau pours over into a plunge pool; a thin veil of water in the fall, a roaring sheet after storms, with a dry overhang behind it',
           'Lookout\'s bluffs have many wet-weather pour-offs in rim notches', 'the overhang behind the water is a hidden shelter; a good marker for the bluff from the valley', 25)
# 3 Rock City: stone maze and arch on the plateau near the rim
m = (reg == 1) & (slope < 12) & (cc > gbrow[:, None] - int(400 / S)) & (cc < gbrow[:, None] - int(80 / S))
p_ = best(m, rng.random((GH, GW)) + 0.5 * (np.abs(np.arange(GH)[:, None] - GH * 0.45) < GH * 0.2))
if p_: add_lm('Rock City', *p_, 'a maze of giant sandstone blocks split by narrow lanes, with a natural arch at its heart',
              'Lookout Mountain\'s real rock cities (weathered caprock blocks near the brow)', 'easy to get lost in; dens and caches inside', 15)
# 4 Lightning Pine: highest point of Taylor's crest
m = (reg == 6) & crest_px
p_ = best(m, Hs)
if p_: add_lm('Lightning Pine', *p_, 'a huge dead pine on Taylor\'s crest, split and blackened by lightning; visible from most of the valley',
              'ridge-crest lightning strikes (fire history is documented on the ridges)', 'the eastern beacon: if you see it, you know which way is east', 30)
# 5 Stepping Stones Ford: the river ford nearest a settled camp
fords = [f for f in fauna['features'] if f['type'] == 'ford']
sett = [q for q in camps if q['type'] == 'settled_camp']
if fords and sett:
    fsel = min(fords, key=lambda f: min(np.hypot(f['pos_xyz'][0] - q['pos_xyz'][0], f['pos_xyz'][2] - q['pos_xyz'][2]) for q in sett))
    r, c = rc(fsel['pos_xyz']); add_lm('Stepping Stones Ford', r, c, 'a wide shoal on the Chattooga with a line of big flat stones across it',
                                      'shoals and fords drew people and game (site density is higher at shoals)', 'the safe crossing; also where predators and raiders wait', 2)
# 10 Mastodon Lick: the main mineral lick, with old bones
licks = [f for f in fauna['features'] if f['type'] == 'mineral_lick']
if licks:
    r, c = rc(licks[0]['pos_xyz'])
    add_lm('Mastodon Lick', r, c, 'a trampled salt lick with mastodon tracks and a scatter of old bones and tusks',
           'mastodons gathered at springs and licks (spring deposits)', 'herds come here; so do hunters and scavengers', 3)

# 6 Great Beech: a lone giant beech on the open inner-valley floor
m = (reg == 3) & (veg == 1) & (slope < 6)
p_ = best(m, -(cc - gfoot[:, None]) * S / 800 - np.abs(np.arange(GH)[:, None] * S - 3000) / 3000 + rng.random((GH, GW)) * 0.3)
GREAT_BEECH_XZ = (3415.0, 3000.0)      # pinned (Nov 30): the start (option A) is built around it; don't let it wander between runs
p_ = (int(GREAT_BEECH_XZ[1] / S), int(GREAT_BEECH_XZ[0] / S))
if p_: add_lm('Great Beech', *p_, 'a single enormous beech alone in the open, its copper leaves holding into winter',
              'beech dominated this landscape ~12,500 years ago', 'a gathering and rest spot; beechnut mast brings bears and turkeys', 28)
# 7 Sentinel Knob: the highest sanctuary crest in the middle valley
m = (reg == 4) & sanct
p_ = best(m, Hs)
if p_: add_lm('Sentinel Knob', *p_, 'a broad flat-topped knob with a 360-degree view over the valley',
              'real ridge high point, flattened for gameplay (sanctuary)', 'the best build spot in the valley; lookout over the bottoms and the bluff', 0)
# 8 The Sink: a big sinkhole pond in the karst valley floor
m = (reg == 4) & np.isin(rock, [3, 4]) & (slope < 6) & ~water & ~swamp
p_ = best(m, -hand + rng.random((GH, GW)) * 2)
if p_: add_lm('The Sink', *p_, 'a deep round sinkhole holding a dark pond, ringed by ledges and old cedars',
              'karst sinkhole ponds in dolomite (the same kind that hold the Ice Age pollen records)', 'water, fish, ambush at the rim', 0)
# 9 Cedar Spring: white cedar grove at a spring in the Bottoms
springs = [f for f in fauna['features'] if f['type'] == 'spring']
sp_b = [f for f in springs if reg[rc(f['pos_xyz'])] == 5]
if sp_b:
    r, c = rc(sp_b[0]['pos_xyz'])
else:
    p_ = best((reg == 5) & swamp, rng.random((GH, GW))); r, c = p_ if p_ else (GH // 2, GW // 2)
add_lm('Cedar Spring', r, c, 'a dark spire grove of Atlantic white cedar around a clear spring in the middle of the swamp',
       'Atlantic white cedar grew inland in spring-fed swamps then (Cahaba Pond)', 'the one firm, dry, clean-water spot deep in the Bottoms', 20)
# 11 Sky-Iron Crater (tier-4 soft iron; build_metals.py)
_mp = f'{MAP}/geology/chattooga_metals.json'
if os.path.exists(_mp):
    _cr = json.load(open(_mp))['soft_iron']['crater']
    r, c = rc(_cr['center_xyz'])
    add_lm('Sky-Iron Crater', r, c, 'a fresh-looking impact crater ~32 m across with a raised rim and scorched ground; a rust-brown iron mass in the bottom and fragments scattered for a kilometre beyond',
           "loosely inspired by the Holland's Store iron meteorite found in Chattooga County (1887); the crater itself is exaggerated", 'tier-4 soft iron; a reason to climb Lookout', 0)

# ---------- points of interest: fill gaps so nothing is > ~250 m from something ----------
TYPES = {  # name: (valid mask, description, gameplay)
    'sinkhole': (np.isin(rock, [3, 4]) & (slope < 8) & ~water & ~swamp & np.isin(reg, [3, 4, 5]),
                 'a karst sinkhole: dry pit or small pond, sometimes a crawl-in cave', 'water, small cave, fall hazard'),
    'canebrake': ((ndimage.distance_transform_edt(~water) * S < 60) & np.isin(veg, [1, 5]) & ~swamp & np.isin(reg, [3, 4, 5]),
                  'a dense stand of river cane along the bank', 'cover, cane for shafts and baskets; hard to see through'),
    'slough': (swamp & (reg == 5), 'a still, dark slough or old channel with standing dead trees', 'fish, waterfowl, beaver; deep in places'),
    'beaver_dam': ((ndimage.distance_transform_edt(~water) * S < 15) & (reg == 5) & (slope < 5),
                   'a giant-beaver dam backing up a creek into a pond', 'crossing point, furs, wood; the dam can be broken'),
    'burned_glade': (np.isin(veg, [1, 10]) & np.isin(reg, [1, 3, 4]), 'a recent lightning-burn: charred snags and fresh green regrowth', 'grazing animals, charcoal, open sightlines'),
    'deadfall_tangle': (np.isin(veg, [2, 3, 4]) & (slope < 20), 'a windthrow tangle of fallen trunks and root plates', 'firewood, hiding, small game dens; slow to cross'),
    'giant_beech': ((veg == 2) & (slope < 15), 'an old giant beech with a hollow base', 'beechnuts, shelter in the hollow, squirrels and bears in mast years'),
    'ledge_overlook': (crest_px & np.isin(reg, [4, 6]), 'a rock ledge on a ridge crest with a view', 'scouting point; spot herds and camps'),
    'rock_ledge_shelter': ((slope > 18) & (slope < 35) & np.isin(rock, [3, 4, 6]) & np.isin(reg, [3, 4]), 'a low limestone ledge with a shallow overhang', 'small dry shelter, sometimes a den'),
    'bone_scatter': (np.isin(veg, [1, 2]) & (slope < 10) & np.isin(reg, [3, 4, 5]), 'an old kill: scattered bones, maybe a tusk or antler', 'bone and antler for tools; scavengers nearby'),
    'plateau_bog': ((reg == 1) & (slope < 4) & (hand < 3 * K), 'a small sphagnum bog in a plateau hollow', 'water, moss, medicinal plants'),
    'caprock_pavement': ((reg == 1) & (slope < 6) & (cc > gbrow[:, None] - int(250 / S)), 'a bare lichen-covered rock pavement on the plateau', 'open view, dry campsite, flint-striking stones'),
}
PRI = {k: 1.0 for k in TYPES}; PRI.update({'deadfall_tangle': 0.7, 'giant_beech': 0.8, 'slough': 1.4, 'beaver_dam': 1.3, 'canebrake': 1.2})
CELL = 8 // int(S)                                   # 8 m working grid
def down(m): return m[::CELL, ::CELL]
ins = down(inside & ~barrier & ~water)
masks = {k: down(v[0] & inside & ~barrier) for k, v in TYPES.items()}
pts = np.zeros(ins.shape, bool)
for r, c in exist:
    pts[min(r // CELL, ins.shape[0] - 1), min(c // CELL, ins.shape[1] - 1)] = True
pois = []; counts = {k: 0 for k in TYPES}
TARGET = 250.0
for it in range(4000):
    dist = ndimage.distance_transform_edt(~pts) * CELL * S
    dist[~ins] = 0
    i = int(np.argmax(dist)); r0, c0 = np.unravel_index(i, dist.shape)
    if dist[r0, c0] < TARGET: break
    rad = int(140 / (CELL * S))
    sl = (slice(max(0, r0 - rad), r0 + rad + 1), slice(max(0, c0 - rad), c0 + rad + 1))
    opts = []
    for k, m in masks.items():
        sub = m[sl]
        if sub.any():
            rr, cc_ = np.nonzero(sub); j = rng.integers(len(rr))
            opts.append((PRI[k] / (1 + counts[k]) ** 0.6 * (0.8 + 0.4 * rng.random()), k, rr[j] + sl[0].start, cc_[j] + sl[1].start))
    if opts:
        _, k, r1, c1 = max(opts)
        counts[k] += 1; pts[r1, c1] = True
        R, C = r1 * CELL, c1 * CELL
        pois.append({'type': k, 'pos_xyz': pos(R, C), 'region': REG[int(reg[R, C])][0] if reg[R, C] else None,
                     'what': TYPES[k][1], 'gameplay': TYPES[k][2]})
    else:
        pts[r0, c0] = True                          # nothing fits here (e.g. bare slope): mark covered
dist = ndimage.distance_transform_edt(~pts) * CELL * S; dist[~ins] = 0
print('POIs', len(pois), counts, '| max gap m', int(dist.max()), '| landmarks', [l['name'] for l in landmarks])

reg_share = {REG[k][0]: round(float((reg == k).sum() / max(inside.sum(), 1) * 100), 1) for k in REG}
json.dump({
    'coord_note': 'Godot X east, Z south, meters, origin at the map NW corner; chattooga_regions.png is 1 px per 2 m vertex',
    'regions': [{'id': k, 'name': v[0], 'gameplay': v[1], 'danger_1to5': v[2], 'share_of_playable_pct': reg_share[v[0]]} for k, v in REG.items()],
    'landmarks': landmarks,
    'poi_spacing_note': f'Every walkable spot inside the bounds is within ~{int(TARGET)} m of a POI, landmark, camp, shelter, spring, ford, lick, cave, quarry or way up.',
    'pois': pois},
    open(f'{OUT}/chattooga_poi.json', 'w'), indent=1, allow_nan=False)

# ---------- preview ----------
f = 1600 / GW; W2, H2 = 1600, int(GH * f)
rpal = np.array([(20, 20, 20), (60, 90, 70), (150, 130, 100), (210, 190, 120), (170, 120, 70), (80, 140, 150), (150, 110, 140)], 'uint8')
sh = ndimage.zoom(Hs, f, order=1); g2y, g2x = np.gradient(sh)
hs = np.clip(0.65 + 0.35 * (-g2x + g2y) / np.maximum(np.hypot(g2x, g2y), 1e-3) * np.clip(np.hypot(g2x, g2y) / 3, 0, 1), 0.35, 1.1)
im = rpal[np.array(Image.fromarray(reg).resize((W2, H2), Image.NEAREST))].astype('float32') * hs[..., None]
img = Image.fromarray(np.clip(im, 0, 255).astype('uint8')); dr = ImageDraw.Draw(img)
fnt = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12); bfn = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 13)
for p in pois:
    x, z = p['pos_xyz'][0] / S * f, p['pos_xyz'][2] / S * f; dr.ellipse([x - 2.5, z - 2.5, x + 2.5, z + 2.5], fill=(255, 255, 255))
for l in landmarks:
    x, z = l['pos_xyz'][0] / S * f, l['pos_xyz'][2] / S * f
    dr.polygon([(x, z - 9), (x + 8, z + 6), (x - 8, z + 6)], fill=(255, 210, 40), outline='black')
    dr.text((x + 10, z - 8), l['name'], font=bfn, fill='white', stroke_width=2, stroke_fill='black')
for k, v in REG.items():
    m = reg == k
    if m.any():
        r, c = ndimage.center_of_mass(m); dr.text((c * f - 40, r * f), v[0], font=fnt, fill=(255, 255, 255), stroke_width=2, stroke_fill='black')
dr.text((10, H2 - 20), f'Regions, landmarks (yellow) and {len(pois)} points of interest (white). Rotated 32 deg: real north is up-left.', font=fnt, fill='white', stroke_width=2, stroke_fill='black')
img.save(f'{OUT}/chattooga_poi_preview.png')

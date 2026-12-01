"""Carve NHD streams + swamps into the Chattooga game heightmap.
Inputs: game_h.npy (game heightmap, meters, 2 m grid), NHD GeoPackages.
Outputs (out/): carved heightmap EXR/PNG, water masks, water surface, river paths JSON."""
import sys, json, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from paths import WORK, SRC
import numpy as np, pandas as pd, geopandas as gpd, pyogrio
from shapely.geometry import LineString, MultiLineString, Polygon, MultiPolygon
from rasterio.features import rasterize
from scipy import ndimage
from PIL import Image
import mapxform as M

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
GPKGS = sys.argv[2:] or [f'{SRC}/NHD_H_03150105_HU8_GPKG.gpkg', f'{SRC}/NHD_H_03150103_HU8_GPKG.gpkg']
H = np.load(f'{WORK}/game_h.npy').astype('float64')
GH, GW = H.shape
BBOX = (-85.65, 34.33, -85.12, 34.65)

# ---------- load ----------
def strahler(flow, ids):
    """Strahler order from the NHDFlow table (VAA streamorder is empty in this release)."""
    from collections import defaultdict, deque
    ups, down = defaultdict(list), defaultdict(list)
    for a, b in zip(flow.from_permanent_identifier, flow.to_permanent_identifier):
        if a and b and a in ids and b in ids:
            ups[b].append(a); down[a].append(b)
    indeg = {i: len(ups[i]) for i in ids}
    order = {}
    q = deque(i for i in ids if indeg[i] == 0)
    while q:
        i = q.popleft()
        u = [order[x] for x in ups[i]]
        if not u: o = 1
        else:
            m = max(u); o = m + 1 if u.count(m) >= 2 else m
        order[i] = o
        for d in down[i]:
            indeg[d] -= 1
            if indeg[d] == 0: q.append(d)
    for i in ids: order.setdefault(i, 1)
    return order

fl, wb = [], []
for f in GPKGS:
    ids_all = set(pyogrio.read_dataframe(f, layer='NHDFlowline', read_geometry=False, columns=['permanent_identifier']).permanent_identifier)
    so = strahler(pyogrio.read_dataframe(f, layer='NHDFlow', read_geometry=False), ids_all)
    d = gpd.read_file(f, layer='NHDFlowline', bbox=BBOX)
    d['streamorder'] = d.permanent_identifier.map(so).fillna(1)
    fl.append(d)
    wb.append(gpd.read_file(f, layer='NHDWaterbody', bbox=BBOX))
fl = pd.concat(fl).drop_duplicates('permanent_identifier').to_crs('EPSG:4326')
wb = pd.concat(wb).drop_duplicates('permanent_identifier').to_crs('EPSG:4326')
fl['streamorder'] = fl['streamorder'].clip(1, 7).astype(int)
print(fl.groupby('gnis_name').streamorder.max().sort_values(ascending=False).head(12).to_dict())
fl = fl[fl.ftype.isin([460, 558, 334])]           # streams/rivers, artificial paths, connectors (no canals/ditches)
# high-res NHD inflates Strahler order; shift down so classes match real channel sizes
fl['streamorder'] = (fl['streamorder'] - 2).clip(1, 6)
fl.loc[fl.gnis_name == 'Chattooga River', 'streamorder'] = 7
swamps = wb[wb.ftype == 466]                       # SwampMarsh only; farm ponds (390) and reservoirs (436) dropped

# ---------- geometry -> game pixel space ----------
def to_game(geom):
    def ln(g):
        xy = np.array(g.coords)[:, :2]
        r, c = M.lonlat_to_game_px(xy[:, 0], xy[:, 1])
        return np.column_stack([c, r])   # (x=col, y=row)
    if isinstance(geom, LineString): return LineString(ln(geom))
    if isinstance(geom, MultiLineString): return MultiLineString([ln(g) for g in geom.geoms])
    if isinstance(geom, Polygon): return Polygon(ln(geom.exterior), [ln(i) for i in geom.interiors])
    if isinstance(geom, MultiPolygon): return MultiPolygon([to_game(p) for p in geom.geoms])
    raise TypeError(geom.geom_type)

fl['g'] = [to_game(g) for g in fl.geometry.force_2d()]
# smooth centrelines into natural curves (PM Nov 30: some runs were dead straight with right-angle bends)
def chaikin(xy, it=3):
    for _ in range(it):
        if len(xy) < 3: break
        q = 0.75 * xy[:-1] + 0.25 * xy[1:]; r_ = 0.25 * xy[:-1] + 0.75 * xy[1:]
        xy = np.vstack([xy[:1], np.column_stack([q, r_]).reshape(-1, 2), xy[-1:]])
    return xy
def densify(xy, step=3.0):
    seg = np.hypot(*np.diff(xy, axis=0).T); t = np.concatenate([[0], np.cumsum(seg)])
    if t[-1] < step: return xy
    tt = np.append(np.arange(0, t[-1], step), t[-1])                 # keep the end point: junctions stay joined
    return np.column_stack([np.interp(tt, t, xy[:, 0]), np.interp(tt, t, xy[:, 1])])
# meander (PM Nov 30 night: still too straight): sideways wander scaled to channel size, wavelength ~12 channel widths
# (natural meanders), amplitude a few metres; tapered to zero over the last 30 m at each end so confluences stay put
MEANDER_M = {1: (3.0, 35.0), 2: (3.5, 45.0), 3: (4.5, 60.0), 4: (5.5, 80.0), 5: (6.5, 110.0), 6: (7.5, 150.0), 7: (8.0, 200.0)}
_mrng = np.random.default_rng(29)
def meander(xy, order):
    if len(xy) < 4: return xy
    amp, L = MEANDER_M.get(int(order), (3.0, 40.0)); amp /= M.SPACING; L /= M.SPACING
    arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))])
    if arc[-1] < 40 / M.SPACING: return xy
    tg = np.gradient(xy, axis=0); tg /= np.maximum(np.hypot(*tg.T), 1e-6)[:, None]
    ph = _mrng.uniform(0, 6.28, 3); jit = _mrng.uniform(0.8, 1.25)
    off = amp * (np.sin(2 * np.pi * arc / (L * jit) + ph[0]) + 0.45 * np.sin(2 * np.pi * arc / (0.55 * L) + ph[1]) + 0.2 * np.sin(2 * np.pi * arc / (0.3 * L) + ph[2])) / 1.3
    e = 30 / M.SPACING; off *= np.clip(arc / e, 0, 1) * np.clip((arc[-1] - arc) / e, 0, 1)
    return xy + np.column_stack([-tg[:, 1], tg[:, 0]]) * off[:, None]
def smooth_geom(g, order=2):
    if isinstance(g, MultiLineString): return MultiLineString([smooth_geom(x, order) for x in g.geoms])
    xy = np.array(g.coords)
    if len(xy) < 2: return g
    xy = chaikin(densify(xy, 6.0), 3)
    return LineString(chaikin(meander(densify(xy, 2.0), order), 1))
fl['g'] = [smooth_geom(g, o) for g, o in zip(fl['g'], fl['streamorder'])]
swamps_g = [to_game(g) for g in swamps.geometry.force_2d()]

# stream class by order: (full width m, depth m) in game units
# Widened for the 2 m grid and for readability in game (Joe's walk, Nov 30: creeks read as flat painted strips)
CLS = {1: (2.6, 0.9), 2: (3.4, 1.1), 3: (4.6, 1.3), 4: (6.5, 1.6), 5: (9.0, 2.1), 6: (13.0, 2.8), 7: (16.0, 3.2)}
WATER_FRAC = {1: 0.5, 2: 0.5, 3: 0.55, 4: 0.6, 5: 0.65, 6: 0.65, 7: 0.7}   # water surface height above the bed, as a share of depth
# Representative, not exhaustive: keep the river, named creeks of order >= 2, and any order >= 3 stream.
intermittent = fl.fcode.isin([46003, 46007])
keep = (fl.streamorder >= 3) | (fl.gnis_name.notna() & (fl.streamorder >= 2) & ~intermittent)
fl = fl[keep].copy()
print('streams kept', len(fl), 'named', fl.gnis_name.nunique())
CLS[0] = (1.2, 0.2); WATER_FRAC[0] = 0.5

# ---------- rasterize centerlines (higher order wins) ----------
fl = fl.sort_values('streamorder')
shapes = [(g, int(o) + 1) for g, o in zip(fl.g, fl.streamorder)]
cl = rasterize(shapes, out_shape=(GH, GW), fill=0, all_touched=True, dtype='uint8')
print('centerline px', (cl > 0).sum())
# ---------- Beech Spring Run (starting area, Joe Nov 30): a spring at the foot of Lookout west of the Great Beech ----------
# burned in as an order-1 perennial stream so it is carved, counts as water and gets keep-clear like every creek
def _spring_run():
    gfoot_ = ndimage.gaussian_filter1d(ndimage.median_filter(np.load(f'{WORK}/gfoot.npy'), 61), 30)
    beech_x, beech_z = 3416.0, 3000.0                    # Great Beech landmark (build_poi), stable for this map
    br_, bc_ = int(beech_z / M.SPACING), int(beech_x / M.SPACING)
    Hs_ = ndimage.gaussian_filter(H, 3)
    rr_, cc_ = np.mgrid[max(0, br_ - 200):br_ + 201, max(0, bc_ - 220):bc_ + 1]
    d_ = np.hypot(rr_ - br_, cc_ - bc_) * M.SPACING
    ok_ = (d_ > 220) & (d_ < 420) & (np.abs(cc_ - gfoot_[rr_]) * M.SPACING < 60)
    sc_ = np.where(ok_, -np.abs(rr_ - br_) * M.SPACING / 200 + 0.002 * H[rr_, cc_], -np.inf)
    k_ = np.argmax(sc_); sr_, scl_ = rr_.flat[k_], cc_.flat[k_]
    path_ = [(sr_, scl_)]; r_, c_ = sr_, scl_; seen_ = {(r_, c_)}
    for _ in range(900):
        best_ = None
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == dc == 0: continue
                r2, c2 = r_ + dr, c_ + dc
                if (r2, c2) in seen_ or not (0 <= r2 < GH and 0 <= c2 < GW): continue
                v = Hs_[r2, c2] + (0.004 * np.hypot(r2 - br_, c2 - bc_) if c2 < bc_ else 0)
                if best_ is None or v < best_[0]: best_ = (v, r2, c2)
        if best_ is None or Hs_[best_[1], best_[2]] > Hs_[r_, c_] + 0.3: break
        r_, c_ = best_[1], best_[2]; seen_.add((r_, c_)); path_.append((r_, c_))
        if np.hypot(r_ - sr_, c_ - scl_) * M.SPACING > 900: break
    return np.array(path_)
_raw = _spring_run().astype(float)
_smooth = chaikin(densify(ndimage.uniform_filter1d(_raw, 15, axis=0, mode='nearest'), 3.0), 3)   # natural curves, no D8 stair steps
_smooth[0] = _raw[0]
# meander (PM Nov 30: the lower run was a dead-straight diagonal): sideways wander of ~5-9 m on 70-160 m bends
_tg = np.gradient(_smooth, axis=0); _tg /= np.maximum(np.hypot(*_tg.T), 1e-6)[:, None]
_arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(_smooth, axis=0).T))]) * M.SPACING
_mr = np.random.default_rng(23)
_off = sum(a_ * np.sin(2 * np.pi * _arc / L_ + ph_) for a_, L_, ph_ in zip((4.0, 2.5, 1.2), (160.0, 95.0, 55.0), _mr.uniform(0, 6.28, 3)))
_off *= np.clip(_arc / 40.0, 0, 1) * np.clip((_arc[-1] - _arc) / 40.0, 0, 1)        # pinned at the spring and the mouth
_smooth = _smooth + np.column_stack([-_tg[:, 1], _tg[:, 0]]) * (_off / M.SPACING)[:, None]
from skimage.draw import line as _line
_pix = []
for (r0_, c0_), (r1_, c1_) in zip(np.round(_smooth[:-1]).astype(int), np.round(_smooth[1:]).astype(int)):
    rr_, cc_ = _line(r0_, c0_, r1_, c1_); _pix += list(zip(rr_, cc_))
spring_path = np.array(list(dict.fromkeys(_pix)))
_sm = np.zeros((GH, GW), bool); _sm[spring_path[:, 0], spring_path[:, 1]] = True
cl[_sm & (cl == 0)] = 2                                     # order 1
json.dump({'spring_rc': [int(spring_path[0, 0]), int(spring_path[0, 1])], 'path_rc': spring_path.tolist()}, open(f'{WORK}/spring.json', 'w'))
dist, (ir, ic) = ndimage.distance_transform_edt(cl == 0, return_indices=True)
dist_m = dist * M.SPACING
ocls = cl[ir, ic].astype(int) - 1
hw = np.vectorize(lambda o: CLS[o][0] / 2)(np.arange(8))[ocls]
_rng = np.random.default_rng(17)
_wn = ndimage.zoom(ndimage.gaussian_filter(_rng.standard_normal((GH // 10 + 2, GW // 10 + 2)), 1.5), 10, order=1)[:GH, :GW]
WIDTH_VAR = np.clip(1 + 0.6 * _wn / max(_wn.std(), 1e-6) * 0.5, 0.65, 1.5)   # narrows at riffles, widens into pools
hw = hw * WIDTH_VAR
dep = np.vectorize(lambda o: CLS[o][1])(np.arange(8))[ocls]

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# water surface: smooth the terrain along the channel, take the channel-local minimum so it sits in the valley
Hs = ndimage.gaussian_filter(H, 2.0)
chan_h = ndimage.minimum_filter(Hs, size=5)[ir, ic]       # bed reference from nearest centerline
# one channel profile for all steps (pipeline/channel.py, PM Dec 1): flat bed, 1:2.2 banks, water just under the bank tops
import channel as CH
wfrac = np.vectorize(lambda o: WATER_FRAC[o])(np.arange(8))[ocls]
wd = wfrac * dep                                          # water depth over the flat bed
bhalf = CH.bed_half(2 * hw, wd); whalf = bhalf + wd * CH.RUN
bed = chan_h - (wd + CH.FREEBOARD)                        # water surface sits ~0.3 m under floodplain-level banks
carved = np.where(dist_m < bhalf + 12 * CH.RUN, np.minimum(H, CH.surface(bed, dist_m, bhalf)), H)
t = dist_m / np.maximum(whalf, 1e-6)                      # t <= 1: under water
water = (t <= 1.0) & (ocls >= 1)                          # perennial channels hold water; dry gullies don't
surface = np.where(water, bed + wd, np.nan)

# ---------- swamps: NHD marsh polygons + derived wet bottomland ----------
sw_nhd = rasterize([(g, 1) for g in swamps_g], out_shape=(GH, GW), fill=0, dtype='uint8') if swamps_g else np.zeros((GH, GW), 'uint8')
gy, gx = np.gradient(Hs, M.SPACING); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
big = cl >= 4                                              # order >=3 streams
dbig, (br, bc) = ndimage.distance_transform_edt(~big, return_indices=True)
hand = H - Hs[br, bc]                                      # height above nearest larger stream
K = float(H.max()) / 218.77
wet = (hand < 1.2 * K) & (slope < 2.5 * 2.0) & (dbig * M.SPACING < 260) & ~water   # valley floors are ~2x steeper after the X squeeze
# Summerville Bottoms (Joe, Nov 29): the river floodplain around Summerville is the swampiest ground in the county and
# becomes its own gameplay region. Inside it the wet-ground test is looser, so marsh, sloughs and wet flats spread wider.
_sr, _sc = M.lonlat_to_game_px(np.array([-85.3477]), np.array([34.4806])); _sr, _sc = float(_sr[0]), float(_sc[0])
_rr, _cc = np.mgrid[0:GH, 0:GW]
_d = np.hypot((_rr - _sr) * 1.0, (_cc - _sc) * 1.6) * M.SPACING          # elongated N-S along the river
_rng = np.random.default_rng(31); _nz = ndimage.gaussian_filter(_rng.random((GH // 8 + 1, GW // 8 + 1)), 2)
_nz = ndimage.zoom((_nz - _nz.mean()) / _nz.std(), 8, order=1)[:GH, :GW]
summ_region = (_d < 2600) & (hand < 5.0 * K) & (dbig * M.SPACING < 700)
wet |= summ_region & (hand + 0.6 * K * _nz < 2.6 * K) & (slope < 7.0) & (dbig * M.SPACING < 520) & ~water
np.save(f'{WORK}/summ_region.npy', summ_region); np.save(f'{WORK}/hand.npy', hand.astype('float32'))
wet = ndimage.binary_opening(wet, iterations=2)
wet = ndimage.binary_closing(wet, iterations=3)
lab, n = ndimage.label(wet); sizes = ndimage.sum(wet, lab, range(1, n + 1))
wet = np.isin(lab, 1 + np.where(sizes >= 1500)[0])         # keep patches >= ~0.6 ha game area
swamp = (sw_nhd > 0) | wet
# swamps sit slightly sunk with standing water just above the ground
carved = np.where(swamp, carved - 0.25, carved)
surface = np.where(swamp & np.isnan(surface), carved + 0.15, surface)
carved = np.clip(carved, 0, None).astype('float32')

print('water %', water.mean() * 100, 'swamp %', swamp.mean() * 100, 'nhd swamp px', int(sw_nhd.sum()))

# ---------- outputs ----------
import os, OpenEXR
os.makedirs(OUT, exist_ok=True)
hmax = float(H.max())
rgb = np.ascontiguousarray(np.stack([carved] * 3, -1))
with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGB": rgb}) as f:
    f.write(f'{OUT}/chattooga_height_carved_meters.exr')
Image.fromarray(np.round(carved / hmax * 65535).astype('uint16')).save(f'{OUT}/chattooga_height_carved_16bit.png')
surf = np.nan_to_num(surface, nan=-10).astype('float32')
with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGB": np.ascontiguousarray(np.stack([surf] * 3, -1))}) as f:
    f.write(f'{OUT}/chattooga_water_surface_meters.exr')
# masks: R = flowing water, G = swamp, B = dry gully
gully = (t <= 1.0) & (ocls == 0)
Image.fromarray(np.stack([water, swamp, gully], -1).astype('uint8') * 255).save(f'{OUT}/chattooga_water_masks.png')

# river paths for Godot Path3D: named streams + everything order >= 3
paths = []
for _, r in fl[(fl.streamorder >= 3) | fl.gnis_name.notna()].iterrows():
    if r.streamorder == 0: continue
    geoms = r.g.geoms if isinstance(r.g, MultiLineString) else [r.g]
    for g in geoms:
        xy = np.array(g.coords)
        inside = (xy[:, 0] >= 0) & (xy[:, 0] < GW) & (xy[:, 1] >= 0) & (xy[:, 1] < GH)
        if inside.sum() < 2: continue
        xy = xy[inside]
        ys = ndimage.map_coordinates(np.nan_to_num(surface, nan=0) + 0, [xy[:, 1], xy[:, 0]], order=1)
        wv = ndimage.map_coordinates(WIDTH_VAR, [xy[:, 1], xy[:, 0]], order=1)
        paths.append({'name': r.gnis_name if isinstance(r.gnis_name, str) else None, 'order': int(r.streamorder), 'width_m': CLS[int(r.streamorder)][0],
                      'depth_m': CLS[int(r.streamorder)][1],
                      'points_xyz': [[round(x * M.SPACING, 2), round(float(y), 2), round(z * M.SPACING, 2)] for (x, z), y in zip(xy, ys)],
                      'widths_m': [round(float(CLS[int(r.streamorder)][0] * w), 2) for w in wv]})
sp_ = spring_path[::3]
wv = WIDTH_VAR[sp_[:, 0], sp_[:, 1]]
paths.append({'name': 'Beech Spring Run', 'order': 1, 'width_m': CLS[1][0], 'depth_m': CLS[1][1],
              'points_xyz': [[round(c * M.SPACING, 2), 0.0, round(r * M.SPACING, 2)] for r, c in sp_],
              'widths_m': [round(float(CLS[1][0] * w), 2) for w in wv],
              'note': 'spring-fed run at the starting area (gameplay addition; carved like the other creeks)'})
json.dump({'coord_note': 'Godot units: X east (map columns), Z south (map rows), Y up; origin at map top-left corner; meters',
           'width_note': 'width_m is the class width; widths_m gives the width at each point (narrower at riffles, wider at pools)',
           'streams': paths}, open(f'{OUT}/chattooga_streams.json', 'w'), allow_nan=False)
print('paths', len(paths), 'named', len({p["name"] for p in paths if p["name"]}))
np.save(f'{WORK}/chan_t.npy', np.minimum(t, 20).astype('float16')); np.save(f'{WORK}/chan_o.npy', ocls.astype('int8')); np.save(f'{WORK}/chan_hw.npy', whalf.astype('float16'))   # water half-width (m): chan_t x chan_hw = distance
np.save(f'{WORK}/carved.npy', carved); np.save(f'{WORK}/water.npy', water); np.save(f'{WORK}/swamp.npy', swamp)

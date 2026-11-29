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
swamps_g = [to_game(g) for g in swamps.geometry.force_2d()]

# stream class by order: (full width m, depth m) in game units
CLS = {1: (1.6, 0.35), 2: (2.4, 0.6), 3: (3.6, 0.9), 4: (5.5, 1.3), 5: (8.0, 1.9), 6: (12.0, 2.8), 7: (14.0, 3.2)}
# Representative, not exhaustive: keep the river, named creeks of order >= 2, and any order >= 3 stream.
intermittent = fl.fcode.isin([46003, 46007])
keep = (fl.streamorder >= 3) | (fl.gnis_name.notna() & (fl.streamorder >= 2) & ~intermittent)
fl = fl[keep].copy()
print('streams kept', len(fl), 'named', fl.gnis_name.nunique())
CLS[0] = (1.2, 0.2)

# ---------- rasterize centerlines (higher order wins) ----------
fl = fl.sort_values('streamorder')
shapes = [(g, int(o) + 1) for g, o in zip(fl.g, fl.streamorder)]
cl = rasterize(shapes, out_shape=(GH, GW), fill=0, all_touched=True, dtype='uint8')
print('centerline px', (cl > 0).sum())
dist, (ir, ic) = ndimage.distance_transform_edt(cl == 0, return_indices=True)
dist_m = dist * M.SPACING
ocls = cl[ir, ic].astype(int) - 1
hw = np.vectorize(lambda o: CLS[o][0] / 2)(np.arange(8))[ocls]
dep = np.vectorize(lambda o: CLS[o][1])(np.arange(8))[ocls]

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# water surface: smooth the terrain along the channel, take the channel-local minimum so it sits in the valley
Hs = ndimage.gaussian_filter(H, 2.0)
chan_h = ndimage.minimum_filter(Hs, size=5)[ir, ic]       # bed reference from nearest centerline
t = dist_m / np.maximum(hw, 1e-6)
carve_profile = 1 - smoothstep(0.55, 1.9, t)              # flat-ish bed, sloping banks out to ~1.9 half-widths
bed = chan_h - dep
carved = np.where(carve_profile > 0, np.minimum(H, H * (1 - carve_profile) + bed * carve_profile), H)

water = (t <= 1.0) & (ocls >= 1)                          # perennial channels hold water; dry gullies don't
surface = np.where(water, chan_h - 0.15 * dep, np.nan)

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
        paths.append({'name': r.gnis_name if isinstance(r.gnis_name, str) else None, 'order': int(r.streamorder), 'width_m': CLS[int(r.streamorder)][0],
                      'depth_m': CLS[int(r.streamorder)][1],
                      'points_xyz': [[round(x * M.SPACING, 2), round(float(y), 2), round(z * M.SPACING, 2)] for (x, z), y in zip(xy, ys)]})
json.dump({'coord_note': 'Godot units: X east (map columns), Z south (map rows), Y up; origin at map top-left corner; meters',
           'streams': paths}, open(f'{OUT}/chattooga_streams.json', 'w'), allow_nan=False)
print('paths', len(paths), 'named', len({p["name"] for p in paths if p["name"]}))
np.save(f'{WORK}/carved.npy', carved); np.save(f'{WORK}/water.npy', water); np.save(f'{WORK}/swamp.npy', swamp)

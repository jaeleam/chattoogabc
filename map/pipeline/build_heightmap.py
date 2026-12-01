"""Step 1 (v2): USGS DEM clip -> game heightmap.
- rotate 32 deg so ridges run N-S; crop from just west of the plateau canyons to partway down Taylor's far flank
- heights near real: Lookout side / 1.15, valley and Taylor's / 1.25
- X: per-row warp that squeezes flat ground (valley floors, plateau top) far more than rugged ground (ridges,
  escarpment), sized so escarpment->Taylor's crest is ~6.9 km (~23 min at 5 m/s); Z: uniform / 2.9
- crests: every ridge gets a continuous walkable top ("ridge highway"); about 1/3 of crest segments get
  flatter-than-real tops (sanctuary benches); real side slopes otherwise kept
Usage: python build_heightmap.py <dem.tif> <out_dir> <map_dir>"""
import sys, json, os
import numpy as np, rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
from scipy import ndimage
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapxform as M
from paths import WORK

dem, OUT, MAP = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True); os.makedirs(f'{MAP}/terrain', exist_ok=True)
RIDGE_TO_RIDGE_M = 6900.0
VF_WEST, VF_EAST = 1.15, 1.25                    # vertical condense: Lookout side / rest
SANCTUARY_SHARE = 1 / 3
INNER_BAND_CELLS, INNER_WEIGHT = 160, 4.6           # inner valley at the Lookout foot: 1.6 km real, near-rugged spacing
rng = np.random.default_rng(11)

# ---------- reproject + rotate + crop (real 10 m cells) ----------
with rasterio.open(dem) as s:
    t, w, h = calculate_default_transform(s.crs, 'EPSG:26916', s.width, s.height, *s.bounds, resolution=M.CELL)
    utm = np.full((h, w), np.nan, 'float32')
    reproject(rasterio.band(s, 1), utm, src_transform=s.transform, src_crs=s.crs, dst_transform=t,
              dst_crs='EPSG:26916', resampling=Resampling.bilinear, dst_nodata=np.nan, src_nodata=s.nodata)
assert utm.shape == M.UTM_SHAPE and abs(t.c - M.E0) < 0.1 and abs(t.f - M.N0) < 0.1, 'DEM clip differs from mapxform constants'
mask = ~np.isnan(utm)
rot = ndimage.rotate(np.where(mask, utm, 0), M.ANGLE, reshape=True, order=1, cval=0)
y0, y1, x0, x1 = M.CROP
R = rot[y0:y1, x0:x1].astype('float64')
NR, NC = R.shape
base = float(R.min())

# ---------- landmarks per row: Lookout brow and Taylor's crest (real grid) ----------
Rs = ndimage.gaussian_filter(R, (20, 2))
brow = np.zeros(NR, int); crest = np.zeros(NR, int)
for i in range(NR):
    row = Rs[i]
    hi = np.nonzero(row[:1000] > base + 230)[0]      # plateau top (west part of the crop)
    brow[i] = hi.max() if len(hi) else 600
    e0 = NC - 450
    crest[i] = e0 + int(np.argmax(row[e0:]))
brow = ndimage.median_filter(brow, 61).astype(int); crest = ndimage.median_filter(crest, 61).astype(int)

# ---------- vertical: near real, Lookout side a little taller ----------
cols = np.arange(NC)[None, :]
west_w = np.clip(((brow[:, None] + 120) - cols) / 150.0 + 0.5, 0, 1)   # 1 on plateau/escarpment, 0 east
vf = VF_EAST + (VF_WEST - VF_EAST) * west_w
Hrel = (R - base) / vf

# ---------- X warp from ruggedness ----------
gy, gx = np.gradient(R, M.CELL)
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
slope_s = ndimage.gaussian_filter(slope, (100, 5))                    # 1 km N-S (keeps ridges straight), 50 m E-W
r = np.clip((slope_s - 4) / 10.0, 0, 1)
wgt = 1 + 2.4 * r
cum = np.cumsum(wgt, axis=1); cum -= cum[:, :1]
# scale so that brow -> crest spans RIDGE_TO_RIDGE_M (median over rows), one global meters-per-weight
span_w = cum[np.arange(NR), crest] - cum[np.arange(NR), brow]
m_per_w = RIDGE_TO_RIDGE_M / np.median(span_w)
# inner valley (Joe, Nov 29): the strip from the Lookout escarpment foot ~1.6 km east was squeezed like open flats,
# crushing the valley and the first small ridge against the mountain. Give its flat ground near-rugged spacing.
# m_per_w is fixed above, so the map grows instead of the rest shrinking (Joe's call).
foot = np.zeros(NR, int)
for i in range(NR):
    seg = np.nonzero(Rs[i, brow[i]:brow[i] + 600] < base + 75)[0]
    foot[i] = brow[i] + (seg[0] if len(seg) else 150)
foot = ndimage.median_filter(foot, 61).astype(int)
d = cols - foot[:, None]                                               # real cells east of the foot
band = np.clip((d + 10) / 20.0, 0, 1) * np.clip((INNER_BAND_CELLS - d) / 20.0, 0, 1)
band = ndimage.gaussian_filter1d(band, 40, axis=0)
wgt = np.maximum(wgt, 1 + (INNER_WEIGHT - 1) * band)
cum = np.cumsum(wgt, axis=1); cum -= cum[:, :1]
# each row keeps its own total width; rows are then shifted/stretched to a common width so the grid is rectangular
Xrow = cum * m_per_w
W = float(np.median(Xrow[:, -1]))
Xrow = Xrow * (W / Xrow[:, -1:])                                       # small per-row correction to a common width
Xrow = ndimage.gaussian_filter1d(Xrow, 40, axis=0, mode='nearest')    # keep the warp smooth between rows
GW = int(W / M.SPACING) + 1; GH = M.GAME_ROWS
np.savez_compressed(f'{MAP}/terrain/chattooga_transform.npz', x_game_m=Xrow.astype('float32'),
                    game_shape=np.array([GH, GW]), crop=np.array(M.CROP), z_condense=M.Z_CONDENSE)

# ---------- resample to the 2 m game grid ----------
src_r = np.arange(GH) / M.ZOOM_Z                                      # fractional real row for each game row
xg = np.arange(GW) * M.SPACING
src_c = np.empty((GH, GW))
for j, sr in enumerate(src_r):
    a = int(np.floor(sr)); b = min(a + 1, NR - 1); f = sr - a
    Xr = Xrow[a] * (1 - f) + Xrow[b] * f
    src_c[j] = np.interp(xg, Xr, np.arange(NC))
G = ndimage.map_coordinates(Hrel, [np.repeat(src_r[:, None], GW, 1), src_c], order=3, mode='nearest')
G = np.clip(G, 0, None)
# de-terrace (PM Nov 30): parts of the USGS 10 m DEM were built from 20 ft contours, leaving flat treads every ~6 m of
# height on the slopes (Joe saw them as terraced banding on Lookout's slope). Smooth them out on sloping ground only;
# flats, and steep rock (re-cut by the escarpment step anyway), are left alone.
_co = np.degrees(np.arctan(np.hypot(*np.gradient(ndimage.gaussian_filter(G, 10), M.SPACING))))
_fi = ndimage.maximum_filter(np.degrees(np.arctan(np.hypot(*np.gradient(G, M.SPACING)))), size=9)
_w = np.clip((_co - 2) / 4, 0, 1) * np.clip((45 - _fi) / 10, 0, 1)
G = G * (1 - _w) + ndimage.gaussian_filter(G, 4) * _w
gbrow = np.array([np.interp(brow[min(int(sr), NR - 1)], np.arange(NC), Xrow[min(int(sr), NR - 1)]) for sr in src_r]) / M.SPACING
gcrest = np.array([np.interp(crest[min(int(sr), NR - 1)], np.arange(NC), Xrow[min(int(sr), NR - 1)]) for sr in src_r]) / M.SPACING
gfoot = np.array([np.interp(foot[min(int(sr), NR - 1)], np.arange(NC), Xrow[min(int(sr), NR - 1)]) for sr in src_r]) / M.SPACING
ginner = np.array([np.interp(foot[min(int(sr), NR - 1)] + INNER_BAND_CELLS, np.arange(NC), Xrow[min(int(sr), NR - 1)]) for sr in src_r]) / M.SPACING

# ---------- crests: ridge highways everywhere, sanctuary benches on ~1/3 ----------
S = M.SPACING
loc_max = ndimage.maximum_filter(G, size=int(200 / S))
loc_min = ndimage.minimum_filter(G, size=int(600 / S))
gcol = np.arange(GW)[None, :]
not_lookout = gcol > (gbrow[:, None] + 60 / S)                       # leave the Lookout brink to the escarpment step
crest_px = (G > loc_max - 6) & (G - loc_min > 15) & not_lookout
crest_px = ndimage.binary_opening(crest_px, iterations=1)
def top_cut(Z, width_m):
    """Shave peaks narrower than width_m down to the level where they are that wide (grey opening along X and Z;
    a N-S ridge is cut by the X pass, an E-W one by the Z pass). Side slopes are untouched."""
    n = max(3, int(width_m / S) | 1)
    ox = ndimage.grey_opening(Z, size=(1, n)); oz = ndimage.grey_opening(Z, size=(n, 1))
    return np.minimum(ox, oz)
zone = not_lookout & ~ndimage.binary_dilation(~not_lookout, iterations=int(40 / S))
# 1) ridge highway: every crest gets a continuous walkable top at least ~20 m wide
G1 = np.where(zone, top_cut(G, 20), G)
# 2) sanctuary benches: ~1/3 of the bigger crest segments get ~70 m flat tops
lab, n = ndimage.label(ndimage.binary_dilation(crest_px, iterations=3))
ids = np.arange(1, n + 1); sizes = ndimage.sum(np.ones_like(lab), lab, ids)
in_play = np.array([np.median(np.nonzero(lab == k)[1]) < np.median(gcrest) + 15 for k in ids]) if n else np.array([], bool)
big = ids[(sizes > 1500) & in_play]
chosen = set(rng.choice(big, size=max(1, int(round(len(big) * SANCTUARY_SHARE))), replace=False)) if len(big) else set()
sel = np.isin(lab, list(chosen))
wmask = ndimage.gaussian_filter(ndimage.binary_dilation(sel, iterations=int(40 / S)).astype('float32'), 8) * zone
G2 = G1 - np.clip(wmask * 1.6, 0, 1) * (G1 - top_cut(G1, 70))
G = ndimage.gaussian_filter(G2, 1.0)
G = G.astype('float32')

# ---------- save ----------
np.save(f'{WORK}/game_h.npy', G)
np.save(f'{WORK}/crest_px.npy', crest_px); np.save(f'{WORK}/sanctuary_px.npy', sel & crest_px)
np.save(f'{WORK}/gbrow.npy', gbrow); np.save(f'{WORK}/gcrest.npy', gcrest)
np.save(f'{WORK}/gfoot.npy', gfoot); np.save(f'{WORK}/ginner.npy', ginner)
hmax = float(G.max())
import OpenEXR
with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage},
                  {"RGB": np.ascontiguousarray(np.stack([G] * 3, -1))}) as f:
    f.write(f'{OUT}/chattooga_height_meters.exr')
Image.fromarray(np.round(G / hmax * 65535).astype('uint16')).save(f'{OUT}/chattooga_height_16bit.png')
lite = ndimage.zoom(G, 1025 / G.shape[1], order=1)
Image.fromarray(np.round(lite / hmax * 65535).astype('uint16')).save(f'{OUT}/chattooga_height_lite_1025.png')
real_w = NC * M.CELL
json.dump({'width': GW, 'height': GH, 'vertex_spacing_m': S, 'height_max_m': round(hmax, 2),
           'lite_width': lite.shape[1], 'lite_height': lite.shape[0], 'lite_spacing_m': round(GW * S / lite.shape[1], 3),
           'z_condense': M.Z_CONDENSE, 'x_condense_mean': round(real_w / W, 3),
           'vertical_condense': {'lookout_side': VF_WEST, 'valley_and_taylors': VF_EAST},
           'ridge_to_ridge_m_median': RIDGE_TO_RIDGE_M, 'real_base_elevation_m': round(base, 1), 'rotation_deg': M.ANGLE,
           'sanctuary_segments': len(chosen), 'crest_segments': int(len(big))}, open(f'{OUT}/meta.json', 'w'), indent=1)
print('game grid', GW, 'x', GH, '=', round(W / 1000, 2), 'x', round(GH * S / 1000, 2), 'km; hmax', round(hmax, 1),
      '; mean X condense', round(real_w / W, 2), '; crest segments', len(big), 'sanctuaries', len(chosen))

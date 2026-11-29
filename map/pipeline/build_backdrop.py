"""Low-detail backdrop heightmap around the play map (same game frame), for the views past the edges.
- 16 m spacing, 10 km past every edge of the 10.47 x 5.90 km map; NW corner at X = Z = -10,000 m.
- Same rotation, Z squeeze (/2.9), heights (/1.15 Lookout side, /1.25 elsewhere) and height datum as the map.
  X uses the map's warp inside its rows/columns and continues at the edge's own squeeze beyond.
- Inside the map rectangle it holds the detailed heightmap averaged to 16 m, feathered over 400 m, so there's no seam.
Inputs: USGS 1 arc-second tiles n35w086 + n35w085 (source/). Usage: python build_backdrop.py <map_dir>"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, rasterio
from rasterio.merge import merge
from scipy import ndimage
from pyproj import Transformer
from PIL import Image
import mapxform as M
from paths import WORK, SRC

MAP = sys.argv[1]
SP = 16.0; PAD = 10000.0
F = M._load(); NR, NC = F.shape
GH, GW = M.GAME_SHAPE
MW, MH = (GW - 1) * M.SPACING, (GH - 1) * M.SPACING
X0, Z0 = -PAD, -PAD
nx = int((MW + 2 * PAD) / SP) + 1; nz = int((MH + 2 * PAD) / SP) + 1
xs = X0 + np.arange(nx) * SP; zs = Z0 + np.arange(nz) * SP
meta_map = json.load(open(f'{MAP}/terrain/meta.json'))
base = meta_map['real_base_elevation_m']

# ---------- game (X, Z) -> rotated real grid (row, col) ----------
lr = zs / M.SPACING / M.ZOOM_Z                                   # real crop row (can be <0 or >NR-1)
rows_c = np.clip(np.round(lr).astype(int), 0, NR - 1)
edge = 100
M_PER_CELL = float(np.median(F[:, -1] - F[:, 0]) / (NC - 1))      # game m per real 10 m cell (mean squeeze)
LC = np.empty((nz, nx))
for j in range(nz):
    Xr = F[rows_c[j]]
    lc = np.interp(xs, Xr, np.arange(NC))
    sw = se = M_PER_CELL                                         # beyond the map: the map's mean squeeze
    w = xs < Xr[0]; lc[w] = (xs[w] - Xr[0]) / sw
    e = xs > Xr[-1]; lc[e] = NC - 1 + (xs[e] - Xr[-1]) / se
    LC[j] = lc
RR = np.repeat(lr[:, None], nx, 1) + M.CROP[0]
CC = LC + M.CROP[2]
# rotated grid -> UTM grid (row, col) -> UTM metres -> lon/lat
inp = M._R @ np.stack([RR.ravel(), CC.ravel()]) + M._off[:, None]
ur, uc = inp[0], inp[1]
ux = M.E0 + (uc + 0.5) * M.CELL; uy = M.N0 - (ur + 0.5) * M.CELL
lon, lat = Transformer.from_crs('EPSG:26916', 'EPSG:4269', always_xy=True).transform(ux, uy)

# ---------- sample the 1 arc-second mosaic ----------
srcs = [rasterio.open(f'{SRC}/USGS_1_n35w086.tif'), rasterio.open(f'{SRC}/USGS_1_n35w085.tif')]
mos, tr = merge(srcs, nodata=-999999.0)
mos = mos[0].astype('float64'); mos[mos < -1000] = np.nan
inv = ~tr
pc, pr = inv * (lon, lat)
fill = np.isnan(mos)
if fill.any():                                                   # fill holes with nearest data before sampling
    _, (ir, ic) = ndimage.distance_transform_edt(fill, return_indices=True); mos = mos[ir, ic]
real = ndimage.map_coordinates(mos, [pr - 0.5, pc - 0.5], order=1, mode='nearest').reshape(nz, nx)
outside_tiles = ((pr < 0) | (pr >= mos.shape[0]) | (pc < 0) | (pc >= mos.shape[1])).reshape(nz, nx)

# ---------- heights in the map's datum ----------
gbrow = np.load(f'{WORK}/gbrow.npy') * M.SPACING
brow_x = float(np.median(gbrow))
west_w = np.clip((brow_x + 240 - xs) / 300.0 + 0.5, 0, 1)[None, :]
vf = 1.25 + (1.15 - 1.25) * west_w
Hb = (real - base) / vf
Hb = ndimage.gaussian_filter(Hb, 0.7)

# ---------- splice in the detailed map (averaged to 16 m), feathered ----------
Hd = np.load(f'{WORK}/carved.npy').astype('float64')
k = int(SP / M.SPACING)
hh, ww = (Hd.shape[0] // k) * k, (Hd.shape[1] // k) * k
Hd16 = Hd[:hh, :ww].reshape(hh // k, k, ww // k, k).mean(axis=(1, 3))
i0 = int(round(-Z0 / SP)); j0 = int(round(-X0 / SP))
inmap = np.zeros((nz, nx), bool); inmap[i0:i0 + Hd16.shape[0], j0:j0 + Hd16.shape[1]] = True
D = np.full((nz, nx), np.nan); D[i0:i0 + Hd16.shape[0], j0:j0 + Hd16.shape[1]] = Hd16
dist = ndimage.distance_transform_edt(~inmap) * SP
wfe = np.clip(1 - dist / 400.0, 0, 1)                           # 1 inside, fading to 0 by 400 m out
_, (ir, ic) = ndimage.distance_transform_edt(~inmap, return_indices=True)
Dn = D[ir, ic]
# blend the offset (detail minus backdrop) at the edge so the backdrop meets the detail exactly
off = np.where(inmap, D - Hb, (Dn - Hb[ir, ic]))
off = ndimage.gaussian_filter(np.nan_to_num(off), 4)
Hout = np.where(inmap, D, Hb + off * wfe).astype('float32')

# ---------- save ----------
os.makedirs(f'{MAP}/backdrop', exist_ok=True)
import OpenEXR
with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage},
                  {"RGB": np.ascontiguousarray(np.stack([Hout] * 3, -1))}) as f:
    f.write(f'{MAP}/backdrop/chattooga_backdrop_16m_meters.exr')
json.dump({'coord_note': 'Same game frame as the map: X east, Z south, meters. Pixel (row r, col c) -> X = nw_x + 16c, Z = nw_z + 16r.',
           'width': nx, 'height': nz, 'spacing_m': SP, 'nw_corner_x': X0, 'nw_corner_z': Z0,
           'covers_x_m': [X0, float(xs[-1])], 'covers_z_m': [Z0, float(zs[-1])],
           'height_min_m': round(float(Hout.min()), 1), 'height_max_m': round(float(Hout.max()), 1),
           'play_map_rect_x_m': [0, MW], 'play_map_rect_z_m': [0, MH],
           'notes': ['Heights share the map datum (0 = real 180.5 m); beyond the map some ground is lower, so values can be negative.',
                     'Inside the play map rectangle it holds the detailed heightmap averaged to 16 m; sink it a few metres under the detailed terrain.',
                     'Beyond the map: same rotation, Z /2.9, heights /1.15 (Lookout side) or /1.25; X continues at the edge squeeze.',
                     'Source: USGS 3DEP 1 arc-second (n35w086, n35w085).'],
           'outside_source_share': round(float(outside_tiles.mean()), 4)},
          open(f'{MAP}/backdrop/chattooga_backdrop_meta.json', 'w'), indent=1)
# preview
g = Hout.astype('float64'); cell = SP
gy, gx = np.gradient(g, cell); sl = np.pi / 2 - np.arctan(np.hypot(gx, gy)); asp = np.arctan2(-gx, gy)
hs = np.clip(np.sin(np.radians(35)) * np.sin(sl) + np.cos(np.radians(35)) * np.cos(sl) * np.cos(np.radians(315) - asp), 0, 1)
zn = np.clip((g - g.min()) / (np.percentile(g, 99.5) - g.min()), 0, 1)[..., None]
col = (np.array([.42, .55, .30]) * (1 - zn) + np.array([.80, .74, .58]) * zn) * (.3 + .7 * hs[..., None])
img = Image.fromarray((np.clip(col, 0, 1) * 255).astype('uint8'))
from PIL import ImageDraw
dr = ImageDraw.Draw(img); dr.rectangle([j0, i0, j0 + Hd16.shape[1], i0 + Hd16.shape[0]], outline=(255, 255, 255), width=3)
img.thumbnail((1600, 1600)); img.save(f'{MAP}/backdrop/chattooga_backdrop_preview.png')
print('backdrop', nx, 'x', nz, 'at 16 m; heights', round(float(Hout.min()), 1), 'to', round(float(Hout.max()), 1), '; outside source', round(100 * float(outside_tiles.mean()), 2), '%')

"""Step 1: USGS DEM clip -> condensed, rotated game heightmap (2 m grid, game meters).
Usage: python build_heightmap.py <dem.tif> <out_dir>
Writes game_h.npy (used by later steps) plus EXR / 16-bit PNG / lite PNG / meta.json."""
import sys, json, os
import numpy as np, rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
from scipy import ndimage
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapxform as M

dem, OUT = sys.argv[1], sys.argv[2]
from paths import WORK
H_FACT, V_FACT = 2.9, 2.0          # horizontal / vertical condensing
with rasterio.open(dem) as s:
    t, w, h = calculate_default_transform(s.crs, 'EPSG:26916', s.width, s.height, *s.bounds, resolution=M.CELL)
    utm = np.full((h, w), np.nan, 'float32')
    reproject(rasterio.band(s, 1), utm, src_transform=s.transform, src_crs=s.crs, dst_transform=t,
              dst_crs='EPSG:26916', resampling=Resampling.bilinear, dst_nodata=np.nan, src_nodata=s.nodata)
assert utm.shape == M.UTM_SHAPE and abs(t.c - M.E0) < 0.1 and abs(t.f - M.N0) < 0.1, 'DEM clip differs from mapxform constants'
mask = ~np.isnan(utm)
rot = ndimage.rotate(np.where(mask, utm, 0), M.ANGLE, reshape=True, order=1, cval=0)
y0, y1, x0, x1 = M.CROP
c = rot[y0:y1, x0:x1].astype('float64')
g = ndimage.zoom(c, (M.CELL / H_FACT) / M.SPACING, order=3)
base = c.min()
g = np.clip((g - base) / V_FACT, 0, None).astype('float32')
assert g.shape == M.GAME_SHAPE
os.makedirs(OUT, exist_ok=True); os.makedirs(WORK, exist_ok=True)
np.save(f'{WORK}/game_h.npy', g)
hmax = float(g.max())
import OpenEXR
with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage},
                  {"RGB": np.ascontiguousarray(np.stack([g] * 3, -1))}) as f:
    f.write(f'{OUT}/chattooga_height_meters.exr')
Image.fromarray(np.round(g / hmax * 65535).astype('uint16')).save(f'{OUT}/chattooga_height_16bit.png')
lite = ndimage.zoom(g, 1025 / g.shape[1], order=1)
Image.fromarray(np.round(lite / hmax * 65535).astype('uint16')).save(f'{OUT}/chattooga_height_lite_1025.png')
json.dump({'width': g.shape[1], 'height': g.shape[0], 'vertex_spacing_m': M.SPACING, 'height_max_m': round(hmax, 2),
           'lite_width': lite.shape[1], 'lite_height': lite.shape[0], 'lite_spacing_m': round(g.shape[1] * M.SPACING / lite.shape[1], 3),
           'horizontal_condense': H_FACT, 'vertical_condense': V_FACT, 'real_base_elevation_m': round(float(base), 1),
           'rotation_deg': M.ANGLE}, open(f'{OUT}/meta.json', 'w'), indent=1)
print('ok', g.shape, hmax)

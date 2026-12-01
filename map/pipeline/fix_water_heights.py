"""Runs after build_escarpment.py, on the final carved surface.
1) Re-samples the Y of every stream point in water/chattooga_streams.json: water surface = channel bed + 0.5-0.7 * depth, never below the ground at the point.
   (build_water sampled the water-surface raster, which is empty for small creeks outside the water mask, so they
   read as Y ~ 0; and the escarpment step reshaped the ground after that.) Where the surface raster has a valid
   level at or above the bed (the river), it is kept.
2) Writes water/chattooga_swamps.json: swamp patches (G channel of the water masks) as outline polygons in game X/Z
   with a water height, for drawing swamp water.
Usage: python fix_water_heights.py <map_dir>"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import WORK
import numpy as np
from scipy import ndimage
from skimage import measure
import OpenEXR
import mapxform as M

MAP = sys.argv[1]
S = M.SPACING
H = np.load(f'{WORK}/carved.npy').astype('float64')
swamp = np.load(f'{WORK}/swamp.npy')
GH, GW = H.shape
with OpenEXR.File(f'{MAP}/water/chattooga_water_surface_meters.exr') as f:
    surf = f.channels()['RGB'].pixels[..., 0].astype('float64')
bed = ndimage.minimum_filter(H, size=5)
near_bluff = ndimage.binary_dilation(np.load(f'{WORK}/escarpment_barrier.npy'), iterations=8)                     # lowest ground within ~4 m: the carved channel bed

p = f'{MAP}/water/chattooga_streams.json'
d = json.load(open(p))
stats = []
for s in d['streams']:
    pts = np.array(s['points_xyz'], 'float64')
    c, r = pts[:, 0] / S, pts[:, 2] / S
    b = ndimage.map_coordinates(bed, [r, c], order=1)
    sv = ndimage.map_coordinates(np.where(surf > -5, surf, np.nan), [r, c], order=0)
    frac = {1: 0.5, 2: 0.5, 3: 0.55, 4: 0.6, 5: 0.65, 6: 0.65, 7: 0.7}.get(s['order'], 0.5)
    y = b + frac * s['depth_m']
    use = np.isfinite(sv) & (sv >= b + 0.2 * s['depth_m'])
    y[use] = sv[use]
    g = ndimage.map_coordinates(H, [r, c], order=1)
    if len(y) > 4: y = ndimage.uniform_filter1d(y, 3, mode='nearest')
    y = np.maximum(y, g + 0.1)          # uncarved small creeks and bluff waterfalls ride just over the actual ground
    # keep the water inside its banks: never above the lower bank lip at the ribbon edge (PM Nov 30), except at bluff waterfalls
    tg = np.gradient(pts[:, [0, 2]], axis=0) if len(pts) > 1 else np.array([[1.0, 0.0]])
    tg = tg / np.maximum(np.hypot(*tg.T), 1e-6)[:, None]; nx, nz = -tg[:, 1], tg[:, 0]
    off = (s.get('width_m') or 3.0) / 2 + 1.0
    lip = np.minimum(*[ndimage.map_coordinates(H, [(pts[:, 2] + sd * off * nz) / S, (pts[:, 0] + sd * off * nx) / S], order=1) for sd in (1, -1)])
    fall = ndimage.map_coordinates(near_bluff.astype(float), [r, c], order=0) > 0
    y = np.where(fall, y, np.maximum(np.minimum(y, lip - 0.15), b + 0.25))
    stats.append(float((y < g - 0.01).mean()))
    s['points_xyz'] = [[round(float(x), 2), round(float(yy), 2), round(float(z), 2)] for x, yy, z in zip(pts[:, 0], y, pts[:, 2])]
d['height_note'] = 'Y = water surface: channel bed on the final carved terrain + 0.5-0.7 x depth_m (about half a metre below the bank tops on small creeks), never below the ground at the point (river keeps its surface raster level). Points where Y drops fast are bluff waterfalls.'
json.dump(d, open(p, 'w'), allow_nan=False)
print('streams', len(stats), 'with any point below the ground at its exact spot:', sum(v > 0 for v in stats),
      ' worst share', round(max(stats), 3))

# swamp polygons
lab, n = ndimage.label(ndimage.binary_closing(swamp, iterations=2))
objs = ndimage.find_objects(lab)
polys = []
for k in range(1, n + 1):
    m = lab == k
    area = m.sum() * S * S
    if area < 2000: continue
    sl = objs[k - 1]
    sub = np.pad(m[sl], 1)
    cs = measure.find_contours(sub.astype(float), 0.5)
    cs = [measure.approximate_polygon(cc, 1.5) for cc in cs if len(cc) > 8]
    if not cs: continue
    outer = max(cs, key=len)
    r0, c0 = sl[0].start - 1, sl[1].start - 1
    wl = float(np.median(np.where(surf[m] > -5, surf[m], H[m] + 0.15)))
    polys.append({'area_m2': int(area), 'water_y': round(wl, 2),
                  'outline_xz': [[round((c0 + pc) * S, 1), round((r0 + pr) * S, 1)] for pr, pc in outer]})
json.dump({'coord_note': 'Godot X east, Z south, meters, origin at the map NW corner. Draw a flat water plane at water_y inside each outline; '
                         'the swamp ground is carved 0.25 m below its surroundings so the plane shows as shallow standing water.',
           'swamps': polys}, open(f'{MAP}/water/chattooga_swamps.json', 'w'), indent=1)
print('swamp polygons', len(polys), 'total ha', round(sum(p['area_m2'] for p in polys) / 1e4, 1))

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
    y = np.where(fall, y, np.maximum(y, g + 0.05))                     # never below its own bed at the centreline
    stats.append(float((y < g - 0.01).mean()))
    s['points_xyz'] = [[round(float(x), 2), round(float(yy), 2), round(float(z), 2)] for x, yy, z in zip(pts[:, 0], y, pts[:, 2])]
d['height_note'] = 'Y = water surface: channel bed on the final carved terrain + 0.5-0.7 x depth_m (about half a metre below the bank tops on small creeks), never below the ground at the point (river keeps its surface raster level). Points where Y drops fast are bluff waterfalls.'
json.dump(d, open(p, 'w'), allow_nan=False)
print('streams', len(stats), 'with any point below the ground at its exact spot:', sum(v > 0 for v in stats),
      ' worst share', round(max(stats), 3))

# swamp polygons
chan_px = ndimage.binary_dilation(np.load(f'{WORK}/chan_t.npy').astype('float32') <= 1.6, iterations=2)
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
    wl = float(np.percentile(H[m & ~chan_px], 35) + 0.25) if (m & ~chan_px).sum() > 50 else float(np.percentile(H[m], 35) + 0.25)   # pools in the swamp's low parts; the river channel isn't swamp
    polys.append({'area_m2': int(area), 'water_y': round(wl, 2),
                  'outline_xz': [[round((c0 + pc) * S, 1), round((r0 + pr) * S, 1)] for pr, pc in outer]})
json.dump({'coord_note': 'Godot X east, Z south, meters, origin at the map NW corner. Draw a flat water plane at water_y inside each outline; '
                         'the swamp ground is carved 0.25 m below its surroundings so the plane shows as shallow standing water.',
           'swamps': polys}, open(f'{MAP}/water/chattooga_swamps.json', 'w'), indent=1)
print('swamp polygons', len(polys), 'total ha', round(sum(p['area_m2'] for p in polys) / 1e4, 1))

# ---------- final water surface + depth rasters (PM Dec 1: water for swimming) ----------
# Rebuilt from the final stream Y values (above) and the swamp planes, on the final carved terrain, so surface, depth and the
# stream JSON always agree. Same frame and 2 m grid as the heightmap.
from skimage.draw import polygon as _poly
wsurf = np.full((GH, GW), -10.0)
cl_m = np.zeros((GH, GW), bool); cl_y = np.zeros((GH, GW)); cl_hw = np.zeros((GH, GW))
for s in d['streams']:
    pts = np.array(s['points_xyz'], 'float64')
    if len(pts) < 2: continue
    seg = np.hypot(*np.diff(pts[:, [0, 2]], axis=0).T); t = np.concatenate([[0], np.cumsum(seg)])
    tt = np.arange(0, t[-1] + 0.01, 1.0)
    xs, ys, zs = (np.interp(tt, t, pts[:, k]) for k in range(3))
    ri = np.clip((zs / S).round().astype(int), 0, GH - 1); ci = np.clip((xs / S).round().astype(int), 0, GW - 1)
    hw = (s.get('width_m') or 3.0) / 2
    keep = ys > cl_y[ri, ci]                                       # higher water wins at overlaps (confluences)
    cl_m[ri[keep], ci[keep]] = True; cl_y[ri[keep], ci[keep]] = ys[keep]; cl_hw[ri[keep], ci[keep]] = np.maximum(cl_hw[ri[keep], ci[keep]], hw)
dd, (jr, jc) = ndimage.distance_transform_edt(~cl_m, return_indices=True)
yy = cl_y[jr, jc]; reach = dd * S <= cl_hw[jr, jc] + 1.5          # ribbon + a little, the ground clips it at the banks
wsurf = np.where(reach & (yy > H + 0.02), yy, wsurf)
pool_px = np.zeros((GH, GW), bool)
# swamp pools: flood the swamp's low ground from inside it; lower the level until the pool is held in (never spills)
for p_ in polys:
    o = np.array(p_['outline_xz']); rr_, cc_ = _poly(o[:, 1] / S, o[:, 0] / S, (GH, GW))
    if len(rr_) < 20: continue
    r0, r1 = max(rr_.min() - 60, 0), min(rr_.max() + 61, GH); c0, c1 = max(cc_.min() - 60, 0), min(cc_.max() + 61, GW)
    Hb = H[r0:r1, c0:c1]; inpoly = np.zeros(Hb.shape, bool); inpoly[rr_ - r0, cc_ - c0] = True
    inpoly &= ~chan_px[r0:r1, c0:c1]
    if inpoly.sum() < 20: continue
    wy = p_['water_y']; pool = None
    for _ in range(40):
        low = (Hb < wy - 0.02) & ~chan_px[r0:r1, c0:c1]            # the channel is a wall: the river keeps its own level
        lab_, n_ = ndimage.label(low)
        ids = np.unique(lab_[inpoly & low]); ids = ids[ids > 0]
        comp = np.isin(lab_, ids)
        border = np.zeros(Hb.shape, bool); border[[0, -1], :] = True; border[:, [0, -1]] = True
        if not comp.any(): break
        if (comp & border).any() or (wy - Hb[comp].min()) > 1.0: wy -= 0.1; continue   # spills out, or deeper than a swamp pool: lower it
        pool = comp; break
    if pool is None or pool.sum() < 10: continue
    p_['water_y'] = round(float(wy), 2)
    sub = wsurf[r0:r1, c0:c1]; sub[pool] = np.maximum(sub[pool], wy); pool_px[r0:r1, c0:c1] |= pool
print('swamp pools px', int(pool_px.sum()))
_sj = json.load(open(f'{MAP}/water/chattooga_swamps.json')); _sj['swamps'] = polys
_sj['coord_note'] += ' water_y is the level of the pools in the swamp\'s low parts (held in, never spilling); the rest is mud.'
json.dump(_sj, open(f'{MAP}/water/chattooga_swamps.json', 'w'), indent=1)
depth = np.where(wsurf > -5, np.clip(wsurf - H, 0, None), 0.0)
with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage},
                  {"RGB": np.ascontiguousarray(np.stack([wsurf.astype('float32')] * 3, -1))}) as f:
    f.write(f'{MAP}/water/chattooga_water_surface_meters.exr')
from PIL import Image
Image.fromarray(np.clip(depth * 1000, 0, 65535).astype('uint16')).save(f'{MAP}/water/chattooga_water_depth_mm.png')
cls = {'wade_m': [0.0, 0.5], 'chest_m': [0.5, 1.2], 'swim_m': [1.2, 99]}
share = {k: int(((depth > max(v[0], 0.01)) & (depth <= v[1])).sum()) for k, v in cls.items()}
json.dump({'coord_note': 'Godot X east, Z south, meters, NW corner origin; 2 m grid, same size as the heightmap',
           'files': {'chattooga_water_surface_meters.exr': 'water surface height (m) per cell; -10 = dry. Swim/wade wherever surface > terrain',
                     'chattooga_water_depth_mm.png': 'uint16, water depth in millimetres per cell (surface - terrain); 0 = dry'},
           'depth_classes': cls, 'px_per_class': share,
           'note': 'Map v2: creeks are wading depth (0.3-0.6 m), the Chattooga River swims (1-2 m); swamps are shallow pools in their low parts (water_y in swamps.json), mud elsewhere. '
                   'Map v3 will add the same two files plus marked deep water (gator water) and spring pools.'},
          open(f'{MAP}/water/chattooga_water_depth.json', 'w'), indent=1)
print('water raster px', int((wsurf > -5).sum()), '| depth classes px', share, '| max depth m', round(float(depth.max()), 2))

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
import channel as CH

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
shoals = json.load(open(f'{WORK}/shoals.json'))['shoals'] if os.path.exists(f'{WORK}/shoals.json') else []
for si, s in enumerate(d['streams']):
    pts = np.array(s['points_xyz'], 'float64')
    c, r = pts[:, 0] / S, pts[:, 2] / S
    b = ndimage.map_coordinates(bed, [r, c], order=1)
    sv = ndimage.map_coordinates(np.where(surf > -5, surf, np.nan), [r, c], order=0)
    y = b + CH.water_depth(s['order'], s['depth_m'])
    # shoals (fords): the bed rises there but the water line doesn't; carry the water across from either side
    sh = [q for q in shoals if q['stream'] == si]
    if sh and len(y) > 4:
        near = np.zeros(len(y), bool)
        for q in sh: near |= np.hypot(pts[:, 0] - q['pos_xz'][0], pts[:, 2] - q['pos_xz'][1]) < 25
        if (~near).sum() >= 2: y[near] = np.interp(np.flatnonzero(near), np.flatnonzero(~near), y[~near])
    g = ndimage.map_coordinates(H, [r, c], order=1)
    if len(y) > 4: y = ndimage.uniform_filter1d(y, 3, mode='nearest')
    y = np.maximum(y, g + 0.1)          # uncarved small creeks and bluff waterfalls ride just over the actual ground
    # keep the water inside its banks: never above the lower bank lip at the ribbon edge (PM Nov 30), except at bluff waterfalls
    tg = np.gradient(pts[:, [0, 2]], axis=0) if len(pts) > 1 else np.array([[1.0, 0.0]])
    tg = tg / np.maximum(np.hypot(*tg.T), 1e-6)[:, None]; nx, nz = -tg[:, 1], tg[:, 0]
    off = np.array(s.get('water_widths_m') or [s.get('water_width_m') or s.get('width_m') or 3.0] * len(pts), float) / 2 + 1.0
    lip = np.minimum(*[ndimage.map_coordinates(H, [(pts[:, 2] + sd * off * nz) / S, (pts[:, 0] + sd * off * nx) / S], order=1) for sd in (1, -1)])
    fall = ndimage.map_coordinates(near_bluff.astype(float), [r, c], order=0) > 0
    y = np.where(fall, y, np.maximum(np.minimum(y, lip - 0.15), b + 0.25))
    y = np.where(fall, y, np.maximum(y, g + 0.05))                     # never below its own bed at the centreline
    stats.append(float((y < g - 0.01).mean()))
    s['points_xyz'] = [[round(float(x), 2), round(float(yy), 2), round(float(z), 2)] for x, yy, z in zip(pts[:, 0], y, pts[:, 2])]
d['height_note'] = 'Y = water surface over the flat channel bed (pipeline/channel.py): water depth = 0.5-0.7 x depth_m, about 0.3 m under floodplain-level bank tops, never above the lower bank lip. water_widths_m = the water surface width at each point (draw the ribbon that wide, or better, use water/chattooga_water_surface_meters.exr). Shoals (fords) keep the water line with ~0.35 m of water over a raised gravel bed. Points where Y drops fast are bluff waterfalls.'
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
    hwp = np.interp(tt, t, np.array(s.get('water_widths_m') or [s.get('width_m') or 3.0] * len(pts), float)) / 2
    keep = ys > cl_y[ri, ci]                                       # higher water wins at overlaps (confluences)
    cl_m[ri[keep], ci[keep]] = True; cl_y[ri[keep], ci[keep]] = ys[keep]; cl_hw[ri[keep], ci[keep]] = np.maximum(cl_hw[ri[keep], ci[keep]], hwp[keep])
dd, (jr, jc) = ndimage.distance_transform_edt(~cl_m, return_indices=True)
yy = cl_y[jr, jc]; reach = dd * S <= cl_hw[jr, jc] + 1.0          # ribbon + a little, the ground clips it at the banks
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

# ---------- carve check for the build (PM Dec 1): import must keep the carve exactly ----------
rngc = np.random.default_rng(5); checks = []
for si, s in enumerate(d['streams']):
    pts = np.array(s['points_xyz'], 'float64')
    if len(pts) < 6: continue
    for k in rngc.choice(np.arange(2, len(pts) - 2), size=min(2, len(pts) - 4), replace=False):
        x, y_, z = pts[k]; tg = pts[k + 1] - pts[k - 1]; tg = tg / max(np.hypot(tg[0], tg[2]), 1e-6)
        n_ = np.array([-tg[2], tg[0]]); wh_ = (s.get('water_widths_m') or [s.get('width_m') or 3.0] * len(pts))[k] / 2
        def th(xx, zz): return round(float(ndimage.map_coordinates(H, [[zz / S], [xx / S]], order=1)[0]), 3)
        checks.append({'stream': s.get('name') or f'#{si}', 'order': s['order'], 'centre_xz': [round(x, 2), round(z, 2)],
                       'terrain_y_centre': th(x, z), 'water_y': round(float(y_), 3), 'water_width_m': round(2 * wh_, 2),
                       'terrain_y_bank_left': th(x + n_[0] * (wh_ + 2), z + n_[1] * (wh_ + 2)), 'terrain_y_bank_right': th(x - n_[0] * (wh_ + 2), z - n_[1] * (wh_ + 2)),
                       'bank_offset_m': round(wh_ + 2, 2)})
json.dump({'what': 'Sample cross-sections of the carved channels. After importing chattooga_height_carved_meters.exr, sample your terrain height '
                   'at centre_xz and at bank_offset_m either side (perpendicular to the stream): it should match terrain_y_* within ~5 cm, '
                   'and water_y should sit below both banks. Bilinear sampling of the 2 m grid.',
           'coord_note': 'Godot X east, Z south, metres, NW corner origin', 'samples': checks[:80]}, open(f'{MAP}/water/chattooga_carve_check.json', 'w'), indent=1)
print('carve check samples', len(checks[:80]))

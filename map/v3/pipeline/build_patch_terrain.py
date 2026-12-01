"""Map v3 test patch, step 1: stitch the terrain (map data, Dec 1, 2026). DO NOT PULL.

The test patch is the south part of the v3 map: rows Z 2.6–10.0 km of the 8 × 10 km v3 frame (X east 0–8 km).
Godot frame and the v2 grid and height scale: 2 m cells, metres, X east, Z south. The origin is the v3 map's NW corner;
the patch starts at Z = 2600 m.

Real pieces, north → south:
  Beech Heart + South Lookout: today's v2 terrain (carved: bluff + ways up), v2 X 0–8 km, v2 Z 1.4–4.8 km → v3 Z 2.6–6.0
  Great Swamp: the Ocala lowland along lower Juniper Run (3DEP 10 m), lifted to ~8–11 m
  Coast, inland: Ocala scrub ridges + Juniper Springs (the waking spring), lowered so the spring sits ~4 m above the sea
  Coast, shore: Topsail Hill / Grayton Beach dunes (3DEP 10 m), the shoreline turned to run east-west; sea level 0
The pieces meet along wavy seams (~300–500 m blends): the organic region edges.
Usage: python build_patch_terrain.py <map_dir>"""
import sys, os, json
import numpy as np
from scipy import ndimage
import rasterio

MAP = sys.argv[1]; WORK = f'{MAP}/work/v3'; os.makedirs(WORK, exist_ok=True)
S = 2.0; W_M, Z0, Z1 = 8000.0, 2600.0, 10000.0
NX, NZ = int(W_M / S), int((Z1 - Z0) / S)
X = (np.arange(NX) * S)[None, :].repeat(NZ, 0); Z = (Z0 + np.arange(NZ) * S)[:, None].repeat(NX, 1)
rng = np.random.default_rng(7)
def fbm(scale_m, seed):
    r = np.random.default_rng(seed); out = np.zeros((NZ, NX))
    for k, sc in enumerate([scale_m, scale_m / 2, scale_m / 4]):
        n = r.standard_normal((NZ // 16 + 2, NX // 16 + 2)); n = ndimage.gaussian_filter(n, max(sc / (S * 16) / 3, 0.8))   # sigma ~ a third of the feature size
        out += ndimage.zoom(n, 16, order=1)[:NZ, :NX] / (n.std() + 1e-9) * 0.5 ** k
    return out / out.std()

# ---------- pieces ----------
def geo_piece(path, lon0, lat0, angle_deg, x_off, z_off, dz=0.0):
    """Sample a lon/lat raster so that (lon0, lat0) lands at v3 (x_off, z_off); angle turns the piece (deg, + = clockwise)."""
    with rasterio.open(path) as s: A = s.read(1).astype('float64'); b = s.bounds; rx, ry = s.res
    lx, lz = X - x_off, Z - z_off + dz
    t = np.radians(angle_deg); ex = lx * np.cos(t) - lz * np.sin(t); ez = lx * np.sin(t) + lz * np.cos(t)
    lon = lon0 + ex / (111320 * np.cos(np.radians(lat0))); lat = lat0 - ez / 110540
    row = (b.top - lat) / ry; col = (lon - b.left) / rx
    inside = (row >= 0) & (row <= A.shape[0] - 1) & (col >= 0) & (col <= A.shape[1] - 1)
    return ndimage.map_coordinates(A, [row, col], order=3, mode='nearest'), inside

V2 = np.load(f'{MAP}/work/carved.npy').astype('float64')
heart = ndimage.map_coordinates(V2, [(Z - 1200.0) / S, X / S], order=1, mode='nearest')

# swamp: Ocala lowland window NW corner (-81.6552, 29.1985) at v3 (0, 5600)
swamp, _ = geo_piece(f'{MAP}/v3/source/v3_ocala_springs_3dep10m.tif', -81.6552, 29.1985, 0, 0, 5600)   # v1: its edge slough tucked under the heart's blend
swamp = np.clip(swamp, -0.5, None) + 8.0
# coast inland: Juniper Springs (-81.712, 29.1834) at v3 (3500, 8550); the ridges and Juniper Prairie lie north of it
coast, _ = geo_piece(f'{MAP}/v3/source/v3_ocala_springs_3dep10m.tif', -81.712, 29.1834, 0, 3500, 8550)
coast = coast - 3.0
coast = np.maximum(coast, 0.9 + 0.25 * (coast - 0.9))           # old lake beds become wet prairie a little above the sea
# coast shore: turn the Panhandle shoreline to run east-west, shore at v3 Z ~9350
with rasterio.open(f'{MAP}/v3/source/v3_panhandle_dunes_3dep10m.tif') as s: P = s.read(1).astype('float64'); pb = s.bounds; pr = s.res
sea = P < 0.25; lab, _ = ndimage.label(sea); sea = np.isin(lab, np.unique(lab[-1, :])[np.unique(lab[-1, :]) > 0])
shore_rc = [(np.nonzero(~sea[:, c])[0].max(), c) for c in range(0, P.shape[1], 10) if (~sea[:, c]).any()]
sr = np.array(shore_rc, float); slon = pb.left + sr[:, 1] * pr[0]; slat = pb.top - sr[:, 0] * pr[1]
k = np.polyfit(slon * 111320 * np.cos(np.radians(30.35)), slat * 110540, 1)[0]
ang = -np.degrees(np.arctan(k))                                  # turn so the shore runs east-west
mid_lon = -86.22; mid_lat = float(np.interp(mid_lon, slon, slat))
_cr = np.random.default_rng(12)
_cx = np.arange(NX) * S
cove = sum(a_ * np.sin(2 * np.pi * _cx / L_ + p_) for a_, L_, p_ in zip((95.0, 45.0, 18.0), (2600.0, 1100.0, 420.0), _cr.uniform(0, 6.28, 3)))
cove = np.where(np.abs(_cx - 3450) < 450, cove * np.clip(np.abs(_cx - 3450) / 450, 0, 1), cove)   # keep the tide-line beach (chapter 3) a calm, open beach
shore, _ = geo_piece(f'{MAP}/v3/source/v3_panhandle_dunes_3dep10m.tif', mid_lon, mid_lat, ang, 4000, 9250, dz=cove[None, :])   # v1: coves and points
print('shoreline turn deg', round(ang, 1), '| shore anchor', round(mid_lon, 3), round(mid_lat, 4))

# ---------- wavy seams ----------
def softclip(x, lo, hi):
    c, a = (lo + hi) / 2, (hi - lo) / 2; return c + a * np.tanh((x - c) / a)
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
n1, n2, n3, n4, n5 = fbm(2600, 1), fbm(2200, 2), fbm(1800, 3), fbm(500, 4), fbm(1000, 6)
b_hs = softclip(6000 + 200 * n1 + 180 * n5 + 60 * n4, 5650, 6400)   # v1: the heart grows south (~18 km2), the swamp back toward plan                                          # heart | swamp (wavy, organic)
b_sc = softclip(7250 + 200 * n2 + 180 * n5[::-1] + 50 * n4, 6850, 7650)                                          # swamp | coast
b_cs = softclip(8650 + 120 * n3 + 90 * n5[:, ::-1] + 40 * n4, 8400, 8900)                                          # coast inland | shore
w_heart = 1 - smoothstep(b_hs - 450, b_hs + 350, Z)                        # long terrace slope down to the swamp
w_shore = smoothstep(b_cs - 180, b_cs + 180, Z)
w_coast = smoothstep(b_sc - 260, b_sc + 260, Z) * (1 - w_shore)
w_swamp = np.clip(1 - w_heart - w_coast - w_shore, 0, 1)
H = w_heart * heart + w_swamp * swamp + w_coast * coast + w_shore * shore
# South Lookout's south end: the caprock keeps its cliff round the nose, then a talus apron down to the swamp
gbrow = ndimage.median_filter(np.load(f'{MAP}/work/gbrow.npy').astype('float64'), 61)        # v2 brow column per v2 row (the plateau's edge)
brow_x = np.interp((Z[:, 0] - 1200.0) / S, np.arange(len(gbrow)), gbrow) * S                     # per v3 row, metres
plat = (X < brow_x[:, None] + 40).astype(float) * (1 - smoothstep(b_hs + 300, b_hs + 700, Z))   # the whole mesa footprint, canyons included
plat = ndimage.gaussian_filter(plat, 3)
bp = np.minimum(b_hs - 300, 5150 + 230 * fbm(1400, 5) + 90 * fbm(350, 8))   # the mesa's own wavy south end
d = Z - bp
low = np.where(w_heart < 0.98, (w_swamp * swamp + w_coast * coast + w_shore * shore) / np.maximum(1 - w_heart, 1e-3), swamp)
cliff = 40.0 * smoothstep(0, 8, d)                                         # 40 m caprock cliff over 8 m (~79°): sealed
top = ndimage.grey_dilation(ndimage.gaussian_filter(heart, 4)[::4, ::4], size=(75, 75)); top = ndimage.zoom(top, 4, order=1)[:NZ, :NX]   # caprock level within ~600 m
talus = (top - low - 40.0) * (1 - (1 - np.clip((d - 8) / 480, 0, 1)) ** 2)
nose = np.maximum(low, top - cliff - np.clip(talus, 0, None))                                  # canyon mouths end at the rim, not on the swamp
H_plat = np.where(d < 0, heart, nose)                                        # real plateau right up to the cliff line (no blended ramp)
H = H * (1 - plat) + H_plat * plat
# soften only inside the blend zones, so the seams weather like the rest
blend = 4 * np.minimum(w_heart, 1 - w_heart) + 4 * np.minimum(w_shore, 1 - w_shore) + 4 * np.minimum(w_coast + w_shore, 1 - w_coast - w_shore)
blend = np.clip(blend, 0, 1) * (1 - plat)                                    # never soften the mesa's cliff
H = H * (1 - blend * 0.6) + ndimage.gaussian_filter(H, 4) * blend * 0.6

# ---------- coast features (v1): karst sinkholes (some with ponds; the coast's only stone besides the spring run) and pine islands ----------
coast_in = (w_coast > 0.75) & (w_shore < 0.2)
sr0, sc0 = int((8550 - Z0) / S), int(3500 / S)
rngc = np.random.default_rng(21)
avoid = [(8550, 3500), (8030, 3760), (7600, 3950), (8300, 3230)]       # spring, chapter 4, the trade camp, the scrub stop
sinks = []
cand = np.argwhere(coast_in[::25, ::25]) * 25
for k in rngc.permutation(len(cand)):
    r, c = cand[k]
    zz, xx = r * S + Z0, c * S
    if any(np.hypot(zz - a_, xx - b_) < 160 for a_, b_ in avoid) or any(np.hypot(zz - q['z'], xx - q['x']) < 450 for q in sinks): continue
    rad = float(rngc.uniform(12, 26)); dep = float(rngc.uniform(4, 8))
    sinks.append({'x': float(xx), 'z': float(zz), 'radius_m': round(rad, 1), 'depth_m': round(dep, 1)})
    if len(sinks) >= 8: break
for q in sinks:
    dq = np.hypot(X - q['x'], Z - q['z'])
    bowl = H - q['depth_m'] * (1 - smoothstep(q['radius_m'] * 0.25, q['radius_m'], dq)) ** 1.3
    rimmed = np.where(dq < q['radius_m'] * 0.55, np.minimum(H, ndimage.minimum_filter(bowl, 3)), bowl)
    H = np.where(dq < q['radius_m'] * 1.05, rimmed, H)
islands = []
prairie = coast_in & (X > 4300) & (ndimage.uniform_filter(np.hypot(*np.gradient(H, S)), 25) < 0.03)
cand = np.argwhere(prairie[::30, ::30]) * 30
for k in rngc.permutation(len(cand)):
    r, c = cand[k]; zz, xx = r * S + Z0, c * S
    if any(np.hypot(zz - q['z'], xx - q['x']) < 380 for q in islands) or any(np.hypot(zz - q['z'], xx - q['x']) < 120 for q in sinks): continue
    rad = float(rngc.uniform(30, 70)); lift = float(rngc.uniform(0.6, 1.3))
    islands.append({'x': float(xx), 'z': float(zz), 'radius_m': round(rad, 1), 'lift_m': round(lift, 2)})
    if len(islands) >= 10: break
for q in islands:
    dq = np.hypot(X - q['x'], Z - q['z']) / q['radius_m'] + 0.25 * fbm(80, 30)
    H = H + q['lift_m'] * (1 - smoothstep(0.55, 1.0, dq))
json.dump({'sinkholes': sinks, 'pine_islands': islands}, open(f'{WORK}/patch_coast_features.json', 'w'), indent=1)
print('sinkholes', len(sinks), '| pine islands', len(islands))

# ---------- the sea: real sea floor offshore of the Panhandle shore ----------
sea_now = (w_shore > 0.5) & (H < 0.25)
lab, _ = ndimage.label(sea_now); seed = np.unique(lab[-1, :]); seed = seed[seed > 0]
sea_m = np.isin(lab, seed)
d_off = ndimage.distance_transform_edt(sea_m) * S
H = np.where(sea_m, -0.4 - 2.8 * smoothstep(0, 220, d_off), H)

np.save(f'{WORK}/patch_h.npy', H.astype('float32')); np.save(f'{WORK}/patch_sea.npy', sea_m)
np.save(f'{WORK}/patch_w.npy', np.stack([w_heart, w_swamp, w_coast, w_shore]).astype('float16'))
json.dump({'grid_m': S, 'x0': 0, 'z0': Z0, 'nx': NX, 'nz': NZ, 'seams': {'heart_swamp_z': 5850, 'swamp_coast_z': 7200, 'coast_shore_z': 8650},
           'spring_xz': [3500, 8550], 'shore_turn_deg': round(ang, 1)}, open(f'{WORK}/patch_meta.json', 'w'), indent=1)
print('patch', NZ, 'x', NX, '| H min/max', round(float(H.min()), 1), round(float(H.max()), 1), '| sea km2', round(float(sea_m.sum() * S * S / 1e6), 2))

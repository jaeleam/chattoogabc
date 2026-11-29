"""Lookout escarpment: find the few natural ways up, then make the caprock edge a true bluff everywhere else.
Runs after build_water.py. Rewrites WORK/carved.npy and the carved terrain files, adjusts the water surface,
and writes terrain/chattooga_escarpment.json + terrain/chattooga_escarpment_barrier.png.
Usage: python build_escarpment.py <map_dir>"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage
from skimage.graph import MCP_Geometric
from PIL import Image
import mapxform as M
from paths import WORK

MAP = sys.argv[1]
S = M.SPACING
N_ROUTES, MIN_SEP_M = 5, 900          # how many ways up, and how far apart along the mountain
DROP = 16.0                           # caprock bluff height (game m)
CORE, FADE = 5, 14                    # corridor half-width / blend distance (px, 2 m each)
MAX_GRADE = np.tan(np.radians(28))    # corridor grade cap
H0 = np.load(f'{WORK}/carved.npy').astype('float64')
water = np.load(f'{WORK}/water.npy')
GH, GW = H0.shape
Hs = ndimage.gaussian_filter(H0, 2)
gy, gx = np.gradient(Hs, S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))

# ---------- plateau top and the main brow line ----------
flat = (slope < 12) & (H0 > 90)
flat = ndimage.binary_closing(flat, iterations=4)
lab, n = ndimage.label(flat)
plateau = lab == (1 + np.argmax(ndimage.sum(flat, lab, range(1, n + 1))))
plateau = ndimage.binary_fill_holes(plateau)
brow_col = np.array([np.nonzero(row)[0].max() if row.any() else 0 for row in plateau])
brow_col = ndimage.median_filter(brow_col, 41)
cols = np.arange(GW)[None, :]
near_front = cols >= (brow_col[:, None] - 150)              # only the main front, not gorges deep in the plateau
edge_src = plateau & near_front & (cols >= brow_col[:, None] - 25)

# ---------- natural routes: least-cost climbs from valley to plateau ----------
D = 2
cost = 1 + (slope / 14.0) ** 4
cost[water] += 50
cs = cost[::D, ::D]
src = np.argwhere(edge_src[::D, ::D])
mcp = MCP_Geometric(cs)
cum, _ = mcp.find_costs([tuple(p) for p in src])
cands = []
for r in range(60, GH - 60, 10):
    c = int(brow_col[r] + 260)                               # start ~0.5 km out on the valley floor
    if c >= GW - 60 or H0[r, c] > 70: continue
    cands.append((cum[r // D, c // D], r, c))
cands.sort()
routes, used_rows = [], []
def grade_stats(path_px):
    h = H0[path_px[:, 0], path_px[:, 1]]
    ds = np.hypot(*np.diff(path_px, axis=0).T) * S
    g = np.abs(np.diff(ndimage.uniform_filter1d(h, 9))) / np.maximum(ds, 1e-6)
    return float(np.degrees(np.arctan(np.percentile(g, 98)))), float(ds.sum())
for cval, r, c in cands:
    if len(routes) >= N_ROUTES: break
    p = np.array(mcp.traceback((r // D, c // D))) * D
    top_r = p[0, 0]
    if any(abs(top_r - u) * S < MIN_SEP_M for u in used_rows): continue
    mg, L = grade_stats(p)
    routes.append({'path': p, 'max_grade_deg_before': round(mg, 1), 'length_m': round(L, 0)}); used_rows.append(top_r)
routes.sort(key=lambda x: x['path'][0, 0])
print('routes', [(int(x['path'][0, 0] * S), x['max_grade_deg_before'], x['length_m']) for x in routes])

# ---------- grade each corridor ----------
H = H0.copy()
corr = np.zeros((GH, GW), bool)
target = np.full((GH, GW), np.nan); wsum = np.zeros((GH, GW))
for rt in routes:
    p = rt['path'].astype(float)
    # resample the path to 2 m steps
    seg = np.hypot(*np.diff(p, axis=0).T); t = np.concatenate([[0], np.cumsum(seg)])
    tt = np.arange(0, t[-1], 1.0)
    pr = np.interp(tt, t, p[:, 0]); pc = np.interp(tt, t, p[:, 1])
    ri, ci = pr.round().astype(int), pc.round().astype(int)
    h = ndimage.uniform_filter1d(H0[ri, ci], 15)
    # cap the grade: a few relaxation passes up and down the path
    for _ in range(200):
        dh = np.diff(h); lim = MAX_GRADE * S
        over = np.abs(dh) > lim
        if not over.any(): break
        adj = np.clip(dh, -lim, lim) - dh
        h[1:] += adj * 0.5; h[:-1] -= adj * 0.5
    m = np.zeros((GH, GW), bool); m[ri, ci] = True
    d, (nr, nc) = ndimage.distance_transform_edt(~m, return_indices=True)
    prof = np.zeros((GH, GW)); prof[ri, ci] = h
    w = np.clip(1 - (d - CORE) / FADE, 0, 1)
    sel = w > 0
    H[sel] = H[sel] * (1 - w[sel]) + prof[nr, nc][sel] * w[sel]
    corr |= d <= CORE + FADE
    pts = np.column_stack([ri, ci])[::10]
    rt['pts'] = pts; rt['h'] = h
    rt['max_grade_deg'] = round(float(np.degrees(np.arctan(np.abs(np.diff(h)).max() / S))), 1)

# ---------- the bluff: drop the caprock edge everywhere except the corridors ----------
dp, (pr_, pc_) = ndimage.distance_transform_edt(~plateau, return_indices=True)
hb = ndimage.gaussian_filter(H0[pr_, pc_], 8)                  # local brow height (nearest plateau, smoothed)
u = hb - H0                                                     # depth below the brow
rimdrop = hb - ndimage.minimum_filter(H0, size=41)              # does the ground fall hard beyond here?
face = (~plateau) & (dp * S < 220) & (ndimage.maximum_filter(rimdrop * (dp * S < 20), size=61) > 15)
U0, HOLD, TAPER = 1.5, 25.0, 70.0                               # cliff starts 1.5 m below the brow
taper = np.clip(1 - (u - U0 - HOLD) / TAPER, 0, 1) * (u > U0)
dc = ndimage.distance_transform_edt(~corr) * S
keep_corr = np.clip(dc / 20.0, 0, 1)                            # no cliff inside corridors, eased over 20 m
shift = DROP * taper * keep_corr * face
newH = H - shift
band = face & (shift > 0.5)
barrier = band & (shift > DROP * 0.5)
H = newH

# ---------- check: valley and plateau connect only through the corridors ----------
gy2, gx2 = np.gradient(H, S); walk = np.degrees(np.arctan(np.hypot(gx2, gy2))) <= 45
valley_seed = (H < 30) & (cols > brow_col[:, None] + 300)
def connected(w):
    lab, _ = ndimage.label(w)
    pv = set(np.unique(lab[plateau & w])) - {0}; vv = set(np.unique(lab[valley_seed & w])) - {0}
    return bool(pv & vv)
ok_with = connected(walk)
ok_without = connected(walk & ~ndimage.binary_dilation(corr, iterations=12))   # corridor + its 24 m eased edges
print('plateau<->valley walkable with corridors:', ok_with, '| without corridors:', ok_without)

# ---------- water: drop the surface where creeks fall off the bluff (waterfalls) ----------
surf_path = f'{MAP}/water/chattooga_water_surface_meters.exr'
import OpenEXR
with OpenEXR.File(surf_path) as f: surf = f.channels()['RGB'].pixels[..., 0].astype('float64')
changed = (surf > -5) & (H < H0 - 0.5)
surf[changed] = np.minimum(surf[changed], H[changed] + 0.15)
falls = []
lab_f, nf = ndimage.label(changed & barrier)
cms = ndimage.center_of_mass(lab_f > 0, lab_f, range(1, nf + 1)); sz = ndimage.sum(lab_f > 0, lab_f, range(1, nf + 1))
for (r, c), z in sorted(zip(cms, sz), key=lambda x: -x[1]):
    if z < 6 or any(np.hypot((r - f[2] / S), (c - f[0] / S)) * S < 150 for f in falls): continue
    falls.append([round(c * S, 1), round(float(H0[int(r), int(c)]), 2), round(r * S, 1)])

# ---------- save ----------
H = np.clip(H, 0, None).astype('float32')
np.save(f'{WORK}/carved.npy', H); np.save(f'{WORK}/escarpment_barrier.npy', barrier); np.save(f'{WORK}/escarpment_corridors.npy', corr)
hmax = float(np.load(f'{WORK}/game_h.npy').max())
hdr = {"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}
with OpenEXR.File(hdr, {"RGB": np.ascontiguousarray(np.stack([H] * 3, -1))}) as f: f.write(f'{MAP}/terrain/chattooga_height_carved_meters.exr')
Image.fromarray(np.round(np.clip(H / hmax, 0, 1) * 65535).astype('uint16')).save(f'{MAP}/terrain/chattooga_height_carved_16bit.png')
s32 = surf.astype('float32')
with OpenEXR.File(hdr, {"RGB": np.ascontiguousarray(np.stack([s32] * 3, -1))}) as f: f.write(surf_path)
Image.fromarray(barrier.astype('uint8') * 255).save(f'{MAP}/terrain/chattooga_escarpment_barrier.png')
def P(r, c): r, c = int(np.clip(r, 0, GH - 1)), int(np.clip(c, 0, GW - 1)); return [round(c * S, 1), round(float(H[r, c]), 2), round(r * S, 1)]
out = {'coord_note': 'Godot units: X east, Z south, Y up; origin at map top-left; meters',
       'bluff_height_m': DROP, 'corridor_width_m': 2 * CORE * S, 'corridor_max_grade_deg': round(float(np.degrees(np.arctan(MAX_GRADE))), 1),
       'check': {'plateau_reachable_via_corridors': ok_with, 'plateau_reachable_without_corridors': ok_without},
       'routes': [{'id': i + 1, 'top_xyz': P(*rt['path'][0]), 'bottom_xyz': P(*rt['path'][-1]), 'length_m': rt['length_m'],
                   'max_grade_deg': rt['max_grade_deg'], 'max_grade_deg_before_grading': rt['max_grade_deg_before'],
                   'points_xyz': [P(r, c) for r, c in rt['pts']] + [P(*rt['path'][-1])]} for i, rt in enumerate(routes)],
       'waterfalls_xyz': falls}
json.dump(out, open(f'{MAP}/terrain/chattooga_escarpment.json', 'w'), indent=1, allow_nan=False)
print('routes', len(routes), 'waterfalls', len(falls), 'barrier km of face px', int(barrier.sum()))

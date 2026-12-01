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
N_ROUTES, MIN_SEP_M = 5, 700          # how many ways up, and how far apart along the mountain
DROP = 20.0                           # caprock bluff height (game m)
CORE, FADE = 5, 20                    # corridor half-width / blend distance (px, 2 m each); wider fade = ravine sides
FACE_DEG = 70                         # bluff faces are capped at this slope so the drop spreads over ~7-8 m (renders cleanly)
SCRAMBLE_DEG = 36                     # the hidden scramble up the deepest cove
MAX_GRADE = np.tan(np.radians(28))    # corridor grade cap
WALK_DEG = 50                         # Godot walker floor_max_angle (build chat)
H0 = np.load(f'{WORK}/carved.npy').astype('float64')
water = np.load(f'{WORK}/water.npy')
GH, GW = H0.shape
K = float(np.load(f'{WORK}/game_h.npy').max()) / 218.77          # height scale vs v1 (thresholds were tuned on v1)

Hs = ndimage.gaussian_filter(H0, 2)
gy, gx = np.gradient(Hs, S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))

# ---------- plateau top and the main brow line ----------
flat = (slope < 12) & (H0 > 90 * K)
flat = ndimage.binary_closing(flat, iterations=4)
lab, n = ndimage.label(flat)
plateau = lab == (1 + np.argmax(ndimage.sum(flat, lab, range(1, n + 1))))
plateau = ndimage.binary_fill_holes(plateau)
brow_col = np.array([np.nonzero(row)[0].max() if row.any() else 0 for row in plateau])
brow_col = ndimage.median_filter(brow_col, 41)
cols = np.arange(GW)[None, :]
# caprock (PM brief Nov 30: Lookout needs real bluffs along its front): the bluff is the edge of the sandstone caprock,
# which sits at nearly one elevation along the mountain. Everything near the front at or above that level (spurs
# included) is caprock; the bluff then follows that contour around spurs, coves and the front alike.
CAP_BELOW = 22.0
_front = (cols >= brow_col[:, None] - int(400 / S)) & (cols <= brow_col[:, None])
_top = np.array([np.percentile(H0[r][plateau[r] & _front[r]], 70) if (plateau[r] & _front[r]).sum() > 20 else np.nan for r in range(GH)])
_top = np.where(np.isnan(_top), np.nanmedian(_top), _top)
cap_level = ndimage.gaussian_filter1d(ndimage.median_filter(_top, 61), 30) - CAP_BELOW
cap = (H0 >= cap_level[:, None]) & (cols < brow_col[:, None] + int(900 / S))
labc, nc = ndimage.label(cap)
keepc = np.unique(labc[plateau & cap]); keepc = keepc[keepc > 0]
plateau = ndimage.binary_fill_holes(plateau | np.isin(labc, keepc))
brow_col = np.array([np.nonzero(row)[0].max() if row.any() else 0 for row in plateau])
brow_col = ndimage.median_filter(brow_col, 41)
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
for r in range(int(700 / S), int(4900 / S), 10):                 # inside the playable north/south edges
    for off in (220, 300, 400):                                # start 0.45-0.8 km out on the valley floor
        c = int(brow_col[r] + off)
        if c >= GW - 60 or H0[r, c] > 70 * K: continue
        cands.append((cum[r // D, c // D] / off, r, c))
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
# fill long gaps: restrict the climb search to the gap's stretch of rim
GAP_M = 1800
tops = [700 / S] + [int(x['path'][0, 0]) for x in routes] + [4900 / S]
for a, b in zip(tops[:-1], tops[1:]):
    if (b - a) * S <= GAP_M: continue
    lo, hi = int(a + 600 / S), int(b - 600 / S)
    srcm = edge_src.copy(); srcm[:lo] = False; srcm[hi:] = False
    sp = np.argwhere(srcm[::D, ::D])
    if not len(sp): continue
    m3 = MCP_Geometric(cs); cum3, _ = m3.find_costs([tuple(p) for p in sp])
    best = None
    for r in range(lo, hi, 10):
        for off in (220, 300, 400):
            c = int(brow_col[r] + off)
            if c >= GW - 60 or H0[r, c] > 70 * K: continue
            v = cum3[r // D, c // D] / off
            if best is None or v < best[0]: best = (v, r, c)
    if best:
        p = np.array(m3.traceback((best[1] // D, best[2] // D))) * D
        mg, L = grade_stats(p)
        routes.append({'path': p, 'max_grade_deg_before': round(mg, 1), 'length_m': round(L, 0), 'gap_fill': True})
routes.sort(key=lambda x: x['path'][0, 0])
# hidden scramble (gamify, Nov 29): the walled cove at the build chat's (1950, 3610) was a dead-end box canyon, so its
# head gets one steep, narrow way up onto the plateau: the hidden 5th way up.
SCRAMBLES_XZ = [(1950.0, 3610.0)]
for sx, sz in SCRAMBLES_XZ:
    hr, hc = int(sz / S), int(sx / S)
    win = (slice(max(0, hr - 160), hr + 161), slice(max(0, hc - 160), hc + 200))
    sub_cost = (1 + (slope[win] / 18.0) ** 3); sub_cost[water[win]] += 30
    dist_h = np.hypot(*(np.indices(sub_cost.shape) - np.array([hr - win[0].start, hc - win[1].start])[:, None, None])) * S
    Hw = H0[win]; top_h = np.percentile(Hw[dist_h < 300], 97)
    srcs = np.argwhere((Hw > top_h - 4) & (dist_h < 220))                 # plateau top around the cove head
    flo = np.where((dist_h > 120) & (dist_h < 320) & (Hw < top_h - 40), Hw, np.inf)
    if not len(srcs) or not np.isfinite(flo).any(): continue
    m4 = MCP_Geometric(sub_cost); m4.find_costs([tuple(x) for x in srcs[::3]])
    tr_, tc_ = np.unravel_index(np.argmin(flo), flo.shape)                # the cove floor below the head
    pth = np.array(m4.traceback((tr_, tc_))) + np.array([win[0].start, win[1].start])
    mg, L = grade_stats(pth)
    routes.append({'path': pth, 'max_grade_deg_before': round(mg, 1), 'length_m': round(L, 0), 'scramble': True})
    print('hidden scramble at', (sx, sz), 'top', (int(pth[0, 1] * S), int(pth[0, 0] * S)), 'bottom', (int(pth[-1, 1] * S), int(pth[-1, 0] * S)), 'length', L)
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
    scr = rt.get('scramble', False)
    core, fade = (2, 8) if scr else (CORE, FADE)
    # cap the grade: a few relaxation passes up and down the path
    for _ in range(400):
        dh = np.diff(h); lim = (np.tan(np.radians(SCRAMBLE_DEG)) if scr else MAX_GRADE) * S
        over = np.abs(dh) > lim
        if not over.any(): break
        adj = np.clip(dh, -lim, lim) - dh
        h[1:] += adj * 0.5; h[:-1] -= adj * 0.5
    m = np.zeros((GH, GW), bool); m[ri, ci] = True
    d, (nr, nc) = ndimage.distance_transform_edt(~m, return_indices=True)
    prof = np.zeros((GH, GW)); prof[ri, ci] = h
    w = np.clip(1 - (d - core) / fade, 0, 1); w = w * w * (3 - 2 * w)      # smoothstep: sloped ravine sides
    sel = w > 0
    H[sel] = H[sel] * (1 - w[sel]) + prof[nr, nc][sel] * w[sel]
    corr |= d <= core + fade
    pts = np.column_stack([ri, ci])[::10]
    rt['pts'] = pts; rt['h'] = h
    rt['max_grade_deg'] = round(float(np.degrees(np.arctan(np.abs(np.diff(h)).max() / S))), 1)

# ---------- the bluff: drop the caprock edge everywhere except the corridors ----------
dp, (pr_, pc_) = ndimage.distance_transform_edt(~plateau, return_indices=True)
hb = ndimage.gaussian_filter(H0[pr_, pc_], 8)                  # local brow height (nearest plateau, smoothed)
u = hb - H0                                                     # depth below the brow
rimdrop = hb - ndimage.minimum_filter(H0, size=41)              # does the ground fall hard beyond here?
face = (~plateau) & (dp * S < 220) & (cols >= brow_col[:, None] - int(600 / S))   # the caprock edge along the front, spurs and coves (not deep plateau canyons)
U0, HOLD, TAPER = 1.5, 25.0 * K, 70.0 * K                               # cliff starts 1.5 m below the brow
taper = np.clip(1 - (u - U0 - HOLD) / TAPER, 0, 1); taper = taper * taper * (3 - 2 * taper) * np.clip((u - U0) / 1.5, 0, 1)   # smoothstep: no kink line on the slope (PM Nov 30 terracing)
dc = ndimage.distance_transform_edt(~corr) * S
keep_corr = np.clip(dc / 50.0, 0, 1); keep_corr = keep_corr * keep_corr * (3 - 2 * keep_corr)   # bluff eases out over 50 m into a corridor
# soft outer edge: the drop fades out over the last ~80 m of the face zone (a hard edge left a trench + reverse wall)
face_w = np.clip(ndimage.gaussian_filter(face.astype('float64'), 12) * 2, 0, 1) * (~plateau) * np.clip((220 - dp * S) / 80.0, 0, 1)
shift = DROP * taper * keep_corr * face_w
newH = H - shift
band = face & (shift > 0.5)
barrier = band & (shift > DROP * 0.5)
H = newH

# ---------- check + plug: valley and plateau must connect only through the corridors ----------
cols_ = cols
import bounds as B
inside = B.mask(H0, np.load(f'{WORK}/gbrow.npy'), np.load(f'{WORK}/gcrest.npy'), S)
inside = ndimage.binary_erosion(inside, iterations=3)          # the edge walls sit just inside the line
valley_seed = (H < 30 * K) & (cols_ > brow_col[:, None] + 300) & inside
def walkable(Z):
    gy2, gx2 = np.gradient(Z, S); return np.degrees(np.arctan(np.hypot(gx2, gy2))) <= WALK_DEG
def connected(w):
    lab, _ = ndimage.label(w)
    pv = set(np.unique(lab[plateau & w])) - {0}; vv = set(np.unique(lab[valley_seed & w])) - {0}
    return bool(pv & vv)
from skimage.graph import MCP_Geometric as _MCP
corr_wide = ndimage.binary_dilation(corr, iterations=28)
plugs = np.zeros((GH, GW), bool)
seen_exits = {}
natural = []
# spread every bluff face to FACE_DEG: fill the foot of any steeper drop (cone dilation). Done inside the plug loop so
# the leak check always sees the final faces.
_k = np.tan(np.radians(FACE_DEG)) * S
_st = -_k * np.array([[1.4142, 1, 1.4142], [1, 0, 1], [1.4142, 1, 1.4142]])
def face_cap(Z):
    for _ in range(14):
        Zn = np.maximum(Z, ndimage.grey_dilation(Z, structure=_st))
        if np.abs(Zn - Z).max() < 0.01: return Zn
        Z = Zn
    return Z
for it in range(30):
    H = face_cap(H)
    wk = walkable(H) & ~corr_wide & inside
    if not connected(wk): break
    m2 = _MCP(np.where(wk, 1.0, -1), fully_connected=False)
    labw, _ = ndimage.label(wk)
    shared = (set(np.unique(labw[plateau & wk])) & set(np.unique(labw[valley_seed & wk]))) - {0}
    srcp = np.argwhere(plateau & wk & np.isin(labw, list(shared)))
    c2, _ = m2.find_costs([tuple(p) for p in srcp[::max(1, len(srcp) // 400)]])
    tg = np.argwhere(valley_seed & wk & np.isfinite(c2) & np.isin(labw, list(shared)))
    if not len(tg): break
    exits = []
    for t in tg[:: max(1, len(tg) // 60)]:
        pth = np.array(m2.traceback(tuple(t))); inpl = plateau[pth[:, 0], pth[:, 1]]
        q = pth[len(inpl) - 1 - np.argmax(inpl[::-1])]
        if all(np.hypot(*(q - e)) > 30 for e in exits): exits.append(q)
    # a leak that survives plugging twice is a natural gentle spur: keep it as a way up
    keep, ledges = [], []
    for q in exits:
        key = (int(q[0]) // 25, int(q[1]) // 25)
        seen_exits[key] = seen_exits.get(key, 0) + 1
        t0 = tg[np.argmin(np.hypot(*(tg - q).T))]
        pth = np.array(m2.traceback(tuple(t0)))                 # valley -> plateau
        if seen_exits[key] >= 5:                                 # truly uncuttable: keep as a natural way up
            natural.append(pth)
            m = np.zeros((GH, GW), bool); m[pth[:, 0], pth[:, 1]] = True
            corr_wide |= ndimage.binary_dilation(m, iterations=CORE + FADE + 6)
        elif seen_exits[key] >= 2:                               # creeping up a hollow: cut a ledge at its steepest point
            hp = H[pth[:, 0], pth[:, 1]]; off = (~plateau[pth[:, 0], pth[:, 1]]) & ~corr_wide[pth[:, 0], pth[:, 1]]
            dh = np.r_[hp[10:] - hp[:-10], np.zeros(10)] * off
            k = int(np.argmax(dh)); ledges.append((tuple(pth[k]), float(hp[min(k + 10, len(hp) - 1)])))
        else: keep.append(q)
    exits = keep
    for (lr, lc), lh in ledges:
        rr0, rr1 = max(0, lr - 40), min(GH, lr + 41); cc0, cc1 = max(0, lc - 40), min(GW, lc + 41)
        yy, xx = np.ogrid[rr0:rr1, cc0:cc1]
        disk = ((yy - lr) ** 2 + (xx - lc) ** 2) <= 40 ** 2
        sub = H[rr0:rr1, cc0:cc1]
        low = disk & (sub < lh - 0.5) & ~corr_wide[rr0:rr1, cc0:cc1]
        sub[low] = np.minimum(sub[low], H0[rr0:rr1, cc0:cc1][low] - DROP)
        barrier[rr0:rr1, cc0:cc1] |= low
    em = np.zeros((GH, GW), bool)
    for q in exits: em[q[0], q[1]] = True
    plugs |= ndimage.distance_transform_edt(~em) * S < 70
    plug_zone = plugs & ~plateau & ~corr_wide & (u > U0)
    extra = DROP * np.clip(1 - (u - U0 - HOLD) / TAPER, 0, 1) * plug_zone
    H = np.minimum(H, H0 - extra)
    barrier |= plug_zone & (extra > DROP * 0.5)
    print('plug pass', it + 1, 'leaks plugged', len(exits), [(int(e[1] * S), int(e[0] * S)) for e in exits][:6])
H = face_cap(H)
gy3, gx3 = np.gradient(H, S); print('max slope after face cap', round(float(np.degrees(np.arctan(np.hypot(gx3, gy3).max()))), 1))
# thin slivers (< ~18 m wide) left standing between bluff cuts read as fins/pillars: knock them down one at a time,
# keeping each change only if the escarpment stays sealed
fin_zone = ndimage.binary_dilation(face | barrier, iterations=int(40 / S)) & ~ndimage.binary_erosion(plateau, iterations=int(30 / S))
Hop = ndimage.grey_opening(H, size=(9, 9))
finm = fin_zone & (H - Hop > 6)
labf, nfin = ndimage.label(ndimage.binary_dilation(finm, iterations=2))
if nfin:
    tall = ndimage.maximum(np.where(finm, H - Hop, 0), labf, range(1, nfin + 1))
    kept = 0
    for k in np.argsort(tall)[::-1][:60]:
        if tall[k] < 8: break
        m = labf == (k + 1)
        Ht = H.copy(); Ht[m] = np.minimum(H[m], Hop[m] + 1.5); Ht = face_cap(Ht)
        if not connected(walkable(Ht) & ~corr_wide & inside):
            H = Ht; kept += 1
    print('fins found', nfin, '| knocked down', kept)
# narrow slots (< ~18 m wide, > 8 m deep) where the bluff wrapped into small gullies: fill them one at a time, sealed-checked
keep_ch = ndimage.binary_dilation(water, iterations=3) | ndimage.binary_dilation(corr, iterations=2)
Hcl = ndimage.grey_closing(H, size=(9, 9))
slm = fin_zone & ~keep_ch & (Hcl - H > 8)
labs, nsl = ndimage.label(ndimage.binary_dilation(slm, iterations=2) & ~keep_ch)
if nsl:
    deep = ndimage.maximum(np.where(slm, Hcl - H, 0), labs, range(1, nsl + 1))
    sz = ndimage.sum(slm, labs, range(1, nsl + 1))
    filled = 0
    for k in np.argsort(deep * np.sqrt(sz))[::-1][:120]:
        if deep[k] < 8: continue
        m = labs == (k + 1)
        Ht = H.copy(); Ht[m] = np.maximum(H[m], Hcl[m] - 1.5); Ht = face_cap(Ht)
        if not connected(walkable(Ht) & ~corr_wide & inside):
            H = Ht; filled += 1
    print('slots found', nsl, '| filled', filled)
# terraced banding (PM Nov 30): the bluff drop + 70 deg face cap left sharp crease lines running parallel to the bluff
# down the slope below it. Soften the edit (not the faces, ways up or creeks) and keep it only if the seal holds.
import gc; gc.collect()
_zone = fin_zone & ~plateau & ~keep_ch & ~ndimage.binary_dilation(corr, iterations=2)
_bb = ndimage.find_objects(_zone.astype(np.uint8))[0]
_bb = (slice(max(0, _bb[0].start - 20), _bb[0].stop + 20), slice(max(0, _bb[1].start - 20), _bb[1].stop + 20))
_Hb, _H0b = H[_bb].astype('float32'), H0[_bb].astype('float32')
gy4, gx4 = np.gradient(_Hb, S)
_zb = _zone[_bb] & ~ndimage.binary_dilation(np.degrees(np.arctan(np.hypot(gx4, gy4))) > 48, iterations=3); del gy4, gx4
_w = (ndimage.gaussian_filter(_zb.astype('float32'), 3) * _zb)
for _sig in (6, 4):
    Ht = H.copy()
    Ht[_bb] = np.where(_zb, _Hb * (1 - _w) + (_H0b + ndimage.gaussian_filter(_Hb - _H0b, _sig)) * _w, _Hb)
    Ht = face_cap(Ht)
    if not connected(walkable(Ht) & ~corr_wide & inside):
        print('crease smoothing sigma', _sig, 'px changed', int((np.abs(Ht - H) > 0.1).sum())); H = Ht; break
    del Ht; gc.collect()
else: print('crease smoothing skipped (would open a leak)')
ok_with = connected(walkable(H) & inside)
ok_without = connected(walkable(H) & ~corr_wide & inside)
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
for pth in natural:
    # keep the longest single traced path of the hollow as the route line, top first
    pp = pth
    pp = pp[::-1] if H[tuple(pp[0])] < H[tuple(pp[-1])] else pp
    mg, L = grade_stats(pp)
    routes.append({'path': pp, 'pts': pp[::10], 'length_m': round(L, 0), 'max_grade_deg': round(mg, 1), 'max_grade_deg_before': round(mg, 1), 'natural': True})
routes.sort(key=lambda x: x['path'][0, 0])
out = {'coord_note': 'Godot units: X east, Z south, Y up; origin at map top-left; meters',
       'bluff_height_m': DROP, 'corridor_width_m': 2 * CORE * S, 'corridor_max_grade_deg': round(float(np.degrees(np.arctan(MAX_GRADE))), 1),
       'check': {'plateau_reachable_via_corridors': ok_with, 'plateau_reachable_without_corridors': ok_without},
       'routes': [{'id': i + 1, 'top_xyz': P(*rt['path'][0]), 'bottom_xyz': P(*rt['path'][-1]), 'length_m': rt['length_m'],
                   'max_grade_deg': rt['max_grade_deg'], 'max_grade_deg_before_grading': rt['max_grade_deg_before'],
                   'kind': 'natural spur (ungraded)' if rt.get('natural') else ('hidden scramble (narrow, steep, at a cove head)' if rt.get('scramble') else 'graded ramp'),
                   'points_xyz': [P(r, c) for r, c in rt['pts']] + [P(*rt['path'][-1])]} for i, rt in enumerate(routes)],
       'waterfalls_xyz': falls}
json.dump(out, open(f'{MAP}/terrain/chattooga_escarpment.json', 'w'), indent=1, allow_nan=False)
poly = B.polygon(H0, np.load(f'{WORK}/gbrow.npy'), np.load(f'{WORK}/gcrest.npy'), S)
json.dump({'coord_note': 'Godot X east, Z south, meters, origin at map top-left',
           'playable_polygon_xz': [[round(x, 1), round(z, 1)] for x, z in poly],
           'edges': {'west': f'x = {B.WEST_X:.0f} m: plateau canyon rims (Middle and East Fork Little River); dense hemlock-white pine forest where there is no canyon',
                     'east': f'{B.EAST_PAST_CREST:.0f} m down the far (east) side of Taylor\'s crest: walk the crest and look out, but not down the far side',
                     'south': f'z = {B.SOUTH_Z_PLATEAU:.0f} m on the plateau (Laurel Creek gorge), stepping to z = {B.SOUTH_Z_VALLEY:.0f} m in the valley where Taylor\'s Ridge ends',
                     'north': f'z = {B.NORTH_Z:.0f} m: no strong natural line; let the backdrop carry the view (frame as thick cold forest / bottomland)'},
           'dlc_gap_note': 'A sealed future pass through Taylor\'s Ridge can be placed at any low point on its crest line (see chattooga_bounds_mask.png east edge).'},
          open(f'{MAP}/terrain/chattooga_bounds.json', 'w'), indent=1)
Image.fromarray(inside.astype('uint8') * 255).save(f'{MAP}/terrain/chattooga_bounds_mask.png')
np.save(f'{WORK}/inside.npy', inside)
print('routes', [(int(r['path'][0,0]*S), r.get('natural', False)) for r in routes], 'waterfalls', len(falls), 'barrier km of face px', int(barrier.sum()))

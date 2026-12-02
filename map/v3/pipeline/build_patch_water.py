"""Map v3 test patch, step 2: water (map data, Dec 1, 2026). DO NOT PULL.
One drainage from the Beech Heart through the swamp to the sea:
  - the meltwater spine river (the compass; colours by region are art's), routed down the heart's east valley,
    across the swamp and out through the coast to the sea
  - creeks derived from the terrain itself (filled, routed, traced), smoothed and meandered like v2
  - the waking spring: a blue pool 4 m deep with its run to the sea
  - the swamp: pools in its low parts, cane-fringed sloughs, dry hammocks; two sand-ridge causeways and a ford
  - the sea: level 0, real sea floor
Writes v2-format layers under map/v3/: terrain (carved height), water (streams, surface, depth, pools, springs, sea).
Usage: python build_patch_water.py <map_dir>"""
import sys, os, json
import numpy as np
from scipy import ndimage
from skimage.morphology import reconstruction
from skimage.graph import MCP_Geometric
from skimage.draw import line as draw_line
from PIL import Image
import OpenEXR

MAP = sys.argv[1]; WORK = f'{MAP}/work/v3'; OUT = f'{MAP}/v3'
meta = json.load(open(f'{WORK}/patch_meta.json')); S = meta['grid_m']; Z0 = meta['z0']
H = np.load(f'{WORK}/patch_h.npy').astype('float64'); sea = np.load(f'{WORK}/patch_sea.npy')
w_heart, w_swamp, w_coast, w_shore = np.load(f'{WORK}/patch_w.npy').astype('float64')
NZ, NX = H.shape
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def xz(r, c): return [round(float(c) * S, 1), round(float(r) * S + Z0, 1)]
swamp_m = (w_swamp > 0.5) & ~sea
coast_m = ((w_coast + w_shore) > 0.5) & ~sea

# ---------- swamp shaping: lower a little, keep hammocks ----------
Hs_ = ndimage.gaussian_filter(H, 25)
H = np.where(swamp_m, H - 0.6 * smoothstep(-0.5, 1.0, Hs_ - H + 0.3) * w_swamp, H)

# ---------- v1: break up the swamp's north edge: dry fingers reaching in from the heart, and islands ----------
def fbm2(scale_m, seed):
    r = np.random.default_rng(seed); n = r.standard_normal((NZ // 8 + 2, NX // 8 + 2))
    n = ndimage.gaussian_filter(n, max(scale_m / (S * 8) / 3, 0.8)); n = ndimage.zoom(n, 8, order=1)[:NZ, :NX]; return n / n.std()
dh = ndimage.distance_transform_edt(~(w_heart > 0.5)) * S
lobes = np.clip(fbm2(380, 41) + 0.55, 0, None) * smoothstep(600, 40, dh) + 0.8 * np.clip(fbm2(160, 42) - 1.0, 0, None)
H = np.where(swamp_m, H + 1.9 * lobes + 1.3 * np.clip(fbm2(230, 43) - 0.45, 0, None), H)   # dry fingers at the edge + hammock islands everywhere

# ---------- spine river: least-cost route from the heart's NE valley to the sea ----------
K = 4                                                               # route on an 8 m grid
Hk = ndimage.zoom(ndimage.gaussian_filter(H, 3), 1 / K, order=1)
cost = 1 + np.clip(Hk - ndimage.minimum_filter(Hk, 151), 0, None) ** 1.6 + 0.02 * Hk
start = (0, int(7300 / S / K))
mcp = MCP_Geometric(cost); acc_cost, _ = mcp.find_costs([start])
seak = ndimage.zoom(sea.astype(float), 1 / K, order=0) > 0.5
shore_band = seak & ndimage.binary_dilation(~seak, iterations=2)          # sea cells touching land
cols = np.arange(seak.shape[1])[None, :].repeat(seak.shape[0], 0)
pick = np.where(shore_band & (cols * S * K > 5200) & (cols * S * K < 7200), acc_cost, np.inf)
end = np.unravel_index(np.argmin(pick), pick.shape)
spine_k = np.array(mcp.traceback(end), float)
spine = spine_k * K + K / 2
print('spine river: entry', xz(*spine[0]), 'mouth', xz(*spine[-1]), 'length km', round(len(spine) * S * K / 1000 * 1.1, 1))

# ---------- spring and its run ----------
sr, sc = int((meta['spring_xz'][1] - Z0) / S), int(meta['spring_xz'][0] / S)
# the run goes straight down to the nearest beach (the shell beach of chapter 3); the carve cuts it through the dunes
seafull = sea
sea_r = np.argwhere(seafull[:, max(sc - 150, 0):sc + 150]); sea_r[:, 1] += max(sc - 150, 0)
tgt = sea_r[np.argmin(np.hypot(sea_r[:, 0] - sr, sea_r[:, 1] - sc))]
n_ = int(np.hypot(tgt[0] - sr, tgt[1] - sc)) + 1
spring_run = np.column_stack([np.linspace(sr, tgt[0] + 6, n_), np.linspace(sc, tgt[1], n_)])
# ---------- derived creeks: fill, route, accumulate, trace (8 m) ----------
Hf_in = Hk.copy(); seed = np.where(seak, Hk, Hk.max() + 50); seed[[0, -1], :] = Hk[[0, -1], :]; seed[:, [0, -1]] = Hk[:, [0, -1]]
seed = np.minimum(seed, Hk.max() + 50)
filled = reconstruction(np.maximum(seed, Hk), Hk, method='erosion')
nb = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
def lower_nb(A):
    m = np.zeros(A.shape, bool)
    for dr, dc in nb: m |= np.roll(np.roll(A, dr, 0), dc, 1) < A - 1e-6
    return m
haslow = lower_nb(filled) | seak
haslow[[0, -1], :] = True; haslow[:, [0, -1]] = True
dflat = ndimage.distance_transform_edt(~haslow)
Fe = filled + 1e-3 * dflat                                              # resolve flats toward their outlets
best = np.full(Fe.shape, np.inf); rcv = np.full(Fe.shape + (2,), -1, int)
ri, ci = np.indices(Fe.shape)
for dr, dc in nb:
    nr, nc = np.clip(ri + dr, 0, Fe.shape[0] - 1), np.clip(ci + dc, 0, Fe.shape[1] - 1)
    drop = (Fe - Fe[nr, nc]) / (np.hypot(dr, dc))
    better = drop > 0
    cand = np.where(better, -drop, np.inf)
    upd = cand < best; best[upd] = cand[upd]; rcv[upd, 0] = nr[upd]; rcv[upd, 1] = nc[upd]
order = np.argsort(-Fe, axis=None)
acc = np.ones(Fe.size); rflat = rcv.reshape(-1, 2); W_ = Fe.shape[1]
ridx = np.where(rflat[:, 0] >= 0, rflat[:, 0] * W_ + rflat[:, 1], -1)
for i in order:
    j = ridx[i]
    if j >= 0: acc[j] += acc[i]
acc = acc.reshape(Fe.shape) * (S * K) ** 2 / 1e6                        # km²
# heart inflow from the north: the heart continues beyond the patch, so its creeks arrive with water
A_MIN = 0.35
swk = ndimage.zoom(swamp_m.astype(float), 1 / K, order=0) > 0.5
chan = ((acc >= A_MIN) | (swk & (acc >= 0.08))) & ~seak
heads = chan & ~ndimage.convolve(chan.astype(int), np.ones((3, 3)), mode='constant').astype(bool) if False else None
up = np.zeros(Fe.shape, int)
for i in np.flatnonzero(chan):
    j = ridx[i]
    if j >= 0 and chan.flat[j]: up.flat[j] += 1
heads = np.flatnonzero(chan & (up.reshape(Fe.shape) == 0))
seen = np.zeros(Fe.size, bool); creeks = []
for h in heads[np.argsort(-Fe.flat[heads])]:
    path = [h]; i = h
    while True:
        j = ridx[i]
        if j < 0 or seak.flat[j]: path.append(j) if j >= 0 else None; break
        path.append(j)
        if seen[j]: break
        seen[j] = True; i = j
    seen[h] = True
    if len(path) >= 6: creeks.append(np.array([divmod(p, W_) for p in path], float) * K + K / 2)
print('derived creeks', len(creeks))

# ---------- smoothing + meander (as v2) ----------
def chaikin(xy, it=3):
    for _ in range(it):
        if len(xy) < 3: break
        q = 0.75 * xy[:-1] + 0.25 * xy[1:]; r_ = 0.25 * xy[:-1] + 0.75 * xy[1:]
        xy = np.vstack([xy[:1], np.column_stack([q, r_]).reshape(-1, 2), xy[-1:]])
    return xy
def densify(xy, step):
    seg = np.hypot(*np.diff(xy, axis=0).T); t = np.concatenate([[0], np.cumsum(seg)])
    if t[-1] < step: return xy
    tt = np.append(np.arange(0, t[-1], step), t[-1]); return np.column_stack([np.interp(tt, t, xy[:, 0]), np.interp(tt, t, xy[:, 1])])
_mr = np.random.default_rng(29)
def meander(xy, amp_m, L_m):
    if len(xy) < 4: return xy
    arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]) * S
    if arc[-1] < 60: return xy
    tg = np.gradient(xy, axis=0); tg /= np.maximum(np.hypot(*tg.T), 1e-6)[:, None]
    ph = _mr.uniform(0, 6.28, 3); jit = _mr.uniform(0.8, 1.25)
    off = amp_m * (np.sin(2 * np.pi * arc / (L_m * jit) + ph[0]) + 0.45 * np.sin(2 * np.pi * arc / (0.55 * L_m) + ph[1])) / 1.2
    off *= np.clip(arc / 30, 0, 1) * np.clip((arc[-1] - arc) / 30, 0, 1)
    return xy + np.column_stack([-tg[:, 1], tg[:, 0]]) * (off / S)[:, None]
def shape(xy, amp, L): return chaikin(meander(densify(chaikin(densify(xy, 6), 3), 2), amp, L), 1)

CLS = {1: (2.6, 0.9), 2: (3.4, 1.1), 3: (4.6, 1.3), 4: (6.5, 1.6), 5: (9.0, 2.1), 6: (13.0, 2.8)}
FRAC = {1: 0.5, 2: 0.5, 3: 0.55, 4: 0.6, 5: 0.65, 6: 0.65}
MEAN = {1: (3.0, 35), 2: (3.5, 45), 3: (6.0, 70), 4: (8.0, 100), 5: (12.0, 140), 6: (38.0, 260)}
streams = []
def add(xy, order, name, kind, bends=None):
    o = order; w, d = CLS[o]
    xy = shape(xy, *(bends or MEAN[o]))
    streams.append({'name': name, 'kind': kind, 'order': o, 'width_m': w, 'depth_m': d, 'rc': xy})
spine_s = np.column_stack([ndimage.uniform_filter1d(spine[:, 0], 41, mode='nearest'), ndimage.uniform_filter1d(spine[:, 1], 41, mode='nearest')]); spine_s[0] = spine[0]; spine_s[-1] = spine[-1]
add(spine_s, 6, 'the meltwater river (spine)', 'river')
add(spring_run, 2, 'Waking Spring Run', 'spring_run', bends=(22.0, 170))
def end_in_swamp(cr):
    inside = np.array([swamp_m[min(int(r), NZ - 1), min(int(c), NX - 1)] for r, c in cr])
    if not inside.any(): return cr
    k = int(np.argmax(inside)); k2 = min(len(cr), k + int(60 / (S * K)) + 1)   # creeks spread into the marsh ~60 m after they reach it
    return cr[:k2]
creeks = [end_in_swamp(cr) for cr in creeks]
creeks = [cr for cr in creeks if len(cr) >= 4]
for cr in creeks:
    a = acc[int(min(cr[-1][0], Fe.shape[0] * K - 1)) // K, int(min(cr[-1][1], Fe.shape[1] * K - 1)) // K]
    rr, cc_ = int(cr[len(cr) // 2][0]), int(cr[len(cr) // 2][1])
    o = 1 if a < 1.0 else 2 if a < 3 else 3 if a < 8 else 4
    if swamp_m[min(rr, NZ - 1), min(cc_, NX - 1)]: o = max(o, 3)             # swamp sloughs run wider
    add(cr, o, None, 'slough' if swamp_m[min(rr, NZ - 1), min(cc_, NX - 1)] else 'creek')

# ---------- carve (as v2: flat bed, full-height banks, never-rising bed) ----------
gy0, gx0 = np.gradient(H, S)
no_cut = ndimage.binary_dilation(np.degrees(np.arctan(np.hypot(gx0, gy0))) > 48, iterations=8)   # cliffs: creeks fall over them as waterfalls, never cut a ramp
bedline = np.full((NZ, NX), np.inf); halfw = np.zeros((NZ, NX)); depth = np.zeros((NZ, NX)); cl = np.zeros((NZ, NX), bool)
Hc = ndimage.minimum_filter(H, size=3)
for s in streams:
    xy = s['rc']; seg = np.hypot(*np.diff(xy, axis=0).T); t = np.concatenate([[0], np.cumsum(seg)])
    tt = np.arange(0, t[-1], 0.7); r = np.clip(np.interp(tt, t, xy[:, 0]), 0, NZ - 1); c = np.clip(np.interp(tt, t, xy[:, 1]), 0, NX - 1)
    ri_, ci_ = r.round().astype(int), c.round().astype(int)
    loc = Hc[ri_, ci_]; bed = np.minimum.accumulate(loc)                      # routes run downhill by construction
    s['bed'] = bed; s['ri'] = ri_; s['ci'] = ci_
    better = bed < bedline[ri_, ci_]
    bedline[ri_[better], ci_[better]] = bed[better]
    halfw[ri_, ci_] = np.maximum(halfw[ri_, ci_], s['width_m'] / 2); depth[ri_, ci_] = np.maximum(depth[ri_, ci_], s['depth_m']); cl[ri_, ci_] = True
dd, (ir, ic) = ndimage.distance_transform_edt(~cl, return_indices=True)
hw = halfw[ir, ic]; tn = dd * S / np.maximum(hw, 0.5); dp = depth[ir, ic]; b = bedline[ir, ic]
u = np.clip((tn - 0.55) / 0.5, 0, 1)
target = b - dp + (dp + 0.25) * u * u * (3 - 2 * u) + np.clip(tn - 1.05, 0, None) * hw * 0.5
H = np.where((tn < 4) & np.isfinite(b) & ~sea & ~no_cut, np.minimum(H, target), H)
chan_px = tn <= 1.2

# ---------- the waking spring: a blue pool, 4 m deep, 22 m across the rim ----------
rr_, cc2 = np.ogrid[:NZ, :NX]; dsp = np.hypot(rr_ - sr, cc2 - sc) * S
rim = float(np.percentile(H[(dsp > 20) & (dsp < 30)], 30))
bowl = rim - 0.6 - 3.6 * (1 - smoothstep(4, 12, dsp))
H = np.where(dsp < 13, np.minimum(H, bowl), H)
spring_y = rim - 0.35

# ---------- causeways (2 sand ridges) and the ford across the swamp ----------
def ridge(points_xz, crest_w=9.0, lift=1.4):
    global H
    xy = np.array([((z - Z0) / S, x / S) for x, z in points_xz], float); xy = shape(xy, 6, 160)
    m = np.zeros((NZ, NX), bool)
    for (r0, c0), (r1, c1) in zip(xy[:-1].astype(int), xy[1:].astype(int)):
        a, b_ = draw_line(np.clip(r0, 0, NZ - 1), np.clip(c0, 0, NX - 1), np.clip(r1, 0, NZ - 1), np.clip(c1, 0, NX - 1)); m[a, b_] = True
    dr = ndimage.distance_transform_edt(~m) * S
    base = ndimage.gaussian_filter(H, 12)
    top = base + lift
    prof = top - np.clip(dr - crest_w / 2, 0, None) * 0.35
    zone = (dr < 30) & (swamp_m | (w_swamp > 0.2))
    newH = np.where(zone, np.maximum(H, prof), H)
    crossing = zone & chan_px & (dr < crest_w)                        # where a slough crosses: a shallow wading crossing
    newH = np.where(crossing, np.maximum(newH, ndimage.maximum_filter(np.where(chan_px, -np.inf, base), 9) - 0.35), newH)
    H = newH
    return xy, m
cw_west = [(1500, 5750), (1650, 6300), (1450, 6850), (1700, 7450)]
cw_mid = [(4000, 5750), (3850, 6350), (4100, 6950), (3870, 7300), (3800, 7610)]   # v1: passes ~90 m west of the boardwalk pool
cw1, cw1m = ridge(cw_west); cw2, cw2m = ridge(cw_mid)
sp_rc = streams[0]['rc']
sp_swamp = [i for i, (r, c) in enumerate(sp_rc) if swamp_m[min(int(r), NZ - 1), min(int(c), NX - 1)]]
ford_i = sp_swamp[len(sp_swamp) // 2] if sp_swamp else len(sp_rc) // 2
ford = sp_rc[ford_i]
print('causeways at x ~1.6 and ~4.0 km; ford at', xz(*ford))

# ---------- water surfaces ----------
Hc = ndimage.minimum_filter(H, size=3)
wsurf = np.full((NZ, NX), -10.0)
cl_y = np.full((NZ, NX), -np.inf); cl_m = np.zeros((NZ, NX), bool); cl_hw = np.zeros((NZ, NX))
for s in streams:
    xy = s['rc']; seg = np.hypot(*np.diff(xy, axis=0).T); t = np.concatenate([[0], np.cumsum(seg)])
    tt = np.arange(0, t[-1], 0.7); r = np.clip(np.interp(tt, t, xy[:, 0]), 0, NZ - 1); c = np.clip(np.interp(tt, t, xy[:, 1]), 0, NX - 1)
    ri_, ci_ = r.round().astype(int), c.round().astype(int)
    bed = np.minimum.accumulate(Hc[ri_, ci_])
    y = np.maximum(bed + FRAC[s['order']] * s['depth_m'], 0.05)
    if s['order'] == 6:                                             # the ford: a riffle you can wade
        fi = np.argmin(np.hypot(r - ford[0], c - ford[1])); k = np.abs(np.arange(len(y)) - fi) < 12
        y[k] = np.minimum(y[k], bed[k] + 0.55)
    s['ri'] = ri_; s['ci'] = ci_; s['y'] = y
    keep = y > cl_y[ri_, ci_]
    cl_y[ri_[keep], ci_[keep]] = y[keep]; cl_m[ri_, ci_] = True; cl_hw[ri_, ci_] = np.maximum(cl_hw[ri_, ci_], s['width_m'] / 2)
dd, (jr, jc) = ndimage.distance_transform_edt(~cl_m, return_indices=True)
yy = cl_y[jr, jc]; reach = dd * S <= cl_hw[jr, jc] + 1.0
wsurf = np.where(reach & (yy > H + 0.02) & ~sea, yy, wsurf)
wsurf = np.where(sea, 0.0, wsurf)
wsurf = np.where((dsp < 14) & (spring_y > H + 0.02), spring_y, wsurf)
# swamp water: a local water table (the terrain smoothed over ~60 m, set just below it). Every hollow and slough below the
# table holds water, and the water's edge always meets the ground, so nothing spills. About a third of the swamp is wet.
zone = (w_swamp > 0.25) & (w_heart < 0.5) & ~chan_px & ~sea & (dsp > 40)
wz = zone.astype(float)
smooth_t = ndimage.gaussian_filter(H * wz, 30) / np.maximum(ndimage.gaussian_filter(wz, 30), 1e-3)   # smoothed over swamp ground only
Dv = smooth_t - H
_gs = np.degrees(np.arctan(np.hypot(*np.gradient(ndimage.gaussian_filter(H, 4), S))))
_flatok = (_gs < 1.5) & (w_heart < 0.06)
for _qp in range(66, 20, -3):                                    # lower the table step by step until ~30% of the swamp is wet
    q = float(np.percentile(Dv[zone], _qp))
    table = smooth_t - q
    _gt = np.hypot(*np.gradient(table, S))
    wet_sw = zone & (H < table - 0.02) & _flatok & (_gt < 0.012)   # standing water only on near-flat ground under a near-level table
    if wet_sw.sum() >= 0.30 * max(swamp_m.sum(), 1): break
wet_sw &= ndimage.binary_opening(wet_sw, iterations=1)
table = np.minimum(table, H + 1.6)                                # sloughs up to ~1.6 m deep
pool_px = wet_sw
wsurf = np.where(wet_sw, np.maximum(wsurf, table), wsurf)
lb_, npl = ndimage.label(wet_sw); szs = ndimage.sum(wet_sw, lb_, range(1, npl + 1))
pools = [{'center_xz': xz(*ndimage.center_of_mass(lb_ == i + 1)), 'area_m2': int(szs[i] * S * S)} for i in np.argsort(szs)[::-1][:40]]
print('swamp wet share', round(float(wet_sw.sum() / max(swamp_m.sum(), 1)), 2))
# the trade camp's boardwalk: on dry ground at the swamp's south edge by the middle causeway, overlooking a deep pool 40-80 m off
TC = (3990.0, 7620.0)
tr, tc_ = int((TC[1] - Z0) / S), int(TC[0] / S)
dtc = np.hypot(rr_ - tr, cc2 - tc_) * S
cand = wet_sw & (dtc > 45) & (dtc < 85) & (ndimage.distance_transform_edt(~(cw1m | cw2m)) * S > 35)
if cand.any():
    pr_, pc_ = np.unravel_index(np.argmin(np.where(cand, dtc, np.inf)), cand.shape)
else:
    pr_, pc_ = tr - int(60 / S), tc_ - int(40 / S)
dpool = np.hypot(rr_ - pr_, cc2 - pc_) * S
pool_lvl = float(wsurf[pr_, pc_]) if wsurf[pr_, pc_] > -5 else float(H[pr_, pc_]) + 0.2
basin = pool_lvl - 0.2 - 1.9 * (1 - smoothstep(6, 17, dpool))            # dark open water, ~2 m deep, ~35 m across
H = np.where(dpool < 18, np.minimum(H, basin), H)
wsurf = np.where((dpool < 18) & (H < pool_lvl - 0.02), pool_lvl, wsurf)
cwm_all = cw1m | cw2m
dcw_px, (cwr, cwc) = ndimage.distance_transform_edt(~cwm_all, return_indices=True)
def bask_side(r0, c0, rad_m, avoid_pts):
    """Basking bank on the side away from the causeways/boardwalk: a point rad+4 m out from the centre."""
    away = np.zeros(2)
    for ar, ac in avoid_pts:
        v = np.array([r0 - ar, c0 - ac], float); away += v / max(np.hypot(*v), 1e-6)
    away /= max(np.hypot(*away), 1e-6)
    br, bc = r0 + away[0] * (rad_m + 4) / S, c0 + away[1] * (rad_m + 4) / S
    return int(br), int(bc), away
near_cw = (int(cwr[pr_, pc_]), int(cwc[pr_, pc_]))
bkr, bkc, bdir = bask_side(pr_, pc_, 17, [near_cw, (tr, tc_)])
# a low sunny bank there: dry ground just above the water, sloping into it
dbk = np.hypot(rr_ - bkr, cc2 - bkc) * S
H = np.where(dbk < 7, np.maximum(H, pool_lvl + 0.25 - 0.08 * dbk), H)
wsurf = np.where((dbk < 7) & (H >= pool_lvl), -10.0, wsurf)
boardwalk_pool = {'center_xz': xz(pr_, pc_), 'water_y': round(pool_lvl, 2), 'radius_m': 17, 'max_depth_m': 2.1, 'trade_camp_xz': list(TC),
                  'bask_xyz': [round(bkc * S, 1), round(float(H[bkr, bkc]), 2), round(bkr * S + Z0, 1)], 'dist_pool_to_causeway_m': round(float(dcw_px[pr_, pc_] * S), 1),
                  'note': 'marked gator water #1: seen from the trade camp boardwalk before the player ever wades; the basking bank is on the far side, away from the causeway and the boardwalk'}
feat = json.load(open(f'{WORK}/patch_coast_features.json'))
for q in feat['sinkholes']:
    dq = np.hypot(cc2 * S - q['x'], rr_ * S + Z0 - q['z'])
    inside = dq < q['radius_m']; bottom = float(H[inside].min())
    q['bottom_y'] = round(bottom, 2)
    if bottom < 7.5:                                                    # low sinks reach the water table: a sinkhole pond
        lvl = bottom + min(2.2, q['depth_m'] * 0.4); q['pond_water_y'] = round(lvl, 2)
        wsurf = np.where(inside & (H < lvl - 0.02), lvl, wsurf)
json.dump(feat, open(f'{WORK}/patch_coast_features.json', 'w'), indent=1)
dep = np.where(wsurf > -5, np.clip(wsurf - H, 0, None), 0.0)
# marked deep water candidates (gator water): >= 1.5 m deep, >= 600 m², off the causeways and the spring
deep = (dep >= 1.5) & ~sea & (dsp > 120) & ((w_swamp + w_coast + w_shore) > 0.6)
far_cw = ndimage.distance_transform_edt(~(cw1m | cw2m)) * S > 30
deep &= far_cw
lb, nd = ndimage.label(deep); sz = ndimage.sum(deep, lb, range(1, nd + 1))
deep_all = (dep >= 1.5) & ~sea & (dsp > 120) & ((w_swamp + w_coast + w_shore) > 0.6) & ~(dpool < 30)
lb, nd = ndimage.label(deep_all); sz = ndimage.sum(deep_all, lb, range(1, nd + 1))
gator = []
for i in np.argsort(sz)[::-1]:
    if sz[i] * S * S < 600 or len(gator) >= 12: continue
    m_ = lb == i + 1; cr_, cc_ = [float(v) for v in ndimage.center_of_mass(m_)]
    rad = float(np.sqrt(sz[i] * S * S / np.pi))
    dmin = float(dcw_px[m_].min() * S)
    nr, nc = int(cwr[int(cr_), int(cc_)]), int(cwc[int(cr_), int(cc_)])
    b_r, b_c, away = bask_side(cr_, cc_, rad, [(nr, nc)])
    g = {'center_xz': xz(cr_, cc_), 'area_m2': int(sz[i] * S * S), 'max_depth_m': round(float(dep[m_].max()), 2),
         'nearest_causeway_m': round(dmin, 1), 'bask_xz': xz(b_r, b_c)}
    if dmin < 30:
        g['no_basking_bank_toward_xz'] = [round(-float(away[1]), 3), round(-float(away[0]), 3)]
        g['note'] = 'within 30 m of a causeway: no basking bank on the shore facing it; the gator basks on the far side'
    gator.append(g)

# ---------- outputs ----------
os.makedirs(f'{OUT}/terrain', exist_ok=True); os.makedirs(f'{OUT}/water', exist_ok=True)
Hf = H.astype('float32'); np.save(f'{WORK}/patch_carved.npy', Hf)
def exr(path, A):
    with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGB": np.ascontiguousarray(np.stack([A.astype('float32')] * 3, -1))}) as f: f.write(path)
exr(f'{OUT}/terrain/v3_patch_height_meters.exr', Hf)
hmin, hmax = float(Hf.min()), float(Hf.max())
Image.fromarray(np.round((Hf - hmin) / (hmax - hmin) * 65535).astype('uint16')).save(f'{OUT}/terrain/v3_patch_height_16bit.png')
exr(f'{OUT}/water/v3_water_surface_meters.exr', wsurf)
Image.fromarray(np.clip(dep * 1000, 0, 65535).astype('uint16')).save(f'{OUT}/water/v3_water_depth_mm.png')
np.save(f'{WORK}/patch_wsurf.npy', wsurf.astype('float32')); np.save(f'{WORK}/patch_chan.npy', chan_px); np.save(f'{WORK}/patch_pools.npy', pool_px)
np.save(f'{WORK}/patch_causeways.npy', cw1m | cw2m)
out_streams = []
for s in streams:
    k = np.arange(0, len(s['ri']), 4)
    out_streams.append({'name': s['name'], 'kind': s['kind'], 'order': s['order'], 'width_m': s['width_m'], 'depth_m': s['depth_m'],
                        'points_xyz': [[round(float(s['ci'][i] * S), 1), round(float(s['y'][i]), 2), round(float(s['ri'][i] * S + Z0), 1)] for i in k]})
frame = 'Godot X east, Z south, metres; v3 map frame (8 x 10 km, NW-corner origin); this test patch covers Z 2600-10000 (its first row is Z = 2600)'
json.dump({'coord_note': frame, 'streams': out_streams}, open(f'{OUT}/water/v3_streams.json', 'w'))
json.dump({'coord_note': frame, 'sea_level_y': 0.0, 'note': 'sea cells: surface 0 in v3_water_surface_meters.exr'}, open(f'{OUT}/water/v3_sea.json', 'w'), indent=1)
json.dump({'coord_note': frame, 'springs': [{'name': 'the waking spring (Juniper Springs analog)', 'center_xz': xz(sr, sc), 'water_y': round(spring_y, 2),
           'radius_m': 13, 'max_depth_m': round(float(dep[sr, sc]), 2), 'feeds': 'Waking Spring Run (to the sea)'}]}, open(f'{OUT}/water/v3_springs.json', 'w'), indent=1)
json.dump({'coord_note': frame, 'pools': pools}, open(f'{OUT}/water/v3_swamp_pools.json', 'w'), indent=1)
json.dump({'coord_note': frame, 'causeways': [[xz(r, c) for r, c in cw1[::25]], [xz(r, c) for r, c in cw2[::25]]],
           'ford_xz': xz(*ford), 'boardwalk_pool': boardwalk_pool, 'gator_water_candidates': gator}, open(f'{OUT}/water/v3_crossings_and_deep_water.json', 'w'), indent=1)
cls = {'wade': int(((dep > 0.01) & (dep <= 0.5)).sum()), 'chest': int(((dep > 0.5) & (dep <= 1.2)).sum()), 'swim': int((dep > 1.2).sum())}
json.dump({'coord_note': frame, 'depth_classes_m': {'wade': [0, 0.5], 'chest': [0.5, 1.2], 'swim': [1.2, 99]}, 'px': cls}, open(f'{OUT}/water/v3_water_depth.json', 'w'), indent=1)
print('streams', len(streams), '| pools', len(pools), 'ha', round(sum(p['area_m2'] for p in pools) / 1e4, 1), '| gator water', len(gator),
      '| spring depth m', round(float(dep[sr, sc]), 2), '| depth px', cls)

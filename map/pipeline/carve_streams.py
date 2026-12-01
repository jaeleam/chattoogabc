"""Make every stream channel continuous (PM Nov 30: channels weren't dug all the way). Walks each stream in
water/chattooga_streams.json downstream, takes the channel bed under it, forces it to never rise (a running minimum),
and cuts the terrain down to that bed inside the channel, so the water always sits in a dug channel.
Skips the bluff zone (creeks fall off the caprock as waterfalls there) and restarts the profile below it.
Runs after build_crater.py and before fix_water_heights.py. Rewrites WORK/carved.npy and the carved terrain files.
Usage: python carve_streams.py <map_dir>"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import WORK
import numpy as np
from scipy import ndimage
from PIL import Image
import OpenEXR
import mapxform as M

MAP = sys.argv[1]; S = M.SPACING
H = np.load(f'{WORK}/carved.npy').astype('float64'); GH, GW = H.shape
barrier = np.load(f'{WORK}/escarpment_barrier.npy'); corr = np.load(f'{WORK}/escarpment_corridors.npy')
no_cut = ndimage.binary_dilation(barrier, iterations=6)
streams = json.load(open(f'{MAP}/water/chattooga_streams.json'))['streams']
bedline = np.full((GH, GW), np.inf); halfw = np.zeros((GH, GW)); depth = np.zeros((GH, GW)); cl = np.zeros((GH, GW), bool)
cuts = []
for s in streams:
    p = np.array(s['points_xyz'], float)
    if len(p) < 2: continue
    xy = np.column_stack([p[:, 2] / S, p[:, 0] / S])                     # (row, col)
    seg = np.hypot(*np.diff(xy, axis=0).T); t = np.concatenate([[0], np.cumsum(seg)])
    tt = np.arange(0, t[-1], 0.7)
    rr = np.clip(np.interp(tt, t, xy[:, 0]), 0, GH - 1); cc = np.clip(np.interp(tt, t, xy[:, 1]), 0, GW - 1)
    ri, ci = rr.round().astype(int), cc.round().astype(int)
    loc = ndimage.minimum_filter(H, size=3)[ri, ci]
    # flow direction: NHD lines are digitized downstream; check and flip if the line climbs overall
    if loc[: max(3, len(loc) // 10)].mean() < loc[-max(3, len(loc) // 10):].mean():
        ri, ci, loc = ri[::-1], ci[::-1], loc[::-1]
    bed = loc.copy(); run = np.inf
    for k in range(len(bed)):
        if no_cut[ri[k], ci[k]]: run = np.inf; continue                   # waterfall off the bluff: restart below it
        run = min(run, loc[k]); bed[k] = run
    w = (s.get('width_m') or 3.0) / 2; dep = s.get('depth_m') or 1.0
    cuts.append(float(np.max(loc - bed)))
    better = bed < bedline[ri, ci]
    bedline[ri[better], ci[better]] = bed[better]; halfw[ri, ci] = np.maximum(halfw[ri, ci], w); depth[ri, ci] = np.maximum(depth[ri, ci], dep); cl[ri, ci] = True
d, (ir, ic) = ndimage.distance_transform_edt(~cl, return_indices=True)
dm = d * S; hw = halfw[ir, ic]; b = bedline[ir, ic]
t_ = dm / np.maximum(hw, 0.5)
dd = depth[ir, ic]
_u = np.clip((t_ - 0.55) / 0.5, 0, 1)
prof = (dd + 0.3) * _u * _u * (3 - 2 * _u) + np.clip(t_ - 1.05, 0, None) * hw * 0.5      # flat bed, banks full height by the water's edge
target = b + prof
sel = np.isfinite(b) & (t_ < 2.4) & ~no_cut & ~corr
Hn = np.where(sel, np.minimum(H, target), H)
print('streams', len(cuts), '| max cut through a bump m', round(max(cuts), 2), '| px lowered', int((Hn < H - 0.05).sum()))
Hf = np.clip(Hn, 0, None).astype('float32')
np.save(f'{WORK}/carved.npy', Hf)
hmax = float(np.load(f'{WORK}/game_h.npy').max())
with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage},
                  {"RGB": np.ascontiguousarray(np.stack([Hf] * 3, -1))}) as f:
    f.write(f'{MAP}/terrain/chattooga_height_carved_meters.exr')
Image.fromarray(np.round(np.clip(Hf / hmax, 0, 1) * 65535).astype('uint16')).save(f'{MAP}/terrain/chattooga_height_carved_16bit.png')

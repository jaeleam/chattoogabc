"""Make every stream channel continuous, with the shared channel profile (pipeline/channel.py: flat bed, 1:2.2 banks;
shoals at fords on the river). Writes WORK/shoals.json and each stream's water widths.

Earlier note: make every stream channel continuous (PM Nov 30: channels weren't dug all the way). Walks each stream in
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
import channel as CH

MAP = sys.argv[1]; S = M.SPACING
H = np.load(f'{WORK}/carved.npy').astype('float64'); GH, GW = H.shape
barrier = np.load(f'{WORK}/escarpment_barrier.npy'); corr = np.load(f'{WORK}/escarpment_corridors.npy')
no_cut = ndimage.binary_dilation(barrier, iterations=6)
streams = json.load(open(f'{MAP}/water/chattooga_streams.json'))['streams']
bedline = np.full((GH, GW), np.inf); bhalf = np.zeros((GH, GW)); cl = np.zeros((GH, GW), bool)
shoal_px = np.zeros((GH, GW), bool); shoal_bed = np.full((GH, GW), np.nan)
cuts = []; shoals = []
SHOAL_EVERY = {7: 1100.0, 6: 1100.0}
for si, s in enumerate(streams):
    p = np.array(s['points_xyz'], float)
    if len(p) < 2: continue
    xy = np.column_stack([p[:, 2] / S, p[:, 0] / S])                     # (row, col)
    seg = np.hypot(*np.diff(xy, axis=0).T); t = np.concatenate([[0], np.cumsum(seg)])
    tt = np.arange(0, t[-1], 0.7)
    rr = np.clip(np.interp(tt, t, xy[:, 0]), 0, GH - 1); cc = np.clip(np.interp(tt, t, xy[:, 1]), 0, GW - 1)
    wv = np.interp(tt, t, np.array(s.get('widths_m') or [s.get('width_m') or 3.0] * len(p), float)) if s.get('widths_m') and len(s['widths_m']) == len(p) else np.full(len(tt), s.get('width_m') or 3.0)
    ri, ci = rr.round().astype(int), cc.round().astype(int)
    loc = ndimage.minimum_filter(H, size=3)[ri, ci]
    # flow direction: NHD lines are digitized downstream; check and flip if the line climbs overall
    flip = loc[: max(3, len(loc) // 10)].mean() < loc[-max(3, len(loc) // 10):].mean()
    if flip: ri, ci, loc, wv = ri[::-1], ci[::-1], loc[::-1], wv[::-1]
    bed = loc.copy(); run = np.inf
    for k in range(len(bed)):
        if no_cut[ri[k], ci[k]]: run = np.inf; continue                   # waterfall off the bluff: restart below it
        run = min(run, loc[k]); bed[k] = run
    dep = s.get('depth_m') or 1.0; wd = CH.water_depth(s['order'], dep)
    bh = CH.bed_half(wv, wd)
    # shoals (fords) on the river: the bed rises to ~0.35 m under the same water line, the bed widens 1.6x, over ~30 m
    every = SHOAL_EVERY.get(s['order'])
    if every:
        arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(ri), np.diff(ci)))]) * S
        acc = every
        for k in range(1, len(arc)):
            acc += abs(arc[k] - arc[k - 1])
            if acc >= every and not no_cut[ri[k], ci[k]] and 150 < arc[k] < arc[-1] - 150:
                win = np.abs(arc - arc[k]) < 15
                bed_w = bed + wd - CH.SHOAL_DEPTH
                m_ = np.zeros((GH, GW), bool); m_[ri[win], ci[win]] = True
                shoal_px |= ndimage.binary_dilation(m_, iterations=int(np.ceil(bh[k] * 1.6 / S)) + 1)
                shoal_bed[ri[win], ci[win]] = bed_w[win]
                bh[win] *= 1.6
                shoals.append({'stream': si, 'name': s.get('name'), 'pos_xz': [round(float(ci[k] * S), 1), round(float(ri[k] * S), 1)],
                               'water_depth_m': CH.SHOAL_DEPTH, 'bed_width_m': round(float(2 * bh[k]), 1)})
                acc = 0.0
    cuts.append(float(np.max(loc - bed)))
    better = bed < bedline[ri, ci]
    bedline[ri[better], ci[better]] = bed[better]; bhalf[ri, ci] = np.maximum(bhalf[ri, ci], bh); cl[ri, ci] = True
    wh = bh + wd * CH.RUN
    s['water_widths_m'] = [round(float(2 * w), 2) for w in np.interp(np.linspace(0, len(wh) - 1, len(p)), np.arange(len(wh)), wh[::-1] if flip else wh)]
    s['water_width_m'] = round(float(np.median(2 * wh)), 2)
d, (ir, ic) = ndimage.distance_transform_edt(~cl, return_indices=True)
dm = d * S; bh_ = bhalf[ir, ic]; b = bedline[ir, ic]
target = CH.surface(b, dm, bh_)
sel = np.isfinite(b) & (dm < bh_ + 10 * CH.RUN) & ~no_cut & ~corr
Hn = np.where(sel, np.minimum(H, target), H)
# shoals: set the gravel bar (raise the bed where an earlier carve went deeper), banks as usual
sb_ = ndimage.distance_transform_edt(np.isnan(shoal_bed), return_indices=True)[1]
shoal_b = shoal_bed[sb_[0], sb_[1]]
shoal_t = CH.surface(shoal_b, dm, bh_)
Hn = np.where(shoal_px & sel, np.minimum(np.maximum(Hn, shoal_t), H + 1.0), Hn)
json.dump({'shoals': shoals}, open(f'{WORK}/shoals.json', 'w'))
json.dump({**json.load(open(f'{MAP}/water/chattooga_streams.json')), 'streams': streams}, open(f'{MAP}/water/chattooga_streams.json', 'w'), allow_nan=False)
print('shoals', len(shoals))
print('streams', len(cuts), '| max cut through a bump m', round(max(cuts), 2), '| px lowered', int((Hn < H - 0.05).sum()))
Hf = np.clip(Hn, 0, None).astype('float32')
np.save(f'{WORK}/carved.npy', Hf)
hmax = float(np.load(f'{WORK}/game_h.npy').max())
with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage},
                  {"RGB": np.ascontiguousarray(np.stack([Hf] * 3, -1))}) as f:
    f.write(f'{MAP}/terrain/chattooga_height_carved_meters.exr')
Image.fromarray(np.round(np.clip(Hf / hmax, 0, 1) * 65535).astype('uint16')).save(f'{MAP}/terrain/chattooga_height_carved_16bit.png')

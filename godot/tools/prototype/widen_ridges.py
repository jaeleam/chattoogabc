"""Scale test for the Chattooga map: squeeze the open ground, not the landmarks.

Reads the map-data heightmap (game space, 2 m spacing) and writes a test version:
  1. Across-strike warp: each row is resampled west->east so rugged ground (ridges,
     escarpment, plateau) gets more of the width and flat valley floor gets less.
     The map keeps its width, so crossing time stays about the same. The warp is
     smoothed north-south so ridges and creeks don't kink between rows.
  2. Ridge crests broadened with a paraboloid dilation, only on ridge tops (not the
     Lookout brink, not creek channels), so knife-edges become rounded benches.
  3. The two borders (Lookout, Taylor's Ridge) made taller: heights above the valley
     base are multiplied, fading out across their lower flanks.

Height only: water, geology, vegetation, resources and trails are NOT warped here.
That's the map-data pipeline's job if the test feels right.

  python3 widen_ridges.py IN_16BIT.png OUT.r16 [--report]
"""
import json, sys
import numpy as np, cv2
from scipy import ndimage as ndi

SP = 2.0             # meters per pixel
H_MAX_IN = 218.77    # 16-bit PNG scale from map/terrain/meta.json

# 1. warp
RUG_FLAT_DEG = 4.0   # smoothed slope at/below which ground counts as flat
RUG_FULL_DEG = 14.0  # smoothed slope at/above which ground counts as fully rugged
RUG_GAIN = 2.2       # rugged ground gets (1 + gain)x the width share of flat ground
PLATEAU_H = 120.0    # the plateau top counts as rugged too, so it isn't squeezed
WARP_SIGMA_Z_M = 300.0
WARP_SIGMA_X_M = 50.0
# 2. crests
CREST_K = 5.0 / 40.0**2   # paraboloid: drops 5 m at 40 m from the crest
CREST_RADIUS_M = 120.0
# 3. borders
import os
LOOKOUT_GAIN = float(os.environ.get("LOOKOUT_GAIN", 2.0 / 1.3 - 1.0))  # heights ÷1.3 instead of ÷2
TAYLOR_GAIN = float(os.environ.get("TAYLOR_GAIN", 2.0 / 1.3 - 1.0))
BORDER_BASE_M = 30.0            # valley base; only height above this is raised
BORDER_FADE_M = 700.0           # fade-out distance down the flanks


def warp(h):
    rows, cols = h.shape
    gy, gx = np.gradient(h, SP)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    rug = ndi.gaussian_filter(slope, sigma=(WARP_SIGMA_Z_M / SP, WARP_SIGMA_X_M / SP))
    r = np.clip((rug - RUG_FLAT_DEG) / (RUG_FULL_DEG - RUG_FLAT_DEG), 0, 1)
    plateau = ndi.gaussian_filter((h > PLATEAU_H).astype(np.float32), sigma=(WARP_SIGMA_Z_M / SP, WARP_SIGMA_X_M / SP))
    r = np.maximum(r, plateau)
    w = 1.0 + RUG_GAIN * r
    out = np.empty_like(h)
    factor = np.empty_like(h)  # local stretch: >1 widened, <1 squeezed
    fwd = np.empty((rows, cols), dtype=np.float32)  # source col -> output col, per row
    src_cols = np.arange(cols, dtype=np.float64)
    for i in range(rows):
        cum = np.concatenate([[0.0], np.cumsum(0.5 * (w[i, 1:] + w[i, :-1]))])
        x_out = cum / cum[-1] * (cols - 1)       # where each source column lands
        fwd[i] = x_out
        src = np.interp(src_cols, x_out, src_cols)  # backward map: output col -> source col
        out[i] = np.interp(src, src_cols, h[i])
        factor[i] = np.interp(src, src_cols, w[i] / cum[-1] * (cols - 1))
    return out, factor, fwd


def broaden_crests(h, keep_out):
    rad = int(CREST_RADIUS_M / SP)
    d = np.arange(-rad, rad + 1) * SP
    prof = -CREST_K * d**2
    # Paraboloid dilation is separable: rows then columns.
    tmp = ndi.grey_dilation(h, structure=prof[:, None], size=(len(d), 1), mode="nearest")
    dome = ndi.grey_dilation(tmp, structure=prof[None, :], size=(1, len(d)), mode="nearest")
    big_max = ndi.maximum_filter(h, size=int(200 / SP) | 1)
    big_min = ndi.minimum_filter(h, size=int(600 / SP) | 1)
    zone = ((big_max - h) < 15.0) & ((h - big_min) > 20.0)
    zone = ndi.binary_dilation(zone, iterations=int(40 / SP))
    z = ndi.gaussian_filter(zone.astype(np.float32), sigma=10) * (1.0 - keep_out)
    return h + z * (dome - h), z


def border_mask(h):
    rows, cols = h.shape
    masks = []
    # Lookout: high ground connected to the west edge.
    lab, _ = ndi.label(h > 110.0)
    ids = np.unique(lab[:, 0]); ids = ids[ids > 0]
    comps = [np.isin(lab, ids)]
    # Taylor's Ridge: high ground connected to each row's crest in the east quarter.
    lab, _ = ndi.label(h > 75.0)
    east = int(cols * 0.75)
    crest_cols = east + np.argmax(h[:, east:], axis=1)
    ids = np.unique(lab[np.arange(rows), crest_cols]); ids = ids[ids > 0]
    comps.append(np.isin(lab, ids))
    for comp in comps:
        dist = ndi.distance_transform_edt(~comp) * SP
        t = np.clip(1.0 - dist / BORDER_FADE_M, 0, 1)
        masks.append(ndi.gaussian_filter(t * t * (3 - 2 * t), sigma=20))
    return masks  # west (Lookout), east (Taylor's)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    h = cv2.imread(src, cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535.0 * H_MAX_IN
    hw, factor, fwd = warp(h)
    np.save(dst.replace('.r16', '_warp_fwd.npy'), fwd[:, ::4].copy())  # every 4th column
    west, east = border_mask(hw)
    hc, crest_zone = broaden_crests(hw, keep_out=np.clip(west * 1.5, 0, 1))
    raise_mask = np.clip(west + east, 0, 1)
    gain = np.clip(west, 0, 1) * LOOKOUT_GAIN + np.clip(east, 0, 1) * TAYLOR_GAIN
    hv = hc + gain * np.maximum(hc - BORDER_BASE_M, 0)
    hv = np.maximum(hv, 0).astype(np.float32)
    lo, hi = 0.0, float(hv.max())
    r16 = np.round((hv - lo) / (hi - lo) * 65535).astype("<u2")
    r16.tofile(dst)
    np.save(dst.replace(".r16", "_meters.npy"), hv)
    info = {"width": hv.shape[1], "height": hv.shape[0], "min": lo, "max": hi,
            "stretch_valley_flat_median": float(np.median(factor[(crest_zone < 0.1) & (raise_mask < 0.1) & (hw < 40)])),
            "stretch_ridges_median": float(np.median(factor[crest_zone > 0.5])),
            "stretch_plateau_median": float(np.median(factor[west > 0.9]))}
    json.dump(info, open(dst.replace(".r16", "_info.json"), "w"), indent=1)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()

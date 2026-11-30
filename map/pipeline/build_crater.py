"""Sky-iron crater (gamify, Joe Nov 30): a small impact crater on the Lookout plateau, the source of tier-4 "soft iron"
(meteoritic nickel-iron, cold-hammered). Loosely inspired by the real Holland's Store IIAB iron meteorite found in
Chattooga County (1887). Real small iron falls rarely leave craters; this one is exaggerated for gameplay.
Runs right after build_escarpment.py (before fix_water_heights): carves the crater into WORK/carved.npy and rewrites the
carved terrain files. Writes WORK/crater.json for build_metals.py.
Usage: python build_crater.py <map_dir>"""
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
water = np.load(f'{WORK}/water.npy'); swamp = np.load(f'{WORK}/swamp.npy')
barrier = np.load(f'{WORK}/escarpment_barrier.npy'); corr = np.load(f'{WORK}/escarpment_corridors.npy')
inside = np.load(f'{WORK}/inside.npy'); gbrow = np.load(f'{WORK}/gbrow.npy')
R_RIM, DEPTH, RIM_H, EJECTA = 16.0, 5.0, 1.6, 60.0          # metres: rim radius, floor depth, rim height, ejecta fade

Hs = ndimage.gaussian_filter(H, 3); gy, gx = np.gradient(Hs, S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
cc = np.arange(GW)[None, :]; rr = np.arange(GH)[:, None]
far = (ndimage.distance_transform_edt(~(barrier | corr)) * S > 350) & (ndimage.distance_transform_edt(~(water | swamp)) * S > 150)
ok = far & ndimage.binary_erosion(inside, iterations=int(200 / S)) & (cc < gbrow[:, None] - int(500 / S)) & (slope < 6)
ok &= (rr * S > 1800) & (rr * S < 2800)                     # mid-plateau, north of Rock City, between ways up 2 and 3/4
flatness = ndimage.uniform_filter((slope < 6).astype(float), size=int(120 / S))
score = np.where(ok, flatness - 0.0005 * np.abs(cc - (gbrow[:, None] - 450)), -np.inf)
r0, c0 = np.unravel_index(np.argmax(score), score.shape)

d = np.hypot(rr - r0, cc - c0) * S
base = ndimage.gaussian_filter(H, 15)[r0, c0]
t = d / R_RIM
bowl = np.where(t < 1, -DEPTH * (1 - t ** 2) + RIM_H * t ** 6, 0)                       # parabolic bowl rising to the rim
rim = np.where(t >= 1, RIM_H * np.exp(-((d - R_RIM) / (EJECTA / 3)) ** 2), 0)           # raised rim fading into ejecta
prof = bowl + rim
blend = np.clip(1 - (d - R_RIM * 0.9) / EJECTA, 0, 1)
Hn = np.where(d < R_RIM, base + prof, H + prof * blend)
Hn = np.where(d < R_RIM * 1.05, np.minimum(Hn, base + RIM_H), Hn)
H = np.where(d < R_RIM + EJECTA, Hn, H)
gy2, gx2 = np.gradient(H, S); mxs = float(np.degrees(np.arctan(np.hypot(gx2, gy2)[d < R_RIM + 10].max())))

Hf = np.clip(H, 0, None).astype('float32')
np.save(f'{WORK}/carved.npy', Hf)
hmax = float(np.load(f'{WORK}/game_h.npy').max())
with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage},
                  {"RGB": np.ascontiguousarray(np.stack([Hf] * 3, -1))}) as f:
    f.write(f'{MAP}/terrain/chattooga_height_carved_meters.exr')
Image.fromarray(np.round(np.clip(Hf / hmax, 0, 1) * 65535).astype('uint16')).save(f'{MAP}/terrain/chattooga_height_carved_16bit.png')
out = {'center_xyz': [round(c0 * S, 1), round(float(Hf[r0, c0]), 2), round(r0 * S, 1)], 'rim_radius_m': R_RIM, 'depth_m': DEPTH,
       'rim_height_m': RIM_H, 'ejecta_m': EJECTA, 'max_slope_deg': round(mxs, 1)}
json.dump(out, open(f'{WORK}/crater.json', 'w'), indent=1)
print('crater', out)

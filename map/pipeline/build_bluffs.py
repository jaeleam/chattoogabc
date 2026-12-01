"""Where the bluff faces are (PM Nov 30): so the build can place the art chat's sandstone bluff-wall kit on them.
Traces the top edge of every true cliff face (escarpment barrier, slope > 50 deg) as polylines, sampled every ~6 m,
with the top and bottom height, face height and the outward (downhill) direction at each point.
Output: map/terrain/chattooga_bluff_faces.json. Runs after carve_streams.py (final terrain).
Usage: python build_bluffs.py <map_dir>"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import WORK
import numpy as np
from scipy import ndimage
from skimage import measure
import mapxform as M

MAP = sys.argv[1]; S = M.SPACING
H = np.load(f'{WORK}/carved.npy').astype('float64'); GH, GW = H.shape
barrier = np.load(f'{WORK}/escarpment_barrier.npy'); inside = np.load(f'{WORK}/inside.npy')
Hs = ndimage.gaussian_filter(H, 1.0); gy, gx = np.gradient(Hs, S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
face = ndimage.binary_opening(barrier & (slope > 50), iterations=1)
face = ndimage.binary_closing(face, iterations=2) & ndimage.binary_dilation(inside, iterations=10)
lab, n = ndimage.label(face)
sizes = ndimage.sum(face, lab, range(1, n + 1))
segs = []
for k in np.argsort(sizes)[::-1]:
    if sizes[k] < 25: break
    m = lab == (k + 1)
    sl = ndimage.find_objects(m.astype(int))[0]
    r0, c0 = sl[0].start - 2, sl[1].start - 2
    sub = np.pad(m[sl], 2)
    for cont in measure.find_contours(sub.astype(float), 0.5):
        pts = []
        for pr, pc in cont[::3]:
            r, c = int(np.clip(pr + r0, 0, GH - 1)), int(np.clip(pc + c0, 0, GW - 1))
            g = np.array([gy[r, c], gx[r, c]]); gn = g / max(np.hypot(*g), 1e-6)      # uphill direction (row, col)
            ru, cu = int(np.clip(r + 3 * gn[0], 0, GH - 1)), int(np.clip(c + 3 * gn[1], 0, GW - 1))
            if not (H[ru, cu] >= H[r, c] and slope[ru, cu] < 45): continue           # keep only the top edge of the face
            # walk downhill to the foot of the face
            rd, cd = float(r), float(c)
            for _ in range(20):
                rr_, cc_ = int(np.clip(rd, 0, GH - 1)), int(np.clip(cd, 0, GW - 1))
                if slope[rr_, cc_] < 45 and (abs(rd - r) + abs(cd - c)) > 2: break
                rd -= gn[0]; cd -= gn[1]
            rb, cb = int(np.clip(rd, 0, GH - 1)), int(np.clip(cd, 0, GW - 1))
            if H[ru, cu] - H[rb, cb] < 5: continue                                   # not a real face here
            pts.append({'top_xyz': [round(c * S, 1), round(float(H[ru, cu]), 2), round(r * S, 1)],
                        'bottom_y': round(float(H[rb, cb]), 2), 'height_m': round(float(H[ru, cu] - H[rb, cb]), 1),
                        'outward_dir_xz': [round(float(-gn[1]), 3), round(float(-gn[0]), 3)]})
        # split into runs of consecutive kept points
        run = []
        for p in pts:
            if run and np.hypot(p['top_xyz'][0] - run[-1]['top_xyz'][0], p['top_xyz'][2] - run[-1]['top_xyz'][2]) > 15:
                if len(run) >= 4: segs.append(run)
                run = []
            run.append(p)
        if len(run) >= 4: segs.append(run)
segs = [s_ for s_ in segs if np.median([p['height_m'] for p in s_]) > 6]
tot = sum(sum(np.hypot(a['top_xyz'][0] - b['top_xyz'][0], a['top_xyz'][2] - b['top_xyz'][2]) for a, b in zip(s_[:-1], s_[1:])) for s_ in segs)
json.dump({'coord_note': 'Godot X east, Z south, meters, NW corner origin',
           'what': 'Top edges of the Lookout bluff faces (caprock edge), for the sandstone bluff-wall kit (art: bluff_walls, wall_corners_ends, cliff_top_edges). Each point: top of the face, foot height, face height, outward (downhill) direction.',
           'placement_note': 'Walls go on these lines facing outward_dir_xz, from bottom_y up to top_xyz.y; corner/end pieces where a run ends or turns sharply; cliff_top_edges along the lip. Ways up and the hidden scramble have no faces (gaps in the runs).',
           'total_length_m': round(tot), 'segments': [{'id': i + 1, 'points': s_} for i, s_ in enumerate(segs)]},
          open(f'{MAP}/terrain/chattooga_bluff_faces.json', 'w'), indent=1)
print('bluff segments', len(segs), '| total km', round(tot / 1000, 2), '| median height m', round(float(np.median([p['height_m'] for s_ in segs for p in s_])), 1) if segs else 0)

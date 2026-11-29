"""Real-world (lon/lat) -> Chattooga game-map coordinates (v2).
Pipeline: UTM16N 10 m grid -> scipy rotate 32 deg (reshape) -> crop (real 10 m cells) ->
Z: uniform squeeze (ZOOM_Z) ; X: per-row warp table (squeezes flat ground more than ridges).
The warp table is written by build_heightmap.py to terrain/chattooga_transform.npz."""
import os
import numpy as np
from pyproj import Transformer
E0, N0, CELL = 626511.04, 3832459.76, 10.0     # UTM grid origin (upper-left corner)
UTM_SHAPE = (2953, 4362)
ROT_SHAPE = (4816, 5264)
ANGLE = 32.0
CROP = (1690, 3400, 1150, 3580)                 # rows y0:y1, cols x0:x1 in the rotated real grid
SPACING = 2.0
Z_CONDENSE = 2.9
_tr = Transformer.from_crs('EPSG:4326', 'EPSG:26916', always_xy=True)
_c, _s = np.cos(np.radians(ANGLE)), np.sin(np.radians(ANGLE))
_R = np.array([[_c, _s], [-_s, _c]])
_in_c = (np.array(UTM_SHAPE) - 1) / 2
_out_c = (np.array(ROT_SHAPE) - 1) / 2
_off = _in_c - _R @ _out_c
NROWS = CROP[1] - CROP[0]
GAME_ROWS = int(round((NROWS - 1) * CELL / Z_CONDENSE / SPACING)) + 1
ZOOM_Z = (GAME_ROWS - 1) / (NROWS - 1)

_HERE = os.path.dirname(os.path.abspath(__file__))
TRANSFORM_PATH = os.environ.get('MAP_TRANSFORM', os.path.join(_HERE, '..', 'terrain', 'chattooga_transform.npz'))
_F = None; GAME_SHAPE = None
def _load():
    global _F, GAME_SHAPE
    if _F is None:
        t = np.load(TRANSFORM_PATH)
        _F = t['x_game_m']                      # (NROWS, ncols_real): game X (m) of each real cell centre
        GAME_SHAPE = tuple(int(v) for v in t['game_shape'])
    return _F

def utm_to_rot(x, y):
    r = (N0 - np.asarray(y, float)) / CELL - 0.5
    c = (np.asarray(x, float) - E0) / CELL - 0.5
    rc = np.stack([r, c])
    out = (_R.T @ (rc.reshape(2, -1) - _off[:, None])).reshape(rc.shape)
    return out[0], out[1]                       # rotated real-grid row, col

def rot_to_game_px(rr, cc):
    F = _load()
    lr = np.asarray(rr, float) - CROP[0]; lc = np.asarray(cc, float) - CROP[2]
    gr = lr * ZOOM_Z
    # bilinear lookup of the X warp (extrapolate linearly outside the crop)
    r0 = np.clip(np.floor(lr).astype(int), 0, F.shape[0] - 2); fr = np.clip(lr - r0, 0, 1)
    c0 = np.clip(np.floor(lc).astype(int), 0, F.shape[1] - 2); fc = lc - c0
    def at(r, c): return F[r, c]
    x0 = at(r0, c0) * (1 - fr) + at(r0 + 1, c0) * fr
    x1 = at(r0, c0 + 1) * (1 - fr) + at(r0 + 1, c0 + 1) * fr
    xm = x0 + (x1 - x0) * fc
    return gr, xm / SPACING                     # game grid row, col (pixel units, 2 m each)

def utm_to_game_px(x, y):
    return rot_to_game_px(*utm_to_rot(x, y))

def lonlat_to_game_px(lon, lat):
    x, y = _tr.transform(lon, lat)
    return utm_to_game_px(x, y)

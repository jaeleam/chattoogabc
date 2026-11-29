"""Real-world (lon/lat) -> Chattooga game-map coordinates.
Mirrors the heightmap pipeline: UTM16N 10 m grid -> scipy rotate 32 deg (reshape) -> crop -> zoom to 2 m game grid."""
import numpy as np
from pyproj import Transformer
E0, N0, CELL = 626511.04, 3832459.76, 10.0     # UTM grid origin (upper-left corner)
UTM_SHAPE = (2953, 4362)
ROT_SHAPE = (4816, 5264)
ANGLE = 32.0
CROP = (1690, 3400, 1100, 3700)                 # rows y0:y1, cols x0:x1 in rotated grid
GAME_SHAPE = (2948, 4483)
SPACING = 2.0
_tr = Transformer.from_crs('EPSG:4326', 'EPSG:26916', always_xy=True)
_c, _s = np.cos(np.radians(ANGLE)), np.sin(np.radians(ANGLE))
_R = np.array([[_c, _s], [-_s, _c]])
_in_c = (np.array(UTM_SHAPE) - 1) / 2
_out_c = (np.array(ROT_SHAPE) - 1) / 2
_off = _in_c - _R @ _out_c
_crop_n = np.array([CROP[1]-CROP[0], CROP[3]-CROP[2]])
_zoom = (np.array(GAME_SHAPE) - 1) / (_crop_n - 1)

def utm_to_game_px(x, y):
    r = (N0 - np.asarray(y)) / CELL - 0.5
    c = (np.asarray(x) - E0) / CELL - 0.5
    rc = np.stack([r, c])
    out = _R.T @ (rc.reshape(2, -1) - _off[:, None])
    out = out.reshape(rc.shape)
    gr = (out[0] - CROP[0]) * _zoom[0]
    gc = (out[1] - CROP[2]) * _zoom[1]
    return gr, gc            # game grid row, col (pixel units, 2 m each)

def lonlat_to_game_px(lon, lat):
    x, y = _tr.transform(lon, lat)
    return utm_to_game_px(x, y)

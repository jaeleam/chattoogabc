"""Playable area of the Chattooga map (game coordinates, meters).
West: plateau canyon rims (Middle/East Fork Little River) ~0.65 km in; dense hemlock-white pine forest where there's no canyon.
East: a wall ~150 m down Taylor's Ridge's far (east) slope, so the crest is walkable with a view out.
South: Laurel Creek gorge on the plateau (~4.8 km) and the south end of Taylor's Ridge in the valley (~5.1 km).
North: ~0.5 km in; no strong natural line there, the backdrop carries the view."""
import numpy as np
from scipy import ndimage

WEST_X = 650.0
NORTH_Z = 500.0
SOUTH_Z_PLATEAU = 4800.0
SOUTH_Z_VALLEY = 5100.0
EAST_PAST_CREST = 150.0

def taylor_crest_x(H, gcrest_px, S=2.0):
    """Per-row X (m) of Taylor's actual crest, smoothed."""
    GH = H.shape[0]; xs = np.zeros(GH)
    for r in range(GH):
        c0 = int(gcrest_px[r]); a, b = max(0, c0 - 200), min(H.shape[1], c0 + 200)
        xs[r] = (a + int(np.argmax(H[r, a:b]))) * S
    return ndimage.gaussian_filter1d(ndimage.median_filter(xs, 201, mode='nearest'), 40, mode='nearest')

def polygon(H, gbrow_px, gcrest_px, S=2.0):
    """Playable boundary as a closed list of [x, z] points (clockwise from NW)."""
    GH = H.shape[0]
    cx = taylor_crest_x(H, gcrest_px, S)
    brow = ndimage.median_filter(gbrow_px * S, 51)
    zs = np.arange(NORTH_Z, SOUTH_Z_VALLEY + 1, 50.0)
    east = [[float(cx[min(int(z / S), GH - 1)] + EAST_PAST_CREST), float(z)] for z in zs]
    r_s = min(int(SOUTH_Z_PLATEAU / S), GH - 1)
    xb = float(brow[r_s] + 300)                         # south line steps from the plateau gorge to the valley
    south = [[east[-1][0], SOUTH_Z_VALLEY], [xb + 300, SOUTH_Z_VALLEY], [xb, SOUTH_Z_PLATEAU], [WEST_X, SOUTH_Z_PLATEAU]]
    north = [[WEST_X, NORTH_Z], [east[0][0], NORTH_Z]]
    return [north[0]] + east + south[1:] + [north[0]]

def mask(H, gbrow_px, gcrest_px, S=2.0):
    from matplotlib.path import Path
    poly = np.array(polygon(H, gbrow_px, gcrest_px, S)) / S
    GH, GW = H.shape
    yy, xx = np.mgrid[0:GH, 0:GW]
    return Path(poly).contains_points(np.column_stack([xx.ravel(), yy.ravel()])).reshape(GH, GW)

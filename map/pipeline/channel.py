"""One channel profile for every step that carves or fills a channel (PM Dec 1: no more narrow V-trenches).

  flat bed (at least 1.6 m each side of the centre line, so at least 2 cells on the 2 m grid)
  banks sloping 1 : RUN (about 24 degrees, never walls)
  water depth = WFRAC[order] x depth_m, filling the flat bed and a little way up the banks
  water surface ~FREEBOARD below the bank tops where the land beside is low, more where it's higher

The water's surface width is max(class width, 2 x (bed half-width + water depth x RUN)): a creek is 4-5 m of water
over a 3 m flat bed, the river ~16 m over a ~6 m bed. Shoals (fords) raise the bed to ~0.35 m under the same water
line and widen the bed by 1.6x."""
import numpy as np

RUN = 2.2
FREEBOARD = 0.3
MIN_BED_HALF = 1.6
WFRAC = {0: 0.5, 1: 0.5, 2: 0.5, 3: 0.55, 4: 0.6, 5: 0.65, 6: 0.65, 7: 0.7}
SHOAL_DEPTH = 0.35


def water_depth(order, depth_m):
    return np.vectorize(lambda o: WFRAC.get(int(o), 0.5))(order) * depth_m if np.ndim(order) else WFRAC.get(int(order), 0.5) * depth_m


def bed_half(width_m, wd):
    """Flat-bed half-width for a water surface of width_m and water depth wd."""
    return np.maximum(width_m / 2.0 - wd * RUN, MIN_BED_HALF)


def water_half(width_m, wd):
    return bed_half(width_m, wd) + wd * RUN


def surface(bed, dist_m, bhalf):
    """Carve target: flat bed out to bhalf, then banks at 1:RUN. Use np.minimum(terrain, surface(...))."""
    return bed + np.clip(dist_m - bhalf, 0, None) / RUN

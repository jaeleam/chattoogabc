"""Builds the "where am I" layer for one map: an area grid plus named places.

  python3 build_places.py --heights H.(png|npy) --map-dir ../../map --out DIR [--warp WARP_FWD.npy]

Writes DIR/places.json and DIR/areas.bin (one byte per 16 m cell, row-major, index into area_names).
Areas come from this map's own heights; towns, creeks and springs come from the map-data
layers, shifted west-east with --warp for the widened test map.
"""
import argparse, json, sys
import numpy as np, cv2
from scipy import ndimage as ndi

SP = 2.0
CELL = 8  # pixels per area cell (16 m)
AREA_NAMES = ["", "Lookout Mountain plateau", "Lookout Mountain bluffs", "Chattooga Valley floor",
              "Valley ridge", "Taylor's Ridge crest", "Taylor's Ridge slopes", "East of Taylor's Ridge"]
# Modern towns, for orientation only (none exist in-game). Approximate town centers.
TOWNS = [("Summerville", -85.3477, 34.4807), ("Trion", -85.3105, 34.5437),
         ("Menlo", -85.4783, 34.4834), ("Lyerly", -85.4038, 34.4040)]


def load_heights(path):
    if path.endswith(".npy"):
        return np.load(path).astype(np.float32)
    return cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535 * 218.77


def areas(h):
    rows, cols = h.shape
    a = np.full(h.shape, 3, np.uint8)  # valley floor
    local_min = ndi.minimum_filter(h, size=int(600 / SP) | 1)
    a[(h - local_min) > 18] = 4         # valley ridge
    # Taylor's Ridge: high ground joined to each row's crest in the east quarter.
    east = int(cols * 0.75)
    crest_cols = east + np.argmax(h[:, east:], axis=1)
    crest_h = h[np.arange(rows), crest_cols]
    t_thresh = 30 + 0.45 * (np.median(crest_h) - 30)
    lab, _ = ndi.label(h > t_thresh)
    ids = np.unique(lab[np.arange(rows), crest_cols]); ids = ids[ids > 0]
    tay = np.isin(lab, ids)
    tay_near = (ndi.distance_transform_edt(~tay) * SP < 400) & ((h - local_min) > 15)
    a[tay_near | tay] = 6
    near_top = h > ndi.gaussian_filter1d(crest_h, 50)[:, None] - 15
    a[tay & near_top] = 5
    beyond = np.arange(cols)[None, :] > (crest_cols[:, None] + 60)
    a[beyond & ~tay & ~tay_near] = 7
    # Lookout: high ground joined to the west edge; escarpment = its steep flank.
    top_thresh = 0.6 * h[:, : cols // 4].max()
    lab, _ = ndi.label(h > top_thresh)
    ids = np.unique(lab[:, 0]); ids = ids[ids > 0]
    plateau = np.isin(lab, ids)
    escarp = (ndi.distance_transform_edt(~plateau) * SP < 900) & (h > 45) & ~plateau & ~tay
    a[escarp] = 2
    a[plateau] = 1
    small = a[CELL // 2::CELL, CELL // 2::CELL]
    return ndi.median_filter(small, size=3)


def make_warp(path, cols):
    if not path:
        return lambda r, c: c
    fwd = np.load(path)  # rows x (cols/4): output col for every 4th source col
    sub = np.arange(fwd.shape[1]) * 4.0
    def f(r, c):
        r = int(np.clip(round(r), 0, fwd.shape[0] - 1))
        return float(np.interp(c, sub, fwd[r]))
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--heights", required=True)
    ap.add_argument("--map-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--warp")
    a = ap.parse_args()
    sys.path.insert(0, f"{a.map_dir}/pipeline")
    from mapxform import lonlat_to_game_px

    h = load_heights(a.heights)
    rows, cols = h.shape
    warp = make_warp(a.warp, cols)
    grid = areas(h)
    cv2.imwrite(f"{a.out}/areas_preview.png", grid * 30)  # for eyeballing only
    grid.astype(np.uint8).tofile(f"{a.out}/areas.bin")  # raw bytes, row-major; Godot reads this

    def to_xz(x, z):  # map-data game meters -> this map's meters
        return [round(warp(z / SP, x / SP) * SP, 1), round(z, 1)]

    towns = []
    for name, lon, lat in TOWNS:
        r, c = lonlat_to_game_px(lon, lat)
        r, c = float(r), float(c)
        if -1500 <= r < rows + 1500 and -1500 <= c < cols + 1500:  # keep towns up to 3 km off the map
            towns.append({"name": name, "xz": to_xz(float(np.clip(c, 0, cols - 1)) * SP, r * SP)})
        else:
            print(f"  {name} is outside the map (row {r:.0f}, col {c:.0f})")

    streams = json.load(open(f"{a.map_dir}/water/chattooga_streams.json"))["streams"]
    creeks = []
    for s in streams:
        if not s["name"]:
            continue
        pts = s["points_xyz"]
        step = max(1, len(pts) // 400)
        creeks.append({"name": s["name"], "width_m": s["width_m"],
                       "points": [to_xz(p[0], p[2]) for p in pts[::step]]})

    springs = []
    try:
        fauna = json.load(open(f"{a.map_dir}/fauna/chattooga_fauna.json"))
        for f in fauna["features"]:
            if f["type"] == "spring" and f.get("name"):
                springs.append({"name": f["name"], "xz": to_xz(f["pos_xyz"][0], f["pos_xyz"][2])})
    except FileNotFoundError:
        pass

    ways_up = []
    try:
        esc = json.load(open(f"{a.map_dir}/terrain/chattooga_escarpment.json"))
        for r in esc["routes"]:
            pts = r["points_xyz"]
            ways_up.append({"name": f"Way up {r['id']}", "bottom_xz": to_xz(r["bottom_xyz"][0], r["bottom_xyz"][2]),
                            "top_xz": to_xz(r["top_xyz"][0], r["top_xyz"][2]),
                            "points": [to_xz(p[0], p[2]) for p in pts[::max(1, len(pts) // 100)]]})
    except FileNotFoundError:
        pass
    ridgelines = []
    try:
        for r in fauna.get("ridgelines", []):
            pts = r["points_xyz"]
            ridgelines.append({"length_m": r["length_m"], "points": [to_xz(p[0], p[2]) for p in pts[::max(1, len(pts) // 200)]]})
    except NameError:
        pass

    out = {"area_cell_m": CELL * SP, "area_size": [int(grid.shape[1]), int(grid.shape[0])],
           "area_names": AREA_NAMES, "ways_up": ways_up, "ridgelines": ridgelines, "towns": towns,
           "creeks": creeks, "springs": springs,
           "note": "Towns are modern, for orientation only. Directions are map directions: "
                   "map north is up (-Z); real north is 32 degrees to the left of map north."}
    json.dump(out, open(f"{a.out}/places.json", "w"))
    counts = np.bincount(grid.ravel(), minlength=len(AREA_NAMES))
    print("areas:", {AREA_NAMES[i]: f"{100*counts[i]/grid.size:.0f}%" for i in range(1, len(AREA_NAMES))})
    print("towns:", [(t["name"], t["xz"]) for t in towns], " creeks:", len(creeks), " springs:", springs,
          " ways up:", len(ways_up), " ridgelines:", len(ridgelines))


if __name__ == "__main__":
    main()

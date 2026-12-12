"""Turns map-data's scatter rasters into instance lists for Terrain3D's instancer.

  python3 build_scatter_instances.py --map MAP_DIR --out OUT_DIR [--tree-density 0.25] [--rock-density 0.15] [--log-density 0.3] [--seed 7]

Reads map/scatter/*.png + chattooga_scatter.json, map/ground/chattooga_ground_index.png, the heightmap,
hero trees and rock shelters. Writes:
  OUT_DIR/instances.bin   float32 records: mesh_id, x, y, z, yaw, tilt_x, tilt_z, scale  (8 floats)
  OUT_DIR/instances.json  mesh table (id -> glb, base offset per unit scale, draw distance) + counts
  OUT_DIR/loose_stones.bin float32 records: x, y, z, yaw, size (5 floats): the small rocks, picked up as stones
  OUT_DIR/colliders.bin   float32 records: kind(0 tree cylinder, 1 boulder, 2 log), x, y, z, radius, height, yaw (7 floats; for trees the last is the mesh id)
All positions in map-data's frame (X east, Z south, NW corner at the origin). Seeded, so reruns match.
"""
import argparse, json, os
import numpy as np, cv2
from scipy.ndimage import map_coordinates

# Models (normalized ~1 m by the art chat). base_y = how far the model's lowest point sits below its
# origin, per unit scale, measured from the glb bounds; size_axis_len = its extent on the axis we scale by.
MODELS = {
    "beech_young":   ("plants/beech_young.glb",   0.46, 0.92),
    "beech_mid":     ("plants/beech_mid.glb",     0.49, 0.98),
    "beech_mature":  ("plants/beech_mature.glb",  0.42, 0.84),
    "beech_snag":    ("plants/beech_snag.glb",    0.49, 0.98),
    "hemlock_young": ("plants/hemlock_young.glb", 0.40, 0.79),
    "hemlock_mid":   ("plants/hemlock_mid.glb",   0.49, 0.98),
    "hemlock_mature":("plants/hemlock_mature.glb",0.49, 0.98),
    "white_pine_young": ("plants/white_pine_young.glb", 0.47, 0.96),
    "white_pine_mid":   ("plants/white_pine_mid.glb",   0.49, 0.98),
    "white_pine_mature":("plants/white_pine_mature.glb",0.49, 0.98),
    "jp_corkscrew":  ("plants/jack_pine_brow_corkscrew.glb", 0.24, 0.64),
    "jp_dwarf":      ("plants/jack_pine_brow_dwarf.glb",     0.27, 0.53),
    "jp_s_curve":    ("plants/jack_pine_brow_s_curve.glb",   0.49, 0.98),
    "jp_creeping":   ("plants/jack_pine_brow_creeping.glb",  0.16, 0.31),
    "jp_split":      ("plants/jack_pine_brow_split_trunk.glb", 0.47, 0.93),
    "jp_half_dead":  ("plants/jack_pine_brow_half_dead.glb", 0.49, 0.98),
    "jp_snag_standing": ("plants/jack_pine_snag_standing.glb", 0.49, 0.98),
    "jp_snag_broken":   ("plants/jack_pine_snag_broken_top.glb", 0.49, 0.98),
    "oak_mid":       ("plants/oak_mid.glb",       0.49, 0.98),
    "oak_mature":    ("plants/oak_mature.glb",    0.39, 0.78),
    "hophornbeam_young":  ("plants/hophornbeam_young.glb",  0.49, 0.98),
    "hophornbeam_mature": ("plants/hophornbeam_mature.glb", 0.49, 0.98),
    "boulder_giant_upright": ("rocks/sandstone_boulder_giant_upright.glb", 0.46, 1.00),
    "boulder_giant_wedge":   ("rocks/sandstone_boulder_giant_wedge.glb",   0.34, 1.00),
    "boulder_large_tumbled": ("rocks/sandstone_boulder_large_tumbled.glb", 0.49, 1.00),
    "boulder_large_split":   ("rocks/sandstone_boulder_large_split.glb",   0.38, 1.00),
    "boulder_medium_cube":   ("rocks/sandstone_boulder_medium_cube.glb",   0.42, 1.00),
    "boulder_medium_pillar": ("rocks/sandstone_boulder_medium_pillar.glb", 0.50, 1.00),
    "boulder_small_block":   ("rocks/sandstone_boulder_small_block.glb",   0.34, 1.00),
    "boulder_small_wedge":   ("rocks/sandstone_boulder_small_wedge.glb",   0.34, 1.00),
    "boulder_giant": ("rocks/sandstone_boulder_giant.glb", 0.40, 1.00),
    "boulder_large": ("rocks/sandstone_boulder_large.glb", 0.30, 1.00),
    "boulder_medium":("rocks/sandstone_boulder_medium.glb",0.23, 1.00),
    "boulder_small": ("rocks/sandstone_boulder_small.glb", 0.20, 1.00),
    "shelter_slab":  ("rocks/sandstone_shelter_slab.glb",  0.24, 1.00),
    "mossy_log":     ("scatter/mossy_log.glb",   0.08, 1.00),
    "chert_decor":   ("scatter/chert_nodule.glb", 0.37, 1.00),
    "small_rock":    ("rocks/sandstone_boulder_small.glb", 0.20, 1.00),
}
# Draw distance per model (Terrain3D lod0_range), meters.
RANGE = {"boulder_giant": 3000, "boulder_large": 1500, "boulder_medium": 500, "boulder_small": 200,
         "boulder_giant_upright": 3000, "boulder_giant_wedge": 3000, "boulder_large_tumbled": 1500, "boulder_large_split": 1500,
         "boulder_medium_cube": 500, "boulder_medium_pillar": 500, "boulder_small_block": 200, "boulder_small_wedge": 200,
         "shelter_slab": 1500, "mossy_log": 300, "chert_decor": 60, "small_rock": 80}
TREE_RANGE = 1200
SIZE_BY = {"mossy_log": "length", "small_rock": "length", "chert_decor": "length"}  # others scale by height or width

BROW = ["jp_corkscrew", "jp_dwarf", "jp_s_curve", "jp_creeping", "jp_split", "jp_half_dead"]



# Trunk radius / tree height, measured on each cleaned model at 4-10% of its height (Joe: you walked
# through trees; the old h/45 collider was about half the drawn trunk on a mature beech).
TRUNK_RH = {"beech_mature": 0.055, "beech_mid": 0.025, "beech_snag": 0.07, "beech_young": 0.05,
            "hemlock_mature": 0.05, "hemlock_mid": 0.03, "hemlock_young": 0.03, "hophornbeam_mature": 0.022,
            "hophornbeam_young": 0.03, "oak_mature": 0.07, "oak_mid": 0.034, "white_pine_mature": 0.03,
            "white_pine_mid": 0.021, "white_pine_young": 0.025}


def trunk_r(name, h):
    return float(np.clip(h * TRUNK_RH.get(name, 0.04) * 0.9, 0.12, 1.6))

def tree_model(species, h, rng):
    # Map v3's coast and swamp trees, on the nearest built model until their own exist.
    if species == 15:                   # sand pine: small, scrubby
        return "white_pine_young"
    if species == 16:                   # slash pine: tall, open crown
        return "white_pine_mid" if h < 22 else "white_pine_mature"
    if species == 17:                   # scrub oak: shrubby (scaled down to its 2-6 m)
        return "oak_mid"
    if species in (18, 19):             # cabbage palm (stand-in), red/sweet bay
        return "hophornbeam_young" if h < 9 else "hophornbeam_mature"
    if species == 14:
        return rng.choice(["beech_snag", "jp_snag_standing", "jp_snag_broken"])
    if species == 6:
        return rng.choice(BROW)
    if species in (3, 8, 9):            # oak; hickory and elm/ash use the oak until they have models
        return "oak_mid" if h < 17 else "oak_mature"
    if species in (2, 11, 12):          # hophornbeam; alder/willow and birch use it for now
        return "hophornbeam_young" if h < 9 else "hophornbeam_mature"
    fam = "hemlock" if species in (4, 7, 13) else "white_pine" if species == 5 else "beech"
    lim = (14, 24) if fam == "white_pine" else (12, 20)
    return f"{fam}_{'young' if h < lim[0] else 'mid' if h < lim[1] else 'mature'}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tree-density", type=float, default=0.25)
    ap.add_argument("--rock-density", type=float, default=0.15)
    ap.add_argument("--log-density", type=float, default=0.3)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    M = a.map
    rng = np.random.default_rng(a.seed)
    H = cv2.imread(f"{M}/terrain/chattooga_height_carved_16bit.png", cv2.IMREAD_UNCHANGED).astype(np.float32)
    hmax = json.load(open(f"{M}/terrain/meta.json"))["height_max_m"]
    H = H / 65535.0 * hmax
    def height(x, z):
        return map_coordinates(H, [np.asarray(z) / 2.0, np.asarray(x) / 2.0], order=1, mode="nearest")
    gy, gx = np.gradient(H, 2.0)
    def slope(x, z):   # rise per metre at each point
        r = np.clip((np.asarray(z) / 2).astype(int), 0, H.shape[0] - 1)
        c = np.clip((np.asarray(x) / 2).astype(int), 0, H.shape[1] - 1)
        return np.hypot(gx[r, c], gy[r, c])
    GI0 = cv2.imread(f"{M}/ground/chattooga_ground_index.png", cv2.IMREAD_UNCHANGED)
    GI0 = GI0[:, :, 0] if GI0.ndim == 3 else GI0
    def on_brow(x, z):   # ground slot 2 = lichen sandstone: the brow band
        r = min(int(z / 2), GI0.shape[0] - 1); c = min(int(x / 2), GI0.shape[1] - 1)
        return int(GI0[r, c]) == 2
    keep = cv2.imread(f"{M}/scatter/chattooga_keep_clear.png", cv2.IMREAD_UNCHANGED)
    keep_r = keep[:, :, 2] if keep.ndim == 3 else keep
    def clear_ok(x, z):
        r = np.clip((np.asarray(z) / 2).astype(int), 0, keep_r.shape[0] - 1)
        c = np.clip((np.asarray(x) / 2).astype(int), 0, keep_r.shape[1] - 1)
        return keep_r[r, c] < 128
    spec = json.load(open(f"{M}/scatter/chattooga_scatter.json"))
    species_h = {s["id"]: s["height_m"] for s in spec["species"]}

    names = list(MODELS)
    mid = {n: i for i, n in enumerate(names)}
    recs = []    # mesh_id, x, y, z, yaw, tilt_x, tilt_z, scale
    cols = []    # kind, x, y, z, radius, height, yaw

    # --- trees (4 m raster) ---
    T = cv2.imread(f"{M}/scatter/chattooga_trees.png", cv2.IMREAD_UNCHANGED)
    tr, tg, tb = T[:, :, 2].astype(np.float32), T[:, :, 1], T[:, :, 0]
    lam = tr * 2.0 / 10000.0 * 16.0 * a.tree_density
    n = rng.poisson(lam)
    rows, cs = np.nonzero(n)
    reps = n[rows, cs]
    rows = np.repeat(rows, reps); cs = np.repeat(cs, reps)
    x = (cs + rng.random(len(cs))) * 4.0
    z = (rows + rng.random(len(rows))) * 4.0
    ok = clear_ok(x, z)
    x, z, rows, cs = x[ok], z[ok], rows[ok], cs[ok]
    sp = np.where(rng.random(len(x)) < 0.7, tg[rows, cs], tb[rows, cs]).astype(int)
    sp = np.where(sp == 0, tg[rows, cs], sp)
    y = height(x, z)
    for i in range(len(x)):
        s = int(sp[i])
        if s == 0:
            continue
        lo, hi = species_h.get(s, (8, 20))
        h = rng.uniform(lo, hi)
        if s == 6 and on_brow(x[i], z[i]):
            h = rng.uniform(2.0, 5.0)  # the brow pines are small, twisted, on caprock
            name = tree_model(s, h, rng)
        elif s == 6:
            # Savanna jack pine clumps (map-data, Nov 30): young and mid white pines stand in until the
            # free-standing jack pines are built.
            h = rng.uniform(5.0, 14.0)
            name = "white_pine_young" if h < 9.0 else "white_pine_mid"
        else:
            name = tree_model(s, h, rng)
        _, base, ext = MODELS[name]
        sc = h / ext
        # Art note: the trees stand on a small leaf-litter disc or ground plate; sink it out of sight.
        # clean_tree_bases.gd cuts the ground plate off at 5% of the height, leaving a ragged edge on the root
        # flare; sink past it so the edge and any skirt piece are buried (Joe: jagged holes, a floating skirt).
        sink = 0.3 if name in BROW else 0.05 * h + 0.2
        # On a slope the downhill side of the trunk base floats: sink by the rise across the trunk (Joe, Nov 30).
        sink += min(1.0, float(slope(x[i], z[i])) * (0.35 + 0.035 * h))
        recs.append((mid[name], x[i], y[i] - sink + base * sc, z[i], rng.uniform(0, 6.283), 0.0, 0.0, sc))
        if name not in BROW:
            # For trees the last field carries the mesh id (which tree it is: bark and pitch need it).
            cols.append((0, x[i], y[i], z[i], trunk_r(name, h), min(h, 8.0), float(mid[name])))
    n_trees = len(recs)

    # hero trees: full size, always in
    for ht in json.load(open(f"{M}/scatter/chattooga_hero_trees.json"))["hero_trees"]:
        px, py, pz = ht["pos_xyz"]
        h = float(ht.get("height_m", 25))
        name = tree_model(int(ht.get("species", 1)), h, rng)
        _, base, ext = MODELS[name]
        sc = h / ext
        recs.append((mid[name], px, py - 0.2 - 0.05 * h + base * sc, pz, rng.uniform(0, 6.283), 0.0, 0.0, sc))
        cols.append((0, px, py, pz, trunk_r(name, h), min(h, 10.0), float(mid[name])))
    n_hero = len(recs) - n_trees

    # --- boulders (2 m raster) ---
    B = cv2.imread(f"{M}/scatter/chattooga_boulders.png", cv2.IMREAD_UNCHANGED)
    br, bg = B[:, :, 2].astype(np.float32), B[:, :, 1]
    lam = br * 6.0 / 255.0 / 100.0 * 4.0
    n = rng.poisson(lam)
    rows, cs = np.nonzero(n)
    reps = n[rows, cs]
    rows = np.repeat(rows, reps); cs = np.repeat(cs, reps)
    x = (cs + rng.random(len(cs))) * 2.0
    z = (rows + rng.random(len(rows))) * 2.0
    ok = clear_ok(x, z)
    x, z, rows, cs = x[ok], z[ok], rows[ok], cs[ok]
    y = height(x, z)
    mix = {4: [(4, .10), (3, .25), (2, .35), (1, .30)], 3: [(3, .30), (2, .40), (1, .30)], 2: [(2, .5), (1, .5)], 1: [(1, 1.0)]}
    size_rng = {1: (0.4, 0.8), 2: (0.8, 1.5), 3: (1.5, 4.0), 4: (5.0, 12.0)}
    # map-data's rule (models_from_art.which_set): the flat slabs where the ground slot is 2 (lichen
    # sandstone) or around Rock City and the caprock pavements; the tumbled blocks everywhere else.
    tumbled = {1: ["boulder_small_block", "boulder_small_wedge"], 2: ["boulder_medium_cube", "boulder_medium_pillar"],
               3: ["boulder_large_tumbled", "boulder_large_split"], 4: ["boulder_giant_upright", "boulder_giant_wedge"]}
    flat = {1: "boulder_small", 2: "boulder_medium", 3: "boulder_large", 4: "boulder_giant"}
    GI = cv2.imread(f"{M}/ground/chattooga_ground_index.png", cv2.IMREAD_UNCHANGED)
    if GI.ndim == 3:
        GI = GI[:, :, 0]
    poi = json.load(open(f"{M}/poi/chattooga_poi.json"))
    flat_spots = [(p["pos_xyz"][0], p["pos_xyz"][2], 60.0) for p in poi["pois"] if p.get("type") == "caprock_pavement"]
    flat_spots += [(p["pos_xyz"][0], p["pos_xyz"][2], 120.0) for p in poi["landmarks"] if "rock city" in str(p.get("name", "")).lower()]

    def flat_here(x, z):
        r = min(int(z / 2), GI.shape[0] - 1); c = min(int(x / 2), GI.shape[1] - 1)
        if int(GI[r, c]) == 2:
            return True
        return any((x - fx) ** 2 + (z - fz) ** 2 < rr * rr for fx, fz, rr in flat_spots)
    for i in range(len(x)):
        mx = int(np.clip(bg[rows[i], cs[i]], 1, 4))
        opts = mix[mx]
        k = opts[rng.choice(len(opts), p=[w for _, w in opts])][0]
        size = rng.uniform(*size_rng[k])
        name = flat[k] if flat_here(x[i], z[i]) else tumbled[k][rng.integers(2)]
        _, base, ext = MODELS[name]
        sc = size / ext
        # Bury about a quarter of the block, more on a slope so the downhill edge of its base never shows.
        sink = 0.25 * size * MODELS[name][1] * 2 + min(0.5 * size * float(slope(x[i], z[i])), 0.6 * size)
        recs.append((mid[name], x[i], y[i] + base * sc - sink, z[i], rng.uniform(0, 6.283),
                     rng.normal(0, 0.12), rng.normal(0, 0.12), sc))
        if k >= 2:
            cols.append((1, x[i], y[i], z[i], 0.42 * size, 0.8 * size * MODELS[name][1] * 2, 0.0))
    n_boulders = len(recs) - n_trees - n_hero

    # rock shelters: the art kit's tilted slab, ~11 m long, its overhang facing downslope
    ground = json.load(open(f"{M}/ground/chattooga_ground.json"))
    for sh in ground.get("rock_shelters", []):
        px, py, pz = sh["pos_xyz"]
        dx, dz = sh.get("downslope_dir_xz", [1, 0])
        yaw = float(np.arctan2(-dz, dx))  # +X model axis toward downslope
        big = str(sh.get("kind", "")).startswith("rock house")
        sc = 14.0 if big else 11.0
        recs.append((mid["shelter_slab"], px, py + 0.24 * sc * 0.6, pz, yaw, 0.0, 0.0, sc))
    n_shelters = len(ground.get("rock_shelters", []))

    # --- small scatter by ground slot (2 m raster) ---
    G = cv2.imread(f"{M}/ground/chattooga_ground_index.png", cv2.IMREAD_UNCHANGED)
    slot_names = [s["name"] for s in ground["slots"]]
    per = spec["small_scatter_per_ground_slot_per_100m2"]
    log_keys = ("logs", "logs_jammed", "driftwood")
    rock_keys = ("small_mossy_stones", "mossy_stones", "small_scatter_rocks", "caprock_slabs", "flat_slabs", "limestone_chips")
    log_d = np.zeros(len(slot_names)); rock_d = np.zeros(len(slot_names)); chert_d = np.zeros(len(slot_names))
    for i, nm in enumerate(slot_names):
        d = per.get(nm, {})
        log_d[i] = sum(float(d.get(k, 0)) for k in log_keys) * a.log_density
        rock_d[i] = sum(float(d.get(k, 0)) for k in rock_keys) * a.rock_density
        chert_d[i] = float(d.get("chert_nodules_decor", 0))
    counts = {}
    loose = []   # small rocks become pickable stones in the game (x, y, z, yaw, size), not instancer decor
    for kind, dens in (("mossy_log", log_d), ("small_rock", rock_d), ("chert_decor", chert_d)):
        lam = dens[np.clip(G, 0, len(slot_names) - 1)] * 4.0 / 100.0
        n = rng.poisson(lam)
        rows, cs = np.nonzero(n)
        reps = n[rows, cs]
        rows = np.repeat(rows, reps); cs = np.repeat(cs, reps)
        x = (cs + rng.random(len(cs))) * 2.0
        z = (rows + rng.random(len(rows))) * 2.0
        ok = clear_ok(x, z)
        x, z = x[ok], z[ok]
        y = height(x, z)
        L = {"mossy_log": (3.0, 7.0), "small_rock": (0.15, 0.5), "chert_decor": (0.12, 0.3)}[kind]
        if kind == "small_rock":
            for i in range(len(x)):
                loose.append((x[i], y[i], z[i], rng.uniform(0, 6.283), rng.uniform(0.14, 0.3)))
            counts[kind] = int(len(x))
            continue
        for i in range(len(x)):
            size = rng.uniform(*L)
            _, base, ext = MODELS[kind]
            sc = size / ext
            recs.append((mid[kind], x[i], y[i] + base * sc * 0.5, z[i], rng.uniform(0, 6.283),
                         rng.normal(0, 0.05), rng.normal(0, 0.05), sc))
            if kind == "mossy_log":
                cols.append((2, x[i], y[i], z[i], 0.25, 0.5, recs[-1][4]))
        counts[kind] = int(len(x))

    os.makedirs(a.out, exist_ok=True)
    np.array(recs, dtype="<f4").tofile(f"{a.out}/instances.bin")
    np.array(cols, dtype="<f4").tofile(f"{a.out}/colliders.bin")
    np.array(loose, dtype="<f4").tofile(f"{a.out}/loose_stones.bin")
    per_model = np.bincount(np.array([r[0] for r in recs], dtype=int), minlength=len(names))
    def scene_for(nm):
        # Trees with their ground plates cut off (tools/clean_tree_bases.gd) when that's been run.
        stem = os.path.splitext(os.path.basename(MODELS[nm][0]))[0]
        clean = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "models", "clean", stem + ".scn")
        return f"res://assets/models/clean/{stem}.scn" if os.path.exists(clean) else "res://assets/models/" + MODELS[nm][0]
    table = [{"id": i, "name": nm, "glb": scene_for(nm),
              "range": RANGE.get(nm, TREE_RANGE), "count": int(per_model[i])} for i, nm in enumerate(names)]
    info = {"meshes": table, "tree_density": a.tree_density, "rock_density": a.rock_density,
            "counts": {"trees": n_trees, "hero_trees": n_hero, "boulders": n_boulders, "rock_shelters": n_shelters, **counts},
            "colliders": len(cols), "record_floats": 8, "collider_floats": 7}
    json.dump(info, open(f"{a.out}/instances.json", "w"), indent=1)
    print(json.dumps(info["counts"]), "colliders", len(cols))
    print({t["name"]: t["count"] for t in table if t["count"]})


if __name__ == "__main__":
    main()

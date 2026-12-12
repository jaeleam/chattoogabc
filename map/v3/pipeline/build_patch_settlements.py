"""Map v3 test patch v1.1: the beach act's settlements (Joe's Option A, Dec 12, 2026).

Usage: python3 build_patch_settlements.py <map_dir>     (map_dir = the repo's map/ folder)

Reads only the published v1 patch files (no work/ files), so it runs on any checkout with LFS pulled:
  v3/terrain/v3_patch_height_meters.exr, v3/water/v3_water_surface_meters.exr, v3/poi/v3_regions.png,
  v3/water/v3_crossings_and_deep_water.json
Writes v3/poi/v3_settlements.json: flattened pads (footprint polygon, level height, kind, danger), jetty lines,
the wreck and the new start beside it, the raid route, region danger levels and what is retired.

Each pad starts at the spec's rough spot and moves to the nearest place where its whole footprint (plus a 6 m
margin) is dry, above the tide, and flat enough to level without a big cut or fill. The terrain itself is not
changed here: the build flattens each pad to its level height with a blend of BLEND_M around it.
"""
import sys, json, math
import numpy as np
import OpenEXR
from PIL import Image

MAP = sys.argv[1] if len(sys.argv) > 1 else "map"
V3 = f"{MAP}/v3"
S = 2.0          # m per cell
Z0 = 2600.0      # first row of the patch
BLEND_M = 14.0   # the build blends each pad into the ground over this many metres


def read_exr(p):
    a = list(OpenEXR.File(p).parts[0].channels.values())[0].pixels
    return (a[:, :, 0] if a.ndim == 3 else a).astype(np.float64)


H = read_exr(f"{V3}/terrain/v3_patch_height_meters.exr")
W = read_exr(f"{V3}/water/v3_water_surface_meters.exr")
NZ, NX = H.shape
wet = W > -5
sea = W == 0.0
REG = np.array(Image.open(f"{V3}/poi/v3_regions.png"))   # 8 m, value = region id
REG_NAMES = {0: "sea", 1: "coast", 2: "swamp", 3: "beech_heart", 4: "south_lookout"}
cross = json.load(open(f"{V3}/water/v3_crossings_and_deep_water.json"))
# The middle crossing is the one that lands at the old trade camp (the other is the west causeway).
camp_xz = np.array(cross["boardwalk_pool"]["trade_camp_xz"], dtype=float)
middle = min((np.array(c, dtype=float) for c in cross["causeways"]),
             key=lambda c: float(np.hypot(*(c[-1] - camp_xz))))


def rc(x, z):
    return int(round((z - Z0) / S)), int(round(x / S))


def h_at(x, z):
    r, c = rc(x, z)
    return float(H[min(max(r, 0), NZ - 1), min(max(c, 0), NX - 1)])


def region_at(x, z):
    r, c = int((z - Z0) / 8), int(x / 8)
    return REG_NAMES.get(int(REG[min(max(r, 0), REG.shape[0] - 1), min(max(c, 0), REG.shape[1] - 1)]), "?")


def rect(cx, cz, w, d, yaw):
    """Footprint corners (x, z) of a w x d rectangle, yaw in degrees (0 = long side east-west)."""
    a = math.radians(yaw)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    out = []
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        out.append([round(cx + ux * w / 2 * sx + vx * d / 2 * sz, 1), round(cz + uz * w / 2 * sx + vz * d / 2 * sz, 1)])
    return out


def footprint_cells(cx, cz, w, d, yaw, margin):
    """Cell indices inside the rotated rectangle grown by margin."""
    a = math.radians(yaw)
    ux, uz = math.cos(a), math.sin(a)
    R = (math.hypot(w, d) / 2 + margin)
    r0, c0 = rc(cx - R, cz - R)
    r1, c1 = rc(cx + R, cz + R)
    r0, c0 = max(r0, 0), max(c0, 0)
    r1, c1 = min(r1, NZ - 1), min(c1, NX - 1)
    if r1 <= r0 or c1 <= c0:
        return None
    rr, cc = np.mgrid[r0:r1 + 1, c0:c1 + 1]
    x = cc * S - cx
    z = rr * S + Z0 - cz
    lu = x * ux + z * uz
    lv = -x * uz + z * ux
    m = (np.abs(lu) <= w / 2 + margin) & (np.abs(lv) <= d / 2 + margin)
    return rr[m], cc[m]


def score_site(cx, cz, w, d, yaw, min_y, max_relief):
    cells = footprint_cells(cx, cz, w, d, yaw, 6.0)
    if cells is None:
        return None
    r, c = cells
    if len(r) == 0 or wet[r, c].any():
        return None
    hs = H[r, c]
    if hs.min() < min_y:
        return None
    level = float(np.median(hs))
    relief = float(np.percentile(np.abs(hs - level), 95))
    if relief > max_relief:
        return None
    return level, relief


def find_site(nx, nz, w, d, yaw=0.0, search=500.0, step=10.0, min_y=1.2, max_relief=2.5, extra=None):
    """Nearest acceptable site to (nx, nz). extra(x, z) -> penalty in metres, or None to refuse the spot."""
    best = None
    n = int(search / step)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, z = nx + i * step, nz + j * step
            dist = math.hypot(x - nx, z - nz)
            if dist > search:
                continue
            pen = 0.0
            if extra:
                pen = extra(x, z)
                if pen is None:
                    continue
            for yw in (yaw, yaw + 30, yaw - 30, yaw + 60, yaw + 90):
                s = score_site(x, z, w, d, yw, min_y, max_relief)
                if s is None:
                    continue
                cost = dist + pen + s[1] * 20.0
                if best is None or cost < best[0]:
                    best = (cost, x, z, yw, s[0], s[1])
    if best is None:
        raise SystemExit(f"no site near ({nx}, {nz}) for {w}x{d}")
    return {"xz": [round(best[1], 1), round(best[2], 1)], "yaw_deg": float(best[3]),
            "level_y": round(best[4], 2), "relief_m": round(best[5], 2),
            "moved_m": round(math.hypot(best[1] - nx, best[2] - nz), 1)}


def dist_to_line(x, z, line):
    p = np.array([x, z])
    best = 1e9
    for a, b in zip(line[:-1], line[1:]):
        ab = b - a
        t = np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-9), 0, 1)
        best = min(best, float(np.hypot(*(a + t * ab - p))))
    return best


def jetty(px, pz, target, length_max=70.0):
    """A boat-landing line from the shore of `target` water (a cell mask) nearest (px, pz), straight out
    until the water is ~1.5 m deep."""
    r, c = rc(px, pz)
    R = 260
    rr, cc = np.mgrid[max(r - R, 0):min(r + R, NZ), max(c - R, 0):min(c + R, NX)]
    m = target[rr, cc]
    if not m.any():
        return None
    d2 = np.where(m, (rr - r) ** 2 + (cc - c) ** 2, 1 << 30)
    k = np.unravel_index(np.argmin(d2), d2.shape)
    sx, sz = float(cc[k] * S), float(rr[k] * S + Z0)
    dx, dz = sx - px, sz - pz
    L = math.hypot(dx, dz) or 1.0
    dx, dz = dx / L, dz / L
    start = [round(float(sx - dx * 8), 1), round(float(sz - dz * 8), 1)]   # 8 m back on the dry shore
    end = None
    for t in np.arange(4.0, length_max, 2.0):
        ex, ez = sx + dx * t, sz + dz * t
        r2, c2 = rc(ex, ez)
        if not (0 <= r2 < NZ and 0 <= c2 < NX):
            break
        end = [round(float(ex), 1), round(float(ez), 1)]
        if wet[r2, c2] and W[r2, c2] - H[r2, c2] > 1.5:
            break
    if end is None:
        return None
    wy = float(W[rc(*end)]) if wet[rc(*end)] else 0.0
    return {"points_xz": [start, end], "deck_y": round(wy + 1.0, 2), "width_m": 3.0,
            "length_m": round(math.hypot(end[0] - start[0], end[1] - start[1]), 1)}


# ---------- pads ----------
pads = []


def pad(pid, name, kind, nominal, w, d, danger, notes, **kw):
    s = find_site(nominal[0], nominal[1], w, d, **kw)
    poly = rect(s["xz"][0], s["xz"][1], w, d, s["yaw_deg"])
    p = {"id": pid, "name": name, "kind": kind, "center_xz": s["xz"], "size_m": [w, d], "yaw_deg": s["yaw_deg"],
         "footprint_xz": poly, "level_y": s["level_y"], "blend_m": BLEND_M, "danger": danger,
         "region": region_at(*s["xz"]), "spec_xz": list(nominal), "moved_from_spec_m": s["moved_m"],
         "cut_fill_p95_m": s["relief_m"], "notes": notes}
    pads.append(p)
    return p


def not_on_causeway(x, z):
    return None if dist_to_line(x, z, middle) < 40 else 0.0


village = pad("fishing_village", "the fishing village", "village", (3450, 9050), 120, 90, 1,
              "the start's home: the stranger is carried here from the wreck; boats on the beach",
              min_y=1.2)
seers = pad("seers_hut", "the seers' hut", "hut", (3500, 8550), 30, 24, 1,
            "the village seers live by the blue spring and sense the stranger's power; the class choice happens here",
            search=120, min_y=2.0)
town = pad("river_mouth_town", "the river-mouth town", "town", (6750, 9050), 250, 200, 1,
           "friendly trade town on the west bank of the river mouth: shops (some of the act's best gear), quests",
           extra=lambda x, z: 0.0 if x < 6982 else None, max_relief=3.0, min_y=1.0)
feats = json.load(open(f"{V3}/poi/v3_coast_features.json"))


def near_feature(items, lo, hi):
    """Only spots whose nearest feature (sinkhole or pine island) is lo..hi metres away, from its edge."""
    def rule(x, z):
        d = min(math.hypot(f["x"] - x, f["z"] - z) - f["radius_m"] for f in items)
        return 0.0 if lo <= d <= hi else None
    return rule


def nearest(items, xz):
    f = min(items, key=lambda f: math.hypot(f["x"] - xz[0], f["z"] - xz[1]))
    return {"xz": [f["x"], f["z"]], "radius_m": f["radius_m"],
            "dist_m": round(math.hypot(f["x"] - xz[0], f["z"] - xz[1]), 1)}


hv1 = pad("hostile_village_scrub", "the scrub-ridge village", "hostile_village", (800, 8000), 140, 110, 2,
          "hostile; on the west scrub ridges near the sinkholes, with a sink as its back door; its chief carries good gear",
          max_relief=3.0, search=800, extra=near_feature(feats["sinkholes"], 25, 140))
hv1["back_door_sinkhole"] = nearest(feats["sinkholes"], hv1["center_xz"])
hv2 = pad("hostile_village_prairie", "the prairie village", "hostile_village", (7350, 7750), 140, 110, 3,
          "hostile; on the east prairie beside a pine island; its chief carries good gear",
          max_relief=3.0, search=600, extra=near_feature(feats["pine_islands"], 20, 120))
hv2["pine_island"] = nearest(feats["pine_islands"], hv2["center_xz"])


def camp_rule(x, z):
    d = dist_to_line(x, z, middle)
    if d < 50 or d > 320:
        return None
    return 0.0 if region_at(x, z) == "swamp" else None


camp = pad("raider_camp", "the raiders' island camp", "raider_camp", (4500, 6700), 90, 70, 3,
           "a dry island beside the middle causeway; the captives are held here; the act's best loot. "
           "Front way in from the causeway, a sneakier way in through the cane",
           search=650, step=10.0, min_y=1.0, max_relief=2.0, extra=camp_rule)
watch = pad("causeway_watch_post", "the village watch post", "watch_post", (3990, 7620), 40, 30, 2,
            "the old swamp-edge trade camp, now the village's watch post on the causeway; the boardwalk pool is beside it",
            search=80)

# Jetty lines: the village's boat landing on the beach, the town's on the river mouth.
river = json.load(open(f"{V3}/water/v3_streams.json"))["streams"][0]   # the meltwater river (the spine)
mouth = river["points_xyz"][-1]
rr_all, cc_all = np.indices((NZ, NX), dtype=np.int32)
near_mouth = wet & ((cc_all * S - mouth[0]) ** 2 + (rr_all * S + Z0 - mouth[2]) ** 2 < 260.0 ** 2)
village["jetty"] = jetty(*village["center_xz"], target=sea)
town["jetty"] = jetty(*town["center_xz"], target=near_mouth, length_max=60.0)
del rr_all, cc_all

# ---------- the wreck and the new start ----------
def beach_rule(x, z):
    r, c = rc(x, z)
    if not (0 <= r < NZ and 0 <= c < NX):
        return None
    y = H[r, c]
    if wet[r, c] or y < 0.3 or y > 2.2:
        return None
    return 0.0


wreck_site = find_site(2400, 9200, 18, 6, yaw=20.0, search=300, step=6.0, min_y=0.3, max_relief=1.2, extra=beach_rule)
wx, wz = wreck_site["xz"]
# The start: a few metres up the beach (landward, away from the nearest sea) from the wreck.
r, c = rc(wx, wz)
R = 80
rr, cc = np.mgrid[max(r - R, 0):min(r + R, NZ), max(c - R, 0):min(c + R, NX)]
d2 = np.where(sea[rr, cc], (rr - r) ** 2 + (cc - c) ** 2, 1 << 30)
k = np.unravel_index(np.argmin(d2), d2.shape)
sx, sz = float(cc[k] * S), float(rr[k] * S + Z0)
dx, dz = wx - sx, wz - sz
L = math.hypot(dx, dz) or 1.0
start_x, start_z = float(wx + dx / L * 16.0), float(wz + dz / L * 16.0)
start_y = h_at(start_x, start_z)
facing = math.degrees(math.atan2(dx, dz))   # Godot yaw (forward = -sin, -cos): look back at the wreck and the sea
wreck = {"id": "wreck", "name": "the stranger's wreck", "kind": "wreck", "center_xz": [round(wx, 1), round(wz, 1)],
         "y": round(h_at(wx, wz), 2), "size_m": [18, 6], "yaw_deg": wreck_site["yaw_deg"], "danger": 1,
         "region": region_at(wx, wz), "spec_xz": [2400, 9200], "moved_from_spec_m": wreck_site["moved_m"],
         "notes": "a broken ship from across the sea, beached west of the village; not flattened"}
start = {"pos_xyz": [round(start_x, 1), round(start_y + 0.1, 2), round(start_z, 1)], "yaw_deg": round(facing, 1),
         "facing": "back toward the wreck and the sea", "replaces": "starts.act1_waking"}

# ---------- the raid route ----------
# From the north end of the middle causeway, down the causeway, past the watch post, across the prairie to the
# village. The camp spur leaves the causeway at its nearest point to the camp.
cw = middle.tolist()
if cw[0][1] > cw[-1][1]:
    cw = cw[::-1]   # north to south


def overland(a, b, step=40.0):
    """Points from a to b, nudged sideways around wet cells (spring pool, sinks) where needed."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(int(np.hypot(*(b - a)) / step), 1)
    out = []
    side = np.array([-(b - a)[1], (b - a)[0]]) / max(np.hypot(*(b - a)), 1e-9)
    for t in np.linspace(0, 1, n + 1)[1:]:
        p = a + (b - a) * t
        for off in (0, 20, -20, 40, -40, 60, -60, 90, -90):
            q = p + side * off
            r2, c2 = rc(*q)
            if 0 <= r2 < NZ and 0 <= c2 < NX and not wet[r2, c2]:
                p = q
                break
        out.append([round(float(p[0]), 1), round(float(p[1]), 1)])
    return out


route = [[round(x, 1), round(z, 1)] for x, z in cw]
route += overland(route[-1], watch["center_xz"])
route += overland(watch["center_xz"], village["center_xz"])
ci = int(np.argmin([math.hypot(p[0] - camp["center_xz"][0], p[1] - camp["center_xz"][1]) for p in cw]))
spur = [[round(cw[ci][0], 1), round(cw[ci][1], 1)], camp["center_xz"]]


def with_y(pts):
    return [[p[0], round(h_at(p[0], p[1]), 2), p[1]] for p in pts]


raid = {"name": "the raid route", "points_xyz": with_y(route), "camp_spur_xyz": with_y(spur),
        "length_m": round(sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(route[:-1], route[1:]))),
        "notes": "the raiders' way in from the north (down the middle causeway) and the player's way to the rescue"}

out = {
    "coord_note": "Godot X east, Z south, metres; v3 frame (8 x 10 km, NW-corner origin); patch covers Z 2600-10000",
    "version": "test patch v1.1 (Dec 12, 2026): beach act settlements, Joe's Option A",
    "pad_rule": "flatten each footprint to level_y; blend to the natural ground over blend_m outside it",
    "danger_scale": "1 = safe ... 5 = deadliest; drives the region difficulty lock (enemy strength and loot tier)",
    "region_danger": {"sea": 1, "coast": 1, "swamp": 3, "beech_heart": 2, "south_lookout": 3},
    "region_act": {"sea": 1, "coast": 1, "swamp": 2, "beech_heart": 3, "south_lookout": 3},
    "pads": pads,
    "wreck": wreck,
    "starts": {"act1_wreck": start,
               "act2_watch_post": {"pos_xyz": [watch["center_xz"][0], watch["level_y"] + 0.1, watch["center_xz"][1]],
                                   "note": "the swamp act begins at the causeway watch post"},
               "act3_start_at_base": {"pos_xyz": [3440.0, 63.39, 4200.0], "note": "unchanged from v1"}},
    "raid_route": raid,
    "retired": ["start/v3_coast_tutorial.json chapters 1-5 (survival tutorial spots)", "starts.act1_waking (the waking spring)"],
}
json.dump(out, open(f"{V3}/poi/v3_settlements.json", "w"), indent=1)
for p in pads:
    print(f"{p['id']:26s} {p['center_xz']} level {p['level_y']:6.2f}  moved {p['moved_from_spec_m']:6.1f} m  "
          f"cut/fill p95 {p['cut_fill_p95_m']:.2f}  {p['region']}  danger {p['danger']}"
          + (f"  jetty {p['jetty']['points_xz']}" if p.get("jetty") else ""))
print("wreck", wreck["center_xz"], "y", wreck["y"], "moved", wreck["moved_from_spec_m"], "start", start)
print("raid route", raid["length_m"], "m,", len(route), "points; camp spur", spur)

"""Map v3 (the coast test patch) into the build: Joe's switch from Map v2, Dec 12, 2026.

  python3 build_v3_inputs.py --map MAP_DIR --godot GODOT_DIR

The v3 patch covers Z 2600-10000 of the 8 x 10 km v3 frame. The game keeps the frame (NW corner at the origin,
so every v3 JSON position drops straight in) and pads the 1300 rows north of the patch: heights repeat the
patch's first row, every other layer is empty there, and the playable edge keeps the player out.

Two outputs:
1. A staging folder, GODOT/data/v3/, laid out like Map v2's map-data folder (chattooga_* names), so the existing
   tools (build_derived_maps.py, build_scatter_instances.py, build_minimap.py, build_map.gd) run on it unchanged:
     terrain/chattooga_height_carved_meters.exr (+ _16bit.png, meta.json)   padded, settlement pads flattened
     ground/chattooga_ground_control.png, chattooga_ground_index.png, chattooga_ground.json
     scatter/chattooga_trees.png, _undergrowth.png, _pickups.png, _keep_clear.png, _boulders.png (empty),
             chattooga_scatter.json, chattooga_hero_trees.json (empty)
     vegetation/chattooga_vegetation_index.png, water/chattooga_water_masks.png, poi/chattooga_poi.json
2. The game's own v3 files, GODOT/terrain/v3/:
     places.json, areas.bin (16 m), regions.bin (8 m), water_surface_4m.i16, sea_depth_8m.webp (the sea shader)
     layers/: chattooga_streams.json, chattooga_swamps.json (pool outlines traced from the water surface),
             chattooga_fauna.json, chattooga_poi.json, chattooga_ground.json, chattooga_bounds.json,
             chattooga_start.json (the wreck start), regions.json (act, danger, cold, start), v3_settlements.json,
             v3_sea.json
"""
import argparse, json, math, os, shutil
import numpy as np, cv2
import OpenEXR
from PIL import Image

Z0 = 2600.0
S = 2.0
FRAME_W, FRAME_H = 8000.0, 10000.0
PAD2 = int(Z0 / 2)    # rows of padding on 2 m rasters
PAD4 = int(Z0 / 4)
PAD8 = int(Z0 / 8)

REGION_NAMES = {0: "The Sea", 1: "The Coast", 2: "The Great Swamp", 3: "The Beech Heart", 4: "South Lookout"}
REGION_KEYS = {0: "sea", 1: "coast", 2: "swamp", 3: "beech_heart", 4: "south_lookout"}
# Cold until systems design rates the v3 regions: the coast is mild, the heart and the Lookout colder.
REGION_COLD = {"sea": 5, "coast": 0, "swamp": 5, "beech_heart": 10, "south_lookout": 20}
# New v3 vegetation zones borrow an old zone's animal weights until creature design re-keys them.
ZONE_ANALOG = {"coast_scrub": (11, "parkland"), "wet_prairie": (12, "grass_openings"),
               "pine_island": (13, "pine_savanna"), "beach_dunes": (14, None),
               "swamp_forest": (15, "bottomland_thicket"), "canebrake": (16, "bottomland_thicket"),
               "sedge_marsh": (17, "marsh")}


def read_exr(p):
    a = list(OpenEXR.File(p).parts[0].channels.values())[0].pixels
    return (a[:, :, 0] if a.ndim == 3 else a).astype(np.float32)


def write_exr(p, a):
    hdr = {"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}
    OpenEXR.File(hdr, {"R": np.ascontiguousarray(a.astype(np.float32))}).write(p)


def pad_rows(a, n, fill=0, edge=False):
    if edge:
        top = np.repeat(a[:1], n, axis=0)
    else:
        top = np.full((n,) + a.shape[1:], fill, dtype=a.dtype)
    return np.concatenate([top, a], axis=0)


def save_png(path, a):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cv2.imwrite(path, a)


def rgb_to_bgr(a):
    return a[:, :, ::-1].copy() if a.ndim == 3 else a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True)
    ap.add_argument("--godot", required=True)
    a = ap.parse_args()
    V3 = f"{a.map}/v3"
    ST = f"{a.godot}/data/v3"
    OUT = f"{a.godot}/terrain/v3"
    L = f"{OUT}/layers"
    for d in (ST, OUT, L):
        os.makedirs(d, exist_ok=True)
    J = lambda p: json.load(open(p))
    sett = J(f"{V3}/poi/v3_settlements.json")

    # ---------------- terrain: pad, flatten the settlement pads ----------------
    H = read_exr(f"{V3}/terrain/v3_patch_height_meters.exr")
    Wsurf = read_exr(f"{V3}/water/v3_water_surface_meters.exr")
    wet = Wsurf > -5
    NZ, NX = H.shape
    Hf = H.astype(np.float64).copy()
    for p in sett["pads"]:
        cx, cz = p["center_xz"]
        w, d = p["size_m"]
        yaw = math.radians(p["yaw_deg"])
        ux, uz = math.cos(yaw), math.sin(yaw)
        B = float(p.get("blend_m", 14.0))
        R = math.hypot(w, d) / 2 + B + 2
        r0, r1 = max(int((cz - R - Z0) / S), 0), min(int((cz + R - Z0) / S) + 1, NZ - 1)
        c0, c1 = max(int((cx - R) / S), 0), min(int((cx + R) / S) + 1, NX - 1)
        rr, cc = np.mgrid[r0:r1 + 1, c0:c1 + 1]
        x = cc * S - cx
        z = rr * S + Z0 - cz
        lu = np.abs(x * ux + z * uz) - w / 2
        lv = np.abs(-x * uz + z * ux) - d / 2
        dist = np.hypot(np.maximum(lu, 0), np.maximum(lv, 0))   # 0 inside the footprint
        t = np.clip(dist / B, 0, 1)
        wgt = 1 - t * t * (3 - 2 * t)                            # 1 inside, smooth to 0 at blend_m
        wgt[wet[rr, cc]] = 0.0                                   # never reshape water
        sub = Hf[r0:r1 + 1, c0:c1 + 1]
        Hf[r0:r1 + 1, c0:c1 + 1] = sub * (1 - wgt) + p["level_y"] * wgt
    Hp = pad_rows(Hf.astype(np.float32), PAD2, edge=True)
    os.makedirs(f"{ST}/terrain", exist_ok=True)
    write_exr(f"{ST}/terrain/chattooga_height_carved_meters.exr", Hp)
    hmax = float(Hp.max())
    cv2.imwrite(f"{ST}/terrain/chattooga_height_carved_16bit.png",
                (np.clip(Hp, 0, None) / hmax * 65535).round().astype(np.uint16))
    json.dump({"height_max_m": hmax, "height_min_m": float(Hp.min()), "note": "16-bit PNG clamps below 0 (sea floor)"},
              open(f"{ST}/terrain/meta.json", "w"))
    print(f"terrain: {Hp.shape[1]}x{Hp.shape[0]} px, {Hp.min():.2f}..{hmax:.2f} m; {len(sett['pads'])} pads flattened")

    # ---------------- ground ----------------
    gc = np.array(Image.open(f"{V3}/ground/v3_ground_control.png").convert("RGB"))
    save_png(f"{ST}/ground/chattooga_ground_control.png", rgb_to_bgr(pad_rows(gc, PAD2)))
    gi = np.array(Image.open(f"{V3}/ground/v3_ground_index.png"))
    save_png(f"{ST}/ground/chattooga_ground_index.png", pad_rows(gi, PAD2))
    g = J(f"{V3}/ground/v3_ground.json")
    for sl in g["slots"]:
        sl["fallback_slot_until_made"] = sl.get("fallback_slot")
    g["rock_shelters"] = []
    json.dump(g, open(f"{ST}/ground/chattooga_ground.json", "w"), indent=1)
    json.dump(g, open(f"{L}/chattooga_ground.json", "w"), indent=1)

    # ---------------- scatter ----------------
    pad_fill = {"trees": 0, "undergrowth": 0, "pickups": 0}
    for nm in ("trees", "undergrowth", "pickups"):
        im = np.array(Image.open(f"{V3}/scatter/v3_{nm}.png").convert("RGB"))
        save_png(f"{ST}/scatter/chattooga_{nm}.png", rgb_to_bgr(pad_rows(im, PAD4, pad_fill[nm])))
    kc = np.array(Image.open(f"{V3}/scatter/v3_keep_clear.png").convert("RGB"))
    # Settlements: no trees, shrubs or big scatter on a pad or within 8 m of it (the grey boxes stand there).
    for p in sett["pads"]:
        w, d = p["size_m"]
        poly = np.array([[(x) / S, (z - Z0) / S] for x, z in p["footprint_xz"]], np.float32)
        ctr = poly.mean(axis=0)
        grow = (np.hypot(w, d) / 2 + 8) / (np.hypot(w, d) / 2)
        poly = ((poly - ctr) * grow + ctr).round().astype(np.int32)
        r = kc[:, :, 0].copy()
        cv2.fillPoly(r, [poly], 255)
        kc[:, :, 0] = r
    wx, wz = sett["wreck"]["center_xz"]
    r = kc[:, :, 0].copy()
    cv2.circle(r, (int(wx / S), int((wz - Z0) / S)), 12, 255, -1)
    kc[:, :, 0] = r
    kcp = pad_rows(kc, PAD2, 255)
    save_png(f"{ST}/scatter/chattooga_keep_clear.png", rgb_to_bgr(kcp))
    save_png(f"{ST}/scatter/chattooga_boulders.png", np.zeros((Hp.shape[0], Hp.shape[1], 3), np.uint8))
    sc = J(f"{V3}/scatter/v3_scatter.json")
    v2sc = J(f"{a.map}/scatter/chattooga_scatter.json")
    per = dict(v2sc.get("small_scatter_per_ground_slot_per_100m2", {}))
    # The coast's own slots: driftwood on the beach, a few logs in the scrub and swamp; no stones (map data:
    # coast stones only at the spring run and the sinks, which are pickups already).
    per.update({"beach_sand": {"driftwood": 0.6}, "scrub_sand": {"logs": 0.3}, "wet_prairie": {"logs": 0.1},
                "swamp_muck": {"logs_jammed": 0.8}, "dune_grass_sand": {"driftwood": 0.2}, "sea_floor": {}})
    sc["small_scatter_per_ground_slot_per_100m2"] = per
    json.dump(sc, open(f"{ST}/scatter/chattooga_scatter.json", "w"), indent=1)
    json.dump({"hero_trees": []}, open(f"{ST}/scatter/chattooga_hero_trees.json", "w"))

    # ---------------- vegetation ----------------
    vi = np.array(Image.open(f"{V3}/vegetation/v3_vegetation_index.png"))
    save_png(f"{ST}/vegetation/chattooga_vegetation_index.png", pad_rows(vi, PAD2))

    # ---------------- water ----------------
    sea = Wsurf == 0.0
    # Flowing or standing water other than the sea, for gathering (reed banks, wet ground): R = flowing, G = swamp.
    masks = np.zeros((NZ, NX, 3), np.uint8)
    flat_water = np.zeros_like(wet)
    # Trace each standing body of water (not the sea) as a flat pool at its median surface, the way Map v2's
    # swamps are drawn. Sloped bodies (the river, creeks) are drawn as ribbons from the stream lines instead.
    lab_n, lab = cv2.connectedComponents((wet & ~sea).astype(np.uint8), connectivity=8)
    swamps = []
    for i in range(1, lab_n):
        m = lab == i
        n = int(m.sum())
        if n < 30:   # under 120 m2: puddles the stream ribbons or the terrain cover
            continue
        ys = Wsurf[m]
        if float(ys.max() - ys.min()) > 0.6:
            continue
        flat_water |= m
        cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for ctr in cs:
            if cv2.contourArea(ctr) < 20:
                continue
            ap_ = cv2.approxPolyDP(ctr, 1.0, True)[:, 0, :]
            if len(ap_) < 3:
                continue
            swamps.append({"outline_xz": [[round(float(c) * S + 1.0, 1), round(float(r) * S + Z0 + 1.0, 1)] for c, r in ap_],
                           "water_y": round(float(np.median(ys)), 2), "area_m2": round(float(cv2.contourArea(ctr)) * 4.0)})
    masks[:, :, 1] = np.where(flat_water, 255, 0)
    masks[:, :, 2] = np.where(wet & ~sea & ~flat_water, 255, 0)
    save_png(f"{ST}/water/chattooga_water_masks.png", pad_rows(masks, PAD2))   # BGR: R channel = index 2
    json.dump({"swamps": swamps, "note": "v3: each standing water body traced from v3_water_surface_meters.exr"},
              open(f"{L}/chattooga_swamps.json", "w"))
    shutil.copy(f"{V3}/water/v3_streams.json", f"{L}/chattooga_streams.json")
    shutil.copy(f"{V3}/water/v3_sea.json", f"{L}/v3_sea.json")
    # Water surface at 4 m (cm, int16; -32768 = dry), for swimming and drinking: the highest wet 2 m cell of each 4.
    Wc = np.where(wet, Wsurf, -1e9)
    W4 = Wc.reshape(NZ // 2, 2, NX // 2, 2).max(axis=(1, 3))
    w4 = np.where(W4 > -1e8, np.round(W4 * 100), -32768).astype("<i2")
    w4 = pad_rows(w4, PAD4, -32768)
    w4.tofile(f"{OUT}/water_surface_4m.i16")
    cv2.imwrite(f"{ST}/sea_mask.png", pad_rows(sea.astype(np.uint8) * 255, PAD2))   # for the minimap only
    # The sea's outline for the water plane: the sea cells grown 6 m under the beach (so no seam shows at the
    # waterline; the beach hides the rest), plus open water out past the south edge to the horizon.
    seag = cv2.dilate(sea.astype(np.uint8), np.ones((7, 7), np.uint8))
    cs, _ = cv2.findContours(seag, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    outlines = []
    for ctr in sorted(cs, key=cv2.contourArea, reverse=True):
        if cv2.contourArea(ctr) < 50:
            continue
        ap_ = cv2.approxPolyDP(ctr, 1.0, True)[:, 0, :]
        outlines.append([[round(float(c) * S + 1.0, 1), round(float(r) * S + Z0 + 1.0, 1)] for c, r in ap_])
    # Sea depth for the water shader (colour and the foam where waves run in), 8 m cells over the whole frame:
    # value = depth in metres * 64, capped at 4 m (255). Dry or inland cells read 0.
    dep = np.where(sea, np.clip(-H, 0, 3.98), 0.0)
    dep8 = dep.reshape(NZ // 4, 4, NX // 4, 4).max(axis=(1, 3))
    # WebP (lossless), not PNG: the repo keeps PNGs in LFS, and these small game files don't need it.
    cv2.imwrite(f"{OUT}/sea_depth_8m.webp", pad_rows(np.round(dep8 * 64).astype(np.uint8), PAD8),
                [cv2.IMWRITE_WEBP_QUALITY, 101])
    json.dump({"coord_note": "v3 frame", "sea_level_y": 0.0, "outlines_xz": outlines,
               "depth_map": "sea_depth_8m.webp", "depth_map_rect_xz": [0.0, 0.0, float(NX // 4 * 8), float((NZ // 4 + PAD8) * 8)],
               "open_sea_xz": [[-12000.0, FRAME_H - 4.0], [20000.0, FRAME_H - 4.0], [20000.0, FRAME_H + 30000.0],
                               [-12000.0, FRAME_H + 30000.0]]},
              open(f"{L}/sea_outline.json", "w"))
    print(f"water: {len(swamps)} standing pools traced, 4 m surface {w4.shape[1]}x{w4.shape[0]}")

    # ---------------- regions, places ----------------
    reg = np.array(Image.open(f"{V3}/poi/v3_regions.png"))
    regp = pad_rows(reg, PAD8, 4)   # the padded north reads as South Lookout (the player can't get there)
    world_x = (NX - 1) * S
    reg_w = int(math.ceil((world_x + 2.0) / 8.0))
    rb = np.zeros((regp.shape[0], reg_w), np.uint8)
    rb[:, :regp.shape[1]] = regp[:, :reg_w]
    rb.tofile(f"{OUT}/regions.bin")
    area = regp[::2, ::2]       # 16 m
    (area + 1).astype(np.uint8).tofile(f"{OUT}/areas.bin")
    area_names = [""] + [REGION_NAMES[i] for i in range(5)]
    rdanger = sett["region_danger"]
    ract = sett["region_act"]
    starts = sett["starts"]
    start_by_key = {"coast": starts["act1_wreck"]["pos_xyz"], "sea": starts["act1_wreck"]["pos_xyz"],
                    "swamp": starts["act2_watch_post"]["pos_xyz"], "beech_heart": starts["act3_start_at_base"]["pos_xyz"],
                    "south_lookout": starts["act3_start_at_base"]["pos_xyz"]}
    regions = []
    for rid, key in REGION_KEYS.items():
        m = (reg == rid).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for ctr in cs:
            if cv2.contourArea(ctr) < 40:     # under ~0.26 km2
                continue
            ap_ = cv2.approxPolyDP(ctr, 1.5, True)[:, 0, :]
            regions.append({"id": key, "name": REGION_NAMES[rid], "act": int(ract[key]), "danger": int(rdanger[key]),
                            "cold": REGION_COLD[key], "start": start_by_key[key],
                            "poly": [[round(float(c) * 8 + 4, 1), round(float(r) * 8 + 4 + Z0, 1)] for c, r in ap_]})
    # Settle overlaps the way the HUD reads them: a point takes the first region that holds it. Small regions
    # (islands of one region inside another) first.
    regions.sort(key=lambda r: cv2.contourArea(np.array(r["poly"], np.float32)))
    json.dump({"coord_note": "v3 frame", "source": "map/v3/poi/v3_regions.png + v3_settlements.json (danger, act)",
               "regions": regions}, open(f"{L}/regions.json", "w"))
    streams = J(f"{V3}/water/v3_streams.json")["streams"]
    creeks = [{"name": s["name"], "points": [[p[0], p[2]] for p in s["points_xyz"][::4]]} for s in streams if s.get("name")]
    springs = J(f"{V3}/water/v3_springs.json")["springs"]
    places = {"area_names": area_names, "area_cell_m": 16.0, "area_size": [int(area.shape[1]), int(area.shape[0])],
              "towns": [], "creeks": creeks,
              "springs": [{"name": s["name"], "xz": s["center_xz"]} for s in springs],
              "ways_up": [], "ridgelines": []}
    json.dump(places, open(f"{OUT}/places.json", "w"))

    # The gameplay layer: regions with danger (readout), landmarks, the coast features as POIs.
    lms = J(f"{V3}/poi/v3_landmarks.json")["landmarks"]
    for lm in lms:
        lm.setdefault("silhouette_height_m", 0.0)   # label only: the shell is a real (small) thing
    feats = J(f"{V3}/poi/v3_coast_features.json")
    Hh = lambda x, z: float(Hf[min(max(int((z - Z0) / S), 0), NZ - 1), min(max(int(x / S), 0), NX - 1)])
    pois = [{"type": "sinkhole", "pos_xyz": [s["x"], Hh(s["x"], s["z"]), s["z"]]} for s in feats["sinkholes"]]
    pois += [{"type": "pine_island", "pos_xyz": [s["x"], Hh(s["x"], s["z"]), s["z"]]} for s in feats["pine_islands"]]
    poi = {"regions": [{"id": rid, "name": REGION_NAMES[rid], "gameplay": key, "danger_1to5": int(rdanger[key])}
                       for rid, key in REGION_KEYS.items()],
           "landmarks": lms, "pois": pois}
    json.dump(poi, open(f"{L}/chattooga_poi.json", "w"), indent=1)
    os.makedirs(f"{ST}/poi", exist_ok=True)
    json.dump(poi, open(f"{ST}/poi/chattooga_poi.json", "w"))

    # ---------------- fauna (animals read species and zone weights from here) ----------------
    fa = J(f"{a.map}/fauna/chattooga_fauna.json")
    for zn, (zid, analog) in ZONE_ANALOG.items():
        fa["zone_ids"][zn] = zid
        for sp in fa["species"]:
            if analog and analog in sp.get("zones", {}):
                sp["zones"][zn] = sp["zones"][analog]
    feats_out = [{"type": "spring", "name": s["name"], "pos_xyz": [s["center_xz"][0], s["water_y"], s["center_xz"][1]]}
                 for s in springs]
    burrows = J(f"{V3}/fauna/v3_burrows.json")["burrows"]
    feats_out += [{"type": "den", "species": "beautiful_armadillo", "pos_xyz": b["pos_xyz"]} for b in burrows[::4]]
    ford = J(f"{V3}/water/v3_crossings_and_deep_water.json")["ford_xz"]
    feats_out.append({"type": "ford", "pos_xyz": [ford[0], Hh(*ford), ford[1]]})
    for lm in lms:
        if "herd" in lm.get("name", "").lower() or lm.get("kind") == "grazing":
            feats_out.append({"type": "grazing_ground", "pos_xyz": lm["pos_xyz"]})
    fa["features"] = feats_out
    fa["trails"] = []
    fa["ridgelines"] = []
    fa["coord_note"] = "v3 frame; species and zone weights from Map v2 (v3 zones 11-17 borrow an old zone's weights)"
    json.dump(fa, open(f"{L}/chattooga_fauna.json", "w"))

    # ---------------- playable edge, start ----------------
    m = 20.0
    bounds = {"coord_note": "v3 frame: the patch (Z 2600-10000) less a 20 m margin",
              "playable_polygon_xz": [[m, Z0 + m], [world_x - m, Z0 + m], [world_x - m, FRAME_H - m], [m, FRAME_H - m]]}
    json.dump(bounds, open(f"{L}/chattooga_bounds.json", "w"))
    st = starts["act1_wreck"]
    spring = springs[0]
    village = next(p for p in sett["pads"] if p["id"] == "fishing_village")
    seers = next(p for p in sett["pads"] if p["id"] == "seers_hut")
    sx, sy, sz = st["pos_xyz"]
    rng = np.random.default_rng(12)
    sticks = []
    for _ in range(8):   # driftwood sticks along the beach by the wreck
        x, z = sx + rng.uniform(-40, 40), sz + rng.uniform(-12, 12)
        if not wet[int((z - Z0) / S), int(x / S)]:
            sticks.append([round(x, 1), round(Hh(x, z) + 0.05, 2), round(z, 1)])
    start = {"coord_note": "v3 frame", "chosen": "Joe's Option A (Dec 12): the stranger wakes beside the wreck",
             "spawn": {"pos_xyz": st["pos_xyz"], "yaw_deg": st["yaw_deg"], "facing": st["facing"]},
             "arrival_text": "You wake on wet sand beside the wreck of your ship. Smoke rises from a village to the east.",
             "spring": {"pos_xyz": [spring["center_xz"][0], spring["water_y"], spring["center_xz"][1]], "note": spring["name"]},
             "starter_pickups": {"sticks": sticks},
             "safe_start": {"radius_m": 400, "minutes": 20},
             "first_goals": [
                 {"name": "the fishing village", "pos_xyz": [village["center_xz"][0], village["level_y"], village["center_xz"][1]],
                  "why": "smoke on the beach to the east"},
                 {"name": "the seers' hut", "pos_xyz": [seers["center_xz"][0], seers["level_y"], seers["center_xz"][1]],
                  "why": "the seers at the blue spring have been waiting for you"}]}
    json.dump(start, open(f"{L}/chattooga_start.json", "w"), indent=1)
    shutil.copy(f"{V3}/poi/v3_settlements.json", f"{L}/v3_settlements.json")
    print(f"regions: {len(regions)} polygons; places: {len(creeks)} named waters; start {st['pos_xyz']}")


if __name__ == "__main__":
    main()

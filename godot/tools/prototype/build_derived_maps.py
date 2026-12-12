"""Derived maps the game reads, from a map-data checkout. Run after every map-data sync.

  python3 build_derived_maps.py --map MAP_DIR --godot GODOT_DIR

Writes:
  GODOT/data/ground/control_terrain3d.bin  uint32 Terrain3D control (base<<27 | overlay<<22 | blend<<14),
                                           from ground/chattooga_ground_control.png (R base, G overlay, B blend)
  GODOT/terrain/v2/keep_clear_4m.bin       1 byte per 4 m: nonzero = kept clear (from scatter keep-clear R)
  GODOT/terrain/v2/pickups_8m.bin          2 bytes per 8 m: sticks, stones (value/10 per 100 m2)
  GODOT/terrain/v2/no_grass_2m.bits       1 bit per 2 m: no grass here (keep-clear G), row-major, MSB first
  GODOT/terrain/v2/grass_4m.bin            1 byte per 4 m: undergrowth R (tufts per 100 m2 = R * 0.5)
  GODOT/terrain/v2/vegetation_16m.bin      1 byte per 16 m: vegetation zone id
  GODOT/terrain/v2/player_maps.json        sizes of the above
"""
import argparse, json, os
import numpy as np, cv2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--name", default="v2", help="map folder under GODOT/terrain/ (v3: --map GODOT/data/v3)")
    a = ap.parse_args()
    M, G = a.map, a.godot
    out = f"{G}/terrain/{a.name}"

    c = cv2.imread(f"{M}/ground/chattooga_ground_control.png", cv2.IMREAD_UNCHANGED)
    R, Gc, B = c[:, :, 2].astype(np.uint32), c[:, :, 1].astype(np.uint32), c[:, :, 0].astype(np.uint32)
    ctrl = (R << 27) | (Gc << 22) | (B << 14)
    os.makedirs(f"{G}/data/ground", exist_ok=True)
    ctrl.astype(np.uint32).tofile(f"{G}/data/ground/control_terrain3d.bin" if a.name == "v2"
                                  else f"{G}/data/ground/control_terrain3d_{a.name}.bin")

    kc = cv2.imread(f"{M}/scatter/chattooga_keep_clear.png", cv2.IMREAD_UNCHANGED)
    # G = 255: no grass either (water, trail treads, ways up, camp centres), at 2 m, one bit per cell.
    np.packbits((kc[:, :, 1] >= 128).astype(np.uint8), axis=None).tofile(f"{out}/no_grass_2m.bits")
    k = kc[:, :, 2]   # 2 m
    h4, w4 = k.shape[0] // 2, k.shape[1] // 2
    k4 = k[: h4 * 2, : w4 * 2].reshape(h4, 2, w4, 2).max(axis=(1, 3))
    (k4 >= 128).astype(np.uint8).tofile(f"{out}/keep_clear_4m.bin")

    p = cv2.imread(f"{M}/scatter/chattooga_pickups.png", cv2.IMREAD_UNCHANGED)                # 4 m
    h8, w8 = p.shape[0] // 2, p.shape[1] // 2
    p8 = p[: h8 * 2, : w8 * 2].reshape(h8, 2, w8, 2, 3).mean(axis=(1, 3))
    np.stack([p8[:, :, 2], p8[:, :, 1]], axis=-1).round().astype(np.uint8).tofile(f"{out}/pickups_8m.bin")

    u = cv2.imread(f"{M}/scatter/chattooga_undergrowth.png", cv2.IMREAD_UNCHANGED)
    u[:, :, 2].copy().tofile(f"{out}/grass_4m.bin")

    v = cv2.imread(f"{M}/vegetation/chattooga_vegetation_index.png", cv2.IMREAD_UNCHANGED)
    v[4::8, 4::8].astype(np.uint8).tofile(f"{out}/vegetation_16m.bin")

    # Gatherable spots (tier 1 spec) at 8 m: [reed bank, wet ground for gourd vines, sapling density 0-255].
    wm = cv2.imread(f"{M}/water/chattooga_water_masks.png", cv2.IMREAD_UNCHANGED)
    water = ((wm[:, :, 2] > 0) | (wm[:, :, 1] > 0)).astype(np.uint8)           # 2 m: flowing water or swamp
    near = cv2.dilate(water, np.ones((5, 5), np.uint8))                          # within ~4 m of it
    bank = (near > 0) & (water == 0)
    veg2 = v                                                                     # 2 m vegetation zones
    wet = bank & np.isin(veg2, [5, 6, 3, 4])
    def pool8(a):   # any-true over each 8 m cell
        hh, ww = a.shape[0] // 4, a.shape[1] // 4
        return a[: hh * 4, : ww * 4].reshape(hh, 4, ww, 4).max(axis=(1, 3))
    T = cv2.imread(f"{M}/scatter/chattooga_trees.png", cv2.IMREAD_UNCHANGED)[:, :, 2].astype(np.float32)   # 4 m, trees/ha / 2
    t8 = cv2.resize(T, (T.shape[1] // 2, T.shape[0] // 2), interpolation=cv2.INTER_AREA)
    tb = cv2.blur(t8, (9, 9))
    # Saplings come up at edges and in openings: some trees nearby, but not a closed canopy.
    edge = np.clip(1.0 - np.abs(tb - 35.0) / 35.0, 0, 1) * (tb > 3)
    # Standing saplings: map-data's own layer now (cfa33d0): pickups B channel x 0.1 = saplings per 100 m2, 4 m grid.
    # Stored as the raw B value averaged over each 8 m cell.
    ph, pw = p.shape[0] // 2, p.shape[1] // 2
    s8 = p[: ph * 2, : pw * 2, 0].reshape(ph, 2, pw, 2).mean(axis=(1, 3)).round().astype(np.uint8)
    r8, w8b = pool8(bank.astype(np.uint8)), pool8(wet.astype(np.uint8))
    hh = min(r8.shape[0], s8.shape[0]); ww = min(r8.shape[1], s8.shape[1])
    np.stack([r8[:hh, :ww], w8b[:hh, :ww], s8[:hh, :ww]], axis=-1).astype(np.uint8).tofile(f"{out}/gather_8m.bin")
    json.dump({"gather_8m": [ww, hh], "no_grass_2m": [kc.shape[1], kc.shape[0]], "keep_clear_4m": [w4, h4], "pickups_8m": [w8, h8],
               "pickups_scale": "value/10 = per 100 m2; channels sticks, stones"},
              open(f"{out}/player_maps.json", "w"))
    print(f"derived maps: control {c.shape[1]}x{c.shape[0]}, keep-clear {w4}x{h4}, pickups {w8}x{h8}, "
          f"grass {u.shape[1]}x{u.shape[0]}, vegetation {v[4::8, 4::8].shape[::-1]}")


if __name__ == "__main__":
    main()

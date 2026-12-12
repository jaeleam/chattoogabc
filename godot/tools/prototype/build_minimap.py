"""Draws the in-game map image for one map: hillshade, water, swamps, playable edge,
ways up, ridge paths and town names. Covers the whole map, NW corner top-left.

  python3 build_minimap.py --heights H_16BIT.png --hmax 377.1 --layers DIR --places PLACES.json --out OUT.png [--width 1600]
"""
import argparse, json, os
import numpy as np, cv2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--heights", required=True)
    ap.add_argument("--hmax", type=float, required=True)
    ap.add_argument("--layers", required=True)
    ap.add_argument("--places", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--sea-mask", default="", help="PNG, nonzero = sea (Map v3), at the heightmap's size")
    ap.add_argument("--blank-north-m", type=float, default=0.0, help="grey out the map north of this Z (v3: 2600)")
    a = ap.parse_args()
    H = cv2.imread(a.heights, cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535 * a.hmax
    rows, cols = H.shape
    world_w, world_h = (cols - 1) * 2.0, (rows - 1) * 2.0
    W = a.width
    Hh = int(round(W * world_h / world_w))
    h = cv2.resize(H, (W, Hh), interpolation=cv2.INTER_AREA)
    px = world_w / W  # meters per map pixel
    gy, gx = np.gradient(h, px)
    shade = np.clip(0.55 + (-gx - gy) * 0.35 / np.sqrt(1 + gx**2 + gy**2), 0, 1)
    t = np.clip(h / a.hmax, 0, 1)[..., None]
    low = np.array([0.55, 0.60, 0.50]); high = np.array([0.80, 0.74, 0.60])  # RGB
    rgb = (low * (1 - t) + high * t) * shade[..., None]
    img = np.ascontiguousarray((rgb[..., ::-1] * 255).clip(0, 255).astype(np.uint8))  # BGR
    if a.sea_mask:
        sea = cv2.resize(cv2.imread(a.sea_mask, cv2.IMREAD_GRAYSCALE), (W, Hh), interpolation=cv2.INTER_AREA) > 127
        img[sea] = (150, 115, 70)

    if a.blank_north_m > 0:
        img[: int(round(a.blank_north_m / px))] = (150, 150, 145)

    def P(x, z):
        return int(round(x / px)), int(round(z / px))

    def lines(pts, color, thick):
        p = np.array([P(q[0], q[-1]) for q in pts], np.int32)
        if len(p) > 1:
            cv2.polylines(img, [p], False, color, thick, cv2.LINE_AA)

    L = lambda f: json.load(open(f"{a.layers}/{f}")) if os.path.exists(f"{a.layers}/{f}") else {}
    for sw in L("chattooga_swamps.json").get("swamps", []):
        p = np.array([P(*q) for q in sw["outline_xz"]], np.int32)
        cv2.fillPoly(img, [p], (110, 120, 70), cv2.LINE_AA)
    for s in L("chattooga_streams.json")["streams"]:
        lines(s["points_xyz"], (150, 110, 60), 3 if s.get("order", 1) >= 6 else (2 if s.get("order", 1) >= 5 else 1))
    fauna = L("chattooga_fauna.json")
    for r in fauna.get("ridgelines", []):
        lines(r["points_xyz"], (40, 140, 230), 1)
    for r in L("chattooga_escarpment.json").get("routes", []):
        lines(r["points_xyz"], (40, 220, 255), 2)
        b = P(r["bottom_xyz"][0], r["bottom_xyz"][2])
        cv2.putText(img, f"Way up {r['id']}", (b[0] + 6, b[1] + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (20, 20, 20), 3, cv2.LINE_AA)
        cv2.putText(img, f"Way up {r['id']}", (b[0] + 6, b[1] + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (40, 220, 255), 1, cv2.LINE_AA)
    poly = np.array([P(*q) for q in L("chattooga_bounds.json")["playable_polygon_xz"]], np.int32)
    cv2.polylines(img, [poly], True, (245, 245, 245), 2, cv2.LINE_AA)
    poi = L("chattooga_poi.json")
    for lm in poi.get("landmarks", []):
        p = P(lm["pos_xyz"][0], lm["pos_xyz"][2])
        cv2.drawMarker(img, p, (60, 60, 230), cv2.MARKER_TRIANGLE_UP, 12, 2, cv2.LINE_AA)
        for col, th in (((255, 255, 255), 3), ((60, 60, 200), 1)):
            cv2.putText(img, lm["name"], (p[0] + 7, p[1] + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, col, th, cv2.LINE_AA)
    for r in L("chattooga_ground.json").get("rock_shelters", []):
        cv2.circle(img, P(r["pos_xyz"][0], r["pos_xyz"][2]), 3, (200, 120, 230), -1, cv2.LINE_AA)
    places = json.load(open(a.places))
    for t_ in places["towns"]:
        x, z = t_["xz"]
        if 0 <= x <= world_w and 0 <= z <= world_h:
            p = P(x, z)
            cv2.circle(img, p, 3, (30, 30, 30), -1)
            for col, th in (((255, 255, 255), 3), ((30, 30, 30), 1)):
                cv2.putText(img, f"({t_['name']})", (p[0] + 5, p[1] - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, col, th, cv2.LINE_AA)
    # km grid ticks along the top and left edges
    for km in range(0, int(world_w // 1000) + 1):
        x = int(km * 1000 / px)
        cv2.line(img, (x, 0), (x, 8), (30, 30, 30), 1)
    for km in range(0, int(world_h // 1000) + 1):
        z = int(km * 1000 / px)
        cv2.line(img, (0, z), (8, z), (30, 30, 30), 1)
    cv2.imwrite(a.out, img, [cv2.IMWRITE_WEBP_QUALITY, 92] if a.out.endswith(".webp") else [])
    json.dump({"world_w": world_w, "world_h": world_h, "width": W, "height": Hh},
              open(os.path.splitext(a.out)[0] + ".json", "w"))
    print(f"wrote {a.out} {W}x{Hh} ({px:.2f} m/px)")


if __name__ == "__main__":
    main()

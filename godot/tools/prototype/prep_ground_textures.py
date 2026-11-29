"""Turns the art chat's ground textures into Terrain3D texture packs.

  python3 prep_ground_textures.py IN_DIR OUT_DIR [--size 1024]

For each ground_*.png:
  1. Make it tile: cross-fade with a half-offset copy using a feathered cross mask,
     which moves the edge seams into the middle and heals them there.
  2. Height from blurred luminance (dark gaps low, bright stones high).
  3. Write <name>_albedo_height.png (RGB albedo, A height) and
     <name>_normal_rough.png (RGB OpenGL normal, A roughness), the packing Terrain3D expects.
"""
import sys, os, glob
import numpy as np, cv2

ROUGH = {"plateau_duff": 0.92, "sandy_opening": 0.88, "lichen_sandstone": 0.82,
         "boulder_field": 0.85, "seep_moss": 0.55, "limestone_rubble": 0.8}
NORMAL_STRENGTH = 2.5


def make_tileable(a):
    h, w = a.shape[:2]
    shifted = np.roll(np.roll(a, h // 2, axis=0), w // 2, axis=1)
    y = np.abs(np.linspace(-1, 1, h))[:, None]
    x = np.abs(np.linspace(-1, 1, w))[None, :]
    # weight of the shifted copy: 1 near the original edges, 0 in the middle
    edge = np.clip((np.maximum(x, y) - 0.55) / 0.35, 0, 1)
    edge = edge * edge * (3 - 2 * edge)
    return (a * (1 - edge[..., None]) + shifted * edge[..., None]).astype(np.float32)


def seam_ratio(a):
    inner = np.mean(np.abs(a[:, 1:] - a[:, :-1])) + 1e-6
    return np.mean(np.abs(a[:, 0] - a[:, -1])) / inner, np.mean(np.abs(a[0] - a[-1])) / inner


def main():
    src, dst = sys.argv[1], sys.argv[2]
    size = int(sys.argv[sys.argv.index("--size") + 1]) if "--size" in sys.argv else 1024
    os.makedirs(dst, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(src, "ground_*.png"))):
        name = os.path.basename(f)[7:-4]
        a = cv2.imread(f, cv2.IMREAD_COLOR).astype(np.float32)
        before = seam_ratio(a)
        t = make_tileable(a)
        t = cv2.resize(t, (size, size), interpolation=cv2.INTER_AREA)
        after = seam_ratio(t)
        lum = cv2.cvtColor(np.clip(t, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        # wrap-aware blur so the height map also tiles
        pad = 16
        lp = np.pad(lum, pad, mode="wrap")
        hgt = cv2.GaussianBlur(lp, (0, 0), 2.0)[pad:-pad, pad:-pad]
        hgt = (hgt - hgt.min()) / (hgt.max() - hgt.min() + 1e-6)
        hp = np.pad(hgt, 1, mode="wrap")
        dx = (hp[1:-1, 2:] - hp[1:-1, :-2]) * NORMAL_STRENGTH
        dy = (hp[2:, 1:-1] - hp[:-2, 1:-1]) * NORMAL_STRENGTH
        n = np.dstack([-dx, dy, np.ones_like(dx)])  # OpenGL (+Y up), as Godot expects
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        rough = np.clip(ROUGH.get(name, 0.85) + (0.5 - hgt) * 0.1, 0, 1)
        alb = np.dstack([np.clip(t, 0, 255).astype(np.uint8), (hgt * 255).astype(np.uint8)])          # BGRA
        nrm = np.dstack([((n[..., ::-1] * 0.5 + 0.5) * 255).astype(np.uint8), (rough * 255).astype(np.uint8)])  # BGR + A
        cv2.imwrite(os.path.join(dst, f"{name}_albedo_height.png"), alb)
        cv2.imwrite(os.path.join(dst, f"{name}_normal_rough.png"), nrm)
        print(f"{name}: seam ratio x/y {before[0]:.2f}/{before[1]:.2f} -> {after[0]:.2f}/{after[1]:.2f}, {size} px")


if __name__ == "__main__":
    main()

"""Re-texture the hand-made wooden spear with tileable wood instead of the old stretched strip.

Run:  python3 retex_spear.py <tier1_wooden_spear.glb> <out.glb> <texture_dir> [charred_tip_length_m=0.30]

Makes two seamless 1024 px wood textures (plain ash shaft and the fire-hardened, charred tip), maps the shaft with a
cylindrical UV that repeats every 25 cm along its length, and gives the last 30 cm before the point the charred
material. The spear lies along +X, as before; its size and origin don't change.
"""
import bpy, bmesh, sys, os, math
import numpy as np
from PIL import Image

src, dst, texdir = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(texdir, exist_ok=True)
REPEAT = 0.25      # metres of shaft per texture repeat
TIP_LEN = float(sys.argv[4]) if len(sys.argv) > 4 else 0.30     # charred length at the point end


def periodic_noise(n, scale, seed):
    """Tileable noise: random spectrum, low-pass filtered, back to space (wraps at the edges by construction)."""
    rng = np.random.default_rng(seed)
    fx = np.fft.fftfreq(n)[:, None]; fy = np.fft.fftfreq(n)[None, :]
    f = np.sqrt(fx ** 2 + fy ** 2) + 1e-6
    spec = (rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))) * np.exp(-(f * n / scale) ** 2)
    out = np.real(np.fft.ifft2(spec))
    return (out - out.mean()) / (out.std() + 1e-9)


def wood(n, seed, charred):
    # grain runs along the texture's U (x) axis, i.e. along the shaft
    y = np.arange(n)[:, None] / n
    warp = periodic_noise(n, 6, seed) * 0.05 + periodic_noise(n, 20, seed + 1) * 0.01
    stretch = periodic_noise(n, 3, seed + 2)
    lines = np.sin(2 * math.pi * (y * 26 + warp * 6))
    fine = periodic_noise(n, 90, seed + 3)
    fine = np.roll(fine, 0, 0)
    # stretch the fine noise along x so it reads as long fibres
    fibres = np.real(np.fft.ifft2(np.fft.fft2(fine) * np.exp(-(np.fft.fftfreq(n)[None, :] * n / 4) ** 2)))
    fibres /= fibres.std() + 1e-9
    t = 0.5 + 0.18 * lines + 0.12 * fibres + 0.08 * stretch
    if not charred:
        light = np.array([196, 160, 112]); dark = np.array([128, 92, 58])
    else:
        light = np.array([92, 66, 44]); dark = np.array([26, 20, 16])
        t = t + 0.25 * periodic_noise(n, 10, seed + 4)     # blotchy scorch
    t = np.clip(t, 0, 1)[..., None]
    col = dark + (light - dark) * t
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))


shaft_png = os.path.join(texdir, 'spear_ash_tile.png')
tip_png = os.path.join(texdir, 'spear_charred_tile.png')
wood(1024, 11, False).save(shaft_png)
wood(1024, 23, True).save(tip_png)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
me = ob.data


def mat(name, png, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    img = nt.nodes.new('ShaderNodeTexImage')
    img.image = bpy.data.images.load(png)
    img.extension = 'REPEAT'
    nt.links.new(img.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    return m


me.materials.clear()
me.materials.append(mat('spear_ash', shaft_png, 0.8))
me.materials.append(mat('spear_charred', tip_png, 0.9))

bm = bmesh.new(); bm.from_mesh(me)
uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
xs = [v.co.x for v in bm.verts]
xmax = max(xs)
for f in bm.faces:
    cx = f.calc_center_median().x
    f.material_index = 1 if cx > xmax - TIP_LEN else 0
    angs = [math.atan2(l.vert.co.z, l.vert.co.y) for l in f.loops]
    # keep a face's corners on one side of the angle seam
    if max(angs) - min(angs) > math.pi:
        angs = [a + 2 * math.pi if a < 0 else a for a in angs]
    for l, a in zip(f.loops, angs):
        l[uv].uv = (l.vert.co.x / REPEAT, a / (2 * math.pi) * 0.4)   # 0.4: the shaft's ~10 cm round vs 25 cm repeat
bm.to_mesh(me); bm.free()

bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB')
print('WROTE', dst)

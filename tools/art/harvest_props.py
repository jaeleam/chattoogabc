"""Tier 1 harvesting props, made by script (no paid generation).

Run:  python3 harvest_props.py <repo_root> <out_dir>

Makes, in <out_dir>:
  stripped_bark_decal.png        RGBA decal for a trunk with its bark stripped (pale wood, torn bark edge, alpha outside)
  grass_flattened_card.png       RGBA card: the low grass tuft trampled flat (short, splayed, darker)
  grass_flattened_decal.png      RGBA top-down decal of flattened grass for the ground
  tier1_fire_pit_embers.glb      the fire pit, unlit, with glowing embers in the char (emissive)
  tier1_hand_drill.glb           drill stick and hearth board with charred sockets, plus a tinder tuft
  tier1_cordage_coil.glb         a coil of two-ply twisted fibre cord
  tier1_gourd.glb                a whole bottle gourd with a dry stem
The cut sapling stump is made with fell_tree.py from beech_young (see the handoff).
All models: metres, Y-up glTF, origin on the ground at the object's centre.
"""
import sys, os, math
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

repo, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(3)


def pnoise(n, scale, seed):
    r = np.random.default_rng(seed)
    fx = np.fft.fftfreq(n)[:, None]; fy = np.fft.fftfreq(n)[None, :]
    f = np.sqrt(fx ** 2 + fy ** 2) + 1e-6
    sp = (r.normal(size=(n, n)) + 1j * r.normal(size=(n, n))) * np.exp(-(f * n / scale) ** 2)
    o = np.real(np.fft.ifft2(sp))
    return (o - o.mean()) / (o.std() + 1e-9)


# ---------------- 2D: stripped bark decal ----------------
def stripped_bark(path, n=1024):
    y, x = np.mgrid[0:n, 0:n] / n
    # a tall ragged patch: inner wood with vertical grain, a torn rim of bark around it, alpha outside
    edge = 0.40 + 0.025 * pnoise(n, 6, 1) + 0.012 * pnoise(n, 30, 2)
    d = np.maximum(np.abs(x - 0.5) / 0.55, np.abs(y - 0.5) / 1.05) * 1.25
    inside = d < edge
    rim = (d >= edge) & (d < edge + 0.06 + 0.03 * pnoise(n, 25, 3))
    grain = 0.5 + 0.25 * np.sin(2 * math.pi * (x * 38 + 0.08 * pnoise(n, 6, 4))) + 0.15 * pnoise(n, 120, 5)
    wood = np.stack([226 - 30 * grain, 196 - 34 * grain, 150 - 34 * grain], -1)
    # fresh cambium tint near the edge, sap stain, a few chop marks
    tint = np.clip(1 - (edge - d) / 0.08, 0, 1)[..., None]
    wood = wood * (1 - 0.25 * tint) + np.array([170, 150, 80]) * 0.25 * tint
    bark = np.stack([np.full_like(x, 92), np.full_like(x, 80), np.full_like(x, 70)], -1) + 18 * pnoise(n, 60, 6)[..., None]
    rgb = np.where(inside[..., None], wood, bark)
    a = np.where(inside | rim, 255, 0).astype(np.uint8)
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert('RGBA')
    img.putalpha(Image.fromarray(a).filter(ImageFilter.GaussianBlur(1.2)))
    dr = ImageDraw.Draw(img)
    for i in range(5):                                        # chop marks
        cx, cy = n * (0.35 + 0.3 * rng.random()), n * (0.25 + 0.5 * rng.random())
        dr.line([(cx - 40, cy - 10), (cx + 40, cy + 10)], fill=(150, 120, 85, 255), width=3)
    img.save(path)


# ---------------- 2D: flattened grass ----------------
def flattened_grass(card_path, out_card, out_decal):
    src = Image.open(card_path).convert('RGBA')
    w, h = src.size
    # card: squash to a third of its height and shear sideways, darker and drier
    flat = src.resize((int(w * 1.15), max(8, int(h * 0.33))), Image.LANCZOS)
    flat = flat.transform(flat.size, Image.AFFINE, (1, 0.6, -0.3 * flat.size[1], 0, 1, 0), Image.BICUBIC)
    arr = np.array(flat).astype(np.float32)
    arr[..., :3] = arr[..., :3] * np.array([0.78, 0.74, 0.62])
    card = Image.new('RGBA', (int(w * 1.15), h), (0, 0, 0, 0))
    card.paste(Image.fromarray(arr.astype(np.uint8)), (0, h - flat.size[1]))
    card.save(out_card)
    # decal: copies of the tuft lying flat, pointing out from a centre like trampled grass
    n = 1024
    dec = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    blade = src.resize((n // 2, int(n // 2 * h / w)), Image.LANCZOS)
    barr = np.array(blade).astype(np.float32); barr[..., :3] *= np.array([0.8, 0.76, 0.62])
    blade = Image.fromarray(barr.astype(np.uint8))
    for i in range(14):
        ang = i * 360 / 14 + rng.uniform(-12, 12)
        b = blade.rotate(ang, expand=True, resample=Image.BICUBIC)
        dec.alpha_composite(b, (n // 2 - b.size[0] // 2 + int(rng.uniform(-60, 60)),
                                n // 2 - b.size[1] // 2 + int(rng.uniform(-60, 60))))
    dec.save(out_decal)


def cord_texture(path, n=512):
    y, x = np.mgrid[0:n, 0:n] / n
    twist = 0.5 + 0.5 * np.sin(2 * math.pi * (x * 6 + y * 3))      # two-ply twist
    fib = pnoise(n, 160, 9)
    rgb = np.stack([150 + 50 * twist + 12 * fib, 120 + 42 * twist + 10 * fib, 78 + 30 * twist + 8 * fib], -1)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(path)


def gourd_texture(path, n=512):
    y, x = np.mgrid[0:n, 0:n] / n
    m = pnoise(n, 8, 11) * 0.6 + pnoise(n, 40, 12) * 0.25
    base = np.stack([196 + 30 * m, 160 + 28 * m, 88 + 14 * m], -1)
    speck = (pnoise(n, 200, 13) > 2.2)[..., None]
    rgb = np.where(speck, base * 0.6, base)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(path)


def board_texture(path, n=512, charred=False):
    y, x = np.mgrid[0:n, 0:n] / n
    g = 0.5 + 0.3 * np.sin(2 * math.pi * (y * 18 + 0.06 * pnoise(n, 5, 21))) + 0.1 * pnoise(n, 100, 22)
    rgb = np.stack([200 - 60 * g, 165 - 55 * g, 115 - 45 * g], -1)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(path)


stripped_bark(os.path.join(out, 'stripped_bark_decal.png'))
flattened_grass(os.path.join(repo, 'art/cards/grass_low_tuft.png'),
                os.path.join(out, 'grass_flattened_card.png'), os.path.join(out, 'grass_flattened_decal.png'))
cord_texture(os.path.join(out, '_cord.png'))
gourd_texture(os.path.join(out, '_gourd.png'))
board_texture(os.path.join(out, '_board.png'))

# ---------------- 3D ----------------
import bpy, bmesh
from mathutils import Vector, Matrix


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, png=None, color=None, rough=0.85, emit_png=None, emit_strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes.get('Principled BSDF')
    if png:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(png)
        nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    elif color:
        bsdf.inputs['Base Color'].default_value = (*color, 1)
    if emit_png:
        e = nt.nodes.new('ShaderNodeTexImage'); e.image = bpy.data.images.load(emit_png)
        nt.links.new(e.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = emit_strength
    bsdf.inputs['Roughness'].default_value = rough
    return m


def export(path):
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88)


def tube_along(points, radius, segs=10, name='tube'):
    """Closed-ish tube along a polyline, UVs: u along length, v around."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    rings = []
    L = 0.0
    for i, p in enumerate(points):
        p = Vector(p)
        t = (Vector(points[min(i + 1, len(points) - 1)]) - Vector(points[max(i - 1, 0)])).normalized()
        a = t.orthogonal().normalized(); b = t.cross(a).normalized()
        if i:
            L += (p - Vector(points[i - 1])).length
        rings.append(([bm.verts.new(p + radius * (math.cos(2 * math.pi * k / segs) * a + math.sin(2 * math.pi * k / segs) * b))
                       for k in range(segs)], L))
    for (r0, l0), (r1, l1) in zip(rings, rings[1:]):
        for k in range(segs):
            k2 = (k + 1) % segs
            f = bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
            for lp, (u, v) in zip(f.loops, ((l0, k / segs), (l0, (k + 1) / segs), (l1, (k + 1) / segs), (l1, k / segs))):
                lp[uv].uv = (u * 8, v)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


# -- cordage coil: a rope wound in a flat spiral, about 18 cm across --
reset()
pts = []
turns, r0, r1 = 4.5, 0.035, 0.09
for i in range(400):
    t = i / 399
    ang = 2 * math.pi * turns * t
    r = r0 + (r1 - r0) * t
    pts.append((r * math.cos(ang), r * math.sin(ang), 0.006 + 0.004 * math.sin(ang * 0.5)))
pts += [(r1 + 0.02 * k, 0.0, 0.006) for k in range(1, 4)]     # loose tail end
ob = tube_along(pts, 0.006, 8, 'cordage_coil')
ob.data.materials.append(mat('cordage', os.path.join(out, '_cord.png')))
for p in ob.data.polygons:
    p.use_smooth = True
export(os.path.join(out, 'tier1_cordage_coil.glb'))

# -- whole bottle gourd: lathe profile, about 30 cm tall, lying-ready (origin at its base) --
reset()
prof = []
for i in range(41):
    t = i / 40
    z = 0.30 * t
    # bulb at the bottom, waist, smaller upper bulb, neck
    r = 0.075 * math.exp(-((t - 0.25) / 0.2) ** 2) + 0.045 * math.exp(-((t - 0.68) / 0.13) ** 2) + 0.018
    r *= 1 - 0.9 * max(0, t - 0.9) / 0.1
    prof.append((max(r, 0.004), z))
bm = bmesh.new(); uv = bm.loops.layers.uv.new()
segs = 24
rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z)) for k in range(segs)]
         for r, z in prof]
for j in range(len(rings) - 1):
    for k in range(segs):
        k2 = (k + 1) % segs
        f = bm.faces.new((rings[j][k], rings[j][k2], rings[j + 1][k2], rings[j + 1][k]))
        for lp, (u, v) in zip(f.loops, ((k / segs, j / 40), ((k + 1) / segs, j / 40), ((k + 1) / segs, (j + 1) / 40), (k / segs, (j + 1) / 40))):
            lp[uv].uv = (u, v)
bot = bm.verts.new((0, 0, 0.0)); top = bm.verts.new((0, 0, 0.30))
for k in range(segs):
    bm.faces.new((rings[0][(k + 1) % segs], rings[0][k], bot))
    bm.faces.new((rings[-1][k], rings[-1][(k + 1) % segs], top))
me = bpy.data.meshes.new('gourd'); bm.to_mesh(me); bm.free()
g = bpy.data.objects.new('gourd', me); bpy.context.scene.collection.objects.link(g)
g.data.materials.append(mat('gourd_rind', os.path.join(out, '_gourd.png'), rough=0.6))
for p in g.data.polygons:
    p.use_smooth = True
stem = tube_along([(0, 0, 0.298), (0.005, 0, 0.33), (0.018, 0, 0.355)], 0.006, 8, 'stem')
stem.data.materials.append(mat('stem', color=(0.32, 0.25, 0.14)))
export(os.path.join(out, 'tier1_gourd.glb'))

# -- hand drill: 55 cm drill stick, 32 x 6 x 1.8 cm hearth board with charred sockets and notches, a tinder tuft --
reset()
stick = tube_along([(0, 0, 0.0), (0, 0, 0.55)], 0.0075, 10, 'drill_stick')
stick.location = (0.07, 0.0, 0.018)
stick.rotation_euler = (0, math.radians(-12), 0)
stick.data.materials.append(mat('drill_wood', os.path.join(repo, 'art/textures/gear/spear_ash_tile.png')))
bpy.ops.mesh.primitive_cube_add(size=1)
board = bpy.context.active_object; board.name = 'hearth_board'
board.scale = (0.32, 0.06, 0.018); board.location = (0, 0, 0.009)
bpy.ops.object.transform_apply(scale=True, location=True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.cube_project(cube_size=0.3); bpy.ops.object.mode_set(mode='OBJECT')
board.data.materials.append(mat('hearth_board', os.path.join(out, '_board.png')))
char = mat('char', color=(0.08, 0.06, 0.05), rough=0.95)
for i, x in enumerate((-0.09, -0.03, 0.03)):                  # burnt sockets with notches on the edge
    bpy.ops.mesh.primitive_cylinder_add(radius=0.009, depth=0.004, location=(x, 0.012, 0.0185))
    s = bpy.context.active_object; s.data.materials.append(char)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0.026, 0.0185))
    nch = bpy.context.active_object; nch.scale = (0.006, 0.012, 0.002); nch.data.materials.append(char)
bpy.ops.mesh.primitive_ico_sphere_add(radius=0.035, subdivisions=2, location=(0.0, -0.075, 0.015))
tin = bpy.context.active_object; tin.scale = (1, 0.8, 0.4); tin.name = 'tinder'
tin.data.materials.append(mat('tinder', color=(0.62, 0.52, 0.34), rough=1.0))
bm = bmesh.new(); bm.from_mesh(tin.data)
for v in bm.verts:
    v.co += Vector(rng.normal(0, 0.006, 3))
bm.to_mesh(tin.data); bm.free()
export(os.path.join(out, 'tier1_hand_drill.glb'))

# -- fire pit, unlit, with embers: the existing pit with an emissive glow painted into its charred centre --
reset()
bpy.ops.import_scene.gltf(filepath=os.path.join(repo, 'art/models/gear/tier1_fire_pit.glb'))
pit = [o for o in bpy.data.objects if o.type == 'MESH']
for ob in pit:
    for m in ob.data.materials:
        nt = m.node_tree
        tex = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.outputs['Color'].links
               and any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links)]
        if not tex:
            continue
        img = tex[0].image
        import io
        px = np.array(Image.open(io.BytesIO(img.packed_file.data)).convert('RGB')).astype(np.float32) / 255.0
        h, w = px.shape[:2]
        lum = px.mean(-1)
        dark = np.clip((0.24 - lum) / 0.12, 0, 1)                         # the charcoal and ash
        hot = (pnoise(max(w, h), 60, 31)[:h, :w] > 0.25) * dark
        hot = np.array(Image.fromarray((hot * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))) / 255.0
        em = np.stack([hot * 1.0, hot * 0.32, hot * 0.05], -1)
        base = px * (1 - 0.35 * hot[..., None]) + np.array([0.5, 0.12, 0.02]) * 0.35 * hot[..., None]
        Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).save(os.path.join(out, '_pit_base.jpg'), quality=90)
        Image.fromarray((np.clip(em, 0, 1) * 255).astype(np.uint8)).save(os.path.join(out, '_pit_emit.jpg'), quality=90)
        newb = bpy.data.images.load(os.path.join(out, '_pit_base.jpg'))
        newe = bpy.data.images.load(os.path.join(out, '_pit_emit.jpg'))
        tex[0].image = newb
        bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        e = nt.nodes.new('ShaderNodeTexImage'); e.image = newe
        nt.links.new(e.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 3.0
        nt.nodes.active = tex[0]
export(os.path.join(out, 'tier1_fire_pit_embers.glb'))
print('DONE')

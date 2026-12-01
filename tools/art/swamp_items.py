"""Scripted (free) swamp and coast items for Map v3, from systems-design's v3 plan:
  river cane (stalk and cut bundle), the cane spear, the fish net (spread and rolled), the crude pot (unfired,
  fired, with stew), and a swamp clay bank. Textures are painted procedurally here.
usage: swamp_items.py <repo root>
Conventions: true size in metres, origin at the base centre (spear: origin at the butt, point along +X, like
the pike and throwing spear)."""
import bpy, bmesh, sys, math, random, os, numpy as np
from mathutils import Vector, noise
from PIL import Image, ImageFilter
R = sys.argv[1].rstrip('/')
OUT = R + '/art/models/v3/'
TEX = R + '/art/textures/v3/'
os.makedirs(OUT, exist_ok=True); os.makedirs(TEX, exist_ok=True)
rng = np.random.default_rng(7)


# ---------------- procedural textures ----------------
def fbm(h, w, scale, octaves=4, seed=0):
    g = np.random.default_rng(seed); out = np.zeros((h, w))
    for o in range(octaves):
        s = max(2, int(scale * 2 ** o)); n = g.random((s, s))
        out += np.array(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255 / 2 ** o
    return out / out.max()


def save(arr, name):
    p = TEX + name
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(p, quality=90)
    return p


def tex_cane():                      # green-gold culm with fine vertical fibres, dark node bands every 1/4 of V
    h, w = 512, 128
    streak = np.array(Image.fromarray((rng.random((h // 16, w)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255
    base = np.array([168, 160, 92]) * (0.82 + 0.25 * streak[..., None]) + fbm(h, w, 3)[..., None] * 18
    v = np.arange(h)[:, None] / h
    node = np.exp(-((v * 4) % 1 - 0.0) ** 2 / 0.0006) + np.exp(-(((v * 4) % 1) - 1) ** 2 / 0.0006)
    base = base * (1 - 0.45 * node[..., None]) + np.array([60, 48, 20]) * 0.0
    return save(base, 'cane_culm.jpg')


def tex_cord():                      # twisted plant-fibre cord, diagonal ply lines
    h, w = 128, 256
    y, x = np.mgrid[0:h, 0:w]
    ply = 0.5 + 0.5 * np.sin((x + y * 2.2) / 5.0)
    base = np.array([150, 120, 78]) * (0.7 + 0.35 * ply[..., None]) + fbm(h, w, 6)[..., None] * 20
    return save(base, 'cordage.jpg')


def tex_clay(fired):
    h, w = 512, 512
    n = fbm(h, w, 4, seed=3 if fired else 4); n2 = fbm(h, w, 24, seed=5)
    y = np.arange(h)[:, None] / h
    coils = 0.5 + 0.5 * np.sin(y * math.pi * 2 * 14 + n * 3)      # coil bands round the pot (V runs up the pot)
    if fired:
        c = np.array([176, 108, 64]) * (0.8 + 0.25 * n[..., None])
        cloud = fbm(h, w, 2, seed=9)                                # dark fire clouds from an open fire
        c = c * (1 - 0.55 * np.clip((cloud - 0.55) * 3, 0, 1)[..., None])
    else:
        c = np.array([128, 112, 96]) * (0.85 + 0.2 * n[..., None])
    c = c * (0.88 + 0.12 * coils[..., None]) * (0.92 + 0.12 * n2[..., None])
    return save(c, 'clay_fired.jpg' if fired else 'clay_raw.jpg')


def tex_stew():
    h, w = 256, 256
    n = fbm(h, w, 5, seed=11)
    c = np.array([112, 70, 38]) * (0.75 + 0.4 * n[..., None])
    fat = fbm(h, w, 12, seed=12) > 0.78
    c[fat] = c[fat] * 0.5 + np.array([205, 170, 95]) * 0.5
    return save(c, 'stew.jpg')


def tex_bank():                      # layered swamp clay: blue-grey clay bands, darker organic mud, a top of peaty soil
    h, w = 512, 1024
    n = fbm(h, w, 6, seed=21)
    y = np.arange(h)[:, None] / h + 0.04 * n
    clay = np.array([118, 124, 122]); mud = np.array([74, 66, 54]); peat = np.array([52, 42, 30]); ochre = np.array([150, 112, 70])
    band = (np.sin(y * math.pi * 2 * 5.5) > 0.3)[..., None]
    c = np.where(band, clay, mud) * (0.8 + 0.3 * n[..., None])
    c = np.where((y < 0.16)[..., None], peat * (0.8 + 0.4 * n[..., None]), c)
    stain = fbm(h, w, 3, seed=22) > 0.7
    c[stain & (y[:, :1].repeat(w, 1) > 0.3)] = c[stain & (y[:, :1].repeat(w, 1) > 0.3)] * 0.6 + ochre * 0.4
    return save(c, 'swamp_clay_bank.jpg')


def tex_char():
    h, w = 128, 128
    n = fbm(h, w, 8, seed=31)
    return save(np.array([40, 30, 24]) * (0.7 + 0.6 * n[..., None]), 'char.jpg')


T = dict(cane=tex_cane(), cord=tex_cord(), clay_raw=tex_clay(False), clay_fired=tex_clay(True), stew=tex_stew(),
         bank=tex_bank(), char=tex_char(), mud=R + '/art/textures/ground_bottomland_mud.jpg',
         gravel=R + '/art/textures/ground_stream_gravel.jpg')


# ---------------- helpers ----------------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, img, rough=0.85, sheen=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    return m


def cyl(r0, r1, length, segs=12, rings=8, wobble=0.0, seed=0):
    """tube along +X from 0 to length, radius r0 -> r1, cylindrical UVs (U round, V along)"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    vs = []
    for i in range(rings + 1):
        t = i / rings; x = t * length; r = r0 + (r1 - r0) * t
        ring = []
        for j in range(segs):
            a = 2 * math.pi * j / segs
            rr = r * (1 + wobble * noise.noise(Vector((x * 7, j * 0.7, seed))))
            ring.append(bm.verts.new((x, rr * math.cos(a), rr * math.sin(a))))
        vs.append(ring)
    for i in range(rings):
        for j in range(segs):
            f = bm.faces.new((vs[i][j], vs[i][(j + 1) % segs], vs[i + 1][(j + 1) % segs], vs[i + 1][j]))
            for l, (u, v) in zip(f.loops, ((j / segs, i / rings), ((j + 1) / segs, i / rings), ((j + 1) / segs, (i + 1) / rings), (j / segs, (i + 1) / rings))):
                l[uv].uv = (u, v * length * 2)
    bm.faces.new([vs[0][j] for j in range(segs)][::-1]); bm.faces.new([vs[-1][j] for j in range(segs)])
    me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('c', me); bpy.context.scene.collection.objects.link(o)
    for p in o.data.polygons: p.use_smooth = True
    return o


def place(o, a, b):
    """put an +X tube object so it runs from point a to point b"""
    a, b = Vector(a), Vector(b); d = b - a
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((1, 0, 0)).rotation_difference(d.normalized())
    o.scale = (d.length / max(o.dimensions.x, 1e-6),) + (1, 1)
    o.location = a
    return o


def lathe(profile, segs=40, name='lathe'):
    """profile: list of (radius, z) from the bottom centre up; V runs up the profile"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); vs = []
    L = [0.0]
    for i in range(1, len(profile)):
        L.append(L[-1] + math.hypot(profile[i][0] - profile[i - 1][0], profile[i][1] - profile[i - 1][1]))
    for (r, z) in profile:
        vs.append([bm.verts.new((r * math.cos(2 * math.pi * j / segs), r * math.sin(2 * math.pi * j / segs), z)) for j in range(segs)])
    for i in range(len(profile) - 1):
        for j in range(segs):
            f = bm.faces.new((vs[i][j], vs[i][(j + 1) % segs], vs[i + 1][(j + 1) % segs], vs[i + 1][j]))
            for l, (u, v) in zip(f.loops, ((j / segs, L[i]), ((j + 1) / segs, L[i]), ((j + 1) / segs, L[i + 1]), (j / segs, L[i + 1]))):
                l[uv].uv = (u * 2, v / L[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for p in o.data.polygons: p.use_smooth = True
    return o


def lumpy(o, amt, freq, seed=0):
    for v in o.data.vertices:
        v.co += v.normal * amt * noise.noise(v.co * freq + Vector((seed, 0, 0)))


def export(path, name):
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_image_format='JPEG')
    P = np.array([v.co[:] for v in o.data.vertices])
    print('WROTE', path.split('/')[-1], 'size', (P.max(0) - P.min(0)).round(3).tolist(), len(o.data.polygons), 'faces')


def cord_wrap(m, x0, x1, r, turns=8):
    """a few wraps of cordage around a +X shaft between x0 and x1"""
    for k in range(turns):
        x = x0 + (x1 - x0) * (k + 0.5) / turns
        bpy.ops.mesh.primitive_torus_add(major_radius=r + 0.0015, minor_radius=0.0018, major_segments=16, minor_segments=5,
                                         location=(x, 0, 0), rotation=(0, math.pi / 2, 0))
        bpy.context.active_object.data.materials.append(m)


# ---------------- 1. river cane: one culm, and a cut bundle ----------------
def culm(m, L, r0, r1, seed):
    o = cyl(r0, r1, L, segs=10, rings=24, wobble=0.04, seed=seed); o.data.materials.append(m)
    for k in range(1, int(L / 0.25)):                                 # node rings every 25 cm
        x = k * 0.25; r = r0 + (r1 - r0) * x / L
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * 0.12, major_segments=12, minor_segments=4,
                                         location=(x, 0, 0), rotation=(0, math.pi / 2, 0))
        bpy.context.active_object.data.materials.append(m)
    return o


reset(); Mc = mat('cane', T['cane'], 0.6)
culm(Mc, 2.6, 0.014, 0.008, 1)
for o in bpy.context.selected_objects: o.select_set(False)
for o in bpy.context.scene.objects: o.select_set(True)
bpy.context.view_layer.objects.active = bpy.context.scene.objects[0]; bpy.ops.object.join()
o = bpy.context.view_layer.objects.active; o.data.transform(__import__('mathutils').Matrix.Rotation(-math.pi / 2, 4, 'Y'))   # stand it up: base at the origin
export(OUT + 'river_cane_stalk.glb', 'river_cane_stalk')

reset(); Mc = mat('cane', T['cane'], 0.6); Mk = mat('cord', T['cord'], 0.9)
random.seed(2)
for i in range(9):
    a = 2 * math.pi * i / 9; rr = 0.03 if i else 0.0
    o = culm(Mc, 1.5 + random.uniform(-0.05, 0.05), 0.013, 0.010, i)
    for c in [c for c in bpy.context.scene.objects if c.location.y == 0 and c.location.z == 0 and c not in ()]:
        pass
    for c in bpy.context.scene.objects:
        if c.get('done'): continue
        c.location.y += rr * math.cos(a); c.location.z += rr * math.sin(a) + 0.03; c['done'] = 1
for x in (0.3, 1.2):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.004, major_segments=20, minor_segments=5,
                                     location=(x, 0, 0.03), rotation=(0, math.pi / 2, 0))
    bpy.context.active_object.data.materials.append(Mk)
export(OUT + 'river_cane_bundle.glb', 'river_cane_bundle')

# ---------------- 2. cane spear: 1.9 m cane shaft, fire-hardened hardwood foreshaft, cord bindings ----------------
reset(); Mc = mat('cane', T['cane'], 0.6); Mk = mat('cord', T['cord'], 0.9); Mh = mat('char', T['char'], 0.7)
culm(Mc, 1.62, 0.011, 0.010, 4)
fs = cyl(0.008, 0.0012, 0.30, segs=10, rings=10, wobble=0.03, seed=5); fs.location.x = 1.58; fs.data.materials.append(Mh)
cord_wrap(Mk, 1.52, 1.66, 0.011, 9)
cord_wrap(Mk, 0.02, 0.10, 0.011, 5)                                   # butt wrap against splitting
export(OUT + 'cane_spear.glb', 'cane_spear')

# ---------------- 3. fish net: spread between two cane stakes, and rolled ----------------
reset(); Mk = mat('cord', T['cord'], 0.9); Mc = mat('cane', T['cane'], 0.6)
mat_stone = mat('stone', T['gravel'], 0.8); mat_float = mat('float', R + '/art/textures/bark/bark_white_pine_tile.jpg', 0.8)
W, Hh, mesh_s = 2.0, 0.9, 0.09
strand = cyl(0.0016, 0.0016, 1.0, segs=4, rings=1)
strand.data.materials.append(Mk)
nx, nz = int(W / mesh_s), int(Hh / mesh_s)
def sag(x): return -0.08 * math.sin(math.pi * x / W)                   # the head rope sags a little between stakes
for i in range(nx + 1):                                               # vertical strands
    x = i * mesh_s; s = strand.copy(); s.data = strand.data.copy(); bpy.context.scene.collection.objects.link(s)
    place(s, (x, 0, 0.12), (x, 0, 0.12 + Hh + sag(x)))
for k in range(nz + 1):                                               # horizontal strands, in short pieces to follow the sag
    z = 0.12 + k * mesh_s
    for i in range(nx):
        x0, x1 = i * mesh_s, (i + 1) * mesh_s
        s = strand.copy(); s.data = strand.data.copy(); bpy.context.scene.collection.objects.link(s)
        f = k / nz
        place(s, (x0, 0, z + sag(x0) * f), (x1, 0, z + sag(x1) * f))
bpy.data.objects.remove(strand)
for x in (-0.05, W + 0.05):                                           # cane stakes
    st = cyl(0.012, 0.010, 1.55, segs=8, rings=6); st.data.materials.append(Mc); place(st, (x, 0, -0.35), (x, 0, 1.2))
for i in range(0, nx + 1, 3):                                         # stone sinkers on the foot rope, pine-bark floats on the head rope
    x = i * mesh_s
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.03, subdivisions=2, location=(x, 0, 0.11)); o = bpy.context.active_object
    o.scale = (1.2, 0.8, 0.7); o.data.materials.append(mat_stone)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, 0.12 + Hh + sag(x) + 0.02)); o = bpy.context.active_object
    o.scale = (0.08, 0.03, 0.04); o.data.materials.append(mat_float)
export(OUT + 'fish_net_spread.glb', 'fish_net_spread')

reset(); Mk = mat('cord', T['cord'], 0.9); mat_stone = mat('stone', T['gravel'], 0.8)
roll = cyl(0.075, 0.07, 0.62, segs=18, rings=16, wobble=0.12, seed=9); roll.data.materials.append(Mk)
roll.location = (-0.31, 0, 0.075)
for k in range(6):                                                   # cord ties round the roll and sinkers poking out
    bpy.ops.mesh.primitive_torus_add(major_radius=0.08, minor_radius=0.004, major_segments=20, minor_segments=5,
                                     location=(-0.25 + k * 0.1, 0, 0.075), rotation=(0, math.pi / 2, 0))
    bpy.context.active_object.data.materials.append(Mk)
for k in range(5):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.026, subdivisions=2, location=(random.uniform(-0.28, 0.28), random.choice((-1, 1)) * 0.07, 0.05))
    o = bpy.context.active_object; o.scale = (1.2, 0.8, 0.7); o.data.materials.append(mat_stone)
export(OUT + 'fish_net_rolled.glb', 'fish_net_rolled')

# ---------------- 4. crude pot: coiled, lumpy, round-bottomed; unfired, fired, with stew ----------------
POT = [(0.0, 0.0), (0.06, 0.004), (0.10, 0.02), (0.125, 0.06), (0.13, 0.11), (0.122, 0.16), (0.11, 0.19), (0.105, 0.205),
       (0.112, 0.215), (0.104, 0.222), (0.096, 0.212), (0.098, 0.19), (0.11, 0.16), (0.116, 0.11), (0.108, 0.06), (0.085, 0.028), (0.04, 0.014), (0.0, 0.012)]
for variant in ('unfired', 'fired', 'stew'):
    reset()
    m = mat('clay', T['clay_raw'] if variant == 'unfired' else T['clay_fired'], 0.9)
    pot = lathe(POT, 48, 'pot'); lumpy(pot, 0.004, 22, 3); lumpy(pot, 0.002, 70, 5); pot.data.materials.append(m)
    if variant == 'stew':
        bpy.ops.mesh.primitive_circle_add(vertices=40, radius=0.106, fill_type='NGON', location=(0, 0, 0.17))
        s = bpy.context.active_object; s.data.materials.append(mat('stew', T['stew'], 0.25))
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.smart_project(); bpy.ops.object.mode_set(mode='OBJECT')
        for k in range(7):                                             # meat and root chunks breaking the surface
            a = random.uniform(0, 6.28); rr = random.uniform(0, 0.07)
            bpy.ops.mesh.primitive_ico_sphere_add(radius=random.uniform(0.012, 0.02), subdivisions=2, location=(rr * math.cos(a), rr * math.sin(a), 0.172))
            c = bpy.context.active_object; c.scale = (1.3, 1, 0.6); c.data.materials.append(mat('chunk', T['stew'], 0.5))
    export(OUT + f'crude_pot_{variant}.glb', f'crude_pot_{variant}')

# ---------------- 5. swamp clay bank: a cut bank of layered clay with dug scoops, a mud apron ----------------
reset()
mb = mat('clay_bank', T['bank'], 0.7); mm = mat('mud', T['mud'], 0.5)
bm = bmesh.new(); uv = bm.loops.layers.uv.new()
NX, NZ, Wb, Hb = 40, 14, 3.0, 0.9
vs = []
for k in range(NZ + 1):
    row = []
    for i in range(NX + 1):
        x = -Wb / 2 + Wb * i / NX; z = Hb * k / NZ
        y = 0.25 * (z / Hb) ** 1.5 + 0.04 * noise.noise(Vector((x * 3, z * 3, 1)))
        for sx, sz in ((-0.6, 0.35), (0.5, 0.45), (0.05, 0.22)):      # dug scoops where clay was taken
            d = math.hypot((x - sx) / 0.28, (z - sz) / 0.18)
            if d < 1: y += 0.09 * (1 - d * d)
        row.append(bm.verts.new((x, y, z)))
    vs.append(row)
for k in range(NZ):
    for i in range(NX):
        f = bm.faces.new((vs[k][i], vs[k][i + 1], vs[k + 1][i + 1], vs[k + 1][i]))
        for l, (u, v) in zip(f.loops, ((i / NX, 1 - k / NZ), ((i + 1) / NX, 1 - k / NZ), ((i + 1) / NX, 1 - (k + 1) / NZ), (i / NX, 1 - (k + 1) / NZ))):
            l[uv].uv = (u * 1.5, v)
top = [bm.verts.new((v.co.x, v.co.y + 0.9, v.co.z + 0.02)) for v in vs[-1]]
for i in range(NX):
    f = bm.faces.new((vs[-1][i], vs[-1][i + 1], top[i + 1], top[i]))
    for l in f.loops: l[uv].uv = (l.vert.co.x / 3 + 0.5, 0.98)
me = bpy.data.meshes.new('bank'); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new('bank', me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(mb)
for p in o.data.polygons: p.use_smooth = True
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -0.5, 0.005)); ap = bpy.context.active_object
ap.scale = (3.4, 1.0, 1); ap.data.materials.append(mm)
export(OUT + 'swamp_clay_bank.glb', 'swamp_clay_bank')
print('done')

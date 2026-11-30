"""Felled-tree pieces cut from a tree's own mesh: a stump, the falling top, and a trimmed log.

Run:  python3 fell_tree.py <tree.glb> <out_dir> [cut_fraction=0.035] [log_fraction=0.45]

Writes, next to each other in <out_dir>:
  <name>_stump.glb   everything below the cut, with a sawn face of pale wood and growth rings on top.
                     Origin at the trunk centre on the ground, same scale and facing as the standing tree.
  <name>_top.glb     everything above the cut, standing upright, with its origin at the centre of the cut face.
                     The game tips this over about the cut (rotate about a horizontal axis through the origin),
                     then swaps it for the log when it lands.
  <name>_log.glb     the trunk only, from the cut up to log_fraction of the tree's height, branches trimmed off,
                     both ends capped, lying along +X on the ground with its origin at the butt end.

Heights are fractions of the tree's height, so it works on the ~1 m normalised Tripo trees and on rescaled ones.
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix
import numpy as np
from PIL import Image, ImageDraw

src, outdir = sys.argv[1], sys.argv[2]
CUT = float(sys.argv[3]) if len(sys.argv) > 3 else 0.07
LOGF = float(sys.argv[4]) if len(sys.argv) > 4 else 0.45
name = os.path.splitext(os.path.basename(src))[0]
os.makedirs(outdir, exist_ok=True)


def ring_texture(path, size=512):
    """Sawn end grain: pale sapwood, darker heartwood, growth rings, a thin bark rim."""
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    c = size / 2
    ang = np.arctan2(y - c, x - c)
    r = np.hypot(x - c, y - c) / c
    r = r * (1 + 0.03 * np.sin(ang * 3 + 1.3) + 0.015 * np.sin(ang * 7))
    rings = 0.5 + 0.5 * np.sin(r * 2 * math.pi * 18 + 0.6 * np.sin(ang * 5))
    rings = rings ** 3
    base = np.stack([np.full_like(r, 214), np.full_like(r, 178), np.full_like(r, 128)], -1)
    heart = np.clip(1 - r / 0.55, 0, 1)[..., None]
    col = base * (1 - 0.18 * heart) - rings[..., None] * np.array([38, 36, 30])
    saw = rng.normal(0, 6, (size, size, 1)) + 5 * np.sin(y / 3.0)[..., None]
    col = col + saw
    bark = (r > 0.93)[..., None]
    col = np.where(bark, np.array([78, 60, 44]) + rng.normal(0, 10, (size, size, 1)), col)
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(path)


def cut_material(tex_path):
    m = bpy.data.materials.get('cut_face') or bpy.data.materials.new('cut_face')
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    img = nt.nodes.new('ShaderNodeTexImage')
    img.image = bpy.data.images.load(tex_path)
    nt.links.new(img.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.85
    return m


def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
    for o in list(bpy.data.objects):
        if o is not ob:
            bpy.data.objects.remove(o)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # Tripo meshes come split at every UV seam; weld them so the cut makes closed loops (UVs stay per corner)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(ob.data); bm.free()
    return ob


def trunk_centre(me, z, band):
    P = np.array([v.co[:] for v in me.vertices])
    sel = P[np.abs(P[:, 2] - z) < band]
    xy = sel[:, :2]
    med = np.median(xy, axis=0)
    d = np.linalg.norm(xy - med, axis=1)
    keep = xy[d < np.percentile(d, 60)]
    return Vector((*keep.mean(0), z)), float(np.percentile(d, 85))


def cap_uv(bm, faces, centre, radius, uv_layer):
    for f in faces:
        for loop in f.loops:
            p = loop.vert.co
            loop[uv_layer].uv = (0.5 + (p.x - centre.x) / (2.1 * radius), 0.5 + (p.y - centre.y) / (2.1 * radius))


def bisect_keep(ob, z, keep_below, centre, radius, mat_index):
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1),
                                 clear_inner=not keep_below, clear_outer=keep_below)
    cut_edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    # keep only the cut loops around the trunk (branch stubs crossing the plane far out are left open)
    trunk_edges = [e for e in cut_edges if (Vector(((e.verts[0].co.x + e.verts[1].co.x) / 2,
                                                     (e.verts[0].co.y + e.verts[1].co.y) / 2, 0))
                                            - Vector((centre.x, centre.y, 0))).length < radius * 2.2]
    filled = bmesh.ops.holes_fill(bm, edges=trunk_edges, sides=0)['faces'] if trunk_edges else []
    if filled:
        tri = bmesh.ops.triangulate(bm, faces=filled)['faces']
        uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
        for f in tri:
            f.material_index = mat_index
            f.smooth = False
        cap_uv(bm, tri, centre, radius, uv)
    bm.to_mesh(me); bm.free()
    me.update()
    return len(filled)


def export(ob, path):
    for o in bpy.data.objects:
        o.select_set(o is ob)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True)


tex = os.path.join(outdir, 'cut_face_rings.png')
if not os.path.exists(tex):
    ring_texture(tex)

# ---------- measure ----------
ob = load()
P = np.array([v.co[:] for v in ob.data.vertices])
zmin, zmax = P[:, 2].min(), P[:, 2].max()
H = zmax - zmin
zc = zmin + CUT * H
centre, radius = trunk_centre(ob.data, zc, 0.01 * H)
print(f'{name}: height {H:.3f}, cut at {zc - zmin:.3f} above ground, trunk radius ~{radius:.3f}')


def add_cut_mat(ob):
    ob.data.materials.append(cut_material(tex))
    return len(ob.data.materials) - 1


# ---------- stump ----------
ob = load()
mi = add_cut_mat(ob)
n = bisect_keep(ob, zc, True, centre, radius, mi)
base = Vector((centre.x, centre.y, zmin))
ob.data.transform(Matrix.Translation(-base))
export(ob, os.path.join(outdir, f'{name}_stump.glb'))
print('stump caps', n)

# ---------- falling top ----------
ob = load()
mi = add_cut_mat(ob)
n = bisect_keep(ob, zc, False, centre, radius, mi)
ob.data.transform(Matrix.Translation(-centre))
export(ob, os.path.join(outdir, f'{name}_top.glb'))
print('top caps', n)

# ---------- trimmed log ----------
ob = load()
mi = add_cut_mat(ob)
# stop the log below the first big fork: the first height where the trunk slice spreads well past the cut radius
ztop = zmin + LOGF * H
z = zc + 0.05 * H
while z < ztop:
    _, spread = trunk_centre(ob.data, z, 0.01 * H)
    if spread > 1.8 * radius:
        ztop = max(z - 0.02 * H, zc + 0.12 * H)
        break
    z += 0.01 * H
print(f'log length {ztop - zc:.3f}')
bisect_keep(ob, zc, False, centre, radius, mi)
# follow the trunk up, keeping only faces close to its axis
bm = bmesh.new(); bm.from_mesh(ob.data)
steps = 12
axis = []
for i in range(steps + 1):
    z = zc + (ztop - zc) * i / steps
    c, r = trunk_centre(ob.data, z, 0.01 * H)
    axis.append((z, c, max(r, radius * 0.6)))


def near_axis(p):
    z, c, r = min(axis, key=lambda a: abs(a[0] - p.z))
    return (Vector((p.x, p.y)) - Vector((c.x, c.y))).length < r * 1.35


drop = [f for f in bm.faces if f.calc_center_median().z > ztop or not all(near_axis(v.co) for v in f.verts)]
bmesh.ops.delete(bm, geom=drop, context='FACES')
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context='VERTS')
# keep only the biggest connected piece (drops stray leaves and twig ends)
bm.faces.index_update()
seen, parts = set(), []
for f0 in bm.faces:
    if f0.index in seen: continue
    stack, part = [f0], []
    seen.add(f0.index)
    while stack:
        f = stack.pop(); part.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seen:
                    seen.add(g.index); stack.append(g)
    parts.append(part)
if len(parts) > 1:
    parts.sort(key=len)
    bmesh.ops.delete(bm, geom=[f for p in parts[:-1] for f in p], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# close the holes where branches were trimmed, and cap the top end
open_edges = [e for e in bm.edges if e.is_boundary]
fill = bmesh.ops.holes_fill(bm, edges=open_edges, sides=0)['faces']
uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
top_c = axis[-1][1]
for f in fill:
    if f.calc_center_median().z > ztop - 0.03 * H:
        f.material_index = mi
        cap_uv(bm, [f], top_c, axis[-1][2], uv)
bm.to_mesh(ob.data); bm.free()
# lay it down along +X, butt end at the origin, resting on the ground
ob.data.transform(Matrix.Translation(-centre))
ob.data.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
P = np.array([v.co[:] for v in ob.data.vertices])
ob.data.transform(Matrix.Translation((0, 0, -P[:, 2].min())))
export(ob, os.path.join(outdir, f'{name}_log.glb'))
print('log faces', len(ob.data.polygons))

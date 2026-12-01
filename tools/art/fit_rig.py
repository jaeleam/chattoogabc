"""Rig a new four-legged model with an existing Tripo rig of the same body plan (black bear <- short-faced bear).

usage: fit_rig.py source_rigged.glb target_mesh.glb out.glb [turn_deg]
  turn_deg rotates the target about Z first, so its head points +X like the source (default 0).

The source skeleton and mesh are mapped into the target with a piecewise-linear warp per axis, matched on
landmarks: along the body, the tail end, the hind and front leg columns and the nose; in height, the ground,
the belly and the top of the back; across, the body width. Each target vertex then takes the skin weights of
the nearest warped source vertex (blended over the 4 nearest), so the target moves like the source.
"""
import bpy, sys, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

src, tgt, out = sys.argv[1:4]
TURN = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
AUTO = len(sys.argv) > 5 and sys.argv[5] == 'auto'   # Blender bone-heat weights instead of copying the source's
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere'):
        bpy.data.objects.remove(o)
sarm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
smesh = [o for o in bpy.data.objects if o.type == 'MESH'][0]
have = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=tgt)
tm = [o for o in bpy.data.objects if o not in have and o.type == 'MESH']
for o in [o for o in bpy.data.objects if o not in have and o.type != 'MESH']:
    bpy.data.objects.remove(o)
for o in bpy.context.selected_objects:
    o.select_set(False)
for o in tm:
    o.select_set(True)
bpy.context.view_layer.objects.active = tm[0]
if len(tm) > 1:
    bpy.ops.object.join()
tmesh = bpy.context.view_layer.objects.active
mw = tmesh.matrix_world.copy(); tmesh.parent = None
tmesh.data.transform(Matrix.Rotation(math.radians(TURN), 4, 'Z') @ mw); tmesh.matrix_world = Matrix.Identity(4)

SP = np.array([(smesh.matrix_world @ v.co)[:] for v in smesh.data.vertices])
TP = np.array([v.co[:] for v in tmesh.data.vertices])
# put the target on the ground, centred like the source
TP[:, 2] -= TP[:, 2].min()
for v, p in zip(tmesh.data.vertices, TP):
    v.co = p


def landmarks(P):
    H = P[:, 2].max() - P[:, 2].min(); g = P[:, 2].min()
    xmin, xmax = P[:, 0].min(), P[:, 0].max()
    low = P[P[:, 2] < g + 0.12 * H]                     # feet and lower legs
    mid = (xmin + xmax) / 2
    hind = np.median(low[low[:, 0] < mid][:, 0]); front = np.median(low[low[:, 0] >= mid][:, 0])
    band = P[(P[:, 0] > hind + 0.25 * (front - hind)) & (P[:, 0] < front - 0.25 * (front - hind))]
    belly = np.percentile(band[np.abs(band[:, 1]) < 0.05 * (P[:, 1].max() - P[:, 1].min()) + 0.01][:, 2], 3)
    back = np.percentile(band[:, 2], 99)
    return dict(x=[xmin, hind, front, xmax], z=[g, belly, back, P[:, 2].max()],
                y=[P[:, 1].min(), 0.0, P[:, 1].max()])


LS, LT = landmarks(SP), landmarks(TP)
print('source landmarks', {k: [round(float(x), 3) for x in v] for k, v in LS.items()})
print('target landmarks', {k: [round(float(x), 3) for x in v] for k, v in LT.items()})


def warp1(v, a, b):
    """piecewise-linear map of value v from knots a to knots b, extrapolating with the end slopes"""
    a = np.asarray(a, float); b = np.asarray(b, float)
    i = np.clip(np.searchsorted(a, v) - 1, 0, len(a) - 2)
    t = (v - a[i]) / np.maximum(a[i + 1] - a[i], 1e-9)
    return b[i] + t * (b[i + 1] - b[i])


def warp(P):
    P = np.atleast_2d(P)
    return np.stack([warp1(P[:, 0], LS['x'], LT['x']), warp1(P[:, 1], LS['y'], LT['y']),
                     warp1(P[:, 2], LS['z'], LT['z'])], 1)


# ---- skeleton ----
SW = sarm.matrix_world
bpy.context.view_layer.objects.active = sarm
for o in bpy.context.selected_objects:
    o.select_set(False)
sarm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for eb in sarm.data.edit_bones:
    h = warp(np.array((SW @ eb.head)[:]))[0]; t = warp(np.array((SW @ eb.tail)[:]))[0]
    roll = eb.roll
    eb.head = SW.inverted() @ Vector(h); eb.tail = SW.inverted() @ Vector(t); eb.roll = roll
bpy.ops.object.mode_set(mode='OBJECT')

# ---- weights: nearest warped source vertices ----
WSP = warp(SP)
kd = KDTree(len(WSP))
for i, p in enumerate(WSP):
    kd.insert(p, i)
kd.balance()
gname = {g.index: g.name for g in smesh.vertex_groups}
SW_ = [{gname[g.group]: g.weight for g in v.groups} for v in smesh.data.vertices]
for g in tmesh.vertex_groups[:]:
    tmesh.vertex_groups.remove(g)
groups = {n: tmesh.vertex_groups.new(name=n) for n in gname.values()}
for v in tmesh.data.vertices:
    acc = {}; wsum = 0
    for (co, j, d) in kd.find_n(v.co, 4):
        w = 1.0 / max(d, 1e-4) ** 2; wsum += w
        for n, gw in SW_[j].items():
            acc[n] = acc.get(n, 0) + w * gw
    tot = sum(acc.values()) or 1
    for n, gw in acc.items():
        if gw / tot > 0.01:
            groups[n].add([v.index], gw / tot, 'REPLACE')

# ---- swap meshes and export ----
bpy.data.objects.remove(smesh)
if AUTO:
    for g in tmesh.vertex_groups[:]:
        tmesh.vertex_groups.remove(g)
    for o in bpy.context.selected_objects: o.select_set(False)
    tmesh.select_set(True); sarm.select_set(True); bpy.context.view_layer.objects.active = sarm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    empty = sum(1 for v in tmesh.data.vertices if not v.groups)
    print('bone heat weights; vertices left unweighted:', empty)
else:
    tmesh.parent = sarm
    md = tmesh.modifiers.new('Armature', 'ARMATURE'); md.object = sarm
for p in tmesh.data.polygons:
    p.use_smooth = True
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='JPEG')
print('WROTE', out, len(tmesh.data.vertices), 'verts', len(sarm.data.bones), 'bones')

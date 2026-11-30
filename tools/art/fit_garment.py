"""Fit a Tripo garment build onto a rigged survivor body and skin it to the body's skeleton.
usage: blender-python fit_garment.py -- body_rig.glb garment.glb kind out.glb preview.glb
kind: kilt | cape | sandals
Writes out.glb (armature + garment only, ready to attach to the same skeleton in Godot)
and preview.glb (body + garment together, for checking).
"""
import bpy, sys, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index('--') + 1:]
BODY, GARM, KIND, OUT, PREV = a
bpy.ops.wm.read_factory_settings(use_empty=True)

bpy.ops.import_scene.gltf(filepath=BODY)
arm = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE'][0]
body = max([o for o in bpy.context.scene.objects if o.type == 'MESH' and o.parent == arm or (o.type == 'MESH' and o.find_armature() == arm)],
           key=lambda o: len(o.data.vertices))
for o in list(bpy.context.scene.objects):            # drop importer bone-shape helpers
    if o.type == 'MESH' and o is not body: bpy.data.objects.remove(o)
B = {b.name.split(':')[-1]: arm.matrix_world @ b.head_local for b in arm.data.bones}
BV = np.array([body.matrix_world @ v.co for v in body.data.vertices])

before = set(bpy.context.scene.objects)
bpy.ops.import_scene.gltf(filepath=GARM)
new = [o for o in bpy.context.scene.objects if o not in before]
gms = [o for o in new if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in gms: o.select_set(True)
bpy.context.view_layer.objects.active = gms[0]
if len(gms) > 1: bpy.ops.object.join()
g = bpy.context.view_layer.objects.active
g.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in new:
    if o.name in bpy.data.objects and o is not g: bpy.data.objects.remove(o)

def gverts(ob): return np.array([v.co for v in ob.data.vertices])
def place(ob, lo, hi):
    """scale/translate ob's verts so its bbox maps onto [lo, hi] per axis (x depth, y width, z height)"""
    P = gverts(ob); pmin, pmax = P.min(0), P.max(0)
    s = (np.array(hi) - np.array(lo)) / np.maximum(pmax - pmin, 1e-6)
    Q = (P - pmin) * s + np.array(lo)
    for v, q in zip(ob.data.vertices, Q): v.co = Vector(q)

def slab(z0, z1, sel=None):
    m = (BV[:, 2] >= z0) & (BV[:, 2] <= z1)
    if sel is not None: m &= sel
    S = BV[m]; return S.min(0), S.max(0)

if KIND == 'kilt':
    top = B['Spine'].z + 0.012; bot = (B['LeftLeg'].z + B['RightLeg'].z) / 2 - 0.01
    lo, hi = slab(bot, top, np.abs(BV[:, 1]) < 0.16)      # hips and thighs, arms excluded
    c = (lo + hi) / 2; half = (hi - lo) / 2 * np.array([1.18, 1.12, 1])
    place(g, [c[0] - half[0], c[1] - half[1], bot], [c[0] + half[0], c[1] + half[1], top])
elif KIND == 'cape':
    top = B['Neck'].z + 0.02; bot = B['Spine1'].z - 0.01
    lo, hi = slab(bot, top, np.abs(BV[:, 1]) < 0.13)       # torso and shoulder caps
    c = (lo + hi) / 2; half = (hi - lo) / 2 * np.array([1.3, 1.25, 1])
    place(g, [c[0] - half[0], c[1] - half[1], bot], [c[0] + half[0], c[1] + half[1], top])
elif KIND == 'sandals':
    gl = g.copy(); gl.data = g.data.copy(); bpy.context.collection.objects.link(gl)
    for ob, side in ((g, -1), (gl, 1)):                  # Right foot is -Y, left foot +Y
        lo, hi = slab(-1, 0.07, BV[:, 1] * side > 0.02)
        pad = np.array([0.012, 0.012, 0])
        place(ob, lo - pad, [hi[0] + pad[0], hi[1] + pad[1], 0.085])
        if side == 1:                                    # the sheet shows a right sandal: mirror for the left
            for v in ob.data.vertices: v.co.y = 2 * ((lo[1] + hi[1]) / 2) - v.co.y
            ob.data.flip_normals()
    bpy.ops.object.select_all(action='DESELECT'); g.select_set(True); gl.select_set(True)
    bpy.context.view_layer.objects.active = g; bpy.ops.object.join()

# push any garment vertex that sits inside or on the body out to 4 mm above the skin
dg = bpy.context.evaluated_depsgraph_get()
bm = bmesh.new(); bm.from_object(body, dg); bm.transform(body.matrix_world)
tree = BVHTree.FromBMesh(bm)
moved = 0
for v in g.data.vertices:
    loc, n, i, d = tree.find_nearest(v.co)
    if loc is None: continue
    if (v.co - loc).dot(n) < 0.004:
        v.co = loc + n * 0.004; moved += 1
print('pushed out', moved, 'of', len(g.data.vertices))

# skin: copy the body's weights from the nearest surface point
for vg in body.vertex_groups: g.vertex_groups.new(name=vg.name)
dt = g.modifiers.new('wt', 'DATA_TRANSFER'); dt.object = body
dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}; dt.vert_mapping = 'POLYINTERP_NEAREST'
dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
bpy.context.view_layer.objects.active = g; bpy.ops.object.modifier_apply(modifier='wt')
g.parent = arm
am = g.modifiers.new('Armature', 'ARMATURE'); am.object = arm
g.name = KIND

bpy.ops.export_scene.gltf(filepath=PREV, export_format='GLB')
bpy.data.objects.remove(body)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB')
print('WROTE', OUT, len(g.data.vertices))

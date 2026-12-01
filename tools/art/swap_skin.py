"""Put a new, more detailed mesh on an existing rig: same shape, new surface. Each new vertex takes the skin
weights of the nearest vertices of the rig's current mesh (blended over 4).
usage: swap_skin.py rigged.glb new_mesh.glb out.glb [turn_deg]"""
import bpy, sys, math
from mathutils import Matrix
from mathutils.kdtree import KDTree
rig_f, new_f, out = sys.argv[1:4]
TURN = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=rig_f)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
old = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')][0]
have = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=new_f)
new = [o for o in bpy.data.objects if o not in have and o.type == 'MESH'][0]
for o in [o for o in bpy.data.objects if o not in have and o is not new]: bpy.data.objects.remove(o)
mw = new.matrix_world.copy(); new.parent = None
new.data.transform(Matrix.Rotation(math.radians(TURN), 4, 'Z') @ mw); new.matrix_world = Matrix.Identity(4)
zmin = min(v.co.z for v in new.data.vertices)
for v in new.data.vertices: v.co.z -= zmin
print('armature world', [round(x, 3) for x in arm.matrix_world.to_euler()], arm.matrix_world.to_scale()[:])
OP = [old.matrix_world @ v.co for v in old.data.vertices]
kd = KDTree(len(OP))
for i, p in enumerate(OP): kd.insert(p, i)
kd.balance()
gname = {g.index: g.name for g in old.vertex_groups}
W = [{gname[g.group]: g.weight for g in v.groups} for v in old.data.vertices]
groups = {n: new.vertex_groups.new(name=n) for n in gname.values()}
for v in new.data.vertices:
    acc = {}
    for co, j, d in kd.find_n(v.co, 4):
        w = 1.0 / max(d, 1e-4) ** 2
        for n, gw in W[j].items(): acc[n] = acc.get(n, 0) + w * gw
    tot = sum(acc.values()) or 1
    for n, gw in acc.items():
        if gw / tot > 0.01: groups[n].add([v.index], gw / tot, 'REPLACE')
bpy.data.objects.remove(old)
new.parent = arm
new.matrix_parent_inverse = arm.matrix_world.inverted()
md = new.modifiers.new('Armature', 'ARMATURE'); md.object = arm
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='JPEG')
print('WROTE', out, len(new.data.vertices), 'verts')

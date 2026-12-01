"""Repair a Tripo rig that lost a leg: mirror an existing leg chain across the midline (y -> -y),
then give the missing leg's vertices the mirrored source leg's weights.
usage: mirror_leg.py in.glb out.glb <source bone prefix> <new bone prefix>
e.g.   mirror_leg.py peccary_rigged.glb fixed.glb tripo::0_Right_Limb_ tripo::0_LeftFront_Limb_"""
import bpy, sys, numpy as np, mathutils
src, dst, sp, npf = sys.argv[1:5]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
mesh = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm] or [o for o in bpy.data.objects if o.type == 'MESH']
mesh = mesh[0]
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
E_ = arm.data.edit_bones
srcb = sorted([b for b in E_ if b.name.startswith(sp)], key=lambda b: b.name)
mapn = {}
for b in srcb:
    nb = E_.new(npf + b.name[len(sp):]); mapn[b.name] = nb.name
    nb.head = (b.head.x, -b.head.y, b.head.z); nb.tail = (b.tail.x, -b.tail.y, b.tail.z); nb.roll = -b.roll
for b in srcb:
    nb = E_[mapn[b.name]]
    nb.parent = E_[mapn[b.parent.name]] if b.parent.name in mapn else b.parent
    nb.use_connect = b.use_connect
bpy.ops.object.mode_set(mode='OBJECT')
print('new bones', list(mapn.values()))

# vertex weights: source leg region mirrored
Mw = mesh.matrix_world; Ai = arm.matrix_world.inverted()
V = np.array([(Ai @ (Mw @ v.co))[:] for v in mesh.data.vertices])   # armature space
gi = {g.name: g.index for g in mesh.vertex_groups}
for n in mapn.values():
    mesh.vertex_groups.new(name=n)
gi = {g.name: g.index for g in mesh.vertex_groups}
src_idx = {gi[s] for s in mapn}
w_src = np.zeros(len(V))
for v in mesh.data.vertices:
    w_src[v.index] = sum(g.weight for g in v.groups if g.group in src_idx)
srcpts = V[w_src > 0.3]
lo, hi = srcpts.min(0), srcpts.max(0)
pad = 0.01
side = np.sign(np.median(srcpts[:, 1]))
# target region: the mirror of the source leg's box, on the other side
tgt = (V[:, 0] > lo[0] - pad) & (V[:, 0] < hi[0] + pad) & (V[:, 2] < hi[2] + pad) & (np.sign(V[:, 1]) == -side) \
      & (np.abs(V[:, 1]) > min(abs(lo[1]), abs(hi[1])) - pad)
from mathutils.kdtree import KDTree
kd = KDTree(len(V))
for i, p in enumerate(V): kd.insert(p, i)
kd.balance()
n = 0
for i in map(int, np.where(tgt)[0]):
    p = V[i].copy(); p[1] = -p[1]
    _, j, _ = kd.find(p); j = int(j)
    vs = mesh.data.vertices[j]
    ws = {g.group: g.weight for g in vs.groups}
    if sum(ws.get(s, 0) for s in src_idx) < 0.05: continue
    vt = mesh.data.vertices[i]
    for g in list(vt.groups): mesh.vertex_groups[g.group].remove([i])
    for gidx, w in ws.items():
        name = mesh.vertex_groups[gidx].name
        mesh.vertex_groups[gi[mapn.get(name, name)]].add([i], w, 'REPLACE')
    n += 1
print('reweighted verts', n)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='JPEG')

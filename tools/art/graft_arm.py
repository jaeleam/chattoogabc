"""Graft a full arm (shoulder to mid-forearm) from the rigged survivor body onto a first-person hand.

usage: graft_arm.py fp_hand_<side>.glb survivor_rigged.glb out.glb <Right|Left>

- The survivor's arm is scaled so its forearm is a hair slimmer than the hand's forearm stub, lined up on the
  stub's axis, and rolled to the angle where the survivor's own hand best overlaps the first-person hand. Its
  forearm is cut so it runs about 3 cm up inside the stub, which hides the join.
- New bones above the hand's existing root: shoulder -> upperarm -> lowerarm -> forearm (the old root). The hand's
  own bones, poses and actions are untouched; the arm bones rest in the survivor's relaxed pose.
- The arm keeps the survivor's skin texture, colour-matched to the hand at the join.
"""
import bpy, sys, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.kdtree import KDTree

hand_f, surv_f, out_f, SIDE = sys.argv[1:5]
ease_ = lambda t: 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=hand_f)
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere'):
        bpy.data.objects.remove(o)
harm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
hmesh = [o for o in bpy.data.objects if o.type == 'MESH'][0]
hand_objs = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=surv_f)
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere') and o not in hand_objs:
        bpy.data.objects.remove(o)
sarm = [o for o in bpy.data.objects if o.type == 'ARMATURE' and o is not harm][0]
smesh = [o for o in bpy.data.objects if o.type == 'MESH' and o is not hmesh][0]

HW = harm.matrix_world
fa = harm.data.bones['forearm']
wrist = HW @ fa.tail_local                      # (0,0,0)
fa_head = HW @ fa.head_local                    # forearm stub end
axis_h = (fa_head - wrist).normalized()         # wrist -> elbow direction in hand space
HP = np.array([(hmesh.matrix_world @ v.co)[:] for v in hmesh.data.vertices])


def proj(P, origin, ax):
    d = P - np.array(origin[:])
    t = d @ np.array(ax[:])
    r = np.linalg.norm(d - np.outer(t, np.array(ax[:])), axis=1)
    return t, r


th, rh = proj(HP, wrist, axis_h)
stub_len = th.max()
r_hand = np.median(rh[(th > stub_len - 0.03) & (th < stub_len - 0.01)])

SW = sarm.matrix_world
sb = sarm.data.bones
s_sh = SW @ sb[f'mixamorig:{SIDE}Shoulder'].head_local
s_arm = SW @ sb[f'mixamorig:{SIDE}Arm'].head_local
s_elb = SW @ sb[f'mixamorig:{SIDE}ForeArm'].head_local
s_wr = SW @ sb[f'mixamorig:{SIDE}Hand'].head_local
SP = np.array([(smesh.matrix_world @ v.co)[:] for v in smesh.data.vertices])
gi = {g.name: g.index for g in smesh.vertex_groups}


def wsum(names):
    idx = {gi[n] for n in names if n in gi}
    w = np.zeros(len(SP))
    for v in smesh.data.vertices:
        w[v.index] = sum(g.weight for g in v.groups if g.group in idx)
    return w


w_fore = wsum([f'mixamorig:{SIDE}ForeArm'])
w_arm = wsum([f'mixamorig:{SIDE}Shoulder', f'mixamorig:{SIDE}Arm', f'mixamorig:{SIDE}ForeArm'])
w_hand = wsum([f'mixamorig:{SIDE}Hand'])
axis_s = (s_elb - s_wr).normalized()
fl = (s_elb - s_wr).length
ts, rs = proj(SP, s_wr, axis_s)
band = (w_fore > 0.5) & (ts > 0.25 * fl) & (ts < 0.45 * fl)
r_surv = np.median(rs[band])
# survivor raw scale -> the hand's scale; first guess from the forearm radius at the stub end
SH = SP[:, 2].max() - SP[:, 2].min()
scale = 1.78 / SH                     # the survivor at true height (1.78 m), same as the third-person model
print('hand stub', round(stub_len, 3), 'r_hand', round(r_hand, 4), 'survivor forearm r', round(r_surv, 4), 'scale', round(scale, 3))

# rotation: survivor forearm axis -> hand forearm axis, then search the roll that overlaps the hands best
q_ax = axis_s.rotation_difference(axis_h)
hand_pts = SP[w_hand > 0.6]
kd = KDTree(len(HP))
for i, p in enumerate(HP):
    if (Vector(p) - wrist).dot(axis_h) < 0:          # only the hand itself (past the wrist)
        kd.insert(p, i)
kd.balance()


def place(P, roll_deg):
    q = Quaternion(axis_h, math.radians(roll_deg)) @ q_ax
    R = np.array(q.to_matrix())
    return (P - np.array(s_wr[:])) @ R.T * scale + np.array(wrist[:])


best = None
for roll in range(0, 360, 5):
    Q = place(hand_pts[::3], roll)
    d = np.mean([kd.find(p)[2] for p in Q])
    if best is None or d < best[1]:
        best = (roll, d)
roll = best[0]
print('roll', roll, 'mean hand overlap distance', round(best[1], 4))
q = Quaternion(axis_h, math.radians(roll)) @ q_ax
M = Matrix.Translation(wrist) @ (q.to_matrix().to_4x4() @ Matrix.Scale(scale, 4)) @ Matrix.Translation(-s_wr)


def X(p):
    return M @ Vector(p[:])


# ---- cut the arm out of the survivor and move it into place ----
bpy.context.view_layer.objects.active = smesh
for o in bpy.context.selected_objects:
    o.select_set(False)
smesh.select_set(True)
mw = smesh.matrix_world.copy()
smesh.parent = None
for m in list(smesh.modifiers):
    smesh.modifiers.remove(m)
smesh.data.transform(mw)
smesh.matrix_world = Matrix.Identity(4)
smesh.data.transform(M)
P2 = np.array([v.co[:] for v in smesh.data.vertices])
t2, _ = proj(P2, wrist, axis_h)
keep = (w_arm > 0.55) & (t2 > stub_len - 0.03)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.object.mode_set(mode='OBJECT')
for v in smesh.data.vertices:
    v.select = not keep[v.index]
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.delete(type='VERT')
bpy.ops.object.mode_set(mode='OBJECT')
print('arm vertices kept', len(smesh.data.vertices))
# fit the forearm to the stub's own outline where they meet, so there is no ledge: inside the stub the arm sits
# just under the hand's skin; over the next 5 cm it blends back to its own shape
u = axis_h.orthogonal().normalized(); w_ = axis_h.cross(u)
NB = 48
ring = np.zeros(NB); cnt = np.zeros(NB)
for p in HP:
    d = Vector(p) - wrist; t = d.dot(axis_h)
    if stub_len - 0.02 < t <= stub_len:
        rad = d - axis_h * t
        k = int(((math.atan2(rad.dot(w_), rad.dot(u)) + math.pi) / (2 * math.pi)) * NB) % NB
        ring[k] = max(ring[k], rad.length); cnt[k] += 1
for k in range(NB):
    if cnt[k] == 0:
        ring[k] = np.max(ring)
ring = np.convolve(np.r_[ring[-2:], ring, ring[:2]], np.ones(5) / 5, 'valid')
for v in smesh.data.vertices:
    d = v.co - wrist; t = d.dot(axis_h)
    if t > stub_len + 0.05:
        continue
    rad = d - axis_h * t; r = rad.length
    if r < 1e-6:
        continue
    k = int(((math.atan2(rad.dot(w_), rad.dot(u)) + math.pi) / (2 * math.pi)) * NB) % NB
    target = 0.96 * ring[k]
    f = 1.0 if t <= stub_len else 1 - ease_((t - stub_len) / 0.05)
    v.co = wrist + axis_h * t + rad * ((1 - f) + f * target / r)

# cut the shoulder cleanly: drop the chest and back, keep the deltoid cap
up_ax = (X(s_arm) - X(s_elb)).normalized()
cut_o = X(s_arm) + up_ax * 0.01
bm_del = [v.index for v in smesh.data.vertices if (v.co - cut_o).dot(up_ax) > 0
          or (v.co - X(s_arm)).dot(up_ax) > -0.06 and ((v.co - X(s_arm)) - up_ax * (v.co - X(s_arm)).dot(up_ax)).length > 0.062]
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
for v in smesh.data.vertices:
    v.select = v.index in set(bm_del)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='VERT'); bpy.ops.object.mode_set(mode='OBJECT')
print('shoulder trimmed', len(bm_del), 'vertices')

# ---- colour-match the survivor skin to the hand at the join ----
def tex_of(obj):
    for n in obj.data.materials[0].node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            l = n.inputs['Base Color'].links
            if l:
                return l[0].from_node.image
    return None


def mean_col(obj, img, sel):
    W_, H_ = img.size
    px = np.array(img.pixels[:]).reshape(H_, W_, 4)
    uv = obj.data.uv_layers.active.data
    cols = []
    for poly in obj.data.polygons:
        for li in poly.loop_indices:
            vi = obj.data.loops[li].vertex_index
            if sel(vi):
                u, v = uv[li].uv
                cols.append(px[int((v % 1) * (H_ - 1)), int((u % 1) * (W_ - 1)), :3])
    return np.median(np.array(cols), 0)


h_img, s_img = tex_of(hmesh), tex_of(smesh)
HPw = np.array([(hmesh.matrix_world @ v.co)[:] for v in hmesh.data.vertices])
th2, _ = proj(HPw, wrist, axis_h)
c_hand = mean_col(hmesh, h_img, lambda vi: th2[vi] > stub_len - 0.06)
P3 = np.array([v.co[:] for v in smesh.data.vertices])
t3, _ = proj(P3, wrist, axis_h)
c_arm = mean_col(smesh, s_img, lambda vi: t3[vi] < stub_len + 0.06)
gain = c_hand / np.maximum(c_arm, 1e-3)
print('skin hand', c_hand.round(3), 'arm', c_arm.round(3), 'gain', gain.round(3))
new = s_img.copy()
new.name = 'arm_skin'
new.scale(2048, 2048)
px = np.array(new.pixels[:]).reshape(-1, 4)
px[:, :3] = np.clip(px[:, :3] * gain, 0, 1)
new.pixels = px.ravel().tolist()
new.pack()
for n in smesh.data.materials[0].node_tree.nodes:
    if n.type == 'TEX_IMAGE' and n.image == s_img:
        n.image = new
for n in smesh.data.materials[0].node_tree.nodes:     # the survivor's other maps are 4K; 2K is plenty for an arm
    if n.type == 'TEX_IMAGE' and n.image is not new and n.image.size[0] > 2048:
        n.image.scale(2048, 2048)
smesh.data.materials[0].name = 'arm_skin'

# ---- bones: shoulder -> upperarm -> lowerarm -> forearm (existing root) ----
bpy.context.view_layer.objects.active = harm
for o in bpy.context.selected_objects:
    o.select_set(False)
harm.select_set(True)
Hi = HW.inverted()
bpy.ops.object.mode_set(mode='EDIT')
E = harm.data.edit_bones
b_sh = E.new('shoulder'); b_sh.head = Hi @ X(s_sh); b_sh.tail = Hi @ X(s_arm)
b_up = E.new('upperarm'); b_up.head = Hi @ X(s_arm); b_up.tail = Hi @ X(s_elb)
b_lo = E.new('lowerarm'); b_lo.head = Hi @ X(s_elb); b_lo.tail = E['forearm'].head.copy()
b_up.parent = b_sh; b_lo.parent = b_up; b_lo.use_connect = False
E['forearm'].parent = b_lo
bpy.ops.object.mode_set(mode='OBJECT')

# ---- skin the arm: rename survivor groups to the new bones ----
ren = {f'mixamorig:{SIDE}Shoulder': 'shoulder', f'mixamorig:{SIDE}Arm': 'upperarm', f'mixamorig:{SIDE}ForeArm': 'lowerarm',
       f'mixamorig:{SIDE}Hand': 'lowerarm'}
gnames = {g.index: g.name for g in smesh.vertex_groups}
W2 = {}
for v in smesh.data.vertices:
    acc = {}
    for g in v.groups:
        nm = ren.get(gnames[g.group], 'shoulder')
        acc[nm] = acc.get(nm, 0) + g.weight
    s = sum(acc.values()) or 1
    W2[v.index] = {k: w / s for k, w in acc.items()}
for g in list(smesh.vertex_groups):
    smesh.vertex_groups.remove(g)
for nm in ('shoulder', 'upperarm', 'lowerarm'):
    smesh.vertex_groups.new(name=nm)
for vi, acc in W2.items():
    for nm, w in acc.items():
        smesh.vertex_groups[nm].add([vi], w, 'REPLACE')

# ---- join into the hand mesh and bind ----
for o in list(bpy.data.objects):
    if o in (sarm,) or (o.type == 'ARMATURE' and o is not harm):
        bpy.data.objects.remove(o)
for o in bpy.context.selected_objects:
    o.select_set(False)
smesh.matrix_world = Matrix.Identity(4)
smesh.select_set(True); hmesh.select_set(True)
bpy.context.view_layer.objects.active = hmesh
bpy.ops.object.join()
hmesh.name = hmesh.name.replace('hand_', 'arm_')
if not any(m.type == 'ARMATURE' for m in hmesh.modifiers):
    md = hmesh.modifiers.new('Armature', 'ARMATURE'); md.object = harm
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o is not hmesh:
        bpy.data.objects.remove(o)
harm.name = harm.name.replace('hand_', 'arm_')
bpy.ops.export_scene.gltf(filepath=out_f, export_format='GLB', export_image_format='JPEG',
                          export_animation_mode='ACTIONS')
print('WROTE', out_f, len(hmesh.data.vertices), 'verts')

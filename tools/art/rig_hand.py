"""Rig a Tripo first-person hand + forearm (fingers up +Z, palm facing +X) with forearm, hand and 3 bones per digit.
Detects the wrist, the four fingers and the thumb from the mesh; weights by distance to bone segments;
adds three actions (open, grip_haft, grip_stone); exports a glb.
usage: python3 rig_hand.py -- in.glb out.glb right|left [preview_prefix]
'left' mirrors the mesh first (the build is a right hand)."""
import bpy, sys, math, numpy as np
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT, SIDE = a[0], a[1], a[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in ms: o.select_set(True)
bpy.context.view_layer.objects.active = ms[0]
if len(ms) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active; ob.parent = None
for o in list(bpy.context.scene.objects):
    if o is not ob: bpy.data.objects.remove(o)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = ob.data
V = np.array([v.co for v in me.vertices])
if SIDE == 'left':                                  # mirror across the width axis (Y)
    V[:, 1] *= -1
    for v, p in zip(me.vertices, V): v.co = Vector(p)
    me.flip_normals()

z0, z1 = V[:, 2].min(), V[:, 2].max(); L = z1 - z0
def slab(z, h=0.004): return V[np.abs(V[:, 2] - z) < h]
# wrist: narrowest Y-width between 30% and 60% of the height
zs = np.linspace(z0 + .3 * L, z0 + .6 * L, 40)
wid = [np.ptp(slab(z)[:, 1]) if len(slab(z)) else 9 for z in zs]
zw = zs[int(np.argmin(wid))]
# true size: wrist to fingertip = 19 cm; put the wrist centre at the origin
s = 0.19 / (z1 - zw)
wc = slab(zw).mean(0)
V = (V - np.array([wc[0], wc[1], zw])) * s
for v, p in zip(me.vertices, V): v.co = Vector(p)
z0, z1 = V[:, 2].min(), V[:, 2].max(); L = z1 - z0
def slab(z, h=0.0015): return V[np.abs(V[:, 2] - z) < h]
# outline seen from the palm (Y across, Z up): fingertips are peaks of the top contour, finger gaps are valleys
B = 0.001
yb = np.round(V[:, 1] / B).astype(int); ymin = yb.min(); nb = yb.max() - ymin + 1
ztop = np.full(nb, -1.0)
np.maximum.at(ztop, yb - ymin, V[:, 2])
ok = ztop > 0
from numpy.lib.stride_tricks import sliding_window_view as swv
zt = ztop.copy(); zt[~ok] = 0
zs = np.convolve(zt, np.ones(5) / 5, mode='same')
def peaks(z):
    from scipy.signal import find_peaks
    p, pr = find_peaks(z, prominence=0.006, distance=8, height=0.03)
    return list(p)
pk = peaks(zs)
yk = [(p + ymin) * B for p in pk]
print('PEAKS', [(round(y, 4), round(zs[p], 4)) for y, p in zip(yk, pk)])
# the thumb is the lowest peak that sits at one end of the row; the other four are fingers
order_pk = sorted(range(len(pk)), key=lambda k: yk[k])
if len(pk) >= 5:
    lo_end, hi_end = order_pk[0], order_pk[-1]
    th = lo_end if zs[pk[lo_end]] < zs[pk[hi_end]] else hi_end
    tsign = 1 if th == hi_end else -1
    fing = [k for k in order_pk if k != th][-4:] if tsign == -1 else [k for k in order_pk if k != th][:4]
    fing = [k for k in order_pk if k != th]
    fing = sorted(fing, key=lambda k: abs(yk[k] - yk[th]))[:4]
else:
    raise SystemExit('found %d peaks' % len(pk))
fing = sorted(fing, key=lambda k: -tsign * yk[k] * -1)   # nearest the thumb first
fing = sorted(fing, key=lambda k: abs(yk[k] - yk[th]))
names = ['index', 'middle', 'ring', 'pinky']
fy = [yk[k] for k in fing]; fz = [zs[pk[k]] for k in fing]
def valley(ya, yb_):
    a_, b_ = sorted([int(round(ya / B)) - ymin, int(round(yb_ / B)) - ymin]); seg = zs[a_:b_ + 1]
    j = int(np.argmin(seg)); return (a_ + j + ymin) * B, seg[j]
vals = [valley(fy[k], fy[k + 1]) for k in range(3)]
web = float(np.mean([v[1] for v in vals]))
print('FINGERS', [round(y, 4) for y in fy], 'WEB', round(web, 4))
def centre(zc, yc, r=0.006):
    P = V[(np.abs(V[:, 2] - zc) < .003) & (np.abs(V[:, 1] - yc) < r)]
    return P.mean(0) if len(P) else np.array([0, yc, zc])
bones = {}
bones['forearm'] = (np.r_[V[V[:, 2] < z0 + .01][:, :2].mean(0), z0 + .01], np.zeros(3))
knuckle = web - 0.025
# base y of each finger: midway between its neighbouring valleys (outer fingers mirror the inner gap)
vy = [v[0] for v in vals]
bases_y = [fy[0] + (fy[0] - vy[0]) * 0.0 + (vy[0] - fy[0]) * 0.0] + [ (vy[k-1] + vy[k]) / 2 for k in (1, 2)] + [fy[3]]
bases_y[0] = vy[0] + (vy[0] - vy[1]) / 2 if True else fy[0]
bases_y[3] = vy[2] - (vy[1] - vy[2]) / 2
for n, by, ty, tz in zip(names, bases_y, fy, fz):
    base = centre(knuckle, by, 0.008)
    tip = np.array([centre(tz - 0.004, ty)[0], ty, tz])
    pts = [base] + [centre(base[2] + t * (tz - base[2]), by + t * (ty - by)) for t in (.45, .75)] + [tip]
    for k in range(3): bones[f'{n}_0{k+1}'] = (pts[k], pts[k + 1])
mc = bones['middle_01'][0]; bones['hand'] = (np.zeros(3), mc)
ty_, tz_ = yk[th], zs[pk[th]]
ttip = np.array([centre(tz_ - 0.004, ty_)[0], ty_, tz_])
tbase = np.array([centre(0.02, tsign * 0.015, .012)[0], tsign * 0.015, 0.02])
tp = [tbase + t * (ttip - tbase) for t in (0, .4, .72)] + [ttip]
for k in range(3): bones[f'thumb_0{k+1}'] = (tp[k], tp[k + 1])
cols = fy

arm_d = bpy.data.armatures.new('hand_rig'); arm = bpy.data.objects.new(f'hand_{SIDE}_rig', arm_d)
bpy.context.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT'); eb = arm_d.edit_bones
order = ['forearm', 'hand'] + [f'{n}_0{k}' for n in ['thumb'] + names for k in (1, 2, 3)]
for n in order:
    h, t = bones[n]; b = eb.new(n); b.head = Vector(h); b.tail = Vector(t)
    if np.linalg.norm(np.array(t) - np.array(h)) < 1e-4: b.tail = b.head + Vector((0, 0, .01))
    b.align_roll(Vector((1, -tsign * 0.9, 0)) if n.startswith('thumb') else Vector((1, 0, 0)))   # local Z toward the palm; the thumb bends across it
for n in order:
    b = eb[n]
    if n == 'hand': b.parent = eb['forearm']
    elif n != 'forearm':
        k = int(n[-1]); b.parent = eb['hand'] if k == 1 else eb[n[:-1] + str(k - 1)]
        if k > 1: b.use_connect = True
bpy.ops.object.mode_set(mode='OBJECT')

# weights: try Blender's automatic (heat) weights first
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
heat_ok = len(ob.vertex_groups) == len(order) and sum(1 for v in me.vertices if len(v.groups)) > .95 * len(me.vertices)
print('HEAT', heat_ok)
def weld_weights():
    # vertices duplicated along UV seams must share weights, or the seams crack open when the fingers bend
    P = np.array([v.co for v in me.vertices]); key = np.round(P / 1e-5).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    G = len(ob.vertex_groups); W = np.zeros((len(P), G))
    for v in me.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    S = np.zeros((inv.max() + 1, G)); np.add.at(S, inv, W); C = np.bincount(inv)[:, None]; A = S[inv] / C[inv]
    for gi, vg in enumerate(ob.vertex_groups):
        idx = np.where(A[:, gi] > 1e-4)[0]; zero = np.where((A[:, gi] <= 1e-4) & (W[:, gi] > 0))[0]
        for i in idx: vg.add([int(i)], float(A[i, gi]), 'REPLACE')
        if len(zero): vg.remove([int(i) for i in zero])
    print('WELDED', int((np.bincount(inv) > 1).sum()), 'seam groups')
def fence_thumb():
    # keep the palm on the hand bone: thumb weights fade out toward the palm centre and below the thumb's root
    names_ = [g.name for g in ob.vertex_groups]; gi = {n: i for i, n in enumerate(names_)}
    th = [gi[n] for n in names_ if n.startswith('thumb')]; hb = gi['hand']
    P = np.array([v.co for v in me.vertices])
    side = tsign * P[:, 1]
    f = np.clip((side - 0.010) / 0.022, 0, 1) * np.clip((P[:, 2] - 0.012) / 0.02, 0, 1)
    moved = 0
    for v, k in zip(me.vertices, f):
        if k >= 0.999: continue
        tot = 0.0
        for g in v.groups:
            if g.group in th:
                cut = g.weight * (1 - k); g.weight -= cut; tot += cut
        if tot > 1e-4:
            ob.vertex_groups[hb].add([v.index], tot + sum(g.weight for g in v.groups if g.group == hb), 'REPLACE'); moved += 1
    print('THUMB FENCE moved', moved)
if heat_ok:
    weld_weights(); fence_thumb(); weld_weights()
if heat_ok:
    order_w = None
else:
    for g in list(ob.vertex_groups): ob.vertex_groups.remove(g)
    for m in list(ob.modifiers): ob.modifiers.remove(m)
# fallback: inverse distance to each bone segment, local (power 6), top 3 bones
segs = {n: (np.array(bones[n][0]), np.array(bones[n][1])) for n in order}
def segdist(P, A, B):
    AB = B - A; t = np.clip(((P - A) @ AB) / max(AB @ AB, 1e-9), 0, 1); return np.linalg.norm(P - (A + t[:, None] * AB), axis=1)
D = np.stack([segdist(V, *segs[n]) for n in order], 1) + 1e-4
W = 1 / D ** 6; top = np.argsort(-W, 1)[:, :3]; Wt = np.zeros_like(W)
np.put_along_axis(Wt, top, np.take_along_axis(W, top, 1), 1); Wt /= Wt.sum(1, keepdims=True)
if not heat_ok:
    for j, n in enumerate(order):
        g = ob.vertex_groups.new(name=n)
        for i in np.where(Wt[:, j] > .01)[0]: g.add([int(i)], float(Wt[i, j]), 'REPLACE')
    ob.parent = arm; md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm
ob.name = f'hand_{SIDE}'

# poses as actions; curl sign chosen so fingertips move toward the palm (+X)
def curl_sign():
    pb = arm.pose.bones['index_02']; tip0 = (arm.matrix_world @ pb.tail).x
    pb.rotation_mode = 'XYZ'; pb.rotation_euler = (math.radians(30), 0, 0); bpy.context.view_layer.update()
    tip1 = (arm.matrix_world @ arm.pose.bones['index_02'].tail).x; pb.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
    return 1 if tip1 > tip0 else -1
sg = curl_sign()
POSES = {
    'open': {},
    'grip_haft': {**{f'{n}_0{k}': c for n in names for k, c in zip((1, 2, 3), (70, 95, 55))},
                  'thumb_01': 12, 'thumb_02': 35, 'thumb_03': 30},
    'grip_stone': {**{f'{n}_0{k}': c for n in names for k, c in zip((1, 2, 3), (40, 55, 35))},
                   'thumb_01': 15, 'thumb_02': 25, 'thumb_03': 18},
}
arm.animation_data_create()
for pname, P in POSES.items():
    act = bpy.data.actions.new(pname); arm.animation_data.action = act
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'; pb.rotation_euler = (sg * math.radians(P.get(pb.name, 0)), 0, 0)
        pb.keyframe_insert('rotation_euler', frame=1)
    tr = arm.animation_data.nla_tracks.new(); tr.name = pname; tr.strips.new(pname, 1, act); act.use_fake_user = True
arm.animation_data.action = None
for pb in arm.pose.bones: pb.rotation_euler = (0, 0, 0)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animation_mode='NLA_TRACKS')
print('BONES', {n: (np.round(bones[n][0],3).tolist(), np.round(bones[n][1],3).tolist()) for n in ['index_01','middle_01','middle_03','thumb_01','thumb_03']}); print('RIGGED', SIDE, 'curl', sg, 'thumb', tsign, 'web', round(web, 4), 'fingers y', [round(c, 4) for c in cols])

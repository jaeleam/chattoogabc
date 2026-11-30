"""Route A pilot: hand-keyed deer clips, made by script on the whitetail doe's own Tripo skeleton.

Run:  python3 key_deer.py <in_rigged.glb> <out_anim.glb>
Clips: idle (loop), walk (loop, in place), run (loop, in place), alert (one-shot, holds), death (one-shot, holds).

Axes on this model: head toward +X, up +Z, the deer's left is +Y. Every leg, spine and tail move here is a turn about
the world Y axis (the sideways axis), so the turn is applied in each bone's own frame and stays exact down the chain.
"""
import bpy, sys, math
from mathutils import Vector, Quaternion, Matrix

src, dst = sys.argv[1], sys.argv[2]
FPS = 30

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
sc.render.fps = FPS
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
bpy.context.view_layer.objects.active = arm
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)

P = arm.pose.bones
B = arm.data.bones

# ---- bone map, read from the skeleton (Tripo's labels on this rig are wrong in places) ----
LEGS = {
    'LH': ['tripo::0_Left_Limb_0', 'tripo::0_Left_Limb_1', 'tripo::0_Left_Limb_2', 'tripo::0_Left_Limb_3'],
    'RH': ['tripo::1_Right_Limb_0', 'tripo::1_Right_Limb_1', 'tripo::1_Right_Limb_2', 'tripo::1_Right_Limb_3'],
    'LF': ['tripo::0_Right_Limb_4', 'tripo::0_Right_Limb_5', 'tripo::0_Right_Limb_6', 'tripo::0_Right_Limb_7', 'tripo::0_Right_Limb_8'],
    'RF': ['bone_28', 'bone_29', 'bone_30', 'bone_31', 'bone_32'],
}
BACK = ['tripo::0_Right_Limb_0', 'tripo::0_Right_Limb_1', 'tripo::0_Right_Limb_2', 'tripo::0_Right_Limb_3']  # pelvis -> withers
NECK = ['tripo::Spine_0', 'tripo::Spine_1', 'tripo::Head_0']
HEAD = ['tripo::Head_1', 'tripo::Head_2']
EARS = ['bone_22', 'bone_23']
TAIL = ['bone_37', 'bone_38', 'bone_39', 'tripo::1_Left_Limb_0']
ROOT = 'tripo::Root'

HEIGHT = 1.0  # model is normalised to about 1 m; root moves are in these units

for pb in P:
    pb.rotation_mode = 'QUATERNION'


def fix_tail_weights(r_tail=0.045):
    """Tripo spread the tail bones' weights down the backs of the thighs, so lifting the tail dragged a strip of rump
    skin out with it. Keep tail weights only near the tail itself; hand the rest to the hind leg on that side."""
    me_ob = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')][0]
    gi = {g.name: g.index for g in me_ob.vertex_groups}
    segs = [(arm.matrix_world @ B[t].head_local, arm.matrix_world @ B[t].tail_local) for t in TAIL]
    tip_z = segs[-1][1].z

    def dist_to_tail(p):
        best = 1e9
        for a, b in segs:
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
            best = min(best, (a + ab * t - p).length)
        return best

    from mathutils.kdtree import KDTree
    tail_idx = {gi[t] for t in TAIL if t in gi}
    clean = [v for v in me_ob.data.vertices if not any(g.group in tail_idx and g.weight > 0.01 for g in v.groups)]
    kd = KDTree(len(clean))
    for i, v in enumerate(clean):
        kd.insert(me_ob.matrix_world @ v.co, i)
    kd.balance()
    plan = []
    for v in me_ob.data.vertices:
        p = me_ob.matrix_world @ v.co
        d = dist_to_tail(p)
        keep = max(0.0, min(1.0, (r_tail * 1.6 - d) / (r_tail * 0.6)))
        if p.z < tip_z - 0.02:          # nothing below the tail tip belongs to the tail
            keep = 0.0
        keep *= max(0.0, min(1.0, (0.04 - abs(p.y)) / 0.015))   # the tail is narrow: thigh skin either side isn't it
        if keep >= 1.0 or not any(g.group in tail_idx and g.weight > 0 for g in v.groups):
            continue
        # borrow the skin weights of the nearest vertex that the tail doesn't move
        _, j, _ = kd.find(p)
        donor = [(g.group, g.weight) for g in clean[j].groups]
        plan.append((v.index, keep, donor))
    for vi, keep, donor in plan:
        v = me_ob.data.vertices[vi]
        for g in v.groups:
            g.weight *= keep if g.group in tail_idx else 1.0
        old_total = sum(g.weight for g in v.groups if g.group not in tail_idx)
        tail_total = sum(g.weight for g in v.groups if g.group in tail_idx)
        for g in v.groups:
            if g.group not in tail_idx:
                g.weight *= keep
        for grp, w in donor:
            me_ob.vertex_groups[grp].add([vi], w * (1 - keep), 'ADD')
    moved = len(plan)
    print('tail weights moved off', moved, 'thigh vertices')


fix_tail_weights()


def smooth_rump(passes=6):
    """Blend the skin weights over the rump and the backs of the thighs, so the skin between the legs stretches
    with them instead of tearing into flaps when the hind legs swing far in the gallop."""
    me_ob = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')][0]
    hip = arm.matrix_world @ B[LEGS['LH'][0]].head_local
    stifle = arm.matrix_world @ B[LEGS['LH'][1]].head_local
    for v in me_ob.data.vertices:
        p = me_ob.matrix_world @ v.co
        v.select = p.x < hip.x + 0.06 and stifle.z - 0.06 < p.z < hip.z + 0.05
    bpy.ops.object.select_all(action='DESELECT')
    me_ob.select_set(True)
    bpy.context.view_layer.objects.active = me_ob
    bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
    me_ob.data.use_paint_mask_vertex = True
    bpy.ops.object.vertex_group_smooth(group_select_mode='ALL', factor=0.6, repeat=passes)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.objects.active = arm
    print('rump weights smoothed on', sum(v.select for v in me_ob.data.vertices), 'vertices')


smooth_rump()


def axis_local(name, world_axis):
    return (B[name].matrix_local.to_3x3().inverted() @ Vector(world_axis)).normalized()


def q_about(name, world_axis, deg):
    return Quaternion(axis_local(name, world_axis), math.radians(deg))


class Pose:
    """Collects turns per bone for one frame, then keys them all."""
    def __init__(self):
        self.rot = {}
        self.loc = Vector((0, 0, 0))
        self.root_extra = Quaternion()

    def turn(self, name, deg, axis=(0, 1, 0)):
        q = q_about(name, axis, deg)
        self.rot[name] = q @ self.rot.get(name, Quaternion())


def key(pose, frame):
    for pb in P:
        q = pose.rot.get(pb.name, Quaternion())
        if pb.name == ROOT:
            q = pose.root_extra @ q
            pb.location = B[ROOT].matrix_local.to_3x3().inverted() @ pose.loc
            pb.keyframe_insert('location', frame=frame)
        pb.rotation_quaternion = q
        pb.keyframe_insert('rotation_quaternion', frame=frame)


def new_action(name):
    arm.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data.action = act
    for pb in P:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
    return act


def finish(act, cyclic):
    for fc in _fcurves(act):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR' if cyclic else 'BEZIER'
    arm.animation_data.action = None


def _fcurves(act):
    if hasattr(act, 'fcurves') and len(getattr(act, 'fcurves', [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, 'layers', []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out += list(bag.fcurves)
    return out


ease = lambda t: 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))
lerp = lambda a, b, t: a + (b - a) * t


# ---- one leg's pose in a stride ----
# s: swing in degrees, + = foot forward. lift: 0..1 fold during the swing phase.
def leg(pose, which, s, lift, reach=1.0):
    b = LEGS[which]
    if which.endswith('H'):
        pose.turn(b[0], -s)                    # hip: swing the thigh
        pose.turn(b[1], 34 * lift)             # stifle folds
        pose.turn(b[2], -52 * lift)            # hock folds, lifting the cannon
        pose.turn(b[3], 30 * lift)             # fetlock curls the hoof
    else:
        pose.turn(b[0], -0.35 * s)             # shoulder blade rocks
        pose.turn(b[1], -0.65 * s - 10 * lift) # upper arm swings, a little forward on lift
        pose.turn(b[2], -12 * lift * reach)    # forearm reaches
        pose.turn(b[3], 75 * lift)             # knee folds the cannon back
        pose.turn(b[4], 35 * lift)             # fetlock curls


def stride(pose, which, phase, duty, amp, lift_amt):
    """phase 0..1. Stance from phase 0 to duty (foot moves back), swing after (foot lifts and comes forward)."""
    p = phase % 1.0
    if p < duty:
        t = p / duty
        s = lerp(amp, -amp, t)
        lift = 0.0
    else:
        t = (p - duty) / (1 - duty)
        s = lerp(-amp, amp, ease(t))
        lift = math.sin(math.pi * t) * lift_amt
    leg(pose, which, s, lift)
    return p < duty


def head_neck(pose, neck_pitch=0.0, head_pitch=0.0, yaw=0.0):
    for i, n in enumerate(NECK):
        pose.turn(n, neck_pitch / len(NECK))
        if yaw:
            pose.turn(n, yaw / len(NECK), axis=(0, 0, 1))
    for n in HEAD:
        pose.turn(n, head_pitch / len(HEAD))


def tail(pose, raise_deg, sway=0.0):
    for n in TAIL:
        pose.turn(n, raise_deg / len(TAIL))
        if sway:
            pose.turn(n, sway / len(TAIL), axis=(0, 0, 1))


def ears(pose, forward_deg):
    for n in EARS:
        pose.turn(n, -forward_deg)


# ======================= clips =======================

def make_idle():
    act = new_action('idle')
    n = 120  # 4 s loop
    for f in range(0, n + 1, 2):
        t = f / n
        pose = Pose()
        br = math.sin(2 * math.pi * t * 2)                     # two breaths a loop
        for i, b in enumerate(BACK):
            pose.turn(b, 0.6 * br * (1 if i < 2 else -1))
        pose.loc = Vector((0, 0, 0.002 * br * HEIGHT))
        look = math.sin(2 * math.pi * t) * 6                  # slow look side to side
        head_neck(pose, neck_pitch=1.5 * br, head_pitch=0, yaw=look)
        flick = max(0.0, math.sin(2 * math.pi * (t * 3))) ** 8  # quick ear and tail flicks
        ears(pose, 10 * flick)
        tail(pose, 4 + 10 * flick, sway=8 * math.sin(2 * math.pi * t * 3))
        shift = 1.5 * math.sin(2 * math.pi * t)               # weight shift between hind legs
        leg(pose, 'LH', shift, 0)
        leg(pose, 'RH', -shift, 0)
        key(pose, f)
    finish(act, True)


def make_walk():
    act = new_action('walk')
    n = 36  # 1.2 s per stride cycle (walk ~1.1 m/s at full size)
    phases = {'LH': 0.0, 'LF': 0.25, 'RH': 0.5, 'RF': 0.75}   # lateral-sequence walk
    for f in range(0, n + 1):
        t = f / n
        pose = Pose()
        for k, ph in phases.items():
            stride(pose, k, t + ph, duty=0.62, amp=17 if k.endswith('H') else 15, lift_amt=0.75)
        pose.loc = Vector((0, 0, -0.006 * HEIGHT * (0.5 + 0.5 * math.cos(4 * math.pi * t))))
        pose.root_extra = Quaternion(axis_local(ROOT, (1, 0, 0)), math.radians(1.5 * math.sin(2 * math.pi * t)))
        head_neck(pose, neck_pitch=3 * math.sin(4 * math.pi * t + 0.6), head_pitch=0)
        tail(pose, 2, sway=6 * math.sin(2 * math.pi * t))
        key(pose, f)
    finish(act, True)


def make_run():
    act = new_action('run')
    n = 18  # 0.6 s per bound: a rotary gallop
    phases = {'LH': 0.0, 'RH': 0.1, 'LF': 0.48, 'RF': 0.58}
    for f in range(0, n + 1):
        t = f / n
        pose = Pose()
        for k, ph in phases.items():
            stride(pose, k, t + ph, duty=0.34, amp=22 if k.endswith('H') else 28, lift_amt=0.65 if k.endswith('H') else 1.0)
        flex = math.sin(2 * math.pi * (t + 0.05))             # back flexes and extends with the stride
        for i, b in enumerate(BACK):                          # front of the back only: the tail hangs off the root,
            if i >= 2:                                        # so bending the pelvis bones would pull the rump off it
                pose.turn(b, -3.5 * flex)
        tail(pose, 0, sway=0)
        pose.root_extra = Quaternion(axis_local(ROOT, (0, 1, 0)), math.radians(5 * math.sin(2 * math.pi * (t + 0.3))))
        pose.loc = Vector((0, 0, 0.05 * HEIGHT * max(0.0, math.sin(2 * math.pi * (t + 0.25)))))
        head_neck(pose, neck_pitch=10 + 6 * math.sin(2 * math.pi * t), head_pitch=-6)
        tail(pose, 7, sway=0)                                # tail lifts when it runs (the mesh tears if lifted much more)
        key(pose, f)
    finish(act, True)


def make_alert():
    act = new_action('alert')
    n = 60  # 2 s: head snaps up, ears forward, tail flags, forefoot stamps, then holds
    for f in range(0, n + 1, 1):
        t = f / n
        pose = Pose()
        up = ease(t / 0.2)
        head_neck(pose, neck_pitch=-22 * up, head_pitch=10 * up, yaw=8 * up)
        ears(pose, 25 * up)
        tail(pose, 7 * ease((t - 0.1) / 0.2))
        for i, b in enumerate(BACK):
            pose.turn(b, -2 * up * (1 if i < 2 else 0))
        stamp = 0.0
        if 0.4 < t < 0.55:
            stamp = math.sin(math.pi * (t - 0.4) / 0.15)
        if 0.6 < t < 0.75:
            stamp = math.sin(math.pi * (t - 0.6) / 0.15)
        leg(pose, 'LF', 4 * stamp, 0.6 * stamp)
        leg(pose, 'RF', 0, 0)
        leg(pose, 'LH', -3 * up, 0.08 * up)
        leg(pose, 'RH', -3 * up, 0.08 * up)
        pose.loc = Vector((0, 0, -0.01 * HEIGHT * up))
        key(pose, f)
    finish(act, False)


def make_death():
    act = new_action('death')
    n = 54  # 1.8 s: legs buckle, body drops and rolls onto its side, then holds
    for f in range(0, n + 1, 1):
        t = f / n
        pose = Pose()
        buckle = ease(t / 0.45)
        drop = ease(t / 0.42)          # body sinks with the legs, so the hooves stay on the ground
        roll = ease((t - 0.35) / 0.45)
        settle = ease((t - 0.75) / 0.25)
        for k in ('LF', 'RF'):
            leg(pose, k, -4 * buckle + 10 * roll, 0.7 * buckle * (1 - 0.6 * roll))
        for k in ('LH', 'RH'):
            leg(pose, k, -2 * buckle + 12 * roll, 0.6 * buckle * (1 - 0.5 * roll))
        head_neck(pose, neck_pitch=25 * buckle - 15 * roll + 20 * settle, head_pitch=10 * buckle)
        ears(pose, -20 * buckle)
        tail(pose, -8 * buckle)
        pose.root_extra = Quaternion(axis_local(ROOT, (1, 0, 0)), math.radians(-82 * roll))
        pose.loc = Vector((0, 0.16 * HEIGHT * roll, -(0.40 * drop + 0.06 * roll) * HEIGHT))
        key(pose, f)
    finish(act, False)


make_idle(); make_walk(); make_run(); make_alert(); make_death()


def relax_torn_skin(clip='run', limit=1.7, rings=2, passes=25):
    """Find rump skin that tears in a clip (edges stretched past `limit` times their rest length, behind the hips)
    and blend its weights with the skin around it until it moves with its neighbours."""
    import numpy as np
    me_ob = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')][0]
    hip_x = (arm.matrix_world @ B[LEGS['LH'][0]].head_local).x
    act = bpy.data.actions[clip]
    arm.animation_data.action = act
    if getattr(act, 'slots', None) and len(act.slots):
        arm.animation_data.action_slot = act.slots[0]
    rest = np.array([(me_ob.matrix_world @ v.co)[:] for v in me_ob.data.vertices])
    E = np.array([e.vertices[:] for e in me_ob.data.edges])
    rl = np.linalg.norm(rest[E[:, 0]] - rest[E[:, 1]], axis=1) + 1e-9
    bad = set()
    a, b = [int(x) for x in act.frame_range]
    for fr in range(a, b + 1):
        sc.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = me_ob.evaluated_get(dg)
        m = ev.to_mesh()
        Pd = np.array([v.co[:] for v in m.vertices])
        ev.to_mesh_clear()
        st = np.linalg.norm(Pd[E[:, 0]] - Pd[E[:, 1]], axis=1) / rl
        for i in np.where(st > limit)[0]:
            for vi in E[i]:
                if rest[vi][0] < hip_x + 0.03:
                    bad.add(int(vi))
    arm.animation_data.action = None
    sc.frame_set(0)
    nbr = {}
    for e in me_ob.data.edges:
        i, j = e.vertices
        nbr.setdefault(i, set()).add(j); nbr.setdefault(j, set()).add(i)
    sel = set(bad)
    for _ in range(rings):
        sel |= {n for v in sel for n in nbr.get(v, ())}
    for v in me_ob.data.vertices:
        v.select = v.index in sel
    bpy.ops.object.select_all(action='DESELECT')
    me_ob.select_set(True)
    bpy.context.view_layer.objects.active = me_ob
    bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
    me_ob.data.use_paint_mask_vertex = True
    bpy.ops.object.vertex_group_smooth(group_select_mode='ALL', factor=0.8, repeat=passes)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.objects.active = arm
    print('torn rump skin relaxed:', len(bad), 'vertices,', len(sel), 'with their neighbours')


relax_torn_skin('run')
relax_torn_skin('run')

for a in bpy.data.actions:
    print('ACTION', a.name, tuple(int(x) for x in a.frame_range))

# Stash each clip on its own NLA track so the exporter writes every one.
arm.animation_data_create()
for a in bpy.data.actions:
    tr = arm.animation_data.nla_tracks.new()
    tr.name = a.name
    st = tr.strips.new(a.name, int(a.frame_range[0]), a)
    tr.mute = True
arm.animation_data.action = None
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Icosphere'):
        bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_animations=True,
                          export_animation_mode='ACTIONS', export_force_sampling=True, export_frame_step=1)
print('WROTE', dst)

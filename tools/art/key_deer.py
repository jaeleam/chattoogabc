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
            stride(pose, k, t + ph, duty=0.34, amp=34 if k.endswith('H') else 32, lift_amt=1.0)
        flex = math.sin(2 * math.pi * (t + 0.05))             # back flexes and extends with the stride
        for i, b in enumerate(BACK):
            pose.turn(b, 3.5 * flex * (1 if i < 2 else -1))
        pose.root_extra = Quaternion(axis_local(ROOT, (0, 1, 0)), math.radians(5 * math.sin(2 * math.pi * (t + 0.3))))
        pose.loc = Vector((0, 0, 0.05 * HEIGHT * max(0.0, math.sin(2 * math.pi * (t + 0.25)))))
        head_neck(pose, neck_pitch=10 + 6 * math.sin(2 * math.pi * t), head_pitch=-6)
        tail(pose, 40, sway=0)                               # whitetail flags when it runs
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
        tail(pose, 45 * ease((t - 0.1) / 0.2))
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

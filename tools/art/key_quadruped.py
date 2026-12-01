"""Route A: key idle, walk, run, alert and death on any four-legged Tripo rig, by script, on the animal's own skeleton.

Run:  python3 key_quadruped.py <rigged.glb> <out_anim.glb> <preset>
Presets: deer, elk, wolf, bear (gait timing and pose amounts; see PRESETS below).

Tripo's bone labels can't be trusted (on the doe the back is labelled a limb and the tail tip a leg), so everything is
found from the skeleton's shape:
  legs   chains that end near the ground, from the branch point down; front or hind by which end of the body they're at,
         left or right by side;
  head   the chain to the bone that reaches furthest forward; neck = the bones on it in front of the front legs;
  back   the bones on that chain between the hind and front legs;
  tail   a chain that ends furthest back and isn't a leg;
  ears   short side branches off the head bones.
Each joint's fold direction is worked out from the leg's rest shape (the direction that shortens the leg), so it
works on hooves and paws, two-bone and five-bone legs alike.

It also cleans the skin weights Tripo leaves around the tail and rump (see the deer notes in the handoff), then checks
the run and death clips for skin that tears and blends it with its neighbours.
"""
import bpy, sys, math
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from mathutils.kdtree import KDTree

src, dst, preset = sys.argv[1], sys.argv[2], sys.argv[3]
# optional: true shoulder height (m), walk and run speeds (m/s) from creature design, and which extra clips to make
_s = sys.argv[4] if len(sys.argv) > 4 else '0'
FORCE_SCALE = float(_s[1:]) if _s.startswith('x') else None   # 'x1.342' = reuse a scale from an earlier clips.json
TRUE_SHOULDER = 0.0 if FORCE_SCALE else float(_s)
WALK_V = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
RUN_V = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
EXTRA = sys.argv[7].split(',') if len(sys.argv) > 7 and sys.argv[7] else []
FPS = 30

PRESETS = {
    #           walk: cycle frames, swing deg hind/front, lift; run: frames, swing, hind lift, phases; style flags
    'deer': dict(walk=(36, 17, 15, 0.75), run=(18, 28, 32, 0.65, {'LH': 0.0, 'RH': 0.1, 'LF': 0.48, 'RF': 0.58}),
                 spine_flex=3.5, tail_lift=7, neck_alert=-22, alert_stamp=True, roll=-82),
    'elk':  dict(walk=(42, 16, 14, 0.7), run=(22, 20, 26, 0.6, {'LH': 0.0, 'RH': 0.1, 'LF': 0.48, 'RF': 0.58}),
                 spine_flex=2.5, tail_lift=5, neck_alert=-18, alert_stamp=True, roll=-82),
    'wolf': dict(walk=(30, 20, 18, 0.8), run=(16, 32, 36, 0.8, {'LH': 0.0, 'RH': 0.08, 'LF': 0.5, 'RF': 0.58}),
                 spine_flex=12, tail_lift=12, neck_alert=-12, alert_stamp=False, roll=-82, attack_style='bite',
                 graze_neck=70),
    'rabbit': dict(walk=(24, 30, 16, 0.6), run=(10, 40, 30, 0.9, {'LH': 0.0, 'RH': 0.03, 'LF': 0.45, 'RF': 0.55}),
                 spine_flex=10, tail_lift=10, neck_alert=-6, alert_stamp=False, roll=-80, hop=True),
    'peccary': dict(walk=(26, 16, 12, 0.75), run=(14, 22, 16, 0.7, {'LH': 0.0, 'RH': 0.1, 'LF': 0.5, 'RF': 0.6}),
                 spine_flex=3, tail_lift=10, neck_alert=-10, alert_stamp=True, roll=-82, graze_neck=25, graze_head=40),
    'fox':  dict(walk=(26, 20, 18, 0.8), run=(14, 32, 36, 0.85, {'LH': 0.0, 'RH': 0.08, 'LF': 0.5, 'RF': 0.58}),
                 bushy_tail=True, spine_flex=12, tail_lift=10, neck_alert=-14, alert_stamp=False, roll=-82, attack_style='bite',
                 graze_neck=70),
    # elephants never leave the ground: the 'run' is a fast amble with all four feet keeping the walk's lateral order
    'mastodon': dict(walk=(48, 13, 12, 0.55), run=(30, 13, 8, 0.6, {'LH': 0.0, 'LF': 0.22, 'RH': 0.5, 'RF': 0.72}),
                 spine_flex=1.5, tail_lift=4, neck_alert=-14, alert_stamp=False, roll=-82, graze_neck=40),
    'armadillo': dict(walk=(24, 16, 14, 0.7), run=(12, 24, 20, 0.7, {'LH': 0.0, 'RH': 0.5, 'LF': 0.5, 'RF': 0.0}),
                 spine_flex=4, tail_lift=3, neck_alert=-8, alert_stamp=False, roll=-82, graze_neck=40, graze_head=30),
    'jaguar': dict(walk=(32, 18, 16, 0.8), run=(14, 34, 38, 0.85, {'LH': 0.0, 'RH': 0.08, 'LF': 0.5, 'RF': 0.58}),
                 spine_flex=14, tail_lift=8, neck_alert=-12, alert_stamp=False, roll=-82, attack_style='bite', graze_neck=60, graze_head=20),
    'beaver': dict(walk=(22, 16, 14, 0.7), run=(12, 22, 20, 0.7, {'LH': 0.0, 'RH': 0.1, 'LF': 0.5, 'RF': 0.6}),
                 spine_flex=5, tail_lift=4, neck_alert=-14, alert_stamp=False, roll=-82, graze_neck=30, graze_head=25),
    'sloth': dict(walk=(48, 12, 12, 0.55), run=(30, 16, 14, 0.6, {'LH': 0.0, 'LF': 0.22, 'RH': 0.5, 'RF': 0.72}),
                 spine_flex=2, tail_lift=2, neck_alert=-14, alert_stamp=False, roll=-80, graze_neck=30, graze_head=20),
    'bear': dict(walk=(44, 14, 14, 0.6), run=(22, 20, 22, 0.6, {'LH': 0.0, 'RH': 0.12, 'LF': 0.5, 'RF': 0.62}),
                 spine_flex=4, tail_lift=0, neck_alert=-14, alert_stamp=False, roll=-80, graze_neck=50, graze_head=35),
}
PR = PRESETS[preset]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
sc.render.fps = FPS
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
mesh = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')][0]
bpy.context.view_layer.objects.active = arm
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
P = arm.pose.bones
B = arm.data.bones
for pb in P:
    pb.rotation_mode = 'QUATERNION'

W = arm.matrix_world
head = {b.name: W @ b.head_local for b in B}
tail_ = {b.name: W @ b.tail_local for b in B}
kids = {b.name: [c.name for c in b.children] for b in B}
par = {b.name: (b.parent.name if b.parent else None) for b in B}
leaves = [b.name for b in B if not b.children]
def _desc(b):
    return len(b.children_recursive)
root = max((b for b in B if b.parent is None), key=_desc).name   # the real root, not a stray top-level helper bone

Pm = np.array([(mesh.matrix_world @ v.co)[:] for v in mesh.data.vertices])
ground = Pm[:, 2].min()
xmin, xmax = Pm[:, 0].min(), Pm[:, 0].max()
length = xmax - xmin


def path_up(name):
    out = [name]
    while par[out[-1]] is not None:
        out.append(par[out[-1]])
    return out[::-1]   # root ... name


# ---- head: the leaf reaching furthest forward ----
head_leaf = max((b.name for b in B if abs(tail_[b.name].y) < 0.02), key=lambda n: tail_[n].x + tail_[n].z)
main = path_up(head_leaf)

# ---- legs: leaves near the ground ----
feet = [n for n in leaves if tail_[n].z < ground + 0.2 * (Pm[:, 2].max() - ground) and abs(tail_[n].y) > 0.02]
LEGS = {}
for f in feet:
    chain = path_up(f)
    # leg starts at the first bone below the branch off the main body path (or off the root)
    start = 0
    for i, n in enumerate(chain):
        if n in main or n == root:
            start = i + 1
    leg = chain[start:]
    # drop a sideways "shoulder" connector that starts on the midline
    while len(leg) > 2 and abs(head[leg[0]].y) < 0.01 and abs(tail_[leg[0]].y) > 0.03 and tail_[leg[0]].z > head[leg[0]].z - 0.02:
        leg = leg[1:]
    front = tail_[f].x > (xmin + xmax) / 2
    side = 'L' if np.mean([tail_[n].y for n in leg]) > 0 else 'R'
    LEGS[side + ('F' if front else 'H')] = leg
assert set(LEGS) == {'LF', 'RF', 'LH', 'RH'}, f'legs found: {list(LEGS)}'

front_x = min(head[LEGS['LF'][0]].x, head[LEGS['RF'][0]].x)
hind_x = max(head[LEGS['LH'][0]].x, head[LEGS['RH'][0]].x)
on_main = [n for n in main if n != root]
fwd = [n for n in on_main if head[n].x >= front_x - 0.02]
_ears = [n for n in leaves if par[n] in on_main and abs(tail_[n].y) > 0.02 and head[n].x > front_x
         and tail_[n].z > head[n].z - 0.01]
if _ears:
    # the skull is the bone the ears hang off; everything in front of the shoulders before it is neck
    skull = par[max(_ears, key=lambda n: tail_[n].z)]
    i = fwd.index(skull) if skull in fwd else len(fwd) - 2
    NECK = fwd[max(0, i - 4):i]
    HEADB = fwd[i:i + 2]
else:
    HEADB = fwd[-2:]
    NECK = fwd[-6:-2]
BACK = [n for n in on_main if hind_x - 0.05 < head[n].x < front_x - 0.02]
legset = {n for l in LEGS.values() for n in l}
# tail: the leaf furthest back that isn't a foot
tail_leaf = min((n for n in leaves if n not in feet and n not in legset), key=lambda n: tail_[n].x)
TAIL = [n for n in path_up(tail_leaf) if n != root and n not in on_main and head[n].x < hind_x]
if tail_[tail_leaf].x > hind_x - 0.02:
    TAIL = []
EARS = [n for n in leaves if par[n] in on_main and n not in (head_leaf,) and abs(tail_[n].y) > 0.02
        and head[n].x > front_x and n not in legset][:2]

print('LEGS', {k: v for k, v in LEGS.items()})
print('NECK', NECK, 'HEAD', HEADB, 'BACK', BACK, 'TAIL', TAIL, 'EARS', EARS)


def axis_local(name, world_axis):
    return (B[name].matrix_local.to_3x3().inverted() @ (W.to_3x3().inverted() @ Vector(world_axis))).normalized()


# fold direction per joint, by anatomy, counted from the foot up (+ = the lower part swings back):
#   hind:  digits +, hock - (the cannon swings forward), stifle +, anything above +
#   front: digits +, knee (carpus) +, elbow - (a small forward reach), anything above +
FOLD = {}
for k, leg in LEGS.items():
    m = len(leg) - 1
    pattern = [1, 1, -1] if k.endswith('F') else [1, -1, 1]
    FOLD[k] = [pattern[m - j] if (m - j) < 3 else 1 for j in range(1, m + 1)]


# paws (plantigrade or digitigrade feet whose last bone lies along the ground) vs hooves (last bone points down)
PAW = {k: abs((tail_[v[-1]] - head[v[-1]]).x) > abs((tail_[v[-1]] - head[v[-1]]).z) for k, v in LEGS.items()}
print('PAW', PAW)


def fold_amounts(n_joints, front):
    """Degrees per joint for a full lift, last joint = hoof or paw. Hind: stifle, hock, fetlock; front: elbow, knee."""
    base = [30, 70, 12] if front else [30, 50, 34]   # from the foot upward
    out = [0.0] * n_joints
    for i in range(n_joints):
        from_end = n_joints - 1 - i
        out[i] = base[from_end] if from_end < len(base) else 8
    return out


def q_about(name, world_axis, deg):
    return Quaternion(axis_local(name, world_axis), math.radians(deg))


class Pose:
    def __init__(self):
        self.rot = {}
        self.loc = Vector((0, 0, 0))
        self.root_extra = Quaternion()

    def turn(self, name, deg, axis=(0, 1, 0)):
        if not deg:
            return
        self.rot[name] = q_about(name, axis, deg) @ self.rot.get(name, Quaternion())


def key(pose, frame):
    for pb in P:
        q = pose.rot.get(pb.name, Quaternion())
        if pb.name == root:
            q = pose.root_extra @ q
            pb.location = B[root].matrix_local.to_3x3().inverted() @ (W.to_3x3().inverted() @ pose.loc)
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


def ground_settle(act, n):
    """Measure the skinned mesh each frame and move the root so the body never sinks below the ground and,
    once fallen, rests on it, lying beside where it stood (rigs whose root sits at ground level roll the
    body under the floor otherwise)."""
    sc = bpy.context.scene
    pb = P[root]
    to_local = B[root].matrix_local.to_3x3().inverted() @ W.to_3x3().inverted()
    std = Pm[:, 1].mean()
    for f in range(0, n + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        m = mesh.evaluated_get(dg).to_mesh()
        Z = np.array([(mesh.matrix_world @ v.co)[:] for v in m.vertices])
        mesh.evaluated_get(dg).to_mesh_clear()
        t = f / n
        rest = ease((t - 0.55) / 0.3)
        dz = ground - Z[:, 2].min()
        dz = max(dz, 0.0) * (1 - rest) + dz * rest
        dy = (std - Z[:, 1].mean()) * rest * 0.6
        pb.location = pb.location + to_local @ Vector((0, dy, dz))
        pb.keyframe_insert('location', frame=f)
    print('death: settled on the ground')


def finish(act):
    arm.animation_data.action = None


ease = lambda t: 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))
lerp = lambda a, b, t: a + (b - a) * t
LEGLEN = {k: (head[v[0]] - tail_[v[-1]]).length for k, v in LEGS.items()}
HIND_LEN = (LEGLEN['LH'] + LEGLEN['RH']) / 2


def leg(pose, which, s, lift):
    """s: swing degrees, + = foot forward. lift: 0..1 fold."""
    chain = LEGS[which]
    front = which.endswith('F')
    if front and len(chain) >= 4:
        pose.turn(chain[0], -0.35 * s)
        pose.turn(chain[1], -0.65 * s)
    else:
        pose.turn(chain[0], -s)
    amts = fold_amounts(len(chain) - 1, front)
    folds = [sgn * amt * lift for sgn, amt in zip(FOLD[which], amts)]
    if PAW[which] and folds:
        # a paw lies flat: cancel the leg's swing and the joints above it so the sole stays level on the ground,
        # then let it hang and curl back a little as the foot lifts
        folds[-1] = s - sum(folds[:-1]) + 25 * lift
    for j, f in enumerate(folds):
        pose.turn(chain[j + 1], f)


def stride(pose, which, phase, duty, amp, lift_amt):
    p = phase % 1.0
    if p < duty:
        s, lift = lerp(amp, -amp, p / duty), 0.0
    else:
        t = (p - duty) / (1 - duty)
        s, lift = lerp(-amp, amp, ease(t)), math.sin(math.pi * t) * lift_amt
    leg(pose, which, s, lift)


def head_neck(pose, neck_pitch=0.0, head_pitch=0.0, yaw=0.0):
    for n in NECK:
        pose.turn(n, neck_pitch / max(1, len(NECK)))
        pose.turn(n, yaw / max(1, len(NECK)), axis=(0, 0, 1))
    for n in HEADB:
        pose.turn(n, head_pitch / max(1, len(HEADB)))


def tail(pose, raise_deg, sway=0.0):
    for n in TAIL:
        pose.turn(n, raise_deg / len(TAIL))
        pose.turn(n, sway / len(TAIL), axis=(0, 0, 1))


def ears(pose, fwd):
    for n in EARS:
        pose.turn(n, -fwd)


def back_flex(pose, amount):
    # bend only the front part of the back; the pelvis carries the tail and rump skin
    half = BACK[len(BACK) // 2:]
    for n in half:
        pose.turn(n, -amount / max(1, len(half)))


# ======================= clips =======================
def make_idle():
    act = new_action('idle')
    n = 120
    for f in range(0, n + 1, 2):
        t = f / n
        pose = Pose()
        br = math.sin(2 * math.pi * t * 2)
        back_flex(pose, 0.8 * br)
        pose.loc = Vector((0, 0, 0.002 * HIND_LEN * br))
        head_neck(pose, neck_pitch=1.5 * br, yaw=6 * math.sin(2 * math.pi * t))
        flick = max(0.0, math.sin(2 * math.pi * t * 3)) ** 8
        ears(pose, 10 * flick)
        tail(pose, 0.4 * PR['tail_lift'] + 6 * flick, sway=8 * math.sin(2 * math.pi * t * 3))
        shift = 1.5 * math.sin(2 * math.pi * t)
        leg(pose, 'LH', shift, 0); leg(pose, 'RH', -shift, 0)
        key(pose, f)
    finish(act)
    CLIPINFO['idle'] = dict(loop=True, frames=n)


CLIPINFO = {}
MODEL_SHOULDER = max(head[LEGS['LF'][0]].z, head[LEGS['RF'][0]].z) - ground
if FORCE_SCALE:
    SCALE = FORCE_SCALE
elif TRUE_SHOULDER > 0:
    SCALE = TRUE_SHOULDER / MODEL_SHOULDER
elif TRUE_SHOULDER < 0:                       # a negative value means true body length instead
    SCALE = -TRUE_SHOULDER / length
else:
    SCALE = 1.0


def cycle_frames(amp, duty, speed, default_n, lo, hi):
    """Frames per cycle so that a planted foot travels back at the species' speed (feet don't slide)."""
    travel = 2 * math.sin(math.radians(amp)) * HIND_LEN * SCALE
    if speed <= 0 or SCALE == 1.0:
        return default_n, None
    n = int(round(travel / (duty * speed) * FPS))
    n = max(lo, min(hi, n))
    return n, travel / (duty * n / FPS)


def make_walk():
    name = 'hop' if PR.get('hop') else 'walk'
    act = new_action(name)
    n0, ah, af, lift = PR['walk']
    duty = 0.5 if PR.get('hop') else 0.62
    n, v = cycle_frames(ah, duty, WALK_V, n0, 12, 60)
    if PR.get('hop'):
        phases = {'LH': 0.0, 'RH': 0.02, 'LF': 0.5, 'RF': 0.6}   # rabbits hop: hind feet together, front feet staggered
    else:
        phases = {'LH': 0.0, 'LF': 0.25, 'RH': 0.5, 'RF': 0.75}
    for f in range(0, n + 1):
        t = f / n
        pose = Pose()
        for k, ph in phases.items():
            stride(pose, k, t + ph, duty, ah if k.endswith('H') else af, lift)
        if PR.get('hop'):
            pose.loc = Vector((0, 0, 0.04 * HIND_LEN * max(0.0, math.sin(2 * math.pi * (t + 0.1)))))
            back_flex(pose, 6 * math.sin(2 * math.pi * t))
        else:
            pose.loc = Vector((0, 0, -0.008 * HIND_LEN * (0.5 + 0.5 * math.cos(4 * math.pi * t))))
            pose.root_extra = Quaternion(axis_local(root, (1, 0, 0)), math.radians(1.5 * math.sin(2 * math.pi * t)))
        head_neck(pose, neck_pitch=3 * math.sin(4 * math.pi * t + 0.6))
        tail(pose, 0.3 * PR['tail_lift'], sway=6 * math.sin(2 * math.pi * t))
        key(pose, f)
    finish(act)
    CLIPINFO[name] = dict(loop=True, frames=n, authored_speed_mps=round(v, 2) if v else None)


def make_run():
    act = new_action('run')
    n0, ah, af, hlift, phases = PR['run']
    duty = PR.get('run_duty', 0.27)       # a gallop spends most of the stride with feet in the air
    n, v = cycle_frames(ah, duty, RUN_V, n0, 10, 30)
    for f in range(0, n + 1):
        t = f / n
        pose = Pose()
        for k, ph in phases.items():
            stride(pose, k, t + ph, duty, ah if k.endswith('H') else af, hlift if k.endswith('H') else 1.0)
        back_flex(pose, PR['spine_flex'] * math.sin(2 * math.pi * (t + 0.05)))
        pose.root_extra = Quaternion(axis_local(root, (0, 1, 0)), math.radians(4 * math.sin(2 * math.pi * (t + 0.3))))
        pose.loc = Vector((0, 0, 0.06 * HIND_LEN * max(0.0, math.sin(2 * math.pi * (t + 0.25)))))
        head_neck(pose, neck_pitch=8 + 5 * math.sin(2 * math.pi * t), head_pitch=-5)
        tail(pose, PR['tail_lift'])
        key(pose, f)
    finish(act)
    CLIPINFO['run'] = dict(loop=True, frames=n, authored_speed_mps=round(v, 2) if v else None)


_mid = (np.abs(Pm[:, 1]) < 0.03) & (np.abs(Pm[:, 0] - (xmin + xmax) / 2) < 0.15 * length)
_hgt = Pm[:, 2].max() - ground
_bz = Pm[_mid, 2] - ground
_bz = _bz[_bz > 0.12 * _hgt]          # ignore stray geometry near the ground under the body
BELLY = float(np.percentile(_bz, 3)) if len(_bz) else 0.5 * HIND_LEN
print('belly height', round(BELLY, 3))


def lie_down(pose, amount, head_up=True):
    """Legs folded under, body on the ground, head up (bedded) or resting."""
    for k in ('LF', 'RF'):
        leg(pose, k, -22 * amount, 1.6 * amount)        # forelegs tucked back under the chest
    for k in ('LH', 'RH'):
        leg(pose, k, 6 * amount, 1.8 * amount)          # hind legs folded under the belly
    pose.loc = Vector((0, 0, -(BELLY - 0.02 * HIND_LEN) * amount))   # belly just touching the ground
    if head_up:
        head_neck(pose, neck_pitch=-6 * amount, head_pitch=4 * amount)


def make_graze():
    act = new_action('graze')
    n = 90
    for f in range(0, n + 1, 2):
        t = f / n
        pose = Pose()
        down = 1.0
        chew = math.sin(2 * math.pi * t * 6)
        reach = PR.get('graze_neck', 110)
        head_neck(pose, neck_pitch=reach * down, head_pitch=PR.get('graze_head', 18) * down + 3 * chew)
        leg(pose, 'LF', 8, 0); leg(pose, 'RF', 5, 0)
        back_flex(pose, 6)
        pose.root_extra = Quaternion(axis_local(root, (0, 1, 0)), math.radians(4))   # weight onto the forelegs
        ears(pose, 6 * math.sin(2 * math.pi * t * 2))
        tail(pose, 0.3 * PR['tail_lift'], sway=6 * math.sin(2 * math.pi * t * 3))
        pose.loc = Vector((0, 0, -0.01 * HIND_LEN))
        key(pose, f)
    finish(act)
    CLIPINFO['graze'] = dict(loop=True, frames=n)


def make_hit():
    """Hit reaction, readable from any side: a sharp hunch and buckle on the impact, the head jerks up and away,
    a skip sideways (away from a blow on the right side), then recovers to stand."""
    act = new_action('hit')
    n = 18
    for f in range(0, n + 1):
        t = f / n
        pose = Pose()
        j = math.sin(0.5 * math.pi * min(1.0, t / 0.3)) * (1 - ease((t - 0.3) / 0.7))
        snap = math.sin(math.pi * min(1.0, t / 0.18)) if t < 0.18 else 0.0
        pose.root_extra = Quaternion(axis_local(root, (1, 0, 0)), math.radians(14 * j)) @ \
            Quaternion(axis_local(root, (0, 1, 0)), math.radians(5 * snap))
        pose.loc = Vector((-0.06 * HIND_LEN * j, 0.12 * HIND_LEN * j, -0.07 * HIND_LEN * j))
        head_neck(pose, neck_pitch=-26 * j + 10 * snap, head_pitch=-10 * j, yaw=-24 * j)
        back_flex(pose, 10 * snap + 4 * j)
        ears(pose, -40 * j)
        for k in ('LH', 'RH'):
            leg(pose, k, -6 * j, 0.5 * j)
        for k in ('LF', 'RF'):
            leg(pose, k, 6 * j, 0.3 * snap)
        tail(pose, PR['tail_lift'] * 1.5 * j)
        key(pose, f)
    finish(act)
    CLIPINFO['hit'] = dict(loop=False, frames=n, note='flinch: hunch, head up and away, skip sideways; recovers to stand')


def make_bedded():
    act = new_action('bedded')
    n = 120
    for f in range(0, n + 1, 2):
        t = f / n
        pose = Pose()
        lie_down(pose, 1.0)
        br = math.sin(2 * math.pi * t * 2)
        back_flex(pose, 0.6 * br)
        head_neck(pose, yaw=10 * math.sin(2 * math.pi * t))
        flick = max(0.0, math.sin(2 * math.pi * t * 3)) ** 8
        ears(pose, 12 * flick)
        key(pose, f)
    finish(act)
    CLIPINFO['bedded'] = dict(loop=True, frames=n)


def make_freeze():
    """Cottontail alert: drops low and goes still, ears up, nose twitching."""
    act = new_action('freeze')
    n = 45
    for f in range(0, n + 1):
        t = f / n
        pose = Pose()
        down = ease(t / 0.15)
        for k in ('LH', 'RH'):
            leg(pose, k, -6 * down, 0.35 * down)
        for k in ('LF', 'RF'):
            leg(pose, k, 3 * down, 0.2 * down)
        pose.loc = Vector((0, 0, -0.12 * HIND_LEN * down))
        head_neck(pose, neck_pitch=6 * down, head_pitch=2 * math.sin(2 * math.pi * t * 8) * down)
        ears(pose, 18 * down)
        key(pose, f)
    finish(act)
    CLIPINFO['freeze'] = dict(loop=False, frames=n, note='one-shot into a held pose')


def make_sneak():
    """Stalk: a slow walk with the body crouched low, head level and forward, tail down."""
    act = new_action('sneak')
    n0, ah, af, lift = PR['walk']
    duty = 0.7
    n, v = cycle_frames(ah * 0.8, duty, WALK_V * 0.45 if WALK_V else 0, int(n0 * 1.6), 24, 80)
    phases = {'LH': 0.0, 'LF': 0.25, 'RH': 0.5, 'RF': 0.75}
    for f in range(0, n + 1):
        t = f / n
        pose = Pose()
        for k, ph in phases.items():
            p = (t + ph) % 1.0
            if p < duty:
                s, l = lerp(ah * 0.8, -ah * 0.8, p / duty), 0.0
            else:
                u = (p - duty) / (1 - duty)
                s, l = lerp(-ah * 0.8, ah * 0.8, ease(u)), math.sin(math.pi * u) * lift * 0.7
            leg(pose, k, s, 0.35 + l)                       # every leg stays bent: the body rides low
        pose.loc = Vector((0, 0, -0.16 * HIND_LEN))
        head_neck(pose, neck_pitch=22, head_pitch=-14)
        ears(pose, 20)
        tail(pose, -10)
        key(pose, f)
    finish(act)
    CLIPINFO['sneak'] = dict(loop=True, frames=n, authored_speed_mps=round(v, 2) if v else None)


def make_attack_bite():
    """Predator bite: crouch, lunge forward off the hind legs with the head driving forward, snap, recover."""
    act = new_action('attack')
    n = 24
    for f in range(0, n + 1):
        t = f / n
        pose = Pose()
        crouch = ease(t / 0.25) * (1 - ease((t - 0.3) / 0.15))
        lunge = math.sin(math.pi * max(0.0, min(1.0, (t - 0.25) / 0.4)))
        snap = math.sin(math.pi * max(0.0, min(1.0, (t - 0.45) / 0.12)))
        for k in ('LH', 'RH'):
            leg(pose, k, -14 * lunge + 6 * crouch, 0.6 * crouch)
        for k in ('LF', 'RF'):
            leg(pose, k, 28 * lunge, 0.7 * lunge + 0.25 * crouch)
        head_neck(pose, neck_pitch=14 * crouch - 30 * lunge, head_pitch=-14 * lunge + 22 * snap)
        back_flex(pose, -14 * lunge + 6 * crouch)
        pose.root_extra = Quaternion(axis_local(root, (0, 1, 0)), math.radians(4 * crouch - 10 * lunge))
        pose.loc = Vector((0.4 * HIND_LEN * lunge, 0, -0.14 * HIND_LEN * crouch + 0.12 * HIND_LEN * lunge))
        ears(pose, -30 * (crouch + lunge))
        tail(pose, 6 * lunge)
        key(pose, f)
    finish(act)
    CLIPINFO['attack'] = dict(loop=False, frames=n, hit_frame=12, note='root moves forward during the lunge and returns')


def make_attack_strike():
    """Hoof strike (does, cows, anything without antlers): ears pinned, rears up off the forelegs and
    strikes down twice with the front hooves, then drops back to stand."""
    act = new_action('attack')
    n = 36
    for f in range(0, n + 1):
        t = f / n
        pose = Pose()
        rear = ease(t / 0.3) * (1 - ease((t - 0.72) / 0.22))
        strike = max(0.0, math.sin(2 * math.pi * 2 * max(0.0, t - 0.3) / 0.45)) if 0.3 < t < 0.75 else 0.0
        for k in ('LH', 'RH'):
            leg(pose, k, 10 * rear, 0.25 * rear)
        for i, k in enumerate(('LF', 'RF')):
            lag = 0.06 * i
            st = max(0.0, math.sin(2 * math.pi * 2 * max(0.0, t - 0.3 - lag) / 0.45)) if 0.3 + lag < t < 0.75 else 0.0
            leg(pose, k, 22 * rear - 30 * st, (0.85 - 0.6 * st) * rear)
        head_neck(pose, neck_pitch=-18 * rear + 8 * strike, head_pitch=-6 * rear)
        back_flex(pose, -4 * rear)
        pose.root_extra = Quaternion(axis_local(root, (0, 1, 0)), math.radians(-22 * rear + 6 * strike))
        pose.loc = Vector((0.04 * HIND_LEN * strike, 0, 0.18 * HIND_LEN * rear))
        ears(pose, -35 * rear)
        tail(pose, PR['tail_lift'] * rear)
        key(pose, f)
    finish(act)
    CLIPINFO['attack'] = dict(loop=False, frames=n, hit_frame=[17, 25], note='rears and strikes down twice with the front hooves')


def make_attack():
    if PR.get('attack_style') == 'bite':
        return make_attack_bite()
    if 'strike' in EXTRA:
        return make_attack_strike()
    """Antlered or horned charge: head drops, a driving lunge from the hind legs, a toss, back to stand."""
    act = new_action('attack')
    n = 36
    for f in range(0, n + 1):
        t = f / n
        pose = Pose()
        wind = ease(t / 0.3) * (1 - ease((t - 0.75) / 0.25))
        lunge = math.sin(math.pi * max(0.0, min(1.0, (t - 0.3) / 0.35)))
        toss = math.sin(math.pi * max(0.0, min(1.0, (t - 0.55) / 0.25)))
        head_neck(pose, neck_pitch=35 * wind - 25 * toss, head_pitch=20 * wind - 15 * toss, yaw=10 * toss)
        for k in ('LH', 'RH'):
            leg(pose, k, -14 * lunge + 4 * wind, 0.3 * wind * (1 - lunge))
        for k in ('LF', 'RF'):
            leg(pose, k, 10 * lunge, 0.2 * lunge)
        pose.root_extra = Quaternion(axis_local(root, (0, 1, 0)), math.radians(6 * wind - 4 * toss))
        pose.loc = Vector((0.12 * HIND_LEN * lunge, 0, -0.04 * HIND_LEN * wind))
        ears(pose, -25 * wind)
        key(pose, f)
    finish(act)
    CLIPINFO['attack'] = dict(loop=False, frames=n, note='root moves forward during the lunge and returns')


def make_alert():
    act = new_action('alert')
    n = 60
    for f in range(0, n + 1):
        t = f / n
        pose = Pose()
        up = ease(t / 0.2)
        head_neck(pose, neck_pitch=PR['neck_alert'] * up, head_pitch=-0.4 * PR['neck_alert'] * up, yaw=8 * up)
        ears(pose, 25 * up)
        tail(pose, PR['tail_lift'] * ease((t - 0.1) / 0.2))
        stamp = 0.0
        if PR['alert_stamp']:
            for t0 in (0.4, 0.6):
                if t0 < t < t0 + 0.15:
                    stamp = math.sin(math.pi * (t - t0) / 0.15)
        leg(pose, 'LF', 4 * stamp, 0.6 * stamp)
        leg(pose, 'LH', -3 * up, 0.08 * up); leg(pose, 'RH', -3 * up, 0.08 * up)
        pose.loc = Vector((0, 0, -0.012 * HIND_LEN * up))
        key(pose, f)
    finish(act)
    CLIPINFO['alert'] = dict(loop=False, frames=n, note='one-shot into a held pose (last frame)')


def make_death():
    act = new_action('death')
    n = 54
    for f in range(0, n + 1):
        t = f / n
        pose = Pose()
        buckle, drop = ease(t / 0.45), ease(t / 0.42)
        roll, settle = ease((t - 0.35) / 0.45), ease((t - 0.75) / 0.25)
        for k in ('LF', 'RF'):
            leg(pose, k, -4 * buckle + 10 * roll, 0.7 * buckle * (1 - 0.6 * roll))
        for k in ('LH', 'RH'):
            leg(pose, k, -2 * buckle + 12 * roll, 0.6 * buckle * (1 - 0.5 * roll))
        head_neck(pose, neck_pitch=25 * buckle - 15 * roll + 20 * settle, head_pitch=10 * buckle)
        ears(pose, -20 * buckle)
        tail(pose, -8 * buckle)
        pose.root_extra = Quaternion(axis_local(root, (1, 0, 0)), math.radians(PR['roll'] * roll))
        body_w = (Pm[:, 1].max() - Pm[:, 1].min())
        pose.loc = Vector((0, 0.5 * body_w * roll, -(0.55 * HIND_LEN * drop + 0.08 * HIND_LEN * roll)))
        key(pose, f)
    ground_settle(act, n)
    finish(act)
    CLIPINFO['death'] = dict(loop=False, frames=n, note='holds the last frame as the carcass (lying on its left side)')


# ======================= skin weight clean-up =======================
def vgroups():
    return {g.name: g.index for g in mesh.vertex_groups}


def fix_bushy_tail():
    """Big fluffy tails (fox): every vertex behind the rump that is nearer the tail chain than any leg bone
    belongs to the tail alone, split between its two nearest tail bones."""
    gi = vgroups()
    segs = [(t, head[t], tail_[t]) for t in TAIL if t in gi]
    legb = [(head[n], tail_[n]) for k in ('LH', 'RH') for n in LEGS[k]]
    root_x = head[TAIL[0]].x

    def sd(p, a, b):
        ab = b - a
        tt = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
        return (a + ab * tt - p).length
    n = 0
    for v in mesh.data.vertices:
        p = mesh.matrix_world @ v.co
        if p.x > root_x + 0.01:
            continue
        dt = sorted((sd(p, a, b), t) for t, a, b in segs)
        dl = min(sd(p, a, b) for a, b in legb)
        if dt[0][0] > 0.8 * dl:
            continue
        for g in list(v.groups):
            mesh.vertex_groups[g.group].remove([v.index])
        if len(dt) > 1:
            w0 = dt[1][0] / max(dt[0][0] + dt[1][0], 1e-9)
            mesh.vertex_groups[gi[dt[0][1]]].add([v.index], w0, 'REPLACE')
            mesh.vertex_groups[gi[dt[1][1]]].add([v.index], 1 - w0, 'REPLACE')
        else:
            mesh.vertex_groups[gi[dt[0][1]]].add([v.index], 1.0, 'REPLACE')
        n += 1
    print('bushy tail: bound', n, 'vertices to the tail')


def fix_tail_weights(r_tail):
    if not TAIL:
        return
    if PR.get('bushy_tail'):
        return fix_bushy_tail()
    gi = vgroups()
    tail_idx = {gi[t] for t in TAIL if t in gi}
    segs = [(head[t], tail_[t]) for t in TAIL]
    tip_z = min(min(a.z, b.z) for a, b in segs)

    def dist(p):
        best = 1e9
        for a, b in segs:
            ab = b - a
            tt = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
            best = min(best, (a + ab * tt - p).length)
        return best

    clean = [v for v in mesh.data.vertices if not any(g.group in tail_idx and g.weight > 0.01 for g in v.groups)]
    kd = KDTree(len(clean))
    for i, v in enumerate(clean):
        kd.insert(mesh.matrix_world @ v.co, i)
    kd.balance()
    plan = []
    for v in mesh.data.vertices:
        if not any(g.group in tail_idx and g.weight > 0 for g in v.groups):
            continue
        p = mesh.matrix_world @ v.co
        keep = max(0.0, min(1.0, (r_tail * 1.6 - dist(p)) / (r_tail * 0.6)))
        if p.z < tip_z - 0.02:
            keep = 0.0
        keep *= max(0.0, min(1.0, (r_tail - abs(p.y)) / (0.35 * r_tail)))
        if keep >= 1.0:
            continue
        _, j, _ = kd.find(p)
        plan.append((v.index, keep, [(g.group, g.weight) for g in clean[j].groups]))
    for vi, keep, donor in plan:
        for g in mesh.data.vertices[vi].groups:
            g.weight *= keep
        for grp, w in donor:
            mesh.vertex_groups[grp].add([vi], w * (1 - keep), 'ADD')
    print('tail weights moved off', len(plan), 'vertices')


def smooth_selected(passes, factor):
    bpy.ops.object.select_all(action='DESELECT')
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
    mesh.data.use_paint_mask_vertex = True
    bpy.ops.object.vertex_group_smooth(group_select_mode='ALL', factor=factor, repeat=passes)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.objects.active = arm


def smooth_rump():
    hip = max(head[LEGS['LH'][0]].x, head[LEGS['RH'][0]].x)
    top = max(head[LEGS['LH'][0]].z, head[LEGS['RH'][0]].z)
    for v in mesh.data.vertices:
        p = mesh.matrix_world @ v.co
        v.select = p.x < hip + 0.06 and top - 0.6 * HIND_LEN < p.z < top + 0.05
    smooth_selected(6, 0.6)


def relax_torn_skin(clip, limit=1.7, rings=2, passes=25):
    act = bpy.data.actions[clip]
    arm.animation_data.action = act
    if getattr(act, 'slots', None) and len(act.slots):
        arm.animation_data.action_slot = act.slots[0]
    rest = Pm
    E = np.array([e.vertices[:] for e in mesh.data.edges])
    rl = np.linalg.norm(rest[E[:, 0]] - rest[E[:, 1]], axis=1) + 1e-9
    bad = set()
    a, b = [int(x) for x in act.frame_range]
    for fr in range(a, b + 1):
        sc.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = mesh.evaluated_get(dg)
        m = ev.to_mesh()
        Pd = np.array([v.co[:] for v in m.vertices])
        ev.to_mesh_clear()
        st = np.linalg.norm(Pd[E[:, 0]] - Pd[E[:, 1]], axis=1) / rl
        for i in np.where(st > limit)[0]:
            bad.update(int(x) for x in E[i])
    arm.animation_data.action = None
    sc.frame_set(0)
    nbr = {}
    for e in mesh.data.edges:
        i, j = e.vertices
        nbr.setdefault(i, set()).add(j); nbr.setdefault(j, set()).add(i)
    sel = set(bad)
    for _ in range(rings):
        sel |= {nn for v in sel for nn in nbr.get(v, ())}
    for v in mesh.data.vertices:
        v.select = v.index in sel
    if sel:
        smooth_selected(passes, 0.8)
    print(f'{clip}: relaxed {len(bad)} torn vertices ({len(sel)} with neighbours)')


fix_tail_weights(r_tail=0.045 * length / 0.9)
smooth_rump()
make_idle(); make_walk(); make_run(); make_death()
make_strike = make_attack_strike          # 'strike' in the extras list = attack clip as a hoof strike
for extra in EXTRA:
    globals()['make_' + extra]()
torn = ['run', 'run', 'hop' if PR.get('hop') else 'walk', 'death'] + [c for c in ('bedded', 'graze', 'attack', 'hit') if c in EXTRA]
if 'strike' in EXTRA:
    torn.append('attack')
for clip in torn:
    relax_torn_skin(clip)
import json
info = dict(model=src.split('/')[-1], preset=preset, fps=FPS, in_place=True, true_scale=round(SCALE, 3),
            clips=CLIPINFO)
json.dump(info, open(dst.replace('.glb', '.clips.json'), 'w'), indent=1)

for a in bpy.data.actions:
    print('ACTION', a.name, tuple(int(x) for x in a.frame_range))
arm.animation_data_create()
for a in bpy.data.actions:
    tr = arm.animation_data.nla_tracks.new()
    tr.name = a.name
    tr.strips.new(a.name, int(a.frame_range[0]), a)
    tr.mute = True
arm.animation_data.action = None
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Icosphere'):
        bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_animations=True,
                          export_animation_mode='ACTIONS', export_force_sampling=True, export_frame_step=1)
print('WROTE', dst)

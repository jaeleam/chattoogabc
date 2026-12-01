"""Route A for the two Tripo birds (wild turkey, passenger pigeon): ground clips keyed by script on their own skeletons.

Run:  python3 key_bird.py <rigged.glb> <out_anim.glb> <turkey|pigeon> [true_height_m walk_mps run_mps]

Both Tripo bird rigs came with the wings folded into the body and no wing bones, so fly, takeoff and land can't be
keyed on these models (see the handoff). Clips made here:
  turkey: idle, walk, run, death, graze (scratch and peck), alert (neck up)
  pigeon: graze (peck), death, idle, walk
Axes: head toward +X, up +Z, the bird's left is +Y. Bone names below were read from each rig (Tripo's labels are wrong:
the turkey's "Tail_0" is its neck).
"""
import bpy, sys, math, json
import numpy as np
from mathutils import Vector, Quaternion

src, dst, kind = sys.argv[1], sys.argv[2], sys.argv[3]
_s = sys.argv[4] if len(sys.argv) > 4 else '0'
FORCE_SCALE = float(_s[1:]) if _s.startswith('x') else None   # 'x1.321' = reuse a scale from an earlier clips.json
TRUE_H = 0 if FORCE_SCALE else float(_s)
WALK_V = float(sys.argv[5]) if len(sys.argv) > 5 else 0
RUN_V = float(sys.argv[6]) if len(sys.argv) > 6 else 0
FPS = 30

RIGS = {
    'turkey': dict(
        legs={'L': ['tripo::0_Left_Limb_0', 'tripo::0_Left_Limb_1', 'tripo::0_Left_Limb_2'],
              'R': ['bone_28', 'tripo::0_Right_Limb_0', 'tripo::0_Right_Limb_1']},
        toes={'L': ['bone_18', 'bone_20', 'bone_23'], 'R': ['tripo::0_Right_Limb_2', 'bone_34', 'bone_37']},
        neck=['tripo::Tail_0', 'bone_5', 'tripo::Head_0'], head=['tripo::Head_1', 'tripo::Head_2'],
        body=['tripo::Spine_0', 'tripo::Spine_1'], tail=['bone_41', 'bone_43', 'bone_45'], wattle=['bone_10', 'bone_11']),
    'pigeon': dict(
        legs={'L': ['bone_18', 'tripo::0_Left_Limb_0', 'tripo::0_Left_Limb_1'],
              'R': ['bone_1', 'tripo::0_Right_Limb_0', 'tripo::0_Right_Limb_1']},
        toes={'L': ['tripo::0_Left_Limb_3', 'bone_24', 'bone_26'], 'R': ['tripo::0_Right_Limb_3', 'bone_7', 'bone_9']},
        neck=['tripo::Spine_0', 'tripo::Spine_1', 'tripo::Spine_2', 'tripo::Spine_3'], head=['tripo::Spine_4', 'tripo::Head_0'],
        body=[], tail=['bone_13', 'bone_14', 'tripo::Tail_0'], wattle=[]),
}
R = RIGS[kind]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
sc.render.fps = FPS
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
mesh = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')][0]
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
P, B, W = arm.pose.bones, arm.data.bones, arm.matrix_world
for pb in P:
    pb.rotation_mode = 'QUATERNION'
root = [b.name for b in B if b.parent is None][0]
Pm = np.array([(mesh.matrix_world @ v.co)[:] for v in mesh.data.vertices])
ground, top = Pm[:, 2].min(), Pm[:, 2].max()
H = top - ground
SCALE = FORCE_SCALE or (TRUE_H / H if TRUE_H else 1.0)
LEG = sum(((W @ B[n].tail_local) - (W @ B[n].head_local)).length for n in R['legs']['L'])
HIP_Z = (W @ B[R['legs']['L'][0]].head_local).z - ground


def ax(name, a):
    return (B[name].matrix_local.to_3x3().inverted() @ (W.to_3x3().inverted() @ Vector(a))).normalized()


class Pose:
    def __init__(self):
        self.rot, self.loc, self.root_extra = {}, Vector((0, 0, 0)), Quaternion()

    def turn(self, n, deg, a=(0, 1, 0)):
        if deg and n in B:
            self.rot[n] = Quaternion(ax(n, a), math.radians(deg)) @ self.rot.get(n, Quaternion())


def key(pose, f):
    for pb in P:
        q = pose.rot.get(pb.name, Quaternion())
        if pb.name == root:
            q = pose.root_extra @ q
            pb.location = B[root].matrix_local.to_3x3().inverted() @ (W.to_3x3().inverted() @ pose.loc)
            pb.keyframe_insert('location', frame=f)
        pb.rotation_quaternion = q
        pb.keyframe_insert('rotation_quaternion', frame=f)


def new(name):
    arm.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data.action = act
    return act


ease = lambda t: 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))
INFO = {}


def leg(p, side, swing, lift):
    """swing + = foot forward. lift folds the leg: the tarsus swings back and up, toes curl."""
    a, b, c = R['legs'][side]
    p.turn(a, -swing - 10 * lift)
    p.turn(b, 55 * lift)
    p.turn(c, -40 * lift)
    for t in R['toes'][side]:
        p.turn(t, 35 * lift)


def neck(p, pitch=0.0, head=0.0, yaw=0.0, thrust=0.0):
    """pitch + = neck lowered. thrust moves the head forward and back (the bird's walking head-bob)."""
    n = R['neck']
    for i, b in enumerate(n):
        w = (i + 1) / len(n)
        p.turn(b, pitch / len(n) + thrust * (1 if i == 0 else -0.6))
        p.turn(b, yaw / len(n), (0, 0, 1))
    for h in R['head']:
        p.turn(h, head / len(R['head']) - thrust * 0.4)


def tail(p, up=0.0, fan=0.0):
    for t in R['tail']:
        p.turn(t, -up / max(1, len(R['tail'])))


def cyc(speed, amp, duty, n0):
    travel = 2 * math.sin(math.radians(amp)) * LEG * SCALE
    if not speed or SCALE == 1.0:
        return n0, None
    n = max(8, min(40, int(round(travel / (duty * speed) * FPS))))
    return n, travel / (duty * n / FPS)


def make_idle():
    act = new('idle'); n = 120
    for f in range(0, n + 1, 2):
        t = f / n; p = Pose()
        br = math.sin(2 * math.pi * t * 3)
        look = 25 * math.sin(2 * math.pi * t) + 15 * (math.sin(2 * math.pi * t * 4) > 0.9)
        neck(p, pitch=3 * br, yaw=look)
        tail(p, 3 * br)
        p.loc = Vector((0, 0, 0.003 * H * br))
        key(p, f)
    INFO['idle'] = dict(loop=True, frames=n)


def make_gait(name, speed, amp, duty, n0, lean, lift_amt):
    act = new(name)
    n, v = cyc(speed, amp, duty, n0)
    for f in range(0, n + 1):
        t = f / n; p = Pose()
        for side, ph in (('L', 0.0), ('R', 0.5)):
            q = (t + ph) % 1
            if q < duty:
                s, lift = amp - 2 * amp * q / duty, 0
            else:
                u = (q - duty) / (1 - duty)
                s, lift = -amp + 2 * amp * ease(u), math.sin(math.pi * u) * lift_amt
            leg(p, side, s, lift)
        step = math.sin(4 * math.pi * t)
        neck(p, pitch=lean * 0.6, thrust=6 * step)            # head bobs forward each step
        p.root_extra = Quaternion(ax(root, (0, 1, 0)), math.radians(lean * 0.4)) @ \
            Quaternion(ax(root, (1, 0, 0)), math.radians(3 * math.sin(2 * math.pi * t)))
        p.loc = Vector((0, 0, -0.01 * H * (0.5 + 0.5 * math.cos(4 * math.pi * t))))
        tail(p, -lean * 0.5)
        key(p, f)
    INFO[name] = dict(loop=True, frames=n, authored_speed_mps=round(v, 2) if v else None)


def make_graze():
    """Scratch back with one foot, then peck the ground twice; loops."""
    act = new('graze'); n = 72
    for f in range(0, n + 1):
        t = f / n; p = Pose()
        scratch = math.sin(math.pi * min(1, t / 0.3)) if t < 0.3 else 0
        leg(p, 'R', -18 * scratch, 0.5 * scratch)
        down = ease((t - 0.3) / 0.12) * (1 - ease((t - 0.9) / 0.1))
        peck = 0
        for t0 in (0.45, 0.65):
            if t0 < t < t0 + 0.12:
                peck = math.sin(math.pi * (t - t0) / 0.12)
        neck(p, pitch=55 * down + 18 * peck, head=20 * down + 10 * peck)
        p.root_extra = Quaternion(ax(root, (0, 1, 0)), math.radians(12 * down))
        tail(p, 8 * down)
        key(p, f)
    INFO['graze'] = dict(loop=True, frames=n)


def make_alert():
    act = new('alert'); n = 40
    for f in range(0, n + 1):
        t = f / n; p = Pose()
        up = ease(t / 0.25)
        neck(p, pitch=-30 * up, head=12 * up, yaw=10 * up)
        p.root_extra = Quaternion(ax(root, (0, 1, 0)), math.radians(-6 * up))
        for s in ('L', 'R'):
            leg(p, s, 0, -0.1 * up)                         # stands up tall
        p.loc = Vector((0, 0, 0.02 * H * up))
        key(p, f)
    INFO['alert'] = dict(loop=False, frames=n, note='one-shot into a held pose (last frame)')


def make_death():
    act = new('death'); n = 42
    for f in range(0, n + 1):
        t = f / n; p = Pose()
        fold = ease(t / 0.4)
        roll = ease((t - 0.3) / 0.45)
        for s in ('L', 'R'):
            leg(p, s, 10 * fold, 1.1 * fold * (1 - 0.5 * roll))
        neck(p, pitch=30 * fold + 40 * roll, head=20 * roll)
        p.root_extra = Quaternion(ax(root, (1, 0, 0)), math.radians(-80 * roll))
        width = Pm[:, 1].max() - Pm[:, 1].min()
        p.loc = Vector((0, 0.45 * width * roll, -(0.8 * HIP_Z * fold)))
        tail(p, -10 * fold)
        key(p, f)
    INFO['death'] = dict(loop=False, frames=n, note='holds the last frame as the carcass')


def make_hit():
    """Flinch: crouch and hop sideways, neck snaps up and away, tail fans, then settles."""
    act = new('hit'); n = 16
    for f in range(0, n + 1):
        t = f / n; p = Pose()
        j = math.sin(0.5 * math.pi * min(1.0, t / 0.25)) * (1 - ease((t - 0.25) / 0.75))
        hop = math.sin(math.pi * min(1.0, t / 0.5))
        neck(p, pitch=-25 * j, head=15 * j, yaw=-30 * j)
        p.root_extra = Quaternion(ax(root, (1, 0, 0)), math.radians(12 * j))
        for s in ('L', 'R'):
            leg(p, s, -6 * j, 0.5 * j)
        p.loc = Vector((-0.05 * H * j, 0.15 * H * hop, 0.06 * H * hop))
        tail(p, 20 * j)
        key(p, f)
    INFO['hit'] = dict(loop=False, frames=n, note='flinch and skip sideways; recovers to stand')


def make_attack():
    """Gobbler fight: neck back, a jump with both feet thrown forward (spur strike), then a stabbing peck."""
    act = new('attack'); n = 30
    for f in range(0, n + 1):
        t = f / n; p = Pose()
        wind = ease(t / 0.25) * (1 - ease((t - 0.3) / 0.1))
        jump = math.sin(math.pi * max(0.0, min(1.0, (t - 0.25) / 0.35)))
        peck = math.sin(math.pi * max(0.0, min(1.0, (t - 0.62) / 0.2)))
        neck(p, pitch=-30 * wind - 15 * jump + 55 * peck, head=10 * wind + 20 * peck, thrust=10 * peck)
        for s in ('L', 'R'):
            leg(p, s, 35 * jump - 5 * wind, 0.5 * wind + 0.8 * jump)
        p.root_extra = Quaternion(ax(root, (0, 1, 0)), math.radians(20 * jump - 10 * peck))
        p.loc = Vector((0.12 * H * jump, 0, 0.25 * H * jump - 0.05 * H * wind))
        tail(p, 25 * (wind + jump))
        key(p, f)
    INFO['attack'] = dict(loop=False, frames=n, hit_frame=[12, 22], note='spur jump then a peck; root moves forward and returns')


make_idle()
if kind == 'turkey':
    make_gait('walk', WALK_V, 22, 0.6, 30, 6, 0.8)
    make_gait('run', RUN_V, 32, 0.4, 14, 20, 1.0)
    make_alert()
else:
    make_gait('walk', WALK_V, 22, 0.6, 20, 4, 0.8)
make_graze()
make_death()
make_hit()
if kind == 'turkey':
    make_attack()


def relax_torn_skin(clip, limit=1.6, rings=2, passes=25):
    """Skin that stretches badly in a clip (toe and foot webbing weighted to the wrong bones) gets its weights blended
    with the skin around it."""
    act = bpy.data.actions[clip]
    arm.animation_data.action = act
    if getattr(act, 'slots', None) and len(act.slots):
        arm.animation_data.action_slot = act.slots[0]
    E = np.array([e.vertices[:] for e in mesh.data.edges])
    rl = np.linalg.norm(Pm[E[:, 0]] - Pm[E[:, 1]], axis=1) + 1e-9
    bad = set()
    a, b = [int(x) for x in act.frame_range]
    for fr in range(a, b + 1):
        sc.frame_set(fr)
        ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = ev.to_mesh()
        Pd = np.array([(mesh.matrix_world @ v.co)[:] for v in m.vertices])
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
        sel |= {k for v in sel for k in nbr.get(v, ())}
    for v in mesh.data.vertices:
        v.select = v.index in sel
    if sel:
        bpy.ops.object.select_all(action='DESELECT')
        mesh.select_set(True)
        bpy.context.view_layer.objects.active = mesh
        bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
        mesh.data.use_paint_mask_vertex = True
        bpy.ops.object.vertex_group_smooth(group_select_mode='ALL', factor=0.8, repeat=passes)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        bpy.context.view_layer.objects.active = arm
    print(clip, 'relaxed', len(bad), 'torn vertices')


for clip in ['walk', 'walk', 'run' if kind == 'turkey' else 'graze', 'death', 'hit'] + (['attack'] if kind == 'turkey' else []):
    relax_torn_skin(clip)

arm.animation_data_create()
for a in bpy.data.actions:
    tr = arm.animation_data.nla_tracks.new(); tr.name = a.name
    tr.strips.new(a.name, int(a.frame_range[0]), a); tr.mute = True
arm.animation_data.action = None
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Icosphere'):
        bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_animations=True,
                          export_animation_mode='ACTIONS', export_force_sampling=True)
json.dump(dict(model=src.split('/')[-1], fps=FPS, in_place=True, true_scale=round(SCALE, 3), clips=INFO,
               missing=['fly', 'takeoff', 'land'] if True else [],
               missing_why='no wing bones in the Tripo rig; needs a spread-wing model'),
          open(dst.replace('.glb', '.clips.json'), 'w'), indent=1)
print('WROTE', dst, list(INFO))

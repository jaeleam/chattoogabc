"""Spear throw set for tier 1 hunting (systems design hunting-tier1.md): animations, props and the minimap icon.

Run:  python3 spear_throw.py <repo_root> <out_dir>

Writes:
  survivor_male_average_spear.glb   third person, Mixamo skeleton: spear_ready (raise and hold, one-shot into a held
                                    pose), spear_throw (throw and follow-through), spear_cancel (lower from ready to idle)
  fp_hand_right_spear.glb           first-person right hand: the same three clips on the viewmodel rig. The forearm only
                                    moves along its own length (pull back, drive forward) and the fingers open at release,
                                    so it works whatever way the build mounts the viewmodel
  tier1_wooden_spear_stuck_ground.glb   the spear stuck in the ground at a slant, with a small kicked-up dirt ring;
                                    origin where it enters the ground
  tier1_wooden_spear_stuck.glb      the spear with its origin 25 cm back from the point, for sticking in an animal:
                                    parent it to the hit bone at the hit point, pointing along the throw
  tier1_wooden_spear_broken.glb     the shaft with the point snapped off (splintered end) and the point piece beside it
  minimap_spear.png                 64 px white spear with a dark outline (plus a 128 px copy), transparent
Spear release: frame 9 of spear_throw (0.30 s at 30 fps). The clips.json beside each animation file says so too.
"""
import sys, os, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

repo, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)

# ---------------- minimap icon ----------------
for size in (64, 128):
    s = size / 64
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    a, b = (10 * s, 54 * s), (50 * s, 14 * s)                  # shaft, lower left to upper right
    tip = [(50 * s, 14 * s), (56 * s, 8 * s), (52 * s, 18 * s)]
    for w, col in ((7 * s, (25, 20, 15, 255)), (3.5 * s, (245, 240, 225, 255))):
        d.line([a, b], fill=col, width=int(round(w)))
        grow = 2.2 * s if col[0] < 100 else 0
        d.polygon([(x + (grow if i == 1 else 0), y - (grow if i == 1 else 0)) for i, (x, y) in enumerate(tip)], fill=col)
    im.save(os.path.join(out, f'minimap_spear{"" if size == 64 else "_128"}.png'))

import bpy, bmesh
from mathutils import Vector, Quaternion, Matrix

FPS = 30
ease = lambda t: 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.scene.render.fps = FPS


def export_anim(path, info):
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    arm.animation_data_create()
    for a in bpy.data.actions:
        if a.name not in info:
            bpy.data.actions.remove(a)
    for a in bpy.data.actions:
        tr = arm.animation_data.nla_tracks.new(); tr.name = a.name
        tr.strips.new(a.name, int(a.frame_range[0]), a); tr.mute = True
    arm.animation_data.action = None
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.name.startswith('Icosphere'):
            bpy.data.objects.remove(o)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_animations=True,
                              export_animation_mode='ACTIONS', export_force_sampling=True)
    json.dump(dict(fps=FPS, clips=info), open(path.replace('.glb', '.clips.json'), 'w'), indent=1)


# =============== third person: survivor ===============
load(os.path.join(repo, 'art/models/characters/survivor_male_average_rigged.glb'))
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
P, B, W = arm.pose.bones, arm.data.bones, arm.matrix_world
for pb in P:
    pb.rotation_mode = 'QUATERNION'
M = 'mixamorig:'
H = (W @ B[M + 'Head'].tail_local).z    # model height (about 0.9 at this scale)


def wdir(name):
    """Current world direction of a posed bone."""
    pb = P[name]
    m = W @ pb.matrix
    return (m.to_3x3() @ Vector((0, 1, 0))).normalized()


def aim(name, target, amount=1.0):
    """Turn a posed bone so it points along a world direction (applied on top of its parents' pose)."""
    bpy.context.view_layer.update()
    cur = wdir(name)
    q = cur.rotation_difference(Vector(target).normalized())
    q = Quaternion().slerp(q, amount)
    pb = P[name]
    # convert the world-space turn into this bone's local frame
    m = (W @ pb.matrix).to_3x3()
    ql = m.inverted() @ q.to_matrix() @ m
    pb.rotation_quaternion = (pb.rotation_quaternion @ ql.to_quaternion()).normalized()


def turn(name, axis, deg):
    bpy.context.view_layer.update()
    pb = P[name]
    m = (W @ pb.matrix).to_3x3()
    q = Quaternion(Vector(axis), math.radians(deg))
    ql = m.inverted() @ q.to_matrix() @ m
    pb.rotation_quaternion = (pb.rotation_quaternion @ ql.to_quaternion()).normalized()


def rest():
    for pb in P:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)


def keyall(f):
    for pb in P:
        pb.keyframe_insert('rotation_quaternion', frame=f)
        pb.keyframe_insert('location', frame=f)


def lerpv(a, b, t):
    return Vector(a).lerp(Vector(b), t)


# Poses as (twist deg, lean deg, upper arm dir, forearm dir, left arm dir, left forearm dir, stance 0..1, crouch)
# facing +X, left +Y, up +Z; right side is -Y.
IDLE = dict(twist=0, lean=0, ua=(-0.05, -0.55, -1.0), fa=(0.2, -0.3, -1.0), la=(-0.05, 0.55, -1.0), lfa=(0.2, 0.3, -1.0), stance=0.0)
READY = dict(twist=-32, lean=-4, ua=(-0.55, -0.85, 0.15), fa=(-0.15, -0.2, 1.0), la=(0.85, 0.35, 0.25), lfa=(1.0, 0.0, 0.25), stance=1.0)
WHIP = dict(twist=-5, lean=4, ua=(0.1, -0.55, 0.85), fa=(0.6, -0.15, 0.8), la=(0.3, 0.6, -0.3), lfa=(0.1, 0.5, -0.8), stance=1.0)
RELEASE = dict(twist=22, lean=12, ua=(0.85, -0.3, 0.35), fa=(1.0, -0.05, 0.05), la=(-0.2, 0.7, -0.6), lfa=(-0.4, 0.4, -0.8), stance=1.0)
FOLLOW = dict(twist=30, lean=20, ua=(0.6, 0.25, -0.75), fa=(0.35, 0.55, -0.75), la=(-0.4, 0.6, -0.7), lfa=(-0.2, 0.5, -0.9), stance=0.9)


def blend(a, b, t):
    o = {}
    for k in a:
        o[k] = lerpv(a[k], b[k], t) if isinstance(a[k], tuple) else a[k] + (b[k] - a[k]) * t
        if isinstance(a[k], tuple):
            o[k] = tuple(o[k])
    return o


def apply(p):
    rest()
    st = p['stance']
    # stance: left foot forward, right foot back, knees a little bent
    turn(M + 'LeftUpLeg', (0, 1, 0), -16 * st)
    turn(M + 'LeftLeg', (0, 1, 0), 12 * st)
    turn(M + 'RightUpLeg', (0, 1, 0), 12 * st)
    turn(M + 'RightLeg', (0, 1, 0), 10 * st)
    P[M + 'Hips'].location = (0, 0, 0)
    bpy.context.view_layer.update()
    drop = Vector((0, 0, -0.025 * H * st))
    P[M + 'Hips'].location = B[M + 'Hips'].matrix_local.to_3x3().inverted() @ drop
    # torso: twist about the vertical, lean forward, then keep the head looking down range
    for n in ('Spine', 'Spine1', 'Spine2'):
        turn(M + n, (0, 0, 1), p['twist'] / 3)
        turn(M + n, (0, 1, 0), p['lean'] / 3)
    turn(M + 'Neck', (0, 0, 1), -p['twist'] * 0.6)
    turn(M + 'Head', (0, 0, 1), -p['twist'] * 0.4)
    turn(M + 'Head', (0, 1, 0), -p['lean'] * 0.7)
    aim(M + 'RightArm', p['ua'])
    aim(M + 'RightForeArm', p['fa'])
    aim(M + 'LeftArm', p['la'])
    aim(M + 'LeftForeArm', p['lfa'])
    bpy.context.view_layer.update()


def clip(name, keys):
    arm.animation_data_create()
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm.animation_data.action = act
    for f, pose in keys:
        apply(pose)
        keyall(f)
    arm.animation_data.action = None


# spear_ready: 0.33 s up into the cocked pose, then hold it
clip('spear_ready', [(f, blend(IDLE, READY, ease(f / 10))) for f in range(0, 11)])
# spear_throw: drive forward (whip), release at frame 9, follow through, settle back toward idle
keys = []
for f in range(0, 31):
    if f <= 6:
        pz = blend(READY, WHIP, ease(f / 6))
    elif f <= 9:
        pz = blend(WHIP, RELEASE, ease((f - 6) / 3))
    elif f <= 16:
        pz = blend(RELEASE, FOLLOW, ease((f - 9) / 7))
    else:
        pz = blend(FOLLOW, IDLE, ease((f - 16) / 14))
    keys.append((f, pz))
clip('spear_throw', keys)
clip('spear_cancel', [(f, blend(READY, IDLE, ease(f / 12))) for f in range(0, 13)])
info3 = {'spear_ready': dict(loop=False, frames=10, note='one-shot into a held pose; hold the last frame while charging'),
         'spear_throw': dict(loop=False, frames=30, release_frame=9, note='detach the spear at the release frame'),
         'spear_cancel': dict(loop=False, frames=12, note='RMB released without throwing')}
export_anim(os.path.join(out, 'survivor_male_average_spear.glb'), info3)

# preview frames of the throw for review
def preview(path, names_frames, tag):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'TEXTURE'
    sc.render.resolution_x = 300; sc.render.resolution_y = 360
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.25 * H
    cam.location = (0.0, -6, 0.48 * H); cam.rotation_euler = (math.radians(90), 0, 0)
    i = 0
    for act_name, frames in names_frames:
        act = bpy.data.actions[act_name]
        arm.animation_data.action = act
        if getattr(act, 'slots', None) and len(act.slots):
            arm.animation_data.action_slot = act.slots[0]
        for fr in frames:
            sc.frame_set(fr)
            sc.render.filepath = os.path.join(out, f'_prev_{tag}_{i:02d}.png'); bpy.ops.render.render(write_still=True); i += 1

load(os.path.join(out, 'survivor_male_average_spear.glb'))
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
H = 0.9
preview(None, [('spear_ready', [0, 10]), ('spear_throw', [3, 6, 9, 13, 18, 30])], 'tp')

# =============== first person: viewmodel hand ===============
load(os.path.join(repo, 'art/models/viewmodel/fp_hand_right.glb'))
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
P, B, W = arm.pose.bones, arm.data.bones, arm.matrix_world
grip = bpy.data.actions['grip_haft']; opn = bpy.data.actions['open']


def finger_pose(action, frame=None):
    """Read the finger rotations out of one of the hand's pose actions."""
    arm.animation_data.action = action
    if getattr(action, 'slots', None) and len(action.slots):
        arm.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(int(action.frame_range[1]) if frame is None else frame)
    return {pb.name: pb.rotation_quaternion.copy() for pb in P}


G = finger_pose(grip); O = finger_pose(opn)
arm.animation_data.action = None
fa_len_axis = (B['forearm'].tail_local - B['forearm'].head_local).normalized()   # along the forearm, toward the fingers


def fp_key(act_name, keys):
    act = bpy.data.actions.new(act_name); act.use_fake_user = True
    arm.animation_data.action = act
    for f, back, tilt, open_amt in keys:
        for pb in P:
            pb.rotation_mode = 'QUATERNION'
            if pb.name in G:
                pb.rotation_quaternion = G[pb.name].slerp(O[pb.name], open_amt)
            pb.keyframe_insert('rotation_quaternion', frame=f)
        fb = P['forearm']
        fb.location = B['forearm'].matrix_local.to_3x3().inverted() @ (-fa_len_axis * back)
        fb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(tilt)) @ G.get('forearm', Quaternion())
        fb.keyframe_insert('location', frame=f); fb.keyframe_insert('rotation_quaternion', frame=f)
    arm.animation_data.action = None


fp_key('spear_ready', [(f, 0.22 * ease(f / 10), -12 * ease(f / 10), 0.0) for f in range(0, 11)])
k = []
for f in range(0, 31):
    if f <= 9:
        back = 0.22 - 0.50 * ease(f / 9); tilt = -12 + 20 * ease(f / 9); op = 0.0 if f < 8 else (f - 7) / 2
    elif f <= 16:
        back = -0.28 + 0.06 * ease((f - 9) / 7); tilt = 8 + 6 * ease((f - 9) / 7); op = 1.0
    else:
        back = -0.22 + 0.22 * ease((f - 16) / 14); tilt = 14 - 14 * ease((f - 16) / 14); op = 1.0 - ease((f - 16) / 14)
    k.append((f, back, tilt, min(1.0, op)))
fp_key('spear_throw', k)
fp_key('spear_cancel', [(f, 0.22 * (1 - ease(f / 12)), -12 * (1 - ease(f / 12)), 0.0) for f in range(0, 13)])
info1 = {'spear_ready': dict(loop=False, frames=10, note='forearm pulls back 22 cm along its length, wrist tilts back; hold'),
         'spear_throw': dict(loop=False, frames=30, release_frame=9, note='drives 50 cm forward, fingers open at the release frame'),
         'spear_cancel': dict(loop=False, frames=12)}
keep = set(info1) | {'grip_haft', 'grip_stone', 'open'}
for a in list(bpy.data.actions):
    if a.name not in keep:
        bpy.data.actions.remove(a)
info_all = dict(info1, grip_haft=dict(note='existing pose'), grip_stone=dict(note='existing pose'), open=dict(note='existing pose'))
export_anim(os.path.join(out, 'fp_hand_right_spear.glb'), info_all)

# =============== props ===============
def load_spear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(repo, 'art/models/gear/tier1_wooden_spear.glb'))
    ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return ob


def export_sel(path, objs):
    for o in bpy.data.objects:
        o.select_set(o in objs)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True)


# stuck in an animal: origin 25 cm back from the point, spear still along +X (point toward +X)
ob = load_spear()
xs = [v.co.x for v in ob.data.vertices]; tipx = max(xs)
ob.data.transform(Matrix.Translation((-(tipx - 0.25), 0, 0)))
export_sel(os.path.join(out, 'tier1_wooden_spear_stuck.glb'), [ob])

# stuck in the ground: 20 cm buried, leaning 25 degrees from vertical, with a ring of kicked-up dirt
ob = load_spear()
ob.data.transform(Matrix.Translation((-(tipx - 0.20), 0, 0)))          # ground entry at the origin
ob.data.transform(Matrix.Rotation(math.radians(65), 4, 'Y'))            # point down into the ground
bm = bmesh.new()
rng = np.random.default_rng(5)
segs = 14
centre = bm.verts.new((0, 0, 0.012))
ring = [bm.verts.new((0.07 * math.cos(2 * math.pi * k / segs) * (1 + 0.25 * rng.random()),
                      0.07 * math.sin(2 * math.pi * k / segs) * (1 + 0.25 * rng.random()), 0.0)) for k in range(segs)]
for k in range(segs):
    bm.faces.new((centre, ring[k], ring[(k + 1) % segs]))
me = bpy.data.meshes.new('dirt'); bm.to_mesh(me); bm.free()
dirt = bpy.data.objects.new('dirt', me); bpy.context.scene.collection.objects.link(dirt)
m = bpy.data.materials.new('dirt'); m.use_nodes = True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.20, 0.14, 0.09, 1)
dirt.data.materials.append(m)
export_sel(os.path.join(out, 'tier1_wooden_spear_stuck_ground.glb'), [ob, dirt])

# broken: snap 35 cm back from the point, splinter both ends, lay the point piece beside the shaft
ob = load_spear()
snap = tipx - 0.35
bm = bmesh.new(); bm.from_mesh(ob.data)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(snap, 0, 0), plane_no=(1, 0, 0))
bm.to_mesh(ob.data); bm.free()
bpy.context.view_layer.objects.active = ob
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
for v in ob.data.vertices:
    v.select = v.co.x > snap + 1e-5
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
parts = [o for o in bpy.data.objects if o.type == 'MESH']
shaft = min(parts, key=lambda o: min(v.co.x for v in o.data.vertices))
point = [o for o in parts if o is not shaft][0]
for part, end_sign in ((shaft, 1), (point, -1)):
    bm = bmesh.new(); bm.from_mesh(part.data)
    edge = [e for e in bm.edges if e.is_boundary]
    if edge:
        bmesh.ops.holes_fill(bm, edges=edge, sides=0)
    for v in bm.verts:                                                    # splinter the snapped end
        if abs(v.co.x - snap) < 0.002:
            v.co.x += end_sign * float(rng.uniform(0.0, 0.035))
    bm.to_mesh(part.data); bm.free()
point.data.transform(Matrix.Translation((-0.08, 0.06, 0)))               # lying beside the shaft
point.data.transform(Matrix.Rotation(math.radians(12), 4, 'Z'))
export_sel(os.path.join(out, 'tier1_wooden_spear_broken.glb'), [shaft, point])
print('DONE')

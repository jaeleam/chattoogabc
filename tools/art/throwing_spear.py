"""Throwing spear set (Joe, Nov 30: the 2 m spear is now the PIKE; a shorter throwing spear is thrown and stacked).

Run:  python3 throwing_spear.py <repo_root> <out_dir>

Writes:
  tier1_throwing_spear.glb               1.3 m, slimmer than the pike, fire-hardened point. Same rules as the pike:
                                         lies along +X, point at +X, origin at the butt end.
  tier1_throwing_spear_bundle.glb        4 throwing spears tied with two cordage wraps and a carry sling, for the back;
                                         lies along +X, origin at the bundle's middle (attach to Spine2, tilt to taste)
  tier1_throwing_spear_stuck.glb         origin 20 cm back from the point (parent to the hit bone at the hit point)
  tier1_throwing_spear_stuck_ground.glb  slanting 25 deg off vertical, 15 cm in the ground, dirt ring; origin at entry
  tier1_throwing_spear_broken.glb        snapped 25 cm back from the point, splintered, the point lying beside it
  fp_hand_right_spear.glb (+ clips.json) the right-hand viewmodel with an overhand throw: spear_ready (wind up, hold),
                                         spear_throw (whip, release at frame 9, follow-through), spear_cancel
Uses retex_spear.py for the wood. Hand axes (from the build's viewmodel.gd HAND_BASIS): the hand rig's +Z points
forward on screen, +Y up, +X to the left.
"""
import sys, os, math, json, subprocess
import numpy as np

repo, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))
L, R_SCALE = 1.3, 0.8           # length (m) and thickness relative to the pike

import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_sel(path, objs):
    for o in bpy.data.objects:
        o.select_set(o in objs)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True)


# ---------- 1. shorten and slim the pike, then re-texture ----------
reset()
bpy.ops.import_scene.gltf(filepath=os.path.join(repo, 'art/models/gear/tier1_wooden_spear.glb'))
ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
xs = np.array([v.co.x for v in ob.data.vertices]); x0, x1 = xs.min(), xs.max()
# keep the point's shape: the last 30 cm stays as it is, the shaft behind it is shortened
point_len = 0.30
for v in ob.data.vertices:
    v.co.y *= R_SCALE; v.co.z *= R_SCALE
    if v.co.x < x1 - point_len:
        v.co.x = x0 + (v.co.x - x0) * (L - point_len) / (x1 - point_len - x0)
    else:
        v.co.x = x0 + (L - point_len) + (v.co.x - (x1 - point_len))
raw = os.path.join(out, '_throwing_raw.glb')
export_sel(raw, [ob])
spear = os.path.join(out, 'tier1_throwing_spear.glb')
subprocess.run([sys.executable, os.path.join(here, 'retex_spear.py'), raw, spear, os.path.join(out, '_tex'), '0.22'],
               check=True, capture_output=True)
os.remove(raw)


def load_spear():
    reset()
    bpy.ops.import_scene.gltf(filepath=spear)
    o = [m for m in bpy.data.objects if m.type == 'MESH'][0]
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def cord_mat():
    from PIL import Image
    n = 256
    y, x = np.mgrid[0:n, 0:n] / n
    tw = 0.5 + 0.5 * np.sin(2 * math.pi * (x * 6 + y * 3))
    rgb = np.stack([150 + 50 * tw, 120 + 42 * tw, 78 + 30 * tw], -1).astype(np.uint8)
    p = os.path.join(out, '_tex', 'cord.png'); Image.fromarray(rgb).save(p)
    m = bpy.data.materials.new('cordage'); m.use_nodes = True
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p)
    m.node_tree.links.new(t.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    return m


def tube(points, radius, segs=8, name='tube'):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    rings, Ls = [], 0.0
    for i, p in enumerate(points):
        p = Vector(p)
        t = (Vector(points[min(i + 1, len(points) - 1)]) - Vector(points[max(i - 1, 0)])).normalized()
        a = t.orthogonal().normalized(); b = t.cross(a).normalized()
        if i:
            Ls += (p - Vector(points[i - 1])).length
        rings.append(([bm.verts.new(p + radius * (math.cos(2 * math.pi * k / segs) * a + math.sin(2 * math.pi * k / segs) * b))
                       for k in range(segs)], Ls))
    for (r0, l0), (r1, l1) in zip(rings, rings[1:]):
        for k in range(segs):
            f = bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
            for lp, (u, v) in zip(f.loops, ((l0, k / segs), (l0, (k + 1) / segs), (l1, (k + 1) / segs), (l1, k / segs))):
                lp[uv].uv = (u * 10, v)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for pl in me.polygons:
        pl.use_smooth = True
    return o


# ---------- 2. bundle of 4 for the back ----------
reset()
bpy.ops.import_scene.gltf(filepath=spear)
base = [m for m in bpy.data.objects if m.type == 'MESH'][0]
r = 0.016 * R_SCALE
objs = [base]
offsets = [(0.0, r, r), (0.04, -r, r), (-0.03, r, -r), (0.02, -r, -r)]
for i, (dx, dy, dz) in enumerate(offsets):
    o = base if i == 0 else base.copy()
    if i:
        o.data = base.data
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    o.location = (dx - L / 2, dy, dz)
    o.rotation_euler = (math.radians(15 * i), 0, 0)
cm = cord_mat()
wraps = []
for xw in (-0.30, 0.25):
    pts = [(xw + 0.004 * k / 40, 0.032 * math.cos(2 * math.pi * 2.5 * k / 40), 0.032 * math.sin(2 * math.pi * 2.5 * k / 40)) for k in range(41)]
    w = tube(pts, 0.0035, 6, 'wrap'); w.data.materials.append(cm); wraps.append(w)
sling = [(-0.30 + 0.55 * t, 0.0, -0.035 - 0.22 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 30)]
s = tube(sling, 0.004, 6, 'sling'); s.data.materials.append(cm)
export_sel(os.path.join(out, 'tier1_throwing_spear_bundle.glb'), objs + wraps + [s])

# ---------- 3. props ----------
ob = load_spear()
tipx = max(v.co.x for v in ob.data.vertices)
ob.data.transform(Matrix.Translation((-(tipx - 0.20), 0, 0)))
export_sel(os.path.join(out, 'tier1_throwing_spear_stuck.glb'), [ob])

ob = load_spear()
ob.data.transform(Matrix.Translation((-(tipx - 0.15), 0, 0)))
ob.data.transform(Matrix.Rotation(math.radians(65), 4, 'Y'))
bm = bmesh.new(); rng = np.random.default_rng(5); segs = 14
c = bm.verts.new((0, 0, 0.01))
ring = [bm.verts.new((0.06 * math.cos(2 * math.pi * k / segs) * (1 + 0.25 * rng.random()),
                      0.06 * math.sin(2 * math.pi * k / segs) * (1 + 0.25 * rng.random()), 0.0)) for k in range(segs)]
for k in range(segs):
    bm.faces.new((c, ring[k], ring[(k + 1) % segs]))
me = bpy.data.meshes.new('dirt'); bm.to_mesh(me); bm.free()
dirt = bpy.data.objects.new('dirt', me); bpy.context.scene.collection.objects.link(dirt)
dm = bpy.data.materials.new('dirt'); dm.use_nodes = True
dm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.20, 0.14, 0.09, 1)
dirt.data.materials.append(dm)
export_sel(os.path.join(out, 'tier1_throwing_spear_stuck_ground.glb'), [ob, dirt])

ob = load_spear()
snap = tipx - 0.25
bm = bmesh.new(); bm.from_mesh(ob.data)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(snap, 0, 0), plane_no=(1, 0, 0))
bm.to_mesh(ob.data); bm.free()
for v in ob.data.vertices:
    v.select = v.co.x > snap + 1e-5
bpy.context.view_layer.objects.active = ob
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
parts = [o for o in bpy.data.objects if o.type == 'MESH']
shaft = min(parts, key=lambda o: min(v.co.x for v in o.data.vertices)); point = [o for o in parts if o is not shaft][0]
for part, sgn in ((shaft, 1), (point, -1)):
    bm = bmesh.new(); bm.from_mesh(part.data)
    e = [x for x in bm.edges if x.is_boundary]
    if e:
        bmesh.ops.holes_fill(bm, edges=e, sides=0)
    for v in bm.verts:
        if abs(v.co.x - snap) < 0.002:
            v.co.x += sgn * float(rng.uniform(0, 0.03))
    bm.to_mesh(part.data); bm.free()
point.data.transform(Matrix.Translation((-0.06, 0.05, 0))); point.data.transform(Matrix.Rotation(math.radians(12), 4, 'Z'))
export_sel(os.path.join(out, 'tier1_throwing_spear_broken.glb'), [shaft, point])

# ---------- 4. first-person overhand throw on the viewmodel hand ----------
reset()
bpy.ops.import_scene.gltf(filepath=os.path.join(repo, 'art/models/viewmodel/fp_hand_right.glb'))
bpy.context.scene.render.fps = 30
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
P, B = arm.pose.bones, arm.data.bones
for a in [a for a in bpy.data.actions if a.name.startswith('spear_')]:
    bpy.data.actions.remove(a)


def pose_of(name):
    act = bpy.data.actions[name]
    arm.animation_data.action = act
    if getattr(act, 'slots', None) and len(act.slots):
        arm.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(int(act.frame_range[1]))
    for pb in P:
        pb.rotation_mode = 'QUATERNION'
    return {pb.name: pb.rotation_quaternion.copy() for pb in P}


G, O = pose_of('grip_haft'), pose_of('open')
arm.animation_data.action = None
ease = lambda t: 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))
fb = B['forearm']
to_local = fb.matrix_local.to_3x3().inverted()
# key poses in hand space (metres; +Z forward on screen, +Y up, +X left) and wrist pitch (+ = fingers tip down)
REST = dict(loc=(0, 0, 0), pitch=0, open=0)
WIND = dict(loc=(-0.03, 0.20, -0.26), pitch=-58, open=0)     # cocked: hand up by the head, pulled back
WHIP = dict(loc=(-0.01, 0.22, -0.02), pitch=-32, open=0)
REL = dict(loc=(0.0, 0.06, 0.30), pitch=12, open=1)          # release: arm long, hand forward
FOLL = dict(loc=(0.09, -0.16, 0.20), pitch=42, open=1)       # follow-through down and across to the left


def mix(a, b, t):
    return dict(loc=tuple(Vector(a['loc']).lerp(Vector(b['loc']), t)), pitch=a['pitch'] + (b['pitch'] - a['pitch']) * t,
                open=a['open'] + (b['open'] - a['open']) * t)


def key_clip(name, seq):
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm.animation_data.action = act
    for f, p in seq:
        for pb in P:
            if pb.name != 'forearm' and pb.name in G:
                pb.rotation_quaternion = G[pb.name].slerp(O[pb.name], min(1.0, p['open']))
                pb.keyframe_insert('rotation_quaternion', frame=f)
        f_pb = P['forearm']
        f_pb.location = to_local @ Vector(p['loc'])
        f_pb.rotation_quaternion = (to_local @ Matrix.Rotation(math.radians(p['pitch']), 3, 'X') @ to_local.inverted()).to_quaternion()
        f_pb.keyframe_insert('location', frame=f); f_pb.keyframe_insert('rotation_quaternion', frame=f)
    arm.animation_data.action = None


key_clip('spear_ready', [(f, mix(REST, WIND, ease(f / 10))) for f in range(0, 11)])
seq = []
for f in range(0, 31):
    if f <= 6:
        p = mix(WIND, WHIP, ease(f / 6))
    elif f <= 9:
        p = mix(WHIP, REL, ease((f - 6) / 3)); p['open'] = 1.0 if f == 9 else 0.0
    elif f <= 16:
        p = mix(REL, FOLL, ease((f - 9) / 7))
    else:
        p = mix(FOLL, REST, ease((f - 16) / 14)); p['open'] = 1 - ease((f - 16) / 14)
    seq.append((f, p))
key_clip('spear_throw', seq)
key_clip('spear_cancel', [(f, mix(WIND, REST, ease(f / 12))) for f in range(0, 13)])
info = {'spear_ready': dict(loop=False, frames=10, note='wind-up: hand up by the head and pulled back, wrist cocked; hold'),
        'spear_throw': dict(loop=False, frames=30, release_frame=9, note='whip forward, fingers open at frame 9, follow through down and across, back to rest'),
        'spear_cancel': dict(loop=False, frames=12), 'grip_haft': dict(note='existing pose'),
        'grip_stone': dict(note='existing pose'), 'open': dict(note='existing pose')}
arm.animation_data_create()
for a in bpy.data.actions:
    tr = arm.animation_data.nla_tracks.new(); tr.name = a.name
    tr.strips.new(a.name, int(a.frame_range[0]), a); tr.mute = True
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Icosphere'):
        bpy.data.objects.remove(o)
dst = os.path.join(out, 'fp_hand_right_spear.glb')
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS',
                          export_force_sampling=True)
json.dump(dict(fps=30, clips=info, hand_axes='hand rig +Z forward on screen, +Y up, +X left (viewmodel.gd HAND_BASIS)'),
          open(dst.replace('.glb', '.clips.json'), 'w'), indent=1)
print('DONE')

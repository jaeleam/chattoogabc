"""Render a frame strip of every clip in an animated GLB: one row per clip, N frames, side 3/4 view.
usage: anim_strip.py in.glb out.jpg [frames_per_clip]"""
import bpy, sys, os, mathutils
from PIL import Image, ImageDraw
src, dst = sys.argv[1], sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 6
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
mesh = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')][0]
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 320; sc.render.resolution_y = 240
if arm.animation_data is None: arm.animation_data_create()
_a = sorted(bpy.data.actions, key=lambda a: a.name)[0]; arm.animation_data.action = _a
if _a.slots: arm.animation_data.action_slot = _a.slots[0]
for t in arm.animation_data.nla_tracks: t.mute = True
sc.frame_set(int(_a.frame_range[0]))
dg = bpy.context.evaluated_depsgraph_get(); me_ev = mesh.evaluated_get(dg)
pts = [me_ev.matrix_world @ v.co for v in me_ev.to_mesh().vertices]
mn = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); mx = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
c = (mn + mx) / 2; L = max(mx - mn); print('bounds', mn, mx)
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = L * 1.15
co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
co.location = c + mathutils.Vector((L * 0.6, -L * 2.4, L * 0.45)); co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=L * 6, location=(c.x, c.y, mn.z))
if arm.animation_data is None: arm.animation_data_create()
for t in arm.animation_data.nla_tracks: t.mute = True
acts = sorted(bpy.data.actions, key=lambda a: a.name)
rows = []
for a in acts:
    arm.animation_data.action = a
    if a.slots: arm.animation_data.action_slot = a.slots[0]
    f0, f1 = a.frame_range; row = []
    for k in range(N):
        sc.frame_set(int(round(f0 + (f1 - f0) * k / max(1, N - 1))))
        sc.render.filepath = f'/tmp/_strip_{os.getpid()}_{k}.png'; bpy.ops.render.render(write_still=True)
        row.append(Image.open(sc.render.filepath).convert('RGB'))
    rows.append((a.name, row))
W, H = 320, 240
out = Image.new('RGB', (W * N + 90, H * len(rows)), 'white'); d = ImageDraw.Draw(out)
for r, (name, row) in enumerate(rows):
    d.text((5, r * H + H // 2), name, fill='black')
    for k, im in enumerate(row): out.paste(im, (90 + k * W, r * H))
out.save(dst, quality=78); print('strip', dst, [n for n, _ in rows])

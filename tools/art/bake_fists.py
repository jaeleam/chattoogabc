"""Bake the first-person hand grip poses into static closed-fist models (no finger bones), with the grip point
at the origin, for builds that swap a fist model per grip instead of bending fingers in code.
usage: bake_fists.py <repo root>
Writes art/models/viewmodel/fp_fist_<grip>_<side>.glb (+ a .json with the shaft axis) and a preview with a
test shaft through each fist.
Orientation is unchanged from the hand files (the build's hand basis); only the origin moves."""
import bpy, sys, json, numpy as np
from mathutils import Vector
R = sys.argv[1].rstrip('/')
VM = R + '/art/models/viewmodel/'
FING = ('index', 'middle', 'ring', 'pinky')


def bake(side, grip):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=VM + f'fp_hand_{side}.glb')
    for o in list(bpy.data.objects):
        if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    me = [o for o in bpy.data.objects if o.type == 'MESH'][0]
    for t in arm.animation_data.nla_tracks: t.mute = True
    act = bpy.data.actions[grip]
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(int(act.frame_range[1])); bpy.context.view_layer.update()
    W = arm.matrix_world; P = arm.pose.bones
    knuck = [W @ P[f'{f}_01'].head for f in FING]
    mids = [W @ P[f'{f}_02'].tail for f in FING]          # middle knuckles of the curled fingers
    tips = [W @ P[f'{f}_03'].tail for f in FING]
    palm_c = sum(knuck, Vector()) / 4
    curl_c = sum(mids, Vector()) / 4
    # the shaft runs across the fist, pinky side to index side; its centre sits between the palm and the curled fingers
    axis = ((W @ P['index_02'].head) - (W @ P['pinky_02'].head)).normalized()
    if grip == 'grip_haft':
        grip_pt = palm_c.lerp(curl_c, 0.5)
    else:                                                  # stone: centre of the cupped palm, inside the fingers
        hand_dir = ((W @ P['hand'].tail) - (W @ P['hand'].head)).normalized()
        grip_pt = palm_c.lerp(sum(tips, Vector()) / 4, 0.5) - hand_dir * 0.01
    # freeze the pose into the mesh
    bpy.context.view_layer.objects.active = me
    for o in bpy.context.selected_objects: o.select_set(False)
    me.select_set(True)
    dg = bpy.context.evaluated_depsgraph_get()
    newme = bpy.data.meshes.new_from_object(me.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    st = bpy.data.objects.new(f'fp_fist_{grip[5:]}_{side}', newme)
    bpy.context.scene.collection.objects.link(st)
    st.matrix_world = me.matrix_world.copy()
    bpy.data.objects.remove(me); bpy.data.objects.remove(arm)
    for o in list(bpy.data.objects):
        if o is not st: bpy.data.objects.remove(o)
    st.data.transform(st.matrix_world); st.matrix_world.identity()
    st.data.transform(__import__('mathutils').Matrix.Translation(-grip_pt))
    st.vertex_groups.clear()
    for im in bpy.data.images:
        if im.size[0] > 2048: im.scale(2048, 2048)
    out = VM + f'fp_fist_{grip[5:]}_{side}.glb'
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='JPEG')
    info = dict(grip=grip[5:], side=side, origin='grip point (shaft centre for haft, palm cup centre for stone)',
                shaft_axis_blender=[round(x, 4) for x in axis],
                shaft_axis_godot=[round(axis.x, 4), round(axis.z, 4), round(-axis.y, 4)],
                note='Orientation unchanged from fp_hand_*.glb. Godot axis = glTF (+Y up): (x, z, -y) of Blender.')
    json.dump(info, open(out[:-4] + '.json', 'w'), indent=1)
    print('WROTE', out, 'axis', info['shaft_axis_blender'])
    return out, axis


res = {}
for side in ('right', 'left'):
    for grip in ('grip_haft', 'grip_stone'):
        res[(side, grip)] = bake(side, grip)

# preview: each fist with a test shaft (haft) or test cobble (stone) at the origin
from PIL import Image
tiles = []
for (side, grip), (path, axis) in res.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    if grip == 'grip_haft':
        bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.4, location=(0, 0, 0))
        c = bpy.context.active_object; c.rotation_euler = axis.to_track_quat('Z', 'Y').to_euler()
    else:
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.035, subdivisions=3, location=(0, 0, 0))
        c = bpy.context.active_object; c.scale = (1.2, 0.9, 0.8)
    m = bpy.data.materials.new('t'); m.diffuse_color = (0.25, 0.6, 0.9, 1); c.data.materials.append(m)
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'; sc.render.resolution_x = 400; sc.render.resolution_y = 400
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 0.3
    co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    for i, d in enumerate([(1, 0, 0.2), (0, -1, 0.3)]):
        co.location = Vector(d).normalized() * 0.6; co.rotation_euler = (-co.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'/tmp/_fist_{side}_{grip}_{i}.png'; bpy.ops.render.render(write_still=True)
        tiles.append(sc.render.filepath)
o = Image.new('RGB', (400 * len(tiles), 400))
for i, t in enumerate(tiles): o.paste(Image.open(t), (i * 400, 0))
o.save(R + '/art/models/previews/fp_fists.jpg', quality=80)
print('preview written')

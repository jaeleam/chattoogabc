"""Even out finger curls in the hand grip poses. Tripo's finger bones don't all rest at the same angle (the middle
finger's knuckle sits tilted), so turning every finger by the same amount left the middle finger stiff at the
knuckle and over-bent at the middle joint. This re-solves each joint of each finger to a target bend, measured
against the bone before it (the hand bone for the knuckle).
usage: even_finger_curl.py in.glb out.glb"""
import bpy, sys, math
from mathutils import Quaternion
src, dst = sys.argv[1:3]
TARGET = {'grip_haft': (62, 95, 65), 'grip_stone': (30, 55, 45)}
FINGERS = ('index', 'middle', 'ring', 'pinky')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
for t in arm.animation_data.nla_tracks:
    t.mute = True
sc = bpy.context.scene
P = arm.pose.bones


def bends(f):
    prev = (P['hand'].tail - P['hand'].head).normalized(); out = []
    for s in ('01', '02', '03'):
        pb = P[f'{f}_{s}']; d = (pb.tail - pb.head).normalized(); out.append(math.degrees(prev.angle(d))); prev = d
    return out


for name, tgt in TARGET.items():
    act = bpy.data.actions[name]
    arm.animation_data.action = act
    arm.animation_data.action_slot = act.slots[0]
    last = int(act.frame_range[1])
    for f in FINGERS:
        for it in range(6):
            sc.frame_set(last); bpy.context.view_layer.update()
            b = bends(f)
            for j, s in enumerate(('01', '02', '03')):
                pb = P[f'{f}_{s}']
                q = pb.rotation_quaternion.copy()
                ax, ang = q.to_axis_angle()
                err = math.radians(tgt[j] - b[j])
                pb.rotation_quaternion = Quaternion(ax, ang + 0.8 * err)
                pb.keyframe_insert('rotation_quaternion', frame=last)
        sc.frame_set(last); bpy.context.view_layer.update()
        print(name, f, [round(x) for x in bends(f)])
    arm.animation_data.action = None
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='JPEG', export_animation_mode='ACTIONS')
print('WROTE', dst)

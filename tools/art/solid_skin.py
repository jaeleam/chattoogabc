"""Turn a Tripo model made of many loose pieces (fur shells, scales) into one closed, game-ready skin:
voxel remesh, decimate, unwrap, and bake the original colours onto the new surface.
usage: solid_skin.py in.glb out.glb [voxel_m=0.007] [faces=24000] [tex=2048]"""
import bpy, sys
src, dst = sys.argv[1:3]
VOX = float(sys.argv[3]) if len(sys.argv) > 3 else 0.007
FACES = int(sys.argv[4]) if len(sys.argv) > 4 else 24000
TEX = int(sys.argv[5]) if len(sys.argv) > 5 else 2048
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
hi = [o for o in bpy.data.objects if o.type == 'MESH'][0]
for o in list(bpy.data.objects):
    if o is not hi: bpy.data.objects.remove(o)
bpy.context.view_layer.objects.active = hi; hi.select_set(True)
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
lo = hi.copy(); lo.data = hi.data.copy(); bpy.context.scene.collection.objects.link(lo); lo.name = 'skin'
for o in bpy.context.selected_objects: o.select_set(False)
bpy.context.view_layer.objects.active = lo; lo.select_set(True)
lo.data.materials.clear()
md = lo.modifiers.new('r', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = VOX; md.use_smooth_shade = True
bpy.ops.object.modifier_apply(modifier='r')
n = len(lo.data.polygons)
md = lo.modifiers.new('d', 'DECIMATE'); md.ratio = min(1.0, FACES / n)
bpy.ops.object.modifier_apply(modifier='d')
print('remesh', n, '-> faces', len(lo.data.polygons))
for p in lo.data.polygons: p.use_smooth = True
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.003)
bpy.ops.object.mode_set(mode='OBJECT')
img = bpy.data.images.new('skin_basecolor', TEX, TEX)
m = bpy.data.materials.new('skin'); m.use_nodes = True
nt = m.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
nt.links.new(tn.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.85
nt.nodes.active = tn
lo.data.materials.append(m)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.use_pass_color = True
sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = 0.02; sc.render.bake.max_ray_distance = 0.05
sc.render.bake.margin = 8
for o in bpy.context.selected_objects: o.select_set(False)
hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
bpy.ops.object.bake(type='DIFFUSE')
img.pack()
bpy.data.objects.remove(hi)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='JPEG')
print('WROTE', dst, len(lo.data.polygons), 'faces')

"""Render inventory item icons from GLBs on a transparent background.

usage: python3 render_icons.py OUT_DIR SIZE model.glb[:name] ...
Long thin items (spears, sticks, stalks) are laid on the screen diagonal,
lower-left to upper-right. Everything else gets a raised three-quarter view.
Lighting: warm key from upper left, cool fill, rim from behind, so icons
sit well on the limestone niches of the UI kit.
"""
import bpy, sys, os, math, mathutils

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
out_dir, size = args[0], int(args[1])
os.makedirs(out_dir, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.5, 0.45, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.35
    return sc


def light(name, kind, energy, colour, loc, size_=1.0):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = colour
    if kind == 'AREA': d.size = size_
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (mathutils.Vector((0, 0, 0)) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def render(path, name):
    sc = reset()
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in sc.objects if o.type == 'MESH']
    # hide armatures' influence: render rest shape
    for o in sc.objects:
        if o.type == 'ARMATURE':
            o.data.pose_position = 'REST'
    root = bpy.data.objects.new('root', None); sc.collection.objects.link(root)
    for o in sc.objects:
        if o.parent is None and o is not root:
            o.parent = root
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ mathutils.Vector(c) for o in meshes for c in o.bound_box]
    lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)])
    hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
    ext = hi - lo
    centre = (lo + hi) / 2
    root.location = -centre
    bpy.context.view_layer.update()
    dims = sorted(ext)
    long_axis = max(range(3), key=lambda i: ext[i])
    thin = dims[2] > 3.0 * dims[1]

    cam_d = bpy.data.cameras.new('cam'); cam_d.type = 'ORTHO'
    cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam

    if thin:
        # lay the long axis on the screen diagonal; camera looks down -Y
        pivot = bpy.data.objects.new('pivot', None); sc.collection.objects.link(pivot)
        root.parent = pivot
        to_x = {0: mathutils.Euler((0, 0, 0)), 1: mathutils.Euler((0, 0, math.radians(-90))),
                2: mathutils.Euler((0, math.radians(90), 0))}[long_axis]
        pivot.rotation_euler = to_x
        bpy.context.view_layer.update()
        # tilt toward the viewer a little, then 45 degrees up
        m = (mathutils.Matrix.Rotation(math.radians(45), 4, 'Y').inverted()
             @ mathutils.Matrix.Rotation(math.radians(-20), 4, 'X') @ pivot.matrix_world)
        pivot.matrix_world = m
        cam.location = (0, -10, 0); cam.rotation_euler = (math.radians(90), 0, 0)
    else:
        el, az = math.radians(float(os.environ.get('ICON_ELEV', 28))), math.radians(-35)
        cam.location = (10 * math.cos(el) * math.sin(az), -10 * math.cos(el) * math.cos(az), 10 * math.sin(el))
        cam.rotation_euler = (mathutils.Vector((0, 0, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()

    # fit ortho scale to the projected bounds
    inv = cam.matrix_world.inverted()
    pts = [inv @ (o.matrix_world @ mathutils.Vector(c)) for o in meshes for c in o.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    span = max(max(xs) - min(xs), max(ys) - min(ys))
    cam.location = cam.matrix_world @ mathutils.Vector((cx, cy, 0))
    cam_d.ortho_scale = span * 1.12
    cam_d.clip_end = 100

    s = span
    light('key', 'AREA', 260 * s * s, (1.0, 0.86, 0.68), (-4 * s, -4 * s, 5 * s), 2 * s)
    light('fill', 'AREA', 70 * s * s, (0.7, 0.8, 1.0), (5 * s, -3 * s, 1 * s), 3 * s)
    light('rim', 'AREA', 180 * s * s, (1.0, 0.95, 0.85), (1 * s, 6 * s, 3 * s), 2 * s)

    sc.render.filepath = os.path.join(out_dir, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('ICON', name, 'thin' if thin else '3q', [round(v, 3) for v in ext])


for a in args[2:]:
    path, _, name = a.partition(':')
    render(path, name or os.path.splitext(os.path.basename(path))[0])

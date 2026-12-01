"""Scripted buried food cache (from art/camp/buried_cache_sheet.png): a leaf-litter earth mound capped with
sandstone slabs and cobbles, a forked stick marker. Two states:
  closed  - mound with slabs on top
  open    - slabs slid aside, a bark-lined pit about 60 cm deep holding the reed basket, hide bundles and beechnuts
usage: build_cache.py <repo root>   (writes art/models/camp/buried_cache_closed.glb and _open.glb)"""
import bpy, bmesh, sys, math, random
from mathutils import Vector, noise
R = sys.argv[1].rstrip('/')
T = R + '/art/textures/'


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, img, scale=1.0, rough=0.9):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(img)
    if scale != 1.0:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
        tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
        nt.links.new(mp.outputs['Vector'], tex.inputs['Vector'])
    nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    return m


def obj_from_bm(bm, name, m):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def planar_uv(o, s):
    uv = o.data.uv_layers.new(name='UV')
    for poly in o.data.polygons:
        for li in poly.loop_indices:
            co = o.data.vertices[o.data.loops[li].vertex_index].co
            n = poly.normal
            if abs(n.z) > 0.6: uv.data[li].uv = (co.x * s, co.y * s)
            elif abs(n.x) > abs(n.y): uv.data[li].uv = (co.y * s, co.z * s)
            else: uv.data[li].uv = (co.x * s, co.z * s)


def mound(m, hole=0.0):
    """Low earth dome, 1.1 m across, 0.25 m high; with hole>0, a crater rim around a pit of that radius."""
    bm = bmesh.new()
    N, RINGS = 64, 18
    r0, r1 = (0.03, 0.55) if hole == 0 else (hole, 0.62)
    rings = []
    for i in range(RINGS + 1):
        r = r0 + (r1 - r0) * i / RINGS
        ring = []
        for j in range(N):
            a = 2 * math.pi * j / N
            x, y = r * math.cos(a), r * math.sin(a)
            if hole == 0:
                h = 0.25 * max(0.0, 1 - (r / 0.55) ** 2) ** 0.8
            else:
                t = (r - hole) / (r1 - hole)
                h = 0.16 * math.sin(math.pi * min(1.0, t * 1.3)) ** 0.7 * (1 - t) ** 0.3
            h += 0.02 * noise.noise(Vector((x * 6, y * 6, 1.3))) * (1 - r / r1)
            ring.append(bm.verts.new((x, y, max(0.0, h))))
        rings.append(ring)
    for i in range(RINGS):
        for j in range(N):
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][(j + 1) % N], rings[i][(j + 1) % N]))
    if hole == 0:
        bm.faces.new(rings[0])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(bm, 'mound', m)
    planar_uv(o, 3.0)
    return o


def pit(m_bark, m_floor, r=0.3, depth=0.6):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=40, radius1=r * 0.9, radius2=r, depth=depth)
    for v in bm.verts:
        v.co.z -= depth / 2 - 0.01
    bmesh.ops.reverse_faces(bm, faces=bm.faces)             # seen from inside
    top = [f for f in bm.faces if f.calc_center_median().z > -0.01 and len(f.verts) > 4]
    bmesh.ops.delete(bm, geom=top, context='FACES')
    o = obj_from_bm(bm, 'pit', m_bark)
    planar_uv(o, 2.0)
    o.data.materials.append(m_floor)
    for p in o.data.polygons:
        if p.normal.z > 0.6: p.material_index = 1
    return o


def slab(m, size, loc, rot):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    md = o.modifiers.new('b', 'BEVEL'); md.width = 0.012; md.segments = 2
    bpy.ops.object.modifier_apply(modifier='b')
    md = o.modifiers.new('s', 'SUBSURF'); md.levels = 1
    bpy.ops.object.modifier_apply(modifier='s')
    for v in o.data.vertices:
        v.co += v.normal * 0.012 * noise.noise(v.co * 9)
    o.data.materials.append(m); planar_uv(o, 2.5)
    for p in o.data.polygons: p.use_smooth = True
    return o


def cobble(m, r, loc):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=loc)
    o = bpy.context.active_object
    o.scale = (1.0, 0.8, 0.6); bpy.ops.object.transform_apply(scale=True)
    for v in o.data.vertices:
        v.co += v.normal * r * 0.15 * noise.noise(v.co * 12 / r * 0.1 + Vector(loc))
    o.data.materials.append(m); planar_uv(o, 4)
    for p in o.data.polygons: p.use_smooth = True
    return o


def stick(m, loc):
    parts = []
    for (a, b, rad) in (((0, 0, -0.05), (0.02, 0.0, 0.75), 0.018), ((0.02, 0, 0.6), (0.12, 0.02, 0.9), 0.011),
                        ((0.02, 0, 0.62), (-0.06, -0.01, 0.88), 0.010)):
        a, b = Vector(a), Vector(b); d = b - a
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=rad, depth=d.length, location=(a + b) / 2)
        o = bpy.context.active_object
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        bpy.ops.object.transform_apply(rotation=True)
        parts.append(o)
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
    o = bpy.context.active_object; o.location = loc
    o.data.materials.append(m); planar_uv(o, 6)
    return o


def bundle(m, loc, rot):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.07, depth=0.3, location=loc, rotation=rot)
    o = bpy.context.active_object
    md = o.modifiers.new('s', 'SUBSURF'); md.levels = 2; bpy.ops.object.modifier_apply(modifier='s')
    for v in o.data.vertices:
        v.co += v.normal * 0.008 * noise.noise(v.co * 20)
    o.data.materials.append(m); planar_uv(o, 3)
    for p in o.data.polygons: p.use_smooth = True
    return o


def nuts(m, centre, n=60):
    random.seed(4)
    bm = bmesh.new()
    for _ in range(n):
        r = random.random() ** 0.5 * 0.11; a = random.random() * 6.283
        x, y = centre.x + r * math.cos(a), centre.y + r * math.sin(a)
        z = centre.z + 0.05 * (1 - r / 0.11) + random.random() * 0.01
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=3, radius1=0.008, radius2=0.0, depth=0.016)
        for v in g['verts']:
            v.co = Vector((v.co.x, v.co.y, v.co.z))
            v.co.rotate(Vector((random.random() * 3, random.random() * 3, random.random() * 3)).to_track_quat('Z', 'Y'))
            v.co += Vector((x, y, z))
    o = obj_from_bm(bm, 'beechnuts', m)
    return o


def basket(loc, scale=0.75):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=R + '/art/models/camp/reed_basket_lidded.glb')
    for o in set(bpy.data.objects) - before:
        if o.type == 'MESH':
            o.scale = (scale,) * 3; o.location = loc
            return o


def export(path):
    for o in bpy.context.scene.objects:
        o.select_set(o.type == 'MESH')
    bpy.context.view_layer.objects.active = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.join()
    o = bpy.context.active_object; o.name = path.split('/')[-1][:-4]
    for im in bpy.data.images:
        if im.size[0] > 1024: im.scale(1024, 1024)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_image_format='JPEG', use_selection=False)
    print('WROTE', path, len(o.data.polygons), 'faces')


def materials():
    return dict(
        litter=mat('litter', T + 'ground_beech_litter.png', 1.0),
        stone=mat('sandstone', T + 'ground_ridge_rock.jpg', 1.0),
        bark=mat('bark', T + 'bark/bark_oak_tile.jpg', 1.0),
        floor=mat('dry_grass', T + 'ground_grass_opening.jpg', 1.0),
        hide=mat('hide', T + 'ground_sandy_opening.png', 1.0, 0.8),
    )


# ---------- closed ----------
reset(); M = materials()
mound(M['litter'])
slab(M['stone'], (0.34, 0.24, 0.05), (-0.1, 0.03, 0.245), (0.04, -0.05, 0.3))
slab(M['stone'], (0.3, 0.22, 0.045), (0.15, -0.06, 0.225), (-0.06, 0.12, -0.4))
cobble(M['stone'], 0.07, (0.02, 0.12, 0.29)); cobble(M['stone'], 0.05, (-0.25, -0.12, 0.2)); cobble(M['stone'], 0.045, (0.3, 0.1, 0.16))
stick(M['bark'], (-0.62, 0.05, 0))
export(R + '/art/models/camp/buried_cache_closed.glb')

# ---------- open ----------
reset(); M = materials()
mound(M['litter'], hole=0.3)
pit(M['bark'], M['floor'])
slab(M['stone'], (0.34, 0.24, 0.05), (-0.62, 0.15, 0.06), (0.05, 0.18, 0.5))
slab(M['stone'], (0.3, 0.22, 0.045), (0.55, -0.35, 0.05), (-0.1, -0.12, -0.2))
cobble(M['stone'], 0.07, (-0.55, -0.35, 0.05)); cobble(M['stone'], 0.05, (0.62, 0.2, 0.04))
stick(M['bark'], (-0.7, -0.05, 0))
basket((-0.1, 0.06, -0.59), 0.6)
bundle(M['hide'], (0.12, 0.1, -0.52), (1.5708, 0, 0.4)); bundle(M['hide'], (0.1, -0.08, -0.44), (1.5708, 0, -0.2))
nuts(M['hide'], Vector((0.05, -0.15, -0.6)))
export(R + '/art/models/camp/buried_cache_open.glb')

extends SceneTree
## The art chat's trees ship standing on a small ground plate (a leaf-litter disc or square, with debris
## sticks). On slopes the plate shows as a hard-edged disc. This cuts it off: every triangle in the bottom
## 5% of the tree that lies outside the trunk's root flare is removed. Writes
## res://assets/models/clean/<name>.scn (same materials), which the scatter build uses when present.
##   godot --headless --path . -s res://tools/clean_tree_bases.gd

const TREES := ["beech_young", "beech_mid", "beech_mature", "beech_snag", "white_pine_young", "white_pine_mid",
	"white_pine_mature", "hemlock_young", "hemlock_mid", "hemlock_mature", "oak_mid", "oak_mature",
	"hophornbeam_young", "hophornbeam_mature", "jack_pine_snag_standing", "jack_pine_snag_broken_top"]


func _init() -> void:
	DirAccess.make_dir_recursive_absolute("res://assets/models/clean")
	for n in TREES:
		_clean(n)
	quit()


func _clean(n: String) -> void:
	var src := "res://assets/models/plants/%s.glb" % n
	if not ResourceLoader.exists(src):
		return
	var root: Node3D = (load(src) as PackedScene).instantiate()
	var out := Node3D.new()
	out.name = n
	var removed := 0
	var kept := 0
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		var xf := _xf(root, m)
		# Bounds and trunk size in the tree's own space.
		var lo := INF
		var hi := -INF
		var cx := 0.0
		var cz := 0.0
		var nv := 0
		for si in m.mesh.get_surface_count():
			for v in (m.mesh.surface_get_arrays(si)[Mesh.ARRAY_VERTEX] as PackedVector3Array):
				var w := xf * v
				lo = minf(lo, w.y)
				hi = maxf(hi, w.y)
		var h := hi - lo
		var trunk := []
		for si in m.mesh.get_surface_count():
			for v in (m.mesh.surface_get_arrays(si)[Mesh.ARRAY_VERTEX] as PackedVector3Array):
				var w := xf * v
				if w.y > lo + 0.08 * h and w.y < lo + 0.12 * h:
					cx += w.x
					cz += w.z
					nv += 1
					trunk.append(w)
		if nv == 0:
			continue
		cx /= nv
		cz /= nv
		var rs := []
		for w in trunk:
			rs.append(Vector2(w.x - cx, w.z - cz).length())
		rs.sort()
		var trunk_r: float = rs[int(rs.size() * 0.9)]
		var cut_r := trunk_r * 1.8          # the root flare stays
		var cut_y := lo + 0.05 * h
		var imp := ImporterMesh.new()
		for si in m.mesh.get_surface_count():
			var mdt := MeshDataTool.new()
			var one := ArrayMesh.new()
			one.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, m.mesh.surface_get_arrays(si))
			mdt.create_from_surface(one, 0)
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			for f in mdt.get_face_count():
				var drop := true
				var pts := []
				for k in 3:
					pts.append(xf * mdt.get_vertex(mdt.get_face_vertex(f, k)))
				for w in pts:
					if w.y > cut_y or Vector2(w.x - cx, w.z - cz).length() < cut_r:
						drop = false
						break
				if not drop:
					# Joe: a flat brown patch showed where the disc was cut. Inside the flare ring, drop the flat,
					# upward-facing litter too; keep the trunk and the sloped root flare.
					var nrm: Vector3 = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
					var low := true
					var out_trunk := true
					for w in pts:
						if w.y > cut_y:
							low = false
						if Vector2(w.x - cx, w.z - cz).length() < trunk_r * 1.08:
							out_trunk = false
					drop = low and out_trunk and absf(nrm.y) > 0.75
				if drop:
					removed += 1
					continue
				kept += 1
				for k in 3:
					var vi := mdt.get_face_vertex(f, k)
					st.set_normal(mdt.get_vertex_normal(vi))
					st.set_uv(mdt.get_vertex_uv(vi))
					var tg := mdt.get_vertex_tangent(vi)
					st.set_tangent(tg)
					st.add_vertex(mdt.get_vertex(vi))
			st.index()             # LOD generation needs an indexed mesh
			var arr := st.commit_to_arrays()
			imp.add_surface(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, m.mesh.surface_get_material(si))
		# Godot's own LODs, as the glb import made them, so distant trees stay cheap.
		imp.generate_lods(25.0, 60.0, [])
		var mesh := imp.get_mesh()
		var nm := MeshInstance3D.new()
		nm.name = m.name
		nm.mesh = mesh
		nm.transform = xf
		out.add_child(nm)
		nm.owner = out
	var ps := PackedScene.new()
	ps.pack(out)
	ResourceSaver.save(ps, "res://assets/models/clean/%s.scn" % n)
	print("clean_tree_bases: %s removed %d of %d triangles" % [n, removed, removed + kept])
	root.free()


func _xf(root: Node, n: Node) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = n
	while cur and cur != root:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf

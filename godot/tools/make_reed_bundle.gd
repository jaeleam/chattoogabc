extends SceneTree
## Makes assets/models/made/reed_bundle.tscn: a clump of crossed reed cards (the art chat's tall
## grass card) for the Reeds pickup, icon and held item, until a reed model exists.
func _init() -> void:
	var tex: Texture2D = load("res://assets/cards/grass_tall_seedheads.png")
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = tex
	mat.albedo_color = Color(0.78, 0.82, 0.62)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	mat.alpha_scissor_threshold = 0.45
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w := 0.6
	var h := 0.9
	for k in 4:
		var a := PI / 4.0 * k
		var d := Vector3(cos(a), 0, sin(a)) * w * 0.5
		var p := [-d, d, d + Vector3(0, h, 0), -d + Vector3(0, h, 0)]
		var uv := [Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)]
		for i in [0, 1, 2, 0, 2, 3]:
			st.set_normal(Vector3.UP)
			st.set_uv(uv[i])
			st.add_vertex(p[i])
	st.set_material(mat)
	var root := Node3D.new()
	root.name = "ReedBundle"
	var mi := MeshInstance3D.new()
	mi.name = "Reeds"
	mi.mesh = st.commit()
	root.add_child(mi)
	mi.owner = root
	var ps := PackedScene.new()
	ps.pack(root)
	print("save: ", ResourceSaver.save(ps, "res://assets/models/made/reed_bundle.tscn"))
	quit()

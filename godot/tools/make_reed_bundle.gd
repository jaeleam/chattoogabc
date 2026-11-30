extends SceneTree
## Makes assets/models/made/reed_bundle.tscn: a clump of crossed reed cards (the art chat's tall
## grass card) for the Reeds pickup, icon and held item, until a reed model exists.
func _init() -> void:
	var tex: Texture2D = load("res://assets/cards/grass_tall_seedheads.png")
	# The grass cards' own shader, so the reeds are lit evenly from every side (Joe saw a clump by a
	# stream draw as a box with one dark flat face).
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/grass_card.gdshader")
	mat.set_shader_parameter("albedo_tex", tex)
	mat.set_shader_parameter("palette", Color(0.62, 0.66, 0.42))
	mat.set_shader_parameter("keep_own", 0.4)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w := 0.6
	var h := 0.9
	for k in 3:
		var a := PI / 3.0 * k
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

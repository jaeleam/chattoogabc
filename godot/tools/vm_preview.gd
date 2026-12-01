extends Node3D
## First-person hand and tool preview (no terrain, renders in seconds): every held item at rest, mid-swing
## and blocking, written as one contact sheet. Run:
##   godot --path . --rendering-driver opengl3 --resolution 640x360 res://tools/vm_preview.tscn -- --out=DIR
## Optional --only=item1,item2 and --at=0.0,0.15,0.3 (swing times).

var _player: TestWalker
var _vm: Viewmodel


func _ready() -> void:
	var out := "/tmp/vm"
	var only := []
	var times := [-1.0, 0.12, 0.24, 0.36]
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.get_slice("=", 1)
		elif a.begins_with("--only="):
			only = Array(a.get_slice("=", 1).split(","))
		elif a.begins_with("--at="):
			times = Array(a.get_slice("=", 1).split(",")).map(func(x): return float(x))
	DirAccess.make_dir_recursive_absolute(out)
	var variants := []   # --vary=rest:ID|x,y,z|hx,hy,hz|roll|fore ; repeatable via ';'
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--vary="):
			for v in a.substr(7).split(";"):
				var f := v.split("|")
				var pv := f[1].split(","); var hv := f[2].split(",")
				variants.append([f[0], [Vector3(float(pv[0]), float(pv[1]), float(pv[2])), Vector3(float(hv[0]), float(hv[1]), float(hv[2])), float(f[3]), f.size() > 4 and f[4] == "1"]])
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.62, 0.7, 0.78)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.7, 0.68, 0.62)
	e.ambient_light_energy = 0.7
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 30, 0)
	sun.light_energy = 1.4
	add_child(sun)
	var ground := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(60, 60)
	ground.mesh = pm
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.45, 0.36, 0.26)
	ground.material_override = gm
	add_child(ground)
	_player = (load("res://scenes/player.tscn") as PackedScene).instantiate()
	add_child(_player)
	_player.set_physics_process(false)
	_player.position = Vector3(0, 0, 0)
	_vm = Viewmodel.new()
	add_child(_vm)
	_vm.setup(_player.camera, _player)
	var items := ["", "wooden_spear", "throwing_spear", "hammerstone", "hafted_hammerstone", "digging_stick", "torch", "gourd_carrier"]
	if not only.is_empty():
		items = only.map(func(x): return "" if x == "none" else x)
	await get_tree().process_frame
	if not variants.is_empty():
		var n := 0
		for v in variants:
			Viewmodel.tune = {v[0]: v[1]}
			var id: String = String(v[0]).get_slice(":", 1)
			_vm._block_k = 1.0 if String(v[0]).begins_with("block") else 0.0
			_vm.blocking = String(v[0]).begins_with("block")
			_vm._id = "?"
			_vm.set_item(id)
			_vm.tick(0.0)
			for f in 3:
				await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/v%02d_%s.png" % [out, n, String(v[0]).replace(":", "-")])
			n += 1
		get_tree().quit()
		return
	for id in items:
		if id != "" and Items.get_item(id).is_empty():
			continue
		for t in times:
			for block in ([false, true] if t < 0.0 else [false]):
				_vm.blocking = false
				_vm._block_k = 0.0
				_vm.lsw.t = -1.0
				_vm._id = "?"
				_vm.set_item(id)
				if id == "gourd_carrier" and t >= 0.0:
					_vm.drink()
					_vm.tick(t * 2.5)
				elif t >= 0.0:
					_vm.press()
					_vm.release()
					_vm.tick(t)
				elif block:
					_vm.blocking = true
					_vm.tick(1.0)
				else:
					_vm.tick(0.0)
				Engine.time_scale = 0.0
				for f in 3:
					await RenderingServer.frame_post_draw
				var tag := "%s_%s" % [id if id != "" else "fists", ("block" if block else "rest") if t < 0.0 else "t%03d" % int(t * 100)]
				get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, tag])
				Engine.time_scale = 1.0
	print("vm_preview: done")
	get_tree().quit()

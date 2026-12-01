extends Node3D
## The inventory doll's pose, clothed, from the front and side (fast; no terrain).  -- --out=DIR
func _ready() -> void:
	var out := "/tmp/doll"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(out)
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.3, 0.3, 0.32)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.8, 0.8, 0.8)
	var we := WorldEnvironment.new()
	we.environment = e
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 30, 0)
	add_child(sun)
	GS.equip = {"chest": "reed_cape", "legs": "bark_kilt", "feet": "fibre_sandals"}
	var cam := Camera3D.new()
	cam.fov = 28.0
	add_child(cam)
	var n := 0
	for k in [[0.0, 0.0, false], [0.2, 0.25, true], [0.12, 0.2, true], [0.28, 0.3, true]]:
		var b := SurvivorBody.new()
		add_child(b)
		b.setup(-PI * 0.5)
		if b.anim:
			b.anim.stop()
			b.anim.active = false
		b.skeleton.reset_bone_poses()
		if k[2]:
			b.relax(k[0], k[1])
		for view in [0, 1]:
			cam.position = Vector3(0, 1.0, 4.6) if view == 0 else Vector3(4.6, 1.0, 0)
			cam.look_at(Vector3(0, 0.95, 0))
			for f in 4:
				await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/d%d_%s.png" % [out, n, "front" if view == 0 else "side"])
		b.queue_free()
		n += 1
		await get_tree().process_frame
	get_tree().quit()

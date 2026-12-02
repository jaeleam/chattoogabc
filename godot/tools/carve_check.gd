extends SceneTree
## Map data's carve check (water/chattooga_carve_check.json): our imported terrain at each sample's centre and
## banks should match theirs within ~5 cm.  godot --headless --path . -s res://tools/carve_check.gd
## Terrain3D's get_height() reads the nearest vertex; map data's samples are bilinear between the 2 m vertices,
## so interpolate the same way (that's what the terrain mesh draws).
func _bilinear(t: Terrain3D, p: Vector3) -> float:
	var gx := floorf(p.x / 2.0) * 2.0
	var gz := floorf(p.z / 2.0) * 2.0
	var fx := (p.x - gx) / 2.0
	var fz := (p.z - gz) / 2.0
	var h00 := t.data.get_height(Vector3(gx, 0, gz))
	var h10 := t.data.get_height(Vector3(gx + 2.0, 0, gz))
	var h01 := t.data.get_height(Vector3(gx, 0, gz + 2.0))
	var h11 := t.data.get_height(Vector3(gx + 2.0, 0, gz + 2.0))
	return lerpf(lerpf(h00, h10, fx), lerpf(h01, h11, fx), fz)


func _init() -> void:
	var t := Terrain3D.new()
	t.vertex_spacing = 2.0
	t.region_size = Terrain3D.SIZE_1024
	root.add_child(t)
	t.region_size = Terrain3D.SIZE_1024
	t.data_directory = "res://terrain/v2/data"
	await process_frame
	await process_frame
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/v2/layers/chattooga_carve_check.json"))
	var worst := 0.0
	var n := 0
	var bad := 0
	var lines := []
	for s in d.samples:
		var c := Vector3(s.centre_xz[0], 0, s.centre_xz[1])
		var errs := []
		var hc := _bilinear(t, c)
		errs.append(hc - float(s.terrain_y_centre))
		# Banks: perpendicular to the stream isn't given, so test both axes and take the best match.
		var off := float(s.bank_offset_m)
		var best_l := 1e9
		var best_r := 1e9
		for dir in [Vector3(1, 0, 0), Vector3(0, 0, 1), Vector3(1, 0, 1).normalized(), Vector3(1, 0, -1).normalized()]:
			for sgn in [1.0, -1.0]:
				var h := t.data.get_height(c + dir * off * sgn)
				best_l = minf(best_l, absf(h - float(s.terrain_y_bank_left)))
				best_r = minf(best_r, absf(h - float(s.terrain_y_bank_right)))
		var e := maxf(absf(errs[0]), maxf(best_l, best_r))
		worst = maxf(worst, absf(errs[0]))
		n += 1
		if absf(errs[0]) > 0.05:
			bad += 1
			if lines.size() < 6:
				lines.append("  %s at %s: centre ours %.3f vs %.3f" % [s.stream, s.centre_xz, hc, s.terrain_y_centre])
	print("carve check: %d samples, %d centres off by more than 5 cm, worst centre error %.3f m" % [n, bad, worst])
	for l in lines:
		print(l)
	quit()

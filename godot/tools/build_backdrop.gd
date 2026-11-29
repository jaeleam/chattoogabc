extends SceneTree
## Converts map-data's backdrop EXR into the low-detail scenery the game draws past the edges.
##   godot --headless --path . --script res://tools/build_backdrop.gd -- \
##     --exr=res://data/backdrop/chattooga_backdrop_16m_meters.exr \
##     --meta=res://data/backdrop/chattooga_backdrop_meta.json --map=v2 [--step=2]
## Writes terrain/<map>/backdrop.bin (float32 heights, row-major) and backdrop.json.
## The play area is sunk 40 m so the detailed Terrain3D map covers it without z-fighting.

const SINK_M := 40.0


func _init() -> void:
	var args := {}
	for a: String in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else "true"
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args.meta))
	var img := Image.load_from_file(args.exr)
	if img == null:
		printerr("build_backdrop: can't load ", args.exr)
		quit(1)
		return
	img.convert(Image.FORMAT_RF)
	var step := int(args.get("step", "2"))
	var sp: float = float(meta.spacing_m) * step
	var w := (img.get_width() + step - 1) / step
	var h := (img.get_height() + step - 1) / step
	var nw_x: float = meta.nw_corner_x
	var nw_z: float = meta.nw_corner_z
	var play_x: Array = meta.get("play_map_rect_x_m", [0, 10464])
	var play_z: Array = meta.get("play_map_rect_z_m", [0, 5896])
	var out := PackedFloat32Array()
	out.resize(w * h)
	for r in h:
		var z := nw_z + r * sp
		for c in w:
			var x := nw_x + c * sp
			var v := img.get_pixel(mini(c * step, img.get_width() - 1), mini(r * step, img.get_height() - 1)).r
			if x > play_x[0] + sp and x < play_x[1] - sp and z > play_z[0] + sp and z < play_z[1] - sp:
				v -= SINK_M
			out[r * w + c] = v
	var dir := "res://terrain/%s" % args.get("map", "v2")
	var f := FileAccess.open(dir + "/backdrop.bin", FileAccess.WRITE)
	f.store_buffer(out.to_byte_array())
	f.close()
	var info := {"width": w, "height": h, "spacing_m": sp, "nw_x": nw_x, "nw_z": nw_z,
		"note": "float32 row-major heights (m); play area sunk %d m under the Terrain3D map" % SINK_M}
	f = FileAccess.open(dir + "/backdrop.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(info, " "))
	f.close()
	print("build_backdrop: %d x %d at %.0f m -> %s/backdrop.bin" % [w, h, sp, dir])
	quit(0)

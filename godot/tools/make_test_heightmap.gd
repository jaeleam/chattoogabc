extends SceneTree
## Writes a stand-in heightmap the same size and shape as heightmap v1
## (plateau west, escarpment, valley, Taylor's Ridge east) so the project can be
## tested before the real data arrives.
##   godot --headless --path . --script res://tools/make_test_heightmap.gd

const W := 4483
const H := 2948


func _init() -> void:
	var noise := FastNoiseLite.new()
	noise.frequency = 0.004
	var img := Image.create_empty(W, H, false, Image.FORMAT_RF)
	for y in H:
		for x in W:
			var u := float(x) / W
			var v := float(y) / H
			var h := 30.0 + noise.get_noise_2d(x, y) * 6.0                   # valley floor
			h = lerpf(h, 210.0, smoothstep(0.26, 0.20, u))                   # plateau + escarpment
			h += 90.0 * exp(-pow((u - 0.88 - 0.03 * sin(v * 6.0)) / 0.025, 2))  # Taylor's Ridge
			h += 25.0 * exp(-pow((u - 0.55) / 0.02, 2)) * (0.5 + 0.5 * sin(v * 9.0))  # low inner ridges
			img.set_pixel(x, y, Color(maxf(h, 0.0), 0, 0))
	DirAccess.make_dir_recursive_absolute("res://data")
	var err := img.save_exr("res://data/test_heightmap.exr", true)
	print("make_test_heightmap: wrote res://data/test_heightmap.exr (", error_string(err), ")")
	quit(0)

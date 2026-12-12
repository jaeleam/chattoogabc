extends SceneTree
## Builds the Chattooga Valley terrain from the geology handoff.
##
## Run from the project folder (headless, no editor needed):
##   godot --headless --path . --script res://tools/build_map.gd -- --height=res://data/heightmap.exr
##
## Options (all optional except --height):
##   --height=PATH      Float EXR heightmap in meters (or R16 with --r16-size/--r16-range).
##   --spacing=2.0      Meters between heightmap pixels (vertex spacing).
##   --scale=1.0        Multiply heights on import.
##   --offset=0.0       Add to heights on import.
##   --control=PATH     Optional Terrain3D control map EXR (texture splat).
##   --control-raw=PATH Control map as raw little-endian uint32 per heightmap pixel (Terrain3D bit layout:
##                      base<<27 | overlay<<22 | blend<<14), e.g. from map-data's ground control PNG.
##   --ground=PATH      map-data chattooga_ground.json: builds the 11 texture slots (slots without art use
##                      their fallback slot's texture, tinted) from terrain/textures/ground/.
##   --color=PATH       Optional color map PNG, later.
##   --name=v1          Map folder under res://terrain/ (v1 is the main map; others are tests).
##   --label=TEXT       Name shown in the readout.
##   --switch-to=NAME   Map that F2 switches to from this one.
##   --vsq=2.0          Real height / game height (readout only); --vsq-west for the Lookout side.
##   --rebuild-scene    Overwrite this map's scene (otherwise kept if it exists).
##   --rebuild-assets   Regenerate the placeholder material and textures.
##
## Writes: terrain/<name>/data/*.res, terrain/<name>/map_info.json, the shared
## terrain/material.tres, terrain/assets.tres, terrain/textures/, and the map's scene
## (scenes/main.tscn for v1, scenes/main_<name>.tscn otherwise) if missing.
## places.json/areas.bin come from tools/prototype/build_places.py.

const MapConfigScript := preload("res://scripts/map_config.gd")


func _init() -> void:
	_run.call_deferred()


func _args() -> Dictionary:
	var out := {}
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			var kv := a.substr(2).split("=", true, 1)
			out[kv[0]] = kv[1] if kv.size() > 1 else "true"
	return out


func _run() -> void:
	var args := _args()
	if not args.has("height"):
		printerr("build_map: pass --height=PATH (see header of tools/build_map.gd)")
		quit(1)
		return

	var spacing := float(args.get("spacing", "2.0"))
	var h_scale := float(args.get("scale", "1.0"))
	var h_offset := float(args.get("offset", "0.0"))
	var height_path: String = args.height
	var map_name: String = args.get("name", MapConfigScript.DEFAULT_MAP)
	var data_dir := MapConfigScript.data_dir(map_name)

	print("build_map: loading ", height_path)
	var r16_range := Vector2(0, 1)
	var r16_size := Vector2i(0, 0)
	if args.has("r16-size"):
		var s: PackedStringArray = args["r16-size"].split("x")
		r16_size = Vector2i(int(s[0]), int(s[1]))
	if args.has("r16-range"):
		var r: PackedStringArray = args["r16-range"].split(",")
		r16_range = Vector2(float(r[0]), float(r[1]))
	var img: Image = Terrain3DUtil.load_image(height_path, ResourceLoader.CACHE_MODE_IGNORE, r16_range, r16_size)
	if img == null or img.is_empty():
		printerr("build_map: could not load heightmap ", height_path)
		quit(1)
		return
	if img.get_format() != Image.FORMAT_RF:
		img.convert(Image.FORMAT_RF)
	var mm: Vector2 = Terrain3DUtil.get_min_max(img)
	print("build_map: %d x %d px, heights %.2f..%.2f m (before scale/offset)" % [img.get_width(), img.get_height(), mm.x, mm.y])

	var info := {
		"width_px": img.get_width(), "height_px": img.get_height(),
		"vertex_spacing": spacing,
		"min_height": mm.x * h_scale + h_offset, "max_height": mm.y * h_scale + h_offset,
		"source": height_path, "built": Time.get_datetime_string_from_system(true),
		"label": args.get("label", map_name),
		"vertical_squeeze": float(args.get("vsq", "2.0")),
		"vertical_squeeze_west": float(args.get("vsq-west", args.get("vsq", "2.0"))),
	}

	var fresh := args.has("rebuild-assets")
	var material := _make_material(fresh)
	var assets: Terrain3DAssets
	if args.has("ground"):
		assets = _make_ground_assets(args.ground)
		material.auto_shader_enabled = false
		material.texture_filtering = Terrain3DMaterial.LINEAR_ANISOTROPIC
		ResourceSaver.save(material, material.resource_path)
	else:
		assets = _make_assets(fresh)

	var terrain := Terrain3D.new()
	terrain.name = "Terrain3D"
	terrain.vertex_spacing = spacing
	terrain.region_size = Terrain3D.SIZE_1024
	terrain.material = material
	terrain.assets = assets
	root.add_child(terrain)
	await process_frame
	terrain.region_size = Terrain3D.SIZE_1024  # set again once in the tree; it resets on enter
	await process_frame
	print("build_map: region size %d px (%.0f m)" % [terrain.region_size, terrain.region_size * spacing])

	var images: Array[Image] = [img, null, null]
	if args.has("control"):
		images[Terrain3DRegion.TYPE_CONTROL] = Terrain3DUtil.load_image(args.control, ResourceLoader.CACHE_MODE_IGNORE)
	if args.has("control-raw"):
		var bytes := FileAccess.get_file_as_bytes(args["control-raw"])
		if bytes.size() == img.get_width() * img.get_height() * 4:
			images[Terrain3DRegion.TYPE_CONTROL] = Image.create_from_data(img.get_width(), img.get_height(), false, Image.FORMAT_RF, bytes)
			print("build_map: control map loaded (%d px)" % (bytes.size() / 4))
		else:
			printerr("build_map: control map size mismatch: %d bytes for %dx%d" % [bytes.size(), img.get_width(), img.get_height()])
	if args.has("color"):
		images[Terrain3DRegion.TYPE_COLOR] = Terrain3DUtil.load_image(args.color, ResourceLoader.CACHE_MODE_IGNORE)

	var origin: Vector3 = MapConfigScript.world_origin(info)
	terrain.data.import_images(images, origin, h_offset, h_scale)
	print("build_map: imported %d regions" % terrain.data.get_region_count())

	_clear_dir(data_dir)
	terrain.data.save_directory(data_dir)
	print("build_map: saved terrain data to ", data_dir)

	var f := FileAccess.open(MapConfigScript.map_dir(map_name) + "/map_info.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(info, "  "))
	f.close()

	terrain.queue_free()
	await process_frame

	var scene_path := scene_for(map_name)
	if args.has("rebuild-scene") or not FileAccess.file_exists(scene_path):
		_build_scene(material, assets, spacing, map_name, args.get("switch-to", ""))
	else:
		print("build_map: kept existing %s (use --rebuild-scene to regenerate)" % scene_path)

	print("build_map: done. Map is %.2f x %.2f km." % [MapConfigScript.world_size(info).x / 1000.0, MapConfigScript.world_size(info).y / 1000.0])
	quit(0)


func _clear_dir(path: String) -> void:
	DirAccess.make_dir_recursive_absolute(path)
	var d := DirAccess.open(path)
	for file in d.get_files():
		if file.begins_with("terrain3d") and file.ends_with(".res"):
			d.remove(file)


# --- Placeholder look: pixel textures, auto-shaded by slope -----------------

func _make_material(fresh: bool) -> Terrain3DMaterial:
	var path := "res://terrain/material.tres"
	if not fresh and ResourceLoader.exists(path):
		return load(path)
	var m := Terrain3DMaterial.new()
	m.world_background = Terrain3DMaterial.NONE
	m.texture_filtering = Terrain3DMaterial.NEAREST  # pixel-texture proof-of-concept look
	m.auto_shader_enabled = true
	m.set_shader_param("auto_base_texture", 0)     # grass on flats
	m.set_shader_param("auto_overlay_texture", 1)  # rock on slopes
	m.set_shader_param("auto_slope", 2.0)
	m.set_shader_param("auto_height_reduction", 0.1)
	m.set_shader_param("blend_sharpness", 0.9)
	ResourceSaver.save(m, path)
	return load(path)


func _make_assets(fresh: bool) -> Terrain3DAssets:
	var path := "res://terrain/assets.tres"
	if not fresh and ResourceLoader.exists(path):
		return load(path)
	var a := Terrain3DAssets.new()
	# Late-autumn grassland, grey limestone/sandstone, bare dirt/mud.
	var specs := [
		["Grass", Color(0.47, 0.42, 0.26), Color(0.33, 0.33, 0.20), 0.15],
		["Rock", Color(0.52, 0.50, 0.47), Color(0.36, 0.35, 0.33), 0.12],
		["Dirt", Color(0.40, 0.31, 0.22), Color(0.28, 0.22, 0.16), 0.15],
	]
	for i in specs.size():
		var s: Array = specs[i]
		var ta := Terrain3DTextureAsset.new()
		ta.name = s[0]
		ta.albedo_texture = _pixel_texture(s[0], s[1], s[2], i)
		ta.normal_texture = _flat_normal(s[0])
		ta.uv_scale = s[3]
		a.set_texture_asset(i, ta)
	ResourceSaver.save(a, path)
	return load(path)


## Ground texture slots from map-data's chattooga_ground.json. Packed textures live in
## res://terrain/textures/ground/<name>_albedo_height.png and <name>_normal_rough.png.
func _make_ground_assets(ground_json: String) -> Terrain3DAssets:
	var path := "res://terrain/ground_assets.tres"
	var g: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ground_json))
	var slots: Array = g.slots
	var by_id := {}
	for sl in slots:
		by_id[int(sl.id)] = sl
	# A gentle tint so stand-in slots are distinguishable from the slot they borrow.
	# Tints keep stand-in slots distinguishable from the slot they borrow, and calm the brightest
	# art (the sand reads near-white from a distance; valley-wide beech litter reads too orange).
	var tints := {"sandy_opening": Color(0.74, 0.71, 0.65), "limestone_rubble": Color(0.80, 0.82, 0.85),
		"beech_litter": Color(0.95, 0.88, 0.82), "grass_opening": Color(0.60, 0.55, 0.40),
		"bottomland_mud_sedge": Color(0.50, 0.46, 0.30), "stream_bank_gravel": Color(0.85, 0.85, 0.88),
		"ridge_rock": Color(0.88, 0.85, 0.80),
		# Map v3's coast slots, on stand-ins until art paints them: pale beach, grey-tan scrub sand,
		# green-olive prairie, dark swamp muck, dune grass, and a sea floor that reads under the water.
		"beach_sand": Color(0.80, 0.77, 0.68), "scrub_sand": Color(0.64, 0.61, 0.52),
		"wet_prairie": Color(0.62, 0.62, 0.46), "swamp_muck": Color(0.36, 0.34, 0.25),
		"dune_grass_sand": Color(0.66, 0.64, 0.52), "sea_floor": Color(0.55, 0.54, 0.48)}
	var a := Terrain3DAssets.new()
	for sl in slots:
		var src: Dictionary = sl
		var hops := 0
		while not _ground_files_exist(src.name) and src.get("fallback_slot_until_made") != null and hops < 8:
			src = by_id[int(src.fallback_slot_until_made)]
			hops += 1
		var ta := Terrain3DTextureAsset.new()
		ta.name = sl.name
		ta.albedo_texture = load("res://terrain/textures/ground/%s_albedo_height.png" % src.name)
		ta.normal_texture = load("res://terrain/textures/ground/%s_normal_rough.png" % src.name)
		ta.uv_scale = 1.0 / 3.0  # each texture covers ~3 m of ground
		ta.albedo_color = tints.get(sl.name, Color(1, 1, 1))
		if src.name != sl.name:
			print("build_map: ground slot %d %s -> stand-in %s" % [sl.id, sl.name, src.name])
		a.set_texture_asset(int(sl.id), ta)
	ResourceSaver.save(a, path)
	return load(path)


func _ground_files_exist(slot_name: String) -> bool:
	return ResourceLoader.exists("res://terrain/textures/ground/%s_albedo_height.png" % slot_name)


func _pixel_texture(tex_name: String, light: Color, dark: Color, seed_i: int) -> Texture2D:
	var size := 64
	var cells := 8  # tiling value-noise grid; wraps so the texture repeats seamlessly
	var rng := RandomNumberGenerator.new()
	rng.seed = 1337 + seed_i
	var grid := PackedFloat32Array()
	for i in cells * cells:
		grid.append(rng.randf())
	var img := Image.create_empty(size, size, true, Image.FORMAT_RGBA8)
	for y in size:
		for x in size:
			var gx := float(x) / size * cells
			var gy := float(y) / size * cells
			var x0 := int(gx) % cells
			var y0 := int(gy) % cells
			var x1 := (x0 + 1) % cells
			var y1 := (y0 + 1) % cells
			var fx := smoothstep(0.0, 1.0, gx - floorf(gx))
			var fy := smoothstep(0.0, 1.0, gy - floorf(gy))
			var top := lerpf(grid[y0 * cells + x0], grid[y0 * cells + x1], fx)
			var bot := lerpf(grid[y1 * cells + x0], grid[y1 * cells + x1], fx)
			var n := clampf(lerpf(top, bot, fy) + rng.randf_range(-0.12, 0.12), 0.0, 1.0)
			var q := snappedf(n, 0.25)  # 4 bands -> chunky pixel look
			var c := dark.lerp(light, q)
			c.a = n  # height for Terrain3D blending
			img.set_pixel(x, y, c)
	img.generate_mipmaps()
	return _save_png(img, tex_name.to_lower() + "_albedo_height")


func _flat_normal(tex_name: String) -> Texture2D:
	var img := Image.create_empty(16, 16, true, Image.FORMAT_RGBA8)
	img.fill(Color(0.5, 0.5, 1.0, 0.85))  # flat normal, roughness 0.85 in alpha
	img.generate_mipmaps()
	return _save_png(img, tex_name.to_lower() + "_normal_rough")


func _save_png(img: Image, base: String) -> Texture2D:
	var path := "res://terrain/textures/%s.png" % base
	DirAccess.make_dir_recursive_absolute("res://terrain/textures")
	img.save_png(path)  # editable copy for painting over later
	# The game uses a saved ImageTexture so headless builds don't depend on the importer.
	var res_path := "res://terrain/textures/%s.res" % base
	ResourceSaver.save(ImageTexture.create_from_image(img), res_path)
	return load(res_path)


# --- Scene -------------------------------------------------------------------

static func scene_for(map_name: String) -> String:
	return "res://scenes/main.tscn" if map_name == MapConfigScript.DEFAULT_MAP else "res://scenes/main_%s.tscn" % map_name


func _build_scene(material: Terrain3DMaterial, assets: Terrain3DAssets, spacing: float, map_name: String, switch_to: String) -> void:
	var data_dir := MapConfigScript.data_dir(map_name)
	var scene_path := scene_for(map_name)
	var main := Node3D.new()
	main.name = "Main"
	main.set_script(load("res://scripts/main.gd"))
	main.set("map_name", map_name)
	main.set("switch_scene", scene_for(switch_to) if switch_to != "" else "")

	var terrain := Terrain3D.new()
	terrain.name = "Terrain3D"
	terrain.vertex_spacing = spacing
	terrain.region_size = Terrain3D.SIZE_1024
	terrain.data_directory = data_dir
	terrain.material = material
	terrain.assets = assets
	main.add_child(terrain)
	terrain.owner = main

	var env := WorldEnvironment.new()
	env.name = "WorldEnvironment"
	env.environment = _make_environment()
	main.add_child(env)
	env.owner = main

	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = Vector3(-35, -60, 0)  # low late-autumn sun from the south-east
	sun.light_color = Color(1.0, 0.93, 0.82)
	sun.light_energy = 1.1
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 600.0
	main.add_child(sun)
	sun.owner = main

	var player: Node = load("res://scenes/player.tscn").instantiate()
	player.name = "Player"
	main.add_child(player)
	player.owner = main

	var hud: Node = load("res://scenes/hud.tscn").instantiate()
	hud.name = "HUD"
	main.add_child(hud)
	hud.owner = main

	var packed := PackedScene.new()
	packed.pack(main)
	ResourceSaver.save(packed, scene_path)
	main.free()
	# Terrain3D drops region_size when it isn't in the tree, so write it into the scene text.
	# It must come before data_directory, or Terrain3D resizes loaded data and crashes.
	var text := FileAccess.get_file_as_string(scene_path)
	text = text.replace('data_directory = "%s"' % data_dir,
		'region_size = 1024\ndata_directory = "%s"' % data_dir)
	var f := FileAccess.open(scene_path, FileAccess.WRITE)
	f.store_string(text)
	f.close()
	print("build_map: wrote ", scene_path)


func _make_environment() -> Environment:
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.42, 0.55, 0.70)
	sky_mat.sky_horizon_color = Color(0.74, 0.76, 0.76)
	sky_mat.ground_horizon_color = Color(0.62, 0.62, 0.58)
	var sky := Sky.new()
	sky.sky_material = sky_mat
	var e := Environment.new()
	e.background_mode = Environment.BG_SKY
	e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	# Cold, hazy Ice Age air: the far ridge should read as a soft blue line.
	e.fog_enabled = true
	e.fog_mode = Environment.FOG_MODE_DEPTH
	e.fog_light_color = Color(0.70, 0.74, 0.78)
	# Kept light so Lookout's wall still reads from across the valley.
	e.fog_depth_begin = 2000.0
	e.fog_depth_end = 24000.0
	e.fog_depth_curve = 1.6
	e.fog_aerial_perspective = 0.25
	return e

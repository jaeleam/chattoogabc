extends SceneTree
## Loads the scatter instances (trees, boulders, rock shelters, logs, small rocks) into Terrain3D's
## instancer, for an existing map built by build_map.gd.
##   godot --headless --path . --script res://tools/build_scatter.gd -- --name=v2
## Reads res://terrain/<name>/scatter/instances.json + instances.bin (from
## tools/prototype/build_scatter_instances.py). Adds one Terrain3DMeshAsset per model to the map's
## assets (after the ground texture slots) and saves the instances into the map's region data.

const MapConfigScript := preload("res://scripts/map_config.gd")
const SHADOWS_FROM := 1.0  # models scaled below this many meters cast no shadow (small rocks, chert)


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var map_name := MapConfigScript.DEFAULT_MAP
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--name="):
			map_name = a.get_slice("=", 1)
	var dir := MapConfigScript.map_dir(map_name)
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "/scatter/instances.json"))
	var floats := FileAccess.get_file_as_bytes(dir + "/scatter/instances.bin").to_float32_array()
	var nf: int = int(info.record_floats)
	print("build_scatter: %d instances, %d meshes" % [floats.size() / nf, info.meshes.size()])

	# Keep the ground texture slots: Terrain3D drops them when the assets are saved headless, so
	# take a copy now and put them back before saving.
	var ground: Terrain3DAssets = ResourceLoader.load("res://terrain/ground_assets.tres", "", ResourceLoader.CACHE_MODE_IGNORE)
	var tex_assets := []
	for i in ground.get_texture_count():
		tex_assets.append(ground.get_texture_asset(i))
	print("build_scatter: keeping %d ground texture slots" % tex_assets.size())
	var scene: PackedScene = load(MapConfigScript.scene_path(map_name))
	var main: Node = scene.instantiate()
	var terrain: Terrain3D = main.get_node("Terrain3D")
	main.remove_child(terrain)
	root.add_child(terrain)
	await process_frame
	await process_frame

	var assets: Terrain3DAssets = terrain.assets
	# Clear any meshes from a previous run, then add one per model.
	for i in range(assets.get_mesh_count() - 1, -1, -1):
		assets.set_mesh_asset(i, null)
	for m in info.meshes:
		var ma := Terrain3DMeshAsset.new()
		ma.name = m.name
		ma.scene_file = load(m.glb)
		ma.lod0_range = float(m.range)
		ma.fade_margin = minf(40.0, float(m.range) * 0.1)
		ma.cast_shadows = RenderingServer.SHADOW_CASTING_SETTING_ON if String(m.name).begins_with("boulder_giant") \
			or String(m.name).begins_with("beech") or String(m.name).begins_with("hemlock") \
			or String(m.name).begins_with("white_pine") or String(m.name) == "shelter_slab" \
			else RenderingServer.SHADOW_CASTING_SETTING_OFF
		assets.set_mesh_asset(int(m.id), ma)
	await process_frame

	var per: Dictionary = {}
	var n := floats.size() / nf
	for i in n:
		var o := i * nf
		var id := int(floats[o])
		var b := Basis.from_euler(Vector3(floats[o + 5], floats[o + 4], floats[o + 6])).scaled(Vector3.ONE * floats[o + 7])
		var xf := Transform3D(b, Vector3(floats[o + 1], floats[o + 2], floats[o + 3]))
		if not per.has(id):
			per[id] = [] as Array[Transform3D]
		per[id].append(xf)
	for m in info.meshes:
		terrain.instancer.clear_by_mesh(int(m.id))
	for id in per:
		var arr: Array[Transform3D] = per[id]
		terrain.instancer.add_transforms(int(id), arr, PackedColorArray(), true)
		print("build_scatter: mesh %d %s: %d" % [id, info.meshes[id].name, arr.size()])
	await process_frame
	for i in tex_assets.size():
		if assets.get_texture_asset(i) == null:
			assets.set_texture_asset(i, tex_assets[i])
	print("build_scatter: %d texture slots, %d meshes in the saved assets" % [assets.get_texture_count(), assets.get_mesh_count()])
	ResourceSaver.save(assets, assets.resource_path)
	terrain.data.save_directory(MapConfigScript.data_dir(map_name))
	print("build_scatter: saved instances into ", MapConfigScript.data_dir(map_name))
	quit(0)

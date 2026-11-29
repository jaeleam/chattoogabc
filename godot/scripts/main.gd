extends Node3D
## Wires a map together at runtime: terrain bounds, edge walls, survey points,
## place names, and F2 to switch to the comparison map.

@export var map_name := MapConfig.DEFAULT_MAP  ## folder under res://terrain/
@export_file("*.tscn") var switch_scene := ""  ## map F2 switches to (same survey point)
@export var edge_margin := 4.0  ## meters kept clear of the terrain edge

var info: Dictionary
var places := Places.new()
var survey_points: Array[Dictionary] = []
var _survey_index := 0

@onready var terrain: Terrain3D = $Terrain3D
@onready var player: TestWalker = $Player
@onready var hud = $HUD


func _ready() -> void:
	info = MapConfig.load_info(map_name)
	places.load_map(map_name)
	var origin := MapConfig.world_origin(info)
	var size := MapConfig.world_size(info)

	terrain.collision_target = player  # build collision around the player (Jolt)
	player.terrain = terrain
	player.bounds = Rect2(origin.x + edge_margin, origin.z + edge_margin,
		size.x - edge_margin * 2.0, size.y - edge_margin * 2.0)
	hud.player = player
	hud.info = info
	hud.places = places
	hud.can_switch = switch_scene != ""
	_add_edge_walls(origin, size)
	_find_survey_points(origin, size)

	await get_tree().process_frame  # let Terrain3D load its regions
	_go_to_survey(clampi(MapConfig.survey_index, 0, survey_points.size() - 1))
	_maybe_screenshots()


## Test hook: `-- --screenshots=DIR` saves a picture from every survey point, then quits.
func _maybe_screenshots() -> void:
	var dir := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--screenshots="):
			dir = a.get_slice("=", 1)
	if dir.is_empty():
		return
	DirAccess.make_dir_recursive_absolute(dir)
	for i in survey_points.size():
		_go_to_survey(i)
		for f in 30:
			await get_tree().process_frame
		var img := get_viewport().get_texture().get_image()
		var p: Vector3 = player.global_position
		var file := "%s/%s_%d_%s.png" % [dir, map_name, i, String(survey_points[i].name).to_snake_case().replace("'", "")]
		img.save_png(file)
		print("screenshot ", file, "  pos=", p, "  ground=", player.ground_height(p), "  area=", places.area_at(p),
			"  creek=", places.nearest_creek(p), "  town=", places.nearest_town(p))
	get_tree().quit()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("fast_travel") and not survey_points.is_empty():
		_go_to_survey((_survey_index + 1) % survey_points.size())
	elif event.is_action_pressed("switch_map") and switch_scene != "":
		MapConfig.survey_index = _survey_index
		get_tree().change_scene_to_file(switch_scene)


func _go_to_survey(i: int) -> void:
	_survey_index = i
	MapConfig.survey_index = i
	var sp: Dictionary = survey_points[i]
	player.place_at(sp.xz, sp.facing)
	print("Survey point: ", sp.name)


## Walls a little inside each edge so you can't walk off the world.
func _add_edge_walls(origin: Vector3, size: Vector2) -> void:
	var body := StaticBody3D.new()
	body.name = "EdgeWalls"
	add_child(body)
	var top: float = info.max_height + 600.0
	var t := 2.0
	var cx := origin.x + size.x * 0.5
	var cz := origin.z + size.y * 0.5
	var walls := [
		[Vector3(origin.x + edge_margin - t, top * 0.5, cz), Vector3(t, top, size.y)],
		[Vector3(origin.x + size.x - edge_margin + t, top * 0.5, cz), Vector3(t, top, size.y)],
		[Vector3(cx, top * 0.5, origin.z + edge_margin - t), Vector3(size.x, top, t)],
		[Vector3(cx, top * 0.5, origin.z + size.y - edge_margin + t), Vector3(size.x, top, t)],
	]
	for w in walls:
		var cs := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = w[1]
		cs.shape = box
		cs.position = w[0] - Vector3(0, 300.0, 0)
		body.add_child(cs)


## Finds the big landmarks along the middle of the map from the heights alone:
## the plateau top, the foot of the escarpment, the valley floor, Taylor's crest.
func _find_survey_points(origin: Vector3, size: Vector2) -> void:
	var z := origin.z + size.y * 0.5
	var step := 20.0
	var xs: Array[float] = []
	var hs: Array[float] = []
	var x := origin.x + 50.0
	while x < origin.x + size.x - 50.0:
		xs.append(x)
		hs.append(player.ground_height(Vector3(x, 0, z)))
		x += step
	if xs.is_empty():
		survey_points = [{"name": "Center", "xz": Vector2(0, 0), "facing": 90.0}]
		return

	var n := xs.size()
	var west_end := int(n * 0.35)
	var east_start := int(n * 0.55)
	# Plateau: highest point in the west third. Escarpment foot: steepest drop east of it.
	var top_i := _argmax(hs, 0, west_end)
	var valley_i := _argmin(hs, west_end, east_start + int(n * 0.2))
	# Plateau: halfway between the west edge and the escarpment brink (last point near the top).
	var relief := hs[top_i] - hs[valley_i]
	var brink_i := top_i
	while brink_i < valley_i and hs[brink_i + 1] > hs[top_i] - 0.1 * relief:
		brink_i += 1
	var plateau_i := brink_i / 2
	# Escarpment foot: first point east of the plateau that has dropped 80% of the way to the valley.
	var foot_level := hs[top_i] - 0.8 * relief
	var foot_i := brink_i
	while foot_i < valley_i and hs[foot_i] > foot_level:
		foot_i += 1
	var crest_i := _argmax(hs, east_start, n)

	# Facing: rotation_degrees.y = -90 looks toward +X (east), 90 toward -X (west).
	survey_points = [
		{"name": "Lookout plateau top", "xz": Vector2(xs[plateau_i], z), "facing": -90.0},
		{"name": "Escarpment foot", "xz": Vector2(xs[foot_i], z), "facing": -90.0},
		{"name": "Valley floor", "xz": Vector2(xs[valley_i], z), "facing": 90.0},  # looking back at Lookout
		{"name": "Taylor's Ridge crest", "xz": Vector2(xs[crest_i], z), "facing": 90.0},
	]


func _argmax(a: Array[float], from: int, to: int) -> int:
	var bi := from
	for i in range(from, mini(to, a.size())):
		if a[i] > a[bi]:
			bi = i
	return bi


func _argmin(a: Array[float], from: int, to: int) -> int:
	var bi := from
	for i in range(from, mini(to, a.size())):
		if a[i] < a[bi]:
			bi = i
	return bi

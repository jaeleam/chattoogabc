extends Node3D
## Wires a map together at runtime: playable edge and walls, survey points,
## place names, map layers (water, markers), and F2 to switch to the comparison map.

@export var map_name := MapConfig.DEFAULT_MAP  ## folder under res://terrain/
@export_file("*.tscn") var switch_scene := ""  ## map F2 switches to (same survey point)
@export var edge_margin := 4.0  ## meters kept clear of the terrain edge

var info: Dictionary
var places := Places.new()
var bounds_polygon := PackedVector2Array()  ## playable edge from map-data (empty = whole map)
var survey_points: Array[Dictionary] = []
var _survey_index := 0
var actions: PlayerActions
var inventory: InventoryUI
var _save_t := 0.0
var _dead := false
var start := StartArea.new()
var _pickups: Pickups

@onready var terrain: Terrain3D = $Terrain3D
@onready var player: TestWalker = $Player
@onready var hud = $HUD


func _ready() -> void:
	GS.use_map_save(map_name)
	info = MapConfig.load_info(map_name)
	places.load_map(map_name)
	var origin := MapConfig.world_origin(info)
	var size := MapConfig.world_size(info)

	bounds_polygon = _load_bounds()
	terrain.collision_target = player  # build collision around the player (Jolt)
	player.terrain = terrain
	player.bounds = Rect2(origin.x + edge_margin, origin.z + edge_margin,
		size.x - edge_margin * 2.0, size.y - edge_margin * 2.0)
	player.bounds_polygon = bounds_polygon
	hud.player = player
	hud.info = info
	hud.places = places
	hud.can_switch = switch_scene != ""
	if bounds_polygon.is_empty():
		_add_edge_walls(origin, size)
	else:
		_add_polygon_walls(bounds_polygon)
	_find_survey_points(origin, size)
	var layers := MapLayers.new()
	layers.name = "MapLayers"
	layers.terrain = terrain
	add_child(layers)
	hud.layers = layers
	var minimap := Minimap.new()
	minimap.name = "Minimap"
	hud.add_child(minimap)
	minimap.setup(map_name, player)

	await get_tree().process_frame  # let Terrain3D load its regions
	layers.build(MapConfig.map_dir(map_name) + "/layers", places)
	# Map v3: the beach act's settlements (grey boxes on their flattened pads), the wreck and the raid route.
	var st := Settlements.new()
	st.name = "Settlements"
	add_child(st)
	if st.setup(map_name, terrain, layers):
		var pts := st.survey_points()
		pts.append_array(survey_points)
		survey_points = pts
	else:
		st.queue_free()
	_setup_play()
	var save := GS.load_game() if GS.has_save() and not _test_run() else {}
	if save.has("pos") and save.pos != Vector3.ZERO:
		player.place_at(Vector2(save.pos.x, save.pos.z), rad_to_deg(float(save.get("yaw", 0.0))))
		actions.rebuild_camp()
		GS.say("Welcome back. (F10 starts a new game)")
	elif start.has_start() and not _test_run():
		_go_to_start()
	else:
		_go_to_survey(clampi(MapConfig.survey_index, 0, survey_points.size() - 1))
	_maybe_screenshots()


func _go_to_start() -> void:
	player.place_at(Vector2(start.spawn.x, start.spawn.z), start.spawn_facing)
	GS.say(String(start.data.get("arrival_text", "The Great Beech. Beech Spring is just west, under the bluff.")),
		Color(0.95, 0.85, 0.5))


func _test_run() -> bool:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--screenshots") or a.begins_with("--views"):
			return true
	return false


## The survival layer: collision for trees and boulders, loose sticks and stones, the player's
## hands, animals, the inventory screen and the survival HUD.
func _setup_play() -> void:
	# Survey labels (the floating "Great Beech" Joe saw by the start) stay off in play; M shows them.
	var mk := get_node_or_null("MapLayers/Markers") as Node3D
	if mk:
		mk.visible = false
	var col := ScatterCollision.new()
	col.name = "ScatterCollision"
	add_child(col)
	col.setup(map_name, player)
	var pk := Pickups.new()
	pk.name = "Pickups"
	add_child(pk)
	pk.setup(map_name, player, terrain)
	_pickups = pk
	start.load_map(map_name)
	start.spawn_pickups(pk)
	start.spawn_metals(map_name, pk)
	hud.start = start
	var gr := Grass.new()
	gr.name = "Grass"
	add_child(gr)
	gr.setup(map_name, player, terrain, pk)
	actions = PlayerActions.new()
	actions.name = "PlayerActions"
	add_child(actions)
	actions.setup(player, places, pk, bounds_polygon)
	actions.grass = gr
	var ga := Gather.new()
	ga.name = "Gather"
	add_child(ga)
	ga.setup(map_name, player, terrain, col, gr, start)
	actions.gather = ga
	GS.dropped.connect(pk.drop_at_feet)
	GS.near_station = actions.near_lit_fire
	var an := Animals.new()
	an.name = "Animals"
	add_child(an)
	an.setup(map_name, player, terrain, bounds_polygon)
	an.start = start
	an.places = places
	an.actions = actions
	actions.hunt = an
	hud.animals = an
	var sh := SurvivalHUD.new()
	sh.name = "SurvivalHUD"
	sh.actions = actions
	actions._hud = sh
	# Map v3 prep: regions (thresholds on the HUD, act and cold), swimming against the map's water.
	var rg := Regions.new()
	rg.name = "Regions"
	add_child(rg)
	rg.setup(map_name, player, places)
	rg.settlements = get_node_or_null("Settlements") as Settlements
	var an_node := get_node_or_null("Animals")
	if an_node:
		an_node.regions_ref = rg
	rg.entered.connect(sh.region_banner)
	rg.cold_warning.connect(sh.cold_warning)
	places.ground_at = player.ground_height
	player.water_y = places.water_surface
	hud.add_child(sh)
	actions.sleep_started.connect(sh.sleep_fade)
	inventory = InventoryUI.new()
	inventory.name = "Inventory"
	hud.add_child(inventory)
	var icons := Icons.new()
	icons.name = "Icons"
	add_child(icons)
	icons.render_all.call_deferred()


func _process(delta: float) -> void:
	if not actions:
		return
	var p := player.global_position
	GS.tick(delta, actions.shelter_warmth(p), player.ground_height(p))
	var wf: Array = actions.warmth_at(p)
	GS.tick_cold(delta, float(wf[0]), GS.region_cold, bool(wf[1]))
	_save_t += delta
	if _save_t > 120.0 and not _test_run():   # autosave every two minutes
		_save_t = 0.0
		GS.save_game(p, player.rotation.y)
	if GS.health <= 0.0 and not _dead:
		_die()


func _die() -> void:
	_dead = true
	GS.say("You collapse...", Color(1, 0.4, 0.3))
	await get_tree().create_timer(2.0).timeout
	GS.health = 60.0
	GS.stamina = GS.MAX_STAMINA
	GS.thirst = maxf(GS.thirst, 50.0)
	if GS.bed.size() == 3:
		player.place_at(Vector2(GS.bed[0], GS.bed[2]), rad_to_deg(player.rotation.y))
		GS.say("You wake at your bedroll.")
	elif has_node("Regions") and (get_node("Regions") as Regions).start_of(GS.act) != Vector3.INF:
		# Map v3: each act has its own start point; you wake at the one for the act you're in.
		var st := (get_node("Regions") as Regions).start_of(GS.act)
		player.place_at(Vector2(st.x, st.z), rad_to_deg(player.rotation.y))
		GS.say("You wake where this part of the journey began.")
	elif start.has_start():
		_go_to_start()
	else:
		_go_to_survey(0)
		GS.say("You wake. (Sleep on a bedroll to wake there instead.)")
	_dead = false


## Test hooks:
##   -- --screenshots=DIR   a picture at every survey point + aerials + edge test, then quit
##   -- --views=DIR;x,height,z,yaw,pitch;...   pictures from given spots (height above ground), then quit
func _maybe_screenshots() -> void:
	var dir := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--screenshots="):
			dir = a.get_slice("=", 1)
		elif a.begins_with("--views="):
			await _views(a.trim_prefix("--views="))
			return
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
	# Two aerial views over the valley: water and markers.
	for shot in [[Vector3(6800, 0, 3400), 120.0, -30.0, 90.0], [Vector3(3600, 0, 1300), 220.0, -25.0, 90.0]]:
		player.hovering = true
		player.place_at(Vector2(shot[0].x, shot[0].z), shot[3])
		player.global_position.y += shot[1]
		player.head.rotation_degrees.x = shot[2]
		player.set_physics_process(false)
		for f in 30:
			await get_tree().process_frame
		if OS.get_environment("PICKUP_TEST") != "":
			var pk := get_node("Pickups")
			var near := 0
			var nearest := 1e9
			for b in pk.find_children("*", "StaticBody3D", true, false):
				var d: float = (b as Node3D).global_position.distance_to(player.global_position)
				nearest = minf(nearest, d)
				if d < 30.0:
					near += 1
			actions._update_prompt()
			print("pickup test: %d pickups within 30 m, nearest %.1f m, prompt '%s', stones before %d" % [near, nearest, actions.prompt, GS.count("stone")])
			actions._interact()
			print("pickup test: stones after %d" % GS.count("stone"))
		var sh := hud.get_node_or_null("SurvivalHUD") as Control
		if sh:
			print("views: survival HUD visible=%s rect=%s in_tree=%s" % [sh.is_visible_in_tree(), sh.get_global_rect(), sh.is_inside_tree()])
		get_viewport().get_texture().get_image().save_png("%s/%s_aerial_%d.png" % [dir, map_name, int(shot[0].x)])
	# Edge test: walk north into the boundary for 8 s and report where the walker stops.
	if not bounds_polygon.is_empty():
		player.set_physics_process(true)
		player.hovering = false
		player.head.rotation_degrees.x = 0.0
		player.place_at(Vector2(6000.0, 530.0), 0.0)  # facing north (-Z)
		Input.action_press("move_forward")
		for f in 480:
			await get_tree().physics_frame
		Input.action_release("move_forward")
		print("edge test: walked north from z=530, stopped at z=%.1f (edge at z=500)" % player.global_position.z)
	get_tree().quit()


func _views(spec: String) -> void:
	var parts := spec.split(";")
	var dir := parts[0]
	DirAccess.make_dir_recursive_absolute(dir)
	player.set_physics_process(false)
	for i in range(1, parts.size()):
		var v := parts[i].split(",")
		player.place_at(Vector2(float(v[0]), float(v[2])), float(v[3]))
		player.global_position.y = player.ground_height(player.global_position) + float(v[1])
		player.head.rotation_degrees.x = float(v[4])
		if v.size() > 5:   # optional 6th value: an item to hold, to check the hand
			if v[5] == "none":
				GS.slots[0] = {}
			else:
				GS.slots[0] = {"id": v[5], "n": 1}
			GS.set_active(0)
			GS.changed.emit()
			Engine.time_scale = 1.0
		if v.size() > 6:   # optional 7th value: freeze mid-move, this many seconds in (or "block")
			await get_tree().process_frame
			if v[6] == "block":
				actions.vm.blocking = true
				actions.vm.tick(1.0)
			else:
				actions.vm.press()
				actions.vm.release()
				Engine.time_scale = 0.0
				actions.vm.tick(float(v[6]))
		if OS.get_environment("TP_TEST") != "" and i == 2:
			for si in GS.NSLOTS:
				if not GS.slots[si].is_empty() and Items.get_item(GS.slots[si].id).get("type") == "wear":
					GS.toggle_wear(si)
			player.toggle_third_person()
		if OS.get_environment("UI_TEST") != "" and i == 1:
			GS.health = 72.0
			GS.thirst = 48.0
			GS.body_heat = 61.0
			GS.picked_up("chert", 3)
		if OS.get_environment("INV_TEST") != "" and i == maxi(1, int(OS.get_environment("INV_TEST"))):
			for si in GS.NSLOTS:
				if not GS.slots[si].is_empty() and Items.get_item(GS.slots[si].id).get("type") == "wear":
					GS.toggle_wear(si)
			inventory.toggle()
		for f in int(OS.get_environment("VIEW_FRAMES")) if OS.get_environment("VIEW_FRAMES") != "" else 40:
			await get_tree().process_frame
		if OS.get_environment("UI_TEST") != "" and i == 1:
			GS.item_picked.emit("throwing_spear", 2)   # the plaque, just before the shot
			for f in 3:
				await get_tree().process_frame
		if OS.get_environment("ANIMAL_TEST") != "" and i == 1:
			var an := get_node("Animals") as Animals
			var fwd := -player.global_transform.basis.z
			an.spawn_test(OS.get_environment("ANIMAL_TEST"), Vector2(player.global_position.x + fwd.x * 9.0, player.global_position.z + fwd.z * 9.0))
			if OS.get_environment("FREEZE") != "":
				Engine.time_scale = 0.02
			for f in 3:
				await get_tree().process_frame
		if OS.get_environment("PICKUP_TEST") != "":
			var pk := get_node("Pickups")
			var near := 0
			var nearest := 1e9
			for b in pk.find_children("*", "StaticBody3D", true, false):
				var d: float = (b as Node3D).global_position.distance_to(player.global_position)
				nearest = minf(nearest, d)
				if d < 30.0:
					near += 1
			actions._update_prompt()
			print("pickup test: %d pickups within 30 m, nearest %.1f m, prompt '%s', stones before %d" % [near, nearest, actions.prompt, GS.count("stone")])
			actions._interact()
			print("pickup test: stones after %d" % GS.count("stone"))
		var sh := hud.get_node_or_null("SurvivalHUD") as Control
		if sh:
			print("views: survival HUD visible=%s rect=%s in_tree=%s" % [sh.is_visible_in_tree(), sh.get_global_rect(), sh.is_inside_tree()])
		get_viewport().get_texture().get_image().save_png("%s/%s_view_%d.png" % [dir, map_name, i])
	get_tree().quit()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F10:
		GS.delete_save()
		GS.new_game()
		actions.rebuild_camp()
		_pickups.clear_fixed()
		start.spawn_pickups(_pickups)
		start.spawn_metals(map_name, _pickups)
		if start.has_start():
			_go_to_start()
		else:
			_go_to_survey(0)
		GS.say("New game")
		return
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


func _load_bounds() -> PackedVector2Array:
	var path := MapConfig.map_dir(map_name) + "/layers/chattooga_bounds.json"
	var poly := PackedVector2Array()
	if FileAccess.file_exists(path):
		var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
		for pt in d.get("playable_polygon_xz", []):
			poly.append(Vector2(pt[0], pt[1]))
	return poly


## Invisible walls standing on the playable edge, one box per polygon segment.
func _add_polygon_walls(poly: PackedVector2Array) -> void:
	var body := StaticBody3D.new()
	body.name = "EdgeWalls"
	add_child(body)
	var bottom: float = info.min_height - 50.0
	var top: float = info.max_height + 600.0
	for i in poly.size():
		var a := poly[i]
		var b := poly[(i + 1) % poly.size()]
		var seg := b - a
		if seg.length() < 0.01:
			continue
		var cs := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(seg.length() + 2.0, top - bottom, 1.0)
		cs.shape = box
		var mid := (a + b) * 0.5
		cs.position = Vector3(mid.x, (top + bottom) * 0.5, mid.y)
		cs.rotation.y = -atan2(seg.y, seg.x)
		body.add_child(cs)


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


## Survey points (F1): landmarks along the middle row found from the heights
## (plateau top, escarpment foot, valley floor, Taylor's crest), then the four ways
## up Lookout and a ridge path, from the map-data layers.
func _find_survey_points(origin: Vector3, size: Vector2) -> void:
	var z := origin.z + size.y * 0.5
	var step := 20.0
	var xs: Array[float] = []
	var hs: Array[float] = []
	var x := origin.x + 50.0
	while x < origin.x + size.x - 50.0:
		if _inside(Vector2(x, z), 60.0):
			xs.append(x)
			hs.append(player.ground_height(Vector3(x, 0, z)))
		x += step
	survey_points = []
	if xs.size() > 10:
		var n := xs.size()
		var west_end := int(n * 0.35)
		var east_start := int(n * 0.55)
		var top_i := _argmax(hs, 0, west_end)
		var valley_i := _argmin(hs, west_end, east_start + int(n * 0.2))
		# Plateau: halfway between the west edge and the escarpment brink (last point near the top).
		var relief := hs[top_i] - hs[valley_i]
		var brink_i := top_i
		while brink_i < valley_i and hs[brink_i + 1] > hs[top_i] - 0.1 * relief:
			brink_i += 1
		var plateau_i := brink_i / 2
		# Escarpment foot: first point east of the brink that has dropped 80% of the way to the valley.
		var foot_level := hs[top_i] - 0.8 * relief
		var foot_i := brink_i
		while foot_i < valley_i and hs[foot_i] > foot_level:
			foot_i += 1
		var crest_i := _argmax(hs, east_start, n)
		# Facing: rotation_degrees.y = -90 looks toward +X (east), 90 toward -X (west).
		survey_points.append({"name": "Lookout plateau top", "xz": Vector2(xs[plateau_i], z), "facing": -90.0})
		survey_points.append({"name": "Escarpment foot", "xz": Vector2(xs[foot_i], z), "facing": -90.0})
		survey_points.append({"name": "Valley floor", "xz": Vector2(xs[valley_i], z), "facing": 90.0})  # looking back at Lookout
		survey_points.append({"name": "Taylor's Ridge crest", "xz": Vector2(xs[crest_i], z), "facing": 90.0})
	for zk in [1.2, 2.95]:
		var u := _under_lookout(origin, size, zk * 1000.0)
		if not u.is_empty():
			survey_points.append({"name": "Under Lookout z=%.1f km (west)" % zk, "xz": u.xz, "facing": 90.0})
			survey_points.append({"name": "Under Lookout z=%.1f km (east)" % zk, "xz": u.xz, "facing": -90.0})
	for w in places.ways_up:
		var bottom := Vector2(w.bottom_xz[0], w.bottom_xz[1])
		var top := Vector2(w.top_xz[0], w.top_xz[1])
		survey_points.append({"name": "%s (bottom)" % w.name, "xz": bottom, "facing": _facing(top - bottom)})
	var best: Dictionary = {}
	for r in places.ridgelines:
		var mid: Array = r.points[r.points.size() / 2]
		if mid[0] > size.x * 0.35 and mid[0] < size.x * 0.8 and (best.is_empty() or r.length_m > best.length_m):
			best = r
	if not best.is_empty():
		var pts: Array = best.points
		var i := pts.size() / 2
		var a := Vector2(pts[i][0], pts[i][1])
		var b := Vector2(pts[mini(i + 1, pts.size() - 1)][0], pts[mini(i + 1, pts.size() - 1)][1])
		survey_points.append({"name": "Ridge path (%d m)" % best.length_m, "xz": a, "facing": _facing(b - a)})
	if survey_points.is_empty():
		survey_points = [{"name": "Center", "xz": Vector2(origin.x + size.x * 0.5, z), "facing": 90.0}]


## The low point of the inner valley between Lookout's foot and the first ridge, on row z.
func _under_lookout(origin: Vector3, size: Vector2, z: float) -> Dictionary:
	var step := 10.0
	var xs: Array[float] = []
	var hs: Array[float] = []
	var x := origin.x + 20.0
	while x < origin.x + size.x * 0.6:
		xs.append(x)
		hs.append(player.ground_height(Vector3(x, 0, z)))
		x += step
	if xs.size() < 20:
		return {}
	var top := _argmax(hs, 0, int(xs.size() * 0.5))
	var low := hs[top]
	for i in range(top, mini(top + 300, xs.size())):
		low = minf(low, hs[i])
	var foot := top
	while foot < xs.size() - 2 and hs[foot] > low + 25.0:
		foot += 1
	# First ridge: ground rises 15 m above the lowest point seen since the foot.
	var run_min := hs[foot]
	var min_i := foot
	for i in range(foot, xs.size()):
		if hs[i] < run_min:
			run_min = hs[i]
			min_i = i
		elif hs[i] > run_min + 15.0:
			break
	var p := Vector2(xs[min_i], z)
	if not _inside(p, 30.0):
		return {}
	return {"xz": p}


## rotation_degrees.y that makes the walker look along a map-space direction.
func _facing(dir: Vector2) -> float:
	return rad_to_deg(atan2(-dir.x, -dir.y))


func _inside(p: Vector2, margin: float = 0.0) -> bool:
	if bounds_polygon.is_empty():
		return true
	if not Geometry2D.is_point_in_polygon(p, bounds_polygon):
		return false
	if margin <= 0.0:
		return true
	for i in bounds_polygon.size():
		var c := Geometry2D.get_closest_point_to_segment(p, bounds_polygon[i], bounds_polygon[(i + 1) % bounds_polygon.size()])
		if p.distance_to(c) < margin:
			return false
	return true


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

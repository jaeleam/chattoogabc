extends CanvasLayer
## Survey readout: which map, where you are, position, elevation, speed, crossing timer.

var player: TestWalker
var info: Dictionary
var places: Places
var layers: MapLayers
var can_switch := false
var start: StartArea
var animals: Animals
var _goal := ""

var _timing := false
var _elapsed := 0.0
var _start := Vector3.ZERO
var _path := 0.0
var _last := Vector3.ZERO
var _where := ""
var _where_timer := 0.0

@onready var label: Label = $Panel/Label


func _ready() -> void:
	# The debug readout sits behind F3 (the UI direction: HUD small and at the edges). DEBUG_HUD=1 shows it.
	$Panel.visible = OS.get_environment("DEBUG_HUD") != ""


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F3:
		$Panel.visible = not $Panel.visible
		get_viewport().set_input_as_handled()
		return
	if event.is_action_pressed("toggle_timer") and player:
		_timing = not _timing
		if _timing:
			_elapsed = 0.0
			_path = 0.0
			_start = player.global_position
			_last = _start


func _process(delta: float) -> void:
	if not player:
		return
	var p := player.global_position
	if _timing:
		_elapsed += delta
		_path += Vector2(p.x - _last.x, p.z - _last.z).length()
	_last = p

	_where_timer -= delta
	if _where_timer <= 0.0:
		_where_timer = 0.5
		_where = _describe(p)
		_goal = start.goal_line(p) if start else ""

	var size := MapConfig.world_size(info)
	var ground := player.ground_height(p)
	var hspeed := Vector2(player.velocity.x, player.velocity.z).length()
	var lines := PackedStringArray()
	lines.append("MAP: %s%s" % [info.get("label", "?"), "   (F2 to compare)" if can_switch else ""])
	lines.append(_where)
	var west := _where.begins_with("Lookout")
	var mode := "SPRINT" if Input.is_action_pressed("sprint") and hspeed > 4.0 else ("WALK" if Input.is_action_pressed("walk_slow") else "JOG")
	if player.flying:
		mode = "FLY %.0f m/s (1/2/3)" % player.fly_speed
		hspeed = player.velocity.length()
	elif player.hovering:
		mode = "HOVER"
	lines.append("%s   %.1f m/s   ground %.0f m (≈%.0f ft real)%s" % [
		mode, hspeed, ground, MapConfig.real_elevation_m(ground, info, west) * 3.28084,
		"   %.0f m above ground" % (p.y - ground) if player.flying else ""])
	lines.append("x %.2f / %.2f km (west→east)   z %.2f / %.2f km (north→south)" % [
		p.x / 1000.0, size.x / 1000.0, p.z / 1000.0, size.y / 1000.0])
	if _goal != "":
		lines.append(_goal)
	if animals:
		lines.append(animals.debug_line())
		var nl: String = animals.nearest_line()
		if nl != "":
			lines.append(nl)
	if _timing or _elapsed > 0.0:
		var straight := Vector2(p.x - _start.x, p.z - _start.z).length()
		lines.append("%s %02d:%02d   straight %.2f km · walked %.2f km" % [
			"⏱" if _timing else "■", int(_elapsed) / 60, int(_elapsed) % 60, straight / 1000.0, _path / 1000.0])
	lines.append("Build: " + PatchLoader.label())
	lines.append("WASD jog · Ctrl walk · Shift sprint · Space · F hover · V fly · T timer · Tab map · F1 survey · M markers %s · I pack · E use · F5 3rd person · Esc" % [
		"on" if layers and layers.markers_visible() else "off"])
	label.text = "\n".join(lines)


func _describe(p: Vector3) -> String:
	if not places:
		return ""
	var parts := PackedStringArray()
	var reg := places.region_at(p)
	if not reg.is_empty():
		parts.append("%s (danger %d/5)" % [reg.name, int(reg.get("danger_1to5", 0))])
	var area := places.area_at(p)
	if area != "":
		parts.append(area)
	var way := places.nearest_line(p, places.ways_up, 25.0)
	if not way.is_empty():
		parts.append("on %s to the plateau" % places.ways_up[way.index].name)
	elif not places.nearest_line(p, places.ridgelines, 20.0).is_empty():
		parts.append("on a ridge path")
	var lm := places.nearest_landmark(p, 400.0)
	if not lm.is_empty():
		parts.append("at %s" % lm.name if lm.dist < 40.0 else "%s %.0f m %s" % [lm.name, lm.dist, lm.dir])
	var creek := places.nearest_creek(p)
	if not creek.is_empty():
		parts.append(("on " if creek.dist < 15.0 else "by ") + String(creek.name))
	var town := places.nearest_town(p)
	if not town.is_empty():
		if town.dist < 600.0:
			parts.append("where modern %s stands" % town.name)
		else:
			parts.append("%.1f km %s of modern %s" % [town.dist / 1000.0, Places.compass(-_dir_vec(p, town)), town.name])
	return " · ".join(parts)


## Vector from the town to the player (so "3 km SW of Summerville" reads right).
func _dir_vec(p: Vector3, town: Dictionary) -> Vector2:
	for t in places.towns:
		if t.name == town.name:
			return Vector2(t.xz[0] - p.x, t.xz[1] - p.z)
	return Vector2.ZERO

extends CanvasLayer
## Survey readout: position, elevation (game and real), speed, crossing timer.

var player: TestWalker
var info: Dictionary

var _timing := false
var _elapsed := 0.0
var _start := Vector3.ZERO
var _path := 0.0
var _last := Vector3.ZERO

@onready var label: Label = $Panel/Label


func _unhandled_input(event: InputEvent) -> void:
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

	var origin := MapConfig.world_origin(info)
	var size := MapConfig.world_size(info)
	var ground := player.ground_height(p)
	var hspeed := Vector2(player.velocity.x, player.velocity.z).length()
	var lines := PackedStringArray()
	lines.append("%s   %.1f m/s" % ["HOVER" if player.hovering else "WALK", hspeed])
	lines.append("x %.2f / %.2f km  (west→east)" % [(p.x - origin.x) / 1000.0, size.x / 1000.0])
	lines.append("z %.2f / %.2f km  (north→south)" % [(p.z - origin.z) / 1000.0, size.y / 1000.0])
	lines.append("ground %.0f m game · %.0f m real (%.0f ft)" % [ground, MapConfig.real_elevation_m(ground), MapConfig.real_elevation_m(ground) * 3.28084])
	if _timing or _elapsed > 0.0:
		var straight := Vector2(p.x - _start.x, p.z - _start.z).length()
		lines.append("%s %02d:%02d   straight %.2f km · walked %.2f km" % [
			"⏱" if _timing else "■", int(_elapsed) / 60, int(_elapsed) % 60, straight / 1000.0, _path / 1000.0])
	lines.append("WASD · Shift · Space · F hover · T timer · F1 survey points · Esc mouse")
	label.text = "\n".join(lines)

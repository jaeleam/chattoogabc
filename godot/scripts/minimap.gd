class_name Minimap
extends Control
## Corner map with your position and heading; Tab opens the full map.
## Image: res://terrain/<map>/minimap.png (or .webp) (built by tools/prototype/build_minimap.py),
## covering the whole map with its NW corner at the top-left.

const SMALL_WIDTH := 360.0
const MARGIN := 12.0

var player: Node3D
var _tex: Texture2D
var _world := Vector2.ONE
var _big := false


func setup(map_name: String, p: Node3D) -> void:
	player = p
	var dir := MapConfig.map_dir(map_name)
	for ext in ["png", "webp"]:   # Map v3's is WebP (kept out of LFS)
		if ResourceLoader.exists(dir + "/minimap." + ext):
			_tex = load(dir + "/minimap." + ext)
			break
	if FileAccess.file_exists(dir + "/minimap.json"):
		var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "/minimap.json"))
		_world = Vector2(d.world_w, d.world_h)
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("big_map"):
		_big = not _big
		queue_redraw()


func _process(_delta: float) -> void:
	queue_redraw()


func _map_rect() -> Rect2:
	if not _tex:
		return Rect2()
	var aspect := float(_tex.get_height()) / float(_tex.get_width())
	var vp := get_viewport_rect().size
	if _big:
		var w := minf(vp.x * 0.9, vp.y * 0.9 / aspect)
		return Rect2((vp - Vector2(w, w * aspect)) * 0.5, Vector2(w, w * aspect))
	return Rect2(Vector2(vp.x - SMALL_WIDTH - MARGIN, MARGIN + 132.0), Vector2(SMALL_WIDTH, SMALL_WIDTH * aspect))   # under the sundial


func _draw() -> void:
	if not _tex or not player:
		return
	var r := _map_rect()
	draw_rect(r.grow(3), Color(0, 0, 0, 0.6))
	draw_texture_rect(_tex, r, false, Color(1, 1, 1, 0.92))
	var p := player.global_position
	var at := r.position + Vector2(p.x / _world.x, p.z / _world.y) * r.size
	# Heading: the walker looks along its -Z; map space is X right, Z down.
	var f := -player.global_transform.basis.z
	var dir := Vector2(f.x, f.z).normalized()
	if dir.length() < 0.1:
		dir = Vector2.UP
	var s := 11.0 if _big else 8.0
	var side := dir.orthogonal()
	var pts := PackedVector2Array([at + dir * s, at - dir * s * 0.6 + side * s * 0.6, at - dir * s * 0.3, at - dir * s * 0.6 - side * s * 0.6])
	# Thrown spears waiting to be picked up (systems design: a small spear marker).
	for m in Thrown.marks:
		if is_instance_valid(m):
			var mp: Vector3 = (m as Node3D).global_position
			var ma := r.position + Vector2(mp.x / _world.x, mp.z / _world.y) * r.size
			draw_line(ma + Vector2(-4, 4), ma + Vector2(4, -4), Color.BLACK, 4.0)
			draw_line(ma + Vector2(-4, 4), ma + Vector2(4, -4), Color(1, 1, 1), 2.0)
			draw_colored_polygon(PackedVector2Array([ma + Vector2(4, -4), ma + Vector2(1, -5), ma + Vector2(5, -1)]), Color(1, 1, 1))
	draw_colored_polygon(pts, Color(1, 0.25, 0.2))
	draw_polyline(pts + PackedVector2Array([pts[0]]), Color.BLACK, 1.5)
	if _big:
		var font := ThemeDB.fallback_font
		draw_string(font, r.position + Vector2(8, r.size.y - 10),
			"Tab closes · white line = playable edge · yellow = ways up · orange = ridge paths · (towns) are modern, for orientation",
			HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(1, 1, 1))

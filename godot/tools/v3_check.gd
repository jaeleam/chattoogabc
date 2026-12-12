extends Node
## Map v3 switch checks (Dec 12): loads the v3 scene headless and checks what the beach act relies on.
##   godot --headless --path . res://tools/v3_check.tscn
## (a scene rather than --script, so the GS autoload exists)
## - each settlement pad is flat at its level height in the built terrain (Terrain3D, bilinear like the drawn ground)
## - the region and danger read right at the wreck, the village, the camp and in the swamp
## - water: the sea at Y 0 is deep enough to swim off the beach, the blue spring is water, the village is dry
## - the start is the wreck start, on dry sand

var fails := 0


func _ready() -> void:
	_run.call_deferred()


func _ok(cond: bool, what: String) -> void:
	print(("  ok    " if cond else "  FAIL  ") + what)
	if not cond:
		fails += 1


func _run() -> void:
	var main: Node = load("res://scenes/main_v3.tscn").instantiate()
	get_tree().root.add_child(main)
	for i in 20:
		await get_tree().process_frame
	var terrain: Terrain3D = main.get_node("Terrain3D")
	var places: Places = main.places
	var st: Settlements = main.get_node("Settlements")
	var rg: Regions = main.get_node("Regions")
	print("v3_check: pads")
	for pad in st.pads:
		var c: Array = pad.center_xz
		var worst := 0.0
		for k in 9:
			# The pad's yaw turns its +X toward +Z, which is Vector2.rotated() in (x, z).
			var o := Vector2((k % 3 - 1) * 0.35 * float(pad.size_m[0]), (k / 3 - 1) * 0.35 * float(pad.size_m[1])).rotated(deg_to_rad(float(pad.yaw_deg)))
			var h := _bilinear(terrain, c[0] + o.x, c[1] + o.y)
			worst = maxf(worst, absf(h - float(pad.level_y)))
		_ok(worst < 0.05, "%s flat at %.2f m (worst %.3f m off)" % [pad.id, pad.level_y, worst])
	print("v3_check: regions and danger")
	var spots := {"wreck": [st.data.wreck.center_xz, "coast", 1], "fishing_village": [null, "coast", 1],
		"raider_camp": [null, "swamp", 3], "hostile_village_prairie": [null, "coast", 3]}
	for k in spots:
		var xz: Array = spots[k][0] if spots[k][0] != null else _pad(st, k).center_xz
		var p := Vector3(xz[0], 0, xz[1])
		var r := rg.at(p)
		_ok(String(r.get("id", "")) == spots[k][1] and rg.danger_at(p) == spots[k][2],
			"%s: region %s, danger %d" % [k, r.get("id", "?"), rg.danger_at(p)])
	var swamp_p := Vector3(4600, 0, 6200)
	_ok(String(rg.at(swamp_p).get("id", "")) == "swamp" and rg.danger_at(swamp_p) == 3, "open swamp: danger %d" % rg.danger_at(swamp_p))
	print("v3_check: water")
	places.ground_at = func(p: Vector3) -> float: return _bilinear(terrain, p.x, p.z)
	var sea_p := Vector3(st.data.wreck.center_xz[0], 0, 9400)
	_ok(is_equal_approx(places.water_surface(sea_p), 0.0) and places.water_depth(sea_p) > 1.0,
		"sea off the wreck: surface %.2f, depth %.2f m" % [places.water_surface(sea_p), places.water_depth(sea_p)])
	var spring := Vector3(3500, 0, 8550)
	_ok(places.water_surface(spring) > 5.0, "blue spring: surface %.2f" % places.water_surface(spring))
	var vil: Array = _pad(st, "fishing_village").center_xz
	_ok(places.water_surface(Vector3(vil[0], 0, vil[1])) == -INF, "fishing village is dry")
	print("v3_check: start")
	var s: Vector3 = main.start.spawn
	_ok(places.water_surface(s) == -INF and s.distance_to(Vector3(2350, s.y, 9100)) < 5.0,
		"start at (%.0f, %.1f, %.0f), dry" % [s.x, s.y, s.z])
	print("v3_check: %d failed" % fails)
	get_tree().quit(fails)


func _pad(st: Settlements, id: String) -> Dictionary:
	for p in st.pads:
		if p.id == id:
			return p
	return {}


## The terrain as it's drawn: bilinear between the 2 m vertices (Terrain3D's get_height reads the nearest one).
func _bilinear(t: Terrain3D, x: float, z: float) -> float:
	var x0 := floorf(x / 2.0) * 2.0
	var z0 := floorf(z / 2.0) * 2.0
	var fx := (x - x0) / 2.0
	var fz := (z - z0) / 2.0
	var h00: float = t.data.get_height(Vector3(x0, 0, z0))
	var h10: float = t.data.get_height(Vector3(x0 + 2, 0, z0))
	var h01: float = t.data.get_height(Vector3(x0, 0, z0 + 2))
	var h11: float = t.data.get_height(Vector3(x0 + 2, 0, z0 + 2))
	return lerpf(lerpf(h00, h10, fx), lerpf(h01, h11, fx), fz)

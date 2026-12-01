class_name Regions
extends Node
## Regions of the map (Map v3 prep, Nov 30): where you are, the act it belongs to, its danger and cold, and
## the threshold you cross into it (the name comes up on the HUD).
##
## Reads res://terrain/<map>/layers/regions.json when map data sends one for v3:
##   {"regions": [{"id", "name", "act", "danger", "cold", "poly": [[x, z], ...], "start": [x, y, z]}, ...]}
## On Map v2 (no regions file) the named areas from places.json stand in: their names come up as you cross,
## one act, no extra cold.

signal entered(region: Dictionary)

var player: Node3D
var places: Places
var _regions: Array = []
var _cur := ""
var _t := 0.0


func setup(map_name: String, p: Node3D, pl: Places) -> void:
	player = p
	places = pl
	var path := MapConfig.map_dir(map_name) + "/layers/regions.json"
	if FileAccess.file_exists(path):
		var d = JSON.parse_string(FileAccess.get_file_as_string(path))
		if typeof(d) == TYPE_DICTIONARY:
			for r in d.get("regions", []):
				var poly := PackedVector2Array()
				for q in r.get("poly", []):
					poly.append(Vector2(float(q[0]), float(q[1])))
				r["poly2"] = poly
				_regions.append(r)
	print("Regions: %d from the map%s" % [_regions.size(), "" if not _regions.is_empty() else " (using area names)"])


func has_acts() -> bool:
	return not _regions.is_empty()


## The region at a point: {id, name, act, danger, cold, start} ({} off every region).
func at(pos: Vector3) -> Dictionary:
	var p := Vector2(pos.x, pos.z)
	for r in _regions:
		if Geometry2D.is_point_in_polygon(p, r.poly2):
			return r
	if _regions.is_empty() and places:
		var nm := places.area_at(pos)
		if nm != "":
			return {"id": nm, "name": nm, "act": 0, "danger": 0, "cold": 0.0}
	return {}


func danger_at(pos: Vector3) -> int:
	return int(at(pos).get("danger", 0))


## Each act's start point (where you wake on a new game or after death before a bedroll), once reached.
func start_of(act_n: int) -> Vector3:
	for r in _regions:
		if int(r.get("act", 0)) == act_n and r.has("start"):
			var s: Array = r.start
			return Vector3(s[0], s[1], s[2])
	return Vector3.INF


func _process(delta: float) -> void:
	_t -= delta
	if _t > 0.0 or not player:
		return
	_t = 0.5
	var r := at(player.global_position)
	var id := String(r.get("id", ""))
	GS.region_cold = float(r.get("cold", 0.0))
	if id == _cur or id == "":
		return
	var first := _cur == ""
	_cur = id
	if has_acts():
		GS.act = int(r.get("act", 0))
		GS.acts[GS.act] = true
	if not first:
		entered.emit(r)

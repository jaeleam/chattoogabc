class_name Places
extends RefCounted
## "Where am I?" lookups for one map, from res://terrain/<map>/places.json and areas.bin
## (built by tools/prototype/build_places.py from the map-data layers).

const CREEK_RANGE_M := 150.0

var area_names: PackedStringArray = []
var towns: Array = []
var creeks: Array = []
var springs: Array = []
var ways_up: Array = []
var ridgelines: Array = []
var regions := {}        # id -> {name, gameplay, danger_1to5}
var landmarks: Array = []
var _regions := PackedByteArray()
var _reg_w := 0
var _reg_h := 0
const REGION_CELL := 8.0  # regions.bin: one byte per 8 m cell
var _areas := PackedByteArray()
var _area_w := 0
var _area_h := 0
var _cell := 16.0


func load_map(map_name: String) -> bool:
	var dir := MapConfig.map_dir(map_name)
	var path := dir + "/places.json"
	if not FileAccess.file_exists(path):
		push_warning("Places: %s missing" % path)
		return false
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	area_names = PackedStringArray(d.get("area_names", []))
	towns = d.get("towns", [])
	creeks = d.get("creeks", [])
	springs = d.get("springs", [])
	ways_up = d.get("ways_up", [])
	ridgelines = d.get("ridgelines", [])
	_cell = d.get("area_cell_m", 16.0)
	var size: Array = d.get("area_size", [0, 0])
	_area_w = int(size[0])
	_area_h = int(size[1])
	if FileAccess.file_exists(dir + "/areas.bin"):
		_areas = FileAccess.get_file_as_bytes(dir + "/areas.bin")
	var poi_path := dir + "/layers/chattooga_poi.json"
	if FileAccess.file_exists(poi_path):
		var poi: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(poi_path))
		for r in poi.get("regions", []):
			regions[int(r.id)] = r
		landmarks = poi.get("landmarks", [])
	if FileAccess.file_exists(dir + "/regions.bin"):
		_regions = FileAccess.get_file_as_bytes(dir + "/regions.bin")
		var world := MapConfig.world_size(MapConfig.load_info(map_name))
		_reg_w = int(ceil((world.x + 2.0) / REGION_CELL))
		_reg_h = _regions.size() / maxi(_reg_w, 1)
	return true


## The map-data gameplay region here: {name, gameplay, danger_1to5} or {}.
func region_at(pos: Vector3) -> Dictionary:
	if _regions.is_empty() or _reg_w == 0:
		return {}
	var cx := clampi(int(pos.x / REGION_CELL), 0, _reg_w - 1)
	var cz := clampi(int(pos.z / REGION_CELL), 0, _reg_h - 1)
	return regions.get(int(_regions[cz * _reg_w + cx]), {})


## Nearest landmark within max_dist: {name, dist, dir} or {}.
func nearest_landmark(pos: Vector3, max_dist: float) -> Dictionary:
	var best := {}
	var best_d := max_dist
	for l in landmarks:
		var d := Vector2(pos.x, pos.z).distance_to(Vector2(l.pos_xyz[0], l.pos_xyz[2]))
		if d < best_d:
			best_d = d
			best = {"name": l.name, "dist": d, "dir": compass(Vector2(l.pos_xyz[0] - pos.x, l.pos_xyz[2] - pos.z))}
	return best


func area_at(pos: Vector3) -> String:
	if _areas.is_empty():
		return ""
	var cx := clampi(int(pos.x / _cell), 0, _area_w - 1)
	var cz := clampi(int(pos.z / _cell), 0, _area_h - 1)
	var i := _areas[cz * _area_w + cx]
	return area_names[i] if i < area_names.size() else ""


## Nearest named creek within range: {name, dist} or {}.
func nearest_creek(pos: Vector3) -> Dictionary:
	var best := {}
	var best_d := CREEK_RANGE_M
	var p := Vector2(pos.x, pos.z)
	for c in creeks:
		var pts: Array = c.points
		for i in range(0, pts.size() - 1):
			var a := Vector2(pts[i][0], pts[i][1])
			var b := Vector2(pts[i + 1][0], pts[i + 1][1])
			var d := p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b))
			if d < best_d:
				best_d = d
				best = {"name": c.name, "dist": d}
	return best


## Distance from pos to the nearest polyline in `lines` (each with .points [[x, z], ...]),
## returning {index, dist} within max_dist, or {}.
func nearest_line(pos: Vector3, lines: Array, max_dist: float) -> Dictionary:
	var best := {}
	var best_d := max_dist
	var p := Vector2(pos.x, pos.z)
	for li in lines.size():
		var pts: Array = lines[li].points
		for i in range(0, pts.size() - 1):
			var c := Geometry2D.get_closest_point_to_segment(p, Vector2(pts[i][0], pts[i][1]), Vector2(pts[i + 1][0], pts[i + 1][1]))
			var d := p.distance_to(c)
			if d < best_d:
				best_d = d
				best = {"index": li, "dist": d}
	return best


## Nearest modern town: {name, dist, dir} with dir as a map compass point (map north = up).
func nearest_town(pos: Vector3) -> Dictionary:
	var best := {}
	var best_d := INF
	var p := Vector2(pos.x, pos.z)
	for t in towns:
		var tp := Vector2(t.xz[0], t.xz[1])
		var d := p.distance_to(tp)
		if d < best_d:
			best_d = d
			best = {"name": t.name, "dist": d, "dir": compass(tp - p)}
	return best


## 8-point compass for a vector in map space (+X east, +Z south).
static func compass(v: Vector2) -> String:
	if v.length() < 1.0:
		return ""
	var ang := fposmod(rad_to_deg(atan2(v.x, -v.y)), 360.0)  # 0 = north, clockwise
	return ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][int(round(ang / 45.0)) % 8]

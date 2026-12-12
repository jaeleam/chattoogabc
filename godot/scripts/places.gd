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
var _depth := {}           # 2 m cell index (z * width + x) -> water depth in metres (map data, Map v2)
var _depth_w := 5759       # the map's width in 2 m cells (Map v2: 5759)
var _surf := PackedByteArray()   # Map v3: water surface per 4 m cell, int16 cm (-32768 = dry)
var _surf_w := 0
var _surf_h := 0
const SURF_CELL := 4.0
var _streams: Array = []   # all 113: {half_width, points: [[x, y, z], ...]}
var _swamps: Array = []    # {poly: PackedVector2Array, y}
var _springs: Array = []   # Vector3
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
	var info := MapConfig.load_info(map_name)
	_depth_w = int(info.width_px)
	# Map v3: the water surface itself (sea at 0, pools, the river), from map data's surface EXR at 4 m.
	if FileAccess.file_exists(dir + "/water_surface_4m.i16"):
		_surf = FileAccess.get_file_as_bytes(dir + "/water_surface_4m.i16")
		_surf_w = int(ceil(float(int(info.width_px)) / 2.0))
		_surf_h = _surf.size() / 2 / maxi(_surf_w, 1)
	# Map data's water depth (Dec 1, built from the final terrain): depth per 2 m cell where there's water.
	elif FileAccess.file_exists(dir + "/water_cells.bin"):
		var raw := FileAccess.get_file_as_bytes(dir + "/water_cells.bin")
		for o in range(0, raw.size(), 8):
			_depth[raw.decode_s32(o)] = raw.decode_float(o + 4)
	var st_path := dir + "/layers/chattooga_streams.json"
	if FileAccess.file_exists(st_path):
		for st in JSON.parse_string(FileAccess.get_file_as_string(st_path)).streams:
			_streams.append({"half": float(st.width_m) * 0.5, "points": st.points_xyz})
	var sw_path := dir + "/layers/chattooga_swamps.json"
	if FileAccess.file_exists(sw_path):
		for sw in JSON.parse_string(FileAccess.get_file_as_string(sw_path)).swamps:
			var poly := PackedVector2Array()
			for pt in sw.outline_xz:
				poly.append(Vector2(pt[0], pt[1]))
			_swamps.append({"poly": poly, "y": float(sw.water_y)})
	var fa_path := dir + "/layers/chattooga_fauna.json"
	if FileAccess.file_exists(fa_path):
		for f in JSON.parse_string(FileAccess.get_file_as_string(fa_path)).features:
			if f.type == "spring":
				_springs.append(Vector3(f.pos_xyz[0], f.pos_xyz[1], f.pos_xyz[2]))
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


## Water you can drink from or fill a gourd at, within reach: "" or what it is.
func water_at(pos: Vector3, reach: float = 3.0) -> String:
	var p := Vector2(pos.x, pos.z)
	for sp in _springs:
		if p.distance_to(Vector2(sp.x, sp.z)) < 6.0 and absf(pos.y - sp.y) < 4.0:
			return "the spring"
	for sw in _swamps:
		if absf(pos.y - sw.y) < 3.0 and Geometry2D.is_point_in_polygon(p, sw.poly):
			return "the swamp"
	for st in _streams:
		var pts: Array = st.points
		var lim: float = st.half + reach
		for i in range(0, pts.size() - 1):
			var a := Vector2(pts[i][0], pts[i][2])
			if absf(a.x - p.x) > 60.0 or absf(a.y - p.y) > 60.0:
				continue
			var b := Vector2(pts[i + 1][0], pts[i + 1][2])
			if p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b)) < lim and absf(pos.y - float(pts[i][1])) < 3.5:
				return "the water"
	return ""


## Water depth at a point from map data's depth raster (0 where dry); -1 when the map has no raster.
func water_depth(pos: Vector3) -> float:
	if not _surf.is_empty():
		var sy := _surface_4m(pos)
		if sy == -INF or ground_at == null or not ground_at.is_valid():
			return 0.0
		return maxf(sy - float(ground_at.call(pos)), 0.0)
	if _depth.is_empty():
		return -1.0
	var cx := int(pos.x / 2.0)
	var cz := int(pos.z / 2.0)
	return float(_depth.get(cz * _depth_w + cx, 0.0))


## Map v3: the water surface in this 4 m cell, or -INF where it's dry.
func _surface_4m(pos: Vector3) -> float:
	var cx := int(pos.x / SURF_CELL)
	var cz := int(pos.z / SURF_CELL)
	if cx < 0 or cz < 0 or cx >= _surf_w or cz >= _surf_h:
		return -INF
	var v := _surf.decode_s16((cz * _surf_w + cx) * 2)
	return -INF if v == -32768 else float(v) / 100.0


## The water surface height under a point, or -INF where there's none. With map data's depth raster it's the
## ground plus the depth there (the raster agrees with the carved terrain); without one, the springs, swamps
## and stream lines stand in.
func water_surface(pos: Vector3) -> float:
	if not _surf.is_empty():
		var sy := _surface_4m(pos)
		if sy == -INF or ground_at == null or not ground_at.is_valid():
			return sy
		return sy if sy > float(ground_at.call(pos)) else -INF
	var dep := water_depth(pos)
	if dep >= 0.0:
		return -INF if dep <= 0.0 or ground_at == null or not ground_at.is_valid() else float(ground_at.call(pos)) + dep
	return _water_surface_lines(pos)


var ground_at: Callable          # set by main: the terrain height at a point


func _water_surface_lines(pos: Vector3) -> float:
	var p := Vector2(pos.x, pos.z)
	for sp in _springs:
		if p.distance_to(Vector2(sp.x, sp.z)) < 6.0 and absf(pos.y - sp.y) < 4.0:
			return sp.y
	for sw in _swamps:
		if absf(pos.y - sw.y) < 4.0 and Geometry2D.is_point_in_polygon(p, sw.poly):
			return sw.y
	for st in _streams:
		var pts: Array = st.points
		for i in range(0, pts.size() - 1):
			var a := Vector2(pts[i][0], pts[i][2])
			if absf(a.x - p.x) > 60.0 or absf(a.y - p.y) > 60.0:
				continue
			var b := Vector2(pts[i + 1][0], pts[i + 1][2])
			if p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b)) < float(st.half) and absf(pos.y - float(pts[i][1])) < 4.0:
				return float(pts[i][1])
	return -INF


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

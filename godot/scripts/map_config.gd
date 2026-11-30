class_name MapConfig
extends RefCounted
## Shared numbers for the Chattooga Valley maps. Each map lives in its own folder,
## res://terrain/<name>/, holding data/ (Terrain3D regions), map_info.json and places.json.

const MAPS_ROOT := "res://terrain"
const DEFAULT_MAP := "v2"

## Condensing used for heightmap v1 (see map/README.md in the repo).
const HORIZONTAL_SQUEEZE := 2.9   # real distance / game distance
const VERTICAL_SQUEEZE := 2.0     # real height / game height
const REAL_BASE_ELEVATION_M := 180.5  # game height 0 = this real elevation

## Player tuning, chosen for the 20–30 minute ridge-to-ridge target.
# Joe's realistic speeds (map-data start json, Nov 30): jog is the normal pace, Ctrl walks, Shift sprints.
const WALK_SPEED := 1.4
const JOG_SPEED := 3.25
const SPRINT_SPEED := 6.0
const HOVER_SPEED := 5.0     # hover keeps the old 5 m/s for straight-line timing
const HOVER_HEIGHT := 3.0

## Carried across map switches (F2) so you land at the same survey point.
static var survey_index := 0


static func map_dir(map_name: String) -> String:
	return "%s/%s" % [MAPS_ROOT, map_name]


static func scene_path(map_name: String) -> String:
	return "res://scenes/main.tscn" if map_name == DEFAULT_MAP else "res://scenes/main_%s.tscn" % map_name


static func data_dir(map_name: String) -> String:
	return map_dir(map_name) + "/data"


static func load_info(map_name: String) -> Dictionary:
	var defaults := {
		"width_px": 4483, "height_px": 2948, "vertex_spacing": 2.0,
		"min_height": 0.0, "max_height": 218.8, "label": map_name,
	}
	var path := map_dir(map_name) + "/map_info.json"
	if not FileAccess.file_exists(path):
		push_warning("MapConfig: %s missing — run tools/build_map.gd first." % path)
		return defaults
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
	if typeof(parsed) != TYPE_DICTIONARY:
		return defaults
	defaults.merge(parsed, true)
	return defaults


## Game-world size in meters (X = west→east, Z = north→south).
static func world_size(info: Dictionary) -> Vector2:
	var sp: float = info.vertex_spacing
	return Vector2((info.width_px - 1) * sp, (info.height_px - 1) * sp)


## The terrain's north-west corner. The map-data spec puts it at the world origin,
## so pixel (row r, col c) is at X = 2c, Z = 2r and every JSON position drops straight in.
static func world_origin(_info: Dictionary) -> Vector3:
	return Vector3.ZERO


## Real elevation a game height stands for. map_info.json can carry the map's vertical
## factors ("vertical_squeeze", and "vertical_squeeze_west" for the Lookout side).
static func real_elevation_m(game_height: float, info: Dictionary = {}, lookout_side := false) -> float:
	var f: float = info.get("vertical_squeeze", VERTICAL_SQUEEZE)
	if lookout_side:
		f = info.get("vertical_squeeze_west", f)
	return REAL_BASE_ELEVATION_M + game_height * f

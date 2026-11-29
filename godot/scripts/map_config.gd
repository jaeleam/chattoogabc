class_name MapConfig
extends RefCounted
## Shared numbers for the Chattooga Valley map. The import tool writes the
## measured values to res://terrain/map_info.json; runtime code reads them here.

const INFO_PATH := "res://terrain/map_info.json"
const DATA_DIR := "res://terrain/data"

## Condensing used for heightmap v1 (see the geology handoff README).
const HORIZONTAL_SQUEEZE := 2.9   # real distance / game distance
const VERTICAL_SQUEEZE := 2.0     # real height / game height
const REAL_BASE_ELEVATION_M := 180.5  # game height 0 = this real elevation

## Player tuning, chosen for the 20–30 minute ridge-to-ridge target.
const WALK_SPEED := 5.0
const SPRINT_SPEED := 8.0
const HOVER_HEIGHT := 3.0


static func load_info() -> Dictionary:
	var defaults := {
		"width_px": 4483, "height_px": 2948, "vertex_spacing": 2.0,
		"min_height": 0.0, "max_height": 218.8,
	}
	if not FileAccess.file_exists(INFO_PATH):
		push_warning("MapConfig: %s missing — run tools/build_map.gd first." % INFO_PATH)
		return defaults
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(INFO_PATH))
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


static func real_elevation_m(game_height: float) -> float:
	return REAL_BASE_ELEVATION_M + game_height * VERTICAL_SQUEEZE

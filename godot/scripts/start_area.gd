class_name StartArea
extends Node
## map-data's starting area (start/chattooga_start.json, Joe's option A at the Great Beech):
## where a new game begins, the guaranteed starter pickups, the safe-start rule for predators,
## and the first goals shown in the readout until you reach each one.

const GOAL_REACHED := 20.0

var data := {}
var spawn := Vector3.ZERO
var spawn_facing := 90.0          # degrees, Godot yaw: 90 = facing west (-X)
var goals: Array = []


func load_map(map_name: String) -> void:
	var p := MapConfig.map_dir(map_name) + "/layers/chattooga_start.json"
	if not FileAccess.file_exists(p):
		return
	data = JSON.parse_string(FileAccess.get_file_as_string(p))
	var s: Array = data.spawn.pos_xyz
	spawn = Vector3(s[0], s[1], s[2])
	if data.spawn.has("yaw_deg"):       # Map v3: the start says which way you face
		spawn_facing = float(data.spawn.yaw_deg)
	goals = data.get("first_goals", [])


func has_start() -> bool:
	return not data.is_empty()


func spawn_pickups(pk: Pickups) -> void:
	if data.is_empty():
		return
	var sp: Dictionary = data.get("starter_pickups", {})
	var kinds := {"cobbles_hammerstone": ["stone", 1], "reeds": ["reed", 3], "sticks": ["stick", 2],
		"straight_saplings": ["sapling", 1], "saplings": ["sapling", 1], "bark_strips": ["bark_strip", 3]}
	for k in sp:
		if typeof(sp[k]) != TYPE_ARRAY:
			continue
		# Reeds, saplings and bark are gatherable nodes now (gather.gd, tier 1 spec), not pickups.
		if "reed" in String(k) or "sapling" in String(k) or "bark" in String(k):
			continue
		var kind: Array = kinds.get(k, [])
		if kind.is_empty():
			# Unknown list name: guess from the words in it.
			var kk := String(k)
			kind = ["sapling", 1] if "sapling" in kk else (["bark_strip", 3] if "bark" in kk else (["reed", 3] if "reed" in kk else (["stone", 1] if "cobble" in kk or "stone" in kk else ["stick", 2])))
		for i in (sp[k] as Array).size():
			var p: Array = sp[k][i]
			pk.add_fixed(kind[0], Vector3(p[0], p[1], p[2]), "start:%s:%d" % [k, i], kind[1])


## Sky-iron fragments and clay at map-data's metals sites, as pickups to carry for the later tiers.
func spawn_metals(map_name: String, pk: Pickups) -> void:
	var p := MapConfig.map_dir(map_name) + "/layers/chattooga_metals.json"
	if not FileAccess.file_exists(p):
		return
	var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(p))
	var frags: Array = m.get("soft_iron", {}).get("fragments", [])
	for i in frags.size():
		var f: Array = frags[i].pos_xyz
		pk.add_fixed("soft_iron", Vector3(f[0], f[1], f[2]), "iron:%d" % i, 2 if "head" in String(frags[i].get("size", "")) else 1)
	var clay: Array = m.get("clay_beds", [])
	for i in clay.size():
		var c: Array = clay[i].pos_xyz
		pk.add_fixed("clay", Vector3(c[0], c[1], c[2]), "clay:%d" % i, 5)


## Predators stay away from the spawn early on (map-data: 700 m for the first ~20 minutes).
func predators_allowed_at(pos: Vector2) -> bool:
	if data.is_empty():
		return true
	var rule: Dictionary = data.get("safe_start", {})
	if GS.play_time > float(rule.get("minutes", 20)) * 60.0:
		return true
	return pos.distance_to(Vector2(spawn.x, spawn.z)) > float(rule.get("radius_m", 700))


## The next goal not yet reached, with distance and compass direction from p, or "".
func goal_line(p: Vector3) -> String:
	for g in goals:
		var gp: Array = g.pos_xyz
		var key: String = g.name
		var d := Vector2(gp[0] - p.x, gp[2] - p.z)
		if GS.goals_done.has(key):
			continue
		if d.length() < GOAL_REACHED:
			GS.goals_done[key] = true
			GS.say("Found: %s" % key, Color(0.95, 0.85, 0.5))
			continue
		return "GOAL: %s  %.0f m %s  (%s)" % [key, d.length(), Places.compass(d), g.get("why", "")]
	return ""

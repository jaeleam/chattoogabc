class_name Gather
extends Node3D
## Tier 1 gathering (systems design's spec, spec/tier1.json → gatherables, tools):
##   * Nodes with charges: reed clumps (E), gourd vines (E), standing saplings (chop), bark on standing trees
##     (chop; white pine and hemlock give pitch once their bark is stripped), fallen logs (chop for bark, E for
##     sticks), chert quarries (hammer).
##   * Tool work: each LMB hit adds the tool's power for the node's action; a charge drops when the work is
##     reached. Partial work is kept 30 s. Wrong tool: the swing still costs stamina, and the HUD says what's
##     needed.
##   * Regrowth runs on play time and only happens when the player is 30 m+ away. Only touched things are
##     stored (GS.gather, keyed by node).
##   * Building over a node hides it; packing the piece up starts its regrow.
## Grass tufts (the grass cards) are gathered through grass.gd; loose sticks regrow through pickups.gd.

const CELL := 32.0
const RADIUS := 2
const LAYER := 4
const NEAR := 30.0                 # nothing regrows within this distance of the player

var player: TestWalker
var terrain: Terrain3D
var scatter: ScatterCollision
var grass: Grass
var _g := {}                       # gatherable id -> spec row
var _map := PackedByteArray()      # gather_8m.bin: reed bank, wet ground, sapling density
var _mw := 0
var _mh := 0
var _cells := {}
var _fixed := []                   # [type, pos, key]
var _fixed_root: Node3D
var _last := Vector2i(1 << 30, 0)
var _work := {}                    # key -> [work, last hit play time]
var _models := {}


func setup(map_name: String, p: TestWalker, t: Terrain3D, sc: ScatterCollision, gr: Grass, start: StartArea) -> void:
	player = p
	terrain = t
	scatter = sc
	grass = gr
	for row in Items.SPEC.get("gatherables", []):
		_g[row.id] = row
	var dir := MapConfig.map_dir(map_name)
	if FileAccess.file_exists(dir + "/gather_8m.bin"):
		_map = FileAccess.get_file_as_bytes(dir + "/gather_8m.bin")
		var pm: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "/player_maps.json"))
		_mw = int(pm.gather_8m[0])
		_mh = int(pm.gather_8m[1])
	# Fixed nodes: the starting area's reeds, saplings and bark spots; a gourd vine at Beech Spring; the quarries.
	if start and not start.data.is_empty():
		var sp: Dictionary = start.data.get("starter_pickups", {})
		for k in sp:
			if typeof(sp[k]) != TYPE_ARRAY:
				continue
			var kind := ""
			if "reed" in String(k):
				kind = "reed_clump"
			elif "sapling" in String(k):
				kind = "sapling_standing"
			elif "bark" in String(k):
				kind = "log_bark"
			if kind == "":
				continue
			for i in (sp[k] as Array).size():
				var q: Array = sp[k][i]
				_fixed.append([kind, Vector3(q[0], q[1], q[2]), "start:%s:%d" % [k, i]])
	# Gourd vines: map-data's 49 (cfa33d0), on wet ground near creeks, springs and swamp edges, one at Beech Spring.
	var gp := dir + "/layers/chattooga_gourds.json"
	if FileAccess.file_exists(gp):
		var gj: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(gp))
		for v in gj.get("vines", []):
			_fixed.append(["gourd_vine", Vector3(v.pos_xyz[0], v.pos_xyz[1], v.pos_xyz[2]), "gourd:%d,%d" % [int(v.pos_xyz[0]), int(v.pos_xyz[2])]])
	elif start and not start.data.is_empty():
		var spring: Array = start.data.get("spring", {}).get("pos_xyz", [])
		if spring.size() == 3:
			_fixed.append(["gourd_vine", Vector3(spring[0] + 3.0, spring[1], spring[2] + 2.0), "start:vine"])
	var res_path := dir + "/layers/chattooga_resources.json"
	if FileAccess.file_exists(res_path):
		var res: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(res_path))
		for s in res.sites:
			if String(s.type) == "chert_quarry":
				_fixed.append(["chert_quarry", Vector3(s.pos_xyz[0], s.pos_xyz[1], s.pos_xyz[2]), "quarry:%d,%d" % [int(s.pos_xyz[0]), int(s.pos_xyz[2])]])
	_fixed_root = Node3D.new()
	add_child(_fixed_root)
	for f in _fixed:
		_spawn(_fixed_root, f[0], f[1], f[2])


# --- State -----------------------------------------------------------------------------

func spec(id: String) -> Dictionary:
	return _g.get(id, {})


## Charges left on a node now, applying any regrowth that's due (only when the player is 30 m+ away,
## unless `force` — used when a node is spawned in out of sight).
func charges(key: String, id: String, at: Vector3, force := false) -> int:
	var row := spec(id)
	var full := int(row.get("charges", 1))
	if not GS.gather.has(key):
		return full
	var st: Dictionary = GS.gather[key]
	var regrow = row.get("regrow_min")
	if regrow != null and (force or at.distance_to(player.global_position) > NEAR):
		var secs := float(regrow) * 60.0
		var spent: Array = st.get("spent", [])
		if row.get("regrow", "") == "per_charge":
			var keep := []
			for t in spent:
				if GS.play_time - float(t) < secs:
					keep.append(t)
			spent = keep
		elif not spent.is_empty() and GS.play_time - float(spent.max()) >= secs:
			spent = []
		st["spent"] = spent
		if spent.is_empty():
			GS.gather.erase(key)
			return full
	return maxi(0, full - (st.get("spent", []) as Array).size())


func _spend(key: String) -> void:
	if not GS.gather.has(key):
		GS.gather[key] = {"spent": []}
	(GS.gather[key].spent as Array).append(GS.play_time)


## Building over: hide what's under the piece; packing it up later starts their regrowth.
func hide_under(at: Vector3, r: float) -> void:
	for f in _fixed:
		if Vector2(f[1].x - at.x, f[1].z - at.z).length() < r:
			var row := spec(f[0])
			GS.gather[f[2]] = {"spent": Array(range(int(row.get("charges", 1)))).map(func(_x): return INF)}
	_refresh_fixed()
	if grass:
		grass.clear_area(at, r)


func regrow_under(at: Vector3, r: float) -> void:
	for f in _fixed:
		if Vector2(f[1].x - at.x, f[1].z - at.z).length() < r and GS.gather.has(f[2]):
			var row := spec(f[0])
			GS.gather[f[2]] = {"spent": Array(range(int(row.get("charges", 1)))).map(func(_x): return GS.play_time)}


func _refresh_fixed() -> void:
	for c in _fixed_root.get_children():
		c.queue_free()
	for f in _fixed:
		_spawn(_fixed_root, f[0], f[1], f[2])


# --- Spawning ------------------------------------------------------------------------------

func _process(_d: float) -> void:
	if not player:
		return
	var p := player.global_position
	var c := Vector2i(int(p.x / CELL), int(p.z / CELL))
	if c == _last:
		return
	_last = c
	var want := {}
	for dz in range(-RADIUS, RADIUS + 1):
		for dx in range(-RADIUS, RADIUS + 1):
			want[c + Vector2i(dx, dz)] = true
	for k in _cells.keys():
		if not want.has(k):
			_cells[k].queue_free()
			_cells.erase(k)
	for k in want:
		if not _cells.has(k):
			_cells[k] = _build(k)


func _build(c: Vector2i) -> Node3D:
	var node := Node3D.new()
	add_child(node)
	if _map.is_empty() or c.x < 0 or c.y < 0:
		return node
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector2i(c.x * 92821, c.y * 68917))
	var idx := 0
	var n8 := int(CELL / 8.0)
	for r in n8:
		for col in n8:
			var mr := c.y * n8 + r
			var mc := c.x * n8 + col
			if mr >= _mh or mc >= _mw:
				continue
			var o := (mr * _mw + mc) * 3
			var bank := _map[o] > 0
			var sap := float(_map[o + 2]) / 255.0
			var x := (mc + rng.randf()) * 8.0
			var z := (mr + rng.randf()) * 8.0
			if bank and rng.randf() < 0.35:
				_spawn(node, "reed_clump", Vector3(x, 0, z), "reed:%d,%d,%d" % [c.x, c.y, idx])
			elif rng.randf() < minf(1.0, sap * 255.0 * 0.064) * 0.04:
				# map-data's sapling layer: B x 0.1 per 100 m2; one in 25 of them is a cuttable node here.
				_spawn(node, "sapling_standing", Vector3(x, 0, z), "sap:%d,%d,%d" % [c.x, c.y, idx])
			idx += 1
	return node


func _spawn(parent: Node3D, id: String, pos: Vector3, key: String) -> void:
	var h: float = terrain.data.get_height(pos) if terrain and terrain.data else pos.y
	if is_nan(h):
		return
	pos.y = h
	if GS.blocked_by_camp(pos, 0.3):
		return
	var left := charges(key, id, pos, true)
	var body := StaticBody3D.new()
	body.collision_layer = LAYER
	body.collision_mask = 0
	body.position = pos
	body.rotation.y = fposmod(pos.x * 1.7 + pos.z * 0.9, TAU)
	body.set_meta("node", id)
	body.set_meta("key", key)
	var model := _model(id, left > 0)
	if model:
		body.add_child(model)
	var cs := CollisionShape3D.new()
	var sh := CylinderShape3D.new()
	sh.radius = 0.45 if id != "chert_quarry" else 1.5
	sh.height = 2.2 if id == "sapling_standing" else 0.9
	cs.shape = sh
	cs.position.y = sh.height * 0.5
	body.add_child(cs)
	parent.add_child(body)


## The look of a node: full or spent (a spent sapling is a cut stump, a picked reed clump is low).
func _model(id: String, full: bool) -> Node3D:
	var root := Node3D.new()
	match id:
		"reed_clump":
			var m: Node3D = (load("res://assets/models/made/reed_bundle.tscn") as PackedScene).instantiate()
			m.scale = Vector3.ONE * (1.4 if full else 0.5)
			root.add_child(m)
		"gourd_vine":
			var m: Node3D = (load("res://assets/models/made/reed_bundle.tscn") as PackedScene).instantiate()
			m.scale = Vector3(1.4, 0.7, 1.4)
			root.add_child(m)
			if full:
				for k in 2:
					var gd: Node3D = PlayerActionsHelper.fit(load("res://assets/models/gear/tier1_gourd_carrier.glb"), 0.24)
					gd.position = Vector3(0.3 * (k * 2 - 1), 0.0, 0.2)
					root.add_child(gd)
		"sapling_standing":
			var path := "res://assets/models/clean/beech_young.scn" if ResourceLoader.exists("res://assets/models/clean/beech_young.scn") else "res://assets/models/plants/beech_young.glb"
			if full:
				root.add_child(PlayerActionsHelper.fit(load(path), 3.0, true))
			else:
				var stump := MeshInstance3D.new()
				var cm := CylinderMesh.new()
				cm.top_radius = 0.04
				cm.bottom_radius = 0.06
				cm.height = 0.25
				stump.mesh = cm
				var mat := StandardMaterial3D.new()
				mat.albedo_color = Color(0.55, 0.45, 0.32)
				stump.material_override = mat
				stump.position.y = 0.12
				root.add_child(stump)
		"chert_quarry":
			pass   # the quarry's own chert lies about already
		"log_bark":
			pass   # the start-area bark spots sit on fallen wood already scattered there
	return root


# --- Using ------------------------------------------------------------------------------

## What a ray hit is, as a gatherable: {"id", "key", "pos", "body"} or {}.
func identify(hit: Dictionary) -> Dictionary:
	if hit.is_empty():
		return {}
	var c: Object = hit.collider
	if c.has_meta("node"):
		return {"id": c.get_meta("node"), "key": c.get_meta("key"), "pos": (c as Node3D).global_position, "body": c}
	if scatter and c.has_meta("scatter"):
		var rec := scatter.record_for(c, int(hit.get("shape", -1)))
		if rec.is_empty():
			return {}
		if rec.kind == 0:
			var tree: String = rec.get("tree", "")
			if tree.begins_with("jp_") and not tree.contains("snag"):
				return {}
			var key: String = "tree:" + String(rec.key)
			if (tree.begins_with("white_pine") or tree.begins_with("hemlock")) and charges(key, "tree_bark", rec.pos) <= 0:
				return {"id": "conifer_pitch", "key": "pitch:" + rec.key, "pos": rec.pos, "tree": tree}
			return {"id": "tree_bark", "key": key, "pos": rec.pos, "tree": tree}
		if rec.kind == 2:
			return {"id": "log", "key": "log:" + rec.key, "pos": rec.pos}
	return {}


func prompt_for(info: Dictionary, held: String) -> String:
	if info.is_empty():
		return ""
	var id: String = info.id
	if id == "log":
		var b := charges(info.key + ":bark", "log_bark", info.pos)
		var s := charges(info.key + ":sticks", "log_sticks", info.pos)
		return "Fallen log  ·  [E] Pull sticks%s  ·  [Click] Chop bark%s" % ["" if s > 0 else " (none left)", "" if b > 0 else " (stripped)"]
	var row := spec(id)
	var left := charges(info.key, id, info.pos)
	var name := String(id).replace("_", " ").capitalize()
	match id:
		"tree_bark": name = "Bark (%s)" % String(info.get("tree", "")).get_slice("_", 0).capitalize()
		"conifer_pitch": name = "Pine pitch"
		"sapling_standing": name = "Straight sapling"
		"reed_clump": name = "Reeds"
		"gourd_vine": name = "Gourd vine"
		"chert_quarry": name = "Chert quarry"
	if left <= 0:
		return "%s: none left yet" % name
	var verb := "[E] Gather" if row.get("gather") == "hand" else "[Click] %s" % String(row.get("gather", "")).capitalize()
	return "%s (%d)  ·  %s" % [name, left, verb]


## E on a hand-gathered node. Returns true if it was one (handled), and does the hold.
func hand(info: Dictionary) -> bool:
	if info.is_empty():
		return false
	var id: String = info.id
	var key: String = info.key
	var row := spec(id)
	if id == "log":
		id = "log_sticks"
		key = info.key + ":sticks"
		row = spec(id)
	if row.get("gather") != "hand":
		return false
	if charges(key, id, info.pos) <= 0:
		GS.say("Nothing left here yet", Color(1, 0.6, 0.4))
		return true
	var from := player.global_position
	await get_tree().create_timer(float(row.get("hold_s", 0.6))).timeout
	if player.global_position.distance_to(from) > 0.6:
		return true                   # moved: cancelled
	if charges(key, id, info.pos) <= 0:
		return true
	_spend(key)
	_give(row.get("yield", {}))
	if info.has("body") and is_instance_valid(info.body) and charges(key, id, info.pos) <= 0:
		_reskin(info.body, id, false)
	return true


## LMB with the held tool at what's in front: tool power against the node's work. Returns true if it
## hit a gatherable (so the swing was a harvest).
func tool_hit(held: String, hit: Dictionary) -> bool:
	var info := identify(hit)
	if info.is_empty():
		return false
	var id: String = info.id
	var key: String = info.key
	if id == "log":
		id = "log_bark"
		key = info.key + ":bark"
	var row := spec(id)
	var action: String = row.get("gather", "")
	if action == "hand":
		return false
	var power := int(Items.tool_stats(held).get("power", {}).get(action, 0))
	if power <= 0:
		GS.say(String(Items.SPEC.get("wrong_tool_message", {}).get(action, "Wrong tool")), Color(1, 0.6, 0.4))
		return true
	if charges(key, id, info.pos) <= 0:
		GS.say("Nothing left to take here yet", Color(1, 0.6, 0.4))
		return true
	var w: Array = _work.get(key, [0, 0.0])
	if GS.play_time - float(w[1]) > float(Items.SPEC.get("regrow_rules", {}).get("partial_work_reset_s", 30)):
		w = [0, 0.0]
	w[0] = int(w[0]) + power
	w[1] = GS.play_time
	_work[key] = w
	var need := int(row.get("work", 6))
	chips.emit(info.pos)
	if int(w[0]) >= need:
		_work.erase(key)
		_spend(key)
		_give(row.get("yield", {}))
		if info.has("body") and is_instance_valid(info.body) and charges(key, id, info.pos) <= 0:
			_reskin(info.body, id, false)
	else:
		GS.say("%d / %d" % [int(w[0]), need], Color(0.85, 0.85, 0.8))
	return true


signal chips(at: Vector3)


func _give(y: Dictionary) -> void:
	for id in y:
		var n := int(y[id])
		var left := GS.add_item(id, n)
		if left > 0:
			GS.dropped.emit(id, left)
		if not GS.seen.has(id):
			GS.seen[id] = true
			GS.discovered.emit(id)
		GS.say("+%d %s" % [n, Items.item_name(id)], Color(0.8, 0.95, 0.75))


func _reskin(body: Node3D, id: String, full: bool) -> void:
	for c in body.get_children():
		if not (c is CollisionShape3D):
			c.queue_free()
	body.add_child(_model(id, full))

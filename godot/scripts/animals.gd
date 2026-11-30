class_name Animals
extends Node3D
## Animals around the player, from map-data's fauna layer: each species' zone weights and group
## size pick what turns up where (vegetation zones at 16 m), scaled to its true size. Behaviour for
## now: groups wander and graze; prey bolt from you inside ~30 m; predators just roam (no attacks yet).
## The art chat's models are rigged but have no animations yet, so they glide in their rest pose.
## Species without a model (caribou, tapir, gray wolf, black bear) are skipped.

const SPAWN_MIN := 120.0
const SPAWN_MAX := 450.0
const DESPAWN := 650.0
const MAX_GROUPS := 14
const SIZE_SCALE := {  # true size from the fauna JSON -> what we fit the model's height or length to
	"white_tailed_deer": ["h", 1.25], "elk": ["h", 1.85], "mastodon": ["h", 3.1], "flat_headed_peccary": ["h", 0.95],
	"ground_sloth": ["h", 1.6], "giant_beaver": ["l", 2.0], "dire_wolf": ["h", 1.0], "jaguar": ["h", 1.0],
	"short_faced_bear": ["h", 2.0], "wild_turkey": ["h", 1.0], "passenger_pigeon": ["l", 0.4], "gray_fox": ["h", 0.5],
	"cottontail": ["l", 0.4], "beautiful_armadillo": ["l", 1.2],
}
const SPEED := {"walk": 1.2, "run": 9.0}

var target: Node3D
var start: StartArea
var terrain: Terrain3D
var bounds: PackedVector2Array
var _species: Array = []
var _zone_names := {}          # zone id -> name
var _veg := PackedByteArray()
var _vw := 0
var _vh := 0
var _groups: Array = []        # {"node": Node3D, "members": Array}
var _scenes := {}
var _t := 0.0
var _rng := RandomNumberGenerator.new()


func setup(map_name: String, player: Node3D, t: Terrain3D, poly: PackedVector2Array) -> void:
	target = player
	terrain = t
	bounds = poly
	_rng.randomize()
	var dir := MapConfig.map_dir(map_name)
	var f: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "/layers/chattooga_fauna.json"))
	for zn in f.zone_ids:
		_zone_names[int(f.zone_ids[zn])] = zn
	for s in f.species:
		var models: Array = s.get("models", [])
		if models.is_empty() or not SIZE_SCALE.has(s.id):
			continue
		var paths := []
		for m in models:
			var p := "res://assets/models/" + String(m).trim_prefix("art/models/")
			if ResourceLoader.exists(p):
				paths.append(p)
		if paths.is_empty():
			continue
		s["paths"] = paths
		_species.append(s)
	if FileAccess.file_exists(dir + "/vegetation_16m.bin"):
		_veg = FileAccess.get_file_as_bytes(dir + "/vegetation_16m.bin")
		var world := MapConfig.world_size(MapConfig.load_info(map_name))
		_vw = int(round((world.x + 2.0) / 16.0))
		_vh = _veg.size() / maxi(_vw, 1)
	print("Animals: %d species with models" % _species.size())


func _zone_at(x: float, z: float) -> String:
	if _veg.is_empty():
		return "parkland"
	var c := clampi(int(x / 16.0), 0, _vw - 1)
	var r := clampi(int(z / 16.0), 0, _vh - 1)
	return _zone_names.get(int(_veg[r * _vw + c]), "")


func _process(delta: float) -> void:
	if not target:
		return
	_t -= delta
	if _t <= 0.0:
		_t = 2.0
		_manage()
	var pp := target.global_position
	for g in _groups:
		for a in g.members:
			_step(a, pp, delta)


func _manage() -> void:
	var pp := target.global_position
	for i in range(_groups.size() - 1, -1, -1):
		var g: Dictionary = _groups[i]
		if g.node.global_position.distance_to(pp) > DESPAWN:
			g.node.queue_free()
			_groups.remove_at(i)
	if _groups.size() >= MAX_GROUPS:
		return
	# Try a spot in a ring around the player, pick a species by that spot's zone.
	var ang := _rng.randf() * TAU
	var d := _rng.randf_range(SPAWN_MIN, SPAWN_MAX)
	var at := Vector2(pp.x + cos(ang) * d, pp.z + sin(ang) * d)
	if not bounds.is_empty() and not Geometry2D.is_point_in_polygon(at, bounds):
		return
	var zone := _zone_at(at.x, at.y)
	var calm := start != null and not start.predators_allowed_at(at)
	var pool := []
	for s in _species:
		if calm and not _is_prey(s):
			continue
		pool.append(s)
	var total := 0.0
	for s in pool:
		total += float(s.zones.get(zone, 0))
	if total <= 0.0:
		return
	var pick := _rng.randf() * total
	for s in pool:
		pick -= float(s.zones.get(zone, 0))
		if pick <= 0.0:
			_spawn_group(s, at)
			return


func _is_prey(s: Dictionary) -> bool:
	return String(s.threat).begins_with("prey") or String(s.threat).begins_with("low")


func _spawn_group(s: Dictionary, at: Vector2) -> void:
	var g := Node3D.new()
	add_child(g)
	g.global_position = Vector3(at.x, _ground(at.x, at.y), at.y)
	var lo: int = int(s.group[0])
	var hi: int = mini(int(s.group[1]), 12)   # flocks of pigeons are capped for now
	var n := _rng.randi_range(lo, hi)
	var members := []
	for i in n:
		var path: String = s.paths[_rng.randi() % s.paths.size()]
		var body := _make(s.id, path)
		var off := Vector2(_rng.randf_range(-8, 8), _rng.randf_range(-8, 8)) * sqrt(float(n))
		body.position = Vector3(at.x + off.x, 0, at.y + off.y)
		body.rotation.y = _rng.randf() * TAU
		add_child(body)
		var gait: QuadGait = null
		if s.id == "white_tailed_deer":
			# Route B pilot: the deer's legs step to the ground in code (quad_gait.gd).
			gait = QuadGait.new()
			if gait.setup(body, body.get_child(0), _ground):
				body.add_child(gait)
			else:
				gait = null
		members.append({"node": body, "id": s.id, "gait": gait != null, "prey": _is_prey(s),
			"goal": Vector3.INF, "wait": _rng.randf_range(0, 6), "flee": 0.0})
	_groups.append({"node": g, "members": members})


func _make(id: String, path: String) -> Node3D:
	if not _scenes.has(path):
		_scenes[path] = load(path)
	var inst: Node3D = (_scenes[path] as PackedScene).instantiate()
	var holder := Node3D.new()
	holder.name = id
	holder.add_child(inst)
	# Fit: the art faces +X; turn it to face Godot's forward (-Z), scale to true size, feet on y = 0.
	inst.rotation.y = PI * 0.5
	# The skinned body is drawn where its skeleton puts it, not where the unskinned mesh's bounds say:
	# on the deer that's half its height lower, which sank it into the ground (Joe). Measure it skinned.
	if not _skinned.has(path):
		_skinned[path] = _skinned_aabb(inst)
	var aabb: AABB = _skinned[path]
	aabb = Transform3D(inst.basis, Vector3.ZERO) * aabb
	var spec: Array = SIZE_SCALE[id]
	var cur := aabb.size.y if spec[0] == "h" else maxf(aabb.size.x, aabb.size.z)
	var s: float = float(spec[1]) / maxf(cur, 0.01)
	inst.scale = Vector3.ONE * s
	inst.position.y = -aabb.position.y * s
	for mi in inst.find_children("*", "MeshInstance3D", true, false):
		(mi as GeometryInstance3D).visibility_range_end = DESPAWN
	return holder


var _skinned := {}


## Bounds of the model as drawn in its rest pose: every vertex run through its skin (CPU skinning of a
## sample of the vertices), in the model root's own space.
func _skinned_aabb(model: Node3D) -> AABB:
	var out := AABB()
	var first := true
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		var sk := m.get_node_or_null(m.skeleton) as Skeleton3D
		var skin := m.skin
		var mesh_xf := _local(model, m)
		for si in m.mesh.get_surface_count():
			var arr := m.mesh.surface_get_arrays(si)
			var verts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			var bones = arr[Mesh.ARRAY_BONES]
			var weights = arr[Mesh.ARRAY_WEIGHTS]
			var per := 4 if bones != null and verts.size() > 0 and bones.size() == verts.size() * 4 else (8 if bones != null and verts.size() > 0 and bones.size() == verts.size() * 8 else 0)
			for vi in range(0, verts.size(), 9):
				var v := verts[vi]
				var p := mesh_xf * v
				if sk and skin and per > 0:
					var acc := Vector3.ZERO
					var wsum := 0.0
					for k in per:
						var w: float = weights[vi * per + k]
						if w <= 0.0:
							continue
						var bind := int(bones[vi * per + k])
						var bi := skin.get_bind_bone(bind)
						if bi < 0:
							bi = sk.find_bone(skin.get_bind_name(bind))
						if bi < 0:
							continue
						var bx := _local(model, sk) * sk.get_bone_global_pose(bi) * skin.get_bind_pose(bind)
						acc += (bx * v) * w
						wsum += w
					if wsum > 0.0:
						p = acc / wsum
				if first:
					out = AABB(p, Vector3.ZERO)
					first = false
				else:
					out = out.expand(p)
	return out


func _local(root: Node, n: Node) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = n
	while cur and cur != root:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf


func _aabb(n: Node3D) -> AABB:
	var out := AABB()
	var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		var xf := Transform3D.IDENTITY
		var cur: Node = m
		while cur and cur != n:
			if cur is Node3D:
				xf = (cur as Node3D).transform * xf
			cur = cur.get_parent()
		var a := xf * m.get_aabb()
		out = a if first else out.merge(a)
		first = false
	return out


## Spawn one group right here (test hook: --views with ANIMAL_TEST).
func spawn_test(species_id: String, at: Vector2) -> void:
	for s in _species:
		if s.id == species_id:
			_spawn_group(s, at)
			return


func _ground(x: float, z: float) -> float:
	var h: float = terrain.data.get_height(Vector3(x, 0, z)) if terrain and terrain.data else 0.0
	return 0.0 if is_nan(h) else h


func _step(a: Dictionary, pp: Vector3, delta: float) -> void:
	var n: Node3D = a.node
	var p := n.position
	var to_player := Vector2(p.x - pp.x, p.z - pp.z)
	if a.prey and to_player.length() < 30.0:
		a.flee = 4.0
	var speed := SPEED.walk
	var goal: Vector3 = a.goal
	if a.flee > 0.0:
		a.flee -= delta
		var away := to_player.normalized()
		goal = Vector3(p.x + away.x * 20.0, 0, p.z + away.y * 20.0)
		speed = SPEED.run
	elif goal == Vector3.INF:
		a.wait -= delta
		if a.wait <= 0.0:
			a.goal = Vector3(p.x + _rng.randf_range(-25, 25), 0, p.z + _rng.randf_range(-25, 25))
			a.wait = _rng.randf_range(4, 14)
		if not a.gait:
			n.position.y = _ground(p.x, p.z)
		return
	var dir := Vector2(goal.x - p.x, goal.z - p.z)
	if dir.length() < 0.5:
		a.goal = Vector3.INF
		return
	dir = dir.normalized()
	var np := Vector2(p.x, p.z) + dir * speed * delta
	if not bounds.is_empty() and not Geometry2D.is_point_in_polygon(np, bounds):
		a.goal = Vector3.INF
		return
	n.position = Vector3(np.x, n.position.y if a.gait else _ground(np.x, np.y), np.y)
	n.rotation.y = lerp_angle(n.rotation.y, atan2(-dir.x, -dir.y), clampf(delta * 4.0, 0, 1))

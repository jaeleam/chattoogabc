class_name Pickups
extends Node3D
## Loose sticks and stones lying around, plus chert at the geology chat's nodule sites. They're
## spawned in the cells around you from map-data's pickup density map, at the same spots every
## time (seeded by cell), and remembered once taken (GS.picked) so they don't come back.

const CELL := 32.0
const RADIUS := 2            # cells each way (a 160 m square)
const SCALE := 0.12          # map-data's density is a full starter supply; we lay out a fraction
const STONE_SCALE := 0.25    # stones are scarcer on the map, and you need them first: lay out more
const MAX_PER_CELL := 10
const LAYER := 4             # physics layer 3 (value 4): pickups, for the interaction ray

var target: Node3D
var terrain: Terrain3D
var keep: PackedByteArray
var _dens := PackedByteArray()
var _dw := 0
var _dh := 0
var _keep_w := 0
var _live := {}              # Vector2i -> Node3D
var _last := Vector2i(1 << 30, 0)
var _meshes := {}            # id -> [Mesh, Transform3D (fit)]
var _chert_sites := {}       # Vector2i cell -> Array of [x, y, z, n]


func setup(map_name: String, player: Node3D, t: Terrain3D) -> void:
	target = player
	terrain = t
	var dir := MapConfig.map_dir(map_name)
	if FileAccess.file_exists(dir + "/player_maps.json"):
		var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "/player_maps.json"))
		_dw = int(info.pickups_8m[0])
		_dh = int(info.pickups_8m[1])
		_dens = FileAccess.get_file_as_bytes(dir + "/pickups_8m.bin")
		_keep_w = int(info.keep_clear_4m[0])
		keep = FileAccess.get_file_as_bytes(dir + "/keep_clear_4m.bin")
	var res_path := dir + "/layers/chattooga_resources.json"
	if FileAccess.file_exists(res_path):
		var res: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(res_path))
		for s in res.sites:
			if String(s.type) in ["chert_nodule", "chert_quarry"]:
				var c := Vector2i(int(s.pos_xyz[0] / CELL), int(s.pos_xyz[2] / CELL))
				if not _chert_sites.has(c):
					_chert_sites[c] = []
				_chert_sites[c].append([s.pos_xyz[0], s.pos_xyz[1], s.pos_xyz[2], 6 if s.type == "chert_quarry" else 2])
	_load_loose(dir + "/scatter/loose_stones.bin")
	for id in ["stick", "stone", "chert", "reed", "bark_strip", "sapling", "soft_iron", "clay"]:
		_meshes[id] = _fit_mesh(id)


var _loose := PackedFloat32Array()
var _loose_cells := {}       # Vector2i -> PackedInt32Array of record indices


## The map's small rocks (from the scatter build) are real stones you can pick up.
## Picked already? Loose sticks (stored with the play time they were taken) come back after 30 minutes,
## out of sight (the player 30 m+ away); everything else stays taken.
func _taken(key: String, at: Vector3) -> bool:
	if not GS.picked.has(key):
		return false
	var v = GS.picked[key]
	if typeof(v) == TYPE_FLOAT and GS.play_time - float(v) >= 1800.0 and at.distance_to(target.global_position) > 30.0:
		GS.picked.erase(key)
		return false
	return true


## No room in the pack: the overflow lands at the player's feet as a pickup.
func drop_at_feet(id: String, n: int) -> void:
	if not _fixed_root:
		_fixed_root = Node3D.new()
		_fixed_root.name = "Fixed"
		add_child(_fixed_root)
	var p := target.global_position + Vector3(randf_range(-0.4, 0.4), 0, randf_range(-0.4, 0.4))
	if not _meshes.has(id):
		_meshes[id] = _fit_mesh(id)
	_spawn(_fixed_root, id, p, randf() * TAU, "drop:%d" % Time.get_ticks_usec(), n)
	GS.say("No room: dropped %d %s at your feet" % [n, Items.item_name(id)], Color(1, 0.75, 0.5))


func _load_loose(path: String) -> void:
	if not FileAccess.file_exists(path):
		return
	_loose = FileAccess.get_file_as_bytes(path).to_float32_array()
	for i in _loose.size() / 5:
		var c := Vector2i(int(_loose[i * 5] / CELL), int(_loose[i * 5 + 2] / CELL))
		if not _loose_cells.has(c):
			_loose_cells[c] = PackedInt32Array()
		_loose_cells[c].append(i)


## Is this 4 m cell kept clear (ways up, trails, streams, camps)? Also used for camp placement.
func kept_clear(x: float, z: float) -> bool:
	if keep.is_empty():
		return false
	var c := clampi(int(x / 4.0), 0, _keep_w - 1)
	var r := clampi(int(z / 4.0), 0, keep.size() / _keep_w - 1)
	return keep[r * _keep_w + c] != 0


func _physics_process(_d: float) -> void:
	if not target:
		return
	var p := target.global_position
	var c := Vector2i(int(p.x / CELL), int(p.z / CELL))
	if c == _last:
		return
	_last = c
	var want := {}
	for dz in range(-RADIUS, RADIUS + 1):
		for dx in range(-RADIUS, RADIUS + 1):
			want[c + Vector2i(dx, dz)] = true
	for k in _live.keys():
		if not want.has(k):
			_live[k].queue_free()
			_live.erase(k)
	for k in want:
		if not _live.has(k):
			_live[k] = _build(k)


func _build(c: Vector2i) -> Node3D:
	var node := Node3D.new()
	add_child(node)
	if c.x < 0 or c.y < 0:
		return node
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector2i(c.x * 7919, c.y * 104729))
	var sticks := 0.0
	var stones := 0.0
	if not _dens.is_empty():
		var dx := clampi(int(c.x * CELL / 8.0), 0, _dw - 1)
		var dz := clampi(int(c.y * CELL / 8.0), 0, _dh - 1)
		sticks = _dens[(dz * _dw + dx) * 2] / 10.0
		stones = _dens[(dz * _dw + dx) * 2 + 1] / 10.0
	var area := CELL * CELL / 100.0
	var n_sticks := mini(MAX_PER_CELL, _poisson(rng, sticks * area * SCALE))
	var n_stones := mini(MAX_PER_CELL, _poisson(rng, stones * area * STONE_SCALE))
	var idx := 0
	for kind in [["stick", n_sticks], ["stone", n_stones]]:
		for i in kind[1]:
			var x := c.x * CELL + rng.randf() * CELL
			var z := c.y * CELL + rng.randf() * CELL
			var key := "%d,%d,%d" % [c.x, c.y, idx]
			idx += 1
			if _taken(key, Vector3(x, 0, z)) or kept_clear(x, z) or GS.blocked_by_camp(Vector3(x, 0, z), 0.3):
				continue
			_spawn(node, kind[0], Vector3(x, 0, z), rng.randf() * TAU, key, 1)
	for i in _loose_cells.get(c, PackedInt32Array()):
		var key := "rock:%d" % i
		if not GS.picked.has(key):
			_spawn(node, "stone", Vector3(_loose[i * 5], 0, _loose[i * 5 + 2]), _loose[i * 5 + 3], key, 1, _loose[i * 5 + 4] / 0.2)
	for s in _chert_sites.get(c, []):
		var key := "chert:%d,%d" % [int(s[0]), int(s[2])]
		if not GS.picked.has(key):
			_spawn(node, "chert", Vector3(s[0], 0, s[2]), rng.randf() * TAU, key, int(s[3]))
	return node


func _spawn(parent: Node3D, id: String, pos: Vector3, yaw: float, key: String, n: int, size_mul := 1.0) -> void:
	var h: float = terrain.data.get_height(pos) if terrain and terrain.data else 0.0
	if is_nan(h):
		return
	var body := StaticBody3D.new()
	body.collision_layer = LAYER
	body.collision_mask = 0
	body.position = Vector3(pos.x, h, pos.z)
	body.rotation.y = yaw
	body.set_meta("pickup", id)
	body.set_meta("key", key)
	body.set_meta("n", n)
	var mi := MeshInstance3D.new()
	var md: Array = _meshes[id]
	mi.mesh = md[0]
	mi.transform = Transform3D(Basis.from_scale(Vector3.ONE * size_mul), Vector3.ZERO) * md[1]
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var it := Items.get_item(id)
	if it.has("tint"):
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(it.tint[0], it.tint[1], it.tint[2])
		mat.roughness = 0.8
		mat.metallic = 0.4 if id == "soft_iron" else 0.0
		mi.material_override = mat
	body.add_child(mi)
	var cs := CollisionShape3D.new()
	var sh := SphereShape3D.new()
	sh.radius = 0.35 if id in ["stick", "reed", "bark_strip"] else (0.5 if id == "sapling" else 0.25)
	cs.shape = sh
	cs.position.y = 0.9 if id == "sapling" else 0.1
	body.add_child(cs)
	parent.add_child(body)


## A pickup's mesh, fitted to its true size, resting on the ground.
func _fit_mesh(id: String) -> Array:
	var it := Items.get_item(id)
	var inst: Node3D = (load(it.model) as PackedScene).instantiate()
	var mesh: Mesh = null
	var xf := Transform3D.IDENTITY
	for mi in inst.find_children("*", "MeshInstance3D", true, false):
		mesh = (mi as MeshInstance3D).mesh
		xf = (mi as MeshInstance3D).transform
		break
	inst.free()
	var aabb := xf * mesh.get_aabb()
	var longest := maxf(aabb.size.x, maxf(aabb.size.y, aabb.size.z))
	var s: float = float(it.size) / maxf(longest, 0.001)
	if id == "stick" or id == "bark_strip":
		# A thin stick from the log model: shrink its thickness more than its length.
		var b := Basis.from_scale(Vector3(s * 0.25, s * 0.25, s))
		var fit := Transform3D(b, Vector3.ZERO) * xf
		var lo := (fit * mesh.get_aabb()).position.y
		return [mesh, Transform3D(fit.basis, fit.origin - Vector3(0, lo, 0))]
	var fit2 := Transform3D(Basis.from_scale(Vector3.ONE * s), Vector3.ZERO) * xf
	var lo2 := (fit2 * mesh.get_aabb()).position.y
	return [mesh, Transform3D(fit2.basis, fit2.origin - Vector3(0, lo2 + 0.02, 0))]


func _poisson(rng: RandomNumberGenerator, lam: float) -> int:
	if lam <= 0.0:
		return 0
	var l := exp(-lam)
	var k := 0
	var p := 1.0
	while true:
		p *= rng.randf()
		if p <= l:
			return k
		k += 1
		if k > 20:
			return k
	return k


## A fixed pickup (the starting area's guaranteed spots), kept until it's picked up.
var _fixed_root: Node3D
func add_fixed(id: String, pos: Vector3, key: String, n: int = 1) -> void:
	if GS.picked.has(key):
		return
	if not _fixed_root:
		_fixed_root = Node3D.new()
		_fixed_root.name = "Fixed"
		add_child(_fixed_root)
	_spawn(_fixed_root, id, pos, randf() * TAU, key, n)


func clear_fixed() -> void:
	if _fixed_root:
		_fixed_root.queue_free()
		_fixed_root = null

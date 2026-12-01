class_name Grass
extends Node3D
## Grass and sedge tufts near the player, from map-data's undergrowth map (R = tufts per 100 m² ÷ 0.5,
## at 4 m) and the art chat's alpha cards. Built per 32 m cell as MultiMeshes within RADIUS cells and
## dropped behind you, one cell per frame. Sedge in bottomland and marsh, grass elsewhere.
## Ferns and shrubs (the map's G channel) wait for their cards.

const CELL := 32.0
const RADIUS := 3                 # cells each way: grass to about 100 m
const DENSITY := 0.6              # share of map-data's tuft count drawn
const CARDS := {
	"grass_low_tuft": 0.30, "grass_arching": 0.60, "grass_tall_seedheads": 0.90,
	"sedge_tussock_a": 0.50, "sedge_tussock_b": 0.50,
}
const SEDGE_ZONES := [5, 6]       # bottomland thicket, marsh

var target: Node3D
var terrain: Terrain3D
var pickups: Pickups
var _map := PackedByteArray()
var _w := 0
var _h := 0
var _veg := PackedByteArray()
var _nogr := PackedByteArray()   # map-data keep-clear G at 2 m, one bit per cell: no grass (water, trails)
var _ng_w := 0
var _vw := 0
var _meshes := {}
var _cells := {}                  # Vector2i -> Node3D
var _queue: Array[Vector2i] = []
var _center := Vector2i(-9999, -9999)


func setup(map_name: String, player: Node3D, t: Terrain3D, pk: Pickups) -> void:
	target = player
	terrain = t
	pickups = pk
	var dir := MapConfig.map_dir(map_name)
	var world := MapConfig.world_size(MapConfig.load_info(map_name))
	if FileAccess.file_exists(dir + "/grass_4m.bin"):
		_map = FileAccess.get_file_as_bytes(dir + "/grass_4m.bin")
		_w = int(ceil(world.x / 4.0))   # 2879 px at 4 m
		_h = _map.size() / maxi(_w, 1)
	if FileAccess.file_exists(dir + "/no_grass_2m.bits"):
		_nogr = FileAccess.get_file_as_bytes(dir + "/no_grass_2m.bits")
		var pm: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "/player_maps.json"))
		_ng_w = int(pm.get("no_grass_2m", [0, 0])[0])
	if FileAccess.file_exists(dir + "/vegetation_16m.bin"):
		_veg = FileAccess.get_file_as_bytes(dir + "/vegetation_16m.bin")
		_vw = int(round((world.x + 2.0) / 16.0))
	var shader := load("res://shaders/grass_card.gdshader") as Shader
	for id in CARDS:
		var tex := load("res://assets/cards/%s.png" % id) as Texture2D
		if not tex:
			continue
		var mat := ShaderMaterial.new()
		mat.shader = shader
		mat.set_shader_parameter("albedo_tex", tex)
		var aspect := float(tex.get_width()) / float(tex.get_height())
		_meshes[id] = _cross_mesh(float(CARDS[id]) * aspect, float(CARDS[id]), mat)
	print("Grass: %d cards, map %d x %d" % [_meshes.size(), _w, _h])


## Three quads crossed at 60°, base at y = 0.
func _cross_mesh(w: float, h: float, mat: Material) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in 3:
		var a := PI / 3.0 * k
		var d := Vector3(cos(a), 0, sin(a)) * w * 0.5
		var n := Vector3(-sin(a), 0, cos(a))
		var p := [-d, d, d + Vector3(0, h, 0), -d + Vector3(0, h, 0)]
		var uv := [Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)]
		for i in [0, 1, 2, 0, 2, 3]:
			st.set_normal(Vector3.UP.lerp(n, 0.3).normalized())
			st.set_uv(uv[i])
			st.add_vertex(p[i])
	st.set_material(mat)
	return st.commit()


func _process(_delta: float) -> void:
	if not target or _map.is_empty() or _meshes.is_empty():
		return
	var p := target.global_position
	var c := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
	if c != _center:
		_center = c
		for k in _cells.keys():
			if absi(k.x - c.x) > RADIUS + 1 or absi(k.y - c.y) > RADIUS + 1:
				_cells[k].queue_free()
				_cells.erase(k)
		_queue.clear()
		for dz in range(-RADIUS, RADIUS + 1):
			for dx in range(-RADIUS, RADIUS + 1):
				var k := c + Vector2i(dx, dz)
				if not _cells.has(k):
					_queue.append(k)
		_queue.sort_custom(func(a, b): return (a - c).length_squared() < (b - c).length_squared())
	if not _queue.is_empty():
		_build(_queue.pop_front())


func _no_grass(x: float, z: float) -> bool:
	if _nogr.is_empty():
		return pickups != null and pickups.kept_clear(x, z)
	var i := int(z / 2.0) * _ng_w + int(x / 2.0)
	var byte := i >> 3
	return byte >= 0 and byte < _nogr.size() and (_nogr[byte] >> (7 - (i & 7))) & 1 == 1


func _build(k: Vector2i) -> void:
	var node := Node3D.new()
	add_child(node)
	_cells[k] = node
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(k) ^ 0x5eed
	var per := {}                 # card id -> Array of Transform3D
	var tufts := []               # [pos, card id, index in its MultiMesh, key]: gatherable grass
	for id in _meshes:
		per[id] = []
	var px0 := int(k.x * CELL / 4.0)
	var pz0 := int(k.y * CELL / 4.0)
	var n_side := int(CELL / 4.0)
	for r in n_side:
		for col in n_side:
			var pr := pz0 + r
			var pc := px0 + col
			if pr < 0 or pc < 0 or pr >= _h or pc >= _w:
				continue
			var lam := float(_map[pr * _w + pc]) * 0.5 / 100.0 * 16.0 * DENSITY
			var n := int(lam) + (1 if rng.randf() < lam - floorf(lam) else 0)
			if n == 0:
				continue
			var sedge := false
			if not _veg.is_empty():
				var vi := (pr / 4) * _vw + (pc / 4)
				sedge = vi < _veg.size() and int(_veg[vi]) in SEDGE_ZONES
			for i in n:
				var x := (pc + rng.randf()) * 4.0
				var z := (pr + rng.randf()) * 4.0
				if _no_grass(x, z):
					continue
				var y: float = terrain.data.get_height(Vector3(x, 0, z))
				if is_nan(y):
					continue
				var id: String
				if sedge:
					id = "sedge_tussock_a" if rng.randf() < 0.5 else "sedge_tussock_b"
				else:
					var u := rng.randf()
					id = "grass_low_tuft" if u < 0.45 else ("grass_arching" if u < 0.85 else "grass_tall_seedheads")
				if not per.has(id):
					continue
				var s := rng.randf_range(0.7, 1.3)
				var b := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s)
				var tkey := "g:%d,%d" % [int(x * 4.0), int(z * 4.0)]
				if _taken(tkey, Vector3(x, y, z)):
					continue
				per[id].append(Transform3D(b, Vector3(x, y - 0.08, z)))
				tufts.append([Vector3(x, y, z), id, per[id].size() - 1, tkey])
	var mms := {}
	for id in per:
		var xs: Array = per[id]
		if xs.is_empty():
			continue
		var mm := MultiMesh.new()
		mms[id] = mm
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = _meshes[id]
		mm.instance_count = xs.size()
		for i in xs.size():
			mm.set_instance_transform(i, xs[i])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visibility_range_end = CELL * (RADIUS + 0.5)
		mi.visibility_range_end_margin = 12.0
		mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		node.add_child(mi)
	node.set_meta("tufts", tufts)
	node.set_meta("mms", mms)



# --- Gathering grass (tier 1 spec: every grass and sedge card is a tuft; E gives 2 grass, back in 20 min) --

const REGROW_S := 20.0 * 60.0


func _taken(key: String, at: Vector3) -> bool:
	if not GS.gather.has(key):
		return false
	var t: float = (GS.gather[key].spent as Array).max()
	if GS.play_time - t >= REGROW_S and (not target or at.distance_to(target.global_position) > 30.0):
		GS.gather.erase(key)
		return false
	return true


## The nearest live tuft within `r` of a point: [cell node, tuft index] or [].
func tuft_near(p: Vector3, r: float) -> Array:
	var c := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
	var best := []
	var bd := r
	for dz in range(-1, 2):
		for dx in range(-1, 2):
			var node: Node3D = _cells.get(c + Vector2i(dx, dz))
			if not node or not node.has_meta("tufts"):
				continue
			var tufts: Array = node.get_meta("tufts")
			for i in tufts.size():
				var t: Array = tufts[i]
				if t.size() < 4:
					continue
				var d: float = Vector2(t[0].x - p.x, t[0].z - p.z).length()
				if d < bd:
					bd = d
					best = [node, i]
	return best


## Pull a tuft: hide its card and remember when (it grows back in 20 minutes, out of sight).
func take(found: Array) -> void:
	var node: Node3D = found[0]
	var t: Array = node.get_meta("tufts")[found[1]]
	var mm: MultiMesh = node.get_meta("mms").get(t[1])
	if mm:
		mm.set_instance_transform(int(t[2]), Transform3D(Basis.from_scale(Vector3.ONE * 0.001), t[0] - Vector3(0, 1, 0)))
	GS.gather[t[3]] = {"spent": [GS.play_time]}
	node.get_meta("tufts")[found[1]] = []


## A camp piece went down here: flatten the grass under it.
func clear_area(p: Vector3, r: float) -> void:
	while true:
		var f := tuft_near(p, r)
		if f.is_empty():
			return
		var node: Node3D = f[0]
		var t: Array = node.get_meta("tufts")[f[1]]
		var mm: MultiMesh = node.get_meta("mms").get(t[1])
		if mm:
			mm.set_instance_transform(int(t[2]), Transform3D(Basis.from_scale(Vector3.ONE * 0.001), t[0] - Vector3(0, 1, 0)))
		node.get_meta("tufts")[f[1]] = []

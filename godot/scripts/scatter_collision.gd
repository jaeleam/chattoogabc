class_name ScatterCollision
extends Node3D
## Collision for the scattered trees and boulders. Terrain3D's instancer draws them but has no
## collision, so this builds simple shapes in the cells around the player and frees them behind.
## Reads res://terrain/<map>/scatter/colliders.bin (from tools/prototype/build_scatter_instances.py):
## float32 records kind, x, y, z, radius, height, yaw — kind 0 tree trunk, 1 boulder, 2 log (skipped:
## you step over logs). The rock-shelter slabs get exact mesh collision so you can walk under them.

const CELL := 64.0
const RADIUS_CELLS := 1  # the player's cell and its neighbours (a 192 m square)

var target: Node3D
var _cells := {}     # Vector2i -> PackedInt32Array of record offsets
var _live := {}      # Vector2i -> StaticBody3D
var _rec := PackedFloat32Array()
var _nf := 7
var _last := Vector2i(1 << 30, 0)


func setup(map_name: String, player: Node3D) -> void:
	target = player
	var dir := MapConfig.map_dir(map_name) + "/scatter"
	if not FileAccess.file_exists(dir + "/colliders.bin"):
		return
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "/instances.json"))
	_nf = int(info.get("collider_floats", 7))
	_rec = FileAccess.get_file_as_bytes(dir + "/colliders.bin").to_float32_array()
	var tmp := {}
	for i in range(0, _rec.size(), _nf):
		if int(_rec[i]) == 2:
			continue
		var c := Vector2i(int(_rec[i + 1] / CELL), int(_rec[i + 3] / CELL))
		if not tmp.has(c):
			tmp[c] = PackedInt32Array()
		tmp[c].append(i)
	_cells = tmp
	_build_shelters(dir, info)
	print("ScatterCollision: %d colliders in %d cells" % [_rec.size() / _nf, _cells.size()])


func _physics_process(_delta: float) -> void:
	if not target:
		return
	var p := target.global_position
	var c := Vector2i(int(p.x / CELL), int(p.z / CELL))
	if c == _last:
		return
	_last = c
	var want := {}
	for dz in range(-RADIUS_CELLS, RADIUS_CELLS + 1):
		for dx in range(-RADIUS_CELLS, RADIUS_CELLS + 1):
			want[c + Vector2i(dx, dz)] = true
	for k in _live.keys():
		if not want.has(k):
			_live[k].queue_free()
			_live.erase(k)
	for k in want:
		if not _live.has(k) and _cells.has(k):
			_live[k] = _build_cell(_cells[k])


func _build_cell(offsets: PackedInt32Array) -> StaticBody3D:
	var body := StaticBody3D.new()
	for o in offsets:
		var cs := CollisionShape3D.new()
		var cyl := CylinderShape3D.new()
		cyl.radius = _rec[o + 4]
		cyl.height = maxf(_rec[o + 5], 0.5)
		cs.shape = cyl
		cs.position = Vector3(_rec[o + 1], _rec[o + 2] + cyl.height * 0.5 - 0.2, _rec[o + 3])
		body.add_child(cs)
	add_child(body)
	return body


## The rock-shelter slabs: exact collision from the mesh, so the overhang is walkable underneath.
func _build_shelters(dir: String, info: Dictionary) -> void:
	var slab_id := -1
	var glb := ""
	for m in info.meshes:
		if m.name == "shelter_slab":
			slab_id = int(m.id)
			glb = m.glb
	if slab_id < 0 or not ResourceLoader.exists(glb):
		return
	var shape: Shape3D = null
	var mesh_xf := Transform3D.IDENTITY
	var inst: Node = (load(glb) as PackedScene).instantiate()
	for mi in inst.find_children("*", "MeshInstance3D", true, false):
		shape = (mi as MeshInstance3D).mesh.create_trimesh_shape()
		mesh_xf = (mi as MeshInstance3D).transform
		break
	inst.free()
	if not shape:
		return
	var recs := FileAccess.get_file_as_bytes(dir + "/instances.bin").to_float32_array()
	var nf := int(info.get("record_floats", 8))
	var body := StaticBody3D.new()
	body.name = "RockShelters"
	for i in range(0, recs.size(), nf):
		if int(recs[i]) != slab_id:
			continue
		var b := Basis.from_euler(Vector3(recs[i + 5], recs[i + 4], recs[i + 6])).scaled(Vector3.ONE * recs[i + 7])
		var cs := CollisionShape3D.new()
		cs.shape = shape
		cs.transform = Transform3D(b, Vector3(recs[i + 1], recs[i + 2], recs[i + 3])) * mesh_xf
		body.add_child(cs)
	add_child(body)

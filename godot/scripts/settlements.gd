class_name Settlements
extends Node3D
## Map v3's beach-act settlements (map/v3/poi/v3_settlements.json, Joe's Option A, Dec 12) as grey boxes until
## art's building kit exists: the fishing village with its jetty, the seers' hut at the blue spring, the
## river-mouth town, two hostile villages, the raiders' island camp with the captives' pen, the causeway watch
## post, and the stranger's wreck on the beach. Every box is solid (you can't walk through a hut, you can walk
## on a jetty). The pads themselves were flattened into the terrain when the map was built.
##
## With M (the map markers): each place's name and danger, the raid route down the middle causeway (red) and the
## spur to the camp.
##
## Danger: danger_at() gives a pad's danger within PAD_REACH of its edge, for the region difficulty lock.

const PAD_REACH := 60.0

const KIND_COLOR := {
	"village": Color(0.62, 0.56, 0.48), "hut": Color(0.55, 0.60, 0.66), "town": Color(0.70, 0.64, 0.54),
	"hostile_village": Color(0.58, 0.42, 0.38), "raider_camp": Color(0.34, 0.30, 0.30),
	"watch_post": Color(0.60, 0.55, 0.45), "wreck": Color(0.38, 0.30, 0.22),
}
const DANGER_COLOR := [Color(0.6, 0.9, 0.6), Color(0.6, 0.9, 0.6), Color(0.95, 0.85, 0.4), Color(1.0, 0.55, 0.3),
	Color(1.0, 0.3, 0.25), Color(0.85, 0.2, 0.7)]

var data := {}
var pads: Array = []
var terrain: Terrain3D
var layers: MapLayers
var _mats := {}
var _rng := RandomNumberGenerator.new()
var buildings := 0


func setup(map_name: String, t: Terrain3D, ml: MapLayers) -> bool:
	terrain = t
	layers = ml
	var p := MapConfig.map_dir(map_name) + "/layers/v3_settlements.json"
	if not FileAccess.file_exists(p):
		return false
	data = JSON.parse_string(FileAccess.get_file_as_string(p))
	pads = data.get("pads", [])
	for pad in pads:
		_build_pad(pad)
	if data.has("wreck"):
		_build_wreck(data.wreck)
	_build_route(data.get("raid_route", {}))
	print("Settlements: %d places, %d grey-box buildings" % [pads.size() + (1 if data.has("wreck") else 0), buildings])
	return true


## The danger of the settlement at or near pos (0 if none): the region lock takes the higher of this and the region's.
func danger_at(pos: Vector3) -> int:
	var best := 0
	for pad in pads:
		var c: Array = pad.center_xz
		var s: Array = pad.size_m
		if Vector2(pos.x - c[0], pos.z - c[1]).length() < Vector2(s[0], s[1]).length() * 0.5 + PAD_REACH:
			best = maxi(best, int(pad.danger))
	return best


## Survey points (F1) for the map: the start, then every place.
func survey_points() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var st: Dictionary = data.get("starts", {}).get("act1_wreck", {})
	if st.has("pos_xyz"):
		out.append({"name": "The wreck (the start)", "xz": Vector2(st.pos_xyz[0], st.pos_xyz[2]), "facing": float(st.get("yaw_deg", 0.0))})
	for pad in pads:
		var c: Array = pad.center_xz
		var s: Array = pad.size_m
		# Stand outside the pad, south of it, looking north at it.
		out.append({"name": String(pad.name).capitalize(), "xz": Vector2(c[0], c[1] + s[1] * 0.5 + 25.0), "facing": 0.0})
	return out


# --- Building blocks ---------------------------------------------------------

func _mat(c: Color) -> StandardMaterial3D:
	if _mats.has(c):
		return _mats[c]
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.95
	_mats[c] = m
	return m


## A solid box: size in metres, base centred at `base` (its bottom on the ground), turned by yaw (radians).
func _box(parent: Node3D, base: Vector3, size: Vector3, yaw: float, color: Color, solid := true, tilt := Vector3.ZERO) -> Node3D:
	var root: Node3D
	if solid:
		var body := StaticBody3D.new()
		var cs := CollisionShape3D.new()
		var sh := BoxShape3D.new()
		sh.size = size
		cs.shape = sh
		body.add_child(cs)
		root = body
	else:
		root = Node3D.new()
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = _mat(color)
	root.add_child(mi)
	root.position = base + Vector3(0, size.y * 0.5, 0)
	root.rotation = Vector3(tilt.x, yaw, tilt.z)
	parent.add_child(root)
	return root


## A hut: walls and a pitched roof (two slabs), a dark doorway on the front.
func _hut(parent: Node3D, base: Vector3, w: float, d: float, h: float, yaw: float, color: Color) -> void:
	_box(parent, base, Vector3(w, h, d), yaw, color)
	var roof := color.darkened(0.35)
	var pitch := 0.5
	var half := d * 0.5 + 0.4
	var slab := Vector3(w + 0.6, 0.25, half / cos(pitch))
	var off := Vector3(0, 0, half * 0.5).rotated(Vector3.UP, yaw)
	_box(parent, base + Vector3(0, h - 0.1 + tan(pitch) * half * 0.5 - 0.12, 0) + off, slab, yaw, roof, false, Vector3(pitch, 0, 0))
	_box(parent, base + Vector3(0, h - 0.1 + tan(pitch) * half * 0.5 - 0.12, 0) - off, slab, yaw, roof, false, Vector3(-pitch, 0, 0))
	var door := Vector3(0, 0, d * 0.5 + 0.02).rotated(Vector3.UP, yaw)
	_box(parent, base + door, Vector3(1.0, 1.9, 0.06), yaw, Color(0.12, 0.10, 0.09), false)
	buildings += 1


## A tent: a low dark wedge.
func _tent(parent: Node3D, base: Vector3, yaw: float, color: Color) -> void:
	_box(parent, base, Vector3(3.2, 1.8, 4.0), yaw, color)
	_box(parent, base + Vector3(0, 1.8, 0), Vector3(0.3, 0.5, 4.2), yaw, color.darkened(0.3), false)
	buildings += 1


## A ring of posts (a palisade) around the pad, with a gap for the gate on the side facing `gate_dir`.
func _palisade(parent: Node3D, center: Vector3, w: float, d: float, yaw: float, gate_dir: Vector2, color: Color) -> void:
	var hw := w * 0.5 + 3.0
	var hd := d * 0.5 + 3.0
	var corners := [Vector2(-hw, -hd), Vector2(hw, -hd), Vector2(hw, hd), Vector2(-hw, hd)]
	# A yaw of θ about Y turns a 2D (x, z) vector by -θ, so world to local is a 2D turn by +θ.
	var gate_local := gate_dir.rotated(yaw).normalized()
	for i in 4:
		var a: Vector2 = corners[i]
		var b: Vector2 = corners[(i + 1) % 4]
		var mid := (a + b) * 0.5
		var gate_here := mid.normalized().dot(gate_local) > 0.8
		var seg := b - a
		var n := int(seg.length() / 2.4)
		for k in n:
			var t := (float(k) + 0.5) / float(n)
			var q := a + seg * t
			if gate_here and absf(t - 0.5) < 0.06:
				continue
			var wp := Vector3(q.x, 0, q.y).rotated(Vector3.UP, yaw)
			var top := 3.2 + _rng.randf_range(-0.3, 0.3)
			_box(parent, center + wp + Vector3(0, -0.5, 0), Vector3(0.45, top + 0.5, 0.45), _rng.randf() * PI, color)


func _ground(x: float, z: float, fallback: float) -> float:
	if terrain and terrain.data:
		var h: float = terrain.data.get_height(Vector3(x, 0, z))
		if not is_nan(h):
			return h
	return fallback


# --- Places ------------------------------------------------------------------

func _build_pad(pad: Dictionary) -> void:
	_rng.seed = hash(String(pad.id))
	var root := Node3D.new()
	root.name = String(pad.id).to_pascal_case()
	add_child(root)
	var c: Array = pad.center_xz
	var y := float(pad.level_y)
	var center := Vector3(c[0], y, c[1])
	var s: Array = pad.size_m
	var w := float(s[0])
	var d := float(s[1])
	var yaw := -deg_to_rad(float(pad.yaw_deg))   # the pad's yaw turns +X toward +Z; Godot's turns +X toward -Z
	var col: Color = KIND_COLOR.get(pad.kind, Color(0.6, 0.6, 0.6))
	var kind := String(pad.kind)
	# Which way the pad looks: toward its jetty, or toward the causeway, or south to the sea.
	var front := Vector2(0, 1)
	if pad.get("jetty") is Dictionary:
		var jp: Array = pad.jetty.points_xz[0]
		front = (Vector2(jp[0], jp[1]) - Vector2(c[0], c[1])).normalized()
	match kind:
		"village":
			_grid_huts(root, center, w * 0.8, d * 0.7, yaw, 3, 3, Vector2(5.5, 4.5), 3.0, col)
			_box(root, center, Vector3(2.0, 0.6, 2.0), 0.0, Color(0.25, 0.2, 0.18))   # the fire pit
			for k in 3:     # boats drawn up toward the beach
				var off := Vector3(front.x, 0, front.y) * (d * 0.5 + 6.0) + Vector3(-front.y, 0, front.x) * (k - 1) * 5.0
				var bp := center + off
				_box(root, Vector3(bp.x, _ground(bp.x, bp.z, y) - 0.1, bp.z), Vector3(1.3, 0.7, 6.0), atan2(front.x, front.y), Color(0.42, 0.32, 0.22))
				buildings += 1
		"hut":
			_hut(root, center, 6.0, 5.0, 3.2, yaw + atan2(front.x, front.y), col)
			for k in 2:
				var sp := center + Vector3(-5.0 + k * 10.0, 0, 6.0).rotated(Vector3.UP, yaw)
				_box(root, sp + Vector3(0, -0.4, 0), Vector3(0.9, 3.4, 0.7), _rng.randf() * PI, Color(0.5, 0.52, 0.55))
		"town":
			_grid_huts(root, center, w * 0.85, d * 0.85, yaw, 5, 4, Vector2(9.0, 7.0), 4.5, col)
			_box(root, center, Vector3(14.0, 0.3, 14.0), yaw, Color(0.55, 0.5, 0.42))   # market square
			_palisade(root, center, w, d, yaw, front, Color(0.48, 0.40, 0.30))
		"hostile_village":
			_grid_huts(root, center, w * 0.7, d * 0.6, yaw, 3, 2, Vector2(6.0, 5.0), 3.2, col)
			_hut(root, center + Vector3(0, 0, -d * 0.25).rotated(Vector3.UP, yaw), 10.0, 7.0, 4.2, yaw, col.darkened(0.15))  # the chief's
			_palisade(root, center, w, d, yaw, front, Color(0.36, 0.28, 0.22))
		"raider_camp":
			for k in 6:
				var tp := center + Vector3(_rng.randf_range(-w * 0.35, w * 0.35), 0, _rng.randf_range(-d * 0.35, d * 0.35)).rotated(Vector3.UP, yaw)
				_tent(root, tp, _rng.randf() * TAU, col)
			_captives_pen(root, center + Vector3(w * 0.2, 0, 0).rotated(Vector3.UP, yaw), yaw)
			_box(root, center, Vector3(2.4, 0.5, 2.4), 0.0, Color(0.2, 0.17, 0.15))   # the fire
			_palisade(root, center, w, d, yaw, front, Color(0.25, 0.22, 0.20))
		"watch_post":
			_box(root, center + Vector3(-6, 0, 0), Vector3(4.0, 9.0, 4.0), yaw, col)           # the tower
			_box(root, center + Vector3(-6, 9.0, 0), Vector3(5.2, 0.4, 5.2), yaw, col.darkened(0.3), false)
			_hut(root, center + Vector3(7, 0, 2), 6.0, 4.5, 3.0, yaw, col)
			buildings += 1
		_:
			_hut(root, center, 6.0, 5.0, 3.0, yaw, col)
	if pad.get("jetty") is Dictionary:
		_jetty(root, pad.jetty)
	if layers:
		var dg := int(pad.get("danger", 1))
		layers._label("%s\ndanger %d" % [String(pad.name).capitalize(), dg], center + Vector3(0, 16.0, 0),
			DANGER_COLOR[clampi(dg, 0, 5)], 4000.0, 2.0)


## Huts in rows across the pad (cols x rows), a little jittered, doors toward the middle lane.
func _grid_huts(root: Node3D, center: Vector3, w: float, d: float, yaw: float, cols: int, rows: int, size: Vector2,
		h: float, col: Color) -> void:
	for i in cols:
		for j in rows:
			var lx := (float(i) + 0.5) / cols * w - w * 0.5 + _rng.randf_range(-1.5, 1.5)
			var lz := (float(j) + 0.5) / rows * d - d * 0.5 + _rng.randf_range(-1.5, 1.5)
			if absf(lx) < size.x * 0.7 and absf(lz) < size.y * 0.7:
				continue   # leave the middle open (fire, market, chief's hut)
			var sz := size * _rng.randf_range(0.85, 1.2)
			var face := 0.0 if lz < 0.0 else PI
			_hut(root, center + Vector3(lx, 0, lz).rotated(Vector3.UP, yaw), sz.x, sz.y, h * _rng.randf_range(0.9, 1.15), yaw + face,
				col.lerp(col.darkened(0.2), _rng.randf()))


## The captives' pen: a cage of bars with three stand-in captives inside (the rescue target).
func _captives_pen(root: Node3D, at: Vector3, yaw: float) -> void:
	var bar := Color(0.3, 0.25, 0.2)
	var n := 6
	for k in n:
		for side in [-1.0, 1.0]:
			var x := -3.0 + 6.0 * float(k) / float(n - 1)
			_box(root, at + Vector3(x, 0, side * 2.5).rotated(Vector3.UP, yaw), Vector3(0.18, 2.6, 0.18), yaw, bar)
			_box(root, at + Vector3(side * 3.0, 0, -2.5 + 5.0 * float(k) / float(n - 1)).rotated(Vector3.UP, yaw), Vector3(0.18, 2.6, 0.18), yaw, bar)
	_box(root, at + Vector3(0, 2.6, 0), Vector3(6.4, 0.2, 5.4), yaw, bar.darkened(0.2), false)
	for k in 3:
		var cp := at + Vector3(-1.5 + k * 1.5, 0, _rng.randf_range(-0.8, 0.8)).rotated(Vector3.UP, yaw)
		var mi := MeshInstance3D.new()
		var cm := CapsuleMesh.new()
		cm.radius = 0.3
		cm.height = 1.2   # sitting
		mi.mesh = cm
		mi.material_override = _mat(Color(0.75, 0.62, 0.5))
		mi.position = cp + Vector3(0, 0.6, 0)
		mi.name = "Captive%d" % k
		root.add_child(mi)
	buildings += 1


## A plank jetty on posts along the jetty line, deck at deck_y.
func _jetty(root: Node3D, j: Dictionary) -> void:
	var a: Array = j.points_xz[0]
	var b: Array = j.points_xz[1]
	var pa := Vector2(a[0], a[1])
	var pb := Vector2(b[0], b[1])
	var deck := float(j.get("deck_y", 1.0))
	var start_y := _ground(pa.x, pa.y, deck)
	deck = maxf(deck, start_y + 0.3)
	var dir := pb - pa
	var length := dir.length()
	var yaw := atan2(dir.x, dir.y)
	var mid := (pa + pb) * 0.5
	var wdt := float(j.get("width_m", 3.0))
	_box(root, Vector3(mid.x, deck - 0.3, mid.y), Vector3(wdt, 0.3, length + 2.0), yaw, Color(0.45, 0.36, 0.26))
	var n := int(length / 4.0) + 1
	for k in n + 1:
		var p := pa + dir * (float(k) / float(n))
		for side in [-1.0, 1.0]:
			var q: Vector2 = p + Vector2(dir.y, -dir.x).normalized() * float(side) * (wdt * 0.5 - 0.2)
			var gy := _ground(q.x, q.y, deck - 2.0)
			_box(root, Vector3(q.x, gy - 0.5, q.y), Vector3(0.3, deck - gy + 0.5, 0.3), 0.0, Color(0.35, 0.28, 0.2), false)
	buildings += 1


## The stranger's wreck: a broken hull heeled over on the sand, a snapped mast, scattered planks and crates.
func _build_wreck(wr: Dictionary) -> void:
	_rng.seed = 77
	var root := Node3D.new()
	root.name = "Wreck"
	add_child(root)
	var c: Array = wr.center_xz
	var y := _ground(c[0], c[1], float(wr.get("y", 0.5)))
	var at := Vector3(c[0], y - 0.8, c[1])
	var s: Array = wr.get("size_m", [18, 6])
	var yaw := -deg_to_rad(float(wr.get("yaw_deg", 0.0))) + PI * 0.5
	var col: Color = KIND_COLOR.wreck
	_box(root, at, Vector3(float(s[1]) * 0.8, 3.2, float(s[0])), yaw, col, true, Vector3(0, 0, 0.42))       # hull, heeled
	_box(root, at + Vector3(0, 2.4, 0), Vector3(float(s[1]) * 0.7, 0.3, float(s[0]) * 0.6), yaw, col.lightened(0.1), false, Vector3(0, 0, 0.42))
	var mp := at + Vector3(4.0, 1.0, 3.0).rotated(Vector3.UP, yaw)
	_box(root, mp, Vector3(0.5, 0.5, 12.0), yaw + 0.5, col.darkened(0.2), true, Vector3(0.05, 0, 0))       # the mast, down
	for k in 7:
		var off := Vector3(_rng.randf_range(-14, 14), 0, _rng.randf_range(-10, 10))
		var q := at + off
		var gy := _ground(q.x, q.z, y)
		if k < 4:
			_box(root, Vector3(q.x, gy - 0.1, q.z), Vector3(0.4, 0.12, _rng.randf_range(2.0, 4.0)), _rng.randf() * TAU, col.lightened(0.15), false)
		else:
			_box(root, Vector3(q.x, gy - 0.15, q.z), Vector3(0.9, 0.8, 0.9), _rng.randf() * TAU, Color(0.48, 0.38, 0.26))
	buildings += 1
	if layers:
		layers._label("%s\ndanger %d" % [String(wr.name).capitalize(), int(wr.get("danger", 1))], at + Vector3(0, 14.0, 0),
			DANGER_COLOR[1], 3000.0, 2.0)


func _build_route(r: Dictionary) -> void:
	if not layers or r.is_empty():
		return
	layers._line(r.get("points_xyz", []), Color(0.95, 0.2, 0.15), 1.5)
	layers._line(r.get("camp_spur_xyz", []), Color(0.95, 0.45, 0.15), 1.5)
	var pts: Array = r.get("points_xyz", [])
	if not pts.is_empty():
		var p: Array = pts[0]
		layers._label("The raid route (from the north)", Vector3(p[0], p[1] + 12.0, p[2]), Color(0.95, 0.3, 0.25), 5000.0, 2.0)

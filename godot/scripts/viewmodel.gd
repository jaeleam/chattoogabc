class_name Viewmodel
extends Node3D
## First-person hands, arms and what they hold (rework, Nov 30: Joe failed the first pass).
##
## How it's built (the fix for "the arm moves but the tool doesn't follow"):
##   * One pivot, _vm, in camera space. The held item is a child of the pivot itself, its length along the
##     pivot's +Y with the grip at the pivot's origin, so it can only ever move with the hand.
##   * The art's right hand sits on the pivot, its closed fist round the origin.
##   * Arms (upper arm and forearm, with a bending elbow) are drawn every frame from shoulders just off the
##     bottom corners of the view to each wrist, so there's always arm in view (Conan Exiles, Vermintide).
##   * Swings use Driftwright's keyframed movesets (wind-up, strike, follow-through, recovery), with moves of
##     our own per tool: the hammerstone lifts and smashes down; the hafted hammerstone swings wide from the
##     side with the elbow bent; the digging stick digs; the spear thrusts (hold for a power thrust).
##   * Bare hands idle as two raised fists. Right mouse blocks (fists, torch, hafted hammerstone).
##   * The torch can go in either hand (H).

const HAND_SCALE := 1.25
const FIST := Vector3(0.035, 0.085, 0.0)       # centre of the closed fist, in the hand model's space
const WRIST := Vector3(0.0, 0.0, 0.0)          # the hand model's wrist
# The hand in pivot space: fingers ahead (-Z), palm left, thumb up (+Y), so a haft held in the fist runs
# along the pivot's +Y.
const HAND_BASIS := Basis(Vector3(-1, 0, 0), Vector3(0, 0, -1), Vector3(0, -1, 0))
const MIRROR := Basis(Vector3(-1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, 1))
const SHOULDER_R := Vector3(0.34, -0.62, 0.12)
const SHOULDER_L := Vector3(-0.34, -0.62, 0.12)
const UPPER := 0.33
const FORE := 0.30
const SKIN := Color(0.58, 0.42, 0.31)

const HAFT := ["wooden_spear", "hafted_hammerstone", "digging_stick", "torch", "stick", "sapling"]
const THIN_HEAD := ["wooden_spear"]          # the working end is the thin, pointed one
const GRIP_AT := {"wooden_spear": 0.3, "hafted_hammerstone": 0.15, "digging_stick": 0.35, "torch": 0.2, "stick": 0.3, "sapling": 0.3}
const SPEAR_LEFT := 0.55                        # metres up the shaft from the right hand to the left

var camera: Camera3D
var player: TestWalker
var torch_left := false                          # H swaps the torch to the other hand
var blocking := false

var _vm: Node3D
var _hand: Node3D
var _hand_anim: AnimationPlayer
var _left: Node3D
var _left_anim: AnimationPlayer
var _held: Node3D
var _id := "?"
var _rest := Transform3D.IDENTITY
var _left_rest := Transform3D.IDENTITY           # the left fist's own rest (camera space) when it isn't on a shaft
var _arm_r := {}
var _arm_l := {}
var _block_k := 0.0
var _mirror := false
var _torch_fire: Node3D                             # the whole right-hand rig drawn mirrored (torch in the left hand)


func setup(cam: Camera3D, p: TestWalker) -> void:
	camera = cam
	player = p
	_vm = Node3D.new()
	camera.add_child(_vm)
	_hand = _load_hand("res://assets/models/viewmodel/fp_hand_right.glb")
	if _hand:
		var b := HAND_BASIS.scaled(Vector3.ONE * HAND_SCALE)
		_hand.transform = Transform3D(b, -(b * FIST))
		_vm.add_child(_hand)
		_hand_anim = _anim_of(_hand)
	_left = _load_hand("res://assets/models/viewmodel/fp_hand_left.glb")
	if _left:
		camera.add_child(_left)
		_left_anim = _anim_of(_left)
	_arm_r = _make_arm()
	_arm_l = _make_arm()


func _anim_of(n: Node) -> AnimationPlayer:
	var aps := n.find_children("*", "AnimationPlayer", true, false)
	return aps[0] if not aps.is_empty() else null


func _load_hand(path: String) -> Node3D:
	var scene := load(path) as PackedScene
	if not scene:
		return null
	var h: Node3D = scene.instantiate()
	for mi in h.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for si in m.mesh.get_surface_count():
			var mat := m.mesh.surface_get_material(si)
			if mat is StandardMaterial3D:
				var t := (mat as StandardMaterial3D).duplicate() as StandardMaterial3D
				t.albedo_color = t.albedo_color * Color(0.86, 0.76, 0.66)   # art note: toward the body's olive-tan
				t.roughness = maxf(t.roughness, 0.72)
				t.cull_mode = BaseMaterial3D.CULL_DISABLED
				m.set_surface_override_material(si, t)
	return h


## Upper arm and forearm: two tapered cylinders, skin coloured, joined at an elbow that bends.
func _make_arm() -> Dictionary:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = SKIN
	mat.roughness = 0.8
	var parts := {}
	for nm in ["upper", "fore"]:
		var mi := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.034 if nm == "fore" else 0.048
		cm.bottom_radius = 0.045 if nm == "fore" else 0.058
		cm.height = 1.0
		cm.radial_segments = 14
		mi.mesh = cm
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		camera.add_child(mi)
		parts[nm] = mi
	var elbow := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.05
	sm.height = 0.1
	elbow.mesh = sm
	elbow.material_override = mat
	elbow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	camera.add_child(elbow)
	parts["elbow"] = elbow
	return parts


func _pose(anim: String, ap: AnimationPlayer) -> void:
	if ap and ap.has_animation(anim):
		ap.play(anim)
		ap.seek(ap.get_animation(anim).length, true)
		ap.pause()


# --- What's in hand ------------------------------------------------------------------

## Rest poses in camera space.
func _rest_for(id: String) -> Transform3D:
	var r := func(x: float, y: float, z: float, p: Vector3) -> Transform3D:
		return Transform3D(Basis.from_euler(Vector3(deg_to_rad(x), deg_to_rad(y), deg_to_rad(z))), p)
	match id:
		"wooden_spear":
			# Two hands, low: right hand at the rear by your hip, left up the shaft, point straight ahead.
			return r.call(-86.0, 0.0, 6.0, Vector3(0.2, -0.3, -0.3))
		"digging_stick":
			# Point down and ahead, ready to dig.
			return r.call(-150.0, 0.0, -8.0, Vector3(0.24, -0.12, -0.42))
		"hafted_hammerstone":
			return r.call(-20.0, 0.0, 14.0, Vector3(0.26, -0.3, -0.48))
		"":
			# Bare hands: the right fist up at guard height, knuckles ahead (the left mirrors it).
			return r.call(50.0, 0.0, 12.0, Vector3(0.2, -0.13, -0.4))
	if id in HAFT:
		return r.call(-16.0, 0.0, 10.0, Vector3(0.24, -0.27, -0.48))
	return r.call(-12.0, 0.0, 8.0, Vector3(0.22, -0.22, -0.44))


func set_item(id: String) -> void:
	if id == _id:
		return
	_id = id
	_thrust_t = -1.0
	sw_t = -1.0
	_charge = -1.0
	if _held:
		_held.queue_free()
		_held = null
	var it := Items.get_item(id)
	var wear: bool = not it.is_empty() and it.get("type") == "wear"
	if wear:
		id = ""
	_rest = _rest_for(id)
	_mirror = id == "torch" and torch_left
	_vm.transform = _shown(_rest)
	_left_rest = Transform3D(MIRROR * _rest_for("").basis * MIRROR, MIRROR * _rest_for("").origin)
	if _hand:
		var hb := HAND_BASIS.scaled(Vector3.ONE * HAND_SCALE)
		_hand.transform = Transform3D(hb, -(hb * FIST))
	if id == "":
		_pose("grip_haft", _hand_anim)          # a closed fist
		return
	var model := _fitted(String(it.model), float(it.hold))
	if id in HAFT:
		_pose("grip_haft", _hand_anim)
		model.transform = _haft_transform(model, float(GRIP_AT.get(id, 0.3)), id in THIN_HEAD)
	else:
		_pose("grip_stone", _hand_anim)
		# Small things sit in the cupped palm, in front of the fist.
		var aabb := _aabb(model)
		model.position = Vector3(0.0, 0.02, -0.035) - Vector3(aabb.get_center().x, aabb.position.y * 0.3, aabb.get_center().z)
		if id == "gourd_carrier":
			model.rotation_degrees = Vector3(-25, 0, 0)       # tipped toward you, so its mouth shows
	_held = Node3D.new()
	_held.add_child(model)
	if id == "torch":
		# Flames at the head (Joe: the torch had none), shown while it's lit (tier 1 spec: light it at a
		# lit fire pit). The head is up the haft from the grip.
		var f := Fire.make(0.14, 12.0)
		f.name = "TorchFire"
		_torch_fire = f
		f.position = Vector3(0, float(it.hold) * (1.0 - float(GRIP_AT.get(id, 0.3))) - 0.04, 0)
		_held.add_child(f)
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_vm.add_child(_held)


## The torch in the left hand: the whole right-hand rig drawn mirrored across the view.
func _shown(t: Transform3D) -> Transform3D:
	if not _mirror:
		return t
	return Transform3D(MIRROR * t.basis, MIRROR * t.origin)


func toggle_torch_hand() -> void:
	torch_left = not torch_left
	var keep := _id
	_id = "?"
	set_item(keep)


## Lines a long item up with the pivot's +Y (head up the haft), gripped `at` of its length from the butt.
func _haft_transform(model: Node3D, at: float, thin_head: bool) -> Transform3D:
	var aabb := _aabb(model)
	var axis := 0
	if aabb.size.y > aabb.size[axis]:
		axis = 1
	if aabb.size.z > aabb.size[axis]:
		axis = 2
	var thick := _thick_end(model, axis, aabb)
	var head_sign := -thick if thin_head else thick
	var long_dir := Vector3.ZERO
	long_dir[axis] = 1.0
	var b := Basis(Quaternion(long_dir * head_sign, Vector3.UP))
	var length := aabb.size[axis]
	var grip_pt := aabb.get_center() - long_dir * head_sign * length * (0.5 - at)
	return Transform3D(b, -(b * grip_pt))


func _thick_end(model: Node3D, axis: int, aabb: AABB) -> float:
	var lo := aabb.position[axis]
	var hi := lo + aabb.size[axis]
	var spread_lo := 0.0
	var spread_hi := 0.0
	var c := aabb.get_center()
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		var xf := _local_xf(model, m)
		for si in m.mesh.get_surface_count():
			var verts: PackedVector3Array = m.mesh.surface_get_arrays(si)[Mesh.ARRAY_VERTEX]
			for vi in range(0, verts.size(), 5):
				var v := xf * verts[vi]
				var t := (v[axis] - lo) / maxf(hi - lo, 0.001)
				var r := Vector2(v[(axis + 1) % 3] - c[(axis + 1) % 3], v[(axis + 2) % 3] - c[(axis + 2) % 3]).length()
				if t < 0.15:
					spread_lo = maxf(spread_lo, r)
				elif t > 0.85:
					spread_hi = maxf(spread_hi, r)
	return 1.0 if spread_hi >= spread_lo else -1.0


func _local_xf(root: Node3D, n: Node) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = n
	while cur and cur != root:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf


## The model scaled so its longest side is `size` metres, centred on its middle.
func _fitted(path: String, size: float) -> Node3D:
	var inst: Node3D = (load(path) as PackedScene).instantiate()
	var holder := Node3D.new()
	holder.add_child(inst)
	var aabb := _aabb(inst)
	var longest := maxf(aabb.size.x, maxf(aabb.size.y, aabb.size.z))
	var s := size / maxf(longest, 0.001)
	inst.scale = Vector3.ONE * s
	inst.position = -aabb.get_center() * s
	return holder


func _aabb(n: Node3D) -> AABB:
	var out := AABB()
	var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var a := _local_xf(n, mi) * (mi as MeshInstance3D).get_aabb()
		out = a if first else out.merge(a)
		first = false
	return out


# --- Moves -----------------------------------------------------------------------------
# A key: [seconds, HAND position, HEAD position, part], camera space (x right, y up, -z ahead). Each frame
# the pivot is aimed from hand to head, its back (+Z) toward the shoulder. Driftwright's system (v027).
const W_ := "wind"
const S_ := "strike"
const F_ := "follow"
const MOVES := {
	# The hammerstone in the fist: lift it high beside your head, then smash it down in front of you.
	"stone": [
		[[0.24, Vector3(0.22, 0.12, -0.32), Vector3(0.24, 0.45, -0.36), W_], [0.1, Vector3(0.06, -0.3, -0.62), Vector3(0.04, -0.5, -0.85), S_], [0.1, Vector3(0.05, -0.42, -0.6), Vector3(0.03, -0.65, -0.75), F_]],
		[[0.2, Vector3(0.34, 0.02, -0.3), Vector3(0.6, 0.25, -0.3), W_], [0.1, Vector3(0.0, -0.22, -0.62), Vector3(-0.3, -0.35, -0.8), S_], [0.1, Vector3(-0.14, -0.34, -0.55), Vector3(-0.45, -0.5, -0.6), F_]],
		[[0.26, Vector3(0.18, 0.2, -0.3), Vector3(0.18, 0.55, -0.4), W_], [0.1, Vector3(0.05, -0.32, -0.66), Vector3(0.02, -0.55, -0.9), S_], [0.12, Vector3(0.05, -0.4, -0.66), Vector3(0.02, -0.65, -0.85), F_]],
	],
	# The hafted hammerstone: a hammer. Elbow bent, the head swung round wide from your right side.
	"hammer": [
		[[0.24, Vector3(0.42, -0.06, -0.3), Vector3(0.95, 0.2, -0.05), W_], [0.11, Vector3(0.06, -0.24, -0.62), Vector3(-0.45, -0.05, -1.05), S_], [0.11, Vector3(-0.22, -0.36, -0.5), Vector3(-0.95, -0.3, -0.55), F_]],
		[[0.26, Vector3(0.22, 0.1, -0.4), Vector3(0.3, 0.9, -0.55), W_], [0.11, Vector3(0.08, -0.16, -0.58), Vector3(-0.02, -0.5, -1.3), S_], [0.12, Vector3(0.06, -0.34, -0.55), Vector3(-0.04, -0.85, -1.05), F_]],
		[[0.24, Vector3(0.42, -0.06, -0.3), Vector3(0.95, 0.2, -0.05), W_], [0.11, Vector3(0.06, -0.24, -0.62), Vector3(-0.45, -0.05, -1.05), S_], [0.11, Vector3(-0.22, -0.36, -0.5), Vector3(-0.95, -0.3, -0.55), F_]],
	],
	# Torches, sticks, saplings: quick cuts (Driftwright's sword set).
	"sword": [
		[[0.09, Vector3(0.32, -0.12, -0.62), Vector3(0.55, 0.42, -1.07), W_], [0.07, Vector3(0.05, -0.3, -0.6), Vector3(-0.42, 0.0, -0.9), S_], [0.07, Vector3(-0.15, -0.4, -0.55), Vector3(-0.75, -0.35, -0.75), F_]],
		[[0.09, Vector3(-0.12, -0.1, -0.62), Vector3(-0.5, 0.42, -1.07), W_], [0.07, Vector3(0.12, -0.3, -0.6), Vector3(0.55, 0.0, -0.9), S_], [0.07, Vector3(0.32, -0.4, -0.55), Vector3(0.85, -0.3, -0.75), F_]],
		[[0.1, Vector3(0.3, -0.3, -0.62), Vector3(0.2, -0.2, -1.34), W_], [0.06, Vector3(0.12, -0.22, -0.72), Vector3(-0.02, -0.1, -1.5), S_], [0.05, Vector3(0.12, -0.22, -0.78), Vector3(-0.02, -0.1, -1.55), F_]],
	],
	# The digging stick: lift, then drive the point down into the ground ahead, and lever it back.
	"dig": [
		[[0.18, Vector3(0.24, 0.05, -0.36), Vector3(0.2, -0.3, -0.75), W_], [0.1, Vector3(0.18, -0.32, -0.55), Vector3(0.12, -1.3, -0.95), S_], [0.16, Vector3(0.24, -0.2, -0.45), Vector3(0.14, -1.25, -1.1), F_]],
	],
	# Bare fists: a jab, a hook, a jab.
	"fist": [
		[[0.06, Vector3(0.22, -0.18, -0.36), Vector3(0.22, 0.1, -0.42), W_], [0.06, Vector3(0.1, -0.08, -0.78), Vector3(0.1, 0.2, -0.86), S_], [0.05, Vector3(0.1, -0.08, -0.8), Vector3(0.1, 0.2, -0.88), F_]],
		[[0.07, Vector3(0.3, -0.16, -0.34), Vector3(0.42, 0.1, -0.38), W_], [0.07, Vector3(0.02, -0.12, -0.7), Vector3(-0.22, 0.1, -0.78), S_], [0.06, Vector3(-0.08, -0.16, -0.62), Vector3(-0.34, 0.04, -0.62), F_]],
		[[0.06, Vector3(0.22, -0.18, -0.36), Vector3(0.22, 0.1, -0.42), W_], [0.06, Vector3(0.1, -0.08, -0.78), Vector3(0.1, 0.2, -0.86), S_], [0.05, Vector3(0.1, -0.08, -0.8), Vector3(0.1, 0.2, -0.88), F_]],
	],
}
const RECOVER := {"stone": 0.26, "hammer": 0.3, "sword": 0.16, "dig": 0.3, "fist": 0.14}
const COST := {"stone": 9.0, "hammer": 11.0, "sword": 6.0, "dig": 5.0, "fist": 4.0, "spear": 8.0, "spear_power": 18.0}

var sw_keys: Array = []
var sw_t := -1.0
var _combo := 0
var _cd := 0.0
var _thrust_t := -1.0
var _thrust_power := false
var _charge := -1.0
var _drink_t := -1.0


func move_kind(id: String) -> String:
	match id:
		"": return "fist"
		"wooden_spear": return "spear"
		"hammerstone": return "stone"
		"hafted_hammerstone": return "hammer"
		"digging_stick": return "dig"
	if id in HAFT:
		return "sword"
	var it := Items.get_item(id)
	return "fist" if it.is_empty() or it.get("type") == "wear" else ""


func busy() -> bool:
	return _cd > 0.0 or sw_t >= 0.0 or _thrust_t >= 0.0 or _drink_t >= 0.0


## Left mouse pressed. The spear starts charging (a held click is a power thrust); everything else swings.
func press() -> String:
	var kind := move_kind(_id if _id != "?" else "")
	if kind == "" or busy() or blocking:
		return ""
	if kind == "spear":
		_charge = 0.0
		return ""
	if not GS.spend_stamina(float(COST.get(kind, 6.0))):
		GS.say("Too tired", Color(1, 0.6, 0.4))
		return ""
	var hit := _swing(kind, _combo)
	_combo = (_combo + 1) % 3
	_cd = hit + float(RECOVER.get(kind, 0.2)) + 0.05
	return kind


## Left mouse released: let the spear go.
func release() -> void:
	if _charge < 0.0:
		return
	var power := _charge > 0.35
	_charge = -1.0
	if not GS.spend_stamina(float(COST["spear_power" if power else "spear"])):
		GS.say("Too tired", Color(1, 0.6, 0.4))
		return
	_thrust_power = power
	_thrust_t = 0.0
	_cd = 0.85 if power else 0.55


func drink() -> void:
	if busy():
		return
	_drink_t = 0.0


func _swing(kind: String, step: int) -> float:
	var moves: Array = MOVES[kind]
	var keys: Array = moves[step % moves.size()]
	var L := 0.6
	var cur := _unshown(_vm.transform)
	sw_keys = [[0.0, cur.origin, cur.origin + cur.basis.y.normalized() * L, "rest"]]
	var acc := 0.0
	var t_hit := 0.0
	var side := 0.0
	for k in keys:
		acc += float(k[0])
		sw_keys.append([acc, k[1], k[2], k[3]])
		if k[3] == S_:
			t_hit = acc
			side = signf((k[2] as Vector3).x - (keys[0][2] as Vector3).x)
	sw_keys.append([acc + float(RECOVER.get(kind, 0.2)), _rest.origin, _rest.origin + _rest.basis.y.normalized() * L, "rec"])
	sw_t = 0.0
	var lean := create_tween()
	lean.tween_interval(maxf(0.0, t_hit - 0.06))
	lean.tween_property(camera, "rotation:z", -side * (0.05 if kind in ["stone", "hammer"] else 0.03) * (-1.0 if _mirror else 1.0), 0.08)
	lean.tween_property(camera, "rotation:z", 0.0, 0.22).set_trans(Tween.TRANS_SINE)
	return t_hit


func _unshown(t: Transform3D) -> Transform3D:
	return _shown(t)    # mirroring is its own inverse


func tick(delta: float) -> void:
	if not _vm:
		return
	if is_instance_valid(_torch_fire):
		_torch_fire.visible = bool(GS.active_slot().get("lit", false))
	var on := not GS.ui_open and not player.flying and not player.third_person
	_vm.visible = on
	_cd = maxf(0.0, _cd - delta)
	if _charge >= 0.0:
		_charge += delta
	_block_k = move_toward(_block_k, 1.0 if blocking else 0.0, delta * 7.0)
	var t := _tick_moves(delta)
	_vm.transform = _shown(t)
	_place_left(on)
	_draw_arm(_arm_r, SHOULDER_R if not _mirror else SHOULDER_L, _hand, on and _hand != null)


## Where the pivot is this frame (before mirroring).
func _tick_moves(delta: float) -> Transform3D:
	if _drink_t >= 0.0:
		_drink_t += delta
		var u := _drink_t / 1.1
		if u >= 1.0:
			_drink_t = -1.0
			return _rest
		var k := sin(minf(u * 1.6, 1.0) * PI * 0.5) * (1.0 - smoothstep(0.75, 1.0, u))
		var mouth := Transform3D(Basis.from_euler(Vector3(deg_to_rad(55), 0, deg_to_rad(-10))), Vector3(0.04, -0.12, -0.2))
		return _rest.interpolate_with(mouth, k)
	if _thrust_t >= 0.0:
		return _tick_thrust(delta)
	if _charge >= 0.0:
		# Drawing the spear back for a power thrust.
		var k := clampf(_charge / 0.35, 0.0, 1.0)
		return Transform3D(_rest.basis, _rest.origin - _rest.basis.y.normalized() * 0.16 * k + Vector3(0, 0.02 * k, 0))
	if sw_t >= 0.0:
		return _tick_swing(delta)
	var bt := _block_pose()
	var sway := Vector3(0, sin(Time.get_ticks_msec() * 0.008) * 0.006, 0) * clampf(Vector2(player.velocity.x, player.velocity.z).length() / 3.0, 0.0, 1.0)
	var rest := Transform3D(_rest.basis, _rest.origin + sway)
	return rest.interpolate_with(bt, _block_k) if bt != Transform3D.IDENTITY else rest


## Blocking: fists up before the face, the torch held across, the hafted hammerstone's haft across.
func _block_pose() -> Transform3D:
	var e := func(x: float, y: float, z: float, p: Vector3) -> Transform3D:
		return Transform3D(Basis.from_euler(Vector3(deg_to_rad(x), deg_to_rad(y), deg_to_rad(z))), p)
	match _id:
		"", "?":
			return e.call(5.0, 0.0, 10.0, Vector3(0.1, -0.06, -0.3))
		"torch":
			return e.call(-10.0, 0.0, 70.0, Vector3(0.14, -0.1, -0.42))
		"hafted_hammerstone":
			return e.call(-10.0, 0.0, 80.0, Vector3(0.16, -0.12, -0.4))
	return Transform3D.IDENTITY


func can_block() -> bool:
	return _id in ["", "?", "torch", "hafted_hammerstone"] or move_kind(_id) == "fist"


func _tick_swing(delta: float) -> Transform3D:
	sw_t += delta
	var last: Array = sw_keys[sw_keys.size() - 1]
	if sw_t >= float(last[0]):
		sw_t = -1.0
		return _rest
	var i := 1
	while i < sw_keys.size() - 1 and sw_t > float(sw_keys[i][0]):
		i += 1
	var a: Array = sw_keys[i - 1]
	var b: Array = sw_keys[i]
	var u := clampf((sw_t - float(a[0])) / maxf(0.001, float(b[0]) - float(a[0])), 0.0, 1.0)
	var part: String = b[3]
	var e := u * u * u if part == S_ else (sin(u * PI * 0.5) if part != "rec" else (1.0 - cos(u * PI)) * 0.5)
	if part == "rec":
		return _unshown(_vm.transform).interpolate_with(_rest, minf(1.0, e + delta * 6.0))
	var hand: Vector3 = (a[1] as Vector3).lerp(b[1], e)
	var bow: Vector3 = ((a[2] as Vector3) + (b[2] as Vector3)) * 0.5 + Vector3(0, 0, -0.3)
	var head: Vector3 = (a[2] as Vector3).lerp(bow, e).lerp(bow.lerp(b[2], e), e)
	var y := (head - hand).normalized()
	var arm := SHOULDER_R - hand
	var z := arm - y * arm.dot(y)
	if z.length() < 0.01:
		z = Vector3.BACK
	z = z.normalized()
	var x := y.cross(z).normalized()
	z = x.cross(y).normalized()
	return Transform3D(Basis(x, y, z), hand)


## The spear: draw back, drive it straight along the shaft, hold, recover. A power thrust lunges further.
func _tick_thrust(delta: float) -> Transform3D:
	_thrust_t += delta
	var t := _thrust_t
	var reach := 0.85 if _thrust_power else 0.6
	var d := 0.0
	if _thrust_power:
		if t < 0.1:
			d = lerpf(-0.16, reach, pow(t / 0.1, 3.0))
		elif t < 0.22:
			d = reach
		elif t < 0.6:
			d = lerpf(reach, 0.0, (1.0 - cos((t - 0.22) / 0.38 * PI)) * 0.5)
		else:
			_thrust_t = -1.0
			return _rest
	else:
		if t < 0.12:
			d = -0.12 * sin(t / 0.12 * PI * 0.5)
		elif t < 0.22:
			d = lerpf(-0.12, reach, pow((t - 0.12) / 0.1, 3.0))
		elif t < 0.3:
			d = reach
		elif t < 0.55:
			d = lerpf(reach, 0.0, (1.0 - cos((t - 0.3) / 0.25 * PI)) * 0.5)
		else:
			_thrust_t = -1.0
			return _rest
	if _thrust_power and t < 0.12:
		var tw := create_tween()
		tw.tween_property(camera, "position:z", -0.08, 0.08)
		tw.tween_property(camera, "position:z", 0.0, 0.3)
	return Transform3D(_rest.basis, _rest.origin + _rest.basis.y.normalized() * d + Vector3(0, -0.03 * absf(d), 0))


# --- The left hand and the arms ----------------------------------------------------------

func _place_left(on: bool) -> void:
	if not _left:
		return
	var id := _id if _id != "?" else ""
	var bare := move_kind(id) == "fist"
	var spear := id == "wooden_spear"
	var torch_other := id == "torch" and _mirror
	_left.visible = on and (bare or spear or torch_other or (blocking and id == "hafted_hammerstone"))
	if not _left.visible:
		_draw_arm(_arm_l, SHOULDER_L, null, false)
		return
	var b := HAND_BASIS.scaled(Vector3.ONE * HAND_SCALE)
	var right_hand := Transform3D(b, -(b * FIST))
	var as_left := Transform3D(MIRROR * right_hand.basis * MIRROR, MIRROR * right_hand.origin)
	if spear or (blocking and id == "hafted_hammerstone"):
		# On the shaft, up from the right hand, wrapped from below for the spear.
		var along := SPEAR_LEFT if spear else 0.3
		var roll := Basis(Vector3.UP, PI) if spear else Basis.IDENTITY
		_left.transform = _vm.transform * Transform3D(roll, Vector3(0, along, 0)) * as_left
		_pose("grip_haft", _left_anim)
		if spear:
			_hand.transform = Transform3D(roll, Vector3.ZERO) * right_hand
	else:
		# The other fist, up at guard (punching with it is the mirrored jab).
		var guard := _left_rest
		if blocking:
			guard = Transform3D(MIRROR * _block_pose().basis * MIRROR, MIRROR * _block_pose().origin)
		var t := guard * as_left
		if torch_other:
			# The torch is in the left hand (the right rig drawn mirrored), so this one shows as the right fist.
			t = Transform3D(MIRROR * t.basis, MIRROR * t.origin)
		_left.transform = t
		_pose("grip_haft", _left_anim)
		if _hand and not spear:
			_hand.transform = right_hand
	_draw_arm(_arm_l, SHOULDER_L if not torch_other else SHOULDER_R, _left, true)


## Shoulder to wrist with a bending elbow (two-bone reach; the elbow drops down and out).
func _draw_arm(arm: Dictionary, shoulder: Vector3, hand: Node3D, on: bool) -> void:
	for k in arm:
		(arm[k] as Node3D).visible = on
	if not on or not hand or not hand.visible:
		for k in arm:
			(arm[k] as Node3D).visible = false
		return
	var cam_inv := camera.global_transform.affine_inverse()
	var wrist: Vector3 = cam_inv * hand.global_transform * WRIST
	var to := wrist - shoulder
	var d := clampf(to.length(), 0.05, UPPER + FORE - 0.001)
	var dir := to.normalized()
	# Law of cosines for the upper arm's angle; the elbow bends toward down-and-outward.
	var cos_a := (UPPER * UPPER + d * d - FORE * FORE) / (2.0 * UPPER * d)
	var a := acos(clampf(cos_a, -1.0, 1.0))
	var pole := (Vector3(signf(shoulder.x) * 0.6, -1.0, 0.2)).normalized()
	var bend := (pole - dir * pole.dot(dir)).normalized()
	var elbow := shoulder + (dir * cos(a) + bend * sin(a)) * UPPER
	_segment(arm.upper, shoulder, elbow)
	_segment(arm.fore, elbow, wrist + (elbow - wrist).normalized() * 0.03)
	(arm.elbow as Node3D).position = elbow


func _segment(mi: MeshInstance3D, a: Vector3, b: Vector3) -> void:
	var v := b - a
	var len := v.length()
	if len < 0.001:
		return
	var y := v / len
	var x := y.cross(Vector3.FORWARD if absf(y.dot(Vector3.FORWARD)) < 0.95 else Vector3.RIGHT).normalized()
	var z := x.cross(y)
	mi.transform = Transform3D(Basis(x, y * len, z), (a + b) * 0.5)

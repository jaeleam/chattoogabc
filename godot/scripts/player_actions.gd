class_name PlayerActions
extends Node3D
## What the player does with their hands: the hotbar (1-8, mouse wheel), the item held in view,
## using it (left click), interacting (E), placing and packing up camp pieces (R turns, X packs up),
## drinking and filling the gourd at water, and the torch and fire light.
## Camp placement follows Driftwright's camp: a green or red ghost where you look, level ground only,
## and here also never on the ways up, trails or streams (map-data's keep-clear map) or past the edge.

const REACH := 3.5
const PLACE_REACH := 7.0
const PICKUP_LAYER := 4
const CAMP_LAYER := 8

var player: TestWalker
var places: Places
var pickups: Pickups
var bounds: PackedVector2Array
var prompt := ""                     # shown in the middle of the HUD
signal sleep_started

var _held: Node3D
var _held_id := ""
var _ghost: Node3D
var _ghost_id := ""
var _ghost_ok := false
var _ghost_xf := Transform3D.IDENTITY
var _yaw := 0.0
var _torch: OmniLight3D
var _camp_root: Node3D
var _fit_cache := {}


func setup(p: TestWalker, pl: Places, pk: Pickups, poly: PackedVector2Array) -> void:
	player = p
	places = pl
	pickups = pk
	bounds = poly
	_camp_root = Node3D.new()
	_camp_root.name = "Camp"
	get_parent().add_child.call_deferred(_camp_root)
	_torch = OmniLight3D.new()
	_torch.light_color = Color(1.0, 0.72, 0.42)
	_torch.light_energy = 1.6
	_torch.omni_range = 14.0
	_torch.shadow_enabled = true
	_torch.visible = false
	_torch.position = Vector3(0.35, -0.1, -0.5)
	player.camera.add_child(_torch)
	GS.changed.connect(_refresh_held)
	_refresh_held.call_deferred()
	rebuild_camp.call_deferred()


func _unhandled_input(event: InputEvent) -> void:
	if GS.ui_open:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var k: int = event.physical_keycode
		if k >= KEY_1 and k <= KEY_8 and not (player.flying and k <= KEY_3):
			GS.set_active(k - KEY_1)
		elif k == KEY_E:
			_interact()
		elif k == KEY_R and _ghost:
			_yaw += PI / 8.0
		elif k == KEY_X:
			_pack_up()
		elif k == KEY_F9:
			GS.give_all()
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			GS.set_active(GS.active - 1)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			GS.set_active(GS.active + 1)
		elif event.button_index == MOUSE_BUTTON_LEFT and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			_use()


func _process(delta: float) -> void:
	if not player:
		return
	_update_ghost()
	_update_prompt()
	if _vm:
		_tick_swing(delta)
		_vm.visible = not GS.ui_open and not player.flying and not player.third_person
	var it := GS.active_item()
	_torch.visible = it.get("type") == "light"
	_torch.light_energy = 1.5 + 0.15 * sin(Time.get_ticks_msec() * 0.013) + 0.1 * sin(Time.get_ticks_msec() * 0.031)


# --- Held item ---------------------------------------------------------------------
# The art chat's first-person right hand (fp_hand_right.glb: wrist at the origin, fingers +Y, palm +X,
# thumb toward -Z) holds the item on its "hand" bone. Hafted things use the grip_haft pose, held like
# Skyrim (haft near upright at the right, head high); stones and small things use grip_stone.
# Drawn at true size: Joe found the first pass (30% over) too big on screen.

const HAND_SCALE := 1.25     # Joe (Nov 30): the hand bigger; the tools keep their size (they're scaled back below)
const HAFT_ITEMS := ["wooden_spear", "hafted_hammerstone", "digging_stick", "torch", "stick", "sapling"]
const GRIP_AT := {"wooden_spear": 0.18, "hafted_hammerstone": 0.22, "digging_stick": 0.3, "torch": 0.25}
const FIST := Vector3(0.035, 0.085, 0.0)       # centre of the closed fist, in the hand model's space
const SPEAR_LEFT := 0.62                       # metres up the shaft from the right hand to the left
# The hand in the viewmodel pivot's space: fingers ahead (-Z), palm left, thumb up (+Y), so a haft held
# in the fist runs along the pivot's +Y, from the fist (the pivot's origin) to the head.
const HAND_BASIS := Basis(Vector3(-1, 0, 0), Vector3(0, 0, -1), Vector3(0, -1, 0))
const MIRROR := Basis(Vector3(-1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, 1))

var _vm: Node3D                 # the viewmodel pivot: the fist, with the held item's length along +Y
var _hand: Node3D
var _hand_anim: AnimationPlayer
var _grip: Node3D
var _left: Node3D               # the left hand, only for two-handed things (the spear)
var _left_anim: AnimationPlayer
var _vm_rest := Transform3D.IDENTITY


func _hand_xf() -> Transform3D:
	var b := HAND_BASIS.scaled(Vector3.ONE * HAND_SCALE)
	return Transform3D(b, -(b * FIST))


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
				# Art note: the skin reads flat and yellow; pull it toward the body's olive-tan.
				t.albedo_color = t.albedo_color * Color(0.86, 0.76, 0.66)
				t.roughness = maxf(t.roughness, 0.72)
				# Joe: "looks like it's missing a chunk": draw both sides, so gaps in the scan don't show through.
				t.cull_mode = BaseMaterial3D.CULL_DISABLED
				m.set_surface_override_material(si, t)
		_forearm(m, h)
	return h


## The art's hand is cut 17 cm below the wrist; carry the forearm on off the bottom of the screen so the
## cut end never shows.
func _forearm(m: MeshInstance3D, root: Node3D) -> void:
	var sks := root.find_children("*", "Skeleton3D", true, false)
	if sks.is_empty():
		return
	var sk := sks[0] as Skeleton3D
	var att := BoneAttachment3D.new()
	att.bone_name = "forearm"
	sk.add_child(att)
	var bi := sk.find_bone("forearm")
	var holder := Node3D.new()
	if bi >= 0:
		holder.transform = sk.get_bone_global_rest(bi).affine_inverse()
	att.add_child(holder)
	var arm := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.031
	cm.bottom_radius = 0.042
	cm.height = 0.42
	cm.radial_segments = 12
	arm.mesh = cm
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.58, 0.42, 0.31)
	mat.roughness = 0.8
	arm.material_override = mat
	arm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	arm.position = Vector3(0.005, -0.08 - 0.21, -0.004)    # from just above the cut, back toward the elbow
	holder.add_child(arm)


func _make_hand() -> void:
	_vm = Node3D.new()
	player.camera.add_child(_vm)
	_hand = _load_hand("res://assets/models/viewmodel/fp_hand_right.glb")
	if not _hand:
		return
	_hand.transform = _hand_xf()
	_vm.add_child(_hand)
	var aps := _hand.find_children("*", "AnimationPlayer", true, false)
	if not aps.is_empty():
		_hand_anim = aps[0]
	var sks := _hand.find_children("*", "Skeleton3D", true, false)
	if not sks.is_empty():
		var sk := sks[0] as Skeleton3D
		var att := BoneAttachment3D.new()
		att.bone_name = "hand"
		sk.add_child(att)
		# Items are placed in the hand model's own space (fingers +Y, palm +X), so undo the bone's rest
		# orientation under the attachment.
		_grip = Node3D.new()
		var bi := sk.find_bone("hand")
		if bi >= 0:
			_grip.transform = sk.get_bone_global_rest(bi).affine_inverse()
		att.add_child(_grip)
	_left = _load_hand("res://assets/models/viewmodel/fp_hand_left.glb")
	if _left:
		# The left hand is the right one mirrored, so mirror its placement too: thumb up the shaft, on the left.
		var r := _hand_xf()
		_left.transform = Transform3D(MIRROR * r.basis * MIRROR, MIRROR * r.origin + Vector3(0, SPEAR_LEFT, 0))
		_left.visible = false
		_vm.add_child(_left)
		var la := _left.find_children("*", "AnimationPlayer", true, false)
		if not la.is_empty():
			_left_anim = la[0]


func _pose(anim: String, ap: AnimationPlayer = null) -> void:
	if ap == null:
		ap = _hand_anim
	if ap and ap.has_animation(anim):
		ap.play(anim)
		ap.seek(ap.get_animation(anim).length, true)
		ap.pause()


## Where the viewmodel rests for what you hold (camera space).
func _rest_for(id: String) -> Transform3D:
	if id == "wooden_spear":
		# Two hands, low and ahead: right hand at the rear by your hip, left hand up the shaft, point forward.
		return Transform3D(Basis.from_euler(Vector3(deg_to_rad(-82), deg_to_rad(4), deg_to_rad(8))), Vector3(0.21, -0.25, -0.42))
	if id in HAFT_ITEMS:
		# Held like Skyrim: haft near upright at the right, head high, leaning a little ahead and inward.
		return Transform3D(Basis.from_euler(Vector3(deg_to_rad(-18), 0, deg_to_rad(10))), Vector3(0.24, -0.25, -0.5))
	return Transform3D(Basis.from_euler(Vector3(deg_to_rad(-10), 0, deg_to_rad(6))), Vector3(0.22, -0.2, -0.45))


func _refresh_held() -> void:
	var id := GS.active_id()
	if id == _held_id and (_held or id == ""):
		return
	_held_id = id
	if _held:
		_held.queue_free()
		_held = null
	if not _hand:
		_make_hand()
	_vm_rest = _rest_for(id)
	sw_t = -1.0
	_vm.transform = _vm_rest
	# The spear is held underhand from below (forearms down, fingers over the shaft): roll both hands
	# half a turn around the shaft.
	var roll := Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO) if id == "wooden_spear" else Transform3D.IDENTITY
	if _hand:
		_hand.transform = roll * _hand_xf()
	if _left:
		_left.visible = id == "wooden_spear"
		var r := _hand_xf()
		_left.transform = Transform3D(Basis(Vector3.UP, PI), Vector3(-0.045, SPEAR_LEFT, 0.0)) * Transform3D(MIRROR * r.basis * MIRROR, MIRROR * r.origin)
		_pose("grip_haft", _left_anim)
	var it := Items.get_item(id)
	if it.is_empty() or it.get("type") == "wear":
		_pose("open")
		return
	_held = Node3D.new()
	# The hand is drawn at HAND_SCALE; scale the item back so it shows at its own size.
	var model := fitted(String(it.model), float(it.hold) / HAND_SCALE)
	_held.add_child(model)
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if id in HAFT_ITEMS:
		_pose("grip_haft")
		_held.transform = _haft_transform(model, float(GRIP_AT.get(id, 0.3)))
	else:
		_pose("grip_stone")
		_held.position = Vector3(0.05, 0.075, 0.0)
	if _grip:
		_grip.add_child(_held)
	else:
		_held.position = Vector3(0.32, -0.34, -0.7)
		player.camera.add_child(_held)


# --- Swings (Driftwright's moveset system, v027) --------------------------------------
# Every swing is keyframed in parts: a WIND-UP you can read, a fast STRIKE (eases in hard), a FOLLOW-THROUGH
# past the target, and a RECOVERY back to rest. A key: [seconds, HAND position, HEAD position, part], in view
# space (x right, y up, -z ahead). The weapon is aimed from hand to head each frame; the head bows out ahead
# of you, so every blow sweeps across the view. The camera leans into the blow.
# Seven Sages: hammer moves for the hammerstones (big overhead blows), axe moves for the digging stick, sword
# moves for torches, sticks and saplings. The spear thrusts instead (two hands, straight ahead).
const W_ := "wind"
const S_ := "strike"
const F_ := "follow"
const MOVES := {
	"sword": [
		[[0.09, Vector3(0.32, -0.12, -0.62), Vector3(0.55, 0.42, -1.07), W_], [0.07, Vector3(0.05, -0.3, -0.6), Vector3(-0.42, 0.0, -0.9), S_], [0.07, Vector3(-0.15, -0.4, -0.55), Vector3(-0.75, -0.35, -0.75), F_]],
		[[0.09, Vector3(-0.12, -0.1, -0.62), Vector3(-0.5, 0.42, -1.07), W_], [0.07, Vector3(0.12, -0.3, -0.6), Vector3(0.55, 0.0, -0.9), S_], [0.07, Vector3(0.32, -0.4, -0.55), Vector3(0.85, -0.3, -0.75), F_]],
		[[0.1, Vector3(0.3, -0.3, -0.62), Vector3(0.2, -0.2, -1.34), W_], [0.06, Vector3(0.12, -0.22, -0.72), Vector3(-0.02, -0.1, -1.5), S_], [0.05, Vector3(0.12, -0.22, -0.78), Vector3(-0.02, -0.1, -1.55), F_]],
	],
	"axe": [
		[[0.13, Vector3(0.32, -0.08, -0.62), Vector3(0.55, 0.5, -1.07), W_], [0.08, Vector3(0.05, -0.3, -0.6), Vector3(-0.45, -0.05, -0.9), S_], [0.08, Vector3(-0.15, -0.42, -0.55), Vector3(-0.75, -0.45, -0.75), F_]],
		[[0.13, Vector3(-0.12, -0.06, -0.62), Vector3(-0.5, 0.5, -1.07), W_], [0.08, Vector3(0.12, -0.3, -0.6), Vector3(0.58, -0.05, -0.9), S_], [0.08, Vector3(0.32, -0.42, -0.55), Vector3(0.85, -0.4, -0.75), F_]],
		[[0.15, Vector3(0.2, 0.08, -0.62), Vector3(0.22, 0.85, -0.92), W_], [0.08, Vector3(0.08, -0.1, -0.55), Vector3(-0.02, -0.3, -1.25), S_], [0.08, Vector3(0.05, -0.32, -0.55), Vector3(-0.05, -0.7, -1.05), F_]],
	],
	"hammer": [
		[[0.22, Vector3(0.2, 0.05, -0.62), Vector3(0.22, 0.95, -0.87), W_], [0.11, Vector3(0.08, -0.12, -0.55), Vector3(-0.02, -0.42, -1.35), S_], [0.1, Vector3(0.05, -0.34, -0.55), Vector3(-0.05, -0.85, -1.1), F_]],
		[[0.2, Vector3(0.35, -0.2, -0.62), Vector3(0.95, 0.1, -0.97), W_], [0.12, Vector3(0.05, -0.3, -0.6), Vector3(-0.6, -0.05, -1.0), S_], [0.1, Vector3(-0.2, -0.38, -0.5), Vector3(-1.0, -0.15, -0.6), F_]],
		[[0.28, Vector3(0.18, 0.1, -0.62), Vector3(0.18, 1.05, -0.80), W_], [0.1, Vector3(0.08, -0.2, -0.55), Vector3(-0.02, -0.6, -1.3), S_], [0.14, Vector3(0.08, -0.22, -0.55), Vector3(-0.02, -0.64, -1.3), F_]],
	],
}
const MOVESET := {"hammerstone": "hammer", "hafted_hammerstone": "hammer", "digging_stick": "axe"}
const SHOULDER := Vector3(0.38, -0.65, 0.15)   # your right shoulder in view space: the forearm trails back to it
const RECOVER := {"sword": 0.16, "axe": 0.2, "hammer": 0.3}
const STAMINA_COST := {"sword": 6.0, "axe": 8.0, "hammer": 10.0, "spear": 8.0}

var sw_keys: Array = []
var sw_t := -1.0
var _combo := 0
var _swing_cd := 0.0
var _thrust_t := -1.0


func _attack() -> void:
	var id := GS.active_id()
	if _swing_cd > 0.0 or sw_t >= 0.0 or _thrust_t >= 0.0:
		return
	var kind := "spear" if id == "wooden_spear" else String(MOVESET.get(id, "sword"))
	if not GS.spend_stamina(float(STAMINA_COST.get(kind, 6.0))):
		GS.say("Too tired to swing", Color(1, 0.6, 0.4))
		return
	if kind == "spear":
		_thrust_t = 0.0
		_swing_cd = 0.55
		return
	var hit := _swing_kind(kind, _combo)
	_combo = (_combo + 1) % 3
	_swing_cd = hit + float(RECOVER.get(kind, 0.2)) + 0.05


## Starts a swing; returns the seconds until its blow lands.
func _swing_kind(kind: String, step: int) -> float:
	var keys: Array = (MOVES[kind] as Array)[step % 3]
	var L := 0.8
	sw_keys = [[0.0, _vm.position, _vm.position + _vm.transform.basis.y.normalized() * L, "rest"]]
	var acc := 0.0
	var t_hit := 0.0
	var side := 0.0
	for k in keys:
		acc += float(k[0])
		sw_keys.append([acc, k[1], k[2], k[3]])
		if k[3] == S_:
			t_hit = acc
			side = signf((k[2] as Vector3).x - (keys[0][2] as Vector3).x)
	var rec: float = RECOVER.get(kind, 0.2)
	sw_keys.append([acc + rec, _vm_rest.origin, _vm_rest.origin + _vm_rest.basis.y.normalized() * L, "rec"])
	sw_t = 0.0
	var lean := create_tween()
	lean.tween_interval(maxf(0.0, t_hit - 0.06))
	lean.tween_property(player.camera, "rotation:z", -side * (0.035 if kind == "sword" else 0.05), 0.08)
	lean.tween_property(player.camera, "rotation:z", 0.0, 0.22).set_trans(Tween.TRANS_SINE)
	return t_hit


func _tick_swing(delta: float) -> void:
	_swing_cd = maxf(0.0, _swing_cd - delta)
	if _thrust_t >= 0.0:
		_tick_thrust(delta)
		return
	if sw_t < 0.0:
		# At rest: a little walking sway.
		var sway := Vector3(0, sin(Time.get_ticks_msec() * 0.008) * 0.006, 0) * clampf(Vector2(player.velocity.x, player.velocity.z).length() / 3.0, 0.0, 1.0)
		_vm.transform = Transform3D(_vm_rest.basis, _vm_rest.origin + sway)
		return
	sw_t += delta
	var last: Array = sw_keys[sw_keys.size() - 1]
	if sw_t >= float(last[0]):
		sw_t = -1.0
		_vm.transform = _vm_rest
		return
	var i := 1
	while i < sw_keys.size() - 1 and sw_t > float(sw_keys[i][0]):
		i += 1
	var a: Array = sw_keys[i - 1]
	var b: Array = sw_keys[i]
	var u := clampf((sw_t - float(a[0])) / maxf(0.001, float(b[0]) - float(a[0])), 0.0, 1.0)
	var part: String = b[3]
	var e := u * u * u if part == S_ else (sin(u * PI * 0.5) if part != "rec" else (1.0 - cos(u * PI)) * 0.5)
	if part == "rec":
		_vm.transform = _vm.transform.interpolate_with(_vm_rest, minf(1.0, e + delta * 6.0))
		return
	var hand: Vector3 = (a[1] as Vector3).lerp(b[1], e)
	var bow: Vector3 = ((a[2] as Vector3) + (b[2] as Vector3)) * 0.5 + Vector3(0, 0, -0.3)
	var h0: Vector3 = (a[2] as Vector3).lerp(bow, e)
	var h1: Vector3 = bow.lerp(b[2], e)
	var head: Vector3 = h0.lerp(h1, e)
	var y := (head - hand).normalized()
	var arm := SHOULDER - hand
	var z := arm - y * arm.dot(y)
	if z.length() < 0.01:
		z = _vm.transform.basis.z
	z = z.normalized()
	var x := y.cross(z).normalized()
	z = x.cross(y).normalized()
	_vm.transform = Transform3D(Basis(x, y, z), hand)


## The spear: draw back a hand's breadth, drive it straight ahead along the shaft, and recover.
func _tick_thrust(delta: float) -> void:
	_thrust_t += delta
	var t := _thrust_t
	var d := 0.0
	if t < 0.12:
		d = -0.12 * sin(t / 0.12 * PI * 0.5)                         # wind back
	elif t < 0.22:
		var u := (t - 0.12) / 0.1
		d = lerpf(-0.12, 0.62, u * u * u)                            # the thrust, hard
	elif t < 0.3:
		d = 0.62                                                     # hold at full reach
	elif t < 0.55:
		d = lerpf(0.62, 0.0, (1.0 - cos((t - 0.3) / 0.25 * PI)) * 0.5)   # recover
	else:
		_thrust_t = -1.0
		_vm.transform = _vm_rest
		return
	var fwd := _vm_rest.basis.y.normalized()
	_vm.transform = Transform3D(_vm_rest.basis, _vm_rest.origin + fwd * d + Vector3(0, -0.03 * absf(d), 0))


## Lines a long item's length up with the fist (hand-local Z, head toward the thumb), gripped at
## `at` of its length from the butt. Finds the head as the thicker end of the mesh.
func _haft_transform(model: Node3D, at: float) -> Transform3D:
	var aabb := _aabb(model)
	var axis := 0
	if aabb.size.y > aabb.size[axis]:
		axis = 1
	if aabb.size.z > aabb.size[axis]:
		axis = 2
	var head_sign := _thick_end(model, axis, aabb)
	var long_dir := Vector3.ZERO
	long_dir[axis] = 1.0
	# Map the item's head direction onto -Z of the hand (the thumb side, which points up in the grip).
	var from := long_dir * head_sign
	var to := Vector3(0, 0, -1)
	var b := Basis(Quaternion(from, to))
	var length := aabb.size[axis]
	var c := aabb.get_center()
	var grip_pt := c - long_dir * head_sign * length * (0.5 - at)   # 'at' of the way from the butt
	var fist := Vector3(0.035, 0.085, 0.0)                            # centre of the closed fist
	return Transform3D(b, fist - b * grip_pt)


func _thick_end(model: Node3D, axis: int, aabb: AABB) -> float:
	var lo := aabb.position[axis]
	var hi := lo + aabb.size[axis]
	var spread_lo := 0.0
	var spread_hi := 0.0
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		var xf := model.global_transform.affine_inverse() * m.global_transform if m.is_inside_tree() else _local_xf(model, m)
		for si in m.mesh.get_surface_count():
			var verts: PackedVector3Array = m.mesh.surface_get_arrays(si)[Mesh.ARRAY_VERTEX]
			for vi in range(0, verts.size(), 7):
				var v := xf * verts[vi]
				var t := (v[axis] - lo) / maxf(hi - lo, 0.001)
				var r := Vector2(v[(axis + 1) % 3] - aabb.get_center()[(axis + 1) % 3], v[(axis + 2) % 3] - aabb.get_center()[(axis + 2) % 3]).length()
				if t < 0.2:
					spread_lo = maxf(spread_lo, r)
				elif t > 0.8:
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


## A model scaled so its longest side is `size` meters, centred, resting on y = 0.
func fitted(path: String, size: float) -> Node3D:
	var inst: Node3D = (load(path) as PackedScene).instantiate()
	var holder := Node3D.new()
	holder.add_child(inst)
	var aabb := _aabb(inst)
	var longest := maxf(aabb.size.x, maxf(aabb.size.y, aabb.size.z))
	var s := size / maxf(longest, 0.001)
	inst.scale = Vector3.ONE * s
	var c := aabb.get_center() * s
	inst.position = Vector3(-c.x, -aabb.position.y * s, -c.z)
	return holder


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


# --- Using and interacting ---------------------------------------------------------

func _use() -> void:
	var s := GS.active_slot()
	if s.is_empty():
		return
	var it := Items.get_item(s.id)
	match String(it.get("type")):
		"camp":
			_place()
		"water":
			var w := places.water_at(player.global_position)
			if w != "":
				s["charges"] = int(it.charges)
				GS.say("Filled the gourd at %s" % w, Color(0.6, 0.85, 1.0))
			elif int(s.get("charges", 0)) > 0:
				s["charges"] = int(s.charges) - 1
				GS.drink(float(it.drink))
				GS.say("You drink from the gourd (%d left)" % s.charges, Color(0.6, 0.85, 1.0))
			else:
				GS.say("The gourd is empty. Fill it at water.", Color(1, 0.6, 0.4))
			GS.changed.emit()
		"tool", "weapon", "light", "res":
			if s.id in HAFT_ITEMS or Items.get_item(s.id).get("type") in ["tool", "weapon"]:
				_attack()
		_:
			pass


func _look_hit(reach: float, mask: int) -> Dictionary:
	var cam := player.camera
	var from := cam.global_position
	var q := PhysicsRayQueryParameters3D.create(from, from - cam.global_transform.basis.z * reach, mask)
	q.exclude = [player.get_rid()]
	return player.get_world_3d().direct_space_state.intersect_ray(q)


## What you're looking at to interact with: the crosshair ray first, then the nearest pickup within
## 0.8 m of the spot on the ground you're looking at, so small stones and sticks are easy to grab.
func _look_target() -> Dictionary:
	var hit := _look_hit(REACH, PICKUP_LAYER | CAMP_LAYER)
	if not hit.is_empty():
		return hit
	var ground := _look_hit(REACH + 0.5, 1)
	if ground.is_empty():
		return {}
	var q := PhysicsShapeQueryParameters3D.new()
	var sph := SphereShape3D.new()
	sph.radius = 0.8
	q.shape = sph
	q.transform = Transform3D(Basis.IDENTITY, ground.position)
	q.collision_mask = PICKUP_LAYER
	var best := {}
	var best_d := 1e9
	for r in player.get_world_3d().direct_space_state.intersect_shape(q, 8):
		var d: float = (r.collider as Node3D).global_position.distance_to(ground.position)
		if d < best_d:
			best_d = d
			best = {"collider": r.collider}
	return best


## The ground under the crosshair, looking through camp pieces (so a bedroll can go inside the tent).
func _ground_hit(reach: float) -> Dictionary:
	var cam := player.camera
	var from := cam.global_position
	var q := PhysicsRayQueryParameters3D.create(from, from - cam.global_transform.basis.z * reach, 1)
	var ex: Array[RID] = [player.get_rid()]
	for b in _camp_root.get_children():
		if b is CollisionObject3D:
			ex.append((b as CollisionObject3D).get_rid())
	q.exclude = ex
	return player.get_world_3d().direct_space_state.intersect_ray(q)


func _interact() -> void:
	var hit := _look_target()
	if not hit.is_empty():
		var c: Object = hit.collider
		if c.has_meta("pickup"):
			var id: String = c.get_meta("pickup")
			var left := GS.add_item(id, int(c.get_meta("n")))
			if left == 0:
				GS.picked[c.get_meta("key")] = true
				GS.picked_up(id, int(c.get_meta("n")))
				c.queue_free()
			else:
				GS.say("No room in your pack", Color(1, 0.6, 0.4))
			return
		if c.has_meta("camp"):
			_use_camp(c)
			return
	var w := places.water_at(player.global_position)
	if w != "":
		GS.drink(20.0)
		GS.say("You drink from %s" % w, Color(0.6, 0.85, 1.0))


func _use_camp(c: Object) -> void:
	var id: String = c.get_meta("camp")
	var it := Items.get_item(id)
	var at: Vector3 = (c as Node3D).global_position
	if it.get("sleep", false) or id == "fibre_tent":
		# Sleep on a bedroll, or lie down in a tent; a bedroll laid inside a tent is the best night.
		var tent := id == "fibre_tent" or _camp_near(at, "fibre_tent", 1.8)
		var roll := id == "reed_bedroll" or _camp_near(at, "reed_bedroll", 1.8)
		GS.bed = [at.x, at.y, at.z]
		GS.stamina = GS.MAX_STAMINA
		GS.health = minf(GS.MAX_HEALTH, GS.health + (60.0 if tent and roll else (30.0 if roll else 20.0)))
		GS.save_game(player.global_position, player.rotation.y)
		sleep_started.emit()
		var how := "in the tent on your bedroll" if tent and roll else ("in the tent" if tent else "on your bedroll")
		GS.say("You sleep %s. Game saved; you'll wake here." % how, Color(0.95, 0.8, 0.45))
		if tent and not roll:
			GS.say("Lay your bedroll inside the tent to sleep better.", Color(0.85, 0.8, 0.6))
	elif it.get("rest", false):
		GS.stamina = GS.MAX_STAMINA
		GS.health = minf(GS.MAX_HEALTH, GS.health + 10.0)
		GS.say("You rest.", Color(0.95, 0.8, 0.45))
	else:
		GS.say("Warm by the fire.", Color(0.95, 0.8, 0.45))


func _camp_near(p: Vector3, id: String, r: float) -> bool:
	for d in GS.placed:
		if d.id == id and Vector2(d.pos[0] - p.x, d.pos[2] - p.z).length() < r:
			return true
	return false


func _update_prompt() -> void:
	prompt = ""
	var hit := _look_target()
	if not hit.is_empty():
		var c: Object = hit.collider
		if c.has_meta("pickup"):
			prompt = "[E] Pick up %s" % Items.item_name(c.get_meta("pickup"))
		elif c.has_meta("camp"):
			var it := Items.get_item(c.get_meta("camp"))
			var cid: String = c.get_meta("camp")
			var verb := "Sleep (save)" if it.get("sleep", false) else ("Lie down and sleep (save)" if cid == "fibre_tent" else ("Rest" if it.get("rest", false) else "Warm up"))
			prompt = "[E] %s   [X] Pack up %s" % [verb, it.name]
		return
	var s := GS.active_slot()
	if not s.is_empty() and Items.get_item(s.id).get("type") == "water":
		var w := places.water_at(player.global_position)
		prompt = "[Click] Fill the gourd" if w != "" else ("[Click] Drink (%d left)" % int(s.get("charges", 0)))
		return
	if places.water_at(player.global_position) != "":
		prompt = "[E] Drink"
	elif _ghost:
		prompt = "[Click] Place   [R] Turn" if _ghost_ok else "Not here: find level, open ground off the trails"


# --- Camp pieces -------------------------------------------------------------------

func _update_ghost() -> void:
	var it := GS.active_item()
	if it.get("type") != "camp" or GS.ui_open:
		_clear_ghost()
		return
	if _ghost_id != GS.active_id():
		_clear_ghost()
		_ghost = fitted(String(it.get("placed_model", it.model)), float(it.size))
		_ghost_id = GS.active_id()
		get_parent().add_child(_ghost)
		var mat := StandardMaterial3D.new()
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		for mi in _ghost.find_children("*", "MeshInstance3D", true, false):
			(mi as MeshInstance3D).material_override = mat
			(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var hit := _ground_hit(PLACE_REACH)
	_ghost.visible = not hit.is_empty()
	if hit.is_empty():
		_ghost_ok = false
		return
	var at: Vector3 = hit.position
	var n: Vector3 = hit.normal
	_ghost_ok = n.y > 0.82 and at.distance_to(player.global_position) > 1.2 and not pickups.kept_clear(at.x, at.z) \
		and (bounds.is_empty() or Geometry2D.is_point_in_polygon(Vector2(at.x, at.z), bounds))
	_ghost_xf = Transform3D(Basis(Vector3.UP, player.rotation.y + _yaw), at)
	_ghost.global_transform = _ghost_xf
	var col := Color(0.4, 1.0, 0.55, 0.4) if _ghost_ok else Color(1.0, 0.3, 0.25, 0.4)
	for mi in _ghost.find_children("*", "MeshInstance3D", true, false):
		((mi as MeshInstance3D).material_override as StandardMaterial3D).albedo_color = col


func _clear_ghost() -> void:
	if _ghost:
		_ghost.queue_free()
	_ghost = null
	_ghost_id = ""


func _place() -> void:
	if not _ghost or not _ghost_ok:
		GS.say("Not there: find level, open ground off the trails and streams.", Color(1, 0.6, 0.4))
		return
	var id := GS.active_id()
	GS.remove(id, 1)
	var o := _ghost_xf.origin
	GS.placed.append({"id": id, "pos": [o.x, o.y, o.z], "yaw": _ghost_xf.basis.get_euler().y})
	_spawn_camp(GS.placed.size() - 1)
	GS.say("%s set up. X packs it away." % Items.item_name(id), Color(0.95, 0.8, 0.45))
	_clear_ghost()


func _pack_up() -> void:
	var hit := _look_hit(REACH, CAMP_LAYER)
	if hit.is_empty() or not hit.collider.has_meta("camp"):
		return
	var idx: int = hit.collider.get_meta("index")
	var id: String = hit.collider.get_meta("camp")
	if GS.add_item(id, 1) > 0:
		GS.say("No room in your pack", Color(1, 0.6, 0.4))
		return
	GS.placed.remove_at(idx)
	rebuild_camp()
	GS.say("Packed up the %s" % Items.item_name(id))


func rebuild_camp() -> void:
	for c in _camp_root.get_children():
		c.queue_free()
	for i in GS.placed.size():
		_spawn_camp(i)


func _spawn_camp(i: int) -> void:
	var d: Dictionary = GS.placed[i]
	var it := Items.get_item(d.id)
	var body := StaticBody3D.new()
	# You can walk into the tent and onto a bedroll; only the fire pit's stones are solid.
	body.collision_layer = CAMP_LAYER | (1 if d.id == "fire_pit" else 0)
	body.set_meta("camp", d.id)
	body.set_meta("index", i)
	body.position = Vector3(d.pos[0], d.pos[1], d.pos[2])
	body.rotation.y = float(d.yaw)
	var model := fitted(String(it.get("placed_model", it.model)), float(it.size))
	body.add_child(model)
	var aabb := _aabb(model)
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(maxf(aabb.size.x, 0.3), maxf(minf(aabb.size.y, 2.5), 0.15), maxf(aabb.size.z, 0.3))
	cs.shape = box
	cs.position = aabb.get_center()
	body.add_child(cs)
	if it.has("light_range"):
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.65, 0.35)
		l.omni_range = float(it.light_range)
		l.light_energy = 2.0
		l.position = Vector3(0, 0.6, 0)
		body.add_child(l)
	_camp_root.add_child(body)


## Warmth from camp pieces near a point (for the cold system, when it's on).
func shelter_warmth(p: Vector3) -> float:
	var w := 0.0
	for d in GS.placed:
		var it := Items.get_item(d.id)
		if it.has("warmth") and p.distance_to(Vector3(d.pos[0], d.pos[1], d.pos[2])) < 5.0:
			w += float(it.warmth)
	if GS.active_item().get("type") == "light":
		w += 6.0
	return w

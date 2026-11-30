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

var _held: Node3D
var _held_id := ""
var _swing := 0.0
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
	if _hand:
		_swing = maxf(0.0, _swing - delta * 3.0)
		var bob := Basis(Vector3.RIGHT, deg_to_rad(-40.0 * sin(_swing * PI)))
		var sway := Vector3(0, sin(Time.get_ticks_msec() * 0.008) * 0.006, 0) * clampf(Vector2(player.velocity.x, player.velocity.z).length() / 3.0, 0.0, 1.0)
		_hand.transform = Transform3D(bob * _hand_rest.basis, _hand_rest.origin + sway + Vector3(0, 0, 0.08 * sin(_swing * PI)))
		_hand.visible = not GS.ui_open and not player.flying and not player.third_person
	var it := GS.active_item()
	_torch.visible = it.get("type") == "light"
	_torch.light_energy = 1.5 + 0.15 * sin(Time.get_ticks_msec() * 0.013) + 0.1 * sin(Time.get_ticks_msec() * 0.031)


# --- Held item ---------------------------------------------------------------------
# The art chat's first-person right hand (fp_hand_right.glb: wrist at the origin, fingers +Y, palm +X,
# thumb toward -Z) holds the item on its "hand" bone. Hafted things use the grip_haft pose, held like
# Skyrim (haft near upright at the right, head high); stones and small things use grip_stone.
# Drawn at true size: Joe found the first pass (30% over) too big on screen.

const HAND_SCALE := 1.0      # Joe (Nov 29): tools 25% smaller than the first pass (was 1.3)
const HAFT_ITEMS := ["wooden_spear", "hafted_hammerstone", "digging_stick", "torch", "stick", "sapling"]
const GRIP_AT := {"wooden_spear": 0.42, "hafted_hammerstone": 0.22, "digging_stick": 0.3, "torch": 0.25}

var _hand: Node3D
var _hand_anim: AnimationPlayer
var _grip: Node3D
var _hand_rest := Transform3D.IDENTITY


func _make_hand() -> void:
	var scene := load("res://assets/models/viewmodel/fp_hand_right.glb") as PackedScene
	if not scene:
		return
	_hand = scene.instantiate()
	# Fingers forward and a little up, palm facing left: a handshake grip, so a haft runs up through the fist.
	var y := Vector3(0.0, 0.35, -1.0).normalized()
	var x := Vector3(-1.0, 0.0, -0.15).normalized()
	var z := x.cross(y).normalized()
	x = y.cross(z).normalized()
	_hand_rest = Transform3D(Basis(x, y, z).scaled(Vector3.ONE * HAND_SCALE), Vector3(0.27, -0.29, -0.43))
	_hand.transform = _hand_rest
	player.camera.add_child(_hand)
	for mi in _hand.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# Art note: the hand's skin reads flat and yellow; pull it toward the body's olive-tan.
		for si in m.mesh.get_surface_count():
			var mat := m.mesh.surface_get_material(si)
			if mat is StandardMaterial3D:
				var t := (mat as StandardMaterial3D).duplicate() as StandardMaterial3D
				t.albedo_color = t.albedo_color * Color(0.86, 0.76, 0.66)
				t.roughness = maxf(t.roughness, 0.72)
				m.set_surface_override_material(si, t)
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


func _pose(anim: String) -> void:
	if _hand_anim and _hand_anim.has_animation(anim):
		_hand_anim.play(anim)
		_hand_anim.seek(_hand_anim.get_animation(anim).length, true)
		_hand_anim.pause()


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
	var it := Items.get_item(id)
	if it.is_empty() or it.get("type") == "wear":
		_pose("open")
		return
	_held = Node3D.new()
	var model := fitted(String(it.model), float(it.hold))
	_held.add_child(model)
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if id in HAFT_ITEMS:
		_pose("grip_haft")
		_held.transform = _haft_transform(model, float(GRIP_AT.get(id, 0.3)))
	else:
		_pose("grip_stone")
		_held.position = Vector3(0.05, 0.075, 0.0) / HAND_SCALE * HAND_SCALE
	if _grip:
		_grip.add_child(_held)
	else:
		_held.position = Vector3(0.32, -0.34, -0.7)
		player.camera.add_child(_held)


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
		"tool", "weapon":
			if GS.spend_stamina(8.0):
				_swing = 1.0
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


func _interact() -> void:
	var hit := _look_target()
	if not hit.is_empty():
		var c: Object = hit.collider
		if c.has_meta("pickup"):
			var id: String = c.get_meta("pickup")
			var left := GS.add_item(id, int(c.get_meta("n")))
			if left == 0:
				GS.picked[c.get_meta("key")] = true
				GS.say("Picked up %s%s" % [Items.item_name(id), " x%d" % c.get_meta("n") if int(c.get_meta("n")) > 1 else ""])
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
	var it := Items.get_item(c.get_meta("camp"))
	if it.get("sleep", false):
		GS.bed = [player.global_position.x, player.global_position.y, player.global_position.z]
		GS.stamina = GS.MAX_STAMINA
		GS.health = minf(GS.MAX_HEALTH, GS.health + 25.0)
		GS.save_game(player.global_position, player.rotation.y)
		GS.say("You sleep. Game saved; you'll wake here.", Color(0.95, 0.8, 0.45))
	elif it.get("rest", false):
		GS.stamina = GS.MAX_STAMINA
		GS.health = minf(GS.MAX_HEALTH, GS.health + 10.0)
		GS.say("You rest in the tent.", Color(0.95, 0.8, 0.45))
	else:
		GS.say("Warm by the fire.", Color(0.95, 0.8, 0.45))


func _update_prompt() -> void:
	prompt = ""
	var hit := _look_target()
	if not hit.is_empty():
		var c: Object = hit.collider
		if c.has_meta("pickup"):
			prompt = "[E] Pick up %s" % Items.item_name(c.get_meta("pickup"))
		elif c.has_meta("camp"):
			var it := Items.get_item(c.get_meta("camp"))
			var verb := "Sleep (save)" if it.get("sleep", false) else ("Rest" if it.get("rest", false) else "Warm up")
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
	var hit := _look_hit(PLACE_REACH, 1)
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
	body.collision_layer = CAMP_LAYER | 1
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

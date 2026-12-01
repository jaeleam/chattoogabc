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
var _ghost_why := ""
var grass: Grass
var gather: Gather
var hunt: Node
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
		elif k == KEY_F7 and hunt:
			hunt.toggle_zones()
	elif event is InputEventMouseButton and not event.pressed:
		if event.button_index == MOUSE_BUTTON_LEFT and vm:
			var power: bool = vm.charge() >= 1.0
			var r: String = vm.release()
			if r == "spear":
				Sfx.play("swing", -4.0, 0.8)
				_swing_landed(GS.active_id(), "spear_power" if power else "spear")
		elif event.button_index == MOUSE_BUTTON_RIGHT and vm:
			vm.blocking = false
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_RIGHT and vm and vm.can_block() and player.guard_broken <= 0.0 and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			vm.blocking = true
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP:
			GS.set_active(GS.active - 1)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			GS.set_active(GS.active + 1)
		elif event.button_index == MOUSE_BUTTON_LEFT and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			_use()


func _process(delta: float) -> void:
	if not player:
		return
	_tick_fires(delta)
	_update_ghost()
	_update_prompt()
	if vm:
		vm.tick(delta)
		if _hud:
			_hud.show_charge(vm.charge())
			_hud.show_breath(player.breath / player.BREATH_MAX)
	# The torch's light comes from its flames now (fire.gd); this one only lights the way in third person.
	_torch.visible = GS.active_item().get("type") == "light" and player.third_person


# --- Held item: the hands, arms and swings live in viewmodel.gd ---------------------

const MELEE_FEEL := {"fist": [0.25, 0.035], "sword": [0.25, 0.035], "stone": [0.5, 0.06], "dig": [0.3, 0.04],
	"hammer": [1.0, 0.11], "spear": [0.5, 0.06], "spear_power": [0.7, 0.096]}
var vm: Viewmodel
var _hud: Node            # SurvivalHUD (the charge bar)


func _refresh_held() -> void:
	if not vm:
		vm = Viewmodel.new()
		vm.name = "Viewmodel"
		add_child(vm)
		vm.setup(player.camera, player)
		vm.thrown.connect(_throw_spear)
	var id := GS.active_id()
	if id != _held_id:
		# Joe: say what's in hand when it changes.
		if _held_id != "" or id != "":
			GS.say("In hand: %s" % (Items.item_name(id) if id != "" else "bare fists"), Color(0.85, 0.9, 1.0))
		_held_id = id
	vm.set_item(id)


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
		if vm and vm.press() != "":        # bare fists
			Sfx.play("swing", -8.0, 1.3)
			_swing_landed("", "fist")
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
				if vm and vm.busy():
					return
				s["charges"] = int(s.charges) - 1
				GS.drink(float(it.drink))
				if vm:
					vm.drink()          # up to the mouth (Joe: no drink animation in first person)
				GS.say("You drink from the gourd (%d left)" % s.charges, Color(0.6, 0.85, 1.0))
			else:
				GS.say("The gourd is empty. Fill it at water.", Color(1, 0.6, 0.4))
			GS.changed.emit()
		"tool", "weapon", "light", "res", "wear":
			if s.id == "fire_starter":
				var fh := _look_hit(REACH, CAMP_LAYER)
				if not fh.is_empty() and fh.collider.has_meta("camp") and fh.collider.get_meta("camp") == "fire_pit":
					_light_pit(fh.collider)
				else:
					GS.say("Click on a fire pit to light it. Light torches at a lit fire.", Color(0.85, 0.85, 0.8))
				return
			if vm and s.id == "throwing_spear":
				# Rev 3: an animal within 1.6 m under the crosshair gets a jab instead of a throw.
				var jh := _look_hit(float(Items.HUNT.get("throwing_spear", {}).get("jab", {}).get("reach_m", 1.6)) + 0.75, 16)
				if not jh.is_empty() and jh.collider.has_meta("animal"):
					if vm.jab():
						Sfx.play("swing", -6.0, 1.1)
						_swing_landed(s.id, "jab")
					return
			if vm:
				var kind := vm.press()
				if kind != "":
					Sfx.play("swing", -6.0, 1.15 if kind in ["fist", "sword"] else 0.9)
					_swing_landed(s.id, kind)
		_:
			pass


## The throwing spear leaves the hand (viewmodel's release frame): it flies from the eye along the view,
## and the hotbar loses one.
func _throw_spear(k: float) -> void:
	var cam := player.camera
	var dir := -cam.global_transform.basis.z
	var sp := Thrown.spec()
	if GS.stamina < float(sp.get("tired_below_stamina", 25)):
		var wob := deg_to_rad(float(sp.get("tired_spread_deg", 3)))
		dir = dir.rotated(cam.global_transform.basis.x, randf_range(-wob, wob)).rotated(Vector3.UP, randf_range(-wob, wob))
	Sfx.play("swing", -2.0, 0.75)
	Thrown.launch(get_tree().current_scene, cam.global_position + dir * 0.4 + cam.global_transform.basis.x * 0.15, dir, k, hunt, [player.get_rid()])
	GS.remove("throwing_spear", 1)


## A swing reaches its target: harvest a gatherable (spec tool powers), or hit an animal (hunting).
func _swing_landed(held: String, kind: String) -> void:
	var stats := Items.tool_stats(held)
	var reach := float(stats.get("reach_m", 1.2)) + 0.75      # from the eye
	if held == "":
		reach = 1.6
	var wait := {"fist": 0.12, "sword": 0.18, "spear": 0.2, "spear_power": 0.1, "jab": 0.18}.get(kind, 0.3) as float
	await get_tree().create_timer(wait).timeout
	var hit := _look_hit(reach, 1 | PICKUP_LAYER | 16)
	if not hit.is_empty() and hit.collider.has_meta("animal"):
		if hunt:
			var dmg := -1.0
			var ht: Dictionary = Items.HUNT.get("wooden_spear", {})
			if kind == "spear":
				dmg = float(ht.get("thrust", {}).get("damage", 14))
			elif kind == "spear_power":
				dmg = float(ht.get("power_thrust", {}).get("damage", 24))
			elif held == "":
				dmg = 3.0
			elif kind == "jab":
				dmg = float(Items.HUNT.get("throwing_spear", {}).get("jab", {}).get("damage", 6))
			var r: Dictionary = hunt.hit_animal(hit.collider, held if held != "" else "fists", hit.position, dmg, player.camera.global_position)
			if not r.is_empty():
				# Driftwright's MELEE_FEEL: [shake, hitstop s] per blow (sword / axe / hammer rows).
				var feel: Array = MELEE_FEEL.get(kind, [0.4, 0.05])
				player.add_shake(float(feel[0]))
				Sfx.hitstop(float(feel[1]))
		return
	if not hit.is_empty() and kind in ["stone", "hammer", "sword", "fist"]:
		# Wood and stone answer back.
		Sfx.at("block", hit.position, -10.0, 0.7 if kind in ["stone", "hammer"] else 1.0)
	if held == "":
		return
	if kind == "dig":
		var g := _ground_hit(reach)
		if not g.is_empty():
			gather.chips.emit(g.position)
			GS.say("Nothing to dig here yet (roots come with the food plants)", Color(0.85, 0.85, 0.8))
		return
	if gather and not hit.is_empty():
		gather.tool_hit(held, hit)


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
		if c.has_meta("thrown"):
			# A thrown spear lying where it landed (or its two broken halves).
			var what: String = c.get_meta("thrown")
			var id2 := "stick" if what == "broken" else "throwing_spear"
			var n2 := int(Thrown.spec().get("broken_leaves", {}).get("stick", 1)) if what == "broken" else 1
			if GS.add_item(id2, n2) == 0:
				GS.picked_up(id2, n2)
				Thrown.marks.erase(c)
				c.queue_free()
			else:
				GS.say("No room in your pack", Color(1, 0.6, 0.4))
			return
		if c.has_meta("pickup"):
			var id: String = c.get_meta("pickup")
			var left := GS.add_item(id, int(c.get_meta("n")))
			if left == 0:
				# Spec: loose sticks come back to the same spot after 30 min of play; stones never.
				GS.picked[c.get_meta("key")] = GS.play_time if id == "stick" else true
				GS.picked_up(id, int(c.get_meta("n")))
				c.queue_free()
			else:
				GS.say("No room in your pack", Color(1, 0.6, 0.4))
			return
		if c.has_meta("camp"):
			_use_camp(c)
			return
		if c.has_meta("carcass") and hunt:
			hunt.butcher(c, player)
			return
		if gather and await gather.hand(gather.identify(hit)):
			return
	# A tuft of grass where you're looking (every grass and sedge card is one).
	var g := _ground_hit(REACH)
	if grass and not g.is_empty():
		var tuft := grass.tuft_near(g.position, 1.0)
		if not tuft.is_empty():
			var from := player.global_position
			await get_tree().create_timer(0.6).timeout
			if player.global_position.distance_to(from) < 0.6:
				grass.take(tuft)
				gather._give({"grass": 2})
			return
	var w := places.water_at(player.global_position)
	if w != "":
		GS.drink(20.0)
		GS.say("You drink from %s" % w, Color(0.6, 0.85, 1.0))


func _use_camp(c: Object) -> void:
	var id: String = c.get_meta("camp")
	if id == "fire_pit":
		_tend_fire(c)
		return
	var it := Items.get_item(id)
	var at: Vector3 = (c as Node3D).global_position
	if (it.get("sleep", false) or id == "fibre_tent") and GS.COLD_ON and GS.comfort < 0.0 \
			and not (_camp_near(at, "fibre_tent", 1.8) or id == "fibre_tent") :
		GS.say("Too cold to sleep. Get warm first (a fire, or the tent with a fire close by).", Color(0.7, 0.85, 1.0))
		return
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
			if cid == "fire_pit":
				var d: Dictionary = GS.placed[int(c.get_meta("index"))]
				prompt = "Fire pit (%s, %d min of fuel)  ·  [E] %s  ·  %s[X] Pack up" % ["burning" if d.get("lit", false) else "unlit", int(d.get("fuel", 0)),
					"Add a stick" if GS.active_id() == "stick" else ("Light your torch" if GS.active_id() == "torch" and d.get("lit", false) else "Look"),
					"[Click] Light it  ·  " if GS.active_id() == "fire_starter" and not d.get("lit", false) else ""]
		elif c.has_meta("carcass") and hunt:
			var a: Dictionary = hunt.carcass_info(c)
			if not a.is_empty():
				prompt = "[E] Butcher the %s (hold still)" % String(a.s.get("name", a.id)).to_lower()
		elif gather:
			prompt = gather.prompt_for(gather.identify(hit), GS.active_id())
		if prompt != "":
			return
	if gather:
		var th := _look_hit(maxf(float(Items.tool_stats(GS.active_id()).get("reach_m", 1.2)) + 0.8, 2.5), 1)
		var info := gather.identify(th)
		if not info.is_empty():
			prompt = gather.prompt_for(info, GS.active_id())
			return
	if grass:
		var g := _ground_hit(REACH)
		if not g.is_empty() and not grass.tuft_near(g.position, 1.0).is_empty() and GS.active_item().get("type") != "camp":
			prompt = "[E] Pull grass"
	var s := GS.active_slot()
	if not s.is_empty() and Items.get_item(s.id).get("type") == "water":
		var w := places.water_at(player.global_position)
		prompt = "[Click] Fill the gourd" if w != "" else ("[Click] Drink (%d left)" % int(s.get("charges", 0)))
		return
	if places.water_at(player.global_position) != "":
		prompt = "[E] Drink"
	elif _ghost:
		prompt = "[Click] Place   [R] Turn" if _ghost_ok else "Can't place: %s" % _ghost_why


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
	# Joe (Nov 30): it refused level ground. The old test used map-data's whole keep-clear mask (8–20 m round
	# every POI and landmark, in 4 m cells) and one surface normal (a tree trunk's collider counted).
	# Now: the slope of the ground itself across the piece's footprint, and only water, trail treads and
	# the ways up are off limits (keep-clear G at 2 m). The red ghost says which.
	_ghost_why = _place_problem(at, float(it.size))
	_ghost_ok = _ghost_why == ""
	at.y = player.ground_height(at)
	_ghost_xf = Transform3D(Basis(Vector3.UP, player.rotation.y + _yaw), at)
	_ghost.global_transform = _ghost_xf
	var col := Color(0.4, 1.0, 0.55, 0.4) if _ghost_ok else Color(1.0, 0.3, 0.25, 0.4)
	for mi in _ghost.find_children("*", "MeshInstance3D", true, false):
		((mi as MeshInstance3D).material_override as StandardMaterial3D).albedo_color = col


func _place_problem(at: Vector3, size: float) -> String:
	if Vector2(at.x - player.global_position.x, at.z - player.global_position.z).length() < 0.8:
		return "Too close: step back"
	if not bounds.is_empty() and not Geometry2D.is_point_in_polygon(Vector2(at.x, at.z), bounds):
		return "Past the edge of the land"
	var r := maxf(size * 0.45, 0.5)
	var hs := []
	for d in [Vector2(r, 0), Vector2(-r, 0), Vector2(0, r), Vector2(0, -r), Vector2.ZERO]:
		hs.append(player.ground_height(Vector3(at.x + d.x, 0, at.z + d.y)))
	var rise: float = maxf(absf(hs[0] - hs[1]), absf(hs[2] - hs[3])) / (2.0 * r)
	if rise > 0.42:       # about 23°: a tent or bedroll needs fairly level ground
		return "Too steep here"
	if places.water_at(at, 0.5) != "":
		return "In the water"
	if grass and grass._no_grass(at.x, at.z):
		return "On a trail or a way up: move off it"
	return ""


func _clear_ghost() -> void:
	if _ghost:
		_ghost.queue_free()
	_ghost = null
	_ghost_id = ""


func _place() -> void:
	if not _ghost or not _ghost_ok:
		GS.say("Can't place it: %s" % (_ghost_why if _ghost_why != "" else "look at open ground"), Color(1, 0.6, 0.4))
		return
	var id := GS.active_id()
	GS.remove(id, 1)
	var o := _ghost_xf.origin
	var entry := {"id": id, "pos": [o.x, o.y, o.z], "yaw": _ghost_xf.basis.get_euler().y}
	if id == "fire_pit":
		# Spec: a new pit holds the 4 sticks it was made with (16 minutes of burn), unlit.
		entry["fuel"] = float(_fire_spec("fire_pit_start_fuel", 4)) * float(_fire_spec("stick_burn_min", 4))
		entry["lit"] = false
	GS.placed.append(entry)
	if gather:
		gather.hide_under(Vector3(o.x, o.y, o.z), float(Items.get_item(id).get("size", 1.0)) * 0.5 + 0.3)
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
	var pd: Dictionary = GS.placed[idx]
	GS.placed.remove_at(idx)
	if gather:
		gather.regrow_under(Vector3(pd.pos[0], pd.pos[1], pd.pos[2]), float(Items.get_item(id).get("size", 1.0)) * 0.5 + 0.3)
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
		var f := Fire.make(0.7, float(it.light_range) * 1.4)
		f.name = "Fire"
		f.position = Vector3(0, 0.12, 0)
		f.visible = bool(d.get("lit", false))
		body.add_child(f)
	_camp_root.add_child(body)


# --- Fire (tier 1 spec: fuel in sticks, light with the fire starter, torches burn) ----------

func _fire_spec(k: String, dflt: float) -> float:
	return float(Items.SPEC.get("fire", {}).get(k, dflt))


## E on a fire pit: add a stick if you hold sticks, light your torch at it if it's burning.
func _tend_fire(c: Object) -> void:
	var d: Dictionary = GS.placed[int(c.get_meta("index"))]
	var held := GS.active_id()
	var max_fuel := _fire_spec("fire_pit_max_fuel", 8) * _fire_spec("stick_burn_min", 4)
	if held == "stick":
		if float(d.get("fuel", 0)) + _fire_spec("stick_burn_min", 4) > max_fuel + 0.01:
			GS.say("The fire can't take more wood", Color(1, 0.6, 0.4))
			return
		GS.remove("stick", 1)
		d["fuel"] = float(d.get("fuel", 0)) + _fire_spec("stick_burn_min", 4)
		GS.say("Added a stick: %d min of fuel" % int(d.fuel), Color(0.95, 0.8, 0.45))
	elif held == "torch" and d.get("lit", false):
		_light_torch()
	elif d.get("lit", false):
		GS.say("Warm by the fire. %d min of fuel left" % int(d.get("fuel", 0)), Color(0.95, 0.8, 0.45))
	else:
		GS.say("Unlit, %d min of fuel. Light it with the fire starter (click)." % int(d.get("fuel", 0)), Color(0.95, 0.8, 0.45))


## LMB with the fire starter on a pit: 3 seconds of drilling, one charge, then it's lit.
func _light_pit(c: Object) -> void:
	var i := int(c.get_meta("index"))
	var d: Dictionary = GS.placed[i]
	if d.get("lit", false):
		GS.say("It's already burning", Color(0.95, 0.8, 0.45))
		return
	if float(d.get("fuel", 0)) <= 0.0:
		GS.say("No wood in it. Add sticks first (E with sticks in hand).", Color(1, 0.6, 0.4))
		return
	var s := GS.active_slot()
	GS.say("Spinning the drill...", Color(0.95, 0.8, 0.45))
	await get_tree().create_timer(_fire_spec("light_time_s", 3)).timeout
	if GS.active_id() != "fire_starter" or i >= GS.placed.size():
		return
	s["charges"] = int(s.get("charges", 5)) - 1
	d["lit"] = true
	_fire_node(i, true)
	GS.say("The tinder catches. The fire's lit.", Color(1.0, 0.75, 0.4))
	if int(s.charges) <= 0:
		GS.remove("fire_starter", 1)
		GS.say("The hand drill is worn out", Color(1, 0.6, 0.4))
	GS.changed.emit()


func _fire_node(i: int, on: bool) -> void:
	for b in _camp_root.get_children():
		if b.has_meta("index") and int(b.get_meta("index")) == i and b.has_node("Fire"):
			b.get_node("Fire").visible = on


func _light_torch() -> void:
	var s := GS.active_slot()
	if s.is_empty() or s.id != "torch":
		return
	s["lit"] = true
	if not s.has("burn"):
		s["burn"] = _fire_spec("torch_burn_min", 8) * 60.0
	GS.say("The torch is lit (%d min)" % int(float(s.burn) / 60.0), Color(1.0, 0.75, 0.4))
	GS.changed.emit()


## Is the player within 3 m of a lit fire pit? (the spear's station)
func near_lit_fire(_station: String = "fire_pit_lit") -> bool:
	for d in GS.placed:
		if d.id == "fire_pit" and d.get("lit", false) and player.global_position.distance_to(Vector3(d.pos[0], d.pos[1], d.pos[2])) < 3.0:
			return true
	return false


## Fires use up fuel; torches burn down while lit and in hand (stowing one puts it out, keeping its time).
func _tick_fires(delta: float) -> void:
	for i in GS.placed.size():
		var d: Dictionary = GS.placed[i]
		if d.id == "fire_pit" and d.get("lit", false):
			d["fuel"] = maxf(0.0, float(d.get("fuel", 0)) - delta / 60.0)
			if d.fuel <= 0.0:
				d["lit"] = false
				_fire_node(i, false)
				GS.say("A fire has burned out", Color(1, 0.6, 0.4))
	for si in GS.NSLOTS:
		var s: Dictionary = GS.slots[si]
		if s.is_empty() or s.id != "torch" or not s.get("lit", false):
			continue
		if si != GS.active:
			s["lit"] = false          # put away: it goes out and keeps its time
			GS.changed.emit()
			continue
		s["burn"] = float(s.get("burn", 480.0)) - delta
		if s.burn <= 0.0:
			s.erase("lit")
			s.erase("burn")
			GS.remove("torch", 1)
			GS.say("Your torch has burned out", Color(1, 0.6, 0.4))


## Warmth from camp pieces near a point (for the cold system, when it's on).
## Your warmth now (cold spec): clothing, a lit fire pit within 4 m (+25), a lit torch in hand (+5), inside a
## tent (its warmth), wet (-15 while swimming and 3 min after). Returns [warmth, near a fire].
func warmth_at(p: Vector3) -> Array:
	var src: Dictionary = GS.COLD.get("warmth_sources", {})
	var w := GS.clothing_warmth()
	var fire := false
	for d in GS.placed:
		var dp := Vector3(d.pos[0], d.pos[1], d.pos[2])
		if d.id == "fire_pit" and d.get("lit", false) and p.distance_to(dp) < float(src.get("fire_pit", {}).get("within_m", 4)):
			fire = true
		elif d.id == "fibre_tent" and p.distance_to(dp) < 2.0:
			w += float(Items.get_item("fibre_tent").get("warmth", 15.0))
	if fire:
		w += float(src.get("fire_pit", {}).get("warmth", 25))
	if bool(GS.active_slot().get("lit", false)):
		w += float(src.get("torch_in_hand", 5))
	if GS.wet_t > 0.0:
		w += float(src.get("wet", -15))
	return [w, fire]


func shelter_warmth(p: Vector3) -> float:
	var w := 0.0
	for d in GS.placed:
		var it := Items.get_item(d.id)
		if it.has("warmth") and p.distance_to(Vector3(d.pos[0], d.pos[1], d.pos[2])) < 5.0:
			w += float(it.warmth)
	if GS.active_item().get("type") == "light":
		w += 6.0
	return w

class_name Thrown
extends Node3D
## A thrown spear in flight (systems design hunting-tier1.md, rev 2): launched along the view, falls under
## gravity, and on contact either sticks in an animal (its damage after charge and range falloff), sticks in
## the ground, or breaks (break chances by surface). Where it lands it waits to be picked up with E, with a
## minimap marker, and never despawns.

const MASK := 1 | 4 | 16
const STUCK_GROUND := "res://assets/models/gear/tier1_throwing_spear_stuck_ground.glb"
const STUCK := "res://assets/models/gear/tier1_throwing_spear_stuck.glb"
const BROKEN := "res://assets/models/gear/tier1_throwing_spear_broken.glb"
const FLYING := "res://assets/models/gear/tier1_throwing_spear.glb"

static var marks: Array = []          # spears lying in the world (for the minimap)

var vel := Vector3.ZERO
var charge := 0.0
var from := Vector3.ZERO
var hunt: Node
var exclude: Array = []
var _life := 0.0
var _model: Node3D


static func spec() -> Dictionary:
	var t: Dictionary = Items.HUNT.get("throwing_spear", {}).get("throw", {})
	return t if not t.is_empty() else Items.HUNT.get("wooden_spear", {}).get("throw", {})


static func launch(parent: Node, at: Vector3, dir: Vector3, k: float, h: Node, ex: Array) -> Thrown:
	var t := Thrown.new()
	var sp := spec()
	var speed := float(sp.get("launch_speed_mps", {}).get("base", 12)) + float(sp.get("launch_speed_mps", {}).get("per_charge", 10)) * k
	t.vel = dir.normalized() * speed
	t.charge = k
	t.from = at
	t.hunt = h
	t.exclude = ex
	parent.add_child(t)
	t.global_position = at
	t._model = _spear_model(FLYING, 1.3)
	t.add_child(t._model)
	t._face()
	return t


## The art lies along +X, point at +X, origin at the butt: turned so +X runs along -Z (Godot forward).
static func _spear_model(path: String, length: float) -> Node3D:
	var holder := Node3D.new()
	var inst: Node3D = (load(path) as PackedScene).instantiate()
	holder.add_child(inst)
	inst.rotation.y = PI * 0.5
	if path == FLYING:
		var aabb := PlayerActionsHelper.aabb_of(inst)
		var s := length / maxf(aabb.size.x, 0.01)
		inst.scale = Vector3.ONE * s
		inst.position = Vector3(0, 0, length * 0.5)    # centre of the shaft on the node
	for mi in holder.find_children("*", "MeshInstance3D", true, false):
		(mi as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return holder


func _face() -> void:
	if vel.length() > 0.1:
		look_at(global_position + vel, Vector3.UP if absf(vel.normalized().y) < 0.98 else Vector3.RIGHT)


func _physics_process(delta: float) -> void:
	_life += delta
	if _life > 8.0:
		_land_ground(global_position, Vector3.UP, "ground")
		return
	var p0 := global_position + (-global_transform.basis.z) * 0.6   # the point leads
	var sp0 := spec()
	vel.y -= 9.8 * float(sp0.get("gravity_scale", sp0.get("gravity_mult", 1.0))) * delta
	vel *= 1.0 - float(sp0.get("drag_per_s", 0.0)) * delta
	var step := vel * delta
	var q := PhysicsRayQueryParameters3D.create(p0, p0 + step, MASK)
	q.exclude = exclude
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	if hit.is_empty():
		global_position += step
		_face()
		return
	var c: Object = hit.collider
	if c.has_meta("animal") and hunt:
		var sp := spec()
		var dmg := float(sp.get("damage", {}).get("base", 16)) + float(sp.get("damage", {}).get("per_charge", 12)) * charge
		var fo: Dictionary = sp.get("falloff", {})
		var dist := from.distance_to(hit.position)
		# Rev 3: full to 25 m, x0.6 by 40 m, x0.5 from 50 m.
		var full := float(fo.get("full_to_m", 25))
		var mid := float(fo.get("min_at_m", 40))
		var f := 1.0
		if dist > mid:
			f = lerpf(float(fo.get("min_factor", 0.6)), float(fo.get("floor_factor", 0.6)), clampf((dist - mid) / maxf(float(fo.get("floor_at_m", 50)) - mid, 1.0), 0.0, 1.0))
		elif dist > full:
			f = lerpf(1.0, float(fo.get("min_factor", 0.6)), clampf((dist - full) / maxf(mid - full, 1.0), 0.0, 1.0))
		var r: Dictionary = hunt.hit_animal(c, "throwing_spear", hit.position, dmg * f, from)
		if not r.is_empty():
			if randf() < float(sp.get("break_chance", {}).get("animal", 0.03)):
				_land_ground(hit.position, Vector3.UP, "broken")
			else:
				_stick_in(r.a, hit.position)
			return
	var surface := "ground"
	if c.has_meta("tree") or (c is Node and (c as Node).name.contains("Tree")):
		surface = "tree"
	elif c is StaticBody3D and (c as Node).get_parent() != null and String((c as Node).get_parent().name).contains("Boulder"):
		surface = "rock"
	var chance := float(spec().get("break_chance", {}).get(surface, 0.03))
	_land_ground(hit.position, hit.normal, "broken" if randf() < chance else surface)


## Stuck in an animal: rides with it (up to 3), the bleed clock paused (animals.gd); comes back at butchering.
func _stick_in(a: Dictionary, at: Vector3) -> void:
	var pivot := (a.node as Node3D).get_node_or_null("Pivot") as Node3D
	if not pivot or (a.spears as Array).size() >= 3:
		_land_ground(at, Vector3.UP, "ground")
		return
	var m := _spear_model(FLYING, 1.3)
	pivot.add_child(m)
	var dir := vel.normalized()
	m.global_transform = Transform3D(Basis.looking_at(dir, Vector3.UP if absf(dir.y) < 0.98 else Vector3.RIGHT), at - dir * (0.65 - 0.35))
	(a.spears as Array).append(m)
	queue_free()


## On the ground, in a tree, or broken: a pickup (E) with a minimap marker until it's taken.
func _land_ground(at: Vector3, normal: Vector3, how: String) -> void:
	if hunt and hunt.has_method("noise_at"):
		hunt.noise_at(at, 10.0)
	var holder := StaticBody3D.new()
	holder.collision_layer = 4
	holder.collision_mask = 0
	var broken := how == "broken"
	holder.set_meta("thrown", "broken" if broken else "throwing_spear")
	var m: Node3D
	if broken:
		m = (load(BROKEN) as PackedScene).instantiate()
		m.scale = Vector3.ONE
		GS.say("The spear broke (a stick where it fell)", Color(1, 0.75, 0.5))
	else:
		# Slanting back along the flight, part buried (the stuck-in-the-ground art).
		m = Node3D.new()
		var sm := _spear_model(FLYING, 1.3)
		m.add_child(sm)
		var dir := vel.normalized() if vel.length() > 0.1 else Vector3.DOWN
		sm.transform = Transform3D(Basis.looking_at(dir, Vector3.UP if absf(dir.y) < 0.98 else Vector3.RIGHT), -dir * 0.5)
	holder.add_child(m)
	var cs := CollisionShape3D.new()
	var sph := SphereShape3D.new()
	sph.radius = 0.5
	cs.shape = sph
	cs.position = Vector3(0, 0.3, 0)
	holder.add_child(cs)
	get_parent().add_child(holder)
	holder.global_position = at
	marks.append(holder)
	queue_free()

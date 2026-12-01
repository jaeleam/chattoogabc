class_name TestWalker
extends CharacterBody3D
## First-person test walker for checking scale and crossing times.
##   WASD jog (3.25 m/s) · Ctrl walk (1.4) · C crouch · Shift sprint (6) · Space jump · F hover (fixed height, ignores slopes)
##   V fly (free flight; 1/2/3 = 10/20/50 m/s; Space up, C down; goes past the edge walls)
##   F5 third person · T start/stop crossing timer · F1 jump to the next survey point · Esc frees the mouse

signal teleported

@export var walk_speed := MapConfig.WALK_SPEED
@export var jog_speed := MapConfig.JOG_SPEED
@export var sprint_speed := MapConfig.SPRINT_SPEED
@export var jump_velocity := 4.5
@export var mouse_sensitivity := 0.0025

var hovering := false
var crouching := false           # C: lower and slower; animals notice you at half range (creature design)
var stagger := 0.0               # seconds left of a hit's stagger: slowed, view knocked
var down := 0.0                  # seconds left knocked down (a bear or a mastodon): no moving
var guard_broken := 0.0          # Driftwright: 1.2 s at 60% speed, no blocking
var shake := 0.0
# Swimming, breath, step-up and mantling: Iron & Gold's player.gd (try_step_up, free_at, swim, climb's pull-up),
# ready for Map v3's coast, swamp and river.
const STEP_H := 0.55
const MANTLE_MAX := 2.15
const CLIMB_UP := 2.0
const CLIMB_SIDE := 1.5
var climbing := false
var _climb_n := Vector3.ZERO
var _climb_from := 0.0
const CLIMB_MAX := 5.0            # Map v2 keeps the escarpment sealed: faces climb 5 m at most (the ways up stay the ways up)
const SWIM := 2.6
const SWIM_FAST := 3.8
const BREATH_MAX := 14.0
const EYE := 1.65
var water_y: Callable            # set by main: the water surface under a point, or -INF
var swimming := false
var underwater := false
var breath := BREATH_MAX
var _breath_hurt := 0.0
var _drown_note := 0.0
var _step_cd := 0.0
var mantling := false
var _wy := -INF
var _wy_t := 0.0
var _wy_at := Vector3.INF                 # Driftwright's camera shake: offset rand(+-1) x shake^2 x 0.07, decays 3.5/s
var _head_y := 0.0
var third_person := false
var _tp_arm: SpringArm3D
var _tp_cam: Camera3D
var _tp_body: SurvivorBody
var flying := false
var fly_speed := 20.0
const FLY_SPEEDS := [10.0, 20.0, 50.0]
var terrain: Terrain3D
var bounds := Rect2()  # world XZ rect the player is kept inside
var bounds_polygon := PackedVector2Array()  # playable edge; the walker can't leave it
var _last_inside := Vector3.ZERO
var _fall_peak := 0.0          # highest y since leaving the ground, for fall damage
var _was_floor := true
const SPRINT_STAMINA := 12.0   # per second
const JUMP_STAMINA := 8.0
const SAFE_FALL := 4.0         # metres you can drop without getting hurt
const FALL_HURT := 9.0         # health per metre past that

@onready var head: Node3D = $Head
@onready var camera: Camera3D = $Head/Camera3D

var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")


func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	_head_y = head.position.y
	GS.hurt_taken.connect(_flinch)


func add_shake(v: float) -> void:
	shake = maxf(shake, v)


## A blow lands on you: the view snaps and shakes (Dregs: 0.2 + dmg / 35), a heavy one staggers you, and a
## very heavy one (a bear, a mastodon) knocks you down: a timer and a camera tween, no animation (neither
## Driftwright nor Dregs has a knockdown; art is making clips for third person).
func _flinch(n: float) -> void:
	if flying:
		return
	add_shake(0.2 + n / 35.0)
	if n >= 35.0 and down <= 0.0:
		down = 1.6
		var td := create_tween()
		td.tween_property(head, "position:y", _head_y - 1.1, 0.25).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		td.parallel().tween_property(camera, "rotation:z", deg_to_rad(28.0), 0.25)
		td.tween_interval(0.9)
		td.tween_property(head, "position:y", _head_y - (0.55 if crouching else 0.0), 0.45).set_trans(Tween.TRANS_SINE)
		td.parallel().tween_property(camera, "rotation:z", 0.0, 0.45)
		GS.say("Knocked down!", Color(1, 0.45, 0.35))
		return
	var k := clampf(n / 30.0, 0.25, 1.0)
	stagger = maxf(stagger, 0.25 + 0.5 * k)
	var tw := create_tween()
	tw.tween_property(camera, "rotation:x", deg_to_rad(4.0 + 6.0 * k), 0.05)
	tw.parallel().tween_property(camera, "rotation:z", deg_to_rad(randf_range(-5.0, 5.0) * k), 0.05)
	tw.tween_property(camera, "rotation:x", 0.0, 0.3).set_trans(Tween.TRANS_SINE)
	tw.parallel().tween_property(camera, "rotation:z", 0.0, 0.3).set_trans(Tween.TRANS_SINE)


func _unhandled_input(event: InputEvent) -> void:
	if GS.ui_open:
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		rotate_y(-event.relative.x * mouse_sensitivity)
		head.rotate_x(-event.relative.y * mouse_sensitivity)
		head.rotation.x = clampf(head.rotation.x, deg_to_rad(-89), deg_to_rad(89))
	elif event is InputEventMouseButton and event.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event.is_action_pressed("ui_cancel"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_C and not flying and not swimming:
		crouching = not crouching
		create_tween().tween_property(head, "position:y", _head_y - (0.55 if crouching else 0.0), 0.18)
	elif event.is_action_pressed("toggle_hover"):
		hovering = not hovering
		flying = false
		velocity = Vector3.ZERO
	elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F5:
		toggle_third_person()
	elif event.is_action_pressed("toggle_fly"):
		flying = not flying
		hovering = false
		velocity = Vector3.ZERO
		$CollisionShape3D.disabled = flying
		if not flying:
			_land()
	elif flying and event.is_action_pressed("speed_1"):
		fly_speed = FLY_SPEEDS[0]
	elif flying and event.is_action_pressed("speed_2"):
		fly_speed = FLY_SPEEDS[1]
	elif flying and event.is_action_pressed("speed_3"):
		fly_speed = FLY_SPEEDS[2]


func _physics_process(delta: float) -> void:
	var input := Vector2.ZERO if GS.ui_open else Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var dir := (transform.basis * Vector3(input.x, 0, input.y))
	dir.y = 0
	dir = dir.normalized()
	var sprinting := Input.is_action_pressed("sprint") and input.length() > 0.1 and not GS.ui_open and GS.can_sprint()
	if sprinting and not flying and not hovering:
		sprinting = GS.stamina > 1.0
		if sprinting:
			GS.drain_stamina(SPRINT_STAMINA, delta)
	var speed := sprint_speed if sprinting else (walk_speed if Input.is_action_pressed("walk_slow") else jog_speed)
	speed *= GS.move_mult()
	if crouching and not flying and not hovering:
		speed = minf(speed, walk_speed * 0.9)
		sprinting = false
	if stagger > 0.0:
		stagger -= delta
		speed *= 0.45
	if guard_broken > 0.0:
		guard_broken -= delta
		speed *= 0.6
	if down > 0.0:
		down -= delta
		speed = 0.0
	if hovering:
		speed = MapConfig.HOVER_SPEED * (1.6 if Input.is_action_pressed("sprint") else 1.0)

	if flying:
		# Free flight along the view direction; Space climbs, C descends.
		var look := -camera.global_transform.basis.z
		var right := camera.global_transform.basis.x
		var v := (look * -input.y + right * input.x)
		if Input.is_action_pressed("jump"):
			v.y += 1.0
		if Input.is_action_pressed("fly_down"):
			v.y -= 1.0
		velocity = v.normalized() * fly_speed if v.length() > 0.01 else Vector3.ZERO
		global_position += velocity * delta
		global_position.y = maxf(global_position.y, ground_height(global_position) + 1.5)
		var p := global_position
		if bounds.size != Vector2.ZERO:
			p.x = clampf(p.x, bounds.position.x, bounds.end.x)
			p.z = clampf(p.z, bounds.position.y, bounds.end.y)
		global_position = p
		return
	if mantling:
		return
	if climbing:
		_climb(input, delta)
		_keep_in_bounds()
		return
	if not hovering and _water(input, delta):
		_keep_in_bounds()
		return
	if hovering:
		# Straight-line test: constant ground speed, glued a few meters above the surface.
		global_position += dir * speed * delta
		global_position.y = ground_height(global_position) + MapConfig.HOVER_HEIGHT
		velocity = dir * speed
	else:
		if not is_on_floor():
			velocity.y -= _gravity * delta
		if Input.is_action_just_pressed("jump") and down <= 0.0 and _try_mantle():
			return
		if Input.is_action_just_pressed("jump") and down <= 0.0 and _try_grab():
			return
		if Input.is_action_just_pressed("jump") and is_on_floor() and down <= 0.0:
			velocity.y = jump_velocity
		velocity.x = dir.x * speed
		velocity.z = dir.z * speed
		_try_step_up(delta)
		move_and_slide()
		_fall_check()

	_keep_in_bounds()


## Over-the-shoulder view of your survivor, wearing your clothing and carrying what's in hand
## (as in Driftwright). Aiming and interacting still go where the first-person crosshair points.
## The body has no animations yet (the art has none), so he glides in his rest pose.
func toggle_third_person() -> void:
	third_person = not third_person
	if third_person:
		if not _tp_arm:
			_tp_arm = SpringArm3D.new()
			_tp_arm.spring_length = 2.6
			_tp_arm.margin = 0.15
			var sh := SphereShape3D.new()
			sh.radius = 0.2
			_tp_arm.shape = sh
			_tp_arm.collision_mask = 1
			_tp_arm.add_excluded_object(get_rid())
			_tp_arm.position = Vector3(0.45, 0.15, 0)
			head.add_child(_tp_arm)
			_tp_cam = Camera3D.new()
			_tp_cam.fov = camera.fov
			_tp_cam.near = 0.05
			_tp_cam.far = camera.far
			_tp_arm.add_child(_tp_cam)
		if not _tp_body:
			_tp_body = SurvivorBody.new()
			add_child(_tp_body)
			_tp_body.setup(PI * 0.5)        # the art faces +X; turn it to face forward (-Z)
		_tp_body.visible = true
		_tp_cam.make_current()
	else:
		camera.make_current()
		if _tp_body:
			_tp_body.visible = false
	GS.say("Third-person view (F5 to switch back)" if third_person else "First-person view", Color(0.7, 0.85, 1.0))


func _process(_delta: float) -> void:
	if shake > 0.0:
		shake = maxf(0.0, shake - 3.5 * _delta)
		camera.h_offset = randf_range(-1.0, 1.0) * shake * shake * 0.07
		camera.v_offset = randf_range(-1.0, 1.0) * shake * shake * 0.07
	elif camera.h_offset != 0.0:
		camera.h_offset = 0.0
		camera.v_offset = 0.0
	if third_person and _tp_body:
		_tp_body.hold(GS.active_id())
		var hs := Vector2(velocity.x, velocity.z).length()
		if not is_on_floor() and not hovering and not flying:
			_tp_body.play("jump")
		elif hs > 2.2:   # jog and sprint use the run clip, slowed for the jog
			_tp_body.play("run", clampf(hs / 4.5, 0.65, 1.4))
		elif hs > 0.3:
			_tp_body.play("walk", clampf(hs / 1.4, 0.6, 1.5))
		else:
			_tp_body.play("idle")


func _fall_check() -> void:
	var on := is_on_floor()
	if not on:
		_fall_peak = maxf(_fall_peak, global_position.y) if not _was_floor else global_position.y
	elif not _was_floor:
		var drop := _fall_peak - global_position.y
		if drop > SAFE_FALL:
			GS.hurt((drop - SAFE_FALL) * FALL_HURT, "You hit the ground hard")
	_was_floor = on


## Drop out of flight: back inside the playable edge if needed, then onto the ground.
func _land() -> void:
	var p := global_position
	if not bounds_polygon.is_empty() and not Geometry2D.is_point_in_polygon(Vector2(p.x, p.z), bounds_polygon):
		p = _last_inside
	p.y = ground_height(p) + 1.5
	global_position = p
	reset_physics_interpolation()


func ground_height(pos: Vector3) -> float:
	if terrain and terrain.data:
		var h: float = terrain.data.get_height(pos)
		if not is_nan(h):
			return h
	return 0.0


func place_at(xz: Vector2, facing_deg: float = 90.0) -> void:
	var pos := Vector3(xz.x, 0, xz.y)
	pos.y = ground_height(pos) + 1.5
	global_position = pos
	_last_inside = pos
	flying = false
	$CollisionShape3D.disabled = false
	rotation_degrees.y = facing_deg
	velocity = Vector3.ZERO
	_was_floor = true
	_fall_peak = pos.y
	reset_physics_interpolation()
	teleported.emit()


func _keep_in_bounds() -> void:
	if bounds.size == Vector2.ZERO:
		return
	var p := global_position
	p.x = clampf(p.x, bounds.position.x, bounds.end.x)
	p.z = clampf(p.z, bounds.position.y, bounds.end.y)
	if not bounds_polygon.is_empty():
		if Geometry2D.is_point_in_polygon(Vector2(p.x, p.z), bounds_polygon):
			_last_inside = p
		elif _last_inside != Vector3.ZERO:
			p.x = _last_inside.x
			p.z = _last_inside.z
	if p.y < ground_height(p) - 5.0:  # fell through somewhere: pop back up
		p.y = ground_height(p) + 1.5
		velocity = Vector3.ZERO
	global_position = p


# --- Water, steps and ledges (Iron & Gold) ------------------------------------------------

## Deep water: swim (look to dive, Space up, C down, Shift fast), breath runs out under the surface, and you
## pull yourself out onto a bank by pushing into it. Returns true when it moved the player.
func _water(input: Vector2, delta: float) -> bool:
	# The surface lookup walks every stream, so ask at most 5 times a second, or after moving a metre.
	_wy_t -= delta
	if _wy_t <= 0.0 or global_position.distance_to(_wy_at) > 1.0:
		_wy_t = 0.2
		_wy_at = global_position
		_wy = water_y.call(global_position + Vector3(0, 1.0, 0)) if water_y.is_valid() else -INF
	var wy := _wy
	var in_water := wy > -1e8
	if in_water and not swimming and global_position.y < wy - 0.95:
		swimming = true
		crouching = false
	elif swimming and (not in_water or global_position.y > wy - 0.7):
		swimming = false
	underwater = in_water and global_position.y + EYE < wy - 0.05
	if underwater:
		breath = maxf(0.0, breath - delta)
		if breath <= 0.0:
			_breath_hurt += delta
			if _breath_hurt > 0.5:
				_breath_hurt = 0.0
				GS.hurt(7.0)
				var now := Time.get_ticks_msec() * 0.001
				if now - _drown_note > 3.0:
					_drown_note = now
					GS.say("No air! Up to the surface!", Color(0.55, 0.75, 0.95))
	else:
		breath = minf(BREATH_MAX, breath + delta * 5.0)
	# Wet (cold spec): swimming, or wading deeper than the knee (0.5 m).
	if swimming or (in_water and wy - global_position.y > 0.5):
		GS.wet_t = float(GS.COLD.get("warmth_sources", {}).get("wet_after_min", 3)) * 60.0
	if not swimming:
		return false
	var look := -camera.global_transform.basis.z
	var mv := transform.basis * Vector3(input.x, 0, input.y)
	if mv.length() > 1.0:
		mv = mv.normalized()
	if input.y < -0.3 and absf(look.y) > 0.3:
		mv.y = look.y * -input.y          # swimming forward follows your eyes: look down to dive
	var fast := Input.is_action_pressed("sprint") and GS.stamina > 2.0
	var sp := SWIM_FAST if fast else SWIM
	if fast and mv.length() > 0.1:
		GS.drain_stamina(7.0, delta)
	var vy := mv.y * sp
	if Input.is_action_pressed("jump"):
		vy = 2.4
	elif Input.is_key_pressed(KEY_C):
		vy = -2.4
	elif absf(mv.y) < 0.05:
		vy = clampf((wy - 1.1 - global_position.y) * 2.5, -1.2, 1.6)   # float with the head just out
	velocity.x = lerpf(velocity.x, mv.x * sp, minf(1.0, 4.0 * delta))
	velocity.z = lerpf(velocity.z, mv.z * sp, minf(1.0, 4.0 * delta))
	velocity.y = lerpf(velocity.y, vy, minf(1.0, 4.0 * delta))
	move_and_slide()
	_fall_peak = global_position.y        # no fall damage out of the water
	if input.y < -0.5 and global_position.y > wy - 1.4:
		_try_mantle(2.4, wy - 0.6)        # out onto a bank or a stone
	return true


## Walk up a step of up to half a metre instead of stopping dead (only a real riser; slopes are the floor's).
func _try_step_up(delta: float) -> void:
	_step_cd = maxf(0.0, _step_cd - delta)
	if _step_cd > 0.0 or not is_on_floor() or swimming:
		return
	var hv := Vector3(velocity.x, 0, velocity.z)
	if hv.length() < 0.3:
		return
	var motion := hv.normalized() * 0.32
	var t := global_transform
	var hit := KinematicCollision3D.new()
	if not test_move(t, motion, hit):
		return
	if hit.get_normal().y > 0.45:
		return
	var up := Vector3(0, STEP_H, 0)
	if test_move(t, up):
		return
	var t2 := t.translated(up)
	if test_move(t2, motion):
		return
	var col := KinematicCollision3D.new()
	if test_move(t2.translated(motion), -up, col) and col.get_normal().y > 0.7:
		var rise := STEP_H + col.get_travel().y
		if rise > 0.1:
			global_position += Vector3(motion.x * 0.35, rise + 0.01, motion.z * 0.35)
			_step_cd = 0.1


## Space at a ledge up to `reach` high (chest height on land): pull yourself up over it, if there's room to
## stand on top (Iron & Gold's free_at check, so a bad ledge never puts you in the rock).
func _try_mantle(reach := MANTLE_MAX, min_top := -INF) -> bool:
	var fwd := -transform.basis.z
	fwd.y = 0
	fwd = fwd.normalized()
	var space := get_world_3d().direct_space_state
	var wall := false
	for h in [0.35, 1.05]:
		var a := global_position + Vector3(0, h, 0)
		var q := PhysicsRayQueryParameters3D.create(a, a + fwd * 0.8, 1)
		q.exclude = [get_rid()]
		var r := space.intersect_ray(q)
		if not r.is_empty() and (r.normal as Vector3).y < 0.6:
			wall = true
	if not wall:
		return false
	var top := global_position + fwd * 0.7 + Vector3(0, reach, 0)
	var q2 := PhysicsRayQueryParameters3D.create(top, top - Vector3(0, reach, 0), 1)
	q2.exclude = [get_rid()]
	var g := space.intersect_ray(q2)
	if g.is_empty() or (g.normal as Vector3).y < 0.55 or (g.position as Vector3).y < min_top:
		return false
	var rise: float = (g.position as Vector3).y - global_position.y
	if rise < 0.45 or rise > reach:
		return false
	var tp: Vector3 = g.position + Vector3(0, 0.05, 0)
	if not _free_at(tp + fwd * 0.3):
		return false
	if not GS.spend_stamina(6.0):
		return false
	mantling = true
	swimming = false
	velocity = Vector3.ZERO
	var tw := create_tween()
	tw.tween_property(self, "global_position", Vector3(global_position.x, tp.y + 0.1, global_position.z), 0.25)
	tw.tween_property(self, "global_position", tp + fwd * 0.3, 0.18)
	tw.tween_callback(func(): mantling = false; _fall_peak = global_position.y)
	return true


func _free_at(p: Vector3) -> bool:
	var cs := $CollisionShape3D as CollisionShape3D
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = cs.shape
	q.transform = Transform3D(Basis.IDENTITY, p + cs.position + Vector3(0, 0.3, 0))
	q.collision_mask = 1
	q.exclude = [get_rid()]
	if not get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty():
		return false
	return p.y >= ground_height(p) - 0.15        # never under the Terrain3D surface


## Space at a steep face too tall to mantle: grab on and climb (Iron & Gold's climb(): W up 2 m/s, A/D sideways
## 1.5 m/s, 9 stamina/s moving and 3.5 hanging; Space jumps off; out of stamina, your grip goes).
func _wall_hit(dir: Vector3, h: float) -> Dictionary:
	var a := global_position + Vector3(0, h, 0)
	var q := PhysicsRayQueryParameters3D.create(a, a + dir * 0.8, 1)
	q.exclude = [get_rid()]
	return get_world_3d().direct_space_state.intersect_ray(q)


func _try_grab() -> bool:
	if GS.stamina < 6.0 or swimming:
		return false
	var fwd := -transform.basis.z
	fwd.y = 0
	var r := _wall_hit(fwd.normalized(), 1.05)
	if r.is_empty() or (r.normal as Vector3).y > 0.6:
		return false
	var c: Object = r.collider
	if c and c.has_meta("scatter"):
		var cs := (c as Node).get_child(int(r.shape)) as CollisionShape3D if int(r.shape) < (c as Node).get_child_count() else null
		if cs and cs.shape is CylinderShape3D and (cs.shape as CylinderShape3D).radius < 1.0:
			return false          # tree trunks aren't climbed
	climbing = true
	_climb_from = global_position.y
	_climb_n = r.normal
	velocity = Vector3.ZERO
	return true


func _climb(input: Vector2, delta: float) -> void:
	var into := -Vector3(_climb_n.x, 0, _climb_n.z).normalized()
	var chest := _wall_hit(into, 1.05)
	var knee := _wall_hit(into, 0.35)
	var head := _wall_hit(into, 1.6)
	if chest.is_empty() and head.is_empty():
		# Over the top: pull up if there's a lip, otherwise let go.
		climbing = false
		if not knee.is_empty():
			_try_mantle(1.2)
		return
	var hit: Dictionary = chest if not chest.is_empty() else head
	if Input.is_action_just_pressed("jump"):
		climbing = false
		velocity = Vector3(_climb_n.x, 0, _climb_n.z).normalized() * 3.5 + Vector3(0, 3.5, 0)
		GS.spend_stamina(6.0)
		return
	if is_on_floor() and input.y > 0.3:
		climbing = false
		return
	_climb_n = _climb_n.lerp(hit.normal, minf(1.0, 10.0 * delta)).normalized()
	var up_t := (Vector3.UP - _climb_n * Vector3.UP.dot(_climb_n)).normalized()
	var side := _climb_n.cross(Vector3.UP).normalized()
	var mv := up_t * (-input.y) * CLIMB_UP + side * (-input.x) * CLIMB_SIDE
	if GS.ui_open:
		mv = Vector3.ZERO
	if mv.y > 0.0 and global_position.y - _climb_from > CLIMB_MAX:
		mv.y = 0.0
		if Time.get_ticks_msec() % 2000 < 20:
			GS.say("Too sheer to climb higher.", Color(0.85, 0.85, 0.8))
	velocity = mv - _climb_n * 0.6
	GS.drain_stamina(9.0 if mv.length() > 0.1 else 3.5, delta)
	if GS.stamina <= 0.0:
		climbing = false
		GS.say("Your grip goes.", Color(1, 0.5, 0.4))
		return
	move_and_slide()
	_fall_peak = global_position.y

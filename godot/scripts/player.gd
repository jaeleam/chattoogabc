class_name TestWalker
extends CharacterBody3D
## First-person test walker for checking scale and crossing times.
##   WASD jog (3.25 m/s) · Ctrl walk (1.4) · Shift sprint (6) · Space jump · F hover (fixed height, ignores slopes)
##   V fly (free flight; 1/2/3 = 10/20/50 m/s; Space up, C down; goes past the edge walls)
##   F5 third person · T start/stop crossing timer · F1 jump to the next survey point · Esc frees the mouse

signal teleported

@export var walk_speed := MapConfig.WALK_SPEED
@export var jog_speed := MapConfig.JOG_SPEED
@export var sprint_speed := MapConfig.SPRINT_SPEED
@export var jump_velocity := 4.5
@export var mouse_sensitivity := 0.0025

var hovering := false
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
	var sprinting := Input.is_action_pressed("sprint") and input.length() > 0.1 and not GS.ui_open
	if sprinting and not flying and not hovering:
		sprinting = GS.stamina > 1.0
		if sprinting:
			GS.drain_stamina(SPRINT_STAMINA, delta)
	var speed := sprint_speed if sprinting else (walk_speed if Input.is_action_pressed("walk_slow") else jog_speed)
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
	if hovering:
		# Straight-line test: constant ground speed, glued a few meters above the surface.
		global_position += dir * speed * delta
		global_position.y = ground_height(global_position) + MapConfig.HOVER_HEIGHT
		velocity = dir * speed
	else:
		if not is_on_floor():
			velocity.y -= _gravity * delta
		if Input.is_action_just_pressed("jump") and is_on_floor():
			velocity.y = jump_velocity
		velocity.x = dir.x * speed
		velocity.z = dir.z * speed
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

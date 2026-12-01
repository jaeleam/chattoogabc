class_name Doll
extends SubViewportContainer
## The character doll on the inventory screen: the survivor wearing what's in the clothing slots and
## holding what's in hand. Drag with the left mouse to turn him; the mouse wheel zooms.
## Dropping a clothing item from the cursor onto him puts it on (handled by the inventory screen).

var _vp: SubViewport
var _pivot: Node3D
var _cam: Camera3D
var _body: SurvivorBody
var _turning := false
var _zoom := 0.0


func _ready() -> void:
	stretch = true
	custom_minimum_size = Vector2(340, 560)
	_vp = SubViewport.new()
	_vp.own_world_3d = true
	_vp.transparent_bg = true
	_vp.size = Vector2i(340, 560)
	_vp.msaa_3d = Viewport.MSAA_4X
	_vp.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	add_child(_vp)
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_CLEAR_COLOR
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.7, 0.68, 0.64)
	e.ambient_light_energy = 0.8
	env.environment = e
	_vp.add_child(env)
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-30, 30, 0)
	key.light_energy = 1.3
	_vp.add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-20, 200, 0)
	rim.light_energy = 0.5
	_vp.add_child(rim)
	_cam = Camera3D.new()
	_cam.fov = 28.0
	_vp.add_child(_cam)
	_pivot = Node3D.new()
	_vp.add_child(_pivot)
	_body = SurvivorBody.new()
	_pivot.add_child(_body)
	_body.setup(-PI * 0.5)        # face the camera
	# Joe: no idle on the doll; its shoulder lift pulled the cape off. Stand in the rest pose the clothing
	# was fitted to.
	if _body.anim:
		_body.anim.stop()
		_body.anim.active = false
	if _body.skeleton:
		_body.skeleton.reset_bone_poses()
		_body.relax(0.24, 0.25)
	GS.changed.connect(func(): _body.hold(GS.active_id()))
	_body.hold(GS.active_id())
	_place_camera()


func _place_camera() -> void:
	var h := SurvivorBody.HEIGHT
	var dist := lerpf(4.2, 1.6, _zoom)
	var look_y := lerpf(h * 0.5, h * 0.8, _zoom)
	_cam.position = Vector3(0, look_y + 0.05, dist)
	_cam.look_at(Vector3(0, look_y, 0), Vector3.UP)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_turning = event.pressed
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_zoom = clampf(_zoom + 0.1, 0.0, 1.0)
			_place_camera()
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_zoom = clampf(_zoom - 0.1, 0.0, 1.0)
			_place_camera()
	elif event is InputEventMouseMotion and _turning:
		_pivot.rotate_y(event.relative.x * 0.01)

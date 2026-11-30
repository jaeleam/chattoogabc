class_name Doll
extends SubViewportContainer
## The character doll on the inventory screen: the art chat's average survivor body wearing what's in
## the clothing slots. Each garment glb is skinned to the same Mixamo skeleton as the body, so its mesh
## is moved under the body's Skeleton3D. Drag with the mouse to turn him.

const BODY := "res://assets/models/characters/survivor_male_average_rigged.glb"
const HEIGHT := 1.78

var _vp: SubViewport
var _pivot: Node3D
var _skeleton: Skeleton3D
var _worn := {}            # slot -> MeshInstance3D
var _dragging := false


func _ready() -> void:
	stretch = true
	custom_minimum_size = Vector2(240, 380)
	_vp = SubViewport.new()
	_vp.own_world_3d = true
	_vp.transparent_bg = true
	_vp.size = Vector2i(240, 380)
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
	var cam := Camera3D.new()
	cam.fov = 30.0
	cam.position = Vector3(0, HEIGHT * 0.53, 3.9)
	cam.look_at_from_position(cam.position, Vector3(0, HEIGHT * 0.5, 0), Vector3.UP)
	_vp.add_child(cam)
	_pivot = Node3D.new()
	_vp.add_child(_pivot)
	var scene := load(BODY) as PackedScene
	if scene:
		var body: Node3D = scene.instantiate()
		body.rotation.y = -PI * 0.5          # the art faces +X; turn it to face the camera (+Z)
		_pivot.add_child(body)
		var sks := body.find_children("*", "Skeleton3D", true, false)
		if not sks.is_empty():
			_skeleton = sks[0]
		var aabb := PlayerActionsHelper.aabb_of(body)
		var s := HEIGHT / maxf(aabb.size.y, 0.01)
		body.scale = Vector3.ONE * s
		body.position.y = -aabb.position.y * s
	GS.changed.connect(_refresh)
	_refresh()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragging = event.pressed
	elif event is InputEventMouseMotion and _dragging:
		_pivot.rotate_y(event.relative.x * 0.01)


func _refresh() -> void:
	if not _skeleton:
		return
	for slot in Items.EQUIP_SLOTS:
		var id: String = GS.equip.get(slot, "")
		var cur: MeshInstance3D = _worn.get(slot)
		if cur and (id == "" or cur.get_meta("item") != id):
			cur.queue_free()
			_worn.erase(slot)
			cur = null
		if id != "" and not cur:
			var garment := _garment(id)
			if garment:
				_worn[slot] = garment


## Moves a garment's skinned mesh under the body's skeleton.
func _garment(id: String) -> MeshInstance3D:
	var scene := load(String(Items.get_item(id).model)) as PackedScene
	if not scene:
		return null
	var g: Node3D = scene.instantiate()
	var meshes := g.find_children("*", "MeshInstance3D", true, false)
	if meshes.is_empty():
		g.free()
		return null
	var mi := meshes[0] as MeshInstance3D
	mi.get_parent().remove_child(mi)
	g.free()
	mi.set_meta("item", id)
	_skeleton.add_child(mi)
	mi.transform = Transform3D.IDENTITY
	mi.skeleton = NodePath("..")
	return mi

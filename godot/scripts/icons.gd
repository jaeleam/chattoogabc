class_name Icons
extends Node
## Item icons, rendered from each item's 3D model at startup in a small off-screen viewport
## (no icon art needed). Falls back to a coloured square where rendering isn't available.

const SIZE := 96

static var cache := {}

var _vp: SubViewport
var _cam: Camera3D
var _stage: Node3D


func render_all() -> void:
	_vp = SubViewport.new()
	_vp.size = Vector2i(SIZE, SIZE)
	_vp.transparent_bg = true
	_vp.own_world_3d = true
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_vp)
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_CLEAR_COLOR
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.75, 0.72, 0.68)
	e.ambient_light_energy = 0.9
	env.environment = e
	_vp.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, 35, 0)
	sun.light_energy = 1.4
	_vp.add_child(sun)
	_cam = Camera3D.new()
	_cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	_vp.add_child(_cam)
	_stage = Node3D.new()
	_vp.add_child(_stage)
	for id in Items.ITEMS:
		await _render(id)
	_vp.queue_free()
	GS.changed.emit()


func _render(id: String) -> void:
	var it := Items.get_item(id)
	var inst: Node3D = (load(it.model) as PackedScene).instantiate()
	_stage.add_child(inst)
	var aabb := PlayerActionsHelper.aabb_of(inst)
	var c := aabb.get_center()
	var r := maxf(aabb.size.length() * 0.5, 0.001)
	_cam.size = r * 2.1
	_cam.position = c + Vector3(1, 0.8, 1).normalized() * r * 4.0
	_cam.look_at(c, Vector3.UP)
	_cam.near = 0.001
	_cam.far = r * 10.0
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img := _vp.get_texture().get_image()
	if img and not img.is_empty():
		cache[id] = ImageTexture.create_from_image(img)
	inst.queue_free()
	await get_tree().process_frame


static func icon(id: String) -> Texture2D:
	return cache.get(id, null)

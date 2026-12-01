class_name Fire
extends Node3D
## Flames and smoke (Joe, Nov 30: "no flames on the torch or fire pit"). CPU particles, so they run on
## every renderer: additive orange flame tongues that rise and shrink, grey smoke that drifts up and
## spreads, and a flickering light. `size` is about the flame's height in metres.

var size := 0.4
var light_range := 8.0
var smoke := true
var _light: OmniLight3D
var _base_energy := 1.6
var _flick := 1.0


static func make(sz: float, rng: float, with_smoke := true) -> Fire:
	var f := Fire.new()
	f.size = sz
	f.light_range = rng
	f.smoke = with_smoke
	return f


func _ready() -> void:
	add_child(_flames())
	if smoke:
		add_child(_smoke())
	_light = OmniLight3D.new()
	_light.light_color = Color(1.0, 0.55, 0.25)
	_light.omni_range = light_range
	_base_energy = 1.2 + size
	_light.light_energy = _base_energy
	_light.position = Vector3(0, size * 0.5, 0)
	add_child(_light)


func _process(_d: float) -> void:
	var t := Time.get_ticks_msec() * 0.001
	# Flicker: a slow breath plus quick irregular dips, never a steady glow.
	_flick = lerpf(_flick, randf_range(0.7, 1.05), 0.25)
	_light.light_energy = _base_energy * (_flick + 0.06 * sin(t * 3.1) + 0.04 * sin(t * 17.0 + 1.3))


func _flames() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.amount = int(clampf(16.0 * size / 0.4, 10, 36))
	p.lifetime_randomness = 0.4
	p.hue_variation_min = -0.02
	p.hue_variation_max = 0.02
	p.lifetime = 0.55
	p.local_coords = false
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = size * 0.22
	p.direction = Vector3.UP
	p.spread = 12.0
	p.gravity = Vector3(0, size * 2.2, 0)
	p.initial_velocity_min = size * 0.6
	p.initial_velocity_max = size * 1.4
	p.scale_amount_min = 0.7
	p.scale_amount_max = 1.2
	var curve := Curve.new()
	curve.add_point(Vector2(0, 0.6))
	curve.add_point(Vector2(0.25, 1.0))
	curve.add_point(Vector2(1, 0.0))
	p.scale_amount_curve = curve
	var grad := Gradient.new()
	# Warmer and less dense (Joe: the flame was an overbright white blob; additive tongues stacked to white).
	grad.set_color(0, Color(1.0, 0.6, 0.2, 0.42))
	grad.add_point(0.3, Color(0.95, 0.36, 0.08, 0.36))
	grad.add_point(0.7, Color(0.7, 0.16, 0.03, 0.18))
	grad.set_color(1, Color(0.4, 0.06, 0.01, 0.0))
	p.color_ramp = grad
	var q := QuadMesh.new()
	q.size = Vector2(size * 0.45, size * 0.6)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = _soft_dot()
	q.material = m
	p.mesh = q
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return p


func _smoke() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.amount = int(clampf(10.0 * size / 0.4, 6, 30))
	p.lifetime = 3.5
	p.local_coords = false
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = size * 0.2
	p.position = Vector3(0, size * 0.7, 0)
	p.direction = Vector3.UP
	p.spread = 18.0
	p.gravity = Vector3(0.15, 0.25, 0.05)
	p.initial_velocity_min = 0.3
	p.initial_velocity_max = 0.6
	var curve := Curve.new()
	curve.add_point(Vector2(0, 0.4))
	curve.add_point(Vector2(1, 2.2))
	p.scale_amount_curve = curve
	var grad := Gradient.new()
	grad.set_color(0, Color(0.35, 0.33, 0.3, 0.0))
	grad.add_point(0.15, Color(0.4, 0.38, 0.35, 0.35))
	grad.set_color(1, Color(0.55, 0.55, 0.55, 0.0))
	p.color_ramp = grad
	var q := QuadMesh.new()
	q.size = Vector2(size * 1.2, size * 1.2)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = _soft_dot()
	q.material = m
	p.mesh = q
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return p


static var _dot: Texture2D
static func _soft_dot() -> Texture2D:
	if _dot:
		return _dot
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var d := Vector2(x - 31.5, y - 31.5).length() / 31.5
			var a := clampf(1.0 - d, 0.0, 1.0)
			img.set_pixel(x, y, Color(1, 1, 1, a * a))
	_dot = ImageTexture.create_from_image(img)
	return _dot

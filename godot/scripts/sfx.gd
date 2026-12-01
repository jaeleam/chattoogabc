class_name Sfx
extends RefCounted
## Sound effects: res://assets/sfx/<name>.ogg (noise-built, from Driftwright's set; realistic, not musical).

static var _cache := {}
static var _last := {}


## A per-sound gap (Driftwright _ok()): ten hits in one frame play one sound.
static func _ok(nm: String, gap: float) -> bool:
	var now := Time.get_ticks_msec() / 1000.0
	if now - float(_last.get(nm, -100.0)) < gap:
		return false
	_last[nm] = now
	return true


static func _stream(nm: String) -> AudioStream:
	if not _cache.has(nm):
		var p := "res://assets/sfx/%s.ogg" % nm
		_cache[nm] = load(p) if ResourceLoader.exists(p) else null
	return _cache[nm]


## A sound with no position (the player's own swing, a block).
static func play(nm: String, vol_db := 0.0, pitch := 1.0, gap := 0.05) -> void:
	if not _ok(nm, gap):
		return
	var s := _stream(nm)
	var tree := Engine.get_main_loop() as SceneTree
	if not s or not tree:
		return
	var p := AudioStreamPlayer.new()
	p.stream = s
	p.volume_db = vol_db
	p.pitch_scale = pitch * randf_range(0.93, 1.07)
	tree.root.add_child(p)
	p.play()
	p.finished.connect(p.queue_free)


## A sound in the world.
static func at(nm: String, pos: Vector3, vol_db := 0.0, pitch := 1.0, gap := 0.05) -> void:
	if not _ok(nm + "@", gap):
		return
	var s := _stream(nm)
	var tree := Engine.get_main_loop() as SceneTree
	if not s or not tree:
		return
	var p := AudioStreamPlayer3D.new()
	p.stream = s
	p.volume_db = vol_db
	p.unit_size = 6.0
	p.pitch_scale = pitch * randf_range(0.93, 1.07)
	tree.root.add_child(p)
	p.global_position = pos
	p.play()
	p.finished.connect(p.queue_free)


## Driftwright's hitstop: the world all but stops for a few frames when a heavy blow lands.
static func hitstop(secs: float) -> void:
	var tree := Engine.get_main_loop() as SceneTree
	if not tree or secs <= 0.0:
		return
	Engine.time_scale = 0.06
	tree.create_timer(secs, true, false, true).timeout.connect(func(): Engine.time_scale = 1.0)


## A short burst of blood where a blow lands.
static func blood(pos: Vector3, dir: Vector3, amount := 1.0) -> void:
	var tree := Engine.get_main_loop() as SceneTree
	if not tree:
		return
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.emitting = false
	p.amount = int(18 * amount) + 6
	p.lifetime = 0.7
	p.explosiveness = 0.95
	p.direction = dir.normalized() if dir.length() > 0.01 else Vector3.UP
	p.spread = 35.0
	p.initial_velocity_min = 1.2
	p.initial_velocity_max = 3.2
	p.gravity = Vector3(0, -9.8, 0)
	p.scale_amount_min = 0.5
	p.scale_amount_max = 1.2
	var m := SphereMesh.new()
	m.radius = 0.018
	m.height = 0.036
	m.radial_segments = 6
	m.rings = 3
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.36, 0.02, 0.02)
	mat.roughness = 0.4
	m.material = mat
	p.mesh = m
	tree.root.add_child(p)
	p.global_position = pos
	p.emitting = true
	tree.create_timer(1.5).timeout.connect(p.queue_free)

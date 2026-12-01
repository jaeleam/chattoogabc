extends Node3D
## Headless movement check: walk into a 0.4 m step, then into deep water (swim, breath), then a 1.2 m ledge.
var p: TestWalker
var t := 0.0
var phase := 0
var tried := false
var grabbed := false
var maxy := 0.0

func _box(pos: Vector3, size: Vector3) -> void:
	var b := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = size
	cs.shape = sh
	b.add_child(cs)
	add_child(b)
	b.position = pos

func _ready() -> void:
	_box(Vector3(0, -0.5, 0), Vector3(200, 1, 200))           # ground at y 0
	_box(Vector3(0, 0.2, -5), Vector3(4, 0.4, 2))              # a 0.4 m step at z -4..-6
	_box(Vector3(10, 0.6, -5), Vector3(4, 1.2, 2))             # a 1.2 m ledge
	p = (load("res://scenes/player.tscn") as PackedScene).instantiate()
	add_child(p)
	p.global_position = Vector3(0, 0.1, 0)
	# Water: a pool at x 20..40 whose surface is y 0 and floor y -3.
	_box(Vector3(140, -3.5, 0), Vector3(20, 1, 200))
	p.water_y = func(q: Vector3) -> float: return 0.0 if q.x > 130.0 and q.x < 150.0 else -INF
	Input.action_press("move_forward")

func _physics_process(delta: float) -> void:
	t += delta
	if phase == 0:
		maxy = maxf(maxy, p.global_position.y)
	if phase == 0 and t > 2.5:
		print("step test: highest y=%.2f (0.4 if it went up the step), ended z=%.2f" % [maxy, p.global_position.z])
		phase = 1
		p.global_position = Vector3(10, 0.1, -2.5)
		t = 0.0
	elif phase == 1 and t > 0.6 and not tried:
		tried = true
		print("mantle call: ", p._try_mantle(), " at z=%.2f" % p.global_position.z)
	elif phase == 1 and t > 1.15:
		print("ledge test: y=%.2f (on the ledge if ~1.2) mantling=%s" % [p.global_position.y, p.mantling])
		phase = 2
		Input.action_release("move_forward")
		p.global_position = Vector3(140, -2.9, 0)
		t = 0.0
	elif phase == 2 and t > 3.0 and phase != 9:
		print("water test: swimming=%s underwater=%s y=%.2f" % [p.swimming, p.underwater, p.global_position.y])
		# Climb test: a 4 m wall at x -20; face it, grab, hold W 2 s.
		_box(Vector3(-20, 2.0, -6), Vector3(4, 4, 2))
		p.global_position = Vector3(-20, 0.1, -4.4)
		p.rotation.y = 0.0
		p.swimming = false
		phase = 3
		t = 0.0
	elif phase == 3 and t > 0.1 and not grabbed:
		grabbed = true
		print("grab: ", p._try_grab())
		Input.action_press("move_forward")
	elif phase == 3 and t > 2.6:
		print("climb test: y=%.2f climbing=%s (on top ~4.0 or climbing up)" % [p.global_position.y, p.climbing])
		get_tree().quit()
	elif false:
		print("water test: swimming=%s underwater=%s y=%.2f breath=%.1f vel=%s" % [p.swimming, p.underwater, p.global_position.y, p.breath, p.velocity])
		get_tree().quit()

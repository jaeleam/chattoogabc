extends Node3D
var sc: ScatterCollision
var dummy: Node3D
var n := 0
func _ready() -> void:
	dummy = Node3D.new()
	add_child(dummy)
	dummy.global_position = Vector3(3438, 63, 3000)
	sc = ScatterCollision.new()
	add_child(sc)
	sc.setup("v2", dummy)
func _physics_process(_d: float) -> void:
	n += 1
	if n == 5:
		var bodies := sc.get_children().filter(func(c): return c is StaticBody3D)
		var shapes := 0
		for b in bodies: shapes += b.get_child_count()
		print("col test: bodies ", bodies.size(), " shapes ", shapes)
		# ray at the first tree collider near the start
		var rec := sc._rec
		var best := -1
		var bd := 1e9
		for i in range(0, rec.size(), sc._nf):
			if int(rec[i]) != 0: continue
			var d := Vector2(rec[i+1] - 3438, rec[i+3] - 3000).length()
			if d < bd: bd = d; best = i
		var tp := Vector3(rec[best+1], rec[best+2] + 1.0, rec[best+3])
		var q := PhysicsRayQueryParameters3D.create(tp + Vector3(3, 0, 0), tp - Vector3(3, 0, 0), 0xFFFFFFFF)
		var hit := get_world_3d().direct_space_state.intersect_ray(q)
		print("col test: tree at ", tp, " r ", rec[best+4], " ray hit ", hit.get("position", "none"), " layer ", hit.get("collider").collision_layer if hit.has("collider") else -1)
		get_tree().quit()

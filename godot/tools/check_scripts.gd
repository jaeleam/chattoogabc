extends SceneTree
## Loads every script under res://scripts so compile errors show up (autoloads are available).
func _initialize() -> void:
	var bad := 0
	for f in DirAccess.get_files_at("res://scripts"):
		if f.ends_with(".gd"):
			var s: Script = load("res://scripts/" + f)
			if s == null or not s.can_instantiate():
				print("FAILED: ", f)
				bad += 1
	print("check_scripts: %d failed" % bad)
	quit(bad)

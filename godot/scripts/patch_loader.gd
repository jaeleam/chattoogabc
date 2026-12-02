extends Node
## Base build + patches (Joe, Dec 1): the game ships as one big base export, then small patch packs with only
## what changed. At startup, before anything else loads, this loads every patches/*.pck beside the game in
## version order (patch_001.pck, patch_002.pck, ...), each one replacing the files it carries.
##
## It must stay the FIRST autoload, so later autoloads (GS) and the main scene load from the patched files.
## Keep it self-contained: it must not reference any other script, or that script would load unpatched.

const BUILD := "base 001"           # the base this export is; patches name the base they sit on
static var loaded: PackedStringArray = []
static var base_id := BUILD


func _init() -> void:
	if OS.has_feature("editor"):
		return
	var dir := OS.get_executable_path().get_base_dir().path_join("patches")
	if not DirAccess.dir_exists_absolute(dir):
		return
	var files := Array(DirAccess.get_files_at(dir)).filter(func(f): return String(f).get_extension() == "pck")
	files.sort_custom(func(a, b): return String(a).naturalnocasecmp_to(String(b)) < 0)
	for f in files:
		var ok := ProjectSettings.load_resource_pack(dir.path_join(f), true)
		if ok:
			loaded.append(String(f).get_basename())
		print("patch %s: %s" % [f, "loaded" if ok else "FAILED"])


## "base 001 + patch_001, patch_002" for the readout and the title.
static func label() -> String:
	return BUILD + ("" if loaded.is_empty() else " + " + ", ".join(loaded))

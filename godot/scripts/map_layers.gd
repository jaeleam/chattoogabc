class_name MapLayers
extends Node3D
## Places the map-data JSON layers in the world, straight from their game coordinates:
##   - water: a flat ribbon along every stream centerline at its water height (always on)
##   - markers (M toggles): resource sites, caves, fauna features, the four ways up,
##     ridge paths, game trails and waterfalls, with labels on the important ones.
## Reads res://terrain/<map>/layers/*.json (copies of map-data's files).

const WATER_COLOR := Color(0.24, 0.36, 0.42)

# type -> [color, pillar height m, label?]
const SITE_STYLE := {
	"cave_entrance": [Color(0.15, 0.12, 0.10), 18.0, true],
	"chert_quarry": [Color(0.85, 0.85, 0.80), 25.0, true],
	"chert_nodule": [Color(0.80, 0.80, 0.75), 3.0, false],
	"iron_outcrop": [Color(0.70, 0.18, 0.12), 25.0, true],
	"iron_nodule": [Color(0.60, 0.30, 0.15), 3.0, false],
	"coal_seam": [Color(0.08, 0.08, 0.08), 25.0, true],
	"coal_float": [Color(0.12, 0.12, 0.12), 3.0, false],
}
const FEATURE_STYLE := {
	"spring": [Color(0.30, 0.85, 1.00), 12.0, true],
	"mineral_lick": [Color(1.00, 1.00, 1.00), 12.0, true],
	"grazing_ground": [Color(0.55, 0.85, 0.35), 8.0, true],
	"ford": [Color(0.25, 0.45, 1.00), 8.0, true],
	"den": [Color(0.85, 0.20, 0.20), 10.0, true],
}

var _markers: Node3D
var terrain: Terrain3D
var water_fixed := 0   ## stream points raised because their water height was below the ground
var water_points := 0


func markers_visible() -> bool:
	return _markers != null and _markers.visible


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("toggle_markers") and _markers:
		_markers.visible = not _markers.visible


func build(layers_dir: String, _places: Places) -> void:
	_markers = Node3D.new()
	_markers.name = "Markers"
	add_child(_markers)
	var streams = _load(layers_dir + "/chattooga_streams.json")
	if streams:
		_build_water(streams.streams)
	var res = _load(layers_dir + "/chattooga_resources.json")
	if res:
		_build_sites(res.sites)
	var fauna = _load(layers_dir + "/chattooga_fauna.json")
	if fauna:
		_build_features(fauna.features)
		for r in fauna.get("ridgelines", []):
			_line(r.points_xyz, Color(1.0, 0.55, 0.1), 0.6)
		for t in fauna.get("trails", []):
			_line(t.points_xyz, Color(0.55, 0.35, 0.2), 0.4)
	var esc = _load(layers_dir + "/chattooga_escarpment.json")
	if esc:
		for r in esc.routes:
			_line(r.points_xyz, Color(1.0, 0.9, 0.2), 1.0)
			var b: Array = r.bottom_xyz
			var t: Array = r.top_xyz
			_label("Way up %d\n%d m, max %.0f°" % [r.id, r.length_m, r.max_grade_deg], Vector3(b[0], b[1] + 14.0, b[2]), Color(1, 0.9, 0.2), 6000.0, 2.0)
			_label("Way up %d (top)" % r.id, Vector3(t[0], t[1] + 10.0, t[2]), Color(1, 0.9, 0.2), 3000.0, 1.4)
		for w in esc.get("waterfalls_xyz", []):
			_label("Waterfall", Vector3(w[0], w[1] + 8.0, w[2]), Color(0.6, 0.9, 1.0), 2000.0, 1.0)


func _load(path: String):
	if not FileAccess.file_exists(path):
		push_warning("MapLayers: missing " + path)
		return null
	return JSON.parse_string(FileAccess.get_file_as_string(path))


# --- Water -------------------------------------------------------------------

func _build_water(streams: Array) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_normal(Vector3.UP)
	for s in streams:
		var pts: Array = s.points_xyz
		if pts.size() < 2:
			continue
		var half: float = float(s.width_m) * 0.5
		var min_depth: float = clampf(float(s.get("depth_m", 1.0)) * 0.5, 0.3, 1.0)
		var prev_l := Vector3.ZERO
		var prev_r := Vector3.ZERO
		for i in pts.size():
			var p := Vector3(pts[i][0], pts[i][1], pts[i][2])
			# map-data v2 bug: many small creeks carry water heights below their channel bed.
			# Keep the surface at least a shallow depth above the ground until that's fixed.
			water_points += 1
			if terrain and terrain.data:
				var g: float = terrain.data.get_height(p)
				if not is_nan(g) and p.y < g + min_depth:
					p.y = g + min_depth
					water_fixed += 1
			var a := Vector3(pts[maxi(i - 1, 0)][0], 0, pts[maxi(i - 1, 0)][2])
			var b := Vector3(pts[mini(i + 1, pts.size() - 1)][0], 0, pts[mini(i + 1, pts.size() - 1)][2])
			var dir := (b - a).normalized()
			var side := Vector3(-dir.z, 0, dir.x) * half
			var l := p - side
			var r := p + side
			if i > 0:
				st.add_vertex(prev_l); st.add_vertex(prev_r); st.add_vertex(r)
				st.add_vertex(prev_l); st.add_vertex(r); st.add_vertex(l)
			prev_l = l
			prev_r = r
	print("MapLayers: water %d points, %d raised to sit above the ground" % [water_points, water_fixed])
	var mi := MeshInstance3D.new()
	mi.name = "Water"
	mi.mesh = st.commit()
	var mat := StandardMaterial3D.new()
	mat.albedo_color = WATER_COLOR
	mat.roughness = 0.08
	mat.metallic_specular = 0.8
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


# --- Markers -----------------------------------------------------------------

func _build_sites(sites: Array) -> void:
	for s in sites:
		var style: Array = SITE_STYLE.get(s.type, [Color.MAGENTA, 5.0, false])
		var p := Vector3(s.pos_xyz[0], s.pos_xyz[1], s.pos_xyz[2])
		_pillar(p, style[1], style[0])
		if style[2]:
			var title := String(s.type).replace("_", " ").capitalize()
			if s.type == "cave_entrance":
				title = "Cave (%s)" % s.tier
				var f: Array = s.get("facing_dir_xz", [0, 0])
				if Vector2(f[0], f[1]).length() > 0.1:
					_line([[p.x, p.y, p.z], [p.x + f[0] * 20.0, p.y, p.z + f[1] * 20.0]], Color(0.9, 0.9, 0.9), 1.5)
			_label(title, p + Vector3(0, style[1] + 4.0, 0), style[0].lightened(0.4), 2500.0, 1.2)


func _build_features(features: Array) -> void:
	for f in features:
		var style: Array = FEATURE_STYLE.get(f.type, [Color.MAGENTA, 6.0, false])
		var p := Vector3(f.pos_xyz[0], f.pos_xyz[1], f.pos_xyz[2])
		_pillar(p, style[1], style[0])
		if style[2]:
			var title := String(f.type).replace("_", " ").capitalize()
			if f.get("name"):
				title = String(f.name)
			if f.type == "den" and f.get("species"):
				title = "Den: " + String(f.species).replace("_", " ")
			_label(title, p + Vector3(0, style[1] + 3.0, 0), style[0].lightened(0.3), 1500.0, 1.0)


func _pillar(p: Vector3, height: float, color: Color) -> void:
	var mi := MeshInstance3D.new()
	var m := CylinderMesh.new()
	m.top_radius = 0.2 if height < 5.0 else 0.4
	m.bottom_radius = m.top_radius
	m.height = height
	m.radial_segments = 6
	mi.mesh = m
	mi.material_override = _flat(color)
	mi.position = p + Vector3(0, height * 0.5, 0)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_markers.add_child(mi)


func _line(points: Array, color: Color, lift: float) -> void:
	if points.size() < 2:
		return
	var im := ImmediateMesh.new()
	im.surface_begin(Mesh.PRIMITIVE_LINE_STRIP)
	for pt in points:
		im.surface_add_vertex(Vector3(pt[0], pt[1] + lift, pt[2]))
	im.surface_end()
	var mi := MeshInstance3D.new()
	mi.mesh = im
	mi.material_override = _flat(color)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_markers.add_child(mi)


func _label(text: String, pos: Vector3, color: Color, max_dist: float, size: float) -> void:
	var l := Label3D.new()
	l.text = text
	l.position = pos
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.modulate = color
	l.outline_size = 8
	l.font_size = 48
	l.pixel_size = 0.04 * size
	l.visibility_range_end = max_dist
	_markers.add_child(l)


var _flat_cache := {}
func _flat(color: Color) -> StandardMaterial3D:
	if _flat_cache.has(color):
		return _flat_cache[color]
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = color
	_flat_cache[color] = m
	return m

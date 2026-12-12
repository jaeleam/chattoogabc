class_name MapLayers
extends Node3D
## Places the map-data JSON layers in the world, straight from their game coordinates:
##   - water: a flat ribbon along every stream centerline at its water height (always on)
##   - markers (M toggles): resource sites, caves, fauna features, the four ways up,
##     ridge paths, game trails, waterfalls and people's camps, with labels.
##   - backdrop: low-detail scenery 10 km past every edge (terrain/<map>/backdrop.bin)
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
const CAMP_COLOR := {
	"settled_camp": Color(0.95, 0.75, 0.35),
	"nomadic_camp": Color(0.85, 0.85, 0.55),
	"hostile_camp": Color(0.95, 0.30, 0.25),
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


var _layers_dir := ""


func build(layers_dir: String, _places: Places) -> void:
	_layers_dir = layers_dir
	_markers = Node3D.new()
	_markers.name = "Markers"
	add_child(_markers)
	var streams = _load(layers_dir + "/chattooga_streams.json")
	if streams:
		_build_water(streams.streams)
	var swamps = _load(layers_dir + "/chattooga_swamps.json")
	if swamps:
		_build_swamps(swamps.swamps)
	if FileAccess.file_exists(layers_dir + "/sea_outline.json"):
		_build_sea(_load(layers_dir + "/sea_outline.json"))
	var res = _load(layers_dir + "/chattooga_resources.json")
	if res:
		_build_sites(res.sites)
	var metals = _load(layers_dir + "/chattooga_metals.json")
	if metals:
		_build_metals(metals)
	var fauna = _load(layers_dir + "/chattooga_fauna.json")
	if fauna:
		_build_features(fauna.features)
		for r in fauna.get("ridgelines", []):
			_line(r.points_xyz, Color(1.0, 0.55, 0.1), 0.6)
		for t in fauna.get("trails", []):
			_line(t.points_xyz, Color(0.55, 0.35, 0.2), 0.4)
	var camps = _load(layers_dir + "/chattooga_camps.json")
	if camps:
		for c in camps.camps:
			var p := Vector3(c.pos_xyz[0], c.pos_xyz[1], c.pos_xyz[2])
			var col: Color = CAMP_COLOR.get(c.type, Color.WHITE)
			_pillar(p, 16.0, col)
			var title := "%s (%s)" % [String(c.type).replace("_", " ").capitalize(), c.get("size", "")]
			_label(title + "\n" + String(c.get("people", "")), p + Vector3(0, 21.0, 0), col, 3000.0, 1.3)
	var poi = _load(layers_dir + "/chattooga_poi.json")
	if poi:
		_build_landmarks(poi.get("landmarks", []))
		_build_pois(poi.get("pois", []))
	var ground = _load(layers_dir + "/chattooga_ground.json")
	if ground:
		for r in ground.get("rock_shelters", []):
			var p := Vector3(r.pos_xyz[0], r.pos_xyz[1], r.pos_xyz[2])
			_pillar(p, 10.0, Color(0.95, 0.55, 0.85))
			_label("Rock shelter %d%s" % [r.id, " (rock house)" if String(r.kind).begins_with("rock house") else ""],
				p + Vector3(0, 14.0, 0), Color(0.95, 0.6, 0.9), 1500.0, 1.1)
	_build_backdrop(layers_dir.get_base_dir())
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
		# Map data (Dec 1): the water surface width per point (the class width was narrower than the water).
		var widths: Array = s.get("water_widths_m", s.get("widths_m", []))
		var min_depth := 0.05  # safety net only; map-data fixed stream heights (Nov 29)
		var prev_l := Vector3.ZERO
		var prev_r := Vector3.ZERO
		var prev_v := 0.0
		var v := 0.0
		for i in pts.size():
			var p := Vector3(pts[i][0], pts[i][1], pts[i][2])
			water_points += 1
			if terrain and terrain.data:
				var g: float = terrain.data.get_height(p)
				if not is_nan(g) and p.y < g + min_depth:
					p.y = g + min_depth
					water_fixed += 1
			if i > 0:
				v += Vector2(pts[i][0] - pts[i - 1][0], pts[i][2] - pts[i - 1][2]).length()
			var half: float = (float(widths[i]) if i < widths.size() else float(s.width_m)) * 0.5
			var a := Vector3(pts[maxi(i - 1, 0)][0], 0, pts[maxi(i - 1, 0)][2])
			var b := Vector3(pts[mini(i + 1, pts.size() - 1)][0], 0, pts[mini(i + 1, pts.size() - 1)][2])
			var dir := (b - a).normalized()
			var side := Vector3(-dir.z, 0, dir.x) * half
			var l := p - side
			var r := p + side
			if i > 0:
				st.set_uv(Vector2(0, prev_v)); st.add_vertex(prev_l)
				st.set_uv(Vector2(1, prev_v)); st.add_vertex(prev_r)
				st.set_uv(Vector2(1, v)); st.add_vertex(r)
				st.set_uv(Vector2(0, prev_v)); st.add_vertex(prev_l)
				st.set_uv(Vector2(1, v)); st.add_vertex(r)
				st.set_uv(Vector2(0, v)); st.add_vertex(l)
			prev_l = l
			prev_r = r
			prev_v = v
	print("MapLayers: water %d points, %d raised to sit above the ground" % [water_points, water_fixed])
	var mi := MeshInstance3D.new()
	mi.name = "Water"
	mi.mesh = st.commit()
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/stream_water.gdshader")
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


## Swamp water: a flat plane at water_y inside each outline (ground there is carved 0.25 m low).
func _build_swamps(swamps: Array) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_normal(Vector3.UP)
	var n := 0
	for sw in swamps:
		var poly := PackedVector2Array()
		for pt in sw.outline_xz:
			poly.append(Vector2(pt[0], pt[1]))
		var tris := Geometry2D.triangulate_polygon(poly)
		var y: float = sw.water_y
		for i in tris:
			st.add_vertex(Vector3(poly[i].x, y, poly[i].y))
		if not tris.is_empty():
			n += 1
	var mi := MeshInstance3D.new()
	mi.name = "Swamps"
	mi.mesh = st.commit()
	var mat := StandardMaterial3D.new()
	mat.albedo_color = WATER_COLOR.darkened(0.15).lerp(Color(0.35, 0.38, 0.25), 0.3)
	mat.roughness = 0.2
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	print("MapLayers: %d of %d swamp patches drawn" % [n, swamps.size()])


## Map v3's sea: a water plane at sea level over the sea's outline (grown a little under the beach) and the
## open water past the south edge. Waves and foam are in the shader (shaders/sea_water.gdshader).
func _build_sea(sea: Dictionary) -> void:
	var y := float(sea.get("sea_level_y", 0.0))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_normal(Vector3.UP)
	var polys: Array = sea.get("outlines_xz", []).duplicate()
	if sea.has("open_sea_xz"):
		polys.append(sea.open_sea_xz)
	var n := 0
	for outline in polys:
		var poly := PackedVector2Array()
		for pt in outline:
			poly.append(Vector2(pt[0], pt[1]))
		var tris := Geometry2D.triangulate_polygon(poly)
		if tris.is_empty():
			tris = Geometry2D.triangulate_delaunay(poly)   # a self-touching outline: fall back, may overfill
		for i in tris:
			st.add_vertex(Vector3(poly[i].x, y, poly[i].y))
		if not tris.is_empty():
			n += 1
	var mi := MeshInstance3D.new()
	mi.name = "Sea"
	mi.mesh = st.commit()
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/sea_water.gdshader")
	var dm := _layers_dir.get_base_dir() + "/" + String(sea.get("depth_map", ""))
	if sea.has("depth_map") and ResourceLoader.exists(dm):
		mat.set_shader_parameter("depth_map", load(dm) as Texture2D)
		var r: Array = sea.get("depth_map_rect_xz", [0, 0, 8000, 10000])
		mat.set_shader_parameter("depth_rect", Vector4(r[0], r[1], r[2], r[3]))
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-20000, y - 5.0, -20000), Vector3(60000, 10.0, 80000))
	add_child(mi)
	print("MapLayers: sea drawn from %d of %d outlines" % [n, polys.size()])


# --- Gameplay layer ------------------------------------------------------------

const POI_COLOR := {
	"burned_glade": Color(0.25, 0.22, 0.2), "bone_scatter": Color(0.95, 0.93, 0.85),
	"rock_ledge_shelter": Color(0.9, 0.6, 0.85), "ledge_overlook": Color(1.0, 0.8, 0.3),
	"giant_beech": Color(0.75, 0.45, 0.2), "sinkhole": Color(0.35, 0.3, 0.45),
	"deadfall_tangle": Color(0.5, 0.35, 0.2), "canebrake": Color(0.6, 0.75, 0.3),
	"slough": Color(0.3, 0.5, 0.55), "beaver_dam": Color(0.55, 0.4, 0.25),
	"caprock_pavement": Color(0.85, 0.8, 0.7), "plateau_bog": Color(0.4, 0.6, 0.35),
	"pine_island": Color(0.35, 0.55, 0.3),
}


## Landmarks are always shown: a stand-in rock silhouette at the suggested height until the
## hero meshes exist. Their labels go with the markers (M).
func _build_landmarks(landmarks: Array) -> void:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.55, 0.50, 0.44)
	mat.roughness = 1.0
	# Landmarks that are now real things in the world (hero trees, the carved crater) get a label only.
	var heroes := []
	var hp := _layers_dir + "/chattooga_hero_trees.json"
	if FileAccess.file_exists(hp):
		for t in JSON.parse_string(FileAccess.get_file_as_string(hp)).get("hero_trees", []):
			heroes.append(Vector2(t.pos_xyz[0], t.pos_xyz[2]))
	for l in landmarks:
		var p := Vector3(l.pos_xyz[0], l.pos_xyz[1], l.pos_xyz[2])
		var h: float = float(l.get("silhouette_height_m", 10.0))
		var real := "crater" in String(l.name).to_lower()
		for hv in heroes:
			if hv.distance_to(Vector2(p.x, p.z)) < 40.0:
				real = true
		if h < 2.0 or real:  # a terrain feature (a knob, a sink): label only
			_label(String(l.name), p + Vector3(0, 12.0, 0), Color(1.0, 0.95, 0.75), 5000.0, 2.2)
			continue
		var mi := MeshInstance3D.new()
		var m := CylinderMesh.new()
		m.top_radius = h * 0.25
		m.bottom_radius = h * 0.45
		m.height = h
		m.radial_segments = 7
		m.rings = 1
		mi.mesh = m
		mi.material_override = mat
		mi.position = p + Vector3(0, h * 0.5 - 1.0, 0)
		mi.rotation.y = float(hash(l.name) % 628) / 100.0
		mi.name = "Landmark_" + String(l.name).validate_node_name()
		add_child(mi)
		_label(String(l.name), p + Vector3(0, h + 6.0, 0), Color(1.0, 0.95, 0.75), 5000.0, 2.2)


func _build_pois(pois: Array) -> void:
	for q in pois:
		var p := Vector3(q.pos_xyz[0], q.pos_xyz[1], q.pos_xyz[2])
		var col: Color = POI_COLOR.get(q.type, Color.MAGENTA)
		_pillar(p, 5.0, col)
		_label(String(q.type).replace("_", " ").capitalize(), p + Vector3(0, 7.0, 0), col.lightened(0.3), 600.0, 0.8)


# --- Backdrop ----------------------------------------------------------------

func _build_backdrop(map_dir: String) -> void:
	var meta = _load(map_dir + "/backdrop.json")
	if not meta:
		return
	var w := int(meta.width)
	var h := int(meta.height)
	var sp: float = meta.spacing_m
	var heights := FileAccess.get_file_as_bytes(map_dir + "/backdrop.bin").to_float32_array()
	if heights.size() != w * h:
		push_warning("MapLayers: backdrop size mismatch")
		return
	var verts := PackedVector3Array(); verts.resize(w * h)
	var normals := PackedVector3Array(); normals.resize(w * h)
	var colors := PackedColorArray(); colors.resize(w * h)
	var low := Color(0.30, 0.31, 0.26)   # valley woods, seen through haze (dark, so it doesn't read as snow)
	var high := Color(0.36, 0.35, 0.29)  # plateau and ridge tops
	for r in h:
		for c in w:
			var i := r * w + c
			var y := heights[i]
			verts[i] = Vector3(meta.nw_x + c * sp, y, meta.nw_z + r * sp)
			var hl := heights[r * w + maxi(c - 1, 0)]
			var hr := heights[r * w + mini(c + 1, w - 1)]
			var hu := heights[maxi(r - 1, 0) * w + c]
			var hd := heights[mini(r + 1, h - 1) * w + c]
			normals[i] = Vector3(hl - hr, 2.0 * sp, hu - hd).normalized()
			colors[i] = low.lerp(high, clampf(y / 350.0, 0.0, 1.0))
	var idx := PackedInt32Array(); idx.resize((w - 1) * (h - 1) * 6)
	var k := 0
	for r in h - 1:
		for c in w - 1:
			var a := r * w + c
			idx[k] = a; idx[k + 1] = a + 1; idx[k + 2] = a + w
			idx[k + 3] = a + 1; idx[k + 4] = a + w + 1; idx[k + 5] = a + w
			k += 6
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 1.0
	var mi := MeshInstance3D.new()
	mi.name = "Backdrop"
	mi.mesh = mesh
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	print("MapLayers: backdrop %d x %d at %.0f m" % [w, h, sp])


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


## map-data's metals progression (markers, M). The sage caches stay unmarked on purpose.
func _build_metals(m: Dictionary) -> void:
	var iron := Color(0.55, 0.32, 0.2)
	var si: Dictionary = m.get("soft_iron", {})
	if si.has("main_mass"):
		var p: Array = si.main_mass.pos_xyz
		var v := Vector3(p[0], p[1], p[2])
		_pillar(v, 14.0, iron)
		_label("Sky-iron (tier 4)", v + Vector3(0, 18.0, 0), iron.lightened(0.4), 3000.0, 1.3)
		# The mass itself: a dark, rusty lump at the crater floor, too big to move.
		var lump := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.8
		sm.height = 1.1
		lump.mesh = sm
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.25, 0.16, 0.11)
		mat.metallic = 0.6
		mat.roughness = 0.7
		lump.material_override = mat
		lump.position = v + Vector3(0, 0.25, 0)
		add_child(lump)
	for f in si.get("fragments", []):
		_pillar(Vector3(f.pos_xyz[0], f.pos_xyz[1], f.pos_xyz[2]), 3.0, iron)
	for c in m.get("copper_caves", []):
		var p: Array = c.cave_entrance_xyz
		var v := Vector3(p[0], p[1], p[2])
		_pillar(v, 12.0, Color(0.85, 0.5, 0.25))
		_label("Copper cave (tier 3) · %s den" % String(c.get("den_at_entrance", "")).replace("_", " "), v + Vector3(0, 16.0, 0), Color(1.0, 0.75, 0.5), 3000.0, 1.2)
	for h in m.get("hematite_beds", []):
		var v := Vector3(h.pos_xyz[0], h.pos_xyz[1], h.pos_xyz[2])
		_pillar(v, 10.0, Color(0.6, 0.15, 0.12))
		_label("Hematite (tier 5)", v + Vector3(0, 13.0, 0), Color(0.9, 0.5, 0.45), 2500.0, 1.1)
	for c in m.get("clay_beds", []):
		var v := Vector3(c.pos_xyz[0], c.pos_xyz[1], c.pos_xyz[2])
		_pillar(v, 6.0, Color(0.6, 0.66, 0.72))
		_label("Clay", v + Vector3(0, 8.0, 0), Color(0.8, 0.85, 0.9), 1500.0, 1.0)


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

class_name Animals
extends Node3D
## Animals (creature design's spec, spec/chattooga_creatures.json, plus map-data's fauna layer):
##
## Spawning (encounters.md):
##   * Ambient groups 60–320 m away, 65% in the 120° ahead, only where the camera can't see the spot
##     (unless 180 m+ off). 70% snap to places animals use (grazing grounds, springs, licks, fords, dens,
##     giant beeches, sloughs, beaver dams, burned glades, canebrakes, shelters). Region density and
##     boosts; if a zone has no species, the region's list. At most 10 large groups; despawn past 400 m
##     after 10 s unseen (seen groups stay to 500 m).
##   * The encounter director tracks seconds since the last sighting (an animal 16+ px tall at 1080p with
##     a clear line of sight for 1.2 s). At 75 s it stages a group within 35° of your heading, at a
##     readable distance with a clear view; at 140 s it forces one (a group crossing your path).
##   * Flushes: every 45 m walked, a chance by zone of small game hidden 8–20 m ahead that bolts.
##   * Passenger pigeon flocks fly over every 3–6 minutes over forest.
##   * Predator rules: 4 min between staged predators, the short-faced bear at most every 15 min and not
##     in the first 10, none near people camps or the start (first 20 min).
## Behaviour (behavior.md): notice → alert pause (stare) → flee / defend / attack; herds share alarm;
## wolves keep off fire; giants charge if crowded; wounds bleed; a kill leaves a carcass to butcher.
## Animation: the art chat's keyed clips (idle, walk, run, alert, death) where they exist; others glide.
## Ground: sampled under the front and back feet, the body pitched to the slope (Joe: sunk deer).

const SIZE_SCALE := {  # true size -> what the model's height or length is fitted to
	"white_tailed_deer": ["h", 1.25], "elk": ["h", 1.85], "mastodon": ["h", 3.1], "flat_headed_peccary": ["h", 0.95],
	"ground_sloth": ["h", 1.6], "giant_beaver": ["l", 2.0], "dire_wolf": ["h", 1.0], "jaguar": ["h", 1.0],
	"short_faced_bear": ["h", 2.0], "wild_turkey": ["h", 1.0], "passenger_pigeon": ["l", 0.4], "gray_fox": ["h", 0.5],
	"cottontail": ["l", 0.4], "beautiful_armadillo": ["l", 1.2], "black_bear": ["h", 0.95], "gray_wolf": ["h", 0.8],
	"caribou": ["h", 1.2], "vero_tapir": ["h", 1.0],
}
const PREDATORS := ["dire_wolf", "wolf", "jaguar", "short_faced_bear", "black_bear"]
const GIANTS := ["mastodon", "ground_sloth"]
const ANIMAL_LAYER := 16
const ZONE_CLASS := {"grass_openings": "open", "pine_savanna": "open", "marsh": "open", "parkland": "semi",
	"talus_woodland": "semi", "rocky_barrens": "semi", "closed_forest": "closed", "hardwood_groves": "closed", "bottomland_thicket": "closed"}

var target: TestWalker
var terrain: Terrain3D
var bounds: PackedVector2Array
var start: StartArea
var places: Places
var actions: Node                      # for blocking (the player's viewmodel)

var _species := {}                     # id -> merged fauna + creature spec
var _enc := {}
var _regions := {}
var _zone_names := {}
var _veg := PackedByteArray()
var _vw := 0
var _vh := 0
var _anchors := {}                     # anchor type -> Array of Vector3
var _camps: Array = []
var _groups: Array = []
var _scenes := {}
var _fit := {}                         # model path -> [scale, y offset, length, height]
var _rng := RandomNumberGenerator.new()
var _spawn_t := 0.0
var _sight_t := 0.0
var _by_body := {}
var _clips := {}                       # model path -> clips.json clips
var _warm: Array = []                  # [species, model path] still to load and measure in the background
var _hz := {}                           # creature design hit_zones

# Director state (seconds of play)
var last_sighting := 0.0
var dir_note := ""
var regions_ref: Regions
## Region difficulty lock (Joe, Dec 12): animals' health and the damage they do, by the danger where they spawn
## (index = danger 0-5; 0 and 1 are the base game). Loot scales with it once there is loot to scale.
const DANGER_HP := [1.0, 1.0, 1.25, 1.5, 1.8, 2.2]
const DANGER_DMG := [1.0, 1.0, 1.2, 1.4, 1.7, 2.0]


func _danger(at: Vector3) -> int:
	return clampi(regions_ref.danger_at(at), 0, 5) if regions_ref else 0
var _work_at := Vector3.INF
var _work_t := 0.0                     # what the director last did, for the readout
var staged_n := 0
var sightings: Array = []
var _last_staged := -1000.0
var _last_staged_species := ""
var _last_predator := -1000.0
var _last_apex := -1000.0
var _heading := Vector3.FORWARD
var _hist: Array = []
var _walked := 0.0
var _last_pos := Vector3.INF
var _last_flush := -1000.0
var _next_flyover := 200.0
var _flock: MultiMeshInstance3D
var _flock_t := -1.0
var _flock_from := Vector3.ZERO
var _flock_dir := Vector3.ZERO


func setup(map_name: String, player: TestWalker, t: Terrain3D, poly: PackedVector2Array) -> void:
	target = player
	terrain = t
	bounds = poly
	_rng.randomize()
	var dir := MapConfig.map_dir(map_name)
	var f: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "/layers/chattooga_fauna.json"))
	var spec: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://spec/chattooga_creatures.json"))
	_enc = spec.get("encounters", {})
	_hz = spec.get("hit_zones", {})
	if OS.get_environment("SHOW_ZONES") == "1":
		show_zones = true
	_regions = spec.get("regions", {})
	for zn in f.zone_ids:
		_zone_names[int(f.zone_ids[zn])] = zn
	for s in f.species:
		var models: Array = s.get("models", [])
		if models.is_empty() or not SIZE_SCALE.has(s.id):
			continue
		var paths := []
		for m in models:
			var p := "res://assets/models/" + String(m).trim_prefix("art/models/")
			var keyed := p.replace("_rigged.glb", "_anim_keyed.glb")    # the art chat's keyed clips (route A)
			if ResourceLoader.exists(keyed):
				p = keyed
			if ResourceLoader.exists(p):
				paths.append(p)
		if paths.is_empty():
			continue
		s["paths"] = paths
		s.merge(spec.species.get(s.id, {}), true)
		_species[s.id] = s
	for feat in f.get("features", []):
		_anchor(String(feat.type), feat.pos_xyz)
	var poi_path := dir + "/layers/chattooga_poi.json"
	if FileAccess.file_exists(poi_path):
		var poi: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(poi_path))
		for p in poi.get("pois", []):
			_anchor(String(p.type), p.pos_xyz)
		for l in poi.get("landmarks", []):
			_anchor("landmark: " + String(l.name), l.pos_xyz)
	var camps_path := dir + "/layers/chattooga_camps.json"
	if FileAccess.file_exists(camps_path):
		for c in JSON.parse_string(FileAccess.get_file_as_string(camps_path)).get("camps", []):
			_camps.append(Vector3(c.pos_xyz[0], c.pos_xyz[1], c.pos_xyz[2]))
	if FileAccess.file_exists(dir + "/vegetation_16m.bin"):
		_veg = FileAccess.get_file_as_bytes(dir + "/vegetation_16m.bin")
		var world := MapConfig.world_size(MapConfig.load_info(map_name))
		_vw = int(round((world.x + 2.0) / 16.0))
		_vh = _veg.size() / maxi(_vw, 1)
	_make_flock()
	# Joe's few-second stall flying over a wolf pack: each species' model loaded and measured the first time
	# it spawned, on the main thread. Load every model in the background now, then measure one per frame.
	for sid in _species:
		for path in _species[sid].paths:
			if not _warm.has([sid, path]):
				_warm.append([sid, path])
				ResourceLoader.load_threaded_request(path)
	print("Animals: %d species with models, %d anchor types" % [_species.size(), _anchors.size()])


func _anchor(kind: String, p: Array) -> void:
	if not _anchors.has(kind):
		_anchors[kind] = []
	_anchors[kind].append(Vector3(p[0], p[1], p[2]))


func _zone_at(x: float, z: float) -> String:
	if _veg.is_empty():
		return "parkland"
	var c := clampi(int(x / 16.0), 0, _vw - 1)
	var r := clampi(int(z / 16.0), 0, _vh - 1)
	return _zone_names.get(int(_veg[r * _vw + c]), "")


func _region_id(p: Vector3) -> String:
	if not places:
		return ""
	return str(int(places.region_at(p).get("id", 0)))


# --- The loop -------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if not target:
		return
	_tick_warm()
	# A new game or a loaded save winds the clock back; keep the sighting times behind it (Joe saw a
	# negative "seconds since last sighting").
	if last_sighting > GS.play_time:
		last_sighting = GS.play_time
		sightings = sightings.filter(func(t): return float(t) <= GS.play_time)
	_track_player()
	_spawn_t -= delta
	if _spawn_t <= 0.0:
		_spawn_t = float(_enc.get("ambient", {}).get("spawn_tick_s", 2.0))
		_manage()
		# Flying and hovering are test modes: no new groups staged while you're up there (Joe's freeze came
		# flying over a wolf pack; at 50 m/s the director kept staging packs ahead of him).
		if not target.flying and not target.hovering:
			_director()
	_sight_t -= delta
	if _sight_t <= 0.0:
		_sight_t = 0.2
		_check_sightings(0.2)
	_tick_flock(delta)
	var pp := target.global_position
	for g in _groups:
		for a in g.members:
			_step(g, a, pp, delta)


func _track_player() -> void:
	var p := target.global_position
	var now := GS.play_time
	_hist.append([now, p])
	while _hist.size() > 2 and now - float(_hist[0][0]) > 8.0:
		_hist.pop_front()
	var d: Vector3 = p - (_hist[0][1] as Vector3)
	d.y = 0
	if d.length() > 2.0:
		_heading = d.normalized()
	else:
		var f := -target.global_transform.basis.z
		f.y = 0
		_heading = f.normalized() if f.length() > 0.01 else Vector3.FORWARD
	if _last_pos != Vector3.INF:
		_walked += Vector2(p.x - _last_pos.x, p.z - _last_pos.z).length()
	_last_pos = p
	var every := float(_enc.get("flush", {}).get("roll_every_m_walked", 45))
	if _walked >= every:
		_walked = 0.0
		_try_flush()
	# Working in one spot (gathering, crafting, building) for 60 s rolls a flush as if 45 m had been walked.
	if _work_at == Vector3.INF or p.distance_to(_work_at) > 60.0:
		_work_at = p
		_work_t = now
	elif now - _work_t > 60.0:
		_work_t = now
		_try_flush()
	if GS.play_time >= _next_flyover and _flock_t < 0.0:
		_next_flyover = GS.play_time + _rng.randf_range(180, 360)
		if _zone_at(p.x, p.z) in _enc.get("sky", {}).get("zones", ["parkland", "hardwood_groves", "closed_forest"]):
			_start_flyover()


## Spawning and despawning the ambient groups.
func _manage() -> void:
	var amb: Dictionary = _enc.get("ambient", {})
	var pp := target.global_position
	for i in range(_groups.size() - 1, -1, -1):
		var g: Dictionary = _groups[i]
		var lead = _alive_member(g)
		var d := (g.node as Node3D).global_position.distance_to(pp)
		if lead != null:
			d = (lead.node as Node3D).global_position.distance_to(pp)
		if not g.in_view:
			g.unseen = float(g.unseen) + float(amb.get("spawn_tick_s", 2.0))
		var limit := float(amb.get("seen_groups_persist_to_m", 500)) if g.seen else float(amb.get("despawn_m", 400))
		if d > limit and float(g.unseen) >= float(amb.get("despawn_only_when_unseen_s", 10)):
			for a in g.members:
				if is_instance_valid(a.node):
					_by_body.erase((a.body as Object).get_instance_id())
					a.node.queue_free()
			g.node.queue_free()
			_groups.remove_at(i)
	if _large_groups() >= int(amb.get("max_large_groups", 10)):
		return
	var ring: Array = amb.get("ring_m", [60, 320])
	var ang := _rng.randf_range(-deg_to_rad(60), deg_to_rad(60)) if _rng.randf() < float(amb.get("forward_share", 0.65)) else _rng.randf() * TAU
	var at := pp + _heading.rotated(Vector3.UP, ang) * _rng.randf_range(float(ring[0]), float(ring[1]))
	var s := _pick_species(at, false)
	if s.is_empty():
		return
	if _rng.randf() < float(amb.get("anchor_snap_chance", 0.7)):
		var anc := _nearest_anchor(s, at, float(amb.get("anchor_snap_radius_m", 120)))
		if anc != Vector3.INF:
			at = anc + Vector3(_rng.randf_range(-12, 12), 0, _rng.randf_range(-12, 12))
	if at.distance_to(pp) < 180.0 and _visible_spot(at, float(SIZE_SCALE.get(s.id, ["h", 1.0])[1])):
		return
	if not _spawn_ok(s, at) or not _predator_ok(s, at):
		return
	_spawn_group(s, Vector2(at.x, at.z), "graze")


func _large_groups() -> int:
	var n := 0
	for g in _groups:
		if not g.get("small", false):
			n += 1
	return n


## A species for this spot: zone weight × region multiplier × activity × (0.3 if just staged).
func _pick_species(at: Vector3, staged: bool, only_prey := false) -> Dictionary:
	var zone := _zone_at(at.x, at.z)
	var reg: Dictionary = _regions.get(_region_id(at), {})
	var pool := {}
	var total := 0.0
	for id in _species:
		var w := float(_species[id].zones.get(zone, 0))
		pool[id] = w
		total += w
	if total <= 0.0:
		# Spec: if the zone gives no species, use the region's list instead of skipping.
		for id in reg.get("boost", {}):
			if _species.has(id):
				pool[id] = 1.0
	total = 0.0
	for id in pool.keys():
		var s: Dictionary = _species[id]
		var w := float(pool[id]) * float(reg.get("density", 1.0))
		w *= float(reg.get("boost", {}).get(id, 1.0)) * float(reg.get("cut", {}).get(id, 1.0))
		if String(s.get("active", "")).begins_with("night"):
			w *= float(_enc.get("director", {}).get("off_hours_weight", 0.35))   # late afternoon until day/night exist
		if staged and id == _last_staged_species:
			w *= float(_enc.get("director", {}).get("repeat_species_weight", 0.3))
		if id in PREDATORS and (only_prey or not _predator_allowed(id, at)):
			w = 0.0
		if id == "passenger_pigeon":
			w *= 0.3                     # small ground flocks; the big flocks are the flyovers
		if staged and float(SIZE_SCALE.get(id, ["h", 1.0])[1]) < 0.6:
			w = 0.0                      # staged sightings need an animal you can read at range; small game flushes
		pool[id] = w
		total += w
	if total <= 0.0:
		return {}
	var pick := _rng.randf() * total
	for id in pool:
		pick -= float(pool[id])
		if pick <= 0.0:
			return _species[id]
	return {}


func _predator_allowed(id: String, at: Vector3) -> bool:
	var pr: Dictionary = _enc.get("predators", {})
	if start and not start.predators_allowed_at(Vector2(at.x, at.z)):
		return false
	for c in _camps:
		if Vector2(c.x - at.x, c.z - at.z).length() < 300.0:
			return false
	if id in pr.get("apex_species", ["short_faced_bear"]):
		if GS.play_time < float(pr.get("no_apex_before_play_s", 600)) or GS.play_time - _last_apex < float(pr.get("apex_cooldown_s", 900)):
			return false
	return true


func _nearest_anchor(s: Dictionary, near: Vector3, r: float) -> Vector3:
	var best := Vector3.INF
	var bd := r
	for kind in s.get("anchors", []):
		var kn := String(kind).replace("landmark: ", "")
		for key in _anchors:
			if not (String(key) == String(kind) or String(key).contains(kn)):
				continue
			for p in _anchors[key]:
				var d := Vector2(p.x - near.x, p.z - near.z).length()
				if d < bd:
					bd = d
					best = p
	return best


## Threat phases and the predator cap (creature design's balance pass, agreed with systems design's opening):
## no predators for the first 25 minutes, then (from 35 min) half as many, one group at most, no jaguar or
## short-faced bear until the hour; and at any time at most 1 predator group within 400 m (2 in danger 4+).
func _predator_ok(s: Dictionary, at: Vector3) -> bool:
	if s.id in GIANTS or s.id in ["elk"]:
		# Giants keep away from the start through the calm phase (first 35 min): 900 m.
		if GS.play_time < 35.0 * 60.0 and start and start.has_start():
			var sp: Vector3 = start.spawn
			if Vector2(at.x - sp.x, at.z - sp.z).length() < 1200.0:
				return false
		return true
	if not s.id in PREDATORS:
		return true
	var mins := GS.play_time / 60.0
	if mins < 35.0:
		return false
	if mins < 60.0 and (s.id in ["jaguar", "short_faced_bear"] or _rng.randf() < 0.5):
		return false
	var cap := 2 if regions_ref and regions_ref.danger_at(at) >= 4 else 1
	if mins < 60.0:
		cap = 1
	var n := 0
	for g in _groups:
		if String(g.species) in PREDATORS and (g.node as Node3D).global_position.distance_to(target.global_position) < 400.0:
			n += 1
	return n < cap


func _spawn_ok(s: Dictionary, at: Vector3) -> bool:
	if not bounds.is_empty() and not Geometry2D.is_point_in_polygon(Vector2(at.x, at.z), bounds):
		return false
	if places and s.id != "giant_beaver" and places.water_at(Vector3(at.x, _ground(at.x, at.z), at.z), 1.0) != "":
		return false
	# Spring rules (creature design a418fa8): at most 2 groups within 250 m of a spring, only one a large herd.
	# Springs under 800 m apart share one cap (Gamble + Hair, Blowing + Beech).
	for sp in _anchors.get("spring", []):
		var spv: Vector3 = sp
		if Vector2(spv.x - at.x, spv.z - at.z).length() > 250.0:
			continue
		var n := 0
		var big := 0
		for g in _groups:
			var gp: Vector3 = (g.node as Node3D).global_position
			var near := Vector2(spv.x - gp.x, spv.z - gp.z).length() < 250.0
			for sp2 in _anchors.get("spring", []):
				var s2: Vector3 = sp2
				if s2 != spv and Vector2(spv.x - s2.x, spv.z - s2.z).length() < 800.0 and Vector2(s2.x - gp.x, s2.z - gp.z).length() < 250.0:
					near = true
			if near:
				n += 1
				if String(g.species) in ["elk", "mastodon"]:
					big += 1
		if n >= 2 or (big >= 1 and s.id in ["elk", "mastodon"]):
			return false
	return true


## Can the camera see this spot (in the view, nothing in the way)?
func _visible_spot(p: Vector3, height: float) -> bool:
	var cam := target.camera
	var chest := Vector3(p.x, _ground(p.x, p.z) + height * 0.6, p.z)
	if not cam.is_position_in_frustum(chest):
		return false
	return _clear_line(cam.global_position, chest)


## Balance pass (creature design 5db815f): a spot counts as visible if any of 3 rays (head, chest, rump) is
## clear, for placing and for counting sightings; tree trunks near the player blocked the single chest ray.
func _clear_any(cam: Vector3, base: Vector3, h: float, fwd := Vector3.ZERO) -> bool:
	var f := fwd * h * 0.5
	for q in [base + Vector3(0, h * 0.9, 0) + f, base + Vector3(0, h * 0.6, 0), base + Vector3(0, h * 0.6, 0) - f]:
		if _clear_line(cam, q):
			return true
	return false


func _clear_line(a: Vector3, b: Vector3) -> bool:
	var q := PhysicsRayQueryParameters3D.create(a, b, 1)
	q.exclude = [target.get_rid()]
	return target.get_world_3d().direct_space_state.intersect_ray(q).is_empty()


# --- The director --------------------------------------------------------------------------

func _director() -> void:
	var dr: Dictionary = _enc.get("director", {})
	var since := GS.play_time - last_sighting
	if since < float(dr.get("nudge_after_s", 75)) or GS.play_time - _last_staged < float(dr.get("min_gap_s", 40)):
		return
	var force := since >= float(dr.get("force_after_s", 140))
	var pp := target.global_position
	var prey_only := GS.play_time - _last_predator < float(_enc.get("predators", {}).get("cooldown_after_predator_s", 240))
	var s := _pick_species(pp + _heading * 60.0, true, prey_only)
	if s.is_empty():
		dir_note = "no species fits here (%s)" % _region_id(pp)
		return
	var h := float(SIZE_SCALE.get(s.id, ["h", 1.0])[1])
	var cls: String = ZONE_CLASS.get(_zone_at(pp.x, pp.z), "semi")
	var cap := float(_enc.get("max_staged_distance_by_sight_class", {}).get(cls, 100))
	var far := minf(minf(h * float(_enc.get("readable_distance_factor", 50)), cap), float(s.get("staged_max_m", 100)))
	var near := float(s.get("flee_m", 20)) + 5.0 if not s.id in PREDATORS else 40.0
	# Prey goes at the player's current notice range for it + 5 m, where that's still readable (stalking rules);
	# otherwise the arrival grace covers it. Giants never closer than their display distance + 20 m.
	var sight_c := float(_enc.get("noise", {}).get("sight_multiplier_by_class", {}).get(cls, 1.0))
	var notice_now := float(s.get("alert_m", 40)) * _noise() * sight_c + 5.0
	if not s.id in PREDATORS and notice_now < far:
		near = maxf(near, notice_now)
	if s.id in GIANTS:
		near = maxf(near, 60.0 if s.id == "mastodon" else 45.0)
		far = maxf(far, near + 20.0)
	near = minf(near, far * 0.95)
	var activity := _activity(s)
	for i in maxi(int(dr.get("placement_tries", 6)), 12):
		var ang := deg_to_rad(_rng.randf_range(-float(dr.get("cone_deg", 35)), float(dr.get("cone_deg", 35))))
		var at := pp + _heading.rotated(Vector3.UP, ang) * _rng.randf_range(near, far)
		var chest := Vector3(at.x, _ground(at.x, at.z) + h * 0.6, at.z)
		if not _predator_ok(s, at):
			dir_note = "%s: predator cap or threat phase" % s.id
			continue
		if not _spawn_ok(s, at):
			dir_note = "%s: spot refused (water, edge or spring cap)" % s.id
			continue
		if _clear_any(target.camera.global_position, Vector3(at.x, _ground(at.x, at.z), at.z), h, _heading.cross(Vector3.UP)):
			_stage(s, at, activity)
			dir_note = "staged %s %s at %d m" % [s.id, activity, int(at.distance_to(pp))]
			staged_n += 1
			return
		dir_note = "%s: no clear line from you" % s.id
	if force:
		# Crossing: from 70–90° to the side, 60–80 m out, walking across the path 40–60 m ahead.
		var side := 1.0 if _rng.randf() < 0.5 else -1.0
		var cross := pp + _heading * _rng.randf_range(40, 60)
		# Check the crossing point can be seen first (balance pass); otherwise try the other side.
		if not _clear_any(target.camera.global_position, Vector3(cross.x, _ground(cross.x, cross.z), cross.z), h):
			cross = pp + _heading.rotated(Vector3.UP, side * 0.35) * _rng.randf_range(30, 45)
			side = -side
		var from := pp + _heading.rotated(Vector3.UP, side * deg_to_rad(_rng.randf_range(70, 90))) * _rng.randf_range(60, 80)
		var to := cross + (cross - from).normalized() * 60.0
		if not _spawn_ok(s, from):
			# Last resort: straight ahead, line of sight or not; it walks into view.
			from = pp + _heading * _rng.randf_range(70, 90)
		if _spawn_ok(s, from):
			dir_note = "forced crossing: %s" % s.id
			staged_n += 1
			var g := _stage(s, from, "cross")
			for a in g.members:
				a.goal = to + Vector3(_rng.randf_range(-6, 6), 0, _rng.randf_range(-6, 6))


func _activity(s: Dictionary) -> String:
	var u := _rng.randf()
	if String(s.get("active", "")).begins_with("night"):
		return "bedded" if u < 0.7 else "graze"
	return "graze" if u < 0.6 else ("cross" if u < 0.9 else "bedded")


func _stage(s: Dictionary, at: Vector3, activity: String) -> Dictionary:
	_last_staged = GS.play_time
	_last_staged_species = s.id
	if s.id in PREDATORS:
		_last_predator = GS.play_time
		if s.id in _enc.get("predators", {}).get("apex_species", []):
			_last_apex = GS.play_time
	var g := _spawn_group(s, Vector2(at.x, at.z), activity)
	g["staged"] = true
	# A staged group gives you a few seconds to see it before it reacts (it was bolting before it counted).
	for a in g.members:
		a.calm_until = GS.play_time + 8.0
		a.staged_until = GS.play_time + 40.0
	return g


## Sightings: an animal at least 16 px tall (at 1080p), in view with a clear line, for 1.2 s in any 3 s.
func _check_sightings(dt: float) -> void:
	var cam := target.camera
	var k := tan(deg_to_rad(cam.fov) * 0.5) * 2.0
	for g in _groups:
		g.in_view = false
		var counted := false
		for a in g.members:
			if a.state == "dead" or not is_instance_valid(a.node):
				continue
			var n: Node3D = a.node
			var h: float = a.h
			var chest := n.global_position + Vector3(0, h * 0.6, 0)
			if not cam.is_position_in_frustum(chest):
				continue
			var px := h / (k * maxf(cam.global_position.distance_to(chest), 0.1)) * 1080.0
			if px < float(_enc.get("sighting", {}).get("min_px_tall_1080p", 16)):
				continue
			if not _clear_any(cam.global_position, n.global_position, h, -n.global_transform.basis.z):
				continue
			g.in_view = true
			g.unseen = 0.0
			counted = true
			break
		g.view_t = clampf(float(g.view_t) + (dt if counted else -dt * 0.66), 0.0, 3.0)
		if g.view_t >= float(_enc.get("sighting", {}).get("min_visible_s", 1.2)) and GS.play_time - float(g.get("sighted_at", -100.0)) > 20.0:
			g.seen = true
			g.sighted_at = GS.play_time
			last_sighting = GS.play_time
			sightings.append(GS.play_time)
			if g.species in PREDATORS:
				_last_predator = GS.play_time
	while not sightings.is_empty() and GS.play_time - float(sightings[0]) > 600.0:
		sightings.pop_front()


## Debug readout for Joe (creature design asked for it).
## The nearest animal's stalking state (creature design asked for it, to tune by playing).
func nearest_line() -> String:
	var best = null
	var bd := 1e9
	for g in _groups:
		for a in g.members:
			if a.state == "dead" or not is_instance_valid(a.node):
				continue
			var d := (a.node as Node3D).global_position.distance_to(target.global_position)
			if d < bd:
				bd = d
				best = a
	if best == null:
		return ""
	var st := String(best.state)
	if st in ["graze", "bedded", "walk", "hide"]:
		st = "grace" if GS.play_time < float(best.get("calm_until", 0.0)) else "unaware"
	return "NEAREST: %s %d m · %s · notices at %d m · flees at %d m" % [String(best.s.get("name", best.id)).to_lower(), int(bd), st, int(best.get("notice_d", 0)), int(best.get("flee_d", 0))]


func debug_line() -> String:
	return "ANIMALS: %ds since last sighting · %d sightings in 10 min · %d groups · director: %d staged, %s" % [int(GS.play_time - last_sighting), sightings.size(), _groups.size(), staged_n, dir_note if dir_note != "" else "waiting"]


# --- Flushes and flyovers ---------------------------------------------------------------------

func _try_flush() -> void:
	var fl: Dictionary = _enc.get("flush", {})
	if GS.play_time - _last_flush < float(fl.get("min_gap_s", 30)):
		return
	var pp := target.global_position
	if _rng.randf() > float(fl.get("chance_by_zone", {}).get(_zone_at(pp.x, pp.z), 0.1)):
		return
	var opts := []
	for id in fl.get("species", []):
		if _species.has(id):
			opts.append(id)
	if opts.is_empty():
		return
	var s: Dictionary = _species[opts[_rng.randi() % opts.size()]]
	var at := pp + _heading.rotated(Vector3.UP, deg_to_rad(_rng.randf_range(-50, 50))) * _rng.randf_range(8, 20)
	if not _spawn_ok(s, at):
		return
	_last_flush = GS.play_time
	var g := _spawn_group(s, Vector2(at.x, at.z), "hide")
	g["small"] = true


func _make_flock() -> void:
	if not _species.has("passenger_pigeon"):
		return
	var inst: Node3D = (load(_species.passenger_pigeon.paths[0]) as PackedScene).instantiate()
	var mesh: Mesh = null
	for mi in inst.find_children("*", "MeshInstance3D", true, false):
		mesh = (mi as MeshInstance3D).mesh
		break
	inst.free()
	if not mesh:
		return
	_flock = MultiMeshInstance3D.new()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = 300
	mm.visible_instance_count = 0
	_flock.multimesh = mm
	_flock.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_flock)


func _start_flyover() -> void:
	if not _flock:
		return
	var pp := target.global_position
	var side := _heading.rotated(Vector3.UP, PI * 0.5 * (1.0 if _rng.randf() < 0.5 else -1.0))
	_flock_dir = (-side).rotated(Vector3.UP, _rng.randf_range(-0.4, 0.4))
	_flock_from = pp + side * 220.0 + _heading * _rng.randf_range(20, 60) + Vector3(0, _rng.randf_range(40, 80), 0)
	_flock_t = 0.0
	var n := _rng.randi_range(100, 300)
	_flock.multimesh.visible_instance_count = n
	var offs := []
	for i in n:
		offs.append(Vector3(_rng.randf_range(-25, 25), _rng.randf_range(-6, 6), _rng.randf_range(-40, 40)))
	_flock.set_meta("offs", offs)


func _tick_flock(delta: float) -> void:
	if _flock_t < 0.0 or not _flock:
		return
	_flock_t += delta
	var mm := _flock.multimesh
	var offs: Array = _flock.get_meta("offs", [])
	var centre := _flock_from + _flock_dir * 18.0 * _flock_t
	var look := Basis.looking_at(_flock_dir, Vector3.UP)
	var b := look.rotated(Vector3.UP, PI * 0.5).scaled(Vector3.ONE * 0.4)
	for i in mm.visible_instance_count:
		var o: Vector3 = offs[i] if i < offs.size() else Vector3.ZERO
		mm.set_instance_transform(i, Transform3D(b, centre + look * o + Vector3(0, sin(_flock_t * 14.0 + float(i)) * 0.4, 0)))
	if _flock_t > 26.0:
		_flock_t = -1.0
		mm.visible_instance_count = 0


# --- One group ------------------------------------------------------------------------------

func _spawn_group(s: Dictionary, at: Vector2, activity: String) -> Dictionary:
	var g := Node3D.new()
	add_child(g)
	g.global_position = Vector3(at.x, _ground(at.x, at.y), at.y)
	var lo: int = int(s.group[0])
	var hi: int = maxi(lo, mini(int(s.group[1]), int(s.get("render_cap", 12))))
	var n := _rng.randi_range(lo, hi)
	if activity == "hide":
		n = mini(n, 3)
	var members := []
	var group := {"node": g, "members": members, "species": s.id, "seen": false, "in_view": false, "unseen": 0.0, "view_t": 0.0}
	for i in n:
		var path: String = s.paths[_rng.randi() % s.paths.size()]
		var holder := _make(s.id, path)
		var off := Vector2(_rng.randf_range(-6, 6), _rng.randf_range(-6, 6)) * sqrt(float(n))
		holder.position = Vector3(at.x + off.x, _ground(at.x + off.x, at.y + off.y), at.y + off.y)
		holder.rotation.y = _rng.randf() * TAU
		add_child(holder)
		var hp_tab: Dictionary = s.get("hp", {"any": 40})
		var hp := float(hp_tab.get("any", 40))
		if not hp_tab.has("any") and not hp_tab.is_empty():
			hp = float(hp_tab.values()[0])
		var male := path.contains("buck") or path.contains("bull")
		if male:
			hp = float(hp_tab.get("buck", hp_tab.get("bull", hp)))
		elif path.contains("doe") or path.contains("cow"):
			hp = float(hp_tab.get("doe", hp_tab.get("cow", hp)))
		var dg := _danger(holder.position)
		hp *= DANGER_HP[dg]
		var a := {"node": holder, "id": s.id, "s": s, "state": "walk" if activity == "cross" else activity, "t": _rng.randf_range(0, 6),
			"goal": Vector3.INF, "hp": hp, "max_hp": hp, "bleed": 0.0, "atk_t": 0.0, "h": float(holder.get_meta("h", 1.0)),
			"len": float(holder.get_meta("len", 1.0)), "ap": holder.get_meta("ap", null), "male": male, "group": group,
			"clips": holder.get_meta("clips", {}), "lock_t": 0.0, "bleed_t": 0.0, "aware_t": -1000.0, "wounded": false,
			"limp": false, "spears": [], "danger": dg}
		a.calm_until = GS.play_time + 8.0          # arrival grace: every new animal arrives unaware for 8 s
		members.append(a)
		_hitbox(holder, a)
		_play(a, "idle")
	_groups.append(group)
	return group


## One background-loaded model a frame: take it, and measure it once (the fit is cached by path).
func _tick_warm() -> void:
	if _warm.is_empty():
		return
	var w: Array = _warm[0]
	var path: String = w[1]
	if _scenes.has(path) and _fit.has(path):
		_warm.pop_front()
		return
	if not _scenes.has(path):
		if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return
		_scenes[path] = ResourceLoader.load_threaded_get(path)
		return
	var probe := _make(String(w[0]), path)
	probe.free()
	_warm.pop_front()


func _make(id: String, path: String) -> Node3D:
	if not _scenes.has(path):
		var st := ResourceLoader.load_threaded_get_status(path)
		_scenes[path] = ResourceLoader.load_threaded_get(path) if st != ResourceLoader.THREAD_LOAD_INVALID_RESOURCE else load(path)
	var inst: Node3D = (_scenes[path] as PackedScene).instantiate()
	var holder := Node3D.new()
	holder.name = id
	var pivot := Node3D.new()        # pitched to the slope
	pivot.name = "Pivot"
	holder.add_child(pivot)
	pivot.add_child(inst)
	inst.rotation.y = PI * 0.5      # the art faces +X; Godot's forward is -Z
	if not _fit.has(path):
		var aabb: AABB = Transform3D(inst.basis, Vector3.ZERO) * _skinned_aabb(inst)
		var spec: Array = SIZE_SCALE.get(id, ["h", 1.0])
		var cur := aabb.size.y if spec[0] == "h" else maxf(aabb.size.x, aabb.size.z)
		var s: float = float(spec[1]) / maxf(cur, 0.01)
		_fit[path] = [s, -aabb.position.y * s, maxf(aabb.size.z, aabb.size.x) * s, aabb.size.y * s]
	var f: Array = _fit[path]
	inst.scale = Vector3.ONE * float(f[0])
	inst.position.y = float(f[1])
	holder.set_meta("len", float(f[2]))
	holder.set_meta("h", float(f[3]))
	var aps := inst.find_children("*", "AnimationPlayer", true, false)
	if not aps.is_empty():
		var ap := aps[0] as AnimationPlayer
		for nm in ["idle", "walk", "run"]:
			if ap.has_animation(nm):
				ap.get_animation(nm).loop_mode = Animation.LOOP_LINEAR
		holder.set_meta("ap", ap)
	if not _clips.has(path):
		_clips[path] = {}
		var cj := path.get_basename() + ".clips.json"
		if FileAccess.file_exists(cj):
			var data = JSON.parse_string(FileAccess.get_file_as_string(cj))
			if typeof(data) == TYPE_DICTIONARY:
				_clips[path] = data.get("clips", {})
	holder.set_meta("clips", _clips[path])
	for mi in inst.find_children("*", "MeshInstance3D", true, false):
		(mi as GeometryInstance3D).visibility_range_end = 520.0
	return holder


## A body the player's swings can hit (it doesn't block anyone).
func _hitbox(holder: Node3D, a: Dictionary) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = ANIMAL_LAYER
	body.collision_mask = 0
	body.set_meta("animal", true)
	var z := _zones(a)
	var bb: AABB = z.body
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(maxf(bb.size.x, 0.25), maxf(bb.size.y, 0.2), maxf(bb.size.z, 0.3))
	cs.shape = box
	cs.position = bb.get_center()
	body.add_child(cs)
	var caps: Array = [z.head]
	if z.has("legs"):
		caps.append_array(z.legs)
	for seg in caps:
		var p0: Vector3 = seg[0]
		var p1: Vector3 = seg[1]
		var c2 := CollisionShape3D.new()
		var cap := CapsuleShape3D.new()
		cap.radius = float(seg[2])
		cap.height = p0.distance_to(p1) + float(seg[2]) * 2.0
		c2.shape = cap
		var y := (p1 - p0).normalized()
		var x := y.cross(Vector3.FORWARD if absf(y.z) < 0.9 else Vector3.RIGHT).normalized()
		c2.transform = Transform3D(Basis(x, y, x.cross(y)), (p0 + p1) * 0.5)
		body.add_child(c2)
	var pivot := holder.get_node_or_null("Pivot") as Node3D
	(pivot if pivot else holder).add_child(body)
	a["body"] = body
	_by_body[body.get_instance_id()] = a
	if show_zones:
		_draw_zones(a)


func _play(a: Dictionary, nm: String, speed := 1.0) -> void:
	var ap = a.get("ap")
	if ap == null or not is_instance_valid(ap):
		return
	var p := ap as AnimationPlayer
	# Hit, attack and death play through; the behaviour's idle and walk wait for them.
	if float(a.get("lock_t", 0.0)) > GS.play_time and not nm in ["hit", "attack", "death"]:
		return
	if not p.has_animation(nm):
		# Art's names that differ: the cottontail hops to walk and freezes for alert; wolves sneak to stalk.
		nm = {"walk": "hop", "alert": "freeze", "hide": "freeze", "stalk": "sneak"}.get(nm, nm) if p.has_animation({"walk": "hop", "alert": "freeze", "hide": "freeze", "stalk": "sneak"}.get(nm, "")) else nm
	if not p.has_animation(nm):
		nm = {"graze": "idle", "bedded": "idle", "alert": "idle", "hide": "idle", "hit": "", "attack": "run", "sneak": "walk", "hop": "walk"}.get(nm, "idle")
		if nm == "" or not p.has_animation(nm):
			return
	# clips.json: play walk and run at game speed / authored speed (art's wave 1 notes).
	var cl: Dictionary = a.get("clips", {}).get(nm, {})
	if cl.has("authored_speed_mps") and nm in ["walk", "run", "hop", "sneak"] and a.has("v"):
		speed = clampf(float(a.v) / maxf(float(cl.authored_speed_mps), 0.1), 0.4, 2.5)
	if nm in ["hit", "attack"]:
		a.lock_t = GS.play_time + p.get_animation(nm).length
		p.speed_scale = 1.0
		p.play(nm, 0.08)
		p.seek(0.0, true)
		return
	p.speed_scale = speed
	if p.current_animation != nm:
		p.play(nm, 0.2)


func _alive_member(g: Dictionary):
	for a in g.members:
		if a.state != "dead" and is_instance_valid(a.node):
			return a
	return null


# --- Behaviour ---------------------------------------------------------------------------------

func _noise() -> float:
	var nm: Dictionary = _enc.get("noise", {}).get("player_speed_multiplier", {})
	var hs := Vector2(target.velocity.x, target.velocity.z).length()
	if target.crouching:
		# Crouched still x0.35, crouch-walking x0.5, and x0.7 more in grass cover (balance pass).
		var c := float(nm.get("crouch_still", 0.35)) if hs < 0.3 else float(nm.get("crouch_walk", 0.5))
		var z := _zone_at(target.global_position.x, target.global_position.z)
		if z in ["grass_openings", "marsh", "bottomland_thicket", "pine_savanna"]:
			c *= 0.7
		return c
	return _noise_by_speed(nm, hs)


func _noise_by_speed(nm: Dictionary, hs: float) -> float:
	if hs < 0.3:
		return float(nm.get("still", 0.6))
	if hs < 2.0:
		return float(nm.get("walk", 1.0))
	if hs < 4.5:
		return float(nm.get("jog", 1.6))
	return float(nm.get("sprint", 2.2))


## How close fire is to a point: the player's lit torch, or a lit fire pit.
func _fire_near(p: Vector3) -> float:
	var best := INF
	if bool(GS.active_slot().get("lit", false)):
		best = p.distance_to(target.global_position)
	for d in GS.placed:
		if d.id == "fire_pit" and d.get("lit", false):
			best = minf(best, p.distance_to(Vector3(d.pos[0], d.pos[1], d.pos[2])))
	return best


func _alert_group(g: Dictionary, quick := false) -> void:
	for b in g.members:
		if b.state in ["dead", "flee", "charge"]:
			continue
		var hold: Array = b.s.get("alert_hold_s", [1, 2])
		b.aware_t = GS.play_time
		b.state = "alert"
		b.t = _rng.randf_range(float(hold[0]), float(hold[1])) * (0.2 if quick else 1.0) + _rng.randf() * 0.5


func _step(g: Dictionary, a: Dictionary, pp: Vector3, delta: float) -> void:
	if not is_instance_valid(a.node) or a.state == "dead":
		return
	var n: Node3D = a.node
	if float(a.bleed) > 0.0 and float(a.bleed_t) > 0.0:   # wounds bleed 1 hp/s per 10 damage, for 20 s
		if (a.spears as Array).is_empty():
			a.bleed_t = float(a.bleed_t) - delta
		a.hp = float(a.hp) - float(a.bleed) * delta
		if float(a.hp) <= 0.0:
			_die(a)
			return
	var s: Dictionary = a.s
	var sp: Dictionary = s.get("speeds", {})
	var walk_v := float(sp.get("walk", 1.3))
	var run_v := float(sp.get("run", 8.0)) * (0.6 if a.get("limp", false) else 1.0)
	if not (a.spears as Array).is_empty() and String(s.get("size_class", "medium")) == "medium":
		run_v *= 0.85
	var p := n.position
	var to_p := Vector3(pp.x - p.x, 0, pp.z - p.z)
	var d := to_p.length()
	var cls: String = ZONE_CLASS.get(_zone_at(p.x, p.z), "semi")
	var sight := float(_enc.get("noise", {}).get("sight_multiplier_by_class", {}).get(cls, 1.0))
	var notice := float(s.get("alert_m", 40)) * _noise() * sight * (0.5 if a.state == "bedded" else 1.0)
	# Stalking rules (creature design 5b1fe30): the flee distance scales by the same factors as notice (never under
	# 4 m); an arrival grace of 8 s; an animal only flees after it has noticed you (the stare first).
	var flee_d := maxf(float(s.get("flee_m", 10)) * _noise() * sight, 4.0)
	a.notice_d = notice
	a.flee_d = flee_d
	var graced := GS.play_time < float(a.get("calm_until", 0.0)) and d > 10.0
	if target.flying or target.hovering:
		notice = 0.0           # animals don't notice or hunt a player in the test flight modes
		if String(a.state) in ["stalk", "charge"]:
			a.state = "watch" if not a.id in PREDATORS else "graze"
			a.t = 4.0
	var role := String(s.get("role", "prey"))
	var predator: bool = a.id in PREDATORS
	var defensive: bool = a.id in GIANTS or role.begins_with("neutral") or role.begins_with("defensive")
	a.atk_t = maxf(0.0, float(a.atk_t) - delta)
	a.t = float(a.t) - delta
	var speed := 0.0
	var goal: Vector3 = a.goal
	match String(a.state):
		"hide":
			# Flushed small game: still until you're inside its flee distance, then it bolts.
			if d < maxf(float(s.get("flee_m", 6)), 4.0):
				for b in g.members:
					b.state = "flee"
					b.t = _rng.randf_range(3, 5)
			_play(a, "idle")
			_settle(a)
			return
		"graze", "bedded", "walk":
			if (d < notice and not graced) or d < 6.0:
				_alert_group(g)
				return
			if a.state == "walk" and goal != Vector3.INF:
				speed = walk_v
			elif float(a.t) <= 0.0 and a.state != "bedded":
				a.goal = p + Vector3(_rng.randf_range(-20, 20), 0, _rng.randf_range(-20, 20))
				a.state = "walk"
				a.t = _rng.randf_range(6, 16)
				goal = a.goal
				speed = walk_v
		"alert":
			_face(a, to_p, delta)
			_play(a, "alert")
			var rushing := _approach_speed(to_p) > 1.4
			if float(a.t) > 0.0 and d > flee_d and not rushing:
				_settle(a)
				return
			if predator:
				a.state = "stalk"
			elif defensive:
				a.state = "watch"
				a.t = 4.0
			elif d < flee_d or rushing:
				a.state = "flee"
				a.t = _rng.randf_range(150, 250) / maxf(run_v, 1.0)
			else:
				# Wary walk-off: inside notice but outside the flee distance it walks away, watching: a second
				# chance for a stalker. It bolts if you come inside the flee distance or move in faster than a
				# crouch-walk.
				a.state = "wary"
				a.t = _rng.randf_range(8, 14)
		"wary":
			var away := (-to_p).normalized() if d > 0.01 else Vector3.FORWARD
			if d < flee_d or _approach_speed(to_p) > 1.4:
				a.state = "flee"
				a.t = _rng.randf_range(150, 250) / maxf(run_v, 1.0)
				return
			if d > notice * 1.2 or float(a.t) <= 0.0:
				a.state = "graze"
				a.t = _rng.randf_range(4, 10)
				return
			goal = p + away * 15.0
			speed = walk_v
		"watch":
			# Giants and defensive animals hold their ground and charge if crowded.
			_face(a, to_p, delta)
			_play(a, "idle")
			# Only when crowded (Joe: a mastodon flattened him by Beech Spring Run): a giant charges inside 8 m (a
			# bull mastodon 12 m), or when provoked (hit; hit_animal sets that).
			var charge_r := {"mastodon": (10.0 if GS.play_time < 35.0 * 60.0 else 12.0) if a.male else 8.0, "ground_sloth": 5.0, "flat_headed_peccary": 5.0, "elk": 10.0 if a.male else 0.0}.get(a.id, 0.0) as float
			if charge_r > 0.0 and d < charge_r:
				a.state = "charge"
				a.t = 25.0 / maxf(run_v, 1.0) + 1.0
			elif d > notice * 1.3:
				a.state = "graze"
				a.t = _rng.randf_range(4, 10)
			_settle(a)
			return
		"flee":
			if float(a.t) <= 0.0:
				a.state = "alert"          # stops and looks back once: a second sighting
				a.t = 1.5
				a.goal = Vector3.INF
				return
			var away := (-to_p).normalized() if d > 0.01 else Vector3.FORWARD
			goal = p + away * 20.0
			speed = run_v
		"stalk":
			# Predators close in and attack when the spec's conditions hold (balance pass, predator_attack_tuning).
			var keep := 0.0
			var hp_vm = actions.vm if actions != null else null
			var guard: bool = (hp_vm != null and hp_vm.blocking) or bool(GS.active_slot().get("lit", false))
			if a.id in ["dire_wolf", "wolf"] and (_fire_near(p) < 15.0 or guard):
				keep = 10.0            # standing your ground: weapon raised, lit torch or fire: they hold at 8-12 m
			var pack := 0
			var biting := 0
			var hurt := false
			for b in g.members:
				if b.state != "dead":
					pack += 1
					if b.state in ["warn", "charge"]:
						biting += 1
					if float(b.hp) < float(b.max_hp) * 0.5:
						hurt = true
			if hurt and a.id in ["dire_wolf", "wolf"] and not g.get("broke_off", false):
				# Break off: a pack backs off 60 m when one drops under half health (comes back at most once).
				g.broke_off = true
				for b in g.members:
					if b.state != "dead":
						b.state = "flee"
						b.t = 60.0 / maxf(run_v, 1.0)
				return
			var sprinting_away := Vector2(target.velocity.x, target.velocity.z).length() > 5.0 and d < 40.0
			var attacks := false
			match String(a.id):
				"dire_wolf", "wolf":
					# By day a pack doesn't start on a healthy player unless provoked or the player runs.
					attacks = GS.health < 50.0 or a.get("wounded", false) or sprinting_away
				"short_faced_bear":
					attacks = d < 15.0
				"jaguar":
					var look := -target.camera.global_transform.basis.z
					attacks = d < 12.0 and look.angle_to(-to_p.normalized()) > deg_to_rad(60)
				_:
					attacks = GS.health < 40.0 and pack >= 3
			if attacks and keep == 0.0 and biting < 2:
				# At least 3 s of warning before any bite (the jaguar's ambush excepted).
				if a.id == "jaguar":
					a.state = "charge"
					a.t = 8.0
				else:
					a.state = "warn"
					a.t = 3.0
					if GS.play_time - float(g.get("warned_at", -100.0)) > 10.0:
						g.warned_at = GS.play_time
						GS.say({"dire_wolf": "A low growl. The wolf is coming for you.", "wolf": "A low growl.", "short_faced_bear": "A deep huff. The bear rears up."}.get(a.id, "It's about to charge."), Color(1, 0.55, 0.4))
			elif d > 42.0 or keep > 0.0 or biting >= 2:
				var hold := 40.0 if keep == 0.0 and biting < 2 else maxf(keep, 10.0)
				goal = pp - to_p.normalized() * hold
				speed = walk_v * 1.6
			else:
				_face(a, to_p, delta)
				_play(a, "idle")
				_settle(a)
				return
		"warn":
			# The tell: face the player, stamp and stare (the alert clip); bluff a few metres closer.
			_face(a, to_p, delta)
			_play(a, "alert")
			if float(a.t) <= 0.0:
				a.state = "charge"
				a.t = 8.0
			_settle(a)
			return
		"charge":
			if float(a.t) <= 0.0 or (a.id in ["dire_wolf", "wolf"] and _fire_near(p) < 8.0):
				a.state = "stalk" if predator else "watch"
				a.t = 3.0
				return
			goal = pp
			speed = run_v
			if d < maxf(float(a.len) * 0.6, 1.6):
				_attack_player(a)
				speed = 0.0
	if speed <= 0.0 or goal == Vector3.INF:
		a.v = 0.0
		_play(a, "graze" if a.state == "graze" else ("bedded" if a.state == "bedded" else "idle"))
		_settle(a)
		return
	var dir := Vector2(goal.x - p.x, goal.z - p.z)
	if dir.length() < 0.6:
		a.goal = Vector3.INF
		if a.state == "walk":
			a.state = "graze"
			a.t = _rng.randf_range(4, 12)
		return
	dir = dir.normalized()
	# Flee and charge acceleration (creature design d20690e): from a standstill or a walk, run speed ramps up
	# over accel_s; an animal already running keeps its speed.
	var accel := float(sp.get("accel_s", 0.6))
	var v_now := float(a.get("v", 0.0))
	if speed > v_now and accel > 0.0:
		speed = minf(speed, v_now + run_v / accel * delta)
	var np := Vector2(p.x, p.z) + dir * speed * delta
	if not bounds.is_empty() and not Geometry2D.is_point_in_polygon(np, bounds):
		a.goal = Vector3.INF
		return
	n.position.x = np.x
	n.position.z = np.y
	a.v = speed
	n.rotation.y = lerp_angle(n.rotation.y, atan2(-dir.x, -dir.y), clampf(delta * 5.0, 0, 1))
	if speed > walk_v * 1.8:
		_play(a, "run", clampf(speed / maxf(run_v, 1.0), 0.6, 1.6))
	else:
		_play(a, "walk", clampf(speed / maxf(walk_v, 0.3), 0.6, 2.0))
	_settle(a)


## How fast the player is closing on an animal (m/s, toward it; to_p is animal -> player).
func _approach_speed(to_p: Vector3) -> float:
	var v := Vector3(target.velocity.x, 0, target.velocity.z)
	if to_p.length() < 0.01:
		return 0.0
	return v.dot(-to_p.normalized())


## A throw landing within `r` m of animals alerts them and their group (stalking rules).
func noise_at(pos: Vector3, r: float) -> void:
	for g in _groups:
		for a in g.members:
			if a.state in ["graze", "bedded", "walk", "hide", "wary"] and is_instance_valid(a.node) and (a.node as Node3D).global_position.distance_to(pos) < r:
				a.calm_until = 0.0
				_alert_group(g, true)
				break


func _face(a: Dictionary, to_p: Vector3, delta: float) -> void:
	if to_p.length() < 0.01:
		return
	var n: Node3D = a.node
	n.rotation.y = lerp_angle(n.rotation.y, atan2(-to_p.x, -to_p.z), clampf(delta * 4.0, 0, 1))


## Stand on the ground: sampled under the front and back feet and pitched to the slope (creature
## design's diagnosis of the sunk deer: the height was only sampled under the body's centre).
func _settle(a: Dictionary) -> void:
	var n: Node3D = a.node
	var fwd := -n.global_transform.basis.z
	fwd.y = 0
	fwd = fwd.normalized()
	var half := float(a.len) * 0.35
	var p := n.position
	var front := _ground(p.x + fwd.x * half, p.z + fwd.z * half)
	var back := _ground(p.x - fwd.x * half, p.z - fwd.z * half)
	var mid := _ground(p.x, p.z)
	n.position.y = maxf((front + back) * 0.5, mid - 0.05)
	var pivot := n.get_node_or_null("Pivot") as Node3D
	if pivot and half > 0.05:
		pivot.rotation.x = atan2(front - back, half * 2.0)


func _attack_player(a: Dictionary) -> void:
	if float(a.atk_t) > 0.0:
		return
	var atk = a.s.get("attack")
	if typeof(atk) != TYPE_DICTIONARY:
		return
	var dmg := float(atk.get("damage", 10))
	if a.id == "mastodon" and a.male:
		dmg = 60.0
	a.atk_t = float(atk.get("cooldown_s", 2.0))
	if a.id in ["dire_wolf", "wolf"]:
		dmg = minf(dmg, 10.0)          # balance pass: 10 every 2 s, at most 2 biting
		a.atk_t = maxf(float(a.atk_t), 2.0)
	dmg *= DANGER_DMG[int(a.get("danger", 0))]
	_play(a, "attack")
	# The blow lands on the clip's hit frame (clips.json), and only if you're still there: in reach on the
	# ground and at its height (Joe: wolves hit him while he hovered 38 m up).
	var cl: Dictionary = a.get("clips", {}).get("attack", {})
	var hf = cl.get("hit_frame", 10)
	var frames: Array = hf if typeof(hf) == TYPE_ARRAY else [hf]
	var fps := float(cl.get("fps", 30.0))
	var last_f := 0.0
	for f in frames:
		# Each strike (the doe's hoof strike lands twice) is checked when it lands, with its share of damage.
		await get_tree().create_timer(maxf(float(f) - last_f, 0.0) / fps).timeout
		last_f = float(f)
		if a.state == "dead" or not is_instance_valid(a.node) or not is_instance_valid(target):
			return
		_strike(a, dmg / frames.size())


func _strike(a: Dictionary, dmg: float) -> void:
	var n: Node3D = a.node
	# Dregs enemy.gd _strike(): decide the hit when the blow LANDS: horizontal reach, height (1.8 m; a bear
	# on its hind legs 2.5 m) and the player in front of it (75 deg). Never at the wind-up.
	var dp := target.global_position - n.global_position
	var reach := maxf(float(a.len) * 0.6, 1.6) + 0.5
	var hmax := 2.5 if a.id in ["short_faced_bear", "black_bear", "mastodon", "ground_sloth"] else 1.8
	var fwd := -n.global_transform.basis.z
	var flat := Vector2(dp.x, dp.z)
	if flat.length() > reach or absf(dp.y) > hmax or target.flying or target.hovering:
		return
	if flat.length() > 0.3 and absf(Vector2(fwd.x, fwd.z).normalized().angle_to(flat.normalized())) > deg_to_rad(75.0):
		return
	var name_s := String(a.s.get("name", a.id)).to_lower()
	var vm = actions.vm if actions != null else null
	if vm != null and vm.blocking and target.guard_broken <= 0.0:
		# Driftwright's guard (hurt_from): only blows from in front (dot > 0.35, about +-70 deg).
		var look := -target.camera.global_transform.basis.z
		var from := n.global_position - target.global_position
		from.y = 0
		look.y = 0
		if look.normalized().dot(from.normalized()) > 0.35:
			if vm.parrying():
				# Parry: the guard went up inside 0.22 s. Costs nothing and staggers the animal for 1.4 s.
				Sfx.play("block", 0.0, 1.35)
				GS.say("Parried!", Color(1, 0.85, 0.3))
				a.atk_t = maxf(float(a.atk_t), 1.4)
				a.lock_t = GS.play_time + 1.4
				_play(a, "hit")
				var pivot := n.get_node_or_null("Pivot") as Node3D
				if pivot:
					var tw := pivot.create_tween()
					tw.tween_property(pivot, "rotation:x", pivot.rotation.x + 0.4, 0.12)
					tw.tween_property(pivot, "rotation:x", pivot.rotation.x, 0.35)
				return
			var g: Array = vm.guard()
			var cost := dmg * (1.0 - float(g[1])) * float(g[0])
			if GS.stamina >= cost:
				GS.spend_stamina(cost)
				Sfx.play("block", -2.0)
				target.add_shake(0.25)
				GS.hurt(dmg * float(g[1]), "You block the %s" % name_s if float(g[1]) * dmg >= 1.0 else "")
				return
			# Not enough stamina: the guard breaks and the rest leaks through. 1.2 s at 60%, no blocking.
			var held := GS.stamina / maxf(float(g[0]), 0.01)
			GS.spend_stamina(GS.stamina)
			GS.say("GUARD BROKEN", Color(1, 0.5, 0.3))
			vm.blocking = false
			target.guard_broken = 1.2
			Sfx.at("hit_flesh", target.global_position + Vector3(0, 1.2, 0), -3.0, 0.8)
			GS.hurt(maxf(dmg - held, dmg * float(g[1])), "The %s breaks your guard" % name_s)
			return
	Sfx.at("hit_flesh", target.global_position + Vector3(0, 1.2, 0), -3.0, 0.8)
	GS.hurt(dmg, "The %s hits you" % name_s)


# --- Hunting ---------------------------------------------------------------------------------

const ZONE_MULT := {"vitals": 2.0, "head": 1.5, "body": 1.0, "legs": 0.6}
const FAMILY := {"white_tailed_deer": "cervid", "elk": "cervid", "caribou": "cervid", "flat_headed_peccary": "suid",
	"vero_tapir": "suid", "gray_wolf": "canid", "wolf": "canid", "dire_wolf": "canid", "gray_fox": "canid",
	"jaguar": "felid", "short_faced_bear": "ursid", "black_bear": "ursid", "mastodon": "proboscidean",
	"ground_sloth": "sloth", "giant_beaver": "rodent", "beautiful_armadillo": "armadillo"}
static var show_zones := false             # F7: draw every animal's hit zones


## Hit zones (creature design hit-zones.md), in the animal's own space (it faces -Z): shapes in body units,
## H = shoulder height, L = torso length. Spheres [centre, r]; capsules [a, b, r]; the body is a box.
func _zones(a: Dictionary) -> Dictionary:
	var h := float(a.h)
	var length := float(a.len)
	var H := h * 0.85
	var L := length * 0.62
	var fam: Dictionary = a.s.get("_radii", {})
	var radii: Dictionary = _radii_for(a.id)
	var front := -L * 0.5
	var w := maxf(H * 0.5, 0.12)
	var z := {}
	z["body"] = AABB(Vector3(-w * 0.5, H * 0.5, front), Vector3(w, H * 0.55, L))
	z["head"] = [Vector3(0, H * 0.9, front), Vector3(0, h * 0.85, -length * 0.5), float(radii.head) * H + 0.03]
	if float(a.max_hp) >= 10.0:
		z["vitals"] = [Vector3(0, H * 0.65, front + 0.3 * L), float(radii.vitals) * H + 0.02]
		var legs := []
		for sx in [-1.0, 1.0]:
			for sz in [front + L * 0.12, front + L * 0.88]:
				legs.append([Vector3(sx * w * 0.35, H * 0.5, sz), Vector3(sx * w * 0.35, 0.02, sz), float(radii.legs) * H + 0.02])
		z["legs"] = legs
	return z


func _radii_for(id: String) -> Dictionary:
	var r: Dictionary = _hz.get("radii_in_H", {}).get(FAMILY.get(id, "cervid"), {"vitals": 0.13, "head_neck": 0.1, "legs": 0.06})
	return {"vitals": float(r.get("vitals", 0.13)), "head": float(r.get("head_neck", 0.1)), "legs": float(r.get("legs", 0.06))}


static func _seg_dist(p: Vector3, a: Vector3, b: Vector3) -> float:
	var ab := b - a
	var t := clampf((p - a).dot(ab) / maxf(ab.length_squared(), 1e-6), 0.0, 1.0)
	return p.distance_to(a + ab * t)


## Which zone a point (world) is in: vitals, then head and neck, then legs, then body (the spec's order).
func zone_at(a: Dictionary, world: Vector3) -> String:
	var pivot := (a.node as Node3D).get_node_or_null("Pivot") as Node3D
	var local := (pivot if pivot else a.node as Node3D).global_transform.affine_inverse() * world
	var z := _zones(a)
	var tol := 0.07
	if z.has("vitals") and local.distance_to(z.vitals[0]) < float(z.vitals[1]) + tol:
		return "vitals"
	if _seg_dist(local, z.head[0], z.head[1]) < float(z.head[2]) + tol:
		return "head"
	if z.has("legs"):
		for l in z.legs:
			if local.y < float(a.h) * 0.85 * 0.5 and _seg_dist(local, l[0], l[1]) < float(l[2]) + tol:
				return "legs"
	return "body"


## Unaware animals take x1.5 (creature design's list): resting, grazing, wandering; not alert, fleeing,
## stalking, charging, wounded, or alarmed in the last 60 s.
func _unaware(a: Dictionary) -> bool:
	if a.get("wounded", false) or GS.play_time - float(a.get("aware_t", -1000.0)) < 60.0:
		return false
	return String(a.state) in ["graze", "bedded", "walk", "hide"]


## A blow or a thrown spear landed on an animal. `dmg` is the weapon's damage after charge and range; the
## zone and the unaware bonus are applied here. `from` is where the blow came from (for knockback).
func hit_animal(body: Object, held: String, at: Vector3, dmg := -1.0, from := Vector3.INF) -> Dictionary:
	var a: Dictionary = _by_body.get(body.get_instance_id(), {})
	if a.is_empty() or a.state == "dead":
		return {}
	if dmg < 0.0:
		dmg = float(Items.tool_stats(held).get("damage", 2))
	if held == "digging_stick" or dmg <= 0.0:
		GS.say("The digging stick isn't a weapon", Color(1, 0.6, 0.4))
		return {}
	var zone := zone_at(a, at)
	var mult := float(ZONE_MULT.get(zone, 1.0))
	if a.id == "mastodon" and zone == "head":
		mult = 0.5                 # thick skull and tusks
	var unaware := _unaware(a)
	if unaware:
		mult *= 1.5
	if a.id == "beautiful_armadillo" and zone in ["body", "vitals"] and at.y > (a.node as Node3D).global_position.y + float(a.h) * 0.5 \
			and not held in ["hammerstone", "hafted_hammerstone"]:
		mult *= 0.6                # the shell, unless clubbed
	var total := dmg * mult
	if float(a.max_hp) < 10.0 and (a.id == "passenger_pigeon" or held == "stone"):
		total = float(a.hp)        # any hit kills a pigeon; a stone kills a cottontail
	a.hp = float(a.hp) - total
	a.bleed = float(a.bleed) + total / 10.0
	a.bleed_t = 20.0
	a.wounded = true
	a.aware_t = GS.play_time
	if zone == "legs":
		a.limp = true
	var kill := float(a.hp) <= 0.0
	_hit_feel(a, at, from, total, kill)
	if kill:
		_die(a)
		GS.say("You brought down the %s" % String(a.s.get("name", a.id)).to_lower(), Color(0.95, 0.85, 0.5))
		return {"zone": zone, "kill": true, "a": a}
	_play(a, "hit")
	var g: Dictionary = a.group
	for b in g.members:
		b.aware_t = GS.play_time
	var role := String(a.s.get("role", "prey"))
	if a.id in PREDATORS or a.id in GIANTS or role.begins_with("defensive") or (a.id == "elk" and a.male):
		a.state = "charge"
		a.t = 6.0
	else:
		for b in g.members:
			if b.state != "dead":
				b.state = "flee"
				b.t = _rng.randf_range(10, 16)
	return {"zone": zone, "kill": false, "a": a}


## Hits you can feel (Driftwright): the sound, blood, a squash and a shove on the animal, the hit marker,
## and a hitstop that grows with the blow.
func _hit_feel(a: Dictionary, at: Vector3, from: Vector3, dmg: float, kill: bool) -> void:
	var n: Node3D = a.node
	Sfx.at("hit_flesh", at, 0.0, 1.0 if dmg < 20.0 else 0.8)
	var dir := (at - from) if from != Vector3.INF else (at - target.global_position)
	dir.y = 0.0
	dir = dir.normalized() if dir.length() > 0.01 else Vector3.FORWARD
	Sfx.blood(at, -dir + Vector3(0, 0.6, 0), clampf(dmg / 15.0, 0.6, 2.0))
	GS.hit_landed.emit(kill)
	var pivot := n.get_node_or_null("Pivot") as Node3D
	if pivot:
		var tw := pivot.create_tween()
		tw.tween_property(pivot, "scale", Vector3(1.08, 0.92, 1.08), 0.05)
		tw.tween_property(pivot, "scale", Vector3.ONE, 0.15)
	if not kill and float(a.len) < 3.0:
		var shove := dir * clampf(dmg / 40.0, 0.1, 0.45)
		var tw2 := n.create_tween()
		tw2.tween_property(n, "position", n.position + shove, 0.12).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)


## F7: show or hide every animal's hit zones.
func toggle_zones() -> void:
	show_zones = not show_zones
	for g in _groups:
		for a in g.members:
			_draw_zones(a)
	GS.say("Hit zones %s (F7)" % ("shown" if show_zones else "hidden"), Color(0.85, 0.9, 1.0))


func _draw_zones(a: Dictionary) -> void:
	if not is_instance_valid(a.node):
		return
	var pivot := (a.node as Node3D).get_node_or_null("Pivot") as Node3D
	var old := pivot.get_node_or_null("Zones")
	if old:
		old.free()
	if not show_zones:
		return
	var root := Node3D.new()
	root.name = "Zones"
	pivot.add_child(root)
	var z := _zones(a)
	var col := {"vitals": Color(1, 0.1, 0.1, 0.45), "head": Color(1, 0.6, 0.1, 0.45), "legs": Color(0.2, 0.5, 1, 0.4), "body": Color(0.3, 1, 0.3, 0.25)}
	var add := func(mesh: Mesh, xf: Transform3D, c: Color):
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		var m := StandardMaterial3D.new()
		m.albedo_color = c
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.no_depth_test = true
		mi.material_override = m
		mi.transform = xf
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mi)
	var bx := BoxMesh.new()
	var bb: AABB = z.body
	bx.size = bb.size
	add.call(bx, Transform3D(Basis.IDENTITY, bb.get_center()), col.body)
	var caps := [[z.head, col.head]]
	if z.has("legs"):
		for l in z.legs:
			caps.append([l, col.legs])
	for c in caps:
		var seg: Array = c[0]
		var p0: Vector3 = seg[0]
		var p1: Vector3 = seg[1]
		var cm := CapsuleMesh.new()
		cm.radius = float(seg[2])
		cm.height = p0.distance_to(p1) + float(seg[2]) * 2.0
		var y := (p1 - p0).normalized()
		var x := y.cross(Vector3.FORWARD if absf(y.z) < 0.9 else Vector3.RIGHT).normalized()
		add.call(cm, Transform3D(Basis(x, y, x.cross(y)), (p0 + p1) * 0.5), c[1])
	if z.has("vitals"):
		var sm := SphereMesh.new()
		sm.radius = float(z.vitals[1])
		sm.height = sm.radius * 2.0
		add.call(sm, Transform3D(Basis.IDENTITY, z.vitals[0]), col.vitals)


func _die(a: Dictionary) -> void:
	a.state = "dead"
	a.hp = 0.0
	a.bleed = 0.0
	if a.get("ap") != null and (a.ap as AnimationPlayer).has_animation("death"):
		(a.ap as AnimationPlayer).speed_scale = 1.0
		(a.ap as AnimationPlayer).play("death")
	else:
		var pivot := (a.node as Node3D).get_node_or_null("Pivot") as Node3D
		if pivot:
			pivot.rotation.z = PI * 0.5       # no death clip yet: lie it on its side
	var body: StaticBody3D = a.body
	body.collision_layer = 4                   # the interaction layer: butcher it with E
	body.set_meta("carcass", true)
	(a.group as Dictionary).seen = true        # keep the group, and the carcass, loaded


func carcass_info(body: Object) -> Dictionary:
	return _by_body.get(body.get_instance_id(), {})


## E on a carcass: butcher it in place (time by size). Tier 1 tools give small game whole, and meat,
## fat, bone and sinew from bigger kills, but no usable hides (that needs a chert edge, tier 2).
func butcher(body: Object, player: TestWalker) -> void:
	var a := carcass_info(body)
	if a.is_empty() or a.state != "dead" or a.get("butchering", false):
		return
	a.butchering = true
	var size := String(a.s.get("size_class", "medium"))
	var secs := float(a.s.get("harvest", {}).get("time_s", {"small": 6, "medium": 20, "large": 35, "huge": 60}.get(size, 20)))
	GS.say("Butchering the %s (%ds; stay put)" % [String(a.s.get("name", a.id)).to_lower(), int(secs)], Color(0.95, 0.85, 0.5))
	var from := player.global_position
	await get_tree().create_timer(secs).timeout
	a.butchering = false
	if player.global_position.distance_to(from) > 1.0:
		GS.say("Butchering stopped", Color(1, 0.6, 0.4))
		return
	# Spears stuck in it come out first (creature design).
	var ns := (a.spears as Array).size()
	if ns > 0:
		var left0 := GS.add_item("throwing_spear", ns)
		if left0 > 0:
			GS.dropped.emit("throwing_spear", left0)
		GS.say("+%d Throwing Spear (pulled from the carcass)" % ns, Color(0.8, 0.95, 0.75))
	var drops: Dictionary = a.s.get("drops", {})
	var small := size == "small"
	for id in drops:
		var r = drops[id]
		var n := 0
		if typeof(r) == TYPE_ARRAY:
			n = _rng.randi_range(int(r[0]), int(r[1]))
		elif typeof(r) == TYPE_STRING:
			n = int(String(r).get_slice(" ", 0))
			if (String(r).contains("buck") or String(r).contains("bull")) and not a.male:
				n = 0
		if n <= 0 or Items.get_item(id).is_empty():
			continue
		if String(id).begins_with("hide") or (String(id).begins_with("fur") and not small):
			continue            # no usable hide without a sharp chert edge (tier 2)
		var left := GS.add_item(id, n)
		if left > 0:
			GS.dropped.emit(id, left)
		if not GS.seen.has(id):
			GS.seen[id] = true
			GS.discovered.emit(id)
		GS.say("+%d %s" % [n, Items.item_name(id)], Color(0.8, 0.95, 0.75))
	if not small:
		GS.say("The hide is ruined without a sharp chert edge (tier 2)", Color(0.85, 0.8, 0.7))
	_by_body.erase(body.get_instance_id())
	(a.node as Node3D).queue_free()


## Test hook: spawn one group right here.
func spawn_test(species_id: String, at: Vector2) -> void:
	if _species.has(species_id):
		_spawn_group(_species[species_id], at, "graze")


## Bounds of the model as drawn in its rest pose: a sample of vertices run through the skin.
func _skinned_aabb(model: Node3D) -> AABB:
	var out := AABB()
	var first := true
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		var sk := m.get_node_or_null(m.skeleton) as Skeleton3D
		var skin := m.skin
		var mesh_xf := _local(model, m)
		for si in m.mesh.get_surface_count():
			var arr := m.mesh.surface_get_arrays(si)
			var verts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			var bones = arr[Mesh.ARRAY_BONES]
			var weights = arr[Mesh.ARRAY_WEIGHTS]
			var per := 0
			if bones != null and verts.size() > 0:
				per = 4 if bones.size() == verts.size() * 4 else (8 if bones.size() == verts.size() * 8 else 0)
			for vi in range(0, verts.size(), 9):
				var v := verts[vi]
				var p := mesh_xf * v
				if sk and skin and per > 0:
					var acc := Vector3.ZERO
					var wsum := 0.0
					for k in per:
						var w: float = weights[vi * per + k]
						if w <= 0.0:
							continue
						var bind := int(bones[vi * per + k])
						var bi := skin.get_bind_bone(bind)
						if bi < 0:
							bi = sk.find_bone(skin.get_bind_name(bind))
						if bi < 0:
							continue
						acc += (_local(model, sk) * sk.get_bone_global_pose(bi) * skin.get_bind_pose(bind) * v) * w
						wsum += w
					if wsum > 0.0:
						p = acc / wsum
				if first:
					out = AABB(p, Vector3.ZERO)
					first = false
				else:
					out = out.expand(p)
	return out


func _local(root: Node, n: Node) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = n
	while cur and cur != root:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf


func _ground(x: float, z: float) -> float:
	var h: float = terrain.data.get_height(Vector3(x, 0, z)) if terrain and terrain.data else 0.0
	return 0.0 if is_nan(h) else h

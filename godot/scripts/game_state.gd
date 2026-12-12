extends Node
## The player's state: inventory, hotbar, what you're wearing, health, stamina, thirst, warmth,
## placed camp pieces and picked-up loose items, plus saving and loading. Autoload "GS".
## Designs carried over from Driftwright (slot array with the hotbar first, stamina that pauses
## before it comes back, warmth from shelter and fire), rewritten for Seven Sages.

signal changed            # inventory or equipment changed
signal message(text: String, color: Color)
signal discovered(id: String)
signal item_picked(id: String, n: int)        # the pickup plaque
signal hurt_taken(n: float)          # for the red flash and the flinch
signal hit_landed(kill: bool)        # a blow landed on an animal: the hit marker
signal dropped(id: String, n: int)   # no room: the game drops these at the player's feet  # the first time you pick up a kind of item

const SAVE_PATH := "user://chattooga_save.json"   # Map v2's save (kept so old saves still load there)
## Each map keeps its own save, so a Map v2 position never drops you somewhere odd on Map v3. main.gd sets it.
var save_path := SAVE_PATH
var map_name := "v2"


func use_map_save(map: String) -> void:
	map_name = map
	save_path = SAVE_PATH if map == "v2" else "user://save_%s.json" % map
const NSLOTS := Items.HOTBAR + Items.PACK

## Cold is coded but off until Joe turns it on (Nov 29). When on, warmth drains with the
## plateau's height, night and wet ground, and clothing, the torch, fire and the tent keep it up.
const COLD_ENABLED := false
## Testing: a new game starts with a copy of every item (Joe, Nov 29). Set false for the real start.
const START_WITH_ALL := true
const SAVE_VERSION := 2         # saves from older builds are ignored, so this build starts fresh

const MAX_HEALTH := 100.0
const MAX_STAMINA := 100.0
const MAX_THIRST := 100.0
const THIRST_PER_SEC := 100.0 / (40.0 * 60.0)   # a full drink lasts about 40 minutes of play
const STAMINA_DELAY := 1.0                       # seconds after spending before it comes back
const STAMINA_REGEN := 25.0                      # per second

var slots: Array = []          # each: {} or {"id": String, "n": int, "charges": int (gourds)}
var active := 0                # hotbar slot in hand
var equip := {}                # slot name -> item id
var region_cold := 0.0
# Cold and the warmth ladder (systems design 10aa60c, cold-and-warmth.md): comfort = warmth - cold drives a hidden
# 0-100 body heat; its state slows stamina, stops healing, slows you, and in the end hurts.
const COLD_ON := true
static var COLD: Dictionary = Items._load_json("res://spec/v3_cold.json").get("cold", {})
var body_heat := 100.0
var warmth_now := 0.0          # your warmth this tick (clothing, fire, torch, tent, wet)
var comfort := 0.0
var cold_state := "fine"
var wet_t := 0.0               # seconds of "wet" left (swimming; 3 min after)
var by_fire := false         # the region's cold rating (regions.gd); Map v3's warmth ladder
var act := 0                   # the act of the region you're in (Map v3: 1 coast .. 5 the north; 0 = no acts on this map)
var acts := {}                 # act number -> true once reached (each act's start point unlocks)
var health := MAX_HEALTH
var stamina := MAX_STAMINA
var thirst := MAX_THIRST
var warmth := 100.0
var placed: Array = []         # camp pieces out in the world: {"id", "pos": [x,y,z], "yaw"}
var picked := {}               # loose pickups already taken: "cellx,cellz,i" -> true
var bed := []                  # [x, y, z] where you wake, set by sleeping on a bedroll
var ui_open := false
var play_time := 0.0          # seconds played in this game (the safe start uses it)
var goals_done := {}          # first goals reached: name -> true
var seen := {}                # kinds of item you've picked up before: id -> true
var gather := {}              # touched gatherables: key -> {"spent": [play times]} (tier 1 spec regrowth)
var _stam_t := 0.0


func _init() -> void:
	new_game()


func new_game() -> void:
	body_heat = 100.0
	wet_t = 0.0
	cold_state = "fine"
	slots = []
	for i in NSLOTS:
		slots.append({})
	equip = {}
	health = MAX_HEALTH
	stamina = MAX_STAMINA
	thirst = MAX_THIRST
	warmth = 100.0
	placed = []
	picked = {}
	bed = []
	active = 0
	play_time = 0.0
	goals_done = {}
	seen = {}
	gather = {}
	# The real start is empty-handed (the cobbles in Beech Spring Run are the first hammerstone);
	# while testing, you start with one of everything.
	if START_WITH_ALL:
		give_all()
	changed.emit()


# --- Inventory -----------------------------------------------------------------

## Adds n of an item, stacking first, hotbar before pack. Returns how many didn't fit.
func add_item(id: String, n: int = 1) -> int:
	var it := Items.get_item(id)
	if it.is_empty():
		return n
	var cap: int = int(it.get("stack", 1))
	for i in NSLOTS:
		if n <= 0:
			break
		var s: Dictionary = slots[i]
		if not s.is_empty() and s.id == id and s.n < cap:
			var k := mini(cap - s.n, n)
			s.n += k
			n -= k
	for i in NSLOTS:
		if n <= 0:
			break
		if slots[i].is_empty():
			var k := mini(cap, n)
			slots[i] = {"id": id, "n": k}
			if it.type == "water":
				slots[i]["charges"] = 0
			elif it.has("charges"):
				slots[i]["charges"] = int(it.charges)      # the fire starter's 5 uses
			n -= k
	changed.emit()
	return n


func count(id: String) -> int:
	var c := 0
	for s in slots:
		if not s.is_empty() and s.id == id:
			c += int(s.n)
	return c


func remove(id: String, n: int = 1) -> void:
	for i in range(NSLOTS - 1, -1, -1):
		if n <= 0:
			break
		var s: Dictionary = slots[i]
		if not s.is_empty() and s.id == id:
			var k := mini(int(s.n), n)
			s.n -= k
			n -= k
			if s.n <= 0:
				slots[i] = {}
	changed.emit()


func active_slot() -> Dictionary:
	return slots[active]


func active_id() -> String:
	var s: Dictionary = slots[active]
	return "" if s.is_empty() else String(s.id)


func active_item() -> Dictionary:
	return Items.get_item(active_id())


func set_active(i: int) -> void:
	active = posmod(i, Items.HOTBAR)
	changed.emit()


## Does anything in the pack do this? ("chop", "dig", "knap", ...)
func can(action: String) -> bool:
	for s in slots:
		if not s.is_empty() and action in Items.get_item(s.id).get("does", []):
			return true
	return false


func swap(a: int, b: int) -> void:
	var t = slots[a]
	slots[a] = slots[b]
	slots[b] = t
	changed.emit()


## Wear or take off the item in slot i.
func toggle_wear(i: int) -> void:
	var s: Dictionary = slots[i]
	if s.is_empty():
		return
	var it := Items.get_item(s.id)
	if it.get("type") != "wear":
		return
	var where: String = it.slot
	var old: String = equip.get(where, "")
	equip[where] = s.id
	slots[i] = {}
	if old != "":
		add_item(old, 1)
	changed.emit()
	say("Wearing %s" % it.name)


func take_off(where: String) -> void:
	var id: String = equip.get(where, "")
	if id == "":
		return
	if add_item(id, 1) == 0:
		equip.erase(where)
		changed.emit()


## Set by the game: is the player within 3 m of a lit fire pit? (recipe stations)
var near_station := func(_station: String) -> bool: return false


## What's missing for a recipe, or "" if it can be made now.
func craft_problem(r: Dictionary) -> String:
	for id in r.cost:
		if count(id) < int(r.cost[id]):
			return "Needs %d %s" % [int(r.cost[id]), Items.item_name(id)]
	for t in r.get("tools", []):
		var ok := false
		for alt in String(t).split("|"):
			if count(alt) > 0:
				ok = true
		if not ok:
			return "Needs a %s" % " or ".join(Array(String(t).split("|")).map(func(x): return Items.item_name(x)))
	var st = r.get("station")
	if st != null and st != "" and not near_station.call(String(st)):
		return "Make it beside a lit fire pit" if st == "fire_pit_lit" else "Needs a %s" % st
	return ""


func can_craft(r: Dictionary) -> bool:
	return craft_problem(r) == ""


func craft(r: Dictionary) -> bool:
	if not can_craft(r):
		return false
	for id in r.cost:
		remove(id, int(r.cost[id]))
	var out: String = r.out
	var left := add_item(out, int(r.get("n", 1)))
	var it := Items.get_item(out)
	if it.has("charges"):
		for s in slots:
			if not s.is_empty() and s.id == out and not s.has("charges"):
				s["charges"] = int(it.charges)
	if left > 0:
		dropped.emit(out, left)
	say("Made %s" % Items.item_name(out), Color(0.95, 0.8, 0.45))
	return true


## Debug (F9): one of everything, and a full gourd.
func give_all() -> void:
	for id in Items.ITEMS:
		if count(id) == 0 and not equip.values().has(id):
			add_item(id, 1 if Items.ITEMS[id].stack == 1 else mini(10, int(Items.ITEMS[id].stack)))
	for s in slots:
		if not s.is_empty() and Items.get_item(s.id).get("type") == "water":
			s["charges"] = int(Items.get_item(s.id).charges)
	say("One of every item, for testing", Color(0.6, 0.8, 1.0))


# --- Stats -----------------------------------------------------------------------

func spend_stamina(n: float) -> bool:
	if stamina < n:
		return false
	stamina -= n
	_stam_t = STAMINA_DELAY
	return true


func drain_stamina(per_sec: float, delta: float) -> void:
	stamina = maxf(0.0, stamina - per_sec * delta)
	_stam_t = STAMINA_DELAY


func hurt(n: float, why: String = "") -> void:
	health = maxf(0.0, health - n)
	if n > 0.0:
		hurt_taken.emit(n)
	if why != "":
		say(why, Color(1, 0.45, 0.35))


func drink(amount: float) -> void:
	thirst = minf(MAX_THIRST, thirst + amount)


## Max stamina: 30% less while Cold or worse.
func max_stamina() -> float:
	return MAX_STAMINA * (0.7 if cold_state in ["cold", "freezing", "hypothermia"] else 1.0)


func move_mult() -> float:
	return 0.9 if cold_state in ["cold", "freezing", "hypothermia"] else 1.0


func can_sprint() -> bool:
	return not cold_state in ["freezing", "hypothermia"]


## One tick of the cold system: `w` your warmth, `c` the place's cold.
func tick_cold(delta: float, w: float, c: float, near_fire: bool) -> void:
	if not COLD_ON:
		return
	wet_t = maxf(0.0, wet_t - delta)
	warmth_now = w
	by_fire = near_fire
	comfort = w - c
	var bh: Dictionary = COLD.get("body_heat", {})
	if comfort >= 0.0:
		body_heat = minf(100.0, body_heat + float(bh.get("recover_by_fire_per_s" if near_fire else "recover_per_s", 0.5)) * delta)
	else:
		body_heat = maxf(0.0, body_heat - float(bh.get("drain_per_s_per_comfort", 0.02)) * -comfort * delta)
	var st := "fine"
	if body_heat <= 0.0:
		st = "hypothermia"
	elif body_heat < 25.0:
		st = "freezing"
	elif body_heat < 50.0:
		st = "cold"
	elif body_heat < 75.0:
		st = "chilled"
	cold_state = st
	if st == "freezing":
		health = maxf(0.0, health - 0.5 * delta)
	elif st == "hypothermia":
		health = maxf(0.0, health - 1.0 * delta)
	stamina = minf(stamina, max_stamina())


func clothing_warmth() -> float:
	var w := 0.0
	for k in equip:
		w += float(Items.get_item(equip[k]).get("warmth", 0.0))
	return w


func tick(delta: float, shelter_warmth: float, altitude: float) -> void:
	if _stam_t > 0.0:
		_stam_t -= delta
	else:
		stamina = minf(max_stamina(), stamina + STAMINA_REGEN * delta * (0.8 if cold_state in ["chilled", "cold", "freezing", "hypothermia"] else 1.0))
	play_time += delta
	thirst = maxf(0.0, thirst - THIRST_PER_SEC * delta)
	if thirst <= 0.0:
		health = maxf(0.0, health - 0.5 * delta)   # parched: slow harm
	elif thirst > 50.0 and health < MAX_HEALTH and not cold_state in ["cold", "freezing", "hypothermia"]:
		health = minf(MAX_HEALTH, health + 0.15 * delta)  # slowly heal when watered
	if COLD_ENABLED:
		# Colder with height (the plateau) and at night; clothing and shelter push back.
		var chill := 0.02 + maxf(0.0, altitude - 150.0) * 0.0004 + region_cold * 0.01
		var guard := clothing_warmth() * 0.002 + shelter_warmth * 0.004
		warmth = clampf(warmth + (guard - chill) * 60.0 * delta, 0.0, 100.0)
		if warmth <= 0.0:
			health = maxf(0.0, health - 0.8 * delta)


## A pickup landed in your pack: say what it is (in full, the first time).
func picked_up(id: String, n: int) -> void:
	var name := Items.item_name(id)
	if not seen.has(id):
		seen[id] = true
		discovered.emit(id)
	item_picked.emit(id, n)


## Is this spot under a placed camp piece (its footprint plus a margin)? Building over hides gatherables.
func blocked_by_camp(p: Vector3, margin: float) -> bool:
	for d in placed:
		var r := float(Items.get_item(d.id).get("size", 1.0)) * 0.5 + margin
		if Vector2(p.x - float(d.pos[0]), p.z - float(d.pos[2])).length() < r:
			return true
	return false


func say(text: String, color: Color = Color(0.95, 0.92, 0.85)) -> void:
	message.emit(text, color)


# --- Save / load -------------------------------------------------------------------

func save_game(player_pos: Vector3, yaw: float) -> void:
	var d := {"version": SAVE_VERSION, "slots": slots, "active": active, "equip": equip, "health": health,
		"stamina": stamina, "thirst": thirst, "warmth": warmth, "placed": placed, "picked": picked.keys(),
		"bed": bed, "play_time": play_time, "goals_done": goals_done.keys(), "seen": seen.keys(), "gather": gather, "act": act, "acts": acts.keys(), "body_heat": body_heat, "pos": [player_pos.x, player_pos.y, player_pos.z], "yaw": yaw}
	var f := FileAccess.open(save_path, FileAccess.WRITE)
	f.store_string(JSON.stringify(d))
	f.close()


func has_save() -> bool:
	return FileAccess.file_exists(save_path)


## Returns {"pos": Vector3, "yaw": float} or {} if there's no save.
func load_game() -> Dictionary:
	if not has_save():
		return {}
	var d = JSON.parse_string(FileAccess.get_file_as_string(save_path))
	if typeof(d) != TYPE_DICTIONARY or int(d.get("version", 0)) < SAVE_VERSION:
		return {}
	slots = d.get("slots", slots)
	while slots.size() < NSLOTS:
		slots.append({})
	for s in slots:
		if not s.is_empty():
			s.n = int(s.n)
			if s.has("charges"):
				s.charges = int(s.charges)
	active = int(d.get("active", 0))
	equip = d.get("equip", {})
	health = float(d.get("health", MAX_HEALTH))
	stamina = float(d.get("stamina", MAX_STAMINA))
	thirst = float(d.get("thirst", MAX_THIRST))
	warmth = float(d.get("warmth", 100.0))
	placed = d.get("placed", [])
	picked = {}
	for k in d.get("picked", []):
		picked[k] = true
	bed = d.get("bed", [])
	play_time = float(d.get("play_time", 0.0))
	act = int(d.get("act", 0))
	body_heat = float(d.get("body_heat", 100.0))
	acts = {}
	for k in d.get("acts", []):
		acts[int(k)] = true
	goals_done = {}
	for k in d.get("goals_done", []):
		goals_done[k] = true
	seen = {}
	for k in d.get("seen", []):
		seen[k] = true
	gather = d.get("gather", {})
	changed.emit()
	var p: Array = d.get("pos", [])
	return {"pos": Vector3(p[0], p[1], p[2]) if p.size() == 3 else Vector3.ZERO, "yaw": float(d.get("yaw", 0.0))}


func delete_save() -> void:
	if has_save():
		DirAccess.remove_absolute(ProjectSettings.globalize_path(save_path))

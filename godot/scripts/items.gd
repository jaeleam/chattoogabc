class_name Items
extends RefCounted
## Every item in the game, as data. Tier 2 is more rows, not more code.
##   type:  tool | weapon | light | water | wear | camp | res
##   stack: how many fit in one slot
##   model: the art chat's glb (art/models/ on art/animal-library, textures shrunk)
##   hold:  first-person size in meters along the model's longest side (about 25% over true size)
##   size:  true size in meters (for placed camp pieces and dropped items)
## Tool "does" lists what a tool can do; the game asks "do I have something that chops?".

const ITEMS := {
	# --- Tier 1 tools (start of the game: plants, wood, stone) ---
	"hammerstone": {"name": "Hammerstone", "type": "tool", "stack": 1, "does": ["chop", "knap", "hammer"],
		"damage": 6.0, "model": "res://assets/models/gear/tier1_hammerstone.glb", "hold": 0.13, "size": 0.12,
		"desc": "A fist-sized river cobble. The first tool: it chops, cracks and knaps chert into blades."},
	"hafted_hammerstone": {"name": "Hafted Hammerstone", "type": "tool", "stack": 1, "does": ["chop", "knap", "hammer"],
		"damage": 10.0, "model": "res://assets/models/gear/tier1_hafted_hammerstone.glb", "hold": 0.42, "size": 0.5,
		"desc": "A hammerstone lashed to a stick with reed wrappings. More reach and more force."},
	"wooden_spear": {"name": "Pike", "type": "weapon", "stack": 1, "does": ["stab"],
		"damage": 14.0, "reach": 2.6, "model": "res://assets/models/gear/tier1_pike.glb", "hold": 2.2, "size": 2.0,
		"desc": "A 2 m sapling with a fire-hardened point. Melee only: click to thrust, hold for a power thrust, right-click to block."},
	"throwing_spear": {"name": "Throwing Spear", "type": "weapon", "stack": 4, "does": ["throw"],
		"damage": 16.0, "reach": 1.4, "model": "res://assets/models/gear/tier1_throwing_spear.glb", "hold": 1.6, "size": 1.3,
		"desc": "A light 1.3 m spear. Click to throw, hold to throw harder. Walk over and press E to take it back; it can break."},
	"digging_stick": {"name": "Digging Stick", "type": "tool", "stack": 1, "does": ["dig"],
		"damage": 4.0, "model": "res://assets/models/gear/tier1_digging_stick.glb", "hold": 0.5, "size": 0.9,
		"desc": "A pointed hardwood stick for roots, tubers and soft ground."},
	"torch": {"name": "Torch", "type": "light", "stack": 5, "light_range": 14.0,
		"model": "res://assets/models/gear/tier1_torch.glb", "hold": 0.7, "size": 0.6,
		"desc": "Resinous wood bound with bark. Light in the dark; warmth when the cold matters."},
	"gourd_carrier": {"name": "Gourd Water Carrier", "type": "water", "stack": 1, "charges": 5, "drink": 35.0,
		"model": "res://assets/models/gear/tier1_gourd_carrier.glb", "hold": 0.35, "size": 0.3,
		"desc": "A dried gourd in a fibre sling. Fill it at any water; drink from it anywhere."},
	# --- Tier 1 clothing (plant-based: woven reed and bark) ---
	"bark_kilt": {"name": "Shredded-Bark Kilt", "type": "wear", "slot": "legs", "stack": 1, "warmth": 4.0,
		"model": "res://assets/models/clothing/tier1_kilt_average.glb", "hold": 0.4, "size": 0.35, "desc": "Shredded bark on a fibre belt."},
	"reed_cape": {"name": "Reed and Bark-Fibre Cape", "type": "wear", "slot": "chest", "stack": 1, "warmth": 8.0,
		"model": "res://assets/models/clothing/tier1_cape_average.glb", "hold": 0.4, "size": 0.35, "desc": "Twined reed and bark fibre over the shoulders."},
	"fibre_sandals": {"name": "Plaited Fibre Sandals", "type": "wear", "slot": "feet", "stack": 1, "warmth": 2.0,
		"model": "res://assets/models/clothing/tier1_sandals_average.glb", "hold": 0.3, "size": 0.3, "desc": "Plaited fibre soles, tied at the ankle."},
	# --- Tier 1 camp (placeables) ---
	"fibre_tent": {"name": "Fibre Tent", "type": "camp", "stack": 1, "warmth": 15.0,
		"model": "res://assets/models/gear/tier1_tent.glb", "hold": 0.5, "size": 3.2, "rest": true,
		"desc": "Reed mats over a sapling frame. Shelter and warmth. Place it from the hotbar."},
	"reed_bedroll": {"name": "Reed Bedroll", "type": "camp", "stack": 1,
		"model": "res://assets/models/gear/tier1_bedroll_folded.glb", "placed_model": "res://assets/models/gear/tier1_bedroll_open.glb",
		"hold": 0.45, "size": 1.9, "sleep": true,
		"desc": "A woven reed bedroll stuffed with grass and cattail fluff. Sleep on it to save and set where you wake."},
	"fire_pit": {"name": "Fire Pit", "type": "camp", "stack": 1, "warmth": 25.0, "light_range": 10.0,
		"model": "res://assets/models/gear/tier1_fire_pit.glb", "hold": 0.4, "size": 1.3,
		"desc": "A ring of stones around charred sticks. Light and warmth; cooking comes later."},
	# --- Resources (pickups for now; harvestables come later) ---
	"stick": {"name": "Stick", "type": "res", "stack": 30, "model": "res://assets/models/scatter/mossy_log.glb", "hold": 0.6, "size": 0.7,
		"desc": "A dry stick from under the trees."},
	"stone": {"name": "Stone", "type": "res", "stack": 30, "model": "res://assets/models/rocks/sandstone_boulder_small_block.glb", "hold": 0.12, "size": 0.2,
		"desc": "A loose stone. Good for a hammerstone."},
	"chert": {"name": "Chert", "type": "res", "stack": 20, "model": "res://assets/models/scatter/chert_nodule_broken.glb", "hold": 0.15, "size": 0.15,
		"desc": "A waxy nodule of chert. Knap it with a hammerstone (tier 2)."},
	"soft_iron": {"name": "Sky-Iron Fragment", "type": "res", "stack": 10, "model": "res://assets/models/scatter/chert_nodule.glb", "hold": 0.14, "size": 0.16,
		"tint": [0.28, 0.18, 0.12], "desc": "Heavy for its size, rust-brown crust, bright where scraped. Cold-hammer it into points and awls (tier 4)."},
	"clay": {"name": "Clay", "type": "res", "stack": 20, "model": "res://assets/models/rocks/sandstone_boulder_small.glb", "hold": 0.14, "size": 0.2,
		"tint": [0.55, 0.6, 0.66], "desc": "Grey-blue clay from a bank. Pots and, much later, a furnace (tier 2 and 5)."},
	# --- Tier 1 spec additions (systems design, Nov 30: spec/tier1.json) ---
	"cordage": {"name": "Cordage", "type": "res", "stack": 30, "model": "res://assets/models/made/reed_bundle.tscn", "hold": 0.25, "size": 0.25,
		"tint": [0.72, 0.6, 0.42], "desc": "Twisted fibre from bark, reeds or grass. The binding in almost everything."},
	"grass": {"name": "Grass", "type": "res", "stack": 60, "model": "res://assets/models/made/reed_bundle.tscn", "hold": 0.4, "size": 0.4,
		"desc": "Pulled grass and sedge. Cordage, sandals, bedding, and later pottery temper."},
	"gourd": {"name": "Gourd", "type": "res", "stack": 5, "model": "res://assets/models/gear/tier1_gourd_carrier.glb", "hold": 0.25, "size": 0.25,
		"desc": "A ripe bottle gourd from a vine on wet ground. Open it for a water carrier."},
	"pitch": {"name": "Pine Pitch", "type": "res", "stack": 20, "model": "res://assets/models/scatter/chert_nodule.glb", "hold": 0.1, "size": 0.1,
		"tint": [0.62, 0.4, 0.12], "desc": "Sticky resin from white pine and hemlock. Glue for hafting stone (tier 2)."},
	"fire_starter": {"name": "Fire Starter (Hand Drill)", "type": "tool", "stack": 1, "charges": 5, "does": ["light"],
		"model": "res://assets/models/gear/tier1_digging_stick.glb", "hold": 0.35, "size": 0.4,
		"desc": "A drill stick and a hearth board. Spin it to light a fire pit or a torch. Wears out after 5 fires."},
	# --- From hunting (creature design's hunting.md; tier 1 keeps meat, fat, bone and sinew, and small game whole) ---
	"meat": {"name": "Raw Meat", "type": "res", "stack": 20, "model": "res://assets/models/scatter/chert_nodule.glb", "hold": 0.16, "size": 0.16,
		"tint": [0.62, 0.18, 0.15], "desc": "A raw portion, about half a kilo. Cook, dry or smoke it (cooking comes later)."},
	"fat": {"name": "Fat", "type": "res", "stack": 20, "model": "res://assets/models/scatter/chert_nodule.glb", "hold": 0.12, "size": 0.12,
		"tint": [0.92, 0.86, 0.68], "desc": "Fat and tallow. Torches, waterproofing, cooking."},
	"bone": {"name": "Bone", "type": "res", "stack": 30, "model": "res://assets/models/scatter/mossy_log.glb", "hold": 0.2, "size": 0.2,
		"tint": [0.92, 0.9, 0.82], "desc": "Bone pieces: needles, awls, gorge hooks (tier 2)."},
	"long_bone": {"name": "Long Bone", "type": "res", "stack": 10, "model": "res://assets/models/scatter/mossy_log.glb", "hold": 0.4, "size": 0.4,
		"tint": [0.92, 0.9, 0.82], "desc": "A long leg bone: marrow, fleshers, bigger tools."},
	"sinew": {"name": "Sinew", "type": "res", "stack": 30, "model": "res://assets/models/made/reed_bundle.tscn", "hold": 0.2, "size": 0.2,
		"tint": [0.86, 0.78, 0.62], "desc": "Backstrap and leg tendons: thread, bowstrings, hafting, snares."},
	"antler": {"name": "Antler", "type": "res", "stack": 10, "model": "res://assets/models/scatter/mossy_log.glb", "hold": 0.35, "size": 0.4,
		"tint": [0.7, 0.62, 0.5], "desc": "Antler: a knapping billet, pressure flaker, atlatl hook."},
	"bladder": {"name": "Bladder", "type": "res", "stack": 5, "model": "res://assets/models/gear/tier1_gourd_carrier.glb", "hold": 0.15, "size": 0.15,
		"tint": [0.8, 0.62, 0.55], "desc": "A bladder or stomach: the leather drink pouch (tier 2)."},
	"feathers": {"name": "Feathers", "type": "res", "stack": 60, "model": "res://assets/models/made/reed_bundle.tscn", "hold": 0.2, "size": 0.2,
		"tint": [0.5, 0.45, 0.4], "desc": "Flight feathers: arrow and dart fletching."},
	"fur_rabbit": {"name": "Rabbit Skin", "type": "res", "stack": 20, "model": "res://assets/models/scatter/chert_nodule.glb", "hold": 0.2, "size": 0.2,
		"tint": [0.6, 0.52, 0.42], "desc": "Rabbit skin: strips twisted into a rabbit-skin blanket."},
	"fur_fox": {"name": "Fox Pelt", "type": "res", "stack": 10, "model": "res://assets/models/scatter/chert_nodule.glb", "hold": 0.25, "size": 0.25,
		"tint": [0.55, 0.5, 0.48], "desc": "Fox pelt: trim, ear flaps, small mittens."},
	"shell_plates": {"name": "Armadillo Shell", "type": "res", "stack": 5, "model": "res://assets/models/scatter/chert_nodule.glb", "hold": 0.2, "size": 0.25,
		"tint": [0.55, 0.5, 0.42], "desc": "A shell: a bowl, or scutes for ornament."},
	"teeth_claws": {"name": "Teeth and Claws", "type": "res", "stack": 40, "model": "res://assets/models/scatter/chert_nodule.glb", "hold": 0.08, "size": 0.08,
		"tint": [0.9, 0.88, 0.8], "desc": "Teeth and claws: ornaments and trophies."},
	"reed": {"name": "Reeds", "type": "res", "stack": 40, "model": "res://assets/models/made/reed_bundle.tscn", "hold": 0.7, "size": 0.9,
		"desc": "A clump of reeds from a stream bank. Weave them into mats, capes and bedrolls."},
	"bark_strip": {"name": "Bark Strips", "type": "res", "stack": 30, "model": "res://assets/models/scatter/mossy_log.glb", "hold": 0.4, "size": 0.45,
		"desc": "Inner bark peeled from a fallen tree. Cord, lashing and a kilt."},
	"sapling": {"name": "Straight Sapling", "type": "res", "stack": 10, "model": "res://assets/models/plants/beech_young.glb", "hold": 1.2, "size": 2.4,
		"desc": "A straight young tree, cut and trimmed. A spear shaft, a digging stick, a tent frame."},
}

## Recipes: systems design's tier 1 spec (spec/tier1.json, copied from docs/systems/data on the
## systems-design branch). Each row: out, n, cost (consumed), tools (kept; "a|b" = either), station
## ("fire_pit_lit" = within 3 m of a lit fire pit), time_s (a hold), placed. Several rows per output are
## alternatives.
static var RECIPES: Array = _load_recipes()


static func _load_recipes() -> Array:
	var f := FileAccess.get_file_as_string("res://spec/tier1.json")
	var d = JSON.parse_string(f) if f != "" else null
	if typeof(d) != TYPE_DICTIONARY:
		push_warning("Items: spec/tier1.json missing; no recipes")
		return []
	var r: Array = d.get("recipes", [])
	# Placeholder until systems design sends the throwing spear's recipe: the pike's, making two.
	if not r.any(func(x): return x.get("out") == "throwing_spear"):
		r.append({"out": "throwing_spear", "n": 2, "cost": {"sapling": 1}, "tools": ["hammerstone|hafted_hammerstone"],
			"station": "fire_pit_lit", "time_s": 8, "placeholder": true})
	return r


## The tier 1 spec's other tables (fire, gatherables, tools), read once.
static var SPEC: Dictionary = _load_spec()
## Systems design's tier 1 hunting numbers (spec/hunting_tier1.json): thrusts, the throw, stones, zones.
static var HUNT: Dictionary = _load_json("res://spec/hunting_tier1.json")


static func _load_json(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var d = JSON.parse_string(FileAccess.get_file_as_string(path))
	return d if typeof(d) == TYPE_DICTIONARY else {}


static func _load_spec() -> Dictionary:
	var f := FileAccess.get_file_as_string("res://spec/tier1.json")
	var d = JSON.parse_string(f) if f != "" else null
	return d if typeof(d) == TYPE_DICTIONARY else {}


## A tool's numbers from the spec (power per action, reach, stamina, damage), "hands" when empty.
static func tool_stats(id: String) -> Dictionary:
	var t: Dictionary = SPEC.get("tools", {})
	return t.get(id if t.has(id) else "hands", {})

const HOTBAR := 8
const PACK := 24
const EQUIP_SLOTS := ["chest", "legs", "feet"]


static func get_item(id: String) -> Dictionary:
	return ITEMS.get(id, {})


static func item_name(id: String) -> String:
	return String(ITEMS.get(id, {}).get("name", id))

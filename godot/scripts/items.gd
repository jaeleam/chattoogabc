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
		"damage": 6.0, "model": "res://assets/models/gear/tier1_hammerstone.glb", "hold": 0.11, "size": 0.12,
		"desc": "A fist-sized river cobble. The first tool: it chops, cracks and knaps chert into blades."},
	"hafted_hammerstone": {"name": "Hafted Hammerstone", "type": "tool", "stack": 1, "does": ["chop", "knap", "hammer"],
		"damage": 10.0, "model": "res://assets/models/gear/tier1_hafted_hammerstone.glb", "hold": 0.42, "size": 0.5,
		"desc": "A hammerstone lashed to a stick with reed wrappings. More reach and more force."},
	"wooden_spear": {"name": "Wooden Spear", "type": "weapon", "stack": 1, "does": ["stab"],
		"damage": 14.0, "reach": 2.6, "model": "res://assets/models/gear/tier1_wooden_spear.glb", "hold": 2.2, "size": 2.0,
		"desc": "A straight sapling with a fire-hardened point. No stone tip yet."},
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
	"reed": {"name": "Reeds", "type": "res", "stack": 40, "model": "res://assets/models/made/reed_bundle.tscn", "hold": 0.7, "size": 0.9,
		"desc": "A clump of reeds from a stream bank. Weave them into mats, capes and bedrolls."},
	"bark_strip": {"name": "Bark Strips", "type": "res", "stack": 30, "model": "res://assets/models/scatter/mossy_log.glb", "hold": 0.4, "size": 0.45,
		"desc": "Inner bark peeled from a fallen tree. Cord, lashing and a kilt."},
	"sapling": {"name": "Straight Sapling", "type": "res", "stack": 10, "model": "res://assets/models/plants/beech_young.glb", "hold": 1.2, "size": 2.4,
		"desc": "A straight young tree, cut and trimmed. A spear shaft, a digging stick, a tent frame."},
}

## What can be made from what you can pick up today. Reeds, bark strips and saplings come from the
## starting area's fixed spots (map-data's start json) until the harvestables arrive; F9 (debug) gives
## one of everything.
const RECIPES := [
	{"out": "hammerstone", "cost": {"stone": 1}},
	{"out": "digging_stick", "cost": {"sapling": 1}},
	{"out": "wooden_spear", "cost": {"sapling": 1}},
	{"out": "torch", "cost": {"stick": 1}},
	{"out": "hafted_hammerstone", "cost": {"stick": 1, "stone": 1}},
	{"out": "fire_pit", "cost": {"stone": 8, "stick": 4}},
	{"out": "bark_kilt", "cost": {"bark_strip": 3}},
	{"out": "fibre_sandals", "cost": {"bark_strip": 2}},
	{"out": "reed_cape", "cost": {"reed": 6, "bark_strip": 1}},
	{"out": "reed_bedroll", "cost": {"reed": 8}},
	{"out": "fibre_tent", "cost": {"reed": 12, "sapling": 2, "bark_strip": 2}},
]

const HOTBAR := 8
const PACK := 24
const EQUIP_SLOTS := ["chest", "legs", "feet"]


static func get_item(id: String) -> Dictionary:
	return ITEMS.get(id, {})


static func item_name(id: String) -> String:
	return String(ITEMS.get(id, {}).get("name", id))

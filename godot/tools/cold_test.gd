extends Node
func _ready() -> void:
	GS.new_game()
	for id in ["reed_cape", "bark_kilt", "fibre_sandals"]:
		GS.add_item(id, 1)
	for i in GS.NSLOTS:
		if not GS.slots[i].is_empty() and Items.get_item(GS.slots[i].id).get("type") == "wear":
			GS.toggle_wear(i)
	print("equip ", GS.equip, " clothing ", GS.clothing_warmth())
	var pa := PlayerActions.new()
	print("warmth_at ", pa.warmth_at(Vector3.ZERO), " COLD keys ", GS.COLD.keys())
	pa.free()
	get_tree().quit()

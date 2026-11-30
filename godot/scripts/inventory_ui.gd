class_name InventoryUI
extends Control
## The inventory screen (I): the pack, the hotbar row, what you're wearing, and crafting.
## Click a slot to pick its stack up, click another to drop or swap. Right-click clothing to wear it,
## right-click a worn piece to take it off. Esc or I closes.

const SLOT := 64.0
const GAP := 6.0

var _held := -1                # slot index picked up, or -1
var _grid: GridContainer
var _hot: HBoxContainer
var _wear: VBoxContainer
var _recipes: VBoxContainer
var _info: Label
var _slot_buttons := []


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	# Under a CanvasLayer the full-rect anchors don't size us, so follow the window size by hand.
	size = get_viewport_rect().size
	get_viewport().size_changed.connect(func(): size = get_viewport_rect().size)
	visible = false
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.55)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.custom_minimum_size = Vector2(1260, 640)
	panel.position = Vector2(-630, -320)
	add_child(panel)
	var root := HBoxContainer.new()
	root.add_theme_constant_override("separation", 24)
	panel.add_child(root)

	var left := VBoxContainer.new()
	root.add_child(left)
	left.add_child(_title("Pack"))
	_grid = GridContainer.new()
	_grid.columns = 8
	_grid.add_theme_constant_override("h_separation", int(GAP))
	_grid.add_theme_constant_override("v_separation", int(GAP))
	left.add_child(_grid)
	left.add_child(_title("Hotbar  (1–8)"))
	_hot = HBoxContainer.new()
	_hot.add_theme_constant_override("separation", int(GAP))
	left.add_child(_hot)
	_info = Label.new()
	_info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_info.custom_minimum_size = Vector2(560, 70)
	_info.add_theme_font_size_override("font_size", 14)
	left.add_child(_info)

	var mid := VBoxContainer.new()
	mid.custom_minimum_size = Vector2(250, 0)
	root.add_child(mid)
	mid.add_child(_title("You  (drag to turn)"))
	mid.add_child(Doll.new())
	mid.add_child(_title("Wearing  (right-click to take off)"))
	_wear = VBoxContainer.new()
	mid.add_child(_wear)
	var right := VBoxContainer.new()
	right.custom_minimum_size = Vector2(340, 0)
	root.add_child(right)
	right.add_child(_title("Make"))
	_recipes = VBoxContainer.new()
	right.add_child(_recipes)
	var hint := Label.new()
	hint.text = "Click to pick up or swap · right-click clothing to wear\nF9 (debug) gives one of every item · I or Esc closes"
	hint.add_theme_font_size_override("font_size", 13)
	hint.modulate = Color(1, 1, 1, 0.7)
	right.add_child(hint)

	for i in GS.NSLOTS:
		var b := _slot_button(i)
		_slot_buttons.append(b)
		if i < Items.HOTBAR:
			_hot.add_child(b)
		else:
			_grid.add_child(b)
	GS.changed.connect(_refresh)
	_refresh()


func _title(t: String) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", 17)
	return l


func _slot_button(i: int) -> Button:
	var b := Button.new()
	b.custom_minimum_size = Vector2(SLOT, SLOT)
	b.expand_icon = true
	b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.vertical_icon_alignment = VERTICAL_ALIGNMENT_CENTER
	b.add_theme_font_size_override("font_size", 12)
	b.gui_input.connect(_slot_input.bind(i))
	b.mouse_entered.connect(_show_info.bind(i))
	return b


func toggle() -> void:
	visible = not visible
	GS.ui_open = visible
	_held = -1
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if visible else Input.MOUSE_MODE_CAPTURED
	_refresh()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_I or (visible and event.physical_keycode == KEY_ESCAPE):
			toggle()
			get_viewport().set_input_as_handled()


func _slot_input(event: InputEvent, i: int) -> void:
	if not (event is InputEventMouseButton and event.pressed):
		return
	if event.button_index == MOUSE_BUTTON_LEFT:
		if _held < 0:
			if not GS.slots[i].is_empty():
				_held = i
		else:
			GS.swap(_held, i)
			_held = -1
		_refresh()
	elif event.button_index == MOUSE_BUTTON_RIGHT:
		GS.toggle_wear(i)


func _show_info(i: int) -> void:
	var s: Dictionary = GS.slots[i]
	if s.is_empty():
		_info.text = ""
		return
	var it := Items.get_item(s.id)
	var extra := ""
	if it.get("type") == "water":
		extra = "  (%d / %d drinks)" % [int(s.get("charges", 0)), int(it.charges)]
	_info.text = "%s%s\n%s" % [it.name, extra, it.get("desc", "")]


func _refresh() -> void:
	if not is_inside_tree():
		return
	for i in GS.NSLOTS:
		var b: Button = _slot_buttons[i]
		var s: Dictionary = GS.slots[i]
		if s.is_empty():
			b.icon = null
			b.text = ""
			b.tooltip_text = ""
		else:
			var tex := Icons.icon(s.id)
			b.icon = tex
			var label := "" if tex else Items.item_name(s.id).substr(0, 8)
			if int(s.n) > 1:
				label += ("\n" if label != "" else "") + "x%d" % s.n
			b.text = label
			b.tooltip_text = Items.item_name(s.id)
		b.modulate = Color(1.0, 0.85, 0.5) if i == _held else (Color(0.85, 1.0, 0.85) if i == GS.active else Color.WHITE)
	for c in _wear.get_children():
		c.queue_free()
	for slot in Items.EQUIP_SLOTS:
		var row := Button.new()
		var id: String = GS.equip.get(slot, "")
		row.text = "%s:  %s" % [slot.capitalize(), Items.item_name(id) if id != "" else "—"]
		row.icon = Icons.icon(id) if id != "" else null
		row.expand_icon = true
		row.custom_minimum_size = Vector2(250, 40)
		row.alignment = HORIZONTAL_ALIGNMENT_LEFT
		row.gui_input.connect(func(ev): if ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_RIGHT: GS.take_off(slot))
		_wear.add_child(row)
	for c in _recipes.get_children():
		c.queue_free()
	for r in Items.RECIPES:
		var b := Button.new()
		var parts := PackedStringArray()
		for id in r.cost:
			parts.append("%d %s" % [r.cost[id], Items.item_name(id)])
		b.text = "%s  ←  %s" % [Items.item_name(r.out), ", ".join(parts)]
		b.icon = Icons.icon(r.out)
		b.expand_icon = true
		b.custom_minimum_size = Vector2(320, 36)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.disabled = not GS.can_craft(r)
		b.pressed.connect(func(): GS.craft(r))
		_recipes.add_child(b)

class_name InventoryUI
extends Control
## The inventory screen (I): the pack, the hotbar row, the doll and what you're wearing, and crafting.
## Handling follows Driftwright's inventory:
##   Left-click a stack to pick it up (it follows the mouse); click a slot to put it down, merge it into a
##   like stack, or swap. Or drag: press on a stack, move, and let go over another slot.
##   Right-click: pick up half a stack, or drop one from the stack you're carrying.
##   Shift-click: send a stack between the hotbar and the pack.
##   1–8 over a slot: move that stack to that hotbar slot.
##   E over clothing, or drop it on the doll or a "Wearing" row: put it on. Right-click a worn piece: take it off.
##   Sort tidies the pack. Closing puts anything you're carrying back.

const SLOT := 64.0
const GAP := 6.0

var _cursor := {}              # the stack you're carrying, or {}
var _cursor_from := -1         # slot it came from (put back there on close)
var _press_slot := -1          # slot the current left press started on (for drag)
var _hover := -1               # slot under the mouse
var _grid: GridContainer
var _hot: HBoxContainer
var _wear: VBoxContainer
var _recipes: VBoxContainer
var _info: Label
var _panel: PanelContainer
var _doll: Doll
var _cursor_icon: TextureRect
var _cursor_label: Label
var _slot_buttons := []
var _crafting := {}            # the recipe being made, or {}
var _craft_t := 0.0
var _craft_bar: ProgressBar


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	# Under a CanvasLayer the full-rect anchors don't size us, so follow the window size by hand.
	size = get_viewport_rect().size
	get_viewport().size_changed.connect(_fit)
	visible = false
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.55)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(dim)
	_panel = PanelContainer.new()
	add_child(_panel)
	var root := HBoxContainer.new()
	root.add_theme_constant_override("separation", 22)
	_panel.add_child(root)

	var left := VBoxContainer.new()
	root.add_child(left)
	var head := HBoxContainer.new()
	head.add_child(_title("Pack"))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(sp)
	var sort := Button.new()
	sort.text = "Sort"
	sort.pressed.connect(_sort)
	head.add_child(sort)
	left.add_child(head)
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
	_info.custom_minimum_size = Vector2(560, 80)
	_info.add_theme_font_size_override("font_size", 14)
	left.add_child(_info)
	var hint := Label.new()
	hint.text = "Click: pick up / put down / swap   ·   Drag between slots   ·   Right-click: half a stack, or drop one\nShift-click: hotbar ⇄ pack   ·   1–8 over a slot: to that hotbar slot   ·   E over clothing, or drop it on the doll: wear\nF9 (debug): one of every item   ·   I or Esc closes"
	hint.add_theme_font_size_override("font_size", 12)
	hint.modulate = Color(1, 1, 1, 0.7)
	left.add_child(hint)

	var mid := VBoxContainer.new()
	root.add_child(mid)
	mid.add_child(_title("You  (drag to turn, wheel to zoom)"))
	_doll = Doll.new()
	mid.add_child(_doll)
	mid.add_child(_title("Wearing  (right-click to take off)"))
	_wear = VBoxContainer.new()
	mid.add_child(_wear)

	var right := VBoxContainer.new()
	right.custom_minimum_size = Vector2(330, 0)
	root.add_child(right)
	right.add_child(_title("Make"))
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(330, 600)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	right.add_child(scroll)
	_recipes = VBoxContainer.new()
	scroll.add_child(_recipes)
	_craft_bar = ProgressBar.new()
	_craft_bar.custom_minimum_size = Vector2(320, 14)
	_craft_bar.show_percentage = false
	_craft_bar.visible = false
	right.add_child(_craft_bar)

	for i in GS.NSLOTS:
		var b := _slot_button(i)
		_slot_buttons.append(b)
		if i < Items.HOTBAR:
			_hot.add_child(b)
		else:
			_grid.add_child(b)

	_cursor_icon = TextureRect.new()
	_cursor_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_cursor_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_cursor_icon.size = Vector2(SLOT, SLOT)
	_cursor_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cursor_icon.top_level = true
	_cursor_icon.z_index = 10
	add_child(_cursor_icon)
	_cursor_label = Label.new()
	_cursor_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cursor_label.add_theme_color_override("font_outline_color", Color.BLACK)
	_cursor_label.add_theme_constant_override("outline_size", 4)
	_cursor_icon.add_child(_cursor_label)
	GS.changed.connect(_refresh)
	_refresh()
	_fit()


## Centre the panel and shrink it to fit smaller windows.
func _fit() -> void:
	size = get_viewport_rect().size
	if not _panel:
		return
	_panel.reset_size()
	var want := _panel.get_combined_minimum_size()
	var s := minf(1.0, minf((size.x - 40.0) / want.x, (size.y - 40.0) / want.y))
	_panel.scale = Vector2.ONE * s
	_panel.position = (size - want * s) * 0.5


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
	b.focus_mode = Control.FOCUS_NONE
	b.action_mode = BaseButton.ACTION_MODE_BUTTON_PRESS
	for st in ["normal", "hover", "pressed", "disabled"]:
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color(0.12, 0.11, 0.09, 0.92) if st != "hover" else Color(0.2, 0.18, 0.14, 0.95)
		sb.border_color = Color(0.45, 0.4, 0.3) if i < Items.HOTBAR else Color(0.3, 0.28, 0.24)
		sb.set_border_width_all(2)
		sb.set_corner_radius_all(4)
		b.add_theme_stylebox_override(st, sb)
	b.gui_input.connect(_slot_input.bind(i))
	b.mouse_entered.connect(func(): _hover = i; _show_info(i))
	b.mouse_exited.connect(func(): if _hover == i: _hover = -1)
	return b


func toggle() -> void:
	visible = not visible
	GS.ui_open = visible
	if not visible:
		_return_cursor()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if visible else Input.MOUSE_MODE_CAPTURED
	_fit()
	_refresh()


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	var k: int = event.physical_keycode
	if k == KEY_I or (visible and k == KEY_ESCAPE):
		toggle()
		get_viewport().set_input_as_handled()
	elif visible and k >= KEY_1 and k <= KEY_8 and _hover >= 0:
		var to := k - KEY_1
		if to != _hover:
			GS.swap(_hover, to)
		get_viewport().set_input_as_handled()
	elif visible and k == KEY_E and _hover >= 0:
		GS.toggle_wear(_hover)
		get_viewport().set_input_as_handled()


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventMouseMotion:
		_cursor_icon.global_position = event.position - Vector2(SLOT, SLOT) * 0.5
	# Drag: a left press on a slot picked the stack up; letting go over a different slot puts it there.
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and not event.pressed:
		if _press_slot >= 0 and not _cursor.is_empty():
			var over := _slot_at(event.position)
			if over >= 0 and over != _press_slot:
				_put(over)
			elif over < 0 and (_over_doll(event.position) or _over_wear(event.position)):
				_wear_cursor()
		_press_slot = -1


func _slot_at(p: Vector2) -> int:
	for i in _slot_buttons.size():
		if (_slot_buttons[i] as Control).get_global_rect().has_point(p):
			return i
	return -1


func _over_doll(p: Vector2) -> bool:
	return _doll.get_global_rect().has_point(p)


func _over_wear(p: Vector2) -> bool:
	return _wear.get_global_rect().has_point(p)


func _slot_input(event: InputEvent, i: int) -> void:
	if not (event is InputEventMouseButton and event.pressed):
		return
	var s: Dictionary = GS.slots[i]
	if event.button_index == MOUSE_BUTTON_LEFT:
		if event.shift_pressed and _cursor.is_empty() and not s.is_empty():
			_quick_move(i)
		elif _cursor.is_empty():
			if not s.is_empty():
				_cursor = s
				_cursor_from = i
				GS.slots[i] = {}
				_press_slot = i
		else:
			_put(i)
	elif event.button_index == MOUSE_BUTTON_RIGHT:
		if _cursor.is_empty() and not s.is_empty():
			if int(s.n) > 1:
				var half := int(ceil(int(s.n) / 2.0))
				_cursor = s.duplicate()
				_cursor.n = half
				s.n = int(s.n) - half
				_cursor_from = i
			else:
				_cursor = s
				_cursor_from = i
				GS.slots[i] = {}
		elif not _cursor.is_empty():
			if s.is_empty():
				var one := _cursor.duplicate()
				one.n = 1
				GS.slots[i] = one
				_cursor.n = int(_cursor.n) - 1
			elif s.id == _cursor.id and int(s.n) < _cap(s.id):
				s.n = int(s.n) + 1
				_cursor.n = int(_cursor.n) - 1
			if int(_cursor.get("n", 0)) <= 0:
				_cursor = {}
	GS.changed.emit()


## Put the carried stack into slot i: into an empty slot, onto a like stack, or swap.
func _put(i: int) -> void:
	var s: Dictionary = GS.slots[i]
	if s.is_empty():
		GS.slots[i] = _cursor
		_cursor = {}
	elif s.id == _cursor.id and _cap(s.id) > 1:
		var put := mini(int(_cursor.n), _cap(s.id) - int(s.n))
		s.n = int(s.n) + put
		_cursor.n = int(_cursor.n) - put
		if int(_cursor.n) <= 0:
			_cursor = {}
	else:
		GS.slots[i] = _cursor
		_cursor = s
		_cursor_from = i
	GS.changed.emit()


## Shift-click: hotbar ⇄ pack, onto like stacks first, then the first empty slot.
func _quick_move(i: int) -> void:
	var s: Dictionary = GS.slots[i]
	var to_pack := i < Items.HOTBAR
	var lo := Items.HOTBAR if to_pack else 0
	var hi := GS.NSLOTS if to_pack else Items.HOTBAR
	var cap := _cap(s.id)
	for j in range(lo, hi):
		var o: Dictionary = GS.slots[j]
		if not o.is_empty() and o.id == s.id and int(o.n) < cap:
			var put := mini(int(s.n), cap - int(o.n))
			o.n = int(o.n) + put
			s.n = int(s.n) - put
			if int(s.n) <= 0:
				GS.slots[i] = {}
				GS.changed.emit()
				return
	for j in range(lo, hi):
		if GS.slots[j].is_empty():
			GS.slots[j] = s
			GS.slots[i] = {}
			break
	GS.changed.emit()


func _wear_cursor() -> void:
	if _cursor.is_empty() or Items.get_item(_cursor.id).get("type") != "wear":
		return
	var back := _cursor_from if _cursor_from >= 0 and GS.slots[_cursor_from].is_empty() else GS.slots.find({})
	if back < 0:
		return
	GS.slots[back] = _cursor
	_cursor = {}
	GS.toggle_wear(back)


func _return_cursor() -> void:
	if _cursor.is_empty():
		return
	if _cursor_from >= 0 and GS.slots[_cursor_from].is_empty():
		GS.slots[_cursor_from] = _cursor
		_cursor = {}
	else:
		var left := GS.add_item(_cursor.id, int(_cursor.n))
		if left > 0:
			GS.say("No room: %d %s left on the ground" % [left, Items.item_name(_cursor.id)], Color(1, 0.6, 0.4))
		_cursor = {}
	GS.changed.emit()


func _sort() -> void:
	var items := []
	for i in range(Items.HOTBAR, GS.NSLOTS):
		if not GS.slots[i].is_empty():
			items.append(GS.slots[i])
		GS.slots[i] = {}
	var order := {"tool": 0, "weapon": 1, "light": 2, "water": 3, "wear": 4, "camp": 5, "res": 6}
	items.sort_custom(func(a, b):
		var ta: int = order.get(Items.get_item(a.id).get("type"), 9)
		var tb: int = order.get(Items.get_item(b.id).get("type"), 9)
		return ta < tb if ta != tb else Items.item_name(a.id) < Items.item_name(b.id))
	for it in items:
		var left := int(it.n)
		var cap := _cap(it.id)
		for j in range(Items.HOTBAR, GS.NSLOTS):   # merge like stacks
			var o: Dictionary = GS.slots[j]
			if left > 0 and not o.is_empty() and o.id == it.id and int(o.n) < cap:
				var put := mini(left, cap - int(o.n))
				o.n = int(o.n) + put
				left -= put
		if left > 0:
			for j in range(Items.HOTBAR, GS.NSLOTS):
				if GS.slots[j].is_empty():
					it.n = left
					GS.slots[j] = it
					break
	GS.changed.emit()


func _cap(id: String) -> int:
	return int(Items.get_item(id).get("stack", 1))


func _show_info(i: int) -> void:
	var s: Dictionary = GS.slots[i]
	if s.is_empty():
		_info.text = ""
		return
	var it := Items.get_item(s.id)
	var extra := ""
	if it.get("type") == "water":
		extra = "  (%d / %d drinks)" % [int(s.get("charges", 0)), int(it.charges)]
	elif it.get("type") == "wear":
		extra = "  (%s, warmth %d) · E or drop on the doll to wear" % [String(it.slot), int(it.get("warmth", 0))]
	elif int(s.n) > 1:
		extra = "  ×%d" % int(s.n)
	_info.text = "%s%s\n%s" % [it.name, extra, it.get("desc", "")]


## Crafting takes a moment (spec time_s); closing the screen cancels it and nothing is lost.
func _start_craft(r: Dictionary) -> void:
	if not GS.can_craft(r):
		GS.say(GS.craft_problem(r), Color(1, 0.6, 0.4))
		return
	_crafting = r
	_craft_t = 0.0
	_craft_bar.visible = true
	_refresh()


func _process(d: float) -> void:
	if not visible:
		if not _crafting.is_empty():
			_crafting = {}
			_craft_bar.visible = false
		return
	if not _crafting.is_empty():
		_craft_t += d
		var need := float(_crafting.get("time_s", 1))
		_craft_bar.value = 100.0 * _craft_t / maxf(need, 0.01)
		if _craft_t >= need:
			var r := _crafting
			_crafting = {}
			_craft_bar.visible = false
			if not GS.craft(r):
				GS.say(GS.craft_problem(r), Color(1, 0.6, 0.4))
			_refresh()
	_cursor_icon.visible = not _cursor.is_empty()
	if not _cursor.is_empty():
		_cursor_icon.texture = Icons.icon(_cursor.id)
		_cursor_label.text = ("" if _cursor_icon.texture else Items.item_name(_cursor.id)) + (" ×%d" % int(_cursor.n) if int(_cursor.n) > 1 else "")
		_cursor_label.position = Vector2(4, SLOT - 18)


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
				label += ("\n" if label != "" else "") + "×%d" % s.n
			b.text = label
			b.tooltip_text = Items.item_name(s.id)
		b.modulate = Color(0.85, 1.0, 0.85) if i == GS.active else Color.WHITE
	for c in _wear.get_children():
		c.queue_free()
	for slot in Items.EQUIP_SLOTS:
		var row := Button.new()
		var id: String = GS.equip.get(slot, "")
		row.text = "%s:  %s" % [slot.capitalize(), Items.item_name(id) if id != "" else "—"]
		row.icon = Icons.icon(id) if id != "" else null
		row.expand_icon = true
		row.focus_mode = Control.FOCUS_NONE
		row.custom_minimum_size = Vector2(340, 38)
		row.alignment = HORIZONTAL_ALIGNMENT_LEFT
		row.gui_input.connect(func(ev):
			if ev is InputEventMouseButton and ev.pressed:
				if ev.button_index == MOUSE_BUTTON_RIGHT:
					GS.take_off(slot)
				elif ev.button_index == MOUSE_BUTTON_LEFT and not _cursor.is_empty():
					_wear_cursor())
		_wear.add_child(row)
	for c in _recipes.get_children():
		c.queue_free()
	for r in Items.RECIPES:
		var b := Button.new()
		var parts := PackedStringArray()
		for id in r.cost:
			parts.append("%d %s (%d)" % [r.cost[id], Items.item_name(id), GS.count(id)])
		var extra := PackedStringArray()
		for t in r.get("tools", []):
			extra.append("uses " + " or ".join(Array(String(t).split("|")).map(func(x): return Items.item_name(x))))
		if r.get("station") == "fire_pit_lit":
			extra.append("at a lit fire")
		extra.append("%ds" % int(r.get("time_s", 1)))
		b.text = "%s%s  ←  %s\n   %s" % [Items.item_name(r.out), " ×%d" % int(r.n) if int(r.get("n", 1)) > 1 else "", ", ".join(parts), " · ".join(extra)]
		b.tooltip_text = GS.craft_problem(r)
		b.icon = Icons.icon(r.out)
		b.expand_icon = true
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(320, 36)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		b.disabled = not GS.can_craft(r) or not _crafting.is_empty()
		b.pressed.connect(func(): _start_craft(r))
		_recipes.add_child(b)

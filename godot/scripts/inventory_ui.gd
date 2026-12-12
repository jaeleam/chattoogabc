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

const SLOT := 58.0
const GAP := 4.0
const DESIGN := Vector2(1920, 1080)
## Gear slots around the survivor figure (art's slot ghosts). Only chest, legs and feet are worn yet; the rest
## show locked until systems design defines them.
const GEAR_LEFT := [["head", "head"], ["brow", "brow"], ["neck", "neck"], ["chest", "body"], ["back", "back"], ["armband_l", "armband"]]
const GEAR_RIGHT := [["hands", "hands"], ["ring_l", "ring"], ["ring_r", "ring"], ["belt", "belt"], ["legs", "legs"], ["feet", "feet"], ["armband_r", "armband"]]
const TABS := ["Inventory", "Crafting", "Journal", "Map"]

var _cursor := {}              # the stack you're carrying, or {}
var _cursor_from := -1         # slot it came from (put back there on close)
var _press_slot := -1          # slot the current left press started on (for drag)
var _hover := -1               # slot under the mouse
var _sel := -1                 # slot shown on the tablet
var _grid: GridContainer
var _hot: HBoxContainer
var _wear: Control             # the gear slots and the figure: drop clothing here to wear it
var _gear := {}                # slot key -> {"btn", "icon"}
var _recipes: GridContainer
var _panel: Control            # the 1920x1080 screen, scaled to the window
var _doll: Doll
var _cursor_icon: TextureRect
var _cursor_label: Label
var _slot_buttons := []
var _crafting := {}            # the recipe being made, or {}
var _craft_t := 0.0
var _craft_bar: ProgressBar
var _pages := {}
var _tabs := {}
var _tab := "Inventory"
var _t_name: Label
var _t_icon: TextureRect
var _t_desc: Label
var _t_stats: Label
var _t_use: Button
var _t_equip: Button
var _t_drop: Button
var _carry: Label
var _meters := {}


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	# Under a CanvasLayer the full-rect anchors don't size us, so follow the window size by hand.
	size = get_viewport_rect().size
	get_viewport().size_changed.connect(_fit)
	visible = false
	var dim := ColorRect.new()
	dim.color = Color(0.05, 0.04, 0.03, 0.78)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(dim)
	_panel = Control.new()
	_panel.size = DESIGN
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_panel)

	# Winged-bull pillars full height, the winged disc crest over the tabs.
	var pl := _at(UIKit.image("frames/pillar_bull_left.png", Vector2(240, 1080)), Vector2(0, 0))
	var pr := _at(UIKit.image("frames/pillar_bull_right.png", Vector2(240, 1080)), Vector2(1680, 0))
	pl.modulate = Color(1, 1, 1, 0.92)
	pr.modulate = pl.modulate
	_at(UIKit.image("frames/crest_winged_disc.png", Vector2(620, 122)), Vector2(650, 6))
	var tx := 960.0 - TABS.size() * 125.0
	for i in TABS.size():
		var t: String = TABS[i]
		var b := Button.new()
		b.text = t
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_font_override("font", UIKit.font())
		b.add_theme_font_size_override("font_size", 24)
		b.size = Vector2(240, 66)
		b.position = Vector2(tx + i * 250, 132)
		b.pressed.connect(_show_tab.bind(t))
		_panel.add_child(b)
		_tabs[t] = b
		var page := Control.new()
		page.size = DESIGN
		page.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_panel.add_child(page)
		_pages[t] = page

	_build_inventory(_pages.Inventory)
	_build_crafting(_pages.Crafting)
	_build_journal(_pages.Journal)
	_build_map(_pages.Map)
	_build_bottom()

	_cursor_icon = TextureRect.new()
	_cursor_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_cursor_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_cursor_icon.size = Vector2(SLOT, SLOT)
	_cursor_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cursor_icon.top_level = true
	_cursor_icon.z_index = 10
	add_child(_cursor_icon)
	_cursor_label = UIKit.label("", 13, UIKit.CREAM, true)
	_cursor_icon.add_child(_cursor_label)
	GS.changed.connect(_refresh)
	_show_tab("Inventory")
	_fit()


func _at(c: Control, p: Vector2, parent: Control = null) -> Control:
	c.position = p
	(parent if parent else _panel).add_child(c)
	return c


func _frame(r: Rect2, parent: Control) -> NinePatchRect:
	var n := UIKit.nine("frames/panel_frame.png")
	# The frame art is big; draw it at half scale so its border is about 36 px.
	n.scale = Vector2.ONE * 0.5
	n.size = r.size * 2.0
	n.position = r.position
	n.modulate = Color(1, 1, 1, 0.97)
	parent.add_child(n)
	return n


func _build_inventory(pg: Control) -> void:
	# Gear and the figure.
	_wear = Control.new()
	_wear.position = Vector2(250, 216)
	_wear.size = Vector2(620, 690)
	_wear.mouse_filter = Control.MOUSE_FILTER_PASS
	pg.add_child(_wear)
	_frame(Rect2(Vector2.ZERO, _wear.size), _wear)
	_doll = Doll.new()
	_doll.position = Vector2(140, 64)
	_wear.add_child(_doll)
	var cap := UIKit.label("You  ·  drag to turn, wheel to zoom", 14, Color(UIKit.INK, 0.8))
	cap.position = Vector2(170, 632)
	_wear.add_child(cap)
	for side in [[GEAR_LEFT, 38.0], [GEAR_RIGHT, 504.0]]:
		var y := 40.0
		var step := 610.0 / (side[0] as Array).size()
		for g in side[0]:
			_gear_slot(g[0], g[1], Vector2(side[1], y))
			y += step

	# The items: the pack grid and the hotbar row.
	var ix := 900.0
	_frame(Rect2(ix, 216, 500, 690), pg)
	var head := UIKit.label("ITEMS", 22)
	head.position = Vector2(ix + 52, 246)
	pg.add_child(head)
	var sort := UIKit.button("Sort", 15, 0.35)
	sort.size = Vector2(96, 40)
	sort.position = Vector2(ix + 350, 240)
	sort.pressed.connect(_sort)
	pg.add_child(sort)
	_grid = GridContainer.new()
	_grid.columns = 7
	_grid.add_theme_constant_override("h_separation", int(GAP))
	_grid.add_theme_constant_override("v_separation", int(GAP))
	_grid.position = Vector2(ix + 34, 284)
	pg.add_child(_grid)
	var hl := UIKit.label("HOTBAR  ·  1–8", 18)
	hl.position = Vector2(ix + 52, 572)
	pg.add_child(hl)
	_hot = HBoxContainer.new()
	_hot.add_theme_constant_override("separation", int(GAP) - 2)
	_hot.position = Vector2(ix + 22, 608)
	pg.add_child(_hot)
	var hint := UIKit.label("Click: pick up / put down / swap  ·  drag between slots\nRight-click: half a stack, or drop one  ·  Shift-click: hotbar ⇄ pack\nE over clothing, or drop it on the figure: wear  ·  I or Esc closes", 12, Color(UIKit.INK, 0.75))
	hint.position = Vector2(ix + 40, 700)
	pg.add_child(hint)
	for i in GS.NSLOTS:
		var b := _slot_button(i)
		_slot_buttons.append(b)
		if i < Items.HOTBAR:
			_hot.add_child(b)
		else:
			_grid.add_child(b)

	# The item tablet.
	var tx := 1430.0
	_frame(Rect2(tx, 216, 240, 690), pg)
	_t_name = UIKit.label("", 18)
	_t_name.position = Vector2(tx + 30, 252)
	_t_name.size = Vector2(180, 56)
	_t_name.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_t_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pg.add_child(_t_name)
	_t_icon = _at(UIKit.image("", Vector2(150, 150)), Vector2(tx + 45, 300), pg)
	_t_desc = UIKit.label("", 14)
	_t_desc.position = Vector2(tx + 26, 462)
	_t_desc.size = Vector2(190, 200)
	_t_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	pg.add_child(_t_desc)
	_at(UIKit.image("icons/stat_weight.png", Vector2(26, 26)), Vector2(tx + 26, 680), pg)
	_t_stats = UIKit.label("", 14)
	_t_stats.position = Vector2(tx + 58, 682)
	_t_stats.size = Vector2(170, 50)
	pg.add_child(_t_stats)
	var y := 740.0
	for k in ["Use", "Equip", "Drop"]:
		var b := UIKit.button(k, 18, 0.42)
		b.size = Vector2(190, 46)
		b.position = Vector2(tx + 25, y)
		b.pressed.connect(_tablet_action.bind(k))
		pg.add_child(b)
		set("_t_" + k.to_lower(), b)
		y += 50


func _gear_slot(key: String, ghost: String, p: Vector2) -> void:
	var b := Button.new()
	b.focus_mode = Control.FOCUS_NONE
	b.size = Vector2(70, 70)
	b.position = p
	for st in ["normal", "hover", "pressed", "disabled"]:
		b.add_theme_stylebox_override(st, UIKit.box("frames/item_niche_selected.png" if st == "hover" else "frames/item_niche.png", 0.27))
	var live: bool = key in Items.EQUIP_SLOTS
	var icon := UIKit.image("icons/slot_%s.png" % ghost, Vector2(52, 52))
	icon.position = Vector2(9, 9)
	icon.modulate = Color(1, 1, 1, 0.35 if live else 0.2)   # the kit's ghost alpha; locked ones fainter
	b.add_child(icon)
	var name := UIKit.label(ghost.capitalize(), 11, Color(UIKit.INK, 0.85 if live else 0.45))
	name.position = Vector2(-20, 70)
	name.size = Vector2(110, 14)
	name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.add_child(name)
	if not live:
		b.disabled = true
		b.tooltip_text = "%s: locked (not defined yet)" % ghost.capitalize()
		b.modulate = Color(0.8, 0.78, 0.74)
	else:
		b.gui_input.connect(func(ev):
			if ev is InputEventMouseButton and ev.pressed:
				if ev.button_index == MOUSE_BUTTON_RIGHT:
					GS.take_off(key)
				elif ev.button_index == MOUSE_BUTTON_LEFT and not _cursor.is_empty():
					_wear_cursor())
	_wear.add_child(b)
	_gear[key] = {"btn": b, "icon": icon, "ghost": ghost}


func _build_crafting(pg: Control) -> void:
	_frame(Rect2(250, 216, 1420, 690), pg)
	var head := UIKit.label("MAKE", 22)
	head.position = Vector2(290, 236)
	pg.add_child(head)
	var scroll := ScrollContainer.new()
	scroll.position = Vector2(290, 280)
	scroll.size = Vector2(1340, 560)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	pg.add_child(scroll)
	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 14)
	g.add_theme_constant_override("v_separation", 8)
	scroll.add_child(g)
	_recipes = g
	_craft_bar = ProgressBar.new()
	_craft_bar.position = Vector2(290, 852)
	_craft_bar.size = Vector2(1340, 14)
	_craft_bar.show_percentage = false
	_craft_bar.visible = false
	var fill := StyleBoxFlat.new()
	fill.bg_color = UIKit.GLOW
	_craft_bar.add_theme_stylebox_override("fill", fill)
	pg.add_child(_craft_bar)


func _build_journal(pg: Control) -> void:
	_frame(Rect2(250, 216, 1420, 690), pg)
	var l := UIKit.label("JOURNAL\n\nThe sages' marks you find will be recorded here.", 22)
	l.position = Vector2(250, 480)
	l.size = Vector2(1420, 120)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pg.add_child(l)


func _build_map(pg: Control) -> void:
	_frame(Rect2(250, 216, 1420, 690), pg)
	var p := "res://terrain/%s/minimap.png" % GS.map_name
	if not ResourceLoader.exists(p):
		p = p.get_basename() + ".webp"
	if ResourceLoader.exists(p):
		var t := UIKit.image("", Vector2(1340, 620))
		t.texture = load(p)
		t.position = Vector2(290, 250)
		t.modulate = Color(1, 0.96, 0.88)
		pg.add_child(t)


## Carry weight and the meters along the bottom.
func _build_bottom() -> void:
	_frame(Rect2(250, 920, 1420, 120), _panel)
	_at(UIKit.image("icons/stat_carry.png", Vector2(46, 46)), Vector2(292, 956))
	_carry = UIKit.label("", 20)
	_carry.position = Vector2(348, 964)
	_panel.add_child(_carry)
	var x := 610.0
	for m in [["health", UIKit.C_HEALTH], ["hydration", UIKit.C_WATER], ["warmth", UIKit.C_WARM]]:
		var mt := UIKit.meter(m[0], m[1], 270.0)
		mt.position = Vector2(x, 946)
		_panel.add_child(mt)
		_meters[m[0]] = mt
		x += 290
	# Nourishment: the three food-buff slots (empty until cooking lands).
	_at(UIKit.image("icons/meter_nourishment.png", Vector2(52, 52)), Vector2(1462, 954))
	for i in 3:
		var n := Panel.new()
		n.add_theme_stylebox_override("panel", UIKit.box("frames/item_niche.png", 0.17))
		n.size = Vector2(40, 40)
		n.position = Vector2(1516 + i * 42, 960)
		n.mouse_filter = Control.MOUSE_FILTER_IGNORE
		n.tooltip_text = "Food buffs (coming with cooking)"
		_panel.add_child(n)


func _show_tab(t: String) -> void:
	_tab = t
	for k in _pages:
		(_pages[k] as Control).visible = k == t
		var b: Button = _tabs[k]
		var on: bool = k == t
		var sb := UIKit.box("frames/tab_selected.png" if on else "frames/tab.png")
		for st in ["normal", "hover", "pressed"]:
			b.add_theme_stylebox_override(st, sb)
		b.add_theme_color_override("font_color", UIKit.CREAM if on else UIKit.INK)
		b.add_theme_color_override("font_hover_color", UIKit.CREAM if on else UIKit.OCHRE)
	if _doll:
		_doll.visible = t == "Inventory"
	_refresh()


## Centre the 1920x1080 screen and scale it to the window.
func _fit() -> void:
	size = get_viewport_rect().size
	if not _panel:
		return
	var s := minf(size.x / DESIGN.x, size.y / DESIGN.y)
	_panel.scale = Vector2.ONE * s
	_panel.position = (size - DESIGN * s) * 0.5


func _slot_button(i: int) -> Button:
	var b := Button.new()
	b.custom_minimum_size = Vector2(SLOT, SLOT)
	b.expand_icon = true
	b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.vertical_icon_alignment = VERTICAL_ALIGNMENT_CENTER
	b.add_theme_font_override("font", UIKit.font())
	b.add_theme_font_size_override("font_size", 12)
	b.add_theme_color_override("font_color", UIKit.CREAM)
	b.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	b.add_theme_constant_override("outline_size", 3)
	b.focus_mode = Control.FOCUS_NONE
	b.action_mode = BaseButton.ACTION_MODE_BUTTON_PRESS
	var src := "hud/hotbar_slot.png" if i < Items.HOTBAR else "frames/item_niche.png"
	for st in ["normal", "pressed", "disabled"]:
		b.add_theme_stylebox_override(st, UIKit.box(src, 0.24 if i >= Items.HOTBAR else 0.3))
	b.add_theme_stylebox_override("hover", UIKit.box("frames/item_niche_selected.png", 0.24))
	var n := UIKit.label("", 13, UIKit.CREAM, true)
	n.name = "Count"
	n.set_anchors_preset(Control.PRESET_FULL_RECT)
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	n.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	n.offset_right = -6
	n.offset_bottom = -3
	b.add_child(n)
	b.gui_input.connect(_slot_input.bind(i))
	b.mouse_entered.connect(func(): _hover = i; _show_info(i))
	b.mouse_exited.connect(func(): if _hover == i: _hover = -1)
	return b


func toggle() -> void:
	visible = not visible
	if visible:
		_sel = GS.active   # the tablet opens on what's in hand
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


## The tablet shows the item under the mouse (and keeps it once you move off).
func _show_info(i: int) -> void:
	if GS.slots[i].is_empty():
		return
	_sel = i
	_tablet()


func _tablet() -> void:
	var s: Dictionary = GS.slots[_sel] if _sel >= 0 else {}
	var has := not s.is_empty()
	for b in [_t_use, _t_equip, _t_drop]:
		b.disabled = not has
	if not has:
		_t_name.text = "—"
		_t_icon.texture = null
		_t_desc.text = "Point at an item to read it."
		_t_stats.text = ""
		return
	var it := Items.get_item(s.id)
	_t_name.text = String(it.get("name", s.id))
	_t_icon.texture = UIKit.item_icon(s.id)
	var extra := ""
	if it.get("type") == "water":
		extra = "\n\n%d of %d drinks left." % [int(s.get("charges", 0)), int(it.charges)]
	elif it.get("type") == "wear":
		extra = "\n\nWorn on the %s · warmth %d." % [String(it.slot), int(it.get("warmth", 0))]
	_t_desc.text = String(it.get("desc", "")) + extra
	var n := int(s.n)
	_t_stats.text = "%.1f kg%s" % [UIKit.weight(s.id) * n, "  (×%d)" % n if n > 1 else ""]
	var t := String(it.get("type", ""))
	_t_use.disabled = not (t in ["water", "tool", "weapon", "light", "camp", "wear"])
	_t_equip.text = "Wear" if t == "wear" else "Equip"
	_t_equip.disabled = not (t in ["wear", "tool", "weapon", "light", "water", "camp"])


## Use: drink, put on, or take it in hand. Equip: put on clothing, or put a tool in your hand (hotbar).
## Drop: on the ground at your feet.
func _tablet_action(k: String) -> void:
	if _sel < 0 or GS.slots[_sel].is_empty():
		return
	var s: Dictionary = GS.slots[_sel]
	var it := Items.get_item(s.id)
	var t := String(it.get("type", ""))
	if k == "Drop":
		GS.slots[_sel] = {}
		GS.dropped.emit(s.id, int(s.n))
		GS.say("Dropped %s" % Items.item_name(s.id))
	elif t == "wear":
		GS.toggle_wear(_sel)
	elif k == "Use" and t == "water":
		if int(s.get("charges", 0)) > 0:
			s.charges = int(s.charges) - 1
			GS.drink(float(it.drink))
			GS.say("You drink from the gourd (%d left)" % s.charges, Color(0.6, 0.85, 1.0))
		else:
			GS.say("It's empty. Fill it at water.", Color(1, 0.6, 0.4))
	else:
		# In hand: move it to the active hotbar slot (swapping) and hold it.
		if _sel != GS.active:
			GS.swap(_sel, GS.active)
			_sel = GS.active
		GS.set_active(GS.active)
	GS.changed.emit()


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
		_cursor_icon.texture = UIKit.item_icon(_cursor.id)
		_cursor_label.text = ("" if _cursor_icon.texture else Items.item_name(_cursor.id)) + (" ×%d" % int(_cursor.n) if int(_cursor.n) > 1 else "")
		_cursor_label.position = Vector2(4, SLOT - 18)


func _refresh() -> void:
	if not is_inside_tree():
		return
	for i in GS.NSLOTS:
		var b: Button = _slot_buttons[i]
		var s: Dictionary = GS.slots[i]
		var cnt: Label = b.get_node("Count")
		if i < Items.HOTBAR:   # the rosette slot when empty, the dark niche when it holds something
			var src := "hud/hotbar_slot.png" if s.is_empty() else "frames/item_niche.png"
			b.add_theme_stylebox_override("normal", UIKit.box(src, 0.3 if s.is_empty() else 0.24))
			b.add_theme_stylebox_override("pressed", b.get_theme_stylebox("normal"))
		if s.is_empty():
			b.icon = null
			b.text = ""
			cnt.text = ""
			b.tooltip_text = ""
		else:
			var tex := UIKit.item_icon(s.id)
			b.icon = tex
			b.text = "" if tex else Items.item_name(s.id).substr(0, 8)
			if Items.get_item(s.id).get("type") == "water":
				cnt.text = "%d" % int(s.get("charges", 0))
			else:
				cnt.text = "×%d" % s.n if int(s.n) > 1 else ""
			b.tooltip_text = Items.item_name(s.id)
		b.modulate = Color(0.82, 0.92, 1.15) if i == GS.active else Color.WHITE   # the one in hand: blue glow
	for key in _gear:
		var g: Dictionary = _gear[key]
		var id: String = GS.equip.get(key, "")
		var ic: TextureRect = g.icon
		if id != "":
			ic.texture = UIKit.item_icon(id)
			ic.modulate = Color.WHITE
			(g.btn as Button).tooltip_text = "%s · right-click to take off" % Items.item_name(id)
		elif key in Items.EQUIP_SLOTS:
			ic.texture = UIKit.tex("icons/slot_%s.png" % g.ghost)
			ic.modulate = Color(1, 1, 1, 0.35)
	var kg := UIKit.carried_kg()
	_carry.text = "Carry  %.1f / %d kg" % [kg, int(UIKit.CARRY_KG)]   # rough weights until systems design sets them
	_carry.add_theme_color_override("font_color", UIKit.OCHRE if kg > UIKit.CARRY_KG else UIKit.INK)
	UIKit.set_meter(_meters.health, GS.health / GS.MAX_HEALTH)
	UIKit.set_meter(_meters.hydration, GS.thirst / GS.MAX_THIRST)
	UIKit.set_meter(_meters.warmth, GS.body_heat / 100.0)
	_tablet()
	for c in _recipes.get_children():
		c.queue_free()
	for r in Items.RECIPES:
		var b := UIKit.button("", 14)
		b.add_theme_stylebox_override("normal", UIKit.box("frames/item_niche.png", 0.3))
		b.add_theme_color_override("font_hover_color", UIKit.CREAM)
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
		b.icon = UIKit.item_icon(r.out)
		b.expand_icon = true
		b.add_theme_constant_override("icon_max_width", 44)
		b.custom_minimum_size = Vector2(660, 62)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		b.disabled = not GS.can_craft(r) or not _crafting.is_empty()
		b.pressed.connect(func(): _start_craft(r))
		_recipes.add_child(b)

class_name SurvivalHUD
extends Control
## The survival overlay: health, stamina and water bars (warmth only once the cold is switched on),
## the hotbar along the bottom, a crosshair, the look prompt, and short messages.

var actions: PlayerActions
var _bars := {}
var _hot := []
var _prompt: Label
var _msgs: VBoxContainer
var _hurt: ColorRect
var _frost: ColorRect
var _cold_lbl: Label
var _cold_tw: Tween
var _breath: ProgressBar
var _banner: Label
var _banner_tw: Tween
var _marker: Label
var _charge: ProgressBar
var _hurt_tw: Tween
var _hit_tw: Tween
var _card: PanelContainer
var _card_icon: TextureRect
var _card_name: Label
var _card_desc: Label
var _fade: ColorRect
var _card_tw: Tween


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	# Under a CanvasLayer the full-rect anchors don't size us, so follow the window size by hand.
	size = get_viewport_rect().size
	get_viewport().size_changed.connect(func(): size = get_viewport_rect().size)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

	var bars := VBoxContainer.new()
	bars.anchor_left = 0.0
	bars.anchor_top = 1.0
	bars.anchor_bottom = 1.0
	bars.offset_left = 20
	bars.offset_top = -118
	bars.offset_right = 260
	bars.add_theme_constant_override("separation", 5)
	add_child(bars)
	_bar(bars, "health", Color(0.78, 0.22, 0.2))
	_bar(bars, "stamina", Color(0.85, 0.75, 0.3))
	_bar(bars, "thirst", Color(0.3, 0.6, 0.9))
	if GS.COLD_ON:
		_bar(bars, "body heat", Color(0.95, 0.55, 0.25))     # the thermometer (cold spec)
		_cold_lbl = Label.new()
		_cold_lbl.add_theme_font_size_override("font_size", 12)
		_cold_lbl.add_theme_color_override("font_outline_color", Color.BLACK)
		_cold_lbl.add_theme_constant_override("outline_size", 3)
		bars.add_child(_cold_lbl)

	var hot := HBoxContainer.new()
	hot.anchor_left = 0.5
	hot.anchor_right = 0.5
	hot.anchor_top = 1.0
	hot.anchor_bottom = 1.0
	hot.offset_left = -284
	hot.offset_top = -82
	hot.add_theme_constant_override("separation", 6)
	add_child(hot)
	for i in Items.HOTBAR:
		var p := Panel.new()
		p.custom_minimum_size = Vector2(64, 64)
		var tex := TextureRect.new()
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tex.set_anchors_preset(Control.PRESET_FULL_RECT)
		tex.offset_left = 4
		tex.offset_top = 4
		tex.offset_right = -4
		tex.offset_bottom = -4
		p.add_child(tex)
		var key := Label.new()
		key.text = str(i + 1)
		key.position = Vector2(4, 1)
		key.add_theme_font_size_override("font_size", 12)
		p.add_child(key)
		var n := Label.new()
		n.set_anchors_preset(Control.PRESET_FULL_RECT)
		n.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		n.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
		n.offset_right = -4
		n.add_theme_font_size_override("font_size", 12)
		n.autowrap_mode = TextServer.AUTOWRAP_WORD
		p.add_child(n)
		hot.add_child(p)
		_hot.append({"panel": p, "tex": tex, "n": n})

	_frost = ColorRect.new()
	_frost.color = Color(0.82, 0.92, 1.0, 0.0)
	_frost.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frost.set_anchors_preset(Control.PRESET_FULL_RECT)
	var fm := ShaderMaterial.new()
	var sh := Shader.new()
	sh.code = "shader_type canvas_item;\nvoid fragment() { vec2 d = abs(UV - 0.5) * 2.0; float e = smoothstep(0.55, 1.0, max(d.x, d.y)); COLOR = vec4(COLOR.rgb, COLOR.a * e * 2.5); }"
	fm.shader = sh
	_frost.material = fm
	add_child(_frost)
	_hurt = ColorRect.new()
	_hurt.color = Color(0.7, 0.0, 0.0, 0.0)
	_hurt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hurt.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_hurt)
	_marker = Label.new()
	_marker.text = "✕"
	_marker.add_theme_font_size_override("font_size", 30)
	_marker.add_theme_color_override("font_outline_color", Color.BLACK)
	_marker.add_theme_constant_override("outline_size", 4)
	_marker.set_anchors_preset(Control.PRESET_CENTER)
	_marker.offset_left = -10
	_marker.offset_top = -22
	_marker.modulate.a = 0.0
	add_child(_marker)
	_charge = ProgressBar.new()
	_charge.show_percentage = false
	_charge.set_anchors_preset(Control.PRESET_CENTER)
	_charge.offset_left = -40
	_charge.offset_right = 40
	_charge.offset_top = 14
	_charge.offset_bottom = 20
	_charge.max_value = 1.0
	_charge.visible = false
	add_child(_charge)
	GS.hurt_taken.connect(_on_hurt)
	_breath = ProgressBar.new()
	_breath.show_percentage = false
	_breath.set_anchors_preset(Control.PRESET_CENTER)
	_breath.offset_left = -60
	_breath.offset_right = 60
	_breath.offset_top = 40
	_breath.offset_bottom = 48
	_breath.max_value = 1.0
	_breath.modulate = Color(0.6, 0.85, 1.0)
	_breath.visible = false
	add_child(_breath)
	_banner = Label.new()
	_banner.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_banner.offset_left = -400
	_banner.offset_right = 400
	_banner.offset_top = 90
	_banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_banner.add_theme_font_size_override("font_size", 34)
	_banner.add_theme_color_override("font_outline_color", Color.BLACK)
	_banner.add_theme_constant_override("outline_size", 6)
	_banner.modulate.a = 0.0
	add_child(_banner)
	GS.hit_landed.connect(_on_hit)
	var cross := Label.new()
	cross.text = "·"
	cross.add_theme_font_size_override("font_size", 28)
	cross.set_anchors_preset(Control.PRESET_CENTER)
	cross.offset_left = -4
	cross.offset_top = -20
	add_child(cross)

	_prompt = Label.new()
	_prompt.set_anchors_preset(Control.PRESET_CENTER)
	_prompt.offset_left = -300
	_prompt.offset_right = 300
	_prompt.offset_top = 26
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt.add_theme_font_size_override("font_size", 17)
	_prompt.add_theme_color_override("font_outline_color", Color.BLACK)
	_prompt.add_theme_constant_override("outline_size", 5)
	add_child(_prompt)

	_msgs = VBoxContainer.new()
	_msgs.anchor_left = 0.5
	_msgs.anchor_right = 0.5
	_msgs.anchor_top = 1.0
	_msgs.anchor_bottom = 1.0
	_msgs.offset_left = -300
	_msgs.offset_right = 300
	_msgs.offset_top = -200
	_msgs.offset_bottom = -96
	_msgs.alignment = BoxContainer.ALIGNMENT_END
	add_child(_msgs)
	_card = PanelContainer.new()
	_card.anchor_left = 1.0
	_card.anchor_right = 1.0
	_card.anchor_top = 0.5
	_card.anchor_bottom = 0.5
	_card.offset_left = -400
	_card.offset_right = -20
	_card.offset_top = -40
	_card.modulate.a = 0.0
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	_card.add_child(row)
	_card_icon = TextureRect.new()
	_card_icon.custom_minimum_size = Vector2(72, 72)
	_card_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_card_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	row.add_child(_card_icon)
	var col := VBoxContainer.new()
	col.custom_minimum_size = Vector2(280, 0)
	row.add_child(col)
	var new_l := Label.new()
	new_l.text = "NEW ITEM"
	new_l.add_theme_font_size_override("font_size", 11)
	new_l.add_theme_color_override("font_color", Color(0.95, 0.8, 0.45))
	col.add_child(new_l)
	_card_name = Label.new()
	_card_name.add_theme_font_size_override("font_size", 19)
	col.add_child(_card_name)
	_card_desc = Label.new()
	_card_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_card_desc.add_theme_font_size_override("font_size", 13)
	_card_desc.modulate = Color(1, 1, 1, 0.85)
	col.add_child(_card_desc)
	add_child(_card)
	_fade = ColorRect.new()
	_fade.color = Color(0, 0, 0, 0)
	_fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_fade)
	GS.discovered.connect(_on_discovered)
	GS.message.connect(_on_message)
	GS.changed.connect(_refresh_hotbar)
	_refresh_hotbar()


func _bar(parent: Control, key: String, col: Color) -> void:
	var row := HBoxContainer.new()
	var l := Label.new()
	l.text = key.capitalize() if key != "thirst" else "Water"
	l.custom_minimum_size = Vector2(70, 0)
	l.add_theme_font_size_override("font_size", 13)
	row.add_child(l)
	var b := ProgressBar.new()
	b.custom_minimum_size = Vector2(160, 16)
	b.show_percentage = false
	b.max_value = 100
	var fill := StyleBoxFlat.new()
	fill.bg_color = col
	b.add_theme_stylebox_override("fill", fill)
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0, 0, 0, 0.45)
	b.add_theme_stylebox_override("background", bg)
	row.add_child(b)
	parent.add_child(row)
	_bars[key] = b


func _process(_delta: float) -> void:
	_bars.health.value = GS.health
	_bars.stamina.value = GS.stamina
	_bars.thirst.value = GS.thirst
	if _bars.has("body heat"):
		_bars["body heat"].value = GS.body_heat
		var st := GS.cold_state
		_cold_lbl.text = "%s · warmth %d (clothes %d) vs cold %d" % [st.capitalize(), int(round(GS.warmth_now)), int(GS.clothing_warmth()), int(GS.region_cold)] + (" · wet %ds" % int(GS.wet_t) if GS.wet_t > 0.0 else "") + (" · fire" if GS.by_fire else "")
		_cold_lbl.modulate = Color(1, 1, 1) if st == "fine" else (Color(0.7, 0.85, 1.0) if st in ["chilled", "cold"] else Color(1, 0.5, 0.45))
		# Frost at the screen edges: faint when Chilled, heavy when Freezing.
		_frost.color.a = {"fine": 0.0, "chilled": 0.08, "cold": 0.16, "freezing": 0.28, "hypothermia": 0.36}.get(st, 0.0)
	_prompt.text = actions.prompt if actions and not GS.ui_open else ""
	visible = not GS.ui_open   # the inventory screen has its own hotbar row
	for i in _hot.size():
		(_hot[i].panel as Panel).modulate = Color(1.0, 0.9, 0.55) if i == GS.active else Color(1, 1, 1, 0.8)


func _refresh_hotbar() -> void:
	for i in _hot.size():
		var s: Dictionary = GS.slots[i]
		var h: Dictionary = _hot[i]
		if s.is_empty():
			h.tex.texture = null
			h.n.text = ""
			continue
		var tex := Icons.icon(s.id)
		h.tex.texture = tex
		var txt := ""
		if Items.get_item(s.id).get("type") == "water":
			txt = "%d" % int(s.get("charges", 0))
		elif int(s.n) > 1:
			txt = "x%d" % s.n
		if not tex:
			txt = Items.item_name(s.id) + ("\n" + txt if txt != "" else "")
		h.n.text = txt


## The first time you pick something up: a card with its picture, name and what it's for.
func _on_discovered(id: String) -> void:
	var it := Items.get_item(id)
	_card_icon.texture = Icons.icon(id)
	_card_name.text = String(it.get("name", id))
	_card_desc.text = String(it.get("desc", ""))
	if _card_tw:
		_card_tw.kill()
	_card_tw = create_tween()
	_card_tw.tween_property(_card, "modulate:a", 1.0, 0.25)
	_card_tw.tween_interval(5.5)
	_card_tw.tween_property(_card, "modulate:a", 0.0, 0.8)


## Sleeping: fade to black and back.
func sleep_fade() -> void:
	var tw := create_tween()
	tw.tween_property(_fade, "color:a", 1.0, 0.8)
	tw.tween_interval(1.2)
	tw.tween_property(_fade, "color:a", 0.0, 1.2)


## Red flash at the edges when you're hurt (Driftwright's hurt_flash).
func _on_hurt(n: float) -> void:
	if _hurt_tw:
		_hurt_tw.kill()
	_hurt.color.a = clampf(0.18 + n / 60.0, 0.2, 0.55)
	_hurt_tw = create_tween()
	_hurt_tw.tween_property(_hurt, "color:a", 0.0, 0.5)


## The hit marker: a white cross on the crosshair, red for a kill.
func _on_hit(kill: bool) -> void:
	if _hit_tw:
		_hit_tw.kill()
	_marker.add_theme_color_override("font_color", Color(1, 0.25, 0.2) if kill else Color(1, 1, 1))
	_marker.modulate.a = 1.0
	_marker.scale = Vector2.ONE * (1.4 if kill else 1.0)
	_hit_tw = create_tween()
	_hit_tw.tween_interval(0.12)
	_hit_tw.tween_property(_marker, "modulate:a", 0.0, 0.25)


## Breath under water (0..1); hidden when full.
func show_breath(k: float) -> void:
	_breath.visible = k < 0.999
	_breath.value = k


## A region threshold: its name across the top for a few seconds (Map v3: the act and danger under it).
func region_banner(r: Dictionary) -> void:
	if _banner_tw:
		_banner_tw.kill()
	var sub := ""
	if int(r.get("act", 0)) > 0:
		sub = "\nAct %d · danger %d" % [int(r.act), int(r.get("danger", 0))]
	var flakes := int(float(r.get("cold", 0.0)) / float(GS.COLD.get("banner", {}).get("snowflake_per_cold", 12)))
	if GS.COLD_ON:
		sub += ("\n" if sub == "" else "  ") + ("❄".repeat(clampi(flakes, 0, 5)) if flakes > 0 else "mild")
	_banner.text = String(r.get("name", "")) + sub
	_banner.modulate.a = 0.0
	_banner_tw = create_tween()
	_banner_tw.tween_property(_banner, "modulate:a", 1.0, 0.6)
	_banner_tw.tween_interval(2.8)
	_banner_tw.tween_property(_banner, "modulate:a", 0.0, 1.2)


## "Cold here: 35 · Your warmth: 28" the first time a region is colder than you're dressed for (5 s).
func cold_warning(cold: float, warmth: float) -> void:
	GS.say("Cold here: %d · Your warmth: %d" % [int(cold), int(warmth)], Color(0.7, 0.85, 1.0))


## The spear charge (0..1), or -1 to hide it.
func show_charge(k: float) -> void:
	_charge.visible = k >= 0.0
	if k >= 0.0:
		_charge.value = k


func _on_message(text: String, col: Color) -> void:
	# "In hand: X" replaces the last one instead of stacking (Joe).
	if text.begins_with("In hand:"):
		for c in _msgs.get_children():
			if c.has_meta("in_hand"):
				c.free()
	var l := Label.new()
	if text.begins_with("In hand:"):
		l.set_meta("in_hand", true)
	l.text = text
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	l.add_theme_constant_override("outline_size", 4)
	_msgs.add_child(l)
	# Driftwright's log: never more than 5 lines (the oldest goes), each 8 s then a 1.2 s fade. Repeats of
	# the same line replace it.
	for c in _msgs.get_children():
		if c != l and c is Label and (c as Label).text == text:
			c.free()
	while _msgs.get_child_count() > 5:
		_msgs.get_child(0).free()
	var tw := create_tween()
	tw.tween_interval(8.0 if not text.begins_with("In hand:") else 3.0)
	tw.tween_property(l, "modulate:a", 0.0, 1.2)
	tw.tween_callback(l.queue_free)

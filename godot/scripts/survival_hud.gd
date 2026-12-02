class_name SurvivalHUD
extends Control
## The survival overlay: health, stamina and water bars (warmth only once the cold is switched on),
## the hotbar along the bottom, a crosshair, the look prompt, and short messages.

var actions: PlayerActions
var _meters := {}
var _stam: ColorRect
var _compass: Control
var _sundial: Control
var _gnomon: TextureRect
var _plaque: Control
var _plaque_icon: TextureRect
var _plaque_text: Label
var _plaque_tw: Tween
var _food: Array = []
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

	# --- Lower left: the meters (art's kit). Health, hydration, the food-buff slots (in place of a hunger
	# meter, systems design's camp-and-food), warmth (body heat). Each hides while full.
	var mcol := VBoxContainer.new()
	mcol.anchor_top = 1.0
	mcol.anchor_bottom = 1.0
	mcol.offset_left = 18
	mcol.offset_top = -300
	mcol.offset_bottom = -18
	mcol.alignment = BoxContainer.ALIGNMENT_END
	mcol.add_theme_constant_override("separation", 2)
	mcol.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(mcol)
	for m in [["health", UIKit.C_HEALTH], ["hydration", UIKit.C_WATER], ["warmth", UIKit.C_WARM]]:
		var mt := UIKit.meter(m[0], m[1], 230.0)
		mcol.add_child(mt)
		_meters[m[0]] = mt
		if m[0] == "hydration":
			mcol.add_child(_food_row())
	_cold_lbl = UIKit.label("", 12, UIKit.CREAM, true)
	mcol.add_child(_cold_lbl)
	# Stamina: a slim line under the crosshair, only while it's spent (the kit has no stamina meter).
	_stam = ColorRect.new()
	_stam.set_anchors_preset(Control.PRESET_CENTER)
	_stam.offset_top = 52
	_stam.offset_bottom = 55
	_stam.color = Color(0.95, 0.9, 0.75, 0.7)
	_stam.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_stam)

	# --- Top: the compass heading strip. Upper right: the stone sundial.
	_compass = CompassStrip.new()
	_compass.anchor_left = 0.5
	_compass.anchor_right = 0.5
	_compass.offset_left = -260
	_compass.offset_right = 260
	_compass.offset_top = 10
	_compass.offset_bottom = 10 + 52
	add_child(_compass)
	_sundial = Control.new()
	_sundial.anchor_left = 1.0
	_sundial.anchor_right = 1.0
	_sundial.offset_left = -128
	_sundial.offset_top = 10
	_sundial.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_sundial)
	var disc := UIKit.image("hud/sundial_disc.png", Vector2(108, 115))
	_sundial.add_child(disc)
	_gnomon = UIKit.image("hud/sundial_gnomon.png", Vector2(44, 47))
	# Its pivot is the brass hub at the lower-left end, set on the disc's centre.
	_gnomon.pivot_offset = Vector2(44 * 0.145, 47 * 0.73)
	_gnomon.position = Vector2(54, 58) - _gnomon.pivot_offset
	_sundial.add_child(_gnomon)

	# --- Bottom centre: the hotbar (8 for now), kit niches; the selected one glows.
	var hot := HBoxContainer.new()
	hot.anchor_left = 0.5
	hot.anchor_right = 0.5
	hot.anchor_top = 1.0
	hot.anchor_bottom = 1.0
	hot.offset_left = -Items.HOTBAR * 34
	hot.offset_top = -78
	hot.add_theme_constant_override("separation", 2)
	hot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(hot)
	for i in Items.HOTBAR:
		var p := Control.new()
		p.custom_minimum_size = Vector2(66, 66)
		p.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var bg := UIKit.image("hud/hotbar_slot.png", Vector2(66, 66))
		p.add_child(bg)
		var full := UIKit.image("frames/item_niche.png", Vector2(66, 66))   # dark inside, so the item reads
		full.visible = false
		p.add_child(full)
		var sel := UIKit.image("hud/hotbar_slot_selected.png", Vector2(78, 78))
		sel.position = Vector2(-6, -6)
		sel.visible = false
		p.add_child(sel)
		var tex := TextureRect.new()
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tex.position = Vector2(6, 6)
		tex.size = Vector2(54, 54)
		tex.mouse_filter = Control.MOUSE_FILTER_IGNORE
		p.add_child(tex)
		var key := UIKit.label(str(i + 1), 11, UIKit.CREAM, true)
		key.position = Vector2(8, 4)
		p.add_child(key)
		var n := UIKit.label("", 12, UIKit.CREAM, true)
		n.position = Vector2(4, 8)
		n.size = Vector2(56, 52)
		n.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		n.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
		n.autowrap_mode = TextServer.AUTOWRAP_WORD
		p.add_child(n)
		hot.add_child(p)
		_hot.append({"panel": p, "tex": tex, "n": n, "sel": sel, "bg": bg, "full": full})

	# --- Lower right: the pickup plaque, fading out.
	_plaque = Control.new()
	_plaque.anchor_left = 1.0
	_plaque.anchor_right = 1.0
	_plaque.anchor_top = 1.0
	_plaque.anchor_bottom = 1.0
	_plaque.offset_left = -330
	_plaque.offset_top = -100
	_plaque.modulate.a = 0.0
	_plaque.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_plaque)
	var pl := UIKit.nine("hud/pickup_plaque.png")
	pl.size = Vector2(470, 122)
	pl.scale = Vector2.ONE * 0.66
	_plaque.add_child(pl)
	_plaque_icon = UIKit.image("", Vector2(52, 52))
	_plaque_icon.position = Vector2(26, 14)
	_plaque.add_child(_plaque_icon)
	_plaque_text = UIKit.label("", 15)
	_plaque_text.position = Vector2(86, 28)
	_plaque_text.size = Vector2(210, 24)
	_plaque.add_child(_plaque_text)
	GS.item_picked.connect(_on_picked)

	# Frost (art's kit): the overlay creeps in from the corners by the reach map as the cold state rises. Drawn
	# above the world, under the HUD.
	_frost = ColorRect.new()
	_frost.color = Color(1, 1, 1, 0.0)
	_frost.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frost.set_anchors_preset(Control.PRESET_FULL_RECT)
	var fm := ShaderMaterial.new()
	var sh := Shader.new()
	sh.code = "shader_type canvas_item;\nuniform sampler2D frost;\nuniform sampler2D reach;\nuniform float cold = 0.0;\nvoid fragment() { vec4 f = texture(frost, UV); float r = texture(reach, UV).r; float a = f.a * smoothstep(1.0 - cold - 0.04, 1.0 - cold + 0.04, r); COLOR = vec4(f.rgb, a); }"
	fm.shader = sh
	fm.set_shader_parameter("frost", UIKit.tex("hud/frost_overlay.png"))
	fm.set_shader_parameter("reach", UIKit.tex("hud/frost_reach.png"))
	_frost.material = fm
	add_child(_frost)
	move_child(_frost, 0)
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
	_card.offset_top = -70
	_card.modulate.a = 0.0
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card.add_theme_stylebox_override("panel", UIKit.box("frames/panel_frame.png", 0.4))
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
	var new_l := UIKit.label("NEW ITEM", 11, UIKit.OCHRE)
	col.add_child(new_l)
	_card_name = UIKit.label("", 20)
	col.add_child(_card_name)
	_card_desc = UIKit.label("", 14, Color(UIKit.INK, 0.9))
	_card_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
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


func _process(_delta: float) -> void:
	_meter_set("health", GS.health / GS.MAX_HEALTH)
	_meter_set("hydration", GS.thirst / GS.MAX_THIRST)
	_meter_set("warmth", GS.body_heat / 100.0)
	var sm := GS.max_stamina()
	_stam.visible = GS.stamina < sm - 0.5
	_stam.offset_left = -60.0 * GS.stamina / GS.MAX_STAMINA
	_stam.offset_right = 60.0 * GS.stamina / GS.MAX_STAMINA
	var st := GS.cold_state
	_cold_lbl.visible = GS.COLD_ON and (st != "fine" or GS.wet_t > 0.0)
	_cold_lbl.text = "%s · warmth %d (clothes %d) vs cold %d" % [st.capitalize(), int(round(GS.warmth_now)), int(GS.clothing_warmth()), int(GS.region_cold)] + (" · wet %ds" % int(GS.wet_t) if GS.wet_t > 0.0 else "") + (" · fire" if GS.by_fire else "")
	(_frost.material as ShaderMaterial).set_shader_parameter("cold", {"fine": 0.0, "chilled": 0.1, "cold": 0.3, "freezing": 0.6, "hypothermia": 0.9}.get(st, 0.0))
	_prompt.text = actions.prompt if actions and not GS.ui_open else ""
	visible = not GS.ui_open   # the inventory screen has its own meters and hotbar
	for i in _hot.size():
		(_hot[i].sel as Control).visible = i == GS.active
	# Compass: the way the camera faces (Godot -Z is map north).
	if actions and actions.player:
		var f := -actions.player.camera.global_transform.basis.z
		_compass.set("heading", rad_to_deg(atan2(f.x, -f.z)))
	# Sundial: there's no day and night yet, so the sun stands at the game's light, mid-afternoon (15:00).
	_gnomon.rotation = deg_to_rad((15.0 - 12.0) / 12.0 * 180.0 - 45.0)


## A meter hides while full (the doc's option) and shows when it drops.
func _meter_set(key: String, k: float) -> void:
	var m: Control = _meters[key]
	UIKit.set_meter(m, k)
	m.visible = k < 0.995


## The three food-buff slots (camp-and-food: Enshrouded-style buffs) in place of the hunger meter. Empty until
## the cooking and food system lands.
func _food_row() -> Control:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 4)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var icon := UIKit.image("icons/meter_nourishment.png", Vector2(40, 32))
	row.add_child(icon)
	for i in 3:
		var n := UIKit.image("frames/item_niche.png", Vector2(34, 34))
		n.modulate = Color(1, 1, 1, 0.8)
		row.add_child(n)
		_food.append(n)
	return row


## The pickup plaque: what you picked up, fading out after a moment.
func _on_picked(id: String, n: int) -> void:
	_plaque_icon.texture = UIKit.item_icon(id)
	_plaque_text.text = "%s%s" % [Items.item_name(id), "  ×%d" % n if n > 1 else ""]
	if _plaque_tw:
		_plaque_tw.kill()
	_plaque.modulate.a = 1.0
	_plaque_tw = create_tween()
	_plaque_tw.tween_interval(2.5)
	_plaque_tw.tween_property(_plaque, "modulate:a", 0.0, 1.0)


func _refresh_hotbar() -> void:
	for i in _hot.size():
		var s: Dictionary = GS.slots[i]
		var h: Dictionary = _hot[i]
		h.bg.visible = s.is_empty()
		h.full.visible = not s.is_empty()
		if s.is_empty():
			h.tex.texture = null
			h.n.text = ""
			continue
		var tex := UIKit.item_icon(s.id)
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
	_card_icon.texture = UIKit.item_icon(id)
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

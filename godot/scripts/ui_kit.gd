class_name UIKit
extends RefCounted
## Art's cut UI kit (art/ui/kit, compressed into assets/ui/kit): the records of a lost civilisation, weathered
## cream limestone (Project doc seven-sages-ui-direction.md). Helpers to build pieces from it; all lettering is
## drawn here, none is baked into the art.
##
## Colour rules: frames faded; gold only on crests and trim; strong pigment only on information (health red
## ochre, nourishment gold, hydration lapis, warmth carnelian); blue glow only on active things.

const DIR := "res://assets/ui/kit/"
const INK := Color("#3B2A1A")          # carved lettering, warm dark brown
const CREAM := Color("#F3E6CC")        # lettering on red ochre
const GLOW := Color("#4FA3FF")         # active things only
const OCHRE := Color("#A8342A")
const C_HEALTH := Color("#A8342A")
const C_FOOD := Color("#C8962E")
const C_WATER := Color("#2A4FA8")
const C_WARM := Color("#D2622A")

static var _json := {}
static var _tex := {}
static var _font: Font


static func spec() -> Dictionary:
	if _json.is_empty():
		var p := DIR + "ui_kit.json"
		if FileAccess.file_exists(p):
			_json = JSON.parse_string(FileAccess.get_file_as_string(p))
	return _json


static func tex(rel: String) -> Texture2D:
	if not _tex.has(rel):
		var p := DIR + rel
		_tex[rel] = load(p) if ResourceLoader.exists(p) else null
	return _tex[rel]


## A carved-looking serif from the system (the kit suggests one); Godot's default if none is found.
static func font() -> Font:
	if not _font:
		var f := SystemFont.new()
		f.font_names = PackedStringArray(["Cinzel", "Trajan Pro", "Cormorant Garamond", "Palatino Linotype", "Book Antiqua", "Georgia", "DejaVu Serif", "Liberation Serif", "serif"])
		f.font_weight = 600
		_font = f
	return _font


## A 9-slice piece with the kit's margins, scaled by `s` (the margins scale with it).
static func nine(rel: String, s := 1.0) -> NinePatchRect:
	var n := NinePatchRect.new()
	n.texture = tex(rel)
	var m: Array = spec().get("nine_slice", {}).get(rel, {}).get("margin_px", [24, 24, 24, 24])
	n.patch_margin_left = int(m[0])
	n.patch_margin_top = int(m[1])
	n.patch_margin_right = int(m[2])
	n.patch_margin_bottom = int(m[3])
	n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if s != 1.0:
		# NinePatchRect draws margins at texture size; scale the node instead and size it in unscaled units.
		n.scale = Vector2.ONE * s
	return n


static func image(rel: String, size: Vector2) -> TextureRect:
	var t := TextureRect.new()
	t.texture = tex(rel)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.custom_minimum_size = size
	t.size = size
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return t


static func label(text: String, sz := 16, col := INK, outline := false) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", font())
	l.add_theme_font_size_override("font_size", sz)
	l.add_theme_color_override("font_color", col)
	if outline:
		l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
		l.add_theme_constant_override("outline_size", 4)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


## Art's realistic item icon where there is one (icons/items/), else the build's rendered icon.
const ICON_FOR := {"wooden_spear": "pike", "throwing_spear": "throwing_spear", "hafted_hammerstone": "hafted_hammerstone",
	"hammerstone": "hammerstone", "digging_stick": "digging_stick", "torch": "torch", "gourd_carrier": "gourd_carrier",
	"gourd": "gourd", "fire_pit": "fire_pit", "fibre_tent": "tent", "reed_bedroll": "bedroll", "fibre_sandals": "sandals",
	"cordage": "cordage", "fire_starter": "hand_drill", "chert": "chert_nodule", "meat": "venison_haunch_cooked"}


static func item_icon(id: String) -> Texture2D:
	if ICON_FOR.has(id):
		var t := tex("icons/items/%s.png" % ICON_FOR[id])
		if t:
			return t
	return Icons.icon(id)


## A meter: the medallion with its painted icon and the segmented channel. Call set_meter(node, 0..1).
static func meter(key: String, colour: Color, w := 260.0) -> Control:
	var root := Control.new()
	var s := w / 636.0
	root.custom_minimum_size = Vector2(w, 157.0 * s)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var ch := image("hud/meter_channel.png", Vector2(636, 157) * s)
	root.add_child(ch)
	var icon := image("icons/meter_%s.png" % key, Vector2(100, 100) * s)
	icon.position = Vector2(78 - 50, 78 - 50) * s
	root.add_child(icon)
	var segs := []
	var fa: Dictionary = spec().get("meters", {}).get("fill_area_px", {"x": [160, 622], "y": [52, 106], "segments": 10})
	var n := int(fa.get("segments", 10))
	var x0 := float(fa.x[0])
	var x1 := float(fa.x[1])
	var sw := (x1 - x0) / n
	for i in n:
		var seg := ColorRect.new()
		seg.color = colour
		seg.position = Vector2(x0 + i * sw + 3, float(fa.y[0]) + 4) * s
		seg.size = Vector2(sw - 6, float(fa.y[1]) - float(fa.y[0]) - 8) * s
		seg.mouse_filter = Control.MOUSE_FILTER_IGNORE
		root.add_child(seg)
		segs.append(seg)
	root.set_meta("segs", segs)
	root.set_meta("colour", colour)
	return root


static func set_meter(m: Control, k: float) -> void:
	var segs: Array = m.get_meta("segs")
	var col: Color = m.get_meta("colour")
	var n := segs.size()
	for i in n:
		var f := clampf(k * n - i, 0.0, 1.0)
		(segs[i] as ColorRect).color = Color(col, 0.15 + 0.85 * f) if f > 0.0 else Color(0.2, 0.15, 0.1, 0.25)


## A kit frame as a 9-slice StyleBox (for buttons and slots). StyleBoxTexture draws its margins at texture size,
## so for small controls the texture is shrunk by `s` first (margins with it). Cached per (piece, scale).
static var _scaled := {}


static func box(rel: String, s := 0.5) -> StyleBoxTexture:
	var key := "%s@%.3f" % [rel, s]
	if not _scaled.has(key):
		var t := tex(rel)
		if t and s < 0.999:
			var img := t.get_image()
			if img.is_compressed():
				img.decompress()
			img.resize(maxi(1, int(img.get_width() * s)), maxi(1, int(img.get_height() * s)), Image.INTERPOLATE_LANCZOS)
			t = ImageTexture.create_from_image(img)
		_scaled[key] = t
	var b := StyleBoxTexture.new()
	b.texture = _scaled[key]
	var m: Array = spec().get("nine_slice", {}).get(rel, {}).get("margin_px", [24, 24, 24, 24])
	b.texture_margin_left = m[0] * s
	b.texture_margin_top = m[1] * s
	b.texture_margin_right = m[2] * s
	b.texture_margin_bottom = m[3] * s
	b.content_margin_left = m[0] * s
	b.content_margin_right = m[2] * s
	b.content_margin_top = m[1] * s * 0.5
	b.content_margin_bottom = m[3] * s * 0.5
	return b


## A kit button: faded limestone, red ochre with cream lettering when selected.
static func button(text: String, sz := 18, s := 0.45) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_override("font", font())
	b.add_theme_font_size_override("font_size", sz)
	b.add_theme_stylebox_override("normal", box("frames/button.png", s))
	b.add_theme_stylebox_override("hover", box("frames/button_selected.png", s))
	b.add_theme_stylebox_override("pressed", box("frames/button_selected.png", s))
	b.add_theme_stylebox_override("disabled", box("frames/button_disabled.png", s))
	b.add_theme_color_override("font_color", INK)
	b.add_theme_color_override("font_hover_color", CREAM)
	b.add_theme_color_override("font_pressed_color", CREAM)
	b.add_theme_color_override("font_disabled_color", Color(INK, 0.45))
	return b


## Rough weights (kg) until systems design sets them: by item, else by kind.
const WEIGHT := {"wooden_spear": 1.6, "throwing_spear": 0.8, "hafted_hammerstone": 1.2, "hammerstone": 0.7, "fibre_tent": 6.0,
	"reed_bedroll": 2.5, "fire_pit": 8.0, "stone": 0.6, "chert": 0.4, "soft_iron": 0.8, "clay": 1.0, "gourd_carrier": 0.6}
const WEIGHT_BY_TYPE := {"tool": 0.6, "weapon": 1.2, "light": 0.4, "water": 0.6, "wear": 0.8, "camp": 3.0, "res": 0.2}
const CARRY_KG := 40.0          # placeholder until systems design sets carry limits


static func weight(id: String) -> float:
	var it := Items.get_item(id)
	return float(it.get("weight", WEIGHT.get(id, WEIGHT_BY_TYPE.get(it.get("type", "res"), 0.3))))


static func carried_kg() -> float:
	var t := 0.0
	for s in GS.slots:
		if not s.is_empty():
			t += weight(s.id) * int(s.n)
	for k in GS.equip:
		if String(GS.equip[k]) != "":
			t += weight(GS.equip[k])
	return t

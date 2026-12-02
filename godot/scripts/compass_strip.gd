class_name CompassStrip
extends Control
## The compass heading strip (art's kit, 9-slice): carved N/E/S/W letters and ticks that scroll with the
## heading, and a blue-glow north marker. Drawn here; no lettering in the art.

var heading := 0.0          # degrees, 0 = map north, clockwise
var _strip: NinePatchRect
var _north: TextureRect
const SPAN := 140.0         # degrees shown across the strip


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_strip = UIKit.nine("hud/compass_strip.png")
	_strip.show_behind_parent = true   # under the letters this node draws
	add_child(_strip)
	_north = UIKit.image("hud/compass_north_marker.png", Vector2(22, 20))
	_north.modulate = Color(UIKit.GLOW, 1.0)
	add_child(_north)
	resized.connect(_fit)
	_fit()


func _fit() -> void:
	# The kit's strip is 102 px tall; draw it at half scale.
	_strip.scale = Vector2.ONE * 0.5
	_strip.size = size * 2.0


func _process(_d: float) -> void:
	queue_redraw()


func _draw() -> void:
	var f := UIKit.font()
	var w := size.x - 50.0
	var x0 := 25.0
	var cy := size.y * 0.5
	var north_x := -1.0
	for deg in range(0, 360, 45):
		var d := wrapf(float(deg) - heading, -180.0, 180.0)
		if absf(d) > SPAN * 0.5:
			continue
		var x := x0 + (d / SPAN + 0.5) * w
		if deg % 90 == 0:
			var t: String = ["N", "E", "S", "W"][deg / 90]
			var col := UIKit.GLOW if deg == 0 else UIKit.INK
			var w2 := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x
			draw_string(f, Vector2(x - w2 * 0.5, cy + 8), t, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, col)
			if deg == 0:
				north_x = x
		elif deg % 45 == 0:
			draw_line(Vector2(x, cy - 7), Vector2(x, cy + 7), Color(UIKit.INK, 0.7), 2.0)
	_north.visible = north_x >= 0.0
	if _north.visible:
		_north.position = Vector2(north_x - 11, -6)
	# The heading under the centre notch.
	draw_line(Vector2(size.x * 0.5, size.y - 8), Vector2(size.x * 0.5, size.y - 2), Color(UIKit.INK, 0.9), 2.0)

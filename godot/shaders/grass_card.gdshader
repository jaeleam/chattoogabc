shader_type spatial;
// Alpha-cut grass and sedge card with a gentle wind sway (more at the tip).
render_mode cull_disabled, depth_draw_opaque;
// All card faces lit as if facing up, so crossed quads don't show a light/dark stripe where they meet.

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform float alpha_cut = 0.45;
uniform float sway = 0.06;
uniform float speed = 1.3;
uniform vec3 tint : source_color = vec3(0.66, 0.64, 0.54);

void vertex() {
	float tip = 1.0 - UV.y;
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float t = TIME * speed + wp.x * 0.21 + wp.z * 0.17;
	VERTEX.x += sin(t) * sway * tip * tip;
	VERTEX.z += cos(t * 0.8) * sway * 0.6 * tip * tip;
}

void fragment() {
	vec4 c = texture(albedo_tex, UV);
	c.a *= step(UV.y, 0.97);   // art note: drop the faint grey line along the card's bottom edge
	ALBEDO = c.rgb * tint * mix(0.75, 1.0, 1.0 - UV.y);
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = alpha_cut;
	ROUGHNESS = 0.9;
	SPECULAR = 0.2;
	BACKLIGHT = vec3(0.25);
	NORMAL = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	ALPHA_ANTIALIASING_EDGE = 0.3;
}

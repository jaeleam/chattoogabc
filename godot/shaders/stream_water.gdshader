shader_type spatial;
// Flowing stream water (map-data's suggestion): ripples that scroll downstream, a see-through
// middle that shows the bed, and a shallow pale fade toward the banks.
// UV.x runs across the stream (0 to 1, bank to bank), UV.y runs downstream in metres.
render_mode cull_disabled, depth_draw_always, specular_schlick_ggx;

uniform vec3 deep_color : source_color = vec3(0.16, 0.26, 0.28);
uniform vec3 shallow_color : source_color = vec3(0.42, 0.48, 0.42);
uniform float speed = 0.6;
uniform float clarity = 0.55;

float h(vec2 p) {
	return sin(p.x * 1.7 + p.y * 0.9) * 0.5 + sin(p.x * -2.3 + p.y * 2.1) * 0.3 + sin(p.x * 4.1 - p.y * 3.3) * 0.2;
}

void fragment() {
	vec2 p = vec2(UV.x * 6.0, UV.y * 1.3 - TIME * speed * 1.3);
	float e = 0.05;
	float c = h(p);
	vec3 n = normalize(vec3((h(p + vec2(e, 0.0)) - c) / e, 6.0, (h(p + vec2(0.0, e)) - c) / e));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float edge = 1.0 - abs(UV.x * 2.0 - 1.0);            // 0 at the banks, 1 mid-stream
	ALBEDO = mix(shallow_color, deep_color, smoothstep(0.0, 0.7, edge));
	ROUGHNESS = 0.06;
	SPECULAR = 0.6;
	ALPHA = mix(0.15, 1.0 - clarity, smoothstep(0.0, 0.5, edge));
}

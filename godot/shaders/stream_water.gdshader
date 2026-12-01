shader_type spatial;
// Flowing stream water (map-data's suggestion): ripples that scroll downstream, a see-through
// middle that shows the bed, and a shallow pale fade toward the banks.
// UV.x runs across the stream (0 to 1, bank to bank), UV.y runs downstream in metres.
render_mode cull_disabled, depth_draw_always, specular_schlick_ggx;

uniform vec3 deep_color : source_color = vec3(0.16, 0.26, 0.28);
uniform vec3 shallow_color : source_color = vec3(0.42, 0.48, 0.42);
uniform float speed = 0.6;
uniform float clarity = 0.55;

// Soft value noise instead of crossed sine waves (Joe saw a zigzag pattern on the water).
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
float h(vec2 p) {
	return vnoise(p) * 0.6 + vnoise(p * 2.3 + 7.1) * 0.3 + vnoise(p * 5.1 + 3.7) * 0.1;
}

void fragment() {
	vec2 p = vec2(UV.x * 2.0, UV.y * 0.8 - TIME * speed * 0.8);
	float e = 0.05;
	float c = h(p);
	vec3 n = normalize(vec3((h(p + vec2(e, 0.0)) - c) / e, 10.0, (h(p + vec2(0.0, e)) - c) / e));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float edge = 1.0 - abs(UV.x * 2.0 - 1.0);            // 0 at the banks, 1 mid-stream
	ALBEDO = mix(shallow_color, deep_color, smoothstep(0.0, 0.7, edge));
	ROUGHNESS = 0.06;
	SPECULAR = 0.6;
	ALPHA = mix(0.15, 1.0 - clarity, smoothstep(0.0, 0.5, edge));
}

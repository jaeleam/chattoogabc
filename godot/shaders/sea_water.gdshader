shader_type spatial;
// Map v3's sea at Y 0: slow swell in the normals, gentle waves that run up the beach as a pulsing foam band,
// clear shallows that show the sand, deeper blue-green offshore. The shore is found from the depth buffer.
render_mode cull_disabled, depth_draw_always, specular_schlick_ggx;

uniform vec3 deep_color : source_color = vec3(0.10, 0.24, 0.30);
uniform vec3 shallow_color : source_color = vec3(0.30, 0.50, 0.48);
uniform vec3 foam_color : source_color = vec3(0.90, 0.92, 0.88);
uniform float swell_speed = 0.25;
uniform float wave_period_s = 7.0;   // a wave reaches the beach every few seconds
uniform float foam_depth_m = 0.9;    // the foam band runs over water shallower than this
uniform sampler2D depth_map : filter_linear, repeat_disable;
uniform vec4 depth_rect = vec4(0.0, 0.0, 8000.0, 10000.0);   // x, z, width, depth of the map in metres

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
float swell(vec2 p, float t) {
	return vnoise(p * 0.08 + vec2(t * 0.3, t * 0.12)) * 0.55 + vnoise(p * 0.23 - vec2(t * 0.2, t * 0.4)) * 0.3
		+ vnoise(p * 0.9 + vec2(t, -t * 0.7)) * 0.15;
}

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float t = TIME * swell_speed;
	vec2 p = world_pos.xz;
	// Far away the fine ripples only shimmer (aliasing): flatten them out with distance.
	float far = smoothstep(120.0, 900.0, length(CAMERA_POSITION_WORLD - world_pos));
	float e = 0.6;
	float c = swell(p, t);
	float k = 1.6 * (1.0 - far * 0.85);
	vec3 n = normalize(vec3((swell(p + vec2(e, 0.0), t) - c) / e * k, 1.0, (swell(p + vec2(0.0, e), t) - c) / e * k));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);

	// Water depth here: the baked map inside the map's frame, open deep water outside it.
	vec2 uv = (p - depth_rect.xy) / depth_rect.zw;
	float depth = 4.0;
	if (uv.x >= 0.0 && uv.y >= 0.0 && uv.x <= 1.0 && uv.y <= 1.0) {
		depth = texture(depth_map, uv).r * 255.0 / 64.0;
	}

	// Waves running in: a band of foam that climbs toward the waterline and fades, once per wave period.
	float phase = fract(TIME / wave_period_s + vnoise(p * 0.01) * 0.6);
	float band = 1.0 - smoothstep(0.0, 0.18, abs(depth / foam_depth_m - (1.0 - phase)));
	float lace = mix(smoothstep(0.45, 0.75, vnoise(p * 1.7 + vec2(TIME * 0.3, 0.0))), 0.5, far);
	float foam = clamp(band * lace * (1.0 - phase * 0.6) + (1.0 - smoothstep(0.0, 0.12, depth)) * 0.6, 0.0, 1.0);

	vec3 water = mix(shallow_color, deep_color, smoothstep(0.2, 4.0, depth));
	ALBEDO = mix(water, foam_color, foam);
	ROUGHNESS = mix(0.05, 0.6, foam);
	SPECULAR = 0.55;
	ALPHA = clamp(mix(0.35, 0.92, smoothstep(0.0, 3.0, depth)) + foam * 0.5, 0.0, 1.0);
}

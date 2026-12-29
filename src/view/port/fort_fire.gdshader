shader_type canvas_item;

// The fire in a fallen fort of "Grafikk: ny" (HarborPart.fire), in the place of HFANIM's: three flames, a large one
// between two small, and a little smoke over them. The box is in the original's pixels.
uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
uniform vec2 box = vec2(70.0, 62.0);
// Each flame's foot on the box, how wide and how high it burns at its highest.
uniform vec4 flames[3];
// How high the fire burns now, 0 to 1 (HFANIM's course).
uniform float height = 1.0;

const vec3 EMBER = vec3(0.66, 0.20, 0.05);
const vec3 FLAME = vec3(0.96, 0.52, 0.12);
const vec3 CORE = vec3(1.0, 0.86, 0.46);

float flame(vec2 at, vec4 f, float seed) {
	float high = f.w * mix(0.35, 1.0, height);
	float up = (f.y - at.y) / high;
	if (up < -0.08 || up > 1.3) {
		return 0.0;
	}
	// The tongues lean and part as they rise.
	float lean = texture(noise, vec2(seed, up * 0.16 - TIME * 0.55)).r - 0.5;
	float torn = texture(noise, vec2((at.x - f.x) / f.z * 0.30 + seed * 1.7, up * 0.30 - TIME * 0.80)).r - 0.5;
	float side = abs((at.x - f.x) / f.z + lean * 1.5 * max(up, 0.0));
	float body = 1.0 - side * 2.0 / max(1.0 - 0.62 * up, 0.12);
	return clamp((body + torn * 2.6 * smoothstep(0.0, 0.5, up) - up * 0.55) * smoothstep(-0.08, 0.06, up) * smoothstep(1.3, 0.8, up), 0.0, 1.0);
}

void fragment() {
	vec2 at = UV * box;
	float heat = 0.0;
	for (int i = 0; i < 3; i++) {
		heat = max(heat, flame(at, flames[i], 0.13 + float(i) * 0.37));
	}
	vec4 fire = vec4(mix(mix(EMBER, FLAME, smoothstep(0.10, 0.50, heat)), CORE, smoothstep(0.45, 1.0, heat)), 0.94 * smoothstep(0.0, 0.50, heat));
	// The smoke drifts off to the right, wider and thinner the higher it is.
	float up = (flames[1].y - at.y) / flames[1].y;
	float aside = (at.x - flames[1].x - up * up * 16.0) / (7.0 + 17.0 * max(up, 0.0));
	float cloud = texture(noise, vec2(at.x * 0.0065 - TIME * 0.02, at.y * 0.0085 + TIME * 0.10)).r;
	float smoke = smoothstep(0.36, 0.72, cloud) * exp(-aside * aside * 1.6) * smoothstep(0.06, 0.4, up) * smoothstep(1.0, 0.6, up) * 0.55;
	vec3 grey = mix(vec3(0.24, 0.21, 0.20), vec3(0.55, 0.54, 0.55), clamp(up * 1.4, 0.0, 1.0));
	float a = fire.a + smoke * (1.0 - fire.a);
	COLOR = vec4((fire.rgb * fire.a + grey * smoke * (1.0 - fire.a)) / max(a, 0.001), a * COLOR.a);
}

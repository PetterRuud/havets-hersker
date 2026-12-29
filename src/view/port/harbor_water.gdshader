shader_type canvas_item;

// The harbor's water in "Grafikk: ny" (HarborWater): the picture's own waves, pushed about by a noise that lies
// on the water as it is seen, close-set towards the horizon, and drifts with the wind.
uniform sampler2D water : repeat_disable, filter_linear;
uniform sampler2D noise : repeat_enable, filter_linear;
// The part of the wide picture (32:9) this one shows, across.
uniform float from = 0.3125;
uniform float span = 0.375;
// 0 for a calm to 1 for a storm.
uniform float force = 0.4;

const float HORIZON = 165.0 / 480.0;
const float ASPECT = 32.0 / 9.0;

void fragment() {
	vec2 at = vec2(from + UV.x * span, UV.y);
	float wet = texture(water, at).r;
	float down = max(at.y - HORIZON, 0.004);
	vec2 place = vec2((at.x - 0.5) * ASPECT, 1.0) / down;
	float drift = TIME * mix(0.022, 0.075, force);
	float a = texture(noise, place * vec2(0.55, 0.42) + vec2(-drift, drift * 0.35)).r - 0.5;
	float b = texture(noise, place * vec2(0.31, 0.60) + vec2(-drift * 0.55, -drift * 0.8) + 0.37).r - 0.5;
	float push = (a + b) * wet * down * mix(0.030, 0.060, force);
	// Nothing is fetched from beyond the picture: at its foot, and where it meets its wings, the push dies out.
	push *= smoothstep(0.0, 0.045, 1.0 - UV.y);
	float inside = smoothstep(0.0, 0.03, UV.x) * smoothstep(0.0, 0.03, 1.0 - UV.x);
	vec4 c = texture(TEXTURE, UV + vec2(push * 0.35 / (ASPECT * span) * inside, push));
	// The crests catch the light as they rise.
	c.rgb *= 1.0 + (a - b) * wet * mix(0.30, 0.55, force) * smoothstep(0.0, 0.25, down);
	COLOR = c;
}

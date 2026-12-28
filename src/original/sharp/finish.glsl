#[versions]

fill = "#define FILL";
blur = "#define BLUR";
finish = "#define FINISH";

#[compute]
#version 450
// What stands around the network of repaint.glsl, by tools/upscale_art.py's rules: the network gives the
// shapes, and the original the colours, so nothing can drift, and its texture, which the network smooths.
// FILL: the picture for the network, with nearby colour under its transparent parts, which hold black, so
//       no dark rim runs in from the edge.
// BLUR: the filled picture soft (rgb) and its light softer still (a), at the original's size.
// FINISH: the network's light with those, four times the size.

VERSION_DEFINES

layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0, rgba8) uniform restrict readonly image2D source;
layout(set = 0, binding = 1, rgba8) uniform restrict image2D filled;
layout(set = 0, binding = 2, rgba16f) uniform restrict image2D soft;
layout(set = 0, binding = 3, rgba8) uniform restrict readonly image2D drawn;
layout(set = 0, binding = 4, rgba8) uniform restrict writeonly image2D to;
// size: the original's; cut: a cut-out, with a crisp edge; fade: how many of its pixels an opaque film
// fades in from its edges; the shares are RECIPES of picture_sharpener.gd.
layout(push_constant, std430) uniform Part { ivec2 size; int cut; float fade; float share; float texture_share; float fine; float coarse; } part;

const int NEAR = 18;  // as far as the network looks

float light(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }

ivec2 inside(ivec2 p) { return clamp(p, ivec2(0), part.size - 1); }

#ifdef FINISH
// Bicubic, as Pillow's.
vec4 weights(float t) {
	vec4 d = vec4(1.0 + t, t, 1.0 - t, 2.0 - t);
	vec4 near = (1.5 * d - 2.5) * d * d + 1.0;
	vec4 far = ((-0.5 * d + 2.5) * d - 4.0) * d + 2.0;
	return vec4(far.x, near.y, near.z, far.w);
}

// A number of its own for each spot, 0 to 1.
float spot(ivec2 p, uint seed) {
	uvec3 v = uvec3(uvec2(p), seed) * 1664525u + 1013904223u;
	v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
	v ^= v >> 16u;
	v.x += v.y * v.z;
	return float(v.x >> 8u) / 16777215.0;
}

float grain(vec2 at, float scale, uint seed) {
	vec2 q = at / scale;
	ivec2 i = ivec2(floor(q));
	vec2 t = smoothstep(0.0, 1.0, fract(q));
	return mix(mix(spot(i, seed), spot(i + ivec2(1, 0), seed), t.x), mix(spot(i + ivec2(0, 1), seed), spot(i + ivec2(1, 1), seed), t.x), t.y) - 0.5;
}
#endif

void main() {
	ivec2 at = ivec2(gl_GlobalInvocationID.xy);
#ifdef FILL
	if (any(greaterThanEqual(at, part.size))) return;
	vec4 own = imageLoad(source, at);
	if (part.cut != 0 && own.a < 0.5) {
		vec4 sum = vec4(0.0);
		for (int y = -NEAR; y <= NEAR; y++) for (int x = -NEAR; x <= NEAR; x++) {
			ivec2 p = at + ivec2(x, y);
			if (any(lessThan(p, ivec2(0))) || any(greaterThanEqual(p, part.size))) continue;
			vec4 c = imageLoad(source, p);
			float far = float(x * x + y * y);
			if (c.a >= 0.5) sum += vec4(c.rgb, 1.0) / (far * far);
		}
		own.rgb = sum.w > 0.0 ? sum.rgb / sum.w : vec3(0.5);
	}
	imageStore(filled, at, own);
#endif
#ifdef BLUR
	if (any(greaterThanEqual(at, part.size))) return;
	vec4 near = vec4(0.0);
	vec2 wide = vec2(0.0);
	for (int y = -7; y <= 7; y++) for (int x = -7; x <= 7; x++) {
		vec3 c = imageLoad(filled, inside(at + ivec2(x, y))).rgb;
		float far = float(x * x + y * y);
		near += vec4(c, 1.0) * exp(-far / (2.0 * 0.75 * 0.75));
		wide += vec2(light(c), 1.0) * exp(-far / (2.0 * 2.5 * 2.5));
	}
	imageStore(soft, at, vec4(near.rgb / near.w, wide.x / wide.y));
#endif
#ifdef FINISH
	if (any(greaterThanEqual(at, part.size * 4))) return;
	vec2 from = (vec2(at) + 0.5) / 4.0 - 0.5;
	ivec2 base = ivec2(floor(from));
	vec4 across = weights(from.x - float(base.x));
	vec4 down = weights(from.y - float(base.y));
	vec4 plain = vec4(0.0);
	vec4 blurred = vec4(0.0);
	for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) {
		ivec2 p = inside(base + ivec2(x - 1, y - 1));
		float w = across[x] * down[y];
		plain += imageLoad(filled, p) * w;
		blurred += imageLoad(soft, p) * w;
	}
	float flat_light = light(clamp(plain.rgb, 0.0, 1.0));
	float y = mix(light(imageLoad(drawn, at).rgb), flat_light, part.share);
	y += (flat_light - blurred.a) * part.texture_share;
	y += grain(vec2(at), 2.0, 1u) * part.fine + grain(vec2(at), 5.0, 2u) * part.coarse;
	// The light with the original's colour: each channel's distance from the light is the colour.
	vec3 colour = clamp(y, 0.0, 1.0) + blurred.rgb - light(blurred.rgb);
	float alpha = clamp(plain.a, 0.0, 1.0);
	if (part.cut != 0) alpha = clamp((alpha * 255.0 - 80.0) * 3.0 / 255.0, 0.0, 1.0);
	if (part.fade > 0.0) {
		ivec2 edge = min(at, part.size * 4 - 1 - at);
		alpha *= clamp(float(min(edge.x, edge.y)) / (part.fade * 4.0), 0.0, 1.0);
	}
	imageStore(to, at, vec4(clamp(colour, 0.0, 1.0), alpha));
#endif
}

shader_type canvas_item;

// The battle's sea in "Grafikk: ny", moving with the wind (SeaWater). It draws the level's rendered
// picture and moves the waves over its open water: a wind sea (tools/comfyui/battle/seas/water.py),
// laid twice so that no two moments are alike, lit by the sun the land is lit by, with the small white
// glints of the original's sea on its crests, and a little foam along the shore.
// All lengths are the field's pixels (1024 x 768), all speeds those a second.

// Red: the slope along the wind. Green: the glints on the crests. Blue: the height. A tile of TILE.
uniform sampler2D waves : filter_linear_mipmap, repeat_enable;
// Red: how far from the edge of the open water, 0.5 on it, 8 of 255 a pixel. Green: how much of the
// ground shows through.
uniform sampler2D water : filter_linear, repeat_disable;
uniform vec2 field = vec2(1024.0, 768.0);
// The way the waves go, one long.
uniform vec2 wind = vec2(1.0, 0.0);
// 0 a calm, 1 a storm.
uniform float force = 0.5;
uniform float time = 0.0;

const float TILE = 256.0;
const vec3 GLINT = vec3(0.86, 0.93, 0.98);

// One layer of the sea: size how large its waves are, turn how far it runs off the wind. x its
// slope, y its glints, z its height.
vec3 layer(vec2 at, float size, float turn, float speed, vec2 off) {
	vec2 way = vec2(wind.x * cos(turn) - wind.y * sin(turn), wind.x * sin(turn) + wind.y * cos(turn));
	vec2 aside = vec2(-way.y, way.x);
	vec2 q = vec2(dot(at, way) - time * speed, dot(at, aside));
	vec3 v = texture(waves, q / (TILE * size) + off).rgb;
	return vec3(v.r * 2.0 - 1.0, v.g, v.b * 2.0 - 1.0);
}

void fragment() {
	vec4 lie = texture(water, UV);
	float off_shore = (lie.r - 0.50196) * 31.875;
	float open = smoothstep(-0.4, 0.5, off_shore);
	if (open > 0.0) {
		vec2 at = UV * field;
		float pace = mix(5.0, 26.0, force);
		vec3 a = layer(at, 1.0, 0.10, pace, vec2(0.0));
		vec3 b = layer(at, 0.73, -0.34, pace * 0.8, vec2(0.37, 0.61));
		vec3 swell = layer(at, 3.7, 0.22, pace * 1.9, vec2(0.13, 0.29));
		// The shore breaks the waves, and the water over a shelf is quieter.
		float calm = mix(0.45, 1.0, smoothstep(0.0, 14.0, off_shore)) * mix(1.0, 0.75, lie.g);
		// The side of a wave that faces the light, which stands to the upper left as over the land.
		float side = wind.x + wind.y < 0.05 ? -1.0 : 1.0;
		float light = side * (-(a.x + 0.8 * b.x) * mix(0.10, 0.24, force) - swell.x * mix(0.05, 0.14, force)) + (a.z + b.z) * mix(0.03, 0.08, force);
		vec3 colour = COLOR.rgb * (1.0 + light * calm);
		// The glints of one sea show where the other stands high, so they come and go.
		float glint = a.y * smoothstep(-0.35, 0.25, b.z + 0.4 * swell.z) + b.y * smoothstep(-0.35, 0.25, a.z + 0.4 * swell.z);
		colour = mix(colour, GLINT, min(glint, 1.0) * mix(0.22, 0.9, force) * calm);
		// The wash along the shore comes and goes.
		float reach = 1.5 + 1.1 * sin(time * 0.9 + at.x * 0.045 + at.y * 0.06) + 1.3 * swell.z + 0.9 * a.z;
		float wash = (1.0 - smoothstep(reach * 0.35, max(reach, 0.4) + 0.6, off_shore)) * smoothstep(-0.2, 0.5, a.z + b.z + 0.55) * mix(0.22, 0.5, force);
		colour = mix(colour, GLINT, wash);
		COLOR.rgb = mix(COLOR.rgb, colour, open);
	}
}

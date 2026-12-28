shader_type canvas_item;

// The battle's sea in "Grafikk: ny", moving with the wind (SeaWater). It draws the level's redrawn
// picture and, on its open water, a swell that lights the picture's own facets one by one as it
// passes, and small pale crests that ride on it. The model is the makers' own BWATER.ALB (short
// broken crests across the wind, going with it, one film for each wind), which 1.3 never loads.
// All lengths are the field's pixels (1024 x 768), all speeds those a second.

// Red and green: the middle of the facet a pixel lies in, over the field. Blue: open water.
uniform sampler2D facets : filter_nearest, repeat_disable;
uniform vec2 field = vec2(1024.0, 768.0);
// The way the waves go, one long.
uniform vec2 wind = vec2(1.0, 0.0);
// 0 a calm, which has the swell and no crests, 1 a storm.
uniform float force = 0.5;
uniform float time = 0.0;
uniform float swell_light = 1.0;
uniform float crest_light = 1.0;

const float SWELL = 190.0;
const vec3 FOAM = vec3(0.87, 0.94, 0.96);

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float pace() {
	return mix(7.0, 46.0, force);
}

// How far into the swell a place is, in turns: 0 on a crest. Its front is not straight.
float swell(vec2 at) {
	float along = dot(at, wind);
	float across = dot(at, vec2(-wind.y, wind.x));
	along += 26.0 * sin(across * 0.013 + 0.7) + 12.0 * sin(across * 0.031 + time * 0.13);
	return (along - time * pace()) / SWELL;
}

// The crests of one size, on a brick pattern that goes with the swell: x the foam, y the shade
// before it. One lives a few seconds, and the next in its brick stands elsewhere.
vec2 crests(vec2 at, vec2 brick, float seed, float softness) {
	vec2 q = vec2(dot(at, wind) - time * pace(), dot(at, vec2(-wind.y, wind.x)));
	float row = floor(q.x / brick.x);
	q.y += (hash(vec2(row, seed)) * 0.6 + mod(row, 2.0) * 0.5) * brick.y;
	vec2 id = vec2(row, floor(q.y / brick.y));
	vec2 in_brick = q - (id + 0.5) * brick;
	float period = mix(3.2, 6.5, hash(id + seed));
	float age = time / period + hash(id.yx + seed * 1.7);
	vec2 life = id + floor(age) * vec2(17.0, 5.0) + seed;
	float here = step(hash(life + 3.1), mix(0.22, 0.8, force));
	float grown = sin(fract(age) * 3.14159);
	float reach = brick.y * mix(0.2, 0.42, hash(life + 5.3)) * (0.45 + 0.55 * grown);
	vec2 middle = (vec2(hash(life + 7.7), hash(life + 9.2)) - 0.5) * (brick - vec2(brick.x * 0.5, brick.y * 0.8));
	vec2 p = in_brick - middle;
	// A low ridge of straight sides, bent twice at random and hardly at all, thickest off its
	// middle and running out to nothing, often broken in two.
	float tip = (hash(life + 11.9) - 0.5) * 0.9 * reach;
	float side = p.y > tip ? (p.y - tip) / (reach - tip) : (tip - p.y) / (reach + tip);
	float bend = hash(life + (p.y > tip ? 15.1 : 16.7));
	float thick = brick.x * mix(0.045, 0.085, hash(life + 13.3)) * (1.0 - side) * (0.4 + 0.6 * grown);
	float front = p.x + reach * (side * mix(-0.04, 0.2, bend) + max(side - 0.45, 0.0) * mix(-0.25, 0.3, fract(bend * 7.0)));
	float gap = step(0.4, hash(life + 18.3)) * smoothstep(softness, -softness, abs(side - 0.4) * reach - brick.y * 0.022);
	float foam = smoothstep(softness, -softness, front) * smoothstep(-thick - softness, -thick + softness, front);
	float shade = smoothstep(-softness, softness, front) * smoothstep(thick * 1.6 + softness, 0.0, front);
	float shown = here * grown * (1.0 - gap) * step(side, 1.0) * smoothstep(0.0, softness * 1.5, thick);
	return vec2(foam, shade) * shown;
}

void fragment() {
	vec4 facet = texture(facets, UV);
	if (facet.b > 0.5) {
		vec2 at = UV * field;
		// A facet is lit as one, a little before or after its neighbours.
		vec2 middle = facet.rg * field;
		float turn = swell(middle) + (hash(floor(middle)) - 0.5) * 0.22;
		float lit = 0.5 + 0.5 * cos(turn * 6.28318);
		lit = lit * lit * 1.6 - 0.6;
		vec3 colour = COLOR.rgb * (1.0 + swell_light * mix(0.035, 0.10, force) * lit);
		float softness = max(length(fwidth(at)) * 0.6, 0.35);
		vec2 wave = crests(at, vec2(40.0, 92.0), 1.0, softness) + 0.7 * crests(at, vec2(21.0, 47.0), 8.0, softness);
		// More of them on the swell's crest than in its trough.
		float ride = 0.45 + 0.55 * (0.5 + 0.5 * cos(swell(at) * 6.28318));
		wave = min(wave, 1.0) * ride * crest_light * mix(0.35, 0.72, force) * smoothstep(0.0, 0.1, force);
		colour *= 1.0 - 0.22 * wave.y;
		COLOR.rgb = mix(colour, FOAM, wave.x);
	}
}

shader_type canvas_item;

// The picture carried on past its own edges into a wide window's sides, by mode:
// 0 mirrored, blurred and darkened; 1 the whole picture scaled to cover, blurred and dark;
// 2 a whole-globe chart carried on round the world, its east edge meeting its west, a little dimmed;
// 3 an open sea (its own picture, repeating across) going on from the chart, fading to black at the
// window's ends; ships cannot sail it, it only fills the window.
uniform vec2 area = vec2(1600.0, 900.0);
uniform vec2 origin = vec2(200.0, 0.0);
uniform vec2 picture = vec2(1200.0, 900.0);
// Where the texture lies, when more of it than the picture is there to show.
uniform vec2 source_origin = vec2(200.0, 0.0);
uniform vec2 source_size = vec2(1200.0, 900.0);
// Over 0, a screen of boards: only this much of the picture's edge goes on, as a dark desk.
uniform float edge = 0.0;
uniform int mode = 0;

vec3 blurred(sampler2D picture_texture, vec2 uv, float lod, float reach) {
	vec3 sum = vec3(0.0);
	for (int x = -1; x <= 1; x++) {
		for (int y = -1; y <= 1; y++) {
			sum += textureLod(picture_texture, uv + vec2(float(x), float(y)) * reach, lod).rgb;
		}
	}
	return sum / 9.0;
}

void fragment() {
	vec2 place = UV * area;
	vec2 at = (place - origin) / picture;
	vec2 past = max(max(-at, at - 1.0), vec2(0.0));
	float far = max(past.x, past.y);
	vec2 in_source = (place - source_origin) / source_size;
	if (edge > 0.0) {
		// A screen of boards: one column, heavily blurred, as a dark desk.
		vec2 uv = 1.0 - abs(1.0 - mod(in_source, 2.0));
		if (past.x > 0.0) {
			uv.x = at.x < 0.0 ? edge : 1.0 - edge;
		}
		COLOR = vec4(blurred(TEXTURE, uv, 5.5, 0.03) * mix(0.6, 0.14, smoothstep(0.0, 0.17, far)), 1.0);
	} else if (mode == 1) {
		// Ambient: the whole picture behind, scaled to cover the window, heavily blurred, dark.
		float cover = max(area.x / picture.x, area.y / picture.y);
		vec2 centre = origin + picture * 0.5;
		vec2 uv = (place - centre) / (picture * cover) + 0.5;
		uv = (uv * picture + origin - source_origin) / source_size;
		vec3 colour = blurred(TEXTURE, clamp(uv, 0.0, 1.0), 6.0, 0.03) * 0.55;
		// A soft shadow along the picture's edges, so it lies on the blur rather than against it.
		float gap = max(past.x * picture.x, past.y * picture.y) / picture.y;
		colour *= mix(0.35, 1.0, smoothstep(0.0, 0.05, gap));
		COLOR = vec4(colour, 1.0);
	} else if (mode == 3) {
		vec3 colour = texture(TEXTURE, vec2(in_source.x, clamp(in_source.y, 0.0, 1.0))).rgb;
		// From the chart's edge to the window's end, on each side, down to black.
		float side = at.x < 0.0 ? origin.x : area.x - origin.x - picture.x;
		float out_of = past.x * picture.x / max(side, 1.0);
		colour *= 1.0 - smoothstep(0.0, 1.0, out_of);
		COLOR = vec4(colour, 1.0);
	} else if (mode == 2) {
		// Wrap: the texture repeats across, so the sides show the far side of the globe.
		vec2 uv = vec2(in_source.x, clamp(in_source.y, 0.0, 1.0));
		vec3 colour = texture(TEXTURE, uv).rgb * 0.72;
		// A soft shadow at the play area's edges, so the playable map still reads as one picture.
		float gap = past.x * picture.x / picture.y;
		colour *= mix(0.55, 1.0, smoothstep(0.0, 0.035, gap));
		COLOR = vec4(colour, 1.0);
	} else {
		vec2 mirrored = 1.0 - abs(1.0 - mod(in_source, 2.0));
		float lod = 0.5 + min(far * 34.0, 5.0);
		float reach = 0.002 + far * 0.022;
		COLOR = vec4(blurred(TEXTURE, mirrored, lod, reach) * mix(0.95, 0.2, smoothstep(0.0, 0.17, far)), 1.0);
	}
}

shader_type canvas_item;

// A thing of "Grafikk: ny"'s harbor (HarborPart). lit, under the mouse or marked: a quarter brighter, with a
// warm rim inside its outline; its shadow, its mirror image and its white water, which are see-through, stay.
// The rows and the offset are the storm's colour change (HarborPart.storm).
uniform float lit = 0.0;
uniform vec3 row_r = vec3(1.0, 0.0, 0.0);
uniform vec3 row_g = vec3(0.0, 1.0, 0.0);
uniform vec3 row_b = vec3(0.0, 0.0, 1.0);
uniform vec3 offset = vec3(0.0);

const float RIM = 2.5;

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (lit > 0.0) {
		float least = 1.0;
		for (int i = 0; i < 8; i++) {
			float a = float(i) * 0.7854;
			least = min(least, texture(TEXTURE, UV + vec2(cos(a), sin(a)) * RIM * TEXTURE_PIXEL_SIZE).a);
		}
		float solid = smoothstep(0.75, 0.95, c.a);
		vec3 bright = mix(c.rgb * 1.25, vec3(1.0, 0.86, 0.5), 0.6 * (1.0 - smoothstep(0.5, 0.95, least)));
		c.rgb = mix(c.rgb, bright, solid * lit);
	}
	c.rgb = clamp(vec3(dot(row_r, c.rgb), dot(row_g, c.rgb), dot(row_b, c.rgb)) + offset, 0.0, 1.0);
	COLOR = vec4(c.rgb, c.a * COLOR.a);
}

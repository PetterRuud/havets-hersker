shader_type canvas_item;

// A switched-off widget, FUN_000e4ae0 → FUN_000e4b40: drawn plain, then every pixel of its box goes
// through the table at 0x2274bc (FUN_0011e920). FUN_00120ab0 builds that table from
// pictures\palette.pal and pictures\disable.pal (0x7ec56..0x7ec8f): index 0 stays, a colour equal in
// both stays, and every other colour takes the nearest non-black disable colour by the sum of the
// differences of its 6-bit parts. disable.pal is black but for 88..93, the six wood browns, so a
// switched-off widget is those browns only: tan where it was light, dark brown where it was dark.
const vec3 WOODS[6] = vec3[6](
	vec3(41.0, 34.0, 20.0), vec3(38.0, 32.0, 19.0), vec3(24.0, 20.0, 12.0),
	vec3(34.0, 28.0, 17.0), vec3(18.0, 15.0, 10.0), vec3(29.0, 25.0, 15.0)
);

void fragment() {
	vec4 picture = texture(TEXTURE, UV);
	vec3 six = picture.rgb * 63.0;
	vec3 best = WOODS[0];
	float nearest = 1e9;
	for (int i = 0; i < 6; i++) {
		vec3 d = abs(six - WOODS[i]);
		float sum = d.r + d.g + d.b;
		if (sum < nearest) {
			nearest = sum;
			best = WOODS[i];
		}
	}
	COLOR = vec4(best / 63.0, picture.a);
}

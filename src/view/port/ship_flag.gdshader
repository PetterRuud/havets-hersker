shader_type canvas_item;

// A flag at a masthead (HarborPart.fly), its pole at the picture's left edge. The cloth has room above and
// below it in its box and waves more the farther it is from the pole.
uniform float room = 0.2;
uniform float lit = 0.0;

void fragment() {
	float wave = sin(TIME * 5.0 - UV.x * 6.5);
	float y = (UV.y - room - wave * 0.10 * UV.x - 0.06 * UV.x) / (1.0 - 2.0 * room);
	vec4 c = texture(TEXTURE, vec2(UV.x, clamp(y, 0.0, 1.0)));
	// The folds, by the cloth's slope.
	c.rgb *= 0.92 + 0.16 * cos(TIME * 5.0 - UV.x * 6.5) + 0.25 * lit;
	float soft = fwidth(y);
	c.a *= smoothstep(-soft, soft, y) * smoothstep(-soft, soft, 1.0 - y);
	COLOR = vec4(c.rgb, c.a * COLOR.a);
}

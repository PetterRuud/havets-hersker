shader_type canvas_item;

// Issue #24: the storm look's one colour change (Harbor.storm_material), laid over what is drawn on
// the storm picture of "Grafikk: ny" so it matches the repaint: each colour goes through a 3 x 3
// matrix, given as its rows, and an offset. tools/comfyui/storm_picture.py's composing fits them
// on the picture's land and writes them to src/data/harbor_storm.json.
uniform vec3 row_r = vec3(1.0, 0.0, 0.0);
uniform vec3 row_g = vec3(0.0, 1.0, 0.0);
uniform vec3 row_b = vec3(0.0, 0.0, 1.0);
uniform vec3 offset = vec3(0.0);

void fragment() {
	vec3 c = COLOR.rgb;
	COLOR.rgb = clamp(vec3(dot(row_r, c), dot(row_g, c), dot(row_b, c)) + offset, 0.0, 1.0);
}

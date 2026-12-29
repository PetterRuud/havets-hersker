extends SceneTree

## Over a rendered view of "Grafikk: ny" a factory is clicked on its building and not on its long
## shadow, which lies over the lot beside it (Plots._view_body).


const Plots := preload("res://src/view/port/plots.gd")


func _initialize() -> void:
	var failed: Array = []
	var was := GraphicsOptions.scenes
	GraphicsOptions.scenes = true
	var table: Dictionary = Plots.view_table()
	for stem in table["sprites"]:
		var body: BitMap = Plots._view_body(stem)
		var sprite: Dictionary = table["sprites"][stem]
		var size := Vector2(sprite["size"][0], sprite["size"][1])
		if body == null or Vector2(body.get_size()) != size:
			failed.append("%s: its body is %s, its sprite %s" % [stem, body.get_size() if body != null else "missing", size])
			continue
		var foot := Vector2(sprite["anchor"][0], sprite["anchor"][1])
		var wall := Vector2i(foot + Vector2(0, -60))
		var shadow := Vector2i(foot + Vector2(-0.6 * foot.x, 0))
		if not body.get_bitv(wall):
			failed.append("%s: its wall at %s takes no click" % [stem, wall])
		if body.get_bitv(shadow):
			failed.append("%s: its shadow at %s takes a click" % [stem, shadow])
	GraphicsOptions.scenes = was
	print("TOWN FACTORY CLICK " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

extends SceneTree

## The chosen fleet's ships in the harbor of "Grafikk: ny" keep clear of each other: with any hull at any of the
## ten places (Harbor.SHIP_SLOTS), no ship covers more than a sliver of another on the picture.
const Harbor := preload("res://src/view/port/harbor.gd")
const SLIVER := 0.01
## What of a ship's picture is ship, not her shadow or her mirror image.
const SOLID := 0.8


func _initialize() -> void:
	var failed := []
	var hulls: Array = Balance.YARD_HULLS
	var covered := {}
	for hull: String in hulls:
		var part := HarborPart.make("fleet/" + hull)
		if part == null:
			failed.append("no " + hull)
			continue
		var image := part.texture.get_image()
		if image.is_compressed():
			image.decompress()
		for slot in Harbor.SHIP_SLOTS.size():
			var cells := {}
			var corner: Vector2 = part.position + Harbor.SHIP_SLOTS[slot]
			for y in range(0, image.get_height(), 2):
				for x in range(0, image.get_width(), 2):
					if image.get_pixel(x, y).a > SOLID:
						cells[Vector2i((corner + Vector2(x, y) / HarborPart.SCALE).floor())] = true
			covered[[hull, slot]] = cells
		part.free()
	var worst := 0.0
	for a in Harbor.SHIP_SLOTS.size():
		for b in range(a + 1, Harbor.SHIP_SLOTS.size()):
			for one: String in hulls:
				for other: String in hulls:
					var share := _shared(covered.get([one, a], {}), covered.get([other, b], {}))
					worst = maxf(worst, share)
					if share > SLIVER:
						failed.append("%s at %d and %s at %d: %.0f %%" % [one, a, other, b, share * 100.0])
	if (covered.get(["galleon", 1], {}) as Dictionary).size() < 800:
		failed.append("a galleon covers only %d" % (covered.get(["galleon", 1], {}) as Dictionary).size())
	print("HARBOR SHIPS APART " + ("OK, at most %.1f %%" % (worst * 100.0) if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _shared(one: Dictionary, other: Dictionary) -> float:
	var both := 0
	for cell: Vector2i in one:
		if other.has(cell):
			both += 1
	return float(both) / maxf(1.0, minf(one.size(), other.size()))

extends SceneTree

## The chosen fleet's 3D ships in the harbor keep clear of each other: with any hull at any of the
## ten places (Harbor.SHIP_SLOTS), no ship covers more than a sliver of another on the picture.
const Harbor := preload("res://src/view/port/harbor.gd")
const SPRITE := Vector2(44, 77)
const SLIVER := 0.01


func _initialize() -> void:
	var failed := []
	var scene := HarborScene.new()
	scene.picture_mode = true
	root.add_child(scene)
	var hulls: Array = Balance.YARD_HULLS
	# One hull at all ten places at a time, as Harbor hands them over.
	var covered := {}
	for hull: String in hulls:
		var ships := []
		for slot in Harbor.SHIP_SLOTS.size():
			ships.append(["ship:%d" % slot, hull, Rect2(Harbor.SHIP_ORIGIN + Harbor.SHIP_SLOTS[slot], SPRITE)])
		scene.show_fleet(ships)
		for slot in ships.size():
			covered[[hull, slot]] = _cells(scene._fleet["ship:%d" % slot])
	var worst := 0.0
	for a in Harbor.SHIP_SLOTS.size():
		for b in range(a + 1, Harbor.SHIP_SLOTS.size()):
			for one: String in hulls:
				for other: String in hulls:
					var share := _shared(covered[[one, a]], covered[[other, b]])
					worst = maxf(worst, share)
					if share > SLIVER:
						failed.append("%s at %d and %s at %d: %.0f %%" % [one, a, other, b, share * 100.0])
	if (covered[["galleon", 1]] as Dictionary).size() < 800:
		failed.append("a galleon covers only %d" % (covered[["galleon", 1]] as Dictionary).size())
	scene.free()
	print("HARBOR SHIPS APART " + ("OK, at most %.1f %%" % (worst * 100.0) if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


## The picture's pixels that a ship covers, by points spread over its triangles.
func _cells(ship: MeshInstance3D) -> Dictionary:
	var cells := {}
	var at := ship.transform
	for surface in ship.mesh.get_surface_count():
		var arrays := ship.mesh.surface_get_arrays(surface)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var order := PackedInt32Array()
		if arrays[Mesh.ARRAY_INDEX] != null:
			order = arrays[Mesh.ARRAY_INDEX]
		if order.is_empty():
			order = PackedInt32Array(range(points.size()))
		for i in range(0, order.size() - 2, 3):
			var a := HarborLand.to_picture(at * points[order[i]])
			var ab := HarborLand.to_picture(at * points[order[i + 1]]) - a
			var ac := HarborLand.to_picture(at * points[order[i + 2]]) - a
			var steps := maxi(1, ceili(maxf(maxf(ab.length(), ac.length()), (ab - ac).length())))
			for u in steps + 1:
				for v in steps + 1 - u:
					cells[Vector2i((a + ab * u / steps + ac * v / steps).floor())] = true
	return cells


func _shared(one: Dictionary, other: Dictionary) -> float:
	var both := 0
	for cell: Vector2i in one:
		if other.has(cell):
			both += 1
	return float(both) / minf(one.size(), other.size())

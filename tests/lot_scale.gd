extends SceneTree

# 0x7f9cc: a lot shrinks with its scene y.
# It needs nothing of the original's.
func _init() -> void:
	var plots: GDScript = load("res://src/view/port/plots.gd")
	var failed := []
	for pair in [[350, 100], [444, 100], [100, 1], [50, 1], [192, 42], [300, 82]]:
		if plots.lot_percent(pair[0]) != pair[1]:
			failed.append("y %d gives %d" % [pair[0], plots.lot_percent(pair[0])])
	print("LOT SCALE OK" if failed.is_empty() else "LOT SCALE FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

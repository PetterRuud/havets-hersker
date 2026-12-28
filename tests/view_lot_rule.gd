extends SceneTree

# A factory over a rendered view meets the original's lot sizes half way (Plots.view_lot_rule): true
# perspective at y 250, larger than it far off, smaller near the front, and the square root of the
# original's size against perspective everywhere.
# It needs nothing of the original's.
func _init() -> void:
	var plots: GDScript = load("res://src/view/port/plots.gd")
	var failed := []
	if absf(plots.view_lot_rule(250.0) - 1.0) > 0.001:
		failed.append("y 250 gives %f" % plots.view_lot_rule(250.0))
	if plots.view_lot_rule(150.0) <= 1.05:
		failed.append("far lot not larger: %f" % plots.view_lot_rule(150.0))
	if plots.view_lot_rule(440.0) >= 0.95:
		failed.append("near lot not smaller: %f" % plots.view_lot_rule(440.0))
	# Squared, it is the original's ratio over perspective's.
	var axes: Array = plots._view_axes()
	var depth := func(y: float) -> float: return (plots.view_ground(Vector2(320, y)) - Vector3(0, 0, plots.VIEW_EYE)).dot(axes[1])
	for y in [150.0, 200.0, 300.0, 400.0]:
		var want: float = (float(plots.lot_percent(int(y))) / plots.lot_percent(250)) / (depth.call(250.0) / depth.call(y))
		if absf(pow(plots.view_lot_rule(y), 2.0) - want) > 0.001:
			failed.append("y %d: %f, want %f" % [y, pow(plots.view_lot_rule(y), 2.0), want])
	print("VIEW LOT RULE OK" if failed.is_empty() else "VIEW LOT RULE FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

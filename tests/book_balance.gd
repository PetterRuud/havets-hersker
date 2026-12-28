extends SceneTree

## Nasjonalbalanse: FUN_00057de0's axis, and the twelve-month average of the seire/tap tab.
## It needs nothing of the original's.

func _init() -> void:
	var failed: Array[String] = []
	var graph: GDScript = load("res://src/view/port/market.gd").WealthGraph
	if graph.axis_for(0, 21277132) != [0, 25000000]:
		failed.append("wealth axis %s" % str(graph.axis_for(0, 21277132)))
	if graph.axis_for(-400000, 450000) != [-500000, 500000]:
		failed.append("profit axis %s" % str(graph.axis_for(-400000, 450000)))
	if graph.changes([100, 200, 400]) != [100, 150]:
		failed.append("changes %s" % str(graph.changes([100, 200, 400])))
	var flat: Array = []
	for month in 20:
		flat.append(month * 12)
	var changed: Array = graph.changes(flat)
	if changed.size() != 19 or changed.any(func(value: int) -> bool: return value != 12):
		failed.append("a steady rise stays level")
	print("BOOK BALANCE OK" if failed.is_empty() else "BOOK BALANCE FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

extends SceneTree

## A fort's repair as run on the real game: London, ten places, 10100 people, 150 men at 40%
## damage shows 4 months; a round's five steps take it to 25%, which shows 3.
## It needs nothing of the original's.

func _initialize() -> void:
	var port := {"fort_level": 10, "population": 10100, "fort_garrison": 150, "fort_damage": 40}
	if Planner.repair_rate(port) != 3 or Planner.repair_months(port) != 4:
		push_error("FAIL at 40: %d, %d" % [Planner.repair_rate(port), Planner.repair_months(port)])
		quit(1)
		return
	port["fort_damage"] = 25
	if Planner.repair_months(port) != 3:
		push_error("FAIL at 25: %d" % Planner.repair_months(port))
		quit(1)
		return
	port["fort_damage"] = 1
	if Planner.repair_months(port) != 1:
		push_error("FAIL at 1")
		quit(1)
		return
	print("fort_repair ok")
	quit(0)

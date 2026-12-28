extends SceneTree

# FUN_0012c9c0: the technology by year and by 30-month steps, and what follows it.
func _initialize() -> void:
	var failed := []
	for row in [[1540, 0, 0], [1560, 0, 1], [1559, 0, 1], [1541, 0, 1], [1580, 0, 2], [1620, 0, 4], [1640, 0, 5], [1700, 0, 5], [1500, 0, 0], [1540, 30, 1], [1545, 60, 3], [1640, 150, 9], [1640, 400, 9]]:
		if Balance.technology(row[0], row[1]) != row[2]:
			failed.append("%s gave %d" % [str(row), Balance.technology(row[0], row[1])])
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "year": 1600})
	if world.tech != 3:
		failed.append("start %d" % world.tech)
	world.reports.clear()
	world.price_word = 29
	world._technology_step()
	if world.tech != 3 or not world.reports.is_empty():
		failed.append("early step")
	world.price_word = 30
	world.year = 1602
	world._technology_step()
	if world.tech != 5 or world.reports.size() != 1 or World.kept(world.reports[0], "body") != ["news", "Technologie", 6] or World.kept(world.reports[0], "title") != ["news", "technologischer Fortschritt"] or world.reports[0]["mood"] != "good":
		failed.append("step %d %s" % [world.tech, str(world.reports)])
	print("TECHNOLOGY OK" if failed.is_empty() else "TECHNOLOGY FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

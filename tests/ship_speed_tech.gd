extends SceneTree

## The ship page's speed is the hull's at the technology, FUN_000d5000: + sail / 2, held to 6..16.
## It needs nothing of the original's.


func _initialize() -> void:
	var failed := false
	for case in [[12, 0, 12], [12, 1, 12], [12, 2, 13], [12, 9, 16], [6, 0, 6], [6, 9, 10], [7, 9, 11], [2, 0, 6]]:
		if Balance.top_speed(case[0], case[1]) != case[2]:
			print("FAIL top_speed ", case)
			failed = true
	var world := World.new()
	world.tech = 4
	world.ships = {"brig": {"speed": 12, "crew_min": 10, "leak_max": 4}}
	if not ShipSheet.figures(world, "brig").contains("14"):
		print("FAIL the page shows the plain hull speed: ", ShipSheet.figures(world, "brig"))
		failed = true
	print("FAILED" if failed else "OK")
	quit(1 if failed else 0)

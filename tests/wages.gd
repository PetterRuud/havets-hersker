extends SceneTree

# FUN_000d92a0: a sailor costs 1 a month and a garrison man 2, booked apart.
func _initialize() -> void:
	var failed := []
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 0})
	world.fleets = [{"ships": [{"crew": 30}, {"crew": 11}]}]
	for port in world.ports:
		port["fort_garrison"] = 500
		port["owner"] = "neutral"
	world.ports[0]["owner"] = "player"
	world.ports[0]["fort_garrison"] = 30
	if world.ship_wages() != 41:
		failed.append("ships %d" % world.ship_wages())
	if world.fort_wages() != 60:
		failed.append("forts %d" % world.fort_wages())
	world.difficulty = 4
	if world.ship_wages() != 41:
		failed.append("level")
	# FUN_0012b9c0: a debt of 80 at level 0 is 10; a ship's crew of 41 covers it, and only the
	# first ship's morale suffers, by 35. What it covered past the debt is lost (1.3 0x970c9).
	world.difficulty = 0
	world.fleets = [{"ships": [{"crew": 41, "morale": 20}, {"crew": 5, "morale": 20}]}]
	world.reports.clear()
	world.gold = -80
	world.settle_debt()
	if world.gold != 0 or world.fleets[0]["ships"][0]["morale"] != 55 or world.fleets[0]["ships"][1]["morale"] != 20:
		failed.append("crews %d %s" % [world.gold, str(world.fleets[0]["ships"])])
	# mess1 follows; the men leaving and the sites closing add their news (0xa, 9).
	if world.reports.size() != 1:
		failed.append("report")

	# A debt past the crews: forts over 25 men, then halved, then sites close, and nothing is left.
	world.fleets = [{"ships": [{"crew": 1, "morale": 90}]}]
	world.ports[0]["fort_garrison"] = 40
	world.ports[0]["fort_morale"] = 80
	var good := str(world.ports[0]["produces"][0])
	world.ports[0]["plots"][0] = good
	world.ports[0]["plot_owners"][0] = "player"
	world.gold = -8000000
	world.settle_debt()
	if world.gold != 0 or world.fleets[0]["ships"][0]["morale"] != 99 or world.ports[0]["fort_morale"] != 99:
		failed.append("deep debt %d" % world.gold)
	if world.ports[0]["fort_garrison"] != 20 or str(world.ports[0]["plots"][0]) != "":
		failed.append("garrison %d" % world.ports[0]["fort_garrison"])
	print("WAGES OK" if failed.is_empty() else "WAGES FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

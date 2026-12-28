extends SceneTree

## 1.0 0x400b0 (1.3 0x5a94a): a volley falls on the cell its target held when it was fired.
## A ship that sails out of that cell while the ball flies is missed; one still in it is hit.

func _initialize() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	world.apply_chart(charts[0])
	world.rng.seed = 3
	var port: Dictionary = world.ports[0]
	port["owner"] = "spain"
	port["fort_level"] = 15
	port["fort_garrison"] = 225
	port["fort_cannons"] = 15
	port["fort_shot"] = 999
	port["fort_damage"] = 0
	port["fort_morale"] = 0
	var ship := {"type": "brig", "name": "Test", "crew": 60, "guns": 10, "gun_type": 1, "shot": 100, "provisions": 500, "morale": 0, "damage": 0, "leaks": 0}
	var battle := BattleSim.setup(world, {"ships": [ship]}, "player", {}, "spain", port)
	var fort := -1
	var brig := -1
	for index in battle.units.size():
		if bool(battle.units[index]["fort"]):
			fort = index
		else:
			brig = index
	if fort < 0 or brig < 0:
		print("FAIL no fort or brig")
		quit(1)
		return
	var unit: Dictionary = battle.units[brig]
	var start: Vector2 = unit["pos"]
	var start_cell := battle.cell_at(start)
	# The ship moves two cells on while the ball is in the air.
	var away := start_cell + 2 if start_cell % BattleSim.COLS < BattleSim.COLS - 3 else start_cell - 2
	battle.units[fort]["volleys"] = [{"land": 0, "target": brig, "cell": start_cell, "at": start}]
	unit["pos"] = BattleSim.cell_center(away)
	battle.events.clear()
	battle._land_volleys(fort)
	if int(ship["damage"]) != 0 or int(ship["crew"]) != 60 or int(ship["morale"]) != 0:
		print("FAIL a ship out of the cell was hit: ", ship)
		quit(1)
		return
	if battle.events.size() != 1 or int(battle.events[0]["hits"]) != 0:
		print("FAIL no splash: ", battle.events)
		quit(1)
		return
	# Still in the cell: hit (the fort's zone table always lands something over many rolls).
	unit["pos"] = start
	var struck := false
	for attempt in 20:
		battle.units[fort]["volleys"] = [{"land": 0, "target": brig, "cell": start_cell, "at": start}]
		battle._land_volleys(fort)
		if int(ship["morale"]) > 0 or int(ship["damage"]) > 0 or int(ship["crew"]) < 60:
			struck = true
			break
	if not struck:
		print("FAIL a ship in the cell was never hit")
		quit(1)
		return
	print("VOLLEY CELL OK")
	quit(0)

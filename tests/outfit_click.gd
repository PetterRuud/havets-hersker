extends SceneTree

func _initialize() -> void:
	var packed: PackedScene = load("res://src/view/game.tscn")
	var game: Node = packed.instantiate()
	root.add_child(game)
	await process_frame
	var fleet: Dictionary = game.world.fleet_by_id("fleet-1")
	if fleet.is_empty():
		fleet = {
			"id": "fleet-1",
			"name": "Fleet 1",
			"port_id": "portsmouth",
			"ships": [],
		}
		game.world.fleets.append(fleet)
		game.selected_fleet_id = "fleet-1"
	var bought := {"type": "brig", "cargo": {}}
	game.world.prepare_ship(bought)
	(fleet["ships"] as Array).append(bought)
	if (fleet["ships"] as Array).is_empty():
		print("FAIL fleet")
		quit(1)
		return
	# FUN_00076240: provisions 1, men 25, shot 1, cannons 10/12/13/15 by gun type.
	var world: World = game.world
	var index := (fleet["ships"] as Array).size() - 1
	var ship: Dictionary = fleet["ships"][index]
	ship["crew"] = 0
	ship["guns"] = 0
	ship["shot"] = 0
	ship["provisions"] = 0
	ship["cargo"] = {}
	ship["gun_type"] = 2
	world.gold = 100000
	for row in [["crew", 25], ["provisions", 1], ["shot", 1], ["guns", 12]]:
		var before := world.gold
		var err := str(Commands.FitShip.new(str(fleet["id"]), index, str(row[0]), 1).apply(world))
		if err != "" or before - world.gold != int(row[1]):
			print("FAIL price of ", row[0], " ", before - world.gold, " ", err)
			quit(1)
			return
	# The harbor fleet board's hold arrows change the fleet at the armory price (FleetFit deals
	# the men over the ships, so the fleet's sum is what moves).
	var men := func() -> int:
		var total := 0
		for each: Dictionary in fleet["ships"]:
			total += int(each.get("crew", 0))
		return total
	var fleet_before: int = men.call()
	var gold_before := world.gold
	game._on_harbor_fit(str(fleet["id"]), "crew", 1)
	if men.call() != fleet_before + 1 or gold_before - world.gold != 25:
		print("FAIL hold crew arrow ", men.call(), " ", gold_before - world.gold)
		quit(1)
		return
	game._on_harbor_fit(str(fleet["id"]), "crew", -1)
	if men.call() != fleet_before:
		print("FAIL hold crew down arrow ", men.call())
		quit(1)
		return
	var crew_before := int(ship["crew"])
	# FUN_00127f70: no more hires than the port's sailors, and a dismissed man goes back.
	var port: Dictionary = world.port_by_id(str(fleet["port_id"]))
	port["sailors"] = 3
	crew_before = int(ship["crew"])
	Commands.FitShip.new(str(fleet["id"]), index, "crew", 10).apply(world)
	if int(ship["crew"]) != crew_before + 3 or int(port["sailors"]) != 0:
		print("FAIL sailor pool ", ship["crew"], " ", port["sailors"])
		quit(1)
		return
	if Commands.FitShip.new(str(fleet["id"]), index, "crew", 1).apply(world) == "":
		print("FAIL hired from an empty pool")
		quit(1)
		return
	gold_before = world.gold
	Commands.FitShip.new(str(fleet["id"]), index, "crew", -2).apply(world)
	if int(port["sailors"]) != 2 or world.gold - gold_before != 50:
		print("FAIL dismissed sailors ", port["sailors"], " ", world.gold - gold_before)
		quit(1)
		return
	# FUN_00127b60 takes provisions from the port's stock.
	port["provision_pool"] = 4
	var food_before := int(ship["provisions"])
	Commands.FitShip.new(str(fleet["id"]), index, "provisions", 9).apply(world)
	if int(ship["provisions"]) != food_before + 4 or int(port["provision_pool"]) != 0:
		print("FAIL provision pool ", ship["provisions"], " ", port["provision_pool"])
		quit(1)
		return
	# The order plank steps through the seven orders and stops at the ends.
	fleet["task"] = 0
	game._on_harbor_task(str(fleet["id"]), -1)
	game._on_harbor_task(str(fleet["id"]), 1)
	if int(fleet["task"]) != 1:
		print("FAIL order plank ", fleet["task"])
		quit(1)
		return
	print("OUTFIT OK")
	quit(0)

extends SceneTree

## The harbor's hold arrows with no ship marked (1.3 0xea930..0xeb340): the whole fleet buys and
## sells through the deals, held to the port's pools and the gold.

func _initialize() -> void:
	var failed: Array = []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5})
	var port: Dictionary = world.ports[0]
	var hull := func(kind: String, crew: int) -> Dictionary: return {"type": kind, "crew": crew, "provisions": 0, "guns": 4, "gun_type": 1, "shot": 0, "cargo": {}}
	var fleet := {"id": "fit", "name": "Fit", "port_id": str(port["id"]), "lane": [], "ships": [hull.call("brig", 20), hull.call("fluyt", 30)]}
	world.fleets.append(fleet)
	var ships: Array = fleet["ships"]
	var sum := func(key: String) -> int:
		var total := 0
		for ship: Dictionary in ships:
			total += int(ship.get(key, 0))
		return total
	world.gold = 1000
	# 0xeacd0: no more men than the port's sailors, at 25 a man.
	port["sailors"] = 3
	var err := Commands.FleetFit.new("fit", "crew", 10).apply(world)
	if err != "" or sum.call("crew") != 53 or int(port["sailors"]) != 0 or world.gold != 925:
		failed.append("crew rise: %s men %d pool %d gold %d" % [err, sum.call("crew"), port["sailors"], world.gold])
	if Commands.FleetFit.new("fit", "crew", 1).apply(world) == "":
		failed.append("hired from an empty pool")
	# 0xeaf40: two men off, paid back and returned.
	Commands.FleetFit.new("fit", "crew", -2).apply(world)
	if sum.call("crew") != 51 or int(port["sailors"]) != 2 or world.gold != 975:
		failed.append("crew cut: men %d pool %d gold %d" % [sum.call("crew"), port["sailors"], world.gold])
	# 0xea930: two weeks for 51 men, 102 stores at 1 each, from the port's stock.
	port["provision_pool"] = 1000
	Commands.FleetFit.new("fit", "provisions", 2).apply(world)
	if sum.call("provisions") != 102 or int(port["provision_pool"]) != 898 or world.gold != 873:
		failed.append("stores rise: %d pool %d gold %d" % [sum.call("provisions"), port["provision_pool"], world.gold])
	# Dealt by men: the ship with more men takes more.
	var more := 1 if int(ships[1]["crew"]) > int(ships[0]["crew"]) else 0
	if int(ships[more]["crew"]) != int(ships[1 - more]["crew"]) and int(ships[more]["provisions"]) <= int(ships[1 - more]["provisions"]):
		failed.append("stores not dealt by men: %s" % str(ships.map(func(ship: Dictionary) -> Array: return [ship["crew"], ship["provisions"]])))
	# 0xeab00: a week back to the port.
	Commands.FleetFit.new("fit", "provisions", -1).apply(world)
	if sum.call("provisions") != 51 or int(port["provision_pool"]) != 949 or world.gold != 924:
		failed.append("stores cut: %d pool %d gold %d" % [sum.call("provisions"), port["provision_pool"], world.gold])
	# 0xeb180 and 0xc7b51: one shot, then a held arrow at count 10 steps by shot / 100 x 10, 5..100.
	Commands.FleetFit.new("fit", "shot", 1).apply(world)
	if sum.call("shot") != 1 or world.gold != 923:
		failed.append("shot rise: %d gold %d" % [sum.call("shot"), world.gold])
	Commands.FleetFit.new("fit", "shot", 10).apply(world)
	if sum.call("shot") != 6:
		failed.append("held shot under 100 should step 5: %d" % sum.call("shot"))
	world.gold = 100000
	for ship: Dictionary in ships:
		ship["shot"] = 500
	Commands.FleetFit.new("fit", "shot", 7).apply(world)
	if sum.call("shot") != 1070:
		failed.append("held shot over 1000 should step 70: %d" % sum.call("shot"))
	Commands.FleetFit.new("fit", "shot", -20).apply(world)
	if sum.call("shot") != 970:
		failed.append("held shot cut should step 100: %d" % sum.call("shot"))
	# A short purse names the board's message.
	world.gold = 0
	port["sailors"] = 5
	for row in [["provisions", "mess4"], ["crew", "mess6"], ["shot", "mess14"]]:
		var said := Commands.FleetFit.new("fit", str(row[0]), 1).apply(world)
		if said != str(row[1]):
			failed.append("%s without gold said %s" % [row[0], said])
	if failed.is_empty():
		print("PASS fleet_fit")
		quit(0)
	else:
		for line in failed:
			print("FAIL ", line)
		quit(1)

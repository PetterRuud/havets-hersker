extends SceneTree

# FUN_001074e0 and the founders, the yard price FUN_00126ae0 and the town level FUN_0012c5d0.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var yard := {}
	for port in world.ports:
		if str(port["owner"]) == "france" and bool(port.get("has_shipyard", false)):
			yard = port
			break
	if yard.is_empty():
		failed.append("no French yard")
	var yard_id := str(yard.get("id", ""))
	# The yard price: brig 5000, cap 10, v + (10 - level) * v / 25, * (byte + 400) / 400, to 100.
	var level := int(yard["town_level"])
	var raised := 5000 + (10 - level) * 5000 / 25
	var expected := raised * (int(yard["price_byte"]) + 400) / 400 / 100 * 100
	if world.hull_price("brig", yard_id) != expected or world.hull_price("brig") != 5000:
		failed.append("yard price %d, want %d" % [world.hull_price("brig", yard_id), expected])
	# A finished brig founds an exploring fleet.
	var work: Dictionary = yard["yard_work"]
	for hull in work.keys():
		work[hull] = 0
	work["brig"] = 1
	var france: Dictionary = world.nations["france"]
	france["gold"] = 100000
	france["plan"] = Planner.plan(world, "france")
	var fleet := FleetAI.found_explore(world, "france")
	if fleet.is_empty() or int(fleet["role"]) != Planner.ORDER_EXPLORE or str(fleet["port_id"]) != yard_id:
		failed.append("explore fleet %s" % str(fleet))
	elif int(work["brig"]) != 0:
		failed.append("brig not taken")
	else:
		var ship: Dictionary = fleet["ships"][0]
		var least := Balance.crew_floor("brig")
		var most := Balance.crew_limit("brig", int(ship["sail"]))
		var guns := int(ship["guns"])
		# 0x1271e3: at least 3 × least, then least + 30.
		var want := clampi(clampi(guns * (Balance.gun_crew(1) + 1) + least, mini(3 * least, most), most), mini(least + 30, most), most)
		# 0xe9ed0 (#58): paid off to the second target and hired back 5 at a time, each step's
		# stores topped up to whole weeks, so 20 whole weeks for the crew, not exactly crew x 20.
		if int(ship["crew"]) != want or int(ship["provisions"]) / want != 20:
			failed.append("fit crew %d (%d) stores %d" % [ship["crew"], want, ship["provisions"]])
		if guns <= 0 or guns > Balance.gun_ports("brig", int(ship["sail"])) / 3 * 2 or int(ship["shot"]) != mini(guns * 25, 999):
			failed.append("arm %d guns %d shot" % [guns, ship["shot"]])
		var spent := expected + guns * Balance.fort_gun_price(0) + int(ship["shot"]) + want * Balance.SAILOR_PRICE + int(ship["provisions"])
		if int(france["gold"]) != 100000 - spent:
			failed.append("gold %d, want %d" % [france["gold"], 100000 - spent])
	# With no hull for sale it orders a brig in the first own yard.
	var first := {}
	for port in world.ports:
		if str(port["owner"]) == "france" and bool(port.get("has_shipyard", false)):
			first = port
			break
	for port in world.ports:
		if str(port["owner"]) == "france" and bool(port.get("has_shipyard", false)):
			for hull in port["yard_work"].keys():
				port["yard_work"][hull] = 0
	FleetAI.found_explore(world, "france")
	if int(first["yard_work"]["brig"]) != Balance.yard_work_for("brig"):
		failed.append("brig not ordered")
	# A finished fluyt founds a trade fleet and orders another fluyt.
	work["fluyt"] = 1
	var trader := FleetAI.found_trade(world, "france")
	if trader.is_empty() or str(trader["ships"][0]["type"]) != "fluyt" or int(work["fluyt"]) != Balance.yard_work_for("fluyt"):
		failed.append("trade fleet %s" % str(trader))
	# The war founder takes the galleon first.
	work["galleon"] = 1
	work["frigate"] = 1
	var warship := FleetAI.found_war(world, "france")
	if warship.is_empty() or str(warship["ships"][0]["type"]) != "galleon" or int(warship["role"]) != 3:
		failed.append("war fleet %s" % str(warship))
	# The planner counts the nation's own fleets.
	if Planner.nation_fleets(world, "france").size() != 3:
		failed.append("planner fleets %d" % Planner.nation_fleets(world, "france").size())
	# A fleet founded in a neutral port's yard orders no hull there (1.3 0xd9a45..0xd9a66 test the
	# port's owner before 0x13660, which would cancel the yard's orders; issue #28).
	var neutral_yard := {}
	for port in world.ports:
		if str(port["owner"]) == "neutral":
			neutral_yard = port
			break
	if neutral_yard.is_empty():
		failed.append("no neutral port for the founder's yard")
	else:
		for port in world.ports:
			if str(port["owner"]) == "france" and bool(port.get("has_shipyard", false)):
				for hull in port["yard_work"].keys():
					port["yard_work"][hull] = 0
		neutral_yard["has_shipyard"] = true
		neutral_yard["yard_work"] = {"brig": 0, "corvette": 0, "frigate": 100, "fluyt": 1, "galleon": 0}
		neutral_yard["yard_held"] = {}
		france["gold"] = 100000
		var lying: Dictionary = (trader as Dictionary).duplicate(true)
		lying["id"] = "france-lying"
		lying["port_id"] = str(neutral_yard["id"])
		FleetAI.nation_fleets(france).append(lying)
		var founded := FleetAI.found_trade(world, "france")
		if founded.is_empty() or str(founded.get("port_id", "")) != str(neutral_yard["id"]) or not World.hull_ordered(neutral_yard, "frigate") or int(neutral_yard["yard_work"]["fluyt"]) != 0:
			failed.append("a founder ordered in a neutral yard: %s %s" % [str(neutral_yard["yard_work"]), str(neutral_yard.get("yard_held"))])
		FleetAI.nation_fleets(france).erase(lying)
		if not founded.is_empty():
			FleetAI.nation_fleets(france).erase(founded)
	# Too poor for the hull: nothing is bought.
	france["gold"] = 10
	work["corvette"] = 1
	if not FleetAI.make_fleet(world, "france", yard, "corvette", 1).is_empty():
		failed.append("bought without gold")
	# The town level follows the population.
	var town: Dictionary = world.ports[0]
	town["town_level"] = 3
	town["population"] = 2000
	world.step_town_levels()
	if int(town["town_level"]) != 4 or int(town["population"]) != 2000:
		failed.append("rise %d %d" % [town["town_level"], town["population"]])
	town["population"] = 1000
	world.step_town_levels()
	if int(town["town_level"]) != 3 or int(town["population"]) != 1000:
		failed.append("fall %d %d" % [town["town_level"], town["population"]])
	# The rounds found fleets on their own.
	var fresh := World.new()
	fresh.load_campaign("res://src/data/campaign.json")
	fresh.apply_chart(charts[0])
	for _month in 12:
		for _step in Balance.ROUND_STEPS:
			fresh.tick_step()
	var founded := 0
	for owner in fresh.nations.keys():
		founded += (fresh.nations[owner]["fleets"] as Array).size()
	if founded == 0:
		failed.append("no fleet in a year")
	print("FLEET AI " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

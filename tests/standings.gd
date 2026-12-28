extends SceneTree

## 1.3's standings: the month's kept wealth (0x18c30, written by 0x18d60) and the leading and
## falling-behind tests as the nation step found them (0x11dfe0, read through 0x11e040 / 0x11e070),
## and FUN_00108a70, which opens the piracy founder to a computer far behind.

func _initialize() -> void:
	var failed: Array[String] = []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	world.apply_chart(charts[0])
	world.price_word = 30
	world.goal = Balance.GOAL_WORLD

	# The first ask of the month works it out; what changes after waits for a fresh keep.
	var spain: Dictionary = world.nations["spain"]
	spain["gold"] = 100000
	var first := world.kept_wealth("spain")
	if first != world.total_wealth("spain"):
		failed.append("first ask %d, live %d" % [first, world.total_wealth("spain")])
	spain["gold"] = 900000
	if world.kept_wealth("spain") != first:
		failed.append("the kept wealth followed the gold")
	if world.keep_wealth("spain") != world.total_wealth("spain") or world.kept_wealth("spain") != first + 800000:
		failed.append("a fresh keep: %d" % world.kept_wealth("spain"))
	# The next month asks again.
	spain["gold"] = 100000
	world.price_word = 31
	if world.kept_wealth("spain") != world.total_wealth("spain"):
		failed.append("the new month kept %d, live %d" % [world.kept_wealth("spain"), world.total_wealth("spain")])
	# Out of play: 0. The pirates and the town have none.
	var gone: Dictionary = world.nations["portugal"]
	world.nations.erase("portugal")
	if world.kept_wealth("portugal") != 0 or world.kept_wealth("pirates") != 0:
		failed.append("out of play %d" % world.kept_wealth("portugal"))
	world.nations["portugal"] = gone

	# The standings hold for the nation step: France made rich falls Spain behind, and making
	# Spain rich again shows only at the next step of the cursor.
	world.price_word = 32
	world.nations["france"]["gold"] = 90000000
	world.round_cursor = 1
	if not Diplomacy.falling_behind(world, "spain"):
		failed.append("set-up: spain not behind (ports %d)" % world.ports_held("spain"))
	spain["gold"] = 200000000
	world.keep_wealth("spain")
	if not Diplomacy.falling_behind(world, "spain"):
		failed.append("the standing changed inside the step")
	if Diplomacy.behind_now(world, "spain"):
		failed.append("the test asked afresh still finds spain behind")
	world.round_cursor = 2
	if Diplomacy.falling_behind(world, "spain") or PortAI.is_leading(world, "spain") != PortAI.leading_now(world, "spain"):
		failed.append("the next step kept the old standing")
	# Before month 24 no one stands anywhere.
	world.price_word = 20
	if Diplomacy.falling_behind(world, "france") or PortAI.is_leading(world, "spain"):
		failed.append("standings before month 24")

	# FUN_00108a70: under the world goal, another country 5 ports ahead.
	world.price_word = 40
	spain["gold"] = 100000000
	world.nations["france"]["gold"] = 100000
	world.keep_wealth("spain")
	world.keep_wealth("france")
	world.standings = {}
	var owners := {}
	for port in world.ports:
		owners[str(port["id"])] = str(port["owner"])
	var moved := 0
	for port in world.ports:
		if str(port["owner"]) == "neutral" and moved < 8:
			port["owner"] = "spain"
			moved += 1
	world.standings = {}
	if world.ports_held("spain") - world.ports_held("portugal") < 5:
		failed.append("set-up: ports %d / %d" % [world.ports_held("spain"), world.ports_held("portugal")])
	elif not Planner.far_behind(world, "portugal"):
		failed.append("five ports behind is not far behind")
	if Planner.far_behind(world, "spain"):
		failed.append("the leader is far behind")
	# Far behind, Portugal founds a piracy fleet as France would (0xda18f); Spain does not.
	world.difficulty = FleetAI.PIRATE_DIFFICULTY
	for nation_id in ["portugal", "spain"]:
		for port in world.ports:
			if str(port["owner"]) == nation_id:
				port["has_shipyard"] = true
				port["yard_work"] = {"corvette": 1, "brig": 1, "frigate": 1}
		world.nations[nation_id]["gold"] = 5000000
	var piracy := func(nation_id: String) -> int:
		return Planner.fleet_count(FleetAI.nation_fleets(world.nations[nation_id]), FleetAI.ORDER_PIRACY)
	FleetAI._found_piracy(world, "portugal", FleetAI.nation_fleets(world.nations["portugal"]))
	FleetAI._found_piracy(world, "spain", FleetAI.nation_fleets(world.nations["spain"]))
	if piracy.call("portugal") != 1 or piracy.call("spain") != 0:
		failed.append("piracy founded: portugal %d, spain %d" % [piracy.call("portugal"), piracy.call("spain")])
	world.nations["spain"]["gold"] = 100000000
	# Under the wealth goal: 5000000 behind in the kept wealth.
	world.goal = Balance.GOAL_WEALTH
	world.standings = {}
	if not Planner.far_behind(world, "france") or Planner.far_behind(world, "spain"):
		failed.append("wealth goal: france %s, spain %s" % [Planner.far_behind(world, "france"), Planner.far_behind(world, "spain")])
	for port in world.ports:
		port["owner"] = owners[str(port["id"])]

	print("STANDINGS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

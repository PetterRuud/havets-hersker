extends SceneTree

# FUN_000aa0d0 and the round end at 0xaa3c0: the three goals, a nation out of the game, and
# the computer's surrender FUN_0012af00.
func _world() -> World:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 3
	world.fleets.append({"id": "fleet-g", "name": "G", "port_id": "", "anchor": Vector2(world.ports[0]["map"]), "lane": [], "ships": [{"type": "brig", "crew": 40, "guns": 4, "gun_type": 1, "shot": 40, "provisions": 400, "cargo": {}}]})
	return world


func _initialize() -> void:
	var failed := []

	# Ports: the first to hold the number wins, the human before a computer.
	var world := _world()
	world.goal = Balance.GOAL_PORTS
	world.goal_ports = 3
	world._round_end()
	if world.game_over:
		failed.append("ended with no goal met")
	for index in 3:
		world.ports[index]["owner"] = "player"
	world._round_end()
	if not world.game_over or str(world.reports[-1]["title"]) != world.say(["news", "TitleWinner", world.captain]) or not str(world.reports[-1]["body"]).contains("framtredende"):
		failed.append("ports win %s" % [world.reports])

	# A computer can win too.
	world = _world()
	world.goal = Balance.GOAL_PORTS
	world.goal_ports = 3
	var taken := 0
	for port in world.ports:
		if taken < 3:
			port["owner"] = "spain"
			taken += 1
	world._round_end()
	if not world.game_over or not str(world.reports[-1]["body"]).contains("slått deg"):
		failed.append("computer win")

	# Wealth.
	world = _world()
	world.goal = Balance.GOAL_WEALTH
	var top := 0
	for owner in world.nations.keys():
		top = maxi(top, world.total_wealth(owner))
	world.goal_wealth = top + 2000000
	world.gold = 0
	world._round_end()
	if world.game_over:
		failed.append("rich too soon")
	world.gold = world.goal_wealth
	world._round_end()
	if not world.game_over or not str(world.reports[-1]["body"]).contains("rikdom"):
		failed.append("wealth win")

	# A nation with no ports and fleets is out: its name goes, the town takes nothing, and
	# the count enters the score. Its treaties end.
	world = _world()
	var france: Dictionary = world.nations["france"]
	for port in world.ports:
		if str(port["owner"]) == "france":
			port["owner"] = "spain"
	FleetAI.nation_fleets(france).clear()
	Diplomacy.sign_treaty(world, "spain", "france", "peace")
	world._round_end()
	if world.nations.has("france") or world.nations_beaten != 1 or world.game_over:
		failed.append("france not out")
	if Diplomacy.has(world, "spain", "peace", "france"):
		failed.append("treaty with the fallen")
	if Balance.rank_step(2000000, 3, 50, Balance.GOAL_WORLD, 1) <= Balance.rank_step(2000000, 3, 50):
		failed.append("beaten nations do not raise the score")
	if Balance.rank_step(9000000, 3, 50, Balance.GOAL_WEALTH) <= Balance.rank_step(9000000, 3, 50, Balance.GOAL_PORTS):
		failed.append("wealth goal exponent")

	# Surrender: from month 24, far behind in ports with P over half the map, under world
	# rule only and not when leading. The ports go to the town.
	world = _world()
	world.price_word = 30
	var count := 0
	for port in world.ports:
		if count == 0:
			port["owner"] = "portugal"
		elif str(port["owner"]) != "neutral" or count < world.ports.size():
			port["owner"] = "spain"
		count += 1
	world.nations["spain"]["gold"] = 90000000
	world.nations["portugal"]["gold"] = 0
	world.nations["france"]["gold"] = 0
	if not world.gives_up("portugal"):
		failed.append("portugal holds on")
	if world.gives_up("player"):
		failed.append("human surrenders")
	world.price_word = 20
	if world.gives_up("portugal"):
		failed.append("gave up before month 24")
	world.price_word = 30
	world.goal = Balance.GOAL_PORTS
	if world.gives_up("portugal"):
		failed.append("gave up under another goal")
	world.goal = Balance.GOAL_WORLD
	var first: Dictionary = world.ports[0]
	world._round_end()
	if world.nations.has("portugal") or str(first["owner"]) != "neutral":
		failed.append("surrender %s" % first["owner"])

	# World rule: every nation gone and a port held wins; the top rank opens only then.
	world = _world()
	world.ports[0]["owner"] = "player"
	world.rank_index = 6
	world.score_bank = 600000
	world.update_rank()
	if world.rank_index != 6:
		failed.append("top rank too soon")
	for owner in world.nations.keys():
		world._remove_nation(owner)
	world._round_end()
	if not world.game_over or not str(world.reports[-1]["body"]).contains("verdensherredømme") or world.rank_index != 7:
		failed.append("world win, rank %d" % world.rank_index)

	# The human with nothing left loses.
	world = _world()
	world.fleets.clear()
	for port in world.ports:
		if str(port["owner"]) == "player":
			port["owner"] = "neutral"
	world._round_end()
	if not world.game_over or not str(world.reports[-1]["body"]).contains("ingen havner"):
		failed.append("human loss")
	# Hot seat: 1.3's round end (0x8f200) tests the nation whose round it was (0x8f221) and then
	# only the nations not played by a human (0x8f240, 0x948c0). A human away from the chair is
	# never the computer winner ([TextComputerWinner]); each wins at their own round's end, with
	# the human's words (0x8efa0, 0x7b180).
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var computer_won := func(reports: Array) -> bool:
		return reports.any(func(report: Dictionary) -> bool: return str(report.get("body", "")) == world.say(["news", "TextComputerWinner"]))
	world = World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5, "seats": [0, 2], "names": {2: "Bjarne"}, "level": 1})
	world.goal = Balance.GOAL_PORTS
	world.goal_ports = world.ports_held("player") + 1
	for port in world.ports:
		if world.ports_held("spain") < world.goal_ports and str(port["owner"]) not in ["player", "spain"]:
			port["owner"] = "spain"
	world.reports.clear()
	world._seat_month()
	world._round_end()
	if world.game_over or computer_won.call(world.reports):
		failed.append("a human away from the chair won as the computer")
	Seats.next(world)
	world.reports.clear()
	world._round_end()
	if not world.game_over or world.winner != "player" or world.captain != "Bjarne" or str(world.reports[-1]["title"]) != world.say(["news", "TitleWinner", "Bjarne"]):
		failed.append("the second human's win at their round's end: %s" % str(world.reports))
	# The first seat's goal is tested as its round ends (World._human_round_over runs the round end,
	# 1.3 0x8f200 from the cursor's step), before the second plays.
	world = World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5, "seats": [0, 2], "level": 1})
	world.goal = Balance.GOAL_PORTS
	world.goal_ports = world.ports_held("player")
	world.reports.clear()
	world._human_round_over()
	if not world.game_over or world.winner != "player" or str(world.reports[-1]["title"]) != world.say(["news", "TitleWinner", world.captain]) or computer_won.call(world.reports):
		failed.append("the first human's win at their round's end: %s" % str(world.reports))
	print("GAME GOALS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

extends SceneTree

# FUN_0014c030: every new game rolls the ports again after the map has loaded.
var failed := 0


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failed += 1
		print("FAIL ", what)


func _sites(port: Dictionary) -> int:
	return (port["plots"] as Array).filter(func(good): return str(good) != "").size()


func _game(level: int, seed_number: int) -> World:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"level": level, "map": 0, "seed": seed_number})
	return world


func _initialize() -> void:
	var world := _game(2, 7)
	var home := world.port_by_id("portsmouth")
	# FUN_0014ac40 and FUN_001498d0: three sites of each product, the town's, and a quarter of
	# their output in stock. Portsmouth makes goods 4 and 11, so 10 and 4 as the map holds.
	_expect(_sites(home) == 6, "a nation's port has six sites")
	_expect((home["plot_owners"] as Array).filter(func(o): return str(o) == "neutral").size() == 6, "they are the town's")
	var made: Array = home["produces"]
	_expect(int(home["warehouse"][made[0]]) == 10 and int(home["warehouse"][made[1]]) == 4, "the town's stock")
	# FUN_001499e0.
	_expect(bool(home["closed"]) and int(home["harbor_fee"]) == 40, "a nation's port is closed with a fee of 40")
	for hull in Balance.YARD_HULLS:
		_expect(world.hull_ready("portsmouth", hull), "every hull ready at home: " + hull)
	# FUN_00149660: Portsmouth needs 9000 men, past size 9, so it is size 10.
	_expect(int(home["fort_cannons"]) == 10 and int(home["fort_shot"]) == 400 and int(home["fort_garrison"]) == 150, "a nation's fort")
	_expect(int(home["town_level"]) == 10 and int(home["population"]) == 10100, "the town's size")
	for port in world.ports:
		if str(port["owner"]) != "neutral":
			continue
		_expect(not bool(port["closed"]) and int(port["harbor_fee"]) == 0, "a neutral port is open and free")
		_expect(_sites(port) >= 2, "a neutral town has a site of each product")
		var size := int(port["fort_level"])
		var least := 6 if bool(port["has_shipyard"]) else 2
		_expect(size >= least and size <= 10, "a neutral fort's size: %d" % size)
		var men := int(port["fort_garrison"])
		var floor_men := 140 if bool(port["has_shipyard"]) else 90
		_expect(men >= floor_men and men < floor_men + 100, "the garrison follows the level: %d" % men)
		if bool(port["has_shipyard"]):
			_expect((port["yard_work"] as Dictionary).values().count(1) == 1, "one hull ready in a neutral yard")
		_expect(world.spare_workforce(port) == 0 or int(port["town_level"]) in [1, 10], "a town has no spare workforce")
	# FUN_00149340: fifty places with sea all round.
	# FUN_001499e0 → FUN_000d24a0: every nation 0..3 starts 255 months away from every port.
	for port in world.ports:
		var away: Dictionary = port.get("months_away", {})
		_expect(away.size() == 4 and away.values().all(func(v): return int(v) == 255), "months away start at 255")
	_expect(world.treasures.size() == 50, "fifty treasures")
	for place in world.treasures:
		# 1.3 0xd17a2..0xd17b5: a direction random(8) and a sub-step 1 or 2, off the centre.
		_expect(place.size() == 4 and int(place[2]) in range(8) and int(place[3]) in [1, 2], "a treasure's point in its cell")
		for dx in range(-1, 2):
			for dy in range(-1, 2):
				_expect(world._sea_open(Vector2i(int(place[0]) + dx, int(place[1]) + dy)), "treasure in open water")
	# FUN_0014aef0: the kind stays and the picture changes from game to game.
	var other := _game(2, 8)
	var moved := 0
	for index in world.ports.size():
		var a := int(world.ports[index]["town"])
		var b := int(other.ports[index]["town"])
		_expect(a / 10 == b / 10, "a town keeps its kind")
		moved += 1 if a != b else 0
	_expect(moved > 0, "the pictures differ between games")
	# 0x81aeb: who may burn.
	var lots := home["plot_owners"] as Array
	Diplomacy.clear_treaties(world)
	lots[0] = "france"
	lots[1] = "player"
	home["owner"] = "france"
	_expect(not world.may_burn(home, 0) and world.may_burn(home, 1), "in a foreign port only one's own")
	home["owner"] = "player"
	_expect(world.may_burn(home, 0), "in one's own port any site")
	Diplomacy.sign_treaty(world, "player", "france", "peace")
	_expect(not world.may_burn(home, 0), "but not a peace partner's")
	# FUN_00157bc0: good land first, any free lot once there is none.
	var town := {}
	for port in world.ports:
		if str(port["owner"]) == "neutral" and (port["lot_flags"] as Array).has(0) and (port["lot_flags"] as Array).any(func(f): return int(f) != 0):
			town = port
			break
	var france: Dictionary = world.nations["france"]
	france["gold"] = 90000000
	var budget := [90000000]
	var free_good := 0
	var plain_free := 0
	for index in (town["plots"] as Array).size():
		if str(town["plots"][index]) == "":
			free_good += 1 if int(town["lot_flags"][index]) != 0 else 0
			plain_free += 1 if int(town["lot_flags"][index]) == 0 else 0
	var good_id := str(town["produces"][0])
	ProductionAI.build_sites(world, "france", town, good_id, budget, free_good)
	var on_good := 0
	var on_plain := 0
	for index in (town["plots"] as Array).size():
		if str(town["plot_owners"][index]) == "france":
			on_good += 1 if int(town["lot_flags"][index]) != 0 else 0
			on_plain += 1 if int(town["lot_flags"][index]) == 0 else 0
	_expect(on_good == free_good and on_plain == 0, "good land fills first: %d of %d, %d plain" % [on_good, free_good, on_plain])
	ProductionAI.build_sites(world, "france", town, good_id, budget, 1)
	var more := (town["plot_owners"] as Array).filter(func(o): return str(o) == "france").size()
	_expect(plain_free == 0 or more == free_good + 1, "then a plain lot")
	# FUN_00109fa0: the bar is the rate out of 10, and a town under fire works at a fifth.
	var at_full := world.site_productivity(home, 2) if str(home["plots"][2]) != "" else -1
	for index in (home["plots"] as Array).size():
		if str(home["plots"][index]) != "":
			at_full = world.site_productivity(home, index)
			_expect(at_full >= 50 and at_full <= 100, "a site's productivity: %d" % at_full)
			home["under_attack"] = 4
			_expect(world.site_productivity(home, index) < at_full, "a town under fire makes less")
			break
	# +0x161 and FUN_001091d0: a town's output is worth something to any attacker.
	home["under_attack"] = 0
	world.production_step()
	_expect(int(home["output_rate"]) > 0 and Planner.town_output(world, home) > 0, "the town's output has a value")
	home["under_attack"] = 4
	# FUN_0012d9d0: no repair for four steps after a hit.
	home["fort_damage"] = 40
	home["fort_repairing"] = true
	for step in 4:
		FortAI.repair_step(world)
	_expect(int(home["fort_damage"]) == 40 and int(home.get("under_attack", 0)) == 0, "a fort under fire mends nothing")
	FortAI.repair_step(world)
	_expect(int(home["fort_damage"]) < 40, "then it mends")
	# FUN_0012e180: a computer fleet pays the fee each week, or leaves; the human collects it.
	var dock := {"owner": "france", "port_id": str(home["id"]), "ships": [{"type": "brig"}, {"type": "brig"}]}
	home["owner"] = "player"
	home["harbor_fee"] = 40
	france["gold"] = 1000
	world.computer_harbor_fee(dock, home)
	_expect(int(france["gold"]) == 920 and world.fees_due == 80, "the fee goes to the human's book")
	france["gold"] = 10
	world.computer_harbor_fee(dock, home)
	_expect(str(dock["port_id"]) == "", "a fleet that can't pay leaves")
	france["gold"] = 90000000
	home["owner"] = "player"
	# FUN_0010a840: an out nation's port opens and its sites go to the town.
	var paris := {}
	for port in world.ports:
		if str(port["owner"]) == "france":
			paris = port
	world._remove_nation("france")
	_expect(str(paris["owner"]) == "neutral" and not bool(paris["closed"]) and int(paris["harbor_fee"]) == 0, "an out nation's port is open and free")
	_expect(not (town["plot_owners"] as Array).has("france"), "its sites go to the town")
	# No lot in any town picture is out of reach: the one below the scroll's top stands left of it.
	var scenes: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/towns.json"))["scenes"]
	for scene in scenes:
		for cell in scene:
			var under: bool = float(cell[2]) - 54.0 >= 371.0 and float(cell[1]) + 31.5 > 100.0 and float(cell[1]) - 31.5 < 553.0
			_expect(not under, "a lot wholly under the scroll")
	# 1.3's MAP.INI: only Historisk has the real countries and a Chronik.
	var charts2: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var fantasy := World.new()
	fantasy.load_campaign("res://src/data/campaign.json")
	fantasy.apply_chart(charts2[1])
	_expect(not fantasy.has_chronicle and Balance.nation_names[1] == "Kreuzheim", "a made-up map's nations")
	_expect(Balance.flag_film("player") == "sanim9" and Balance.flag_film("pirates") == "sanim5", "its flag films")
	var north := World.new()
	north.load_campaign("res://src/data/campaign.json")
	north.apply_chart(charts2[10])
	_expect(north.ports.size() == 26 and Balance.nation_names[1] == "Sverige" and Balance.flag_film("france") == "sanim6", "the northern map")
	_expect(str(north.goods["cotton"]["name"]) == "fisk" and Balance.site_output[3] == 4, "its goods")
	# 0xcb61d: the harbor's picture is the town's level halved, as it stands now, on every map.
	var harbor: Node = preload("res://src/view/port/harbor.gd").new()
	for stage: Vector2i in [Vector2i(0, 1), Vector2i(5, 3), Vector2i(8, 4), Vector2i(10, 5), Vector2i(15, 7)]:
		north.ports[0]["town_level"] = stage.x
		_expect(str(harbor.picture_path(north, north.ports[0])).contains("hback%d" % stage.y), "a town of level %d has harbor %d" % [stage.x, stage.y])
	harbor.free()
	var named := {}
	north.name_ship(named, "france")
	_expect(str(named.get("name", "")) == "Lybska Örn", "the second nation's ships are Swedish here")
	north.name_ship(named, "france")
	_expect(str(named.get("name", "")) == "Mars", "and take the next name")
	# TimeFact 50: a round is half a month, and pay, taxes and fees are halved.
	north.new_game(charts2[10], {"seed": 3})
	_expect(north.year == 1500, "it starts in 1500: %d" % north.year)
	var first_month := north.month
	north._turn_the_calendar()
	north._turn_the_calendar()
	_expect(north.month == first_month + 1 and Balance.timed(100) == 50 and Planner.route_least(5000) == 625, "half a month a round")
	fantasy.apply_chart(charts2[1])
	_expect(Balance.flag_sheet("_small").ends_with("flags_small_x.png"), "its flags")
	fantasy.apply_chart(charts2[0])
	_expect(fantasy.has_chronicle and Balance.nation_names[1] == "Frankrike", "Historisk's nations")
	# FUN_001499e0 and FUN_00149e00 after the reseed: a nation's port is full and at 20 and 50; any
	# other's pools and two bytes are rolled per game, not once at the map's load.
	var first := _game(2, 7)
	var second := _game(2, 8)
	var differ := 0
	for index in first.ports.size():
		var a: Dictionary = first.ports[index]
		var b: Dictionary = second.ports[index]
		if str(a["owner"]) != "neutral":
			_expect(int(a["price_byte"]) == 20 and int(a["market_byte"]) == 50 and int(a["sailors"]) == 100 and int(a["provision_pool"]) == 5000, "%s is a nation's port" % a["name"])
			continue
		_expect(int(a["price_byte"]) < 100 and int(a["sailors"]) < 100 and int(a["provision_pool"]) < 1000, "%s rolls in range" % a["name"])
		if a["price_byte"] != b["price_byte"] or a["sailors"] != b["sailors"] or a["provision_pool"] != b["provision_pool"]:
			differ += 1
	_expect(differ > 20, "two games share their neutral ports' rolls (%d differ)" % differ)
	print("port_roll: ", "OK" if failed == 0 else "%d failed" % failed)
	quit(1 if failed else 0)

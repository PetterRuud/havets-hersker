extends SceneTree

## FUN_000a9460 and what hangs off it: the fleet week, hunger, the crew, the mutiny, the weekly
## harbor fee, a full harbor, and the sites' age (FUN_0012b5e0, FUN_0012b3d0).

var failed := 0


func _initialize() -> void:
	_week()
	_hunger()
	_crew()
	_mutiny()
	_fee()
	_full_harbor()
	_sites()
	_debt()
	_towns()
	_unrest()
	_care()
	_morale_flag()
	_wear()
	_baltic()
	_money()
	_refit()
	print("fleet_week: ", "OK" if failed == 0 else "%d failed" % failed)
	quit(1 if failed > 0 else 0)


func _expect(condition: bool, text: String) -> void:
	if not condition:
		failed += 1
		print("FAILED: ", text)


func _world() -> World:
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 3})
	world.fleets = []
	world.reports.clear()
	return world


func _ship(world: World, crew := 100, provisions := 1000) -> Dictionary:
	var ship := {"type": "frigate", "cargo": {}, "sail": 0, "crew": crew, "provisions": provisions, "morale": 0, "guns": 0, "gun_type": 1, "shot": 0, "damage": 0, "leaks": 0}
	return ship


func _fleet(world: World, ships: Array, port_id := "") -> Dictionary:
	var fleet := {"id": "t", "name": "Test", "port_id": port_id, "dest_id": "", "ships": ships, "lane": [], "anchor": Vector2(40, 40)}
	world.fleets.append(fleet)
	return fleet


## A report made from NEWS.TXT's key (World.say), in whichever language the test runs.
func _said(world: World, key: String) -> bool:
	for report in world.reports:
		if _news_key(report) == key:
			return true
	return false


func _news_key(report: Dictionary) -> String:
	var made: Variant = World.kept(report, "body")
	return str(made[1]) if made is Array and (made as Array).size() > 1 and str(made[0]) == "news" else ""


func _week() -> void:
	var world := _world()
	var ship := _ship(world)
	var fleet := _fleet(world, [ship])
	var runs := 0
	for day in range(1, Balance.ROUND_STEPS + 1):
		world.step_in_round = day
		var before := int(ship["provisions"])
		world.ship_step(fleet)
		if int(ship["provisions"]) != before:
			runs += 1
	_expect(runs == 4, "64 steps hold four fleet weeks, had %d" % runs)
	_expect(int(ship["provisions"]) == 600, "a week eats the crew's number, had %d" % int(ship["provisions"]))
	_expect(int(ship["morale"]) == 4, "morale rises 1 a week at sea, had %d" % int(ship["morale"]))


func _hunger() -> void:
	var world := _world()
	var food := _ship(world, 100, 50)
	food["cargo"] = {"food": 2}
	var fleet := _fleet(world, [food])
	world.fleet_week(fleet, true)
	_expect(int(food["provisions"]) == 750 and int(food["cargo"]["food"]) == 1, "the crew breaks open a load for 750")
	_expect(_said(world, "WarenPluendern"), "[WarenPluendern]")
	world = _world()
	var short := _ship(world, 100, 40)
	fleet = _fleet(world, [short])
	world.fleet_week(fleet, true)
	_expect(int(short["crew"]) == 40 or int(short["crew"]) == 32, "those who could eat live, had %d" % int(short["crew"]))
	world = _world()
	var pair := [_ship(world, 100, 0), _ship(world, 100, 1000)]
	fleet = _fleet(world, pair)
	world._hunger_step(fleet, pair[0])
	_expect(int(pair[0]["provisions"]) == 500 and int(pair[1]["provisions"]) == 500, "the fleet shares out its stores")
	world = _world()
	var empty := _ship(world, 100, 0)
	fleet = _fleet(world, [empty])
	world.fleet_week(fleet, true)
	_expect((fleet["ships"] as Array).is_empty() and _said(world, "VVerpflegung"), "[VVerpflegung]")


func _crew() -> void:
	var world := _world()
	var spec: Dictionary = world.ships["frigate"]
	var least := int(spec["crew_min"])
	var ship := _ship(world, least, 100000)
	world._crew_step(ship, spec)
	_expect(int(ship["crew"]) == least * 4 / 5, "at the least crew a fifth goes")
	var few := _ship(world, 1, 100000)
	var fleet := _fleet(world, [few])
	world.fleet_week(fleet, true)
	_expect((fleet["ships"] as Array).is_empty() and _said(world, "VBesatzung"), "[VBesatzung]")


func _mutiny() -> void:
	var world := _world()
	var ship := _ship(world)
	ship["morale"] = 98
	var fleet := _fleet(world, [ship])
	world.fleet_week(fleet, true)
	_expect((fleet["ships"] as Array).is_empty() and _said(world, "VMoral"), "[VMoral] at 99")
	world = _world()
	world.difficulty = 2
	ship = _ship(world)
	ship["morale"] = 98
	fleet = _fleet(world, [ship])
	world.fleet_week(fleet, true)
	_expect((fleet["ships"] as Array).size() == 1, "no mutiny below level 3")
	world = _world()
	world.price_word = 100
	ship = _ship(world)
	ship["morale"] = 98
	fleet = _fleet(world, [ship])
	var had := FleetAI.nation_fleets(world.pirates).size()
	world.fleet_week(fleet, true)
	if FleetAI.pirates_active(world):
		_expect(FleetAI.nation_fleets(world.pirates).size() == had + 1, "the ship goes to the pirates")
		_expect(int(ship["morale"]) == 0, "and its morale starts over")
		# 1.3 0x990e7..0x99170: with all 20 places taken, the smallest fleet under ten ships
		# loses its ships and takes the mutineers where they are.
		var rogues := FleetAI.nation_fleets(world.pirates)
		rogues.clear()
		for index in range(FleetAI.MAX_FLEETS):
			var crews: Array = []
			for count in range(3 if index == 7 else 10):
				crews.append(_ship(world))
			rogues.append({"id": "pirates-%d" % index, "owner": Planner.PIRATES, "name": "P", "port_id": "", "dest_id": "", "anchor": Vector2(400, 400), "ships": crews})
		ship = _ship(world)
		ship["morale"] = 98
		fleet = _fleet(world, [ship])
		world.fleet_week(fleet, true)
		var smallest: Dictionary = rogues[7]
		_expect((smallest["ships"] as Array).size() == 1 and smallest["ships"][0] == ship, "the smallest fleet is emptied for the mutineers")
		_expect(world.fleet_position(smallest) == world.fleet_position(fleet), "and set where they mutinied")
		_expect(rogues.size() == FleetAI.MAX_FLEETS, "no fleet past the twenty")


# 1.3 0x8e593..0x8e5a8 and 0x8e6f8: the morale flag at every level, its news only from the
# mutiny option on; a warned fleet with an order is shared out (0xdbd80) before the care test.
func _morale_flag() -> void:
	var world := _world()
	world.difficulty = 1
	var full := _ship(world, 100, 4000)
	var empty := _ship(world, 100, 0)
	full["morale"] = 79
	empty["morale"] = 79
	var fleet := _fleet(world, [full, empty])
	fleet["task"] = 1
	world.fleet_week(fleet, true)
	_expect(not _said(world, "Moral"), "no morale news under the mutiny level")
	# The stores go by men, and the men's even shares (0xebc80's fourth round, pool / open ships)
	# leave the first ship of the random start a few more.
	_expect(int(empty["provisions"]) > 1000 and int(full["provisions"]) > 1000, "the warned fleet is shared out (%d, %d)" % [int(full["provisions"]), int(empty["provisions"])])
	world = _world()
	full = _ship(world, 100, 4000)
	full["morale"] = 79
	fleet = _fleet(world, [full])
	fleet["task"] = 1
	world.fleet_week(fleet, true)
	_expect(_said(world, "Moral"), "the morale news at level 3")


## 1.3: no repair at damage 100 (0x98a66), the leaks spoiling the holds (0x993b0), the chopped
## sickness rate (0x98843) and the storm's short-crew flag (0x8e5d8..0x8e5ec).
func _wear() -> void:
	var world := _world()
	var wreck := _ship(world)
	wreck["damage"] = 100
	wreck["leaks"] = 1
	world._repair_step(wreck, {"has_shipyard": true})
	_expect(int(wreck["damage"]) == 100 and int(wreck["leaks"]) == 1, "no repair at damage 100")
	var dry := _ship(world)
	dry["cargo"] = {"cloth": 5}
	var leaky := _ship(world)
	leaky["leaks"] = 10
	leaky["cargo"] = {"cloth": 100000, "wine": 1}
	var lost := 0
	var largest := 0
	for week in range(400):
		var before := int(leaky["cargo"]["cloth"])
		world._leak_spoil(dry)
		world._leak_spoil(leaky)
		lost += before - int(leaky["cargo"]["cloth"])
		largest = maxi(largest, before - int(leaky["cargo"]["cloth"]))
	_expect(int(dry["cargo"]["cloth"]) == 5, "a ship with no leaks spoils nothing")
	_expect(lost > 0 and largest <= 9, "a leaking hold loses up to leaks - 1 a week, lost %d, at most %d" % [lost, largest])
	_expect(not (leaky["cargo"] as Dictionary).has("wine"), "an emptied hold is cleared")
	world.difficulty = 0
	_expect(world.crew_loss_rate(101) == 666, "the sickness rate is chopped, had %d" % world.crew_loss_rate(101))
	var least := int(world.ships["frigate"]["crew_min"])
	var seen := 0
	for attempt in range(30):
		world = _world()
		var ship := _ship(world, least + 1, 100000)
		var fleet := _fleet(world, [ship])
		fleet["storm"] = true
		world.fleet_week(fleet, true)
		if not (fleet["ships"] as Array).is_empty() and int(ship["crew"]) < least:
			seen += 1
			_expect(_said(world, "Besatzung"), "a storm that leaves the crew short warns")
	_expect(seen > 0, "a storm left a crew short at least once")


## Østersjøen, TimeFact 0.5: the care test's chop(TimeFact x 6) weeks (1.3 0xd63fa), the starving
## crew's crew + provisions - chop(crew x TimeFact) (0x98791), and XGOODS1.INI's three foods.
func _baltic() -> void:
	var world := _world()
	var fleet := _fleet(world, [_ship(world, 100, 400)])
	_expect(world.fleet_needs_care(fleet), "four weeks need care at TimeFact 1")
	Balance.time_fact = 0.5
	_expect(not world.fleet_needs_care(fleet), "four weeks are enough at TimeFact 0.5")
	var ship := _ship(world, 100, 20)
	var alone := _fleet(world, [ship])
	world._hunger_step(alone, ship)
	_expect(int(ship["crew"]) == 70, "the crew keeps what the stores fed, had %d" % int(ship["crew"]))
	Balance.time_fact = 1.0
	var mat := ""
	for good_id in world.goods.keys():
		if int(world.goods[good_id]["frame"]) == Balance.FOOD_FRAME:
			mat = good_id
	var foods: Array = world.goods.keys().filter(func(good_id: String) -> bool: return world.is_food(good_id))
	_expect(foods == [mat], "Mat alone is food on the usual maps, had %s" % str(foods))
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var north := World.new()
	for chart in charts:
		if float(chart.get("time_fact", 1.0)) == 0.5:
			north.new_game(chart, {"seed": 7, "level": 2})
	var frames: Array = north.goods.keys().filter(func(good_id: String) -> bool: return north.is_food(good_id)).map(func(good_id: String) -> int: return int(north.goods[good_id]["frame"]))
	frames.sort()
	_expect(frames == [1, 10, 15], "Østersjøen's foods are frames 1, 10 and 15, had %s" % str(frames))
	Balance.time_fact = 1.0


func _fee() -> void:
	var world := _world()
	var port: Dictionary = {}
	for candidate in world.ports:
		if str(candidate.get("owner", "")) != "player" and Balance.nation_index(str(candidate.get("owner", ""))) > 0:
			port = candidate
			break
	var fleet := _fleet(world, [_ship(world)], str(port["id"]))
	var due := world.harbor_due(fleet, port)
	world.gold = due * 2
	world.fleet_week(fleet, true)
	if due > 0:
		_expect(world.gold == due, "the fee is weekly")
		world.gold = 0
		world.fleet_week(fleet, true)
		_expect(str(fleet["port_id"]) == "" and _said(world, "Gebuehr"), "[Gebuehr] puts the fleet to sea")


func _full_harbor() -> void:
	var world := _world()
	var port_id := str(world.ports[0]["id"])
	var fleet := _fleet(world, [_ship(world)])
	for number in 4:
		_fleet(world, [_ship(world)], port_id)
	_expect(not world.harbor_full(fleet, port_id), "four fleets leave room")
	_fleet(world, [_ship(world)], port_id)
	_expect(world.harbor_full(fleet, port_id), "five fill the harbor")


func _sites() -> void:
	var world := _world()
	var port: Dictionary = world.ports[0]
	var good := str(world.goods.keys()[0])
	port["plots"][0] = good
	port["plot_owners"][0] = "player"
	world._age_sites()
	world._age_sites()
	_expect(int(port["plot_ages"][0]) == 1, "a site ages a month at a time")
	port["plot_ages"][0] = 120
	var fell := false
	for pass_number in 3000:
		world._decay_sites()
		if str(port["plots"][0]) == "":
			fell = true
			break
	_expect(fell and str(port["plot_ruins"][0]) == good, "an old site falls to a ruin")
	_expect(_said(world, "ProdOld"), "[ProdOld]")
	# 1.3 0x13860: the months away are 0 for an owner past 4, so in a closed port the town's
	# young sites stand, and a nation's that has never called there fall.
	_expect(world._site_decay_roll() == 600, "1.3 rolls random(600) at TimeFact 1")
	port["owner"] = "player"
	port["closed"] = true
	port["plots"][1] = good
	port["plot_owners"][1] = "neutral"
	port["plots"][2] = good
	port["plot_owners"][2] = "france"
	port["plot_ages"][1] = 0
	port["plot_ages"][2] = 0
	(port["months_away"] as Dictionary)["france"] = 255
	for pass_number in 3000:
		world._decay_sites()
	_expect(str(port["plots"][1]) == good, "the town's sites in a closed port stand")
	_expect(str(port["plots"][2]) == "", "an absent nation's site in a closed port falls")


func _debt() -> void:
	var world := _world()
	world.gold = -1000000
	var port: Dictionary = world.ports[0]
	port["owner"] = "player"
	port["fort_garrison"] = 100
	world.settle_debt()
	_expect(_said(world, "Dessert"), "[Dessert]")
	_expect(world.gold == 0, "the gold is 0 after an unsettled month")
	# 1.3 0x96f6b..0x970c4: one site a port a pass, so a debt of a site and a half closes one in
	# each of two ports, with one box for each port.
	world = _world()
	world.difficulty = 0
	for other in world.ports:
		other["fort_garrison"] = 0
		var owners: Array = other.get("plot_owners", [])
		for index in owners.size():
			if str(owners[index]) == "player":
				other["plots"][index] = ""
				owners[index] = ""
	var good := str(world.ports[5]["produces"][0])
	var cost := world.site_cost(good, false)
	for number in [5, 6]:
		var lots: Array = world.ports[number]["plots"]
		for index in 3:
			lots[index] = good
			world.ports[number]["plot_owners"][index] = "player"
	world.gold = -(cost * 3 / 2) * 8
	world.settle_debt()
	var left: Array = []
	for number in [5, 6]:
		left.append((world.ports[number]["plots"] as Array).slice(0, 3).count(good))
	_expect(left == [2, 2], "one site a port a pass, had %s" % str(left))
	var boxes := world.reports.filter(func(report: Dictionary) -> bool: return _news_key(report) == "ProdCost")
	_expect(boxes.size() == 2, "a box for each port, had %d" % boxes.size())


func _towns() -> void:
	var world := _world()
	var port: Dictionary = world.ports[0]
	var need := world.workforce_needed(port)
	port["population"] = need * 3
	world._people_step()
	_expect(int(port["population"]) < need * 3 * 93 / 100, "too many people leave")
	port["population"] = need / 3
	world._people_step()
	_expect(int(port["population"]) > need / 3 * 107 / 100, "work draws people")
	world.pirates["gold"] = 1000
	world.difficulty = 2
	world._pirate_income()
	_expect(int(world.pirates["gold"]) == 12000, "the pirates' income")
	world.pirates["gold"] = 500000
	world._pirate_income()
	_expect(int(world.pirates["gold"]) == 500000, "none past 500000")
	port["fort_morale"] = 50
	world._steady_garrisons()
	_expect(int(port["fort_morale"]) == 46, "a garrison steadies by 4")


func _unrest() -> void:
	var world := _world()
	var port: Dictionary = world.ports[0]
	port["owner"] = "player"
	port["closed"] = false
	port["population"] = world.workforce_needed(port)
	world.price_word = 0
	world.difficulty = 4
	_expect(world.port_unrest(port) == 0, "a busy town is calm")
	port["population"] = world.workforce_needed(port) * 2
	_expect(world.port_unrest(port) == 51, "the spare half counts, had %d" % world.port_unrest(port))
	port["closed"] = true
	_expect(world.port_unrest(port) == 53, "a closed port adds 2")
	world.price_word = 100
	port["months_away"] = {"player": 0, "france": 100, "spain": 8}
	var expected := 53 + 6 + 2 + 6
	_expect(world.port_unrest(port) == expected, "months away add up, had %d" % world.port_unrest(port))
	port["owner"] = "neutral"
	_expect(world.port_unrest(port) == 25, "a free town is held to 25")


func _care() -> void:
	var world := _world()
	var fleet := _fleet(world, [_ship(world, 100, 500)])
	_expect(world.fleet_needs_care(fleet), "five weeks of stores need care")
	fleet["ships"][0]["provisions"] = 2000
	_expect(not world.fleet_needs_care(fleet), "a sound fleet goes on")
	fleet["ships"][0]["damage"] = 60
	_expect(world.fleet_needs_care(fleet), "damage needs care")
	var wreck := _ship(world, 1, 1000)
	var sound := _ship(world, 200, 1000)
	var pair := _fleet(world, [wreck, sound])
	sound["crew"] = 1
	world._drop_wrecks(pair)
	_expect((pair["ships"] as Array).size() == 1, "a stuck computer fleet drops a ship")
	# 1.3 0xdbdd0: the leaking ship is marked before the pool, its men, stores and goods go to
	# the sound one, and a fleet that can sail is left alone.
	var holed := _ship(world, 100, 700)
	holed["leaks"] = int(world.ships["frigate"]["leak_max"])
	holed["cargo"] = {"cloth": 3}
	var whole := _ship(world, 100, 300)
	pair = _fleet(world, [holed, whole])
	world._drop_wrecks(pair)
	_expect((pair["ships"] as Array).size() == 1 and pair["ships"][0] == whole, "the holed ship is cast off")
	_expect(int(whole["crew"]) == 200 and int(whole["provisions"]) == 1000, "its men and stores go to the rest, had %d and %d" % [int(whole["crew"]), int(whole["provisions"])])
	_expect(int((whole["cargo"] as Dictionary).get("cloth", 0)) == 3, "and its goods")
	var sailing := _fleet(world, [_ship(world, 100, 300), _ship(world, 50, 300)])
	world._drop_wrecks(sailing)
	_expect(int(sailing["ships"][0]["crew"]) == 100 and int(sailing["ships"][1]["crew"]) == 50, "a fleet that can sail is not pooled")


func _money() -> void:
	var world := _world()
	var port: Dictionary = world.ports[0]
	for other in world.ports:
		other["owner"] = "neutral"
	port["owner"] = "player"
	port["population"] = 8000
	_expect(world.port_taxes() == 2000, "a quarter of the people")
	var good := ""
	for id in world.goods.keys():
		if int(world.goods[id].get("frame", 0)) == 1:
			good = id
	world.price_word = 0
	_expect(world.site_cost(good) == 20 * 800 / 80, "a site costs its output by price / 80, had %d" % world.site_cost(good))
	world.nations.values()[0]["known"] = ["seen"]
	_expect(not world.first_to_find("seen") and world.first_to_find("new"), "only the first finds a bonus")


## 1.3 0xe1470, the care step (FleetAI.care_step), after the chooser in phase 0.
func _refit() -> void:
	var world := _world()
	var owner := Balance.owner_for(1)
	var nation: Dictionary = world.nations[owner]
	var home: Dictionary = {}
	for port in world.ports:
		if str(port.get("owner", "")) == owner:
			home = port
			break
	nation["known"] = world.ports.map(func(port: Dictionary) -> String: return str(port["id"]))
	var spot := _open_water(world, home)
	var far: Dictionary = {}
	for port in world.ports:
		if port != home and (far.is_empty() or world.sea_distance(str(home["id"]), str(port["id"])) > world.sea_distance(str(home["id"]), str(far["id"]))):
			far = port
	# 0xe1581..0xe1592: with no mark (+0x254) it does nothing.
	var idle := {"id": "i", "name": "I", "role": Planner.ORDER_TRADE, "sell_id": "", "port_id": "", "dest_id": "", "lane": [], "anchor": spot, "ships": [_ship(world, 100, 2000)]}
	FleetAI.care_step(world, owner, idle)
	_expect((idle["lane"] as Array).is_empty() and not bool(idle.get("stranded", false)), "with no mark the care step does nothing")
	# 0xe161e..0xe1667: able to sail (0xd64f0) and in no need of care (0xd63f0), the course goes to the mark.
	var sound := {"id": "s", "name": "S", "role": Planner.ORDER_TRADE, "sell_id": str(home["id"]), "port_id": "", "dest_id": "", "lane": [], "anchor": spot, "ships": [_ship(world, 100, 2000)]}
	FleetAI.care_step(world, owner, sound)
	_expect(str(sound.get("dest_id", "")) == str(home["id"]), "a sound fleet sails for its mark")
	# 0xe166c..0xe1823: a worn fleet makes for a port it may enter that its stores reach, else the
	# nearest port, else waits; a refuge leaves the mark as it was.
	var worn := {"id": "w", "name": "W", "role": Planner.ORDER_TRADE, "sell_id": str(far["id"]), "port_id": "", "dest_id": "", "lane": [], "anchor": spot, "ships": [_ship(world, 100, 2000)]}
	worn["ships"][0]["damage"] = 60
	nation["fleets"] = [worn]
	FleetAI.care_step(world, owner, worn)
	_expect(str(worn.get("dest_id", "")) != "" or bool(worn.get("stranded", false)), "a worn fleet makes for a port or waits")
	_expect(str(worn.get("dest_id", "")) != str(far["id"]), "a worn fleet does not sail for its far mark")
	_expect(str(worn.get("sell_id", "")) == str(far["id"]), "the refuge leaves the mark")
	worn["stranded"] = true
	world._on_new_month()
	_expect(not bool(worn.get("stranded", false)), "the month clears the wait")
	nation["fleets"] = []


## The centre of an open sea cell next to the port's, on no port's point.
func _open_water(world: World, port: Dictionary) -> Vector2:
	var cell := world._sea_cell(Vector2(port["water"]))
	for dx in range(-1, 2):
		for dy in range(-1, 2):
			var next := cell + Vector2i(dx, dy)
			if next == cell or not world._sea_open(next):
				continue
			var centre := world._cell_center(next)
			var taken := false
			for other in world.ports:
				if world._on_point(other, Vector2i(centre.floor())):
					taken = true
			if not taken:
				return centre
	return Vector2(port["water"])

extends SceneTree

# The pirates from level 2 (0x213184): FUN_000124f0, the hired captain FUN_0012e2a0, and the
# privateer and patrol choosers FUN_00112110 and FUN_00012290.
func _world(level: int) -> World:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 8
	world.difficulty = level
	for port in world.ports:
		if str(port["id"]) not in world.discovered:
			world.discovered.append(str(port["id"]))
	return world


func _initialize() -> void:
	var failed := []

	# Level 0 has none: no captain is hired and none are founded.
	var world := _world(0)
	var home: Dictionary = world.ports[0]
	var at := Vector2(home.get("water", home["map"]))
	var piracy := {"id": "fleet-c", "name": "C", "task": FleetAI.ORDER_PIRACY, "port_id": "", "anchor": at, "lane": [], "ships": [_ship("frigate", 20)]}
	world.fleets.append(piracy)
	FleetAI.hire_captains(world)
	FleetAI.pirate_found(world)
	if world.fleet_by_id("fleet-c").is_empty() or not FleetAI.nation_fleets(world.pirates).is_empty():
		failed.append("pirates at level 0")

	# Level 2: the fleet goes to a named captain with the player as master.
	world = _world(2)
	home = world.ports[0]
	at = Vector2(home.get("water", home["map"]))
	piracy = {"id": "fleet-c", "name": "C", "task": FleetAI.ORDER_PIRACY, "port_id": "", "anchor": at, "lane": [], "ships": [_ship("frigate", 20)]}
	world.fleets.append(piracy)
	FleetAI.hire_captains(world)
	if not world.fleet_by_id("fleet-c").is_empty() or str(piracy["master"]) != "player" or str(piracy["name"]) != "Henry Morgan":
		failed.append("hire %s" % piracy)
	if not str(world.reports[-1]["body"]).contains("Henry Morgan"):
		failed.append("no hire news")
	world.reports.clear()

	# The captain spares its master's fleets and hunts others at odds above 6.
	var mine := {"id": "fleet-m", "name": "M", "port_id": "", "anchor": at + Vector2(2, 0), "lane": [], "ships": [_ship("fluyt", 2)]}
	world.fleets.append(mine)
	world.nations[Planner.PIRATES] = world.pirates
	if not FleetAI.war_target_fleet(world, Planner.PIRATES, piracy, FleetAI.PIRATE_ODDS).is_empty():
		failed.append("attacks its master")
	var spain := {"id": "spain-t", "owner": "spain", "name": "T", "role": 2, "port_id": "", "anchor": at + Vector2(2, 0), "lane": [], "ships": [_ship("fluyt", 2)]}
	(world.nations["spain"]["fleets"] as Array).append(spain)
	var prey := FleetAI.war_target_fleet(world, Planner.PIRATES, piracy, FleetAI.PIRATE_ODDS)
	if prey.is_empty() or prey["fleet"] != spain:
		failed.append("no prey")
	world.nations.erase(Planner.PIRATES)

	# Its share of the takings comes to the master, and a battle is reported.
	world.pirates["gold"] = 10000
	var gold := world.gold
	FleetAI._pay_master(world, piracy, 10000)
	if world.gold != gold + 5000 or int(world.pirates["gold"]) != 5000:
		failed.append("share %d" % world.gold)
	# 1.3 0x182b0: a computer master's half also leaves the pirates, though only the human's
	# settlement ever pays the account out.
	piracy["master"] = "spain"
	world.pirates["gold"] = 10000
	gold = world.gold
	FleetAI._pay_master(world, piracy, 10000)
	if world.gold != gold or int(world.pirates["gold"]) != 5000:
		failed.append("a computer master's share: pirates %d" % int(world.pirates["gold"]))
	piracy["master"] = "player"
	# 1.0 FUN_00114ee0's pirate branch: a good the port does not take still sells, at the mean price.
	var dock: Dictionary = world.ports[0]
	var own_good := str((dock.get("produces", []) as Array)[0])
	world.nations[Planner.PIRATES] = world.pirates
	var hold := {"id": "p-h", "ships": [{"type": "fluyt", "cargo": {own_good: 10}}]}
	var before_sale := int(world.pirates["gold"])
	FleetAI.dump_all(world, Planner.PIRATES, hold, dock)
	world.nations.erase(Planner.PIRATES)
	var mean := Balance.goods_price(int(world.goods[own_good]["base_price"]), world.price_word)
	var sold := int(world.pirates["gold"]) - before_sale
	if world.cargo_amount(hold, own_good) != 0 or sold <= 0 or (world.unit_sell_price(dock, own_good, Planner.PIRATES) <= 0 and sold != mean * 10):
		failed.append("the pirates kept a good the port does not take (sold %d)" % sold)

	# Pirate fleets are in the others' sights, and may enter only some ports.
	var raider := {"id": "france-w", "owner": "france", "name": "W", "role": 3, "port_id": "", "anchor": at, "lane": [], "ships": [_ship("frigate", 20), _ship("frigate", 20)]}
	if FleetAI.war_target_fleet(world, "france", raider).is_empty():
		failed.append("pirates out of sight")
	var neutral: Dictionary = {}
	var foreign: Dictionary = {}
	for port in world.ports:
		if str(port["owner"]) == "neutral" and neutral.is_empty():
			neutral = port
		if str(port["owner"]) == "spain":
			foreign = port
	if not FleetAI.may_enter(neutral, Planner.PIRATES, world.pirates) or FleetAI.may_enter(foreign, Planner.PIRATES, world.pirates):
		failed.append("pirate entry")
	if not FleetAI.may_enter(home, Planner.PIRATES, world.pirates, "player"):
		failed.append("master's port shut")
	# 1.3 0x9a970 / 0x9a9e0: a closed neutral port shuts the pirates out, the player's port is shut
	# to them open or closed, and the master's stays open to its own captain even when closed.
	var neutral_was: bool = bool(neutral.get("closed", false))
	var home_was: bool = bool(home.get("closed", false))
	neutral["closed"] = true
	home["closed"] = true
	if FleetAI.may_enter(neutral, Planner.PIRATES, world.pirates):
		failed.append("a closed neutral port let the pirates in")
	if FleetAI.may_enter(home, Planner.PIRATES, world.pirates):
		failed.append("the player's closed port let the pirates in")
	if not FleetAI.may_enter(home, Planner.PIRATES, world.pirates, "player"):
		failed.append("the master's closed port shut its own captain out")
	neutral["closed"] = neutral_was
	home["closed"] = home_was

	# A founded pirate takes a finished hull, a name and guns.
	world.pirates["gold"] = 200000
	neutral["has_shipyard"] = true
	neutral["yard_work"] = {"frigate": 1}
	FleetAI.pirate_found(world)
	var founded: Dictionary = FleetAI.nation_fleets(world.pirates)[-1]
	if founded == piracy or str(founded["name"]) != "Blackbeard" or int(founded["ships"][0].get("guns", 0)) <= 0:
		failed.append("founded %s" % founded)
	# And goes to sea on its own for a month.
	for day in 40:
		world.tick_step()
		world.reports.clear()
	if world.nations.has(Planner.PIRATES):
		failed.append("pirates left in nations")

	# The privateer: with prey about it heads for a port near it; its own first.
	world = _world(0)
	# At sea off any port's point: on one it may enter, 1.3's move would berth it first (0x8e2dc).
	var privateer := {"id": "fleet-p", "name": "P", "task": FleetAI.ORDER_PRIVATEER, "port_id": "", "anchor": _open_water(world, world.ports[0]), "lane": [], "ships": [_ship("frigate", 20)]}
	world.fleets.append(privateer)
	FleetAI.player_orders(world)
	if str(privateer.get("dest_id", "")) == "" and not bool(privateer.get("waiting", false)):
		failed.append("privateer idle")

	# The patrol wanders a cell around its post, and turns for port when in need.
	world = _world(0)
	var post := Vector2(world.ports[0].get("water", world.ports[0]["map"]))
	var watch := {"id": "fleet-w", "name": "W", "task": FleetAI.ORDER_PATROL, "port_id": "", "anchor": post, "lane": [], "ships": [_ship("brig", 4)]}
	world.fleets.append(watch)
	FleetAI.player_orders(world)
	if (watch["lane"] as Array).size() < 2:
		failed.append("patrol stays put")
	else:
		var end: Vector2 = watch["lane"][-1]
		if end.distance_to(post) > world.sea_cell * 3.0:
			failed.append("patrol strayed %f" % end.distance_to(post))
	if world.fleet_needs_care(watch):
		failed.append("healthy patrol needs port")
	watch["ships"][0]["damage"] = 60
	if not world.fleet_needs_care(watch):
		failed.append("damaged patrol stays")
	watch["ships"][0]["damage"] = 0
	watch["ships"][0]["provisions"] = 40
	if not world.fleet_needs_care(watch):
		failed.append("hungry patrol stays")

	# 1.3 0xda3d0: with no fleet left and no corvette or brig for the founder, the fallback takes a
	# frigate (then a corvette, then a brig) from the last port down that the pirates may enter.
	world = _world(2)
	world.pirates["gold"] = 200000
	for port in world.ports:
		port["yard_work"] = {}
	var early: Dictionary = {}
	var late: Dictionary = {}
	for port in world.ports:
		if str(port.get("owner", "")) == "neutral" and not bool(port.get("closed", false)):
			if early.is_empty():
				early = port
			late = port
	for port in [early, late]:
		port["has_shipyard"] = true
		port["yard_work"] = {"frigate": 1}
	FleetAI.pirate_refound(world)
	var fleets_now := FleetAI.nation_fleets(world.pirates)
	if fleets_now.size() != 1 or str(fleets_now[0]["port_id"]) != str(late["id"]) or str(fleets_now[0]["ships"][0]["type"]) != "frigate" or int(fleets_now[0]["ships"][0].get("guns", 0)) <= 0:
		failed.append("fallback founded %s at %s" % [fleets_now, late["id"]])
	# With a fleet in the pirates' slots, only the founder runs, and it takes no frigate.
	FleetAI.pirate_refound(world)
	if FleetAI.nation_fleets(world.pirates).size() != 1:
		failed.append("fallback ran with a fleet held")
	if world.nations.has(Planner.PIRATES):
		failed.append("pirates left in nations after the fallback")
	print("PIRATES " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _ship(hull: String, guns: int) -> Dictionary:
	var crew: int = {"fluyt": 40, "frigate": 200, "brig": 40}[hull]
	return {"type": hull, "crew": crew, "guns": guns, "gun_type": 2, "shot": guns * 25, "morale": 0, "provisions": crew * 20, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}


## The centre of an open sea cell next to the port's, on no port's point.
func _open_water(world: World, port: Dictionary) -> Vector2:
	var cell := world._sea_cell(Vector2(port.get("water", port["map"])))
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
	return Vector2(port.get("water", port["map"]))

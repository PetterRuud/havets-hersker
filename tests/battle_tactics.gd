extends SceneTree

# FUN_00020e80, the computer's tactics: the side word, the ship flags, the table of orders.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 2
	var failed := []
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"]))

	# Masks: every group named must meet the ship.
	if not BattleSim.mask_meets(0xc1, 0x80 | 8 | 1) or BattleSim.mask_meets(0xc1, 0x80 | 8) or BattleSim.mask_meets(0xc1, 0x20 | 8 | 1):
		failed.append("mask c1")
	if not BattleSim.mask_meets(0xf0, 0x20 | 0x10) or BattleSim.mask_meets(0xf0, 0x20 | 8):
		failed.append("mask f0")
	if BattleSim.mask_meets(0, 0xff):
		failed.append("empty mask")

	# Even fleets: level 4, everyone attacks. A much stronger fleet: level 16.
	var even := BattleSim.setup(world, _fleet(at, 3, "frigate"), "spain", _fleet(at, 3, "frigate"), "france")
	if even.side_word(0) != 0x44 or even.side_word(1) != 0x24:
		failed.append("even words %x %x" % [even.side_word(0), even.side_word(1)])
	var big := BattleSim.setup(world, _fleet(at, 7, "galleon"), "spain", _fleet(at, 1, "brig"), "france")
	if big.side_word(0) != 0x50 or big.side_word(1) != 0x21:
		failed.append("big words %x %x" % [big.side_word(0), big.side_word(1)])
	var pirate := BattleSim.setup(world, _fleet(at, 1, "brig"), Planner.PIRATES, _fleet(at, 1, "brig"), "france")
	if pirate.side_word(0) != 0xdf:
		failed.append("pirate word %x" % pirate.side_word(0))

	# Row 0x50: a full crew with big guns boards, the rest attack.
	var unit: Dictionary = big.units[0]
	unit["ship"]["crew"] = big._crew_max(unit["ship"])
	if big.ship_order(unit, BattleSim.SIDE_ROWS[0x50]) != BattleSim.BOARD:
		failed.append("full crew does not board: %x" % big.ship_flags(unit))
	var thin: Dictionary = big.units[1]
	thin["ship"]["crew"] = 200
	if big.ship_order(thin, BattleSim.SIDE_ROWS[0x50]) != BattleSim.ATTACK:
		failed.append("thin crew boards")
	# A boarding order sticks.
	thin["ai_order"] = BattleSim.BOARD
	if big.ship_order(thin, BattleSim.SIDE_ROWS[0x44]) != BattleSim.BOARD:
		failed.append("board not kept")
	thin.erase("ai_order")
	# Out of shot it rams.
	thin["ship"]["shot"] = 0
	if big.ship_order(thin, BattleSim.SIDE_ROWS[0x44]) != BattleSim.RAM:
		failed.append("no shot does not ram")

	# Row 0x21, a hopeless defender: every ship guards, and with no one to guard flees.
	var lone: Dictionary = big.side_units(1)[0]
	if big.ship_order(lone, BattleSim.SIDE_ROWS[0x21]) != BattleSim.GUARD:
		failed.append("hopeless ship order %d" % big.ship_order(lone, BattleSim.SIDE_ROWS[0x21]))
	big.tick()
	if str(lone["order"].get("kind", "")) != "flee":
		failed.append("lone ship %s" % lone["order"])
	# A treasure ship flees and a friend guards it.
	var convoy := _fleet(at, 2, "fluyt")
	convoy["ships"][0]["guns"] = 4
	convoy["ships"][0]["cargo"] = {"metal": 3}
	var hunted := BattleSim.setup(world, _fleet(at, 7, "galleon"), "spain", convoy, "france")
	var treasure: Dictionary = hunted.side_units(1)[0]
	if hunted.ship_flags(treasure) & 6 != 6:
		failed.append("treasure flags %x" % hunted.ship_flags(treasure))
	hunted.tick()
	if int(treasure.get("ai_order", 0)) != BattleSim.FLEE or str(treasure["order"].get("kind", "")) != "flee":
		failed.append("treasure order %s" % treasure["order"])
	var escort: Dictionary = hunted.side_units(1)[1]
	if str(escort["order"].get("kind", "")) != "guard":
		failed.append("escort %s" % escort["order"])
	# 1.3 0x586a7: far from its friend the guard turns back and fires on nobody; close by it fires
	# on the enemy nearest itself among those within its range of the friend.
	var friend: Dictionary = hunted.units[int(escort["order"]["friend"])]
	escort["pos"] = Vector2(friend["pos"]) + Vector2(hunted.gun_range(escort), 0)
	escort["target"] = -1
	hunted._obey(hunted.units.find(escort))
	if not bool(escort["order"].get("away", false)) or int(escort.get("target", -1)) >= 0:
		failed.append("a guard far from its friend still fired (%s, target %s)" % [escort["order"], escort.get("target", -1)])

	# With a fort nobody boards, rams or guards.
	var port: Dictionary = world.ports[1]
	port["fort_level"] = 4
	port["fort_cannons"] = 10
	port["fort_garrison"] = 200
	port["fort_shot"] = 300
	var siege := BattleSim.setup(world, _fleet(at, 3, "frigate"), "spain", {}, "france", port)
	var besieger: Dictionary = siege.units[0]
	besieger["ship"]["crew"] = siege._crew_max(besieger["ship"])
	if siege.ship_order(besieger, BattleSim.SIDE_ROWS[0x50]) != BattleSim.ATTACK:
		failed.append("besieger boards")
	besieger["ship"]["shot"] = 0
	if siege.ship_order(besieger, BattleSim.SIDE_ROWS[0x50]) != BattleSim.FLEE:
		failed.append("besieger without shot stays")

	# Ships on diagonal neighbour cells are alongside, so an unarmed fight ends.
	var a := {"pos": Vector2(100, 100)}
	var b := {"pos": Vector2(115, 130)}
	if not siege._alongside(a, b):
		failed.append("diagonal cells not alongside")

	# A whole battle: the hopeless defenders leave, so nothing sinks them all.
	var run := BattleSim.fight(world, _fleet(at, 7, "galleon"), "spain", _fleet(at, 2, "brig"), "france")
	if run.result != BattleSim.ATTACKER_WON:
		failed.append("run result %d" % run.result)
	# FUN_00020eb0: a fort that is no pirate takes the human's white flag, and the two flags end the
	# fight as the truce (100).
	var truce_port: Dictionary = world.ports[2]
	truce_port["fort_level"] = 4
	truce_port["fort_cannons"] = 10
	truce_port["fort_garrison"] = 200
	truce_port["fort_shot"] = 300
	var parley := BattleSim.setup(world, _fleet(at, 2, "frigate"), "player", {}, "france", truce_port)
	parley.auto_sides[0] = false
	parley.truce[0] = true
	while parley.clock < 800 and parley.result == -1:
		parley.tick()
	if parley.result != BattleSim.TRUCE:
		failed.append("the fort did not take the human's white flag (result %d, flags %s)" % [parley.result, parley.truce])
	print("BATTLE TACTICS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _fleet(at: Vector2, count: int, hull: String) -> Dictionary:
	var ships: Array = []
	for n in count:
		ships.append({"type": hull, "crew": 250, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0})
	return {"id": "t", "port_id": "", "lane": [], "pos": at, "anchor": at, "ships": ships}

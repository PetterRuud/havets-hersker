extends SceneTree

## Issue #53: 1.3 holds two goods cells a ship ({count, kind} at +0x1b and +0x1d). The holders
## (0x11b5d0, 0x11b7f0) put a good in its cell or a free one (0x11b250, 0x11b2b0), and an object
## takes one of the two; a cell holds 99 loads (0x14990). The computers' purchase (0x11fd00), the
## goods deal (0xeb9b0) and the ware reward (0xf00cb) test the two cells alone.

var failed: Array = []


func _world() -> World:
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 4})
	world.notices.clear()
	world.missions.reset()
	return world


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _ship(cargo: Dictionary) -> Dictionary:
	return {"type": "galleon", "crew": 40, "provisions": 400, "guns": 0, "gun_type": 1, "shot": 0, "morale": 0, "leaks": 0, "damage": 0, "cargo": cargo, "sail": 0}


func _initialize() -> void:
	var world := _world()
	var home: Dictionary = {}
	for port in world.ports:
		if str(port.get("owner", "")) == "player" and (port.get("produces", []) as Array).size() > 0:
			home = port
	var port_id := str(home["id"])
	var sold := str(home["produces"][0])
	var others: Array = world.goods.keys().filter(func(id) -> bool: return str(id) != sold)
	var a := str(others[0])
	var b := str(others[1])

	# The cells a ship has used, an object counting as one.
	_check(World.goods_cells_used(_ship({})) == 0 and World.goods_cells_used(_ship({a: 3, b: 0})) == 1, "an empty cell was counted")
	var two := _ship({a: 3, b: 4})
	_check(not World.takes_good(two, sold) and World.takes_good(two, a), "a ship with two kinds took a third, or not its own")
	var carrying := _ship({a: 3})
	carrying["mission_object"] = "krone"
	_check(not World.takes_good(carrying, sold) and World.takes_good(carrying, a), "an object did not take a cell")
	carrying.erase("mission_object")
	_check(World.takes_good(carrying, sold), "a ship with one kind refused a second")

	# A cell holds 99 loads (0x14990), whatever room the hold has.
	var big := _ship({a: 90})
	if world.ship_goods_loads(big) > 120:
		_check(world.ship_good_room(big, a) == World.CELL_LOADS - 90, "a cell passed 99 loads")

	# The kontor's buy for the marked ship and for the fleet (0x11bd40).
	var fleet := {"id": "cells", "name": "C", "port_id": port_id, "dest_id": "", "lane": [], "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [_ship({a: 3, b: 4}), _ship({})], "task": 0}
	world.fleets = [fleet]
	world.gold = 10000000
	world.set_stock(home, "neutral", sold, 900)
	_check(Commands.OpenKontor.new(port_id, "cells").apply(world) == "", "the kontor did not open")
	var marked := Commands.BuyGood.new("cells", port_id, sold, 1, "neutral")
	marked.ship = 0
	_check(marked.apply(world) != "", "a ship with two kinds bought a third")
	var room := world.goods_room(fleet, sold)
	_check(room == world.ship_good_room(fleet["ships"][1], sold) and room > 0, "the fleet's room counted the full ship: %d" % room)
	_check(Commands.BuyGood.new("cells", port_id, sold, room + 1, "neutral").apply(world) != "", "the fleet bought past the free cells")
	var second := Commands.BuyGood.new("cells", port_id, sold, 2, "neutral")
	second.ship = 1
	_check(second.apply(world) == "", "the marked free ship did not buy")
	_check(fleet["ships"][0]["cargo"] == {a: 3, b: 4} and fleet["ships"][1]["cargo"] == {sold: 2}, "a marked ship's buy moved the fleet's goods: %s" % str(fleet["ships"]))

	# The transfer's put (0x11b7f0) onto a marked ship.
	world.clipboard = {sold: 5}
	world.clipboard_place = world.place_of(fleet)
	_check(Commands.MoveLoad.new("cells", 0, sold, 5).apply(world) != "" and int(world.clipboard.get(sold, 0)) == 5, "a ship with two kinds took a third from the clipboard")
	var load := Commands.MoveLoad.new("cells", 1, sold, 5)
	_check(load.apply(world) == "" and load.moved == 5 and int(fleet["ships"][1]["cargo"].get(sold, 0)) == 7, "the clipboard's goods missed the marked ship")

	# An object needs a free cell (0x11beb0): the first ship has none, the second one of two.
	_check(not Missions.takes_object(fleet["ships"][0]) and Missions.takes_object(fleet["ships"][1]), "the object's ship test ignores the cells")
	_check(Missions.put_object(fleet, -1, {"kind": "krone", "count": 1, "owner": "player"}) and Missions.object_kind(fleet["ships"][1]) == "krone", "the object did not go on the ship with a free cell")
	_check(world.ship_good_room(fleet["ships"][1], a) == 0, "a ship with an object and one kind has room for a second")
	var third := marked
	third.ship = 1
	third.amount = 1
	_check(third.apply(world) == "", "the ship's own good was refused beside the object")

	# The ware reward writes the cells straight: the object is not counted, two kinds take none.
	var given: int = world.missions._fill_with(world, fleet, b)
	_check(int(fleet["ships"][1]["cargo"].get(b, 0)) > 0 and given == int(fleet["ships"][1]["cargo"][b]), "the reward skipped the ship with an object and one kind")
	_check(int(fleet["ships"][0]["cargo"][b]) == 4, "the reward loaded a ship whose two cells hold goods")

	# Issue #57: with no ship marked, the fleet holder's put (0x11bdf0) and take (0x11be50) deal the
	# fleet's goods again (0xebb70).
	var dealt := {"id": "dealt", "name": "D", "port_id": port_id, "dest_id": "", "lane": [], "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [_ship({a: 5}), _ship({b: 6})], "task": 0}
	world.fleets = [dealt]
	_check(Commands.OpenKontor.new(port_id, "dealt").apply(world) == "", "the kontor did not open for the second fleet")
	var expected: Dictionary = dealt.duplicate(true)
	world.add_cargo(expected, sold, 2)
	var in_place: Array = (expected["ships"] as Array).map(func(ship: Dictionary) -> Dictionary: return (ship["cargo"] as Dictionary).duplicate())
	FleetAI.share_cargo(world, expected)
	_check(Commands.BuyGood.new("dealt", port_id, sold, 2, "neutral").apply(world) == "", "the fleet did not buy")
	var after: Array = (dealt["ships"] as Array).map(func(ship: Dictionary) -> Dictionary: return ship["cargo"])
	var wanted: Array = (expected["ships"] as Array).map(func(ship: Dictionary) -> Dictionary: return ship["cargo"])
	_check(after == wanted and after != in_place, "the fleet's buy did not deal the goods again: %s, not %s (in place %s)" % [after, wanted, in_place])
	world.clipboard = {}
	var taken := Commands.MoveLoad.new("dealt", -1, a, -1)
	var before_take: Array = (dealt["ships"] as Array).map(func(ship: Dictionary) -> Dictionary: return (ship["cargo"] as Dictionary).duplicate())
	_check(taken.apply(world) == "" and world.cargo_amount(dealt, a) == 4, "the fleet's take did not take")
	var expected_take := {"ships": (dealt["ships"] as Array).duplicate(true)}
	FleetAI.share_cargo(world, expected_take)
	var take_after: Array = (dealt["ships"] as Array).map(func(ship: Dictionary) -> Dictionary: return ship["cargo"])
	var take_wanted: Array = (expected_take["ships"] as Array).map(func(ship: Dictionary) -> Dictionary: return ship["cargo"])
	_check(take_after == take_wanted, "the fleet's take left the goods undealt: %s, not %s (before %s)" % [take_after, take_wanted, before_take])

	# The computers' purchase (0x11fd00) looks at the cells alone too.
	var theirs := {"id": "theirs", "name": "T", "port_id": port_id, "dest_id": "", "lane": [], "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [_ship({a: 3})], "task": 0}
	theirs["ships"][0]["mission_object"] = "schatz"
	var owner := ""
	for nation_id in world.nations:
		if str(nation_id) != "player":
			owner = str(nation_id)
			break
	world.nations[owner]["gold"] = 10000000
	_check(FleetAI.load_good(world, owner, theirs, home, sold, 10000000, "neutral") > 0 and int(theirs["ships"][0]["cargo"].get(sold, 0)) > 0, "a computer's ship with an object and one kind did not buy a second")

	print("GOODS_CELLS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

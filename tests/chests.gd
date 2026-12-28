extends SceneTree

## Issue #29: 1.3's object cell on each ship (+9 count, +0xa kind, +0xb nation). The treasure's
## chests go on the transfer's clipboard after its board (0x78410, 0xa5d20), move whole between
## ships (0x11c150, 0x11c0e0), are cashed at a berth by a fleet under a fleet order (0x8dde3) and
## sold in a kontor's Market (0x1171c0), 10000 each.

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


func _initialize() -> void:
	var world := _world()
	var port_id := ""
	for port in world.ports:
		if str(port.get("owner", "")) == "player":
			port_id = str(port["id"])
	var fleet := {"id": "fleet-c", "name": "C", "port_id": port_id, "dest_id": "", "lane": [], "segment": 0, "segment_progress": 0.0, "order": {}, "ships": []}
	world.fleets = [fleet]
	var fleet_id := str(fleet["id"])
	var ships: Array = []
	for _i in 3:
		ships.append({"type": "brig", "crew": 40, "provisions": 800, "guns": 4, "gun_type": 1, "shot": 80, "morale": 0, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0})
	fleet["ships"] = ships
	fleet["task"] = 0

	# The board's transfer: the chests of the find on the clipboard, one find per board.
	fleet["chests_found"] = {"10,20": 7, "30,40": 3}
	_check(Commands.OpenTreasure.new(fleet_id, "50,50").apply(world) != "", "a find with no board opened")
	_check(Commands.OpenTreasure.new(fleet_id, "10,20").apply(world) == "", "the treasure's transfer did not open")
	_check(int(world.clipboard.get("mission", 0)) == 7 and str(world.clipboard_object.get("kind", "")) == "schatz", "the chests are not on the clipboard: %s %s" % [world.clipboard, world.clipboard_object])
	_check(fleet.get("chests_found", {}) == {"30,40": 3}, "the other find's chests went too: %s" % str(fleet.get("chests_found", {})))
	_check(world.clipboard_place == world.place_of(fleet), "the clipboard is not at the fleet's place")

	# Aboard the fleet's first ship that takes it (0x11c0e0), all seven at once.
	(ships[0] as Dictionary)["mission_object"] = "krone"
	(ships[0] as Dictionary)["mission_owner"] = "player"
	var load := Commands.MoveLoad.new(fleet_id, -1, "mission", 1)
	_check(load.apply(world) == "" and load.moved == 7, "the chests did not go aboard")
	_check(Missions.object_kind(ships[1]) == "schatz" and Missions.object_count(ships[1]) == 7, "the chests are not on the first free ship: %s" % str(ships[1]))
	_check(world.clipboard.is_empty() and world.clipboard_object.is_empty(), "the clipboard kept the chests")
	_check(Missions.shown_object(fleet).get("kind", "") == "krone", "the fleet's cell is not its first ship's (0x11bf90)")
	_check(world._carries_schatz(), "chests aboard do not bar the next find (0x9bd80)")
	world.missions.consider_offer(world)
	_check(world.missions.phase == "", "an order was offered with chests aboard (0x9cf90)")

	# Off the marked ship and onto another marked one; the clipboard holds one cell.
	_check(Commands.MoveLoad.new(fleet_id, 1, "mission", -1).apply(world) == "" and int(world.clipboard.get("mission", 0)) == 7, "the chests did not come off the marked ship")
	_check(Commands.MoveLoad.new(fleet_id, 0, "mission", -1).apply(world) != "", "a second cell went on the clipboard")
	_check(Commands.MoveLoad.new(fleet_id, 0, "mission", 1).apply(world) != "", "a ship with an object took a second one")
	_check(Commands.MoveLoad.new(fleet_id, 2, "mission", 1).apply(world) == "" and Missions.object_count(ships[2]) == 7, "the chests did not go on the marked ship")

	# Left on the clipboard at the close they are lost, with no gold.
	Commands.MoveLoad.new(fleet_id, 2, "mission", -1).apply(world)
	var gold := world.gold
	world.drop_clipboard()
	_check(world.clipboard_object.is_empty() and world.gold == gold and Missions.shown_object(fleet).get("kind", "") == "krone", "chests left on the clipboard were kept or paid")

	# The kontor's Market buys them, 10000 each, and the sale stands (0x1175d1).
	Missions.put_object(fleet, 2, {"kind": "schatz", "count": 5, "owner": "player"})
	_check(Commands.SellChests.new(fleet_id, port_id, 0).apply(world) != "", "the Market bought a crown")
	gold = world.gold
	var treasure := int(world.books["earn"].get("treasure", 0))
	_check(Commands.SellChests.new(fleet_id, port_id, 2).apply(world) == "", "the Market did not buy the chests")
	_check(world.gold == gold + 50000 and int(world.books["earn"].get("treasure", 0)) == treasure + 50000, "the chests were not paid as treasure: %d" % (world.gold - gold))
	_check(Missions.object_kind(ships[2]) == "" and int(world.visit_here(port_id, fleet_id).get("object_sold", {}).get("count", 0)) == 5, "the chests did not go into the Market's cell")
	_check(Commands.SellChests.new(fleet_id, port_id, 2).apply(world) != "", "the Market bought nothing twice")
	# Seen on 1.3 2026-12-20: the Market holds them only while the kontor is open; opened again its
	# cell is empty (the holder is made at each opening, 0x116f00).
	_check(Commands.OpenKontor.new(port_id, fleet_id).apply(world) == "" and world.visit_here(port_id, fleet_id).get("object_sold", {}).is_empty(), "the sold chests stayed in the Market past the kontor's close")

	# A berth cashes them only for a fleet under a fleet order (+0x253 at 0x8ddd5).
	Missions.put_object(fleet, 1, {"kind": "schatz", "count": 4, "owner": "player"})
	gold = world.gold
	_check(world.cash_chests(fleet) == 0 and Missions.object_count(ships[1]) == 4, "a fleet sailed by hand cashed its chests")
	fleet["task"] = 1
	fleet["at_gate"] = true
	world.dock(fleet)
	_check(world.gold == gold + 40000 and Missions.object_kind(ships[1]) == "" and Missions.object_kind(ships[0]) == "krone", "the berth did not cash the chests alone: %d" % (world.gold - gold))
	fleet["task"] = 0

	# Issue #55, 0x117050: the Market takes another seat's object for nothing and keeps none of it,
	# and refuses the chair's own.
	Missions.put_object(fleet, 2, {"kind": "krone", "count": 1, "owner": "sverige"})
	gold = world.gold
	_check(Commands.OpenKontor.new(port_id, fleet_id).apply(world) == "", "the kontor did not open")
	_check(Commands.SellChests.new(fleet_id, port_id, 2).apply(world) == "" and Missions.object_kind(ships[2]) == "", "the Market did not take another seat's object")
	_check(world.gold == gold and world.visit_here(port_id, fleet_id).get("object_sold", {}).is_empty(), "another seat's object was paid or kept: %d" % (world.gold - gold))
	_check(Commands.SellChests.new(fleet_id, port_id, 0).apply(world) != "" and Missions.object_kind(ships[0]) == "krone", "the Market took the chair's own object")

	# Issue #55, 0x8dde3 from 0x8fe19 for every nation: a computer's fleet under an order cashes its
	# chests at a berth into its nation's gold, held to 99999999; with no order it keeps them.
	var nation_id := str(world.nations.keys()[0])
	var nation: Dictionary = world.nations[nation_id]
	var theirs := {"id": "fleet-k", "role": 0, "ships": [{"type": "brig", "crew": 40, "cargo": {}}]}
	Missions.put_object(theirs, 0, {"kind": "schatz", "count": 3, "owner": "player"})
	var was := int(nation.get("gold", 0))
	_check(FleetAI.cash_chests(world, nation, theirs) == 0 and Missions.object_count(theirs["ships"][0]) == 3, "a computer's fleet with no order cashed its chests")
	theirs["role"] = Planner.ORDER_TRADE
	_check(FleetAI.cash_chests(world, nation, theirs) == 30000 and int(nation["gold"]) == was + 30000 and Missions.object_kind(theirs["ships"][0]) == "", "a computer's ordered fleet did not cash its chests")
	nation["gold"] = World.GOLD_HELD - 5
	Missions.put_object(theirs, 0, {"kind": "schatz", "count": 1, "owner": "player"})
	FleetAI.cash_chests(world, nation, theirs)
	_check(int(nation["gold"]) == World.GOLD_HELD, "a computer's gold passed 99999999")
	nation["gold"] = was

	# 0xefb60: an order's end takes every object of the cursor's nation off, chests too, and leaves
	# another nation's.
	var foreign: Dictionary = {}
	for owner in world.nations.keys():
		for other: Dictionary in FleetAI.nation_fleets(world.nations[owner]):
			if not (other.get("ships", []) as Array).is_empty():
				foreign = other
				break
		if not foreign.is_empty():
			(foreign["ships"][0] as Dictionary)["mission_object"] = "schatz"
			(foreign["ships"][0] as Dictionary)["mission_owner"] = str(owner)
			break
	Missions.put_object(fleet, 1, {"kind": "schatz", "count": 2, "owner": "player"})
	world.missions._clear_object(world)
	_check(Missions.shown_object(fleet).is_empty(), "the chair's objects stayed at the order's end")
	_check(foreign.is_empty() or Missions.object_kind(foreign["ships"][0]) == "schatz", "another nation's object went at the chair's order's end")

	# A ware order's object goes on the marked ship (0xef9b0 through the ship's holder) and back.
	var ware := 0
	for entry: Dictionary in world.missions.catalog:
		if str(entry.get("type", "")) == "ware" and str(entry.get("object", "none")) in Missions.OBJECT_FRAMES:
			world.missions.reset()
			if world.missions.offer(world, int(entry["id"])):
				ware = int(entry["id"])
				break
	if ware == 0:
		failed.append("no ware order")
	else:
		var missions := world.missions
		missions.accept(world)
		missions.start_port = port_id
		var kind := str(missions.current().get("object", ""))
		_check(Commands.PickUpMission.new(fleet_id, 1).apply(world) == "" and Missions.object_kind(ships[1]) == kind, "the object did not go on the marked ship")
		_check(missions.bears(world, fleet_id) and missions.bearer(world) == fleet_id and missions.stage == "carrying", "the fleet does not bear the object")
		_check(Commands.PutBackMission.new(fleet_id).apply(world) == "" and Missions.object_kind(ships[1]) == "" and missions.stage == "waiting", "the object did not go back")
		# A save from before the per-ship object kept it as the carrier fleet.
		missions.stage = "carrying"
		missions.carrier = fleet_id
		missions.adopt_carrier(world)
		_check(missions.carrier == "" and missions.bears(world, fleet_id) and Missions.object_kind(ships[0]) == kind, "an older save's carried object did not go aboard: %s" % str(Missions.cell_of(ships[0])))
		# Taken off on the transfer and left on its clipboard, it is lost as any load (1.3 puts nothing
		# back); the order stays carried with no bearer, for Missions.check_object (tests/lost_object.gd).
		_check(Commands.MoveLoad.new(fleet_id, -1, "mission", -1).apply(world) == "", "the order's object did not come off")
		world.drop_clipboard()
		_check(missions.stage == "carrying" and missions.bearer(world) == "" and world.clipboard_object.is_empty(), "the order's object left on the clipboard came back")

	# The cells and the finds waiting for their boards go through a save and the wire.
	world.missions.reset()
	Missions.put_object(fleet, 1, {"kind": "schatz", "count": 9, "owner": "player"})
	var again := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var err := SaveGame.apply_bytes(again, charts, SaveGame.to_bytes(world))
	var kept := again.fleet_by_id(fleet_id)
	_check(err == "" and Missions.object_count(kept["ships"][1]) == 9 and Missions.object_kind(kept["ships"][1]) == "schatz", "the chests did not come through the wire: %s %s" % [err, str(Missions.cell_of(kept.get("ships", [{}, {}])[1]))])
	_check(int((kept.get("chests_found", {}) as Dictionary).get("30,40", 0)) == 3, "the waiting find did not come through the wire: %s" % str(kept.get("chests_found", {})))

	print("CHESTS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

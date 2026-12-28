extends SceneTree

## Issue #50, 1.3 0xef280 on a standing offer: the type checks again and the two-month rule. A lapse
## clears the offer with nothing said and nothing counted (+0xcd is read nowhere else).

var failed: Array = []


func _world() -> World:
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 4})
	world.notices.clear()
	return world


## The first order of the kind the world will offer, offered; 0 when none fits.
func _offer(world: World, kind: String) -> int:
	for id in range(1, world.missions.catalog.size() + 1):
		world.missions.reset()
		world.missions.seed(world.seed_value)
		if str(world.missions._by_id.get(id, {}).get("type", "")) != kind:
			continue
		if world.missions.offer(world, id):
			world.notices.clear()
			return id
	return 0


func _expect(world: World, lapses: bool, what: String) -> void:
	var offered := world.missions.offered
	var refused := world.missions.refused
	var lapsed := world.missions.lapse_offer(world)
	if lapsed != lapses or (world.missions.phase == "") != lapses:
		failed.append("%s: lapsed %s, phase '%s'" % [what, lapsed, world.missions.phase])
	if world.missions.offered != offered or world.missions.refused != refused or not world.notices.is_empty():
		failed.append("%s counted or told: %d %d %s" % [what, world.missions.offered, world.missions.refused, world.notices])
	if lapses and (world.missions.mission_id != 0 or world.missions.start_port != "" or world.missions.target_fleet != ""):
		failed.append("%s left the offer's fields" % what)


func _initialize() -> void:
	# The deadline: two months to run stands, one lapses (0xef2c7..0xef2e4).
	var world := _world()
	if _offer(world, "ware") == 0:
		failed.append("no ware order")
	else:
		world.price_word = world.missions.deadline - 2
		_expect(world, false, "ware two months out")
		world.price_word = world.missions.deadline - 1
		_expect(world, true, "ware one month out")
		# Through the wire, as the symbol's press sends it.
		_offer(world, "ware")
		world.price_word = world.missions.deadline - 1
		Commands.from_wire(Commands.to_wire(Commands.CheckOffer.new())).apply(world)
		if world.missions.phase != "":
			failed.append("CheckOffer kept the offer")
		# Only an offer lapses: a running order is left to its own month's end.
		_offer(world, "ware")
		world.missions.accept(world)
		world.price_word = world.missions.deadline
		if world.missions.lapse_offer(world) or world.missions.phase != "active":
			failed.append("a running order lapsed")

	# The escort: its start harbor full of the nation's fleets (0x9aa10, 0x9aa90), or twenty fleets.
	world = _world()
	if _offer(world, "eskort") == 0:
		failed.append("no escort order")
	else:
		var start := world.missions.start_port
		_expect(world, false, "escort as offered")
		var lying: Array = []
		for n in 5:
			lying.append({"id": "lying-%d" % n, "port_id": start, "ships": []})
		world.fleets.append_array(lying)
		_expect(world, true, "escort with its start harbor full")
		for fleet in lying:
			world.fleets.erase(fleet)
		_offer(world, "eskort")
		while world.fleets.size() < Missions.MAX_FLEETS:
			world.fleets.append({"id": "filler-%d" % world.fleets.size(), "port_id": "", "ships": []})
		_expect(world, true, "escort with twenty fleets")
		# And none is offered while it would not hold (0xef280 at the build, 0xedfe3).
		if _offer(world, "eskort") != 0:
			failed.append("an escort offered with twenty fleets")

	# The harbor order: fewer than five ports not the nation's (0x11e810 against [0x174b24]).
	world = _world()
	if _offer(world, "hafen") == 0:
		failed.append("no harbor order")
	else:
		_expect(world, false, "harbor as offered")
		var others := 0
		for port in world.ports:
			if str(port.get("owner", "")) != "player":
				others += 1
				if others > 4:
					port["owner"] = "player"
		_expect(world, true, "harbor with four ports not the nation's")

	# The hunt: pirate prey with no fleets left (0x94930(4), reason 0x18). The prey's own fleet is
	# not asked after; 1.3 keeps it as an index.
	world = _world()
	var hunt := 0
	for entry in world.missions.catalog:
		if str(entry.get("type", "")) == "flotte":
			hunt = int(entry["id"])
			break
	var job := world.missions
	job.mission_id = hunt
	job.phase = "offered"
	job.deadline = world.price_word + 6
	job.target_owner = str(world.nations.keys()[0])
	job.target_fleet = "gone"
	_expect(world, false, "hunt whose fleet is gone")
	job.mission_id = hunt
	job.phase = "offered"
	job.target_owner = Planner.PIRATES
	job.target_fleet = "p-1"
	world.pirates["fleets"] = [{"id": "p-1", "ships": [{"type": "brig"}]}]
	_expect(world, false, "hunt on pirates with a fleet")
	world.pirates["fleets"] = []
	_expect(world, true, "hunt on pirates with none")

	# The capture: no goal, or pirate prey with no fleets left (reasons 0x14, 0x18).
	var capture := 0
	for entry in world.missions.catalog:
		if str(entry.get("type", "")) == "kapern" and str(entry.get("object", "none")) != "none":
			capture = int(entry["id"])
			break
	job.mission_id = capture
	job.phase = "offered"
	job.goal_port = str(world.ports[0]["id"])
	job.target_owner = Planner.PIRATES
	job.target_fleet = "p-1"
	world.pirates["fleets"] = [{"id": "p-1", "ships": [{"type": "brig"}]}]
	_expect(world, false, "capture on pirates with a fleet")
	job.mission_id = capture
	job.phase = "offered"
	job.goal_port = ""
	_expect(world, true, "capture with no goal")
	job.mission_id = capture
	job.phase = "offered"
	job.goal_port = str(world.ports[0]["id"])
	world.pirates["fleets"] = []
	_expect(world, true, "capture on pirates with none")

	# No escort is offered from a harbor the nation may not enter (0xef57c, 0x9aa10): here none of
	# its own is known.
	world = _world()
	for port in world.ports:
		if str(port.get("owner", "")) == "player":
			world.discovered.erase(str(port["id"]))
	if _offer(world, "eskort") != 0:
		failed.append("an escort offered from a harbor the nation may not enter")

	# The treasure gate asks it too (0x9bff0 at 0x9c01e): a lapsed offer bars no find.
	world = _world()
	if _offer(world, "ware") != 0:
		world.price_word = world.missions.deadline - 1
		if world._order_bars_treasure() or world.missions.phase != "":
			failed.append("the treasure gate kept an offer a month out")
		_offer(world, "ware")
		world.price_word = world.missions.deadline - 3
		if not world._order_bars_treasure() or world.missions.phase != "offered":
			failed.append("the treasure gate let a standing offer pass")

	print("OFFER LAPSE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

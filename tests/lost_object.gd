extends SceneTree

## Issue #64, 1.3 0x9bc80 from the chart's every pass (0x9d1a0): a ware order whose object no own ship
## bears any more fails with its penalty. Any object kind on any own ship keeps it alive; a battle,
## the prize's transfer or an object on the clipboard puts the test off, as 1.3's pass does not run
## inside them.

var failed: Array = []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


## A world with one fleet of three brigs in an own port, and a ware order accepted from there with
## its object on the second brig. Empty when no ware order fits.
func _world() -> World:
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 4})
	var port_id := ""
	for port in world.ports:
		if str(port.get("owner", "")) == "player":
			port_id = str(port["id"])
	var ships: Array = []
	for _i in 3:
		ships.append({"type": "brig", "crew": 40, "provisions": 800, "guns": 4, "gun_type": 1, "shot": 80, "morale": 0, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0})
	world.fleets = [{"id": "fleet-c", "name": "C", "port_id": port_id, "dest_id": "", "lane": [], "segment": 0, "segment_progress": 0.0, "order": {}, "ships": ships, "task": 0}]
	for entry: Dictionary in world.missions.catalog:
		if str(entry.get("type", "")) == "ware" and str(entry.get("object", "none")) in Missions.OBJECT_FRAMES:
			world.missions.reset()
			if world.missions.offer(world, int(entry["id"])):
				world.missions.accept(world)
				world.fleets[0]["port_id"] = world.missions.start_port
				if Commands.PickUpMission.new("fleet-c", 1).apply(world) == "":
					world.notices.clear()
					return world
	return null


func _initialize() -> void:
	var session := Session.new()

	# Carried and borne: nothing happens, on a step or after a command.
	var world := _world()
	if world == null:
		failed.append("no ware order")
	else:
		session.world = world
		_check(not world.missions.check_object(world) and world.missions.phase == "active", "a borne object failed its order")
		_check(session.submit(Commands.CheckOffer.new()) != null and world.missions.phase == "active", "a command failed a borne order")

	# Left on the transfer's clipboard: nothing while the transfer is open, failed at its close with
	# the penalty (0x9c180 → 0xefe70 at status 3).
	world = _world()
	if world != null:
		session.world = world
		_check(session.submit(Commands.MoveLoad.new("fleet-c", -1, "mission", -1)) == "", "the object did not come off")
		_check(world.missions.phase == "active", "the order failed with its object on the clipboard")
		session.submit(Commands.CloseTransfer.new("fleet-c", ""))
		_check(world.missions.phase == "failed" and world.missions.letter() != "", "the object lost on the clipboard did not fail the order: '%s'" % world.missions.phase)

	# Chests on another ship keep it alive: 0x9bc80 tests only the kind (+0xa).
	world = _world()
	if world != null:
		Missions.put_object(world.fleets[0], 2, {"kind": "schatz", "count": 3, "owner": "player"})
		Missions.drop_object(world.fleets[0]["ships"][1])
		_check(not world.missions.check_object(world) and world.missions.phase == "active", "chests on another ship did not keep the order")

	# The ship that bears it sold: failed on the next step (World.tick_step).
	world = _world()
	if world != null:
		(world.fleets[0]["ships"] as Array).remove_at(1)
		world.tick_step()
		_check(world.missions.phase == "failed", "a step did not fail the order whose object was sold: '%s'" % world.missions.phase)

	# Not inside a battle: 1.3's chart pass does not run there.
	world = _world()
	if world != null:
		Missions.drop_object(world.fleets[0]["ships"][1])
		world.live_battle = BattleSim.new()
		_check(not world.missions.check_object(world) and world.missions.phase == "active", "the order failed inside a battle")
		world.live_battle = null
		_check(world.missions.check_object(world) and world.missions.phase == "failed", "the order did not fail after the battle")

	if failed.is_empty():
		print("lost_object ok")
		quit(0)
	else:
		for line in failed:
			print("LOST_OBJECT FAIL ", line)
		quit(1)

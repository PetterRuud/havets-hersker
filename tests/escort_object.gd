extends SceneTree

## Issue #65: 1.3's escort fluyt holds object 15 (0xef729..0xef74a), named SOBJNAME [NAME15]
## (0x146d0). The arrival counts any fleet that bears it (0xefcf4), and the order's end frees only
## the ships that bear the cursor's objects (0xefc30 → 0xefb60 with 1). The transfer will not move
## kind 15 (0xaa94f), and a lone escort ship in port gets no route or fleet task (0x9c0a0).

var failed: Array = []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _world() -> World:
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 4})
	world.notices.clear()
	return world


## The first escort the world will offer, accepted; "" when none fits. Returns the escort fleet.
func _escort(world: World) -> String:
	for id in range(1, world.missions.catalog.size() + 1):
		world.missions.reset()
		world.missions.seed(world.seed_value)
		if str(world.missions._by_id.get(id, {}).get("type", "")) != "eskort":
			continue
		if world.missions.offer(world, id):
			world.missions.accept(world)
			world.notices.clear()
			return world.missions.carrier
	return ""


func _brig() -> Dictionary:
	return {"type": "brig", "name": "Brig", "crew": 40, "provisions": 800, "guns": 4, "gun_type": 1, "shot": 80, "morale": 0, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}


## The fluyt goes from its own fleet into an armed one of two brigs at the start harbor; the
## emptied fleet goes, as the transfer's 0x15060 does. Returns the armed fleet.
func _join(world: World, escort_id: String) -> Dictionary:
	var escort := world.fleet_by_id(escort_id)
	var armed := {"id": "armed", "name": "Armed", "port_id": world.missions.start_port, "dest_id": "", "lane": [], "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [_brig(), _brig()], "task": 0}
	world.fleets.append(armed)
	(armed["ships"] as Array).append((escort["ships"] as Array).pop_front())
	world.fleets.erase(escort)
	return armed


func _initialize() -> void:
	var world := _world()
	var escort_id := _escort(world)
	if escort_id == "":
		print("ESCORT_OBJECT FAIL no escort order")
		quit(1)
		return
	var escort := world.fleet_by_id(escort_id)
	var fluyt: Dictionary = escort["ships"][0]
	_check(Missions.object_kind(fluyt) == Missions.ESCORT_OBJECT and Missions.object_count(fluyt) == 1 and Missions.owner_of(fluyt) == "player", "the fluyt holds no object 15: %s" % str(Missions.cell_of(fluyt)))
	_check(str(fluyt.get("name", "")) == GameText.text("SOBJNAME", "NAME15"), "the fluyt is not named NAME15: %s" % str(fluyt.get("name", "")))
	_check(Missions.kind_frame(Missions.ESCORT_OBJECT) == 15, "kind 15 is not GSGOODS frame 15")
	_check(world.missions.bears(world, escort_id) and world.missions.bearer(world) == escort_id, "the escort's own fleet does not bear it")

	# 0x9c0a0: one ship, kind 15, in a berth. No route, no fleet task.
	_check(Missions.lone_escort(escort), "the lone fluyt in port is not a lone escort")
	var goal := world.port_by_id(world.missions.goal_port)
	var course := Commands.PlanCourse.new(escort_id, [world.fleet_position(escort), Vector2(goal.get("position", Vector2.ZERO))], world.missions.goal_port)
	_check(course.apply(world) == GameText.ui("The escort ship cannot sail alone from port.") and (escort.get("order", {}) as Dictionary).is_empty(), "the lone escort in port took a route")
	_check(Commands.SetFleetTask.new(escort_id, 1, 4).apply(world) != "" and int(escort.get("task", 0)) == 0, "the lone escort in port took a fleet task")
	escort["at_gate"] = true
	_check(not Missions.lone_escort(escort), "the fluyt off the harbor (not berthed) is still held")
	escort.erase("at_gate")

	# 0xaa94f: the transfer does not move kind 15.
	_check(Commands.MoveLoad.new(escort_id, -1, "mission", -1).apply(world) != "" and world.clipboard_object.is_empty() and Missions.object_kind(fluyt) == Missions.ESCORT_OBJECT, "the transfer took the escort's object")

	# The fluyt moved into an armed fleet: that fleet bears it, may sail, and its arrival is the
	# success. Only the fluyt goes; the brigs and their fleet stay.
	var armed := _join(world, escort_id)
	_check(not Missions.lone_escort(armed), "the armed fleet with the fluyt is held as a lone escort")
	_check(world.missions.bears(world, "armed"), "the armed fleet with the fluyt does not bear the escort")
	armed["port_id"] = world.missions.goal_port
	world.missions.on_arrival(world, "armed", world.missions.goal_port)
	_check(world.missions.phase == "success", "the armed fleet's arrival was not the success: '%s'" % world.missions.phase)
	_check(not world.fleet_by_id("armed").is_empty() and (armed["ships"] as Array).size() == 2, "the armed fleet lost more than the fluyt: %d ships" % (armed["ships"] as Array).size())
	_check((armed["ships"] as Array).all(func(ship: Dictionary) -> bool: return str(ship["type"]) == "brig"), "the fluyt stayed in the armed fleet")

	# The escort's own fleet at the goal: the fluyt and its fleet go, and a ship of another fleet
	# with the chair's chests goes too (0xefb60 with 1 frees every bearer of the cursor's objects).
	world = _world()
	escort_id = _escort(world)
	var other := {"id": "other", "name": "Other", "port_id": world.missions.start_port, "dest_id": "", "lane": [], "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [_brig(), _brig()], "task": 0}
	world.fleets.append(other)
	Missions.put_object(other, 1, {"kind": "schatz", "count": 2, "owner": "player"})
	world.fleet_by_id(escort_id)["port_id"] = world.missions.goal_port
	world.missions.on_arrival(world, escort_id, world.missions.goal_port)
	_check(world.missions.phase == "success" and world.fleet_by_id(escort_id).is_empty(), "the lone fluyt's fleet stayed after the success")
	_check((other["ships"] as Array).size() == 1 and not world.fleet_by_id("other").is_empty(), "the chests' ship was not freed with the escort (%d ships)" % (other["ships"] as Array).size())

	# The deadline (0xefdf9 → 0xefc30): the fluyt goes on the failure too.
	world = _world()
	escort_id = _escort(world)
	world.price_word = world.missions.deadline + 1
	world.missions.tick_month(world)
	_check(world.missions.phase == "failed" and world.fleet_by_id(escort_id).is_empty(), "the fluyt stayed after the deadline: '%s'" % world.missions.phase)

	# A save from before #65: the escort's fluyt holds nothing; adopt_carrier puts kind 15 aboard.
	world = _world()
	escort_id = _escort(world)
	fluyt = world.fleet_by_id(escort_id)["ships"][0]
	Missions.drop_object(fluyt)
	world.missions.adopt_carrier(world)
	_check(Missions.object_kind(fluyt) == Missions.ESCORT_OBJECT and world.missions.carrier == escort_id, "an older escort's fluyt did not take kind 15")

	if failed.is_empty():
		print("escort_object ok")
		quit(0)
	else:
		for line in failed:
			print("ESCORT_OBJECT FAIL ", line)
		quit(1)

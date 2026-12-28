extends SceneTree

## Issues #51 and #63: 1.3 asks 0x9bff0 between every end of an order and its letter (the berth's
## 0x8dfb7, the chart's bar after a battle or at the round start, the board's close after a stop),
## and its 0xef280 checks the type again. A check that no longer holds sets status 2: the success or
## failure stays counted, the reward or penalty and the letter never come (Missions._still_holds).

var failed: Array = []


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


## The escort docks at its goal. lapses: whether 0xef280 turns it to status 2.
func _dock(world: World, lapses: bool, what: String) -> void:
	var job := world.missions
	var escort := job.carrier
	var gold := world.gold
	var succeeded := job.succeeded
	var points := job.points
	var worth := int(job.current().get("points", 0))
	var fleet := world.fleet_by_id(escort)
	fleet["port_id"] = job.goal_port
	job.on_arrival(world, escort, job.goal_port)
	if job.succeeded != succeeded + 1 or job.points != points + worth:
		failed.append("%s: the success not counted (%d, %d)" % [what, job.succeeded, job.points])
	if not world.fleet_by_id(escort).is_empty():
		failed.append("%s: the escort fleet stayed" % what)
	if lapses:
		if job.phase != "" or job.mission_id != 0 or world.gold != gold or job.letter() != "":
			failed.append("%s: phase '%s', gold %d -> %d" % [what, job.phase, gold, world.gold])
	elif job.phase != "success":
		failed.append("%s: phase '%s'" % [what, job.phase])


## A harbor order on the last port, accepted, six months to run.
func _harbor_order(world: World) -> Dictionary:
	var job := world.missions
	for entry in job.catalog:
		if str(entry.get("type", "")) == "hafen":
			job.mission_id = int(entry["id"])
			break
	var target: Dictionary = world.ports[world.ports.size() - 1]
	job.goal_port = str(target["id"])
	job.phase = "offered"
	job.deadline = world.price_word + 6
	job.accept(world)
	return target


func _initialize() -> void:
	# The plain case: the escort docks and is paid.
	var world := _world()
	if _escort(world) == "":
		failed.append("no escort order")
	else:
		_dock(world, false, "escort")

	# Five of the nation's fleets lie in the start harbor (0x9aa10 at 0xef57c, reason 0xf).
	world = _world()
	if _escort(world) != "":
		for n in 5:
			world.fleets.append({"id": "lying-%d" % n, "port_id": world.missions.start_port, "ships": []})
		_dock(world, true, "escort with its start harbor full")

	# Twenty fleets with the escort's: the escort's fluyt is gone before the count (0xefb60 with 1),
	# so nineteen are counted and the success stands.
	world = _world()
	if _escort(world) != "":
		while world.fleets.size() < Missions.MAX_FLEETS:
			world.fleets.append({"id": "filler-%d" % world.fleets.size(), "port_id": "", "ships": []})
		_dock(world, false, "escort among twenty fleets")
	# Twenty without it (only a save could hold that many): reason 0x10.
	world = _world()
	if _escort(world) != "":
		while world.fleets.size() < Missions.MAX_FLEETS + 1:
			world.fleets.append({"id": "filler-%d" % world.fleets.size(), "port_id": "", "ships": []})
		_dock(world, true, "escort beside twenty fleets")

	# A harbor order with four harbors left not the nation's (0x17) lapses however it ends: at a
	# berth, by the month (the round start's 0xc23e0) or after a battle (0xf2170 → 0xc23e0); with
	# five left it is paid.
	for how in ["berth", "month", "battle", "five"]:
		world = _world()
		var job := world.missions
		var target := _harbor_order(world)
		var others := 0
		for port in world.ports:
			if port != target and str(port.get("owner", "")) != "player":
				others += 1
				if others > (5 if how == "five" else 4):
					port["owner"] = "player"
		target["owner"] = "player"
		var gold := world.gold
		match how:
			"berth":
				var fleet := {"id": "fleet-c", "port_id": job.goal_port, "ships": [{"type": "brig", "crew": 40}]}
				world.fleets.append(fleet)
				job.on_arrival(world, str(fleet["id"]), job.goal_port)
			"month", "five":
				job.tick_month(world)
			"battle":
				job.check_after_battle(world)
		var lapses: bool = how != "five"
		if lapses and (job.phase != "" or world.gold != gold or job.succeeded != 1):
			failed.append("harbor order, %s: phase '%s', succeeded %d" % [how, job.phase, job.succeeded])
		if not lapses and job.phase != "success":
			failed.append("harbor order, %s: phase '%s'" % [how, job.phase])

	# A failure meets it too: the deadline (event 0 at 0x8f42e, then 0x8f433) or the stop (0xefc30,
	# then the board's close 0x9c640 → 0xc12f0), so the penalty and its letter never come. The
	# failure is still counted.
	for how in ["deadline", "stop", "stop paid"]:
		world = _world()
		var job := world.missions
		var target := _harbor_order(world)
		if how != "stop paid":
			# The goal not taken is one of the four.
			var others := 0
			for port in world.ports:
				if port != target and str(port.get("owner", "")) != "player":
					others += 1
					if others > 3:
						port["owner"] = "player"
		var gold := world.gold
		if how == "deadline":
			world.price_word = job.deadline + 1
			job.tick_month(world)
		else:
			Commands.StopMission.new().apply(world)
		if job.failed != 1:
			failed.append("%s: failure not counted" % how)
		if how == "stop paid":
			if job.phase != "failed":
				failed.append("stop with the order holding: phase '%s'" % job.phase)
		elif job.phase != "" or world.gold != gold or job.letter() != "":
			failed.append("%s: phase '%s', gold %d -> %d" % [how, job.phase, gold, world.gold])

	if failed.is_empty():
		print("order_recheck ok")
		quit(0)
	else:
		for line in failed:
			print("ORDER_RECHECK FAIL ", line)
		quit(1)

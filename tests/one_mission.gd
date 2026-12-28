extends SceneTree

## FUN_0009d4f0 rolls only at the round's start: a finished or refused order brings no new one
## until the next round, however often the symbol is pressed.

func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var menu = game._start_menu
	menu.board_open = true
	menu._accept()
	for _i in 8:
		await process_frame
	var world: World = game.world
	var failed: Array = []
	if world.missions.phase != "offered":
		failed.append("no order at the start: '%s'" % world.missions.phase)
	# Issue #50: the press asks 0x9bff0 first (0xc05c6). With two months to run the offer stands and
	# the board opens; under two (0xef2c7) it lapses, unsaid and uncounted, and nothing opens.
	game._missions.visible = false
	game._on_missions()
	if world.missions.phase != "offered" or not game._missions.visible:
		failed.append("a standing offer did not open: '%s'" % world.missions.phase)
	game._close_or_dismiss_mission()
	world.price_word = world.missions.deadline - 1
	var refused: int = world.missions.refused
	game._on_missions()
	if world.missions.phase != "" or game._missions.visible or world.missions.refused != refused:
		failed.append("an offer a month from its deadline stood: '%s', board %s" % [world.missions.phase, game._missions.visible])
	world.missions.refuse(world)
	game._missions.visible = false
	game._on_missions()
	if world.missions.phase != "" or game._missions.visible:
		failed.append("a press rolled: '%s'" % world.missions.phase)
	# Seen in DOSBox (the ambassador into London): a carried order ends on docking, not at the mouth.
	var home := ""
	for port in world.ports:
		if str(port.get("owner", "")) == "player":
			home = str(port["id"])
	var fleet := {"id": "fleet-c", "name": "C", "port_id": home, "dest_id": "", "lane": [], "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [{"type": "brig", "crew": 40, "provisions": 400, "cargo": {}}]}
	world.fleets.append(fleet)
	var goal := ""
	for port in world.ports:
		if str(port["id"]) != str(fleet.get("port_id", "")):
			goal = str(port["id"])
			break
	if fleet.is_empty() or goal == "":
		failed.append("no fleet or goal to carry to")
	else:
		var job = world.missions
		# A ware order, so the berth's second 0xef280 (issue #51) finds its type and harbors.
		job._by_id[9999] = {"type": "ware", "object": "botschafter", "reward": "geld", "points": 5}
		job.start_port = home
		job.mission_id = 9999
		job.phase = "active"
		job.stage = "carrying"
		Missions.put_object(fleet, -1, {"kind": "botschafter", "count": 1, "owner": "player"})
		job.goal_port = goal
		fleet["dest_id"] = goal
		fleet["lane"] = [world.fleet_position(fleet), Vector2(world.port_by_id(goal)["water"])]
		world._arrive(fleet)
		if job.phase != "active" or not bool(fleet.get("at_gate", false)):
			failed.append("the order ended at the mouth: %s, at gate %s" % [job.phase, fleet.get("at_gate", false)])
		world.dock(fleet)
		if job.phase != "success":
			failed.append("docking did not end the order: %s" % job.phase)
		job.dismiss()
	print("ONE MISSION " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

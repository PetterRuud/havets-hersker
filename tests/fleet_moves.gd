extends SceneTree

# FUN_000109c0 and the computer passage: an exploring fleet sails for the nearest unknown
# port, learns it, and turns to trade when nothing is left.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var france: Dictionary = world.nations["france"]
	var home := {}
	for port in world.ports:
		if str(port["owner"]) == "france" and bool(port.get("has_shipyard", false)):
			home = port
			break
	for hull in home["yard_work"].keys():
		home["yard_work"][hull] = 0
	home["yard_work"]["brig"] = 1
	france["plan"] = Planner.plan(world, "france")
	var fleet := FleetAI.found_explore(world, "france")
	if fleet.is_empty():
		failed.append("no explorer")
	else:
		# Only French ports are known, so the mark (+0x254) is an unknown one, and the care step
		# (0xe1470) lays the course there.
		FleetAI.explore_turn(world, "france", fleet)
		if str(fleet.get("dest_id", "")) != "":
			failed.append("the explore chooser laid a course itself")
		FleetAI.care_step(world, "france", fleet)
		var dest := str(fleet.get("dest_id", ""))
		if dest != FleetAI.marked_id(fleet):
			failed.append("course %s, mark %s" % [dest, FleetAI.marked_id(fleet)])
		if dest == "" or dest in (france["known"] as Array) or str(fleet["port_id"]) != "":
			failed.append("course %s" % dest)
		# No unknown port is nearer by more than the random(60) jitter.
		var fill := world.sea_fill(world._sea_cell(Vector2(home["water"])))
		var nearest := 600
		for port in world.ports:
			if str(port["id"]) not in (france["known"] as Array):
				nearest = mini(nearest, world.fill_steps(fill, port))
		if dest != "" and world.fill_steps(fill, world.port_by_id(dest)) >= nearest + 60:
			failed.append("not near %d vs %d" % [world.fill_steps(fill, world.port_by_id(dest)), nearest])
		# The fleet sails and enters it, and the nation then knows it.
		for _day in 400:
			FleetAI.sail_step(world, "france")
			if str(fleet.get("port_id", "")) == dest:
				break
		if str(fleet.get("port_id", "")) != dest or dest not in (france["known"] as Array):
			failed.append("arrival %s" % str(fleet.get("port_id", "")))
		# The lookout learns ports passed at sea.
		var known_now := (france["known"] as Array).size()
		if known_now < 2:
			failed.append("lookout %d" % known_now)
		# With every port known and no open port in reach, a fleet in port turns to trade.
		for port in world.ports:
			if str(port["id"]) not in (france["known"] as Array):
				(france["known"] as Array).append(str(port["id"]))
		FleetAI.set_mark(fleet, "")
		FleetAI.explore_turn(world, "france", fleet)
		if int(fleet["role"]) != Planner.ORDER_TRADE:
			failed.append("role %d" % int(fleet["role"]))
	# FUN_00103980 (1.3 0xd64f0 with 0): short stores keep a peaceful fleet in port, 18 weeks x 3 / 4.
	var ship := FleetAI.new_ship(world, "brig")
	ship["crew"] = 30
	ship["provisions"] = 30 * 12
	if FleetAI.sails(world, {"role": Planner.ORDER_EXPLORE, "ships": [ship]}):
		failed.append("sails on 12 weeks")
	ship["provisions"] = 30 * 13
	if not FleetAI.sails(world, {"role": Planner.ORDER_EXPLORE, "ships": [ship]}):
		failed.append("stays on 13 weeks")
	print("FLEET MOVES " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

extends SceneTree

## FUN_000ab095 moves the nation at the cursor only: a computer's fleets lie still through the
## human's month and sail in their own round, after it.

func _initialize() -> void:
	var failed: Array[String] = []
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	var world := World.new()
	world.new_game(game._charts[0], {"map": 0, "year": 1540, "seed": 5, "level": 1})
	# France plays: England comes after Portugal and the pirates.
	var french := World.new()
	french.new_game(game._charts[0], {"map": 0, "year": 1540, "seed": 5, "level": 1, "seats": [1]})
	var order := french.round_order()
	Balance.player_nation = 0
	if order != ["spain", "portugal", Planner.PIRATES, "england"]:
		failed.append("the order: %s" % str(order))
	if world.round_order() != ["france", "spain", "portugal", Planner.PIRATES]:
		failed.append("the order from England: %s" % str(world.round_order()))
	var sailing: Dictionary = {}
	var months := 0
	while sailing.is_empty() and months < 40:
		for day in Balance.ROUND_STEPS:
			world.tick_step()
		months += 1
		world.reports.clear()
		world.tick_step()
		for owner in world.nations.keys():
			for fleet in world.nations[owner].get("fleets", []):
				if str(fleet.get("port_id", "")) == "" and not (fleet.get("lane", []) as Array).is_empty():
					sailing = fleet
	if sailing.is_empty():
		failed.append("no computer fleet ever sailed")
	else:
		var at: Vector2 = world.fleet_position(sailing)
		for day in Balance.ROUND_STEPS - world.step_in_round:
			world.tick_step()
		if world.fleet_position(sailing) != at:
			failed.append("a computer fleet moved in the human's month")
	# A battle waiting for its screens keeps the attacker where it began.
	if not sailing.is_empty():
		world.pending_battles.append({"owner": "france", "fleet": sailing, "target": {}, "target_owner": "player"})
		var there: Vector2 = world.fleet_position(sailing)
		for step in Balance.SAILING_STEPS:
			FleetAI.sail_step(world, "france")
		if world.fleet_position(sailing) != there:
			failed.append("the attacker sailed on from its battle")
		world.pending_battles.clear()
	# The flags stop for the computer that brought a battle, and pass on after it.
	game.world = world
	game._flags_left = ["france", "spain", Planner.PIRATES]
	world.reports.clear()
	world.reports.append({"title": "Battle", "body": "", "battle": {"owner": "spain"}})
	game._next_flags()
	if game._flags_left != [Planner.PIRATES] or game._round_flags.owners.size() > 2:
		failed.append("the flags ran past the battle: %s" % str(game._flags_left))
	print("FAILED: %s" % ", ".join(failed) if not failed.is_empty() else "rounds ok")
	quit(1 if not failed.is_empty() else 0)

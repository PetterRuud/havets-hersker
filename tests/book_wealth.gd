extends SceneTree

# The book's wealth pages keep the wealth afresh, as 1.3's do through 0x18d60 (#11): the goal's first
# tab under the wealth goal and Nasjonalbalanse's first two tabs every country in play, the finances
# the viewer's own. The other pages and tabs keep nothing.
func _initialize() -> void:
	var failed := []
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	await process_frame
	var world: World = game.world
	var market: Control = game._market
	var rival: String = world.nations.keys()[0]
	var cases := [
		# topic, tab, goal, the rival kept afresh, the viewer kept afresh
		["goal", 0, Balance.GOAL_WEALTH, true, true],
		["goal", 0, Balance.GOAL_WORLD, false, false],
		["goal", 1, Balance.GOAL_WEALTH, false, false],
		["countries", 0, Balance.GOAL_WORLD, true, true],
		["countries", 1, Balance.GOAL_WORLD, true, true],
		["countries", 2, Balance.GOAL_WORLD, false, false],
		["finances", 0, Balance.GOAL_WORLD, false, true],
		["war", 0, Balance.GOAL_WEALTH, false, false],
	]
	for case in cases:
		world.goal = int(case[2])
		var rival_was := world.kept_wealth(rival)
		var own_was := world.kept_wealth("player")
		world.nations[rival]["gold"] = int(world.nations[rival].get("gold", 0)) + 1000
		world.gold += 1000
		market.show_info(world, str(case[0]), "", int(case[1]))
		var rival_now := world.kept_wealth(rival)
		var own_now := world.kept_wealth("player")
		if rival_now != (world.total_wealth(rival) if bool(case[3]) else rival_was):
			failed.append("%s %d rival %d -> %d" % [case[0], case[1], rival_was, rival_now])
		if own_now != (world.total_wealth("player") if bool(case[4]) else own_was):
			failed.append("%s %d own %d -> %d" % [case[0], case[1], own_was, own_now])
	# Over the wire as any other command.
	var wired: Object = Commands.from_wire(Commands.to_wire(Commands.KeepWealth.new(true)))
	if wired == null or not bool(wired.get("all_four")):
		failed.append("the command over the wire")
	print("BOOK WEALTH OK" if failed.is_empty() else "BOOK WEALTH FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

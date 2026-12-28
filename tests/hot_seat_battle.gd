extends SceneTree

## Hot seat through the screens: a computer attacks the fleet of the human who isn't at the table.
## That human takes the chair for the battle (Seats.lend_for, 0x12d99, 0x3840d), steers their side,
## and the chair goes back to the seated human afterwards.

func _initialize() -> void:
	var failed: Array[String] = []
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	var charts: Array = game._charts
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5, "seats": [0, 2], "names": {2: "Bjarne"}, "level": 1})
	world.battle_screens = true
	game.world = world
	var parked := Balance.NATION_IDS[2]
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"])) + Vector2(3, 0)
	var ship := func() -> Dictionary:
		return {"type": "frigate", "crew": 80, "guns": 10, "gun_type": 2, "shot": 100, "morale": 0, "provisions": 800, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
	var theirs := {"id": "parked-1", "name": "Bjarnes", "port_id": "", "lane": [], "anchor": at, "ships": [ship.call()], "owner": parked}
	(world.nations[parked]["fleets"] as Array).append(theirs)
	var computer := ""
	for owner in world.nations.keys():
		if owner != parked and not Seats.parked(world, owner) and owner != Planner.PIRATES:
			computer = str(owner)
			break
	var raider := {"id": "raider-1", "name": "Raiders", "role": 3, "port_id": "", "lane": [], "anchor": at, "ships": [ship.call(), ship.call()], "owner": computer}
	(world.nations[computer]["fleets"] as Array).append(raider)
	world.reports.clear()
	FleetAI.engage(world, computer, raider, {"owner": parked, "fleet": theirs})
	if world.pending_battles.size() != 1 or world.reports.is_empty():
		failed.append("no battle queued: %d %s" % [world.pending_battles.size(), str(world.reports)])
	else:
		game._present_report()
		if Balance.player_nation != 2 or not game._battle_intro.visible:
			failed.append("the parked human did not take the chair: nation %d intro %s" % [Balance.player_nation, game._battle_intro.visible])
		game._on_battle_start()
		var view = game._sea_battle
		if not view.visible or view.human_side != 1 or bool(view.battle.auto_sides[1]):
			failed.append("the parked human does not steer the defence: side %d" % view.human_side)
		var battle: BattleSim = view.battle
		battle.kraken_battle = false
		battle.shown = false
		battle.run()
		game._on_battle_finished(battle)
		for _i in 3:
			await process_frame
		game._battle_results.visible = false
		game._sea_battle.visible = false
		game._battle_intro.visible = false
		game._after_battle()
		game._give_seat_back()
		if Balance.player_nation != 0 or world.seat != 0:
			failed.append("the chair did not come back: nation %d seat %d" % [Balance.player_nation, world.seat])
		if not Seats.parked(world, parked) or not world.nations.has(parked):
			failed.append("the parked human is gone: %s" % str(world.nations.keys()))
	print("HOT SEAT BATTLE OK" if failed.is_empty() else "HOT SEAT BATTLE FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

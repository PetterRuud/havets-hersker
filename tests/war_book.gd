extends SceneTree

# The Gefechtsbilanz: hulls won and lost, taken back when a prize returns, and the book's page.
func _initialize() -> void:
	var failed := []
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	game._chronicle_month = game.world.year * 12 + game.world.month
	var world: World = game.world
	var france: String = world.nations.keys()[0]
	var ship := {"type": "brig", "sail": 0, "crew": 20, "guns": 6, "shot": 10, "provisions": 10, "cargo": {}}
	BattleOutcome._book(world, "sunk", "player", france, ship)
	BattleOutcome._book(world, "taken", "player", france, ship)
	var won: Array = world.war_record["player"]["won_hulls"]["brig"]
	var lost: Array = world.war_record[france]["lost_hulls"]["brig"]
	if won[0] != 2 or lost[0] != 2 or int(won[1]) <= 0:
		failed.append("booked %s %s" % [str(won), str(lost)])
	BattleOutcome._unbook(world, "taken", "player", france, ship)
	if world.war_record["player"]["won_hulls"]["brig"][0] != 1:
		failed.append("unbooked")
	world.war_record["player"]["booty"] = [5, 1000]
	var market: Control = game._market
	var gains: Array = market._info_war(world, "Gains")
	var text := str(gains)
	# The page as the help's picture of 1.3 has it: the five hulls whatever was won, then the sums.
	if gains.size() != 17 or str(gains[0][0][1]) != "kriger vunnet side spillets start:" or str(gains[4][0][1]) != "brigg" or str(gains[8][0][1]) != "gallion":
		failed.append("gains %s" % text)
	var hull_worth := int(world.war_record["player"]["won_hulls"]["brig"][1])
	if str(gains[4][1][1]) != "1" or str(gains[10][1][1]) != Balance.coin(hull_worth) or str(gains[12][1][1]) != Balance.coin(1000) or str(gains[16][1][1]) != Balance.coin(hull_worth + 1000):
		failed.append("the gains' figures %s" % text)
	if market._info_ledger_lift("war", 1, 0) != 0.0 or market._info_ledger_lift("war", 1, 4) != -16.0 or market._info_ledger_lift("war", 1, 16) != -40.0:
		failed.append("the gains' gaps")
	var ships: Array = market._info_war(world, "Ships")
	if not ships.is_empty():
		failed.append("the Ships tab lists rows: %s" % str(ships))
	if market._info_war(world, "Losses").size() != 17:
		failed.append("losses")

	# A long page scrolls, within its rows.
	game._show_info("war", "")
	await process_frame
	market._info_row_count = 30
	market._info_scroll = 99
	market.show_info(world, "war", "", 0)
	if market._info_scroll != 0:
		failed.append("scroll past a short page %d" % market._info_scroll)
	print("WAR BOOK OK" if failed.is_empty() else "WAR BOOK FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

extends SceneTree

# FUN_00050590, FUN_000508a0 and FUN_00051b90: the winners' list, its file and its board.
func _record(game: int, score: int) -> Dictionary:
	return {"name": "Name %d" % game, "nation": 0, "months": 150, "start_year": 1540, "score": score, "banked": score - 7, "points": 7,
		"goal": Balance.GOAL_PORTS, "goal_value": 30, "level": 2, "map": 1, "game": game, "rank": 4}


func _initialize() -> void:
	var failed := []
	HallOfFame.path = UserFiles.at("hiscore_test.dat")
	DirAccess.remove_absolute(HallOfFame.path)

	# Records come back as written, best first, equal scores in the order they came, 49 bytes each.
	for pair in [[1, 500], [2, 900], [3, 500], [4, 700]]:
		if not HallOfFame.add(_record(pair[0], pair[1])):
			failed.append("add %d" % pair[0])
	var list := HallOfFame.entries()
	if list.map(func(item: Dictionary) -> int: return item["game"]) != [2, 4, 1, 3]:
		failed.append("order %s" % str(list))
	if list[0] != _record(2, 900):
		failed.append("round trip %s" % str(list[0]))
	if FileAccess.get_file_as_bytes(HallOfFame.path).size() != 4 * 0x31:
		failed.append("record size")

	# A game is listed once, and then no board follows. No score, no record, but a board.
	if HallOfFame.add(_record(2, 950)) or HallOfFame.entries().size() != 4:
		failed.append("game listed twice")
	if not HallOfFame.add(_record(9, 0)) or HallOfFame.entries().size() != 4:
		failed.append("zero score")

	# Below a full list a record stays out; above it the list reads 100 and writes 101.
	DirAccess.remove_absolute(HallOfFame.path)
	for game in 100:
		HallOfFame.add(_record(game + 1, 10000 - game))
	HallOfFame.add(_record(500, 5))
	if HallOfFame.place_of(HallOfFame.entries(), _record(500, 5)) != 0:
		failed.append("low record listed")
	HallOfFame.add(_record(501, 20000))
	if HallOfFame.entries()[0]["game"] != 501 or HallOfFame.entries().size() != 101:
		failed.append("high record %d" % HallOfFame.entries().size())

	# The first row: 0x51cb1, and the last one the board reaches.
	if HallOfFame.first_row(3) != 1 or HallOfFame.first_row(5) != 1 or HallOfFame.first_row(6) != 1 or HallOfFame.first_row(9) != 4:
		failed.append("first row")
	if HallOfFame.last_first_row(0) != 1 or HallOfFame.last_first_row(5) != 1 or HallOfFame.last_first_row(7) != 3 or HallOfFame.last_first_row(101) != 0x5e:
		failed.append("last first row")

	# The board: strips move a row, sides leave.
	DirAccess.remove_absolute(HallOfFame.path)
	for game in 7:
		HallOfFame.add(_record(game + 1, 1000 - game))
	var menu: Control = preload("res://src/view/ui/start_menu.gd").new()
	root.add_child(menu)
	await process_frame
	menu.open([], false)
	menu.click(Vector2(100, 357))
	var board: Control = menu.hall
	if not board.visible or board.records.size() != 7 or board.top != 1:
		failed.append("board shut")
	board.click(Vector2(300, 470))
	board.click(Vector2(300, 470))
	board.click(Vector2(300, 470))
	if board.top != 3:
		failed.append("down %d" % board.top)
	board.click(Vector2(300, 5))
	if board.top != 2:
		failed.append("up %d" % board.top)
	# A held strip goes on, about ten rows a second, as on the real game; let go, it stops.
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	press.position = Vector2(300, 5)
	board._gui_input(press)
	board.hold_step(0.25)
	if board.top != 1:
		failed.append("held up %d" % board.top)
	var release := InputEventMouseButton.new()
	release.button_index = MOUSE_BUTTON_LEFT
	release.position = Vector2(300, 5)
	board._gui_input(release)
	press.position = Vector2(300, 470)
	board._gui_input(press)
	board.hold_step(0.1)
	if board.top != 3:
		failed.append("held down %d" % board.top)
	board._gui_input(release)
	board.hold_step(1.0)
	if board.top != 3:
		failed.append("went on after the button was let go")
	board.click(Vector2(300, 5))
	menu.click(Vector2(10, 200))
	if board.visible:
		failed.append("side strip")
	board.open(_record(4, 997))
	if board.marked != 4 or board.top != 1:
		failed.append("marked %d" % board.marked)

	# The goal in MAIN's words, with 1.3's gaps between the parts (0xd4370).
	var goals := {"no": ["Verdensherred.", "Havner", "Rikdom", "mill."], "en": ["Domination", "Ports", "Wealth", "Mil."]}
	for language: String in ["en", "no"]:
		GameText.set_language(language)
		var said: Array = goals[language]
		var shown := []
		for goal in [[0, 0], [Balance.GOAL_PORTS, 30], [Balance.GOAL_WEALTH, 25000000]]:
			shown.append(board.goal_parts({"goal": goal[0], "goal_value": goal[1]}))
		if shown != [[[0, said[0]]], [[0, "30"], [4, said[1]]], [[0, said[2]], [14, "25"], [2, said[3]]]]:
			failed.append("the goals in %s are %s" % [language, shown])

	# A world's winner: the score is the bank, one more step, and the missions.
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "goal": Balance.GOAL_PORTS, "ports": 12, "level": 2, "year": 1600, "map": 0})
	world.price_word = 30
	world.year = 1602
	world.score_bank = 40000
	world.missions.points = 300
	# France, Spain and Portugal are in play beside England: D is 1 + 3 x 5.
	var step := Balance.rank_step(world.total_wealth(), world.ports_held(), 30, Balance.GOAL_PORTS, 0, 2, 3)
	var mine := HallOfFame.entry(world, "player")
	if mine["score"] != 40300 + step or mine["banked"] != 40000 + step or mine["points"] != 300:
		failed.append("score %s" % str(mine))
	if mine["start_year"] != 1600 or mine["months"] != 30 or mine["goal_value"] != 12 or mine["level"] != 2 or mine["game"] != world.game_id:
		failed.append("fields %s" % str(mine))
	var owner: String = world.nations.keys()[0]
	var theirs := HallOfFame.entry(world, owner)
	if theirs["points"] != 0 or theirs["nation"] != Balance.nation_index(owner) or theirs["name"] != Balance.nation_names[theirs["nation"]]:
		failed.append("computer %s" % str(theirs))

	# The last report of a won game writes the record and opens the board; a loss does neither.
	DirAccess.remove_absolute(HallOfFame.path)
	var game: Node = preload("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	game.world.game_over = true
	game.world.reports = [{"title": "Over", "body": "Lost."}]
	game._dismiss_report()
	# A loss has EXTRO1 under its box already, so no film follows it.
	if game._start_menu.film.name_playing != "":
		failed.append("a film after a loss")
	if game._start_menu.hall.visible or not HallOfFame.entries().is_empty():
		failed.append("a loss was listed")
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	game.world.game_over = true
	game.world.winner = "player"
	game.world.score_bank = 1000
	game.world.reports = [{"title": "Won", "body": "Won."}]
	game._dismiss_report()
	if game._start_menu.film.name_playing != "extro2":
		failed.append("no win film")
	game._start_menu.film.stop()
	if not game._start_menu.visible or not game._start_menu.hall.visible or game._start_menu.hall.marked != 1:
		failed.append("win showed no board")
	if HallOfFame.entries().size() != 1 or int(HallOfFame.entries()[0]["score"]) < 1000:
		failed.append("win not listed")
	game._start_menu.click(Vector2(10, 200))
	if game._start_menu.hall.visible or not game._start_menu.visible:
		failed.append("board left no menu")

	DirAccess.remove_absolute(HallOfFame.path)
	print("HALL OF FAME OK" if failed.is_empty() else "HALL OF FAME FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

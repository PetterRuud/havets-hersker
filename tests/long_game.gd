extends SceneTree

## Years of a real game: the menu's Start, the game's own loop, and every board, question,
## battle and flag answered the way a player's click does. One human, then two at one table.
## Nothing may stick, and the books must stay sane. LONG_MONTHS in the shell sets the length.

var game
var failed: Array[String] = []
var seen := {}


func _initialize() -> void:
	var months := int(OS.get_environment("LONG_MONTHS")) if OS.has_environment("LONG_MONTHS") else 6
	game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	Engine.time_scale = 40.0
	await _play({"map": 0, "year": 1540, "seed": 11, "level": 1}, months)
	await _play({"map": 3, "year": 1560, "seed": 12, "level": 2, "seats": [0, 2], "names": {2: "Bjarne"}}, months)
	Engine.time_scale = 1.0
	print("saw ", seen)
	print("FAILED: %s" % ", ".join(failed) if not failed.is_empty() else "long_game ok")
	quit(1 if not failed.is_empty() else 0)


func _play(settings: Dictionary, months: int) -> void:
	var menu = game._start_menu
	menu.visible = true
	menu.fresh = false
	menu.running = false
	game._on_menu_new_game(settings)
	menu.fresh = true
	menu._press("start")
	var world: World = game.world
	world.options["finance"] = false
	var start: int = world.year * 12 + world.month
	var last := start
	var stuck := 0
	var frames := 0
	while world.year * 12 + world.month - start < months and not world.game_over:
		await process_frame
		frames += 1
		if not _answer(world):
			world.paused = false
			world.run_speed = 0
		var now: int = world.year * 12 + world.month
		if now != last:
			last = now
			stuck = 0
			_check(world, now)
		stuck += 1
		if stuck > 60000:
			failed.append("stuck in %d: %s" % [now, _open_boards()])
			break
	Balance.player_nation = 0
	print("played %d months in %d frames, gold %d" % [last - start, frames, world.gold])


## What a click would do on whatever is open. True while something was.
func _answer(world: World) -> bool:
	if game._first_help.visible:
		game._first_help.visible = false
		return _saw("tip")
	if game._chronicle != null and game._chronicle.visible:
		game._chronicle.visible = false
		game._on_chronicle_closed()
		return _saw("chronicle")
	if game._round_flags != null and game._round_flags.visible:
		var click := InputEventMouseButton.new()
		click.pressed = true
		game._round_flags._gui_input(click)
		return _saw("flags")
	if game._battle_results.visible:
		game._battle_results.visible = false
		game._battle_results.closed.emit()
		return _saw("results")
	if game._sea_battle.visible:
		if not game._sea_battle.guards.is_empty():
			game._sea_battle.take_guard()
		if game._second_battle.visible and not game._second_battle.guards.is_empty():
			game._second_battle.take_guard()
		game._sea_battle.held = false
		game._sea_battle.cpu = true
		game._sea_battle.speed = game._sea_battle.SPEED_LEVELS - 1
		for side in 2:
			game._sea_battle.battle.auto_sides[side] = true
		return _saw("battle")
	if game._battle_intro.visible:
		game._battle_intro.visible = false
		game._battle_intro.start.emit()
		return _saw("intro")
	if game._treaty_question.visible:
		game._treaty_question.visible = false
		game._treaty_question.answered.emit(true)
		return _saw("question")
	if game._news_box.visible:
		game._news_box.visible = false
		game._news_box.closed.emit()
		return _saw("news")
	if game._report.visible:
		game._dismiss_report()
		return _saw("report")
	return false


func _saw(what: String) -> bool:
	seen[what] = int(seen.get(what, 0)) + 1
	return true


func _check(world: World, month: int) -> void:
	for fleet in world.fleets:
		for ship in fleet.get("ships", []):
			if int(ship.get("crew", 0)) < 0 or int(ship.get("shot", 0)) < 0 or int(ship.get("provisions", 0)) < 0:
				failed.append("month %d: a ship below zero in %s" % [month, str(fleet.get("name", ""))])
	for port in world.ports:
		if int(port.get("people", port.get("population", 0))) < 0:
			failed.append("month %d: %s has no people" % [month, str(port.get("name", ""))])
	if world.reports.size() > 200:
		failed.append("month %d: %d reports waiting" % [month, world.reports.size()])


func _open_boards() -> String:
	var open: Array = []
	for child in game.find_children("*", "Control", true, false):
		if child.visible and child.get_parent() == game.get_node_or_null("UI"):
			open.append(child.name)
	return "paused %s reports %d seat_due %s %s" % [str(game.world.paused), game.world.reports.size(), str(game.world.seat_due), str(open)]

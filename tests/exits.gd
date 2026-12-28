extends SceneTree

# The door widgets: the cursor on the edge and Escape one step out (FUN_00049f90, FUN_0007f5c0).
func _key() -> void:
	var event := InputEventKey.new()
	event.keycode = KEY_ESCAPE
	event.pressed = true
	root.push_input(event)
	await process_frame
	await process_frame
	var up := InputEventKey.new()
	up.keycode = KEY_ESCAPE
	root.push_input(up)
	await process_frame


func _hover(at: Vector2) -> void:
	var move := InputEventMouseMotion.new()
	move.position = at
	move.global_position = at
	root.push_input(move)
	await process_frame
	await process_frame


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var failed := []
	# The board's tick starts the game at once.
	var menu = game._start_menu
	menu.board_open = true
	menu._accept()
	for _i in 8:
		await process_frame
	if menu.visible or game.screen != game.Screen.CHART or not game._game_running:
		failed.append("the tick did not start the game")
	var world: World = game.world
	world.has_chronicle = false
	game._chronicle_month = 99999
	if game._chronicle != null:
		game._chronicle.visible = false
	game._first_help.visible = false
	world.reports.clear()
	var port_id := str(game.current_port_id)
	game._show_harbor(port_id)
	for _i in 3:
		await process_frame
	game._first_help.visible = false
	var size: Vector2 = Vector2(root.size)
	await _hover(Vector2(size.x / 2.0, size.y - 3.0))
	if game._cursor_frame() != Style.CURSOR_DOOR:
		failed.append("no door on the harbor's edge: %d" % game._cursor_frame())
	# A board stops the rest of the pass, but the door must still go back to the sword.
	game._report.visible = true
	await process_frame
	await process_frame
	if game._shown_cursor != Style.CURSOR_ARROW:
		failed.append("the door stayed under a board: %d" % game._shown_cursor)
	game._report.visible = false
	# The Game tab of the editor gets a drawn pointer, which must follow the chosen frame.
	game._draw_pointer()
	game._shown_cursor = -1
	await _hover(size / 2.0)
	await process_frame
	var sword: Texture2D = game._pointer.texture
	await _hover(Vector2(size.x / 2.0, size.y - 3.0))
	await process_frame
	if sword == null or game._pointer.texture == sword or game._shown_cursor != Style.CURSOR_DOOR:
		failed.append("the drawn pointer did not become the door")
	await _hover(size / 2.0)
	await process_frame
	if game._shown_cursor != Style.CURSOR_ARROW or game._pointer.texture.get_image().get_data() != sword.get_image().get_data():
		failed.append("the drawn pointer did not go back to the sword")
	# A wide window has margins beside the 4:3 picture; its edge is still the door.
	await _hover(Vector2(3.0, size.y / 2.0))
	if game._cursor_frame() != Style.CURSOR_DOOR:
		failed.append("no door on the window's edge in the harbor: %d" % game._cursor_frame())
	await _hover(size / 2.0)
	if game._cursor_frame() == Style.CURSOR_DOOR:
		failed.append("a door inside the harbor")
	game._show_plots()
	for _i in 3:
		await process_frame
	game._first_help.visible = false
	if game.screen != game.Screen.PLOTS:
		failed.append("not in the town")
	await _hover(Vector2(size.x / 2.0, 3.0))
	if game._cursor_frame() != Style.CURSOR_DOOR:
		failed.append("no door on the town's edge: %d" % game._cursor_frame())
	await _hover(Vector2(size.x - 3.0, size.y / 2.0))
	if game._cursor_frame() != Style.CURSOR_DOOR:
		failed.append("no door on the window's edge in the town: %d" % game._cursor_frame())
	await _hover(size / 2.0)
	if game._cursor_frame() == Style.CURSOR_DOOR:
		failed.append("a door inside the town")
	await _key()
	if game.screen != game.Screen.HARBOR:
		failed.append("Escape left the town for %d" % game.screen)
	# The kontor is a step of its own.
	game._market.visible = true
	game._market.show_market(world, port_id, "")
	await _key()
	if game._market.visible or game.screen != game.Screen.HARBOR:
		failed.append("Escape did not close the kontor alone: visible %s screen %d" % [game._market.visible, game.screen])
	await _hover(Vector2(size.x / 2.0, size.y - 3.0))
	await _key()
	if game.screen != game.Screen.CHART:
		failed.append("Escape left the harbor for %d" % game.screen)
	# The mouse has not moved, and the door is gone with its screen.
	if game._cursor_frame() != Style.CURSOR_ARROW:
		failed.append("the door stayed on the chart")
	# On a half-month map the turn ends with the round, though the month has not changed.
	Balance.time_fact = 0.5
	world.calendar_rounds = 0
	world.calendar_start = world.year * 12 + world.month - 1
	var month_was: int = world.month
	world.reports.clear()
	world.paused = false
	world.step_in_round = Balance.ROUND_STEPS
	game._turn_ended = true
	game._process(game.step_seconds() * 1.5)
	_finish_rounds(game)
	if world.month != month_was:
		failed.append("the first half-month round changed the month")
	if world.calendar_rounds != 1 or not world.paused or game._turn_ended:
		failed.append("the round did not end the turn: rounds %d paused %s asked %s" % [world.calendar_rounds, world.paused, game._turn_ended])
	# FUN_00099e50: a board opens alone.
	Balance.time_fact = 1.0
	game._show_chart()
	game.selected_fleet_id = ""
	game._show_port_info(port_id)
	if not game._port_card.visible:
		failed.append("the port card did not open")
	game._on_missions()
	if game._port_card.visible or not game._missions.visible:
		failed.append("the mission board did not open alone")
	game._show_port_info(port_id)
	if game._missions.visible or not game._port_card.visible:
		failed.append("the port card did not close the mission board")
	# The options last from game to game, and help off keeps the first help away.
	var saved_path: String = SoundOptions.path
	SoundOptions.path = UserFiles.at("test_setup.ini")
	world.options["tips"] = false
	SoundOptions.save_options(world.options)
	world.options["tips"] = true
	SoundOptions.load_options(world.options)
	if bool(world.options["tips"]):
		failed.append("the option was not kept")
	SoundOptions.values["music"] = 55
	SoundOptions.save()
	var after := {"tips": true}
	SoundOptions.load_options(after)
	if bool(after["tips"]):
		failed.append("saving the sound lost the options")
	game._first_help.active = true
	game._first_help.visible = false
	game._first_help._seen.erase("Worldmapagain")
	game._tip("Worldmapagain")
	if game._first_help.visible:
		failed.append("the first help came with help off")
	game._first_help.active = false
	DirAccess.remove_absolute(SoundOptions.path)
	SoundOptions.path = saved_path
	SoundOptions.values["music"] = 100
	world.options["tips"] = true
	print("EXITS OK" if failed.is_empty() else "EXITS FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)


## The computers' rounds now run a slice a frame behind the live flags: step the game, and the flag
## screen's own clock, until they close. True when the flags stood while they ran.
func _finish_rounds(game) -> bool:
	var flags_seen := false
	for _i in 4000:
		if not game.world.rounds_open:
			break
		if game._round_flags != null and game._round_flags.visible:
			flags_seen = true
			game._round_flags._process(1.0)
		game._process(0.01)
	return flags_seen

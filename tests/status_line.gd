extends SceneTree

## The remake's optional status line (src/view/ui/status_line.gd): off at first, F2 turns it on and
## off and keeps the choice, and a refusal without a [Warnung] text shows on it.
func _initialize() -> void:
	var failed := []
	var kept := FileAccess.get_file_as_string(StatusLine.path)
	var game: Node = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	for _i in 3:
		await process_frame
	game._on_menu_new_game({"map": 0, "year": 1540, "level": 3, "seed": 1540})
	game._start_menu.visible = false
	game._on_menu_start()
	await process_frame
	StatusLine.enabled = false
	game.status.say("x")
	if game.status.visible:
		failed.append("spoke while off")
	# A refusal the original names keeps its box and no line.
	var press := InputEventKey.new()
	press.keycode = KEY_F2
	press.pressed = true
	game._unhandled_input(press)
	if not StatusLine.enabled or game.status.text != GameText.ui("Status line on (F2)."):
		failed.append("F2 did not turn it on")
	StatusLine.enabled = false
	StatusLine.load_choice()
	if not StatusLine.enabled:
		failed.append("the choice was not kept")
	game._refuse("Nothing to move.")
	if not game.status.visible or game.status.text != GameText.ui("Nothing to move."):
		failed.append("refusal not shown: %s" % game.status.text)
	# The old line's messages, at their places.
	game.selected_fleet_id = ""
	game._plan_toward_port(str(game.world.ports[1]["id"]))
	if game.status.text != GameText.ui("Select a fleet first."):
		failed.append("no fleet: %s" % game.status.text)
	game._show_harbor(game.current_port_id)
	game._show_plots()
	game.plots.selected_good = ""
	var empty_lot: int = (game.world.port_by_id(game.current_port_id)["plots"] as Array).find("")
	if empty_lot >= 0:
		game._on_plot(empty_lot)
		if game.status.text != GameText.ui("Choose a good on the parchment first."):
			failed.append("no good: %s" % game.status.text)
	game._show_port_battle(game.current_port_id)
	if game.status.text == GameText.ui("Choose a good on the parchment first."):
		failed.append("the refused attack said nothing")
	game._show_chart()
	game._refuse("Nothing to move.")
	var room: Vector2 = root.get_visible_rect().size
	if game.status.get_global_rect().end.y > room.y + 1.0:
		failed.append("the line runs off the screen")
	game._unhandled_input(press)
	if StatusLine.enabled or game.status.text != GameText.ui("Status line off (F2)."):
		failed.append("F2 did not turn it off")
	await create_timer(StatusLine.SECONDS + 0.3).timeout
	await process_frame
	if game.status.visible:
		failed.append("did not fade")
	var back := FileAccess.open(StatusLine.path, FileAccess.WRITE)
	back.store_string(kept)
	back.close()
	print("STATUS LINE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

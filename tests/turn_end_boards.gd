extends SceneTree

## The remake's own: a yes to [Zugende] shuts every board, so the next turn opens on the chart
## with only what it brings (game.gd `_close_for_new_turn`).


func _initialize() -> void:
	var game: Node = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	game._chronicle_month = game.world.year * 12 + game.world.month
	await process_frame
	# A fleet card, the missions letter and a modal board are up as the month runs out.
	game._show_harbor(game.current_port_id)
	await process_frame
	game._on_buy_ship("brig", true)
	game._show_chart()
	await process_frame
	game._show_fleet_card()
	game._missions.visible = true
	game._open_modal()
	game._market.show_market(game.world, game.current_port_id, game.selected_fleet_id)
	await process_frame
	game.world.reports.clear()
	game._ask_end_of_turn()
	game._treaty_question.visible = false
	game._on_treaty_answer(true)
	var open: Array = []
	if game._fleet_card != null and game._fleet_card.visible:
		open.append("fleet card")
	if game._missions.visible:
		open.append("missions")
	if game._market.visible or game._dimmer.visible:
		open.append("modal board")
	if game._port_card.visible:
		open.append("port card")
	if not open.is_empty():
		push_error("still open after the turn ended: %s" % ", ".join(open))
		quit(1)
		return
	if not game._turn_ended or game.world.paused:
		push_error("the turn should run on after the yes")
		quit(1)
		return
	print("turn_end_boards: ok")
	quit(0)

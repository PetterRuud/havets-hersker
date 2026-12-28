extends SceneTree

## Opens each screen once so view scripts run outside the editor.


func _initialize() -> void:
	var packed: PackedScene = load("res://src/view/game.tscn")
	var game: Node = packed.instantiate()
	root.add_child(game)
	await process_frame
	# The game opens on the start menu; Start game goes on.
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	# A nation's port starts closed (FUN_001499e0); the voyage below needs one open.
	for port in game.world.ports:
		port["closed"] = false
	# The Chronik's first page is a screen of its own; tests/music_speech.gd has it.
	game._chronicle_month = game.world.year * 12 + game.world.month
	game._show_harbor("portsmouth")
	await process_frame
	game._on_buy_ship("brig", true)
	Commands.AutoFit.new(game.selected_fleet_id).apply(game.world)
	await process_frame
	game._on_building("market")
	await process_frame
	var local_good := str(game.world.port_by_id("portsmouth")["produces"][0])
	game._on_trade("buy", local_good, 10)
	await process_frame
	game._close_modal()
	game._on_building("shipyard")
	await process_frame
	game._close_modal()
	game._on_building("fort")
	await process_frame
	game._close_modal()
	game._show_plots()
	await process_frame
	game.plots.selected_good = local_good
	game._on_plot(2)
	await process_frame
	game._on_plot(2)
	await process_frame
	game._show_chart()
	await process_frame
	game._on_port_double_clicked("portsmouth")
	await process_frame
	game._show_chart()
	game._show_port_info("cadiz")
	await process_frame
	# A fleet away from Cadiz cannot attack it; the attack waits for a fleet at the port.
	game._show_port_battle("cadiz")
	await process_frame
	if game._battle_intro.visible or game._sea_battle.visible:
		push_error("The port attack started without a fleet at the port")
		quit(1)
		return
	game._on_back()
	await process_frame
	game._on_sail_requested("cadiz")
	await process_frame
	game._show_chart()
	await process_frame
	var fleet: Dictionary = game.world.fleet_by_id(game.selected_fleet_id)
	var start: Vector2 = game.world.fleet_position(fleet)
	var bombay: Dictionary = game.world.port_by_id("bombay")
	var sailed: Dictionary = game.world.follow_water([start, bombay["water"]])
	var around: float = game.world.route_length(sailed["points"], 0, 0.0)
	var straight := start.distance_to(bombay["water"])
	if around <= straight + 1.0:
		push_error("Bombay should be sailed around the land, got %s against %s" % [around, straight])
		quit(1)
		return
	game._on_fleet_clicked(game.selected_fleet_id)
	game._on_route_pressed()
	game._on_sea_clicked(start + Vector2(20, 0))
	game._on_wheel()
	for _step in 3:
		game._process(0.45)
	if not game._news_box.visible or not (_news("Hafenverlassen") in game._news_box._body.text):
		push_error("leaving harbor should open a board, got %s" % game._news_box._body.text)
		quit(1)
		return
	# 0xabbc5: the box comes before the fleet's first move, so it still lies on the port's spot.
	if game.world.fleet_position(fleet) != start:
		push_error("the fleet sailed on before its put-to-sea box: %s from %s" % [game.world.fleet_position(fleet), start])
		quit(1)
		return
	game._dismiss_report()
	game.world.paused = false
	var saw_arrival := false
	for _step in 80:
		if game._news_box.visible and _arrival(game._news_box._body.text):
			saw_arrival = true
			break
		if game._treaty_question.visible:
			game._treaty_question.visible = false
			game._on_treaty_answer(true)
			continue
		if game._report.visible or game._news_box.visible:
			game._dismiss_report()
			game.world.paused = false
			continue
		game.world.paused = false
		game._process(0.45)
	if not saw_arrival or not game.world.paused:
		push_error("arrival should pause on a board, got %s" % game._news_box._body.text)
		quit(1)
		return
	while game._report.visible or game._news_box.visible or not game.world.reports.is_empty():
		game._dismiss_report()
	var arriving: Dictionary = game.world.fleet_by_id(game.selected_fleet_id)
	arriving["dest_id"] = "cadiz"
	arriving["port_id"] = ""
	game.world._arrive(arriving)
	game._process(0.1)
	if not game._news_box.visible or not (_arrival(game._news_box._body.text)):
		push_error("harbor arrival should open a board, got %s" % game._news_box._body.text)
		quit(1)
		return
	game._dismiss_report()
	# The fleet waits at the gate; the next step (or the enter icon) docks it.
	if game._news_box.visible and (_news("ImHafen") in game._news_box._body.text):
		push_error("arrival should not dock at once")
		quit(1)
		return
	game.world.dock(arriving)
	game._present_report()
	if not game._news_box.visible or not (_news("ImHafen") in game._news_box._body.text):
		push_error("docking should follow arrival, got %s" % game._news_box._body.text)
		quit(1)
		return
	var logged := " ".join(game.world.notices)
	if not _arrival(logged) or not (_news("Hafenverlassen") in logged):
		push_error("news should keep the sailing reports, got %s" % logged)
		quit(1)
		return
	print("SCREENS OK")
	quit(0)


## The news boxes say NEWS.TXT's words in the language chosen (World.say).
func _news(key: String) -> String:
	return GameText.text("NEWS", key)


## [ZielBef], [ZielGes], [ZielGeb], [ZielVoll] or [ZielSee]: a fleet at its destination.
func _arrival(text: String) -> bool:
	for key in ["ZielBef", "ZielGes", "ZielGeb", "ZielVoll", "ZielSee"]:
		if _news(key) in text:
			return true
	return false

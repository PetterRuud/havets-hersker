extends SceneTree

## Seen on the real game (DOSBox 2026-11-17): the kontor opens on the fleet chosen in the harbor,
## and on its ship when one is marked, and its store arrows then fit that fleet.


func _initialize() -> void:
	var failed: Array = []
	var game: Node = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	game._chronicle_month = game.world.year * 12 + game.world.month
	await process_frame
	var home: String = game.current_port_id
	game._show_harbor(home)
	game._on_buy_ship("brig", true)
	var fleet_id: String = game.selected_fleet_id
	game._show_chart()
	# The chart's choice is gone (a new seat, or another fleet clicked), the harbor still shows it.
	game.selected_fleet_id = ""
	game._show_harbor(home)
	game.harbor.selected_ship = -1
	game._on_building("market")
	var market = game._market
	if market._kt_fleet != fleet_id or market._kt_fort:
		failed.append("the kontor opened on '%s' (fort %s), not the harbor's fleet" % [market._kt_fleet, market._kt_fort])
	market._kt_pick = [0, "shot"]
	market.show_market(game.world, home, game.selected_fleet_id)
	market._kontor_move(0, 1, 5)
	if int(game.world.fleet_by_id(fleet_id)["ships"][0].get("shot", 0)) != 5:
		failed.append("the shot arrow did not fit the fleet")
	game._close_modal()
	# A ship marked in the harbor is the kontor's ship.
	game.harbor.selected_ship = 0
	game._on_building("market")
	if market.kontor_ship != 0:
		failed.append("the marked ship was not the kontor's (%d)" % market.kontor_ship)
	game._close_modal()
	# With no fleet chosen in the harbor it is the fort's kontor.
	game._on_harbor_fleet("")
	game.harbor.selected_fleet = ""
	game._on_building("market")
	if not market._kt_fort:
		failed.append("with no fleet chosen the kontor was not the fort's")
	print("KONTOR FROM HARBOR " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

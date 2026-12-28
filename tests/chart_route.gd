extends SceneTree

# FUN_000a55b0 and FUN_0009f200: a course is set only through the Route symbol, a set course
# stays as it is, and Escape puts the old one back.
func _initialize() -> void:
	# The flips below save, and must not reach the player's own setup.ini.
	SoundOptions.path = UserFiles.at("chart_route_setup.ini")
	DirAccess.remove_absolute(SoundOptions.path)
	var failed := []
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	game._chronicle_month = game.world.year * 12 + game.world.month
	await process_frame
	var world: World = game.world
	var fleet: Dictionary = world.fleets[0] if not world.fleets.is_empty() else {}
	if fleet.is_empty():
		game._show_harbor("portsmouth")
		await process_frame
		game._on_buy_ship("brig", true)
		await process_frame
		fleet = world.fleet_by_id(game.selected_fleet_id)
	game._show_chart()
	await process_frame
	var id := str(fleet["id"])
	var start: Vector2 = world.fleet_position(fleet)
	var sea: Vector2 = world.port_by_id("cadiz")["water"]

	# A click on the sea with no route input does nothing.
	game.selected_fleet_id = id
	game._on_sea_clicked(sea)
	if not (fleet.get("order", {}) as Dictionary).is_empty():
		failed.append("sea click set a course")
	game._on_waypoint_clicked(sea)
	if not (fleet.get("order", {}) as Dictionary).is_empty():
		failed.append("right click set a course")

	# The route line runs over the water.
	var leg: Array = world.sea_leg(start, sea)
	if leg.size() < 2:
		failed.append("no line over the water")
	for point in leg:
		if not world._sea_open(world._sea_cell(point)):
			failed.append("the line crosses land at %s" % str(point))
			break

	# The right click's box: only the sextant with the plus keeps the stop.
	var stops: Array = []
	var chart: Control = game.chart
	var on_stop := func(at: Vector2) -> void: stops.append(at)
	chart.waypoint_clicked.connect(on_stop)
	chart.open_stop_box(Vector2(100, 100), sea)
	chart.stop_box_pressed(false)
	if not stops.is_empty():
		failed.append("the plain sextant added a stop")
	chart.open_stop_box(Vector2(100, 100), sea)
	chart.stop_box_pressed(true)
	if stops != [sea]:
		failed.append("the sextant with the plus added no stop")
	# FUN_0009efe0: in the route input the box comes on a held left button, and the release
	# over the sextant with the plus keeps the stop; a quick press and release is a click.
	stops.clear()
	var sea_clicks: Array = []
	var on_sea := func(at: Vector2) -> void: sea_clicks.append(at)  # a click on the sea, a fleet or a port
	var on_fleet := func(_id: String) -> void: sea_clicks.append(_id)
	chart.sea_clicked.connect(on_sea)
	chart.fleet_clicked.connect(on_fleet)
	chart.port_clicked.connect(on_fleet)
	chart.fleet_clicked.disconnect(game._on_fleet_clicked)
	chart.port_clicked.disconnect(game._queue_port_info)
	chart.sea_clicked.disconnect(game._on_sea_clicked)
	chart.waypoint_clicked.disconnect(game._on_waypoint_clicked)
	chart.routing = true
	var spot: Vector2 = chart._project(sea)
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	press.position = spot
	var release := press.duplicate()
	release.pressed = false
	chart._gui_input(press)
	chart._gui_input(release)
	if chart._stop_box != null or sea_clicks.size() != 1 or not stops.is_empty():
		failed.append("a quick press in the route input was not a click")
	chart._gui_input(press)
	chart._route_press["time"] = int(chart._route_press["time"]) - chart.STOP_HOLD_MSEC
	chart._process(0.0)
	if chart._stop_box == null:
		failed.append("holding the button opened no stop box")
	else:
		var plus: TextureButton = chart._stop_box.get_child(1)
		release.position = plus.position + plus.size * plus.scale * 0.5
		chart._gui_input(release)
		if stops.size() != 1 or sea_clicks.size() != 1 or chart._stop_box != null:
			failed.append("the release on the sextant with the plus kept no stop")
	chart._gui_input(press)
	chart._route_press["time"] = int(chart._route_press["time"]) - chart.STOP_HOLD_MSEC
	chart._process(0.0)
	release.position = spot + Vector2(200, 200)
	chart._gui_input(release)
	if stops.size() != 1 or sea_clicks.size() != 1 or chart._stop_box != null:
		failed.append("a release away from the box did something")
	# The remake's own right click in the route input opens the stop box. With "Høyreklikk: ingen"
	# on the Innstillinger board it does nothing, as the original's (seen in DOSBox 2026-12-18): no
	# box, no stop, no click, and the input stays open.
	var right_press := InputEventMouseButton.new()
	right_press.button_index = MOUSE_BUTTON_RIGHT
	right_press.pressed = true
	right_press.position = spot
	chart._gui_input(right_press)
	if chart._stop_box == null:
		failed.append("the right click opened no stop box")
	chart.stop_box_pressed(false)
	RemakeOptions.route_right_click = false
	chart._gui_input(right_press)
	if chart._stop_box != null or not chart.routing or stops.size() != 1 or sea_clicks.size() != 1:
		failed.append("the right click did something with Høyreklikk: ingen")
	RemakeOptions.route_right_click = true
	chart.routing = false
	chart.sea_clicked.disconnect(on_sea)
	chart.fleet_clicked.disconnect(on_fleet)
	chart.port_clicked.disconnect(on_fleet)
	chart.fleet_clicked.connect(game._on_fleet_clicked)
	chart.port_clicked.connect(game._queue_port_info)
	chart.sea_clicked.connect(game._on_sea_clicked)
	chart.waypoint_clicked.connect(game._on_waypoint_clicked)
	chart.waypoint_clicked.disconnect(on_stop)

	# A harbor under the mouse in the route input shows its panel, to look at only.
	game._on_route_hover("cadiz")
	if not game._port_card.visible or game._port_card.mouse_behavior_recursive != Control.MOUSE_BEHAVIOR_DISABLED:
		failed.append("the hover panel is missing or takes clicks")
	game._on_route_hover("")
	# FUN_000bafc0 and FUN_000ba860: the Pause key and the quit keys stop the game.
	var key := InputEventKey.new()
	key.keycode = KEY_PAUSE
	key.pressed = true
	game._input(key)
	if game._hold == null or not game._hold.visible or not paused:
		failed.append("pause screen")
	else:
		game._hold.close()
	key.keycode = KEY_Q
	key.ctrl_pressed = true
	game._input(key)
	if not game._hold.visible or not game._hold._box.visible or not paused:
		failed.append("quit box")
	game._hold.close()
	# FUN_0009f200: the mouse on a known harbor's water cell makes that harbor the route's end.
	var known_port: Dictionary = {}
	for port: Dictionary in world.ports:
		if world.port_known(str(port["id"])):
			known_port = port
			break
	if game.chart._route_port(game.chart._project(known_port["water"])) != str(known_port["id"]):
		failed.append("the route does not snap to the harbor")
	if game.chart._route_port(game.chart._project(Vector2(known_port["water"]) + Vector2(world.sea_cell * 6, world.sea_cell * 6))) == str(known_port["id"]):
		failed.append("the route snaps from far off")
	# FUN_000a4210: only a ship in the view opens the transfer, and only on an own fleet.
	var scene_view: Control = preload("res://src/view/map/fleet_view.gd").new()
	scene_view.ships.assign([0, 1])
	scene_view.slots.assign([0, 1])
	if scene_view.ship_at(scene_view.ship_place(1) + Vector2(5, 5)) != 1 or scene_view.ship_at(Vector2(170, 5)) != -1:
		failed.append("ship hit area")
	scene_view.clickable = false
	if scene_view.ship_at(scene_view.ship_place(1) + Vector2(5, 5)) != -1:
		failed.append("a foreign ship is clickable")
	scene_view.free()
	# The rolled sites: six in Portsmouth, three of each good, all the town's.
	var home: Dictionary = world.port_by_id("portsmouth")
	var sites := 0
	for index in (home["plots"] as Array).size():
		if str(home["plots"][index]) != "":
			sites += 1
			if str(home["plot_owners"][index]) != "neutral":
				failed.append("a map site has an owner")
	if sites != 6:
		failed.append("Portsmouth has %d sites" % sites)
	# A build button rebuilds the list it sits in; the click must not free it mid-signal.
	game._show_harbor("portsmouth")
	await process_frame
	game._on_building("town")
	await process_frame
	var pressed: Control = null
	for cell in game.plots._build_cells:
		if cell is TextureButton:
			pressed = cell
			break
	if pressed == null:
		failed.append("no build button")
	else:
		pressed.pressed.emit()
		if pressed.get_parent() != null or game.plots.selected_good == "" or not is_instance_valid(pressed):
			failed.append("build button not replaced")
		var before: int = world.gold
		var plot: int = (world.port_by_id("portsmouth")["plots"] as Array).find("")
		var chosen: String = game.plots.selected_good
		if not game.plots._slots.get_child(plot).visible:
			failed.append("no pennant on the free lot")
		game._on_plot(plot)
		await process_frame
		if game.plots.selected_good != "":
			failed.append("the building stayed in hand")
		if world.gold >= before or str(world.port_by_id("portsmouth")["plots"][plot]) != chosen:
			failed.append("no factory built on plot %d" % plot)
	game._show_chart()
	await process_frame
	# FUN_0009d8e0: the board's planks and pictures follow the status.
	var orders = world.missions
	orders.mission_id = 2
	orders.start_name = "Lissabon"
	orders.goal_name = "Portsmouth"
	for phase in ["offered", "active", "success", "failed", ""]:
		orders.phase = phase
		game._missions.visible = false
		game._on_missions()
		var plank: Array = [game._missions._yes.visible, game._missions._no.visible, game._missions._stop.visible]
		# With no order waiting the press opens nothing: orders come at the round's start.
		if phase == "":
			if game._missions.visible or orders.phase != "":
				failed.append("a press with no order opened one")
			continue
		var wanted: Array = [phase == "offered", phase == "offered", phase == "active"]
		if plank != wanted or not game._missions.visible:
			failed.append("mission planks in phase %s: %s" % [phase, plank])
	# The coins follow +0xcd, the gold letter the end left (0x88cb7), on both end pages.
	orders.phase = "success"
	var mission: Dictionary = orders.current().duplicate()
	orders.gold_letter = "STDLOHN"
	if game._missions._picture_number(orders, mission) != 11:
		failed.append("a gold reward shows the coins")
	orders.phase = "failed"
	orders.gold_letter = "stdpleite"
	if game._missions._picture_number(orders, mission) != 11:
		failed.append("a fine with no gold shows the coins")
	orders.gold_letter = ""
	orders.phase = "success"
	mission["reward_gold"] = 0
	mission["success_picture"] = "frau"
	if game._missions._picture_number(orders, mission) != 8:
		failed.append("mission picture by word")
	orders.phase = ""
	orders.mission_id = 0
	game._missions.visible = false
	# FUN_000a71e0: the Optionstafel flips a row, stops the clock and puts it back.
	world.paused = false
	game._on_options()
	var board: Control = game._options
	if not board.visible or not world.paused or board._values["chronicle"].text != GameText.text("MAIN", "An"):
		failed.append("options board")
	board.flip("chronicle")
	if bool(world.options["chronicle"]) or board._values["chronicle"].text != GameText.text("MAIN", "Aus"):
		failed.append("options flip")
	board.flip("chronicle")
	board.flip("tips")
	if bool(world.options["tips"]):
		failed.append("tip option")
	board.flip("tips")
	board.close()
	if board.visible or world.paused:
		failed.append("options close")
	# PLAYER_CHANGE_SCREEN: the computer nations' flags in turn, song 20, then the song stops.
	var turn: Array = game.round_owners()
	if turn != ["france", "spain", "portugal"] and turn != ["france", "spain", "portugal", "pirates"]:
		failed.append("round owners %s" % [turn])
	game._show_round_flags()
	if game._round_flags == null or not game._round_flags.visible or game.jukebox.current != Jukebox.ROUNDS or game._round_flags.owners.size() != turn.size() - 1 or game._round_flags._flag == null:
		failed.append("flag screen")
	else:
		game._round_flags._time = 1.5
		game._round_flags._process(0.0)
		if game._round_flags.owners.size() != turn.size() - 2:
			failed.append("next flag")
		world.statement = {"capital": 1000, "taxes": 50, "total": 1050}
		game._round_flags.close()
		if game._round_flags.visible or game.jukebox.is_playing():
			failed.append("flag screen stayed")
		# FUN_00015fc0: the statement follows on the next pass (nothing else first), unless the
		# Finanzen option is off.
		game._process(0.0)
		if game._finance == null or not game._finance.visible:
			failed.append("statement missing")
		else:
			game._finance.close()
		world.options["finance"] = false
		game._show_finance()
		if game._finance != null and game._finance.visible:
			failed.append("statement with the option off")
		world.options["finance"] = true
	# The real month end: the flags, then the statement, then the round goes on.
	world.reports.clear()
	world.paused = false
	world.run_speed = 0
	world.step_in_round = Balance.ROUND_STEPS
	game._turn_ended = true
	var month_was: int = world.month
	game._process(game.step_seconds() * 1.5)
	var flags_stood: bool = _finish_rounds(game)
	if world.month == month_was or not flags_stood or not world.paused or world.rounds_open:
		failed.append("month end shows no flags: month %d flags %s" % [world.month, flags_stood])
	if game._round_flags.visible:
		game._round_flags.close()
	game._process(0.0)
	if not game._finance.visible or int(world.statement.get("total", -1)) != world.gold:
		failed.append("month end shows no statement")
	# One board at a time, in the original's order: the promotion (shown at the round end,
	# FUN_000a9e00), then the statement (0xa98d4), then the other news.
	game._finance.close()
	# The month's Chronik is not part of this.
	var chronicle_was: int = game._chronicle_month
	game._chronicle_month = world.year * 12 + world.month
	world.reports.clear()
	world.reports.append({"title": "News", "body": "A hull is finished.", "film": "escrd09", "fleet_id": "gone-fleet"})
	world.reports.append({"title": "Utpekt til mesterkjøpmann", "body": "Promoted.", "film": "rank1", "first": true})
	game._finance_due = true
	game._process(0.0)
	var promoted: bool = game._news_box.visible and str(world.reports[0].get("title", "")) == "Utpekt til mesterkjøpmann"
	if not promoted or game._finance.visible:
		failed.append("the promotion did not come first, alone (statement %s)" % game._finance.visible)
	game._dismiss_report()
	game._process(0.0)
	if not game._finance.visible or game._news_box.visible:
		failed.append("the statement did not follow the promotion alone")
	game._finance.close()
	game._process(0.0)
	if not game._news_box.visible or str(world.reports[0].get("title", "")) != "News":
		failed.append("the other news did not come after the statement")
	game._dismiss_report()
	world.reports.clear()
	game._chronicle_month = chronicle_was
	game._finance.open(world.statement)
	# 0x15eb3 (1.3 0xdcb93): a right click on the panel opens the book at Finanzen; beside it the
	# book opens at topic 1 (tests/close_boards.gd).
	var right := InputEventMouseButton.new()
	right.button_index = MOUSE_BUTTON_RIGHT
	right.pressed = true
	right.position = Vector2(320, 240)
	game._finance._gui_input(right)
	if game._finance.visible or str(game._market._info_topic) != "finances":
		failed.append("the statement's right click")
	game._show_chart()
	# 1.3 0xfb930 puts the screen back when the book closes, and the statement's loop (0xdcc50)
	# goes on: the statement is up again until it is closed.
	if not game._finance.visible:
		failed.append("the statement did not come back after the book")
	game._finance.close()
	world.reports.clear()
		# FUN_0009ea70: a fleet shows the panel too, its hold in full only for the nation's own.
	game._on_route_hover("", id)
	if game._fleet_hover == null or not game._fleet_hover.visible or game._fleet_hover.mouse_filter != Control.MOUSE_FILTER_IGNORE:
		failed.append("the fleet hover panel is missing")
	else:
		var own_lines := _lines(game._fleet_hover)
		var foreign: Dictionary = fleet.duplicate()
		game._fleet_hover.show_fleet(world, "spain", foreign, false)
		var foreign_lines := _lines(game._fleet_hover)
		if own_lines.find("Repair") < 0 or foreign_lines.find("Repair") >= 0 or foreign_lines.find("Leaks") < 0 or foreign_lines.size() >= own_lines.size():
			failed.append("hold not cut for a foreign fleet %s" % [foreign_lines])
	game._on_route_hover("")
	if game._fleet_hover != null and game._fleet_hover.visible:
		failed.append("the fleet hover panel stayed")
	if game._port_card.visible or game._port_card.mouse_behavior_recursive != Control.MOUSE_BEHAVIOR_INHERITED:
		failed.append("the hover panel stayed")

	# 0x9f62d..0x9f923: over land the route input keeps its last target, so after passing over
	# Portsmouth a click on the coast beside it takes Portsmouth.
	var portsmouth: Dictionary = world.port_by_id("portsmouth")
	if portsmouth.is_empty():
		failed.append("no Portsmouth")
	else:
		chart.routing = true
		var pw := Vector2(portsmouth["water"])
		var land := Vector2.INF
		for dy in range(-2, 3):
			for dx in range(-2, 3):
				var cell := Vector2i(pw / float(world.sea_cell)) + Vector2i(dx, dy)
				if land == Vector2.INF and not world._sea_open(cell):
					land = (Vector2(cell) + Vector2(0.5, 0.5)) * float(world.sea_cell)
		if land == Vector2.INF or not world.port_known("portsmouth"):
			failed.append("no coast beside Portsmouth to test on")
		var kept: Dictionary = chart.route_target(chart._project(pw))
		var after: Dictionary = chart.route_target(chart._project(land)) if land != Vector2.INF else {}
		if str(kept.get("port", "")) != "portsmouth" or str(after.get("port", "")) != "portsmouth":
			failed.append("the route input lost Portsmouth over the land: %s" % str(after))
		chart.routing = false
		if not chart._route_kept.is_empty():
			failed.append("the kept target outlived the route input")
	# A fleet on its way is led by one step of its own path.
	var sailing := {"lane": [Vector2(sea), Vector2(sea) + Vector2(64, 0)], "segment": 0, "segment_progress": 0.0}
	if world.fleet_lead(sailing).distance_to(world.fleet_position(sailing)) > float(world.sea_cell) + 0.5:
		failed.append("the lead is more than a step")

	# While a new route is chosen, the line starts at the fleet, not at the old lane's far end.
	var old_lane := {"id": "lane-test", "lane": [Vector2(sea), Vector2(sea) + Vector2(400, 0)], "segment": 0, "segment_progress": 0.0, "order": {}}
	game.chart.routing = true
	var preview: PackedVector2Array = game.chart.course_path(old_lane)
	game.chart.routing = false
	var lane_end: Vector2 = game.chart._project(Vector2(sea) + Vector2(400, 0))
	if preview.is_empty() or preview[0].distance_to(game.chart._fleet_point(old_lane)) > 1.0 or Array(preview).any(func(p: Vector2) -> bool: return p.distance_to(lane_end) < 1.0):
		failed.append("the route line still ran through the old lane's end")

	# The buy panel's book button opens the ship page.
	var infos: Array = []
	game._market.ship_info.connect(func(kind: String) -> void: infos.append(kind))
	game._market.show_buy_ship(world, "brig", str(world.ports[0]["id"]))
	var books: Array = game._market._fit.get_children().filter(func(node: Node) -> bool: return node is TextureButton and _same_art((node as TextureButton).texture_normal, Style.gcomms_icon(10, false)))
	if books.is_empty():
		failed.append("the buy panel has no book button")
	else:
		(books[0] as TextureButton).pressed.emit()
	if infos != ["brig"]:
		failed.append("the buy panel's book opened no ship page: %s" % str(infos))

	# A click on a port shows its panel and sets no course.
	game._queue_port_info("cadiz")
	if not (fleet.get("order", {}) as Dictionary).is_empty():
		failed.append("port click set a course")

	# The fleet opens the board; Route opens the input; a click fixes it and ends it.
	game._on_fleet_clicked(id)
	if not game._fleet_card.visible:
		failed.append("no board")
	# Seen on the real game: at sea with no course the anchor is greyed, and lit with one.
	if str(fleet.get("port_id", "")) == "" and (fleet.get("order", {}) as Dictionary).is_empty() and (fleet.get("lane", []) as Array).size() < 2 and str(fleet.get("dest_id", "")) == "" and not game._fleet_card._stop.disabled:
		failed.append("the anchor was offered with no course")
	game._on_route_pressed()
	if not game.chart.routing or game._fleet_card.visible:
		failed.append("no route input")
	# The destination's panel goes with the input; the list of what stands at the fleet's place
	# comes back with the card, the fleet and its port when it lies in one (seen in DOSBox).
	game._on_route_hover("cadiz")
	game._queue_port_info("cadiz")
	var list_open: bool = game.chart._list != null and game.chart._list.visible
	if game._port_card.visible or list_open != (str(fleet.get("port_id", "")) != ""):
		failed.append("after the route: port panel %s, list %s, berth '%s'" % [game._port_card.visible, list_open, fleet.get("port_id", "")])
	var order: Dictionary = fleet.get("order", {})
	if not bool(order.get("fixed", false)) or str(order.get("dest_id", "")) != "cadiz" or game.chart.routing:
		failed.append("port not fixed %s" % str(order.keys()))
	# The end of FUN_0009f200: the fleet stays chosen and its card comes back with the route.
	if game.selected_fleet_id != id or not game._fleet_card.visible or not game.chart.course_shown:
		failed.append("the card and route did not come back after the route was set")
	if str(fleet.get("port_id", "")) == "" and game._fleet_card._stop.disabled and game._fleet_card.near_port == "":
		failed.append("the anchor was greyed on a fleet with a course after the route was set")

	# The set course stays: more clicks change nothing.
	var kept: Dictionary = (fleet["order"] as Dictionary).duplicate(true)
	game._on_sea_clicked(start + Vector2(30, 30))
	game._on_waypoint_clicked(start + Vector2(30, 30))
	game._queue_port_info("trinidad")
	if fleet["order"] != kept:
		failed.append("course changed after it was set")

	# Route again, then Escape: the old course is back.
	game._on_fleet_clicked(id)
	game._on_route_pressed()
	if not (fleet["order"] as Dictionary).is_empty():
		failed.append("old route not cleared")
	game._clear_course()
	if fleet["order"] != kept or game.chart.routing:
		failed.append("escape")
	if not game._fleet_card.visible or not game.chart.course_shown:
		failed.append("the card did not come back after Escape")

	# Escape with no input leaves the course alone.
	game._clear_course()
	if fleet["order"] != kept:
		failed.append("escape outside")

	# A right click adds a stop; the left click ends on the target.
	game._on_fleet_clicked(id)
	game._on_route_pressed()
	game._on_waypoint_clicked(world.port_by_id("nantes")["water"])
	if not game.chart.routing:
		failed.append("stop ended the input")
	game._on_sea_clicked(world.port_by_id("cadiz")["water"])
	if game.chart.routing or (fleet["order"]["anchors"] as Array).size() < 3:
		failed.append("stop %s" % str(fleet.get("order", {}).keys()))

	# Anchor at sea: the route goes and the fleet stays where it is.
	fleet["port_id"] = ""
	fleet["anchor"] = start
	fleet["lane"] = [start, sea]
	fleet["segment"] = 0
	fleet["segment_progress"] = 0.0
	game._on_fleet_clicked(id)
	game._show_fleet_card()
	if game._fleet_card._stop.disabled:
		failed.append("the anchor was greyed on a fleet with a course")
	var there: Vector2 = world.fleet_position(fleet)
	game._on_anchor_pressed()
	if not (fleet["lane"] as Array).is_empty() or (fleet["order"] as Dictionary).size() != 0 or world.fleet_position(fleet).distance_to(there) > 0.1:
		failed.append("anchor")
	# Seen on the real game: at sea with no course the anchor is greyed.
	game._show_fleet_card()
	if game._fleet_card.near_port == "" and not game._fleet_card._stop.disabled:
		failed.append("the anchor was offered with no course")

	# On a harbor's point the symbol is InHafen; three pixels off it is not (1.3 0xf4de0, the
	# harbor the lookout shows).
	var harbor: Dictionary = world.port_by_id("cadiz")
	fleet["anchor"] = harbor["water"] + Vector2(3, 0)
	if world.port_near_fleet(fleet) != "":
		failed.append("near from three pixels off: %s" % world.port_near_fleet(fleet))
	fleet["anchor"] = harbor["water"]
	if world.port_near_fleet(fleet) != "cadiz":
		failed.append("near %s" % world.port_near_fleet(fleet))
	# The clock: the wheel runs and stops it, a route takes effect on the next day, a set route
	# can be replaced at sea, the route input holds time, and the month's end stops the clock.
	fleet["anchor"] = start
	fleet["lane"] = []
	game._on_fleet_clicked(id)
	game._on_route_pressed()
	game._on_sea_clicked(sea)
	game._on_wheel()
	if world.paused:
		failed.append("wheel did not start the clock")
	# 0x985c6: the wheel's press closes the boards first.
	if game._fleet_card.visible or game._port_card.visible:
		failed.append("the fleet card stayed as the clock started")
	world.step_in_round = 5
	game._process(game.step_seconds() + 0.01)
	if (fleet["lane"] as Array).size() < 2 or not (fleet["order"] as Dictionary).is_empty():
		failed.append("route not applied")
	game._dismiss_report()
	world.paused = true
	var aim: Vector2 = world.port_by_id("nantes")["water"]
	game._on_fleet_clicked(id)
	game._on_route_pressed()
	# A fleet under way: the new line starts at the fleet, not at the end of the voyage it is on.
	var voyage_end: Vector2 = game.chart._project((fleet["lane"] as Array).back())
	var under_way: PackedVector2Array = game.chart.course_path(fleet, game.chart._project(aim))
	if under_way.size() < 2 or under_way[0].distance_to(game.chart._project(world.fleet_position(fleet))) > 2.0:
		failed.append("route preview does not start at the fleet")
	for point in under_way:
		if point.distance_to(voyage_end) < 1.0:
			failed.append("route preview runs by the old voyage's end")
			break
	var day := world.step_in_round
	world.paused = false
	game._process(game.step_seconds() * 3.0)
	if world.step_in_round != day:
		failed.append("clock ran during the route input")
	game._on_sea_clicked(aim)
	world.reports.clear()
	world.step_in_round = Balance.ROUND_STEPS
	world.paused = false
	game._process(game.step_seconds() + 0.01)
	if not world.paused or world.step_in_round != Balance.ROUND_STEPS or not game._treaty_question.visible:
		failed.append("no end of turn question %d" % world.step_in_round)

	# A no stays in the month, and the wheel asks again; a yes ends it and stops the clock.
	game._treaty_question.visible = false
	game._on_treaty_answer(false)
	if not world.paused or world.step_in_round != Balance.ROUND_STEPS:
		failed.append("no did not stay")
	game._on_wheel()
	# The time is used up, so the box asks again on the next frame, without the clock running a step.
	game._process(0.001)
	if not game._treaty_question.visible or game._step_bank != 0.0:
		failed.append("no second question")
	# The question stands over the fleet card, which is made later and would lie above it.
	if game._fleet_card != null and game._treaty_question.get_index() < game._fleet_card.get_index():
		failed.append("the end of turn question is under the fleet card")
	game._treaty_question.visible = false
	game._on_treaty_answer(true)
	game._process(game.step_seconds() + 0.01)
	if not world.paused or world.step_in_round != 1:
		failed.append("yes did not end the month %d" % world.step_in_round)
	world.reports.clear()
	game._report.visible = false
	# 0x9ae04: opening a board stops the clock; the same fleet again closes it. The card is still
	# open from the routes above, as it stays after one is set.
	game._fleet_card.visible = false
	world.paused = false
	game._on_fleet_clicked(id)
	if not world.paused or not game._fleet_card.visible:
		failed.append("board did not stop the clock")
	game._on_fleet_clicked(id)
	if game._fleet_card.visible:
		failed.append("second click did not close the board")

	# The lookout: a foreign port beside the fleet can be attacked, a partner in peace cannot.
	Diplomacy.clear_treaties(world)
	var near: Dictionary = world.port_by_id("cadiz")
	near["owner"] = world.nations.keys()[0]
	fleet["port_id"] = ""
	fleet["lane"] = []
	fleet["anchor"] = near["water"] + Vector2(2, 2)
	if not world.in_sight(fleet).is_empty():
		failed.append("a port two pixels off is in sight")
	fleet["anchor"] = near["water"]
	# The harbor comes after the fleets in sight (1.3 0x9ad20's order), a fleet lying there first.
	var harbor_seen := func() -> Dictionary:
		for item: Dictionary in world.in_sight(fleet):
			if item.has("port"):
				return item
		return {}
	var seen: Dictionary = harbor_seen.call()
	if seen.is_empty() or not bool(seen["hostile"]):
		failed.append("sight %s" % str(seen))
	game._on_fleet_clicked(id)
	if not game._fleet_card._attack.visible:
		failed.append("no attack symbol")
	Diplomacy.sign_treaty(world, "player", str(near["owner"]), "peace")
	if bool(harbor_seen.call().get("hostile", true)):
		failed.append("peace partner hostile")
	# A foreign fleet shows only once sighted, and then opens a board with no symbols.
	var owner: String = world.nations.keys()[0]
	var foe := {"id": "foe-1", "name": "Foe", "owner": owner, "port_id": "", "lane": [], "anchor": fleet["anchor"] + Vector2(40, 0), "ships": [{"type": "brig", "crew": 10}]}
	FleetAI.nation_fleets(world.nations[owner]).append(foe)
	world.sighted.clear()
	world.look_out()
	if not world.sighted_fleet("foe-1").is_empty():
		failed.append("seen out of reach")
	foe["anchor"] = fleet["anchor"] + Vector2(5, 3)
	world.look_out()
	if not world.sighted_fleet("foe-1").is_empty():
		failed.append("a fleet off the very point is sighted")
	foe["anchor"] = fleet["anchor"]
	world.look_out()
	if world.sighted_fleet("foe-1").is_empty():
		failed.append("not sighted")
	# FUN_000a55b0 / 1.3 0xf7060: the lookout's choice holds while the board stays open and starts
	# again from the first thing in sight when it opens.
	game._fleet_card.visible = false
	game._on_fleet_clicked(id)
	var lookout_card: Node = game._fleet_card
	if lookout_card.sighted.size() >= 2:
		lookout_card._on_lookout()
		var chosen: Dictionary = lookout_card.sight()
		lookout_card.show_fleet(world, id)
		if not is_same(lookout_card.sight().get("fleet"), chosen.get("fleet")) or not is_same(lookout_card.sight().get("port"), chosen.get("port")):
			failed.append("the lookout's choice was lost on a refresh")
		lookout_card.visible = false
		game._on_fleet_clicked(id)
		if lookout_card.sight_index != 0:
			failed.append("the lookout's choice outlived the board")
	else:
		failed.append("the lookout saw %d things" % lookout_card.sighted.size())
	game._fleet_card.visible = false
	foe["anchor"] = fleet["anchor"] + Vector2(90, 0)
	world.look_out()
	if world.sighted_fleet("foe-1").is_empty():
		failed.append("sighting lost within the round")
	var own_id: String = game.selected_fleet_id
	game._fleet_card.visible = false
	game._on_fleet_clicked("foe-1")
	var card: Control = game._fleet_card
	if not card.visible or not card.foreign or card._route.visible or card._attack.visible or game.selected_fleet_id != own_id:
		failed.append("foreign board")
	if game.chart.course_shown:
		failed.append("a foreign fleet's board showed the own fleet's route")
	game._on_fleet_clicked("foe-1")
	if card.visible:
		failed.append("foreign board did not close")
	game._on_fleet_clicked(own_id)
	if not card._route.visible or card.foreign or not game.chart.course_shown:
		failed.append("own board after foreign")
	# From the own board straight to the foreign one: the board stays open and the route goes.
	game._on_fleet_clicked("foe-1")
	if not card.foreign or game.chart.course_shown:
		failed.append("own route kept when switching to a foreign board")
	game._on_fleet_clicked(own_id)
	if card.foreign or not game.chart.course_shown:
		failed.append("route not back on the own board")
	foe["anchor"] = Vector2(5, 5)
	# A fleet lying in the port the fleet stands off is on its point and stays sighted.
	world._close_sightings()
	if not world.sighted_fleet("foe-1").is_empty():
		failed.append("a fleet that has parted kept past the round")
	# The fleet view: the scene pans by where the fleet is, ships take their places.
	var view: Control = game._fleet_card.view
	fleet["anchor"] = world.port_by_id("cadiz")["water"]
	fleet["port_id"] = ""
	fleet["lane"] = []
	view.show_view(world, fleet)
	if view.scene != 2 or view.harbor_frame < 0 or view.rose_frame < 0:
		failed.append("view near a harbor %d" % view.scene)
	fleet["port_id"] = "cadiz"
	view.show_view(world, fleet)
	if view.scene != 3 or view.rose_frame != -1:
		failed.append("view in port %d" % view.scene)
	# 0xa4513, 0xa4516: the rows slope, 3 a record in the first and 1 in the second.
	if view.ship_place(0) != Vector2(4, 56) or view.ship_place(1) != Vector2(30, 62) or view.ship_place(2) != Vector2(56, 62) or view.ship_place(5) != Vector2(16, 77):
		failed.append("ship places")
	print("CHART ROUTE OK" if failed.is_empty() else "CHART ROUTE FAIL " + ", ".join(failed))
	DirAccess.remove_absolute(SoundOptions.path)
	quit(0 if failed.is_empty() else 1)


func _lines(board: Control) -> Array:
	var out: Array = []
	for child in board.get_children():
		if child is Label and not child.is_queued_for_deletion():
			out.append((child as Label).text)
	return out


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


func _same_art(a: Texture2D, b: Texture2D) -> bool:
	if a is AtlasTexture and b is AtlasTexture:
		return a.atlas == b.atlas and a.region == b.region
	return a == b

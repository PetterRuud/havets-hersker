extends SceneTree

# Escape and a click beside a board close it, and only it (TODO "Closing boards"). The chart's
# boards close together on Escape and on a click on the bare sea (1.3 0xc1052, 0xc2170); the
# treaty board takes its clicks back (0x10c380); the boards that hold the screen (the statement,
# the Chronik, the news, the warning, the credits and the films) take Escape themselves and, in a
# window wider than 4:3, a click in the margins, so nothing under them acts.
var failed := []


func _key(keycode: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = keycode
	event.pressed = true
	root.push_input(event)
	await process_frame
	var up := InputEventKey.new()
	up.keycode = keycode
	root.push_input(up)
	await process_frame


## The label at `at` under `node`, not on its way out.
func _label_at(node: Node, at: Vector2) -> Label:
	for child in node.get_children():
		if child.is_queued_for_deletion():
			continue
		if child is Label and (child as Label).position.distance_to(at) < 0.5:
			return child
		var deeper := _label_at(child, at)
		if deeper != null:
			return deeper
	return null


## A left click on a name, and the name box it opens.
func _open_name(label: Label) -> LineEdit:
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	label.gui_input.emit(press)
	var focus: Control = root.gui_get_focus_owner()
	return focus as LineEdit if focus is LineEdit else null


## 1.3 0xcd240: after `action` the sweep clicks once for each ship of the fleet, 0.1 s apart, and
## nothing else plays; the marks are the same after it.
func _sweeps(game: Node, action: Callable, fleet_id: String, what: String, lit := Callable()) -> bool:
	var ships: int = (game.world.fleet_by_id(fleet_id).get("ships", []) as Array).size()
	var marked: Array = [game.harbor.selected_ship, game._market.kontor_ship, game._market._tr_ship.duplicate()]
	game.voices._shot.stream = null
	action.call()
	var clicks := 0
	var steps := 0
	var seen: Array = []
	while steps < 40:
		if _played(game) == "mark.wav":
			clicks += 1
			if lit.is_valid():
				seen.append(lit.call())
		elif _played(game) != "":
			print("  %s played %s" % [what, _played(game)])
			return false
		game.voices._shot.stream = null
		if game._sweep.is_empty():
			break
		game._sweep_tick(0.05)
		steps += 1
	var back: Array = [game.harbor.selected_ship, game._market.kontor_ship, game._market._tr_ship.duplicate()]
	if clicks != ships or steps < 2 * ships - 1 or back != marked or game.harbor.swept_ship != -1 or not game._market._swept.is_empty():
		print("  %s: %d clicks for %d ships in %d steps, marks %s then %s" % [what, clicks, ships, steps, marked, back])
		return false
	# 0xcd2f6..0xcd325 walks the ten records, and a ship's record is its slot (World.ship_slots).
	if lit.is_valid():
		var slots := World.ship_slots(game.world.fleet_by_id(fleet_id))
		var by_slot: Array = range(slots.size())
		by_slot.sort_custom(func(a: int, b: int) -> bool: return slots[a] < slots[b])
		if seen != by_slot:
			print("  %s lit %s, the slots %s" % [what, seen, slots])
			return false
	return true


## `at` in the canvas's units; the window's pixels differ when the window is not 1600 x 900.
## The file of the last sound effect, or "".
func _played(game: Node) -> String:
	var shot: AudioStreamPlayer = game.voices._shot
	return "" if shot.stream == null else shot.stream.resource_path.get_file()


func _click(canvas_at: Vector2, button := MOUSE_BUTTON_LEFT) -> void:
	var at: Vector2 = root.get_final_transform() * canvas_at
	var move := InputEventMouseMotion.new()
	move.position = at
	move.global_position = at
	root.push_input(move)
	await process_frame
	var down := InputEventMouseButton.new()
	down.button_index = button
	down.pressed = true
	down.position = at
	down.global_position = at
	root.push_input(down)
	await process_frame
	var up := InputEventMouseButton.new()
	up.button_index = button
	up.position = at
	up.global_position = at
	root.push_input(up)
	await process_frame


## An order made to end in success, so its letter comes.
func _end_order(world: World) -> void:
	for id in range(1, 53):
		world.missions.reset()
		world.missions.seed(world.seed_value)
		if world.missions.offer(world, id):
			break
	world.missions.accept(world)
	world.missions.complete(world)


## A point of open sea on the chart (canvas units), with no port or fleet under it and off the
## rects given.
func _bare_sea(game: Node, avoid: Array) -> Vector2:
	var chart: Control = game.chart
	var world: World = game.world
	var rect: Rect2 = chart._map_rect()
	for iy in range(4, 19):
		for ix in range(1, 20):
			var local := rect.position + rect.size * Vector2(ix / 20.0, iy / 20.0)
			var at: Vector2 = chart.get_global_transform() * local
			if avoid.any(func(r: Rect2) -> bool: return r.grow(8.0).has_point(at)):
				continue
			if chart._port_at(local) != "" or chart._fleet_at(local) != "":
				continue
			if world._sea_open(world._sea_cell(chart._unproject(local))):
				return at
	return Vector2(-1, -1)


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _initialize() -> void:
	SoundOptions.path = UserFiles.at("close_boards_setup.ini")
	DirAccess.remove_absolute(SoundOptions.path)
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	for _i in 4:
		await process_frame
	var world: World = game.world
	world.has_chronicle = false
	game._chronicle_month = world.year * 12 + world.month
	world.reports.clear()
	world.first_tips.clear()
	game._first_help.active = false
	game._first_help.visible = false
	# The new game opens on January 1540's Chronik.
	if game._chronicle != null and game._chronicle.visible:
		game._chronicle.close()
	game._show_chart()
	await process_frame
	var size := root.get_visible_rect().size
	_check(size.x / size.y > 640.0 / 480.0 + 0.01, "the window is not wider than 4:3: %s" % str(size))
	# In the margin beside the 4:3 picture; on the chart a click there is a click on the sea.
	var margin := Vector2(6.0, size.y * 0.5)
	var port_id := ""
	for port in world.ports:
		if world.port_known(str(port["id"])):
			port_id = str(port["id"])
			break

	# --- The chart's boards: Escape closes them all and goes no further (0xc1052). -------------
	game._show_port_info(port_id)
	_check(game._port_card.visible, "the port card did not open")
	await _key(KEY_ESCAPE)
	_check(not game._port_card.visible, "Escape left the port card")
	_check(not game._start_menu.visible and game.screen == game.Screen.CHART, "Escape on the port card went on to the menu or a screen")

	# --- Escape with no board up is the bar's menu symbol (0xc1052, 0xc04eb): the clock stops and
	# stays stopped, and the symbol clicks (0x9d900, mark.wav).
	world.paused = false
	game.voices._shot.stream = null
	await _key(KEY_ESCAPE)
	_check(game._start_menu.visible and world.paused, "Escape on the bare chart did not open the menu or left the clock running")
	_check(_played(game) == "mark.wav", "the menu symbol did not click: %s" % _played(game))
	game._start_menu.visible = false
	# The click beside a board as it closes them (0xc21c9..0xc21ee, 0x9d930) and on a port (0xc2206).
	game._show_port_info(port_id)
	game.voices._shot.stream = null
	game._on_sea_clicked(Vector2(-1000, -1000))
	_check(not game._port_card.visible and _played(game) == "mark.wav", "the click beside the card did not close it with the click")
	game.voices._shot.stream = null
	game._on_sea_clicked(Vector2(-1000, -1000))
	_check(_played(game) == "", "a click on the bare sea with no board up clicked")
	game.chart.object_clicked.emit()
	_check(_played(game) == "mark.wav", "a click on a port or fleet did not click")
	SoundOptions.values["clicks"] = false
	game.voices._shot.stream = null
	game.chart.object_clicked.emit()
	_check(_played(game) == "", "the click plays with the clicks option off")
	SoundOptions.values["clicks"] = true

	if world.fleets.is_empty():
		game._show_harbor("portsmouth")
		await process_frame
		game._on_buy_ship("brig", true)
		await process_frame
		game._show_chart()
		await process_frame
	var fleet_id := str(world.fleets[0]["id"]) if not world.fleets.is_empty() else ""
	_check(fleet_id != "", "no fleet")
	if fleet_id != "":
		game._on_fleet_clicked(fleet_id)
		_check(game._fleet_card.visible, "the fleet card did not open")
		await _key(KEY_ESCAPE)
		_check(not game._fleet_card.visible and not game.chart.list_open(), "Escape left the fleet card or its list")
		# Escape while the fleet's name is typed ends the typing, not the card.
		game._on_fleet_clicked(fleet_id)
		var name_before := str(world.fleet_by_id(fleet_id).get("name", ""))
		# One left click on the name opens the field (1.3 0xf2be4, event 6).
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.pressed = true
		game._fleet_card._on_name_input(click)
		await process_frame
		var typing: Control = root.gui_get_focus_owner()
		_check(typing is LineEdit, "no name field")
		if typing is LineEdit:
			(typing as LineEdit).text = "Ny flåte"
		await _key(KEY_ESCAPE)
		_check(game._fleet_card.visible, "Escape in the name field closed the card")
		_check(str(world.fleet_by_id(fleet_id).get("name", "")) == name_before, "Escape in the name field renamed the fleet")
		_check(not (root.gui_get_focus_owner() is LineEdit), "Escape left the name field open")
		# A click away takes the name (0x6f617), and does nothing else.
		game._fleet_card._on_name_input(click)
		await process_frame
		typing = root.gui_get_focus_owner()
		if typing is LineEdit:
			(typing as LineEdit).text = "Ny flåte"
			var away := InputEventMouseButton.new()
			away.button_index = MOUSE_BUTTON_LEFT
			away.pressed = true
			for sheet in typing.get_children():
				if sheet is Control:
					(sheet as Control).gui_input.emit(away)
			await process_frame
		_check(str(world.fleet_by_id(fleet_id).get("name", "")) == "Ny flåte" and game._fleet_card.visible, "a click away from the card's name did not take it")
		world.fleet_by_id(fleet_id)["name"] = name_before
		await _key(KEY_ESCAPE)
		_check(not game._fleet_card.visible, "the second Escape left the card")
		# The route input keeps its Escape: the old route back and the card again (0x9f94b).
		game._on_fleet_clicked(fleet_id)
		game._on_route_pressed()
		_check(game.chart.routing, "the route input did not open")
		await _key(KEY_ESCAPE)
		_check(not game.chart.routing and game._fleet_card.visible, "Escape in the route input did not give the card back")
		await _key(KEY_ESCAPE)
		_check(not game._fleet_card.visible, "Escape after the route input left the card")

	# The treaty board: Escape, a click on the sea and a port's board all take the clicks back.
	var before := world.treaty_inbox.size()
	game._on_treaties()
	game._treaty_board._on_symbol("spain", "coop")
	_check(world.treaty_inbox.size() == before + 1, "the treaty click queued nothing")
	await _key(KEY_ESCAPE)
	_check(not game._treaty_board.visible, "Escape left the treaty board")
	_check(world.treaty_inbox.size() == before, "Escape kept the treaty click")
	game._on_treaties()
	game._treaty_board._on_symbol("spain", "coop")
	game._on_sea_clicked(Vector2.ZERO)
	_check(not game._treaty_board.visible and world.treaty_inbox.size() == before, "a click on the sea left the treaty board or its click")
	game._on_treaties()
	game._treaty_board._on_symbol("spain", "coop")
	game._queue_port_info(port_id)
	_check(not game._treaty_board.visible and world.treaty_inbox.size() == before, "a port's board left the treaty board or its click")
	_check(game._port_card.visible, "the port's board did not open over the treaty board")
	game._close_boards()
	# The bar's symbol closes it the same way (0xc0592); the tick alone keeps the clicks.
	game._on_treaties()
	game._treaty_board._on_symbol("spain", "coop")
	game._on_treaties()
	_check(world.treaty_inbox.size() == before, "the bar's symbol kept the treaty click")
	game._on_treaties()
	game._treaty_board._on_symbol("spain", "coop")
	game._treaty_board.confirm()
	_check(world.treaty_inbox.size() == before + 1, "the tick took the treaty click back")
	game._on_treaties()
	game._treaty_board._on_symbol("spain", "coop")
	game._treaty_board.confirm()

	# The options board and the mission board.
	game._on_options()
	_check(game._options.visible, "the options board did not open")
	await _key(KEY_ESCAPE)
	_check(not game._options.visible and not game._start_menu.visible, "Escape left the options board or opened the menu")
	game._on_options()
	game._on_sea_clicked(Vector2.ZERO)
	_check(not game._options.visible, "a click on the sea left the options board")
	game._refresh_missions()
	_check(game._missions.visible and not game._missions.holds, "the mission board did not open")
	await _key(KEY_ESCAPE)
	_check(not game._missions.visible, "Escape left the mission board")
	game._refresh_missions()
	game._on_sea_clicked(Vector2.ZERO)
	_check(not game._missions.visible, "a click on the sea left the mission board")

	# A real click on the bare sea does the same as the calls above (0xc21b7).
	game._on_options()
	var sea_at := _bare_sea(game, [game._options.get_global_rect()])
	_check(sea_at.x >= 0.0, "no bare sea beside the options board")
	await _click(sea_at)
	_check(not game._options.visible, "a real click on the sea left the options board")
	game._on_treaties()
	game._treaty_board._on_symbol("spain", "coop")
	sea_at = _bare_sea(game, [game._treaty_board.get_global_rect()])
	_check(sea_at.x >= 0.0, "no bare sea beside the treaty board")
	await _click(sea_at)
	_check(not game._treaty_board.visible and world.treaty_inbox.size() == before, "a real click on the sea left the treaty board or its click")

	# A box in front takes Escape itself, or nobody does; the card under it stays.
	game._show_port_info(port_id)
	game._sink_box.ask("?")
	await _key(KEY_ESCAPE)
	_check(not game._sink_box.visible, "Escape did not answer the yes/no box")
	_check(game._port_card.visible, "Escape on the yes/no box closed the card under it")
	game._close_boards()

	# The letter of an ended order holds the screen: Escape (0x9d3c9) and a click beside it put it
	# away, and the click opens nothing under it.
	_end_order(world)
	_check(world.missions.phase == "success", "no ended order: %s" % world.missions.phase)
	game._show_mission_result()
	_check(game._missions.visible and game._missions.holds, "the letter did not open holding the screen")
	await _key(KEY_ESCAPE)
	_check(not game._missions.visible and world.missions.phase == "", "Escape left the letter or kept the order")
	_end_order(world)
	game._mission_told = false
	game._show_mission_result()
	var letter: Rect2 = game._missions.get_global_rect()
	var port_at := Vector2(-1, -1)
	for port in world.ports:
		if not world.port_known(str(port["id"])):
			continue
		var at: Vector2 = game.chart.get_global_transform() * game.chart._project(port["map"])
		if not letter.grow(8.0).has_point(at) and Rect2(Vector2.ZERO, size).grow(-8.0).has_point(at) and game.chart._port_at(game.chart.get_global_transform().affine_inverse() * at) != "":
			port_at = at
			break
	_check(port_at.x >= 0.0, "no port to click beside the letter")
	await _click(port_at)
	_check(not game._missions.visible and world.missions.phase == "", "a click beside the letter left it")
	_check(not game._port_card.visible and not game._fleet_card.visible and not game.chart.list_open(), "the click beside the letter opened the port under it")
	# The same click with nothing up opens that port's board, so the test above means something.
	await _click(port_at)
	_check(game._port_card.visible or game._fleet_card.visible, "a click on the port opened nothing")
	game._close_boards()

	# --- The small news board is one of the chart's boards (1.3 0xd5380, 0xc1510, 0xc1560). -----
	game._close_boards()
	world.reports.clear()
	world.paused = true
	# The news's object is a fleet that has gone since (a valid ref, 0xc1b85), so no card opens.
	var note := {"title": "Nytt", "body": "Flåten er i havn.", "film": "escrd09", "at": Vector2(100, 100), "fleet_id": "gone-fleet"}
	# A news whose object is no fleet goes unshown (0xc1b9b).
	world.reports.append({"title": "Nytt", "body": "Flåten er i havn.", "film": "escrd09", "at": Vector2(100, 100)})
	game._present_report()
	_check(not game._news_box.visible and world.reports.is_empty(), "a small news with no fleet was shown")
	var note_rect := func() -> Rect2:
		return Rect2(game._news_box.get_global_transform() * game._news_box._board_at, NewsBox.SMALL_SIZE * game._news_box.scale)
	world.reports.append(note.duplicate())
	game._present_report()
	await process_frame
	_check(game._news_box.visible and game._news_box.small, "the small news board did not open")
	_check(not game._box_up() and game._chart_board_open(), "the small news board holds the screen")
	_check(not game._report_dim.visible, "the small news board dims the chart")
	# No wait: a key leaves it, and Escape closes it as one of the chart's boards and goes no further.
	await _key(KEY_A)
	_check(game._news_box.visible and world.reports.size() == 1, "a key closed the small news board")
	await _key(KEY_ESCAPE)
	_check(not game._news_box.visible and world.reports.is_empty(), "Escape left the small news board or its report")
	_check(not game._start_menu.visible, "Escape on the small news board went on to the menu")
	# A click on the bare sea beside it closes it (0xc21ce).
	world.reports.append(note.duplicate())
	game._present_report()
	await process_frame
	var sea_beside := _bare_sea(game, [note_rect.call()])
	await _click(sea_beside)
	_check(not game._news_box.visible and world.reports.is_empty(), "a click on the sea left the small news board")
	# A click on a port beside it closes it and opens that port's card (0xc2379).
	world.reports.append(note.duplicate())
	game._present_report()
	await process_frame
	var port_beside := Vector2(-1, -1)
	for port in world.ports:
		if not world.port_known(str(port["id"])):
			continue
		var at: Vector2 = game.chart.get_global_transform() * game.chart._project(port["map"])
		if not (note_rect.call() as Rect2).grow(8.0).has_point(at) and Rect2(Vector2.ZERO, size).grow(-8.0).has_point(at) \
				and game.chart._port_at(game.chart.get_global_transform().affine_inverse() * at) != "" \
				and game.chart._fleet_at(game.chart.get_global_transform().affine_inverse() * at) == "":
			port_beside = at
			break
	_check(port_beside.x >= 0.0, "no port beside the small news board")
	await _click(port_beside)
	_check(not game._news_box.visible and world.reports.is_empty(), "a click on a port left the small news board")
	_check(game._port_card.visible, "the click on a port beside the small news board opened no card")
	game._close_boards()
	# A click on it closes it (0xd5240), and nothing under it acts.
	world.reports.append(note.duplicate())
	game._present_report()
	await process_frame
	await _click((note_rect.call() as Rect2).get_center())
	_check(not game._news_box.visible and world.reports.is_empty(), "a click on the small news board left it")
	_check(not game._port_card.visible and not game._fleet_card.visible, "the click on the small news board went under it")
	# Its film played, it goes by itself (0xd61c0).
	world.reports.append(note.duplicate())
	game._present_report()
	game._news_box._time = 1000.0
	await process_frame
	await process_frame
	_check(not game._news_box.visible and world.reports.is_empty(), "the small news board stayed after its film")
	# The next small news waits while one is up (0xc1b26); a large board takes it down and comes first.
	world.reports.append(note.duplicate())
	world.reports.append(note.duplicate())
	game._present_report()
	await process_frame
	await process_frame
	_check(game._news_box.small and world.reports.size() == 2 and is_same(world.reports[0], game._note_report), "the next small news did not wait")
	world.reports.append({"title": "Nytt", "body": "Noe skjedde.", "film": "escra01", "at": Vector2(100, 100)})
	await process_frame
	await process_frame
	_check(game._news_box.visible and not game._news_box.small and str(world.reports[0]["film"]) == "escra01" and world.reports.size() == 2, "the large news did not come over the small board: %s" % str(world.reports))
	game._dismiss_report()
	_check(game._news_box.visible and game._news_box.small and world.reports.size() == 1, "the small news did not come after the large board")
	game._close_boards()
	_check(world.reports.is_empty(), "the boards' close kept the small news")

	# A small news waits behind another chart board (0xc1b36..0xc1b5c), and the clock runs on: the
	# dispatcher returns before its stop (0xc1e43).
	game._show_port_info(port_id)
	world.reports.append(note.duplicate())
	world.paused = false
	game._step_bank = 0.0
	await process_frame
	await process_frame
	_check(not game._news_box.visible and world.reports.size() == 1, "the small news did not wait behind the port card")
	_check(not world.paused, "the small news held behind a board stopped the clock")
	_check(game._port_card.visible, "the held small news closed the port card")
	world.paused = true
	# A report that holds the screen does not wait; the small news is still held after it.
	world.reports.append({"title": "Nytt", "body": "Noe skjedde.", "film": "escra01", "at": Vector2(100, 100)})
	await process_frame
	_check(game._news_holds() and str(world.reports[0]["film"]) == "escra01" and world.reports.size() == 2, "the large news waited behind the held small news: %s" % str(world.reports))
	game._dismiss_report()
	await process_frame
	_check(not game._news_box.visible and world.reports.size() == 1 and not game._report_dim.visible, "the held small news came after the large board, or the dim stayed")
	# The board goes, and the small news comes.
	game._close_boards()
	await process_frame
	_check(game._note_up() and world.reports.size() == 1, "the held small news did not come when the board went")
	game._close_boards()
	if fleet_id != "":
		# The card of the news's own fleet does not hold it, and stays (0xc1ec4 skips 0xf7430).
		game._on_fleet_clicked(fleet_id)
		var own := note.duplicate()
		own["fleet_id"] = fleet_id
		world.reports.append(own)
		await process_frame
		_check(game._note_up() and game._fleet_card.visible and game._fleet_card.fleet_id == fleet_id, "the small news waited behind its own fleet's card")
		game._drop_note()
		# Another fleet's card holds it.
		var other := note.duplicate()
		other["fleet_id"] = "no-such-fleet"
		world.reports.append(other)
		await process_frame
		_check(not game._note_up() and world.reports.size() == 1, "the small news did not wait behind another fleet's card")
		game._close_boards()
		await process_frame
		_check(game._note_up(), "the small news did not come after the other fleet's card")
		game._close_boards()
	world.reports.clear()

	# F5 saves as the menu's save does: the boards close first (0xc04eb, 0xc2570, 0xc1560), so the
	# small news's report is not saved, nor the treaty board's clicks that were not ticked.
	world.reports.append(note.duplicate())
	game._present_report()
	await process_frame
	_check(game._note_up(), "no small news before F5")
	await _key(KEY_F5)
	_check(not game._news_box.visible and world.reports.is_empty(), "F5 left the small news board or its report")
	_check(game.quick_load() == "", "the quick save did not load")
	await process_frame
	await process_frame
	_check(world.reports.is_empty() and not game._news_box.visible, "the small news came again after the quick load: %s" % str(world.reports))
	world = game.world
	var inbox_before := world.treaty_inbox.size()
	game._on_treaties()
	game._treaty_board._on_symbol("spain", "coop")
	await _key(KEY_F5)
	_check(not game._treaty_board.visible and world.treaty_inbox.size() == inbox_before, "F5 kept the treaty board's click")
	game._close_boards()

	# --- The boards that hold the screen take Escape and the margins themselves. ----------------
	# A port card stays up under each: had Escape or the click reached the chart, it would be shut.
	game._show_port_info(port_id)
	world.options["finance"] = true
	world.statement = {"capital": world.gold, "total": 0}
	game._show_finance()
	_check(game._finance.visible, "the statement did not open")
	await _key(KEY_ESCAPE)
	_check(not game._finance.visible, "Escape left the statement")
	_check(game._port_card.visible, "Escape went past the statement")
	game._show_finance()
	await _click(margin)
	_check(not game._finance.visible, "a click in the margin left the statement")
	_check(game._port_card.visible, "the click beside the statement reached the chart")
	# The right click: on the panel the book at Finanzen (topic 8), beside it at topic 1 (0xdcbb5).
	# The statement stays up under the book and is there again when the book is left (0xfb930 puts
	# the screen back and returns into the statement's loop, 0xdcc50, with no close flag set).
	game._show_finance()
	await _click(game._finance.get_global_transform() * Vector2(320, 240), MOUSE_BUTTON_RIGHT)
	_check(game._market.visible and game._market._info_topic == "finances", "a right click on the statement opened %s" % game._market._info_topic)
	_check(not game._finance.visible and game._finance.under_book, "the statement did not go under the book")
	await _key(KEY_ESCAPE)
	_check(not game._market.visible and game._finance.visible, "the statement did not come back after the book")
	await _key(KEY_ESCAPE)
	_check(not game._finance.visible and not game._finance.under_book, "Escape after the book left the statement")
	game._show_finance()
	await _click(margin, MOUSE_BUTTON_RIGHT)
	_check(game._market.visible and game._market._info_topic == "goal", "a right click beside the statement opened %s" % game._market._info_topic)
	_check(not game._finance.visible and game._finance.under_book, "the right click beside it did not put the statement under the book")
	await _key(KEY_ESCAPE)
	_check(not game._market.visible and game._finance.visible and game.screen == game.Screen.CHART and not game._start_menu.visible, "the book from the statement did not go back to the statement")
	# A click closes it after the book as before, and nothing under it acts.
	await _click(margin)
	_check(not game._finance.visible and not game._finance.under_book, "a click after the book left the statement")
	_check(not game._port_card.visible, "the book from the statement left the chart's boards up (Game._open_modal)")
	# The book closed the chart's boards (Game._open_modal); the card goes up again for the rest.
	game._show_port_info(port_id)

	world.options["chronicle"] = true
	world.year = 1540
	world.month = 1
	game._open_chronicle()
	_check(game._chronicle != null and game._chronicle.visible, "the Chronik did not open")
	root.gui_release_focus()
	await _key(KEY_ESCAPE)
	_check(not game._chronicle.visible, "Escape left the Chronik")
	_check(game._port_card.visible, "Escape went past the Chronik")
	game._open_chronicle()
	await _click(margin)
	_check(not game._chronicle.visible, "a click in the margin left the Chronik")
	_check(game._port_card.visible, "the click beside the Chronik reached the chart")

	world.reports.append({"title": "Nytt", "body": "Noe skjedde.", "film": "escra01", "at": Vector2(100, 100)})
	game._present_report()
	await process_frame
	_check(game._news_box.visible, "the news board did not open")
	root.gui_release_focus()
	await _key(KEY_ESCAPE)
	_check(not game._news_box.visible and world.reports.is_empty(), "Escape left the news board")
	_check(game._port_card.visible, "Escape went past the news board")
	world.reports.append({"title": "Nytt", "body": "Noe skjedde.", "film": "escra01", "at": Vector2(100, 100)})
	game._present_report()
	await process_frame
	await _click(margin)
	_check(not game._news_box.visible and world.reports.is_empty(), "a click in the margin left the news board")
	_check(game._port_card.visible, "the click beside the news board reached the chart")

	game._show_warning("mess1")
	await _key(KEY_ESCAPE)
	_check(not game._warning.visible, "Escape left the warning")
	_check(game._port_card.visible, "Escape went past the warning")
	game._show_warning("mess1")
	await _click(margin)
	_check(not game._warning.visible, "a click in the margin left the warning")
	_check(game._port_card.visible, "the click beside the warning reached the chart")

	# The book and the kontor (the market) are left by their door's key 0x1b (0xfc160, 0x110620).
	game._show_info("goal", "")
	_check(game._market.visible, "the book did not open")
	await _key(KEY_ESCAPE)
	_check(not game._market.visible and game.screen == game.Screen.CHART and not game._start_menu.visible, "Escape did not leave the book alone")
	game._show_info("ships", "")
	await _key(KEY_ESCAPE)
	_check(not game._market.visible, "Escape did not leave the ships' pages")
	# Its door is spread over the margins (Style.spread_exits).
	game._show_info("goal", "")
	await _click(margin)
	_check(not game._market.visible and game.screen == game.Screen.CHART, "a click in the margin did not leave the book")

	# The letter in the harbor: Escape and a click beside it put it away before the bar's Escape
	# or the harbor's door (in the margin) can leave the harbor under it.
	game._show_harbor(game.current_port_id)
	await process_frame
	_check(game.screen == game.Screen.HARBOR, "the harbor did not open")
	world.reports.clear()
	_end_order(world)
	game._mission_told = false
	game._show_mission_result()
	_check(game._missions.visible and game._missions.holds, "the letter did not open in the harbor")
	await _key(KEY_ESCAPE)
	_check(not game._missions.visible and game.screen == game.Screen.HARBOR, "Escape on the letter in the harbor left the harbor or the letter")
	_end_order(world)
	game._mission_told = false
	game._show_mission_result()
	await _click(margin)
	_check(not game._missions.visible and game.screen == game.Screen.HARBOR, "a click beside the letter in the harbor left the harbor or the letter")
	game._show_chart()
	await process_frame

	# The start menu over a card: Escape does not reach the card. The bar's menu symbol closes the
	# boards first (0xc04eb, 0xc2570), and the treaty board's clicks go back.
	game._show_port_info(port_id)
	game._show_start_menu()
	await _key(KEY_ESCAPE)
	_check(game._port_card.visible, "Escape on the menu closed the card under it")
	# A click in the margins beside the menu is the menu's (the remake's own, StartMenu._has_point).
	game._start_menu.visible = true
	await _click(margin)
	_check(game._port_card.visible and game._start_menu.visible, "a click beside the menu reached the chart under it")
	game._start_menu.visible = false
	game._close_boards()
	game._on_treaties()
	game._treaty_board._on_symbol("spain", "coop")
	game._on_maps_button()
	_check(not game._treaty_board.visible and world.treaty_inbox.size() == before, "the bar's menu left the treaty board or its click")
	game._start_menu.visible = false

	# The credits and the films, on the start menu.
	game._close_boards()
	game._show_start_menu()
	await process_frame
	var menu: Control = game._start_menu
	menu.credits.open()
	root.gui_release_focus()
	await _key(KEY_ESCAPE)
	_check(not menu.credits.visible and menu.visible, "Escape left the credits or the menu went with them")
	menu.credits.open()
	await _click(margin)
	_check(not menu.credits.visible and menu.visible, "a click in the margin left the credits")
	if menu.film.play("extro1"):
		root.gui_release_focus()
		await _key(KEY_ESCAPE)
		_check(not menu.film.visible and menu.visible, "Escape left the film")
	if menu.film.play("extro1"):
		await _click(margin)
		_check(not menu.film.visible and menu.visible, "a click in the margin left the film")

	# The save board's Return is the tick (1.3 0x10d8d4 gives the tick's widget the key 0xd; the
	# loop 0x10dcf0 tests it at 0x10dd6a): it clicks (0x10d38a), asks before saving over a game
	# ([DateiUeberschreiben], 0x6e190), and the box's yes saves without asking again.
	var over := "close_boards_return"
	_check(SaveGame.save(world, over) == "", "the game to save over was not saved")
	menu.disk_mode = "save"
	menu.saves = SaveGame.names()
	menu.disk_name = over
	menu._asked = ""
	var saved: Array = []
	var on_save := func(save_name: String) -> void: saved.append(save_name)
	menu.save_game.connect(on_save)
	root.gui_release_focus()
	game.voices._shot.stream = null
	await _key(KEY_ENTER)
	_check(_played(game) == "mark.wav", "the save board's Return did not click: %s" % _played(game))
	_check(menu._box.visible and saved.is_empty(), "the save board's Return saved over a game without asking")
	await _key(KEY_ENTER)
	_check(not menu._box.visible and saved == [over], "the box's yes did not save, or asked again: %s" % str(saved))
	menu.save_game.disconnect(on_save)
	SaveGame.delete(over)
	menu.disk_mode = ""

	# --- The button sounds (notes/ghidra/menus-sound.md, "The click's call sites"). ---------------
	menu.visible = false
	game._close_boards()
	root.gui_release_focus()
	# The statement's close clicks (0xdcb63, 0xdcb83).
	world.statement = {"capital": world.gold, "total": 0}
	game._show_finance()
	game.voices._shot.stream = null
	await _key(KEY_ESCAPE)
	_check(not game._finance.visible and _played(game) == "mark.wav", "the statement's Escape did not click: %s" % _played(game))
	# The treaty symbols play state.wav (0x9d8a0 at 0x10b8cd), not the click, and only while the
	# clicks option is on.
	game._on_treaties()
	game.voices._shot.stream = null
	game._treaty_board._on_symbol("spain", "coop")
	_check(_played(game) == "state.wav", "the treaty symbol did not play state.wav: %s" % _played(game))
	SoundOptions.values["clicks"] = false
	game.voices._shot.stream = null
	game._treaty_board._on_symbol("spain", "coop")
	_check(_played(game) == "", "the treaty symbol sounded with the clicks option off")
	SoundOptions.values["clicks"] = true
	game._close_boards()
	# The harbor's let-go clicks (0xcada2..0xcae0a, 0x9d930); with nothing to let go it is silent.
	game.harbor.selected_ship = 0
	game.voices._shot.stream = null
	_check(game.harbor.let_go() and _played(game) == "mark.wav", "the harbor's let-go did not click")
	game.voices._shot.stream = null
	_check(not game.harbor.let_go() and _played(game) == "", "the harbor clicked with nothing to let go")
	# The captain's name on the bar clicks, closes the boards and stops the clock before the name
	# box (0xc0726, 0xc072b, 0xc0732).
	game._show_port_info(port_id)
	world.paused = false
	game.voices._shot.stream = null
	var name_field: LineEdit = game.bar.edit_name()
	_check(not game._port_card.visible and world.paused and _played(game) == "mark.wav", "the captain's name did not close the boards, stop the clock and click")
	name_field.set_meta("cancelled", true)
	name_field.release_focus()
	await process_frame
	# The start menu: a plank clicks (0xdfbd6 DAudio), and so does the settings board's cross (0xe864f).
	game._show_start_menu()
	await process_frame
	game.voices._shot.stream = null
	menu._press("options")
	_check(menu.options.visible and _played(game) == "mark.wav", "the settings' plank did not click")
	game.voices._shot.stream = null
	menu.options._cancel()
	_check(not menu.options.visible and _played(game) == "mark.wav", "the settings board's cross did not click")
	# The new game board: Escape leaves it as the cross does, with the click (0xe77e3).
	menu.board_open = true
	root.gui_release_focus()
	game.voices._shot.stream = null
	await _key(KEY_ESCAPE)
	_check(not menu.board_open and menu.visible and _played(game) == "mark.wav", "Escape did not leave the new game board with the click")
	# The yes/no box clicks as it is answered (0x6e5a1..0x6e5df).
	menu._box.ask("?")
	game.voices._shot.stream = null
	menu._box._close(false)
	_check(_played(game) == "mark.wav", "the yes/no box did not click")
	menu.visible = false
	# The new game board's name (0xe6100): Return clicks and takes it (0xe74e5), under two letters
	# it keeps the old one with [KurzerName]; Escape clicks and keeps the old one (0xe7511).
	menu.visible = true
	menu.board_open = true
	var old_name: String = menu._row_name(menu._human())
	menu._board_input(Vector2(menu.PLAYER_TEXT.x + 4, float(menu.PLAYER_NAME_Y[menu._human()]) + 4))
	_check(menu.naming, "a click on the player's name did not start the typing")
	menu._set_row_name(menu._human(), "Zzz")
	root.gui_release_focus()
	game.voices._shot.stream = null
	await _key(KEY_ESCAPE)
	_check(not menu.naming and menu.board_open and menu._row_name(menu._human()) == old_name and _played(game) == "mark.wav", "Escape on the name did not click and keep the old name: %s" % menu._row_name(menu._human()))
	menu._board_input(Vector2(menu.PLAYER_TEXT.x + 4, float(menu.PLAYER_NAME_Y[menu._human()]) + 4))
	menu._set_row_name(menu._human(), "Q")
	game.voices._shot.stream = null
	await _key(KEY_ENTER)
	# Return clicks (0xe74e5), then the [KurzerName] box plays its own message.wav (0x6ff04).
	_check(not menu.naming and menu._row_name(menu._human()) == old_name and menu._warn.visible and _played(game) == "message.wav", "a one-letter name was taken or said nothing: %s" % menu._row_name(menu._human()))
	await _key(KEY_SPACE)
	_check(not menu._warn.visible and menu.board_open, "the warning did not go, or took the board with it")
	# 0xe7110: a click away from the name leaves it being typed. An arrow acts with it open
	# (0xe7228..), a bare click does nothing, and a click on the row being typed does nothing
	# (0xe7197), so Escape still brings back the name from before the typing.
	var human_row: int = menu._human()
	menu._board_input(Vector2(menu.PLAYER_TEXT.x + 4, float(menu.PLAYER_NAME_Y[human_row]) + 4))
	menu._set_row_name(human_row, "Abc")
	var goal: int = int(menu.settings["goal"])
	menu._board_input(Vector2(menu.LEFT_ARROWS + 4, menu.ROW_GOAL + 4))
	_check(menu.naming and menu._row_name(human_row) == "Abc" and int(menu.settings["goal"]) != goal, "an arrow ended the name's typing, or did not act")
	menu.settings["goal"] = goal
	menu._board_input(Vector2(20, 400))
	menu._board_input(Vector2(menu.PLAYER_TEXT.x + 8, float(menu.PLAYER_NAME_Y[human_row]) + 4))
	_check(menu.naming and menu.naming_row == human_row and menu._row_name(human_row) == "Abc", "a click away or on the row ended the typing")
	# 15 letters ([0x36a6d4]).
	for typed_letter in "defghijklmnopq":
		var typed := InputEventKey.new()
		typed.pressed = true
		typed.unicode = typed_letter.unicode_at(0)
		menu._name_key(typed)
	_check(menu._row_name(human_row) == "Abcdefghijklmno", "the name does not hold 15 letters: %s" % menu._row_name(human_row))
	await _key(KEY_ESCAPE)
	_check(not menu.naming and menu._row_name(human_row) == old_name, "Escape after clicks away did not bring back the old name: %s" % menu._row_name(human_row))
	# On another human's name the name being typed is stored as it stands, one letter too, and the
	# typing moves there (0xe719e..0xe71fc); that row turned to the computer ends its typing with the
	# take (0xe57b3). The cross clicks and leaves the name being typed unstored (0xe779b).
	var other_row: int = (human_row + 1) % 4
	var seats_before: Array = (menu.settings.get("seats", [human_row]) as Array).duplicate()
	var plays_before: bool = menu._plays(other_row)
	menu._set_plays(other_row, true)
	menu.settings["seats"] = [mini(human_row, other_row), maxi(human_row, other_row)]
	menu.settings["human"] = human_row
	var other_before: String = menu._row_name(other_row)
	menu._board_input(Vector2(menu.PLAYER_TEXT.x + 4, float(menu.PLAYER_NAME_Y[human_row]) + 4))
	menu._set_row_name(human_row, "Q")
	game.voices._shot.stream = null
	menu._board_input(Vector2(menu.PLAYER_TEXT.x + 4, float(menu.PLAYER_NAME_Y[other_row]) + 4))
	_check(menu.naming and menu.naming_row == other_row and menu._row_name(human_row) == "Q" and _played(game) == "", "a click on another human's name did not keep the name as typed and move the typing")
	menu._set_row_name(other_row, "Zz")
	menu._board_input(Vector2(menu.PLAYER_ARROWS + 4, float(menu.PLAYER_ARROW_Y[other_row]) + 4))
	_check(not menu.naming and not other_row in menu._seats() and menu._row_name(other_row) == "Zz", "a row turned from human did not end its typing with the name taken")
	menu._set_row_name(human_row, old_name)
	menu.settings["seats"] = [mini(human_row, other_row), maxi(human_row, other_row)]
	menu._board_input(Vector2(menu.PLAYER_TEXT.x + 4, float(menu.PLAYER_NAME_Y[other_row]) + 4))
	menu._set_row_name(other_row, "Yyy")
	game.voices._shot.stream = null
	menu._board_input(menu.CANCEL_AT.get_center())
	_check(not menu.board_open and not menu.naming and menu._row_name(other_row) == "Zz" and _played(game) == "mark.wav", "the cross did not click and drop the name being typed: %s" % menu._row_name(other_row))
	menu._set_row_name(other_row, other_before)
	menu.settings["seats"] = seats_before
	menu.settings["human"] = human_row
	menu._set_plays(other_row, plays_before)
	menu.board_open = false
	menu.visible = false
	# The captain's name keeps two letters at least (0x6f8f0, [KurzerName]).
	var captain: String = world.captain
	_check(game.session.submit(Commands.SetCaptain.new("Q")) == "KurzerName" and world.captain == captain, "a one-letter captain was taken")

	# --- The harbor (1.3 0xc9c30 and its boards). ---------------------------------------------
	game._show_harbor("portsmouth")
	await process_frame
	game._on_buy_ship("brig", true)
	await process_frame
	game._on_buy_ship("brig", false)
	await process_frame
	var harbor_fleet: String = game.selected_fleet_id
	world.gold += 500000
	var fleet_ships: Array = world.fleet_by_id(harbor_fleet).get("ships", [])
	if fleet_ships.size() == 1:
		fleet_ships.append((fleet_ships[0] as Dictionary).duplicate(true))
	_check(harbor_fleet != "" and (world.fleet_by_id(harbor_fleet).get("ships", []) as Array).size() >= 2, "no fleet of two ships in Portsmouth")
	# A fleet's icon chooses it and clicks (0xc6e4b); again with a ship marked it unmarks the ship
	# (0xc6e3d); again with none marked it lets the fleet go (0xc6e2d).
	game.harbor.selected_fleet = ""
	game.voices._shot.stream = null
	game.harbor.choose_fleet_icon(harbor_fleet)
	_check(game.harbor.selected_fleet == harbor_fleet and _played(game) == "mark.wav", "the fleet's icon did not choose it with a click")
	game.harbor.mark_ship(0)
	game.voices._shot.stream = null
	game.harbor.choose_fleet_icon(harbor_fleet)
	_check(game.harbor.selected_fleet == harbor_fleet and game.harbor.selected_ship == -1 and _played(game) == "mark.wav", "the chosen fleet's icon did not unmark the ship")
	game.voices._shot.stream = null
	game.harbor.choose_fleet_icon(harbor_fleet)
	_check(game.harbor.selected_fleet == "" and _played(game) == "mark.wav", "the chosen fleet's icon did not let it go")
	game._on_harbor_fleet(harbor_fleet)
	# The gun size (0xc7f62) and a ship's auto-equip (0xc7fca) play state.wav; the whole fleet's
	# auto-equip ends in the sweep (0xcd240), a click for each ship (0xcd340).
	game.voices._shot.stream = null
	game.harbor.fit_ship.emit(harbor_fleet, 0, "gun_type", 1)
	_check(_played(game) == "state.wav", "the gun size did not play state.wav: %s" % _played(game))
	game.voices._shot.stream = null
	game._on_harbor_outfit_ship(harbor_fleet, 0)
	_check(_played(game) == "state.wav", "the ship's auto-equip did not play state.wav: %s" % _played(game))
	# The ships' slots the other way round from their order in the list.
	var swept_list: Array = world.fleet_by_id(harbor_fleet)["ships"]
	for index in swept_list.size():
		swept_list[index]["slot"] = 9 - index
		swept_list[index]["slot_of"] = harbor_fleet
	_check(swept_list.size() >= 2, "the harbor's fleet has %d ships to sweep" % swept_list.size())
	_check(_sweeps(game, func() -> void: game._on_harbor_outfit(harbor_fleet), harbor_fleet, "harbor auto-equip", func() -> int: return game.harbor.swept_ship), "the fleet's auto-equip did not sweep in slot order")
	# The fleet board's shares play no sound of their own and sweep too (0xc9e4c..0xc9ea6).
	_check(_sweeps(game, func() -> void: game._on_spread_fleet(harbor_fleet, "provisions"), harbor_fleet, "harbor share"), "the fleet's share did not sweep")
	# While it sweeps it takes no input: Escape neither lets the fleet go nor leaves the harbor.
	game._on_spread_fleet(harbor_fleet, "crew")
	var blocked := InputEventKey.new()
	blocked.keycode = KEY_ESCAPE
	blocked.pressed = true
	root.push_input(blocked)
	_check(not game._sweep.is_empty() and game.harbor.selected_fleet == harbor_fleet and game.screen == game.Screen.HARBOR, "the sweep let a key through")
	# Left to the game's own frames it ends by itself (0.1 s a ship), and the input comes back.
	var swept_ships: int = (world.fleet_by_id(harbor_fleet).get("ships", []) as Array).size()
	var waited := 0.0
	while not game._sweep.is_empty() and waited < 0.1 * swept_ships + 2.0:
		await create_timer(0.05).timeout
		waited += 0.05
	_check(game._sweep.is_empty() and game.harbor.swept_ship == -1, "the sweep did not end by itself in %.2f s" % waited)
	var released := InputEventKey.new()
	released.keycode = KEY_ESCAPE
	root.push_input(released)
	# The fleet board's order arrows play state.wav (0xcd8cf); the fleet card's click (0xf52d9).
	game.voices._shot.stream = null
	game.harbor.fleet_task.emit(harbor_fleet, 1)
	_check(_played(game) == "state.wav", "the order arrows did not play state.wav: %s" % _played(game))
	SoundOptions.values["clicks"] = false
	game.voices._shot.stream = null
	game.harbor.fleet_task.emit(harbor_fleet, 1)
	game._on_harbor_fit_ship(harbor_fleet, 0, "gun_type", 1)
	_check(_played(game) == "", "the state sound played with the clicks option off")
	SoundOptions.values["clicks"] = true
	# The fleet board's name (0xcd7f0) clicks (0xcd801), opens the name box of 15 letters (0x6f760)
	# and clicks after it (0xcd81a); the ship board's renames the marked ship (0xcd840, 0x6f830).
	# Under two letters [KurzerName] keeps the old name; Escape keeps it with the clicks.
	game.harbor.selected_ship = -1
	game.harbor._signature = ""
	game.harbor.refresh(world, "portsmouth")
	var board_name := _label_at(game.harbor._fit, game.harbor.BOARD_NAME.position)
	_check(board_name != null and board_name.mouse_filter == Control.MOUSE_FILTER_STOP, "the fleet board's name takes no click")
	if board_name != null:
		game.voices._shot.stream = null
		var named := _open_name(board_name)
		_check(named != null and named.max_length == 15 and _played(game) == "mark.wav", "the fleet board's name did not click and open the box")
		if named != null:
			game.voices._shot.stream = null
			named.text_submitted.emit("Nordstjerna")
			await process_frame
			_check(str(world.fleet_by_id(harbor_fleet)["name"]) == "Nordstjerna" and _played(game) == "mark.wav", "the fleet board's name was not taken with the click after")
	game.harbor.mark_ship(0)
	await process_frame
	var ship_before := str(world.fleet_by_id(harbor_fleet)["ships"][0].get("name", ""))
	board_name = _label_at(game.harbor._fit, game.harbor.BOARD_NAME.position)
	var ship_named: LineEdit = _open_name(board_name) if board_name != null else null
	_check(ship_named != null and ship_named.text == ship_before.left(15), "the ship board's name did not open the box with the ship's name")
	if ship_named != null:
		game.voices._shot.stream = null
		ship_named.text_submitted.emit("Q")
		await process_frame
		_check(str(world.fleet_by_id(harbor_fleet)["ships"][0].get("name", "")) == ship_before and game._warning.visible and _played(game) == "message.wav", "a one-letter ship name was taken or said nothing")
		await _key(KEY_SPACE)
		board_name = _label_at(game.harbor._fit, game.harbor.BOARD_NAME.position)
		ship_named = _open_name(board_name)
		ship_named.text_submitted.emit("Stormfugl")
		await process_frame
		_check(str(world.fleet_by_id(harbor_fleet)["ships"][0].get("name", "")) == "Stormfugl", "the ship board's name did not rename the ship")
		board_name = _label_at(game.harbor._fit, game.harbor.BOARD_NAME.position)
		ship_named = _open_name(board_name)
		ship_named.text = "Annet"
		game.voices._shot.stream = null
		var keep := InputEventAction.new()
		keep.action = "ui_cancel"
		keep.pressed = true
		ship_named.gui_input.emit(keep)
		await process_frame
		_check(str(world.fleet_by_id(harbor_fleet)["ships"][0].get("name", "")) == "Stormfugl" and _played(game) == "mark.wav", "Escape on the ship's name did not keep it with a click")
	game.harbor.mark_ship(0)
	await process_frame
	# Commands.RenameShip travels as plain data; the prize fleet keeps its name (0x6f799).
	_check(Commands.from_wire(Commands.to_wire(Commands.RenameShip.new(harbor_fleet, 0, "Ravn"))) != null, "RenameShip does not travel")
	var prize_was: String = world.prize_fleet_id
	world.prize_fleet_id = harbor_fleet
	_check(Commands.RenameFleet.new(harbor_fleet, "Prisen").apply(world) != "" and str(world.fleet_by_id(harbor_fleet)["name"]) == "Nordstjerna", "the prize fleet was renamed")
	world.prize_fleet_id = prize_was
	_check(Commands.RenameFleet.new(harbor_fleet, "Abcdefghijklmnopqrst").apply(world) == "" and str(world.fleet_by_id(harbor_fleet)["name"]) == "Abcdefghijklmno", "a fleet's name is not cut at 15")
	Commands.RenameFleet.new(harbor_fleet, "Nordstjerna").apply(world)
	# The fort clicks as its board opens and shuts (0xc6f01, 0xc6f48); its gun size, auto-equip,
	# expansion and repair play state.wav (0xc7f62, 0xc801f, 0xc99aa, 0xc9a82, 0xc9b56, 0xc9bcb).
	var home: Dictionary = world.port_by_id("portsmouth")
	var fort_was: bool = game.harbor.fort_open
	game.voices._shot.stream = null
	game._on_building("fort")
	_check(game.harbor.fort_open != fort_was and _played(game) == "mark.wav", "the fort did not click as its board turned")
	if not game.harbor.fort_open:
		game._on_building("fort")
	world.tech += 20
	home["fort_ordered"] = int(home.get("fort_level", 1))
	for step in [["gun_type", 1], ["autofit", 1], ["expand", 1], ["expand", -1]]:
		game.voices._shot.stream = null
		game.harbor.fort_action.emit(str(step[0]), int(step[1]))
		_check(_played(game) == "state.wav", "the fort's %s %d did not play state.wav: %s" % [step[0], step[1], _played(game)])
	world.tech -= 20
	home["fort_damage"] = 30
	for step in [["repair", 1], ["repair", -1]]:
		game.voices._shot.stream = null
		game.harbor.fort_action.emit(str(step[0]), int(step[1]))
		_check(_played(game) == "state.wav", "the fort's %s %d did not play state.wav: %s" % [step[0], step[1], _played(game)])
	home["fort_damage"] = 0
	# The fuse clicks before the question (0xca08e), and no is the end of it.
	game.voices._shot.stream = null
	game._on_demolish_fort()
	_check(game.harbor.question.visible and _played(game) == "mark.wav", "the fuse did not click before the question")
	game.harbor.question.answered.emit(false)
	game.harbor.question.visible = false
	# A hull for sale clicks before the buy box (0xcaaef); its "i" clicks (0xc898d) and every way
	# out of it does (0xc8bd4). The ship's page lays its text on with state.wav (0x1156ed) and
	# clicks as it goes (0x1157a1).
	game.voices._shot.stream = null
	game._on_harbor_ship("brig")
	_check(game._market.visible and _played(game) == "mark.wav", "a hull for sale did not click before the buy box")
	_check(game._market.door_clicks, "the buy box's Escape would not click")
	var no_buy: Button = null
	for child in game._market._fit.get_children():
		if child is Button and child.text == GameText.text("MAIN", "nicht kaufen"):
			no_buy = child
	_check(no_buy != null, "no [nicht kaufen] in the buy box")
	if no_buy != null:
		game.voices._shot.stream = null
		no_buy.pressed.emit()
		_check(not game._market.visible and _played(game) == "mark.wav", "[nicht kaufen] did not click as the box shut")
	game._close_modal()
	game._on_ship_info("brig")
	await process_frame
	var sheet = game._ship_sheet
	var text_was: bool = sheet._title.visible
	game.voices._shot.stream = null
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	press.position = sheet.TEXT_AREA.get_center()
	sheet._gui_input(press)
	_check(sheet._title.visible != text_was and _played(game) == "state.wav", "the ship's page did not lay its text with state.wav")
	game.voices._shot.stream = null
	press.position = Vector2(4, 4)
	sheet._gui_input(press)
	_check(not sheet.visible and _played(game) == "mark.wav", "the ship's page did not click as it went")
	# The yard: ordering a hull plays state.wav (0xc8f24); a hull's picture clicks and opens its
	# page (0xca9ea).
	home["has_shipyard"] = true
	game._show_yard()
	var work: Dictionary = home.get("yard_work", {})
	var free_hull := ""
	for hull in ["brig", "fluyt", "corvette", "frigate", "galleon"]:
		if int(work.get(hull, 0)) == 0:
			free_hull = hull
			break
	_check(free_hull != "", "no free hull at the yard")
	if free_hull != "":
		game.voices._shot.stream = null
		game._on_order_hull(free_hull)
		_check(_played(game) == "state.wav", "ordering a hull did not play state.wav: %s" % _played(game))
		# Its row again cancels the order (0x13520), with state.wav too; the work stays and the row's
		# bar turns red (0xc4a0a).
		var started := int(work.get(free_hull, 0))
		game.voices._shot.stream = null
		game._on_order_hull(free_hull)
		_check(_played(game) == "state.wav" and not World.hull_ordered(home, free_hull) and int(work.get(free_hull, 0)) == started, "the row did not cancel the order with state.wav")
		var red := false
		for child in game._market._fit.get_children():
			if child is ColorRect and (child as ColorRect).color == Color("da2828"):
				red = true
		_check(red, "a cancelled hull's bar is not red")
		# A finished hull's row does nothing (0x13450).
		work[free_hull] = 1
		game._show_yard()
		var rows := 0
		for child in game._market._fit.get_children():
			if child is BaseButton and child.tooltip_text == GameText.text("MOUSE", "AuftragWerft"):
				rows += 1
				var answers := (child as BaseButton).pressed.get_connections().size()
				var at := (child as Control).position
				var finished_row := false
				for slot in game._market.YARD_ORDER.size():
					if Balance.YARD_HULLS[game._market.YARD_ORDER[slot]] == free_hull and absf(at.y - (game._market.YARD_ORIGIN.y + game._market.YARD_ROW_Y + game._market.YARD_ROW_STEP * slot + 2)) < 1.0:
						finished_row = true
				if finished_row:
					_check(answers == 0, "a finished hull's row answers a click")
		_check(rows == 5, "the yard board has %d rows" % rows)
		work[free_hull] = 0
		game._show_yard()
	var hull_picture: Control = null
	for child in game._market._fit.get_children():
		if child.has_meta("hull"):
			hull_picture = child
	_check(hull_picture != null, "the yard's hull pictures take no click")
	if hull_picture != null:
		game.voices._shot.stream = null
		press.position = Vector2(2, 2)
		hull_picture.gui_input.emit(press)
		_check(game._ship_sheet.visible and _played(game) == "mark.wav", "a hull's picture did not open its page with a click")
		game._ship_sheet.shut()
	game._close_modal()

	# --- The kontor (1.3 0x110230). ------------------------------------------------------------
	game.harbor.selected_ship = -1
	game.harbor.fort_open = false
	game.harbor.selected_fleet = harbor_fleet
	game.voices._shot.stream = null
	game._on_building("market")
	var market = game._market
	_check(market.visible and _played(game) == "mark.wav", "the kontor building did not click")
	# The gun size of a ship or the fort plays state.wav (0x110e12), and so does their auto-equip
	# (0x110e7a, 0x110ecf); the whole fleet's clicks for its sweep.
	market.kontor_ship = 0
	for action in ["ship_gun", "ship_outfit"]:
		game.voices._shot.stream = null
		market.trade_requested.emit(action, "", 1)
		_check(_played(game) == "state.wav", "the kontor's %s did not play state.wav: %s" % [action, _played(game)])
	# A click on the bare kontor lets the marked ship go (0x1105de, 0x110602).
	game.voices._shot.stream = null
	market.scene_click(Vector2(320, 240))
	_check(market.kontor_ship == -1 and _played(game) == "mark.wav", "the kontor's picture did not let the ship go")
	game.voices._shot.stream = null
	market.scene_click(Vector2(320, 240))
	_check(_played(game) == "", "the kontor's picture clicked with no ship marked")
	_check(_sweeps(game, func() -> void: game._on_outfit(harbor_fleet), harbor_fleet, "kontor auto-equip"), "the kontor's fleet auto-equip did not sweep")
	game.selected_fleet_id = harbor_fleet
	_check(_sweeps(game, func() -> void: market.trade_requested.emit("share", "shot", 0), harbor_fleet, "kontor share"), "the kontor's share did not sweep")
	market._kt_fort = true
	home["fort_shot"] = 0
	for action in ["fort_gun", "fort_outfit"]:
		game.voices._shot.stream = null
		market.trade_requested.emit(action, "", 1)
		_check(_played(game) == "state.wav", "the kontor's %s did not play state.wav: %s" % [action, _played(game)])
	market._kt_fort = false
	market.show_market(world, game.current_port_id, harbor_fleet)
	# A cell clicks as it is chosen (0x11682d); the arrows play change.wav each step (0x119814).
	var cell: Button = null
	for child in market._fit.get_children():
		if child is Button and child.tooltip_text == "Crew":
			cell = child
	_check(cell != null, "no crew cell on the kontor")
	if cell != null:
		game.voices._shot.stream = null
		cell.pressed.emit()
		_check(_played(game) == "mark.wav", "a kontor cell did not click")
	game.voices._shot.stream = null
	market._kontor_arrow(9, Vector2.ZERO, "", 0, 1).button_down.emit()
	_check(_played(game) == "change.wav", "the kontor's arrow did not play change.wav: %s" % _played(game))
	if market._hold_timer != null:
		market._hold_timer.stop()
	# The fort chooses itself with a click (0x1106d0) and does nothing once chosen; the Flotte
	# symbol lets the fort go with a click (0x110790, 0x1107a7) and does nothing over the whole fleet.
	var find_tip := func(tip: String) -> Control:
		for child in market._fit.get_children():
			if child is Control and child.tooltip_text == tip:
				return child
		return null
	for round in 2:
		var fort_button: Control = find_tip.call("The fort")
		_check(fort_button != null, "no fort on the kontor")
		if fort_button == null:
			break
		game.voices._shot.stream = null
		fort_button.pressed.emit()
		_check(market._kt_fort and _played(game) == ("mark.wav" if round == 0 else ""), "the kontor's fort, round %d: %s" % [round, _played(game)])
	for round in 2:
		var flotte: Control = find_tip.call("Fleet")
		_check(flotte != null, "no Flotte symbol on the kontor")
		if flotte == null:
			break
		game.voices._shot.stream = null
		press.position = Vector2(2, 2)
		flotte.gui_input.emit(press)
		_check(not market._kt_fort and market.kontor_ship == -1 and _played(game) == ("mark.wav" if round == 0 else ""), "the kontor's Flotte, round %d: %s" % [round, _played(game)])
	# Escape on the selector's name clicks and keeps the old one; Return takes it with a click.
	var fleet_name: String = str(world.fleet_by_id(harbor_fleet)["name"])
	var rename: LineEdit = market.kontor_rename()
	rename.text = "Zz"
	game.voices._shot.stream = null
	var cancel := InputEventAction.new()
	cancel.action = "ui_cancel"
	cancel.pressed = true
	rename.gui_input.emit(cancel)
	await process_frame
	_check(str(world.fleet_by_id(harbor_fleet)["name"]) == fleet_name and _played(game) == "mark.wav", "Escape on the kontor's name did not click and keep it")
	# A click on a cell while the name is typed takes the name with the box's click and draws the
	# kontor once (the field's focus goes as the cell redraws it).
	rename = market.kontor_rename()
	rename.text = "Kaper"
	var had_focus := rename.has_focus()
	for child in market._fit.get_children():
		if child is Button and child.tooltip_text == "Crew":
			child.pressed.emit()
			break
	await process_frame
	await process_frame
	var flotte_count := 0
	for child in market._fit.get_children():
		if child is Control and not child.is_queued_for_deletion() and child.tooltip_text == "Fleet":
			flotte_count += 1
	_check(flotte_count == 1, "the kontor was drawn %d times over" % flotte_count)
	_check(not had_focus or str(world.fleet_by_id(harbor_fleet)["name"]) == "Kaper", "a click away did not take the typed name")
	rename = market.kontor_rename()
	game.voices._shot.stream = null
	rename.text_submitted.emit("Havørn")
	await process_frame
	_check(str(world.fleet_by_id(harbor_fleet)["name"]) == "Havørn" and _played(game) == "mark.wav", "Return on the kontor's name did not click and take it")
	# The column head renames the marked ship (0x11afb6), or the fleet with none (0x11afcb).
	market.kontor_mark(0)
	await process_frame
	var head_at := Vector2(market.GOOD_COLUMNS[1], market.KONTOR_STORAGE.position.y - market.KONTOR_LIFT)
	var head := _label_at(market._fit, head_at)
	var head_box: LineEdit = _open_name(head) if head != null else null
	_check(head_box != null, "the kontor's column head opens no name box")
	if head_box != null:
		head_box.text_submitted.emit("Måke")
		await process_frame
		_check(str(world.fleet_by_id(harbor_fleet)["ships"][0].get("name", "")) == "Måke", "the column head did not rename the marked ship")
	market.kontor_mark(0)
	await process_frame
	head = _label_at(market._fit, head_at)
	head_box = _open_name(head) if head != null else null
	if head_box != null:
		head_box.text_submitted.emit("Sjøorm")
		await process_frame
	_check(str(world.fleet_by_id(harbor_fleet)["name"]) == "Sjøorm", "the column head did not rename the fleet")
	game._close_modal()

	# --- The transfer (1.3 0xae240). ------------------------------------------------------------
	game._show_transfer(harbor_fleet)
	await process_frame
	game.voices._shot.stream = null
	market._transfer_choose(0, "crew")
	_check(_played(game) == "mark.wav", "choosing an item on the transfer did not click (0xaaafe)")
	game.voices._shot.stream = null
	market._transfer_choose(0, "crew")
	_check(_played(game) == "", "choosing the chosen item again clicked")
	market._transfer_mark(0, 0)
	game.voices._shot.stream = null
	market.scene_click(Vector2(500, 240))
	_check(int(market._tr_ship[0]) == 0 and _played(game) == "", "a click on the other side's picture let the ship go")
	market.scene_click(Vector2(100, 240))
	_check(int(market._tr_ship[0]) == -1 and _played(game) == "mark.wav", "a click on the picture did not let the ship go (0xae99e)")
	# The selector's name renames the fleet (0xae4ef); the panel's renames the marked ship
	# (0xae8d0), which the panel then shows with its hull ([n.Schiffstyp], 0xa8220).
	var selector := _label_at(market._fit, market.TRANSFER_NAMES[0])
	var selector_box: LineEdit = _open_name(selector) if selector != null else null
	_check(selector_box != null, "the transfer's fleet name opens no name box")
	if selector_box != null:
		selector_box.text_submitted.emit("Kystvakt")
		await process_frame
		await process_frame
	_check(str(world.fleet_by_id(harbor_fleet)["name"]) == "Kystvakt", "the transfer's fleet name did not rename the fleet")
	market._transfer_mark(0, 0)
	var panel := _label_at(market._fit, market.TRANSFER_NOTES[0])
	var hull_line := _label_at(market._fit, market.TRANSFER_NOTES[0] + Vector2(0, market.TRANSFER_NOTE_STEP))
	var hull_type := str(world.fleet_by_id(harbor_fleet)["ships"][0].get("type", ""))
	_check(panel != null and panel.text == str(world.fleet_by_id(harbor_fleet)["ships"][0].get("name", "")).left(14) and hull_line != null and hull_line.text == GameText.text("MAIN", "%d.Schiffstyp" % (Balance.YARD_HULLS.find(hull_type) + 1)), "the transfer's panel does not show the marked ship and its hull")
	var panel_box: LineEdit = _open_name(panel) if panel != null else null
	if panel_box != null:
		panel_box.text_submitted.emit("Falk")
		await process_frame
	_check(str(world.fleet_by_id(harbor_fleet)["ships"][0].get("name", "")) == "Falk", "the transfer's panel did not rename the marked ship")
	market._transfer_mark(0, -1)
	# A side's shares play no sound of their own and sweep that side (0xae2a7, 0xae2d7, 0xae309).
	_check(_sweeps(game, func() -> void: game._on_transfer(Commands.SpreadFleet.new(harbor_fleet, "crew")), harbor_fleet, "transfer share"), "the transfer's share did not sweep")
	game._close_modal()
	game._transfer_open = false

	# --- The town (1.3 0x113340). -----------------------------------------------------------------
	game.voices._shot.stream = null
	game._on_building("town")
	await process_frame
	_check(game.screen == game.Screen.PLOTS and _played(game) == "mark.wav", "the Makler did not click (0xcab76)")
	var plots = game.plots
	var built := -1
	var lots: Array = home.get("plots", [])
	for index in lots.size():
		if str(lots[index]) != "":
			built = index
			break
	_check(built >= 0, "no built lot in Portsmouth")
	if built >= 0:
		game.voices._shot.stream = null
		plots._on_slot(built, true)
		_check(plots.factory_open() and _played(game) == "mark.wav", "a built lot did not open its panel with a click (0x11366b)")
		# A label at a size its face does not hold is drawn in Godot's own font.
		for node in plots._prod.get_children():
			if node is Label:
				for id in ["body", "medium"]:
					var face := GFont.face(id)
					if node.get_theme_font("font") == face.font:
						_check(node.get_theme_font_size("font_size") == face.px, "the lot panel's \"%s\" is not at its face's size" % node.text)
		game.voices._shot.stream = null
		plots._on_slot(built, true)
		_check(not plots.factory_open() and _played(game) == "mark.wav", "the open lot did not shut its panel with a click")
		plots._on_slot(built, true)
		game.voices._shot.stream = null
		await _key(KEY_ESCAPE)
		_check(not plots.factory_open() and game.screen == game.Screen.PLOTS and _played(game) == "mark.wav", "Escape did not shut the panel with a click (0x11374f)")
	# The town's door leaves without a click (0x11393f).
	game.voices._shot.stream = null
	game._on_back()
	_check(game.screen == game.Screen.HARBOR and _played(game) != "mark.wav", "the town's door clicked")

	print("CLOSE BOARDS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

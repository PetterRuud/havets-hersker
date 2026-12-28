extends SceneTree


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	# The game opens on the start menu; Start game goes on.
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	var world: World = game.world
	var failed := []
	game._show_harbor(game.current_port_id)
	game._on_buy_ship("brig", true)
	game._on_buy_ship("fluyt", false)
	for _i in 3:
		await process_frame
	var fleet: Dictionary = world.fleet_by_id(game.harbor.selected_fleet)
	var ships: Array = fleet["ships"]
	# Matrosen2: the crew is pooled and dealt back, each ship first to its minimum.
	ships[0]["crew"] = 60
	ships[1]["crew"] = 0
	var total := 60
	if Commands.SpreadFleet.new(str(fleet["id"]), "crew").apply(world) != "":
		failed.append("spread crew refused")
	var after := int(ships[0]["crew"]) + int(ships[1]["crew"])
	var minimum: int = int(world.ships[str(ships[1]["type"])].get("crew_min", 0))
	if after != total or int(ships[1]["crew"]) < mini(minimum, total):
		failed.append("crew %d %d" % [ships[0]["crew"], ships[1]["crew"]])
	# Kanonenkugeln: shot by cannons.
	ships[0]["guns"] = 3
	ships[1]["guns"] = 1
	ships[0]["shot"] = 0
	ships[1]["shot"] = 40
	Commands.SpreadFleet.new(str(fleet["id"]), "shot").apply(world)
	if int(ships[0]["shot"]) + int(ships[1]["shot"]) != 40 or int(ships[0]["shot"]) != 30:
		failed.append("shot %d %d" % [ships[0]["shot"], ships[1]["shot"]])
	# The three buttons show for a fleet of two.
	game.harbor.selected_ship = -1
	game.harbor._signature = ""
	game.harbor.refresh(world, game.current_port_id)
	if _find_tip(game.harbor._fit, "Share the crew") == null:
		failed.append("no spread buttons")
	# The harbor's edge leaves for the chart.
	var exit := (game.harbor._fit.get_child(0) as Button)
	if exit == null or exit.get_meta("cursor", -1) != Style.CURSOR_DOOR:
		failed.append("no harbor exit")
	else:
		exit.pressed.emit()
		if game.screen != game.Screen.CHART:
			failed.append("harbor exit went to %s" % game.screen)
	# The town: two build buttons on the scroll, the production panel on the far side, and
	# bare ground leaves for the harbor.
	game._show_harbor(game.current_port_id)
	game._show_plots()
	for _i in 3:
		await process_frame
	var plots = game.plots
	var port: Dictionary = world.port_by_id(game.current_port_id)
	if plots._build_cells.size() < 2:
		failed.append("no build buttons")
	var index := (port["plots"] as Array).find("")
	# FUN_00081030: the right button or Escape puts the building down; a click off the lots does nothing.
	if plots._slots.get_child(index).visible:
		failed.append("a pennant with no building in hand")
	if Style.lot_depth(100) != 1 or Style.lot_depth(350) != 100 or Style.lot_depth(225) != 55:
		failed.append("lot depth %d %d %d" % [Style.lot_depth(100), Style.lot_depth(225), Style.lot_depth(350)])
	for cancel in 2:
		plots._choose(str(port["produces"][0]))
		if game._cursor_frame() < Style.CURSOR_LOT:
			failed.append("the door cursor with a building in hand")
		if not plots._slots.get_child(index).visible:
			failed.append("no pennant with a building in hand")
		var left := [false]
		var note := func() -> void: left[0] = true
		plots.leave.connect(note)
		(plots._fit.get_child(0) as Button).pressed.emit()
		plots.leave.disconnect(note)
		if left[0]:
			failed.append("left the town with a building in hand")
		var event: InputEvent
		if cancel == 0:
			event = InputEventMouseButton.new()
			event.button_index = MOUSE_BUTTON_RIGHT
			event.pressed = true
		else:
			event = InputEventKey.new()
			event.keycode = KEY_ESCAPE
			event.pressed = true
		plots._input(event)
		if plots.selected_good != "" or plots._slots.get_child(index).visible:
			failed.append("the building stayed in hand after cancel %d" % cancel)
	plots._choose(str(port["produces"][0]))
	game._on_plot(index)
	await process_frame
	plots._on_slot(index, true)
	var lot: Control = plots._slots.get_child(index)
	var expected: float = plots.PROD_RIGHT if lot.position.x < plots.PROD_SPLIT else plots.PROD_LEFT
	if not plots._prod.visible or plots._prod.position.x != expected:
		failed.append("production panel %s %s" % [plots._prod.visible, plots._prod.position])
	plots._catcher.pressed.emit()
	if plots._prod.visible:
		failed.append("panel stayed open")
	var town_exit := (plots._fit.get_child(0) as Button)
	if town_exit == null:
		failed.append("no town exit")
	else:
		town_exit.pressed.emit()
		if game.screen != game.Screen.HARBOR:
			failed.append("town exit went to %s" % game.screen)
	print("PORT VIEW " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _find_tip(node: Node, tip: String) -> Control:
	for child in node.get_children():
		if child is Control and child.tooltip_text == tip:
			return child
		var found := _find_tip(child, tip)
		if found != null:
			return found
	return null

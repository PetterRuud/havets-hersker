extends SceneTree

# 0x73d38: a click on the selector's name renames the chosen fleet and stays on the kontor.
func _initialize() -> void:
	var failed := []
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	game._chronicle_month = game.world.year * 12 + game.world.month
	game._show_harbor("portsmouth")
	await process_frame
	game._on_buy_ship("brig", true)
	await process_frame
	game._on_building("market")
	await process_frame
	var market: Control = game._market
	var fleet_id: String = market._kt_fleet
	if fleet_id == "":
		failed.append("no fleet chosen")
	else:
		var field: LineEdit = market.kontor_rename()
		if field == null or field.text != "":
			failed.append("field")
		field.text_submitted.emit("Silver Fleet")
		await process_frame
		if str(game.world.fleet_by_id(fleet_id)["name"]) != "Silver Fleet":
			failed.append("name %s" % str(game.world.fleet_by_id(fleet_id)["name"]))
		if market._kt_fleet != fleet_id or not market.visible:
			failed.append("left the kontor")
	# The fleet card's view opens the transfer for the chosen fleet (0xa283d).
	game._close_modal()
	game.world.fleet_by_id(fleet_id)["port_id"] = ""
	game.selected_fleet_id = fleet_id
	game._show_chart()
	game._refresh()
	game._show_fleet_card()
	game._fleet_card.view_pressed.emit()
	if not game._transfer_open or not market.visible:
		failed.append("no transfer from the fleet card")
	market._kt_fleet = ""
	if market.kontor_rename() != null:
		failed.append("renamed with no fleet")
	print("KONTOR RENAME OK" if failed.is_empty() else "KONTOR RENAME FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

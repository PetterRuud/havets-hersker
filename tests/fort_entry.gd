extends SceneTree

## Issue #60: how the harbor opens from a board's picture (1.3 0xf2d70 the fort, 0xf38b0 the town,
## both into 0xcb430 and the build 0xc7020). A port's board goes in on no fleet; its fort passes
## flag 1, which opens the fort board of the player's standing fort. A fleet's board goes in on
## its fleet when that is berthed there, else on none, and never on the fort board.


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var world: World = game.world
	var harbor = game.harbor
	var home: String = game.current_port_id
	game._show_harbor(home)
	game._on_buy_ship("brig", true)
	for _i in 3:
		await process_frame
	var failed := []
	var port: Dictionary = world.port_by_id(home)
	if str(port.get("owner", "")) != "player" or not BattleSim.fort_stands(port):
		failed.append("the start port is not the player's with a fort")
	var fleet_id := ""
	for fleet in world.fleets:
		if str(fleet.get("port_id", "")) == home:
			fleet_id = str(fleet["id"])
	if fleet_id == "":
		failed.append("no fleet in the start port")

	# The card's fort: the fort board, no fleet chosen, though one lies in port.
	game._show_chart()
	game._show_port_info(home)
	game._port_card.fort_requested.emit(home)
	await process_frame
	if game.screen != game.Screen.HARBOR or not harbor.fort_open or harbor.selected_fleet != "":
		failed.append("card fort: screen %s fort %s fleet '%s'" % [game.screen, harbor.fort_open, harbor.selected_fleet])

	# The card's town: the bare harbor, no fleet and no fort board; the chart's chosen fleet stays.
	game._show_chart()
	game.selected_fleet_id = "elsewhere"
	game._show_port_info(home)
	game._port_card.enter_requested.emit(home)
	await process_frame
	if game.screen != game.Screen.HARBOR or harbor.fort_open or harbor.selected_fleet != "":
		failed.append("card town: screen %s fort %s fleet '%s'" % [game.screen, harbor.fort_open, harbor.selected_fleet])
	if game.selected_fleet_id != "elsewhere":
		failed.append("card town changed the chart's fleet to '%s'" % game.selected_fleet_id)
	# The kontor opens as the fort's (no fleet chosen) and stays so as the clock runs.
	game._on_building("market")
	if game.selected_fleet_id != "" or game._office_fleet() != "":
		failed.append("kontor: chosen '%s' shown '%s'" % [game.selected_fleet_id, game._office_fleet()])
	game._market.closed.emit()
	await process_frame
	# Back from the town the harbor still has no fleet.
	game._show_plots()
	game._show_harbor(home)
	if harbor.selected_fleet != "":
		failed.append("back from the town chose '%s'" % harbor.selected_fleet)

	# A fleet's board, the fleet berthed here: in on that fleet, no fort board.
	game._show_chart()
	game.selected_fleet_id = fleet_id
	game._show_fleet_card()
	game._fleet_card.town_pressed.emit(home)
	await process_frame
	if game.screen != game.Screen.HARBOR or harbor.fort_open or harbor.selected_fleet != fleet_id:
		failed.append("berthed fleet: screen %s fort %s fleet '%s'" % [game.screen, harbor.fort_open, harbor.selected_fleet])

	# The fleet at the gate, unberthed: in on no fleet, still no fort board.
	game._show_chart()
	world.fleet_by_id(fleet_id)["at_gate"] = true
	game.selected_fleet_id = fleet_id
	game._show_fleet_card()
	game._fleet_card.town_pressed.emit(home)
	await process_frame
	if game.screen != game.Screen.HARBOR or harbor.fort_open or harbor.selected_fleet != "":
		failed.append("fleet at the gate: screen %s fort %s fleet '%s'" % [game.screen, harbor.fort_open, harbor.selected_fleet])
	world.fleet_by_id(fleet_id)["at_gate"] = false

	# A ruin (damage 99, 0x128d0) gives no fort board.
	game._show_chart()
	var damage := int(port.get("fort_damage", 0))
	port["fort_damage"] = 99
	game._show_port_info(home)
	game._port_card.fort_requested.emit(home)
	await process_frame
	if harbor.fort_open:
		failed.append("a ruin opened the fort board")
	port["fort_damage"] = damage

	# On the card's picture the fort's widget sends fort_pressed, the town's the entry.
	game._show_chart()
	game._show_port_info(home)
	await process_frame
	var view = game._port_card._view
	var forts := []
	var towns := []
	view.fort_pressed.connect(func() -> void: forts.append(1))
	view.picture_pressed.connect(func() -> void: towns.append(1))
	var fort_point := Vector2(-1, -1)
	var town_point := Vector2(-1, -1)
	for y in range(0, int(view.size.y)):
		for x in range(0, int(view.size.x)):
			var p := Vector2(x, y)
			if fort_point.x < 0 and view.at_fort(p) and not view.at_town(p):
				fort_point = p
			if town_point.x < 0 and view.at_town(p) and not view.at_fort(p):
				town_point = p
	if fort_point.x < 0 or town_point.x < 0:
		failed.append("no fort or town point on the card %s %s" % [fort_point, town_point])
	else:
		for p in [fort_point, town_point]:
			var click := InputEventMouseButton.new()
			click.button_index = MOUSE_BUTTON_LEFT
			click.pressed = true
			click.position = p
			view._gui_input(click)
		if forts.size() != 1 or towns.size() != 1:
			failed.append("card clicks: fort %d town %d" % [forts.size(), towns.size()])

	if failed.is_empty():
		print("PASS fort_entry")
	else:
		for line in failed:
			print("FAIL fort_entry: ", line)
	quit(0 if failed.is_empty() else 1)

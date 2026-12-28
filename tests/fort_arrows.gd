extends SceneTree

# The fort board's column arrows, clicked through the viewport as a mouse would, and the
# selling of gear from a full hold.
func _click(at: Vector2) -> void:
	# The window scales the canvas; a mouse event comes in window pixels.
	var window_at: Vector2 = root.get_final_transform() * at
	var move := InputEventMouseMotion.new()
	move.position = window_at
	move.global_position = window_at
	root.push_input(move)
	await process_frame
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = pressed
		event.position = window_at
		event.global_position = window_at
		root.push_input(event)
		await process_frame


func _arrow(node: Node, name: String) -> Control:
	if node.has_meta("fort_arrow") and str(node.get_meta("fort_arrow")) == name:
		return node
	for child in node.get_children():
		var found := _arrow(child, name)
		if found != null:
			return found
	return null


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var menu = game._start_menu
	menu.fresh = true
	menu.new_game.emit(menu.settings.duplicate(true))
	menu.click(Vector2(100, 228))
	for _i in 8:
		await process_frame
	var world: World = game.world
	var failed := []
	world.has_chronicle = false
	game._chronicle_month = 99999
	if game._chronicle != null:
		game._chronicle.visible = false
	game._first_help.visible = false
	world.reports.clear()
	var port_id := str(game.current_port_id)
	var port: Dictionary = world.port_by_id(port_id)
	port["owner"] = "player"
	port["fort_level"] = 10
	port["fort_cannons"] = 5
	port["fort_shot"] = 400
	port["fort_garrison"] = 150
	port["fort_damage"] = 0
	port["sailors"] = 50
	world.gold = 100000
	game._show_harbor(port_id)
	for _i in 3:
		await process_frame
	game.harbor.toggle_fort()
	game.harbor._signature = ""
	game.harbor.refresh(world, port_id)
	for _i in 3:
		await process_frame
	for spec in [["garrison", "fort_garrison"], ["shot", "fort_shot"], ["cannons", "fort_cannons"]]:
		var up := _arrow(game.harbor, "%s+1" % spec[0])
		if up == null:
			failed.append("no arrow for %s" % spec[0])
			continue
		if (up as Button).disabled:
			failed.append("%s up is off" % spec[0])
		var before := int(port[spec[1]])
		await _click(up.get_global_rect().get_center())
		if int(port[spec[1]]) != before + 1:
			failed.append("%s up: %d to %d" % [spec[0], before, int(port[spec[1]])])
		var down := _arrow(game.harbor, "%s-1" % spec[0])
		before = int(port[spec[1]])
		var gold := world.gold
		await _click(down.get_global_rect().get_center())
		if int(port[spec[1]]) != before - 1:
			failed.append("%s down: %d to %d" % [spec[0], before, int(port[spec[1]])])
		if world.gold <= gold:
			failed.append("%s sold for nothing" % spec[0])
	game.harbor.toggle_fort()
	# Selling from a hold over its limit always goes, and only adding weight is refused.
	game._on_buy_ship("fluyt", true)
	var fleet: Dictionary = world.fleets[0]
	var ship: Dictionary = fleet["ships"][0]
	ship["guns"] = 6
	ship["shot"] = 999
	ship["cargo"] = {"grain": 999}
	var fleet_id := str(fleet["id"])
	var err := str(Commands.FitShip.new(fleet_id, 0, "shot", -1).apply(world))
	if err != "" or int(ship["shot"]) != 998:
		failed.append("shot not sold: %s" % err)
	err = str(Commands.FitShip.new(fleet_id, 0, "guns", -1).apply(world))
	if err != "" or int(ship["guns"]) != 5:
		failed.append("guns not sold: %s" % err)
	if str(Commands.FitShip.new(fleet_id, 0, "guns", 1).apply(world)) == "":
		failed.append("an overfull hold took another gun")
	# FUN_00127160: the food takes what the port has left, not whole weeks of it.
	var fresh := {"type": "fluyt", "crew": 40, "provisions": 80, "guns": 0, "gun_type": 1, "shot": 0, "cargo": {}, "sail": 0}
	var other := {"id": "fit", "ships": [fresh], "port_id": port_id, "lane": [], "name": "x"}
	world.fleets.append(other)
	port["provision_pool"] = 166
	var fit := str(Commands.AutoFit.new("fit").apply(world))
	if fit != "" or int(port["provision_pool"]) != 0 or int(fresh["provisions"]) != 246:
		failed.append("the food: %s pool %d aboard %d" % [fit, int(port["provision_pool"]), int(fresh["provisions"])])
	port["provision_pool"] = 5000
	fresh["provisions"] = 41
	fresh["crew"] = 40
	Commands.AutoFit.new("fit").apply(world)
	if int(fresh["provisions"]) / 40 != Balance.timed(20):
		failed.append("not TimeFact x 20 weeks: %d" % int(fresh["provisions"]))
	world.fleets.erase(other)
	print("FORT ARROWS OK" if failed.is_empty() else "FORT ARROWS FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

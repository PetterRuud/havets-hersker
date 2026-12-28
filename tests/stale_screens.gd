extends SceneTree

# After every player action what is on the screen must be what a full redraw would show.
# A rule that works while the board keeps the old figures fails here.
var game: Node
var world: World
var failed: Array[String] = []


func _describe(node: Node, out: Array[String]) -> void:
	if node is CanvasItem and not node.is_visible_in_tree():
		return
	# The harbor's boards stand behind the full-screen market; closing it is checked by itself.
	if game._market.visible and node == game.harbor._stage:
		return
	if node is Label:
		out.append("L:" + str(node.text))
	elif node is LineEdit:
		out.append("E:" + str(node.text))
	elif node is Button and str(node.text) != "":
		out.append("B:%s:%s" % [node.text, node.disabled])
	elif node is TextureButton and node.texture_normal != null:
		out.append("T:%s:%s" % [_art(node.texture_normal), node.disabled])
	elif node is TextureRect and node.texture != null:
		out.append("P:" + _art(node.texture))
	for child in node.get_children():
		_describe(child, out)


func _art(texture: Texture2D) -> String:
	if texture is AtlasTexture:
		return "%s@%s" % [texture.atlas.resource_path if texture.atlas != null else "", texture.region]
	return texture.resource_path if texture.resource_path != "" else "%s" % texture.get_size()


func _shot() -> Array[String]:
	var out: Array[String] = []
	_describe(game, out)
	out.sort()
	return out


func _rebuild() -> void:
	game.bar.refresh(world)
	if game.screen == game.Screen.HARBOR and not game._market.visible:
		game.harbor._signature = ""
		game.harbor.refresh(world, game.current_port_id)
		var fleet := world.fleet_by_id(game.harbor.selected_fleet)
		if not fleet.is_empty():
			game.harbor.update_hold(world, fleet)
	if game.screen == game.Screen.PLOTS:
		game.plots._signature = ""
		game.plots.refresh(world, game.current_port_id)
	if game._market.visible and game._office_open:
		game._reshow_office()
	if game._market.visible and game._yard_open:
		game._show_yard()
	if game._market.visible and game._transfer_open:
		game._market.refresh_transfer(world)
	if game._port_card.visible:
		game._port_card.show_port(world, game._port_card.port_id, game.selected_fleet_id)
	if game._fleet_card != null and game._fleet_card.visible and not game._fleet_card.foreign:
		game._fleet_card.show_fleet(world, game._fleet_card.fleet_id)


func _check(label: String, action: Callable) -> void:
	await process_frame
	action.call()
	await process_frame
	await process_frame
	var shown := _shot()
	_rebuild()
	await process_frame
	await process_frame
	var fresh := _shot()
	if shown == fresh:
		print("  ok ", label)
		return
	var gone: Array = shown.filter(func(item: String) -> bool: return item not in fresh)
	var came: Array = fresh.filter(func(item: String) -> bool: return item not in shown)
	failed.append(label)
	print("STALE ", label, "\n   shown ", gone.slice(0, 5), "\n   fresh ", came.slice(0, 5))


func _initialize() -> void:
	SoundOptions.path = UserFiles.at("stale_setup.ini")
	FirstHelp.file_path = UserFiles.at("stale_help.txt")
	game = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var menu = game._start_menu
	menu.board_open = true
	menu._accept()
	for _i in 8:
		await process_frame
	world = game.world
	world.has_chronicle = false
	game._chronicle_month = 99999
	if game._chronicle != null:
		game._chronicle.visible = false
	game._first_help.active = false
	game._first_help.visible = false
	world.reports.clear()
	world.gold = 2000000
	var pid := str(game.current_port_id)
	var port := world.port_by_id(pid)
	game._show_harbor(pid)
	for _i in 3:
		await process_frame
	game._first_help.visible = false
	# The harbor: buying, the fleet board and the ship board.
	await _check("buy a brig, new fleet", func() -> void: game._on_buy_ship("brig", true))
	var fid := str(game.selected_fleet_id)
	var fleet := world.fleet_by_id(fid)
	await _check("ship board: auto", func() -> void: game._on_harbor_outfit_ship(fid, 0))
	for field in ["crew", "provisions", "shot", "guns"]:
		await _check("ship board: %s up" % field, func() -> void: game._on_harbor_fit_ship(fid, 0, field, 1))
		await _check("ship board: %s down" % field, func() -> void: game._on_harbor_fit_ship(fid, 0, field, -1))
	await _check("ship board: gun size", func() -> void: game._on_harbor_fit_ship(fid, 0, "gun_type", 1))
	await _check("buy a corvette into the fleet", func() -> void: game._on_buy_ship("corvette", false))
	game.harbor.selected_ship = -1
	game.harbor._signature = ""
	game.harbor.refresh(world, pid)
	await _check("fleet board: auto", func() -> void:
		game._on_harbor_outfit(fid)
		while not game._sweep.is_empty():
			game._sweep_tick(1.0))
	for field in ["crew", "provisions", "shot", "guns"]:
		await _check("fleet board: %s up" % field, func() -> void: game._on_harbor_fit(fid, field, 1))
		await _check("fleet board: %s down" % field, func() -> void: game._on_harbor_fit(fid, field, -1))
	await _check("fleet board: task", func() -> void: game._on_harbor_task(fid, 1))
	for field in ["crew", "provisions", "shot"]:
		await _check("fleet board: share %s" % field, func() -> void:
			game._on_spread_fleet(fid, field)
			while not game._sweep.is_empty():
				game._sweep_tick(1.0))
	await _check("mark a ship", func() -> void: game.harbor.mark_ship(1))
	await _check("sell the marked ship", func() -> void:
		game._on_harbor_sell_ship(fid, 1)
		game._on_sale_answer(true))
	# The fort board.
	game.harbor.selected_fleet = ""
	game.harbor.selected_ship = -1
	await _check("open the fort", func() -> void: game.harbor.toggle_fort())
	for action in ["garrison", "shot", "cannons", "expand"]:
		await _check("fort: %s up" % action, func() -> void: game._on_fort_action(action, 1))
		await _check("fort: %s down" % action, func() -> void: game._on_fort_action(action, -1))
	await _check("fort: gun size", func() -> void: game._on_fort_action("gun_type", 1))
	await _check("fort: auto", func() -> void: game._on_fort_action("autofit", 1))
	port["fort_damage"] = 30
	game.harbor._signature = ""
	game.harbor.refresh(world, pid)
	await _check("fort: repair", func() -> void: game._on_fort_action("repair", 1))
	if not bool(port.get("fort_repairing", false)):
		failed.append("the fort did not start repairing")
	await _check("fort: repair off", func() -> void: game._on_fort_action("repair", -1))
	port["fort_damage"] = 0
	game.harbor.toggle_fort()
	# The kontor.
	game.harbor.selected_fleet = fid
	game.selected_fleet_id = fid
	await _check("open the kontor", func() -> void: game._on_building("market"))
	var good := ""
	for id in world.goods.keys():
		if int(world.goods[id].get("frame", -1)) >= 0:
			good = str(id)
			break
	for store in ["crew", "provisions", "shot", "guns"]:
		await _check("kontor: armory %s up" % store, func() -> void: game._on_trade("armory_" + store, store, 1))
		await _check("kontor: armory %s down" % store, func() -> void: game._on_trade("armory_" + store, store, -1))
	await _check("kontor: auto", func() -> void: game._on_trade("ship_outfit", "", 0))
	await _check("kontor: gun size", func() -> void: game._on_trade("ship_gun", "", 0))
	await _check("kontor: fort auto", func() -> void: game._on_trade("fort_outfit", "", 0))
	await _check("kontor: fort gun size", func() -> void: game._on_trade("fort_gun", "", 0))
	# Goods, as a click on the cells asks for them.
	var sold: String = str((port.get("produces", []) as Array)[0])
	await _check("kontor: buy", func() -> void: game._on_trade("buy", sold, 1))
	await _check("kontor: store", func() -> void: game._on_trade("store", sold, 1))
	await _check("kontor: buy back", func() -> void: game._on_trade("buyback", sold, 1))
	await _check("kontor: sell", func() -> void: game._on_trade("sell", sold, 1))
	await _check("kontor: close", func() -> void: game._market.closed.emit())
	# The harbor's own board after the kontor.
	await _check("a second fleet", func() -> void: game._on_buy_ship("brig", true))
	var second := str(game.selected_fleet_id)
	game.selected_fleet_id = fid
	game.harbor.selected_fleet = fid
	game.harbor.selected_ship = -1
	game.harbor._signature = ""
	game.harbor.refresh(world, pid)
	await _check("open the transfer", func() -> void: game._show_transfer(fid))
	await _check("transfer: move a load", func() -> void: game._on_transfer(Commands.MoveLoad.new(fid, 0, "provisions", -10)))
	await _check("transfer: move a ship", func() -> void: game._on_transfer(Commands.MoveShip.new(second, 0, fid)))
	await _check("transfer: close", func() -> void:
		game._market.closed.emit()
		if game._clip_box.visible:
			game._clip_box.answered.emit(true))
	# The yard.
	await _check("open the yard", func() -> void: game._on_building("shipyard"))
	await _check("yard: order", func() -> void: game._on_order_hull("galleon"))
	await _check("yard: close", func() -> void: game._market.closed.emit())
	game._market.visible = false
	game._office_open = false
	# The chart's boards.
	game._show_chart()
	for _i in 3:
		await process_frame
	game._first_help.visible = false
	world.reports.clear()
	await _check("open the port card", func() -> void: game._show_port_info(pid))
	await _check("port card: close", func() -> void: game._on_harbor_set(pid, true))
	await _check("port card: open", func() -> void: game._on_harbor_set(pid, false))
	await _check("port card: fee up", func() -> void: game._on_fee_step(pid, Balance.HARBOR_FEE_STEP))
	await _check("port card: fee down", func() -> void: game._on_fee_step(pid, -Balance.HARBOR_FEE_STEP))
	game._port_card.visible = false
	await _check("open the fleet card", func() -> void: game._on_fleet_clicked(fid))
	await _check("fleet card: task", func() -> void:
		game._on_harbor_task(fid, 1)
		game._show_fleet_card())
	game._fleet_card.visible = false
	# The town.
	game._show_harbor(pid)
	for _i in 3:
		await process_frame
	game._show_plots()
	for _i in 3:
		await process_frame
	game._first_help.visible = false
	var free := -1
	for index in (port["plots"] as Array).size():
		if str(port["plots"][index]) == "":
			free = index
			break
	var make: String = str((port.get("produces", []) as Array)[0])
	game.plots.selected_good = make
	await _check("town: build", func() -> void: game._on_plot(free))
	await _check("town: burn", func() -> void: game._on_plot(free))
	if failed.is_empty():
		print("STALE SCREENS OK")
	else:
		print("STALE SCREENS FAIL ", failed)
	DirAccess.remove_absolute(SoundOptions.path)
	DirAccess.remove_absolute(FirstHelp.file_path)
	quit(1 if not failed.is_empty() else 0)

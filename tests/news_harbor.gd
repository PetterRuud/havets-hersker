extends SceneTree

## Issue #61: the town boxes' harbor button (1.3 0x72683..0x729ed). On a [Newship] box for the
## player's own port it stands where the flag would, and a click opens that harbor on no fleet and
## on the fort board (Game._enter_from_board with flag 1). Those five boxes draw no flag; the rest do.


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var world: World = game.world
	var harbor = game.harbor
	var home: String = game.current_port_id
	var failed := []
	game._show_harbor(home)
	game._on_buy_ship("brig", true)
	for _i in 3:
		await process_frame
	game._show_chart()
	var port: Dictionary = world.port_by_id(home)
	world.reports.clear()
	world.post_report(["port", home], ["news", "Newship", ["hull", "brig"]], "good", "escra06e", port.get("water", World.NO_SPOT))
	game._present_report()
	await process_frame
	var box = game._news_box
	if not box.visible or box.harbor_port != home:
		failed.append("own Newship: visible %s harbor '%s'" % [box.visible, box.harbor_port])
	for flag in box._flags:
		failed.append("own Newship drew a flag %s" % [flag])
	# The button lights under the mouse (chunk 1).
	var motion := InputEventMouseMotion.new()
	motion.position = box._harbor_button().get_center()
	box._gui_input(motion)
	if not box._harbor_lit:
		failed.append("the button did not light")
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.position = box._harbor_button().get_center()
	box._gui_input(click)
	await process_frame
	if box.visible:
		failed.append("the box stayed up")
	if game.screen != game.Screen.HARBOR or game.current_port_id != home:
		failed.append("no harbor: screen %s port %s" % [game.screen, game.current_port_id])
	if not harbor.fort_open or harbor.selected_fleet != "":
		failed.append("harbor: fort %s fleet '%s'" % [harbor.fort_open, harbor.selected_fleet])

	# A click elsewhere on the board only closes it.
	game._show_chart()
	world.reports.clear()
	world.post_report(["port", home], ["news", "Newship", ["hull", "brig"]], "good", "escra06e", port.get("water", World.NO_SPOT))
	game._present_report()
	await process_frame
	var away := InputEventMouseButton.new()
	away.button_index = MOUSE_BUTTON_LEFT
	away.pressed = true
	away.position = box._board_at + Vector2(100, 150)
	box._gui_input(away)
	await process_frame
	if box.visible or game.screen != game.Screen.CHART:
		failed.append("a click on the film: visible %s screen %s" % [box.visible, game.screen])

	# Issue #62: with more news queued, the harbor from the button holds it until the chart is back
	# (1.3 0x729ed runs the harbor inside the box).
	# The game's loop runs only without the start menu or the Chronik in front.
	game._start_menu.visible = false
	world.has_chronicle = false
	if game._chronicle != null:
		game._chronicle.visible = false
	world.reports.clear()
	world.post_report(["port", home], ["news", "Newship", ["hull", "brig"]], "good", "escra06e", port.get("water", World.NO_SPOT))
	world.post_report(["port", home], ["news", "Brand"], "bad", "escra04")
	game._present_report()
	await process_frame
	box._gui_input(click)
	for _i in 4:
		await process_frame
	if game.screen != game.Screen.HARBOR or box.visible or game._report.visible or world.reports.size() != 1:
		failed.append("held: screen %s box %s report %s queued %d" % [game.screen, box.visible, game._report.visible, world.reports.size()])
	game._show_chart()
	for _i in 4:
		await process_frame
	if not box.visible or world.reports.size() != 1 or str(World.kept(world.reports[0], "body")[1]) != "Brand":
		failed.append("back on the chart: box %s queued %d" % [box.visible, world.reports.size()])
	game._dismiss_report()
	await process_frame

	# A foreign port's box has its flag and no button.
	var foreign := ""
	for other in world.ports:
		if str(other.get("owner", "")) != "player":
			foreign = str(other["id"])
			break
	world.reports.clear()
	world.post_report(["port", foreign], ["news", "Newship", ["hull", "brig"]], "good", "escra06e", world.port_by_id(foreign).get("water", World.NO_SPOT))
	game._present_report()
	await process_frame
	# 0x726d0..0x72704: the button is neither switched on nor shown, and the box has no flag.
	if box.harbor_port != "" or box._flags.size() != 0:
		failed.append("foreign: harbor '%s' flags %d" % [box.harbor_port, box._flags.size()])
	game._dismiss_report()
	# A fleet box (ESCRA08, FUN_000c3c40) draws its flag (FUN_000b85e0).
	world.post_report(["port", home], ["news", "neuer Pirat"], "bad", "escra08", port.get("water", World.NO_SPOT))
	game._present_report()
	await process_frame
	if box._flags.size() != 1:
		failed.append("ESCRA08 flags %d" % box._flags.size())
	game._dismiss_report()
	# The other four carry no water spot: ProdCost (World.post_report, no "at") names its port in
	# the title only.
	world.post_report(["port", home], ["news", "ProdCost"], "bad", "escra04")
	game._present_report()
	await process_frame
	if box.harbor_port != home or box._flags.size() != 0:
		failed.append("ProdCost harbor '%s' flags %d" % [box.harbor_port, box._flags.size()])
	game._dismiss_report()
	# A town box without the button (the fire, ESCRA04, 1.0 FUN_000be420) draws its flag
	# (FUN_000b84a0).
	world.post_report(["port", home], ["news", "Brand"], "bad", "escra04", port.get("water", World.NO_SPOT))
	game._present_report()
	await process_frame
	if box._flags.size() != 1 or box.harbor_port != "":
		failed.append("Brand flags %d harbor '%s'" % [box._flags.size(), box.harbor_port])
	game._dismiss_report()

	if failed.is_empty():
		print("PASS news_harbor")
	else:
		for line in failed:
			print("FAIL news_harbor: ", line)
	quit(0 if failed.is_empty() else 1)

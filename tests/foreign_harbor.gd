extends SceneTree

## 0xa0bda, 0xa18c3: a foreign port's harbor opens from the card of the player's fleet docked
## there, not from the port's own card or a double click (seen in DOSBox at Shannon, 2026-11-17).

func _initialize() -> void:
	var failed: Array[String] = []
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	for i in 6:
		await process_frame
	var world = game.world
	world.has_chronicle = false
	if game._chronicle != null:
		game._chronicle.visible = false
	var open_port := ""
	for port in world.ports:
		if str(port["owner"]) == "neutral" and not bool(port.get("closed", false)):
			open_port = str(port["id"])
			break
	if world.may_open_harbor(open_port):
		failed.append("a foreign port with no fleet opened")
	game._on_port_double_clicked(open_port)
	await process_frame
	if game.screen == game.Screen.HARBOR or not game._port_card.visible:
		failed.append("no fleet there, but no board")
	if not game._port_card._kontor.disabled:
		failed.append("the kontor is on with no fleet there")
	game._port_card.visible = false
	var ship := {"type": "frigate", "crew": 40, "guns": 2, "gun_type": 1, "shot": 17, "morale": 0, "provisions": 400, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
	world.fleets.append({"id": "fleet-1", "name": "A", "color": Color.WHITE, "port_id": open_port, "dest_id": "", "lane": [], "wind": 1.0, "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [ship]})
	game.selected_fleet_id = "fleet-1"
	game._show_port_info(open_port)
	await process_frame
	if not game._port_card._kontor.disabled:
		failed.append("the port's own card goes in with a fleet there")
	game._port_card.enter_requested.emit(open_port)
	await process_frame
	if game.screen == game.Screen.HARBOR:
		failed.append("the port's own card opened the harbor")
	game._port_card.visible = false
	game._show_fleet_card()
	game._fleet_card.harbor_pressed.emit()
	await process_frame
	if game.screen != game.Screen.HARBOR or game.current_port_id != open_port:
		failed.append("the fleet's card did not open the harbor")
	game._on_building("market")
	await process_frame
	if game._market.kontor_seller != "player":
		failed.append("the seller is %s" % game._market.kontor_seller)
	# The cannons: off for the whole fleet (0x76620), and bought for the chosen ship alone.
	var second: Dictionary = ship.duplicate(true)
	(world.fleet_by_id("fleet-1")["ships"] as Array).append(second)
	var market = game._market
	var fleet: Dictionary = world.fleet_by_id("fleet-1")
	var port: Dictionary = world.port_by_id(open_port)
	# FUN_000e3cc0: every lit widget blinks. The whole fleet lights the seller's flag and Flotte.
	var blinking := func() -> Array:
		var found: Array = []
		for node in market._fit.get_children():
			for child in node.get_children():
				if child is Timer and is_equal_approx(child.wait_time, Style.BLINK_SECONDS):
					found.append(node)
		return found
	var lit: Array = blinking.call()
	if lit.size() != 2 or lit.any(func(node: Node) -> bool: return node is TextureButton):
		failed.append("the whole fleet blinks %s" % str(lit))
	if not market.kontor_guns_off():
		failed.append("cannons on offer to the whole fleet")
	market._kt_pick = [0, "guns"]
	market._kontor_move(0, 1, 1)
	await process_frame
	if int(ship["guns"]) != 2 or int(second["guns"]) != 2:
		failed.append("cannons bought for the whole fleet")
	market.kontor_mark(1)
	await process_frame
	if market.kontor_ship != 1:
		failed.append("the ship was not marked")
	lit = blinking.call()
	if lit.size() != 2 or not lit.any(func(node: Node) -> bool: return node is TextureButton):
		failed.append("a marked ship blinks %s" % str(lit))
	if market._kontor_count(world, port, fleet, 0, "guns") != -1:
		failed.append("no cannons on offer to one ship")
	market._kt_pick = [0, "guns"]
	market._kontor_move(0, 1, 1)
	await process_frame
	if int(second["guns"]) != 3 or int(ship["guns"]) != 2:
		failed.append("the cannon went to %d and %d" % [int(ship["guns"]), int(second["guns"])])
	# With a ship marked the toolbar fits that ship alone and changes its guns.
	var crew_before := int(ship["crew"])
	game._on_trade("ship_outfit", "", 1)
	await process_frame
	if int(ship["crew"]) != crew_before:
		failed.append("fitting one ship touched the other")
	var type_before := int(second["gun_type"])
	game._on_trade("ship_gun", "", 1)
	await process_frame
	if int(second["gun_type"]) == type_before:
		failed.append("the gun size did not change")
	market.kontor_mark(1)
	if market.kontor_ship != -1:
		failed.append("the marked ship stayed marked")
	game.show_hint("Fleet", Vector2(100, 100))
	if not game._hint.visible or game._hint.position.x <= 100.0:
		failed.append("no hint by the mouse")
	# 0x162b0: the Baltic's half months, against the video's "16 mar" and "1 sep".
	var fact: float = Balance.time_fact
	Balance.time_fact = 0.5
	world.month = 3
	world.step_in_round = 1
	world.calendar_rounds = 1
	if not world.date_text().begins_with("16. "):
		failed.append("the date reads %s" % world.date_text())
	world.month = 9
	world.calendar_rounds = 0
	if not world.date_text().begins_with("1. "):
		failed.append("the date reads %s" % world.date_text())
	world.calendar_start = 1500 * 12
	world.calendar_rounds = 3
	if not world.period_text().begins_with("1. Feb - 14. Feb 1500") or not world.round_text().begins_with("15. "):
		failed.append("the statement reads %s, %s" % [world.period_text(), world.round_text()])
	# 0x14b70: stores last at chop(TimeFact x 4) weeks, 2 on the Baltic, 4 elsewhere.
	if not Balance.stores_last(80, 40) or Balance.stores_last(40, 40) or Balance.stores_last(0, 0) or not Balance.stores_last(5, 0):
		failed.append("the Baltic's stores test")
	Balance.time_fact = 1.0
	if Balance.stores_last(120, 40) or not Balance.stores_last(160, 40):
		failed.append("the old maps' stores test")
	Balance.time_fact = fact
	print("FAILED: %s" % ", ".join(failed) if not failed.is_empty() else "foreign_harbor ok")
	quit(1 if not failed.is_empty() else 0)

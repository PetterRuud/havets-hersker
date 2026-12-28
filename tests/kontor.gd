extends SceneTree


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var world: World = game.world
	var failed := []
	game._show_harbor(game.current_port_id)
	game._on_buy_ship("fluyt", true)
	game._on_building("market")
	var market = game._market
	var port: Dictionary = world.port_by_id(game.current_port_id)
	var fleet: Dictionary = world.fleet_by_id(game.selected_fleet_id)
	var good := str(port["produces"][0])
	# 0x71f6e: the kontor opens on the human's own stock; the bottom flag is the town's goods.
	if market.kontor_seller != "player":
		failed.append("opened on %s" % market.kontor_seller)
	market.kontor_seller = "neutral"
	# Storage to the ship buys; the step is 1 a click.
	market._kt_pick = [0, good]
	var gold := world.gold
	# FUN_00114410 prices by the stock before the purchase.
	var asked := world.unit_buy_price(port, good)
	market._kontor_move(0, 1, 1)
	if world.cargo_amount(fleet, good) != 1 or gold - world.gold != asked:
		failed.append("buy %d" % world.cargo_amount(fleet, good))
	# The back arrow undoes it at the price paid.
	market._kontor_move(0, -1, 5)
	if world.cargo_amount(fleet, good) != 0 or world.gold != gold:
		failed.append("undo buy %d %d" % [world.cargo_amount(fleet, good), world.gold - gold])
	# Nothing bought this visit, so the back arrow has nothing to undo.
	market._kontor_move(0, -1, 5)
	if world.gold != gold:
		failed.append("undid more than bought")
	# The ship to the market sells; the back arrow buys back what was sold.
	# A good the port wants (FUN_001145a0 pays nothing for its own products).
	var wanted := str(port["demands"][0])
	world.add_cargo(fleet, wanted, 4)
	market._kt_pick = [1, wanted]
	var sold := 3 * world.unit_sell_price(port, wanted)
	market._kontor_move(1, 1, 3)
	if world.cargo_amount(fleet, wanted) != 1 or world.gold - gold != sold:
		failed.append("sell %d" % world.cargo_amount(fleet, wanted))
	market._kontor_move(1, -1, 2)
	if world.cargo_amount(fleet, wanted) != 3:
		failed.append("buy back %d" % world.cargo_amount(fleet, wanted))
	# The Zeughaus row: provisions from the port's stock onto the ships.
	var food := 0
	for ship in fleet["ships"]:
		food += int(ship.get("provisions", 0))
	var pool := int(port.get("provision_pool", 0))
	market._kt_pick = [0, "provisions"]
	market._kontor_move(0, 1, 10)
	var food_after := 0
	for ship in fleet["ships"]:
		food_after += int(ship.get("provisions", 0))
	if food_after != food + 10 or int(port.get("provision_pool", 0)) != pool - 10:
		failed.append("armory %d %d" % [food_after - food, pool - int(port.get("provision_pool", 0))])
	# A fresh visit starts a new ledger.
	game._on_building("market")
	if not (world.kontor_visit.get("sold", {}) as Dictionary).is_empty():
		failed.append("ledger kept")
	# A held arrow: the press redraws the kontor and frees the button, so the repeat timer lives on
	# the board and is still running in the tree afterwards (it stopped with "not inside the tree").
	market.kontor_seller = "neutral"
	market._kt_pick = [0, good]
	var held: TextureButton = market._kontor_arrow(1, Vector2.ZERO, "", 0, 1)
	market.add_child(held)
	var before := world.cargo_amount(fleet, good)
	held.button_down.emit()
	if world.cargo_amount(fleet, good) != before + 1 or market._hold_timer == null or not market._hold_timer.is_inside_tree() or market._hold_timer.is_stopped():
		failed.append("held arrow did not step and keep its timer: %d->%d timer %s" % [before, world.cargo_amount(fleet, good), "none" if market._hold_timer == null else "%s %s" % [market._hold_timer.is_inside_tree(), market._hold_timer.is_stopped()]])
	held.button_up.emit()
	if not market._hold_timer.is_stopped():
		failed.append("releasing the arrow did not stop the repeat")
	print("KONTOR " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

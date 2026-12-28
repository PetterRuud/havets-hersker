extends SceneTree


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	game._show_harbor(game.current_port_id)
	game._on_buy_ship("brig", true)
	game._on_buy_ship("fluyt", false)
	for _i in 3:
		await process_frame
	var harbor = game.harbor
	harbor.selected_ship = -1
	var fleet: Dictionary = game.world.fleet_by_id(harbor.selected_fleet)
	var failed := []
	harbor.mark_ship(1)
	await process_frame
	if harbor.selected_ship != 1:
		failed.append("mark")
	# The hold's arrows change only the marked ship.
	var ships: Array = fleet["ships"]
	var before0 := int(ships[0].get("crew", 0))
	var before1 := int(ships[1].get("crew", 0))
	harbor._fit_step(str(fleet["id"]), "crew", 1)
	if int(ships[0].get("crew", 0)) != before0 or int(ships[1].get("crew", 0)) != before1 + 1:
		failed.append("fit ship %d %d" % [ships[0].get("crew", 0), ships[1].get("crew", 0)])
	# Gun size steps the type and wraps after four.
	ships[1]["gun_type"] = 4
	ships[1]["guns"] = 0
	game._on_harbor_fit_ship(str(fleet["id"]), 1, "gun_type", 1)
	if int(ships[1]["gun_type"]) != 1:
		failed.append("gun size %d" % ships[1]["gun_type"])
	# FUN_00128840 buys back only what the gold allows.
	var world: World = game.world
	var purse: int = world.gold
	world.gold = 0
	ships[1]["gun_type"] = 1
	ships[1]["guns"] = 4
	game._on_harbor_fit_ship(str(fleet["id"]), 1, "gun_type", 1)
	var rebuy: int = 4 * Balance.gun_price(1) / Balance.gun_price(2)
	if int(ships[1]["gun_type"]) != 2 or int(ships[1]["guns"]) != rebuy or world.gold != 4 * Balance.gun_price(1) - rebuy * Balance.gun_price(2):
		failed.append("gun buy-back %d %d %d" % [ships[1]["gun_type"], ships[1]["guns"], world.gold])
	world.gold = purse
	# FUN_000b0160: a marked ship's cannon picture is 2 + the gun type.
	harbor.update_hold(world, fleet)
	var cannon_x := float((2 + 1) * 24)
	var shown := false
	for child in harbor._hold_live.get_children():
		if child is TextureRect and child.texture is AtlasTexture and is_equal_approx(child.texture.region.position.x, cannon_x):
			shown = true
	if not shown:
		failed.append("the ship's hold does not show its gun type")
	# A second click on the marked ship brings the fleet board back.
	harbor.mark_ship(1)
	if harbor.selected_ship != -1:
		failed.append("unmark")
	harbor.mark_ship(0)
	var count := ships.size()
	game._on_harbor_sell_ship(str(fleet["id"]), 0)
	if not harbor.question.visible or (fleet["ships"] as Array).size() != count:
		failed.append("sale asks first")
	harbor.question.answered.emit(true)
	harbor.question.visible = false
	if harbor.selected_ship != -1 or (fleet["ships"] as Array).size() != count - 1:
		failed.append("sell")
	print("SHIP BOARD " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)



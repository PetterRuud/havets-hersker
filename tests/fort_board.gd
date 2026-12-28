extends SceneTree


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	game._show_harbor(game.current_port_id)
	game._on_buy_ship("brig", true)
	for _i in 3:
		await process_frame
	var world: World = game.world
	var harbor = game.harbor
	var port: Dictionary = world.port_by_id(game.current_port_id)
	var failed := []
	if str(port.get("owner", "")) != "player":
		failed.append("start port is not the player's")
	# FUN_00049d90: a click on your own fort opens the board and lets go of the fleet.
	game._on_building("fort")
	if not harbor.fort_open or harbor.selected_fleet != "":
		failed.append("open %s %s" % [harbor.fort_open, harbor.selected_fleet])
	if _find_tip(harbor._fit, "Demolish the fort") == null:
		failed.append("no demolish button")
	if not world.outfitting:
		failed.append("not outfitting")
	# The garrison comes from the sailors for hire (FUN_00128120).
	port["sailors"] = 1
	port["fort_garrison"] = 0
	game._on_fort_action("garrison", 1)
	game._on_fort_action("garrison", 1)
	if int(port["fort_garrison"]) != 1 or int(port["sailors"]) != 0:
		failed.append("garrison pool %d %d" % [port["fort_garrison"], port["sailors"]])
	# Ausruesten3 (FUN_001275d0): cannons for every place, 100 shot a cannon, and the garrison.
	port["fort_cannons"] = 0
	port["fort_shot"] = 0
	port["fort_garrison"] = 0
	port["sailors"] = 1000
	world.gold = 1000000
	game._on_fort_action("autofit", 1)
	var level := int(port["fort_level"])
	var men: int = Balance.FORT_MEN_PER_GUN[int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE))]
	if int(port["fort_cannons"]) != level or int(port["fort_shot"]) != mini(level * 100, 999) or int(port["fort_garrison"]) != clampi(level * (men + 3), 45, 800):
		failed.append("autofit %d %d %d" % [port["fort_cannons"], port["fort_shot"], port["fort_garrison"]])
	# Kanonengroesse2: the type steps and wraps; the cannons are sold and bought back.
	port["fort_gun_type"] = 3
	var gold_before := world.gold
	var drawn: String = harbor._signature
	game._on_fort_action("gun_type", 1)
	if harbor._signature == drawn:
		failed.append("the fort board was not redrawn for its gun size")
	if int(port["fort_gun_type"]) != 0 or int(port["fort_cannons"]) != level or world.gold - gold_before != level * (Balance.fort_gun_price(3) - Balance.fort_gun_price(0)):
		failed.append("gun size %d %d %d" % [port["fort_gun_type"], port["fort_cannons"], world.gold - gold_before])
	# A second click closes it.
	game._on_building("fort")
	if harbor.fort_open:
		failed.append("close")
	# Choosing a fleet closes the fort board; Objekt_wechseln past the end opens it.
	game._on_building("fort")
	var fleet_id := str(world.fleets[0]["id"])
	game._on_harbor_fleet(fleet_id)
	if harbor.fort_open:
		failed.append("fleet did not close the fort board")
	var next := _find_tip(harbor._fit, "Next")
	if next == null:
		failed.append("no switch arrow to the fort")
	else:
		next.pressed.emit()
		if not harbor.fort_open:
			failed.append("switch arrow did not reach the fort")
	# FUN_00127a20: demolishing refunds and leaves a ruin; it asks with a second click.
	port["fort_cannons"] = 2
	port["fort_shot"] = 3
	port["fort_garrison"] = 4
	port["sailors"] = 0
	var gold := world.gold
	game._on_demolish_fort()
	if int(port.get("fort_damage", 0)) != 0 or not harbor.question.visible:
		failed.append("demolished without asking")
	harbor.question._close(true)
	var gun_price := Balance.fort_gun_price(int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE)))
	var refund := 4 * Balance.FORT_GARRISON_PRICE + 2 * gun_price + 3 * Balance.FORT_SHOT_PRICE
	if Balance.fort_standing(int(port["fort_damage"])) or world.gold - gold != refund or int(port["sailors"]) != 4:
		failed.append("demolish %d %d %d" % [port["fort_damage"], world.gold - gold, port["sailors"]])
	if Commands.AdjustFort.new(str(port["id"]), "garrison", 1).apply(world) == "":
		failed.append("a ruin took a garrison")
	if _find_tip(harbor._fit, "Demolish the fort") != null:
		failed.append("demolish shown on a ruin")
	# FUN_000d12b0 clears the order, and the ruin's board still has the expansion plank.
	if int(port.get("fort_ordered", -1)) != 0:
		failed.append("demolish kept the order %d" % int(port.get("fort_ordered", -1)))
	harbor._signature = ""
	harbor.refresh(world, game.current_port_id)
	if _find_tip(harbor._fit, GameText.text("MOUSE", "FestungAusbauen")) == null:
		failed.append("no expansion plank on a ruin")
	# FUN_000d1250 at the next step: the ruin falls to an empty site, and nothing is built back.
	port["fort_level"] = 3
	World.fort_fall_step(port)
	if int(port["fort_level"]) != 0 or int(port["fort_damage"]) != 0 or int(port["fort_garrison"]) != 0:
		failed.append("fall %d %d" % [port["fort_level"], port["fort_damage"]])
	world.advance_fort_construction()
	if int(port["fort_level"]) != 0:
		failed.append("a razed fort was built back")
	# FUN_00127780 has no ruin test: the plank orders the first place, and the month builds it.
	world.gold = 1000000
	if Commands.AdjustFort.new(str(port["id"]), "expand", 1).apply(world) != "" or int(port["fort_ordered"]) != 1:
		failed.append("could not order a new fort")
	# FUN_0004d450: the order on a ruin clears it at once.
	port["fort_level"] = 2
	port["fort_damage"] = 99
	port["fort_ordered"] = 0
	if Commands.AdjustFort.new(str(port["id"]), "expand", 1).apply(world) != "" or int(port["fort_damage"]) != 0 or int(port["fort_level"]) != 0 or int(port["fort_ordered"]) != 1:
		failed.append("the order did not clear the ruin: %d %d %d" % [port["fort_level"], port["fort_damage"], port["fort_ordered"]])
	world.advance_fort_construction()
	World.fort_fall_step(port)
	if int(port["fort_level"]) != 1:
		failed.append("the new fort was not built: %d" % int(port["fort_level"]))
	# 0x4efcb: a right click on the picture lets go of the chosen fleet, then the fort board.
	harbor.fort_open = true
	harbor.selected_fleet = ""
	if not harbor.let_go() or harbor.fort_open:
		failed.append("let go of the fort board")
	if harbor.let_go():
		failed.append("let go of nothing")
	harbor.selected_fleet = "x"
	harbor.selected_ship = 0
	if not harbor.let_go() or harbor.selected_fleet != "" or harbor.selected_ship != -1:
		failed.append("let go of the fleet")
	# FUN_000b6480: the whole repair's price under [Reparatur], FUN_000d13f0(port, 100): London's
	# ten places at 40 damage show 84.000 on the real game (a patched copy, 2026-11-08).
	port["fort_level"] = 10
	port["fort_ordered"] = 10
	port["fort_cannons"] = 10
	port["fort_damage"] = 40
	port["fort_repairing"] = false
	port["price_byte"] = 20
	world.price_word = 0
	harbor.fort_open = true
	harbor._signature = ""
	harbor.refresh(world, game.current_port_id)
	var shown := _texts(harbor._fit)
	if not Balance.coin(84000) in shown:
		failed.append("repair price %s" % str(shown))
	# A ruin: no repair price, the figures in three, three and two places, none in red.
	port["fort_damage"] = 99
	port["fort_cannons"] = 0
	port["fort_shot"] = 0
	port["fort_garrison"] = 0
	harbor.fort_open = true
	harbor._signature = ""
	harbor.refresh(world, game.current_port_id)
	shown = _texts(harbor._fit)
	if shown.any(func(t: String) -> bool: return t.ends_with("$") and t != Balance.coin(Balance.fort_expand_price(20, 0))):
		failed.append("a repair price on a ruin %s" % str(shown))
	if shown.count("000") != 2 or not "00" in shown:
		failed.append("ruin figures %s" % str(shown))
	print("FORT BOARD " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _find_tip(node: Node, tip: String) -> BaseButton:
	for child in node.get_children():
		if child is BaseButton and child.tooltip_text == tip:
			return child
		var found := _find_tip(child, tip)
		if found != null:
			return found
	return null


func _texts(node: Node) -> Array:
	var found: Array = []
	for child in node.get_children():
		if child is Label and child.visible:
			found.append(child.text)
		found.append_array(_texts(child))
	return found

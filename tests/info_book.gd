extends SceneTree


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var world: World = game.world
	var failed := []
	# The game opens on the start menu, under which a right click does nothing.
	game._start_menu.visible = false
	game._show_harbor(game.current_port_id)
	game._on_buy_ship("fluyt", true)
	# The right mouse button opens the book on its main page.
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_RIGHT
	click.pressed = true
	game._input(click)
	var market = game._market
	# In the harbor it opens the port's page, on the chart the main page (real game).
	if not market.visible or market._info_topic not in ["goal", "ports"]:
		failed.append("right click did not open the book")
	# The ports summary sums the sailors and provisions of your ports.
	var port: Dictionary = world.port_by_id(game.current_port_id)
	port["sailors"] = 77
	port["provision_pool"] = 1234
	var rows: Array = market._info_rows(world, "ports", "", "Summary")
	var text := str(rows)
	if text.find("77") < 0 or text.find("1234") < 0:
		failed.append("port summary %s" % text)
	# A port's trade page lists its goods and the pools at its foot.
	market.show_info(world, "ports", game.current_port_id, 1)
	var page_text := ""
	for child in market._fit.get_children():
		if child is Label:
			page_text += str(child.text) + "|"
	if page_text.find("|77|") < 0 or page_text.find("|1234|") < 0:
		failed.append("trade page")
	# The missions tab shows the mission counts.
	world.missions.offered = 5
	world.missions.refused = 2
	rows = market._info_rows(world, "goal", "", "Missions")
	if str(rows[1]).find("5") < 0 or str(rows[3]).find("2") < 0:
		failed.append("missions %s" % str(rows))
	# The books: a purchase shows under spending, the month and since the start.
	var good := str(port["produces"][0])
	var before := int(world.books["month_spend"])
	var cost := 2 * world.unit_buy_price(port, good)
	Commands.BuyGood.new(game.selected_fleet_id, game.current_port_id, good, 2).apply(world)
	if int(world.books["month_spend"]) - before != cost or int(world.books["spend"].get("goods", 0)) < cost:
		failed.append("books %s" % str(world.books))
	rows = market._info_rows(world, "spending", "", "Spending")
	if str(rows).find(GameText.text("INFOVIEW", "Kauf Waren")) < 0:
		failed.append("spending page")
	rows = market._info_rows(world, "spending", "", "Bought goods")
	if str(rows).find(str(world.goods[good]["name"])) < 0:
		failed.append("bought goods page %s" % str(rows))
	# The month figures restart with the month.
	var gold_at_turn := world.gold
	world._on_new_month()
	if int(world.books["month_start"]) != gold_at_turn or int(world.books["month_spend"]) != gold_at_turn - world.gold + int(world.books["month_earn"]):
		failed.append("month reset %s" % str(world.books))
	# A ship's status page.
	rows = market._info_rows(world, "ships", "%s:0" % game.selected_fleet_id, "Status")
	if str(rows).find(GameText.text("INFOVIEW", "Besetzt")) < 0:
		failed.append("ship status")
	rows = market._info_rows(world, "ships", "%s:0" % game.selected_fleet_id, "Load")
	if str(rows).find(GameText.text("INFOVIEW", "Frachtraum gesamt")) < 0:
		failed.append("ship load")
	# On the chart, a harbor under the mouse opens its page.
	game._close_modal()
	game._show_chart()
	game.chart._hovered_port_id = game.current_port_id
	game._input(click)
	if market._info_topic != "ports" or market._info_pick != game.current_port_id:
		failed.append("object page %s %s" % [market._info_topic, market._info_pick])
	game.chart._hovered_port_id = ""
	# The edge closes it.
	for child in market._fit.get_children():
		if child is Button and int(child.get_meta("cursor", -1)) == Style.CURSOR_DOOR:
			child.pressed.emit()
			break
	if market.visible:
		failed.append("book stayed open")
	# The plus of [Schiffe] steps into the ships' list, by the ships' own names, and past 15 lines
	# the tree has its own bar at (172, 49) (real game, 2026-11-09).
	var own: Dictionary = {}
	for each in world.fleets:
		if not (each.get("ships", []) as Array).is_empty():
			own = each
	for number in 20:
		var copy: Dictionary = (own["ships"][0] as Dictionary).duplicate(true)
		copy["name"] = "Navn%d" % number
		own["ships"].append(copy)
	market._info_dive = "ships"
	market._tree_scroll = 0
	market.show_info(world, "ships", "", 0)
	var tree_text := ""
	var tree_bar := false
	for child in market._fit.get_children():
		if child is Button and child.position.x < 200.0:
			tree_text += str(child.text) + "|"
		if child is TextureButton and child.position.is_equal_approx(market.INFO_TREE_SCROLLBAR):
			tree_bar = true
	if tree_text.find("|Navn0|") < 0 or tree_text.find("Navn19") >= 0 or not tree_bar:
		failed.append("ships' list %s bar %s" % [tree_text, tree_bar])
	market._tree_scroll = 99
	market.show_info(world, "ships", "", 0)
	tree_text = ""
	for child in market._fit.get_children():
		if child is Button and child.position.x < 200.0:
			tree_text += str(child.text) + "|"
	if tree_text.find("|Navn19|") < 0:
		failed.append("ships' list scrolled %s" % tree_text)
	# A fleet's page lists the fleet and its ships; the fleets' list gives each fleet a plus.
	market.show_info(world, "fleets", str(own["id"]), 0)
	tree_text = ""
	for child in market._fit.get_children():
		if child is Button and child.position.x < 200.0:
			tree_text += str(child.text) + "|"
	if market._info_dive != "fleet:" + str(own["id"]) or tree_text.find("|Navn0|") < 0 or tree_text.find("+") >= 0:
		failed.append("fleet's list %s %s" % [market._info_dive, tree_text])
	market._info_dive = "fleets"
	market.show_info(world, "fleets", "", 0)
	tree_text = ""
	for child in market._fit.get_children():
		if child is Button and child.position.x < 200.0:
			tree_text += str(child.text) + "|"
	if tree_text.count("+") != world.fleets.size():
		failed.append("fleets' list %s" % tree_text)
	# An own port's list: the port, its parts and the own fleets lying there, each with a plus
	# (real game, Portsmouth, 2026-11-09).
	market.leave_branch()
	var lying := ""
	for each in world.fleets:
		if str(each.get("port_id", "")) == game.current_port_id and not (each.get("ships", []) as Array).is_empty():
			lying = str(each.get("name", ""))
	market.show_info(world, "ports", game.current_port_id, 0)
	tree_text = ""
	for child in market._fit.get_children():
		if child is Button and child.position.x < 200.0:
			tree_text += str(child.text) + "|"
	if lying == "" or (tree_text.find("|" + lying + "|") < 0 or tree_text.find("+") < 0):
		failed.append("port's list %s (fleet %s)" % [tree_text, lying])
	# The yard page (1.3 0xfd1a3, issue #28): a row for each hull ordered, finished or with work done,
	# none for an empty slot; the bar yellow for a hull ordered or finished, red for one whose order
	# was cancelled; the months only for an ordered hull.
	port["has_shipyard"] = true
	port["yard_work"] = {"brig": 1, "corvette": 0, "frigate": 90, "fluyt": 50, "galleon": 0}
	port["yard_held"] = {"fluyt": true}
	market.show_info(world, "ports", str(port["id"]) + ":yard", 0)
	var shown: Array = []
	var reds := 0
	var yellows := 0
	for child in market._fit.get_children():
		if child is Label and str(child.text).ends_with("%"):
			shown.append(str(child.text))
		if child is ColorRect and (child as ColorRect).size.y == 13:
			if (child as ColorRect).color == Color("da2828"):
				reds += 1
			elif (child as ColorRect).color == Color("e6e600"):
				yellows += 1
	if shown.size() != 3 or shown[0] != "100 %" or reds != 1 or yellows != 2:
		failed.append("yard page rows %s, red %d, yellow %d" % [str(shown), reds, yellows])
	print("INFO BOOK " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

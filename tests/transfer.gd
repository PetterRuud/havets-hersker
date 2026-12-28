extends SceneTree


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var world: World = game.world
	var failed := []
	game._show_harbor(game.current_port_id)
	game._on_buy_ship("brig", true)
	game._on_buy_ship("fluyt", false)
	var fleet: Dictionary = world.fleet_by_id(game.harbor.selected_fleet)
	var left := str(fleet["id"])
	var good := str(world.goods.keys()[0])
	world.add_cargo(fleet, good, 30)
	game._show_transfer(left)
	var market = game._market
	if market._tr_fleets[0] != left or market._tr_fleets[1] != "":
		failed.append("open %s" % [market._tr_fleets])
	# Flottenwechsel into "new fleet" splits the fleet.
	market._transfer_mark(0, 1)
	game._on_transfer(Commands.MoveShip.new(left, 1, ""))
	var right := str(market._tr_fleets[1])
	if world.fleets.size() != 2 or right == "" or (fleet["ships"] as Array).size() != 1:
		failed.append("split %d %s" % [world.fleets.size(), right])
	# Cargo goes through the clipboard: ten off the left, ten onto the right.
	var aboard := world.cargo_amount(fleet, good)
	var taken := mini(10, aboard)
	for ship in world.fleet_by_id(right)["ships"]:
		ship["cargo"] = {}
	var right_before := 0
	market._transfer_choose(0, good)
	market._transfer_load(0, -10)
	if taken <= 0 or int(world.clipboard.get(good, 0)) != taken or world.cargo_amount(fleet, good) != aboard - taken:
		failed.append("unload %s %d of %d" % [world.clipboard, world.cargo_amount(fleet, good), aboard])
	market._transfer_choose(1, good)
	market._transfer_load(1, 10)
	var placed := world.cargo_amount(world.fleet_by_id(right), good) - right_before
	if placed <= 0 or int(world.clipboard.get(good, 0)) != taken - placed:
		failed.append("load %s %d" % [world.clipboard, placed])
	# Schiffstausch swaps the marked ships.
	var left_type := str(fleet["ships"][0]["type"])
	game._on_transfer(Commands.SwapShips.new(left, 0, right, 0))
	if str(world.fleet_by_id(right)["ships"][0]["type"]) != left_type:
		failed.append("swap")
	# Schiffversenken needs an empty ship.
	world.fleet_by_id(right)["ships"][0]["crew"] = 1
	if Commands.SinkShip.new(right, 0).apply(world) == "":
		failed.append("sank a manned ship")
	world.fleet_by_id(right)["ships"][0]["crew"] = 0
	game._on_transfer(Commands.SinkShip.new(right, 0))
	game._sink_box.answered.emit(true)
	if not world.fleet_by_id(right).is_empty():
		failed.append("sink")
	# The mission object shows in the last cell and moves through the clipboard.
	# Open a fresh transfer with two fleets again (the sink above cleared the right).
	game._on_buy_ship("corvette", true)
	var other := str(world.fleets[world.fleets.size() - 1]["id"])
	var missions := world.missions
	missions.reset()
	missions.seed(world.seed_value)
	var ware_id := 0
	for entry in missions.catalog:
		if str(entry.get("type", "")) == "ware" and str(entry.get("object", "none")) in Missions.OBJECT_FRAMES:
			ware_id = int(entry["id"])
			break
	if ware_id == 0 or not missions.offer(world, ware_id):
		failed.append("no ware mission")
	else:
		missions.accept(world)
		missions.stage = "carrying"
		Missions.put_object(world.fleet_by_id(left), -1, {"kind": str(missions.current().get("object", "")), "count": 1, "owner": "player"})
		game._show_transfer(left)
		# Point the right side at the new fleet.
		market._transfer_pick(1, other)
		if int(market._tr_loads[0].get("mission", 0)) != 1:
			failed.append("mission missing on the carrier %s" % str(market._tr_loads[0]))
		else:
			market._transfer_choose(0, "mission")
			market._transfer_load(0, -1)
			if missions.bears(world, left) or int(world.clipboard.get("mission", 0)) != 1:
				failed.append("mission unload %s" % world.clipboard)
			market._transfer_choose(1, "mission")
			market._transfer_load(1, 1)
			if not missions.bears(world, other) or int(world.clipboard.get("mission", 0)) != 0:
				failed.append("mission load clip %s" % world.clipboard)
	# 1.3 0xaf045: an empty wreck at 99 is scrapped when the screen closes; 0xaeedf: one at 100
	# that still holds men asks [Transout] even with an empty clipboard.
	var wreck := {"type": "brig", "damage": 99, "leaks": 0, "crew": 0, "provisions": 0, "shot": 0, "guns": 0, "gun_type": 1, "sail": 0, "cargo": {}}
	(fleet["ships"] as Array).append(wreck)
	var manned := wreck.duplicate(true)
	manned["damage"] = 100
	manned["crew"] = 20
	(fleet["ships"] as Array).append(manned)
	if not market.wreck_holds_value(world):
		failed.append("a manned wreck not seen")
	(fleet["ships"] as Array).erase(manned)
	# Leaving with goods on the clipboard loses them.
	market._transfer_choose(0, good)
	market._transfer_load(0, -10)
	# [Transout]: the question comes first, and the cross stays.
	game._close_modal()
	if not game._clip_box.visible or not game._transfer_open:
		failed.append("no question over the clipboard")
	game._clip_box.answered.emit(true)
	if not world.clipboard.is_empty():
		failed.append("clipboard kept")
	for ship in world.fleet_by_id(str(fleet.get("id", ""))).get("ships", []):
		if int(ship.get("damage", 0)) >= 99:
			failed.append("wreck kept at the close")
	# 1.3 0xaeb5b..0xaec8a: the breeze is TBACK03; the storm and the calm need the storm option.
	var market_script: GDScript = market.get_script()
	var level := world.difficulty
	var gust := world.wind_strength
	world.difficulty = 1
	world.wind_strength = 40
	if market_script.transfer_sea(world, Vector2(85, 84)) != "03":
		failed.append("a storm under level 2 showed %s" % market_script.transfer_sea(world, Vector2(85, 84)))
	world.difficulty = Balance.STORM_LEVEL
	if market_script.transfer_sea(world, Vector2(85, 84)) != "02":
		failed.append("the storm showed %s" % market_script.transfer_sea(world, Vector2(85, 84)))
	world.wind_strength = -1
	if market_script.transfer_sea(world, Vector2(85, 84)) != "01":
		failed.append("the calm showed %s" % market_script.transfer_sea(world, Vector2(85, 84)))
	world.difficulty = level
	world.wind_strength = gust
	# 1.3 0xacf40 at sea: the selector holds the fleets at the fleet's point (0x9b600) and "ny
	# flåte", not every fleet at sea, and a ship goes into a new fleet there.
	var sea_point := Vector2(world.port_by_id(game.current_port_id)["water"]) + Vector2(30, 30)
	var sea_ids := ["sea-a", "sea-b", "sea-c"]
	for id in sea_ids:
		var ship_copy: Dictionary = (world.fleet_by_id(str(fleet["id"]))["ships"][0] as Dictionary).duplicate(true)
		ship_copy["damage"] = 0
		world.fleets.append({"id": id, "name": id, "color": "red", "port_id": "", "dest_id": "", "lane": [], "wind": 1.0, "segment": 0, "segment_progress": 0.0, "order": {},
			"anchor": sea_point + (Vector2(40, 0) if id == "sea-c" else Vector2.ZERO), "ships": [ship_copy, ship_copy.duplicate(true)]})
	game._show_transfer("sea-a")
	var here: Array = market._fleets_here(world)
	if not ("sea-a" in here and "sea-b" in here) or "sea-c" in here or here.size() != 2:
		failed.append("the selector at sea %s" % str(here))
	if not market._new_fleet_offered(world):
		failed.append("no new fleet offered at sea")
	if market._tr_at != sea_point:
		failed.append("the sea transfer's wind is read at %s" % str(market._tr_at))
	var fleets_were := world.fleets.size()
	market._transfer_pick(1, "")
	game._on_transfer(Commands.MoveShip.new("sea-a", 0, ""))
	var founded := str(market._tr_fleets[1])
	if world.fleets.size() != fleets_were + 1 or founded == "" or str(world.fleet_by_id(founded).get("port_id", "x")) != "":
		failed.append("split at sea %s" % str(market._tr_fleets))
	game._close_modal()
	# Issue #29, 1.3 0x78410: the treasure's board opens the transfer, the finder on the left, an
	# empty side on the right and the chests on the clipboard (0xa5d20); they go aboard whole.
	world.drop_clipboard()
	game._transfer_open = false
	market.visible = false
	game.screen = game.Screen.CHART
	var finder := world.fleet_by_id("sea-b")
	for ship: Dictionary in finder["ships"]:
		Missions.drop_object(ship)
	finder["chests_found"] = {"7,7": 6}
	# Through the board's close, with news queued behind it: the queue waits for the transfer.
	world.reports.clear()
	world.reports.append({"title": "B", "body": "board", "mood": "good", "film": "escrb01", "news_code": World.TREASURE_CODE, "fleet_id": "sea-b", "treasure": "7,7"})
	world.reports.append({"title": "Later", "body": "behind", "mood": "", "film": "escrb01", "news_code": 0x15, "fleet_id": "sea-a"})
	game._dismiss_report()
	if world.reports.size() != 1 or game._news_box.visible:
		failed.append("the news behind the treasure's board came over its transfer: %d %s" % [world.reports.size(), game._news_box.visible])
	if not game._transfer_open or market._tr_fleets != ["sea-b", ""] or int(world.clipboard.get("mission", 0)) != 6:
		failed.append("the treasure's transfer %s %s %s" % [game._transfer_open, str(market._tr_fleets), world.clipboard])
	elif market._tr_item != ["mission", "mission"]:
		# 1.3 0xad4a8..0xad4c3: the clipboard's object is chosen as the transfer opens.
		failed.append("the chests were not chosen as the transfer opened %s" % str(market._tr_item))
	else:
		# The empty side has no ship to take them.
		market._transfer_load(1, 1)
		if int(world.clipboard.get("mission", 0)) != 6:
			failed.append("the chests went to the empty side %s" % str(world.clipboard))
		market._transfer_load(0, 1)
		if int(Missions.shown_object(finder).get("count", 0)) != 6 or not world.clipboard.is_empty():
			failed.append("the chests did not go aboard %s" % str(Missions.shown_object(finder)))
	game._close_modal()
	# 1.3 0xd5d70: the fleet's card opens after the board's transfer.
	if game._fleet_card == null or not game._fleet_card.visible or game.selected_fleet_id != "sea-b":
		failed.append("no card after the treasure's transfer")
	# The news behind waits while the card is up (0xc1af0, _notes_held), and comes after it.
	if world.reports.size() != 1:
		failed.append("the news behind the treasure's board was lost")
	if game._fleet_card != null:
		game._fleet_card.visible = false
	game._present_report()
	if world.reports.size() != 1 or not game._news_box.visible:
		failed.append("the news behind the treasure's board did not come after its transfer")
	game._dismiss_report()
	game._transfer_open = false
	# The kontor's Market buys them by the arrow, 10000 each (0x1171c0).
	var seller := world.fleet_by_id(left)
	for ship: Dictionary in seller["ships"]:
		Missions.drop_object(ship)
	Missions.put_object(seller, -1, {"kind": "schatz", "count": 3, "owner": "player"})
	game.selected_fleet_id = left
	market.kontor_ship = -1
	market.visible = true
	market.show_market(world, game.current_port_id, left)
	market._kt_pick = [1, "mission"]
	# Seen on 1.3 2026-12-20: chests chosen in the fleet's column light only the Market's right arrow.
	if market._kontor_can(world, {}, seller, "mission", 0, 1) or market._kontor_can(world, {}, seller, "mission", 0, -1) or not market._kontor_can(world, {}, seller, "mission", 1, 1):
		failed.append("the kontor's arrows for chests")
	var gold_was := world.gold
	market._kontor_move(1, 1, 1)
	if world.gold != gold_was + 30000 or not Missions.shown_object(seller).is_empty():
		failed.append("the Market did not buy the chests: %d" % (world.gold - gold_was))
	# Issue #55: another seat's object lights the Market's arrow too, and goes for nothing.
	Missions.put_object(seller, -1, {"kind": "krone", "count": 1, "owner": "sverige"})
	market._kt_pick = [1, "mission"]
	gold_was = world.gold
	if not market._kontor_can(world, {}, seller, "mission", 1, 1):
		failed.append("the Market's arrow is dull for another seat's object")
	# 1.3 0x119d10 (issue #56): over the Market's pair [Verkauf], the object's name, and 0.
	market.show_market(world, game.current_port_id, left)
	var words: Array = []
	for node in market._fit.get_children():
		if node is Label:
			words.append((node as Label).text)
	if not (Missions.kind_name("krone") in words and Balance.coin(0) in words and GameText.text("MAIN", "Verkauf") in words):
		failed.append("the words over the Market for another seat's object: %s" % str(words))
	market._kontor_move(1, 1, 1)
	if world.gold != gold_was or not Missions.shown_object(seller).is_empty():
		failed.append("the Market did not take another seat's object for nothing")
	Missions.put_object(seller, -1, {"kind": "krone", "count": 1, "owner": "player"})
	market._kt_pick = [1, "mission"]
	if market._kontor_can(world, {}, seller, "mission", 1, 1):
		failed.append("the Market's arrow is lit for the chair's own object")
	Missions.drop_object(seller["ships"][0])
	market.visible = false
	print("TRANSFER " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

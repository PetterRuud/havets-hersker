extends SceneTree

# FUN_0001a110 and FUN_0001d480: the start menu, the new game board, and the game it makes.
func _initialize() -> void:
	var failed := []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var menu: Control = preload("res://src/view/ui/start_menu.gd").new()
	root.add_child(menu)
	await process_frame
	menu.open(charts, false)
	# FUN_000e5060: the board opens on Østersjøen in 1500.
	if int(menu.settings["map"]) != charts.size() - 1 or int(menu.settings["year"]) != 1500:
		failed.append("opens on the northern map")
	menu.settings.merge({"map": 0, "year": 1540}, true)
	var made := [{}]
	var started := [false]
	menu.new_game.connect(func(settings: Dictionary) -> void: made[0] = settings)
	menu.start_game.connect(func() -> void: started[0] = true)

	# The plank at y 115 opens the board; the planks not built do nothing.
	# Before a game or a save Start is grey and does nothing.
	var kept: Array = menu.saves
	menu.saves = []
	menu.click(Vector2(100, 228))
	if not menu.visible or menu.fresh:
		failed.append("Start began a game from nothing")
	menu.saves = kept
	menu.click(Vector2(100, 358))
	if not menu.credits.visible:
		failed.append("no credits")
	menu.click(Vector2(100, 358))
	if menu.credits.visible:
		failed.append("credits did not close")
	# Innstillinger, in the original's Lydinstillinger's place, opens its board; the cross shuts it.
	menu.click(Vector2(100, 285))
	if not menu.options.visible:
		failed.append("no settings board")
	menu.options._cancel()
	# The Intro plank stops the music, plays its film without a click, and a click ends it. Where the film is
	# not there the plank is grey and does nothing.
	var films := []
	menu.intro_opened.connect(func() -> void: films.append("opened"))
	menu.film_done.connect(func() -> void: films.append("done"))
	menu.click(Vector2(100, 394))
	if menu.film.visible != menu.has_intro() or films != (["opened"] if menu.has_intro() else []):
		failed.append("the Intro plank: %s, %s" % [menu.film.visible, films])
	if menu.has_intro():
		if menu.film.name_playing != "intro" or menu.help_place() != "":
			failed.append("the Intro plank plays %s" % menu.film.name_playing)
		menu.click(Vector2(100, 394))
		if menu.film.visible or films != ["opened", "done"]:
			failed.append("a click did not end the intro: %s" % [films])
	# Beenden is on the ninth plank.
	var quit := [false]
	menu.quit_game.connect(func() -> void: quit[0] = true)
	menu.click(Vector2(100, 430))
	if not quit[0]:
		failed.append("Quit not on the ninth plank")
	if menu.board_open or started[0] or menu.disk_mode != "":
		failed.append("planks acted")
	menu.click(Vector2(100, 120))
	if not menu.board_open:
		failed.append("board shut")
	var at: Vector2 = menu.BOARD_AT

	# The goal steps through three; the ports stay within 10 and the map's count.
	# Karte_aendern: the arrow pair beside the map's name steps through the maps and back.
	var map_before := int(menu.settings["map"])
	menu.click(at + Vector2(menu.RIGHT_ARROWS + 10, menu.PLAYER_ROWS[0] + 5))
	if int(menu.settings["map"]) != posmod(map_before + 1, charts.size()):
		failed.append("the up arrow left the map at %d" % int(menu.settings["map"]))
	menu.click(at + Vector2(menu.RIGHT_ARROWS + 10, menu.PLAYER_ROWS[0] + 20))
	if int(menu.settings["map"]) != map_before:
		failed.append("the down arrow left the map at %d" % int(menu.settings["map"]))
	menu.click(at + Vector2(185, 212))
	if menu.settings["goal"] != Balance.GOAL_PORTS:
		failed.append("goal %d" % menu.settings["goal"])
	menu.click(at + Vector2(290, 225))
	if menu.settings["ports"] != 10:
		failed.append("ports under 10")
	menu.click(at + Vector2(290, 212))
	if menu.settings["ports"] != 11:
		failed.append("ports up")
	menu.click(at + Vector2(185, 212))
	# Wealth: 20 to 99 million by 5 million.
	menu.click(at + Vector2(290, 225))
	if menu.settings["wealth"] != 20000000:
		failed.append("wealth low")
	menu.click(at + Vector2(290, 212))
	if menu.settings["wealth"] != 25000000:
		failed.append("wealth step")
	menu.click(at + Vector2(185, 212))
	# Level 0..4 and the year by decades within 1540..1640.
	for step in 6:
		menu.click(at + Vector2(185, 268))
	if menu.settings["level"] != 4:
		failed.append("level %d" % menu.settings["level"])
	menu.click(at + Vector2(290, 268))
	if menu.settings["year"] != 1550:
		failed.append("year")
	menu.click(at + Vector2(290, 280))
	menu.click(at + Vector2(290, 280))
	if menu.settings["year"] != 1540:
		failed.append("year floor")
	# World rule needs a second country.
	for row in [82, 118, 153]:
		menu.click(at + Vector2(185, row + 5))
	menu.click(at + menu.OK_AT.get_center())
	if not menu.board_open or menu.message == "":
		failed.append("alone under world rule")
	menu.click(at + Vector2(185, 102))
	# The map turns over.
	menu.click(at + menu.MAP_AT.position + Vector2(100, 40))
	if menu.settings["map"] != 1:
		failed.append("map")
	menu.click(at + menu.OK_AT.get_center())
	if made[0].is_empty() or menu.board_open:
		failed.append("no game made")
	menu.click(Vector2(100, 228))
	if not started[0] or menu.visible:
		failed.append("start plank")

	# The world takes the settings. France plays, Spain and Portugal do not.
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	world.reports.append({"title": "old"})
	world.game_over = true
	var settings: Dictionary = made[0]
	settings["goal"] = Balance.GOAL_PORTS
	settings["ports"] = 12
	settings["year"] = 1600
	settings["seed"] = 1540
	world.new_game(charts[1], settings)
	if world.difficulty != 4 or world.goal != Balance.GOAL_PORTS or world.goal_ports != 12 or world.year != 1600 or world.chart_name != str(charts[1]["name"]):
		failed.append("settings %d %d %d %d" % [world.difficulty, world.goal, world.goal_ports, world.year])
	if world.game_over or not world.reports.is_empty():
		failed.append("old game left")
	if not world.nations.has("france") or world.nations.has("spain") or world.nations.has("portugal") or world.ports_held("spain") != 0:
		failed.append("players %s" % [world.nations.keys()])
	if Balance.rank_step(2000000, 3, 50, 0, 0, 4) <= Balance.rank_step(2000000, 3, 50):
		failed.append("level does not raise the score")
	# Level 0 knows every port from the start (0x1bb3f); level 1 only the home port.
	var level_game := World.new()
	level_game.new_game(charts[0], {"seed": 1540, "level": 0})
	if level_game.discovered.size() != level_game.ports.size() or (level_game.nations["spain"]["known"] as Array).size() != level_game.ports.size():
		failed.append("level 0 hides ports: %d of %d" % [level_game.discovered.size(), level_game.ports.size()])
	var trade_port: Dictionary = level_game.ports[0]
	var good: String = str((trade_port.get("produces", []) as Array)[0])
	var plain: int = level_game.unit_buy_price(trade_port, good, "spain")
	var orders_seed: int = level_game.missions.rng.seed
	level_game.new_game(charts[0], {"seed": 1540, "level": 1})
	# Each game draws its orders from its own generator, not the campaign's fixed seed.
	var other_game := World.new()
	other_game.new_game(charts[0], {"seed": 1541, "level": 1})
	if other_game.missions.rng.seed == level_game.missions.rng.seed or level_game.missions.rng.seed != orders_seed:
		failed.append("the orders' seed does not follow the game's")
	if level_game.discovered.size() != 1:
		failed.append("level 1 knows %d ports" % level_game.discovered.size())
	# 0x1933d0 and 0x1933a8: a computer's edge and yards by level; the human's stay.
	level_game.difficulty = 4
	if level_game._trade_edge("spain", 6400) != -500 or level_game._trade_edge("player", 6400) != 0:
		failed.append("trade edge %d" % level_game._trade_edge("spain", 6400))
	level_game.goal = Balance.GOAL_WEALTH
	level_game.difficulty = 0
	if level_game._trade_edge("spain", 6400) != 400:
		failed.append("goal 2 edge at level 0")
	if Balance.yard_level_work("spain", 4) != 9 or Balance.yard_level_work("player", 4) != 5 or Balance.yard_level_work("neutral", 4) != 5:
		failed.append("yard work by level")
	if plain <= 0:
		failed.append("no price to test")
	# The remake's own line on a newer version is there only when there is one, opens its board, and fits beside
	# the version in every language. (The board itself: tests/game_update.gd.)
	menu.open(charts, false)
	menu.click(menu.NEWER_AT.get_center())
	if menu.update.visible:
		failed.append("a newer version out of nothing")
	NewerVersion.version = "0.88.88"
	menu.click(menu.NEWER_AT.get_center())
	if not menu.update.visible or menu.update.in_game:
		failed.append("the newer version's board does not open")
	menu.click(UpdateBoard.NO.get_center())
	if menu.update.visible:
		failed.append("the newer version's board stays")
	var spoken := GameText.language
	for language in GameText.there():
		GameText.set_language(language)
		menu.open(charts, false)
		var face: GFont.Face = menu._plank_face
		for line: Array in [[GameText.ui("Version %s") % "0.88.88", menu.VERSION_AT], [GameText.ui("Version %s is out") % "0.88.88", menu.NEWER_AT]]:
			if face.font.get_string_size(line[0], HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x > (line[1] as Rect2).size.x:
				failed.append("\"%s\" is too wide" % line[0])
	GameText.set_language(spoken)
	NewerVersion.version = ""
	print("START MENU " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

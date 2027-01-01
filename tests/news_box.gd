extends SceneTree

## Every film the sim names exists, and the boards go where FUN_0009c910 and the box functions
## put them.
func _initialize() -> void:
	# A Theora film's player wants a tree.
	await process_frame
	var failed := []
	var regex := RegEx.create_from_string("\"(escr[abcd][0-9]{2}[a-e%]?s?)\"")
	var named := {}
	for path in ["res://src/sim/world.gd", "res://src/sim/fleet_ai.gd", "res://src/sim/production_ai.gd"]:
		for found in regex.search_all(FileAccess.get_file_as_string(path)):
			named[found.get_string(1)] = true
	for name in named.keys():
		var films: Array = []
		if str(name).contains("%"):
			for letter in "abcde":
				films.append(str(name).replace("%s", letter))
		else:
			films.append(name)
		for film in films:
			if not FileAccess.file_exists(FilmStrip.path_for(film)):
				failed.append("no film %s" % film)
	if named.size() < 20:
		failed.append("only %d films named" % named.size())
	for number in range(1, 8):
		var strip := FilmStrip.new()
		if not strip.open("rank%d" % number) or strip.width != 640 or strip.frames < 20:
			failed.append("rank %d" % number)
		for kind in 7:
			if not FileAccess.file_exists(FilmStrip.path_for("escrc0%d" % (kind + 1))):
				failed.append("harbor film %d" % kind)
	if NewsBox.board_spot("escrb02", Vector2(100, 100)) != Vector2(326, 130):
		failed.append("large board goes across")
	if NewsBox.board_spot("escrb02", Vector2(500, 100)) != Vector2(4, 130):
		failed.append("large board on the left")
	if NewsBox.board_spot("escrd05", Vector2(100, 100)) != Vector2(48, 278):
		failed.append("small board low")
	if NewsBox.board_spot("escrd05", Vector2(500, 300)) != Vector2(402, 70):
		failed.append("small board high")
	for film in ["hwatera", "hwaterb", "hwaterc", "hyarda", "hyardb", "hyardc", "manim1", "globe", "brigg", "korvette", "fregatte", "fleute", "galeone", "hfanim1", "hfanim7"]:
		var strip := FilmStrip.new()
		if not strip.open(film) or strip.image(strip.frames - 1) == null:
			failed.append("film %s" % film)
	var clear := FilmStrip.new()
	clear.open("hyarda")
	if not clear.image(0).detect_alpha():
		failed.append("the yard film has no clear parts")
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 0})
	world.reports.clear()
	world.fleet_news({"name": "F", "anchor": Vector2(30, 40)}, "x", "escrd13")
	var report: Dictionary = world.reports[0]
	if report.get("film") != "escrd13" or report.get("at") != Vector2(30, 40):
		failed.append("fleet news %s" % str(report))
	if world.town_kind(world.ports[0]) != int(world.ports[0]["town"]) / 10:
		failed.append("town kind")
	world.reports.clear()
	world.treaty_news("T", "B", "good", "france")
	if world.reports[0].get("board") != "treaty" or world.reports[0].get("flag_owner") != "france":
		failed.append("treaty board")
	var box := NewsBox.new()
	root.add_child(box)
	box.open(world.reports[0])
	if box._board == null or box._strip != null or box._flags.size() != 1:
		failed.append("treaty board opens")
	box.open({"title": "T", "body": "B", "film": "extro1"})
	if box._board != null or box._strip == null:
		failed.append("end board")
	# The ends fill the screen as the promotions do (FUN_000c73b0), wherever the chart's place is.
	for film in ["extro1", "rank1"]:
		for at in [Vector2(-1, -1), Vector2(400, 300)]:
			box.open({"title": "T", "body": "B", "film": film, "at": at})
			if Rect2(box._film_at, Vector2(box._strip.width, box._strip.height)) != Rect2(0, 0, 640, 480):
				failed.append("%s at %s" % [film, box._film_at])
			if box._flags.map(func(flag: Array) -> Vector2: return flag[1]) != [Vector2(20, 22), Vector2(572, 22)]:
				failed.append("%s flags %s" % [film, str(box._flags)])
	box.open({"title": "T", "body": "B", "film": "extro1", "flag_owner": "france"})
	if box._flags.any(func(flag: Array) -> bool: return flag[0] != "france"):
		failed.append("the fallen nation's flag")
	box.open({"title": "T", "body": "B", "film": "escrd02", "at": Vector2(1, 1), "flags": ["france", "pirates"]})
	if box._flags.size() != 2:
		failed.append("sighting flags")
	var sheet := ShipSheet.new()
	root.add_child(sheet)
	sheet.open(world, "frigate")
	if not sheet.visible or sheet._strip == null or not sheet._figures.text.begins_with("20-"):
		failed.append("ship sheet")
	for hull in world.ships.keys():
		if not ShipSheet.TEXTS.has(hull) and hull in ShipSheet.FILMS:
			failed.append("no text for %s" % hull)
	print("NEWS BOX OK" if failed.is_empty() else "NEWS BOX FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

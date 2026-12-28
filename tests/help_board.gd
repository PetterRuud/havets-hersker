extends SceneTree

## The original's help on F1 (issue #94): the pages read from the copy, their layout, the reader's keys and
## search, and the page each screen opens (ONLINE.INI's names, 1.3 0x70140's callers). After them the remake's
## own (issue #88): the introduction, the advice and the two charts.

## Places the original's own pages lead to that are named nowhere; they open at the page's top there too.
const DEAD_ENDS := 3
## Pictures with no word in them, the same in both languages.
const WORDLESS := ["canon", "mann", "munition", "proviant", "windrose", "worldmap", "ruler", "rulertop"]

var failed := []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _frames(count := 2) -> void:
	for _i in count:
		await process_frame


func _key(key: Key, shift := false) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.physical_keycode = key
		event.shift_pressed = shift
		event.pressed = pressed
		Input.parse_input_event(event)
	await _frames()


func _click(board: HelpBoard, at: Vector2, button := MOUSE_BUTTON_LEFT) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = button
		event.position = root.get_final_transform() * board.get_global_transform_with_canvas() * at
		event.pressed = pressed
		Input.parse_input_event(event)
	await _frames()


func _symbol(board: HelpBoard, symbol: int) -> void:
	await _click(board, HelpBoard._symbol_place(symbol) + HelpBoard.SYMBOL * 0.5)


func _initialize() -> void:
	GameText.language = "no"
	_pages()
	_new_pictures()
	_english()
	for language in GameText.there():
		GameText.language = language
		_charts(language)
	GameText.language = "no"
	await _board()
	await _introduction()
	await _places()
	for error in failed:
		printerr("help_board: ", error)
	print("help_board: %s" % ("ok" if failed.is_empty() else "%d failed" % failed.size()))
	quit(0 if failed.is_empty() else 1)


func _pages() -> void:
	var book := HelpBoard.book()
	var pages: Dictionary = book["pages"]
	var count := 42 + _own_pages().size()
	_check(pages.size() == count and (book["order"] as Array).size() == count, "%d pages, %d in order" % [pages.size(), (book["order"] as Array).size()])
	for name in ["hdm000", "hdm002", "hdm003"]:
		_check(str(pages[name]).contains("<a %s>" % HelpBoard.FOLLOWED), "%s does not lead to the introduction" % name)
	for name: String in book["order"]:
		_check(pages.has(name), "%s of the order is no page" % name)
	var laid := {}
	for name: String in pages:
		laid[name] = HelpPage.new(pages[name], HelpBoard.WINDOW.size.x)
	var dead := 0
	for name: String in pages:
		var page: HelpPage = laid[name]
		_check(page.height > 40.0, "%s is empty" % name)
		for item in page.items:
			var at: Rect2 = item["at"]
			_check(at.position.x >= 0.0 and at.end.x <= HelpBoard.WINDOW.size.x, "%s: %s is outside" % [name, item])
			if item["kind"] == HelpPage.PICTURE:
				_check(HelpPage.picture(item["name"]) != null, "%s: no picture %s" % [name, item["name"]])
			_check(not str(item.get("text", "")).contains("<"), "%s: a mark is left in %s" % [name, item])
		for link in page.links:
			var to := link.get_slice("#", 0) if link.get_slice("#", 0) != "" else name
			_check(pages.has(to), "%s leads to %s" % [name, link])
			if "#" in link and pages.has(to) and not (laid[to] as HelpPage).names.has(link.get_slice("#", 1)):
				dead += 1
		_check(not str(pages[name]).contains("\r"), "%s has the file's line ends" % name)
	_check(dead == DEAD_ENDS, "%d links to places that are not named" % dead)
	for place: String in book["places"]:
		_check(pages.has(str(book["places"][place]).get_slice("#", 0)), "%s has no page" % place)
	# Words one space apart, where a link breaks the line too.
	for item in (laid["hdm025"] as HelpPage).items:
		_check(item["kind"] != HelpPage.WORDS or not str(item["text"]).contains("  "), "two spaces in %s" % item)


func _own_pages() -> Array:
	return JSON.parse_string(FileAccess.get_file_as_string(HelpBoard.OWN))["order"]


## The remake's English pages: each of the original's, with its links, its places and its pictures in it.
func _english() -> void:
	var ours: Dictionary = HelpBoard.book()["pages"]
	GameText.language = "en"
	var pages: Dictionary = HelpBoard.book()["pages"]
	var written: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(HelpBoard.ENGLISH))["pages"]
	_check(written.size() + _own_pages().size() == ours.size() and written.has_all(ours.keys().filter(func(name: String) -> bool: return name not in _own_pages())), "%d English pages of %d" % [written.size(), ours.size()])
	var norsk := RegEx.create_from_string("(?i)[æøå]|\\b(og|ikke|som|eller|flåten|havnen|du|av)\\b")
	for name: String in ours:
		var here := HelpPage.new(ours[name], HelpBoard.WINDOW.size.x)
		var there := HelpPage.new(pages[name], HelpBoard.WINDOW.size.x)
		for pair: Array in [["links", Array(here.links), Array(there.links)], ["places", here.names.keys(), there.names.keys()],
				["pictures", _pictures(here), _pictures(there)]]:
			(pair[1] as Array).sort()
			(pair[2] as Array).sort()
			_check(pair[1] == pair[2], "%s in English has the %s %s, not %s" % [name, pair[0], pair[2], pair[1]])
		for item in there.items:
			var at: Rect2 = item["at"]
			_check(at.position.x >= 0.0 and at.end.x <= HelpBoard.WINDOW.size.x, "%s in English: %s is outside" % [name, item])
			var found := norsk.search(str(item.get("text", "")))
			_check(found == null, "%s in English says %s" % [name, item.get("text", "")])
	GameText.language = "no"


func _pictures(page: HelpPage) -> Array:
	return page.items.filter(func(item: Dictionary) -> bool: return item["kind"] == HelpPage.PICTURE).map(func(item: Dictionary) -> String: return item["name"])


## In "Grafikk: ny" no picture is the original's: an icon is of the game's own sheet and as large as the
## original's, a screen is a shot in the language that is read.
func _new_pictures() -> void:
	var was := GraphicsOptions.scenes
	var named := {}
	for text: String in HelpBoard.book()["pages"].values():
		for name: String in _pictures(HelpPage.new(text, HelpBoard.WINDOW.size.x)):
			named[name] = true
	_check(named.size() > 70, "%d pictures" % named.size())
	for language in GameText.there():
		GameText.language = language
		for name: String in named:
			GraphicsOptions.scenes = false
			var old := HelpPage.picture(name)
			GraphicsOptions.scenes = true
			var new := HelpPage.picture(name)
			var sheet: Texture2D = (new as AtlasTexture).atlas if new is AtlasTexture else new
			var path := str(sheet.get_meta(Style.ART_PATH, ""))
			_check(Style.redrawn(path), "%s is the original's in ny" % name)
			if new is AtlasTexture:
				_check(new.get_size() == old.get_size(), "%s is %s, not %s" % [name, new.get_size(), old.get_size()])
			else:
				_check(absf(new.get_width() - old.get_width()) < 0.13 * old.get_width(), "%s is %d wide, not %d" % [name, new.get_width(), old.get_width()])
				_check(path.ends_with("_%s.png" % language) == (language != "no" and name not in WORDLESS), "%s in %s is %s" % [name, language, path])
	GameText.language = "no"
	GraphicsOptions.scenes = was


## Every port has its flag and its name on the chart, and no name lies on another or on a flag.
func _charts(language: String) -> void:
	for id: String in ["world11", "world01"]:
		var page := HelpPage.new("<chart %s>" % id, HelpBoard.WINDOW.size.x)
		var chart: Dictionary = page.items[0]
		var sheet: Rect2 = chart["at"]
		var names := page.items.slice(1)
		_check(chart["kind"] == HelpPage.CHART and (chart["spots"] as Array).size() == (HelpChart.of(id)["ports"] as Array).size() and names.size() == (chart["spots"] as Array).size(), "%s has %d names" % [id, names.size()])
		for index in names.size():
			var at: Rect2 = names[index]["at"]
			var said := "%s, %s in %s" % [id, names[index]["text"], language]
			_check(sheet.encloses(at), "%s: is over the edge" % said)
			for other in names.slice(index + 1):
				_check(at.intersection(other["at"]).get_area() < 1.0, "%s: lies on %s" % [said, other["text"]])
			for spot: Array in chart["spots"]:
				_check(at.intersection(HelpChart.flag(sheet.position + (spot[0] as Vector2))).get_area() < 1.0, "%s: lies on a flag" % said)
		var goods := HelpPage.new(HelpChart.goods(id), HelpBoard.WINDOW.size.x)
		_check(_pictures(goods).size() == 15, "%s has %d goods" % [id, _pictures(goods).size()])
	var trade := _pictures(HelpPage.new(HelpChart.trade("world11"), HelpBoard.WINDOW.size.x))
	_check(trade.size() == 26 * 4, "%d goods beside the ports" % trade.size())


## The introduction is read with the game beside it: the help opens where it was left there.
func _introduction() -> void:
	var board := HelpBoard.new()
	root.add_child(board)
	board.open("Introduction")
	_check(board.page_name == HelpBoard.FOLLOWED and board.scroll == 0.0, "the introduction is %s at %s" % [board.page_name, board.scroll])
	board._move(500.0)
	board.close()
	board.open("Hafentafel")
	_check(board.page_name == HelpBoard.FOLLOWED and board.scroll == 500.0, "back at %s, %s" % [board.page_name, board.scroll])
	await _key(KEY_F1)
	_check(board.page_name == HelpBoard.FIRST, "F1 still goes to the first page")
	board.close()
	board.open("Hafentafel")
	_check(board.page_name == HelpBoard.page_of("Hafentafel"), "left elsewhere, the help is the place's own again, not %s" % board.page_name)
	board.close()
	board.free()


func _board() -> void:
	var board := HelpBoard.new()
	root.add_child(board)
	await _frames()
	board.open("Hafentafel")
	await _frames()
	_check(board.visible and paused, "the help is up and the game waits")
	_check(board.page_name == HelpBoard.page_of("Hafentafel").get_slice("#", 0), "Hafentafel opened %s" % board.page_name)
	await _key(KEY_F1)
	_check(board.page_name == HelpBoard.FIRST and board._back.is_empty(), "F1 goes to the first page")
	# A link by the mouse, back by the right button.
	var first := board.page.link_place(0)
	var to := board.page.links[0].get_slice("#", 0)
	await _click(board, HelpBoard.WINDOW.position + first.get_center() - Vector2(0, board.scroll))
	_check(board.page_name == to, "the first link opened %s, not %s" % [board.page_name, to])
	await _click(board, Vector2(300, 200), MOUSE_BUTTON_RIGHT)
	_check(board.page_name == HelpBoard.FIRST, "the right button goes back")
	# Tab and Return.
	await _key(KEY_TAB)
	await _key(KEY_TAB)
	_check(board.link == 1, "Tab is on link %d" % board.link)
	await _key(KEY_ENTER)
	_check(board.page_name == board_link(1), "Return opened %s" % board.page_name)
	await _key(KEY_BACKSPACE)
	_check(board.page_name == HelpBoard.FIRST, "Backspace goes back")
	# The chapters stand apart from the pages in a row.
	_check(board._beside(1) == "" and board._beside(-1) == "", "the first page has none beside it")
	board.go("hdm012")
	await _key(KEY_RIGHT)
	var order: Array = HelpBoard.book()["order"]
	_check(order.find(board.page_name) == order.find("hdm012") + 1, "the arrow opened %s" % board.page_name)
	await _symbol(board, HelpBoard.BEFORE)
	_check(board.page_name == "hdm012", "the symbol opened %s" % board.page_name)
	# Down the page and no further.
	board.go("hdm043")
	await _key(KEY_PAGEDOWN)
	_check(board.scroll == HelpBoard.LEAF, "a leaf is %s" % board.scroll)
	for _i in 12:
		await _key(KEY_PAGEDOWN)
	_check(board.scroll == board._lowest() and not board._live(HelpBoard.DOWN), "the end is %s, not %s" % [board.scroll, board._lowest()])
	await _search(board)
	await _symbol(board, HelpBoard.EXIT)
	_check(not board.visible and not paused, "the door closes the help and the game goes on")
	board.free()


func board_link(which: int) -> String:
	return HelpPage.new(HelpBoard.book()["pages"][HelpBoard.FIRST], HelpBoard.WINDOW.size.x).links[which].get_slice("#", 0)


func _search(board: HelpBoard) -> void:
	await _key(KEY_F1)
	_check(not board._live(HelpBoard.GO_ON), "nothing to go on with before a search")
	await _key(KEY_F3)
	_check(board._box.visible and board._field.has_focus(), "F3 asks for the words")
	# The arrows and F1 are the field's while it is up.
	await _key(KEY_F1)
	_check(board._box.visible, "the box is still up")
	board._field.text = "KRAKEN-XYZ"
	board._field.text_submitted.emit(board._field.text)
	await _frames()
	_check(board._box.visible and board._said.text == GameText.text("ONLINE", "nothing found"), "says %s" % board._said.text)
	await _key(KEY_ENTER)
	_check(not board._box.visible, "a key takes the board away")
	await _key(KEY_F3)
	board._field.text = "festning"
	board._field.text_submitted.emit(board._field.text)
	await _frames()
	var seen := {}
	for step in 400:
		if board.hit.is_empty():
			break
		var said := ""
		for piece: Dictionary in board.hit:
			said += str(board.page.items[piece["item"]]["text"]).substr(piece["from"], piece["length"])
		if said.to_lower() != "festning":
			_check(false, "lit %s" % said)
			break
		var spot := "%s %d" % [board.page_name, board._hit_at]
		_check(not seen.has(spot), "%s is found twice" % spot)
		seen[spot] = true
		var at: Rect2 = board.page.items[board.hit[0]["item"]]["at"]
		_check(at.position.y >= board.scroll and at.end.y <= board.scroll + HelpBoard.WINDOW.size.y, "%s is not on the screen" % spot)
		board._press(HelpBoard.GO_ON)
	_check(seen.size() > 40 and board._said.text == GameText.text("ONLINE", "End of all files"), "%d places, then %s" % [seen.size(), board._said.text])
	await _key(KEY_ESCAPE)
	_check(board.visible and not board._box.visible, "Escape takes the board, not the help")


func _places() -> void:
	var game: Node = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await _frames(3)
	var opens := func(place: String) -> void:
		_check(game.help_place() == place, "%s, not %s" % [game.help_place(), place])
		_check(HelpBoard.page_of(place) != "", "%s has no page" % place)
	if game._start_menu.film.visible:
		_check(game.help_place() == "", "no help over the film")
		game._start_menu.film.visible = false
	opens.call("Startmenue")
	game._start_menu.board_open = true
	opens.call("NeuesSpiel")
	game._start_menu.board_open = false
	game._start_menu.disk_mode = "load"
	opens.call("SpielLaden")
	game._start_menu.disk_mode = "save"
	opens.call("SpielSpeichern")
	game._start_menu.disk_mode = ""
	game._on_menu_new_game({"map": 0, "year": 1540, "level": 3, "seed": 1540})
	game._start_menu.visible = false
	game._on_menu_start()
	await _frames()
	game._first_help.visible = false
	opens.call("Titelleiste" if game.bar.get_global_rect().has_point(root.get_mouse_position()) else "Spieleroberflaeche")
	# F1 itself: the song goes to the menu's and comes back.
	game.jukebox.request(Jukebox.HARBOR)
	await _key(KEY_F1)
	_check(game._help != null and game._help.visible and paused, "F1 opens the help in the game")
	_check(game.jukebox.current == Jukebox.START_MENU, "the help's song is %d" % game.jukebox.current)
	# A symbol's hint by the mouse, though the game stands still.
	game.world.options["tips"] = true
	var motion := InputEventMouseMotion.new()
	motion.position = root.get_final_transform() * game._help.get_global_transform_with_canvas() * (HelpBoard._symbol_place(HelpBoard.EXIT) + HelpBoard.SYMBOL * 0.5)
	motion.relative = Vector2(4, 4)
	Input.parse_input_event(motion)
	await _frames(4)
	_check(game._help._over == HelpBoard.EXIT and game._help.tooltip_text == GameText.text("MOUSE", "OnlineExit"), "the door's hint is %s" % game._help.tooltip_text)
	_check(game._hint.visible and game._hint.text == game._help.tooltip_text, "the hint is not up")
	await _key(KEY_ESCAPE)
	_check(not game._hint.visible, "the hint goes with the help")
	_check(not game._help.visible and not paused and game.jukebox.current == Jukebox.HARBOR, "the harbor's song comes back, not %d" % game.jukebox.current)
	_check(not game._start_menu.visible, "Escape is the help's alone")
	# The controller's Back button too.
	for pressed: bool in [true, false]:
		var button := InputEventJoypadButton.new()
		button.button_index = JOY_BUTTON_BACK
		button.pressed = pressed
		Input.parse_input_event(button)
		await _frames()
	_check(game._help.visible, "the controller's Back opens the help")
	await _key(KEY_ESCAPE)
	# A widget's hint names its own page.
	game._hint_line = GameText.text("MOUSE", "Ankern")
	game._hint.visible = true
	opens.call("Ankern")
	game._hint.visible = false
	# The chart's boards.
	game._show_port_info(game.current_port_id)
	opens.call("Hafentafel")
	game._close_chart_boards()
	game._show_harbor(game.current_port_id)
	opens.call("Hafenoberflaeche")
	game._on_buy_ship("brig", true)
	game.harbor.selected_fleet = str(game.world.fleets[0]["id"])
	game.harbor.selected_ship = -1
	opens.call("Flottenpanel")
	game.harbor.selected_ship = 0
	opens.call("Schiffspanel")
	game.harbor.selected_ship = -1
	game.harbor.selected_fleet = ""
	game.harbor.fort_open = true
	opens.call("Festungsbesatzung")
	game.harbor.fort_open = false
	game._open_modal()
	game._show_yard()
	opens.call("Werftpanel")
	game._market.show_buy_ship(game.world, "brig", game.current_port_id)
	opens.call("SchiffKaufen")
	game._market.show_market(game.world, game.current_port_id, "")
	opens.call("Kontor")
	game._show_transfer(str(game.world.fleets[0]["id"]))
	opens.call("Transfer")
	game._close_modal()
	game._show_info("goal", "")
	opens.call("Infoscreen")
	game._close_modal()
	game._show_plots()
	opens.call("Makler")
	game._show_chart()
	game._show_fleet_card()
	opens.call("Flottentafel")
	game._close_chart_boards()
	game._missions.visible = true
	opens.call("Mission")
	game._missions.visible = false
	game._sea_battle.visible = true
	opens.call("Gefecht")
	game._sea_battle.visible = false
	await _frames()
	_check(not paused, "nothing is left stopped")
	game.free()

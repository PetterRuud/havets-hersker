extends SceneTree

# The Innstillinger board (src/view/ui/settings_board.gd): three tabs of rows on the sound board's panel. Each
# row of the remake's two turns on its arrows and its name, a tab keeps what another holds, the cross puts every
# row back, the tick keeps them all in setup.ini, every name ends before its widest value begins in each
# language, and the two battle rows give the original's start speed and dots. The sound's tab is
# tests/sound_options.gd's.
## The widest Norwegian hint measures 395 in font 5 (the right click's, seen whole on the menu); no
## hint in any language may be wider than 400.
const HINT_WIDE := 400.0
## Every default: Norwegian, the right click's stop box, the dashed route, the original's battle speed (since
## 2026-12-19), the look for a newer version, classic, a window, no status line and the smooth battle (issue #33).
const DEFAULTS := {"language": 0, "right_click": 1, "battle_route": 1, "battle_speed": 0, "new_versions": 1,
	"graphics": 0, "full_screen": 0, "status_line": 0, "battle_motion": 1}

var _failed := []


func _initialize() -> void:
	# The tick saves, and must not reach the player's own setup.ini or the other tests'.
	var paths := [SoundOptions.path, StatusLine.path, RemakeOptions.path]
	var scratch := UserFiles.at("settings_board_setup.ini")
	DirAccess.remove_absolute(scratch)
	SoundOptions.path = scratch
	StatusLine.path = scratch
	RemakeOptions.path = scratch
	var board: Control = preload("res://src/view/ui/settings_board.gd").new()
	root.add_child(board)
	await process_frame
	for row: String in DEFAULTS:
		_check(board.value(row) == DEFAULTS[row], "%s begins at %s" % [row, board.value(row)])

	board.open()
	_check(board.tab == "game", "it opens at %s" % board.tab)
	for index in board.TABS.size():
		board.click(board._tab_rect(index).get_center())
		_check(board.tab == board.TABS[index], "tab %d opened %s" % [index, board.tab])
		_check(ResourceLoader.exists(board.PANEL % board.tab), "%s has no panel" % board.tab)
	for tab: String in ["game", "screen"]:
		board.show_tab(tab)
		for row: String in board.rows():
			var count: int = board.values(row)
			_check(count == (GameText.there().size() if row == "language" else 2), "%s has %d values" % [row, count])
			# Without a screen the window has no other mode.
			if row == "full_screen" and DisplayServer.get_name() == "headless":
				continue
			board.click(_at(board, row, Vector2(board.ARROW_X + 5, 2)))
			_check(board.value(row) == posmod(DEFAULTS[row] + 1, count), "%s's up arrow did not turn it" % row)
			for turn in count - 1:
				board.click(_at(board, row, Vector2(board.LABEL_X + 10, 8)))
			_check(board.value(row) == DEFAULTS[row], "%s's name did not turn it round" % row)
			board.click(_at(board, row, Vector2(board.ARROW_X + 5, 13)))
			_check(board.value(row) == posmod(DEFAULTS[row] - 1, count), "%s's down arrow did not turn it back" % row)
	board.show_tab("sound")
	board.click(_at(board, "effects", Vector2(board.ARROW_X + 5, 13)))
	_check(SoundOptions.values["effects"] == 75, "the effects are at %s" % SoundOptions.values["effects"])
	board.click(board.CROSS.get_center())
	_check(not board.visible, "the cross left the board open")
	for row: String in DEFAULTS:
		_check(board.value(row) == DEFAULTS[row], "the cross did not put %s back" % row)
	_check(SoundOptions.values["effects"] == 80, "the cross did not put the effects back")
	_check(not FileAccess.file_exists(scratch), "the cross saved")

	# The tick keeps every tab, whichever is open: the remake's ways turned, English, and a sound.
	board.open()
	_check(board.tab == "sound", "it did not open at the tab it was left at")
	board.click(_at(board, "ticks", Vector2(board.ARROW_X + 5, 2)))
	board.show_tab("screen")
	board.click(_at(board, "battle_motion", Vector2(board.LABEL_X + 10, 8)))
	board.show_tab("game")
	for row: String in ["right_click", "battle_route", "battle_speed", "new_versions"]:
		board.click(_at(board, row, Vector2(board.LABEL_X + 10, 8)))
	# English is the last, the one before the first.
	board.click(_at(board, "language", Vector2(board.ARROW_X + 5, 13)))
	_check(GameText.language == "en", "the language row gave %s" % GameText.language)
	board.click(board.TICK.get_center())
	var file := ConfigFile.new()
	_check(file.load(scratch) == OK, "the tick saved nothing")
	for kept: Array in [["REMAKE", "route_right_click", false], ["REMAKE", "battle_dashes", false], ["REMAKE", "battle_calm", true],
			["REMAKE", "battle_smooth", false], ["REMAKE", "look_for_new", false], ["REMAKE", "status_line", false], ["REMAKE", "language", "en"],
			["GRAPHICS", "scenes", false], ["SOUND", "ticks", false], ["SOUND", "effects", 80]]:
		_check(file.has_section_key(kept[0], kept[1]) and file.get_value(kept[0], kept[1]) == kept[2], "the tick kept %s as %s" % [kept[1], file.get_value(kept[0], kept[1], "nothing")])
	GameText.set_language("no")

	# The battle rows: the original's start at 9, and a dot every 8 pixels carried round corners.
	var battle_view: GDScript = preload("res://src/view/battle/sea_battle.gd")
	RemakeOptions.battle_calm = false
	_check(battle_view.start_speed() == 9, "Fart i slag: vanlig starts at %d" % battle_view.start_speed())
	RemakeOptions.battle_calm = true
	_check(battle_view.start_speed() == 8, "Fart i slag: rolig starts at %d" % battle_view.start_speed())
	var dots: PackedVector2Array = battle_view.route_dots(PackedVector2Array([Vector2(0, 0), Vector2(20, 0), Vector2(20, 10)]))
	_check(dots == PackedVector2Array([Vector2(0, 0), Vector2(8, 0), Vector2(16, 0), Vector2(20, 4)]), "the dots stand at %s" % [dots])

	# In each language every name ends before the widest of its values begins, each value fits its box, the hint stays
	# within the hint's width and names the original, and the on and off are the game's own [An] and [Aus]. The
	# board's words are English keys, the others' through ui_<language>.json.
	GameText.start()
	board.open()
	var face := GFont.face_for(14)
	var hint_face := GFont.numbered(5)
	var width := func(of: GFont.Face, text: String) -> float: return of.font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, of.px).x
	for language in GameText.there():
		GameText.set_language(language)
		for tab: String in board.TABS:
			board.show_tab(tab)
			_check(width.call(face, GameText.ui(board.TAB_NAMES[tab])) <= board.TAB_AT.size.x - 8.0, "%s: the tab %s is too wide" % [language, tab])
			for row: String in board.rows():
				var name: String = board.name_of(row)
				var words: Array = [board.word(row, 100)] if SoundOptions.BUSES.has(row) else range(board.values(row)).map(func(of: int) -> String: return board.word(row, of))
				for word: String in words:
					_check(width.call(face, word) <= board.VALUE.size.x - 2.0, "%s: %s's value %s is cut by its box" % [language, row, word])
					_check(board.LABEL_X + width.call(face, name) + 4.0 <= board.VALUE.end.x - 2.0 - width.call(face, word), "%s: the name %s runs into %s" % [language, name, word])
				_check(words.size() < 2 or (words[0] != words[1] and words[1] != ""), "%s: %s's values" % [language, row])
				var hint: String = board._hint(_at(board, row, Vector2(board.LABEL_X + 10, 8)))
				_check(hint != "" and width.call(hint_face, hint) <= HINT_WIDE, "%s: %s's hint: %s" % [language, row, hint])
				if row in ["graphics", "status_line", "right_click", "battle_route", "battle_speed", "battle_motion"]:
					_check(hint.contains("riginal") or hint.contains("lkuperäi"), "%s: %s's hint names no original" % [language, row])
		# The line to another copy ends before the tick.
		_check(width.call(face, GameText.ui(board.COPY)) <= board.COPY_AT.size.x, "%s: %s runs into the tick" % [language, GameText.ui(board.COPY)])
		if language == "no":
			_check([board.word("status_line", 1), board.word("status_line", 0), board.name_of("graphics"), board.name_of("speech")] == ["på", "av", "Grafikk", "Tale"], "the Norwegian board's words")
		if language == "en":
			_check([board.word("status_line", 1), board.name_of("graphics"), board.name_of("speech")] == ["on", "Graphics", "Speech"], "the English board's words")
	GameText.set_language("no")
	board.click(board.CROSS.get_center())

	for row: String in DEFAULTS:
		board.set_value(row, DEFAULTS[row])
	board.set_value("ticks", true)
	SoundOptions.path = paths[0]
	StatusLine.path = paths[1]
	RemakeOptions.path = paths[2]
	DirAccess.remove_absolute(scratch)
	if _failed.is_empty():
		print("PASS settings board")
		quit(0)
	else:
		for line in _failed:
			print("FAIL ", line)
		quit(1)


## A place on a row of the open tab, `from` its line's top.
func _at(board: Control, row: String, from: Vector2) -> Vector2:
	return Vector2(from.x, board.ROW_Y + board.ROW_STEP * board.rows().find(row) + from.y)


func _check(holds: bool, what: String) -> void:
	if not holds:
		_failed.append(what)

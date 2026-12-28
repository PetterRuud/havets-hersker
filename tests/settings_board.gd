extends SceneTree

# The remake's own Innstillinger board (src/view/ui/settings_board.gd): six rows of two values and the
# languages there are, on the sound board's panel, two planks taller. Each row turns on its arrows and its
# name, the cross puts every row back, the tick keeps them all in setup.ini, every name ends before its
# widest value begins in each language, and the two battle rows give the original's start speed and dots.
## The widest Norwegian hint measures 395 in font 5 (the first row's, seen whole on the menu); no
## hint in either language may be wider than 400.
const HINT_WIDE := 400.0


func _initialize() -> void:
	var failed := []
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
	var rows: int = board.ROWS.size()
	var was := []
	for row in rows:
		was.append(board.value(row))
	# Every default: classic, no status line, the right click's stop box, the dashed route, the
	# original's battle speed (since 2026-12-19), the smooth battle (issue #33) and Norwegian.
	if was != [0, 0, 1, 1, 0, 1, 0]:
		failed.append("the defaults are %s" % [was])

	board.open()
	for row in rows:
		var y: float = board.ROW_Y + board.ROW_STEP * row
		var count: int = board.values(row)
		if count != (GameText.there().size() if row == board.LANGUAGE_ROW else 2):
			failed.append("row %d has %d values" % [row, count])
		board.click(Vector2(board.ARROW_X + 5, y + 2))
		if board.value(row) != posmod(was[row] + 1, count):
			failed.append("row %d's up arrow did not turn it" % row)
		for turn in count - 1:
			board.click(Vector2(board.LABEL_X + 10, y + 8))
		if board.value(row) != was[row]:
			failed.append("row %d's name did not turn it round" % row)
		board.click(Vector2(board.ARROW_X + 5, y + 13))
		if board.value(row) != posmod(was[row] - 1, count):
			failed.append("row %d's down arrow did not turn it back" % row)
	board.click(board.CROSS.get_center())
	if board.visible:
		failed.append("the cross left the board open")
	for row in rows:
		if board.value(row) != was[row]:
			failed.append("the cross did not put row %d back" % row)
	if FileAccess.file_exists(scratch):
		failed.append("the cross saved")

	# The tick keeps every row: the remake's ways turned (the battle's speed to calm, the rest to the
	# original's), and English.
	board.open()
	for row in [2, 3, 4, 5]:
		board.click(Vector2(board.LABEL_X + 10, board.ROW_Y + board.ROW_STEP * row + 8))
	# English is the last, the one before the first.
	board.click(Vector2(board.ARROW_X + 5, board.ROW_Y + board.ROW_STEP * board.LANGUAGE_ROW + 13))
	if GameText.language != "en":
		failed.append("the language row gave %s" % GameText.language)
	board.click(board.TICK.get_center())
	var file := ConfigFile.new()
	if file.load(scratch) != OK:
		failed.append("the tick saved nothing")
	elif bool(file.get_value("REMAKE", "route_right_click", true)) or bool(file.get_value("REMAKE", "battle_dashes", true)) or not bool(file.get_value("REMAKE", "battle_calm", false)) or bool(file.get_value("REMAKE", "battle_smooth", true)) or bool(file.get_value("REMAKE", "status_line", true)) or bool(file.get_value("GRAPHICS", "scenes", true)) or str(file.get_value("REMAKE", "language", "")) != "en":
		failed.append("the tick kept %s" % file.encode_to_text())
	GameText.set_language("no")

	# The battle rows: the original's start at 9, and a dot every 8 pixels carried round corners.
	var battle_view: GDScript = preload("res://src/view/battle/sea_battle.gd")
	RemakeOptions.battle_calm = false
	if battle_view.start_speed() != 9:
		failed.append("Fart i slag: vanlig starts at %d" % battle_view.start_speed())
	RemakeOptions.battle_calm = true
	if battle_view.start_speed() != 8:
		failed.append("Fart i slag: rolig starts at %d" % battle_view.start_speed())
	var dots: PackedVector2Array = battle_view.route_dots(PackedVector2Array([Vector2(0, 0), Vector2(20, 0), Vector2(20, 10)]))
	if dots != PackedVector2Array([Vector2(0, 0), Vector2(8, 0), Vector2(16, 0), Vector2(20, 4)]):
		failed.append("the dots stand at %s" % [dots])

	# In each language every name ends before the widest of its values begins, each value fits its box, the hint stays
	# within the hint's width and names the original, and the status line's values are the game's
	# own [Aus] and [An]. The board's words are English keys, the others' through ui_<language>.json.
	GameText.start()
	board.open()
	var face := GFont.face_for(14)
	var hint_face := GFont.numbered(5)
	var right: float = board.VALUE.position.x + board.VALUE.size.x - 2.0
	for language in GameText.there():
		GameText.set_language(language)
		for row in rows:
			var name := GameText.ui(str(board.ROWS[row][0]))
			var name_end: float = board.LABEL_X + face.font.get_string_size(name, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x
			for on in board.values(row):
				var value_wide: float = face.font.get_string_size(board.word(row, on), HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x
				var value_start: float = right - value_wide
				if value_wide > board.VALUE.size.x - 2.0:
					failed.append("%s: row %d's value %s is cut by its box" % [language, row, board.word(row, on)])
				if name_end + 4.0 > value_start:
					failed.append("%s: row %d's name %s runs into %s" % [language, row, name, board.word(row, on)])
			if board.word(row, 0) == board.word(row, 1) or board.word(row, 1) == "":
				failed.append("%s: row %d's values" % [language, row])
			var hint: String = board._hint(Vector2(board.LABEL_X + 10, board.ROW_Y + board.ROW_STEP * row + 8))
			if row > 0 and row != board.LANGUAGE_ROW and hint.find("riginal") < 0 and hint.find("lkuperäinen") < 0:
				failed.append("%s: row %d's hint names no original" % [language, row])
			if hint_face.font.get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, hint_face.px).x > HINT_WIDE:
				failed.append("%s: row %d's hint is too wide: %s" % [language, row, hint])
		# The line to another copy ends before the tick.
		if face.font.get_string_size(GameText.ui(board.COPY), HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x > board.COPY_AT.size.x:
			failed.append("%s: %s runs into the tick" % [language, GameText.ui(board.COPY)])
		if language == "no" and (board.word(1, 1) != "på" or board.word(1, 0) != "av" or GameText.ui(str(board.ROWS[0][0])) != "Grafikk"):
			failed.append("the Norwegian board reads %s, %s / %s" % [GameText.ui(str(board.ROWS[0][0])), board.word(1, 1), board.word(1, 0)])
		if language == "en" and (board.word(1, 1) != "on" or GameText.ui(str(board.ROWS[0][0])) != "Graphics"):
			failed.append("the English board reads %s, %s" % [GameText.ui(str(board.ROWS[0][0])), board.word(1, 1)])
	GameText.set_language("no")
	board.click(board.CROSS.get_center())

	for row in rows:
		board.set_value(row, was[row])
	SoundOptions.path = paths[0]
	StatusLine.path = paths[1]
	RemakeOptions.path = paths[2]
	DirAccess.remove_absolute(scratch)
	if failed.is_empty():
		print("PASS settings board")
		quit(0)
	else:
		for line in failed:
			print("FAIL ", line)
		quit(1)

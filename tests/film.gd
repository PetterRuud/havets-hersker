extends SceneTree

# The frame packs play and end, and the player's name reaches the world.
func _initialize() -> void:
	var failed := []
	var board: Control = preload("res://src/view/ui/video_board.gd").new()
	root.add_child(board)
	await process_frame
	var done := [false]
	board.finished.connect(func() -> void: done[0] = true)
	if not board.play("extro1") or board._strip.frames != 33 + 0 and board._strip.frames < 20:
		failed.append("film %d" % board._strip.frames)
	board._process(0.5)
	if board._texture == null or board._rect.size != Vector2(640, 480):
		failed.append("no frame")
	board._process(100.0)
	if not done[0] or board.visible:
		failed.append("did not end")
	board.play("extro2")
	if board._rect != Rect2(0, 56, 640, 368):
		failed.append("rect %s" % str(board._rect))
	board.stop()
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "name": "Ruud"})
	if world.captain != "Ruud":
		failed.append("name %s" % world.captain)
	var menu: Control = preload("res://src/view/ui/start_menu.gd").new()
	root.add_child(menu)
	await process_frame
	menu.open(charts, false)
	menu.click(Vector2(100, 120))
	menu.click(menu.BOARD_AT + Vector2(80, float(menu.PLAYER_NAME_Y[0]) + 10))
	if not menu.naming:
		failed.append("name row")
	var key := InputEventKey.new()
	key.keycode = KEY_BACKSPACE
	key.pressed = true
	menu._name_key(key)
	# An unnamed human's row shows the country, and editing starts from what it shows.
	if str(menu.settings["name"]).length() >= 8:
		failed.append("typed %s" % menu.settings["name"])
	# A Retina screen halves the cursor image: macOS shows it in points.
	var view: GDScript = load("res://src/view/game.gd")
	if view.cursor_scale(1.5, 2.0, 2.0) != 1.5 or view.cursor_scale(1.5, 2.0, 1.0) != 3.0 or view.cursor_scale(0.3, 1.0, 2.0) != 1.0:
		failed.append("cursor scale")
	print("FILM OK" if failed.is_empty() else "FILM FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

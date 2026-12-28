extends SceneTree

# The game played with a controller alone (issue #86): Gamepad turns it into the mouse and the keys,
# and the letters come up where a name is typed.
var failed := []


## What Gamepad asks of a split battle's second half.
class Half extends Node:
	var keys: Array = []

	func holds_keys() -> bool:
		return true

	func _input(event: InputEvent) -> void:
		if event is InputEventKey and event.pressed:
			keys.append(event.keycode)


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _frames(count := 2) -> void:
	for _i in count:
		await process_frame


func _button(button: JoyButton, pressed: bool, device := 0) -> void:
	var event := InputEventJoypadButton.new()
	event.device = device
	event.button_index = button
	event.pressed = pressed
	Input.parse_input_event(event)
	await _frames()


func _push(button: JoyButton, device := 0) -> void:
	await _button(button, true, device)
	await _button(button, false, device)


func _tilt(axis: JoyAxis, value: float, device := 0) -> void:
	var event := InputEventJoypadMotion.new()
	event.device = device
	event.axis = axis
	event.axis_value = value
	Input.parse_input_event(event)
	await _frames()


## Steers the pointer to a place by the stick alone.
func _steer(to: Vector2) -> void:
	for _i in 600:
		var off: Vector2 = to - _pad()._at
		if off.length() < 3.0:
			break
		var tilt := off.normalized() * clampf(off.length() / 200.0, 0.35, 1.0)
		for axis in 2:
			var event := InputEventJoypadMotion.new()
			event.axis = (JOY_AXIS_LEFT_X + axis) as JoyAxis
			event.axis_value = tilt[axis]
			Input.parse_input_event(event)
		await process_frame
	await _tilt(JOY_AXIS_LEFT_X, 0.0)
	await _tilt(JOY_AXIS_LEFT_Y, 0.0)
	_check(to.distance_to(_pad()._at) < 6.0, "the stick did not reach %s: %s" % [to, _pad()._at])


func _pad() -> Gamepad:
	return root.get_node("Pad")


func _on(view: Control, at: Vector2) -> Vector2:
	return view.get_global_transform_with_canvas() * at


## Types with the letters on the screen, the D-pad taking the pointer from key to key.
func _type(text: String) -> void:
	var keyboard: PadKeyboard = _pad()._keyboard
	for letter in text:
		var target := -1
		for index in keyboard._keys.size():
			if str(keyboard._keys[index]["text"]) == letter.to_upper() or (letter == " " and int(keyboard._keys[index]["key"]) == KEY_SPACE):
				target = index
		var goal: Rect2 = keyboard._keys[target]["rect"]
		for _i in 40:
			var now: int = keyboard._at(_pad()._at)
			if now == target:
				break
			var off := goal.get_center() - ((keyboard._keys[now]["rect"] as Rect2).get_center() if now >= 0 else Vector2.ZERO)
			if absf(off.y) > 1.0:
				await _push(JOY_BUTTON_DPAD_DOWN if off.y > 0.0 else JOY_BUTTON_DPAD_UP)
			else:
				await _push(JOY_BUTTON_DPAD_RIGHT if off.x > 0.0 else JOY_BUTTON_DPAD_LEFT)
		_check(keyboard._at(_pad()._at) == target, "the D-pad did not reach '%s'" % letter)
		await _push(JOY_BUTTON_A)


func _letters_up(what: String, want := true) -> void:
	await _frames()
	_check(_pad()._typing() == want, "%s: the letters are %s" % [what, "not up" if want else "up"])
	if want and _pad()._typing():
		var keyboard: PadKeyboard = _pad()._keyboard
		var board := Rect2(keyboard.position, keyboard.size * keyboard.scale)
		_check(not board.intersects(_pad().typed_rect()), "%s: the letters lie over what is typed" % what)
		_check(root.get_visible_rect().encloses(board), "%s: the letters are outside the window: %s" % [what, board])


func _initialize() -> void:
	SoundOptions.path = UserFiles.at("gamepad_setup.ini")
	DirAccess.remove_absolute(SoundOptions.path)
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await _frames(4)
	for action in InputMap.get_actions():
		for event in InputMap.action_get_events(action):
			_check(not (event is InputEventJoypadButton or event is InputEventJoypadMotion), "%s still takes the controller itself" % action)
	var menu: Control = game._start_menu
	menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)

	# --- The start menu: the stick to a plank, and A. ------------------------------------------
	var plank := func(id: String) -> Vector2:
		for button: Array in menu.BUTTONS:
			if str(button[0]) == id:
				return _on(menu, Vector2(menu.PLANK_X, float(button[2])) + menu.PLANK * 0.5)
		return Vector2.ZERO
	await _steer(plank.call("quit"))
	_check(menu._plank_over == "quit", "the plank under the pointer is not lit: %s" % menu._plank_over)
	for link: Dictionary in menu.quit_game.get_connections():
		menu.quit_game.disconnect(link["callable"])
	var quit := [false]
	menu.quit_game.connect(func() -> void: quit[0] = true)
	await _push(JOY_BUTTON_A)
	_check(quit[0], "A on the menu's last plank does not quit")
	await _steer(plank.call("new"))
	await _push(JOY_BUTTON_A)
	_check(menu.board_open, "A did not open the new game board")

	# --- A captain's name on the new game board. ------------------------------------------------
	await _letters_up("before a name", false)
	var name_at: Vector2 = menu.BOARD_AT + Vector2(menu.PLAYER_TEXT.x, float(menu.PLAYER_NAME_Y[menu._human()])) + menu.PLAYER_NAME * 0.5
	await _steer(_on(menu, name_at))
	await _push(JOY_BUTTON_A)
	await _letters_up("the new game board")
	while menu._row_name(menu.naming_row) != "" and menu.naming:
		var before: String = menu._row_name(menu.naming_row)
		await _push(JOY_BUTTON_X)
		if menu._row_name(menu.naming_row) == before or before.length() == 1:
			break
	# An empty name shows the nation's, so the typing goes on after what is stored.
	menu._set_row_name(menu.naming_row, "")
	menu.settings["name"] = "X"
	await _push(JOY_BUTTON_Y)
	_pad()._keyboard.capitals = true
	await _type("Åse b")
	_check(str(menu.settings["name"]) == "X Åse B", "the name typed is '%s'" % menu.settings["name"])
	await _push(JOY_BUTTON_START)
	_check(not menu.naming and str(menu.settings["name"]) == "X Åse B", "Start did not take the name")
	await _letters_up("the name taken", false)
	await _steer(_on(menu, menu.BOARD_AT + menu.OK_AT.get_center()))
	await _push(JOY_BUTTON_A)
	await _frames(8)
	_check(not menu.visible and game._game_running, "the tick did not start the game")

	# --- The chart: the wheel, the clock, the round of fleets, the book. ------------------------
	var world: World = game.world
	world.has_chronicle = false
	game._chronicle_month = world.year * 12 + world.month
	world.reports.clear()
	world.first_tips.clear()
	game._first_help.active = false
	game._first_help.visible = false
	if game._chronicle != null and game._chronicle.visible:
		game._chronicle.close()
	game._show_chart()
	await _frames()
	root.gui_release_focus()
	world.paused = true
	world.run_speed = Balance.SLOWEST_SPEED - Balance.SPEED_STEP * 2
	var speed: int = world.run_speed
	await _push(JOY_BUTTON_LEFT_SHOULDER)
	_check(world.run_speed > speed, "the left shoulder does not slow the clock")
	await _push(JOY_BUTTON_RIGHT_SHOULDER)
	_check(world.run_speed == speed, "the right shoulder does not speed the clock")
	await _push(JOY_BUTTON_Y)
	_check(not world.paused, "Y does not start the wheel")
	await _push(JOY_BUTTON_Y)
	_check(world.paused, "Y does not stop the wheel")
	world.reports.clear()
	await _push(JOY_BUTTON_DPAD_RIGHT)
	_check(game._chart_board_open(), "the D-pad opens no card")
	await _push(JOY_BUTTON_B)
	_check(not game._chart_board_open(), "B does not close the card")
	await _steer(root.get_visible_rect().get_center())
	await _push(JOY_BUTTON_X)
	_check(game._market.visible, "X does not open the book")
	await _push(JOY_BUTTON_B)
	_check(not game._market.visible, "B does not close the book")

	# --- The pause: Start, and any button ends it. ----------------------------------------------
	await _push(JOY_BUTTON_START)
	_check(paused, "Start does not pause")
	await _push(JOY_BUTTON_A)
	_check(not paused, "A does not end the pause")

	# --- A field of Godot's own (a fleet's name), kept by B and taken by Start. -----------------
	var said := ["nothing"]
	var over := Control.new()
	root.add_child(over)
	var field: LineEdit = NameField.open(over, Rect2(200, 700, 200, 30), "Vind", func(_field: LineEdit) -> void: pass, null,
		func(text: Variant) -> void: said[0] = text)
	await _letters_up("a fleet's name")
	await _type("Ø")
	_check(field.text == "VindØ", "the field has '%s'" % field.text)
	await _push(JOY_BUTTON_START)
	_check(said[0] == "VindØ", "Start did not take the field's name: %s" % str(said[0]))
	await _letters_up("the field gone", false)
	NameField.open(over, Rect2(200, 100, 200, 30), "Vind", func(_field: LineEdit) -> void: pass, null,
		func(text: Variant) -> void: said[0] = text)
	await _letters_up("a name at the top")
	await _push(JOY_BUTTON_B)
	_check(said[0] == null, "B did not keep the old name: %s" % str(said[0]))

	over.free()

	# --- The save board: the letters only when the name is pressed, B puts them away. -----------
	menu.running = true
	menu.visible = true
	menu.saves = []
	menu.disk_mode = "save"
	menu.disk_name = ""
	await _letters_up("the save board", false)
	await _steer(_on(menu, menu.DISK_AT + menu.DISK_NAME.get_center()))
	await _push(JOY_BUTTON_A)
	await _letters_up("the save's name")
	await _type("Ny 1")
	_check(menu.disk_name == "Ny 1", "the save's name is '%s'" % menu.disk_name)
	await _push(JOY_BUTTON_B)
	await _letters_up("after B", false)
	_check(menu.disk_mode == "save", "B left the save board with the letters")
	await _push(JOY_BUTTON_B)
	_check(menu.disk_mode == "", "B does not leave the save board")

	# --- A second controller has the keys of a split battle's right half. -----------------------
	menu.visible = false
	var half := Half.new()
	half.add_to_group(Gamepad.SECOND)
	root.add_child(half)
	var before: Vector2 = _pad()._at
	await _push(JOY_BUTTON_A, 1)
	await _push(JOY_BUTTON_X, 1)
	await _tilt(JOY_AXIS_LEFT_X, 1.0, 1)
	await _tilt(JOY_AXIS_LEFT_X, 0.0, 1)
	_check(half.keys == [KEY_SPACE, KEY_C, KEY_RIGHT], "the second human's keys are %s" % str(half.keys))
	_check(_pad()._at == before, "the second controller moved the pointer")
	half.free()
	await _tilt(JOY_AXIS_RIGHT_X, 1.0)
	_check(Gamepad.scroll_stick() == Vector2.RIGHT, "the right stick is %s" % Gamepad.scroll_stick())
	await _tilt(JOY_AXIS_RIGHT_X, 0.0)

	# --- The mouse and the keyboard go on as before beside it. ----------------------------------
	var move := InputEventMouseMotion.new()
	move.position = root.get_final_transform() * Vector2(400, 300)
	_pad()._moved = -10.0
	Input.parse_input_event(move)
	await _frames()
	_check(_pad()._at.distance_to(Vector2(400, 300)) < 2.0, "the stick does not go on from the mouse")
	var key := InputEventKey.new()
	key.keycode = KEY_SHIFT
	key.pressed = true
	Input.parse_input_event(key)
	await _frames()
	_check(not Gamepad.in_use, "a key does not take over from the controller")

	DirAccess.remove_absolute(SoundOptions.path)
	if failed.is_empty():
		print("gamepad: OK")
	for each: String in failed:
		printerr("gamepad: " + each)
	quit(0 if failed.is_empty() else 1)

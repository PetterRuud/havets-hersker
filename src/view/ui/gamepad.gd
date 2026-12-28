class_name Gamepad
extends Node

## The remake's own: a game controller (issue #86), the autoload `Pad`. The original is played with
## the mouse and a few keys, so the controller moves the mouse and presses the keys, and every screen
## takes it without knowing. Nothing else reads a controller: its events end here, and _ready takes it
## out of Godot's own actions (ui_accept, ui_left ...), which would press a second time.
##
## - Left stick: the pointer; the right trigger held slows it.
## - A: the left button, held as long as A is. X: the right button (the information book).
## - B: Escape. Y: Space (the wheel). Left and right shoulder: - and + (the clock, a battle's speed).
## - D-pad: the arrow keys (the chart's round of fleets and harbors, a split battle's second human).
## - Right stick: a battle's field, and elsewhere the mouse wheel. Left trigger: Shift.
## - Start: the Pause key. Back: F1, the help.
## Where a name is typed the letters come up on the screen (PadKeyboard).
##
## In a split battle a second controller is the second human's keys (SeaBattle._keyboard_half).

## The device of the mouse events made here, which tells them from the mouse's own.
const DEVICE := 77
## The mark on the key events made here.
const MADE := &"gamepad"
const DEAD := 0.2
## The pointer's pace at full tilt, in window heights a second, and with the right trigger held.
const PACE := 1.1
const SLOW := 0.3
const TRIGGER := 0.4
## How long a key is held before it repeats, and how often then, as a keyboard does it.
const HOLD := 0.4
const REPEAT := 0.06
const DOUBLE_TIME := 0.4
const DOUBLE_REACH := 8.0
const WHEEL_EVERY := 0.1
## The mouse's own movement is left alone this long after the stick's: moving the pointer makes the
## system report it too, a frame or two late.
const SETTLE := 0.2

const KEYS := {
	JOY_BUTTON_B: KEY_ESCAPE, JOY_BUTTON_Y: KEY_SPACE, JOY_BUTTON_START: KEY_PAUSE, JOY_BUTTON_BACK: KEY_F1,
	JOY_BUTTON_LEFT_SHOULDER: KEY_MINUS, JOY_BUTTON_RIGHT_SHOULDER: KEY_PLUS,
	JOY_BUTTON_DPAD_LEFT: KEY_LEFT, JOY_BUTTON_DPAD_RIGHT: KEY_RIGHT,
	JOY_BUTTON_DPAD_UP: KEY_UP, JOY_BUTTON_DPAD_DOWN: KEY_DOWN,
}
## The second human's in a split battle: Space for A, the truce (C) for X.
const SECOND_KEYS := {JOY_BUTTON_A: KEY_SPACE, JOY_BUTTON_X: KEY_C}
## While a name is typed.
const TYPING_KEYS := {JOY_BUTTON_X: KEY_BACKSPACE, JOY_BUTTON_Y: KEY_SPACE, JOY_BUTTON_B: KEY_ESCAPE, JOY_BUTTON_START: KEY_ENTER}
const WAYS := {
	JOY_BUTTON_DPAD_LEFT: Vector2i.LEFT, JOY_BUTTON_DPAD_RIGHT: Vector2i.RIGHT,
	JOY_BUTTON_DPAD_UP: Vector2i.UP, JOY_BUTTON_DPAD_DOWN: Vector2i.DOWN,
}
## The views that take typed text by hand say where it is typed (`typed_rect`), and are in this group.
const TYPED := &"typed_text"
## A split battle's second half is in this one (`holds_keys`).
const SECOND := &"battle_keys"

## The controller was the last thing touched.
static var in_use := false
static var _one: Gamepad

## The pointer on the canvas, finer than the system's whole pixels.
var _at := Vector2.ZERO
var _axes: Dictionary = {}
## The controller that moves the pointer: the first one touched.
var _first := -1
## The keys held down, by controller and button: {"key", "next"}.
var _held: Dictionary = {}
var _button_mask := 0
var _clicked_at := Vector2(-1000, -1000)
var _clicked := -10.0
var _moved := -10.0
var _time := 0.0
var _wheel_wait := 0.0
var _focused := true
var _layer: CanvasLayer
var _keyboard: PadKeyboard
## A real key was pressed while something is typed: the letters stay away until the typing ends.
var _typed_by_hand := false


func _ready() -> void:
	_one = self
	process_mode = Node.PROCESS_MODE_ALWAYS
	for action in InputMap.get_actions():
		for event in InputMap.action_get_events(action):
			if event is InputEventJoypadButton or event is InputEventJoypadMotion:
				InputMap.action_erase_event(action, event)
	_come_first.call_deferred()


## The last node under the root is given the input first, before the views' own _input.
func _come_first() -> void:
	if get_index() != get_parent().get_child_count() - 1:
		get_parent().move_child(self, -1)


## Places the pointer: the views call this and not `warp_mouse`, so that the stick goes on from there.
static func place_pointer(view: Viewport, at: Vector2) -> void:
	if is_instance_valid(_one):
		_one._at = at
	view.warp_mouse(at)


## The right stick, for a view that scrolls smoothly.
static func scroll_stick() -> Vector2:
	return _one._stick(_one._first, JOY_AXIS_RIGHT_X) if is_instance_valid(_one) else Vector2.ZERO


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_focused = false
		_let_go()
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		_focused = true


func _input(event: InputEvent) -> void:
	if event is InputEventJoypadMotion:
		get_viewport().set_input_as_handled()
		if _focused:
			_tilt(event)
	elif event is InputEventJoypadButton:
		get_viewport().set_input_as_handled()
		if _focused:
			_press(event)
	elif event is InputEventKey:
		if event.pressed and not event.has_meta(MADE):
			in_use = false
			_typed_by_hand = true
	elif event is InputEventMouse and event.device != DEVICE:
		if _time - _moved > SETTLE:
			_at = event.position
		# The mouse, or a finger on a touch screen, may press the letters too.
		if event is InputEventMouseButton and _typing() and _keyboard.has(event.position):
			if event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
				_keyboard.press(event.position)
			get_viewport().set_input_as_handled()


func _tilt(event: InputEventJoypadMotion) -> void:
	if not _axes.has(event.device):
		_axes[event.device] = {}
	_axes[event.device][event.axis] = event.axis_value
	if absf(event.axis_value) > DEAD:
		_touch(event.device)


func _touch(device: int) -> void:
	if _first < 0:
		_first = device
	if in_use:
		return
	in_use = true
	_come_first.call_deferred()
	var mouse := get_viewport().get_mouse_position()
	var view := get_viewport().get_visible_rect()
	_at = mouse if view.has_point(mouse) and mouse != Vector2.ZERO else view.get_center()


func _press(event: InputEventJoypadButton) -> void:
	var button := event.button_index
	var id := [event.device, button]
	if not event.pressed:
		if _held.has(id):
			_key(int(_held[id]["key"]), false)
			_held.erase(id)
		elif button == JOY_BUTTON_A and _button_mask & MOUSE_BUTTON_MASK_LEFT:
			_mouse_button(MOUSE_BUTTON_LEFT, false)
		elif button == JOY_BUTTON_X and _button_mask & MOUSE_BUTTON_MASK_RIGHT:
			_mouse_button(MOUSE_BUTTON_RIGHT, false)
		return
	_touch(event.device)
	if _is_second(event.device):
		if SECOND_KEYS.has(button) or KEYS.has(button):
			_hold(id, int(SECOND_KEYS.get(button, KEYS.get(button))))
		return
	if _typing():
		if WAYS.has(button):
			_go_to(_keyboard.beside(_at, WAYS[button]))
			return
		if button == JOY_BUTTON_LEFT_SHOULDER:
			_keyboard.capitals = not _keyboard.capitals
			return
		if button == JOY_BUTTON_A and _keyboard.has(_at):
			_keyboard.press(_at)
			return
		if TYPING_KEYS.has(button):
			_hold(id, int(TYPING_KEYS[button]))
			return
	match button:
		JOY_BUTTON_A:
			_mouse_button(MOUSE_BUTTON_LEFT, true)
		JOY_BUTTON_X:
			_mouse_button(MOUSE_BUTTON_RIGHT, true)
		_:
			if KEYS.has(button):
				_hold(id, int(KEYS[button]))


func _process(delta: float) -> void:
	_time += delta
	_show_keyboard()
	for id: Array in _held:
		var held: Dictionary = _held[id]
		if _time >= float(held["next"]):
			held["next"] = _time + REPEAT
			_key(int(held["key"]), true, true)
	if _first < 0 or not _focused:
		return
	# Long frames (a screen being made) do not throw the pointer across the screen.
	var step := minf(delta, 0.05)
	var tilt := _stick(_first, JOY_AXIS_LEFT_X)
	if tilt != Vector2.ZERO:
		var pace := PACE * (SLOW if _pulled(_first, JOY_AXIS_TRIGGER_RIGHT) else 1.0)
		# Squared: a small tilt places the pointer, a full one crosses the screen.
		_go_to(_at + tilt * tilt.length() * pace * get_viewport().get_visible_rect().size.y * step)
	_wheel_wait -= delta
	var roll := _stick(_first, JOY_AXIS_RIGHT_X).y
	if absf(roll) > 0.3 and _wheel_wait <= 0.0 and not _typing():
		_wheel_wait = WHEEL_EVERY / absf(roll)
		var way := MOUSE_BUTTON_WHEEL_DOWN if roll > 0.0 else MOUSE_BUTTON_WHEEL_UP
		_mouse_button(way, true)
		_mouse_button(way, false)
	_second_sticks()


## A stick from its x axis (the y axis is the next number), 0 within DEAD and 1 at the rim.
func _stick(device: int, x_axis: int) -> Vector2:
	var axes: Dictionary = _axes.get(device, {})
	var tilt := Vector2(float(axes.get(x_axis, 0.0)), float(axes.get(x_axis + 1, 0.0)))
	var far := tilt.length()
	if far <= DEAD:
		return Vector2.ZERO
	return tilt / far * minf(1.0, (far - DEAD) / (1.0 - DEAD))


func _pulled(device: int, trigger: int) -> bool:
	return float((_axes.get(device, {}) as Dictionary).get(trigger, 0.0)) > TRIGGER


## A controller beside the first one plays the keyboard's half of a split battle.
func _is_second(device: int) -> bool:
	if device == _first:
		return false
	for half in get_tree().get_nodes_in_group(SECOND):
		if half.holds_keys():
			return true
	return false


## The second human's left stick is the arrows as well.
func _second_sticks() -> void:
	for device: int in _axes:
		if device == _first:
			continue
		var tilt := _stick(device, JOY_AXIS_LEFT_X) if _is_second(device) else Vector2.ZERO
		var arrows := {"left": [tilt.x < -0.5, KEY_LEFT], "right": [tilt.x > 0.5, KEY_RIGHT], "up": [tilt.y < -0.5, KEY_UP], "down": [tilt.y > 0.5, KEY_DOWN]}
		for name: String in arrows:
			var id := [device, name]
			if arrows[name][0] and not _held.has(id):
				_hold(id, arrows[name][1])
			elif not arrows[name][0] and _held.has(id):
				_key(int(_held[id]["key"]), false)
				_held.erase(id)


func _let_go() -> void:
	for id: Array in _held:
		_key(int(_held[id]["key"]), false)
	_held.clear()
	_axes.clear()
	for button in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
		if _button_mask & (1 << (button - 1)):
			_mouse_button(button, false)


func _hold(id: Array, key: int) -> void:
	_held[id] = {"key": key, "next": _time + HOLD}
	_key(key, true)


func _shift() -> bool:
	return _axes.keys().any(func(device: int) -> bool: return _pulled(device, JOY_AXIS_TRIGGER_LEFT))


func _key(key: int, pressed: bool, echo := false, unicode := 0) -> void:
	var event := InputEventKey.new()
	event.keycode = key as Key
	event.physical_keycode = key as Key
	event.unicode = unicode if unicode != 0 or key != KEY_SPACE else 32
	event.pressed = pressed
	event.echo = echo
	event.shift_pressed = _shift()
	event.set_meta(MADE, true)
	Input.parse_input_event(event)


func _go_to(at: Vector2) -> void:
	var view := get_viewport().get_visible_rect().size
	var before := _at
	_at = at.clamp(Vector2.ZERO, view - Vector2.ONE)
	_moved = _time
	get_viewport().warp_mouse(_at)
	var event := InputEventMouseMotion.new()
	_place(event)
	event.relative = _at - before
	Input.parse_input_event(event)


func _mouse_button(button: MouseButton, pressed: bool) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.pressed = pressed
	var bit := 1 << (button - 1)
	if pressed:
		# The view under the pointer knows it is there, as it does under a mouse.
		_go_to(_at)
		if button <= MOUSE_BUTTON_RIGHT:
			_button_mask |= bit
	else:
		_button_mask &= ~bit
	if button == MOUSE_BUTTON_LEFT and pressed:
		event.double_click = _time - _clicked < DOUBLE_TIME and _at.distance_to(_clicked_at) < DOUBLE_REACH
		_clicked = -10.0 if event.double_click else _time
		_clicked_at = _at
	_place(event)
	Input.parse_input_event(event)


func _place(event: InputEventMouse) -> void:
	event.device = DEVICE
	event.position = get_tree().root.get_final_transform() * _at
	event.global_position = event.position
	event.button_mask = _button_mask
	event.shift_pressed = _shift()


## Where something is typed now, on the canvas; without area when nothing is.
func typed_rect() -> Rect2:
	var field := get_viewport().gui_get_focus_owner() as LineEdit
	if field != null and field.editable and field.is_visible_in_tree():
		return field.get_global_transform_with_canvas() * Rect2(Vector2.ZERO, field.size)
	for view: CanvasItem in get_tree().get_nodes_in_group(TYPED):
		if view.is_visible_in_tree():
			var rect: Rect2 = view.typed_rect()
			if rect.has_area():
				return view.get_global_transform_with_canvas() * rect
	return Rect2()


func _typing() -> bool:
	return _keyboard != null and _keyboard.visible


func _show_keyboard() -> void:
	if not in_use and not _typing():
		return
	var rect := typed_rect()
	if not rect.has_area():
		_typed_by_hand = false
	var wanted := rect.has_area() and not _typed_by_hand
	if not wanted:
		if _typing():
			_keyboard.visible = false
		return
	if _keyboard == null:
		_layer = CanvasLayer.new()
		# Over every view, and under the pointer the game draws in the editor (128).
		_layer.layer = 120
		add_child(_layer)
		_keyboard = PadKeyboard.new()
		_keyboard.visible = false
		_keyboard.typed.connect(func(key: int, unicode: int) -> void:
			_key(key, true, false, unicode)
			_key(key, false, false, unicode))
		_layer.add_child(_keyboard)
	if not _keyboard.visible:
		_come_first()
		_keyboard.capitals = true
		_keyboard.visible = true
	_keyboard.point = _at
	_keyboard.fit(get_viewport().get_visible_rect().size, rect)

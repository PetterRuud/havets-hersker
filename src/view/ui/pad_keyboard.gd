class_name PadKeyboard
extends Control

## The letters on the screen for a player with a controller (Gamepad), in the half of the window where
## nothing is typed. The pointer presses them, and the D-pad takes the pointer from key to key. A name
## holds 15 letters here as elsewhere: what is typed goes on as key presses, so the field decides.

## A key pressed, with its letter or 0.
signal typed(key: int, unicode: int)

const ROWS := ["1234567890-", "QWERTYUIOPÅ", "ASDFGHJKLØÆ", "ZXCVBNM.:'_"]
## The foot's keys: the word, how many keys wide, and the key it is.
const FOOT := [["", 2, KEY_SHIFT], ["Space", 3, KEY_SPACE], ["Delete", 2, KEY_BACKSPACE], ["Cancel", 2, KEY_ESCAPE], ["OK", 2, KEY_ENTER]]
const CELL := Vector2(30, 24)
const GAP := 3.0
const EDGE := 9.0
const SCREEN := Vector2(640, 480)
const FAR := 10.0

## The next letter is a capital one: at the start and after a space, or by the foot's first key.
var capitals := true:
	set(value):
		capitals = value
		queue_redraw()
## The pointer on the canvas.
var point := Vector2(-1, -1)
var _lit := -1
## Every key: {"rect", "key", "text"}.
var _keys: Array = []


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS if Style.use_hd else CanvasItem.TEXTURE_FILTER_NEAREST
	for row in ROWS.size():
		for column in ROWS[row].length():
			_keys.append({"rect": _cell(column, row, 1), "key": 0, "text": ROWS[row][column]})
	var column := 0
	for each: Array in FOOT:
		_keys.append({"rect": _cell(column, ROWS.size(), each[1]), "key": each[2], "text": each[0]})
		column += int(each[1])
	size = Vector2(column, ROWS.size() + 1) * CELL + Vector2.ONE * (EDGE * 2.0 - GAP)


func _cell(column: int, row: int, wide: int) -> Rect2:
	return Rect2(Vector2(column, row) * CELL + Vector2.ONE * EDGE, Vector2(CELL.x * wide, CELL.y) - Vector2.ONE * GAP)


## In the window's half where `rect`, what is typed, is not.
func fit(room: Vector2, rect: Rect2) -> void:
	var by := minf(room.x / SCREEN.x, room.y / SCREEN.y)
	scale = Vector2(by, by)
	var tall := size.y * by
	var low := rect.get_center().y < room.y * 0.5
	position = Vector2((room.x - size.x * by) * 0.5, room.y - tall - FAR * by if low else FAR * by).round()
	var now := _at(point)
	if now != _lit:
		_lit = now
		queue_redraw()


func has(canvas_at: Vector2) -> bool:
	return Rect2(position, size * scale).has_point(canvas_at)


func _at(canvas_at: Vector2) -> int:
	var at := (canvas_at - position) / scale
	for index in _keys.size():
		if (_keys[index]["rect"] as Rect2).grow(GAP * 0.5).has_point(at):
			return index
	return -1


func press(canvas_at: Vector2) -> void:
	var index := _at(canvas_at)
	if index < 0:
		return
	var key := int(_keys[index]["key"])
	if key == KEY_SHIFT:
		capitals = not capitals
	elif key == KEY_SPACE:
		typed.emit(key, 32)
		capitals = true
	elif key != 0:
		typed.emit(key, 0)
	else:
		var text: String = _keys[index]["text"]
		var letter := text if capitals else text.to_lower()
		# A letter's key is its capital's code, as Godot names it for a keyboard.
		typed.emit(text.unicode_at(0), letter.unicode_at(0))
		if text != letter or text != text.to_lower():
			capitals = false


## The middle of the key beside the pointer that way, on the canvas; from outside, of the middle one.
func beside(canvas_at: Vector2, way: Vector2i) -> Vector2:
	var now := _at(canvas_at)
	if now < 0:
		return _middle(ROWS[0].length() + ROWS[1].length() + 5)
	var from: Rect2 = _keys[now]["rect"]
	var best := now
	var nearest := INF
	for index in _keys.size():
		var rect: Rect2 = _keys[index]["rect"]
		var off := rect.get_center() - from.get_center()
		if way.x != 0:
			if not is_equal_approx(rect.position.y, from.position.y) or off.x * way.x <= 0.0:
				continue
		elif off.y * way.y <= 0.0:
			continue
		# The next row first, then the key above or below the pointer.
		var across := absf(clampf((canvas_at.x - position.x) / scale.x, rect.position.x, rect.end.x) - (canvas_at.x - position.x) / scale.x)
		var far := absf(off.x) if way.x != 0 else absf(off.y) * 100.0 + across
		if far < nearest:
			nearest = far
			best = index
	return _middle(best)


func _middle(index: int) -> Vector2:
	return position + (_keys[index]["rect"] as Rect2).get_center() * scale


func _draw() -> void:
	draw_style_box(Style._box(Style.WOOD_DARK, Style.PARCHMENT_EDGE, 2, 0), Rect2(Vector2.ZERO, size))
	var plain := GFont.numbered(0)
	var lit := GFont.numbered(1)
	for index in _keys.size():
		var key: Dictionary = _keys[index]
		var rect: Rect2 = key["rect"]
		draw_rect(rect, Color("8a5a2b") if index == _lit else Style.WOOD)
		var text: String = key["text"]
		if int(key["key"]) == KEY_SHIFT:
			text = "abc" if capitals else "ABC"
		elif int(key["key"]) != 0:
			text = GameText.ui(text)
		elif not capitals:
			text = text.to_lower()
		var face: GFont.Face = lit if index == _lit else plain
		draw_string(face.font, Vector2(rect.position.x, rect.position.y + 16), text, HORIZONTAL_ALIGNMENT_CENTER, rect.size.x, face.px)

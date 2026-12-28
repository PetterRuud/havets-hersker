extends Control

## FUN_0001f6c0, the Soundoptionen: DPANEL chunk 2 at (196, 108). [DAudio] at (239, 129), five
## planks from y 164, 36 apart: the name at x 241, the value at 368, and GCOMMS chunk 5 frames
## 12 and 13, the arrows, at (421, y - 2) and (421, y + 9). The tick (GCOMMS 6) at (389, 346)
## keeps the values, the cross (7) at (417, 346) and Escape put them back.

signal closed
## An arrow was clicked; the game answers with the click sound (FUN_0012efb0).
signal changed

const SIZE := Vector2(640, 480)
const PANEL_AT := Vector2(196, 108)
const TITLE := Rect2(239, 129, 200, 24)
const ROW_Y := 164.0
const ROW_STEP := 36.0
const LABEL_X := 241.0
const VALUE := Rect2(368, 0, 44, 20)
const ARROW_X := 421.0
const ARROW := Vector2(17, 11)
const TICK := Rect2(389, 346, 24, 24)
const CROSS := Rect2(417, 346, 24, 24)
const LABELS := ["DSEffekte", "DSSprache", "DSMusik", "DMouseClicks", "DTimeTicks"]

var _before := {}
var _face: GFont.Face
var _title: GFont.Face
var _font: Font
var _panel: Texture2D


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false


var _held := false
var _hover := Vector2(-1, -1)
var _held_at := Vector2.ZERO
var _wait := 0.0
var _pace := 0.12


func open() -> void:
	_before = SoundOptions.values.duplicate()
	_face = GFont.face_for(14)
	_title = GFont.numbered(2)
	_font = _face.font
	_panel = Style.art("res://assets/menu/sound.png")
	visible = true
	if is_inside_tree():
		grab_focus()
	queue_redraw()


## Under the mouse the arrows take the bright chunk 6 frame (arrows.png is bright up, bright
## down, dull up, dull down) and the tick and cross their GCOMMS_lit frame, as on the other boards.
func _icon(rect: Rect2, frame: int) -> Texture2D:
	return Style.gcomms_icon(frame, rect.has_point(_hover))


func _arrow_icon(row: int, up: bool) -> Texture2D:
	var index := (0 if up else 1) + (0 if _arrow(row, up).has_point(_hover) else 2)
	return Style.sheet_region("res://assets/ui/arrows.png", index, Vector2i(ARROW), 4)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover = event.position
		tooltip_text = _hint(event.position)
		queue_redraw()
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		# A held arrow repeats and speeds up (0x190160).
		_held_at = event.position
		_held = event.pressed
		_wait = 0.4
		_pace = 0.12
		if event.pressed:
			click(event.position)
		accept_event()
	elif event is InputEventKey and event.is_pressed():
		match (event as InputEventKey).keycode:
			KEY_ESCAPE:
				_cancel()
			KEY_ENTER, KEY_KP_ENTER:
				_accept()
		accept_event()


func _process(delta: float) -> void:
	if not visible or not _held:
		return
	_wait -= delta
	if _wait > 0.0:
		return
	_pace = maxf(0.02, _pace * 0.9)
	_wait = _pace
	for row in SoundOptions.ROWS.size():
		for up in [true, false]:
			if _arrow(row, up).has_point(_held_at):
				click(_held_at)
				return


## MOUSE.TXT's hints on the rows' arrows (0x1f76c, 0x1f953, 0x1f97e).
func _hint(at: Vector2) -> String:
	for row in SoundOptions.ROWS.size():
		if _arrow(row, true).has_point(at) or _arrow(row, false).has_point(at):
			return GameText.text("MOUSE", ["Lautstaerke_aendern", "Lautstaerke_aendern", "Lautstaerke_aendern", "Mausklicks_aendern", "Ticken_aendern"][row])
	return ""


func click(at: Vector2) -> void:
	if TICK.has_point(at):
		_accept()
	elif CROSS.has_point(at):
		_cancel()
	for row in SoundOptions.ROWS.size():
		for up in [true, false]:
			if _arrow(row, up).has_point(at):
				SoundOptions.change(row, up)
				changed.emit()
	queue_redraw()


func _arrow(row: int, up: bool) -> Rect2:
	return Rect2(Vector2(ARROW_X, ROW_Y + ROW_STEP * row + (-2.0 if up else 9.0)), ARROW)


## The tick clicks (0xe85eb) with the values as set; the cross (0xe864f) and Escape (0xe86b4) put
## the old values back first, so they click as the old MouseClicks says.
func _accept() -> void:
	SoundOptions.save()
	Voices.ui()
	visible = false
	closed.emit()


func _cancel() -> void:
	SoundOptions.values = _before.duplicate()
	SoundOptions.apply()
	Voices.ui()
	visible = false
	closed.emit()


func _value(row: int) -> String:
	var value: Variant = SoundOptions.values[SoundOptions.ROWS[row]]
	if value is bool:
		return GameText.text("MAIN", "An" if value else "Aus")
	return "%d %%" % int(value)


func _draw() -> void:
	if _font == null:
		return
	draw_texture(_panel, PANEL_AT)
	draw_string(_title.font, TITLE.position + Vector2(0, 17), GameText.text("MAIN", "DAudio"), HORIZONTAL_ALIGNMENT_CENTER, TITLE.size.x, _title.px)
	for row in SoundOptions.ROWS.size():
		var y := ROW_Y + ROW_STEP * row + 13.0
		draw_string(_font, Vector2(LABEL_X, y), GameText.text("MAIN", str(LABELS[row])), HORIZONTAL_ALIGNMENT_LEFT, -1, _face.px)
		draw_string(_font, Vector2(VALUE.position.x, y), _value(row), HORIZONTAL_ALIGNMENT_RIGHT, VALUE.size.x - 2.0, _face.px)
		for up in [true, false]:
			draw_texture_rect(_arrow_icon(row, up), _arrow(row, up), false)
	draw_texture_rect(_icon(TICK, 6), TICK, false)
	draw_texture_rect(_icon(CROSS, 7), CROSS, false)

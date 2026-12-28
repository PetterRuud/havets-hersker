class_name WarningBox
extends Control

## FUN_000bc370, FUN_000bbef0: the [Warnung] box a refused action shows, a text of MESSAGE.TXT.
## GPANEL chunk 1, the plain 351 x 160 parchment, over a full-screen block: the title at +0x28,
## +0x12, 0x34 less than the board wide, and the text from +0x30, 262 wide in 16-pixel lines.
## Each caller gives its own place: seen on the real game at (0x28, 0xa3) left of the harbor's open
## board, which 0xcb2f0 gives as the board widget's y, and (0xa3, 0xad) in the middle otherwise. 1.3's own calls of `0x700f0` put these at
## (0x90, 0xad), the true middle. Any click or key takes it down.

signal closed

const BOX_SIZE := Vector2(351, 160)
const SCREEN := Vector2(640, 480)
const MIDDLE := Vector2(0xa3, 0xad)
const CENTRED := Vector2(0x90, 0xad)
const CENTRED_KEYS := ["mess1", "mess3", "mess17", "mess18", "KurzerName", "KeinFile", "KeinFileName"]
const TITLE := Rect2(0x28, 0x12, 299, 24)
const TEXT := Rect2(0x28, 0x30, 262, 96)

var _box: TextureRect
var _title: Label
var _text: Label


func _init() -> void:
	size = SCREEN
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	_box = TextureRect.new()
	_box.texture = Style.art("res://assets/dialogs/warning.png")
	_box.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_box.size = BOX_SIZE
	_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_box)
	_title = Label.new()
	_title.position = TITLE.position
	_title.size = TITLE.size
	_title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(_title, 2)
	_box.add_child(_title)
	_text = Label.new()
	_text.position = TEXT.position
	_text.size = TEXT.size
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label(_text, 16)
	_text.add_theme_constant_override("line_spacing", -2)
	_box.add_child(_text)


## key is a key of MESSAGE.TXT. 1.3's harbor wrapper 0xcb2f0: with a board open the box takes the
## board's y, at x 0x28 when the board stands right of 320 and 0x13d otherwise.
func warn(key: String, board := Rect2()) -> void:
	if key in CENTRED_KEYS:
		_box.position = CENTRED
	elif board.has_area():
		_box.position = Vector2(0x28 if board.position.x > 320 else 0x13d, board.position.y)
	else:
		_box.position = MIDDLE
	# A switch of "Grafikk" mid-game shows (Style.art draws the overhaul's board then).
	Style.redress(_box)
	_title.text = GameText.text("MAIN", "Warnung")
	_text.text = GameText.text("MESSAGE", key)
	visible = true
	# 1.3 0x6ff04: the box plays sound 3 of the bank as it stands, message.wav (FILES.INI
	# system4_wav), with no MouseClicks test, before its wait.
	Voices.ui("message")


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		visible = false
		accept_event()
		# 1.3 0x6ffad: the wait ends with the click (0x9d900).
		Voices.ui()
		closed.emit()


## The box's wait (1.3 0x6fc80, 0x6ff8f): any key, Escape among them, or a click.
func _unhandled_key_input(event: InputEvent) -> void:
	if visible and event.is_pressed() and not event.is_echo():
		visible = false
		get_viewport().set_input_as_handled()
		Voices.ui()
		closed.emit()


## The box stands over a full-screen block. The remake's own: in a window wider than 4:3 the block
## takes the margins too, so a click there takes the box down and nothing under it acts.
func _has_point(_point: Vector2) -> bool:
	return true

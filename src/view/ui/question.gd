class_name QuestionBox
extends Control

## FUN_000ba1d0, the yes/no box: GPANEL chunk 0 (271 x 137) centred on the 640 x 480
## screen over a full-screen block, the question at +0x2d, +0x12 (180 wide, 16-pixel
## lines), the tick (GCOMMS frame 6, Enter) at +0xac, +0x57 and the cross (frame 7)
## at +0xcc, +0x57, chunk 0 plain and chunk 1 under the mouse.

signal answered(yes: bool)

const BOX_SIZE := Vector2(271, 137)
const SCREEN := Vector2(640, 480)
const TEXT := Rect2(0x2d, 0x12, 180, 64)
const YES_AT := Vector2(0xac, 0x57)
const NO_AT := Vector2(0xcc, 0x57)
const BESIDE := Vector2(100, 160)
## FUN_000bc730, a treaty offered: PPANEL chunk 1 at (135, 173), the title in font 2 at
## (173, 191), the text at (173, 221), 318 wide, the flag at (471, 195), and the tick and
## cross on the board's plank at (430, 278) and (462, 278).
const OFFER_PANEL := "res://assets/map/treaty_offer.png"
const OFFER_AT := Vector2(135, 173)
const OFFER_SIZE := Vector2(396, 161)
const OFFER_TITLE := Rect2(173, 191, 280, 22)
const OFFER_TEXT := Rect2(173, 221, 318, 54)
const OFFER_FLAG := Vector2(471, 195)
const OFFER_YES := Vector2(430, 278)
const OFFER_NO := Vector2(462, 278)

var _text: Label
var _box: TextureRect
var _buttons: Array = []
var _title: Label
var _flag: TextureRect


func _init() -> void:
	size = SCREEN
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var box := TextureRect.new()
	_box = box
	box.texture = Style.art("res://assets/dialogs/question.png")
	box.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	box.position = ((SCREEN - BOX_SIZE) * 0.5).floor()
	box.size = BOX_SIZE
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(box)
	_text = Label.new()
	_text.position = box.position + TEXT.position
	_text.size = TEXT.size
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label(_text, 16)
	add_child(_text)
	_title = Label.new()
	_title.position = OFFER_TITLE.position
	_title.size = OFFER_TITLE.size
	_title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_title.visible = false
	Style.label_font(_title, 2)
	add_child(_title)
	_flag = TextureRect.new()
	_flag.position = OFFER_FLAG
	_flag.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_flag.visible = false
	add_child(_flag)
	_buttons = [_answer(6, box.position + YES_AT, "Yes", true), _answer(7, box.position + NO_AT, "No", false)]
	for button in _buttons:
		add_child(button)


## Beside an open board the real game has the box at (100, 160); elsewhere it is centred.
func ask(question: String, beside := false) -> void:
	_text.text = question
	_box.texture = Style.art("res://assets/dialogs/question.png")
	_box.size = BOX_SIZE
	_text.size = TEXT.size
	_title.visible = false
	_flag.visible = false
	var shift: Vector2 = (BESIDE - ((SCREEN - BOX_SIZE) * 0.5).floor()) if beside else Vector2.ZERO
	_box.position = ((SCREEN - BOX_SIZE) * 0.5).floor() + shift
	_text.position = _box.position + TEXT.position
	for index in _buttons.size():
		_buttons[index].position = _box.position + (YES_AT if index == 0 else NO_AT)
	# The tick and the cross for the look now on ("Grafikk" may have been switched since _init).
	Style.redress(self)
	visible = true


func ask_treaty(title: String, body: String, owner_key: String) -> void:
	_box.texture = Style.art(OFFER_PANEL)
	_box.position = OFFER_AT
	_box.size = OFFER_SIZE
	_title.text = title
	_title.visible = true
	_text.text = body
	_text.position = OFFER_TEXT.position
	_text.size = OFFER_TEXT.size
	_flag.texture = Style.sheet_region(Balance.flag_sheet("_small"), Balance.flag_frame(owner_key), Vector2i(20, 15), 12)
	_flag.visible = true
	_buttons[0].position = OFFER_YES
	_buttons[1].position = OFFER_NO
	# The tick and the cross for the look now on ("Grafikk" may have been switched since _init).
	Style.redress(self)
	visible = true


func _answer(frame: int, at: Vector2, tip: String, yes: bool) -> TextureButton:
	var button := TextureButton.new()
	button.texture_normal = Style.gcomms_icon(frame, false)
	button.texture_hover = Style.gcomms_icon(frame, true)
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.position = at
	button.size = Vector2(24, 24)
	button.tooltip_text = tip
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(_close.bind(yes))
	return button


## 1.3 0x6e190 (1.0 FUN_000ba1d0), the yes/no box: its yes (0x6e5a1), its no (0x6e5c2) and
## Escape (0x6e5df) click (0x9d900); so do the quit question's (0x6e7b0: 0x6ec40, 0x6ec61, 0x6ec7e)
## and the treaty box's (0x70430, 1.0 FUN_000bc730: 0x7087b, 0x7089e, 0x708bc).
func _close(yes: bool) -> void:
	visible = false
	Voices.ui()
	answered.emit(yes)


func _unhandled_key_input(event: InputEvent) -> void:
	if not visible or not event.is_pressed():
		return
	if event.is_action("ui_accept"):
		_close(true)
		get_viewport().set_input_as_handled()
	elif event.is_action("ui_cancel"):
		_close(false)
		get_viewport().set_input_as_handled()

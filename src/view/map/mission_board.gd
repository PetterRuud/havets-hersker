extends TextureRect

## FUN_0009d8e0, the mission board: GMPANEL, 467 x 383, at (86, 78). Chunk 0 has the split plank for
## [MissionJa] and [MissionNein], chunk 1 the whole one for [MissionStop]. The picture is GMPICS at
## +112, +19, with its own palette; the letter sits at +42, +180 in 368 x 144; the cross or tick
## (GCOMMS 7, 6) at +398, +335 closes it. Mission record +0x50, +0x74 and +0x98 hold the pictures.

signal accepted
signal refused
signal stopped
signal closed

const AT := Vector2(86, 78)
const PICTURE_AT := Vector2(112, 19)
const PICTURE_SIZE := Vector2i(240, 144)
const LETTER := Rect2(42, 180, 368, 144)
const LEFT_PLANK := Rect2(42, 336, 166, 23)
const RIGHT_PLANK := Rect2(216, 336, 166, 23)
const WHOLE_PLANK := Rect2(42, 336, 336, 23)
const CLOSE_AT := Vector2(398, 335)
const FRAME_CROSS := 7
const FRAME_TICK := 6
# The keyword table at 0x1909b7: the picture number, frame + 1, of each word. 0x1909b7's stride is
# 23 and its top byte is the number.
const PICTURES := {
	"ware": 1, "eskort": 2, "kapern": 3, "flotte": 4, "hafen": 5, "pirat": 6, "mann": 7, "frau": 8, "gruppe": 9,
	"dokument": 10, "geld": 11, "schatz": 12, "schiff": 13, "werft": 14, "ausbau": 15, "gebaeude": 16,
	"ausruestung": 17, "moral": 18, "brandwerft": 19, "brandprod": 20, "brandfestung": 21,
}

var _picture: TextureRect
var _letter: Label
var _yes: Button
var _no: Button
var _stop: Button
var _note: Label
var _close: TextureButton
## The letter of an ended order holds the screen. FUN_0009e2d0 (1.3 0x9d280) opens it from the
## chart's loop and runs its own loop until it closes: only the board's widgets (0x9d1a0) and
## Escape (0x9d3c9, which closes it) are asked, so a click beside it does nothing on the real game.
## The remake's own: such a click closes the letter as its tick does, and nothing under it acts.
## Opened from the bar the board is one of the chart's, which the chart's click closes (Game).
var holds := false


func _init() -> void:
	texture_filter = TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	_picture = TextureRect.new()
	_picture.position = PICTURE_AT
	_picture.texture_filter = TEXTURE_FILTER_NEAREST
	_picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_picture)
	_letter = _label(LETTER, 16)
	_letter.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_letter.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	# Measured on the real board: the lines stand 18 apart.
	_letter.add_theme_constant_override("line_spacing", 0)
	_yes = _plank(GameText.text("MAIN", "MissionJa"), LEFT_PLANK, accepted.emit)
	_no = _plank(GameText.text("MAIN", "MissionNein"), RIGHT_PLANK, refused.emit)
	_stop = _plank(GameText.text("MAIN", "MissionStop"), WHOLE_PLANK, stopped.emit)
	GameText.keep(_yes, "MAIN", "MissionJa")
	GameText.keep(_no, "MAIN", "MissionNein")
	GameText.keep(_stop, "MAIN", "MissionStop")
	_note = _label(WHOLE_PLANK, 14)
	_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_close = TextureButton.new()
	_close.position = CLOSE_AT
	_close.size = Vector2(Style.GCOMMS_FRAME)
	_close.texture_filter = TEXTURE_FILTER_NEAREST
	_close.focus_mode = Control.FOCUS_NONE
	# 1.3 0x9c635: the cross and the tick (callback 0x9c630, GCOMMS 7 and 6) click (0x9d900).
	_close.pressed.connect(func() -> void:
		Voices.ui()
		closed.emit())
	add_child(_close)
	visibility_changed.connect(func() -> void:
		if not visible:
			holds = false)


func _has_point(point: Vector2) -> bool:
	return holds or Rect2(Vector2.ZERO, size).has_point(point)


## 0x9d3c9: Escape in the letter's own loop closes it. Taken here, before the bar's and the
## harbor's own Escape, which would leave the screen under it.
func _unhandled_key_input(event: InputEvent) -> void:
	if holds and is_visible_in_tree() and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		# 0x9d3d2: with the click (0x9d900).
		Voices.ui()
		closed.emit()


func _gui_input(event: InputEvent) -> void:
	var button := event as InputEventMouseButton
	if holds and button != null and button.pressed and button.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT] \
			and not Rect2(Vector2.ZERO, size).has_point(button.position):
		accept_event()
		closed.emit()


## phase: "" no mission, "offered", "active", or anything after the end. Which picture goes with
## the phase is the mission's own (FUN_0009d8e0), or the coins when the end came to gold (+0xcd).
func show_mission(board: Missions) -> void:
	var mission: Dictionary = board.current()
	var offered: bool = board.phase == "offered"
	var running: bool = board.phase == "active"
	texture = Style.art("res://assets/map/mission_panel_split.png" if offered else "res://assets/map/mission_panel.png")
	_letter.text = "No mission is offered." if board.phase == "" else board.letter()
	_yes.visible = offered
	_no.visible = offered
	_stop.visible = running
	# Seen on the real game: the plank stays bare when the order has ended.
	_note.visible = false
	# Seen on the real game: the running board closes with the tick.
	var frame := FRAME_CROSS if offered else FRAME_TICK
	_close.texture_normal = Style.gcomms_icon(frame, false)
	_close.texture_hover = Style.gcomms_icon(frame, true)
	_show_picture(_picture_number(board, mission))
	# A switch of "Grafikk" mid-game shows: the board's pictures for the look now on (Style.redress).
	Style.redress(self)
	visible = true


static func _picture_number(board: Missions, mission: Dictionary) -> int:
	var key := "offer_picture"
	# FUN_0009d8e0: the coins on either end page whenever +0xcd holds a gold letter.
	if (board.phase == "success" or board.phase == "failed") and board.gold_letter != "":
		return int(PICTURES["geld"])
	if board.phase == "success":
		key = "success_picture"
	elif board.phase == "failed":
		key = "fail_picture"
	return int(PICTURES.get(str(mission.get(key, "")), 0))


func _show_picture(number: int) -> void:
	_picture.visible = number > 0
	if number > 0:
		_picture.texture = Style.sheet_region("res://assets/map/mission_pictures.png", number - 1, PICTURE_SIZE, 7)


func _label(rect: Rect2, font_size: int) -> Label:
	var label := Label.new()
	label.position = rect.position
	label.size = rect.size
	label.clip_text = true
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label(label, font_size)
	add_child(label)
	return label


func _plank(line: String, rect: Rect2, action: Callable) -> Button:
	var button := Button.new()
	button.text = line
	button.flat = true
	button.position = rect.position - Vector2(0, 3)
	button.size = rect.size
	button.focus_mode = Control.FOCUS_NONE
	Style.wood_button(button)
	Style.label_font(button, 2)
	var empty := StyleBoxEmpty.new()
	for state in ["normal", "hover", "pressed", "focus"]:
		button.add_theme_stylebox_override(state, empty)
	# 1.3 0x9c789 [MissionJa] (0x9c780), 0x9c7c9 [MissionNein] (0x9c7c0), 0x9c809 [MissionStop]
	# (0x9c800): each plank clicks (0x9d900) before it acts.
	button.pressed.connect(func() -> void:
		Voices.ui()
		action.call())
	add_child(button)
	return button

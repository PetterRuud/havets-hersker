extends Control

## The remake's own Innstillinger board, opened from the start menu's plank under Lydinstillinger
## (it was Skjerminnstillinger, with "Grafikk" alone). It holds every choice the remake adds, seven
## rows of two values: "Grafikk" (GraphicsOptions), the status line (StatusLine, also F2), the
## four ways the remake does otherwise than the original (RemakeOptions) and the language
## (GameText, kept by RemakeOptions). It is the sound board's panel and places throughout
## (`sound_board.gd`, FUN_0001f6c0: DPANEL chunk 2 at (196, 108), planks from y 164, 36 apart, the
## arrows at x 421), drawn two planks taller for the sixth and seventh rows: the fifth plank's strip
## of the picture is drawn three times, so the tick and the cross stand at y 418, 72 below the sound
## board's.
## A click on a row's arrows, name or value turns it to its other value; the tick keeps them all,
## the cross and Escape put them all back. A hint on each row says what it does and which value is
## the original's. The words are English keys (tools/ui_norwegian.txt), so the board turns to the
## other language as soon as that row is clicked.

signal closed
## A row was turned; the game answers with the click sound, and the menu redraws for "Grafikk" and
## the language.
signal changed

const SIZE := Vector2(640, 480)
const PANEL_AT := Vector2(196, 108)
const TITLE := Rect2(239, 129, 200, 24)
const ROW_Y := 164.0
const ROW_STEP := 36.0
const LABEL_X := 241.0
## The value's right edge is the sound board's (368 + 44 - 2); the box reaches left for "klassisk".
const VALUE := Rect2(346, 0, 66, 20)
const ARROW_X := 421.0
const ARROW := Vector2(17, 11)
## A plank more than the sound board's for each row past five: the picture's strip from just above
## its fifth plank to just below it (y 191..227 of the 292-high panel, the cuts in the parchment
## between planks) is drawn again under it, and the rest of the picture 36 lower each time.
const STRIP := Vector2(191, 227)
const PANEL_SIZE := Vector2(292, 292)
const TICK := Rect2(389, 418, 24, 24)
const CROSS := Rect2(417, 418, 24, 24)
const LANGUAGE_ROW := 6
## Each row: its name, the value shown for false and for true. The remake's own words, English keys
## for ui_no.json; the status line takes the game's own [Aus] and [An], and the language row each
## language's own name (GameText.LANGUAGE_NAMES).
const ROWS := [
	["Graphics", "classic", "new"],
	["Status line", "", ""],
	["Right click", "none", "stop"],
	["Battle route", "dots", "line"],
	["Battle speed", "normal", "calm"],
	["Battle motion", "jumps", "smooth"],
	["Language", "", ""],
]
## One line each in the game's hint (font 5, unwrapped), so they stay short; each names the
## original's value. Seven planks, seven rows: the panel then ends at y 472, so an eighth choice
## needs a second page.
const HINTS := [
	"The original's pictures (classic) or drawn anew (new).",
	"A line at the foot on what a click did. Original: off.",
	"Right click while setting a course. Original: none.",
	"A ship's route in battle. Original: dots.",
	"The speed a battle starts at. Original: normal.",
	"How ships move in battle. Original: jumps.",
	"The game's language. Original: norsk.",
]

var _before: Array = []
var _hover := Vector2(-1, -1)
var _face: GFont.Face
var _title: GFont.Face


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false


func open() -> void:
	_before = []
	for row in ROWS.size():
		_before.append(value(row))
	_face = GFont.face_for(14)
	_title = GFont.numbered(2)
	visible = true
	if is_inside_tree():
		grab_focus()
	queue_redraw()


static func value(row: int) -> bool:
	match row:
		0:
			return GraphicsOptions.scenes
		1:
			return StatusLine.enabled
		2:
			return RemakeOptions.route_right_click
		3:
			return RemakeOptions.battle_dashes
		4:
			return RemakeOptions.battle_calm
		5:
			return RemakeOptions.battle_smooth
		_:
			return GameText.language != GameText.LANGUAGES[0]


static func set_value(row: int, on: bool) -> void:
	match row:
		0:
			GraphicsOptions.scenes = on
		1:
			StatusLine.enabled = on
		2:
			RemakeOptions.route_right_click = on
		3:
			RemakeOptions.battle_dashes = on
		4:
			RemakeOptions.battle_calm = on
		5:
			RemakeOptions.battle_smooth = on
		_:
			GameText.set_language(GameText.LANGUAGES[1 if on else 0])


## The word shown for a row's value.
static func word(row: int, on: bool) -> String:
	if row == 1:
		return GameText.text("MAIN", "An" if on else "Aus")
	if row == LANGUAGE_ROW:
		return str(GameText.LANGUAGE_NAMES[GameText.LANGUAGES[1 if on else 0]])
	return GameText.ui(str(ROWS[row][2 if on else 1]))


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover = event.position
		tooltip_text = _hint(event.position)
		queue_redraw()
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		click(event.position)
		accept_event()
	elif event is InputEventKey and event.is_pressed():
		match (event as InputEventKey).keycode:
			KEY_ESCAPE:
				_cancel()
			KEY_ENTER, KEY_KP_ENTER:
				_accept()
		accept_event()


func _hint(at: Vector2) -> String:
	var row := _row_at(at)
	return GameText.ui(str(HINTS[row])) if row >= 0 else ""


func click(at: Vector2) -> void:
	if TICK.has_point(at):
		_accept()
	elif CROSS.has_point(at):
		_cancel()
	else:
		var row := _row_at(at)
		if row >= 0:
			set_value(row, not value(row))
			changed.emit()
	queue_redraw()


## The row whose arrows, name or value lie under a point, or -1.
func _row_at(at: Vector2) -> int:
	for row in ROWS.size():
		var line := Rect2(LABEL_X, ROW_Y + ROW_STEP * row - 2.0, ARROW_X + ARROW.x - LABEL_X, 24)
		if line.has_point(at):
			return row
	return -1


func _arrow(row: int, up: bool) -> Rect2:
	return Rect2(Vector2(ARROW_X, ROW_Y + ROW_STEP * row + (-2.0 if up else 9.0)), ARROW)


func _accept() -> void:
	GraphicsOptions.save()
	StatusLine.keep_choice()
	RemakeOptions.save()
	# The remake's own board clicks as the sound board's tick and cross do (0xe85eb, 0xe864f).
	Voices.ui()
	visible = false
	closed.emit()


func _cancel() -> void:
	for row in _before.size():
		set_value(row, bool(_before[row]))
	Voices.ui()
	visible = false
	closed.emit()


## Under the mouse the arrows take the bright frame and the tick and cross their GCOMMS_lit frame,
## as on the sound board.
func _arrow_icon(row: int, up: bool) -> Texture2D:
	var index := (0 if up else 1) + (0 if _arrow(row, up).has_point(_hover) else 2)
	return Style.sheet_region("res://assets/ui/arrows.png", index, Vector2i(ARROW), 4)


## The pictures are fetched as the board draws, so a switch of "Grafikk" here shows on it at once.
func _draw() -> void:
	if _face == null:
		return
	# The picture down to the strip's foot, then again from the strip's top, so the strip comes twice.
	var panel := Style.art("res://assets/menu/sound.png")
	var top := Rect2(Vector2.ZERO, Vector2(PANEL_SIZE.x, STRIP.y))
	var strip := Rect2(Vector2(0, STRIP.x), Vector2(PANEL_SIZE.x, STRIP.y - STRIP.x))
	var rest := Rect2(Vector2(0, STRIP.x), Vector2(PANEL_SIZE.x, PANEL_SIZE.y - STRIP.x))
	draw_texture_rect_region(panel, Rect2(PANEL_AT, top.size), top)
	var below := STRIP.y
	for _more in ROWS.size() - 6:
		draw_texture_rect_region(panel, Rect2(PANEL_AT + Vector2(0, below), strip.size), strip)
		below += strip.size.y
	draw_texture_rect_region(panel, Rect2(PANEL_AT + Vector2(0, below), rest.size), rest)
	draw_string(_title.font, TITLE.position + Vector2(0, 17), GameText.ui("Settings"), HORIZONTAL_ALIGNMENT_CENTER, TITLE.size.x, _title.px)
	for row in ROWS.size():
		var y := ROW_Y + ROW_STEP * row + 13.0
		draw_string(_face.font, Vector2(LABEL_X, y), GameText.ui(str(ROWS[row][0])), HORIZONTAL_ALIGNMENT_LEFT, -1, _face.px)
		draw_string(_face.font, Vector2(VALUE.position.x, y), word(row, value(row)), HORIZONTAL_ALIGNMENT_RIGHT, VALUE.size.x - 2.0, _face.px)
		for up in [true, false]:
			draw_texture_rect(_arrow_icon(row, up), _arrow(row, up), false)
	for pair in [[6, TICK], [7, CROSS]]:
		var rect: Rect2 = pair[1]
		draw_texture_rect(Style.gcomms_icon(int(pair[0]), rect.has_point(_hover)), rect, false)

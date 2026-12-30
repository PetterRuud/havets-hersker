extends Control

## FUN_00051b90, the Siegerliste on LBACK1.PIC: five records from y 120, 60 apart. The first
## line has the place at x 65, the name at 101, the rank at 325 and the points at 455; the
## second the goal at 101, the years at 325 and the level at 455. The new record's place is
## ">>>". The strips along the top and bottom move one row, and go on while held; the side
## strips and Escape leave.

signal closed

const SIZE := Vector2(640, 480)
const ROW_Y := 120.0
const ROW_STEP := 60.0
const SECOND_LINE := 21.0
const BASELINE := 15.0
const PLACE_X := 65.0
const NAME_X := 101.0
const RANK_X := 325.0
const SCORE_X := 455.0
const UP := Rect2(32, 0, 576, 16)
const DOWN := Rect2(32, 464, 576, 16)
# FUN_000512b0: the name in font 6, the rest in font 12.
const FONT_NAME := 6
const FONT_REST := 12

var records: Array = []
## The first row, from 1, and the record just added, 0 for none.
var top := 1
var marked := 0
var _font: Font
var _back: Texture2D
## Seen on the real game (2026-11-09, twelve records): a press moves one row, and a held strip
## goes on at about ten rows a second with no wait first. -1 up, 1 down, 0 none.
const HOLD_STEP := 0.1
var _held := 0
var _held_time := 0.0


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false


func open(record: Dictionary = {}) -> void:
	records = HallOfFame.entries()
	marked = 0 if record.is_empty() else HallOfFame.place_of(records, record)
	top = HallOfFame.first_row(marked)
	_font = GFont.numbered(FONT_NAME).font
	_back = Style.art(GameText.own("res://assets/menu/hall.png"))
	visible = true
	if is_inside_tree():
		grab_focus()
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			click(event.position)
			_held = -1 if UP.has_point(event.position) else (1 if DOWN.has_point(event.position) else 0)
			_held_time = 0.0
		else:
			_held = 0
		accept_event()
	elif event is InputEventMouseMotion and _held != 0 and not (UP if _held < 0 else DOWN).has_point(event.position):
		_held = 0
	elif event is InputEventKey and event.is_pressed() and (event as InputEventKey).keycode == KEY_ESCAPE:
		_close()
		accept_event()


func click(at: Vector2) -> void:
	if UP.has_point(at):
		top = maxi(1, top - 1)
	elif DOWN.has_point(at):
		top = mini(HallOfFame.last_first_row(records.size()), top + 1)
	elif at.x < UP.position.x or at.x >= UP.end.x:
		_close()
	queue_redraw()


func _process(delta: float) -> void:
	hold_step(delta)


## A held strip steps a row each HOLD_STEP.
func hold_step(delta: float) -> void:
	if _held == 0 or not visible:
		return
	_held_time += delta
	while _held_time >= HOLD_STEP:
		_held_time -= HOLD_STEP
		click(UP.get_center() if _held < 0 else DOWN.get_center())


## Leaving the hall clicks (0xd4d95); its strips do not.
func _close() -> void:
	Voices.ui()
	_held = 0
	visible = false
	closed.emit()


func _draw() -> void:
	if _font == null:
		return
	draw_rect(Rect2(-2000, -2000, 4640, 4480), Color.BLACK)
	draw_texture(_back, Vector2.ZERO)
	for row in HallOfFame.ROWS:
		var place := top + row
		var y := ROW_Y + ROW_STEP * row
		_text(PLACE_X, y, ">>>" if place == marked else "%d." % place)
		if place > records.size():
			_text(NAME_X, y, GameText.text("MAIN", "kein Eintrag"))
			continue
		var record: Dictionary = records[place - 1]
		_text(NAME_X, y, HallOfFame.shown_name(record), FONT_NAME)
		# FUN_00051180: MAIN [Titel0..7], the bar's words.
		_text(RANK_X, y, GameText.text("MAIN", "Titel%d" % clampi(int(record["rank"]), 0, 7)), FONT_REST, false)
		_text(SCORE_X, y, GameText.ui("%d Pts") % int(record["score"]))
		y += SECOND_LINE
		var x := NAME_X
		for part: Array in goal_parts(record):
			x = _text(x + float(part[0]), y, str(part[1]), FONT_REST, false)
		var start := int(record["start_year"])
		_text(RANK_X, y, "%d-%d" % [start, start + int(record["months"]) / 12])
		_text(SCORE_X, y, str(Balance.LEVEL_NAMES[clampi(int(record["level"]), 0, 4)]))


## The goal in MAIN's words, [Ziel0..2] and [Million], as 1.3 0xd4370 (FUN_00050f30) writes it: each part
## with the pixels between it and the one before.
static func goal_parts(record: Dictionary) -> Array:
	var goal := clampi(int(record["goal"]), 0, 2)
	var word := GameText.text("MAIN", "Ziel%d" % goal)
	match goal:
		Balance.GOAL_PORTS:
			return [[0, str(int(record["goal_value"]))], [4, word]]
		Balance.GOAL_WEALTH:
			return [[0, word], [14, str(int(record["goal_value"]) / 1000000)], [2, GameText.text("MAIN", "Million")]]
	return [[0, word]]


## The glyphs carry their own colours, so they are drawn white. Gives the x where the text ends.
func _text(x: float, y: float, text: String, number := FONT_REST, own := true) -> float:
	var face := GFont.numbered(number)
	var said := tr(text) if own else text
	draw_string(face.font, Vector2(x, y + BASELINE), said, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px, Color.WHITE)
	return x + face.font.get_string_size(said, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x

class_name ObjectList
extends TextureRect

## FUN_000995d0: the list of what stands at a clicked object, PPANEL chunk 10. It opens only when
## something else is there. FUN_00098c40 lays out five rows of 108 x 24 from (55, 15), and
## FUN_00099030 puts each owner's flag at (24, 16) and the name in the row. With more than five
## objects the arrows at (168, 8) and (168, 116) scroll. A click on a row opens that object's
## board and the list stays (0x99a90); the row already open does nothing.

signal picked(kind: String, id: String)
## The arrows click (FUN_0012efb0 at 0x98ea7, 0x98edf, 0x9931a, 0x99341).
signal clicked

const ROWS := 5
const ROW_AT := Vector2(55, 15)
const ROW_SIZE := Vector2(108, 24)
const FLAG_AT := Vector2(24, 16)
const UP_AT := Vector2(168, 8)
const DOWN_AT := Vector2(168, 116)
const ARROW := Vector2(24, 24)

var entries: Array = []
var current := ""
var first := 0
var _rows: Array = []
var _lit_row := -1
var _flags: Array = []
var _up: TextureRect
var _down: TextureRect


func _init() -> void:
	texture = Style.art("res://assets/map/object_panel.png")
	mouse_filter = Control.MOUSE_FILTER_STOP
	for row in ROWS:
		var flag := TextureRect.new()
		flag.position = FLAG_AT + Vector2(0, row * ROW_SIZE.y)
		flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(flag)
		_flags.append(flag)
		var label := Label.new()
		label.position = ROW_AT + Vector2(4, row * ROW_SIZE.y)
		label.size = ROW_SIZE - Vector2(8, 0)
		label.clip_text = true
		label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label(label, 13)
		add_child(label)
		_rows.append(label)
	_up = _arrow(16, UP_AT)
	_down = _arrow(17, DOWN_AT)


## GCOMMS frames 16 and 17 (0x98c94, 0x98d13).
func _arrow(frame: int, at: Vector2) -> TextureRect:
	var arrow := TextureRect.new()
	arrow.texture = Style.gcomms_icon(frame)
	arrow.position = at
	arrow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(arrow)
	return arrow


## Each entry is {"kind": "fleet" or "port", "id", "name", "owner"}.
func open(items: Array, open_id: String) -> void:
	# A switch of "Grafikk" mid-game shows: the board's pictures for the look now on (Style.redress).
	Style.redress(self)
	entries = items
	current = open_id
	first = 0
	refresh()
	visible = true


func refresh() -> void:
	for row in ROWS:
		var index := first + row
		var shown := index < entries.size()
		_rows[row].text = str(entries[index]["name"]) if shown else ""
		_flags[row].texture = Style.sheet_region(Balance.flag_sheet("_small"), Balance.flag_frame(str(entries[index]["owner"])), Vector2i(20, 15), 12) if shown else null
	_up.visible = entries.size() > ROWS
	_down.visible = entries.size() > ROWS


## The row under the mouse lights, font 0 to 1 (FUN_000dd750). The chosen row stays plain on the
## real game.
func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		_light_row(-1)


func row_at(at: Vector2) -> int:
	for row in ROWS:
		if first + row < entries.size() and Rect2(ROW_AT + Vector2(0, row * ROW_SIZE.y), ROW_SIZE).has_point(at):
			return row
	return -1


func _light_row(lit: int) -> void:
	if lit == _lit_row:
		return
	_lit_row = lit
	for row in ROWS:
		Style.label_font(_rows[row], 1 if row == lit else 0)


func scroll(by: int) -> void:
	first = clampi(first + by, 0, maxi(0, entries.size() - ROWS))
	refresh()


func click(at: Vector2) -> void:
	if entries.size() > ROWS and Rect2(UP_AT, ARROW).has_point(at):
		scroll(-1)
		clicked.emit()
		return
	if entries.size() > ROWS and Rect2(DOWN_AT, ARROW).has_point(at):
		scroll(1)
		clicked.emit()
		return
	if not Rect2(ROW_AT, Vector2(ROW_SIZE.x, ROW_SIZE.y * ROWS)).has_point(at):
		return
	var index := first + int((at.y - ROW_AT.y) / ROW_SIZE.y)
	if index >= entries.size() or str(entries[index]["id"]) == current:
		return
	current = str(entries[index]["id"])
	refresh()
	picked.emit(str(entries[index]["kind"]), current)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_light_row(row_at(event.position))
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_LEFT:
			click(event.position)
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP:
			scroll(-1)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			scroll(1)
		accept_event()

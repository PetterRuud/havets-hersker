extends Control

## FUN_00015fc0 and FUN_00014f00, the month's statement at the human's round start (0xa98d4), when
## the Finanzen option is on. FPANEL at (108, 78) on a 640 x 480 widget. The rows start at +40,
## +25, with the figures in an 80-wide box from +307. A click, Escape, Space or Enter closes it:
## the board's full-screen widget has the key 0x1b (1.3 0xdcaf4), and its left click or that key
## (event 6, 0x1c248) closes it, as Space and Enter do (0xdcbd7).

signal closed
## 1.3 0xdcb93..0xdcbce: event 7 on the panel opens the book at Finanzen (topic 8, "finances"), on
## the full-screen widget beside it at topic 1, Spielziel ("goal"). The statement stays up under the
## book (under_book) and is there again when the book is left (come_back).
signal book_wanted(topic: String)

const SIZE := Vector2(640, 480)
const PANEL_AT := Vector2(108, 78)
const LEFT := 40.0
const TOP := 25.0
const FIGURE_X := 307.0
## Measured on the real game: the coin ends at 482, 13 short of the box's edge.
const FIGURE_W := 67.0
const TITLE_DROP := 33.0
const LINE_DROP := 20.0
const LINE_GAP := 4.0
const LINE_W := 335.0
const ROW := 18.0
const HEAD_GAP := 22.0

var _panel: TextureRect
## The book is up over the statement. 1.3 0xdcb93 and 0xdcbb5 call the book's opener 0xfb930 from
## the statement's own loop (0xdcc50) and set no close flag (+0x1fe); 0xfb930 copies both screen
## pages (0x1a380) and the palette (0x6bfe0), runs the book (0xface0) and puts them back (0x1a400,
## 0x6be40), so the loop goes on with the statement as it was.
var under_book := false


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	_panel = TextureRect.new()
	_panel.texture = Style.art("res://assets/map/finance_panel.png")
	_panel.texture_filter = TEXTURE_FILTER_NEAREST
	_panel.position = PANEL_AT
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_panel)


func open(statement: Dictionary) -> void:
	# A switch of "Grafikk" mid-game shows: the board's pictures for the look now on (Style.redress).
	Style.redress(self)
	for child in _panel.get_children():
		child.queue_free()
	var y := TOP
	_text(GameText.text("MAIN", "Monatsabrechnung"), Rect2(0, y, _panel.texture.get_width(), 24), HORIZONTAL_ALIGNMENT_CENTER, 2)
	y += TITLE_DROP
	_row(GameText.text("MAIN", "Kapital"), "", int(statement.get("capital", 0)), y)
	y += LINE_DROP
	_line(y)
	y += LINE_GAP
	_head("Nachtrag", str(statement.get("last_month", "")), y)
	y += ROW
	for nation in statement.get("protection_by", {}).keys():
		_row("%s %s" % [GameText.text("MAIN", "Protektion durch"), str(nation)], "+", int(statement["protection_by"][nation]), y)
		y += ROW
	# [Gebuehren] reads "Lønninger" in 1.3, and the real game shows that word here too.
	_row(GameText.text("MAIN", "Gebuehren"), "+", int(statement.get("fees", 0)), y)
	y += ROW
	_row(GameText.text("MAIN", "Lagerhausverkauf"), "+", int(statement.get("warehouse", 0)), y)
	y += ROW
	_row(GameText.text("MAIN", "Anteil Piratenbeute"), "+", int(statement.get("pirates", 0)), y)
	y += HEAD_GAP
	_head("Laufende Ausgaben", str(statement.get("month", "")), y)
	y += ROW
	_row(GameText.text("MAIN", "Produktionskosten"), "-", int(statement.get("production", 0)), y)
	y += ROW
	_row(GameText.text("MAIN", "Soldausgaben"), "-", int(statement.get("wages", 0)), y)
	y += HEAD_GAP
	_head("Laufende Einnahmen", str(statement.get("month", "")), y)
	y += ROW
	_row(GameText.text("MAIN", "Steuern"), "+", int(statement.get("taxes", 0)), y)
	y += ROW
	_row(GameText.text("MAIN", "Protektion Koenig"), "+", int(statement.get("king", 0)), y)
	y += 19.0
	_line(y)
	y += LINE_GAP
	_row("", "=", int(statement.get("total", 0)), y)
	visible = true


func close() -> void:
	if visible or under_book:
		visible = false
		under_book = false
		closed.emit()


## The statement is up, or waits under the book.
func is_up() -> bool:
	return visible or under_book


## The book over the statement was left: the statement is there again and waits for its close.
func come_back() -> void:
	if under_book:
		under_book = false
		visible = true


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
		var on_panel := _panel.get_rect().has_point(event.position)
		# The book covers the whole screen; the statement goes under it, not away.
		under_book = true
		visible = false
		accept_event()
		book_wanted.emit("finances" if on_panel else "goal")
		return
	if event is InputEventMouseButton and event.pressed:
		# 1.3 0xdcb63 (event 6 on the panel) and 0xdcb83 (on the full-screen widget): the click,
		# 0x9d900, then the close flag.
		Voices.ui()
		close()


func _unhandled_key_input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if visible and event.is_pressed() and (event.is_action("ui_accept") or key.keycode in [KEY_SPACE, KEY_ESCAPE]):
		# Escape is the full-screen widget's key (0x1b, event 6), so it clicks (0xdcb83); Space and
		# Enter set the close flag without it (0xdcbd7..0xdcbe7).
		if key.keycode == KEY_ESCAPE:
			Voices.ui()
		close()
		get_viewport().set_input_as_handled()


## The original's widget is the whole 640 x 480 screen. The remake's own: in a window wider than
## 4:3 the board takes the margins beside it too, so a click there closes it as one on the
## picture does, and the chart under it gets nothing.
func _has_point(_point: Vector2) -> bool:
	return true


func _head(key: String, month: String, y: float) -> void:
	_text("%s %s:" % [GameText.text("MAIN", key), month], Rect2(LEFT, y, 347, 18), HORIZONTAL_ALIGNMENT_LEFT, 7)


func _row(label: String, sign_text: String, amount: int, y: float) -> void:
	_text(label, Rect2(LEFT, y, 260, 18), HORIZONTAL_ALIGNMENT_LEFT, 0)
	var shown := Balance.coin(amount)
	if sign_text != "":
		shown = "%s%s" % [sign_text, shown]
	_text(shown, Rect2(FIGURE_X, y, FIGURE_W, 18), HORIZONTAL_ALIGNMENT_RIGHT, 0)


func _line(y: float) -> void:
	var rule := ColorRect.new()
	rule.color = Color(0.25, 0.14, 0.05)
	rule.position = Vector2(LEFT, y)
	rule.size = Vector2(LINE_W, 1)
	rule.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel.add_child(rule)


func _text(line: String, rect: Rect2, align: int, font: int) -> void:
	var label := Label.new()
	label.text = line
	label.position = rect.position
	label.size = rect.size
	label.horizontal_alignment = align as HorizontalAlignment
	label.clip_text = true
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(label, font)
	_panel.add_child(label)

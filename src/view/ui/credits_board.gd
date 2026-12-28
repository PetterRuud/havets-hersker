extends Control

## FUN_000168a0, the credits: CR_BACK.PIC with text\credits.txt rising in a window from
## (140, 125), 275 high, under song 27. The digit at a line's head is its font. Any key or
## click ends it.

signal closed

const WINDOW := Rect2(140, 125, 360, 275)
const LINE := 18.0
## 0x166e2: the text rises 2 pixels whenever more than 1 hundredth has passed (0x1681c). The clock
## is DOS's (FUN_00117c30), which moves in BIOS ticks of 1/18.2 s, so that is 2 pixels a tick.
## Measured on the real game (DOSBox, 2026-11-07): 106 pixels in 2.91 s, 36.4 a second. A line
## opening with + or - would raise or lower the step within 1..10; CREDITS.TXT has none.
const SPEED := 2.0 * 18.2

## In the language they were last opened in: each edition has its own.
var lines: Array = read()
var scroll := 0.0
var _ready_to_draw := false
var _total := 0.0
var _back: Texture2D


func _init() -> void:
	size = Vector2(640, 480)
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false


static func read() -> Array:
	var own := OriginalTables.CREDITS_IN % GameText.language
	var found: Variant = JSON.parse_string(FileAccess.get_file_as_string(own if FileAccess.file_exists(own) else OriginalTables.CREDITS))
	return found if found is Array else []


func open() -> void:
	lines = read()
	_ready_to_draw = true
	_total = 0.0
	for line in lines:
		_total += float(GFont.numbered(int(line["font"])).px)
	_back = Style.art(GameText.own("res://assets/menu/credits.png"))
	scroll = 0.0
	visible = true
	if is_inside_tree():
		grab_focus()


func _process(delta: float) -> void:
	if not visible:
		return
	scroll += delta * SPEED
	if scroll > _total + WINDOW.size.y:
		close()
	queue_redraw()


func close() -> void:
	visible = false
	closed.emit()


func _gui_input(event: InputEvent) -> void:
	if (event is InputEventMouseButton and event.pressed) or (event is InputEventKey and event.is_pressed()):
		close()
		accept_event()


## FUN_00016770 (1.3 0x1241ae..0x1241ca): any key, Escape among them, a left or a right click ends
## the credits. A key comes to _gui_input only while the board holds the focus.
func _unhandled_key_input(event: InputEvent) -> void:
	if is_visible_in_tree() and event.is_pressed() and not event.is_echo():
		close()
		get_viewport().set_input_as_handled()


## The remake's own: in a window wider than 4:3 a click in the margins ends them too.
func _has_point(_point: Vector2) -> bool:
	return true


func _draw() -> void:
	if not _ready_to_draw:
		return
	draw_rect(Rect2(-2000, -2000, 4640, 4480), Color.BLACK)
	draw_texture(_back, Vector2.ZERO)
	# FUN_00016ac0: each line in its own font, and as high as that font.
	var y := WINDOW.end.y - scroll
	for line in lines:
		var face := GFont.numbered(int(line["font"]))
		y += float(face.px)
		if y < WINDOW.position.y + float(face.px) or y > WINDOW.end.y or str(line["text"]) == "":
			continue
		draw_string(face.font, Vector2(WINDOW.position.x, y), heading(str(line["text"])), HORIZONTAL_ALIGNMENT_CENTER, WINDOW.size.x, face.px, Color.WHITE)


## A line of the Norwegian edition's CREDITS.TXT in English: a heading has it in en_own.json's CREDITS, by
## the Norwegian line; names, and the other editions' lines, stay as they are.
static func heading(line: String) -> String:
	var said := GameText.text("CREDITS", line)
	return said if said != "" else str(TranslationServer.translate(line))

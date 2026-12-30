extends Control

## FUN_00052b50, the Chronik at the start of a round, for a month HISTORY.TXT has: CPANEL at
## (105, 149) with its globe, or the month's CPIC at (149, 206) from HISTPIC.INI, the title,
## and the text in a 270 x 108 window at (259, 200). Text too long for it waits 8 s and then
## rises a pixel every 0.11 s (FUN_00052a40; the timer counts hundredths). A click or a key
## ends it, and the speech with it.

signal closed

const PANEL_AT := Vector2(105, 149)
const PICTURE_AT := Vector2(149, 206)
const PICTURE := Vector2(98, 97)
const TEXT := Rect2(259, 200, 270, 108)
const TITLE_AT := Vector2(259, 190)
const LINE := 17.0
const SCROLL_WAIT := 8.0
const SCROLL_STEP := 0.11
## FUN_000521a0's two widgets: GCOMMS chunk 5 frames 12 and 13, 17 x 11. Nothing in the loop
## reads them, so they are only drawn.
const ARROW := Vector2(17, 11)
const ARROW_UP_AT := Vector2(132, 298)
const ARROW_DOWN_AT := Vector2(208, 285)

var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/chronicle.json"))
var title := ""
var lines: PackedStringArray = []
var picture := -1
var scroll := 0.0
var _time := 0.0
var _font: Font
var _px := 18
var _title: GFont.Face
var _panel: Texture2D
var _pictures: Texture2D
var _arrows: Texture2D


func _init() -> void:
	size = Vector2(640, 480)
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false


## FUN_00052560: the page of a month, empty when it has none. January 1540 has the discoveries.
func entry_for(year: int, month: int) -> Dictionary:
	if year == 1540 and month == 1:
		return {"title": _said("bis 1550", str(data["first_title"])), "text": _said("Vorgeschichte", str(data["first"])), "picture": -1, "voice": "", "lines": true}
	var entry: Dictionary = data["entries"].get("%02d.%d" % [month, year], {})
	if entry.is_empty():
		return {}
	var page := entry.duplicate()
	page["title"] = _said("Das Jahr", str(data["title"])).replace("#", str(year))
	page["text"] = _said("%02d.%d" % [month, year], str(page.get("text", "")))
	return page


var _globe: FilmLoop
## The look the globe's film was started in.
var _globe_look := false
var _globe_plays := false


func open(page: Dictionary) -> void:
	# FUN_00052560: the title in font 2, the text in font 0.
	var face := GFont.numbered(0)
	_font = face.font
	_px = face.px
	_title = GFont.numbered(2)
	_panel = Style.art("res://assets/chronicle/panel.png")
	# 0x523a0: the globe turns at +45, +57 on the panel. One globe for the board, made on the
	# first page and played again on the next, and started again when "Grafikk" was switched since,
	# for ny's own film (FilmStrip.path_for).
	if _globe == null:
		_globe = FilmLoop.new()
		add_child(_globe)
		_globe_look = not GraphicsOptions.scenes
	if _globe_look != GraphicsOptions.scenes:
		_globe_look = GraphicsOptions.scenes
		_globe_plays = _globe.play("globe", PANEL_AT + Vector2(45, 57))
	picture = int(page["picture"])
	# 1.3 0xdf186, 0xdec21: a month with a picture (0xded90) has no globe over it. 1.0 plays it all the same.
	_globe.visible = _globe_plays and picture < 0
	_pictures = Style.art("res://assets/chronicle/pics.png")
	_arrows = Style.art("res://assets/menu/sound_arrows.png")
	title = str(page["title"])
	lines = str(page["text"]).split("\n") if bool(page.get("lines", false)) else _wrap(str(page["text"]))
	scroll = 0.0
	_time = 0.0
	visible = true
	if is_inside_tree():
		grab_focus()
	queue_redraw()


func _wrap(text: String) -> PackedStringArray:
	var out := PackedStringArray()
	var line := ""
	for word in text.split(" "):
		var longer := word if line == "" else line + " " + word
		if _font.get_string_size(longer, HORIZONTAL_ALIGNMENT_LEFT, -1, _px).x > TEXT.size.x and line != "":
			out.append(line)
			line = word
		else:
			line = longer
	out.append(line)
	return out


func _process(delta: float) -> void:
	if not visible:
		return
	_time += delta
	var most := maxf(0.0, lines.size() * LINE - TEXT.size.y)
	if _time > SCROLL_WAIT and scroll < most:
		scroll = minf(most, (_time - SCROLL_WAIT) / SCROLL_STEP)
		queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if (event is InputEventMouseButton and event.pressed) or (event is InputEventKey and event.is_pressed()):
		# 1.3 0xdf409 (in 0xdf310, 1.0 FUN_00052b50): the loop's end clicks (0x9d900).
		Voices.ui()
		close()
		accept_event()


## 0xdf3e9..0xdf402 (1.3): the loop ends on any key, Escape among them, or a left click. A key
## comes to _gui_input only while the board holds the focus, so it is taken here too.
func _unhandled_key_input(event: InputEvent) -> void:
	if is_visible_in_tree() and event.is_pressed() and not event.is_echo():
		Voices.ui()
		close()
		get_viewport().set_input_as_handled()


## The original's loop takes a click anywhere on its 640 x 480 screen. The remake's own: in a window
## wider than 4:3 the margins beside it are the board's too, and nothing under them acts.
func _has_point(_point: Vector2) -> bool:
	return true


func close() -> void:
	visible = false
	closed.emit()


func _draw() -> void:
	if _font == null:
		return
	draw_texture(_panel, PANEL_AT)
	if picture >= 0:
		draw_texture_rect_region(_pictures, Rect2(PICTURE_AT, PICTURE), Rect2(Vector2(picture * PICTURE.x, 0), PICTURE))
	draw_texture_rect_region(_arrows, Rect2(ARROW_UP_AT, ARROW), Rect2(Vector2.ZERO, ARROW))
	draw_texture_rect_region(_arrows, Rect2(ARROW_DOWN_AT, ARROW), Rect2(Vector2(ARROW.x, 0), ARROW))
	draw_string(_title.font, TITLE_AT, tr(title), HORIZONTAL_ALIGNMENT_LEFT, TEXT.size.x, _title.px)
	for index in lines.size():
		var y := TEXT.position.y + LINE * (index + 1) - scroll
		if y >= TEXT.position.y + 8.0 and y <= TEXT.end.y:
			draw_string(_font, Vector2(TEXT.position.x, y), tr(lines[index]), HORIZONTAL_ALIGNMENT_LEFT, -1, _px)


## HISTORY.TXT in the language. The entries it lacks stay German, from chronicle.json.
func _said(key: String, german: String) -> String:
	var text := GameText.text("HISTORY", key)
	return text if text != "" else german

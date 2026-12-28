class_name FirstHelp
extends Control

## FUN_00022c80, the Einstiegshilfe: each tip of FIRST.TXT shows once, ever. The original keeps the
## ones seen in data\first.dat; the remake in user://. FUN_000231e0 draws GPANELFH, 427 x 265,
## centred 30 above the middle: [First Help] in font 2 at +15, +0x4c, the text in font 0 under it.
## A click or a key closes it. The remake's own first word (INTRODUCTION, issue #88) comes on the start menu
## before any other and says where the introduction is.

static var file_path := UserFiles.at("first_help.txt")
const AT := Vector2(106, 77)
const MARGIN := 15.0
const TOP := 0x4c
const GAP := 0x1e
const INTRODUCTION := "Introduction"
const INTRODUCTION_TEXT := "Welcome aboard! If you are new to the game, press F1. The help then shows you step by step how to buy your first ship and make money with it."

## Off in scripted runs; the game turns it on when it runs in a window.
var active := false
var _seen: PackedStringArray = []
var _queue: Array[String] = []
var _shown := ""
var _title: Label
var _text: Label


func _init() -> void:
	size = Vector2(640, 480)
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var board := TextureRect.new()
	board.texture = Style.art("res://assets/ui/first_help.png")
	board.texture_filter = TEXTURE_FILTER_NEAREST
	board.position = AT
	board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(board)
	_title = Label.new()
	GameText.keep(_title, "FIRST", "First Help")
	_title.position = AT + Vector2(MARGIN, TOP - 6)
	_title.size = Vector2(427 - MARGIN * 2.0, 24)
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(_title, 2)
	add_child(_title)
	_text = Label.new()
	_text.position = AT + Vector2(MARGIN + 6, TOP + GAP)
	_text.size = Vector2(427 - (MARGIN + 6) * 2.0, 150)
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	_text.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(_text, 0)
	add_child(_text)
	if FileAccess.file_exists(file_path):
		_seen = FileAccess.get_file_as_string(file_path).split("\n", false)


## FUN_00022de0.
func unseen(key: String) -> bool:
	return key not in _seen


## For one who has met no tip yet.
func introduce() -> void:
	if _seen.is_empty() and HelpBoard.ready_to_read():
		show_tip(INTRODUCTION)


## The tip's place in the help. 1.3 has one for them all.
func help_place() -> String:
	return INTRODUCTION if _shown == INTRODUCTION else "Einstiegshilfe"


## The introduction has been opened, so its word need not wait behind it.
func help_opened() -> void:
	if visible and _shown == INTRODUCTION:
		_next()


static func _said(key: String) -> String:
	return GameText.ui(INTRODUCTION_TEXT) if key == INTRODUCTION else GameText.text("FIRST", key)


func show_tip(key: String) -> void:
	if not active or not unseen(key) or _said(key) == "":
		return
	_seen.append(key)
	var file := FileAccess.open(file_path, FileAccess.WRITE)
	if file != null:
		file.store_string("\n".join(_seen))
	_queue.append(key)
	if not visible:
		_next()


func _next() -> void:
	if _queue.is_empty():
		visible = false
		return
	_shown = _queue.pop_front()
	_text.text = _said(_shown)
	visible = true


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		_next()
		accept_event()


func _unhandled_key_input(event: InputEvent) -> void:
	if visible and event.is_pressed():
		_next()
		get_viewport().set_input_as_handled()

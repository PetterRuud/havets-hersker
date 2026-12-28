extends Control

## The two boxes any screen can raise: FUN_000bafc0, the Pause key, and FUN_000ba860, Ctrl or Alt
## with Q or X. Both lay GRASTER, a one-pixel checker of palette entry 20, over the screen and stop
## the game. Pause shows [Pause] at y 225 and ends on any key; the quit box is the yes/no box.

signal quit_confirmed

const SIZE := Vector2(640, 480)
const RASTER := Color8(32, 28, 20)
const PAUSE_TEXT_AT := Rect2(0, 225, 640, 24)

var _word: Label
var _box: QuestionBox
var _pausing := false


func _init() -> void:
	size = SIZE
	process_mode = Node.PROCESS_MODE_ALWAYS
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var picture := Image.create(2, 2, false, Image.FORMAT_RGBA8)
	picture.set_pixel(0, 0, RASTER)
	picture.set_pixel(1, 1, RASTER)
	var raster := TextureRect.new()
	raster.texture = ImageTexture.create_from_image(picture)
	raster.texture_filter = TEXTURE_FILTER_NEAREST
	raster.texture_repeat = TEXTURE_REPEAT_ENABLED
	raster.stretch_mode = TextureRect.STRETCH_TILE
	raster.size = SIZE
	raster.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(raster)
	_word = Label.new()
	_word.text = "Pause"
	_word.position = PAUSE_TEXT_AT.position
	_word.size = PAUSE_TEXT_AT.size
	_word.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_word.mouse_filter = Control.MOUSE_FILTER_IGNORE
	# FUN_000bafc0 writes "Pause" in face 4.
	Style.label_font(_word, 4)
	add_child(_word)
	_box = QuestionBox.new()
	_box.answered.connect(_on_answer)
	add_child(_box)


func pause_game() -> void:
	if visible:
		return
	_pausing = true
	_word.visible = true
	_box.visible = false
	_open()


func ask_quit() -> void:
	if visible:
		return
	_pausing = false
	_word.visible = false
	_box.ask(GameText.text("INFO", "Quit"))
	_open()


func close() -> void:
	visible = false
	get_tree().paused = false


func _open() -> void:
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / SIZE.x, room.y / SIZE.y)
	scale = Vector2(fit, fit)
	position = (room - SIZE * fit) * 0.5
	visible = true
	get_tree().paused = true


func _on_answer(yes: bool) -> void:
	close()
	if yes:
		quit_confirmed.emit()


func _input(event: InputEvent) -> void:
	# A controller's buttons are clicks and keys (Gamepad): any of them ends the pause, as any key does.
	var pad: bool = event is InputEventMouseButton and event.device == Gamepad.DEVICE
	if visible and _pausing and (event is InputEventKey or pad) and event.is_pressed() and not event.is_echo():
		close()
		get_viewport().set_input_as_handled()

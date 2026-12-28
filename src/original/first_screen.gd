class_name FirstScreen
extends Control

## The remake's own: the screen before the first game, which asks for the player's copy of the original
## and makes from it what the game shows (OriginalImport), and then the sharp pictures of it
## (OriginalSharp), which the player need not wait for: the next start goes on with them. Nothing of the
## original's is there yet, so it has its own letters, and asks no screen, no Style and no text of the
## game's: those would keep that they found nothing. Its pictures are of "Grafikk: ny": the table beside the
## chart with a scroll on it (the owner's choice of four, 2026-12-28), the title and the planks
## (tools/comfyui/menu_ny/first_screen.py).

signal done

const INK := Color("3a2412")
const WOOD := Color("241509")
const RED := Color("96200f")
const CREAM := Color("f3d9a0")
const FONT := "res://assets/fonts/EBGaramond.ttf"
const TEXT_SIZE := 27
const BUTTON := Vector2(260, 58)
const LANGUAGE_BUTTON := Vector2(128, 40)
const LANGUAGE_SIZE := 24

const PICTURES := "res://assets/menu/ny/first/"
## The game's 640 x 480 in a window 900 high, which the pictures are made for, at four pixels a unit.
const UNIT := 1.875
const PIXELS := 4.0
## The scroll on the table, and on it the title and the room for the rest.
const SCROLL := Vector2(1042.5, 855)
const TITLE := Rect2(0, 84, 1042.5, 156)
const ROOM := Rect2(91, 262, 860, 508)
## The version, on the roll at its foot.
const VERSION := Rect2(91, 790, 860, 32)
const VERSION_SIZE := 20

const PLANK := "res://assets/ui/ny/plank.png"
## The picture has three boards, one above the other (tools/comfyui/ui/dialogs_ny.py). Of each, in units: the room
## round it for its shadow, and what of its ends and sides keeps its size.
const PLANK_BOARDS := 3
const PLANK_PAD := 6.0
const PLANK_ENDS := 12.0
const PLANK_SIDES := 9.0
## How light a plank is pressed. Under the mouse and with the keyboard on it only its text changes, as on the
## start menu.
const PRESSED := 0.8
## The languages that are not chosen: their planks are darker, and so are their names.
const OTHERS := 0.72
const GOLD := Color("ffc21f")
const DULL := Color("dcc697")

const FROM_YOURS := "The game takes its pictures, sounds and texts from your own copy of the original, version 1.3: Havets Hersker, Havets Vargar, Havets Herre or Merien Valtias."
const POINT := "Choose the disc, a folder with its files or an image of it (.iso or .cue), or drop it on this window."
const AGAIN := "This version makes more from your copy and has to read it once more."

const SMALL := "Your graphics card is drawing the pictures of your copy four times as large. This is done only once."
const LEAVE := "You can play now. The rest is then drawn the next time the game starts."

## Language -> its lines by their English.
var _lines := {}
## Each label and button with its English, to be written again when the language changes.
var _written := {}
var _title: TextureRect
var _tongues := {}
var _planks: CanvasTexture
var _version: Label
var _told: Label
var _point: Label
var _problem: Label
var _asking: Control
var _working: Control
var _doing: Label
var _stop: Button
var _bar: ProgressBar
var _first: Button
var _leave: Button
var _dialog: FileDialog
var _thread: Thread
var _import: OriginalImport
var _sharp: OriginalSharp
## The share done, set on the import's thread.
var _share := 0.0


func _init() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	for language in GameText.LANGUAGES:
		_lines[language] = GameText.interface_lines(language)
	theme = _look()
	var ground := ColorRect.new()
	ground.color = WOOD
	ground.set_anchors_preset(PRESET_FULL_RECT)
	add_child(ground)
	var table := _picture(self, "table.jpg", TextureRect.STRETCH_KEEP_ASPECT_COVERED)
	table.set_anchors_preset(PRESET_FULL_RECT)
	var sheet := Control.new()
	sheet.set_anchors_and_offsets_preset(PRESET_CENTER)
	sheet.offset_left = -SCROLL.x / 2.0
	sheet.offset_right = SCROLL.x / 2.0
	sheet.offset_top = -SCROLL.y / 2.0
	sheet.offset_bottom = SCROLL.y / 2.0
	add_child(sheet)
	_picture(sheet, "scroll.webp", TextureRect.STRETCH_SCALE).set_anchors_preset(PRESET_FULL_RECT)
	_title = _picture(sheet, "", TextureRect.STRETCH_KEEP_ASPECT_CENTERED)
	_title.position = TITLE.position
	_title.size = TITLE.size
	var column := VBoxContainer.new()
	column.position = ROOM.position
	column.size = ROOM.size
	column.add_theme_constant_override("separation", 26)
	sheet.add_child(column)
	_version = _line(sheet, "")
	_version.position = VERSION.position
	_version.size = VERSION.size
	_version.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_version.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_version.add_theme_font_size_override("font_size", VERSION_SIZE)
	_add_languages(column)
	_told = _line(column, FROM_YOURS)
	_point = _line(column, POINT)
	_problem = _line(column, "")
	_problem.add_theme_color_override("font_color", RED)
	# It takes the room that is left, so the buttons stay at the foot.
	_problem.size_flags_vertical = SIZE_EXPAND_FILL
	_problem.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var foot := Control.new()
	foot.custom_minimum_size.y = BUTTON.y
	column.add_child(foot)
	_asking = _row(foot)
	_first = _button(_asking, "Choose a folder", _choose.bind(FileDialog.FILE_MODE_OPEN_DIR))
	_button(_asking, "Choose a disc image", _choose.bind(FileDialog.FILE_MODE_OPEN_FILE))
	_leave = _button(_asking, "Quit", func() -> void: get_tree().quit())
	_working = _row(foot)
	_working.visible = false
	_doing = _line(_working, "Reading your copy …")
	_doing.autowrap_mode = TextServer.AUTOWRAP_OFF
	_doing.size_flags_vertical = SIZE_SHRINK_CENTER
	_bar = ProgressBar.new()
	_bar.max_value = 1.0
	_bar.show_percentage = false
	_bar.size_flags_horizontal = SIZE_EXPAND_FILL
	_bar.size_flags_vertical = SIZE_SHRINK_CENTER
	_bar.custom_minimum_size.y = 22
	_working.add_child(_bar)
	_stop = _button(_working, "Cancel", _cancel)


## Shown, it begins at once with a copy that is already pointed at: `given` on the command line, or the
## one an older import was made from.
func open(given := "") -> void:
	if not OriginalPack.about().is_empty():
		_write(_told, AGAIN)
	_say_in()
	get_window().files_dropped.connect(func(files: PackedStringArray) -> void: begin(files[0]))
	_first.grab_focus(true)
	var path := given if given != "" else OriginalCopy.known()
	if path != "":
		begin(path)


## Shown when the player wants another copy than the one the game was made from.
func open_again() -> void:
	_write(_leave, "Back to the game")
	_leave.pressed.disconnect(_leave.pressed.get_connections()[0]["callable"])
	_leave.pressed.connect(func() -> void:
		OriginalPack.load_made()
		done.emit())
	_say_in()
	get_window().files_dropped.connect(func(files: PackedStringArray) -> void: begin(files[0]))
	_first.grab_focus(true)


## Shown when the copy is read already and only the sharp pictures are left.
func open_sharp() -> void:
	_say_in()
	_sharpen()


func _sharpen() -> void:
	_write(_told, SMALL)
	_write(_point, LEAVE)
	_write(_doing, "Drawing the pictures …")
	_write(_stop, "Play now")
	_problem.add_theme_color_override("font_color", INK)
	_asking.visible = false
	_working.visible = true
	_stop.grab_focus(true)
	_share = 0.0
	_sharp = OriginalSharp.new()
	_thread = Thread.new()
	_thread.start(_sharp.run.bind(func(share: float) -> void: _share = share))


func begin(path: String) -> void:
	if _thread != null:
		return
	_problem.text = ""
	_share = 0.0
	_bar.value = 0.0
	_asking.visible = false
	_working.visible = true
	_import = OriginalImport.new()
	_thread = Thread.new()
	_thread.start(func() -> bool:
		return _import.run(OriginalCopy.open(path), ProjectSettings.globalize_path(OriginalPack.file()), func(share: float) -> void: _share = share))


func _process(_delta: float) -> void:
	if _thread == null:
		return
	if _sharp != null:
		_bar.value = _share
		if _sharp.left >= 0.0 and not _sharp.cancelled:
			_problem.text = _time_left(_sharp.left)
	# A stopped import runs through what is left of its list at once.
	elif not _import.cancelled:
		_bar.value = _share
	if _thread.is_alive():
		return
	var made: bool = _thread.wait_to_finish()
	_thread = null
	if _sharp != null:
		done.emit()
		return
	if made and ProjectSettings.load_resource_pack(OriginalPack.file()):
		if OriginalSharp.is_due():
			_sharpen()
		else:
			done.emit()
		return
	_asking.visible = true
	_working.visible = false
	_first.grab_focus(true)
	_say_problem()


func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		_cancel()


## The window may be closed in the midst of it.
func _exit_tree() -> void:
	_cancel()
	if _thread != null:
		_thread.wait_to_finish()
		_thread = null


func _cancel() -> void:
	if _import != null:
		_import.cancelled = true
	if _sharp != null:
		_sharp.cancelled = true


func _time_left(seconds: float) -> String:
	var minutes := roundi(seconds / 60.0)
	return _said("Less than a minute left") if seconds < 50.0 else _said("About a minute left") if minutes <= 1 else _said("About %d minutes left") % minutes


func _say_problem() -> void:
	_problem.text = "" if _import == null or _import.problem == "" else _said(_import.problem) % _import.about


func _choose(mode: FileDialog.FileMode) -> void:
	if _dialog == null:
		_dialog = FileDialog.new()
		_dialog.access = FileDialog.ACCESS_FILESYSTEM
		_dialog.use_native_dialog = true
		_dialog.dir_selected.connect(begin)
		_dialog.file_selected.connect(begin)
		add_child(_dialog)
	_dialog.file_mode = mode
	_dialog.title = _said("Choose a folder" if mode == FileDialog.FILE_MODE_OPEN_DIR else "Choose a disc image")
	_dialog.filters = [] if mode == FileDialog.FILE_MODE_OPEN_DIR else ["*.%s;%s" % [", *.".join(OriginalDisc.ENDINGS), _said("Disc images")]]
	_dialog.popup_centered_ratio(0.7)


## The game after it is in the language read here: the one given, or the one chosen before.
func _say_in(language := "") -> void:
	RemakeOptions.keep_language(language)
	for node: Control in _written:
		node.set("text", _said(_written[node]))
	_version.text = _said("Version %s") % NewerVersion.current()
	var own := PICTURES + "title_%s.webp" % GameText.language
	_title.texture = load(own if ResourceLoader.exists(own) else PICTURES + "title.webp")
	for of: String in _tongues:
		var chosen := of == GameText.language
		_on_plank(_tongues[of], 1.0 if chosen else OTHERS)
		(_tongues[of] as Button).add_theme_color_override("font_color", GOLD if chosen else DULL)
	_say_problem()


func _said(english: String) -> String:
	return str((_lines[GameText.language] as Dictionary).get(english, english))


func _write(node: Control, english: String) -> void:
	_written[node] = english
	node.set("text", _said(english))


func _line(into: Control, english: String) -> Label:
	var line := Label.new()
	line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	into.add_child(line)
	if english != "":
		_write(line, english)
	return line


func _row(into: Control) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.set_anchors_preset(PRESET_FULL_RECT)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 24)
	into.add_child(row)
	return row


func _button(into: Control, english: String, pressed: Callable) -> Button:
	var button := Button.new()
	button.custom_minimum_size = BUTTON
	button.pressed.connect(pressed)
	into.add_child(button)
	_on_plank(button)
	_write(button, english)
	return button


func _add_languages(into: Control) -> void:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	into.add_child(row)
	for language in GameText.LANGUAGES:
		var button := Button.new()
		button.text = GameText.LANGUAGE_NAMES[language]
		button.custom_minimum_size = LANGUAGE_BUTTON
		button.add_theme_font_size_override("font_size", LANGUAGE_SIZE)
		button.pressed.connect(func() -> void: _say_in(language))
		row.add_child(button)
		_tongues[language] = button


func _picture(into: Control, file: String, stretch: TextureRect.StretchMode) -> TextureRect:
	var picture := TextureRect.new()
	picture.texture = load(PICTURES + file) if file != "" else null
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = stretch
	picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	into.add_child(picture)
	return picture


## A row's buttons take the picture's three boards in turn.
func _on_plank(button: Button, light := 1.0) -> void:
	var board := button.get_index() % PLANK_BOARDS
	var plank := _plank(board, light)
	button.add_theme_stylebox_override("normal", plank)
	button.add_theme_stylebox_override("hover", plank)
	button.add_theme_stylebox_override("pressed", _plank(board, light * PRESSED))


func _plank(board: int, light: float) -> StyleBoxTexture:
	if _planks == null:
		var image := (load(PLANK) as Texture2D).get_image()
		if image.is_compressed():
			image.decompress()
		image.generate_mipmaps()
		var big := ImageTexture.create_from_image(image)
		big.set_size_override(Vector2(image.get_size()) / PIXELS * UNIT)
		_planks = CanvasTexture.new()
		_planks.diffuse_texture = big
		_planks.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var box := StyleBoxTexture.new()
	box.texture = _planks
	var size := Vector2(_planks.get_width(), _planks.get_height() / float(PLANK_BOARDS))
	box.region_rect = Rect2(Vector2(0, size.y * board), size)
	box.texture_margin_left = PLANK_ENDS * UNIT
	box.texture_margin_right = PLANK_ENDS * UNIT
	box.texture_margin_top = PLANK_SIDES * UNIT
	box.texture_margin_bottom = PLANK_SIDES * UNIT
	box.set_expand_margin_all(PLANK_PAD * UNIT)
	box.content_margin_left = 16
	box.content_margin_right = 16
	box.content_margin_top = 2
	box.content_margin_bottom = 4
	box.modulate_color = Color(light, light, light)
	return box


func _look() -> Theme:
	var look := Theme.new()
	look.default_font = load(FONT)
	look.default_font_size = TEXT_SIZE
	look.set_color("font_color", "Label", INK)
	look.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	look.set_color("font_color", "Button", CREAM)
	for state in ["font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		look.set_color(state, "Button", GOLD)
	look.set_color("font_outline_color", "Button", Color(WOOD, 0.8))
	look.set_constant("outline_size", "Button", 5)
	# As the boards' gauges.
	look.set_stylebox("background", "ProgressBar", _box(Color("4a2f1a"), WOOD, 2))
	var full := _box(Color("3cd230"), Color("0caa00"), 2)
	full.border_width_left = 0
	full.border_width_right = 0
	full.set_expand_margin_all(-2)
	look.set_stylebox("fill", "ProgressBar", full)
	return look


func _box(colour: Color, edge: Color, thick: int) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = colour
	box.border_color = edge
	box.set_border_width_all(thick)
	box.set_corner_radius_all(3)
	return box

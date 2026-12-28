class_name FirstScreen
extends Control

## The remake's own: the screen before the first game, which asks for the player's copy of the original
## and makes from it what the game shows (OriginalImport), and then the sharp pictures of it
## (OriginalSharp), which the player need not wait for: the next start goes on with them. Nothing of the original's is there yet, so it
## has its own letters and colours, and asks no screen, no Style and no text of the game's: those would
## keep that they found nothing.

signal done

const PAPER := Color("d9ba85")
const EDGE := Color("8a6338")
const INK := Color("3a2412")
const WOOD := Color("241509")
const PLANK := Color("8c5a33")
const PLANK_LIT := Color("a36c3f")
const PLANK_DARK := Color("6d4425")
const RED := Color("96200f")
const TITLE_FONT := "res://assets/fonts/IMFeENrm28P.ttf"
const FONT := "res://assets/fonts/EBGaramond.ttf"
const WIDE := 980.0
const MARGIN := 48
const TITLE_SIZE := 96
const TEXT_SIZE := 27
const BUTTON := Vector2(260, 58)

const FROM_YOURS := "The pictures, the sounds and the texts come from your own copy of Havets Hersker, the Norwegian version 1.3. The game reads it once and changes nothing in it."
const POINT := "Point at the disc, at a folder it is copied to or installed in, or at an image of it (.iso, or .cue with .bin). You can also drop it on this window."
const AGAIN := "This version of the game makes more from your copy and has to read it once more."

const SMALL := "The pictures in your copy are small. Your graphics card now draws them four times as large, which is done only once."
const LEAVE := "You can play at once if you like. The game then goes on with the rest the next time it starts."

var _norwegian := {}
## Each label and button with its English, to be written again when the language changes.
var _written := {}
var _told: Label
var _point: Label
var _problem: Label
var _asking: Control
var _working: Control
var _doing: Label
var _stop: Button
var _bar: ProgressBar
var _first: Button
var _dialog: FileDialog
var _thread: Thread
var _import: OriginalImport
var _sharp: OriginalSharp
## The share done, set on the import's thread.
var _share := 0.0


func _init() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	_norwegian = GameText.interface_lines()
	theme = _look()
	var ground := ColorRect.new()
	ground.color = WOOD
	ground.set_anchors_preset(PRESET_FULL_RECT)
	add_child(ground)
	var middle := CenterContainer.new()
	middle.set_anchors_preset(PRESET_FULL_RECT)
	add_child(middle)
	var paper := PanelContainer.new()
	paper.custom_minimum_size.x = WIDE
	middle.add_child(paper)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 22)
	paper.add_child(column)
	_add_languages(column)
	var title := Label.new()
	title.text = "Havets Hersker"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_override("font", load(TITLE_FONT))
	title.add_theme_font_size_override("font_size", TITLE_SIZE)
	column.add_child(title)
	_told = _line(column, FROM_YOURS)
	_point = _line(column, POINT)
	_problem = _line(column, "")
	_problem.add_theme_color_override("font_color", RED)
	# The same room whether there is a problem or not, so the buttons stay.
	_problem.custom_minimum_size.y = TEXT_SIZE * 1.4
	var foot := Control.new()
	foot.custom_minimum_size.y = BUTTON.y
	column.add_child(foot)
	_asking = _row(foot)
	_first = _button(_asking, "Choose a folder", _choose.bind(FileDialog.FILE_MODE_OPEN_DIR))
	_button(_asking, "Choose a disc image", _choose.bind(FileDialog.FILE_MODE_OPEN_FILE))
	_button(_asking, "Quit", func() -> void: get_tree().quit())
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
	_bar.custom_minimum_size.y = 26
	_working.add_child(_bar)
	_stop = _button(_working, "Cancel", _cancel)


## Shown, it begins at once with a copy that is already pointed at: `given` on the command line, or the
## one an older import was made from.
func open(given := "") -> void:
	if not OriginalPack.about().is_empty():
		_write(_told, AGAIN)
	_say_in(RemakeOptions.first_language())
	get_window().files_dropped.connect(func(files: PackedStringArray) -> void: begin(files[0]))
	_first.grab_focus()
	var path := given if given != "" else OriginalCopy.known()
	if path != "":
		begin(path)


## Shown when the copy is read already and only the sharp pictures are left.
func open_sharp() -> void:
	_say_in(RemakeOptions.first_language())
	_sharpen()


func _sharpen() -> void:
	_write(_told, SMALL)
	_write(_point, LEAVE)
	_write(_doing, "Drawing the pictures …")
	_write(_stop, "Play now")
	_problem.add_theme_color_override("font_color", INK)
	_asking.visible = false
	_working.visible = true
	_stop.grab_focus()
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
	_first.grab_focus()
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


## The game after it is in the language read here.
func _say_in(language: String) -> void:
	RemakeOptions.keep_language(language)
	for node: Control in _written:
		node.set("text", _said(_written[node]))
	_say_problem()


func _said(english: String) -> String:
	return str(_norwegian.get(english, english)) if GameText.language == GameText.LOCALE else english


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
	_write(button, english)
	return button


func _add_languages(into: Control) -> void:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_END
	into.add_child(row)
	for language in GameText.LANGUAGES:
		var button := Button.new()
		button.text = GameText.LANGUAGE_NAMES[language]
		button.pressed.connect(func() -> void: _say_in(language))
		row.add_child(button)


func _look() -> Theme:
	var look := Theme.new()
	look.default_font = load(FONT)
	look.default_font_size = TEXT_SIZE
	look.set_color("font_color", "Label", INK)
	var paper := _box(PAPER, EDGE, 3)
	paper.set_content_margin_all(MARGIN)
	paper.content_margin_top = 24
	look.set_stylebox("panel", "PanelContainer", paper)
	for state: Array in [["normal", PLANK], ["hover", PLANK_LIT], ["pressed", PLANK_DARK]]:
		var plank := _box(state[1], WOOD, 2)
		plank.content_margin_left = 18
		plank.content_margin_right = 18
		look.set_stylebox(state[0], "Button", plank)
	var focus := _box(Color.TRANSPARENT, PAPER, 2)
	focus.draw_center = false
	focus.set_expand_margin_all(-4)
	look.set_stylebox("focus", "Button", focus)
	for state in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		look.set_color(state, "Button", Color("f6e7c4"))
	look.set_stylebox("background", "ProgressBar", _box(Color("b8955f"), EDGE, 2))
	look.set_stylebox("fill", "ProgressBar", _box(PLANK, EDGE, 2))
	return look


func _box(colour: Color, edge: Color, thick: int) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = colour
	box.border_color = edge
	box.set_border_width_all(thick)
	box.set_corner_radius_all(3)
	return box

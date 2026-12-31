class_name UpdateBoard
extends Control

## The remake's own board on a newer version (NewerVersion), opened from the line on it at the foot of the start
## menu: the tick has the game put it in and start again (GameUpdate), the cross leaves it. Where it cannot be put
## in, or could not, the board says why, and the tick opens the page to download it from. It is on the parchment of
## a treaty offered (QuestionBox.ask_treaty, FUN_000bc730), with its places; the line to the release's page and
## the gauge of the download are the remake's.

signal closed
## The new version is in place and has been started, so the game has to end.
signal replaced

const TITLE := "Version %s is out"
const OFFER := "The game downloads it (%d MB), replaces %s with it and starts again."
const SAVE_FIRST := "Save your game first."
const ASK_PAGE := "Open the page to download it from?"
const LOADING := "Downloading the new version: %d %%"
const CHECKING := "Checking the new version ..."
const NEWS := "What is new ..."
const NEWS_AT := Rect2(173, 284, 200, 20)
const BAR := Rect2(173, 244, 318, 13)
const YES := Rect2(QuestionBox.OFFER_YES, Vector2(24, 24))
const NO := Rect2(QuestionBox.OFFER_NO, Vector2(24, 24))
## The gauge, as on the first screen.
const BAR_GROUND := Color("4a2f1a")
const BAR_EDGE := Color("241509")
const BAR_FULL := Color("3cd230")

## Set by the menu: a game waits behind it, and is lost where it is not saved.
var in_game := false
var update := GameUpdate.new()
var _text: Label
var _face: GFont.Face
var _title: GFont.Face
var _hover := Vector2(-1, -1)
## The tick opens the page and does not begin.
var _to_page := false
## The share done, or -1 while nothing is downloaded.
var _share := -1.0


func _init() -> void:
	size = QuestionBox.SCREEN
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false
	_text = Label.new()
	_text.position = QuestionBox.OFFER_TEXT.position - Vector2(0, 3)
	_text.size = QuestionBox.OFFER_TEXT.size
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_text)
	add_child(update)
	update.progress.connect(_show_share)
	update.failed.connect(_say_problem)
	update.looked.connect(func() -> void:
		if visible and not _to_page and not _is_under_way():
			_offer())
	update.installed.connect(func() -> void:
		update.restart()
		replaced.emit())


func open() -> void:
	_face = GFont.face_for(14)
	_title = GFont.numbered(2)
	Style.label(_text, 16)
	_text.add_theme_constant_override("line_spacing", -2)
	_share = -1.0
	var why := GameUpdate.problem(NewerVersion.file)
	visible = true
	if why == "":
		_offer()
		update.look(NewerVersion.file)
	else:
		_say_problem(why)
	if is_inside_tree():
		grab_focus()


func _offer() -> void:
	_to_page = false
	_text.text = GameText.ui(OFFER) % [maxi(1, roundi(update.size_of(NewerVersion.file) / 1e6)), NewerVersion.current()]
	if in_game:
		_text.text += " " + GameText.ui(SAVE_FIRST)
	queue_redraw()


func _say_problem(why: String) -> void:
	_share = -1.0
	_to_page = true
	_text.text = GameText.ui(why) + " " + GameText.ui(ASK_PAGE)
	queue_redraw()


func _show_share(share: float) -> void:
	_share = share
	_text.text = GameText.ui(CHECKING) if share >= 1.0 else GameText.ui(LOADING) % int(share * 100.0)
	queue_redraw()


func _is_under_way() -> bool:
	return _share >= 0.0


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover = event.position
		queue_redraw()
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		click(event.position)
		accept_event()
	elif event is InputEventKey and event.is_pressed():
		match (event as InputEventKey).keycode:
			KEY_ESCAPE:
				_leave()
			KEY_ENTER, KEY_KP_ENTER:
				_go_on()
		accept_event()


func click(at: Vector2) -> void:
	if YES.has_point(at):
		_go_on()
	elif NO.has_point(at):
		_leave()
	elif NEWS_AT.has_point(at):
		Voices.ui()
		OS.shell_open(NewerVersion.PAGE)


func _go_on() -> void:
	if _is_under_way():
		return
	Voices.ui()
	if _to_page:
		OS.shell_open(NewerVersion.PAGE)
		_close()
	else:
		_show_share(0.0)
		update.install(NewerVersion.file)


## Stops a download. While it is checked, which is soon over, there is no way back.
func _leave() -> void:
	if update.is_checking():
		return
	Voices.ui()
	update.cancel()
	_close()


func _close() -> void:
	visible = false
	closed.emit()


## As the original's boxes, it takes the margins of a wide window too.
func _has_point(_point: Vector2) -> bool:
	return true


func _draw() -> void:
	if _face == null:
		return
	draw_texture_rect(Style.art(QuestionBox.OFFER_PANEL), Rect2(QuestionBox.OFFER_AT, QuestionBox.OFFER_SIZE), false)
	draw_string(_title.font, QuestionBox.OFFER_TITLE.position + Vector2(0, 17), GameText.ui(TITLE) % NewerVersion.version, HORIZONTAL_ALIGNMENT_LEFT, -1, _title.px)
	if _is_under_way():
		draw_rect(BAR, BAR_EDGE)
		draw_rect(BAR.grow(-1), BAR_GROUND)
		draw_rect(Rect2(BAR.position + Vector2.ONE, Vector2((BAR.size.x - 2.0) * _share, BAR.size.y - 2.0)), BAR_FULL)
	var foot := NEWS_AT.position + Vector2(0, 14)
	draw_string(_face.font, foot, GameText.ui(NEWS), HORIZONTAL_ALIGNMENT_LEFT, -1, _face.px)
	if NEWS_AT.has_point(_hover):
		var wide := _face.font.get_string_size(GameText.ui(NEWS), HORIZONTAL_ALIGNMENT_LEFT, -1, _face.px).x
		draw_line(foot + Vector2(0, 2), foot + Vector2(wide, 2), Style.INK, 1.0)
	if not _is_under_way():
		draw_texture_rect(Style.gcomms_icon(6, YES.has_point(_hover)), YES, false)
	if not update.is_checking():
		draw_texture_rect(Style.gcomms_icon(7, NO.has_point(_hover)), NO, false)

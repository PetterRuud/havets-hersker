extends Control

## The Innstillinger board, opened from the start menu's plank at y 279, in three tabs: the game, the
## screen and the sound. The last is the original's Soundoptionen, whole (FUN_0001f6c0: DPANEL chunk 2,
## [DAudio], five planks, 36 apart, with the name at x 241, the value's right edge at 410 and GCOMMS chunk
## 5 frames 12 and 13, the arrows, at (421, y - 2) and (421, y + 9); the tick, GCOMMS 6, keeps the values,
## the cross, 7, and Escape put them back). The two others hold every choice the remake adds: "Grafikk"
## (GraphicsOptions), the window (WindowPlace, also F11), the status line (StatusLine, also F2), its own
## ways where the original does otherwise and the language (RemakeOptions). Until 2026-12-30 they had a
## board and a plank of their own, in the place of the original's Intro.
## The panel is the original's with the tabs' planks over its five, a plank's step taller (the import's
## `_with_tabs`; ny's from dialogs_ny.py), a picture for each tab. Every tab is kept by the tick and put back
## by the cross, whichever is open.
## A click on a row's arrows, name or value turns it to its next value, on the lower arrow to the one
## before; a volume has its arrows alone, as the original's. A hint on each row says what it does, and of the
## remake's own ways which value is the original's. The words are English keys (tools/ui_norwegian.txt), so the
## board turns to the other language as soon as that row is clicked.
## Beside the tick a line leads back to the first screen, to point at another copy (start.gd's SETUP):
## the game starts again there, so the line is left out while a game is being played. RecompLauncher has
## that choice on its own page, so there it is left out too.

signal closed
## A row was turned; the game answers with the click sound (FUN_0012efb0), and the menu redraws for
## "Grafikk" and the language.
signal changed
## The player wants another copy of the original (Start.again).
signal copy_wanted

const SIZE := Vector2(640, 480)
## The original's panel at (196, 108) and half the tabs' step up, so its middle stays where it was.
const PANEL_AT := Vector2(196, 90)
const PANEL := "res://assets/menu/settings_%s.png"
const TITLE := Rect2(239, 111, 200, 24)
const TAB_AT := Rect2(232, 141, 70, 25)
const TAB_STEP := 73.0
const ROW_Y := 182.0
const ROW_STEP := 36.0
const LABEL_X := 241.0
## The value's right edge is the original's (368 + 44 - 2); the box reaches left for "klassisk".
const VALUE := Rect2(342, 0, 70, 20)
const ARROW_X := 421.0
const ARROW := Vector2(17, 11)
const TICK := Rect2(389, 364, 24, 24)
const CROSS := Rect2(417, 364, 24, 24)
const COPY := "Another copy ..."
const COPY_HINT := "Point at another copy of the original, or one with more languages."
const COPY_AT := Rect2(241, 366, 140, 20)
const SHUT_TAB := Color(0.72, 0.69, 0.62)

const TABS := ["game", "screen", "sound"]
const TAB_NAMES := {"game": "Game", "screen": "Screen", "sound": "Sound"}
const ROWS := {
	"game": ["language", "right_click", "battle_route", "battle_speed", "new_versions"],
	"screen": ["graphics", "full_screen", "status_line", "battle_motion"],
	"sound": SoundOptions.ROWS,
}
## The remake's own rows: the name, the words for false and for true, English keys for ui_no.json, and one
## line in the game's hint (font 5, unwrapped), so it stays short. Without words a row takes the game's own
## [Aus] and [An], and the language each language's own name (GameText.LANGUAGE_NAMES).
const OWN := {
	"language": ["Language", [], "The game's language."],
	"right_click": ["Right click", ["none", "stop"], "Right click while setting a course. Original: none."],
	"battle_route": ["Battle route", ["dots", "line"], "A ship's route in battle. Original: dots."],
	"battle_speed": ["Battle speed", ["normal", "calm"], "The speed a battle starts at. Original: normal."],
	"new_versions": ["New versions", [], "Whether the game looks for a newer version of itself."],
	"graphics": ["Graphics", ["classic", "new"], "The original's pictures (classic) or drawn anew (new)."],
	"full_screen": ["Full screen", [], "The whole screen or a window (F11)."],
	"status_line": ["Status line", [], "A line at the foot on what a click did. Original: off."],
	"battle_motion": ["Battle motion", ["jumps", "smooth"], "How ships move in battle. Original: jumps."],
}
## The original's: [MAIN]'s name, and [MOUSE]'s hint (0x1f76c, 0x1f953, 0x1f97e).
const SOUND := {
	"effects": ["DSEffekte", "Lautstaerke_aendern"], "speech": ["DSSprache", "Lautstaerke_aendern"],
	"music": ["DSMusik", "Lautstaerke_aendern"], "clicks": ["DMouseClicks", "Mausklicks_aendern"],
	"ticks": ["DTimeTicks", "Ticken_aendern"],
}

## Set by the menu: a game waits behind it.
var in_game := false
## The tab open, which it opens at again.
var tab := "game"
var _before := {}
var _hover := Vector2(-1, -1)
var _face: GFont.Face
var _title: GFont.Face
var _held := false
var _held_at := Vector2.ZERO
var _wait := 0.0
var _pace := 0.12


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false


func _ready() -> void:
	# F11 turns the window while the board is up too.
	get_window().size_changed.connect(queue_redraw)


func open() -> void:
	_before = {}
	for name: String in TABS:
		for row: String in ROWS[name]:
			_before[row] = value(row)
	_face = GFont.face_for(14)
	_title = GFont.numbered(2)
	_held = false
	visible = true
	if is_inside_tree():
		grab_focus()
	queue_redraw()


## What a row has: a sound's own value, which of the languages there are, or 0 for false and 1 for true.
func value(row: String) -> Variant:
	match row:
		"language":
			return maxi(0, GameText.there().find(GameText.language))
		"right_click":
			return int(RemakeOptions.route_right_click)
		"battle_route":
			return int(RemakeOptions.battle_dashes)
		"battle_speed":
			return int(RemakeOptions.battle_calm)
		"battle_motion":
			return int(RemakeOptions.battle_smooth)
		"new_versions":
			return int(RemakeOptions.look_for_new)
		"graphics":
			return int(GraphicsOptions.scenes)
		"full_screen":
			return int(is_inside_tree() and WindowPlace.is_full(get_window()))
		"status_line":
			return int(StatusLine.enabled)
	return SoundOptions.values[row]


func set_value(row: String, to: Variant) -> void:
	match row:
		"language":
			GameText.set_language(GameText.there()[to])
		"right_click":
			RemakeOptions.route_right_click = to == 1
		"battle_route":
			RemakeOptions.battle_dashes = to == 1
		"battle_speed":
			RemakeOptions.battle_calm = to == 1
		"battle_motion":
			RemakeOptions.battle_smooth = to == 1
		"new_versions":
			RemakeOptions.look_for_new = to == 1
		"graphics":
			GraphicsOptions.scenes = to == 1
		"full_screen":
			if to != value(row):
				WindowPlace.set_full(get_window(), to == 1)
		"status_line":
			StatusLine.enabled = to == 1
		_:
			SoundOptions.values[row] = to
			SoundOptions.apply()


static func values(row: String) -> int:
	return GameText.there().size() if row == "language" else 2


static func name_of(row: String) -> String:
	return GameText.text("MAIN", SOUND[row][0]) if SOUND.has(row) else GameText.ui(OWN[row][0])


static func hint_of(row: String) -> String:
	return GameText.text("MOUSE", SOUND[row][1]) if SOUND.has(row) else GameText.ui(OWN[row][2])


## The word shown for a row's value.
static func word(row: String, of: Variant) -> String:
	if row == "language":
		return str(GameText.LANGUAGE_NAMES[GameText.there()[of]])
	if _is_volume(row):
		return "%d %%" % of
	if SOUND.has(row) or (OWN[row][1] as Array).is_empty():
		return GameText.text("MAIN", "An" if of else "Aus")
	return GameText.ui(OWN[row][1][of])


static func _is_volume(row: String) -> bool:
	return SoundOptions.BUSES.has(row)


func rows() -> Array:
	return ROWS[tab]


## Whether another copy can be shown here: only one the game made its own pictures of, not a checkout's.
func takes_copy() -> bool:
	return not in_game and not OriginalPack.about().is_empty() and not OS.get_cmdline_user_args().has(Start.PLAY)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover = event.position
		tooltip_text = _hint(event.position)
		queue_redraw()
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		# A held arrow of the sound's repeats and speeds up (0x190160).
		_held_at = event.position
		_held = event.pressed and tab == "sound"
		_wait = 0.4
		_pace = 0.12
		if event.pressed:
			click(event.position)
		accept_event()
	elif event is InputEventKey and event.is_pressed():
		match (event as InputEventKey).keycode:
			KEY_ESCAPE:
				_cancel()
			KEY_ENTER, KEY_KP_ENTER:
				_accept()
		accept_event()


func _process(delta: float) -> void:
	if not visible or not _held:
		return
	_wait -= delta
	if _wait > 0.0:
		return
	_pace = maxf(0.02, _pace * 0.9)
	_wait = _pace
	if _arrow_at(_held_at) != 0:
		click(_held_at)


func _hint(at: Vector2) -> String:
	if takes_copy() and COPY_AT.has_point(at):
		return GameText.ui(COPY_HINT)
	var row := _row_at(at)
	return hint_of(rows()[row]) if row >= 0 else ""


func click(at: Vector2) -> void:
	if TICK.has_point(at):
		_accept()
	elif CROSS.has_point(at):
		_cancel()
	elif takes_copy() and COPY_AT.has_point(at):
		_accept()
		copy_wanted.emit()
	elif _tab_at(at) >= 0:
		show_tab(TABS[_tab_at(at)])
	elif _row_at(at) >= 0:
		_turn(_row_at(at), _arrow_at(at))
	queue_redraw()


func show_tab(name: String) -> void:
	if name != tab:
		tab = name
		Voices.ui()
	queue_redraw()


func _turn(line: int, arrow: int) -> void:
	var row: String = rows()[line]
	if SOUND.has(row):
		if arrow == 0 and _is_volume(row):
			return
		SoundOptions.change(line, arrow >= 0)
	else:
		set_value(row, posmod(value(row) + (-1 if arrow < 0 else 1), values(row)))
	changed.emit()


func _tab_rect(index: int) -> Rect2:
	return Rect2(TAB_AT.position + Vector2(TAB_STEP * index, 0), TAB_AT.size)


func _tab_at(at: Vector2) -> int:
	for index in TABS.size():
		if _tab_rect(index).has_point(at):
			return index
	return -1


## The row whose arrows, name or value lie under a point, or -1.
func _row_at(at: Vector2) -> int:
	for line in rows().size():
		if Rect2(LABEL_X, ROW_Y + ROW_STEP * line - 2.0, ARROW_X + ARROW.x - LABEL_X, 24).has_point(at):
			return line
	return -1


func _arrow(line: int, up: bool) -> Rect2:
	return Rect2(Vector2(ARROW_X, ROW_Y + ROW_STEP * line + (-2.0 if up else 9.0)), ARROW)


## 1 on a row's upper arrow, -1 on its lower one, else 0.
func _arrow_at(at: Vector2) -> int:
	for line in rows().size():
		for up: bool in [true, false]:
			if _arrow(line, up).has_point(at):
				return 1 if up else -1
	return 0


## The tick clicks (0xe85eb) with the values as set; the cross (0xe864f) and Escape (0xe86b4) put
## the old values back first, so they click as the old MouseClicks says.
func _accept() -> void:
	SoundOptions.save()
	GraphicsOptions.save()
	StatusLine.keep_choice()
	RemakeOptions.save()
	_close()


func _cancel() -> void:
	for row: String in _before:
		set_value(row, _before[row])
	_close()


func _close() -> void:
	Voices.ui()
	_held = false
	visible = false
	closed.emit()


## Under the mouse the arrows take the bright chunk 6 frame (arrows.png is bright up, bright
## down, dull up, dull down) and the tick and cross their GCOMMS_lit frame, as on the other boards.
func _arrow_icon(line: int, up: bool) -> Texture2D:
	var index := (0 if up else 1) + (0 if _arrow(line, up).has_point(_hover) else 2)
	return Style.sheet_region("res://assets/ui/arrows.png", index, Vector2i(ARROW), 4)


## The pictures are fetched as the board draws, so a switch of "Grafikk" here shows on it at once.
func _draw() -> void:
	if _face == null:
		return
	draw_texture(Style.art(PANEL % tab), PANEL_AT)
	draw_string(_title.font, TITLE.position + Vector2(0, 17), GameText.ui("Settings"), HORIZONTAL_ALIGNMENT_CENTER, TITLE.size.x, _title.px)
	for index in TABS.size():
		var place := _tab_rect(index)
		var lit: bool = TABS[index] == tab or place.has_point(_hover)
		draw_string(_face.font, place.position + Vector2(0, 17), GameText.ui(TAB_NAMES[TABS[index]]), HORIZONTAL_ALIGNMENT_CENTER, place.size.x, _face.px, Color.WHITE if lit else SHUT_TAB)
	for line in rows().size():
		var row: String = rows()[line]
		var y := ROW_Y + ROW_STEP * line + 13.0
		draw_string(_face.font, Vector2(LABEL_X, y), name_of(row), HORIZONTAL_ALIGNMENT_LEFT, -1, _face.px)
		draw_string(_face.font, Vector2(VALUE.position.x, y), word(row, value(row)), HORIZONTAL_ALIGNMENT_RIGHT, VALUE.size.x - 2.0, _face.px)
		for up: bool in [true, false]:
			draw_texture_rect(_arrow_icon(line, up), _arrow(line, up), false)
	if takes_copy():
		var foot := COPY_AT.position + Vector2(0, 14)
		draw_string(_face.font, foot, GameText.ui(COPY), HORIZONTAL_ALIGNMENT_LEFT, -1, _face.px)
		if COPY_AT.has_point(_hover):
			var wide := _face.font.get_string_size(GameText.ui(COPY), HORIZONTAL_ALIGNMENT_LEFT, -1, _face.px).x
			draw_line(foot + Vector2(0, 2), foot + Vector2(wide, 2), Style.INK, 1.0)
	for pair: Array in [[6, TICK], [7, CROSS]]:
		var rect: Rect2 = pair[1]
		draw_texture_rect(Style.gcomms_icon(pair[0], rect.has_point(_hover)), rect, false)

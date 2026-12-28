extends Control

## FUN_0001a110, the start menu (handbook 2, 2): DBACK1.PIC with nine planks at x 53, 158 x 23:
## Neues Spiel y 115, Spiel laden 151, Spiel sichern 187, Spiel starten or fortsetzen 223,
## Soundoptionen 279, Siegerliste 316, Credits 353, Intro 389, Beenden 425. The remake has no
## intro, and its own Innstillinger (the settings board: "Grafikk", the status line and the remake's
## other choices; Skjerminnstillinger with "Grafikk" alone until 2026-12-18) takes the plank under
## Soundoptionen (the user, 2026-11-10), so Siegerliste, Credits and Beenden move one down and
## Beenden is on its own plank at 425 again: back.png has that plank painted out, so it is drawn
## again from the plank above it (NINTH_PLANK). On the right
## the four countries, and under them the goal, level, year and map of the game.
## In "Grafikk: ny" every picture is the overhaul's (Style.art: the menu's boards drawn again by
## tools/comfyui/ui/dialogs_ny.py, the credits and the small arrows by tools/comfyui/menu_ny/, the
## flags and symbols the redrawn sheets), and the new game board's map the low-poly chart.
## FUN_0001d480, the new game: DPANEL chunk 0, 477 x 363, in the middle of the screen: the
## four players on the left (Spielerart_aendern), the map on the right (Karte_aendern), and
## the goal, its value, the level and the year in 130 x 20 fields from +42, +213, +300, +213,
## +42, +267 and +300, +267. The board's arrows are painted on it.

signal start_game
signal new_game(settings: Dictionary)
signal quit_game
## Spiel laden and Spiel sichern; the game answers with disk_result.
signal load_game(name: String)
signal save_game(name: String)
signal hall_opened
signal credits_opened
signal credits_closed
signal film_done
## 0x1a3c5: the new game board's first help.
signal first_tip(key: String)
## The online board's tick on the host (notes/multiplayer.md, step 4 starts the game).
signal online_start(settings: Dictionary)
## A setting on the new game board changed by its arrows or the map: the original clicks then
## (FUN_0012efb0 from 0x1bef2..0x1ccb5, among them FUN_0001c8a0's goal values and
## FUN_0001cca0's map).
signal board_changed
## The in-game rows (1.3 0xe0080, 0xe0110): a human's nation given to the computer as the menu is
## left (Commands.LeaveSeat), and a human's name taken (Commands.NameCaptain).
signal seat_left(nation: int)
signal captain_named(nation: int, captain: String)


const SIZE := Vector2(640, 480)
const PLANK := Vector2(158, 23)
const PLANK_X := 53.0
const BUTTONS := [
	["new", "New game", 115], ["load", "Load game", 151], ["save", "Save game", 187], ["start", "Start game", 223],
	["sound", "Sound options", 279], ["options", "Settings", 316], ["scores", "Hall of fame", 353],
	["credits", "Credits", 389], ["quit", "Quit", 425],
]
## The ninth plank, painted out of back.png: the eighth's art (its ragged ends and shadow) drawn
## again 36 lower.
const NINTH_PLANK_FROM := Rect2(36, 386, 196, 32)
const NINTH_PLANK_AT := Vector2(36, 422)
## The remake's own, at the foot of the parchment, under the scroll a game's goal is on: the version, and
## beside it a line on a newer one (NewerVersion), which opens the board that puts it in (UpdateBoard).
const VERSION_AT := Rect2(484, 446, 120, 16)
const NEWER_AT := Rect2(276, 446, 200, 16)
const NATION_Y := [115, 151, 187, 223]
const NATION_FLAG_X := 352.0
const NATION_ICON_X := 415.0
const NATION_NAME_X := 443.0
const SETTINGS_VALUE_X := 443.0
const TEXT_KEYS := {
	"new": "DNeu", "load": "DLaden", "save": "DSichern", "start": "DStart", "sound": "DAudio",
	"scores": "DHiscore", "credits": "DCredits", "quit": "DQuit", "options": "",
}
const SETTINGS_AT := Vector2(322, 288)
const SETTINGS_STEP := 28.0
const BOARD := Vector2(477, 363)
# 0x1d4ab: the board stands at (0x99, 0x69), off the middle, as on the real game.
const BOARD_AT := Vector2(0x99, 0x69)
const PLAYER_ROWS := [45, 82, 118, 153]
const PLAYER_TEXT := Vector2(64, 18)
# FUN_0001d480 (1.3 0xe62aa, 0xe635e, 0xe649d; 1.0 0x1d7a5..0x1d809, 0x1daa0): the rows step 36,
# the icon at + (36, 46), the 110 x 21 name field at + (64, 50) and the Spielerart_aendern arrows at
# + (180, 42). PLAYER_ROWS stays the measured line for the flags and the heads.
const PLAYER_ICON_Y := [46, 82, 118, 154]
const PLAYER_NAME_Y := [50, 86, 122, 158]
const PLAYER_NAME := Vector2(110, 21)
const PLAYER_ARROW_Y := [42, 78, 114, 150]
## A human's name on the new game board and on the menu's nation rows: 15 letters (1.3 [0x36a6d4]).
const NAME_MAX := 15
const PLAYER_ICON_X := 36.0
const PLAYER_FLAG_X := 210.0
const PLAYER_ARROWS := 180.0
const KIND_OUT := 0
const KIND_COMPUTER := 1
const KIND_HUMAN := 2
## The kinds in the order the up arrow runs them.
const KIND_ORDER := [KIND_COMPUTER, KIND_OUT, KIND_HUMAN]
## The remake's own online board (src/view/ui/online_board.gd): GCOMMS frame 3 beside the tick
## and the cross opens it.
const ONLINE_AT := Rect2(326, 300, 34, 26)
## A nation a player at another machine has taken: the human icon, tinted.
const ONLINE_TINT := Color(0.62, 0.8, 1.0)
const ROW_GOAL := 208.0
const ROW_LEVEL := 263.0
const LEFT_HEAD_X := 110.0
const RIGHT_HEAD_X := 364.0
const LEFT_TEXT := 42.0
const RIGHT_TEXT := 300.0
const LEFT_ARROWS := 176.0
const RIGHT_ARROWS := 279.0
const ARROWS := Vector2(24, 26)
## Where board.png paints each arrow pair's up arrow (17 x 11, the down one 11 below), from an
## arrow column's click area: found by matching arrows.png's dull frames 2 and 3 in the board.
const PAINTED_ARROW := {PLAYER_ARROWS: Vector2(0, 6), LEFT_ARROWS: Vector2(4, 3), RIGHT_ARROWS: Vector2(3, 3)}
const MAP_NAME := Vector2(305, 45)
const MAP_AT := Rect2(285, 82, 131, 96)
# 1.3 0xe6e33..0xe6ed8 (1.0 0x1e644..0x1e733): GCOMMS 6 and 7 at the board + (367, 301) and + (396, 300).
const OK_AT := Rect2(367, 301, 24, 24)
const CANCEL_AT := Rect2(396, 300, 24, 24)
# FUN_00018070, the load and save board: DPANEL chunk 1 at (158, 114). The name at +58, +23;
# the list below it; on the top plank the delete sign (GCOMMS 11) at +188, +21 and the page
# arrows at +227; on the bottom plank the tick at +224, +198 and the cross at +254.
const DISK_AT := Vector2(158, 114)
# FUN_00018070, from the board's corner: the name field and twelve slots, 104 x 20, six down at
# 21 and a second column 128 to the right, each with a GICONS anchor 20 to the left.
const DISK_NAME := Rect2(58, 23, 104, 24)
const DISK_ROWS := Vector2(58, 60)
const DISK_ROW := 21.0
const DISK_LINES := 12
const DISK_DOWN := 6
const DISK_COLUMN := 128.0
const DISK_SLOT := Vector2(104, 20)
const DISK_ANCHOR := Vector2(-20, 1)
# The board's small dark text: font 0 through the board's colours.
const DISK_INK := Color(0.66, 0.52, 0.45)
const DISK_MARKED := Color(0.42, 0.34, 0.34)
# The page arrows go dull with no page that way.
const DISK_DULL := Color(0.6, 0.55, 0.5)
const DISK_DELETE := Rect2(184, 21, 32, 25)
const DISK_PREV := Rect2(217, 21, 32, 25)
const DISK_NEXT := Rect2(250, 21, 32, 25)
const DISK_OK := Rect2(218, 197, 34, 26)
const DISK_CANCEL := Rect2(252, 197, 34, 26)
const LEVELS := Balance.LEVEL_NAMES
const GOALS := ["World rule", "Ports", "Wealth"]
# 0x1c3c0: decades 1540..1640. 0x1c8a0: ports from 10, wealth 20..99 million by 5 million.
const YEAR_MIN := 1540
const YEAR_MAX := 1640
const PORTS_MIN := 10
const WEALTH_MIN := 20000000
const WEALTH_MAX := 99000000
const WEALTH_STEP := 5000000

var charts: Array = []
var settings := {"map": 0, "goal": Balance.GOAL_WORLD, "ports": Balance.GOAL_PORTS_DEFAULT, "wealth": Balance.GOAL_WEALTH_DEFAULT, "level": 0, "year": YEAR_MIN, "players": [true, true, true], "name": ""}
var running := false
var board_open := false
var message := ""
## "load" or "save" while the disk board is open.
var disk_mode := ""
var disk_name := ""
var disk_page := 0
var saves: Array = []
## The action waiting for a second click of the same sign: the board's "are you sure".
var _asked := ""
## The opening game was not set up: Spiel fortsetzen takes the last saved game.
var fresh := false
var _map_set := false
var _font: Font
var _strips: SideStrips
# The glyphs carry their colours: font 1 on the planks, the dark 12 on the parchment.
var _plank_face: GFont.Face
var _menu_face: GFont.Face
var _menu_lit_face: GFont.Face
var _plank_over := ""
var _newer_over := false
## Off for the help's picture of the menu, which outlives a version (tools/help_shots.gd).
var shows_version := true
## The mouse, for the boards' lit symbols (GCOMMS_lit and the lit side arrows, as on every other board).
var _mouse := Vector2(-1, -1)
var _ink_face: GFont.Face
var _textures := {}
var _map_waiting := false
var hall: Control = preload("res://src/view/ui/hall_board.gd").new()
var sound: Control = preload("res://src/view/ui/sound_board.gd").new()
var options: Control = preload("res://src/view/ui/settings_board.gd").new()
var film: Control = preload("res://src/view/ui/video_board.gd").new()
var update := UpdateBoard.new()
var _box: QuestionBox
## The [Warnung] box for a name too short (KurzerName).
var _warn: WarningBox
var credits: Control = preload("res://src/view/ui/credits_board.gd").new()
## The player's row on the new game board is being typed in (the rename box's [KurzerName]).
var naming := false
var naming_row := 0
## The name as it was when the typing began (null: the row had none of its own), for Escape.
var _naming_before: Variant = null
var online: Control = preload("res://src/view/ui/online_board.gd").new()
## The game the in-game rows show; null before a game runs.
var game_world: World
## The in-game rows turned to the computer on this visit, given away as the menu is left
## (0xdf700); a second click on the row takes it back (1.3's visit flags 0x365354).
var leaving: Array = []
## The rows whose type could be switched as the menu opened (0xe072b): a human while more than
## one is human. The rows stay so for the visit (0xdfe30 only switches rows on).
var _switchable: Array = []
## The in-game row whose name is being typed (1.3 [0x3667e8], the nation [0x15f4f0]), or -1.
var row_naming := -1
var _typed := ""
## The save board's name was pressed with a controller, which has its letters up (Gamepad). A keyboard
## types there at any time.
var _disk_letters := false


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false
	add_to_group(Gamepad.TYPED)
	add_child(hall)
	hall.closed.connect(func() -> void: grab_focus())
	add_child(sound)
	sound.closed.connect(func() -> void: grab_focus())
	add_child(options)
	options.closed.connect(func() -> void: grab_focus())
	# "Grafikk" or the language switched on the settings board: the menu behind it in the look and
	# words now on at once, and again when the cross puts them back.
	options.changed.connect(queue_redraw)
	options.copy_wanted.connect(func() -> void:
		Start.again()
		quit_game.emit())
	options.closed.connect(queue_redraw)
	add_child(update)
	update.closed.connect(func() -> void: grab_focus())
	update.replaced.connect(func() -> void: quit_game.emit())
	add_child(film)
	_box = QuestionBox.new()
	_box.answered.connect(_on_box)
	add_child(_box)
	_warn = WarningBox.new()
	add_child(_warn)
	film.visibility_changed.connect(queue_redraw)
	film.finished.connect(func() -> void:
		grab_focus()
		film_done.emit())
	online.menu = self
	add_child(online)
	online.closed.connect(func() -> void:
		grab_focus()
		queue_redraw())
	online.start_requested.connect(_start_online)
	add_child(credits)
	credits.closed.connect(func() -> void:
		grab_focus()
		credits_closed.emit())


func open(chart_list: Array, game_running: bool) -> void:
	charts = chart_list
	# FUN_000e5060: the board opens on MAP1, Østersjøen, last in the remake's list.
	if not _map_set and not charts.is_empty():
		_map_set = true
		settings["map"] = charts.size() - 1
		settings["year"] = int(charts[-1].get("basic_year", settings["year"]))
	running = game_running
	board_open = false
	disk_mode = ""
	message = ""
	saves = SaveGame.names()
	_font = GFont.face_for(14).font
	# 0x1a287: each of the nine planks takes face 2, the orange 20 x 23, and 3 under the mouse
	# (FUN_000dd750's EDX and EBX); seen large on the real game (2026-11-09). The remake had 0.
	_plank_face = GFont.numbered(0)
	_menu_face = GFont.numbered(2)
	_menu_lit_face = GFont.numbered(3)
	_ink_face = GFont.numbered(12)
	hall.visible = false
	sound.visible = false
	options.visible = false
	update.visible = false
	film.visible = false
	credits.visible = false
	naming = false
	online.visible = false
	leaving = []
	row_naming = -1
	_switchable = []
	if _in_game() and _world_humans().size() > 1:
		_switchable = _world_humans()
	_watch_net()
	NewerVersion.look(self, queue_redraw)
	visible = true
	if is_inside_tree():
		grab_focus()
	queue_redraw()


## The link to use; the autoload Net unless a test gives its own.
var net_link: NetLink


func _net() -> NetLink:
	if net_link != null:
		return net_link
	return get_tree().root.get_node_or_null("Net") as NetLink if is_inside_tree() else null


## The link the handlers below are on; they are lambdas, so is_connected cannot tell.
var _watched_net: NetLink


## This machine's own board while a client shows the host's (`settings`), else empty. Without it a
## player who left would come back under the host's name.
var _own_settings: Dictionary = {}


func _restore_own_settings() -> void:
	if not _own_settings.is_empty():
		settings = _own_settings
		_own_settings = {}
		queue_redraw()


## This player's name, on their own board and not on the host's shown over it.
func keep_own_name(text: String) -> void:
	(settings if _own_settings.is_empty() else _own_settings)["name"] = text


func _watch_net() -> void:
	var net := _net()
	if net == null or net == _watched_net:
		return
	_watched_net = net
	net.players_changed.connect(func() -> void:
		queue_redraw()
		online.queue_redraw())
	net.lobby_changed.connect(func() -> void:
		if not net.is_host() and not net.lobby.is_empty():
			# A client shows the host's board as it stands; its own comes back when it leaves.
			if _own_settings.is_empty():
				_own_settings = settings
			settings = net.lobby.duplicate(true)
		queue_redraw()
		online.queue_redraw())
	net.joined.connect(online.on_joined)
	net.outside_changed.connect(online.queue_redraw)
	net.hosted.connect(online.on_hosted)
	net.code_changed.connect(online.queue_redraw)
	net.join_failed.connect(func(reason: String) -> void:
		_restore_own_settings()
		online.failed(reason))
	net.left.connect(func(reason: String) -> void:
		_restore_own_settings()
		online.note = reason
		online.mode = "choose"
		online.queue_redraw()
		queue_redraw())


func _hosting() -> bool:
	var net := _net()
	return net != null and net.is_host()


## The nations players at other machines have taken in the lobby.
func _online() -> Array:
	var net := _net()
	var rows: Array = []
	if net != null and net.is_online():
		for row in 4:
			if net.peer_of(row) > 1:
				rows.append(row)
	return rows


## The menu over a running game: its rows are the game's nations (0xe0619, with 0x1a74c1 set).
func _in_game() -> bool:
	return running and game_world != null


## The game's humans, by nation, but the one the menu already gave away (World.seat_leaving).
func _world_humans() -> Array:
	var humans: Array = []
	for nation in game_world.seats if not game_world.seats.is_empty() else [game_world.human_nation]:
		if int(nation) != game_world.seat_leaving:
			humans.append(int(nation))
	return humans


## An in-game row: a human, the computer or out of the game (+0x3034, +0x3035).
func _world_kind(row: int) -> int:
	if row in leaving:
		return KIND_COMPUTER
	if row in _world_humans():
		return KIND_HUMAN
	if row == game_world.human_nation or game_world.nations.has(Balance.NATION_IDS[row]):
		return KIND_COMPUTER
	return KIND_OUT


## 0x1ee10: a human's own name, else the nation's.
func _world_name(row: int) -> String:
	if row_naming == row:
		return _typed
	if row in _world_humans():
		return Seats.captain_of(game_world, row)
	return str(Balance.nation_names[row])


## Online the seats are the players' at the other machines (notes/multiplayer.md): none is changed
## from the menu, and Commands.LeaveSeat and NameCaptain refuse it too. But the host may turn the
## row of a player who is away (issue #4): `_online_problem`.
func _online_game() -> bool:
	var net := _net()
	return (net != null and net.is_online()) or not Seats.remote.is_empty()


## Online, why a row does not turn, or "" for the host's row of a player who is away while the
## world is in the host's hands (NetLink.give_away_problem). The link judges it again as the row is
## given away, as the player may come back meanwhile.
func _online_problem(row: int) -> String:
	var net := _net()
	if net == null or not net.is_online():
		return "Players cannot be changed in an online game."
	return net.give_away_problem(row)


## 1.3 0xe0f24..0xe1066, the in-game rows' clicks: the type symbol at +0x40 and the name at +0x5c,
## 158 x 23, of a nation in play. True when the click was on one.
func _row_click(at: Vector2) -> bool:
	for row in 4:
		var y := float(NATION_Y[row])
		if _world_kind(row) == KIND_OUT:
			continue
		if Rect2(Vector2(NATION_ICON_X, y), Vector2(24, 24)).has_point(at):
			_switch_row(row)
			return true
		if Rect2(Vector2(NATION_NAME_X, y + 1), Vector2(PLANK.x, 23)).has_point(at):
			_name_row(row)
			return true
	return false


## 0xe0080: a human turns computer while another stays human (0x94870 above 1), with a click
## (0x9d900 at 0xe00e6), and back on the same visit (0xe00f4); the last human is not turned and
## nothing sounds. A click on the symbol of the name being typed ends the typing first (0xe1057).
## Online only the host's row of a player who is away turns (`_online_problem`), either way.
func _switch_row(row: int) -> void:
	if _online_game():
		var problem := _online_problem(row)
		if problem != "":
			message = problem
			return
	if not row in _switchable:
		return
	if row_naming == row:
		_take_typed()
	if row in leaving:
		Voices.ui()
		leaving.erase(row)
	elif _world_humans().size() - leaving.size() > 1:
		Voices.ui()
		leaving.append(row)


## 0xe0110: a click on a human's name starts the typing with the name as it stands, with no sound.
## A name already being typed is put back as it was (0xe0f4d..0xe0f97) and the typing moves here.
func _name_row(row: int) -> void:
	if _online_game():
		message = "Players cannot be changed in an online game."
		return
	if not row in _world_humans() or row in leaving:
		return
	row_naming = row
	_typed = Seats.captain_of(game_world, row).left(NAME_MAX)


## 0xe108b and 0xe10b8: Return clicks and takes the name, Escape clicks and keeps the old one; the
## field holds 15 letters ([0x3677b4]).
func _typed_key(key: InputEventKey) -> void:
	if key.keycode == KEY_BACKSPACE:
		_typed = _typed.left(_typed.length() - 1)
	elif key.keycode == KEY_ENTER or key.keycode == KEY_KP_ENTER:
		Voices.ui()
		_take_typed()
	elif key.keycode == KEY_ESCAPE:
		Voices.ui()
		row_naming = -1
	elif key.unicode >= 32 and _typed.length() < NAME_MAX:
		_typed += char(key.unicode)
	queue_redraw()


## 0xe0cd0 with the take flag: under two letters the old name stays with [KurzerName], else the
## name is the human's (0x161b0).
func _take_typed() -> void:
	var row := row_naming
	row_naming = -1
	if _typed.strip_edges().length() < 2:
		_warn.warn("KurzerName")
	elif _typed != Seats.captain_of(game_world, row):
		captain_named.emit(row, _typed)


## 0xdf700, as Save is taken (0xdfa17), and as Save or Continue is taken under a name being typed
## (0xe0e7f): the rows turned this visit go to the computer. The remake's Continue gives them away
## too, as its rows are not the game's until then.
func _give_rows() -> void:
	var rows := leaving.duplicate()
	leaving.clear()
	for row in rows:
		seat_left.emit(int(row))
	# 0xdf7b4..0xdf7de: a row no longer a human while more than one is human is switched off.
	if _world_humans().size() < 2:
		_switchable = []
	else:
		_switchable = _switchable.filter(func(row: int) -> bool: return row in _world_humans())


## A picture for the look now on ("Grafikk" may be switched on the settings board while the menu is open).
func _tex(path: String) -> Texture2D:
	var key := path + ("|ny" if GraphicsOptions.scenes else "")
	if not _textures.has(key):
		_textures[key] = Style.art(path)
	return _textures[key]


## The new game board's map: in "Grafikk: ny" the low-poly chart (LowpolyChart, made on a worker the
## first time, kept on disk after), the original's picture until it is there.
func _map_picture(path: String) -> Texture2D:
	if GraphicsOptions.scenes and path != "":
		var made := LowpolyChart.texture_for(path, self)
		if made != null:
			return made
		# Asked again (and drawn again) until the chart is made.
		if not _map_waiting and is_inside_tree():
			_map_waiting = true
			get_tree().create_timer(0.25).timeout.connect(func() -> void:
				_map_waiting = false
				queue_redraw())
	return _tex(path)


## The plank under the mouse, by its key, or "".
func _plank_at(at: Vector2) -> String:
	for button in BUTTONS:
		if Rect2(Vector2(PLANK_X, float(button[2])), PLANK).has_point(at):
			return str(button[0])
	return ""


## Whether the line on a newer version is there, under this point.
func _has_newer(at: Vector2) -> bool:
	return NewerVersion.version != "" and not board_open and disk_mode == "" and NEWER_AT.has_point(at)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		tooltip_text = _hint(event.position)
		var over := _plank_at(event.position)
		if over != _plank_over or _has_newer(event.position) != _newer_over:
			_plank_over = over
			_newer_over = _has_newer(event.position)
			queue_redraw()
		if _mouse != event.position:
			_mouse = event.position
			if board_open or disk_mode != "":
				queue_redraw()
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		# A click in the margins (_has_point) is taken and dropped: the new game board's map turns
		# on the picture's left or right half, not on a click beside it.
		if Rect2(Vector2.ZERO, SIZE).has_point(event.position):
			click(event.position)
		accept_event()


## The original's menu is the whole 640 x 480 screen. The remake's own: in a window wider than 4:3
## the menu takes the margins beside it too, so a click there, with the menu opened over a game,
## does not reach the chart under it.
func _has_point(_point: Vector2) -> bool:
	return true


## MOUSE.TXT's hints, by the widgets' names in FUN_0001d480 and FUN_00018070.
func _hint(at: Vector2) -> String:
	var key := ""
	if disk_mode != "":
		var inside := at - DISK_AT
		if DISK_DELETE.has_point(inside):
			key = "SpielLoeschen1"
		elif DISK_PREV.has_point(inside):
			key = "SpielstandDec"
		elif DISK_NEXT.has_point(inside):
			key = "SpielstandInc"
	elif board_open and Rect2(BOARD_AT + ONLINE_AT.position, ONLINE_AT.size).has_point(at):
		return GameText.ui("Online game")
	elif board_open:
		var inside := at - BOARD_AT
		for area in [[LEFT_ARROWS, ROW_GOAL, "Spielziel_aendern"], [RIGHT_ARROWS, ROW_GOAL, "Wert_aendern"], [LEFT_ARROWS, ROW_LEVEL, "Level_aendern"],
				[RIGHT_ARROWS, ROW_LEVEL, "Jahr_aendern"], [RIGHT_ARROWS, float(PLAYER_ROWS[0]), "Karte_aendern"]]:
			if Rect2(Vector2(area[0], area[1]), ARROWS).has_point(inside):
				key = str(area[2])
		for row in 4:
			if Rect2(Vector2(PLAYER_ARROWS, float(PLAYER_ARROW_Y[row])), ARROWS).has_point(inside):
				key = "Spielerart_aendern"
			elif row in _seats() and Rect2(Vector2(PLAYER_TEXT.x, float(PLAYER_NAME_Y[row])), PLAYER_NAME).has_point(inside):
				key = "Name_aendern"
	elif _in_game():
		# 0xe0801 and 0xe06b3: the in-game rows' symbol and name have the same hints.
		for row in 4:
			var y := float(NATION_Y[row])
			if row in _switchable and Rect2(Vector2(NATION_ICON_X, y), Vector2(24, 24)).has_point(at):
				key = "Spielerart_aendern"
			elif row in _world_humans() and Rect2(Vector2(NATION_NAME_X, y + 1), Vector2(PLANK.x, 23)).has_point(at):
				key = "Name_aendern"
	return "" if key == "" else GameText.text("MOUSE", key)


func click(at: Vector2) -> void:
	message = ""
	if film.visible:
		film.stop()
	elif credits.visible:
		credits.close()
	elif hall.visible:
		hall.click(at)
	elif sound.visible:
		sound.click(at)
	elif options.visible:
		options.click(at)
	elif update.visible:
		update.click(at)
	elif online.visible:
		online.click(at)
	elif disk_mode != "":
		_disk_click(at - DISK_AT)
	elif board_open:
		_board_click(at - BOARD_AT)
	else:
		for button in BUTTONS:
			if Rect2(Vector2(PLANK_X, float(button[2])), PLANK).has_point(at):
				_press(str(button[0]))
		if _in_game() and not board_open and disk_mode == "":
			_row_click(at)
		if _has_newer(at):
			Voices.ui()
			update.in_game = running
			update.open()
	queue_redraw()


## Every plank clicks (0x9d900) as it is taken: 0xdf87b DNeu, 0xdf899 DLaden, 0xdfa1c DSichern,
## 0xdfb2d DCredits, 0xdfbd6 DAudio, 0xdfc1f DHiscore, 0xdfd28 DQuit, 0xdfd6d DContinue (the jump
## table 0xdf82c of the planks' callback 0xdf850). DIntro (0xdfdbd) alone is silent.
func _press(id: String) -> void:
	# 0xe0e4b..0xe0ebb: under a name being typed in a game, Save and Continue take it as it stands,
	# with no test of its length; the other planks leave it.
	if row_naming >= 0:
		var typed_row := row_naming
		row_naming = -1
		if (id == "save" or id == "start") and _typed.strip_edges() != "" and _typed != Seats.captain_of(game_world, typed_row):
			captain_named.emit(typed_row, _typed)
	# A grey Spiel fortsetzen (no game and no save) is not taken.
	if id != "start" or running or fresh or not saves.is_empty():
		Voices.ui()
	match id:
		"new":
			board_open = true
			first_tip.emit("NeuesSpiel")
		"load", "save":
			if id == "save" and not running:
				message = "There is no game to save."
				return
			if id == "save" and _in_game():
				_give_rows()
			disk_mode = id
			_disk_letters = false
			disk_page = 0
			_asked = ""
			saves = SaveGame.names()
			disk_name = "" if saves.is_empty() else str(saves[0])
		"start":
			# Handbook 2, 2.2: at the start Spiel fortsetzen takes the last saved game.
			if not running and not fresh and not saves.is_empty():
				load_game.emit(str(saves[0]))
				return
			# Grey until there is a game or a save to go on with.
			if not running and not fresh:
				return
			if _in_game():
				_give_rows()
			visible = false
			start_game.emit()
		"sound":
			sound.open()
		"options":
			options.in_game = running
			options.open()
		"scores":
			hall.open()
			hall_opened.emit()
		"credits":
			credits.open()
			credits_opened.emit()
		"quit":
			quit_game.emit()


func _disk_slot(line: int) -> Vector2:
	return DISK_ROWS + Vector2(DISK_COLUMN * (line / DISK_DOWN), DISK_ROW * (line % DISK_DOWN))


func _disk_click(at: Vector2) -> void:
	_disk_letters = Gamepad.in_use and disk_mode == "save" and DISK_NAME.grow(4.0).has_point(at)
	for line in DISK_LINES:
		var index := disk_page * DISK_LINES + line
		if index < saves.size() and Rect2(_disk_slot(line), DISK_SLOT).has_point(at):
			disk_name = str(saves[index])
			_asked = ""
			Voices.ui()  # 0x10d41e
			return
	# The page arrows click (FUN_0012efb0 at 0x17f29, 0x17fd9).
	if DISK_PREV.has_point(at):
		disk_page = maxi(0, disk_page - 1)
		board_changed.emit()
	elif DISK_NEXT.has_point(at):
		if (disk_page + 1) * DISK_LINES < saves.size():
			disk_page += 1
		board_changed.emit()
	elif DISK_DELETE.has_point(at) and disk_name in saves:
		if _confirm("delete", GameText.ui("Delete %s?") % disk_name):
			SaveGame.delete(disk_name)
			saves = SaveGame.names()
			disk_name = ""
	elif DISK_OK.has_point(at):
		# 0x10d161 (load) and 0x10d32b / 0x10d38a (save): the tick clicks before its checks.
		Voices.ui()
		_disk_accept()
	elif DISK_CANCEL.has_point(at):
		Voices.ui()  # 0x10d105
		disk_mode = ""


## MAIN.TXT [DiskLaden] and [DiskSichern]: asked by a second click of the tick.
func _disk_accept() -> void:
	if disk_mode == "save":
		if not SaveGame.valid_name(disk_name):
			message = "That name cannot be used."
		elif disk_name not in saves or _confirm("save", GameText.ui("Save over %s?") % disk_name):
			save_game.emit(disk_name)
	elif disk_name not in saves:
		message = "Choose a game."
	elif not running or _confirm("load", GameText.ui("Load %s?") % disk_name):
		load_game.emit(disk_name)


func _confirm(action: String, question: String) -> bool:
	if _asked == action:
		_asked = ""
		return true
	_asked = action
	_box.ask(question)
	return false


## The answer of FUN_000ba1d0's box: a yes runs the action again, now agreed.
func _on_box(yes: bool) -> void:
	if not yes:
		_asked = ""
	elif _asked == "delete":
		_confirm("delete", "")
		SaveGame.delete(disk_name)
		saves = SaveGame.names()
		disk_name = ""
	else:
		_disk_accept()
	queue_redraw()


## The game's answer: "" closes the board, anything else is shown on it.
func disk_result(error: String) -> void:
	message = error
	if error == "":
		saves = SaveGame.names()
		disk_mode = ""
	queue_redraw()


## The menu's name in the help's places, or its board's (1.3 0xe11be, 0xe782d, 0x10df37, 0x10df4d), or ""
## while a film or the credits run. 0x10df4d asks for [SpielSichern], which ONLINE.INI calls [SpielSpeichern].
func help_place() -> String:
	if film.visible or credits.visible or naming or row_naming >= 0:
		return ""
	if disk_mode != "":
		return "SpielLaden" if disk_mode == "load" else "SpielSpeichern"
	if board_open:
		return "NeuesSpiel"
	return "Siegerliste" if hall.visible else "SoundSieger" if sound.visible else "Startmenue"


func _unhandled_key_input(event: InputEvent) -> void:
	if visible and row_naming >= 0 and event.is_pressed() and not _board_under_other() and disk_mode == "" and not board_open:
		_typed_key(event as InputEventKey)
		get_viewport().set_input_as_handled()
		return
	if visible and naming and event.is_pressed():
		_name_key(event as InputEventKey)
		get_viewport().set_input_as_handled()
		return
	# 0xe77c6: Escape leaves the new game board as the cross does, and clicks (0xe77e3), unless the
	# name is being typed (0x3688bc).
	if visible and board_open and disk_mode == "" and event.is_pressed() \
			and (event as InputEventKey).keycode == KEY_ESCAPE and not _board_under_other():
		Voices.ui()
		_leave_board()
		queue_redraw()
		get_viewport().set_input_as_handled()
		return
	if not visible or disk_mode == "" or not event.is_pressed():
		return
	# Under the yes/no box the keys are the box's; a key typed there must not change the name
	# (or what a yes then does).
	if _box != null and _box.visible:
		get_viewport().set_input_as_handled()
		return
	var key := event as InputEventKey
	if key.keycode == KEY_ENTER or key.keycode == KEY_KP_ENTER:
		# 1.3 0x10d8d4: the tick's widget (0x38cbd0) has the key 0xd, so Return is the tick's event 6
		# (0x1bf80), which the board's loop (0x10dcf0) tests at 0x10dd6a, before the name's typing
		# (0x10cfa0): the tick's own path, clicking first (0x10d32b, 0x10d38a). Its question
		# ([DateiUeberschreiben]) is asked the same way, so what was asked stays for the answer.
		Voices.ui()
		_disk_accept()
		queue_redraw()
		get_viewport().set_input_as_handled()
		return
	if _disk_letters and Gamepad.in_use and key.keycode == KEY_ESCAPE:
		_disk_letters = false
		get_viewport().set_input_as_handled()
		return
	if key.keycode == KEY_BACKSPACE:
		disk_name = disk_name.left(disk_name.length() - 1)
	elif key.keycode == KEY_ESCAPE:
		Voices.ui()  # 0x10cfb5
		disk_mode = ""
	elif key.unicode >= 32 and disk_name.length() < SaveGame.NAME_MAX:
		disk_name += char(key.unicode)
	_asked = ""
	queue_redraw()
	get_viewport().set_input_as_handled()


## The name being typed, for a controller's letters (Gamepad.typed_rect): the save board's, a human's
## on the menu's rows in a game, or one on the new game board.
func typed_rect() -> Rect2:
	if _board_under_other():
		return Rect2()
	if disk_mode != "":
		return Rect2(DISK_AT + DISK_NAME.position, DISK_NAME.size) if _disk_letters else Rect2()
	if board_open:
		return Rect2(BOARD_AT + Vector2(PLAYER_TEXT.x, float(PLAYER_NAME_Y[naming_row])), PLAYER_NAME) if naming else Rect2()
	return Rect2(NATION_NAME_X, float(NATION_Y[row_naming]), PLANK.x, PLANK.y) if row_naming >= 0 else Rect2()


func _board_under_other() -> bool:
	return film.visible or credits.visible or hall.visible or sound.visible or options.visible or update.visible \
		or online.visible or (_box != null and _box.visible) or (_warn != null and _warn.visible)


## 1.3 0xe6100, the name being typed (0x3688bc): Return clicks (0xe74e5) and takes it (`_take_name`);
## Escape clicks (0xe7511) and keeps the old one. The field holds 15 letters ([0x36a6d4]; the
## stored name is 16 bytes at 0x36a660 + row x 16, copied with 15, 0x938bd).
func _name_key(key: InputEventKey) -> void:
	var text := _row_name(naming_row)
	if key.keycode == KEY_BACKSPACE:
		_set_row_name(naming_row, text.left(text.length() - 1))
	elif key.keycode == KEY_ENTER or key.keycode == KEY_KP_ENTER:
		Voices.ui()
		_take_name()
	elif key.keycode == KEY_ESCAPE:
		Voices.ui()
		naming = false
		_restore_row_name(naming_row)
	elif key.unicode >= 32 and text.length() < NAME_MAX:
		_set_row_name(naming_row, text + char(key.unicode))
	queue_redraw()


## 1.3 0xe75e6, the end of the typing with the take flag (0x36a6a8 set, 0x36a6a9 clear): under two
## letters the old name comes back with [KurzerName] (0x16e906 through 0x700f0, 0xe7614..0xe765c);
## otherwise the name is kept (0xe7666).
func _take_name() -> void:
	naming = false
	if _row_name(naming_row).strip_edges().length() < 2:
		_restore_row_name(naming_row)
		_warn.warn("KurzerName")


## Name_aendern: each human has their own name; the first is settings "name".
func _row_name(row: int) -> String:
	if row == _human():
		return str(settings["name"]) if str(settings["name"]) != "" else _nation_name(row)
	return str((settings.get("names", {}) as Dictionary).get(row, _nation_name(row)))


## The row's own name as it stands, null when it has none (_row_name then gives the nation's).
func _raw_row_name(row: int) -> Variant:
	if row == _human():
		return str(settings["name"])
	return (settings.get("names", {}) as Dictionary).get(row, null)


func _restore_row_name(row: int) -> void:
	if _naming_before == null:
		if settings.has("names"):
			(settings["names"] as Dictionary).erase(row)
		return
	_set_row_name(row, str(_naming_before))


func _set_row_name(row: int, text: String) -> void:
	if row == _human():
		settings["name"] = text
		return
	if not settings.has("names"):
		settings["names"] = {}
	settings["names"][row] = text


func _nation_name(row: int) -> String:
	var chart: Dictionary = {} if charts.is_empty() else charts[int(settings["map"])]
	return str(World.chart_nations(chart)[row])


func _board_click(at: Vector2) -> void:
	var before := var_to_str(settings)
	_board_input(at)
	if board_open and var_to_str(settings) != before:
		board_changed.emit()


## 1.3 0xe7110, the new game board's clicks. A click that is not on a name leaves the name being
## typed as it is: the arrows and the map act with it open (0xe7228..), and a bare click does nothing.
func _board_input(at: Vector2) -> void:
	if ONLINE_AT.has_point(at):
		# The remake's own board: the name being typed stays as it stands.
		naming = false
		online.open()
		return
	var net := _net()
	if net != null and net.is_online():
		naming = false
		# The remake's own: in the lobby the board is the game being joined, as the host shared it
		# (send_lobby when it hosted): nothing on it changes. The tick starts (the host's) and the
		# cross leaves.
		if OK_AT.has_point(at) and net.is_host():
			Voices.ui()
			_accept()
		elif CANCEL_AT.has_point(at):
			Voices.ui()
			_leave_board()
		return
	# A human's name (0xe7175): with no name being typed the typing starts (0xe7129) with the name
	# as it stands; on the row being typed nothing happens (0xe7197); on another human's row the
	# name being typed is stored as it stands, with no test of its length (0xe719e..0xe71c2), and
	# the typing moves to this row (0xe71fc, 0xe57f0). None of it clicks.
	for row in _seats():
		if Rect2(Vector2(PLAYER_TEXT.x, float(PLAYER_NAME_Y[int(row)])), PLAYER_NAME).has_point(at):
			if naming and int(row) == naming_row:
				continue
			naming = true
			naming_row = int(row)
			_naming_before = _raw_row_name(naming_row)
	# Spielerart_aendern, seen on the real game: up runs computer, out, human and round; down back.
	for row in 4:
		var step := _arrow(at, PLAYER_ARROWS, float(PLAYER_ARROW_Y[row]))
		if step == 0:
			continue
		# A nation a player at another machine has taken stays theirs while the lobby is open.
		if row in _online():
			continue
		var humans: Array = _seats()
		var kind := KIND_HUMAN if row in humans else (KIND_COMPUTER if _plays(row) else KIND_OUT)
		kind = KIND_ORDER[posmod(KIND_ORDER.find(kind) + step, KIND_ORDER.size())]
		humans.erase(row)
		if kind == KIND_HUMAN:
			humans.append(row)
			humans.sort()
		_set_plays(row, kind != KIND_OUT)
		settings["seats"] = humans
		if not humans.is_empty():
			settings["human"] = int(humans[0])
		# 0xe57ab: the row being typed that stops being a human ends the typing with the take flag
		# (0xe57b3), so the name is taken, or the old one kept under two letters.
		if naming and int(row) == naming_row and not row in humans:
			_take_name()
	var goal_step := _arrow(at, LEFT_ARROWS, ROW_GOAL)
	if goal_step != 0:
		settings["goal"] = posmod(int(settings["goal"]) + goal_step, 3)
	var value_step := _arrow(at, RIGHT_ARROWS, ROW_GOAL)
	if value_step != 0:
		_step_value(value_step)
	var level_step := _arrow(at, LEFT_ARROWS, ROW_LEVEL)
	if level_step != 0:
		settings["level"] = clampi(int(settings["level"]) + level_step, 0, 4)
	var year_step := _arrow(at, RIGHT_ARROWS, ROW_LEVEL)
	if year_step != 0:
		var first := mini(YEAR_MIN, int(charts[int(settings["map"])].get("basic_year", YEAR_MIN)))
		settings["year"] = clampi(int(settings["year"]) + year_step * 10, first, YEAR_MAX)
	# Karte_aendern: the arrow pair beside the map's name, and a click on the picture.
	var map_step := _arrow(at, RIGHT_ARROWS, float(PLAYER_ROWS[0]))
	if map_step == 0 and MAP_AT.has_point(at):
		map_step = -1 if at.x < MAP_AT.get_center().x else 1
	if map_step != 0 and not charts.is_empty():
		settings["map"] = posmod(int(settings["map"]) + map_step, charts.size())
		# 0xe5273: a map's BasicYear; Østersjøen opens in 1500, the others no earlier than 1540.
		var basic := int(charts[int(settings["map"])].get("basic_year", YEAR_MIN))
		settings["year"] = basic if basic < YEAR_MIN else maxi(int(settings["year"]), basic)
		settings["ports"] = mini(int(settings["ports"]), _port_count())
	# The tick clicks before the rules are checked (0xe7719, then 0xe5270), which read each human's
	# name from its field as it stands (0xe540c), so a name being typed goes into the game as typed,
	# with no test of its length; the board refusing, the typing goes on. The cross (0xe779b) clicks
	# and takes the board down (0xe6fb0) with the name being typed unstored, so the old one stays.
	if OK_AT.has_point(at):
		Voices.ui()
		_accept()
		if not board_open:
			naming = false
	elif CANCEL_AT.has_point(at):
		Voices.ui()
		if naming:
			naming = false
			_restore_row_name(naming_row)
		_leave_board()


func _leave_board() -> void:
	var net := _net()
	if net != null and net.is_online():
		net.leave()
	board_open = false


func _human() -> int:
	return int(settings.get("human", 0))


func _seats() -> Array:
	return (settings.get("seats", [_human()]) as Array).duplicate()


func _plays(row: int) -> bool:
	return bool(settings.get("first", true)) if row == 0 else bool(settings["players"][row - 1])


func _set_plays(row: int, on: bool) -> void:
	if row == 0:
		settings["first"] = on
	else:
		settings["players"][row - 1] = on


func _step_value(step: int) -> void:
	match int(settings["goal"]):
		Balance.GOAL_PORTS:
			settings["ports"] = clampi(int(settings["ports"]) + step, PORTS_MIN, _port_count())
		Balance.GOAL_WEALTH:
			settings["wealth"] = clampi(int(settings["wealth"]) + step * WEALTH_STEP, WEALTH_MIN, WEALTH_MAX)


func _port_count() -> int:
	if charts.is_empty():
		return PORTS_MIN
	return (charts[int(settings["map"])].get("ports", []) as Array).size()


## The up arrow is the upper one of the painted pair, the down arrow the lower.
func _arrow(at: Vector2, x: float, y: float) -> int:
	if not Rect2(Vector2(x, y), ARROWS).has_point(at):
		return 0
	return 1 if at.y < y + PAINTED_ARROW[x].y + 11.0 else -1


## Under the mouse the painted arrow takes arrows.png's bright frame (0 up, 1 down), as the
## arrows on every other board do.
func _light_arrows(x: float, y: float) -> void:
	var step := _arrow(_mouse - BOARD_AT, x, y)
	if step == 0:
		return
	var at: Vector2 = BOARD_AT + Vector2(x, y) + PAINTED_ARROW[x] + Vector2(0, 0 if step > 0 else 11)
	var lit := Style.sheet_region("res://assets/ui/arrows.png", 0 if step > 0 else 1, Vector2i(17, 11), 4)
	draw_texture_rect(lit, Rect2(at, Vector2(17, 11)), false)


## MAIN.TXT [MinTwoPlayer]: world rule needs a second country.
func _accept() -> void:
	if _seats().is_empty():
		message = "There must be at least one player."
		return
	var others := 0
	for row in 4:
		if row != _human() and (_plays(row) or row in _seats() or row in _online()):
			others += 1
	if int(settings["goal"]) == Balance.GOAL_WORLD and others == 0:
		message = "World rule needs at least two players."
		return
	if _hosting():
		_start_online()
		return
	board_open = false
	running = false
	fresh = true
	new_game.emit(settings.duplicate(true))
	# Seen on the real game: the tick goes straight to the chart.
	visible = false
	start_game.emit()


## The online board's tick on the host: the nations the joined players took become human seats,
## and the game starts (online_start) once the board's own rules allow it.
func _start_online() -> void:
	var taken := _online()
	if taken.is_empty():
		online.note = "Waiting for players to join."
		online.queue_redraw()
		return
	var start := settings.duplicate(true)
	for row in taken:
		_set_plays_in(start, int(row), true)
	start["online"] = taken
	# The board keeps no seats until a row is changed; the host's own humans go with the start.
	start["seats"] = _seats()
	start["human"] = _human()
	var others := 0
	for row in 4:
		if row != _human() and (_plays(row) or row in _seats() or row in taken):
			others += 1
	if int(start["goal"]) == Balance.GOAL_WORLD and others == 0:
		online.note = "World rule needs at least two players."
		online.queue_redraw()
		return
	online.visible = false
	board_open = false
	online_start.emit(start)


static func _set_plays_in(dict: Dictionary, row: int, on: bool) -> void:
	if row == 0:
		dict["first"] = on
	else:
		dict["players"][row - 1] = on


func _draw() -> void:
	if _font == null:
		return
	var has_game := running or fresh
	var back := _tex(GameText.own("res://assets/menu/back2.png" if has_game else "res://assets/menu/back.png"))
	if _strips == null:
		_strips = SideStrips.behind(self, true)
	if _strips == null or film.visible:
		draw_rect(Rect2(-2000, -2000, 4640, 4480), Color.BLACK)
	if _strips != null:
		_strips.visible = not film.visible
		_strips.show_picture(back, Rect2(Vector2.ZERO, Vector2(640, 480)))
	draw_texture(back, Vector2.ZERO)
	# "Grafikk: ny"'s background has all nine planks drawn.
	if not GraphicsOptions.scenes:
		draw_texture_rect_region(back, Rect2(NINTH_PLANK_AT, NINTH_PLANK_FROM.size), NINTH_PLANK_FROM)
	for button in BUTTONS:
		var key := str(TEXT_KEYS[str(button[0])])
		if str(button[0]) == "start" and (running or (not fresh and not saves.is_empty())):
			key = "DContinue"
		# The 1.0 shot: what can't be used yet is grey.
		var off: bool = (str(button[0]) == "save" and not has_game) or (str(button[0]) == "load" and saves.is_empty()) or (str(button[0]) == "start" and not has_game and saves.is_empty())
		var shade := Color(0.62, 0.58, 0.5) if off else Color.WHITE
		var face: GFont.Face = _menu_lit_face if str(button[0]) == _plank_over and not off and not board_open and disk_mode == "" else _menu_face
		# Innstillinger is the remake's own and has no text in MAIN.TXT.
		var label := GameText.ui("Settings") if str(button[0]) == "options" else GameText.text("MAIN", key)
		# A label wider than the plank would be drawn a little narrower to fit it (Skjerminnstillinger
		# was): the menu's face is a picture font of one size.
		var wide := face.font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x
		var squeeze := minf(1.0, (PLANK.x - 8.0) / maxf(1.0, wide))
		draw_set_transform(Vector2(PLANK_X + PLANK.x / 2.0, 0), 0.0, Vector2(squeeze, 1.0))
		draw_string(face.font, Vector2(-PLANK.x / 2.0 / squeeze, float(button[2]) + 18), label, HORIZONTAL_ALIGNMENT_CENTER, PLANK.x / squeeze, face.px, shade)
		draw_set_transform(Vector2.ZERO)
	# The original's new game board is opaque, its corners painted with the menu behind it; "Grafikk:
	# ny"'s is the scroll alone, so what it lies over is left out, not peeking past its torn edges.
	var under_board := board_open and GraphicsOptions.scenes
	if not under_board:
		_draw_nations()
	if has_game and not under_board:
		_draw_settings()
	if message != "" and not board_open and disk_mode == "":
		draw_string(_ink_face.font, Vector2(PLANK_X, 270), tr(message), HORIZONTAL_ALIGNMENT_LEFT, 250, _ink_face.px, Color.WHITE)
	if shows_version and not board_open and disk_mode == "":
		_draw_version()
	if board_open:
		_draw_board()
	if disk_mode != "":
		_draw_disk()


func _draw_version() -> void:
	draw_string(_plank_face.font, VERSION_AT.position + Vector2(0, 12), GameText.ui("Version %s") % NewerVersion.current(), HORIZONTAL_ALIGNMENT_RIGHT, VERSION_AT.size.x, _plank_face.px, DISK_MARKED)
	if NewerVersion.version == "":
		return
	var line := GameText.ui("Version %s is out") % NewerVersion.version
	var foot := NEWER_AT.position + Vector2(0, 12)
	draw_string(_plank_face.font, foot, line, HORIZONTAL_ALIGNMENT_RIGHT, NEWER_AT.size.x, _plank_face.px)
	if _newer_over:
		var wide := _plank_face.font.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, _plank_face.px).x
		draw_line(foot + Vector2(NEWER_AT.size.x - wide, 3), foot + Vector2(NEWER_AT.size.x, 3), Style.INK, 1.0)


## 0xe0619: a row per country, 36 apart: the map's flag, the player type at +0x40 (GCOMMS 0x13 a
## human, 0x12 the computer, 0x14 out of the game) and the name at +0x5c, 158 wide. Under "Grafikk:
## ny"'s load and save board the flags and symbols are left out: they lie under it, and its paper
## starts lower than the original's, so their tops would show over its torn edge.
##
## In a game (0x1a74c1) the rows are the game's (0xe0782..0xe0866, redrawn by 0xdfe30): the flag of a
## nation in play, a human's own name, and the rows turned on this visit as the computer's.
func _draw_nations() -> void:
	var marks := not (GraphicsOptions.scenes and disk_mode != "")
	var chart: Dictionary = {} if charts.is_empty() else charts[int(settings["map"])]
	if _in_game():
		for each in charts:
			if str(each.get("name", "")) == game_world.chart_name:
				chart = each
	var names: Array = World.chart_nations(chart)
	var flags: Texture2D = _tex("res://assets/ui/flags%s.png" % str(chart.get("flag_set", "")))
	for row in 4:
		var remote: bool = row in _online() or (_in_game() and row in Seats.remote)
		var kind := KIND_HUMAN if row in _seats() or remote else (KIND_COMPUTER if _plays(row) else KIND_OUT)
		var name := str(names[row])
		if _in_game():
			kind = _world_kind(row)
			name = _world_name(row) + ("_" if row_naming == row else "")
		var y := float(NATION_Y[row])
		var frame := row if kind != KIND_OUT else row + 4
		if marks:
			draw_texture_rect_region(flags, Rect2(Vector2(NATION_FLAG_X, y - 3), Vector2(48, 32)), Rect2(frame * 48, 0, 48, 32))
			var icon := Style.gcomms_icon({KIND_HUMAN: 0x13, KIND_COMPUTER: 0x12, KIND_OUT: 0x14}[kind], false)
			draw_texture_rect_region(icon.atlas, Rect2(Vector2(NATION_ICON_X, y - 1), Vector2(24, 24)), icon.region, Color(0.75, 0.72, 0.65) * (ONLINE_TINT if remote else Color.WHITE))
		draw_string(_plank_face.font, Vector2(NATION_NAME_X, y + 17), name, HORIZONTAL_ALIGNMENT_CENTER, PLANK.x, _plank_face.px)


## 0xe087d: the five lines on the scroll: heads at x 322, values at x 443, 28 apart.
func _draw_settings() -> void:
	var goal := int(settings["goal"])
	var amount := "-"
	if goal == Balance.GOAL_PORTS:
		amount = str(int(settings["ports"]))
	elif goal == Balance.GOAL_WEALTH:
		amount = GameText.ui("%d million") % (int(settings["wealth"]) / 1000000)
	var rows := [
		["DSpielziel", _goal_name()], ["DZielMenge", amount],
		["DLevel", GameText.ui(LEVELS[int(settings["level"])])], ["DStartjahr", str(int(settings["year"]))],
		["DKarte", _map_name()],
	]
	var value := GFont.numbered(0)
	for line in rows.size():
		var y := SETTINGS_AT.y + SETTINGS_STEP * line
		draw_string(_ink_face.font, Vector2(SETTINGS_AT.x, y + 18), GameText.text("MAIN", str(rows[line][0])), HORIZONTAL_ALIGNMENT_LEFT, 120, _ink_face.px, Color.WHITE)
		draw_string(value.font, Vector2(SETTINGS_VALUE_X, y + 17), str(rows[line][1]), HORIZONTAL_ALIGNMENT_LEFT, 140, value.px, Color.WHITE)


func _draw_disk() -> void:
	draw_texture(_tex("res://assets/menu/disk.png"), DISK_AT)
	var small := GFont.numbered(0)
	var anchor := Rect2(Vector2.ZERO, Vector2(16, 16))
	var anchors := _tex("res://assets/ui/bullets.png")
	draw_texture_rect_region(anchors, Rect2(DISK_AT + DISK_NAME.position + Vector2(-20, 1), anchor.size), anchor)
	draw_string(small.font, DISK_AT + DISK_NAME.position + Vector2(0, 16), tr(disk_name + "_"), HORIZONTAL_ALIGNMENT_LEFT, DISK_NAME.size.x, small.px, DISK_MARKED)
	for line in DISK_LINES:
		var at := DISK_AT + _disk_slot(line)
		draw_texture_rect_region(anchors, Rect2(at + DISK_ANCHOR, anchor.size), anchor)
		var index := disk_page * DISK_LINES + line
		if index >= saves.size():
			continue
		var shade := DISK_INK if str(saves[index]) != disk_name else DISK_MARKED
		draw_string(small.font, at + Vector2(0, 15), tr(str(saves[index])), HORIZONTAL_ALIGNMENT_LEFT, DISK_SLOT.x, small.px, shade)
	var on := func(rect: Rect2) -> bool: return Rect2(DISK_AT + rect.position, rect.size).has_point(_mouse)
	_draw_icon(11, DISK_AT + DISK_DELETE.position + Vector2(4, 1), on.call(DISK_DELETE))
	# 0x18310..0x18590: GCOMMS 6 and 7, and chunk 3 frames 8 and 9 at (385, 139) and (422, 139).
	var back := disk_page > 0
	var more := (disk_page + 1) * DISK_LINES < saves.size()
	var side := _tex("res://assets/ui/gcomms_side_lit.png" if back and on.call(DISK_PREV) else "res://assets/ui/gcomms_side.png")
	draw_texture_rect_region(side, Rect2(Vector2(385, 139), Vector2(11, 17)), Rect2(Vector2(8 * 11, 0), Vector2(11, 17)), Color.WHITE if back else DISK_DULL)
	side = _tex("res://assets/ui/gcomms_side_lit.png" if more and on.call(DISK_NEXT) else "res://assets/ui/gcomms_side.png")
	draw_texture_rect_region(side, Rect2(Vector2(422, 139), Vector2(11, 17)), Rect2(Vector2(9 * 11, 0), Vector2(11, 17)), Color.WHITE if more else DISK_DULL)
	_draw_icon(6, Vector2(382, 312), on.call(DISK_OK))
	_draw_icon(7, Vector2(412, 312), on.call(DISK_CANCEL))
	# [DiskLaden] and [DiskSichern] stand at the foot of the board, over two lines.
	var words := tr(message) if message != "" else GameText.text("MAIN", "DiskLaden" if disk_mode == "load" else "DiskSichern")
	draw_multiline_string(small.font, DISK_AT + Vector2(40, 203), words, HORIZONTAL_ALIGNMENT_LEFT, 140, small.px, 2, DISK_INK)


func _map_name() -> String:
	return "" if charts.is_empty() else World.chart_title(charts[int(settings["map"])])


func _draw_board() -> void:
	draw_texture(_tex("res://assets/menu/board.png"), BOARD_AT)
	var chart: Dictionary = {} if charts.is_empty() else charts[int(settings["map"])]
	var flags: Texture2D = _tex("res://assets/ui/flags%s.png" % str(chart.get("flag_set", "")))
	for row in 4:
		var y := float(PLAYER_ROWS[row])
		var seated: bool = row in _seats()
		var remote: bool = row in _online()
		var playing: bool = seated or remote or _plays(row)
		# Seen on the real game: each row keeps its country's name and flag, by the map, with
		# the same icons as the menu's list: GCOMMS 0x13 human, 0x12 computer, 0x14 out. An
		# online player is the remake's own: the human, tinted.
		var icon := Style.gcomms_icon(0x13 if seated or remote else (0x12 if playing else 0x14), false)
		draw_texture_rect_region(icon.atlas, Rect2(BOARD_AT + Vector2(PLAYER_ICON_X, float(PLAYER_ICON_Y[row])), Vector2(24, 24)), icon.region, ONLINE_TINT if remote else Color.WHITE)
		draw_texture_rect_region(flags, Rect2(BOARD_AT + Vector2(PLAYER_FLAG_X, y - 3), Vector2(48, 32)), Rect2((row if playing else row + 4) * 48, 0, 48, 32))
		var kind := _row_name(row) + ("_" if naming and row == naming_row else "")
		if remote:
			kind = _online_name(row)
		_plank_text(Vector2(PLAYER_TEXT.x, y + 18), kind, PLAYER_NAME.x)
		if not remote:
			_light_arrows(PLAYER_ARROWS, float(PLAYER_ARROW_Y[row]))
	for pair in [[LEFT_ARROWS, ROW_GOAL], [LEFT_ARROWS, ROW_LEVEL], [RIGHT_ARROWS, ROW_LEVEL], [RIGHT_ARROWS, float(PLAYER_ROWS[0])]]:
		_light_arrows(float(pair[0]), float(pair[1]))
	# Seen on the real game: a head over each plank, and the goal's short name.
	_plank_head("DSpieler", LEFT_HEAD_X, float(PLAYER_ROWS[0]))
	_plank_head("DKarte", RIGHT_HEAD_X, float(PLAYER_ROWS[0]))
	_plank_head("DSpielziel", LEFT_HEAD_X, ROW_GOAL)
	_plank_head("DZielMenge", RIGHT_HEAD_X, ROW_GOAL)
	_plank_head("DLevel", LEFT_HEAD_X, ROW_LEVEL)
	_plank_head("DStartjahr", RIGHT_HEAD_X, ROW_LEVEL)
	_plank_text(Vector2(LEFT_TEXT - 8, ROW_GOAL + 18), _goal_name(), 152.0)
	var value := ""
	if int(settings["goal"]) == Balance.GOAL_PORTS:
		value = str(int(settings["ports"]))
	elif int(settings["goal"]) == Balance.GOAL_WEALTH:
		value = GameText.ui("%d million") % (int(settings["wealth"]) / 1000000)
	_plank_text(Vector2(RIGHT_TEXT + 2, ROW_GOAL + 18), value, 124.0)
	# Seen on the real game: the amount's arrows are grey for the world goal, which has no amount.
	if value != "":
		_light_arrows(RIGHT_ARROWS, ROW_GOAL)
	else:
		draw_rect(Rect2(BOARD_AT + Vector2(RIGHT_ARROWS, ROW_GOAL), ARROWS), Color(0.36, 0.28, 0.17, 0.62))
	_plank_text(Vector2(LEFT_TEXT - 8, ROW_LEVEL + 18), str(LEVELS[int(settings["level"])]), 152.0)
	_plank_text(Vector2(RIGHT_TEXT + 2, ROW_LEVEL + 18), str(int(settings["year"])), 124.0)
	_plank_text(Vector2(RIGHT_TEXT + 2, MAP_NAME.y + 18), _map_name(), 124.0)
	if not charts.is_empty():
		var image := _map_picture(str(charts[int(settings["map"])].get("image", "")))
		if image != null:
			draw_texture_rect(image, Rect2(BOARD_AT + MAP_AT.position, MAP_AT.size), false)
	_draw_symbol(6, OK_AT)
	_draw_symbol(7, CANCEL_AT)
	_draw_symbol(3, ONLINE_AT)
	if message != "":
		draw_string(_ink_face.font, BOARD_AT + Vector2(42, 318), GameText.ui(message), HORIZONTAL_ALIGNMENT_LEFT, 280, _ink_face.px, Color.WHITE)


## A row a player at another machine took: that player's name.
func _online_name(row: int) -> String:
	var net := _net()
	if net != null:
		var peer := net.peer_of(row)
		if peer > 0 and net.players.has(peer) and str(net.players[peer]["name"]) != "":
			return str(net.players[peer]["name"])
	return _nation_name(row)


func _goal_name() -> String:
	return GameText.text("MAIN", "Ziel%d" % clampi(int(settings["goal"]), 0, GOALS.size() - 1))


func _plank_head(key: String, center: float, plank_y: float) -> void:
	var face := GFont.numbered(3)
	draw_string(face.font, BOARD_AT + Vector2(center - 100.0, plank_y - 6.0), GameText.text("MAIN", key), HORIZONTAL_ALIGNMENT_CENTER, 200.0, face.px, Color.WHITE)


func _plank_text(at: Vector2, text: String, width: float) -> void:
	draw_string(_plank_face.font, BOARD_AT + at, tr(text), HORIZONTAL_ALIGNMENT_CENTER, width, _plank_face.px, Color.WHITE)


## GCOMMS, the question box's green tick (6) and red cross (7).
func _draw_symbol(frame: int, rect: Rect2) -> void:
	var at := BOARD_AT + rect.position + (rect.size - Vector2(24, 24)) / 2.0
	_draw_icon(frame, at, Rect2(BOARD_AT + rect.position, rect.size).has_point(_mouse))


## A GCOMMS symbol, from the lit sheet under the mouse.
func _draw_icon(frame: int, at: Vector2, lit: bool) -> void:
	var icon := Style.gcomms_icon(frame, lit)
	draw_texture_rect_region(icon.atlas, Rect2(at, Vector2(24, 24)), icon.region)

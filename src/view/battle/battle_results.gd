extends Control

## After the visible battle (handbook 2, 5.3), two pictures in turn, each closed by a click
## or a key:
## - FUN_00038a40, the box: BPANELX chunk 2 (310 x 302) in the middle of the screen, the
##   BEREIGX picture n at +30, +65, then from +1, +14 the flag at +29, +24, the name at
##   +54, +22 and the GEFECHT.TXT line n at +23, +203. FUN_0002bc40 picks n from the result.
## - FUN_00024230, the AUSWERTUNG: BAUSW.PIC, the title centred at y 26, the attacker's flag
##   at (41, 24) and the defender's at (543, 24) over the flags painted on the picture
##   (0x270 less a margin and the flag's width), the names under them, and a row for
##   every ship (FUN_00024ae0 / FUN_00024d60) from (38, 95) on the attacker's page and 305
##   further right on the defender's. A row is the GSHIPS icon and the hull's name over its
##   state. A click on a row shows that ship on a BPANELX chunk 1 board, at (24, 180) on the
##   left page or (390, 180) on the right.

signal closed

const SIZE := Vector2(640, 480)
const BOARD := Vector2(310, 302)
const PICTURE_AT := Vector2(30, 65)
const PICTURE := Vector2(240, 144)
const BOX_FLAG := Vector2(30, 38)
const BOX_NAME := Vector2(55, 36)
const BOX_TEXT := Vector2(24, 217)
const FLAG_SMALL := Vector2i(20, 15)
const FLAG := Vector2i(48, 32)
const FLAG_COLUMNS := 19
const LEFT_FLAG := Vector2(41, 24)
const RIGHT_FLAG := Vector2(543, 24)
const RIGHT_NAME_END := 599.0
const NAME_Y := 62.0
## FUN_00024ae0: the ships fill columns 90 apart, a ship every 88 down, every other column
## starting 44 lower. Measured on the real game: two bars and the state under each hull.
const ROWS_AT := Vector2(38, 95)
const COLUMN_STEP := 90.0
const CELL_STEP := 88.0
const COLUMN_DROP := 44.0
const LOWEST_CELL := 360.0
const BAR_AT := [Vector2(0, 50), Vector2(0, 62)]
const BAR := Vector2(70, 5)
const BAR_BACK := Color("c2a768")
const BAR_FILL := Color("bc3a32")
const BAR_SHADOW := Color("5c4a2a")
const STATE_DROP := 82.0
const PAGE_STEP := 305.0
const ICON := Vector2i(70, 48)
const FORT_FRAME := Vector2i(92, 67)
## 0x242df: the arrow widget over the full-screen door widget.
const INNER := Rect2(30, 50, 580, 390)
## BAUSW.ALB's patch of each page, matched against BAUSW.PIC. FUN_00024d60 puts the fort at the page
## + 0x57 (less 0x10 on the left page), and on the real game at y 194 with its state under it.
const FORT_PATCH_AT := [Vector2(20, 160), Vector2(341, 160)]
const FORT_AT := [Vector2(109, 194), Vector2(430, 194)]
const FORT_STATE_Y := 318.0
const SHIP_BOARD := [Vector2(24, 180), Vector2(390, 180)]

# FUN_00038a40's cases and GEFECHT.TXT's lines.
## FUN_00038a40's lines in GEFECHT.TXT, by box.
const EVENT_KEYS := [
	"fleet has won", "harbour has won", "unentschieden", "beide geben auf1", "CPU use defend fleet",
	"keine festung", "fleet has lost", "harbour has lost", "fort booty", "fleet has won against fort",
	"your fleet has escaped",
]
# FUN_00024d60: the GSHIPS icon pair by hull byte (brig, corvette, frigate, fluyt, galleon).
const HULL_ICONS := [2, 1, 3, 0, 4]
const WRECK_ICON := 10
const SUNK_ICON := 22
# The fort row by FUN_00113480.
const FORT_STATES := ["Hafen nicht besiegt", "Besatzung demoralisiert", "zu geringe Besatzung", "zu stark besch\u00f5digt", "zu stark besch\u00f5digt", "keine Festung mehr"]
# GEFECHT.TXT's words for a ship's state.
const SHIP_STATES := {
	"successful": "ship successful", "undermanned": "ship has no sailors", "demoralised": "sailors demoralisiert",
	"damaged": "ship damage", "sunk": "ship sinked", "escaped": "ship escaped",
}

var world: World
var battle: BattleSim
var entry: Dictionary = {}
var event := 0
## The side the screen speaks for: the human's ("player"), or online the owner of the side another
## machine steered, which sees the battle it fought at the host (Game._on_battle_over).
var mine := "player"
var phase := 0
var board_unit := -1
var _board: Control
var _board_shown := -1
var notice := false
var _font: Font
var _px := 18
var _textures := {}
var _strips: SideStrips
## The remake's own: in a window wider than 4:3 the door goes out over the strips, so a click beside
## the table leaves it too (as `Style.spread_exits` does for the other screens).
var _margin: Control


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false


## The box alone, closed by a click: FUN_0002dcb0's case 4, a computer's fleet comes out
## to defend the port.
func open_notice(world_ref: World, battle_ref: BattleSim, entry_ref: Dictionary, case: int) -> void:
	open(world_ref, battle_ref, entry_ref)
	event = case
	notice = true


func open(world_ref: World, battle_ref: BattleSim, entry_ref: Dictionary, side_owner := "player") -> void:
	world = world_ref
	battle = battle_ref
	entry = entry_ref
	mine = side_owner
	event = event_for(battle, entry, mine)
	notice = false
	phase = 0
	board_unit = -1
	# The strips belong to the table (phase 1); the box stands on the battle itself.
	if _strips != null:
		_strips.visible = false
	if _margin != null:
		_margin.visible = false
	_font = GFont.numbered(0).font
	_px = GFont.numbered(0).px
	visible = true
	if is_inside_tree():
		grab_focus()
	queue_redraw()


## FUN_0002bc40's choice of the box, from the human's side (`me`).
static func event_for(battle_ref: BattleSim, entry_ref: Dictionary, me := "player") -> int:
	if battle_ref.result == BattleSim.TRUCE:
		return 3
	var won := battle_ref.winner()
	if won == "":
		return 2
	var ours_attack := battle_ref.attacker == me
	if battle_ref.port_battle:
		if ours_attack:
			if won == me:
				return 5 if bool(entry_ref.get("no_fort", false)) else 9
			# 1.3 0x4c49f..0x4c6e4: a lost attack on a port is 10 when a ship got away, as at sea.
			return 10 if _player_escaped(battle_ref, me) else 6
		return 1 if won == me else 7
	if won == me:
		return 0
	return 10 if _player_escaped(battle_ref, me) else 6


static func _player_escaped(battle_ref: BattleSim, me := "player") -> bool:
	for unit in battle_ref.units:
		if str(unit["owner"]) == me and int(unit["state"]) == BattleSim.ESCAPED:
			return true
	return false


## FUN_00024d60: a ship's state in the order the original tests it, as [icon, text].
func ship_row(unit: Dictionary) -> Array:
	var ship: Dictionary = unit["ship"]
	var spec: Dictionary = world.ships.get(str(ship.get("type", "")), {})
	var hull := clampi(Balance.YARD_HULLS.find(str(ship.get("type", ""))), 0, 4)
	var icon: int = HULL_ICONS[hull] * 2
	var state := "successful"
	if int(ship.get("crew", 0)) < int(spec.get("crew_min", 0)):
		state = "undermanned"
	if int(ship.get("morale", 0)) >= 99:
		state = "demoralised"
	if int(ship.get("damage", 0)) >= 100:
		state = "damaged"
		icon = WRECK_ICON
	# Seen on the real game: a wreck, its damage bar full and its leak bar not, reads "skadd".
	if int(ship.get("leaks", 0)) >= int(spec.get("leak_max", 1)):
		state = "sunk"
		icon = SUNK_ICON
	if int(unit["state"]) == BattleSim.ESCAPED:
		state = "escaped"
	return [icon, state]


func _tex(path: String) -> Texture2D:
	if not _textures.has(path):
		_textures[path] = Style.art(path)
	return _textures[path]


## FUN_00024ae0: no hull names on the board; the mouse on a ship gives its hint.
func hull_hint(at: Vector2) -> String:
	if battle == null:
		return ""
	for side in 2:
		var units := battle.side_units(side)
		for slot in units.size():
			var unit: Dictionary = units[slot]
			if not bool(unit["fort"]) and Rect2(cell(page(side), slot), Vector2(ICON)).has_point(at):
				var hull := Balance.YARD_HULLS.find(str(unit["ship"].get("type", ""))) + 1
				return GameText.text("MAIN", "%d.Schiffstyp" % hull)
	return ""


func _spread_door() -> void:
	if _margin == null:
		_margin = Control.new()
		_margin.mouse_filter = Control.MOUSE_FILTER_STOP
		_margin.show_behind_parent = true
		_margin.set_meta("cursor", Style.CURSOR_DOOR)
		# The margin lies over the table too, so it hands every event on in the table's pixels.
		_margin.gui_input.connect(func(event_in: InputEvent) -> void:
			var moved := event_in.duplicate() as InputEvent
			if moved is InputEventMouse:
				(moved as InputEventMouse).position += _margin.position
			_gui_input(moved)
			_margin.set_meta("cursor", get_meta("cursor", Style.CURSOR_DOOR))
			_margin.tooltip_text = tooltip_text)
		add_child(_margin)
		move_child(_margin, 0)
	var to_local := get_global_transform().affine_inverse()
	_margin.position = to_local * Vector2.ZERO
	_margin.size = to_local.basis_xform(get_viewport_rect().size)
	_margin.visible = true


func _gui_input(event_in: InputEvent) -> void:
	if event_in is InputEventMouseMotion:
		tooltip_text = hull_hint(event_in.position)
		var inside := Rect2(Vector2.ZERO, SIZE).has_point(event_in.position) and INNER.has_point(event_in.position)
		set_meta("cursor", Style.CURSOR_DOOR if phase == 1 and not inside else Style.CURSOR_ARROW)
	if event_in is InputEventMouseButton and event_in.pressed:
		_click(event_in.position)
		accept_event()


func _unhandled_key_input(event_in: InputEvent) -> void:
	if not visible or not event_in.is_pressed():
		return
	var key := (event_in as InputEventKey).keycode
	if key in [KEY_ESCAPE, KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]:
		_advance()
		get_viewport().set_input_as_handled()


func _click(at: Vector2) -> void:
	if phase == 1:
		var row := _row_at(at)
		if row >= 0 and row != board_unit:
			board_unit = row
			queue_redraw()
			return
		# FUN_00024730: the inner widget only closes a board; the screen's edge is the way out.
		if INNER.has_point(at):
			board_unit = -1
			queue_redraw()
			return
	_advance()


func _advance() -> void:
	# FUN_0002bc40 at 0x2bf45: after the port is taken, the booty's box when there is any.
	if phase == 0 and event == 9 and battle.loot > 0:
		event = 8
		queue_redraw()
		return
	if phase == 0 and not notice:
		phase = 1
		queue_redraw()
		return
	visible = false
	closed.emit()


## 0x2c166: the winner has the left page; a draw leaves the defender there.
func page(side: int) -> int:
	var left := 0 if battle.result == BattleSim.ATTACKER_WON else 1
	return 0 if side == left else 1


## The corner of the nth ship of a page.
static func cell(side: int, slot: int) -> Vector2:
	var column := 0
	var y: float = ROWS_AT.y + COLUMN_DROP
	for step in slot:
		y += CELL_STEP
		if y > LOWEST_CELL:
			column += 1
			y = ROWS_AT.y + (COLUMN_DROP if column % 2 == 0 else 0.0)
	return Vector2(ROWS_AT.x + PAGE_STEP * side + COLUMN_STEP * column, y)


func _row_at(at: Vector2) -> int:
	for side in 2:
		var units := battle.side_units(side)
		for slot in units.size():
			# 0x24820: a board opens only for the viewer's own side.
			if str(units[slot]["owner"]) != mine:
				continue
			var area := Rect2(cell(page(side), slot), Vector2(ICON.x, CELL_STEP - 4.0))
			if bool(units[slot]["fort"]):
				area = Rect2(FORT_AT[page(side)], Vector2(FORT_FRAME))
			if area.has_point(at):
				return battle.units.find(units[slot])
	return -1


func _draw() -> void:
	if battle == null:
		return
	if phase == 0:
		_draw_box()
	else:
		_draw_table()


func _draw_box() -> void:
	var corner := ((SIZE - BOARD) / 2.0).floor()
	draw_texture(_tex("res://assets/battle/event_board.png"), corner)
	draw_texture_rect_region(_tex("res://assets/battle/events.png"), Rect2(corner + PICTURE_AT, PICTURE), Rect2(Vector2(event * PICTURE.x, 0), PICTURE))
	var side := 0 if battle.attacker == mine else 1
	var small := Balance.flag_frame(mine)
	draw_texture_rect_region(_tex(Balance.flag_sheet("_small")), Rect2(corner + BOX_FLAG, Vector2(FLAG_SMALL)), Rect2(Vector2((small % 12) * FLAG_SMALL.x, (small / 12) * FLAG_SMALL.y), Vector2(FLAG_SMALL)))
	var head := GFont.numbered(2)
	draw_string(head.font, corner + BOX_NAME + Vector2(0, 18), tr(_side_name(side)), HORIZONTAL_ALIGNMENT_LEFT, 230, head.px, Color.WHITE)
	var text := GameText.text("GEFECHT", str(EVENT_KEYS[event])).replace("#", str(battle.loot))
	_draw_lines(text, corner + BOX_TEXT + Vector2(0, 14), 264.0)


func _draw_lines(text: String, at: Vector2, width: float) -> void:
	var words := text.split(" ")
	var line := ""
	var y := at.y
	for word in words:
		var trial := word if line == "" else line + " " + word
		if _font.get_string_size(trial, HORIZONTAL_ALIGNMENT_LEFT, -1, _px).x > width and line != "":
			draw_string(_font, Vector2(at.x, y), tr(line), HORIZONTAL_ALIGNMENT_LEFT, -1, _px, Color.WHITE)
			y += 18
			line = word
		else:
			line = trial
	if line != "":
		draw_string(_font, Vector2(at.x, y), tr(line), HORIZONTAL_ALIGNMENT_LEFT, -1, _px, Color.WHITE)


func _draw_flag(owner_key: String, at: Vector2, scale_to: Vector2 = Vector2(FLAG)) -> void:
	var frame := Balance.flag_frame(owner_key)
	draw_texture_rect_region(_tex(Balance.flag_sheet()), Rect2(at, scale_to), Rect2(Vector2(frame * FLAG.x, 0), Vector2(FLAG)))


func _side_name(side: int) -> String:
	if side == 1 and battle.port_battle:
		return str(battle.port.get("name", "Port"))
	var fleet: Dictionary = battle.attacker_fleet if side == 0 else battle.defender_fleet
	return str(fleet.get("name", "Fleet"))


func _draw_table() -> void:
	var back := _tex("res://assets/battle/results.png")
	draw_texture(back, Vector2.ZERO)
	if _strips == null:
		_strips = SideStrips.behind(self, true)
	if _strips != null:
		_strips.visible = true
		_strips.show_picture(back, Rect2(Vector2.ZERO, Vector2(640, 480)))
	_spread_door()
	var title := GameText.text("GEFECHT", "AUSWERTUNG")
	var face := GFont.numbered(2)
	var title_width := face.font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x
	draw_string(face.font, Vector2((SIZE.x - title_width) / 2.0, 26 + 18), title, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px, Color.WHITE)
	var left := 0 if page(0) == 0 else 1
	_draw_flag(battle.attacker if left == 0 else battle.defender, LEFT_FLAG)
	_draw_flag(battle.defender if left == 0 else battle.attacker, RIGHT_FLAG)
	draw_string(face.font, Vector2(LEFT_FLAG.x, NAME_Y + 26), tr(_side_name(left)), HORIZONTAL_ALIGNMENT_LEFT, 240, face.px, Color.WHITE)
	draw_string(face.font, Vector2(RIGHT_NAME_END - 240 - 15, NAME_Y + 26), tr(_side_name(1 - left)), HORIZONTAL_ALIGNMENT_RIGHT, 240, face.px, Color.WHITE)
	for side in 2:
		var units := battle.side_units(side)
		for slot in units.size():
			if bool(units[slot]["fort"]):
				_draw_fort(page(side))
			else:
				_draw_row(units[slot], cell(page(side), slot), battle.units.find(units[slot]) == board_unit)
	_update_board.call_deferred()


## FUN_00024d60 for the fort: its picture on the page's dark patch and its state, without bars.
func _draw_fort(on_page: int) -> void:
	draw_texture(_tex("res://assets/battle/results_fort_%s.png" % ["left", "right"][on_page]), FORT_PATCH_AT[on_page])
	var frame := BattleSim.fort_frame(battle.port)
	draw_texture_rect_region(_tex("res://assets/battle/fort.png"), Rect2(FORT_AT[on_page], Vector2(FORT_FRAME)), Rect2(Vector2(frame.x * FORT_FRAME.x, frame.y * FORT_FRAME.y), Vector2(FORT_FRAME)))
	var state := GameText.text("GEFECHT", FORT_STATES[clampi(BattleSim.fort_beaten(battle.port), 0, 5)])
	var patch: Vector2 = FORT_PATCH_AT[on_page]
	draw_string(_font, Vector2(patch.x, FORT_STATE_Y), tr(state), HORIZONTAL_ALIGNMENT_CENTER, 280.0, _px, Color.WHITE)


func _draw_row(unit: Dictionary, corner: Vector2, lit: bool) -> void:
	var state := ""
	var hurt := [0.0, 0.0]
	var row := ship_row(unit)
	var ship: Dictionary = unit["ship"]
	var _hull := clampi(Balance.YARD_HULLS.find(str(ship.get("type", ""))), 0, 4)
	var spec: Dictionary = world.ships.get(str(ship.get("type", "")), {})
	draw_texture_rect_region(_tex("res://assets/battle/result_ships.png"), Rect2(corner, Vector2(ICON)), Rect2(Vector2(int(row[0]) * ICON.x, (1 if lit else 0) * ICON.y), Vector2(ICON)))
	state = GameText.text("GEFECHT", SHIP_STATES[str(row[1])])
	# 1.0 0x25561..0x2562e: FUN_0011f9a0 fills from the ship's values alone, in whole pixels of 70,
	# damage x 70 / 100 and leaks x 100 / limit x 70 / 100, held to 70; there is no sunk case.
	hurt[0] = float(mini(int(ship.get("damage", 0)) * 100 / 100 * 70 / 100, 70)) / 70.0
	hurt[1] = float(mini(int(ship.get("leaks", 0)) * 100 / maxi(1, int(spec.get("leak_max", 1))) * 70 / 100, 70)) / 70.0
	for index in 2:
		var bar := Rect2(corner + BAR_AT[index], BAR)
		draw_rect(Rect2(bar.position + Vector2(1, 1), BAR), BAR_SHADOW)
		draw_rect(bar, BAR_BACK)
		draw_rect(Rect2(bar.position, Vector2(BAR.x * clampf(float(hurt[index]), 0.0, 1.0), BAR.y)), BAR_FILL)
	draw_string(_font, corner + Vector2(0, STATE_DROP), tr(state), HORIZONTAL_ALIGNMENT_CENTER, float(ICON.x), _px, Color.WHITE)


## The ship's board after a click on its row (FUN_0003a240 / FUN_0003a450): the battle's ship board,
## seen on the real game (2026-11-09, Flåte I's wreck): the ship's name as its title, the hull on the
## plank, the hold with its figures (red at 0) and the gauges; the fort its fort board.
func _update_board() -> void:
	if _board == null:
		_board = preload("res://src/view/map/fleet_hover.gd").new()
		add_child(_board)
	if board_unit < 0 or battle == null or board_unit >= battle.units.size():
		_board.visible = false
		_board_shown = -1
		return
	if _board_shown == board_unit:
		return
	_board_shown = board_unit
	var unit: Dictionary = battle.units[board_unit]
	if bool(unit["fort"]):
		_board.show_unit(world, str(unit["owner"]), str(battle.port.get("name", "")), {}, battle.port)
	else:
		var ship: Dictionary = unit["ship"]
		_board.show_unit(world, str(unit["owner"]), str(ship.get("name", "")), ship, {})
	_board.position = SHIP_BOARD[int(unit["side"])]
	_board.visible = true

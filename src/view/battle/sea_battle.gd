extends Control

## FUN_00032510, the visible battle (handbook 2, 5.2): the engine of BattleSim drawn on the
## level's BBACKnn picture (1024 x 768, 1.6 x the field's pixels from the cell corner, `SCALE`;
## FUN_0002f400 takes a picture's size by 2/3), seen 640 x 480 at a time and scrolled with
## the mouse at the screen's edge.
## - Ships: BSHIPSA0..B4, the album by the nation (+0x50), the frame hull (+0x1f) x 24 +
##   heading (+0x38) (FUN_0002fa20).
## - The fort: BFORTX chunk clamp(places / 2, 1, 7) - 1, the frame by damage (under 20, 35,
##   50, 65, 80, else 5); chunk 7 when the port is given up.
## - BANIMX: 0 the ball, 1 the splash, 2 the hit, 3 the white flag, 8/9/11/12 sinking.
## - The panel (FUN_0003ab60, from its corner): the computer switch BBIBX 15 at +22, +0, the
##   truce flags BBIBX 3 at +0, +13 and +46, +13, the wind rose BBIBX 2 at +13, +26, the
##   speed arrows BMENUX 15 / 16 at -2, +38 and +54, +38, and the speed bar BBIBX 13 at -1,
##   +57; the screen puts the bar at (550, 350).
## - FUN_0002e270, before the fight of a human's port with fleets in it: a board at (100,
##   200) steps through the fleets and the fort, the choice placed on the field, and the
##   clock stands until it is taken (GEFECHT.TXT [select defend fleet], [Verteidiger]).
## - The command symbols are BMENUX chunk 0 (plain) and 1 (lit), shown around the pointer
##   while the button is held on a ship, the fort or the water.

signal finished(battle: BattleSim)
const WRECK := Vector2i(73, 38)
const WRECK_FRAMES := 5
## 0x31a14 (1.3 0x50ae4): the wreck's film runs at 3 frames a second, 60 / 3 clock units a frame.
const WRECK_STEP := 20
## 1.0 0x2ca5a..0x2cab8 (1.3 0x4fd20..0x4fd87): the wreck's frame is drawn with its middle 15 left
## of and 20 below the unit's place.
const WRECK_SHIFT := Vector2(-15, 20)
const SMOKE := Vector2i(30, 30)
const PUFF := Vector2i(9, 9)
const PUFF_HALF := Vector2(4.5, 4.5)
const PUFF_FRAMES := 7
const PUFF_STEP := 2
const BALL := Vector2i(14, 14)
const SWORDS := Vector2i(32, 33)
const SWORD_FRAMES := 10
const SWORD_STEP := 4
const WRECKAGE := Vector2i(78, 78)
# FUN_00028df0, the sea life: BFUN chunk, frames a second, tries every so many ticks, the roll
# that must be beaten out of 100, and the wait before the first try. The last is the kraken's arm.
const SEA_LIFE: Array = [
	[0, 15, 100, 0, 0], [1, 15, 100, 0, 100], [2, 15, 1000, 80, 200], [3, 15, 1000, 80, 300],
	[5, 15, 1000, 80, 150], [7, 15, 1000, 80, 250], [8, 15, 1000, 80, 350], [9, 6, 1000, 80, 400],
	[10, 6, 1000, 80, 450], [6, 6, 100, 0, 450],
]
# BFUN's sizes and frames by chunk.
const SEA_LIFE_ART := {
	0: [36, 17, 15], 1: [36, 17, 15], 2: [76, 49, 18], 3: [76, 49, 18], 5: [49, 35, 11],
	6: [58, 42, 8], 7: [79, 33, 22], 8: [79, 33, 22], 9: [56, 38, 16], 10: [56, 38, 16],
}
# Cells FUN_00044ed0 counts as open water around the spot; the spot itself must be 0.
const SEA_LIFE_WATER: Array[int] = [0, 11]
const RAM_FRAMES := 12
## BFUN chunk 4, the kraken pulling a ship down: 10 frames of 79 x 79 at 6 a second (`0x31a5d`).
const KRAKEN := Vector2i(79, 79)
const KRAKEN_FRAMES := 10
const KRAKEN_FRAME_STEP := 10
## FUN_00042730's speech events (0x16 and up): the event's name in the DAT files.
signal speak(event: String, owner: String, mood: int)
signal noise(name: String)
## The first help: Seegefecht2 on choosing a ship, Seegefecht3 when one of ours goes down.
signal first_tip(key: String)

const SIZE := Vector2(640, 480)
const FIELD := Vector2(1024, 768)
## The field is drawn at 1.6: the floats 0x1a78d8 / 0x1a78dc (1.0 0x1b4798 / 0x1b479c) are set to
## 1.6 at the battle's start (1.3 0x48e1c) and multiply a unit's point in every draw (0x4ec0a).
## That point is its cell's corner (1.3 0x4bf90 keeps 0xa3fd0 / 0xa4010 plain), where the remake's
## is the cell's middle, so the picture's point is (pos - HALF_CELL) x 1.6. Measured on the real
## Dublin field (2026-12-18): ships 72 and 48 pixels apart for 45 and 30 field pixels, the fort's
## middle within 2 pixels of it.
const SCALE := 1.6
const HALF_CELL := Vector2(BattleSim.CELL_W, BattleSim.ROW_H) * 0.5
const SHIP := Vector2i(79, 79)
const FORT := Vector2i(92, 67)
const ICON := Vector2i(24, 24)
const ICONS := 17
## Speed bar widget at (550, 350) (`0x33014`) → corner (551, 293). BBIBX 15 at (590, 400) is not
## placed on its own; the Computerkampf switch sits on this board at +22, +0.
const PANEL := Vector2(551, 293)
## The remake's own (2026-11-19, at the user's word): out of a split, the board sits in the view's
## bottom right corner, as far from the bottom as the original's is from the right edge (13).
const PANEL_DROP := 480.0 - 13.0 - (293.0 + 86.0)
const CPU_AT := Vector2(22, 0)
const TRUCE_AT := [Vector2(0, 13), Vector2(46, 13)]
const ROSE_AT := Vector2(13, 26)
const SLOWER_AT := Vector2(-2, 38)
const FASTER_AT := Vector2(54, 38)
const SPEED_AT := Vector2(-1, 57)
const BUTTON := Vector2i(27, 27)
const ROSE := Vector2i(45, 46)
const SPEED_BAR := Vector2i(73, 29)
const SPEED_LEVELS := 22
## 0x27fd0: the original starts at the last level under 1.0, level 9 (0.84). The clock (1.3
## 0x46c70) adds chop(sixtieths of DOS time x the level's scale), and DOS's time moves on the
## BIOS tick, so level 9 gives 2 or 3 a tick, 41.8 units a second (BattleSim.Pace; until
## 2026-12-18 the remake read hundredths and ran 84). A fight starts at the original's 9, and a
## result brings the speed back to it (since 2026-12-19, at the owner's word). "Fart i slag: rolig"
## on the Innstillinger board starts a level lower, at 8 (0.69, 2 a tick, 36.4 units a second), the
## remake's start from 2026-12-03, when the battle ran at 69 (`start_speed`, RemakeOptions.battle_calm).
const SPEED_NORMAL := 8
const SPEED_ORIGINAL := 9
const EDGE_ZONE := 8.0
const SCROLL_STEP := 360.0
## The route's rhythm, the original's dot every 8 pixels, and the remake's dashed line in it.
const ROUTE_DOT_STEP := 8.0
## BBIBX chunk 10, the original's dot, 5 x 5 (drawn at that size, as its upscaled sheet is larger).
const ROUTE_DOT := Vector2(5, 5)
const ROUTE_DASH := 5.0
const ROUTE_WIDTH := 1.5
const ROUTE_EDGE := 0.75
const ROUTE_COLOR := Color("9db0ff")
const ROUTE_EDGE_COLOR := Color("0d1530")
## A release this soon over the middle symbol is a click, as `_quick` has it.
const HOLD_TIME := 0.25
## FUN_0003bb40: a menu's nine places (0x190530) and, by mode, what stands on them (0x190380).
## -1 is an empty place. The numbers are the BMENUX frames.
const MENU_STEP := 25.0
const MENU_MODES := [
	[-1, -1, -1, HOLD, SELECT, INFO, -1, -1, -1],
	[-1, -1, -1, HOLD, SELECT, INFO, -1, GUARD, -1],
	[-1, -1, -1, -1, SAIL, ROUTE, -1, -1, -1],
	[-1, -1, -1, FLEE, SAIL, ROUTE, -1, -1, -1],
	[-1, -1, -1, BOARD, ATTACK, RAM, -1, -1, -1],
	[-1, -1, -1, -1, TICK, -1, -1, -1, -1],
	[BOARD, ATTACK, RAM, HOLD, SELECT, INFO, -1, SAIL, ROUTE],
	[BOARD, ATTACK, RAM, HOLD, SELECT, INFO, GUARD, SAIL, ROUTE],
	[-1, -1, -1, -1, ATTACK, -1, -1, -1, -1],
	[-1, -1, -1, -1, INFO, -1, -1, -1, -1],
	[-1, -1, -1, -1, ATTACK, -1, -1, -1, -1],
	[-1, -1, -1, -1, ATTACK, INFO, -1, -1, -1],
]
## The halves of a split battle (FUN_0002c420): 0..315 and 325..640, ten dark columns between.
const HALF_WIDTH := 315.0
const RIGHT_HALF := 325.0
const PICK_RADIUS := 22.0
const ANIM_STEP := 6
const CHOICE_AT := Vector2(100, 200)
## FUN_0003a230 keeps a board inside its half.
const HALF_CHOICE_AT := Vector2(-40, 200)
const CHOICE_NEXT := Vector2(293, 107)
const CHOICE_OK := Vector2(326, 107)
const SHIP_ICON := 14
const TICK := 10

# BMENUX symbols.
const SELECT := 0
const HOLD := 1
const GUARD := 2
const SAIL := 3
const ROUTE := 4
const ATTACK := 5
const BOARD := 6
const RAM := 7
## The keyboard's orders that want a target (handbook 2, 5.2).
const KEY_ICONS := [ATTACK, BOARD, RAM]
const INFO := 8
const FLEE := 9
const SLOWER := 15
const FASTER := 16

# GEFECHT.TXT's names for what a ship is doing.
const ORDER_NAMES := {"": "Beobachtung", "hold": "Ankern", "move": "Bewegung", "attack": "Angriff", "board": "Entern", "ram": "Rammen", "guard": "Verteidiegen", "flee": "Flucht"}

var battle: BattleSim
var world: World
var entry: Dictionary = {}
var human_side := -1
## Where this view's orders go (notes/multiplayer.md, step 5): the game's session, which checks each
## against the battle on the screen (Commands.BattleOrder and the rest), or online the host. A view
## given none (the tests) applies them to its own battle, checked the same way.
var submit: Callable
## Online: the battle is fought at the host. This view shows the states it sends (BattleSim.follow)
## and steps nothing itself.
var mirror := false
## Online: a mirror's speed goes to the host's battle (NetLink.battle_pace), which keeps one speed
## for every machine that shows it; the host's states bring it back (Game._on_battle_state).
var pace: Callable
## A side no human here plays, for `open`'s side: a spectator's view.
const NO_SIDE := -2
var view := SIZE
var split := false
## The other half's view, when this is the keyboard's.
var leader: Control
var _key_stage := 0
var _key_icon := 0
var _pointer := Vector2.ZERO
var _pointer_step := 5
var _grid := Vector2i.ZERO
var _gap: ColorRect
var _chose := false
var _cursor := -1
var scroll := Vector2.ZERO
var selected: Array = []
var speed := start_speed()
var cpu := false
var info_unit := -1
## The ship board (BMENUX "i"), BPANELX chunk 1. 1.0 opens it at (4, 72) for the attacker; 1.3
## by the units it was opened for (`info_place`). It stands at (0, 0) when a second, keyboard
## human plays (1.3 0x53b07, 0x9e76c set), which in the remake is the split.
const INFO_SIZE := Vector2(234, 249)
const INFO_REFRESH := 0.25
var _info_panel: Control
var _info_shown := -2
var _info_placed := -2
var _info_wait := 0.0
## The fleets a human may send out, and the fort as the last choice ({}); empty once chosen.
var guards: Array = []
var guard_index := 0
## The clock stands while a box is shown over the field.
var held := false
## Real time into passes of the battle (BattleSim.Pace): seen_passes on each BIOS tick, the
## clock moving on the tick.
var _pace := BattleSim.Pace.new()
## The drawing between the clock's moves (drawn_at): where the units stood before the passes in
## which it last moved, when that was, and the time between the two moves before.
var _drawn_from: Dictionary = {}
var _stepped_at := 0.0
var _step_gap := 1.0 / BattleSim.TICK_HZ
## A unit further than this from where it stood went there at once, and is drawn there.
const SMOOTH_LIMIT := 48.0
const SMOOTH_GAP_MIN := 1.0 / 120.0
const SMOOTH_GAP_MAX := 0.5
var _time := 0.0
var _heard := {}
var _wrecks := {}
## Per ship: the smoke level reached and the clock when it was reached.
var _smoke := {}
var _press := {}
var _menu: Array = []
var _hover := -1
var _drag := false
var _effects: Array = []
var _place_tables: Dictionary = {}
var _sea_life: Array = []
var _sink_start := {}
var _sink_heard := {}
## Black past the field's edges in a window wider than the field.
var _bars: ColorRect
var _close_clock := 0
var _reported := false
var _mouse := Vector2.ZERO
var _back: Texture2D
## The moving sea of "Grafikk: ny", behind this view's own drawing; hidden, this view draws _back.
var _water: SeaWater
var _font: Font
var _px := 18
# A texture loaded inside _draw is freed before the frame is drawn, so they are kept here.
var _textures := {}


func _init() -> void:
	size = SIZE
	clip_contents = true
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false


## Mehrspielergefecht (handbook 2, 5.2): with two humans the screen is split, the attacker's
## half by mouse and the other by keyboard. This view takes the left half; `open_second` makes a
## second view the right one. It shows the same battle and only gives its side's orders.
func split_screen() -> void:
	view = Vector2(HALF_WIDTH, SIZE.y)
	size = view
	clip_contents = true
	split = true
	var start := _first_of(human_side)
	if start >= 0:
		open_on(start)


func open_second(first: Control) -> void:
	leader = first
	add_to_group(Gamepad.SECOND)
	world = first.world
	battle = first.battle
	entry = first.entry
	human_side = 1 - int(first.human_side)
	submit = first.submit
	mirror = false
	_give(Commands.BattleAuto.new(false))
	selected.clear()
	guards.clear()
	info_unit = -1
	_back = first._back
	_fill_sea()
	_font = first._font
	_px = first._px
	view = first.view
	size = view
	clip_contents = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_key_stage = 0
	_menu.clear()
	var start := _first_of(human_side)
	_cursor = start
	if start >= 0:
		open_on(start)
	if _gap == null:
		_gap = ColorRect.new()
		_gap.color = Color.BLACK
		_gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
		get_parent().add_child(_gap)
		get_parent().move_child(_gap, get_index())
	_gap.size = Vector2(RIGHT_HALF - HALF_WIDTH, SIZE.y)
	_gap.visible = true
	# FUN_0002dcb0: a human holding the port chooses, here on the keyboard, and the clock waits.
	if human_side == 1 and battle.port_battle and not battle.guard_chosen:
		guards = FleetAI.port_guards(world, battle.port, battle.defender)
		if not guards.is_empty():
			guards.append({})
			guard_index = guards.size() - 1
			first.held = true
	visible = true
	grab_focus()


## Space (FUN_00032510's switch on its stage): the highlighted ship's menu, then its choice,
## then the target or the place the pointer shows.
func _key_space() -> void:
	match _key_stage:
		0:
			if _cursor >= 0:
				_key_menu()
		1:
			var icon := int(_menu[_hover]["icon"]) if _hover >= 0 else -1
			var at := _screen(battle.units[_cursor]["pos"])
			_menu.clear()
			_hover = -1
			_key_stage = 0
			# 1.3 0x5476f, 0x547bd, 0x54868: an order that wants a place or a foe first takes the
			# highlighted ship in hand.
			if (icon == SAIL or icon == ROUTE or icon in KEY_ICONS) and _is_own(_cursor) and not selected.has(_cursor):
				selected.append(_cursor)
			if icon == SAIL or icon == ROUTE:
				_key_icon = icon
				# 0x547d7..0x54842: the route goes on from the last point of the ship's course.
				var course: Array = (battle.units[_cursor]["order"] as Dictionary).get("cells", [])
				if icon == ROUTE and _is_own(_cursor) and not course.is_empty():
					at = _screen(BattleSim.cell_center(int(course[-1])))
				_pointer = at.clamp(Vector2.ZERO, view - Vector2.ONE)
				_pointer_step = 5
				_key_stage = 3
			elif icon in KEY_ICONS and _is_own(_cursor):
				_key_icon = icon
				_cursor = _near(Vector2.ZERO, _foes())
				_key_stage = 2 if _cursor >= 0 else 0
			elif icon >= 0:
				_act(icon, {"at": at, "unit": _cursor})
		2:
			if _cursor >= 0:
				_act(_key_icon, {"at": _screen(battle.units[_cursor]["pos"]), "unit": _cursor})
			_key_stage = 0
		3:
			var edge := _key_icon == SAIL and _at_edge(_pointer, battle.cell_at(_field_at(_pointer)))
			_act(FLEE if edge else _key_icon, {"at": _pointer, "unit": -1})
			_key_stage = 0


## Esc: one step back; with nothing open, all ships let go.
func _key_escape() -> void:
	if _key_stage == 0:
		selected.clear()
	_key_stage = 0
	_menu.clear()
	_hover = -1


## 0x35e84: mode 6, with the shield once ships are in hand, or 11 for the side holding a port.
## 0x280a7 (1.3 0x565f0): level ^ 5 x 30 / 22 ^ 5 + 0.5, so 0.5 at the slowest, 0.84 at the
## original's start and 24 at the top (BattleSim.speed_scale).
static func speed_scale(level: int) -> float:
	return BattleSim.speed_scale(level)


func _key_menu() -> void:
	var mode := 7 if not _ships_selected().is_empty() else 6
	if battle.port_battle and human_side == 1:
		mode = 11
	var margin := Vector2(MENU_STEP * 2.0, MENU_STEP * 2.0)
	_lay_menu(_screen(battle.units[_cursor]["pos"]).clamp(margin, view - margin), mode)
	_grid = Vector2i.ZERO
	_light_grid()
	_key_stage = 1


func _light_grid() -> void:
	_hover = -1
	for index in _menu.size():
		if Vector2i(_menu[index]["slot"]) == _grid:
			_hover = index


## An arrow: the next symbol, the next ship that way, or the pointer, which gathers speed.
func _key_arrow(key: InputEventKey) -> void:
	var way: Vector2 = {KEY_LEFT: Vector2.LEFT, KEY_RIGHT: Vector2.RIGHT, KEY_UP: Vector2.UP, KEY_DOWN: Vector2.DOWN}[key.keycode]
	match _key_stage:
		1:
			_grid = (_grid + Vector2i(way)).clamp(-Vector2i.ONE, Vector2i.ONE)
			_light_grid()
		2:
			_cursor = _near(way, _foes())
		3:
			_pointer_step = _pointer_step + 1 if key.echo else 5
			_pointer = (_pointer + way * _pointer_step).clamp(Vector2.ZERO, view - Vector2.ONE)
		_:
			_cursor = _near(way, _standing())
			if _cursor >= 0:
				center_on(picture_at(battle.units[_cursor]["pos"]))


## The closest of these from the highlighted one that way; with no way, simply the closest.
func _near(way: Vector2, units: Array) -> int:
	if units.is_empty():
		return -1
	var from := Vector2(battle.units[_cursor]["pos"]) if _cursor >= 0 else Vector2.ZERO
	var best := _cursor if units.has(_cursor) else -1
	var best_distance := INF
	for index: int in units:
		var offset := Vector2(battle.units[index]["pos"]) - from
		if index == _cursor or (way != Vector2.ZERO and offset.dot(way) <= 0.0):
			continue
		if offset.length() < best_distance:
			best = index
			best_distance = offset.length()
	return best


func _foes() -> Array:
	return _standing().filter(func(index: int) -> bool: return not _is_own(index))


func _standing() -> Array:
	var units: Array = []
	for index in battle.units.size():
		if not battle.out_of_fight(battle.units[index]):
			units.append(index)
	return units


## The sheets every fight draws, beside its sea and its sides' ship albums: the field's own, the
## sea life (SEA_LIFE_ART's chunks) and the AUSWERTUNG's (BattleResults), which follows the fight.
const FIGHT_SHEETS := ["frame", "menu", "cpu", "rose", "speed", "truce", "swords", "white_flag", "ball", "puff", "ram", "splash", "blast",
	"sink_0", "sink_1", "sink_2", "sink_3", "wreck_0", "wreck_1", "wreck_2", "smoke_0", "smoke_1", "smoke_2", "smoke_3", "smoke_4", "smoke_5",
	"results", "result_ships", "event_board", "events"]


## The pictures the battle of a pending entry will draw, for Style.prefetch while its intro box
## stands: the sea BattleSim.setup will choose for the place, both sides' albums, the fort's sheet
## and its AUSWERTUNG patches at a port, FIGHT_SHEETS and the sea life.
func picture_paths(world_ref: World, entry: Dictionary) -> Array:
	var bib := "res://assets/battle/"
	var port: Dictionary = entry.get("port", {})
	var attacker := str(entry.get("owner", ""))
	var defender := str(port.get("owner", "neutral")) if not port.is_empty() else str(entry.get("target_owner", ""))
	var at: Vector2 = world_ref.fleet_position(entry.get("fleet", {}))
	if not port.is_empty():
		at = Vector2(port.get("water", port.get("map", at)))
	var level := BattleSim.choose_level(world_ref, at, attacker == "player" or defender == "player")
	var paths := [bib + "back/%s.png" % str(level.get("album", "pictures/bback08.alb")).get_file().get_basename().to_lower()]
	for side: String in [attacker, defender]:
		var album := bib + "ships_%d.png" % clampi(Balance.nation_index(side), 0, 9)
		if album not in paths:
			paths.append(album)
	if not port.is_empty():
		paths.append_array([bib + "fort.png", bib + "results_fort_left.png", bib + "results_fort_right.png"])
	for sheet: String in FIGHT_SHEETS:
		paths.append(bib + sheet + ".png")
	for chunk: int in SEA_LIFE_ART:
		paths.append(bib + "fun_%d.png" % chunk)
	# The kraken's own sheet, for the fight it rises in.
	paths.append(bib + "fun_4.png")
	return paths


func open(world_ref: World, battle_ref: BattleSim, entry_ref: Dictionary, mirror_side := NO_SIDE) -> void:
	mirror = mirror_side != NO_SIDE
	view = SIZE
	size = SIZE
	clip_contents = false
	split = false
	leader = null
	_heard = {}
	_wrecks = {}
	_smoke = {}
	world = world_ref
	battle = battle_ref
	battle.shown = true
	_sea_life.clear()
	for row in SEA_LIFE:
		# 0x29185: the kraken's arm (chunk 6) swims only in a kraken battle (0x1b47ed).
		if int(row[0]) == 6 and not battle.kraken_battle:
			continue
		_sea_life.append({"chunk": int(row[0]), "step": 60 / int(row[1]), "every": int(row[2]), "roll": int(row[3]), "next": battle.clock + int(row[4]), "start": -1, "cell": 0})
	entry = entry_ref
	human_side = -1
	if mirror:
		# The host says which side this machine's player steers, and keeps the sides' switches.
		human_side = mirror_side
	elif _human_owner(battle.attacker):
		human_side = 0
	elif _human_owner(battle.defender):
		human_side = 1
	cpu = mirror and human_side >= 0 and bool(battle.auto_sides[human_side])
	if not mirror:
		# Fresh sides each fight: a prior Computerkampf or hot-seat must not leave this one on auto.
		battle.auto_sides = [true, true]
		if human_side >= 0:
			_give(Commands.BattleAuto.new(false))
	selected.clear()
	info_unit = -1
	_effects.clear()
	_sink_start.clear()
	_sink_heard.clear()
	_close_clock = 0
	_reported = false
	_pace = BattleSim.Pace.new()
	_drawn_from = {}
	_stepped_at = 0.0
	_step_gap = 1.0 / BattleSim.TICK_HZ
	_menu.clear()
	_press = {}
	speed = start_speed()
	# Each sea has its own big picture, and the cache in Style lets go of the ones not held here.
	_textures.clear()
	var album := _album()
	_back = _tex("res://assets/battle/back/%s.png" % album)
	_fill_sea()
	_font = GFont.numbered(0).font
	_px = GFont.numbered(0).px
	guards.clear()
	guard_index = 0
	# A mirror's port owner chooses here too; the host's battle stands until it is chosen.
	if human_side == 1 and not battle.port.is_empty() and not battle.guard_chosen:
		guards = FleetAI.port_guards(world, battle.port, battle.defender if mirror else "player")
		if not guards.is_empty():
			guards.append({})
			guard_index = guards.size() - 1
	var first := _first_of(human_side if human_side >= 0 else 0)
	if first >= 0:
		open_on(first)
	visible = true
	if is_inside_tree():
		grab_focus()
	queue_redraw()


func _album() -> String:
	return str(battle.level.get("album", "pictures/bback08.alb")).get_file().get_basename().to_lower()


func _fill_sea() -> void:
	if _water == null:
		_water = SeaWater.new()
		add_child(_water)
	_water.show_sea(_album(), _back, battle.wind, battle.wind_strength)


func center_on(point: Vector2) -> void:
	scroll = (point - view * 0.5).clamp(Vector2.ZERO, FIELD - view)


## The opening view: 1.3 0x4bae2 / 0x4bbe6 (1.0 FUN_0002b090, 0x1b47a8) take the side's first
## ship's cell corner as it is, unscaled, for the view's corner, held to 384 x 288 (0x4bc4f..
## 0x4bcdd), and 0x4cab6 makes it the scroll. Seen on the real Dublin field: (43, 288) for a first
## ship in cell 278, corner (43, 360). The ship so stands at 0.6 x its corner, not in the middle.
func open_on(unit: int) -> void:
	var limit := (FIELD - SIZE).min(FIELD - view)
	scroll = (Vector2(battle.units[unit]["pos"]) - HALF_CELL).clamp(Vector2.ZERO, limit)


## The remake's own: a window other than 4:3 sees as much more of the field as it holds, at the
## scale that fits 640 x 480, and black past the field's edges. The view keeps its middle. A split
## battle keeps its halves.
func widen(room: Vector2) -> void:
	if split:
		return
	var middle := scroll + view * 0.5
	view = room.clamp(SIZE, FIELD)
	size = view
	center_on(middle)


func _fit_bars() -> void:
	if _bars == null:
		_bars = ColorRect.new()
		_bars.color = Color.BLACK
		_bars.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_bars.show_behind_parent = true
		add_child(_bars)
		# Under the moving sea, which lies behind this view too.
		move_child(_bars, 0)
	# The leader of a split battle lies over the second half, which its bars would hide.
	_bars.visible = not split
	# A pixel over on each side: rounded, the bars left the window's first column open.
	var window := _window().grow(1.0)
	_bars.position = window.position
	_bars.size = window.size


## The window in this view's own pixels.
func _window() -> Rect2:
	var to_local := get_global_transform().affine_inverse()
	return Rect2(to_local * Vector2.ZERO, to_local.basis_xform(get_viewport_rect().size))


func _tex(path: String) -> Texture2D:
	if not _textures.has(path):
		_textures[path] = Style.art(path)
	return _textures[path]


func _first_of(side: int) -> int:
	for index in battle.units.size():
		if int(battle.units[index]["side"]) == side:
			return index
	return -1


func _process(delta: float) -> void:
	if not visible or battle == null:
		return
	_update_info(delta)
	if leader != null:
		if not leader.visible or not leader.split:
			visible = false
			_gap.visible = false
			return
		_time = leader._time
		_effects = leader._effects
		_wrecks = leader._wrecks
		_sink_start = leader._sink_start
		speed = leader.speed
		scale = leader.scale
		position = leader.position + Vector2(RIGHT_HALF * scale.x, 0)
		_gap.scale = scale
		_gap.position = leader.position + Vector2(HALF_WIDTH * scale.x, 0)
		queue_redraw()
		return
	_fit_bars()
	_time += delta
	# Once reported, the results screens are up and the mouse must reach their right page.
	if not _reported:
		_edge_scroll(delta)
		_key_scroll(delta)
	# 0x33eed: the first ship taken in hand brings the tip on choosing a target.
	if not _chose and not selected.is_empty() and leader == null:
		_chose = true
		first_tip.emit("Seegefecht2")
	if not guards.is_empty() or held:
		queue_redraw()
		return
	# A mirror's clock is the host's (BattleSim.follow).
	var due := 0 if mirror else _pace.passes(delta, speed, battle.seen_passes)
	# The drawing glides from one move of the clock to the next (drawn_at): the passes between
	# come on nearly every frame and each takes a pixel only now and then.
	var before: Dictionary = _positions() if due > 0 and not _reported else {}
	var clock_was := battle.clock
	while due > 0 and not _reported:
		due -= 1
		_step_clock()
	if not before.is_empty() and battle.clock != clock_was:
		_drawn_from = before
		_step_gap = clampf(_time - _stepped_at, SMOOTH_GAP_MIN, SMOOTH_GAP_MAX)
		_stepped_at = _time
	_take_events()
	queue_redraw()


## 1.0 0x30761 (1.3 0x4fa11): the sinking film's chunk by the heading, BANIMX 8 for headings 21..2,
## 9 for 3..8, 11 for 9..14 and 12 for 15..20 (sink_0..3).
static func sink_sheet(heading: int) -> int:
	return posmod(heading + 3, 24) / 6


## 0x38216: with a result the speed goes back to the start level and the fight runs on for
## CLOSE_TIME. If the result goes away, the fight carries on.
func _step_clock() -> void:
	battle.seen_level = speed
	if battle.result == -1:
		battle.tick()
		if battle.result != -1:
			_close_clock = battle.clock + BattleSim.CLOSE_TIME
			speed = start_speed()
		return
	battle.close_tick()
	if battle.result != -1 and battle.clock >= _close_clock:
		_reported = true
		finished.emit(battle)


func _edge_scroll(delta: float, mouse := Vector2(-1.0, -1.0)) -> void:
	var at := get_local_mouse_position() if mouse.x < 0.0 else mouse
	# 0x32a98: the left half's mouse stops at 315 (FUN_00123a10), and from 313 on the view scrolls.
	if split and leader == null and at.x > view.x - 1.0:
		at.x = view.x - 1.0
		Gamepad.place_pointer(get_viewport(), get_global_transform_with_canvas() * at)
	# The whole window's edge scrolls, the black past the field too.
	if not split:
		if not _window().has_point(at):
			return
		at = at.clamp(Vector2.ZERO, view - Vector2.ONE)
	elif not Rect2(Vector2.ZERO, view).has_point(at):
		return
	var step := Vector2.ZERO
	if at.x < EDGE_ZONE:
		step.x = -1
	elif at.x > view.x - (2.0 if split else EDGE_ZONE):
		step.x = 1
	if at.y < EDGE_ZONE:
		step.y = -1
	elif at.y > view.y - EDGE_ZONE:
		step.y = 1
	scroll = (scroll + step * SCROLL_STEP * delta).clamp(Vector2.ZERO, FIELD - view)


## The remake's own: held W, A, S and D (by place on the keyboard) and a controller's right stick
## scroll the field at the edge's pace. None of them is a key of the battle's (0x34b9c), so on a split they scroll the
## mouse player's left half, and the arrows stay the second human's.
func _key_scroll(delta: float) -> void:
	if leader != null:
		return
	var step := Vector2(
		float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)),
		float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W))) + Gamepad.scroll_stick()
	if step != Vector2.ZERO:
		scroll = (scroll + step * SCROLL_STEP * delta).clamp(Vector2.ZERO, FIELD - view)


func _take_events() -> void:
	for event in battle.events:
		match str(event["kind"]):
			"fire":
				noise.emit("gsshoot%d" % (battle.clock % 4))
				_fire(event)
			"land":
				var hit := int(event["hits"]) > 0
				noise.emit("gshit0" if hit else "gswater0")
				_effects.append({"kind": "blast" if hit else "splash", "at": event["to"], "start": int(event["clock"]), "frames": 14 if hit else 10})
			"ram", "board":
				noise.emit("gsram0" if str(event["kind"]) == "ram" else "gsboard0")
				if str(event["kind"]) == "ram":
					_effects.append({"kind": "ram", "at": event["to"], "start": int(event["clock"]), "end": int(event["clock"]) + RAM_FRAMES * PUFF_STEP})
				else:
					_say_unit("boarded", int(event["target"]))
	battle.events.clear()
	_step_sea_life()
	_hear_states()
	var keep: Array = []
	for effect in _effects:
		var end := int(effect.get("end", int(effect["start"]) + int(effect.get("frames", 0)) * ANIM_STEP))
		if battle.clock <= end:
			keep.append(effect)
	_effects = keep
	for index in battle.units.size():
		var unit: Dictionary = battle.units[index]
		var going: bool = int(unit["state"]) == BattleSim.SINKING or unit.has("kraken")
		if going and not _sink_start.has(index):
			_sink_start[index] = battle.clock
			if int(unit["side"]) == human_side:
				first_tip.emit("Seegefecht3")
		# 1.3 0x4fa64..0x4fa79 (1.0 0x307b4): the sinking noise, effect 0x15, comes with the film as
		# the timer runs out.
		if _sink_start.has(index) and not _sink_heard.has(index) and (unit.has("kraken") or battle.sink_film_frame(unit) >= 0):
			_sink_heard[index] = true
			noise.emit("gssink0")


# --- Drawing -------------------------------------------------------------------------

## FUN_00044340: the broadside goes off place by place along the side facing the target, from
## BANIM2L or BANIM2R (+0x3159). A ship shows up to half its guns, a fort its manned guns; each
## place is a puff (BANIMX chunk 0, 30 a second) and a ball that lands up to 15 off (FUN_00031020).
## A fort's picture heading +0x3170 is (angle / 15 + 15) mod 24 (FUN_0003e4f0, FUN_0003f160),
## which is the bearing + 6 in heading terms (FUN_0003ef40's bearing is angle / 15 + 9). The draw
## loop copies it to +0x38 (`0x2c8d6`) and FUN_00044180 turns a fort row by 15 more, so the
## places are read at the bearing + 21. A fort's side flag +0x3159 is never set: the left table.
func _fire(event: Dictionary) -> void:
	var shooter := int(event["shooter"])
	var unit: Dictionary = battle.units[shooter]
	var fort := bool(unit["fort"])
	var from: Vector2 = event["from"]
	var to: Vector2 = event["to"]
	var row := clampi(int(battle.port.get("fort_level", 1)) / 2, 1, 7) + 4 if fort else clampi(Balance.YARD_HULLS.find(str(unit["ship"].get("type", ""))), 0, 4)
	var heading := posmod(BattleSim.heading_toward(to - from) + 21, 24) if fort else int(unit["heading"])
	var angle := deg_to_rad((heading - BattleSim.HEADING_UP) * 15.0)
	var ahead := Vector2(sin(angle), -cos(angle))
	var table := "right" if not fort and ahead.cross(to - from) > 0.0 else "left"
	var guns := FleetAI.fort_manned(battle.port) if fort else FleetAI.servable_guns(unit["ship"])
	if not fort and guns > 1:
		guns /= 2
	var places: Array = _places(table, row, heading)
	var half := Vector2(FORT if fort else SHIP) / 2.0
	var clock := int(event["clock"])
	for index in mini(places.size(), maxi(1, guns)):
		var place: Array = places[index]
		var at := Vector2(float(place[0]), float(place[1])) - half
		var start := clock + int(place[2])
		_effects.append({"kind": "puff", "unit": shooter, "place": at, "start": start, "end": start + PUFF_FRAMES * PUFF_STEP, "layer": int(place[3]) if place.size() > 3 else 0})
		var off := Vector2(randi_range(-15, 15), randi_range(-15, 15))
		_effects.append({"kind": "ball", "from": from, "to": to, "lift": at + PUFF_HALF, "off": off, "start": start, "end": int(event["land"])})
	if places.is_empty():
		_effects.append({"kind": "ball", "from": from, "to": to, "lift": Vector2.ZERO, "off": Vector2.ZERO, "start": clock, "end": int(event["land"])})


## FUN_00044ed0: each creature waits, then at every try beats its roll and takes a random cell
## with open water all round. It plays once, and the wait starts again.
func _step_sea_life() -> void:
	for item in _sea_life:
		if int(item["start"]) >= 0:
			var art: Array = SEA_LIFE_ART[int(item["chunk"])]
			if battle.clock >= int(item["start"]) + int(art[2]) * int(item["step"]):
				item["start"] = -1
				item["next"] = battle.clock + int(item["every"])
			continue
		if battle.clock < int(item["next"]):
			continue
		item["next"] = battle.clock + int(item["every"])
		if randi() % 100 <= int(item["roll"]):
			continue
		var col := randi() % BattleSim.COLS
		var row := randi() % BattleSim.ROWS
		if _open_water(col, row):
			item["cell"] = row * BattleSim.COLS + col
			item["start"] = battle.clock


func _open_water(col: int, row: int) -> bool:
	var cells: Array = battle.level.get("cells", [])
	for y in range(row - 1, row + 2):
		for x in range(col - 1, col + 2):
			var at := y * BattleSim.COLS + x
			if at >= 0 and at < cells.size() and not int(cells[at]) in SEA_LIFE_WATER:
				return false
	var middle := row * BattleSim.COLS + col
	return middle < cells.size() and int(cells[middle]) == BattleSim.SEA


func _draw_sea_life(item: Dictionary) -> void:
	if int(item["start"]) < 0:
		return
	var chunk := int(item["chunk"])
	var art: Array = SEA_LIFE_ART[chunk]
	var frame := (battle.clock - int(item["start"])) / int(item["step"])
	if frame >= int(art[2]):
		return
	var extent := Vector2(float(art[0]), float(art[1]))
	var at := _screen(BattleSim.cell_center(int(item["cell"])))
	draw_texture_rect_region(_tex("res://assets/battle/fun_%d.png" % chunk), Rect2(at - extent / 2.0, extent), Rect2(Vector2(frame * extent.x, 0), extent))


func _places(table: String, row: int, heading: int) -> Array:
	if _place_tables.is_empty():
		_place_tables = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/battle_places.json"))
	return _place_tables[table][row][heading]


## Where a field point stands on the level picture.
static func picture_at(field_pos: Vector2) -> Vector2:
	return (field_pos - HALF_CELL) * SCALE


func _screen(field_pos: Vector2) -> Vector2:
	return picture_at(field_pos) - scroll


## Where a unit is drawn: where it stands, or with RemakeOptions.battle_smooth on its way there from
## where it stood before the clock last moved (issue #33: 1.3's clock moves on the BIOS tick, so
## its ships go in jumps). Only the drawing: clicks, the menus and the fight go by where it stands.
## A mirror's clock is the host's, so it draws where the units stand.
func drawn_at(index: int) -> Vector2:
	var at := Vector2(battle.units[index]["pos"])
	var source: Node = leader if leader != null else self
	if not RemakeOptions.battle_smooth or source.mirror or not source._drawn_from.has(index):
		return at
	var from: Vector2 = source._drawn_from[index]
	if from.distance_squared_to(at) > SMOOTH_LIMIT * SMOOTH_LIMIT:
		return at
	return from.lerp(at, source.smooth_part())


## How far the drawing is from the last steps' start to their end: the time since them over the
## time between the two before.
func smooth_part() -> float:
	return clampf((_time - _stepped_at) / _step_gap, 0.0, 1.0)


func _unit_screen(index: int) -> Vector2:
	return _screen(drawn_at(index))


func _positions() -> Dictionary:
	var out := {}
	for index in battle.units.size():
		out[index] = Vector2(battle.units[index]["pos"])
	return out


func _draw() -> void:
	if battle == null:
		return
	if _water != null and _water.visible:
		_water.follow(view, scroll, _time)
	elif _back != null:
		draw_texture_rect_region(_back, Rect2(Vector2.ZERO, view), Rect2(scroll, view))
	for item in _sea_life:
		_draw_sea_life(item)
	# FUN_0002c420 (1.0 0x2c9eb..0x2cadf): every wreck's film first, under all the ships.
	for index in battle.units.size():
		_draw_wreck(index)
	var order: Array = range(battle.units.size())
	order.sort_custom(func(a: int, b: int) -> bool: return Vector2(battle.units[a]["pos"]).y < Vector2(battle.units[b]["pos"]).y)
	# FUN_0002c420: per ship, the puffs of layer 1 first (FUN_00044180 with 1), then the ship, then
	# those of layer 0, so a place's fourth field puts its puff under or over the hull.
	for index in order:
		_draw_puffs(index, 1)
		_draw_unit(index)
		_draw_puffs(index, 0)
	for effect in _effects:
		if str(effect["kind"]) != "puff":
			_draw_effect(effect)
	for index in selected:
		var at := _unit_screen(index)
		if bool(battle.units[index]["fort"]):
			draw_rect(Rect2(at - Vector2(FORT) / 2.0, Vector2(FORT)), Color(1, 1, 1, 0.8), false)
		else:
			draw_texture(_tex("res://assets/battle/frame.png"), at - Vector2(SHIP) / 2.0)
		_draw_route(index)
	if _drag and _press.has("at"):
		draw_rect(Rect2(_press["at"], _mouse - Vector2(_press["at"])).abs(), Color("d2cc5c"), false)
	if _cursor >= 0 and leader != null:
		var mark := _unit_screen(_cursor)
		draw_rect(Rect2(mark - Vector2(SHIP) / 2.0, Vector2(SHIP)), Color(1, 0.85, 0.2), false)
	# The corner board keeps its place from the half's right edge.
	# Gone once the fight is over: the real game's result box stands on the bare sea.
	if battle.result == -1:
		draw_set_transform(_panel_shift())
		_draw_panel()
		draw_set_transform(Vector2.ZERO)
	if _key_stage == 3:
		# 0x2da3f: the second human's pointer, in the nation's frame of the cursor album.
		var frame: int = Style.CURSOR_RED + Balance.NATION_IDS.find(Balance.country_id(str(battle.defender if human_side == 1 else battle.attacker)))
		draw_texture(Style.cursor_region(frame), _pointer - Style.cursor_hotspot(frame))
	if not guards.is_empty():
		_draw_choice()
	_draw_menu()


func _draw_unit(index: int) -> void:
	var unit: Dictionary = battle.units[index]
	var state := int(unit["state"])
	if state == BattleSim.ESCAPED:
		return
	var at := _unit_screen(index)
	if bool(unit["fort"]):
		_draw_fort(at)
		if state == BattleSim.STRUCK:
			_draw_flag(at - Vector2(0, 30))
		return
	if state == BattleSim.SINKING or state == BattleSim.SUNK:
		# FUN_0002c420 draws the kraken's film centred on the ship (`0x2cf96`), 6 frames a second.
		# Nothing is left of the ship after it.
		if unit.has("kraken"):
			var film := (battle.clock - int(unit["kraken"])) / KRAKEN_FRAME_STEP
			if film < KRAKEN_FRAMES:
				draw_texture_rect_region(_tex("res://assets/battle/fun_4.png"), Rect2(at - Vector2(KRAKEN) / 2.0, Vector2(KRAKEN)), Rect2(Vector2(film * KRAKEN.x, 0), Vector2(KRAKEN)))
			return
		# 1.0 0x2cea3..0x2cf87: once the state reads 0x0b the ship's sinking film is drawn centred on
		# it. A ship that sank leaves nothing after it, and a wreck its own film (_draw_wreck).
		var frame := battle.sink_film_frame(unit)
		if frame >= BattleSim.SINK_FILM_FRAMES:
			return
		if frame >= 0:
			var sheet: Texture2D = _tex("res://assets/battle/sink_%d.png" % sink_sheet(int(unit["heading"])))
			draw_texture_rect_region(sheet, Rect2(at - Vector2(SHIP) / 2.0, Vector2(SHIP)), Rect2(Vector2(frame * SHIP.x, 0), Vector2(SHIP)))
			return
		# 1.0 0x2cd47 (FUN_0003c4d0): until its timer runs out a sinking ship (0x15) is drawn as a ship.
	var ship: Dictionary = unit["ship"]
	var album := clampi(Balance.nation_index(str(unit["owner"])), 0, 9)
	var hull := clampi(Balance.YARD_HULLS.find(str(ship.get("type", ""))), 0, 4)
	var sheet: Texture2D = _tex("res://assets/battle/ships_%d.png" % album)
	var region := Rect2(Vector2(int(unit["heading"]) * SHIP.x, hull * SHIP.y), Vector2(SHIP))
	draw_texture_rect_region(sheet, Rect2(at - Vector2(SHIP) / 2.0, Vector2(SHIP)), region)
	_draw_smoke(index, at, battle.harm(ship), hull)
	# FUN_00030cf0: the swords over a ship in a boarding fight, BANIM2X chunk 3 at 15 a second.
	if str(unit["order"].get("kind", "")) == "board" and battle.clock - int(unit["board_time"]) < BattleSim.BOARD_STEP:
		var sword := (battle.clock / SWORD_STEP) % SWORD_FRAMES
		draw_texture_rect_region(_tex("res://assets/battle/swords.png"), Rect2(at - Vector2(SWORDS) / 2.0, Vector2(SWORDS)), Rect2(Vector2(sword * SWORDS.x, 0), Vector2(SWORDS)))
	if state == BattleSim.STRUCK:
		_draw_flag(at - Vector2(0, 34))


## 0x31a14 (1.3 0x50ae4): a wreck's film is one of BWRACK's three chunks at random, from a random
## frame, looping at 3 frames a second for good. FUN_00041d60 starts it (1.0 0x30aa0, 1.3 0x4fd00)
## when the wreck's sinking film is over and it turns 0x0b, and it goes with the unit as it drifts.
func _draw_wreck(index: int) -> void:
	var unit: Dictionary = battle.units[index]
	if int(unit["state"]) != BattleSim.SUNK or not battle.wreck(unit):
		return
	if not _wrecks.has(index):
		_wrecks[index] = Vector2i(randi() % 3, randi() % WRECK_FRAMES)
	var film: Vector2i = _wrecks[index]
	var frame := (film.y + maxi(0, battle.clock - int(unit.get("sunk_clock", battle.clock))) / WRECK_STEP) % WRECK_FRAMES
	var middle := _unit_screen(index) + WRECK_SHIFT
	var sheet: Texture2D = _tex("res://assets/battle/wreck_%d.png" % film.x)
	draw_texture_rect_region(sheet, Rect2(middle - Vector2(WRECK) / 2.0, Vector2(WRECK)), Rect2(Vector2(frame * WRECK.x, 0), Vector2(WRECK)))


## FUN_000446d0 (1.3 0xa2c76): a ship smokes and burns at the foot of each plume once its harm
## (BattleSim.harm, FUN_000d47f0: the damage and the leaks together) passes 50, and more past 66
## and 82, BSMOKE chunk by the level, at each place of BANIM3X by hull and heading (FUN_00044520).
## It is not the damage alone (read 2026-12-04), so a ship near its leak limit burns before it
## goes down; the smoke stops as its sinking timer runs out (FUN_00041d60, 0x41ddd). When the
## level rises every plume of the ship restarts on frame 0 (`0x447f7`, `0x3bd50`) and runs at 10
## frames a second (6 clock units).
## Each plume has its own pair of chunks: 1.3's smoke constructor (0xa2a0d) gives the four plumes
## a kind each, random(2), at +0x90 + 4i, read at 0xa2d16 as chunk kind * 3 + level - 1 (1.0's
## constructor was a bare return). Seen in the running game's memory (2026-11-09): 0, 1, 1.
func _draw_smoke(index: int, at: Vector2, harm: int, hull: int) -> void:
	var level := 3 if harm > 82 else (2 if harm > 66 else (1 if harm > 50 else 0))
	if level == 0:
		return
	var smoke: Array = _smoke.get(index, [0, 0, [randi() % 2, randi() % 2, randi() % 2, randi() % 2]])
	if level > int(smoke[0]):
		smoke = [level, battle.clock, smoke[2]]
		_smoke[index] = smoke
	var kinds: Array = smoke[2]
	var places: Array = _places("smoke", hull, int(battle.units[index]["heading"]))
	for plume in places.size():
		var place: Array = places[plume]
		var sheet: Texture2D = _tex("res://assets/battle/smoke_%d.png" % (int(kinds[plume % 4]) * 3 + level - 1))
		var frame := (maxi(0, battle.clock - int(smoke[1])) / ANIM_STEP) % 4
		var top := at - Vector2(SHIP) / 2.0 + Vector2(float(place[0]), float(place[1]))
		draw_texture_rect_region(sheet, Rect2(top, Vector2(SMOKE)), Rect2(Vector2(frame * SMOKE.x, 0), Vector2(SMOKE)))


func _draw_fort(at: Vector2) -> void:
	var port := battle.port
	var cell := BattleSim.fort_frame(port)
	var sheet: Texture2D = _tex("res://assets/battle/fort.png")
	draw_texture_rect_region(sheet, Rect2(at - Vector2(FORT) / 2.0, Vector2(FORT)), Rect2(Vector2(cell.x * FORT.x, cell.y * FORT.y), Vector2(FORT)))


func _draw_flag(at: Vector2) -> void:
	var frame := int(_time * 10.0) % 15
	var sheet: Texture2D = _tex("res://assets/battle/white_flag.png")
	draw_texture_rect_region(sheet, Rect2(at - Vector2(27, 20), Vector2(55, 41)), Rect2(Vector2(frame * 55, 0), Vector2(55, 41)))


func _draw_puffs(index: int, layer: int) -> void:
	for effect in _effects:
		if str(effect["kind"]) == "puff" and int(effect["unit"]) == index and int(effect.get("layer", 0)) == layer:
			_draw_effect(effect)


func _draw_effect(effect: Dictionary) -> void:
	match str(effect["kind"]):
		"ball":
			if battle.clock < int(effect["start"]):
				return
			var span := maxi(1, int(effect["end"]) - int(effect["start"]))
			var t := clampf(float(battle.clock - int(effect["start"])) / span, 0.0, 1.0)
			var at := _screen(Vector2(effect["from"]).lerp(effect["to"], t)) + Vector2(effect["lift"]) * (1.0 - t) + Vector2(effect["off"]) * t
			# FUN_00044cc0 runs the four frames up and back down over the flight.
			var step := int(t * 6.0)
			var frame := step if step <= 3 else 6 - step
			draw_texture_rect_region(_tex("res://assets/battle/ball.png"), Rect2(at - Vector2(BALL) / 2.0, Vector2(BALL)), Rect2(Vector2(frame * BALL.x, 0), Vector2(BALL)))
		"puff":
			var frame := (battle.clock - int(effect["start"])) / PUFF_STEP
			if frame < 0 or frame >= PUFF_FRAMES:
				return
			var at := _unit_screen(int(effect["unit"])) + Vector2(effect["place"])
			draw_texture_rect_region(_tex("res://assets/battle/puff.png"), Rect2(at, Vector2(PUFF)), Rect2(Vector2(frame * PUFF.x, 0), Vector2(PUFF)))
		"ram":
			var frame := (battle.clock - int(effect["start"])) / PUFF_STEP
			if frame < 0 or frame >= RAM_FRAMES:
				return
			var at := _screen(effect["at"])
			draw_texture_rect_region(_tex("res://assets/battle/ram.png"), Rect2(at - Vector2(WRECKAGE) / 2.0, Vector2(WRECKAGE)), Rect2(Vector2(frame * WRECKAGE.x, 0), Vector2(WRECKAGE)))
		"blast", "splash":
			var frame := (battle.clock - int(effect["start"])) / ANIM_STEP
			if frame < 0 or frame >= int(effect["frames"]):
				return
			var at := _screen(effect["at"])
			draw_texture_rect_region(_tex("res://assets/battle/%s.png" % effect["kind"]), Rect2(at - Vector2(30, 28), Vector2(60, 56)), Rect2(Vector2(frame * 60, 0), Vector2(60, 56)))


## The original draws the route as BBIBX chunk 10, a 5 x 5 blue dot every 8 pixels along the way
## (seen on the real game). The remake's own, at the user's word (2026-12-03): a thinner dashed line
## in the same rhythm, light blue with a dark edge, as the dots were hard to make out on the sea.
## "Kurs i slag: prikker" on the Innstillinger board draws the original's dots (RemakeOptions).
func _draw_route(index: int) -> void:
	var order: Dictionary = battle.units[index]["order"]
	if str(order.get("kind", "")) != "move":
		return
	var points := PackedVector2Array([_unit_screen(index)])
	for cell in order.get("cells", []):
		points.append(_screen(BattleSim.cell_center(int(cell))))
	if not RemakeOptions.battle_dashes:
		var dot: Texture2D = _tex("res://assets/battle/route_dot.png")
		for at in route_dots(points):
			draw_texture_rect(dot, Rect2(at - ROUTE_DOT / 2.0, ROUTE_DOT), false)
		return
	var dashes := route_dashes(points)
	# Every edge first, so a dash broken at a corner keeps its light middle.
	for dash: Array in dashes:
		var reach := (Vector2(dash[1]) - Vector2(dash[0])).normalized() * ROUTE_EDGE
		draw_line(Vector2(dash[0]) - reach, Vector2(dash[1]) + reach, ROUTE_EDGE_COLOR, ROUTE_WIDTH + ROUTE_EDGE * 2.0, true)
	for dash: Array in dashes:
		draw_line(dash[0], dash[1], ROUTE_COLOR, ROUTE_WIDTH, true)


## The speed a fight starts at and comes back to after a result: the remake's 8, or the
## original's 9 with "Fart i slag: vanlig".
static func start_speed() -> int:
	return SPEED_NORMAL if RemakeOptions.battle_calm else SPEED_ORIGINAL


## The original's dots along a line of points: one every ROUTE_DOT_STEP from the ship, carried on
## round the corners (as drawn before 2026-12-03).
static func route_dots(points: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	var carry := 0.0
	for index in range(1, points.size()):
		var from := points[index - 1]
		var way := points[index] - from
		var length := way.length()
		while length > 0.0 and carry < length:
			out.append(from + way / length * carry)
			carry += ROUTE_DOT_STEP
		carry -= length
	return out


## The dashes along a line of points, [from, to] each: ROUTE_DASH drawn of every ROUTE_DOT_STEP,
## carried on round the corners.
static func route_dashes(points: PackedVector2Array) -> Array:
	var out: Array = []
	var phase := 0.0
	for index in range(1, points.size()):
		var from := points[index - 1]
		var to := points[index]
		var length := from.distance_to(to)
		var along := 0.0
		while along < length:
			var drawn := phase < ROUTE_DASH
			var step := minf((ROUTE_DASH if drawn else ROUTE_DOT_STEP) - phase, length - along)
			if drawn:
				out.append([from.lerp(to, along / length), from.lerp(to, (along + step) / length)])
			along += step
			phase = fmod(phase + step, ROUTE_DOT_STEP)
	return out


func _draw_panel() -> void:
	var bib := "res://assets/battle/"
	draw_texture_rect_region(_tex(bib + "cpu.png"), Rect2(PANEL + CPU_AT, Vector2(BUTTON)), Rect2(Vector2((1 if cpu else 0) * BUTTON.x, 0), Vector2(BUTTON)))
	for side in 2:
		var ours := side == 0
		var owner_side := human_side if ours else 1 - human_side
		var raised := human_side >= 0 and bool(battle.truce[owner_side])
		if raised and int(_time * 2.5) % 2 == 1:
			raised = false
		var frame := side * 2 + (1 if raised else 0)
		draw_texture_rect_region(_tex(bib + "truce.png"), Rect2(PANEL + TRUCE_AT[side], Vector2(BUTTON)), Rect2(Vector2(frame * BUTTON.x, 0), Vector2(BUTTON)))
	var rose := battle.rose_frame()
	draw_texture_rect_region(_tex(bib + "rose.png"), Rect2(PANEL + ROSE_AT, Vector2(ROSE)), Rect2(Vector2(rose * ROSE.x, 0), Vector2(ROSE)))
	_draw_icon(SLOWER, PANEL + SLOWER_AT, false)
	_draw_icon(FASTER, PANEL + FASTER_AT, false)
	var bar := clampi(speed, 0, SPEED_LEVELS - 1)
	var sheet: Texture2D = _tex(bib + "speed.png")
	var across := sheet.get_width() / SPEED_BAR.x
	draw_texture_rect_region(sheet, Rect2(PANEL + SPEED_AT, Vector2(SPEED_BAR)), Rect2(Vector2((bar % across) * SPEED_BAR.x, (bar / across) * SPEED_BAR.y), Vector2(SPEED_BAR)))


## 0x2dcb0's box, seen on the real game: BPANELX chunk 3, the title, the text, the choice, and
## on the plank in the art the ship that steps on and the tick.
func _draw_choice() -> void:
	var at := _choice_at()
	draw_texture(_tex("res://assets/battle/defend_board.png"), at)
	var frame := Balance.flag_frame(battle.defender)
	draw_texture_rect_region(_tex(Balance.flag_sheet("_small")), Rect2(at + Vector2(337, 18), Vector2(20, 15)), Rect2(Vector2((frame % 12) * 20, (frame / 12) * 15), Vector2(20, 15)))
	var head := GFont.numbered(2)
	var body := GFont.numbered(7)
	draw_string(head.font, at + Vector2(36, 40), GameText.text("GEFECHT", "select defend fleet"), HORIZONTAL_ALIGNMENT_LEFT, 300, head.px, Color.WHITE)
	draw_multiline_string(body.font, at + Vector2(36, 57), GameText.text("GEFECHT", "Verteidiger"), HORIZONTAL_ALIGNMENT_LEFT, 325, body.px, -1, Color.WHITE)
	var guard: Dictionary = guards[guard_index]
	var ship_name := str(guard.get("name", "Fleet")) if not guard.is_empty() else str(battle.port.get("name", "Port"))
	draw_string(head.font, at + Vector2(36, 124), tr(ship_name), HORIZONTAL_ALIGNMENT_LEFT, 240, head.px, Color.WHITE)
	_draw_icon(SHIP_ICON, at + CHOICE_NEXT, false)
	_draw_icon(TICK, at + CHOICE_OK, false)


func _draw_icon(frame: int, at: Vector2, lit: bool) -> void:
	draw_texture_rect_region(_tex("res://assets/battle/menu.png"), Rect2(at, Vector2(ICON)), Rect2(Vector2(frame * ICON.x, (1 if lit else 0) * ICON.y), Vector2(ICON)))


func _draw_menu() -> void:
	for index in _menu.size():
		var item: Dictionary = _menu[index]
		_draw_icon(int(item["icon"]), Vector2(item["at"]) - Vector2(ICON) / 2.0, index == _hover)


## The information board (BMENUX "i"), FUN_0003a240 / FUN_0003a450: the fleet card's panel for
## one ship (its order as the title, its hull on the plank, its hold and gauges) or the fort board.
func _update_info(delta: float) -> void:
	if _info_panel == null:
		_info_panel = preload("res://src/view/map/fleet_hover.gd").new()
		add_child(_info_panel)
	if info_unit < 0 or info_unit >= battle.units.size():
		_info_panel.visible = false
		_info_shown = -2
		return
	_info_wait -= delta
	if _info_shown == info_unit and _info_wait > 0.0:
		return
	_info_shown = info_unit
	_info_wait = INFO_REFRESH
	var unit: Dictionary = battle.units[info_unit]
	var owner_key := str(unit["owner"])
	if bool(unit["fort"]):
		_info_panel.show_unit(world, owner_key, str(battle.port.get("name", "")), {}, battle.port)
	else:
		var title := GameText.text("GEFECHT", str(ORDER_NAMES.get(str(unit["order"].get("kind", "")), "Beobachtung")))
		_info_panel.show_unit(world, owner_key, title, unit["ship"], {})
	if not _info_panel.visible or _info_placed != info_unit:
		_info_placed = info_unit
		_info_panel.position = Vector2.ZERO if split else info_place(_info_box(), view)
	_info_panel.visible = true


## The ship board's place, 1.3 0x53a58..0x53b23 (and 0x4e3a2 for one unit's box): the box round the
## units it is opened for, taken as it is in the field's own pixels, neither scaled nor scrolled,
## as a place on the screen. The board's left is the box's left and its top the box's foot, or its
## foot the box's top where it would pass the screen's foot; and it goes no further right than the
## screen allows. So it stands near its ship only near the field's top left. Measured on the real
## Dublin field (2026-12-18): (139, 42) for the corvette on cell 259, corner (178, 330), as this
## gives; a second board, (275, 73), fits the corvette where it was pressed.
static func info_place(box: Rect2, screen: Vector2) -> Vector2:
	var at := Vector2(box.position.x, box.end.y)
	if at.y + INFO_SIZE.y > screen.y:
		at.y = box.position.y - INFO_SIZE.y
	if at.x + INFO_SIZE.x > screen.x:
		at.x = screen.x - INFO_SIZE.x
	return at


## A unit's box in the field's own pixels (0x4eb5e): its corner point less half its frame, the
## frame's size (BSHIPS 79 x 79; the fort's frame for the fort).
static func unit_box(unit: Dictionary) -> Rect2:
	var frame := Vector2(FORT) if bool(unit["fort"]) else Vector2(SHIP)
	var corner := Vector2(unit["pos"]) - HALF_CELL
	return Rect2((corner - (frame / 2.0).floor()).round(), frame)


## 0x52c9a..0x52d5d: the boxes of the units under the press (here the one the board is for) and
## of the human's chosen ships, joined.
func _info_box() -> Rect2:
	var box := unit_box(battle.units[info_unit])
	for index in _ships_selected():
		box = box.merge(unit_box(battle.units[index]))
	return box


# --- Input ---------------------------------------------------------------------------

func _gui_input(event: InputEvent) -> void:
	if battle == null:
		return
	if battle.result != -1:
		# A press held as the result came would otherwise open a menu no release can close.
		_press = {}
		return
	if event is InputEventMouseMotion:
		_mouse = event.position
		tooltip_text = _panel_hint(event.position)
		if not _menu.is_empty():
			_hover = _menu_at(event.position)
		elif _press.has("at") and Vector2(_press["at"]).distance_to(event.position) > 4.0 and int(_press["unit"]) < 0:
			_drag = true
		return
	if not event is InputEventMouseButton:
		return
	var button := event as InputEventMouseButton
	_mouse = button.position
	if button.button_index == MOUSE_BUTTON_RIGHT and button.pressed:
		if _unit_at(button.position) < 0:
			selected.clear()
			info_unit = -1
		return
	if button.button_index != MOUSE_BUTTON_LEFT:
		return
	if not guards.is_empty():
		if button.pressed:
			_choice_click(button.position)
		return
	if button.pressed:
		if _panel_click(button.position):
			return
		# 0x336fc: a press off the open ship board closes it and opens no menu (local_30); one on
		# it does nothing, as the board lies over the field.
		if _info_open():
			if not Rect2(_info_panel.position, _info_panel.size).has_point(button.position):
				info_unit = -1
			return
		_press = {"at": button.position, "time": _time, "unit": _unit_at(button.position), "shift": button.shift_pressed}
		_drag = false
		# 0x124e64: the mouse poll holds the button at once, so the menu stands from the press, and
		# a click shows its middle symbol under the pointer while the button is down.
		_open_menu()
		return
	if not _press.has("at"):
		return
	if not _menu.is_empty():
		if _hover >= 0 and _menu[_hover]["slot"] == Vector2i.ZERO and _time - float(_press["time"]) < HOLD_TIME:
			_quick(_press)
		elif _hover >= 0:
			_act(int(_menu[_hover]["icon"]), _press)
		_menu.clear()
		_hover = -1
	elif _drag:
		_select_rect(Rect2(_press["at"], button.position - Vector2(_press["at"])).abs(), bool(_press["shift"]))
	else:
		_quick(_press)
	_press = {}
	_drag = false


func _unhandled_key_input(event: InputEvent) -> void:
	if not visible or battle == null or not event.is_pressed() or split:
		return
	var key := event as InputEventKey
	if not guards.is_empty():
		match key.keycode:
			KEY_LEFT:
				step_guard(-1)
			KEY_RIGHT:
				step_guard(1)
			KEY_ENTER, KEY_KP_ENTER:
				take_guard()
			KEY_ESCAPE:
				guard_index = guards.size() - 1
				take_guard()
		accept_event()
		return
	# The remake's own: Escape closes the ship board, as it does the remake's other boards.
	if key.keycode == KEY_ESCAPE and _info_open():
		info_unit = -1
		accept_event()
		return
	match key.keycode:
		KEY_PLUS, KEY_KP_ADD, KEY_EQUAL:
			_set_speed(1)
		KEY_MINUS, KEY_KP_SUBTRACT:
			_set_speed(-1)
		_:
			if leader != null:
				_keyboard_half(key)
	accept_event()


## 0x2b, 0x2d: one speed for both halves.
func _set_speed(step: int) -> void:
	var view_of_speed: Control = leader if leader != null else self
	_change_speed(view_of_speed.speed + step)


## The speed level, for both halves; a mirror's goes to the host too (`pace`).
func _change_speed(level: int) -> void:
	var view_of_speed: Control = leader if leader != null else self
	view_of_speed.speed = clampi(level, 0, SPEED_LEVELS - 1)
	if mirror and pace.is_valid():
		pace.call(view_of_speed.speed)


## This is the half played with the keys (Gamepad: a second controller is that human's).
func holds_keys() -> bool:
	return visible and leader != null


## The rest of the keys belong to the second human alone (0x9e76c, FUN_00032510 at 0x34b9c).
func _keyboard_half(key: InputEventKey) -> void:
	match key.keycode:
		KEY_C:
			_toggle_truce()
		KEY_ESCAPE:
			_key_escape()
		KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN:
			if key.shift_pressed:
				var step := {KEY_LEFT: Vector2(-20, 0), KEY_RIGHT: Vector2(20, 0), KEY_UP: Vector2(0, -20), KEY_DOWN: Vector2(0, 20)}
				scroll = (scroll + Vector2(step[key.keycode])).clamp(Vector2.ZERO, FIELD - view)
			else:
				_key_arrow(key)
		KEY_SPACE:
			_key_space()
		_:
			if key.keycode >= KEY_0 and key.keycode <= KEY_9:
				_key_number((int(key.keycode) - KEY_0 + 9) % 10, key.shift_pressed)


## 1-9 and 0: a ship keeps its number when another goes down (+0x2d6). Without Shift the others
## are let go first, whether or not the number still has a ship.
func _key_number(number: int, keep: bool) -> void:
	if not keep:
		selected.clear()
	var ours: Array = []
	for index in battle.units.size():
		if int(battle.units[index]["side"]) == human_side:
			ours.append(index)
	if number < ours.size() and not battle.out_of_fight(battle.units[ours[number]]) and not selected.has(ours[number]):
		selected.append(ours[number])
		_cursor = ours[number]


func _choice_at() -> Vector2:
	return HALF_CHOICE_AT if view.x < SIZE.x else CHOICE_AT


func _choice_click(at: Vector2) -> void:
	if Rect2(_choice_at() + CHOICE_NEXT, Vector2(ICON)).has_point(at):
		step_guard(1)
	elif Rect2(_choice_at() + CHOICE_OK, Vector2(ICON)).has_point(at):
		take_guard()


## The next choice, placed on the field at once.
func step_guard(step: int) -> void:
	guard_index = posmod(guard_index + step, guards.size())
	_give(Commands.BattleGuard.new(str((guards[guard_index] as Dictionary).get("id", ""))))
	var first := _first_of(1)
	if first >= 0:
		open_on(first)


## The choice stands and the fight begins.
func take_guard() -> void:
	var guard: Dictionary = guards[guard_index]
	guards.clear()
	_give(Commands.BattleGuard.new(str(guard.get("id", "")), true))
	if leader != null:
		leader.held = false
		_cursor = _first_of(human_side)


## 0x1d649..0x1d8b0: the panel's widgets have MOUSE.TXT's "b:" hints.
func _panel_hint(at: Vector2) -> String:
	at -= _panel_shift()
	for area in [[PANEL + CPU_AT, Vector2(BUTTON), "b: cpu battle"], [PANEL + TRUCE_AT[0], Vector2(BUTTON), "b: cap"],
			[PANEL + SLOWER_AT, Vector2(ICON), "b: speeddown"], [PANEL + FASTER_AT, Vector2(ICON), "b: speedup"],
			[PANEL + ROSE_AT, Vector2(ROSE), "b: windrose"], [PANEL + SPEED_AT, Vector2(SPEED_BAR), "b: speed"]]:
		if Rect2(area[0], area[1]).has_point(at):
			return GameText.text("MOUSE", str(area[2]))
	return ""


func _panel_shift() -> Vector2:
	if split:
		return Vector2(view.x - SIZE.x, 0)
	return view - SIZE + Vector2(0, PANEL_DROP)


func _panel_click(at: Vector2) -> bool:
	at -= _panel_shift()
	if Rect2(PANEL + CPU_AT, Vector2(BUTTON)).has_point(at):
		cpu = not cpu
		if human_side >= 0:
			_give(Commands.BattleAuto.new(cpu))
		return true
	if Rect2(PANEL + TRUCE_AT[0], Vector2(BUTTON)).has_point(at):
		_toggle_truce()
		return true
	if Rect2(PANEL + SLOWER_AT, Vector2(ICON)).has_point(at):
		_change_speed(speed - 1)
		return true
	if Rect2(PANEL + FASTER_AT, Vector2(ICON)).has_point(at):
		_change_speed(speed + 1)
		return true
	return Rect2(PANEL - Vector2(2, 0), Vector2(78, 86)).has_point(at)


func _info_open() -> bool:
	return info_unit >= 0 and _info_panel != null and _info_panel.visible


func _toggle_truce() -> void:
	if human_side >= 0:
		_give(Commands.BattleTruce.new(not bool(battle.truce[human_side])))
		# 1.3 0x52894 (1.0 FUN_00032510): the truce flag's widget (+0x9923e) clicks either way, in
		# the battle with screens ([0x1a7914], built at 0x49480 unless 0x1a7880 is set).
		noise.emit("click")


## Every order of this view goes here, for the half it shows: to the game's session (online the
## host), or with none straight to the battle, checked as the session would. "" or the refusal.
func _give(command: Object) -> String:
	command.set("side", human_side)
	if submit.is_valid():
		return str(submit.call(command))
	return str(command.call("on", battle, world))


func _own_units() -> Array:
	var out: Array = []
	for index in battle.units.size():
		if int(battle.units[index]["side"]) == human_side and not battle.out_of_fight(battle.units[index]):
			out.append(index)
	return out


## The inverse of `_screen`. The original takes the click over 1.6 as a corner point and its
## cell as the one whose corner is nearest (0xa40b0, `BattleSim.cell_at`).
func _field_at(at: Vector2) -> Vector2:
	return (at + scroll) / SCALE + HALF_CELL


func _unit_at(at: Vector2) -> int:
	var point := _field_at(at)
	var best := -1
	var best_distance := PICK_RADIUS
	for index in battle.units.size():
		var unit: Dictionary = battle.units[index]
		var state := int(unit["state"])
		if state == BattleSim.SINKING or state == BattleSim.SUNK or state == BattleSim.ESCAPED:
			continue
		var distance := point.distance_to(unit["pos"])
		if distance < best_distance:
			best_distance = distance
			best = index
	return best


func _is_own(index: int) -> bool:
	return index >= 0 and int(battle.units[index]["side"]) == human_side


## The seated human is always "player" in the rules; a parked seat keeps its nation id until lent.
func _human_owner(owner: String) -> bool:
	if owner == "player":
		return true
	return world != null and Seats.at_table(world, owner)


## 0x34273..0x34636, the mode for what is under the pointer. Nothing else with no ship in hand; a
## fort is only attacked, and the side holding a port has its fort and no orders for it.
func _open_menu() -> void:
	var at: Vector2 = _press["at"]
	var index := int(_press["unit"])
	var count := _ships_selected().size()
	var mode := -1
	# Seen on the real game: a held own ship with none in hand is taken in hand, and has the menu.
	if count == 0 and _is_own(index) and not bool(battle.units[index]["fort"]) and not battle.out_of_fight(battle.units[index]):
		selected = [index]
		count = 1
	if index >= 0:
		if _is_own(index):
			mode = 0 if count == 1 else (1 if count > 1 else -1)
		elif count > 0 and not battle.out_of_fight(battle.units[index]):
			mode = 8 if battle.port_battle else 4
	elif count > 0:
		var cell := battle.cell_at(_field_at(at))
		if _at_edge(at, cell):
			mode = 3
		elif battle.open_cell(cell):
			mode = 2
	# Seen on the real game: a fleet defending the port has the full menus while ships are in hand.
	if battle.port_battle and human_side == 1 and count == 0:
		mode = -1
		if index >= 0:
			mode = 9 if _is_own(index) else 10
	if mode < 0:
		return
	# 1.3 0x52f12: the order menu clicks as it opens at the press (0x1cd80, BMENUX).
	noise.emit("click")
	_lay_menu(at, mode)
	_hover = _menu_at(at)


func _lay_menu(at: Vector2, mode: int) -> void:
	_menu.clear()
	var icons: Array = MENU_MODES[mode]
	for slot in icons.size():
		if int(icons[slot]) >= 0:
			var place := Vector2(slot % 3 - 1, slot / 3 - 1) * MENU_STEP
			_menu.append({"icon": icons[slot], "at": at + place, "slot": Vector2i(slot % 3 - 1, slot / 3 - 1)})


func _at_edge(at: Vector2, cell: int) -> bool:
	var cells: Array = battle.level.get("cells", [])
	if cell >= 0 and cell < cells.size() and int(cells[cell]) == BattleSim.EDGE:
		return true
	var margin := 16.0
	return at.x < margin or at.y < margin or at.x > view.x - margin or at.y > view.y - margin


func _menu_at(at: Vector2) -> int:
	for index in _menu.size():
		if Vector2(_menu[index]["at"]).distance_to(at) <= ICON.x * 0.6:
			return index
	return -1


func _act(icon: int, press: Dictionary) -> void:
	var at: Vector2 = press["at"]
	var index := int(press["unit"])
	var cell := battle.cell_at(_field_at(at))
	match icon:
		# Only this half's own units are taken in hand or held: in a split battle the keyboard
		# cursor walks over both sides.
		SELECT:
			if selected.has(index):
				selected.erase(index)
			elif _is_own(index):
				selected.append(index)
		HOLD:
			# 1.3 0x5338d: the ships in hand and the one pressed.
			if _is_own(index):
				if not selected.has(index):
					selected.append(index)
				_order_selected({"kind": "hold"})
		GUARD:
			_order_selected({"kind": "guard", "friend": index})
		ATTACK:
			_order_selected({"kind": "attack", "target": index})
		BOARD:
			_order_selected({"kind": "board", "target": index}, true)
		RAM:
			_order_selected({"kind": "ram", "target": index}, true)
		INFO:
			info_unit = -1 if info_unit == index else index
		SAIL:
			_order_selected({"kind": "move", "cells": [cell]}, true)
		ROUTE:
			_order_selected({"kind": "move", "cells": [cell]}, true, true)
		FLEE:
			_order_selected({"kind": "flee"}, true)


## The quick choice: a click on an own ship selects it, on an enemy attacks it, on the water
## sails there. The fort is always in hand, and its menu's middle is the i (mode 9).
func _quick(press: Dictionary) -> void:
	var index := int(press["unit"])
	if index >= 0:
		if _is_own(index) and bool(battle.units[index]["fort"]):
			_act(INFO, press)
		elif _is_own(index):
			if not bool(press["shift"]):
				selected.clear()
			if not selected.has(index):
				selected.append(index)
		elif not battle.out_of_fight(battle.units[index]):
			_order_selected({"kind": "attack", "target": index})
		return
	var cell := battle.cell_at(_field_at(press["at"]))
	if battle.open_cell(cell):
		_order_selected({"kind": "move", "cells": [cell]}, true)


func _ships_selected() -> Array:
	var out: Array = []
	for index in selected:
		if _is_own(index) and not bool(battle.units[index]["fort"]) and not battle.out_of_fight(battle.units[index]):
			out.append(index)
	return out


## 1.3 0x4ead0: the units in hand, which take the orders: the chosen ships still in the fight, and
## this side's fort always.
func _in_hand() -> Array:
	return _own_units().filter(func(index: int) -> bool: return selected.has(index) or bool(battle.units[index]["fort"]))


## 1.3 0x5338d..0x53a4d (1.0 0x34d46..0x357a3): the units in hand take the order and leave the hand
## (0x4ea80), but for a route's points (0x536e8), after which they stay in it. One line is spoken for
## them all, its mood their mean harm (0x14bf0: the damage and the leaks, not the morale, read
## 2026-12-04). The other lines, such as a ship that starts to sink, take the ship's morale byte +2
## (0x40f5e).
func _order_selected(order: Dictionary, ships_only := false, route := false) -> void:
	var kind := str(order["kind"])
	var harm := 0
	var count := 0
	var fort := false
	var shot := false
	var calls := true
	for index: int in _in_hand():
		var unit: Dictionary = battle.units[index]
		# 0x534ac: the ship that is guarded takes no order.
		if (ships_only and bool(unit["fort"])) or int(order.get("friend", -1)) == index:
			continue
		if _give(Commands.BattleOrder.new(index, order, route, calls)) != "":
			continue
		# 0x5342d, 0x53505: the anchor and the shield call the controllers for each ship, the other
		# orders once for all (0x536dd, 0x537ba, 0x53a4d).
		calls = kind in ["hold", "guard"]
		if not route:
			selected.erase(index)
		count += 1
		harm += int(battle.port.get("fort_damage", 0)) if bool(unit["fort"]) else battle.harm(unit["ship"])
		fort = fort or bool(unit["fort"])
		shot = shot or battle.shot_left(unit) > 0
	if count > 0:
		@warning_ignore("integer_division")
		speak.emit(_order_line(kind, fort, shot), _speaker(), harm / count)


## The line that answers an order. The sword's (0x539d1..0x53a3d): no shot when none in hand has any,
## the fort's when a fort is in hand, else the ships'.
static func _order_line(kind: String, fort: bool, shot: bool) -> String:
	if kind == "attack":
		return "nomuni" if not shot else ("fort_att" if fort else "att")
	return str({"move": "nav", "flee": "nav", "guard": "def", "hold": "stop", "board": "boarding", "ram": "ram"}[kind])


## Whose voice answers: the nation this half plays (+0x9e770).
func _speaker() -> String:
	return "player2" if leader != null else (battle.attacker if human_side == 0 else battle.defender)


func _say_unit(event: String, index: int) -> void:
	var unit: Dictionary = battle.units[index]
	if not bool(unit["fort"]):
		speak.emit(event, "player2" if leader != null else str(unit["owner"]), int(unit["ship"].get("morale", 0)))


## 0x40f75: a ship that starts to sink says so once. The reef and sand lines belong to code that
## nothing reaches (see "Reefs and sand, cut" in notes/ghidra/rules.md).
func _hear_states() -> void:
	for index in battle.units.size():
		var state := int(battle.units[index]["state"])
		if _heard.get(index, -1) == state:
			continue
		_heard[index] = state
		if state == BattleSim.SINKING or (state == BattleSim.SUNK and (battle.units[index] as Dictionary).has("kraken")):
			_say_unit("sink", index)


func _select_rect(rect: Rect2, add: bool) -> void:
	if not add:
		selected.clear()
	for index in _own_units():
		if rect.has_point(_screen(battle.units[index]["pos"])) and not selected.has(index):
			selected.append(index)

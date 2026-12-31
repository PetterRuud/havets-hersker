class_name BattleSim
extends RefCounted

## The unseen battle, FUN_000320a0: the engine of the visible battle run without drawing.
## Ships sail a 23 x 17 hex field (DATA\BBACKnn.HEX), fire broadsides at the nearest enemy
## in range, and the volleys land after their flight time. See notes/ghidra/battle.md
## "Battles: the map".

const LEVELS_PATH := "res://assets/battle/levels.json"
const LEVEL_TABLES_PATH := "res://src/data/battle_levels.json"
const LEVEL_ROWS := 60
const COLS := 23
const ROWS := 17
const CELL_W := 30
const ROW_H := 30
const SEA := 0

# States of the + 0xb3 block's byte +2.
const FIGHTING := 6
const SUNK := 0x0b
const STRUCK := 0x0c
## FUN_0003ea80: what a struck ship adds to its time per pixel.
const STRUCK_PIXEL_TIME := 20
# 0x0e sailed off the field. The original's 0x13 is a ship run aground, which the remake lacks.
const ESCAPED := 0x0e
const SINKING := 0x15
## FUN_00041d60: the sinking timer +0x3135 (0x40ea9, 1.3 0x5b5c0). A sinking ship still counts
## until it runs out.
const SINK_TIME := 50
## The sinking film FUN_00041d60 starts as the timer runs out (1.0 0x30750, 1.3 0x4fa00): BANIMX
## chunk 8, 9, 11 or 12 by the heading, frames 0..8 at 6 a second (60 / 6 = 10 clock units a
## frame), stopping after 9 steps. Only a battle that is shown plays it (1.3 0x1a7880).
const SINK_FILM_FRAMES := 9
const SINK_FILM_STEP := 10
## 0x2884a: the timer +0xa20aa. With a result set the fight runs on this long, and a result
## that goes away again carries the fight on.
const CLOSE_TIME := 300
const EDGE := 4
# A unit's "leg", the cell its straight run leads to: none yet, and the run over the field's edge.
const NO_LEG := -1
## The pass of the original's loop that _pixel_steps counts by, in clock units, when seen_passes
## is 0 (the fixed pass the tests step by). The game runs the shown fight at SHOWN_PASSES instead.
## It must be a multiple of CLOCK_STEP.
const SAIL_PASS := 2
## Passes of the shown loop (1.3 0x51420) on each BIOS tick, timed in DOSBox-X on 2026-12-20 at
## 60000 cycles, the cycles tools/dosbox/run.conf plays at (notes/ghidra/battle.md, "The battle
## clock"): 4.0 idle, 3.9 with ten ships under the fort's fire, 4.5 with two left; at 30000 cycles
## about 2, so the loop runs as fast as the machine and waits on no retrace. The clock moves only
## on the tick, by tick_units, and a ship's count gains the whole time since its last pixel on
## every pass (_pixel_steps), so the passes set how fast ships sail. tools/fort_attack.gd "seen"
## wins 0 of 8 at 1 pass a tick, 2 at 2, 7 at 3, 6 at 4 and all 8 from 8 up.
const SHOWN_PASSES := 4
const OFF_FIELD := -2
## Pixels enough for any straight run, for a fight with no human side (_pixel_steps).
const UNSEEN_RUN := 4096

# FUN_0002a620's results; the original's 99 is a draw. Its 0x66, every ship stuck, is tested only
# under the -bto switch (1.3 0x1a7888), so a fight runs until it settles, as in 1.3 (issue #15).
const ATTACKER_WON := 0
const DEFENDER_WON := 1
const DRAW := 99
const TRUCE := 100
## The kraken's try, each ship's timer +0x316f (`0x3c36c`), in clock units.
const KRAKEN_STEP := 1000
## Headings the kraken can take a ship at (`0x40dc1`): the film's ship lies on that diagonal.
const KRAKEN_HEADINGS: Array[int] = [21, 22, 23, 0, 1, 2, 3, 9, 10, 11, 12, 13, 14, 15]

# With seen_passes 0 a pass of the shown battle steps the clock by 2 (SAIL_PASS).
const CLOCK_STEP := 2
## The BIOS tick, the PIT's 1193182 Hz over 65536. The battle clock (1.3 0x46c70, 1.0
## FUN_00025ce0) reads DOS's time of day (int 21h AH=2Ch through Watcom's clock(), 0x101966 and
## 0x101900), which moves only on this tick, as chop(hundredths / 100 x 60) and adds chop(the
## sixtieths gone by x the speed scale 0x1a7900): tick_units.
const TICK_HZ := 1193182.0 / 65536.0
## 1.3 0x48f8b: a fight with no human side takes the speed table's last entry (0x1a7ae8).
const TOP_LEVEL := 21
## Passes of the unseen loop (1.3 0x510a0) for each BIOS tick: the machine's, as the loop draws
## nothing and waits on nothing. The clock moves on one pass in this many (tick_units at
## TOP_LEVEL, 72 or 97) and stands still on the rest, while a ship sails a cell every pass. 40
## keeps the remake's old average of 2 units a pass; tools/fort_attack.gd's results are the same
## from 10 passes a tick up (notes/ghidra/battle.md, "The battle clock").
const UNSEEN_PASSES := 40
## 1.3 0x49462: the shown loop's controller timer +0x9e756 has a period of 300 on the battle clock.
const CONTROL_PERIOD := 300

# 0x190370 gun range by type (1.3 0x152a9c). A unit opens fire within 0.074 of it (0x19c594,
# 1.3 0x16808c) and keeps firing at its target out to 0.111 (0x19c590); a fort's R is 1.2 times
# more (0x19c588, 1.3 0x168090). FUN_0003f550 0x3f644..0x3f6f9, FUN_00041980 0x419c5..0x41a04.
const RANGE := [1300, 1828, 2285, 987]
const RANGE_SCALE := 0.111
const OPEN_SCALE := 0.074
const FORT_REACH := 1.2
# FUN_00030460: the base firing interval by type, in seconds.
const INTERVAL := [6, 7, 8, 9]
# FUN_00031020: the first ball is aimed at the target give or take 15 pixels (random(30) - 15).
const BALL_SPREAD := 15
const VOLLEYS := 5
# 0x190874 men per gun by type.
const MEN_PER_GUN := [5, 7, 10, 13]
# FUN_000145e0 runs at most every 120 clock units (+0x52).
const BOARD_STEP := 120
# The 24 headings of the ship pictures (+0x38, 15 degrees each): 3 is up the screen and
# they turn clockwise, so 9 is east and 21 west. FUN_0002b090 starts an attacker on 13,
# 9 or 5 and a defender on 17, 21 or 1 by its start row (y under 160, under 320, else).
const HEADING_UP := 3
# FUN_0003ed50: the six hex headings (+0x30bf) as pictures, and the turn: one picture every
# 8 clock units, two while more than 8 away.
const HEX_PICTURE := [1, 5, 9, 13, 17, 21]
const TURN_STEP := 8
# FUN_0003e750: for each battle wind the two hex headings beside it, then the one it blows
# from (-1 between two headings). Sailing into it is slow, sailing away fast.
const WIND_HEXES := [[], [0, 2, 1], [1, 3, 2], [2, 4, 3], [3, 4, -1], [3, 5, 4], [4, 0, 5], [5, 1, 0], [0, 1, -1]]
const START_HEADINGS := [[13, 9, 5], [17, 21, 1]]
# FUN_00020eb0: a side's strength score, the sum of FUN_000d4f50 / 260 x 100.
const SIDE_SCALE := 100.0 / 260.0
# 0x193290 strength by hull, in YARD_HULLS order.
const HULL_STRENGTH := [6, 14, 20, 6, 26]
# Bits of the side word: its level is the low five, then these.
const SIDE_PIRATE := 0x80
const SIDE_ATTACKER := 0x40
const SIDE_DEFENDER := 0x20
# The ship orders (entry byte +0x10), with the command each one gives.
const FLEE := 1
const BOARD := 2
const RAM := 3
const GUARD := 4
const ATTACK := 5
# 0x1901b8 the side words and 0x190164 their rows, ship masks for FLEE, BOARD, RAM, GUARD
# and ATTACK (FUN_000211a0 tests them last to first).
const SIDE_ROWS := {
	0xdf: [0x00, 0xc0, 0x30, 0x00, 0xe8], 0xbc: [0x00, 0xc0, 0x30, 0x00, 0xe8],
	0xa2: [0x30, 0x00, 0x00, 0x00, 0xe0], 0xa1: [0xf0, 0x00, 0x00, 0x00, 0xe8],
	0x50: [0x00, 0xc1, 0x00, 0x00, 0xe0], 0x48: [0x00, 0x81, 0x00, 0x00, 0xe0],
	0x44: [0x00, 0x00, 0x00, 0x00, 0xe0], 0x42: [0x00, 0x00, 0x00, 0x00, 0xe0],
	0x41: [0x00, 0x00, 0x00, 0x00, 0xe0], 0x30: [0x00, 0xc1, 0x00, 0x00, 0xe0],
	0x28: [0x22, 0x81, 0x00, 0x00, 0xe0], 0x24: [0x66, 0x00, 0x00, 0x00, 0xe0],
	0x22: [0x66, 0x00, 0x00, 0xf0, 0xe8], 0x21: [0x66, 0x00, 0x00, 0xe0, 0x00],
}
# FUN_00021400: the goods that make a ship worth saving (spices, precious metal, ivory).
const TREASURE := [3, 9, 12]

# FUN_001132e0 / FUN_001131f0: the zone draw from random(255), [miss, 3, 2, 1] limits.
const SHIP_ZONES := [100, 135, 145, 180]
const SHIP_ZONES_LUCKY := [70, 120, 145, 180]
const FORT_ZONES := [40, 130, 150, 190]
const FORT_ZONES_LUCKY := [10, 120, 150, 190]
# FUN_001131c0: a ship's shot at a fort hits the fort on random(255) >= 140, else the town.
const TOWN_ZONE := 140
# 0x193958 crew lost and 0x193918 damage +0x21, by zone 0..3 and gun type.
const CREW_HIT := [[3, 4, 5, 6], [2, 2, 2, 2], [1, 1, 1, 1], [0, 0, 0, 0]]
const DAMAGE_HIT := [[5, 8, 10, 12], [25, 28, 30, 30], [12, 12, 15, 15], [1, 1, 2, 2]]
# 0x193798 garrison and 0x193858 fort damage by places 0..11 and gun type.
const GARRISON_HIT := [
	[5, 5, 6, 6], [5, 5, 6, 6], [4, 5, 5, 6], [4, 4, 5, 6], [3, 4, 5, 5], [3, 3, 4, 5],
	[2, 3, 4, 4], [2, 2, 3, 4], [1, 2, 3, 3], [1, 1, 2, 3], [1, 1, 2, 3], [1, 1, 2, 3],
]
const FORT_HIT := [
	[99, 99, 99, 99], [3, 4, 5, 6], [3, 4, 5, 6], [3, 4, 5, 6], [2, 3, 4, 5], [2, 3, 4, 5],
	[2, 2, 3, 4], [2, 2, 3, 4], [1, 2, 3, 3], [1, 2, 3, 3], [1, 1, 2, 3], [1, 1, 2, 3],
]
const GARRISON_MAX := 800
const POPULATION_MIN := 100
const POPULATION_MAX := 50000

static var _levels: Array = []
static var _level_tables: Dictionary = {}

var world: World
var level: Dictionary = {}
var units: Array = []
var clock := 0
var port_battle := false
var port: Dictionary = {}
var attacker := ""
var defender := ""
var attacker_fleet: Dictionary = {}
var defender_fleet: Dictionary = {}
var result := -1
## The loads the attacker took with the port (0x1b4940).
var loot := 0
## Sides steered by the computer (FUN_00020e80). The visible battle clears the human's side
## while the "Computerkampf" switch is off.
var auto_sides := [true, true]
## The truce flags over the wind rose: each side's offer. Both together end the fight (100).
var truce := [false, false]
## What the visible battle draws: shots fired and landed, as {kind, from, to, clock, ...}.
var events: Array = []
## True while the battle is drawn (`0x1b1aa0` clear). The kraken's film only starts then.
var shown := false
## No human on either side (1.3 0x1a787c, set with 0x1a7880 at 0x48f7f, 1.0 0x1b1aa0): every
## straight run ends in the pass it starts, turns are made at once, and a volley lands on the
## next pass, as no ball flies (see "The remake's unseen engine" in notes/ghidra/battle.md).
var unseen := false
## FUN_00027fd0: a battle in about 1 of 55 may bring the kraken (random(500) > 490, `0x1b47ed`),
## and it takes at most one ship (`0x1b47ee`).
var kraken_battle := false
var kraken_done := false
var _attacker_count := 0
var _defender_count := 0
## Passes of the battle's loop run, and in an unseen fight the BIOS ticks gone by (_advance).
var passes := 0
var ticks := 0
## UNSEEN_PASSES for this fight (tools/fort_attack.gd tries others).
var unseen_passes := UNSEEN_PASSES
## The shown fight's passes for each BIOS tick, at speed level seen_level (which the view and the
## host set to their speed before each pass), the clock moving by tick_units on one pass in this
## many: SHOWN_PASSES in the game. 0 keeps a fixed pass of CLOCK_STEP units (SAIL_PASS), for the
## tests that step the clock themselves; tools/fort_attack.gd tries others.
var seen_passes := SHOWN_PASSES
var seen_level := 9
## The clock's change in the pass being run (_turn).
var _pass_step := CLOCK_STEP
var _pass_clock := 0
## The shown loop's controller timer (+0x9e756): its whole periods counted so far.
var _control_periods := 0
## +0x9e766, the shown loop's call for the controllers: set at the start (0x51ced..0x51d31) and
## raised by the human's orders; above 2 the controllers run and it drops by 2 (0x5566c).
var wake := 0
## The battle wind, 1..8 clockwise from the north-east, 0 calm (map object +0x20).
var wind := 0
## How strong that wind is (World.local_wind, 0..16). Nothing of the fight goes by it: the sea of
## "Grafikk: ny" runs higher in a strong one (SeaWater).
var wind_strength := 0
## The fort's value when the battle began, for the war record.
var fort_worth := 0
## 0x1b1a98 (1.3 0x1a7878): a broadside has been fired in this battle (FUN_000305e0).
var fired := false
## Controller bytes +0x14 (the first step) and +0x15 (no more truce offers), by side.
var _first_control := [true, true]
var _truce_over := [false, false]
## The pending battle this one was begun from (World.begin_battle), for the defender's choice.
var entry: Dictionary = {}
## FUN_0002dcb0's choice of the port's defender is made (Commands.BattleGuard).
var guard_chosen := false


## FUN_00026940 (fleet against fleet) or FUN_00026ab0 (fleet against a port's fort).
## defender_fleet is empty for a port battle.
static func fight(world_ref: World, attacking: Dictionary, attacking_owner: String, defending: Dictionary, defending_owner: String, at_port: Dictionary = {}) -> BattleSim:
	var battle := setup(world_ref, attacking, attacking_owner, defending, defending_owner, at_port)
	battle.run()
	return battle


## The battle placed on its field and not yet fought. The visible battle steps it with tick().
static func setup(world_ref: World, attacking: Dictionary, attacking_owner: String, defending: Dictionary, defending_owner: String, at_port: Dictionary = {}) -> BattleSim:
	var battle := BattleSim.new()
	battle.world = world_ref
	# FUN_00026940 and FUN_00026ab0 start by adding to the table at 0x21282c.
	if world_ref != null:
		world_ref.resent(str(at_port.get("owner", defending_owner)) if not at_port.is_empty() else defending_owner, attacking_owner)
	battle.attacker = attacking_owner
	battle.defender = defending_owner
	battle.attacker_fleet = attacking
	battle.defender_fleet = defending
	# New arrays each fight so a prior Computerkampf or hot-seat cannot stick.
	battle.auto_sides = [true, true]
	battle.truce = [false, false]
	battle.port = at_port
	battle.port_battle = not at_port.is_empty()
	if battle.port_battle and world_ref != null:
		battle.fort_worth = Planner.fort_value(world_ref, at_port)
	var at: Vector2 = Vector2(attacking.get("pos", Vector2.ZERO))
	if battle.port_battle:
		at = Vector2(at_port.get("water", at_port.get("map", at)))
	# 1.3 0x48f57 (1.0 0x282ad) counts the human sides (0x559c0, the nations' +0x3034): the
	# seated player or a human parked in hot seat.
	var human := is_human(world_ref, attacking_owner) or is_human(world_ref, defending_owner)
	battle.unseen = not human
	# 1.3 0x497d2 (1.0 0x28c74): with no human side the level is index 7, level 8, the open sea.
	battle.level = choose_level(world_ref, at, human)
	battle.kraken_battle = world_ref != null and world_ref._roll(500) > 490
	# 1.3 0x48f57 (1.0 0x282ad): with no human side the fight runs unseen and the kraken is cleared.
	if not human:
		battle.kraken_battle = false
	if human:
		var local := world_ref.local_wind(at)
		battle.wind = battle_wind(local)
		battle.wind_strength = local.y
	battle._join_side(attacking, attacking_owner, 0, battle.level.get("attackers", []))
	if battle.port_battle:
		battle._join_fort(at_port, defending_owner)
	else:
		battle._join_side(defending, defending_owner, 1, battle.level.get("defenders", []))
	return battle


static func is_human(world_ref: World, owner: String) -> bool:
	if owner == "player":
		return true
	return world_ref != null and owner != "" and owner != "neutral" and Seats.parked(world_ref, owner)


## The speed table (1.3 0x565f0 into 0x1a7a94): level ^ 5 x (30 / 22 ^ 5) + 0.5, kept as floats,
## so 0.5 at the slowest, 0.84 at the start (level 9, the last under 1.0) and 24.27 at the top.
static func speed_scale(level: int) -> float:
	var step := PackedFloat32Array([30.0 / pow(22.0, 5.0)])[0]
	return PackedFloat32Array([pow(float(level), 5.0) * step + 0.5])[0]


## The battle clock's step on BIOS tick `tick` of a fight (1.3 0x46c70): DOS's hundredths
## (DOSBox: tick x 100 / TICK_HZ, cut) as chop(hundredths / 100 x 60), the change in those
## sixtieths times the level's scale, cut. So 3 or 4 sixtieths a tick, and at the start's 0.84
## the clock goes up 2 or 3 (about 41.8 a second), at the top's 24.27 by 72 or 97.
static func tick_units(tick: int, level: int) -> int:
	return int(float(_sixtieths(tick) - _sixtieths(tick - 1)) * speed_scale(level))


static func _sixtieths(tick: int) -> int:
	var hundredths := int(float(maxi(tick, 0)) * 100.0 / TICK_HZ)
	return hundredths * 3 / 5


## Real time to battle clock, as the shown fight runs it (SeaBattle, BattleHost): the BIOS ticks
## in `delta` seconds, each worth tick_units at the level.
class Pace:
	extends RefCounted
	var carry := 0.0
	var ticks := 0
	var _units := 0
	var _passes := 0.0

	## Real time to passes of the shown loop: `per_tick` on each BIOS tick, the battle's
	## seen_passes, as the original's loop runs as fast as the machine; with 0 one for each
	## CLOCK_STEP units at the level.
	func passes(delta: float, level: int, per_tick: int) -> int:
		if per_tick <= 0:
			_units += units(delta, level)
			var steps := _units / BattleSim.CLOCK_STEP
			_units -= steps * BattleSim.CLOCK_STEP
			return steps
		_passes += delta * BattleSim.TICK_HZ * per_tick
		var whole := int(_passes)
		_passes -= whole
		return whole

	func units(delta: float, level: int) -> int:
		carry += delta * BattleSim.TICK_HZ
		var out := 0
		while carry >= 1.0:
			carry -= 1.0
			ticks += 1
			out += BattleSim.tick_units(ticks, level)
		return out


## 0x51ced..0x51d31: the call for the controllers as the shown fight starts: 1, one more with
## both sides on Computerkampf (+0x9e752, +0x9e754), and one more in a port battle with one human
## side (0x559c0). Above 2 they run on the first pass; else first when the timer comes round.
func _start_wake() -> int:
	var humans := int(is_human(world, attacker)) + int(is_human(world, defender))
	return 1 + int(bool(auto_sides[0]) and bool(auto_sides[1])) + int(port_battle and humans == 1)


## 0x52531..0x52543: the Computerkampf switch turned on puts a whole period on the controllers'
## timer, so they run on the next pass.
func control_soon() -> void:
	_control_periods -= 1


static func levels() -> Array:
	if _levels.is_empty():
		var file := FileAccess.open(LEVELS_PATH, FileAccess.READ)
		if file != null:
			var parsed: Variant = JSON.parse_string(file.get_as_text())
			if parsed is Array:
				_levels = parsed
	return _levels


## FUN_00028920: the level is the map's own, DATA/WORLDnn.LEV by the cell (FUN_000420d0), column
## by column, counted from 0. BLEVELS.DAT's land code plays no part. Level 8 is the open sea.
static func choose_level(world_ref: World, at: Vector2, human := true) -> Dictionary:
	var open_sea: Dictionary = {}
	var wanted := 8
	var table := str(level_tables().get(world_ref.chart_id, ""))
	var cell := Vector2i(floori(at.x / 8.0), floori(at.y / 8.0))
	var index := cell.x * LEVEL_ROWS + cell.y
	if human and index >= 0 and index < table.length():
		wanted = table.unicode_at(index) - 48 + 1
	for entry in levels():
		if int(entry["level"]) == wanted:
			return entry
		if int(entry["level"]) == 8:
			open_sea = entry
	return open_sea


static func level_tables() -> Dictionary:
	if _level_tables.is_empty():
		var parsed = JSON.parse_string(FileAccess.get_file_as_string(LEVEL_TABLES_PATH))
		if parsed is Dictionary:
			_level_tables = parsed
	return _level_tables


## FUN_00021dc0 / FUN_00021e20: a cell's pixel corner on the offset hex grid.
static func cell_pixel(cell: int) -> Vector2:
	var row := cell / COLS
	var col := cell % COLS
	return Vector2(col * CELL_W + (row & 1) * (CELL_W / 2) - CELL_W / 2 - 2, row * ROW_H)


static func cell_center(cell: int) -> Vector2:
	return cell_pixel(cell) + Vector2(CELL_W / 2, ROW_H / 2)


## 1.3 0xa40b0 (read 2026-12-18): the cell whose corner is nearest the point, taken as a corner
## point in whole pixels, from the 3 x 3 cells at and after (x / 30, y / 30); the table it searches
## holds the corners (0xa3ec8..0xa3ef5). The remake's points are the cells' middles, so this is
## the nearest middle. The first of equals wins, rows before columns. The search is held to the
## grid, where the original's reads on past it.
func cell_at(point: Vector2) -> int:
	var corner := Vector2i(int(point.x - CELL_W / 2), int(point.y - ROW_H / 2))
	var row0 := clampi(_toward_zero(corner.y, ROW_H), 0, ROWS - 1)
	var col0 := clampi(_toward_zero(corner.x, CELL_W), 0, COLS - 1)
	var best := -1
	var best_d := 0x7fffffff
	for row in range(row0, mini(row0 + 3, ROWS)):
		for col in range(col0, mini(col0 + 3, COLS)):
			var at := Vector2i(cell_pixel(row * COLS + col))
			var d := (corner - at).length_squared()
			if d < best_d:
				best_d = d
				best = row * COLS + col
	return best


## The division of `idiv`: towards zero.
static func _toward_zero(value: int, by: int) -> int:
	return value / by if value >= 0 else -(-value / by)


func open_cell(cell: int) -> bool:
	var cells: Array = level.get("cells", [])
	return cell >= 0 and cell < cells.size() and int(cells[cell]) == SEA


static func neighbours(cell: int) -> Array:
	var row := cell / COLS
	var col := cell % COLS
	var shift := row & 1
	var out: Array = []
	for step in [Vector2i(-1, 0), Vector2i(1, 0), Vector2i(shift - 1, -1), Vector2i(shift, -1), Vector2i(shift - 1, 1), Vector2i(shift, 1)]:
		var c: int = col + step.x
		var r: int = row + step.y
		if c >= 0 and c < COLS and r >= 0 and r < ROWS:
			out.append(r * COLS + c)
	return out


## FUN_0002b710: a ship joins. Morale above 80 becomes 80, damage at 100 or more 95, leaks
## at the limit one under.
func _join_side(fleet: Dictionary, owner: String, side: int, starts: Array) -> void:
	var index := 0
	for ship in fleet.get("ships", []):
		if index >= starts.size():
			break
		var spec := _spec(ship)
		ship["morale"] = mini(int(ship.get("morale", 0)), 80)
		if int(ship.get("damage", 0)) >= 100:
			ship["damage"] = 95
		var leak_max := int(spec.get("leak_max", 1))
		if int(ship.get("leaks", 0)) >= leak_max:
			ship["leaks"] = leak_max - 1
		var start := int(starts[index])
		var row_y := cell_pixel(start).y
		var band := 0 if row_y < 160 else (1 if row_y < 320 else 2)
		_open_under(cell_center(start))
		units.append({
			"ship": ship, "fort": false, "side": side, "owner": owner,
			"pos": cell_center(start), "start": cell_center(start), "state": FIGHTING, "last_shot": -1,
			"target": -1, "wait": 0, "volleys": [], "path": [], "goal": -1,
			"heading": int(START_HEADINGS[side][band]), "aim": int(START_HEADINGS[side][band]), "turn_wait": 0,
			"order": {}, "board_time": -BOARD_STEP, "rammed": false, "kraken_at": KRAKEN_STEP,
		})
		index += 1
	if side == 0:
		_attacker_count = index
	else:
		_defender_count = index


func _join_fort(_at_port: Dictionary, owner: String) -> void:
	_open_under(cell_center(int(level.get("fort", 0))))
	units.append({
		"ship": {}, "fort": true, "side": 1, "owner": owner,
		"pos": cell_center(int(level.get("fort", 0))), "state": FIGHTING, "last_shot": -1,
		"target": -1, "wait": 0, "volleys": [], "path": [], "goal": -1,
		"heading": 0, "aim": 0, "turn_wait": 0, "order": {}, "board_time": 0, "rammed": false,
	})
	_defender_count = 1


## 1.3 0x4bfba..0x4bfd3 (1.0 FUN_0002b710): a unit joining clears the grid byte under its point
## (0xa40b0), so its cell is open sea for the rest of the fight. The fort's cell is land in 39 of
## the 40 levels; from the fort's join on, the path search, whose goal test reads the same grid
## (0xa4c36: the search object's +0 is the grid object, 0xa4740), reaches it, and the attack's
## chase (0x5a3b0) has a way to the fort. The fight changes its own copy of the level, never the
## shared table.
func _open_under(point: Vector2) -> void:
	var cells: Array = level.get("cells", [])
	var cell := cell_at(point)
	if cell < 0 or cell >= cells.size() or int(cells[cell]) == SEA:
		return
	if not bool(level.get("own", false)):
		level = level.duplicate()
		cells = cells.duplicate()
		level["cells"] = cells
		level["own"] = true
	cells[cell] = SEA


func _spec(ship: Dictionary) -> Dictionary:
	return world.ships.get(str(ship.get("type", "")), {})


## FUN_0002dcb0: a fleet in the port takes the fort's place, and the port battle becomes a
## fleet battle (0x9e778 cleared, the defender fleet +0x142 set, FUN_0002b090 places the
## ships again). An empty fleet puts the fort back (0x2e1b8).
func set_defender(fleet: Dictionary) -> void:
	units = units.filter(func(unit: Dictionary) -> bool: return int(unit["side"]) == 0)
	defender_fleet = fleet
	port_battle = fleet.is_empty()
	if port_battle:
		_join_fort(port, defender)
	else:
		_join_side(fleet, defender, 1, level.get("defenders", []))


## The unseen loop: every ship steps, then the result is tested, until it is set.
func run() -> void:
	while result == -1:
		tick()


## One step of the battle clock.
func tick() -> void:
	if result != -1:
		return
	_advance()


## 0x3821c: the visible loop after a result: everything moves on and the result is asked again.
func close_tick() -> void:
	_advance()


## One pass of the battle's loop. Unseen (1.3 0x510a0) the clock moves on one pass in
## UNSEEN_PASSES, by a BIOS tick at the top level, and both controllers run on every pass
## (0x51188, 0x51193). Shown (0x51420) the clock moves on one pass in seen_passes by a BIOS tick
## at seen_level (with 0 by CLOCK_STEP each pass), and the controllers run when their
## timer of 300 comes round or the call +0x9e766 is above 2 (0x55658..0x556b2). The attacker's
## controller runs first in both (+0x9e74a, then +0x9e74e).
func _advance() -> void:
	passes += 1
	var control := false
	if unseen:
		if passes % maxi(1, unseen_passes) == 0:
			ticks += 1
			clock += tick_units(ticks, TOP_LEVEL)
		control = true
	else:
		if passes == 1:
			wake += _start_wake()
		if seen_passes <= 0:
			clock += CLOCK_STEP
		elif passes % seen_passes == 0:
			ticks += 1
			clock += tick_units(ticks, seen_level)
		_pass_step = CLOCK_STEP if seen_passes <= 0 else clock - _pass_clock
		_pass_clock = clock
		# 0x1cb50: the whole periods since the timer was last asked, the rest kept.
		var periods := clock / CONTROL_PERIOD
		if periods > _control_periods or wake > 2:
			_control_periods = maxi(_control_periods, periods)
			wake -= 2
			control = true
	if control:
		for side in [0, 1]:
			if bool(auto_sides[side]):
				_control(side)
	for index in units.size():
		_step(index)
	result = _result()
	if result == -1 and truce[0] and truce[1]:
		result = TRUCE


## FUN_0003cdc0 for one ship: its volleys land, the status test runs, and in state 6 it
## takes the default command (FUN_00041980). A sinking ship (0x15) runs FUN_00041d60, and a
## struck ship or a wreck drifts (FUN_00041510).
func _step(index: int) -> void:
	var unit: Dictionary = units[index]
	_land_volleys(index)
	_sinking(unit)
	_drift(index)
	if int(unit["state"]) != FIGHTING:
		return
	_status(unit)
	if int(unit["state"]) != FIGHTING:
		return
	_turn(unit)
	_obey(index)


## FUN_00041d60 (1.3 0x5c290), a sinking ship (0x15). When its timer of SINK_TIME runs out the
## sinking film starts, and the ship sinks (0x0b), unless it is a wreck. A wreck keeps 0x15 (+0x3155
## set, which FUN_0003c4d0 reads as 0x0b) while the film plays and turns 0x0b when it is over, and
## its wreck film starts then (1.3 0x5c2be..0x5c2d4). A battle not shown starts no film, so there
## a wreck turns at once.
func _sinking(unit: Dictionary) -> void:
	if int(unit["state"]) != SINKING or not _sink_done(unit):
		return
	var film := SINK_FILM_FRAMES * SINK_FILM_STEP if shown else 0
	if not wreck(unit) or clock - int(unit["sink_clock"]) >= SINK_TIME + film:
		unit["state"] = SUNK
		unit["sunk_clock"] = clock


## FUN_0002f1d0 and not FUN_0002f1b0 (1.3 0x4e990, 0x4e970): a ship beaten to damage 100 with its
## leaks under the limit stays afloat as a wreck; one at its leak limit goes down.
func wreck(unit: Dictionary) -> bool:
	if bool(unit["fort"]):
		return false
	var ship: Dictionary = unit["ship"]
	return int(ship.get("damage", 0)) >= 100 and int(ship.get("leaks", 0)) < int(_spec(ship).get("leak_max", 1))


## FUN_000d47f0 (1.3 0x14bf0): how far a ship is gone, its damage and the leaks' share of the rest,
## damage + (100 - damage) x (leaks x 100 / leak limit) / 100 in whole numbers. 0 for a sound ship,
## 100 at damage 100 or at the leak limit. The smoke's level and the order line's mood read it.
func harm(ship: Dictionary) -> int:
	var damage := int(ship.get("damage", 0))
	var share := int(ship.get("leaks", 0)) * 100 / maxi(1, int(_spec(ship).get("leak_max", 1)))
	return (100 - damage) * share / 100 + damage


## The frame of a sinking ship's film, -1 before its timer runs out and SINK_FILM_FRAMES once the
## film is over. The kraken's ship has its own film instead.
func sink_film_frame(unit: Dictionary) -> int:
	if not unit.has("sink_clock") or unit.has("kraken"):
		return -1
	var since := clock - int(unit["sink_clock"]) - SINK_TIME
	if since < 0:
		return -1
	return mini(since / SINK_FILM_STEP, SINK_FILM_FRAMES)


## FUN_00041510 (1.3 0x5ba70): a struck ship (0x0c), and a wreck once it is 0x0b (1.3 0x57e1e: damage
## at 100 and the leaks under the limit), goes with the wind, a cell at a time, while the next cell
## is open water that no ship holds (the grid with FUN_0003e400's marks, which leave out the sunk
## and the escaped). The direction by wind, in hexes: 0 any of six, 4 either of 0 and 1, 8 either
## of 3 and 4. A sinking ship (0x15) runs FUN_00041d60 instead and does not drift. The move is the
## ship's own, FUN_0003e4f0 (1.3 0x5bb79 -> 0x58f20), so a wreck drifts at its sailing pace.
func _drift(index: int) -> void:
	var unit: Dictionary = units[index]
	if bool(unit["fort"]):
		return
	var state := int(unit["state"])
	var ship: Dictionary = unit["ship"]
	if state == SUNK:
		if not wreck(unit):
			return
	elif state != STRUCK:
		return
	var pos: Vector2 = unit["pos"]
	var goal: int = int(unit.get("drift", -1))
	if goal < 0 or pos.distance_to(cell_center(goal)) <= 0.5:
		goal = hex_step(cell_at(pos), _drift_hex())
		if goal < 0 or not open_cell(goal) or _held_by_other(index, goal):
			unit["drift"] = -1
			return
		unit["drift"] = goal
	var aim := cell_center(goal)
	# FUN_0003ea80 (1.0 0x3eae6, 1.3 0x594d1): a ship in state 0x0c, the white flag, takes 20
	# more a pixel; a wreck does not.
	var period := pixel_time(ship, hex_toward(aim - pos)) + (STRUCK_PIXEL_TIME if state == STRUCK else 0)
	for step in _pixel_steps(unit, period, goal):
		if _step_toward(unit, aim):
			break


func _drift_hex() -> int:
	match wind:
		1:
			return 4
		2:
			return 5
		3:
			return 0
		4:
			return world._roll(2)
		5:
			return 1
		6:
			return 2
		7:
			return 3
		8:
			return world._roll(2) + 3
	return world._roll(6)


## The cell a hex heading leads to, or -1 past the field's edge: up left, up right, right, down
## right, down left, left.
static func hex_step(cell: int, hex: int) -> int:
	var row := cell / COLS
	var col := cell % COLS
	var shift := row & 1
	var step: Vector2i = [Vector2i(shift - 1, -1), Vector2i(shift, -1), Vector2i(1, 0), Vector2i(shift, 1), Vector2i(shift - 1, 1), Vector2i(-1, 0)][hex]
	var c := col + step.x
	var r := row + step.y
	return r * COLS + c if c >= 0 and c < COLS and r >= 0 and r < ROWS else -1


## FUN_0003ed50: the picture heading turns the short way toward its aim.
func _turn(unit: Dictionary) -> void:
	# 1.3 0x59758, 0x597e0: with no human side the turn is made at once, to the aim.
	if unseen:
		unit["heading"] = posmod(int(unit["aim"]), 24)
		return
	# 0x59752: +0x44 gains the clock gone by since the last call (+0x48, set at 0x598dc).
	unit["turn_wait"] = int(unit["turn_wait"]) + _pass_step
	# 1.3 0x5976a: a step once more than TURN_STEP has built up (cmp ebp, eax; jge).
	while int(unit["turn_wait"]) > TURN_STEP:
		unit["turn_wait"] = int(unit["turn_wait"]) - TURN_STEP
		var clockwise := posmod(int(unit["aim"]) - int(unit["heading"]), 24)
		if clockwise == 0:
			continue
		var against := 24 - clockwise
		if against < clockwise:
			unit["heading"] = posmod(int(unit["heading"]) - (2 if against > 8 else 1), 24)
		else:
			unit["heading"] = posmod(int(unit["heading"]) + (2 if clockwise > 8 else 1), 24)


## 0x28691: the local wind (FUN_000d7540), (direction + 5) % 8 with 8 for 0, and 0 in a calm.
## With no human in the battle the wind stays 0.
static func battle_wind(local: Vector2i) -> int:
	if clampi(local.y, 0, 16) == 0:
		return 0
	var value := (clampi(local.x, 0, 7) + 5) % 8
	return 8 if value == 0 else value


## 0x28711: the wind rose's frame.
func rose_frame() -> int:
	return 0 if wind == 0 else (wind + 3) % 8 + 1


## FUN_0003e750: what a hex heading adds to the time per pixel: 2 straight into the wind, 1
## beside it, -1 with it behind. The currents of cells 5..10 are left out, as no level
## has such cells.
func wind_term(hex: int) -> int:
	if wind <= 0:
		return 0
	var sides: Array = WIND_HEXES[wind]
	var term := 0
	if hex == int(sides[0]) or hex == int(sides[1]):
		term = 1
	if hex == int(sides[2]):
		term = 2
	if (int(sides[0]) + 3) % 6 == hex or (int(sides[1]) + 3) % 6 == hex:
		term = -1
	if int(sides[2]) >= 0 and (int(sides[2]) + 3) % 6 == hex:
		term = -1
	return term


## The hex heading nearest a direction.
static func hex_toward(direction: Vector2) -> int:
	return posmod(roundi(float(heading_toward(direction) - 1) / 4.0), 6)


## FUN_0003ea80: the clock units a pixel takes on this heading.
func pixel_time(ship: Dictionary, hex: int) -> int:
	return maxi(1, (16 - _speed(ship) + wind_term(hex)) * 2)


## FUN_0003ef40 (1.3 0x598f0): the bearing to the target, and of the two headings abeam of it
## the nearer (0x571f0 gives the turns both ways; 0x59a85 takes +6 when the clockwise one is
## the longer, else -6).
func abeam(unit: Dictionary, target: Dictionary) -> int:
	var toward := bearing(unit["pos"], target["pos"])
	var clockwise := posmod(toward - int(unit["heading"]), 24)
	if clockwise > 24 - clockwise:
		return (toward + 6) % 24
	return posmod(toward - 6, 24)


## 1.3 0x598f0..0x59a62: the picture heading from one point toward another, chopped, not
## rounded. The target is the middle of its box (0x50120, 0x50140), its point chopped; the
## differences are chopped (0x938a0) and atan(dy / dx) in degrees (0x168034) is put in its
## quadrant by 0x50b70: +360 with the target up and right, +180 with it left or straight up
## or down, none down and right or straight right. The heading is (degrees / 15 + 9) mod 24,
## so the sector from east to 15 degrees below it is 9, and the remake's rounding (which
## `heading_toward` keeps for the ships' own courses) is half a step off.
static func bearing(from: Vector2, to: Vector2) -> int:
	var dx := int(from.x - float(int(to.x)))
	var dy := int(from.y - float(int(to.y)))
	if dx == 0 and dy == 0:
		# 0 / 0 in the original goes to the x87's integer indefinite; the remake takes east.
		return 9
	var degrees := rad_to_deg(atan(float(dy) / float(dx))) if dx != 0 else (90.0 if dy > 0 else -90.0)
	if dx < 0 and dy > 0:
		degrees += 360.0
	elif dx >= 0:
		degrees += 180.0
	return (int(degrees) / 15 + 9) % 24


## FUN_00040cb0, the status test in state 6.
func _status(unit: Dictionary) -> void:
	if bool(unit["fort"]):
		if fort_beaten(port) > 0:
			unit["state"] = STRUCK
		return
	var ship: Dictionary = unit["ship"]
	var spec := _spec(ship)
	_kraken(unit)
	if int(ship.get("leaks", 0)) >= int(spec.get("leak_max", 1)) or int(ship.get("damage", 0)) > 99:
		# 0x40e94: under the kraken's film the ship goes straight to state 0x0b.
		unit["state"] = SUNK if unit.has("kraken") else SINKING
		unit["sink_clock"] = clock
		return
	if int(ship.get("morale", 0)) > 98 or int(ship.get("crew", 0)) < int(spec.get("crew_min", 0)):
		unit["state"] = STRUCK


## FUN_00040cb0 at `0x40d6a`: in a kraken battle, while no ship has been taken, each ship's timer
## gives it a try every KRAKEN_STEP; lying on the film's diagonal, random(100) above 90 takes it.
## Its leaks go to the limit (`0x40e04`..`0x40e21`), so it sinks this same test, and a shown
## battle plays BFUN chunk 4 over it (`0x309a0`). The ship byte +1 = 4 that also keeps it out
## is not read.
func _kraken(unit: Dictionary) -> void:
	if not kraken_battle or kraken_done:
		return
	# 0x40d90: a ship whose byte +1 is 4 is passed over before its timer is read. FUN_0003ccd0
	# sets 4 as the ship starts its straight run to the next cell of its path, so the kraken
	# never takes a ship under way.
	if not (unit.get("path", []) as Array).is_empty():
		return
	if clock < int(unit.get("kraken_at", KRAKEN_STEP)):
		return
	unit["kraken_at"] = int(unit.get("kraken_at", KRAKEN_STEP)) + KRAKEN_STEP
	if not int(unit["heading"]) in KRAKEN_HEADINGS or world._roll(100) <= 90:
		return
	var ship: Dictionary = unit["ship"]
	ship["leaks"] = int(_spec(ship).get("leak_max", 1))
	kraken_done = true
	if shown:
		unit["kraken"] = clock


## A ship's command (handbook 2, 5.2, "Befehlssymbole"), from the human or from _control. In
## the original boarding is command 0xf / 0xc (FUN_0003d530), ramming 0x10 (FUN_0003d310,
## which goes on to board), guarding 0x11 (FUN_0003d830) and fleeing 0xd (FUN_0003cfc0).
## The remake's ships:
## - hold: keep their place and fire at the nearest enemy in range. A ship without a command
##   does the same.
## - move: sail the route's cells in turn, firing at what comes in range, then hold.
## - attack: close with the target until it is in range, then fire at it.
## - board / ram: close with the target until alongside; a ram first runs FUN_000144d0 once,
##   then a boarding round (FUN_000145e0) every 120 clock units.
## - guard: stay near the friend and fire at the enemy nearest to it.
## - flee: sail to the nearest edge cell of the field and leave the fight (state 0x0e).
func _obey(index: int) -> void:
	var unit: Dictionary = units[index]
	var order: Dictionary = unit["order"]
	var kind := str(order.get("kind", ""))
	if bool(unit["fort"]):
		kind = "attack" if kind == "attack" else ""
	match kind:
		"move":
			_fire_in_range(index, false)
			var cells: Array = order.get("cells", [])
			if not cells.is_empty() and Vector2(unit["pos"]).distance_to(cell_center(int(cells[0]))) <= 1.0:
				cells.pop_front()
			if cells.is_empty() or not _sail_to(index, int(cells[0]), true):
				unit["order"] = {"kind": "hold"}
		"attack":
			var target := int(order.get("target", -1))
			if target < 0 or target >= units.size() or out_of_fight(units[target]):
				unit["order"] = {"kind": "hold"}
				_fire_in_range(index)
				return
			unit["target"] = target
			if _in_reach(unit, target):
				if _run_on(index, target):
					return
				_broadside(index, target)
			elif not bool(unit["fort"]):
				_sail(index, target)
		"board", "ram":
			var target := int(order.get("target", -1))
			if target < 0 or target >= units.size() or out_of_fight(units[target]) or bool(units[target]["fort"]):
				unit["order"] = {"kind": "hold"}
				return
			var there := cell_at(units[target]["pos"])
			# 1.3 0x5843c..0x5845b: once the target leaves the cell it held as the ship came
			# alongside (+0x5a), the ship chases it again (0xf).
			if order.has("held") and int(order["held"]) != there:
				order.erase("held")
				_sail(index, target)
				return
			if not order.has("held"):
				if not _alongside(unit, units[target]):
					_sail(index, target)
					return
				# 0x584ca..0x584e4: come alongside, the ship boards (0xc), keeps the target's
				# cell and sets the round's clock 120 back (0x5ad30), so the first round can come
				# on the next pass.
				order["held"] = there
				unit["board_time"] = clock - BOARD_STEP
				if kind == "ram" and not bool(unit["rammed"]):
					unit["rammed"] = true
					ram(unit["ship"], units[target]["ship"])
					events.append({"kind": "ram", "shooter": index, "target": target, "to": units[target]["pos"], "clock": clock})
				_board_back(target, index)
				return
			# 0x583d6..0x58437: the ship turns abeam of the target first (+1 = 8); abeam, a
			# round comes once more than 120 has passed since the last (0x5ad40, 0x5ad4c).
			var side := abeam(unit, units[target])
			unit["aim"] = side
			if int(unit["heading"]) != side:
				return
			if clock - int(unit["board_time"]) > BOARD_STEP:
				unit["board_time"] = clock
				board(unit["ship"], units[target]["ship"])
				events.append({"kind": "board", "shooter": index, "target": target, "to": units[target]["pos"], "clock": clock})
		"guard":
			var friend := int(order.get("friend", -1))
			if friend < 0 or friend >= units.size() or out_of_fight(units[friend]):
				unit["order"] = {"kind": "hold"}
				return
			# 1.3 0x586a7..0x5880d (1.0 FUN_0003d830): the guard stays "close" while within 0.074 R of
			# its friend and turns back only under 0.035 R (R its own range, gun range 0.111 R).
			# While close it fires on the enemy nearest itself among those within gun range of the
			# friend; else, or with none, it sails to the friend.
			var reach := gun_range(unit)
			var apart := Vector2(unit["pos"]).distance_to(units[friend]["pos"])
			if not bool(order.get("away", false)) and apart > reach * GUARD_CLOSE:
				order["away"] = true
			elif bool(order.get("away", false)) and apart < reach * GUARD_BACK:
				order["away"] = false
			var threat := -1
			if not bool(order.get("away", false)):
				var best := INF
				for other in units.size():
					var them: Dictionary = units[other]
					if str(them["owner"]) == str(unit["owner"]) or out_of_fight(them):
						continue
					if Vector2(them["pos"]).distance_to(units[friend]["pos"]) >= reach:
						continue
					var near := Vector2(unit["pos"]).distance_to(them["pos"])
					if near < best:
						best = near
						threat = other
			if threat >= 0:
				unit["target"] = threat
				_broadside(index, threat)
			elif apart > reach * GUARD_BACK:
				_sail(index, friend)
		"flee":
			_fire_under_way(index, order)
			var edge := int(order.get("edge", _flee_edge(index)))
			order["edge"] = edge
			if edge < 0:
				unit["order"] = {"kind": "hold"}
			elif cell_at(unit["pos"]) in neighbours(edge) or cell_at(unit["pos"]) == edge:
				_sail_off(index, cell_center(edge))
			elif not _sail_to(index, edge, false):
				order.erase("edge")
			# 1.3 0x580de..0x58242: on every pass of the flight the nearest unit of another
			# side, by its box, becomes the target of the shot under way (0x59c90 sets +0x3f).
			# Every unit counts, the sunk too (0x58164 tests only the owner).
			order["shoot"] = _nearest_other(index)
		_:
			_fire_in_range(index)


## FUN_0003f2d0 (1.3 0x59cb0), run from the pass (0x58f70) while +0x3f is set: a fleeing ship
## fires on the move. With its target out of the fight (0x4e5e0) nothing (0x59dc2). Not yet
## engaged (+0x41), it engages a target within the opening reach that lies 45 to 135 degrees
## off its bow on either side (0x59de5..0x59e4f; 0x5a530 sets the first shot's time, and the
## course byte +1 is put back). Engaged, it fires at every pass the arc holds (0x5a5d0) and
## stops being engaged out of the reach or the arc. Its course is not changed.
func _fire_under_way(index: int, order: Dictionary) -> void:
	var target := int(order.get("shoot", -1))
	if target < 0 or target >= units.size():
		return
	var unit: Dictionary = units[index]
	if out_of_fight(units[target]):
		order["engaged"] = false
		return
	var reach := open_reach(unit)
	var distance := gap(unit, units[target])
	if distance < reach and not bool(order.get("engaged", false)) and _in_arc(unit, target):
		order["engaged"] = true
	if distance >= reach:
		order["engaged"] = false
	if bool(order.get("engaged", false)):
		if _in_arc(unit, target):
			_fire(index, target)
		else:
			order["engaged"] = false


## 1.3 0x59de7..0x59e3e: from the abeam heading A, (A - 6) mod 24 lies 3 to 9 steps from the
## heading one way or the other (0x571f0), so the target bears 45 to 135 degrees off the bow.
func _in_arc(unit: Dictionary, target: int) -> bool:
	var toward := posmod(abeam(unit, units[target]) - 6, 24)
	var clockwise := posmod(toward - int(unit["heading"]), 24)
	var against := 24 - clockwise
	return (clockwise >= 3 and clockwise <= 9) or (against >= 3 and against <= 9)


## 1.3 0x580fc..0x58237: the unit of another owner nearest by its box corner, the root chopped;
## of equals the first. The remake measures from the points, which for two ships is the same.
func _nearest_other(index: int) -> int:
	var unit: Dictionary = units[index]
	var best := -1
	var best_distance := 0x7fffffff
	for other in units.size():
		if str(units[other]["owner"]) == str(unit["owner"]):
			continue
		var at := Vector2i(Vector2(units[other]["pos"])) - Vector2i(Vector2(unit["pos"]))
		var distance := int(sqrt(float(at.x * at.x + at.y * at.y)))
		if distance < best_distance:
			best_distance = distance
			best = other
	return best


## 1.3 0x58490..0x584c5 and 0x5a250: a ship boarded that is not itself boarding or chasing to
## board turns on its boarder (0xf, the target set to it), unless it is the fort or aground.
func _board_back(index: int, boarder: int) -> void:
	var unit: Dictionary = units[index]
	if bool(unit["fort"]) or out_of_fight(unit):
		return
	var kind := str((unit["order"] as Dictionary).get("kind", ""))
	# A ram not yet made is the original's 0x10, which is turned too; after it the ship boards.
	if kind == "board" or (kind == "ram" and bool(unit["rammed"])):
		return
	command(index, {"kind": "board", "target": boarder})


## FUN_0003cfc0: with its path done the ship sails on over the edge and is gone (0x0e).
func _sail_off(index: int, aim: Vector2) -> void:
	var unit: Dictionary = units[index]
	var hex := hex_toward(aim - Vector2(unit["pos"]))
	var period := pixel_time(unit["ship"], hex)
	unit["aim"] = HEX_PICTURE[hex]
	for step in _pixel_steps(unit, period, OFF_FIELD):
		if _step_toward(unit, aim):
			unit["state"] = ESCAPED
			return


## FUN_00041980 (1.3 0x5bf00), the hold: every pass the enemies within the opening reach are
## sorted by distance (a stable bubble sort, 0x5c1a7..0x5c210). While the nearest is the one the
## ship is engaged with (+1 not 8 or 5), nothing changes and the volleys go on (0x5c212..0x5c22f).
## Otherwise it becomes the target: the ship turns abeam of it (+1 = 8) or, abeam already,
## engages (0x5a530). With none within the opening reach the ship stops (+1 = 5, 0x5c26e): there
## is no longer reach for the held target as in the attack.
func _fire_in_range(index: int, turn := true) -> void:
	var unit: Dictionary = units[index]
	var target := _nearest_enemy(index, true)
	unit["target"] = target
	if int(unit.get("firing", -1)) != target:
		unit["firing"] = -1
	if target >= 0:
		_broadside(index, target, turn)


## FUN_0003f550 (1.3 0x59f00), the attack: engaged (+1 = 9), the ship stops firing only past
## R x 0.111 (0x59f8d..0x5a0a2, a fort's R first x 1.2); else the chase 0x5a3b0, run with the
## opening reach (0x5a000..0x5a019, both callers pass DL = 1), says whether the target is in
## reach: at or within it (0x5a460, 0x5a51b: jge). Exactly at the reach a ship sailing a way sails
## on (_run_on, 0x5a449), one with none turns and fires.
func _in_reach(unit: Dictionary, target: int) -> bool:
	var distance := gap(unit, units[target])
	if int(unit.get("firing", -1)) == target and float(distance) <= keep_reach(unit):
		return true
	unit["firing"] = -1
	return distance <= open_reach(unit)


## The hull byte (+0x1f of the ship record, the join keeps it at +0x3c: 1.3 0x4c007, 1.0
## FUN_0002b710) of a corvette, in Balance.YARD_HULLS order.
const CORVETTE_HULL := 1


## The attack in reach, 1.3 0x5a3b0 and 0x5a026..0x5a086. Engaged (+1 = 9) the attack runs no
## chase, a fort engages at once, and a ship lying abeam engages where it is (+1 = 5, 0x5a530).
## Otherwise:
## - Exactly at the reach the chase says "in reach" (0x5a460, 0x5a51b: jge) but does not stop
##   the way (0x5a449: jle past 0x5a100), and the attack changes nothing for a ship sailing a way
##   (+1 = 2 or 4; only +1 = 5 turns, 0x5a026..0x5a03e). So a ship with a way sails it on, and a
##   ship with none turns to fire.
## - Under the reach the chase stops the way, 0x5a100: its cells are cleared (+0x28a8, +0x28a6)
##   and only a ship whose hull byte +0x3c is 1, a corvette, stops at once (+1 = 5, 0x5a12b).
##   Another hull keeps its course byte, so one under way (+1 = 4) sails the run it is on to its
##   end, and there 0x58ae0 finds no way left and stops it (+1 = 5, 0x58c01). With no human side
##   a run ends in the pass it starts (0x59689), so no ship is under way at the test.
## Returns true while the ship sails on.
func _run_on(index: int, target: int) -> bool:
	var unit: Dictionary = units[index]
	var path: Array = unit["path"]
	if bool(unit["fort"]) or int(unit.get("firing", -1)) == target or int(unit["heading"]) == abeam(unit, units[target]):
		unit["path"] = []
		unit["goal"] = -1
		return false
	if gap(unit, units[target]) >= open_reach(unit) and not path.is_empty():
		return _sail_to(index, int(unit["goal"]), false)
	var leg := int(unit.get("leg", NO_LEG))
	var under_way := not unseen and not path.is_empty() and int(path[0]) == leg \
		and not Vector2(unit["pos"]).is_equal_approx(cell_center(leg))
	if not under_way or Balance.YARD_HULLS.find(str(unit["ship"].get("type", ""))) == CORVETTE_HULL:
		unit["path"] = []
		unit["goal"] = -1
		return false
	unit["path"] = [leg]
	unit["goal"] = leg
	_sail_to(index, leg, true)
	return true


## The distance as 1.3 counts it (0x59f08..0x59f94, 0x5c109..0x5c193, 0x59cbd..0x59d3f): from the
## unit's point to the middle of the other's box, each difference chopped, and the root chopped.
func gap(unit: Dictionary, other: Dictionary) -> int:
	var from: Vector2 = unit["pos"]
	var to: Vector2 = other["pos"]
	var dx := int(from.x - float(int(to.x)))
	var dy := int(from.y - float(int(to.y)))
	var squared := dx * dx + dy * dy
	return int(sqrt(float(squared))) if squared > 0 else 0


## The opening reach in whole pixels: chop(R x 0.074), for a fort chop(that x 1.2) (1.3
## 0x5bf3e..0x5bf8e, 0x59d6c..0x59da0). The attack scales a fort's R first (0x59fd2,
## 0x5a000), which gives the same for all four guns.
func open_reach(unit: Dictionary) -> int:
	var reach := int(float(RANGE[gun_type(unit)]) * OPEN_SCALE)
	return int(float(reach) * FORT_REACH) if bool(unit["fort"]) else reach


## The reach an engaged unit fires to, R x 0.111 with a fort's R chop(R x 1.2) (1.3 0x5a08d).
func keep_reach(unit: Dictionary) -> float:
	var reach := RANGE[gun_type(unit)] as int
	if bool(unit["fort"]):
		reach = int(float(reach) * FORT_REACH)
	return float(reach) * RANGE_SCALE


## In the same or neighbouring cells (FUN_0003d530 compares cells, not pixels).
func _alongside(a: Dictionary, b: Dictionary) -> bool:
	var here := cell_at(a["pos"])
	var there := cell_at(b["pos"])
	return here == there or there in neighbours(here)


## The edge a ship sails for to flee: the side of the field opposite where its own side started
## (the handbook, "Strid, våpenhvile": "den kanten av skjermen der du ikke startet slaget"). The
## side's start, mirrored through the middle of the field, and the edge cell nearest that point.
func _flee_edge(index: int) -> int:
	var own_side := int(units[index]["side"])
	var sum := Vector2.ZERO
	var count := 0
	for unit: Dictionary in units:
		if int(unit["side"]) == own_side and not bool(unit["fort"]) and unit.has("start"):
			sum += Vector2(unit["start"])
			count += 1
	var cells: Array = level.get("cells", [])
	if count == 0 or cells.is_empty():
		return _nearest_edge(units[index]["pos"])
	var middle := (cell_center(0) + cell_center(cells.size() - 1)) / 2.0
	return _nearest_edge(middle * 2.0 - sum / count)


func _nearest_edge(from: Vector2) -> int:
	var cells: Array = level.get("cells", [])
	var best := -1
	var best_distance := INF
	for cell in cells.size():
		if int(cells[cell]) != EDGE:
			continue
		var distance := from.distance_to(cell_center(cell))
		if distance < best_distance:
			best_distance = distance
			best = cell
	return best


## The command for a human ship (see _obey).
func command(index: int, order: Dictionary) -> void:
	if index < 0 or index >= units.size() or out_of_fight(units[index]):
		return
	var unit: Dictionary = units[index]
	unit["order"] = order.duplicate(true)
	unit["path"] = []
	unit["goal"] = -1


## FUN_00020e80 for one side: its word (FUN_00020eb0), each ship's flags (FUN_00021400) and
## order (FUN_000211a0), and the commands (FUN_00021580).
func _control(side: int) -> void:
	var word := side_word(side)
	_truce_step(side, word)
	var row: Array = SIDE_ROWS.get(word, SIDE_ROWS[0x44])
	var own: Array = _fighting(side)
	var enemies: Array = _fighting(1 - side)
	for index in own:
		var unit: Dictionary = units[index]
		if not bool(unit["fort"]):
			unit["ai_order"] = ship_order(unit, row)
	if enemies.is_empty():
		return
	for index in own:
		var unit: Dictionary = units[index]
		var nearest := _closest(index, enemies)
		if bool(unit["fort"]):
			_set_order(index, {"kind": "attack", "target": nearest})
			continue
		match int(unit.get("ai_order", ATTACK)):
			FLEE:
				_set_order(index, {"kind": "flee"})
			BOARD:
				_set_order(index, {"kind": "board", "target": nearest})
			RAM:
				_set_order(index, {"kind": "ram", "target": nearest})
			GUARD:
				# Each fleeing friend in turn by distance, so the farthest stands; with none
				# to guard the ship flees too.
				var friend := -1
				for other in own:
					if other != index and int(units[other].get("ai_order", ATTACK)) == FLEE:
						if friend < 0 or Vector2(unit["pos"]).distance_to(units[other]["pos"]) > Vector2(unit["pos"]).distance_to(units[friend]["pos"]):
							friend = other
				_set_order(index, {"kind": "flee"} if friend < 0 else {"kind": "guard", "friend": friend})
			_:
				_set_order(index, {"kind": "attack", "target": nearest})


func _fighting(side: int) -> Array:
	var out: Array = []
	for index in units.size():
		if int(units[index]["side"]) == side and not out_of_fight(units[index]):
			out.append(index)
	return out


func _closest(index: int, among: Array) -> int:
	var best := -1
	var best_distance := INF
	for other in among:
		var distance := Vector2(units[index]["pos"]).distance_to(units[other]["pos"])
		if distance < best_distance:
			best_distance = distance
			best = other
	return best


## The controller's commands return at once when nothing changes (FUN_0003f710).
func _set_order(index: int, order: Dictionary) -> void:
	var now: Dictionary = units[index]["order"]
	if str(now.get("kind", "")) == str(order["kind"]) and int(now.get("target", -1)) == int(order.get("target", -1)) and int(now.get("friend", -1)) == int(order.get("friend", -1)):
		return
	command(index, order)


## FUN_00020eb0: the side's level by its score less the enemy's (16 from 40, 8 from 15, 4
## from -15, 2 from -40, else 1), with its role. A pirate attacker takes every level, a
## pirate defender levels 4, 8 and 16 together.
func side_word(side: int) -> int:
	var margin := (_side_score(side) - _side_score(1 - side)) * SIDE_SCALE
	var word := 1
	if margin >= 40.0:
		word = 16
	elif margin >= 15.0:
		word = 8
	elif margin >= -15.0:
		word = 4
	elif margin >= -40.0:
		word = 2
	word |= SIDE_ATTACKER if side == 0 else SIDE_DEFENDER
	var pirate := (attacker if side == 0 else defender) == Planner.PIRATES
	if pirate:
		word |= SIDE_PIRATE
		if side == 0:
			word |= 0x1f
		elif word & 0x1c != 0:
			word |= 0x1c
	return word


## Each ship's FUN_000d4f50, a fort's guns x 3 (FUN_00031bb0).
func _side_score(side: int) -> float:
	var total := 0
	for index in _fighting(side):
		var unit: Dictionary = units[index]
		if bool(unit["fort"]):
			total += int(port.get("fort_cannons", 0)) * 3
			continue
		var ship: Dictionary = unit["ship"]
		var base: int = HULL_STRENGTH[clampi(Balance.YARD_HULLS.find(str(ship.get("type", ""))), 0, 4)]
		total += (((int(ship.get("sail", 0)) * base) >> 3) + base) & 0xfe
	return float(total)


## FUN_00021400: 0x80 / 0x40 / 0x20 by firepower, (100 - damage) % of twice the broadside,
## above 15, from 8, or under; 0x10 for a brig or corvette, else 8; 6 with more than one
## load of treasure in a hold, 4 with more than four of any good; 1 with a full crew (the
## original divides crew by the maximum before taking the percentage).
func ship_flags(unit: Dictionary) -> int:
	var ship: Dictionary = unit["ship"]
	var guns := servable(unit)
	if guns > 1:
		guns /= 2
	var power := roundi((100 - int(ship.get("damage", 0))) * 0.01 * guns * 2.0)
	var flags := 0x80 if power > 15 else (0x40 if power > 7 else 0x20)
	flags |= 0x10 if Balance.YARD_HULLS.find(str(ship.get("type", ""))) < 2 else 8
	var slot := 0
	for good_id in ship.get("cargo", {}):
		if slot >= 2:
			break
		slot += 1
		var amount := int(ship["cargo"][good_id])
		if int(world.goods.get(good_id, {}).get("frame", 0)) in TREASURE and amount > 1:
			flags |= 6
		if amount > 4:
			flags |= 4
	if int(ship.get("crew", 0)) / maxi(1, _crew_max(ship)) * 100 >= 70:
		flags |= 1
	return flags


## FUN_00021930: every group the mask names must meet the ship: firepower, hull size, and
## each of the bits 4, 2 and 1. An empty mask meets nothing.
static func mask_meets(mask: int, flags: int) -> bool:
	if mask == 0:
		return false
	for group in [0xe0, 0x18, 4, 2, 1]:
		if mask & group != 0 and mask & group & flags == 0:
			return false
	return true


## FUN_000211a0: a ship's order from its side's row. It starts at ATTACK unless it is already
## fleeing or boarding, and the masks override in turn. With a fort in the battle ships
## neither ram, board nor guard. A ship out of shot rams, or flees from a fort.
func ship_order(unit: Dictionary, row: Array) -> int:
	var flags := ship_flags(unit)
	var order := int(unit.get("ai_order", ATTACK))
	var fort_side_ours := port_battle and int(unit["side"]) == 1
	if order != FLEE and order != BOARD:
		order = ATTACK
	if mask_meets(int(row[3]), flags):
		if not port_battle:
			order = GUARD if order != FLEE else order
	if mask_meets(int(row[2]), flags):
		if not port_battle:
			order = RAM if order != FLEE else order
	if mask_meets(int(row[1]), flags):
		if not port_battle:
			order = BOARD if order != FLEE else order
	if mask_meets(int(row[0]), flags) and not fort_side_ours:
		order = FLEE
	if order == ATTACK and _broadsides_left(unit) <= 0:
		if port_battle:
			order = FLEE
		else:
			order = RAM
	return order


## FUN_00031e70: the shot left in broadsides.
func _broadsides_left(unit: Dictionary) -> int:
	var guns := servable(unit)
	if guns > 1:
		guns /= 2
	if guns <= 0:
		return 0
	return (int(unit["ship"].get("shot", 0)) + guns - 1) / guns


## The truce flag in FUN_00020eb0, each step: a side at the lowest level offers, unless it
## is a pirate attacker, and an attacker that began the fight there never offers again. A
## defender that is no pirate takes the other side's offer.
func _truce_step(side: int, word: int) -> void:
	truce[side] = false
	if not bool(_truce_over[side]):
		if word & 1 != 0:
			var may := word & SIDE_DEFENDER != 0 or (word & SIDE_ATTACKER != 0 and word & SIDE_PIRATE == 0)
			if bool(_first_control[side]) and may and side == 0:
				_truce_over[side] = true
			truce[side] = may
		if bool(truce[1 - side]) and word & SIDE_DEFENDER != 0 and word & SIDE_PIRATE == 0:
			truce[side] = true
	_first_control[side] = false


## A side's fighting strength: the guns its crews can serve.
func strength(side: int) -> int:
	var total := 0
	for unit in units:
		if int(unit["side"]) == side and not out_of_fight(unit):
			total += servable(unit)
	return total


## FUN_00113480: 5 without places, 3 at damage 99, 2 under 15 men, 1 at morale 99, else 0.
static func fort_beaten(at_port: Dictionary) -> int:
	if int(at_port.get("fort_level", 0)) == 0:
		return 5
	if int(at_port.get("fort_damage", 0)) >= 99:
		return 3
	if int(at_port.get("fort_garrison", 0)) < 15:
		return 2
	if int(at_port.get("fort_morale", 0)) >= 99:
		return 1
	return 0


## The unit's shot, the word +7 of its ship; the fort's is the port's (+2).
func shot_left(unit: Dictionary) -> int:
	return int(port.get("fort_shot", 0)) if bool(unit["fort"]) else int(unit["ship"].get("shot", 0))


## FUN_0002f260: out of the fight.
func out_of_fight(unit: Dictionary) -> bool:
	return int(unit["state"]) != FIGHTING


## FUN_000d1220: places, and damage under 99. A ruin leaves the sea view (seen on the real game).
static func fort_stands(port_ref: Dictionary) -> bool:
	return int(port_ref.get("fort_level", 0)) > 0 and int(port_ref.get("fort_damage", 0)) < 99


## BFORTX: the column by damage and the row by size, the ruin in the last row.
static func fort_frame(port_ref: Dictionary) -> Vector2i:
	if int(port_ref.get("fort_level", 0)) <= 0:
		return Vector2i(0, 7)
	var frame := 5
	var damage := int(port_ref.get("fort_damage", 0))
	for step in [20, 35, 50, 65, 80]:
		if damage < step:
			frame = [20, 35, 50, 65, 80].find(step)
			break
	return Vector2i(frame, clampi(int(port_ref.get("fort_level", 1)) / 2, 1, 7) - 1)


func _sink_done(unit: Dictionary) -> bool:
	return clock - int(unit.get("sink_clock", -SINK_TIME)) >= SINK_TIME


## FUN_0002a620 counts states 0x0b, 0x0c, 0x0e and 0x13. State 0x15 turns to 0x0b only when the
## sinking timer ends (FUN_00041d60).
func _counts_out(unit: Dictionary) -> bool:
	return out_of_fight(unit) and (int(unit["state"]) != SINKING or _sink_done(unit))


## FUN_0002a620 tells the sides apart by state 0x0b itself. A wreck stays at 0x15 while its sinking
## film plays (+0x3155 only makes it read as 0x0b), so until then it counts as afloat (_sinking).
func _sunk(unit: Dictionary) -> bool:
	return int(unit["state"]) == SUNK


## FUN_00041980 (1.3 0x5bf00): the nearest enemy still fighting, within the opening reach when
## in_range, by the whole-pixel distance; of equals the first (the sort swaps only the greater).
func _nearest_enemy(index: int, in_range: bool) -> int:
	var unit: Dictionary = units[index]
	var reach := open_reach(unit)
	var best := -1
	var best_distance := 0x7fffffff
	for other in units.size():
		var them: Dictionary = units[other]
		if str(them["owner"]) == str(unit["owner"]) or out_of_fight(them):
			continue
		var distance := gap(unit, them)
		if in_range and distance >= reach:
			continue
		if distance < best_distance:
			best_distance = distance
			best = other
	return best


func gun_type(unit: Dictionary) -> int:
	if bool(unit["fort"]):
		return clampi(int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE)), 0, 3)
	return clampi(int(unit["ship"].get("gun_type", 1)) - 1, 0, 3)


## FUN_0003d830's distances to the friend as shares of the gun range (0x168020 0.074 and
## 0x168024 0.035 against 0x168028 0.111, all times the range table's R).
const GUARD_CLOSE := 0.074 / 0.111
const GUARD_BACK := 0.035 / 0.111


## The reach a unit keeps firing to, 0.111 R (and the guard's measure).
func gun_range(unit: Dictionary) -> float:
	return _range(unit) * RANGE_SCALE


## The reach a unit opens fire within, 0.074 R.
func open_range(unit: Dictionary) -> float:
	return _range(unit) * OPEN_SCALE


func _range(unit: Dictionary) -> float:
	return float(RANGE[gun_type(unit)]) * (FORT_REACH if bool(unit["fort"]) else 1.0)


## FUN_000d3de0 / FUN_000d1df0: the guns the crew or the garrison can serve.
func servable(unit: Dictionary) -> int:
	if bool(unit["fort"]):
		return mini(int(port.get("fort_cannons", 0)), int(port.get("fort_garrison", 0)) / MEN_PER_GUN[gun_type(unit)])
	var ship: Dictionary = unit["ship"]
	var hands := int(ship.get("crew", 0)) - int(_spec(ship).get("crew_min", 0))
	return mini(int(ship.get("guns", 0)), maxi(0, hands / MEN_PER_GUN[gun_type(unit)]))


## FUN_00030460: b / 2 + (99 - morale) * (b / 2) / 99 seconds, a third of it for a fort. The
## fort's record is the stand-in ship FUN_00026cf0 builds (1.3 0x47b5a), whose morale +2 is set
## to 0 and never moves (hits on the fort go to the port's +6), so a fort waits the full base.
func interval(unit: Dictionary) -> int:
	var base: int = INTERVAL[gun_type(unit)]
	var morale := 0 if bool(unit["fort"]) else int(unit["ship"].get("morale", 0))
	var wait := base / 2 + (99 - morale) * (base / 2) / 99
	return wait / 3 if bool(unit["fort"]) else wait


## FUN_0003fdb0 then FUN_0003ff50: one side's guns, held to the shot left, which is used up.
## The volley lands when its first ball does: FUN_00044100 fires the places with no delay at
## once (every table's first place has none), and the ball (FUN_00044ba0, 0x44a30) runs a line
## a pixel a clock unit, max(|dx|, |dy|) + 1, to the target give or take 15.
func _broadside(index: int, target: int, turn := true) -> void:
	var unit: Dictionary = units[index]
	# FUN_00041980: a ship engages when the target lies abeam, and otherwise turns (+1 = 8). One
	# under way keeps its course.
	if not bool(unit["fort"]):
		var side := abeam(unit, units[target])
		if turn:
			unit["aim"] = side
		# 1.3 0x59106..0x5910e: engaged (+1 = 9) the ship fires with no test of its heading,
		# while the turn (0x597b6..0x59897, +1 in 8..10) still brings it abeam.
		var engaged := turn and int(unit.get("firing", -1)) == target
		if not engaged:
			if int(unit["heading"]) != side:
				return
			# 0x5a530: abeam, with a gun to serve, the ship is engaged.
			if turn and servable(unit) > 0:
				unit["firing"] = target
	_fire(index, target)


## FUN_0003fdb0 (1.3 0x5a5d0), the volley itself, for the broadside and the shot under way.
func _fire(index: int, target: int) -> void:
	var unit: Dictionary = units[index]
	# 1.3 0x574b3: the time of the last shot (+0x30eb) starts at -1, and the engage (0x5a530,
	# 0x5a59a..0x5a5bb) puts it an interval back, so the first volley comes at once.
	if int(unit["last_shot"]) < 0:
		unit["last_shot"] = clock - interval(unit) * 60
	# 0x5a681..0x5a69f: clock less the last shot at least the interval x 60.
	if clock - int(unit["last_shot"]) < interval(unit) * 60:
		return
	# 0x5a6a7..0x5a6dd: the time is taken first, and a ship with a volley still in the air
	# (+0x30f3) then fires nothing, so it waits its whole interval again. A fort fires on. With
	# no shot or no gun to serve (0x5a6e3..0x5a6f3) nothing is fired either, the time taken.
	unit["last_shot"] = clock
	if not bool(unit["fort"]) and not (unit["volleys"] as Array).is_empty():
		return
	var guns := servable(unit)
	if not bool(unit["fort"]) and guns > 1:
		guns /= 2
	var shot := shot_left(unit)
	guns = mini(guns, shot)
	if guns <= 0:
		return
	if bool(unit["fort"]):
		port["fort_shot"] = shot - guns
	else:
		unit["ship"]["shot"] = shot - guns
	unit["firing"] = target
	fired = true
	var volleys: Array = unit["volleys"]
	if volleys.size() >= VOLLEYS:
		return
	var from: Vector2 = unit["pos"]
	var to: Vector2 = units[target]["pos"]
	var aim := to + Vector2(world._roll(BALL_SPREAD * 2) - BALL_SPREAD, world._roll(BALL_SPREAD * 2) - BALL_SPREAD)
	var land := clock + int(maxf(absf(aim.x - from.x), absf(aim.y - from.y))) + 1
	# 1.3 0x4f893, 0x4f90a: with no human side no ball or smoke is made, so the landing test
	# (FUN_000400b0, 1.3 0x5a918) finds none in the air and the volley lands on the next pass,
	# whatever the clock did.
	var next_pass := 0
	if unseen:
		land = clock
		next_pass = passes + 1
	# FUN_0003ff50 (1.0 0x40017): the volley keeps the target's cell (+0x94) at the shot.
	volleys.append({"land": land, "pass": next_pass, "target": target, "cell": cell_at(to), "at": aim})
	events.append({"kind": "fire", "shooter": index, "target": target, "from": from, "to": to, "clock": clock, "land": land})


func _land_volleys(index: int) -> void:
	var unit: Dictionary = units[index]
	var volleys: Array = unit["volleys"]
	while not volleys.is_empty() and int(volleys[0]["land"]) <= clock and int(volleys[0].get("pass", 0)) <= passes:
		var volley: Dictionary = volleys.pop_front()
		var target := int(volley["target"])
		var cell := int(volley.get("cell", cell_at(units[target]["pos"])))
		# 1.0 0x400b0 (1.3 0x5a94a): the volley falls on the cell the target held when it was
		# fired. The target is hit only if it is still in that cell; otherwise every unit now
		# in the cell is hit, whichever side, and with none the shot falls in the water.
		var struck: Array = []
		if cell_at(units[target]["pos"]) == cell:
			struck.append(target)
		else:
			for other in units.size():
				if other != index and cell_at(units[other]["pos"]) == cell:
					struck.append(other)
		if struck.is_empty():
			events.append({"kind": "land", "shooter": index, "target": target, "to": volley.get("at", cell_center(cell)), "hits": 0, "clock": clock})
		for hit_index in struck:
			var hits := _hit(index, int(hit_index))
			events.append({"kind": "land", "shooter": index, "target": int(hit_index), "to": units[int(hit_index)]["pos"], "hits": hits, "clock": clock})


## FUN_00040440 routes a landed volley. Returns how many shots struck.
func _hit(shooter: int, target: int) -> int:
	var from: Dictionary = units[shooter]
	var to: Dictionary = units[target]
	_last_zones.clear()
	if out_of_fight(to):
		return 0
	if bool(to["fort"]):
		ship_on_fort(from["ship"], port)
	elif bool(from["fort"]):
		fort_on_ship(port, to["ship"])
	else:
		ship_on_ship(from["ship"], to["ship"])
	var hits := 0
	for zone in _last_zones:
		if int(zone) < 4:
			hits += 1
	return hits


## The lucky row: (nation cursor 0x2128e0 + month word 0x1f6868 + 2) % m == 0. The remake
## takes the shooting nation's index for the cursor.
func _lucky(owner: String, modulo: int) -> bool:
	return (maxi(0, Balance.nation_index(owner)) + world.price_word + 2) % modulo == 0


func _zone(limits: Array) -> int:
	var roll := world._roll(255)
	for zone in limits.size():
		if roll < int(limits[zone]):
			return 4 if zone == 0 else 4 - zone
	return 0


## max(t * 20 / 100, min(t, 1)).
static func scaled(total: int) -> int:
	return maxi(total * 20 / 100, clampi(total, 0, 1))


func _crew_max(ship: Dictionary) -> int:
	var spec := _spec(ship)
	var most := int(spec.get("crew_max", 0))
	var sail := int(ship.get("sail", 0))
	return (most + ((most * sail) >> 3)) / 10 * 10


## FUN_00013bd0, ship on ship.
func ship_on_ship(shooter: Dictionary, target: Dictionary) -> void:
	var unit := {"fort": false, "ship": shooter}
	var guns := mini(servable(unit) >> 1, int(shooter.get("shot", 0)))
	var kind := gun_type(unit)
	var limits: Array = SHIP_ZONES_LUCKY if _lucky(_owner_of(shooter), 7) else SHIP_ZONES
	_apply_volley(guns, kind, limits, target)
	var relief := 0
	for zone in _last_zones:
		if zone < 4:
			relief += world._roll(9)
	shooter["morale"] = clampi(int(shooter.get("morale", 0)) - scaled(relief), 0, 99)


## FUN_00014050, fort on ship.
func fort_on_ship(at_port: Dictionary, target: Dictionary) -> void:
	var unit := {"fort": true, "ship": {}}
	var guns := mini(servable(unit), int(at_port.get("fort_shot", 0)))
	var limits: Array = FORT_ZONES_LUCKY if _lucky(str(at_port.get("owner", "")), 5) else FORT_ZONES
	_apply_volley(guns, gun_type(unit), limits, target)
	var relief := 0
	for zone in _last_zones:
		if zone < 4:
			relief += world._roll(9)
	at_port["fort_morale"] = clampi(int(at_port.get("fort_morale", 0)) - scaled(relief), 0, 99)


var _last_zones: Array = []


func _apply_volley(guns: int, kind: int, limits: Array, target: Dictionary) -> void:
	var crew_lost := 0
	var damage := 0
	var fear := 0
	var leaks := 0
	var cargo := [0, 0]
	var food := 0
	_last_zones.clear()
	var steady := int(target.get("guns", 0)) > 0 and int(target.get("shot", 0)) > 0 and _weeks(target) >= 2
	for gun in guns:
		var zone := _zone(limits)
		_last_zones.append(zone)
		if zone < 4:
			crew_lost += int(CREW_HIT[zone][kind])
			damage += int(DAMAGE_HIT[zone][kind])
			fear += world._roll(9) if steady else world._roll(36) + 10
		if zone == 3:
			leaks += 1
		if zone == 0:
			if world._roll(100) < 20:
				cargo[0] += 1
			if world._roll(100) < 20:
				cargo[1] += 1
			if world._roll(100) < 30:
				food += 200
	var spec := _spec(target)
	target["crew"] = clampi(int(target.get("crew", 0)) - scaled(crew_lost), 0, _crew_max(target))
	target["damage"] = clampi(int(target.get("damage", 0)) + scaled(damage), 0, 100)
	target["morale"] = clampi(int(target.get("morale", 0)) + scaled(fear), 0, 99)
	target["leaks"] = clampi(int(target.get("leaks", 0)) + scaled(leaks), 0, int(spec.get("leak_max", 1)))
	var held: Dictionary = target.get("cargo", {})
	var goods: Array = held.keys()
	for slot in 2:
		if slot >= goods.size() or cargo[slot] == 0:
			continue
		var left := int(held[goods[slot]]) - scaled(cargo[slot])
		if left <= 0:
			held.erase(goods[slot])
		else:
			held[goods[slot]] = left
	target["provisions"] = clampi(int(target.get("provisions", 0)) - scaled(food), 0, 0xffff)


## FUN_000d3fe0: provisions / crew in weeks, 99 with no crew.
static func _weeks(ship: Dictionary) -> int:
	var crew := int(ship.get("crew", 0))
	if int(ship.get("provisions", 0)) <= 0:
		return 0
	if crew <= 0:
		return 99
	return clampi(int(ship.get("provisions", 0)) / crew, 0, 99)


## FUN_000147b0, ship on fort (1.3 0xb76b2). k is clamp((((technology + 1) >> 1) + 10 - places) / 2, 2, 10).
func ship_on_fort(shooter: Dictionary, at_port: Dictionary) -> void:
	var unit := {"fort": false, "ship": shooter}
	var kind := gun_type(unit)
	var places := int(at_port.get("fort_level", 0))
	var tech := world.tech if world != null else 0
	var k := clampi((((tech + 1) >> 1) + 10 - places) / 2, 2, 10)
	var guns := mini(servable(unit) >> 1, int(shooter.get("shot", 0)))
	var garrison := 0
	var damage := 0
	var fear := 0
	var relief := 0
	var town := 0
	var row := clampi(places, 0, 11)
	var silent := int(at_port.get("fort_shot", 0)) == 0 or int(at_port.get("fort_cannons", 0)) == 0
	for gun in guns:
		if world._roll(255) < TOWN_ZONE:
			town += world._roll(int(at_port.get("population", 0)) / 5000 + 2)
			_last_zones.append(4)
			continue
		_last_zones.append(0)
		garrison += world._roll(int(GARRISON_HIT[row][kind])) + 1
		damage += int(FORT_HIT[row][kind])
		fear += world._roll(5 * k) if silent else world._roll(k)
		relief += world._roll(k + 1)
		at_port["under_attack"] = 4
	at_port["fort_garrison"] = clampi(int(at_port.get("fort_garrison", 0)) - scaled(garrison), 0, GARRISON_MAX)
	at_port["fort_damage"] = clampi(int(at_port.get("fort_damage", 0)) + scaled(damage), 0, 99)
	at_port["fort_morale"] = clampi(int(at_port.get("fort_morale", 0)) + scaled(fear), 0, 99)
	shooter["morale"] = clampi(int(shooter.get("morale", 0)) - scaled(relief), 0, 99)
	if at_port.has("population"):
		at_port["population"] = clampi(int(at_port["population"]) - town * 20 / 100, POPULATION_MIN, POPULATION_MAX)


## FUN_000144d0, ramming: each ship adds leaks to the other by its own leak limit.
func ram(a: Dictionary, b: Dictionary) -> void:
	var a_add := _ram_leaks(int(_spec(a).get("leak_max", 4)))
	var b_add := _ram_leaks(int(_spec(b).get("leak_max", 4)))
	b["leaks"] = clampi(int(b.get("leaks", 0)) + a_add, 0, int(_spec(b).get("leak_max", 1)))
	a["leaks"] = clampi(int(a.get("leaks", 0)) + b_add, 0, int(_spec(a).get("leak_max", 1)))


func _ram_leaks(limit: int) -> int:
	match limit:
		4, 5:
			return world._roll(2) + 2
		6:
			return world._roll(2) + 3
		8:
			return world._roll(3) + 3
	return 0


## FUN_000145e0, one round of boarding (every 120 clock units): p = 0.25 + 0.01 x
## (random(50) + 0.15 x (morale a - morale b)); a loses 40 / n x p men and b 40 / n x (1 - p);
## the morale rises by 33.3 x p and 33.3 x (1 - p).
func board(a: Dictionary, b: Dictionary, n: int = 1) -> void:
	var p := clampf(0.25 + 0.01 * (float(world._roll(50)) + 0.15 * float(int(a.get("morale", 0)) - int(b.get("morale", 0)))), 0.0, 1.0)
	var share := 40.0 / float(maxi(1, n))
	a["crew"] = maxi(0, roundi(float(int(a.get("crew", 0))) - share * p))
	b["crew"] = maxi(0, roundi(float(int(b.get("crew", 0))) - share * (1.0 - p)))
	a["morale"] = clampi(roundi(float(int(a.get("morale", 0))) + 100.0 / 3.0 * p), 0, 99)
	b["morale"] = clampi(roundi(float(int(b.get("morale", 0))) + 100.0 / 3.0 * (1.0 - p)), 0, 99)


func _owner_of(ship: Dictionary) -> String:
	for unit in units:
		if is_same(unit["ship"], ship):
			return str(unit["owner"])
	return ""


## Sailing toward the target (the chase 0x5a3b0): along a path of open hex cells to a cell next
## to it, with a period of (16 - speed / 10 + w) x 2 clock units a pixel (FUN_0003ea80), w
## being the wind term (FUN_0003e750). The pixels come quicker than the period: _pixel_steps.
func _sail(index: int, chase: int) -> void:
	_sail_to(index, cell_at(units[chase]["pos"]), false)


## Sails toward a cell: next to it, or onto it when onto is set. Returns false when there is
## no way (or the ship is already there).
func _sail_to(index: int, goal: int, onto: bool) -> bool:
	var unit: Dictionary = units[index]
	var here := cell_at(unit["pos"])
	if goal != int(unit["goal"]) or (unit["path"] as Array).is_empty():
		# A new goal plans as FUN_0003c6d0 does; a way stopped by a ship is searched again on
		# the marked grid alone (FUN_0003e1d0 → FUN_0003cc10, state 0x14).
		var again := goal == int(unit["goal"]) and bool(unit.get("blocked", false))
		unit["goal"] = goal
		unit["blocked"] = false
		unit["path"] = _path(index, here, goal, onto, again)
	var path: Array = unit["path"]
	if path.is_empty():
		return false
	var hex := hex_toward(cell_center(int(path[0])) - Vector2(unit["pos"]))
	var period := pixel_time(unit["ship"], hex)
	unit["aim"] = HEX_PICTURE[hex]
	for step in _pixel_steps(unit, period, int(path[0])):
		if path.is_empty():
			break
		# FUN_0003e030: the next cell marked by another ship stops the step and the path is
		# searched again (+1 = 0x14).
		if _held_by_other(index, int(path[0])):
			unit["path"] = []
			unit["blocked"] = true
			return true
		if _step_toward(unit, cell_center(int(path[0]))):
			path.pop_front()
			# 1.3 0x59658: the run to the next cell starts in the same pass, with what is
			# left of the count.
			unit["leg"] = int(path[0]) if not path.is_empty() else NO_LEG
			# 1.3 0x59689: with no human side the ship is put at the run's end and the next
			# run waits for the next pass (+0x30d7 cleared, 0x57de0 not run again).
			if unseen:
				break
	return true


## FUN_0003ea80 (1.3 0x59470): how many pixels a ship under sail takes this pass. Its count
## (+0x39) gets the whole time since its last pixel (+0x35) on every pass, not the time since
## the last pass, and a pixel is taken for each period it then holds more than. So the count
## grows faster the longer the ship has waited, and a ship takes a pixel well before its period
## is up: at a period of 10 about every 5 or 6 clock units. +0x35 is set when a pixel is taken
## (0x59531) and when the straight run to a cell starts (1.3 0x57d8e); +0x39 is cleared only
## as the ship joins (0x5754f). The original's pass is a frame of the screen, SHOWN_PASSES of
## them on a BIOS tick (seen_passes; with 0 a pass of SAIL_PASS units).
func _pixel_steps(unit: Dictionary, period: int, leg: int) -> int:
	# 1.3 0x57d99 runs the pixel step as the run starts, and with no human side 0x594fc puts
	# the ship at the run's end (0x59689): as many pixels as the run has.
	if unseen:
		return UNSEEN_RUN
	if seen_passes > 0:
		if int(unit.get("leg", NO_LEG)) != leg or passes - int(unit.get("sailed_pass", -2)) > 1:
			unit["leg"] = leg
			unit["moved"] = clock
		unit["sailed_pass"] = passes
	else:
		if int(unit.get("leg", NO_LEG)) != leg or clock - int(unit.get("sailed", -CLOCK_STEP)) > CLOCK_STEP:
			unit["leg"] = leg
			unit["moved"] = clock
		unit["sailed"] = clock
		if clock % SAIL_PASS != 0:
			return 0
	var count := int(unit.get("wait", 0)) + clock - int(unit["moved"])
	var steps := 0
	while count > period:
		count -= period
		unit["moved"] = clock
		steps += 1
	unit["wait"] = count
	return steps


## One pixel of the straight run (1.3 0x59534..0x59654): a pixel along the longer of the two
## distances and its share along the other, so a run takes as many steps as the longer one
## has pixels. Returns true when the unit is there.
func _step_toward(unit: Dictionary, aim: Vector2) -> bool:
	var pos: Vector2 = unit["pos"]
	var way := aim - pos
	var longer := maxf(absf(way.x), absf(way.y))
	if longer <= 1.0:
		unit["pos"] = aim
		return true
	unit["pos"] = pos + way / longer
	return false


## The picture heading (0..23) for a direction on the field.
static func heading_toward(direction: Vector2) -> int:
	if direction.length_squared() < 0.0001:
		return HEADING_UP
	var degrees := rad_to_deg(atan2(direction.x, -direction.y))
	return posmod(HEADING_UP + roundi(degrees / 15.0), 24)


## FUN_0003e400 (0x3e404..0x3e413): every unit marks its cell on the grid but the sunk (0x0b) and
## those gone off the field (0x0e).
func _marks(unit: Dictionary) -> bool:
	var state := int(unit["state"])
	return state != SUNK and state != ESCAPED


func _held_by_other(index: int, cell: int) -> bool:
	for other in units.size():
		if other != index and _marks(units[other]) and cell_at(units[other]["pos"]) == cell:
			return true
	return false


func _speed(ship: Dictionary) -> int:
	var spec := _spec(ship)
	# FUN_0010c060's hold term is FUN_000d4910, all a ship carries.
	var fill := world.ship_fill(ship)
	return int(Balance.passage_speed(
		int(spec.get("speed", 0)), int(ship.get("crew", 0)), int(spec.get("crew_min", 1)),
		int(spec.get("crew_max", 1)), int(ship.get("leaks", 0)), int(spec.get("leak_max", 1)),
		int(ship.get("damage", 0)), fill, int(ship.get("sail", 0)), int(ship.get("morale", 0))))


## The way from a cell to the goal: FUN_0003c6d0 (1.3 0x57790) searches twice, first with every
## ship's mark lifted and then with the marks (FUN_0003e400), and keeps the marked way unless it
## is more than twice as long as the free one (counted with both ends) or there is none; then the
## free way, and the ships in it stop the run and bring a new search (0x14). again: only the
## marked search, FUN_0003cc10 (1.3 0x57c40). Without onto the goal itself is left off, so the ship ends next to
## it, as the original's stops before a cell another unit holds (0x58c90, +1 = 0x14). A chase's goal
## is the cell under the target's point (0x5a4d1..0x5a50b: the middle of its box, 0x50120 /
## 0x50140, which the join, 0x4c0f5..0x4c178, and every pass, 0x51223..0x51304 and the draw
## 0x4cff0..0x4d05e, keep on the point); for a fort that is its own cell, held by the fort.
func _path(index: int, from: int, goal: int, onto := false, again := false) -> Array:
	var path := _search(index, from, goal, true)
	if not again:
		var free := _search(index, from, goal, false)
		if path.is_empty() or (free.size() + 1) * 2 < path.size() + 1:
			path = free
	if not onto and not path.is_empty() and int(path[-1]) == goal:
		path.pop_back()
	return path


## Step costs of the battle map's search (1.3 0x15eda8, 1.0 0x19027c): a row by the battle wind
## (0..8), a step by direction. Straight into the wind costs 1000.
const WIND_STEP := [
	[1, 1, 1, 1, 1, 1], [1, 1000, 1, 1, 1, 1], [1, 1, 1000, 1, 1, 1], [1, 1, 1, 1000, 1, 1],
	[1, 1, 1, 1, 1, 1], [1, 1, 1, 1, 1000, 1], [1, 1, 1, 1, 1, 1000], [1000, 1, 1, 1, 1, 1],
	[1, 1, 1, 1, 1, 1]]
## The cost of entering a cell (1.3 0x15ed00 + kind x 14 + 2, 1.0 0x1901d4): 1 for open sea, 0
## for land, the field's edge and a ship's mark (kind 0x0b), which start at 1 and so are never
## entered but as the goal. Kinds 5..10, the one-way cells of the table, are on no level.
const SEA_STEP := 1


## The battle map's path search, the map object's second method (table 0x1a77d0: 1.0
## FUN_000229a0, 1.3 0xa4b60, its wave 0xa4870 and its way back 0xa4a20). Every cell starts at
## its kind's mark (0x15ed00: 0 open sea, 1 land, edge and ships), the start at 3 and the goal at
## 0. Waves from 100 up, one a step, take the cells at or under the wave's mark; each gives its six
## neighbours (by offset alone, 0 <= cell < width x height) its own mark, 100 for the start, plus
## WIND_STEP and SEA_STEP, keeping the lower. The way back from the goal goes each time to the
## neighbour with the smallest drop, a tie going to the later direction while the mixed word
## (0xa4b2e) is even. Returns the cells after the start up to the goal, or none.
func _search(_index: int, from: int, goal: int, marked: bool) -> Array:
	var cells: Array = level.get("cells", [])
	var total := cells.size()
	if from == goal or from < 0 or goal < 0 or from >= total or goal >= total:
		return []
	# 0xa4c2b..0xa4c56: no way to a goal of kind 1, 2 or 3 (land and the spots beside it) while
	# the object's +0x22 is clear, which it always is (0xa4747). The fort's own cell was opened
	# at its join (_open_under).
	var goal_kind := int(cells[goal])
	if goal_kind >= 1 and goal_kind <= 3:
		return []
	var cost := PackedInt32Array()
	cost.resize(total)
	var step := PackedInt32Array()
	step.resize(total)
	for cell in total:
		var open := int(cells[cell]) == SEA
		cost[cell] = 0 if open else 1
		step[cell] = SEA_STEP if open else 0
	if marked:
		for other in units.size():
			if _marks(units[other]):
				var held := cell_at(units[other]["pos"])
				if held >= 0 and held < total:
					cost[held] = 1
					step[held] = 0
	cost[from] = 3
	cost[goal] = 0
	var wind_row: Array = WIND_STEP[clampi(wind, 0, 8)]
	var frontier: Array = [from]
	var wave := 100
	while true:
		var next: Array = []
		for cell in frontier:
			# A 0 ends the original's list, so cell 0 never spreads (an edge cell).
			if int(cell) < 1:
				break
			if cost[cell] > wave:
				next.append(cell)
				continue
			var parity := (int(cell) / COLS) & 1
			for dir in 6:
				var base := 100 if cost[cell] == 3 else cost[cell]
				var near := int(cell) + _hex_offset(dir, parity)
				if near < 0 or near >= total:
					continue
				var mark := base + int(wind_row[dir]) + step[near]
				if cost[near] == 0:
					cost[near] = mark
					next.append(near)
				elif mark < cost[near]:
					cost[near] = mark
		if next.is_empty():
			break
		frontier = next
		wave += 1
	if cost[goal] == 0:
		return []
	var back: Array = []
	var cell := goal
	var mixed := 0
	var drop_seen := 0
	while true:
		back.append(cell)
		if cost[cell] == 3:
			break
		var parity := (cell / COLS) & 1
		var best := 0x7fff
		var chosen := -1
		for dir in 6:
			var near := cell + _hex_offset(dir, parity)
			if near < 0 or near >= total:
				continue
			var drop := cost[cell] - cost[near]
			drop_seen = drop
			if drop <= 0 or drop > best:
				continue
			if drop == best and (mixed & 1) != 0:
				continue
			best = drop
			chosen = near
		if chosen < 0 or back.size() > total:
			return []
		mixed = (mixed + best * drop_seen + mixed + cell + parity) & 0xffff
		cell = chosen
	back.reverse()
	back.pop_front()
	return back


## The map's neighbour offsets (1.0 FUN_00021b60, the object's +0x12): up left, up right, right,
## down right, down left, left, by the row's parity.
static func _hex_offset(dir: int, parity: int) -> int:
	match dir:
		0:
			return -1 - COLS if parity == 0 else -COLS
		1:
			return -COLS if parity == 0 else 1 - COLS
		2:
			return 1
		3:
			return COLS if parity == 0 else COLS + 1
		4:
			return COLS - 1 if parity == 0 else COLS
	return -1


## FUN_0002a620. Out of the fight are the states 0x0b, 0x0c, 0x0e and 0x13; the remake's
## sinking ships (0x15) count with them. The original names the winner's nation number
## (+0x3036); the remake names the side.
func _result() -> int:
	var out := [0, 0]
	var afloat := [0, 0]
	for unit in units:
		var side := int(unit["side"])
		if _counts_out(unit):
			out[side] += 1
		if not _sunk(unit):
			afloat[side] += 1
	if port_battle and out[0] >= _attacker_count and fort_beaten(port) > 0:
		return DEFENDER_WON
	if out[0] >= _attacker_count and out[1] >= _defender_count:
		if afloat[0] > afloat[1]:
			return ATTACKER_WON
		if afloat[1] > afloat[0]:
			return DEFENDER_WON
		return DRAW
	if port_battle and fort_beaten(port) > 0:
		return ATTACKER_WON
	if out[0] >= _attacker_count:
		return DEFENDER_WON
	if out[1] >= _defender_count:
		return ATTACKER_WON
	return -1


func winner() -> String:
	match result:
		ATTACKER_WON:
			return attacker
		DEFENDER_WON:
			return defender
	return ""


func side_units(side: int) -> Array:
	var out: Array = []
	for unit in units:
		if int(unit["side"]) == side:
			out.append(unit)
	return out


# --- Online (notes/multiplayer.md, step 5) ------------------------------------------------------
# A battle with a side played at another machine is fought at the host (BattleHost). The machines
# that show it build a BattleSim from the opening and follow the host's states; they never tick it.

## The level's number in levels.json, which every machine has.
func level_number() -> int:
	return int(level.get("level", 8))


## What a machine needs to show this battle from its start.
func opening() -> Dictionary:
	return {"level": level_number(), "attacker": attacker, "defender": defender, "port_id": str(port.get("id", "")),
		"wind": wind, "wind_strength": wind_strength, "kraken": kraken_battle, "state": state(true)}


## The battle as it stands: everything the view draws. The shots since the last state are taken
## from `events`. With `whole`, also what the results screen reads (the fleets' names, the loot).
func state(whole := false) -> Dictionary:
	var out := {"clock": clock, "result": result, "truce": truce.duplicate(), "auto": auto_sides.duplicate(),
		"units": units.duplicate(true), "events": events.duplicate(true), "port_battle": port_battle,
		"fired": fired, "kraken_done": kraken_done, "guard_chosen": guard_chosen}
	for unit: Dictionary in out["units"]:
		# What the unit's steering keeps for itself, not drawn.
		unit.erase("path")
		unit.erase("volleys")
	if not port.is_empty():
		# What the battle changes of the port and the view draws of it: the fort and the town.
		var fort := {}
		for key: String in port.keys():
			if key.begins_with("fort_") or key in ["id", "name", "owner", "population", "under_attack"]:
				fort[key] = port[key]
		out["port"] = fort.duplicate(true)
	if whole:
		out["loot"] = loot
		out["fleets"] = [{"id": str(attacker_fleet.get("id", "")), "name": str(attacker_fleet.get("name", ""))},
			{"id": str(defender_fleet.get("id", "")), "name": str(defender_fleet.get("name", ""))}]
	return out


## A battle that only shows the host's: placed from its opening, changed only by follow().
static func mirror(world_ref: World, open: Dictionary) -> BattleSim:
	var battle := BattleSim.new()
	battle.world = world_ref
	battle.attacker = str(open.get("attacker", ""))
	battle.defender = str(open.get("defender", ""))
	battle.wind = int(open.get("wind", 0))
	battle.wind_strength = int(open.get("wind_strength", 0))
	battle.kraken_battle = bool(open.get("kraken", false))
	battle.shown = true
	var number := int(open.get("level", 8))
	for each: Dictionary in levels():
		if int(each["level"]) == number:
			battle.level = each
	if world_ref != null:
		# A copy: the host's states change it, not this machine's world.
		battle.port = world_ref.port_by_id(str(open.get("port_id", ""))).duplicate(true)
	var start: Variant = open.get("state", {})
	battle.follow(start if start is Dictionary else {})
	return battle


## The last numbered event a mirror has taken (BattleHost sends each in several states, so a state
## lost on the line does not lose its shots); one seen before is not taken again.
var seen_event := 0


## The host's state laid over this mirror. Its shots are added to `events` for the view to take.
func follow(at: Dictionary) -> void:
	clock = int(at.get("clock", clock))
	result = int(at.get("result", result))
	for key in ["truce", "auto"]:
		var pair: Variant = at.get(key, [])
		if pair is Array and (pair as Array).size() == 2:
			if key == "truce":
				truce = [bool(pair[0]), bool(pair[1])]
			else:
				auto_sides = [bool(pair[0]), bool(pair[1])]
	if at.get("units", null) is Array:
		units = at["units"]
		for unit: Dictionary in units:
			unit["path"] = []
			unit["volleys"] = []
	if at.get("events", null) is Array:
		for event: Variant in at["events"]:
			var number := int((event as Dictionary).get("seq", 0)) if event is Dictionary else 0
			if number > 0:
				if number <= seen_event:
					continue
				seen_event = number
			events.append(event)
	port_battle = bool(at.get("port_battle", port_battle))
	fired = bool(at.get("fired", fired))
	kraken_done = bool(at.get("kraken_done", kraken_done))
	guard_chosen = bool(at.get("guard_chosen", guard_chosen))
	if at.get("port", null) is Dictionary:
		port.merge(at["port"], true)
	loot = int(at.get("loot", loot))
	if at.get("fleets", null) is Array and (at["fleets"] as Array).size() == 2:
		attacker_fleet = at["fleets"][0]
		defender_fleet = at["fleets"][1]

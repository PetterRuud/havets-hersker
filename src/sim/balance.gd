class_name Balance
extends RefCounted

## Speed and price formulas shared by the simulation and the headless voyage test.


static func cargo_factor(used: int, capacity: int) -> float:
	if capacity <= 0:
		return 1.0
	var fill := clampf(float(used) / float(capacity), 0.0, 1.0)
	return lerpf(1.0, 0.6, fill)


## Eight-point relative wind from FUN_0010c330: aligned, one step, beam, three steps, opposite.
const WIND_ANGLE: Array[float] = [1.0, 0.9, 0.7, 0.5, 0.4]


static func wind_angle(wind_dir: int, heading_dir: int) -> float:
	var diff := absi(posmod(wind_dir, 8) - posmod(heading_dir, 8)) % 8
	return WIND_ANGLE[mini(diff, 8 - diff)]


## Hull curves from 0x19363c. Index is wind strength 0..16: calm, a fair breeze, then a storm.
const WIND_CURVE: Array = [
	[0.05, 0.2, 0.5, 0.7, 0.8, 0.9, 1.0, 1.0, 1.0, 1.0, 0.9, 0.7, 0.4, 0.1, 0.1, 0.05, 0.05],
	[0.05, 0.1, 0.3, 0.6, 0.7, 0.8, 0.9, 1.0, 1.0, 1.0, 0.9, 0.8, 0.6, 0.4, 0.2, 0.1, 0.05],
	[0.05, 0.1, 0.2, 0.4, 0.6, 0.7, 0.8, 0.9, 1.0, 1.0, 1.0, 0.9, 0.7, 0.5, 0.3, 0.1, 0.05],
	[0.05, 0.1, 0.1, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9, 1.0, 1.0, 1.0, 0.9, 0.7, 0.4, 0.2, 0.05],
	[0.05, 0.1, 0.1, 0.3, 0.5, 0.7, 0.8, 0.9, 0.9, 1.0, 1.0, 1.0, 0.8, 0.6, 0.3, 0.1, 0.05],
]


## FUN_000a8d00 sets a fleet's storm byte +0x24d when the local wind from
## FUN_000d7540 is at least 14 and the option byte 0x213185 is set.
const STORM_STRENGTH := 14
## A round is 64 phase steps (0x190ee0).
const ROUND_STEPS := 64
## The steps of a round a fleet sails: all but the first and the last (FUN_000ab095).
const SAILING_STEPS := 62
## FUN_00015be0: what a move costs in tenths of speed, at RangeFact 1.
const MOVE_COST := 32.0
## FUN_000d0f10: the moves across a cell.
const STRAIGHT_MOVES := 5
const DIAGONAL_MOVES := 7
## FUN_000d0c70's directions, north and on clockwise.
const DIRECTIONS: Array[Vector2i] = [Vector2i(0, -1), Vector2i(1, -1), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1), Vector2i(-1, 1), Vector2i(-1, 0), Vector2i(-1, -1)]
## 0x193490 and 0x193510: a sub-step's place in the cell, by direction.
const STEP_X := [[4, 4, 4, 0], [4, 5, 6, 7], [4, 6, 7, 0], [4, 5, 6, 7], [4, 4, 4, 0], [4, 3, 2, 0], [4, 2, 0, 0], [4, 3, 2, 0]]
const STEP_Y := [[4, 2, 0, 0], [4, 3, 2, 0], [4, 4, 4, 0], [4, 5, 6, 7], [4, 6, 7, 0], [4, 5, 6, 7], [4, 4, 4, 0], [4, 3, 2, 0]]
# 0x1521f4, the days of each month, and 0x166920, a month's days above a time factor of 1.
const MONTH_DAYS: Array[int] = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
const DATE_MONTH_DAYS := 30.0
const LONG_MONTHS: Array[String] = ["Januar", "Februar", "Maerz", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
## FUN_0001b7b0 turns the game's features on by level (0x1af79c): treasure 0x213184 always,
## random events 0x213187 from 1, storms 0x213185 from 2, mutiny 0x213186 from 3. The reveal
## byte 0x213188 is off at all five.
const EVENTS_LEVEL := 1
const STORM_LEVEL := 2
const MUTINY_LEVEL := 3
## FUN_000d9890: the king's protection a month, 0x19337c; FUN_000d9990: 0x193390 for finding a
## harbor first. For a human both read the row of level 3, and every level holds the same.
const KING_PROTECTION := 500
const DISCOVERY_BONUS := 1000
## FUN_0012df60.
const PIRATE_RICH_GOLD := 500000
## FUN_000d6600: the fleet counter +0x24f, 16 steps to a fleet week.
const WEEK_STEPS := 16
## FUN_000a9460: the warnings. [Verpflegung] with 11 or more left on the route, [Moral] past 79.
const FOOD_WARN_TICKS := 11
const MORALE_WARN := 79
## FUN_0012d2f0: what a ship's hunger step came to. Good 10 is food; a load gives 750.
enum { HUNGER_FED, HUNGER_PLUNDER, HUNGER_LOST }
const FOOD_FRAME := 10
const PLUNDER_PROVISIONS := 750
## 0x193a14 by level (FUN_0012d430).
const CREW_LOSS_BY_LEVEL: Array[int] = [20, 25, 30, 35, 40]
const CREW_LOSS_SHARE := 0.33
## FUN_0012b3d0.
const SITE_OLD_MONTHS := 119
const SITE_AWAY_MONTHS := 24
## 1.3 0x96419: the roll's base with no TimeFact (60, so random(600)); 1.0 rolled random(480).
const SITE_DECAY_BASE := 60
## 1.3 0x96529: an old site closes on a roll under 5 (1.0: 4 of 480, the same rate at TimeFact 1).
const SITE_OLD_ROLL := 5
## FUN_0012dfc0, per ship and week in a storm: damage + random(40), sunk above 100;
## a leak when random(3) is 0, sunk at the hull's leak limit; crew - random(10), sunk at 0.
const STORM_DAMAGE_ROLL := 40
const STORM_LEAK_ROLL := 3
const STORM_CREW_ROLL := 10


## Storm and calm zones, the rectangles at 0x193308 in map cells: x0, y0, x1, y1,
## inside when x0 <= x < x1 and y0 <= y < y1 (FUN_001176a0). Index 6 and up is none.
const WEATHER_ZONES: Array = [
	[0, 0, 14, 13], [14, 0, 28, 13], [28, 0, 40, 13],
	[0, 13, 14, 24], [14, 13, 28, 24], [28, 13, 40, 24],
]


static func in_weather_zone(zone: int, cell: Vector2i) -> bool:
	if zone < 0 or zone >= WEATHER_ZONES.size():
		return false
	var box: Array = WEATHER_ZONES[zone]
	return cell.x >= int(box[0]) and cell.x < int(box[2]) and cell.y >= int(box[1]) and cell.y < int(box[3])


## FUN_000d7540's jump tables at 0xd74bc and on. Direction 0 is +y, 2 is +x, 4 is -y,
## 6 is -x; a diagonal takes (strength * 3) >> 2 on each axis (FUN_00117850 is * 3).
static func wind_vector(direction: int, strength: int) -> Vector2i:
	var side := (strength * 3) >> 2
	match posmod(direction, 8):
		0:
			return Vector2i(0, strength)
		1:
			return Vector2i(side, side)
		2:
			return Vector2i(strength, 0)
		3:
			return Vector2i(side, -side)
		4:
			return Vector2i(0, -strength)
		5:
			return Vector2i(-side, -side)
		6:
			return Vector2i(-strength, 0)
		_:
			return Vector2i(-side, side)


## 1.3 0x16590: the direction of a wind vector by sectors of slope 2:1. Straight (0, 2, 4, 6)
## where one axis is at least twice the other, tested in that order, else the diagonal of its
## quarter; (0, 0) is 0.
static func wind_sector(x: int, y: int) -> int:
	if y >= 2 * absi(x):
		return 0
	if x > 2 * absi(y):
		return 2
	if y < -2 * absi(x):
		return 4
	if x < -2 * absi(y):
		return 6
	if x >= 0:
		return 1 if y > 0 else 3
	return 7 if y > 0 else 5


static func wind_curve(hull: int, strength: int) -> float:
	if hull < 0 or hull >= WIND_CURVE.size():
		return 1.0
	var row: Array = WIND_CURVE[hull]
	return float(row[clampi(strength, 0, row.size() - 1)])


static func ship_speed(hull: float, wind: float, used: int, capacity: int) -> float:
	return hull * wind * cargo_factor(used, capacity)


## FUN_000d5000 (1.3's 0x14eb0): a hull's knots at its sail byte, held to 6..16.
static func top_speed(hull: int, sail: int) -> int:
	return clampi(hull + (sail >> 1), 6, 16)


## Fleet pace from FUN_0010c060 divided by 10, the unit FUN_0010c1b0 keeps. sail is ship byte +0x22; tech 1 leaves it at 0.
static func passage_speed(hull: int, crew: int, crew_min: int, crew_max: int, leaks: int, leak_max: int, damage: int, fill_percent: int, sail: int = 0, morale: int = 0) -> float:
	if crew < crew_min or leak_max <= 0 or leaks >= leak_max or damage >= 100:
		return 0.0
	var adjusted_max := (crew_max + ((crew_max * sail) >> 3)) / 10 * 10
	var crew_ratio := ((crew - crew_min) << 7) / (adjusted_max - crew_min + 1)
	var crew_factor := 128 - (((128 - crew_ratio) * 10) >> 7)
	var leak_factor := 128 - ((((leaks << 7) / leak_max) * 50) >> 7)
	var damage_factor := 128 - ((((damage << 7) / 100) * 60) >> 7)
	var hold_factor := 128 - ((clampi(fill_percent, 0, 100) * 25) >> 7)
	var hull_speed := top_speed(hull, sail)
	var pace := (hull_speed + 1) * 10
	pace = (pace * crew_factor * leak_factor) >> 14
	pace = (pace * damage_factor * hold_factor) >> 14
	# FUN_0010c060: a beaten crew (byte +2 from 80) sails a knot slower.
	if morale > 79 and pace > 29:
		pace -= 10
	return maxf(float(pace) / 10.0, 0.0)


## Days of the 30 in a round for a way of so many moves: the steps it takes, at a round's 62.
static func travel_days(moves: int, speed: float) -> int:
	if speed <= 0.0:
		return 0
	if moves <= 0:
		return 1
	var steps := moves * (MOVE_COST / range_fact) / (speed * 10.0)
	return ceili(steps * 30.0 / SAILING_STEPS)


static func day_span(days: int) -> String:
	if days == 1:
		return GameText.ui("1 day")
	return GameText.ui("%d days") % days


static func week_count(days: int) -> int:
	if days <= 0:
		return 0
	return maxi(1, ceili(float(days) / 7.0))


static func week_span(days: int) -> String:
	var weeks := week_count(days)
	if weeks == 1:
		return GameText.ui("1 week")
	return GameText.ui("%d weeks") % weeks


static func goods_price(base_price: int, price_word: int) -> int:
	var factor := clampi(price_word, 0, 300) + 400
	return clampi(int(base_price * factor / 400), 0, 75000)


static func ship_price(base_price: int, price_word: int) -> int:
	var factor := clampi(price_word, 0, 300) + 400
	var scaled := clampi(int(base_price * factor / 400), 5000, 50000)
	return clampi(scaled, 1000, 50000)


# Port byte +0x139, the town level, stored by FUN_000d1330 up to 15.
const TOWN_LEVEL_MAX := 15


## The remake's start level for a port without a map record: the lowest level whose
## rise threshold (level² + 1) × 200 the population is still under.
static func town_level_for(population: int) -> int:
	var level := 1
	while level < TOWN_LEVEL_MAX and population >= (level * level + 1) * 200:
		level += 1
	return level


## A harbor's picture, 1 to 7, by its town's level as it stands: HBACKn in the harbor (1.3 0xcb61d)
## and PHARBS on the fleet's board.
static func harbor_stage(town_level: int) -> int:
	return clampi((town_level + 1) >> 1, 1, 7)


## FUN_00126ae0, the yard's price for a hull of value v: with cap = ((tech + 1) >> 1) + 10,
## v + (cap - town level) × v / (cap × 5 / 2), times (byte +0x14 + 400) / 400, rounded down
## to the hundred and held to 0..99999.
static func yard_hull_price(value: int, town_level: int, price_byte: int, tech: int) -> int:
	var cap := ((tech + 1) >> 1) + 10
	var raised := value + (cap - town_level) * value / (cap * 5 / 2)
	var priced := raised * (price_byte + 400) / 400
	return clampi(priced / 100 * 100, 0, 99999)


# FUN_0012b020's production: the base rate population × 7 / need, held to 1..7
# (0x1a24ec), × 0.7 while the fort is repaired (0x1a24f4); the stock caps 80 (the town)
# and 200 (a nation); the goods' site values 0x1931e8 by good number.
const PRODUCTION_BASE := 7.0
const PRODUCTION_REPAIR := 0.7
const PRODUCTION_GOOD_LAND := 1.2
const PRODUCTION_LOT_40 := 1.3
const PRODUCTION_LOT_80 := 1.2
const TOWN_STOCK_CAP := 80
const NATION_STOCK_CAP := 200
const SITE_OUTPUT: Array[int] = [0, 20, 20, 4, 13, 8, 11, 8, 15, 3, 20, 6, 4, 6, 10, 16]


# The market (FUN_00114410, FUN_001145a0): prices held to 0..99999, a seller's stock of a
# product (port words +0x22, FUN_000d14e0) to 0..999, the distance terms to 0..60.
const MARKET_PRICE_MAX := 99999
const MARKET_STOCK_MAX := 999
const MARKET_GAP_MAX := 60
# FUN_000d8840: the duty in a foreign port, per mille of the good's value (0x193368).
const DUTY_PER_MILLE := 50


## 0x11f365, 0x11f59c in 1.3: a market price stands that much nearer the goods price on a map
## with a Scale above 1, a quarter of the way out on Østersjøen.
static func market_scaled(asked: int, price: int) -> int:
	var factor := int((map_scale - 1.0) * 0.5 + 1.0)
	if factor <= 0:
		return asked
	# The division chops toward zero, as idiv does.
	var away := asked - price
	return (absi(away) / factor) * signi(away) + price


## FUN_00114410 for a product: v = its distance term (+0x1e/+0x1f) + (100 - byte +0x15) / 2,
## m = clamp(v + 256v / P + the seller's stock, 18, 300), price = P × (530 - m) / 512.
static func market_ask(price: int, gap: int, market_byte: int, stock: int) -> int:
	if price <= 0:
		return 0
	var v := gap + ((100 - market_byte) >> 1)
	var m := clampi(v + (v << 8) / price + stock, 18, 300)
	return (price * (530 - m)) >> 9


## FUN_001145a0 for one of the port's two wants: v = +0x20/+0x21 + byte +0x15 / 4,
## m = clamp(2048v / P + v, 18, 500), price = P × (m + 110) / 128.
static func market_bid_wanted(price: int, gap: int, market_byte: int) -> int:
	var v := gap + (market_byte >> 2)
	var m := clampi((v << 11) / price + v, 18, 500)
	return (price * (m + 110)) >> 7


## FUN_001145a0 for any other good: v = 8 × the producer distance + byte +0x15,
## m = clamp(2048v / P + v, 0, 500), price = P × (m + 75) / 256.
static func market_bid_other(price: int, gap: int, market_byte: int) -> int:
	var v := gap * 8 + market_byte
	var m := clampi((v << 11) / price + v, 0, 500)
	return (price * (m + 75)) >> 8


const FORT_LEVEL_MAX := 15
const STONE_FORT_LEVEL := 5
# FUN_000d1350: a fort's places stop at ((technology + 1) >> 1) + 10.
static func fort_cap(tech: int) -> int:
	return ((tech + 1) >> 1) + 10


const FORT_GARRISON_PRICE := 25
const FORT_SHOT_PRICE := 1
# FUN_000d1e80 and FUN_000d1e30 refuse more than these; the page prints them too.
const FORT_GARRISON_MAX := 800
const FORT_SHOT_MAX := 999
# FUN_00076240 kind 4, dwords at 0x19070c. Kind 2 is the garrison price, kind 3 the shot.
const FORT_GUN_PRICE: Array[int] = [10, 12, 13, 15]
# FUN_000d1ee0. Indexed by fort byte 0. FUN_00149660 stores 2 before it rolls a new fort.
const FORT_MEN_PER_GUN: Array[int] = [5, 7, 10, 13, 6, 10, 18, 32]
const FORT_GUN_TYPE := 2
const YARD_HULLS: Array[String] = ["brig", "corvette", "frigate", "fluyt", "galleon"]
const YARD_WORK: Array[int] = [50, 140, 180, 100, 250]
# FUN_0012bfa0: the dword 5 at 0x1933a8, plus the population (port +0x162) / 5000,
# clamped 1..12. A computer nation reads its own entry of that table and clamps to 100.
const YARD_PASS_WORK := 5
const YARD_LEVEL_WORK: Array[int] = [5, 6, 7, 8, 9]
# 0x1933d0 by goal and level: what a computer trader's price moves, in 64ths.
const TRADE_EDGE: Array = [[0, 0, -1, -2, -5], [0, 0, -1, -2, -5], [4, 2, 0, -2, -5]]
const YARD_PASS_CAP := 12
const YARD_PASS_POPULATION := 5000
# Port dword +0x162, map record byte 303. A captured port keeps two thirds (FUN_00029450).
const POPULATION_MIN := 100
const POPULATION_MAX := 50000
# Port pools: sailors for hire at +0x146 and provisions at +0x14a, both clamped to 10,000,000.
# FUN_001499e0 starts a nation's port at 5000 provisions and 100 sailors, any other
# port at random(1000) and random(100).
const POOL_MAX := 10000000
const NATION_PORT_PROVISIONS := 5000
const NATION_PORT_SAILORS := 100
const FREE_PORT_PROVISIONS := 1000
const FREE_PORT_SAILORS := 100


static func yard_pass_work(population: int, base := YARD_PASS_WORK) -> int:
	return clampi(base + floori(population / float(YARD_PASS_POPULATION)), 1, YARD_PASS_CAP)


## FUN_0012bfa0: a computer owner's yards work by the level (0x1933a8), a human's and a neutral
## port's at the first entry.
static func yard_level_work(owner: String, level: int) -> int:
	if owner == "player" or owner == "neutral" or owner == "":
		return YARD_PASS_WORK
	return int(YARD_LEVEL_WORK[clampi(level, 0, 4)])


# FUN_0012c190, after the yard work on each pass from the first month on. A pool below its
# cap may grow: sailors when random(pool) < 50, by random(spread) * population / 2000 / 48 + 20,
# spread 3k + 20, or 6k + 20 in a computer nation's port; provisions when cap / 300 >
# random(pool / 100), by random(2k + 10) * population / 40 / 48 + 200. k is the ships in
# the nations' fleets.
static func sailor_cap(population: int) -> int:
	return clampi(floori(population / 20.0) + 200, 0, population >> 1)


static func provision_cap(population: int) -> int:
	return population * 5 + 5000
# FUN_000aa910 runs FUN_0012c190 on every nation-cursor step, five to a round.
const YARD_PASSES_PER_MONTH := 5


# Fort byte +0x135 is damage. FUN_000d1220 counts a fort only below 99, and
# FUN_000d12b0, the demolition, sets 99, which leaves a ruin.
const FORT_RUIN_DAMAGE := 99


static func fort_standing(damage: int) -> bool:
	return damage < FORT_RUIN_DAMAGE


# The nations (MAIN.TXT England, Frankreich, Spanien, Portugal, Pirat, Neutral). The port
# owner byte +0x13a holds the index; the remake keeps the human player as "player".
const NATION_IDS: Array[String] = ["england", "france", "spain", "portugal", "pirates", "neutral"]
const REAL_FLAG_FILMS: Array[int] = [1, 2, 3, 4, 5]
const REAL_NATIONS: Array[String] = ["England", "Frankrike", "Spania", "Portugal", "Sjørøvere", "Nøytral"]
# 1.3's MAP.INI: only Historisk has the real countries. Set by World.apply_chart.
static var nation_names: Array = REAL_NATIONS.duplicate()
static var flag_set := ""
static var flag_films: Array = REAL_FLAG_FILMS.duplicate()
static var goods_set := ""
const USUAL_SHIP_LISTS: Array[String] = ["eng", "fra", "esp", "por", "pir"]
static var ship_lists: Array = USUAL_SHIP_LISTS.duplicate()
# MAP.INI's TimeFact and Scale (FUN_00087120), 1 on all maps but Østersjøen. Round = half a month there.
static var time_fact := 1.0
const SLOWEST_SPEED := 50
const SPEED_STEP := 5
static var map_scale := 1.0
const BASIC_YEAR := 1540
static var range_fact := 1.0
static var site_output: Array = SITE_OUTPUT.duplicate()
## The country the human plays: any of the four (Spielerart_aendern).
static var player_nation := 0
# FUN_0010a6b0: every nation starts with 100000 (0x186a0).
const NATION_START_GOLD := 100000


## The nation index of a port owner: "player" is the human's nation, England in a new game.
static func nation_index(owner: String) -> int:
	if owner == "player":
		return player_nation
	var index := NATION_IDS.find(owner)
	return index if index >= 0 else 5


## The country's own id, for tables by country, whoever plays it.
static func country_id(owner: String) -> String:
	return NATION_IDS[player_nation] if owner == "player" else owner


static func owner_for(nation: int) -> String:
	if nation == player_nation:
		return "player"
	return NATION_IDS[clampi(nation, 0, NATION_IDS.size() - 1)]


## FUN_000b83c0 (through FUN_000b84a0, which passes FUN_00109c20, "in play"): a country's
## own frame while it is in play and its grey one (+ 4) when not; the pirates 9 in play,
## 8 not; anyone else 10. GFLAGS chunk 0 large, chunks 1 and 2 small.
## A sum for one round: 1.3 scales pay, taxes, fees and food by TimeFact, rounded.
## 1.3's FUN_00103980 (0xd6519..0xd656e): the weeks of stores a fleet needs to sail, 12 for the war
## orders and 18 for the rest, by TimeFact (cut), at least 4, and three quarters of that.
static func sail_weeks(base: int) -> int:
	return maxi(int(base * time_fact), 4) * 3 / 4


## 1.3's 0x14b70 (1.0 FUN_000d4670): a ship's stores last when its weeks (stores / men, at most 99,
## 0x148c0) reach chop(TimeFact x 4) (0x152364 x 0x166904); none at all never do, no men always do.
## 4 weeks on the old maps, 2 on Østersjøen.
static func stores_last(stores: int, men: int) -> bool:
	if stores <= 0:
		return false
	var weeks := 99 if men <= 0 else mini(stores / men, 99)
	return weeks >= int(time_fact * 4.0)


static func timed(amount: int) -> int:
	# 0x126a3a sets the FPU to chop, so 1.3's sums by TimeFact truncate.
	return amount if time_fact == 1.0 else int(amount * time_fact)


static func flag_sheet(size := "") -> String:
	return "res://assets/ui/flags%s%s.png" % [size, flag_set]


## FlagSmk1..5 of the map.
static func flag_film(owner: String) -> String:
	return "sanim%d" % int(flag_films[clampi(nation_index(owner), 0, 4)])


## FUN_000b84d0 (1.0; through FUN_000b85e0 on the fleet and ship boards and the news): a pirate fleet
## that serves a master (+0x256 not 4) shows the pirates' flag with the master's small flag in its
## corner, GFLAGS 11 + master, or 15 + master when the master is not in play. Any other fleet
## shows its owner's flag.
static func fleet_flag_frame(owner: String, fleet: Dictionary, in_play: bool = true) -> int:
	if nation_index(owner) == 4:
		var master := str(fleet.get("master", ""))
		if master != "" and master != "pirates" and nation_index(master) < 4:
			return nation_index(master) + (11 if in_play else 15)
	return flag_frame(owner, in_play)


static func flag_frame(owner: String, in_play: bool = true) -> int:
	var nation := nation_index(owner)
	if nation < 4:
		return nation if in_play else nation + 4
	if nation == 4:
		return 9 if in_play else 8
	return 10


# FUN_000a9e00, run for each nation at the end of a round: the rank is the highest of
# 1..7 whose threshold (the dwords at 0x190eec) the score reaches, one step at a time.
# The game goal, 0x2128d0, with the ports (0x2128d4) and wealth (0x2128d8) to reach.
const GOAL_WORLD := 0
const GOAL_PORTS := 1
const GOAL_WEALTH := 2
const GOAL_PORTS_DEFAULT := 10
const GOAL_WEALTH_DEFAULT := 20000000
const RANK_THRESHOLDS: Array[int] = [0, 10000, 25000, 50000, 100000, 200000, 300000, 500000]
# Titel0..Titel7 (0x19f372); the handbook names them in this order.
# FUN_000d1500: a stock word is held to this.
const STOCK_MAX := 999
# NEWS.TXT [TextRank1..7], with # the honour (0xa9f28).
const RANK_TEXTS: Array[String] = [
	"",
	"Through his success in trade and society he receives by letter and seal the right to call himself Trader. The council of cities honours him with # gold, as befits his station.",
	"In recognition of his seamanship he is raised to the rank of Fleet Captain. The venerable union of captains presents him with # gold and takes him into its midst.",
	"By royal decree he is raised to the nobility, and may from this hour call himself Baron. As befits his rank he receives # gold.",
	"By highest command a duchy is signed over to him. He shall henceforth be addressed as Duke. His Majesty grants him # gold.",
	"For his feats of bravery His Majesty's admirals name him Admiral. As His Majesty's Admiral he receives # gold.",
	"As His Majesty's deputy he is named Viceroy of the conquered lands. To aid him he is handed # gold.",
	"He is now the Ruler of the Seas. No other country of the known world can stand against him. All riches lie at his feet and his power is without limit.",
]
const LEVEL_NAMES: Array[String] = ["Landlubber", "Beachcomber", "Sailor", "Captain", "Old Salt"]
const RANK_NAMES: Array[String] = ["Merchant", "Trader", "Fleet Captain", "Baron", "Duke", "Admiral", "Viceroy", "Ruler of the Seas"]


# FUN_00050590 for no other human nation:
#   A = max(1, (wealth - 500000) / 1000) ^ 0.45, ^ 0.6 for the wealth goal
#   B = (1 + won / lost) ^ 2 when both are above 10, else 1. Nothing writes those two
#       tables of 0x211f40 (FUN_000db330 and FUN_000db3a0 have no callers), so B is 1.
#   C = ports + 1, ^ 1.3 for the ports goal, ^ 1.2 for world rule
#   D = 10 x the nations beaten (0x2128dc) + 1, plus 5 for each other nation 0..3 still in play
#       (1.3 0xd3c2b, FUN_00094930: takes part, and has fleets or ports), ^ 1.2 for world rule
#   R = A * B * C * D * (level ^ 2 + 1)
#   step = 4 * (12 R / (month + 12) ^ 1.1 * 100000) ^ 0.25, cut to a whole number
# Checked against the real game's saves (tools/rank_from_saves.py): England idle on the historical
# map at level 2 banks 282, 558, 828, 1093 ..., the steps of month words 0, 1, 2, 3.
# The step is added to the nation's banked score (0x1bbb84), clamped to 1..9999999, and
# FUN_000501e0 stores the sum back each round; the rank compares it plus the mission
# points.
# FUN_000da930's tables. Goods (0x1931a8) and production sites (0x193228) by the good's
# number 1..15, hulls (0x1932f4) by hull byte: brig, corvette, frigate, fluyt, galleon.
const WEALTH_GOODS: Array[int] = [0, 800, 1000, 18000, 3000, 6000, 4500, 6000, 2500, 35000, 500, 10000, 20000, 8000, 3000, 1200]
const WEALTH_SITES: Array[int] = [0, 6000, 2000, 14000, 5000, 5500, 10000, 12500, 8000, 7000, 3500, 18000, 2000, 6000, 1500, 2500]
const WEALTH_HULLS := {"brig": 5000, "corvette": 14000, "frigate": 18000, "fluyt": 10000, "galleon": 30000}


static func month_scale(base: int, month_word: int, cap: int) -> int:
	return int(base * (clampi(month_word, 0, cap) + 400) / 400)


static func rank_step(wealth: int, ports: int, month_word: int, goal: int = GOAL_WORLD, beaten: int = 0, level: int = 0, others_in_play: int = 0) -> int:
	var a := pow(maxf(1.0, float(int((wealth - 500000) / 1000.0))), 0.6 if goal == GOAL_WEALTH else 0.45)
	var c := float(ports + 1)
	var d := float(10 * beaten + 1) + 5.0 * others_in_play
	if goal == GOAL_PORTS:
		c = pow(c, 1.3)
	elif goal == GOAL_WORLD:
		c = pow(c, 1.2)
		d = pow(d, 1.2)
	var q := 12.0 * a * c * d * float(level * level + 1) / pow(float(month_word + 12), 1.1)
	return int(4.0 * pow(q * 100000.0, 0.25))


static func rank_for(score: int) -> int:
	var rank := 0
	for index in range(1, RANK_THRESHOLDS.size()):
		if score >= RANK_THRESHOLDS[index]:
			rank = index
	return rank


static func clamp_fort_level(level: int) -> int:
	return clampi(level, 1, FORT_LEVEL_MAX)


static func stone_fort(level: int) -> bool:
	return clamp_fort_level(level) >= STONE_FORT_LEVEL


static func fort_title(level: int) -> String:
	return "Stone fort" if stone_fort(level) else "Tree fort"


static func fort_gun_price(gun_type: int) -> int:
	return FORT_GUN_PRICE[clampi(gun_type, 0, FORT_GUN_PRICE.size() - 1)]


# FUN_000d1ee0: the fort is manned at max(30, cannons * men per gun). Below it the figure is red
# (FUN_000b4dc0); it does not stop the arrows.
static func fort_garrison_limit(cannons: int, gun_type: int) -> int:
	var men := FORT_MEN_PER_GUN[clampi(gun_type, 0, FORT_MEN_PER_GUN.size() - 1)]
	return maxi(30, cannons * men)


# FUN_000d1370. Byte +0x14 is the only variable, and the price word at 0x1f6868 is 0.
# price = 30000 * (byte + 400) / 400, then clamped to 30000..75000.
static func yard_work_for(hull: String) -> int:
	var index := YARD_HULLS.find(hull)
	if index < 0:
		return 0
	return YARD_WORK[index]


static func fort_expand_price(price_byte: int, price_word: int = 0) -> int:
	var factor := clampi(price_byte, 0, 255) + 400
	var raw := int(30000 * factor / 400)
	var word := clampi(price_word, 0, 400) + 400
	return clampi(int(raw * word / 400), 30000, 75000)


## A sum with the coin: "$" in GFONT is the coin picture, as the original's "%ld$".
static func coin(amount: int) -> String:
	return format_gold(amount) + "$"


static func format_gold(amount: int) -> String:
	var negative := amount < 0
	var digits := str(absi(amount))
	var grouped := ""
	var count := 0
	for i in range(digits.length() - 1, -1, -1):
		if count > 0 and count % 3 == 0:
			grouped = "." + grouped
		grouped = digits[i] + grouped
		count += 1
	if negative:
		return "-" + grouped
	return grouped


## One trade good is a 30-ton load. FUN_000dc0a0 returns 30, and the hold check multiplies by it.
const LOAD_TONS := 30
## Port byte +0x13b holds the fee in steps of 20 per ship. FUN_000d27e0 clamps it
## to 0..10 and FUN_000d2800 / FUN_000d2820 move it by one.
const HARBOR_FEE_STEP := 20
const HARBOR_FEE_STEPS := 10
## The kontor armory (handbook 3, Zeughaus) prices ships and forts alike through
## FUN_00076240: kind 1 provisions 1 per man-week, kind 2 men 25, kind 3 shot 1,
## kind 4 cannons from the dwords at 0x19070c by gun type.
const SAILOR_PRICE := FORT_GARRISON_PRICE
## A chest of treasure (object kind 1) is worth 10000: the find's board (0x8e034..0x8e053), the
## berth's cashing (0x8dde3..0x8debb) and the kontor's Market (0x117398..0x1173b2) all pay it.
const CHEST_WORTH := 10000
# 0x190850 by the level: FUN_000d92a0 halves the sums, so a sailor costs 1 a month, a garrison man 2.
const WAGE_BY_LEVEL: Array[int] = [2, 2, 2, 2, 2]
const PROVISION_PRICE := 1
const SHOT_PRICE := FORT_SHOT_PRICE
const GUN_CREW := [0, 5, 7, 10, 13]
## Shot kilograms and gun-body thousandths, indexed by cannon type 0..3. FUN_000d39c0.
const SHOT_KG := [5, 8, 14, 24]
const GUN_BODY := [644, 1564, 2070, 1840]
const GUN_TONS := 2
const OUTFIT_MAX := 999


## FUN_0012c9c0, the technology 0x2128c8, 0..9 (the screens show one more). The year gives
## 5 less (1640 - year) / 20, held to 0..5, and every 30 months add one step. A ship keeps it
## as its sail byte.
static func technology(year: int, months: int) -> int:
	return clampi(5 - clampi((1640 - year) / 20, 0, 5) + months / 30, 0, 9)


static func _scaled(base: int, sail: int) -> int:
	return base + ((base * maxi(sail, 0)) >> 3)


## Tons, guns and crew max from FUN_000d3e40 / FUN_000d3c60 / the hold check. Rounded the way the exe does.
static func hold_tons(ship_type: String, sail: int) -> int:
	var row := hull_row(ship_type)
	if row.is_empty():
		return 0
	return int(_scaled(int(row["tons"]), sail) / 10.0) * 10


static func gun_ports(ship_type: String, sail: int) -> int:
	var row := hull_row(ship_type)
	if row.is_empty():
		return 0
	return _scaled(int(row["guns"]), sail) & ~1


static func crew_limit(ship_type: String, sail: int) -> int:
	var row := hull_row(ship_type)
	if row.is_empty():
		return 0
	return int(_scaled(int(row["crew_max"]), sail) / 10.0) * 10


static func crew_floor(ship_type: String) -> int:
	var row := hull_row(ship_type)
	if row.is_empty():
		return 0
	return int(row["crew_min"])


static func fitting_tons(crew: int, provisions: int, guns: int, gun_type: int, shot: int, goods_loads: int) -> int:
	return load_tons(crew, provisions, guns, gun_type, shot, goods_loads) + guns * GUN_TONS + int(crew / 2.0)


## 1.3 0x14c60: what a ship carries in whole tons, the shot, men, stores and gun bodies by the
## kilo (0x1526f4, 0x1526e4) and 30 a load of goods (0x14c30). fitting_tons (0x14dc0) adds the
## guns' 2 tons each and half the crew.
static func load_tons(crew: int, provisions: int, guns: int, gun_type: int, shot: int, goods_loads: int) -> int:
	var kind := clampi(gun_type, 1, 4) - 1
	var raw := shot * int(SHOT_KG[kind]) + crew * 100 + provisions * 40 + guns * (int(GUN_BODY[kind]) + 200)
	return int(raw / 1000.0) + goods_loads * LOAD_TONS


static func hull_row(ship_type: String) -> Dictionary:
	match ship_type:
		"brig":
			return {"crew_min": 10, "crew_max": 60, "guns": 6, "tons": 80, "leaks": 4}
		"corvette":
			return {"crew_min": 15, "crew_max": 120, "guns": 14, "tons": 160, "leaks": 5}
		"frigate":
			return {"crew_min": 20, "crew_max": 200, "guns": 20, "tons": 300, "leaks": 6}
		"fluyt":
			return {"crew_min": 10, "crew_max": 200, "guns": 6, "tons": 300, "leaks": 6}
		"galleon":
			return {"crew_min": 30, "crew_max": 260, "guns": 26, "tons": 550, "leaks": 8}
	return {}


static func gun_crew(gun_type: int) -> int:
	var index := clampi(gun_type, 0, GUN_CREW.size() - 1)
	return int(GUN_CREW[index])


## A ship's gun type is 1..4; FUN_00076240 clamps the type byte to 0..3.
static func gun_price(gun_type: int) -> int:
	return fort_gun_price(gun_type - 1)


static func month_name(month: int) -> String:
	var names := ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
	var index := clampi(month, 1, 12) - 1
	return GameText.ui(names[index])


## FUN_000d3fe0: the weeks the stores feed the crew. None aboard is 0, food with no crew 99,
## and at most 99.
static func store_weeks(food: int, crew: int) -> int:
	if food <= 0:
		return 0
	if crew < 1:
		return 99
	return mini(food / crew, 99)

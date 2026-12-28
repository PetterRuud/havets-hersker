class_name PortRoll
extends RefCounted
## FUN_0014c030, run from FUN_000a88f0 on every new game after the map has loaded: the map's
## ports keep their place, names, goods and owners, and everything else is rolled again.
## FUN_00149340 hides the treasure, FUN_0014aef0 picks the town pictures, FUN_0014ac40 lays
## out the lots and FUN_001498d0 fills the town's stock; then FUN_001499e0 sets the flags,
## hulls and fee, and FUN_00149660 the fort and the town's size.

const TREASURES := 50
const TREASURE_TRIES := 5000
const TOWN_KINDS := 7
const TOWN_PICTURES := 10
const LOT_ROWS := 10
const LOT_COLUMNS := 5
const LOT_BLOCKED := 3
const WILD_SITE_ODDS := 50
const WILD_SITE_HITS := 8
const NATION_SITES := 3
const TOWN_SITES := 1
const NATION_FEE_STEPS := 2
const FORT_MIN := 2
const FORT_MAX := 10
const FORT_SHOT_MAX := 999
const NATION_FORT := 10
const NATION_FORT_SHOT := 400
const NATION_FORT_GARRISON := 150
const LEVEL_GARRISON := 20
const POPULATION_MAX := 50000
const TOWN_LEVEL_TRIES := 10


static func run(world: World) -> void:
	hide_treasure(world)
	pick_towns(world)
	for port in world.ports:
		lay_lots(world, port)
		fill_town_stock(world, port)
	for port in world.ports:
		set_flags(world, port)
		roll_fort(world, port)
		roll_market_bytes(world, port)


## FUN_00149340 (1.3 0xd1610..0xd17e3): 50 places in open water, with sea on all eight sides and
## no harbor next to them (FUN_001470d0, 1.3 0xd0990). Each try may fail, and it gives up after
## 5000. A place is a cell, a direction random(8) and a sub-step random(2) + 1: a point inside the
## cell off its centre, where a fleet passing that way stands for one move.
static func hide_treasure(world: World) -> void:
	world.treasures.clear()
	if world.sea_mask.is_empty():
		return
	for attempt in TREASURE_TRIES:
		if world.treasures.size() >= TREASURES:
			return
		var x := clampi(world._roll(80), 1, 78)
		var y := clampi(world._roll(51) + 9, 10, 58)
		if _open_water(world, x, y) and not _by_harbor(world, x, y) and world.treasure_index(Vector2i(x, y)) < 0:
			world.treasures.append([x, y, world._roll(8), world._roll(2) + 1])


static func _open_water(world: World, x: int, y: int) -> bool:
	for dx in range(-1, 2):
		for dy in range(-1, 2):
			if not world._sea_open(Vector2i(x + dx, y + dy)):
				return false
	return true


static func _by_harbor(world: World, x: int, y: int) -> bool:
	for port in world.ports:
		var at: Vector2 = port.get("water", Vector2.ZERO)
		var cell := Vector2i(int(at.x) / world.sea_cell, int(at.y) / world.sea_cell)
		if absi(cell.x - x) <= 1 and absi(cell.y - y) <= 1:
			return true
	return false


## FUN_0014aef0: each kind of town keeps a counter from random(10), and each port of that kind
## takes the next picture, so towns of a kind differ from one another.
static func pick_towns(world: World) -> void:
	var next: Array = []
	for kind in TOWN_KINDS:
		next.append(world._roll(TOWN_PICTURES))
	for port in world.ports:
		var town := int(port.get("town", -1))
		if town < 0:
			continue
		var kind := town / TOWN_PICTURES
		port["town"] = kind * TOWN_PICTURES + int(next[kind])
		next[kind] = (int(next[kind]) + 1) % TOWN_PICTURES


## FUN_0014ac40: the picture's places are lots and the rest of the 50 cells are blocked. A
## neutral town (owner 5) may have a site on any lot, 8 in 50, then gets one of each product
## on free lots; a nation's port gets three of each. All of them stand as the town's.
static func lay_lots(world: World, port: Dictionary) -> void:
	var count := world._town_slot_count(int(port.get("town", -1)))
	if count <= 0:
		count = (port.get("plots", []) as Array).size()
	var neutral := str(port.get("owner", "")) == "neutral"
	var lots: Array = []
	lots.resize(LOT_ROWS * LOT_COLUMNS)
	lots.fill(LOT_BLOCKED)
	for cell in mini(count, lots.size()):
		lots[cell] = 0
		if neutral and world._roll(WILD_SITE_ODDS) < WILD_SITE_HITS:
			lots[cell] = world._roll(2) + 1
	var each := TOWN_SITES if neutral else NATION_SITES
	for kind in [1, 2]:
		var left := each
		while left > 0 and lots.has(0):
			var cell := world._roll(LOT_COLUMNS) * LOT_ROWS + world._roll(LOT_ROWS)
			if int(lots[cell]) == 0:
				lots[cell] = kind
				left -= 1
	world.place_lots(port, lots)


## FUN_001498d0: every stock is emptied; the town holds a quarter of what its sites make.
static func fill_town_stock(world: World, port: Dictionary) -> void:
	var produces: Array = port.get("produces", [])
	var warehouse: Dictionary = port["warehouse"]
	for good_id in warehouse.keys():
		warehouse[good_id] = 0
	for good_id in produces.slice(0, 2):
		var output := 0
		for planted in port["plots"]:
			if str(planted) == str(good_id):
				output += Balance.site_output[clampi(int(world.goods[good_id].get("frame", 0)), 0, 15)]
		warehouse[good_id] = (output + 1) >> 2


## FUN_001499e0: a nation's port is closed, charges two fee steps and has every hull ready
## in its yard. Any other is open and free, with one hull ready at random.
static func set_flags(world: World, port: Dictionary) -> void:
	# FUN_000d24a0 at 0x149a10: every nation 0..3 starts "never been here", 255 months away.
	var away := {}
	for index in 4:
		away[Balance.owner_for(index)] = 255
	port["months_away"] = away
	var neutral := str(port.get("owner", "")) == "neutral"
	var work: Dictionary = port.get("yard_work", {})
	if not work.is_empty():
		var ready := world._roll(Balance.YARD_HULLS.size()) if neutral else -1
		for index in Balance.YARD_HULLS.size():
			work[Balance.YARD_HULLS[index]] = 1 if not neutral or index == ready else 0
	# The pools, provisions (+0x14a) before sailors (+0x146): full in a nation's port, a random
	# handful in any other. World._make_port rolled them before the seed, so every game had the
	# same (until 2026-11-09).
	if neutral:
		port["provision_pool"] = world._roll(Balance.FREE_PORT_PROVISIONS)
		port["sailors"] = world._roll(Balance.FREE_PORT_SAILORS)
	else:
		port["provision_pool"] = Balance.NATION_PORT_PROVISIONS
		port["sailors"] = Balance.NATION_PORT_SAILORS
	port["closed"] = not neutral
	port["harbor_fee"] = 0 if neutral else NATION_FEE_STEPS * Balance.HARBOR_FEE_STEP


## FUN_00149e00's end: bytes +0x14 (the fort and yard prices) and +0x15 are 20 and 50 in a
## nation's port, random(100) each otherwise. Rolled before the seed until 2026-11-09, so every
## game started each neutral port at the same price byte.
static func roll_market_bytes(world: World, port: Dictionary) -> void:
	var neutral := str(port.get("owner", "")) == "neutral"
	port["price_byte"] = world._roll(100) if neutral else 20
	port["market_byte"] = world._roll(100) if neutral else 50


## FUN_00149660: a neutral fort grows with the level, and a yard town's is larger. A nation's
## is always the same. Then the town takes the first size that has no spare workforce to
## speak of: the one below the first with any, or the largest.
static func roll_fort(world: World, port: Dictionary) -> void:
	var level := world.difficulty
	var size := clampi(world._roll(9) + level, FORT_MIN, FORT_MAX)
	var shot := clampi(world._roll(400) + 200, 0, FORT_SHOT_MAX)
	var garrison := clampi(world._roll(100) + 50 + level * LEVEL_GARRISON, 0, FORT_SHOT_MAX)
	if bool(port.get("has_shipyard", false)):
		size = clampi(world._roll(7) + 4 + level, FORT_MIN, FORT_MAX)
		garrison = clampi(world._roll(100) + 100 + level * LEVEL_GARRISON, 0, FORT_SHOT_MAX)
	if str(port.get("owner", "")) != "neutral":
		size = NATION_FORT
		shot = NATION_FORT_SHOT
		garrison = NATION_FORT_GARRISON
	port["fort_gun_type"] = Balance.FORT_GUN_TYPE
	port["fort_level"] = size
	port["fort_ordered"] = size
	port["fort_cannons"] = size
	port["fort_shot"] = shot
	port["fort_garrison"] = garrison
	port["fort_damage"] = 0
	var town_level := TOWN_LEVEL_TRIES
	for tried in range(1, TOWN_LEVEL_TRIES):
		port["population"] = town_people(tried)
		if world.spare_workforce(port) > 0:
			town_level = maxi(tried - 1, 1)
			break
	port["town_level"] = town_level
	port["population"] = town_people(town_level)


static func town_people(town_level: int) -> int:
	return clampi((town_level * town_level + 1) * 100, 100, POPULATION_MAX)

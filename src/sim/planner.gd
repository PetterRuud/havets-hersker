class_name Planner
extends RefCounted

## FUN_0014d9d0(plan, nation), the computer nation's budget. It values what the nation
## has in each of three branches, splits the free gold and the whole between them, and
## gives each budget as the value held plus a share of the branch's extra:
## - exploring: the ships and guns of the order-1 fleets, aimed at
##   (4 * unknown ports / ports + 1) * (corvette + 1000)
## - trade: the ships, guns and cargo of the order-2 fleets and the production sites
## - war: the ships and guns of the order 3..6 fleets, the forts and the yards
## The plan structure's fields +0x14..+0x38 are the keys of FIELDS, in order.

const FIELDS: Array[String] = [
	"explore_ships", "trade_ships", "war_ships",
	"explore_guns", "trade_guns", "war_guns",
	"forts", "trade_cargo", "production", "yards",
]
# Fleet order byte +0x253.
const ORDER_EXPLORE := 1
const ORDER_TRADE := 2
const ORDER_WAR := 3
const WAR_ORDERS: Array[int] = [3, 4, 5, 6]
const PIRATES := "pirates"
# 0x1a57bc and 0x1a57c0: the peace share falls from 1 at 300000 free gold to 0 at 4300000.
const PEACE_GOLD := 300000.0
const PEACE_SLOPE := 2.5e-7
# Each branch's extra, in hundredths (0x1a57c8 = 0.01), at 0x1a8d0c..0x1a8d30.
const EXPLORE_SPLIT := {"explore_ships": 98.5, "explore_guns": 1.5}
const TRADE_SPLIT := {"trade_ships": 15.0, "trade_cargo": 74.0, "trade_guns": 1.0, "production": 10.0}
const TRADE_SPLIT_NO_FLEET := {"trade_ships": 89.0, "trade_guns": 1.0, "production": 10.0}
const WAR_SPLIT := {"war_ships": 35.0, "war_guns": 1.0, "forts": 29.0, "yards": 35.0}
# The crew reserve: 20 gold a man plus 5000.
const CREW_RESERVE := 20
const RESERVE_BASE := 5000
# FUN_000d5140 on a fresh corvette (d3830 hull 1) for the explore target.
const EXPLORE_HULL := "corvette"
const EXPLORE_EXTRA := 1000
# FUN_0014d890's gold floor and FUN_0014d370's limits.
const WAR_GOLD := 150000
const RICH_GOLD := 15000000
const TRADE_SHIP_SLACK := 20000
const PRODUCTION_SLACK := 100000
const SITES_ENOUGH := 20
# FUN_0014d370 adds each fleet's free hold once for each of the 15 goods.
const FREE_HOLD_COUNTED := 15
const MAX_TRADE_GOLD := 5000000
# 0x193420 and 0x193434 by difficulty (FUN_000d6ac0: a human 3, a computer DAT_002128cc).
const ROUTE_UNIT_MIN: Array[int] = [0, 0, 250, 500, 500]
const ROUTE_TOTAL_MIN: Array[int] = [0, 0, 2500, 5000, 5000]
const ROUTE_RANGE := 600
const FEE_GOLD := 200


static func plan(world: World, owner: String) -> Dictionary:
	var nation: Dictionary = world.record(owner)
	var gold := int(nation.get("gold", 0))
	var fleets := nation_fleets(world, owner)
	var yards := 0
	var yards_open := 0
	var production := 0
	var forts := 0
	for port in world.ports:
		if str(port.get("owner", "")) == owner:
			if bool(port.get("has_shipyard", false)):
				yards += yard_price(world, port)
			else:
				yards_open += yard_price(world, port)
			forts += fort_value(world, port)
		production += production_value(world, port, owner)
	var explore_ships := _ship_sum(fleets, [ORDER_EXPLORE], world)
	var trade_ships := _ship_sum(fleets, [ORDER_TRADE], world)
	var war_ships := _ship_sum(fleets, WAR_ORDERS, world)
	var cargo := 0
	for fleet in fleets:
		if int(fleet.get("role", 0)) == ORDER_TRADE:
			cargo += cargo_value(world, fleet)
	var explore_guns := _gun_sum(fleets, [ORDER_EXPLORE])
	var trade_guns := _gun_sum(fleets, [ORDER_TRADE])
	var war_guns := _gun_sum(fleets, WAR_ORDERS)

	var explore_have := explore_ships + explore_guns
	var trade_have := trade_ships + cargo + production + trade_guns
	var war_have := forts + war_ships + war_guns + yards
	var crew := 0
	for fleet in fleets:
		crew += crew_sum(fleet)
	var free := gold - (crew * CREW_RESERVE + RESERVE_BASE) - running_costs(world, nation)
	var whole := free + trade_have + explore_have + war_have
	free = maxi(0, free)

	# Exploring takes its share first.
	var explore_target := 0
	var unknown := unknown_ports(world, owner)
	if whole > 0 and unknown > 0:
		var count := maxi(1, world.ports.size())
		explore_target = (unknown * 4 / count + 1) * (corvette_value(world) + EXPLORE_EXTRA)
	explore_target = clampi(clampi(explore_target, 0, free + explore_have), 0, whole)
	var explore_extra := explore_target - explore_have
	free -= maxi(0, explore_extra)
	whole -= explore_target

	# The rest splits into peace and war by the free gold and the war readiness.
	var peace_whole := 0
	var peace_free := 0
	if whole > 0 and owner != PIRATES:
		var share := peace_share(world, owner, free)
		peace_whole = roundi(share * whole)
		peace_free = roundi(share * free)
	var trade_total := clampi(clampi(peace_whole, 0, peace_free + trade_have), 0, whole)
	var trade_extra := trade_total - trade_have
	free -= clampi(trade_extra, 0, peace_free)
	whole -= trade_total
	var war_total := clampi(clampi(maxi(0, whole), 0, free + war_have), 0, whole)
	var war_extra := war_total - war_have

	var out := {}
	for key in FIELDS:
		out[key] = 0
	out["explore_ships"] = maxi(0, explore_ships + roundi(explore_extra * 0.01 * EXPLORE_SPLIT["explore_ships"]))
	out["explore_guns"] = maxi(0, explore_guns + roundi(explore_extra * 0.01 * EXPLORE_SPLIT["explore_guns"]))
	var split: Dictionary = TRADE_SPLIT if fleet_count(fleets, ORDER_TRADE) > 0 else TRADE_SPLIT_NO_FLEET
	out["trade_ships"] = maxi(0, trade_ships + roundi(trade_extra * 0.01 * float(split["trade_ships"])))
	if split.has("trade_cargo"):
		out["trade_cargo"] = maxi(0, cargo + roundi(trade_extra * 0.01 * float(split["trade_cargo"])))
	out["trade_guns"] = maxi(0, trade_guns + roundi(trade_extra * 0.01 * float(split["trade_guns"])))
	out["production"] = maxi(0, production + roundi(trade_extra * 0.01 * float(split["production"])))
	out["war_ships"] = maxi(0, war_ships + roundi(war_extra * 0.01 * WAR_SPLIT["war_ships"]))
	out["war_guns"] = maxi(0, war_guns + roundi(war_extra * 0.01 * WAR_SPLIT["war_guns"]))
	out["forts"] = maxi(0, forts + roundi(war_extra * 0.01 * WAR_SPLIT["forts"]))
	out["yards"] = maxi(0, yards + roundi(war_extra * 0.01 * WAR_SPLIT["yards"]))

	# Production beyond what is held moves to the trade fleets while a route pays.
	var routes := trade_pays(world, owner)
	var wants_sites := wants_production(world, owner, fleets)
	var more := int(out["production"]) - production
	if more > 0 and routes and not wants_sites:
		if trade_ships + TRADE_SHIP_SLACK > int(out["trade_ships"]):
			out["trade_ships"] = int(out["trade_ships"]) + more
		elif int(out["trade_cargo"]) < cargo:
			out["trade_cargo"] = int(out["trade_cargo"]) + more
		else:
			out["trade_ships"] = int(out["trade_ships"]) + (more >> 1)
			out["trade_cargo"] = int(out["trade_cargo"]) + (more >> 1)
		out["production"] = production
	# No paying route: the trade fleets get nothing, and the unspent part goes to production.
	if not routes:
		if wants_sites:
			out["production"] = int(out["production"]) + maxi(0, int(out["trade_ships"]) - trade_ships) + maxi(0, int(out["trade_cargo"]) - cargo)
		out["trade_ships"] = 0
		out["trade_cargo"] = 0
	# The yards may run at most half again over the price of the yards still to build.
	var room := yards_open * 3 >> 1 if yards_open > 0 else yards_open
	var yard_extra := int(out["yards"]) - yards
	if yard_extra > room:
		out["forts"] = int(out["forts"]) + yard_extra - room
		out["yards"] = int(out["yards"]) - (yard_extra - room)
	# A fort budget with nothing to buy goes to the warships; under the wealth goal, and not for
	# the pirates, to production (0x14eaa7).
	if forts < int(out["forts"]) and not forts_need_work(world, owner):
		var spare := int(out["forts"]) - forts
		if world.goal == Balance.GOAL_WEALTH and owner != PIRATES:
			out["production"] = int(out["production"]) + spare
		else:
			out["war_ships"] = int(out["war_ships"]) + spare
		out["forts"] = forts
	if owner != PIRATES and gold > RICH_GOLD and production + PRODUCTION_SLACK > int(out["production"]):
		out["production"] = production + gold / 200
	return out


## The peace share x of 0x14e45e..0x14e59e (1.3 0xde1d2..0xde2ed). The wealth goal
## (0x2128d0 = 2) holds it higher at every step: 0.85..1 before the readiness, 0.5..1 after,
## 0.5 the poorest's floor, 0.6..1 and 0.5..0.8 by the temper.
static func peace_share(world: World, owner: String, free: int) -> float:
	var wealth := world.goal == Balance.GOAL_WEALTH
	var share := clampf(1.0 - (free - PEACE_GOLD) * PEACE_SLOPE, 0.0, 1.0)
	if wealth:
		share = clampf(share, 0.85, 1.0)
	share = clampf(share - war_readiness(world, owner), 0.5 if wealth else 0.0, 1.0)
	if poorest_nation(world) == Balance.nation_index(owner):
		share = clampf(share + 0.2, 0.5 if wealth else 0.2, 1.0)
	var temper := int(world.record(owner).get("temper", 0))
	if temper == 0:
		share = clampf(share, 0.6 if wealth else 0.2, 1.0)
	elif temper == 1:
		share = clampf(share, 0.5 if wealth else 0.0, 0.8 if wealth else 0.7)
	return share


## FUN_0014d890 (1.3 0xdde00): the pirates are always ready; a nation under 150000 gold never.
## Under the wealth goal the richest country is 0.1. With no port it is 0.5. Otherwise 0.15
## (0.1 under the wealth goal) for every port the strongest human holds over it (1.3 0xdde98
## counts the humans only, 0x948c0), or 0.2 when it is the most wronged nation (FUN_000dbcf0),
## or 0.1.
static func war_readiness(world: World, owner: String) -> float:
	if owner == PIRATES:
		return 1.0
	if int(world.record(owner).get("gold", 0)) < WAR_GOLD:
		return 0.0
	var wealth := world.goal == Balance.GOAL_WEALTH
	if wealth and richest(world, owner):
		return 0.1
	var held := world.ports_held(owner)
	if held == 0:
		return 0.5
	var lead := 0
	for index in 4:
		var other := Balance.owner_for(index)
		if other == owner or not human(world, other):
			continue
		lead = maxi(lead, world.ports_held(other) - held)
	if lead > 0:
		return lead * (0.1 if wealth else 0.15)
	return 0.2 if world.most_wronged() == owner else 0.1


## FUN_00108ba0 (1.3 0x11e160): a country in play, from month 24, with no other of the four
## countries richer (FUN_000da800).
static func richest(world: World, owner: String) -> bool:
	var index := Balance.nation_index(owner)
	if index >= 4 or not in_play(world, owner) or world.price_word < 24:
		return false
	var mine := world.kept_wealth(owner)
	for other_index in 4:
		var other := Balance.owner_for(other_index)
		if other_index != index and in_play(world, other) and world.kept_wealth(other) > mine:
			return false
	return true


## FUN_00108a70 (1.3 0x11e0a0): a nation of 0..4 that falls behind as its step found it
## (0x11e070), or, under the world or ports goal, with another country 5 ports or more ahead
## (0x11e0d5..0x11e102), or, under the wealth goal, with another 5000000 or more richer in the
## kept wealth (0x11e111..0x11e144). It opens the piracy founder to any computer (0xda18f).
static func far_behind(world: World, owner: String) -> bool:
	var index := Balance.nation_index(owner)
	if index > 4:
		return false
	if Diplomacy.falling_behind(world, owner):
		return true
	if world.goal == Balance.GOAL_WEALTH:
		var mine := world.kept_wealth(owner)
		for other_index in 4:
			if other_index != index and world.kept_wealth(Balance.owner_for(other_index)) - mine >= 5000000:
				return true
		return false
	var held := world.ports_held(owner)
	for other_index in 4:
		if other_index != index and world.ports_held(Balance.owner_for(other_index)) - held >= 5:
			return true
	return false


static func in_play(world: World, owner: String) -> bool:
	return owner == "player" or world.nations.has(owner)


## 1.3 0x948c0: a country of 0..3 in play with a human at it (+0x3034, +0x3035), the one at the
## table or a hot-seat human parked between turns.
static func human(world: World, owner: String) -> bool:
	if owner == "player":
		return true
	return world != null and Balance.nation_index(owner) < 4 and Seats.parked(world, owner)


## FUN_000db1c0 on the wealth history (FUN_000da800, month 0): the poorest of nations
## 0..3, or 6 when the poorest has more than two thirds of the richest.
static func poorest_nation(world: World) -> int:
	var lowest := 0x7fffffff
	var highest := -0x80000000
	var poorest := 6
	for index in 4:
		var owner := Balance.owner_for(index)
		var wealth := world.kept_wealth(owner) if in_play(world, owner) else 0
		if wealth < lowest:
			lowest = wealth
			poorest = index
		highest = maxi(highest, wealth)
	if lowest > highest * 2 / 3:
		return 6
	return poorest


## FUN_000d9c50: the nation's running costs of the last month (books +0x10d0), 0 in the
## first two months.
static func running_costs(world: World, nation: Dictionary) -> int:
	if world.price_word <= 1:
		return 0
	return int(nation.get("running_costs", 0))


## The fleets with ships (FUN_000d64e0): the player's, or a computer nation's own list.
static func nation_fleets(world: World, owner: String) -> Array:
	var source: Array = world.fleets if owner == "player" else world.record(owner).get("fleets", [])
	var out: Array = []
	for fleet in source:
		if not (fleet.get("ships", []) as Array).is_empty():
			out.append(fleet)
	return out


static func fleet_count(fleets: Array, order: int) -> int:
	var count := 0
	for fleet in fleets:
		if int(fleet.get("role", 0)) == order:
			count += 1
	return count


static func _ship_sum(fleets: Array, orders: Array, world: World) -> int:
	var total := 0
	for fleet in fleets:
		if int(fleet.get("role", 0)) in orders:
			for ship in fleet["ships"]:
				total += ship_value(world, ship)
	return total


## The guns at the armory price (FUN_00096d30 × FUN_00108900).
static func _gun_sum(fleets: Array, orders: Array) -> int:
	var total := 0
	for fleet in fleets:
		if int(fleet.get("role", 0)) in orders:
			for ship in fleet["ships"]:
				total += int(ship.get("guns", 0)) * Balance.fort_gun_price(int(ship.get("gun_type", 1)) - 1)
	return total


## FUN_000d5140, the hull value.
static func ship_value(world: World, ship: Dictionary) -> int:
	return hull_value(world, str(ship.get("type", "")), int(ship.get("sail", world.tech)))


static func hull_value(world: World, hull: String, sail: int) -> int:
	var value := clampi(Balance.month_scale(int(Balance.WEALTH_HULLS.get(hull, 0)), world.price_word, 300), 5000, 50000)
	value -= (world.tech - sail) * value / 18
	return clampi(value, 1000, 50000)


static func corvette_value(world: World) -> int:
	return hull_value(world, EXPLORE_HULL, world.tech)


## FUN_000d6300: the loads at the goods value.
static func cargo_value(world: World, fleet: Dictionary) -> int:
	var total := 0
	for ship in fleet["ships"]:
		var cargo: Dictionary = ship.get("cargo", {})
		for good_id in cargo.keys():
			var number := int(world.goods.get(good_id, {}).get("frame", 0))
			total += int(cargo[good_id]) * clampi(Balance.month_scale(Balance.WEALTH_GOODS[clampi(number, 0, 15)], world.price_word, 300), 0, 75000)
	return total


## FUN_000d5840: the men aboard, held to 9999 a fleet.
static func crew_sum(fleet: Dictionary) -> int:
	var total := 0
	for ship in fleet["ships"]:
		total += int(ship.get("crew", 0))
	return clampi(total, 0, 9999)


## FUN_000d2390: 50000 * (byte + 400) / 400 by the month word, to the thousand, 50000..95000.
static func yard_price(world: World, port: Dictionary) -> int:
	var yard := 50000 * (clampi(int(port.get("price_byte", 0)), 0, 255) + 400) / 400
	return clampi(Balance.month_scale(yard, world.price_word, 400) / 1000 * 1000, 50000, 95000)


## 0x14e23c: a standing fort's cannons at the armory price and its ordered places at the
## expansion price, less the full repair price while it is not being repaired.
static func fort_value(world: World, port: Dictionary) -> int:
	if not fort_counts(port):
		return 0
	var price := Balance.fort_expand_price(int(port.get("price_byte", 0)), world.price_word)
	var value := Balance.fort_gun_price(int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE))) * int(port.get("fort_cannons", 0))
	value += int(port.get("fort_ordered", port.get("fort_level", 1))) * price
	if not bool(port.get("fort_repairing", false)):
		value -= repair_price(world, port, 100)
	return value


## FUN_000d1220: a fort counts while it has a place and its damage is below 99.
static func fort_counts(port: Dictionary) -> bool:
	return int(port.get("fort_level", 1)) > 0 and Balance.fort_standing(int(port.get("fort_damage", 0)))


## FUN_000d13f0: the expansion price × built places × min(percent, damage) / 100 × 2 / 3.
static func repair_price(world: World, port: Dictionary, percent: int) -> int:
	var damage := int(port.get("fort_damage", 0))
	if not fort_counts(port) or damage == 0:
		return 0
	var price := Balance.fort_expand_price(int(port.get("price_byte", 0)), world.price_word)
	return price * int(port.get("fort_level", 1)) * mini(percent, damage) / 100 * 2 / 3


## FUN_0012d9d0: what a step mends, before it is held to 1..damage.
static func repair_rate(port: Dictionary) -> int:
	var places := maxi(1, int(port.get("fort_level", 1)))
	var w := clampi(((int(port.get("population", 0)) / 100 + int(port.get("fort_garrison", 0))) >> 1) / places, 10, 20)
	return ((100 / places) * w / 10 * 12 + 47) / 48


## FUN_0012dbe0 counts the steps to mended, up to 48; FUN_000b6480 shows them four to a month.
static func repair_months(port: Dictionary) -> int:
	var damage := int(port.get("fort_damage", 0))
	var steps := 0
	while steps < 48 and damage > 0:
		damage -= clampi(repair_rate(port), 1, damage)
		steps += 1
	return (steps + 3) / 4


## FUN_00109640: the build price of each production site the nation owns in the port.
static func production_value(world: World, port: Dictionary, owner: String) -> int:
	var total := 0
	var plots: Array = port.get("plots", [])
	var owners: Array = port.get("plot_owners", [])
	for index in plots.size():
		if str(plots[index]) != "" and index < owners.size() and str(owners[index]) == owner:
			total += world.build_cost(str(port["id"]), str(plots[index]))
	return total


## FUN_001091d0, what the town's sites make whoever owns them: sites × output × price of each
## product, / 100 × the town's rate +0x161.
static func town_output(world: World, port: Dictionary) -> int:
	var total := 0
	for good_id in (port.get("produces", []) as Array).slice(0, 2):
		var sites := (port.get("plots", []) as Array).count(good_id)
		var output := int(Balance.site_output[clampi(int(world.goods[good_id].get("frame", 0)), 0, 15)])
		total += sites * output * Balance.goods_price(int(world.goods[good_id]["base_price"]), world.price_word)
	return total / 100 * int(port.get("output_rate", 0))


## 0xddb79: a route's least gain, over the map's Scale.
## FUN_000d6ac0, the level a nation trades at: 3 for a human, the game's level for a computer.
## It indexes 0x193420 and 0x193434 in FUN_0014d530, FUN_00110700 and FUN_00105fc0.
static func trade_level(world: World, owner: String) -> int:
	if owner == "player" or bool(world.record(owner).get("human", false)):
		return 3
	return clampi(world.difficulty, 0, ROUTE_UNIT_MIN.size() - 1)


static func unit_least(world: World, owner: String) -> int:
	return route_least(ROUTE_UNIT_MIN[trade_level(world, owner)])


static func total_least(world: World, owner: String) -> int:
	return route_least(ROUTE_TOTAL_MIN[trade_level(world, owner)])


## The buying step's margin a load (1.3 0xd8da0, FUN_00105fc0 in 1.0): 0x193420[level] read at
## 0xd8dbb with no division by the map's Scale, where the route tests (0xddb72, 0x121a8a) divide.
## So on Østersjøen a route is chosen at 31 a load but a good is bought only past 250.
static func buy_least(world: World, owner: String) -> int:
	return ROUTE_UNIT_MIN[trade_level(world, owner)]


## 1.3 0xddb79, 0x121a91: the table over the map's Scale (0x152370), cut toward zero by 0x938a0
## (0xddb7f, 0xddb9c, 0x121a97, 0x121ab4); with Scale 0 the table as it is. The remake had rounded.
static func route_least(amount: int) -> int:
	if Balance.map_scale == 0.0:
		return amount
	return int(amount / Balance.map_scale)


## FUN_000d19f0 summed over the ports.
static func site_count(world: World, owner: String) -> int:
	var count := 0
	for port in world.ports:
		var plots: Array = port.get("plots", [])
		var owners: Array = port.get("plot_owners", [])
		for index in plots.size():
			if str(plots[index]) != "" and index < owners.size() and str(owners[index]) == owner:
				count += 1
	return count


## FUN_00109110: the ports the nation has not seen (port +0x153 + nation, FUN_000d2430).
static func unknown_ports(world: World, owner: String) -> int:
	if owner == "player":
		return world.ports.size() - world.discovered.size()
	var known: Array = world.record(owner).get("known", [])
	var count := 0
	for port in world.ports:
		if str(port["id"]) not in known:
			count += 1
	return count


## FUN_0014d280: a fort that can take another place, has fewer cannons than places, or is
## damaged and not under repair.
static func forts_need_work(world: World, owner: String) -> bool:
	# ((DAT_002128c8 + 1) >> 1) + 10, the same cap as the fort step.
	var cap := ((world.tech + 1) >> 1) + 10
	for port in world.ports:
		if str(port.get("owner", "")) != owner:
			continue
		if int(port.get("fort_ordered", port.get("fort_level", 1))) < cap:
			return true
		if int(port.get("fort_cannons", 0)) < int(port.get("fort_level", 1)):
			return true
		if int(port.get("fort_damage", 0)) > 0 and not bool(port.get("fort_repairing", false)):
			return true
	return false


## FUN_0014d370: the nation should build production. Yes with 20 sites or fewer; otherwise
## not below 150000 gold, yes above 15000000, not when the running costs pass a sixteenth
## of the gold, yes under the wealth goal, and else only with three or more trade fleets and
## the cargo of all its fleets under 30 % (20 % for the second temper) of the cargo plus the
## free hold. The free hold is counted fifteen times: the loop over the goods 1..15
## (0x14d4c0..0x14d4d8) calls FUN_001093b0(fleet, good) for each good's cargo and
## FUN_000d6180(fleet), which takes no good, for the free loads, each time.
static func wants_production(world: World, owner: String, fleets: Array) -> bool:
	if owner == PIRATES:
		return false
	if site_count(world, owner) <= SITES_ENOUGH:
		return true
	var nation: Dictionary = world.record(owner)
	var gold := int(nation.get("gold", 0))
	if gold < WAR_GOLD:
		return false
	if gold > RICH_GOLD:
		return true
	if running_costs(world, nation) > gold >> 4:
		return false
	if world.goal == Balance.GOAL_WEALTH:
		return true
	var traders := 0
	var loaded := 0
	var room := 0
	for fleet in fleets:
		if int(fleet.get("role", 0)) == ORDER_TRADE:
			traders += 1
		loaded += world.cargo_used(fleet)
		room += world.free_cargo(fleet) * FREE_HOLD_COUNTED
	if room <= 0 or traders < 3:
		return false
	var limit := 30 if int(nation.get("temper", 0)) == 0 else 20
	return loaded * 100 / (room + loaded) < limit


## FUN_0014d530: some route pays. Never for the pirates, always under goal 2, and not over
## 5000000 gold. For each pair of ports under 600 apart whose far end the nation knows and may
## enter (FUN_0010c830), each of the near port's products alone: every seller's stock there
## (FUN_00109430: the town, the nation, its partners) times its margin where that passes
## 0x193420, less 200 for each harbor's fee step in a foreign port; the route pays when it
## passes 0x193434.
static func trade_pays(world: World, owner: String) -> bool:
	if owner == PIRATES:
		return false
	# 0x14d546: in the first month only level 0 finds a route that pays.
	if world.price_word == 0 and world.difficulty != 0:
		return false
	var nation: Dictionary = world.record(owner)
	if world.goal == Balance.GOAL_WEALTH:
		return true
	if int(nation.get("gold", 0)) > MAX_TRADE_GOLD:
		return false
	var least_unit := unit_least(world, owner)
	var least_total := total_least(world, owner)
	var selling := FleetAI.sellers(world, owner)
	for a in world.ports:
		for b in world.ports:
			if a == b or not FleetAI.may_enter(b, owner, nation):
				continue
			if world.sea_distance(str(a["id"]), str(b["id"])) >= ROUTE_RANGE:
				continue
			for good_id in (a.get("produces", []) as Array).slice(0, 2):
				var bid := world.unit_sell_price(b, str(good_id), owner)
				var gain := 0
				for seller: String in selling:
					var margin := bid - world.unit_buy_price(a, str(good_id), owner, seller)
					if margin > least_unit:
						gain += world.stock(a, seller, str(good_id)) * margin
				if gain > 0:
					for port in [a, b]:
						if str(port.get("owner", "")) != owner:
							gain -= int(port.get("harbor_fee", 0)) / Balance.HARBOR_FEE_STEP * FEE_GOLD
				if gain > least_total:
					return true
	return false



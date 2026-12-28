class_name FleetAI
extends RefCounted

## FUN_001074e0, a computer nation's fleet management, and the founders it calls:
## FUN_00106a50 (exploring), FUN_00106db0 / FUN_00106c30 (trade) and FUN_00106f40 (war).
## A founder buys a finished hull in one of the nation's own ports (FUN_00106990,
## FUN_00126d80), makes a fleet of it, gives it its order (FUN_000d6730), arms it
## (FUN_00103e50 for an exploring fleet) and fits it out (FUN_00103b80, FUN_00127160).
## The computer fleets are kept in the nation's "fleets", apart from the player's.

const MAX_FLEETS := 20
const SHIPS_PER_FLEET := 10
# 0x1933bc by level (FUN_00113c20), a human 3.
const ODDS_SHARE: Array[int] = [60, 70, 80, 90, 100]
# FUN_00112fb0 by tier: the most damage, and the leaks kept under the limit (tier 0 uses the guns).
const STORM_DAMAGE: Array[int] = [74, 59, 49, 29, 19]
const STORM_LEAKS: Array[int] = [0, 2, 3, 4, 4]
# FUN_00105c70, FUN_00112840: pirates buy under 8 ships, these hulls (0x1935f4: 2, 1, 0).
const PIRATE_YARD_SHIPS := 8
const PIRACY_MONTH := 24
const PIRACY_HULLS: Array[String] = ["corvette", "brig", "frigate"]
const PIRATE_YARD_HULLS: Array[String] = ["frigate", "corvette", "brig"]
const PLAYER := "player"
# The plank's orders past the computer's three (fleet byte +0x253).
const ORDER_PRIVATEER := 4
const ORDER_PIRACY := 5
const ORDER_PATROL := 6
const MAX_SHIPS := 10
# 0x193600, 0x193608 and 0x193610, by hull byte (brig 0, corvette 1, frigate 2, fluyt 3,
# galleon 4).
const EXPLORE_HULLS: Array[String] = ["brig", "corvette"]
const TRADE_HULLS: Array[String] = ["fluyt", "galleon"]
const WAR_HULLS: Array[String] = ["galleon", "frigate", "corvette", "brig"]
## The hull slots 0..4 (World._hull_index).
const STAGE_HULLS: Array[String] = ["brig", "corvette", "frigate", "fluyt", "galleon"]
# FUN_001074e0's margins: an exploring fleet when its hulls are 6000 under budget, a
# trade fleet at 20000, a war fleet at 100000; FUN_00106db0 waits at 40000 war margin.
const EXPLORE_MARGIN := 6000
const TRADE_MARGIN := 20000
const WAR_MARGIN := 100000
# The rebalances turn a fleet only while the other branch's budget is over what it holds + the
# fleet's value + 5000 (1.3 0xd94a1 and 0xd95cb, 0x1388); otherwise the fleet is sold.
const REBALANCE_MARGIN := 5000
const TRADE_WAIT_MARGIN := 40000
const FEW_PORTS := 3
# FUN_00127160: provisions to 20 weeks, times TimeFact in 1.3 (0xea185).
const STORE_WEEKS := 20


## FUN_001074e0 for one computer nation. Rebalancing between fleets (FUN_00106580,
## FUN_00106750) and the pirate fleets (FUN_00107150) are not read; with 20 fleets the
## remake founds nothing.
static func manage(world: World, owner: String) -> void:
	var nation: Dictionary = world.nations.get(owner, {})
	if nation.is_empty():
		return
	var plan: Dictionary = nation.get("plan", {})
	if plan.is_empty():
		return
	var fleets: Array = nation_fleets(nation)
	_found_piracy(world, owner, fleets)
	var explore_held := hull_value(world, fleets, [Planner.ORDER_EXPLORE])
	var trade_held := hull_value(world, fleets, [Planner.ORDER_TRADE])
	var war_held := hull_value(world, fleets, Planner.WAR_ORDERS)
	var explore_budget := int(plan.get("explore_ships", 0))
	var trade_budget := int(plan.get("trade_ships", 0))
	var war_budget := int(plan.get("war_ships", 0))
	var trade_ratio := trade_budget / (trade_held + 1)
	var war_ratio := war_budget / (war_held + 1)
	# The exploring fleets wanted: (4 * unknown ports / ports) + 1, or none.
	var wanted := 0
	var unknown := Planner.unknown_ports(world, owner)
	if explore_budget != 0 and unknown > 0:
		wanted = unknown * 4 / maxi(1, world.ports.size()) + 1
	# Too many exploring fleets: the ones in port turn to trade.
	if Planner.fleet_count(fleets, Planner.ORDER_EXPLORE) > wanted:
		for fleet in fleets:
			if int(fleet.get("role", 0)) == Planner.ORDER_EXPLORE and str(fleet.get("port_id", "")) != "":
				_set_order(fleet, Planner.ORDER_TRADE)
	# FUN_001074e0 steps 4, 6..8: a budget under what is held rebalances, and at 20 fleets
	# room is made before a new one.
	if trade_budget < trade_held:
		rebalance_trade(world, owner, true)
	if war_budget < war_held:
		rebalance_war(world, owner, true)
	# Step 6 (1.0 0x107592, 1.3 0xda2c1): explorers short and the budget room, then room is made
	# at 20 fleets before the founder.
	if Planner.fleet_count(fleets, Planner.ORDER_EXPLORE) < wanted and explore_held + EXPLORE_MARGIN < explore_budget:
		if fleets.size() >= MAX_FLEETS:
			rebalance_war(world, owner, false)
		if fleets.size() >= MAX_FLEETS:
			rebalance_trade(world, owner, false)
		found_explore(world, owner)
	# Step 7: a trade fleet, or at 20 fleets a war fleet rebalanced instead.
	if war_ratio < trade_ratio and trade_held + TRADE_MARGIN < trade_budget:
		if fleets.size() < MAX_FLEETS:
			found_trade(world, owner)
		else:
			rebalance_war(world, owner, true)
	# Step 8: a war fleet; under the wealth goal only while the war fleets are at most 4 and no
	# more than the trade fleets (1.3 0xda346..0xda372). At 20 fleets with the trade ratio under
	# the war ratio a trade fleet is rebalanced instead.
	if war_held + WAR_MARGIN < war_budget:
		var war_fleets := 0
		for order in Planner.WAR_ORDERS:
			war_fleets += Planner.fleet_count(fleets, order)
		if world.goal != Balance.GOAL_WEALTH or (war_fleets <= 4 and war_fleets <= Planner.fleet_count(fleets, Planner.ORDER_TRADE)):
			if trade_ratio < war_ratio and fleets.size() >= MAX_FLEETS:
				rebalance_trade(world, owner, true)
			else:
				found_war(world, owner)
	if war_ratio >= trade_ratio and trade_held + TRADE_MARGIN < trade_budget:
		found_trade(world, owner)


## 0x107528 (1.3 0xda169..0xda1e6), past month 24 with the pirates in play, for a computer
## nation far behind (FUN_00108a70, Planner.far_behind) or nation 1 (on a chart map, which every
## remake map is): with no piracy fleet of its own and no more hired pirates than ports,
## FUN_00107150 founds one at the own port with the most of the corvette, brig and frigate for
## sale (0x193620). FUN_0012e2a0 then hires it out. Read whole in 1.3 on 2026-12-18 (0xd9e20,
## 0xd96e0, 0xe9ad0, 0xe9c30): the same but for the pirates' own 20 fleets, now checked.
static func _found_piracy(world: World, owner: String, fleets: Array) -> void:
	if world.price_word <= PIRACY_MONTH or not pirates_active(world):
		return
	if Balance.nation_index(owner) != 1 and not Planner.far_behind(world, owner):
		return
	# 0xd9e39..0xd9e56: the nation and the pirates each under 20 fleets.
	if Planner.fleet_count(fleets, ORDER_PIRACY) > 0 or fleets.size() >= MAX_FLEETS or nation_fleets(world.pirates).size() >= MAX_FLEETS:
		return
	var hired := 0
	for fleet in nation_fleets(world.pirates):
		if str(fleet.get("master", "")) == owner:
			hired += 1
	if hired > world.ports_held(owner):
		return
	var best := {}
	var most := 0
	for port in world.ports:
		if not founder_port(world, owner, port):
			continue
		var count := 0
		for hull in PIRACY_HULLS:
			if hull_for_sale(port, owner, hull, world):
				count += 1
		if count > most:
			most = count
			best = port
	if best.is_empty():
		return
	for hull in PIRACY_HULLS:
		if not make_fleet(world, owner, best, hull, ORDER_PIRACY).is_empty():
			return


## FUN_00106580 (1.3 0xd93a0): of the trade fleets in port or with no route, the one with the
## most frigates and galleons is the one to turn; the smallest is the one to sell. With convert
## set and war held + its value + 5000 under the war budget it turns to war; otherwise the
## smallest, if in port, is sold and goes.
static func rebalance_trade(world: World, owner: String, converting: bool) -> void:
	var nation: Dictionary = world.nations[owner]
	var fleets: Array = nation_fleets(nation)
	var strong := {}
	var small := {}
	var most := -1
	var fewest := 0x7fffffff
	for fleet in fleets:
		if int(fleet.get("role", 0)) != Planner.ORDER_TRADE or (fleet.get("ships", []) as Array).is_empty():
			continue
		if str(fleet.get("port_id", "")) == "" and not (fleet.get("lane", []) as Array).is_empty():
			continue
		var heavy := _hull_count(fleet, ["frigate", "galleon"])
		if heavy >= most:
			most = heavy
			strong = fleet
		if (fleet["ships"] as Array).size() <= fewest:
			fewest = (fleet["ships"] as Array).size()
			small = fleet
	if strong.is_empty() or small.is_empty():
		return
	# FUN_0014c990 sums the hulls of orders 3 to 6 (0x14c990..0x14cab0).
	var war_held := hull_value(world, fleets, Planner.WAR_ORDERS)
	if not converting or int(nation.get("plan", {}).get("war_ships", 0)) <= war_held + hull_value(world, [strong], [Planner.ORDER_TRADE]) + REBALANCE_MARGIN:
		_sell_fleet(world, nation, small)
		return
	_set_order(strong, Planner.ORDER_WAR)
	strong["dest_id"] = ""


## FUN_00106750 (1.3 0xd9520): of the war fleets, the one with the fewest fit hulls for its order
## (3: frigates and galleons; 4: brigs and corvettes; 5: brigs, corvettes and frigates), under 11.
## With convert set and trade held + its value + 5000 under the trade budget it turns to trade;
## otherwise, if in port, it is sold. Right after the piracy founder this is what sells a new
## hired pirate of a nation with no war budget, in 1.3 as here (issue #13, notes/ghidra/ai.md).
static func rebalance_war(world: World, owner: String, converting: bool) -> void:
	var nation: Dictionary = world.nations[owner]
	var fleets: Array = nation_fleets(nation)
	var pick := {}
	var fewest := 11
	for fleet in fleets:
		if (fleet.get("ships", []) as Array).is_empty():
			continue
		var count := 11
		match int(fleet.get("role", 0)):
			3:
				count = _hull_count(fleet, ["frigate", "galleon"])
			4:
				count = _hull_count(fleet, ["brig", "corvette"])
			5:
				count = _hull_count(fleet, ["brig", "corvette", "frigate"])
		if count < fewest:
			fewest = count
			pick = fleet
	if pick.is_empty():
		return
	var trade_held := hull_value(world, fleets, [Planner.ORDER_TRADE])
	var worth := hull_value(world, [pick], [int(pick.get("role", 0))])
	if not converting or int(nation.get("plan", {}).get("trade_ships", 0)) <= trade_held + worth + REBALANCE_MARGIN:
		_sell_fleet(world, nation, pick)
		return
	_set_order(pick, Planner.ORDER_TRADE)
	pick["dest_id"] = ""


## FUN_00109050 and its neighbours.
static func _hull_count(fleet: Dictionary, hulls: Array) -> int:
	var count := 0
	for ship in fleet.get("ships", []):
		if str(ship.get("type", "")) in hulls:
			count += 1
	return count


## FUN_00126f30 for each ship, then FUN_000d51d0: only in port.
static func _sell_fleet(world: World, nation: Dictionary, fleet: Dictionary) -> void:
	var port := world.port_by_id(str(fleet.get("port_id", "")))
	if port.is_empty():
		return
	while not (fleet["ships"] as Array).is_empty():
		sell_ship(world, nation, fleet, 0, port)
	nation_fleets(nation).erase(fleet)


## FUN_00126f30 (1.3 0xe9d70, every computer sale and the pirates' too), a ship sold back to the
## yard as the player's sale does it. A sound hull (damage under 10, no leaks, the current sail)
## goes back on the list of a yard that has none of it (0xe9d82..0xe9dc6, 0x13480). The hold goes
## to the market, the guns and shot at their prices, and the men are paid off at 25 each and go
## back to the port (0xeae80, +0x146). The stores go back only in whole months of the crew's
## eating (0xeaa30 with 0x148c0, issue #40): months = clamp(provisions / crew, 0, 99), 99 with no
## crew (a month of 100 then), and months x crew of them at 1 each into the port's pool (+0x14a,
## held to 10,000,000); the rest goes with the hull. The hull fetches the yard's sale price
## (World.ship_sale_price, 0xe9b90). So a hull bought and sold at once costs a sixth of its price
## and its stores' odd part: 45 on 1.3's corvette at Nantes (1,410 for a crew of 105).
static func sell_ship(world: World, nation: Dictionary, fleet: Dictionary, index: int, port: Dictionary) -> void:
	var ships: Array = fleet["ships"]
	var ship: Dictionary = ships[index]
	var owner := str(fleet.get("owner", ""))
	var gold := int(nation.get("gold", 0))
	var hull := str(ship.get("type", ""))
	if int(ship.get("damage", 0)) < 10 and int(ship.get("leaks", 0)) == 0 and int(ship.get("sail", -1)) == world.tech \
			and bool(port.get("has_shipyard", false)) and not world.hull_ready(str(port.get("id", "")), hull):
		if not port.has("yard_work"):
			port["yard_work"] = {}
		(port["yard_work"] as Dictionary)[hull] = 1
	var crew := int(ship.get("crew", 0))
	var provisions := int(ship.get("provisions", 0))
	if provisions > 0:
		@warning_ignore("integer_division")
		var months := 99 if crew <= 0 else clampi(provisions / crew, 0, 99)
		var sold := clampi(months * (crew if crew > 0 else 100), 0, provisions)
		gold += sold * Balance.PROVISION_PRICE
		port["provision_pool"] = mini(int(port.get("provision_pool", 0)) + sold, 10000000)
	if crew > 0:
		gold += crew * Balance.SAILOR_PRICE
		port["sailors"] = int(port.get("sailors", 0)) + crew
	var cargo: Dictionary = ship.get("cargo", {})
	for good_id in cargo.keys():
		gold += maxi(0, world.unit_sell_price(port, str(good_id), owner)) * int(cargo[good_id])
	gold += int(ship.get("guns", 0)) * Balance.fort_gun_price(int(ship.get("gun_type", 1)) - 1)
	gold += int(ship.get("shot", 0)) * Balance.SHOT_PRICE
	gold += world.ship_sale_price(ship, port)
	nation["gold"] = gold
	ships.remove_at(index)


static func nation_fleets(nation: Dictionary) -> Array:
	if not nation.has("fleets"):
		nation["fleets"] = []
	return nation["fleets"]


## FUN_00107dd0, on every phase of a computer nation: a fleet with ships and no order (0) loses
## its route and gets one. With cargo aboard (FUN_00109160) it trades; a lone ship explores (the
## loop at 0x107e0d takes the first of ten slots whose hull byte +0x1f is 0, the brig, and an
## empty slot reads 0 too); a fleet of only brigs and corvettes, 3 to 8 of them, turns
## privateer; any other goes to war.
static func give_orders(world: World, owner: String) -> void:
	var nation: Dictionary = world.nations.get(owner, {})
	if nation.is_empty() or bool(nation.get("human", false)):
		return
	for fleet in nation_fleets(nation):
		var ships: Array = fleet.get("ships", [])
		if ships.is_empty() or int(fleet.get("role", 0)) != 0:
			continue
		fleet["dest_id"] = ""
		fleet.erase("route")
		var laden := false
		for ship in ships:
			if not (ship.get("cargo", {}) as Dictionary).is_empty():
				for good_id in ship["cargo"]:
					if int(ship["cargo"][good_id]) > 0:
						laden = true
		if laden:
			_set_order(fleet, Planner.ORDER_TRADE)
		elif ships.size() == 1:
			_set_order(fleet, Planner.ORDER_EXPLORE)
		else:
			_set_order(fleet, ORDER_PRIVATEER if privateer_hulls(fleet) else Planner.ORDER_WAR)


## FUN_0014c870 / FUN_0014c900 / FUN_0014c990: the hull value of the fleets with ships.
static func hull_value(world: World, fleets: Array, orders: Array) -> int:
	var total := 0
	for fleet in fleets:
		if int(fleet.get("role", 0)) in orders:
			for ship in fleet["ships"]:
				total += Planner.ship_value(world, ship)
	return total


## FUN_00106a50: in the first own port with a finished brig or corvette, a new exploring
## fleet; with none, a brig ordered in the first own yard.
static func found_explore(world: World, owner: String) -> Dictionary:
	var nation: Dictionary = world.nations[owner]
	if nation_fleets(nation).size() >= MAX_FLEETS or Planner.unknown_ports(world, owner) == 0:
		return {}
	for port in world.ports:
		if not founder_port(world, owner, port):
			continue
		for hull in EXPLORE_HULLS:
			if hull_for_sale(port, owner, hull, world):
				var fleet := make_fleet(world, owner, port, hull, Planner.ORDER_EXPLORE)
				if not fleet.is_empty():
					return fleet
	_order_first_yard(world, owner, "brig")
	return {}


## FUN_00106db0: the own port scored 4 for each finished fluyt or galleon and 1 for each
## other finished hull; the best one founds a trade fleet (FUN_00106c30) and orders a
## fluyt. Otherwise a fluyt is ordered in the first own yard, unless the nation holds
## fewer than 3 ports, already trades, and its war budget is 40000 over its warships.
static func found_trade(world: World, owner: String) -> Dictionary:
	var nation: Dictionary = world.nations[owner]
	if nation_fleets(nation).size() >= MAX_FLEETS:
		return {}
	var best: Dictionary = {}
	var best_score := 0
	for port in world.ports:
		if not founder_port(world, owner, port):
			continue
		var score := 0
		for hull in Balance.YARD_HULLS:
			if hull_for_sale(port, owner, hull, world):
				score += 4 if hull in TRADE_HULLS else 1
		if score > best_score:
			best_score = score
			best = port
	if not best.is_empty():
		for hull in TRADE_HULLS:
			if hull_for_sale(best, owner, hull, world):
				var fleet := make_fleet(world, owner, best, hull, Planner.ORDER_TRADE)
				if not fleet.is_empty():
					# 1.3 0xd9a45..0xd9a66: the fluyt is ordered only in the nation's own port.
					if str(best.get("owner", "")) == owner:
						world.order_hull(str(best["id"]), "fluyt")
					return fleet
	var fleets: Array = nation_fleets(nation)
	if world.ports_held(owner) < FEW_PORTS and Planner.fleet_count(fleets, Planner.ORDER_TRADE) > 0:
		var war_budget := int((nation.get("plan", {}) as Dictionary).get("war_ships", 0))
		if war_budget >= hull_value(world, fleets, Planner.WAR_ORDERS) + TRADE_WAIT_MARGIN:
			return {}
	_order_first_yard(world, owner, "fluyt")
	return {}


## FUN_00106f40: the own port with the most of galleon, frigate, corvette and brig for
## sale founds a war fleet from the first of those it can buy, and orders a galleon.
static func found_war(world: World, owner: String) -> Dictionary:
	var nation: Dictionary = world.nations[owner]
	if nation_fleets(nation).size() >= MAX_FLEETS:
		return {}
	var best: Dictionary = {}
	var best_count := 0
	for port in world.ports:
		if not founder_port(world, owner, port):
			continue
		var count := 0
		for hull in WAR_HULLS:
			if hull_for_sale(port, owner, hull, world):
				count += 1
		if count > best_count:
			best_count = count
			best = port
			if count == WAR_HULLS.size():
				break
	if best.is_empty():
		return {}
	for hull in WAR_HULLS:
		var fleet := make_fleet(world, owner, best, hull, 3)
		if not fleet.is_empty():
			# 1.3 0xd9dc6..0xd9df9: the galleon is ordered only in the nation's own port.
			if str(best.get("owner", "")) == owner:
				world.order_hull(str(best["id"]), "galleon")
			return fleet
	return {}


## FUN_00126bb0: a finished hull (yard work byte 1, FUN_000d2030) in a port that is the
## nation's own or neutral. Allied ports (FUN_000d0a80) wait for diplomacy.
## FUN_00126bb0: a finished hull in a yard of the nation's own, a neutral port, or a
## cooperation partner's (nation +0x3046, FUN_000d0a80).
static func hull_for_sale(port: Dictionary, owner: String, hull: String, world: World = null) -> bool:
	if not bool(port.get("has_shipyard", false)):
		return false
	var held := str(port.get("owner", ""))
	if held != owner and held != "neutral" and not (world != null and Diplomacy.has(world, owner, "coop", held)):
		return false
	return int((port.get("yard_work", {}) as Dictionary).get(hull, 0)) == 1


## The founders' ports (1.3 0xd985e, 0xd9b88, 0xd9cd7, 0xd9ead; 1.0 FUN_00106a50 and the
## others): the nation's own, or one where a fleet of its own lies berthed (1.3 0x11e250, 1.0
## FUN_00108c90 with any order). So an explorer in a neutral port can found the next fleet from
## that port's yard. The remake took the own ports only until 2026-11-09.
static func founder_port(world: World, owner: String, port: Dictionary) -> bool:
	if str(port.get("owner", "")) == owner:
		return true
	var here := str(port.get("id", ""))
	for fleet in nation_fleets(world.record(owner)):
		if str(fleet.get("port_id", "")) == here and not (fleet.get("ships", []) as Array).is_empty():
			return true
	return false


## FUN_000d2290 through the founders: the hull ordered in the first own port with a yard.
static func _order_first_yard(world: World, owner: String, hull: String) -> void:
	for port in world.ports:
		if str(port.get("owner", "")) == owner and bool(port.get("has_shipyard", false)):
			world.order_hull(str(port["id"]), hull)
			return


## FUN_00106990 with FUN_00126d80: the hull bought at the yard price, a fleet made of it
## in the port, its order set, armed and fitted out. An empty result when the hull is
## not for sale or the gold does not reach.
static func make_fleet(world: World, owner: String, port: Dictionary, hull: String, order: int) -> Dictionary:
	var nation: Dictionary = world.nations[owner]
	var fleets: Array = nation_fleets(nation)
	if fleets.size() >= MAX_FLEETS or not hull_for_sale(port, owner, hull, world):
		return {}
	var price := world.hull_price(hull, str(port["id"]))
	if int(nation.get("gold", 0)) < price:
		return {}
	nation["gold"] = int(nation["gold"]) - price
	world.clear_hull(str(port["id"]), hull)
	var number := int(nation.get("fleet_serial", 0)) + 1
	nation["fleet_serial"] = number
	var fleet := {
		"id": "%s-%d" % [owner, number],
		"owner": owner,
		"name": world.say(["nation_fleet", owner, number]),
		"name_said": ["nation_fleet", owner, number],
		"role": order,
		"port_id": str(port["id"]),
		"dest_id": "",
		"ships": [new_ship(world, hull, owner)],
	}
	fleets.append(fleet)
	rearm(world, owner, fleet, port)
	fit_out(world, owner, fleet, port)
	return fleet


## FUN_000d3830 on an empty ship record: no men, guns, shot or stores, current technology.
static func new_ship(world: World, hull: String, owner := "") -> Dictionary:
	var ship := {
		"type": hull,
		"cargo": {},
		"sail": world.tech,
		"crew": 0,
		"provisions": 0,
		"guns": 0,
		"gun_type": 1,
		"shot": 0,
	}
	if owner != "":
		world.name_ship(ship, owner)
	return ship


## FUN_00103e50, an exploring fleet in port: the money is the exploring gun budget shared
## over the exploring fleets less the fleet's guns at the armory price. Every ship's guns
## become the lightest type (sold, and bought again as type 0). Then from a random ship,
## once round the fleet: over budget, a ship with more than its least guns sells 2; a
## ship over 2/3 of its gun ports sells the excess; with money left, a ship under 2/3
## buys 2.
static func arm_explorer(world: World, owner: String, fleet: Dictionary, _port: Dictionary) -> void:
	var nation: Dictionary = world.nations[owner]
	var fleets := nation_fleets(nation)
	var count := maxi(1, Planner.fleet_count(fleets, Planner.ORDER_EXPLORE))
	var money := int((nation.get("plan", {}) as Dictionary).get("explore_guns", 0)) / count
	var ships: Array = fleet["ships"]
	for ship in ships:
		money -= int(ship.get("guns", 0)) * Balance.fort_gun_price(int(ship.get("gun_type", 1)) - 1)
	for ship in ships:
		var guns := int(ship.get("guns", 0))
		if guns > 0 and int(ship.get("gun_type", 1)) != 1:
			_trade_guns(nation, ship, -guns)
			money += guns * Balance.fort_gun_price(int(ship["gun_type"]) - 1)
			ship["gun_type"] = 1
			_trade_guns(nation, ship, guns)
			money -= guns * Balance.fort_gun_price(0)
	var start := world._roll(MAX_SHIPS)
	for step in MAX_SHIPS:
		var index := (start + step) % MAX_SHIPS
		if index >= ships.size():
			continue
		var ship: Dictionary = ships[index]
		var ports := Balance.gun_ports(str(ship.get("type", "")), int(ship.get("sail", 0)))
		var most := ports / 3 * 2
		var least := clampi(ports / 10 * 2, 2, most)
		var guns := int(ship.get("guns", 0))
		var unit := Balance.fort_gun_price(int(ship.get("gun_type", 1)) - 1)
		if money < 0 and guns > least:
			_trade_guns(nation, ship, -2)
			money += 2 * unit
		elif guns > most:
			_trade_guns(nation, ship, most - guns)
			money += (guns - most) * unit
		elif money > 0 and guns < most:
			if guns == 0:
				ship["gun_type"] = 1
			if _trade_guns(nation, ship, 2):
				money -= 2 * Balance.fort_gun_price(int(ship["gun_type"]) - 1)


## FUN_00104f70: the re-arm for the fleet's order (FUN_00103e50, FUN_001042a0, FUN_001048b0).
static func rearm(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> void:
	if owner == Planner.PIRATES:
		_arm_pirate(world, fleet)
		return
	var role := int(fleet.get("role", 0))
	if role == Planner.ORDER_EXPLORE:
		arm_explorer(world, owner, fleet, port)
	elif role == Planner.ORDER_TRADE:
		arm_trader(world, owner, fleet, port)
	elif role in Planner.WAR_ORDERS:
		arm_warship(world, owner, fleet, port)


## The gun budget's share for one fleet of these orders, less the fleet's guns at the
## armory price (FUN_0014cbb0).
static func _gun_money(world: World, owner: String, fleet: Dictionary, field: String, orders: Array) -> int:
	var nation: Dictionary = world.nations[owner]
	var count := 0
	for other in nation_fleets(nation):
		if int(other.get("role", 0)) in orders:
			count += 1
	var money := int((nation.get("plan", {}) as Dictionary).get(field, 0)) / maxi(1, count)
	for ship in fleet["ships"]:
		money -= int(ship.get("guns", 0)) * Balance.fort_gun_price(int(ship.get("gun_type", 1)) - 1)
	return money


## Every ship's guns sold and bought back as its type (gun type 0-based); the money
## changes by the difference.
static func _retype(nation: Dictionary, fleet: Dictionary, type_of: Callable, money: int) -> int:
	for ship in fleet["ships"]:
		var want: int = type_of.call(ship)
		var guns := int(ship.get("guns", 0))
		if guns > 0 and int(ship.get("gun_type", 1)) - 1 != want:
			_trade_guns(nation, ship, -guns)
			money += guns * Balance.fort_gun_price(int(ship["gun_type"]) - 1)
			ship["gun_type"] = want + 1
			_trade_guns(nation, ship, guns)
			money -= guns * Balance.fort_gun_price(want)
	return money


## FUN_00103d30 for order 2: the average guns a ship in the computer nations' trade fleets.
static func trade_gun_average(world: World) -> int:
	var guns := 0
	var ships := 0
	for owner in world.nations.keys():
		for fleet in nation_fleets(world.nations[owner]):
			if int(fleet.get("role", 0)) != Planner.ORDER_TRADE:
				continue
			for ship in fleet["ships"]:
				guns += int(ship.get("guns", 0))
				ships += 1
	return guns / ships if ships > 0 else 0


static func _hulls_34(fleet: Dictionary) -> int:
	var count := 0
	for ship in fleet["ships"]:
		if str(ship.get("type", "")) in ["fluyt", "galleon"]:
			count += 1
	return count


## FUN_001042a0, a trade fleet in port, against the trade gun budget (+0x24):
## - the guns become type 0, a galleon's type 1
## - each ship's most: the full gun ports for an escort (not a fluyt or galleon) when the
##   fleet has more than one fluyt or galleon (FUN_00109010); for a galleon in a fleet
##   armed below the trade fleets' average (FUN_00103d30), that average held to
##   ports / 4 × 2 .. ports / 5 × 4; none on a brig; the full ports for a fluyt in a fleet
##   of at most two fluyts and galleons; else ports / 4 × 2. The least is
##   clamp(ports / 8 × 2, 0, most).
## - passes from a random ship while something was bought: on the first, over budget a
##   ship above its least sells 2; a ship above its most sells the excess; with money left
##   a ship under its least (its most after the first pass) buys 2
static func arm_trader(world: World, owner: String, fleet: Dictionary, _port: Dictionary) -> void:
	var nation: Dictionary = world.nations[owner]
	var money := _gun_money(world, owner, fleet, "trade_guns", [Planner.ORDER_TRADE])
	var big := _hulls_34(fleet)
	var average := trade_gun_average(world) & ~1
	var ships: Array = fleet["ships"]
	var own_guns := 0
	for ship in ships:
		own_guns += int(ship.get("guns", 0))
	var own_average := (own_guns / ships.size() if not ships.is_empty() else 0) & ~1
	var type_of := func(ship: Dictionary) -> int: return 1 if str(ship.get("type", "")) == "galleon" else 0
	money = _retype(nation, fleet, type_of, money)
	var passes := 0
	var bought := true
	while bought and (money > 0 or passes == 0):
		bought = false
		var start := world._roll(MAX_SHIPS)
		for step in MAX_SHIPS:
			var index := (start + step) % MAX_SHIPS
			if index >= ships.size():
				continue
			var ship: Dictionary = ships[index]
			var hull := str(ship.get("type", ""))
			var ports := Balance.gun_ports(hull, int(ship.get("sail", 0)))
			var most := (ports >> 2) * 2
			if hull not in ["fluyt", "galleon"] and big > 1:
				most = ports
			elif own_average < average and hull == "galleon":
				most = clampi(average, (ports >> 2) * 2, ports / 5 * 4)
			elif hull == "brig":
				most = 0
			elif hull == "fluyt" and big <= 2:
				most = ports
			var least := clampi((ports >> 3) * 2, 0, most)
			var guns := int(ship.get("guns", 0))
			var unit := Balance.fort_gun_price(int(ship.get("gun_type", 1)) - 1)
			if money < 0 and least < guns and passes == 0:
				if _trade_guns(nation, ship, -2):
					money += 2 * unit
			elif guns > most:
				_trade_guns(nation, ship, most - guns)
				money += (guns - most) * unit
			elif money > 0 and (most if passes > 0 else least) > guns:
				if guns == 0:
					ship["gun_type"] = type_of.call(ship) + 1
				if _trade_guns(nation, ship, 2):
					money -= 2 * Balance.fort_gun_price(int(ship["gun_type"]) - 1)
					bought = true
		passes += 1


## 1.3 0xd7570 (1.0 FUN_001048b0, read in 1.3 on 2026-12-18), a war fleet (orders 3..6) in port,
## against the war gun budget (+0x28) shared over the war fleets (FUN_00108f20):
## - the guns become type 0 on a brig or corvette, 1 on a frigate, 2 on a galleon, 3 on a
##   fluyt
## - passes from a random ship while money is left and something was bought: each ship under its
##   gun ports (0x14e00) buys up to 8 (0xeb4b0, _buy_guns), and the money loses 8 cannons whatever
##   it bought (0xd7984..0xd7995). The pass counter is raised before the ship loop (0xd77aa), so
##   the tests for a first pass (0xd77fd, 0xd78ac) never hold: no ship sells 4, and none stops at
##   half its ports. The remake had read 1.0's decompile that way, and had bought 8 at once, past
##   the ports and the hold.
static func arm_warship(world: World, owner: String, fleet: Dictionary, _port: Dictionary) -> void:
	var nation: Dictionary = world.nations[owner]
	var money := _gun_money(world, owner, fleet, "war_guns", Planner.WAR_ORDERS)
	var types := {"brig": 0, "corvette": 0, "frigate": 1, "galleon": 2, "fluyt": 3}
	var type_of := func(ship: Dictionary) -> int: return int(types.get(str(ship.get("type", "")), 0))
	money = _retype(nation, fleet, type_of, money)
	var ships: Array = fleet["ships"]
	var bought := true
	while money > 0 and bought:
		bought = false
		var start := world._roll(MAX_SHIPS)
		for step in MAX_SHIPS:
			var index := (start + step) % MAX_SHIPS
			if index >= ships.size():
				continue
			var ship: Dictionary = ships[index]
			var most := Balance.gun_ports(str(ship.get("type", "")), int(ship.get("sail", 0)))
			var guns := int(ship.get("guns", 0))
			if money > 0 and most > guns:
				if guns == 0:
					ship["gun_type"] = type_of.call(ship) + 1
				if _buy_guns(world, nation, ship, 8):
					money -= 8 * Balance.fort_gun_price(int(ship["gun_type"]) - 1)
					bought = true


## 1.3 0xeb4b0 (read 2026-12-18), a computer's cannons for one ship where the kontor sells them
## (+0x14f, taken as set): from the count asked down to 1, the first the gold pays for (0x1526b0 a
## cannon) that the ship takes. 0x147b0 refuses a count past its gun ports (0x14e00), holds the guns
## to 99, and undoes the purchase when the load passes the hold (0x14dc0 against 0x14f20).
static func _buy_guns(world: World, nation: Dictionary, ship: Dictionary, count: int) -> bool:
	var unit := Balance.fort_gun_price(int(ship.get("gun_type", 1)) - 1)
	var guns := int(ship.get("guns", 0))
	var most := mini(Balance.gun_ports(str(ship.get("type", "")), int(ship.get("sail", 0))), 99)
	var carried := 0
	for amount in (ship.get("cargo", {}) as Dictionary).values():
		carried += int(amount)
	var hold := world.ship_hold_tons(ship)
	for n in range(count, 0, -1):
		if int(nation.get("gold", 0)) < n * unit or guns + n > most:
			continue
		if Balance.fitting_tons(int(ship.get("crew", 0)), int(ship.get("provisions", 0)), guns + n, int(ship.get("gun_type", 1)), int(ship.get("shot", 0)), carried) > hold:
			continue
		return _trade_guns(nation, ship, n)
	return false


## FUN_00128840 buys and FUN_001289c0 sells cannons at the armory price.
static func _trade_guns(nation: Dictionary, ship: Dictionary, change: int) -> bool:
	var unit := Balance.fort_gun_price(int(ship.get("gun_type", 1)) - 1)
	if change > 0 and int(nation.get("gold", 0)) < change * unit:
		return false
	change = maxi(change, -int(ship.get("guns", 0)))
	nation["gold"] = int(nation.get("gold", 0)) - change * unit
	ship["guns"] = int(ship.get("guns", 0)) + change
	return true


## FUN_001102e0, FUN_00110490 and the buying port's choice double a port's score when it is the
## town's (+0x13a 5) or its owner is on the nation's peace list (+0x3042; 1.3 0x1216a7, 0x121924).
static func _doubled(world: World, owner: String, port: Dictionary) -> bool:
	var held := str(port.get("owner", ""))
	return held == "neutral" or Diplomacy.has(world, owner, "peace", held)


## A way's power as the choosers weigh it: pow (1.3 0xb693a) cut to a whole number by 0x938a0,
## which runs frndint under rounding control 11, toward zero (read 2026-12-18 at 0x12165e,
## 0x1218e1, 0x121e14, 0x1226bd, 0x122aa4 and 0x122f37). The remake had rounded.
static func chopped_power(base: int, power: float) -> int:
	return int(pow(float(base), power))


## 1.3 0xd6800 (1.0 FUN_00103b80, read 2026-12-20, #58): each ship of a fleet in port is fitted
## (fit_ship, 0xe9ed0) toward max(chop(TimeFact x 12) for orders 3..5, else x 18; 4) weeks, and the
## fleet is then shared out (0xdbd80, share_out). The human's ordered fleets come here through
## leave_berth with the gold in a stand-in nation.
static func fit_out(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> void:
	var nation: Dictionary = world.nations[owner]
	var order := int(fleet.get("role", 0))
	var weeks := maxi(Balance.timed(12 if order in [3, ORDER_PRIVATEER, ORDER_PIRACY] else 18), 4)
	for ship: Dictionary in (fleet["ships"] as Array).slice(0, SHIPS_PER_FLEET):
		fit_ship(world, owner, nation, port, ship, weeks, order)
	share_out(world, fleet)


## 1.3 0xe9ed0, a ship's fit for a nation (+0x3034 its human flag; the pirates are nation 4), read
## 2026-12-20 (#58). The human's own Ausruesten is Commands.AutoFit (order 0, which skips 3 and 5).
## 1. Shot to min(guns x 25, 999) (0xeb0f0). 2. Crew to the first target (0xeac00): guns x (men per
##    gun + 1) + least, held to 3 x least and then least + 30, up to the most; the pirates and orders
##    4 and 5 take the most. 3. Unless a human with no order: a computer sells the guns its crew
##    cannot serve, when it serves more than 4 (0x14810, 0xeb610); shot past the target goes back
##    (0xeb2b0); men past the second target, held to 2 x least and least + 20, are paid off unless the
##    ship takes the most (0xeae80); stores past clamp(free tons / 30 + 20, chop(TF x 20),
##    chop(TF x 40)) weeks go back (0xeaa30). 4. Stores to chop(TF x 20) weeks (0xea810).
##    5. Unless a human with no order, at most 100 rounds: while the weeks are under min(weeks, 50)
##    and the crew above 2 x least, 5 men are paid off, a computer sells the guns past those served
##    when it serves more than 2, and stores are bought toward the weeks. 6. Toward the first target
##    again 5 men at a time, while the hire works and the stores can be kept at chop(TF x 20) weeks.
static func fit_ship(world: World, owner: String, nation: Dictionary, port: Dictionary, ship: Dictionary, weeks: int, order: int) -> void:
	var human := owner == PLAYER
	var most_crew := owner == Planner.PIRATES or order in [ORDER_PRIVATEER, ORDER_PIRACY]
	var food_weeks := Balance.timed(STORE_WEEKS)
	var shot_target := mini(int(ship.get("guns", 0)) * 25, 999)
	if shot_target > int(ship.get("shot", 0)):
		_fit_buy_shot(world, nation, ship, shot_target - int(ship.get("shot", 0)))
	var target := _fit_crew_target(ship, most_crew, 3, 30)
	if int(ship.get("crew", 0)) < target:
		_fit_hire(world, nation, port, ship, target - int(ship.get("crew", 0)))
	var trims := not human or order != 0
	if trims:
		if not human:
			var served := _fit_served(ship)
			if served > 4 and int(ship.get("guns", 0)) > served:
				_fit_sell_guns(nation, ship, int(ship["guns"]) - served)
		shot_target = mini(int(ship.get("guns", 0)) * 25, 999)
		if int(ship.get("shot", 0)) > shot_target:
			_fit_sell_shot(nation, ship, int(ship["shot"]) - shot_target)
		if not most_crew:
			var second := _fit_crew_target(ship, false, 2, 20)
			if int(ship.get("crew", 0)) > second:
				_fit_dismiss(nation, port, ship, int(ship["crew"]) - second)
		var cap := clampi(world.free_tons({"ships": [ship]}) / Balance.LOAD_TONS + 20, food_weeks, Balance.timed(40))
		if _fit_weeks(ship) > cap:
			_fit_sell_food(nation, port, ship, _fit_weeks(ship) - cap)
	if _fit_weeks(ship) < food_weeks:
		_fit_buy_food(world, nation, port, ship, food_weeks - _fit_weeks(ship), human)
	if trims:
		var least := Balance.crew_floor(str(ship.get("type", "")))
		var want := mini(weeks, 50)
		for _round in 100:
			var now := _fit_weeks(ship)
			if now >= want or int(ship.get("crew", 0)) <= 2 * least:
				break
			_fit_dismiss(nation, port, ship, 5)
			if not human:
				var served := _fit_served(ship)
				if served > 2 and int(ship.get("guns", 0)) > served:
					_fit_sell_guns(nation, ship, int(ship["guns"]) - served)
			_fit_buy_food(world, nation, port, ship, want - now, human)
	var short := _fit_crew_target(ship, most_crew, 3, 30) - int(ship.get("crew", 0))
	while short > 0:
		if not _fit_hire(world, nation, port, ship, 5):
			break
		if _fit_weeks(ship) < food_weeks and not _fit_buy_food(world, nation, port, ship, food_weeks - _fit_weeks(ship), human):
			break
		short -= 5


## 0xe9f53..0xe9fbd and 0xea2b5: guns x (men per gun + 1) + least, held to low x least and then to
## least + plus, both up to the most (0x14e40); or the most.
static func _fit_crew_target(ship: Dictionary, most_crew: bool, low: int, plus: int) -> int:
	var hull := str(ship.get("type", ""))
	var most := Balance.crew_limit(hull, int(ship.get("sail", 0)))
	if most_crew:
		return most
	var least := Balance.crew_floor(hull)
	var want := int(ship.get("guns", 0)) * (Balance.gun_crew(int(ship.get("gun_type", 1))) + 1) + least
	return clampi(clampi(want, mini(low * least, most), most), mini(least + plus, most), most)


## 0x148c0: the weeks of stores, clamp(provisions / crew, 0, 99), 99 with no crew.
static func _fit_weeks(ship: Dictionary) -> int:
	var crew := int(ship.get("crew", 0))
	return 99 if crew <= 0 else clampi(int(ship.get("provisions", 0)) / crew, 0, 99)


## 0x14810: the guns the crew can serve, min(guns, (crew - least) / men per gun), at least 0.
static func _fit_served(ship: Dictionary) -> int:
	var spare := int(ship.get("crew", 0)) - Balance.crew_floor(str(ship.get("type", "")))
	return mini(int(ship.get("guns", 0)), maxi(0, spare / Balance.gun_crew(int(ship.get("gun_type", 1)))))


## 0x14dc0 for a fit: the ship's load with these changes stays within its hold.
static func _fit_holds(world: World, ship: Dictionary, crew: int, provisions: int, shot: int) -> bool:
	var goods := 0
	for amount in (ship.get("cargo", {}) as Dictionary).values():
		goods += int(amount)
	return Balance.fitting_tons(crew, provisions, int(ship.get("guns", 0)), int(ship.get("gun_type", 1)), shot, goods) <= world.ship_hold_tons(ship)


static func _fit_pay(nation: Dictionary, amount: int) -> void:
	nation["gold"] = clampi(int(nation.get("gold", 0)) - amount, -World.GOLD_HELD, World.GOLD_HELD)


## 0xeb0f0: from the amount down to 1, the first the gold pays (1 a shot) and the hold takes (0x14700,
## at most 999). The kontor's shot (+0x14e) is taken as sold.
static func _fit_buy_shot(world: World, nation: Dictionary, ship: Dictionary, amount: int) -> bool:
	for n in range(amount, 0, -1):
		var shot := int(ship.get("shot", 0)) + n
		if int(nation.get("gold", 0)) >= n * Balance.SHOT_PRICE and shot <= Balance.OUTFIT_MAX and _fit_holds(world, ship, int(ship.get("crew", 0)), int(ship.get("provisions", 0)), shot):
			ship["shot"] = shot
			_fit_pay(nation, n * Balance.SHOT_PRICE)
			return true
	return false


## 0xeac00: at most the port's sailors (+0x146), from the amount down to 1, the first the gold pays
## (25 a man) and the ship takes (0x14860: its most crew, 999 and the hold).
static func _fit_hire(world: World, nation: Dictionary, port: Dictionary, ship: Dictionary, amount: int) -> bool:
	var hull := str(ship.get("type", ""))
	var most := mini(Balance.crew_limit(hull, int(ship.get("sail", 0))), 999)
	for n in range(mini(amount, int(port.get("sailors", 0))), 0, -1):
		var crew := int(ship.get("crew", 0)) + n
		if int(nation.get("gold", 0)) >= n * Balance.SAILOR_PRICE and crew <= most and _fit_holds(world, ship, crew, int(ship.get("provisions", 0)), int(ship.get("shot", 0))):
			ship["crew"] = crew
			port["sailors"] = clampi(int(port.get("sailors", 0)) - n, 0, 10000000)
			_fit_pay(nation, n * Balance.SAILOR_PRICE)
			return true
	return false


## 0xea810: weeks x crew rations (crew 1 when none). For a computer the port's pool (+0x14a) is first
## raised to at least that; the amount, at most the pool, drops a crew-week at a time (then 1) while
## the gold (1 a ration) or the hold (0x14900, at most 65535) refuse. The pool loses what was bought.
static func _fit_buy_food(world: World, nation: Dictionary, port: Dictionary, ship: Dictionary, weeks: int, human: bool) -> bool:
	if weeks <= 0:
		return false
	var hands := maxi(1, int(ship.get("crew", 0)))
	var pool := int(port.get("provision_pool", 0))
	if not human:
		pool = maxi(pool, hands * weeks)
	var amount := clampi(hands * weeks, 0, pool)
	while amount > 0:
		var food := int(ship.get("provisions", 0)) + amount
		if int(nation.get("gold", 0)) >= amount * Balance.PROVISION_PRICE and food <= 0xffff and _fit_holds(world, ship, int(ship.get("crew", 0)), food, int(ship.get("shot", 0))):
			ship["provisions"] = food
			port["provision_pool"] = clampi(pool - amount, 0, 10000000)
			_fit_pay(nation, amount * Balance.PROVISION_PRICE)
			return true
		amount = amount - hands if amount > hands else amount - 1
	return false


## 0xeae80: at most the crew; each man is paid off at 25, back to the gold, and goes to the port's
## sailors (+0x146, at most 10,000,000).
static func _fit_dismiss(nation: Dictionary, port: Dictionary, ship: Dictionary, amount: int) -> void:
	var n := mini(amount, int(ship.get("crew", 0)))
	if n <= 0:
		return
	ship["crew"] = int(ship["crew"]) - n
	_fit_pay(nation, -n * Balance.SAILOR_PRICE)
	port["sailors"] = mini(int(port.get("sailors", 0)) + n, 10000000)


## 0xeb610: at most the guns, back at the full price by type (0x1526b0). The kontor's cannons
## (+0x14f) are taken as sold.
static func _fit_sell_guns(nation: Dictionary, ship: Dictionary, amount: int) -> void:
	var n := mini(amount, int(ship.get("guns", 0)))
	if n <= 0:
		return
	ship["guns"] = int(ship["guns"]) - n
	_fit_pay(nation, -n * Balance.gun_price(int(ship.get("gun_type", 1))))


## 0xeb2b0: at most the shot, 1 each back.
static func _fit_sell_shot(nation: Dictionary, ship: Dictionary, amount: int) -> void:
	var n := mini(amount, int(ship.get("shot", 0)))
	if n <= 0:
		return
	ship["shot"] = int(ship["shot"]) - n
	_fit_pay(nation, -n * Balance.SHOT_PRICE)


## 0xeaa30: weeks x crew rations (100 a week with no crew), at most the stores, 1 each back into the
## gold and the port's pool (+0x14a, at most 10,000,000).
static func _fit_sell_food(nation: Dictionary, port: Dictionary, ship: Dictionary, weeks: int) -> void:
	var crew := int(ship.get("crew", 0))
	var n := clampi(weeks * (crew if crew > 0 else 100), 0, int(ship.get("provisions", 0)))
	if n <= 0:
		return
	ship["provisions"] = int(ship["provisions"]) - n
	_fit_pay(nation, -n * Balance.PROVISION_PRICE)
	port["provision_pool"] = mini(int(port.get("provision_pool", 0)) + n, 10000000)


## The phases of FUN_000ab095 for one computer nation, on each of its steps (1.3 0x8f905): the
## lookout (FUN_000a8be0) and the week, then phase 0 and phase 1 of each fleet (_phases).
static func sail_step(world: World, owner: String) -> bool:
	var nation: Dictionary = world.nations.get(owner, {})
	world.stand_fleets(owner)
	var stepped := false
	for fleet in nation_fleets(nation).duplicate():
		if world.battle_waiting():
			return false
		# Out of the frame's time: the step goes on from this fleet next time (round_done). Each
		# call takes at least one fleet, so a spent budget still moves the round on.
		if stepped and world.step_out_of_time() and not world.round_done.has(str(fleet.get("id", ""))):
			return false
		if not world.in_step(nation_fleets(nation), fleet):
			continue
		if not world.fleet_takes_step(fleet) or world.waits_for_battle(fleet):
			continue
		stepped = true
		if not (fleet.get("ships", []) as Array).is_empty():
			lookout(world, nation, fleet)
			world.note_meetings(fleet)
			world.ship_step(fleet)
			if str(fleet.get("port_id", "")) == "":
				world._weather_step(fleet, false)
		# A fleet whose last ship was lost is gone (FUN_000d64e0 no longer finds it).
		if (fleet.get("ships", []) as Array).is_empty():
			nation_fleets(nation).erase(fleet)
			continue
		# 1.3 FUN_0008dca0 (from 0x8fe19, DL the berth before the move): a computer fleet that has
		# just berthed sets +0x24f to 0x10 and its nation runs the fleet manager (FUN_000da150) and
		# the site builder (FUN_000dae30) there, so a neutral port where it lies may get sites. Not
		# in 1.0.
		if _phases(world, owner, nation, fleet):
			manage(world, owner)
			ProductionAI.run(world, owner)
			# Then, for a fleet still there (0x15a50), the berth's cashing (0x8dde3).
			if fleet in nation_fleets(nation):
				cash_chests(world, nation, fleet)
	world.round_done.clear()
	world.step_roster.clear()
	return true


## One fleet's phases of a step (1.3 0x8fc15..0x8fe19). Phase 0: a fleet not waiting (+0x24e)
## runs its order's chooser (the dispatcher 0xe3910), under way too, then the care step (0xe1470,
## care_step). Phase 1: still not waiting (0x8fc7f), it moves (0x8e270 once a move, _move). So a
## fleet sails in the step its chooser sends it off. Every chooser does its head at every step
## (the merges, the hunt at sea, a mark it may no longer enter) and the rest only at rest and not
## inside a cell (+0x1cd = +0x1cc, +0x1d7 clear: _moving). Only the trader's stop (0xe22fb) and the
## patrol's wander (0xe3334) lay a course in a chooser; the others write their port to +0x254 (the
## mark) and the care step lays the course there. True when the fleet berthed in its move.
## The remake keeps +0x24e as stranded, cleared by the month (World._on_new_month, FUN_0012df10);
## waiting is the chooser's word that it set the byte in this call. The remake had held a fleet only
## while it lay in port, so a fleet that 1.3 holds at sea (the care step lying on its refuge, a war
## fleet on the point of its war port) sailed on.
static func _phases(world: World, owner: String, nation: Dictionary, fleet: Dictionary) -> bool:
	if bool(fleet.get("stranded", false)):
		return false
	fleet["waiting"] = false
	choose(world, owner, fleet)
	if not nation_fleets(nation).has(fleet) or (fleet.get("ships", []) as Array).is_empty() or world.waits_for_battle(fleet):
		return false
	if bool(fleet.get("waiting", false)):
		fleet["stranded"] = true
		return false
	care_step(world, owner, fleet, str(fleet.get("master", "")))
	if not nation_fleets(nation).has(fleet) or world.waits_for_battle(fleet) or bool(fleet.get("stranded", false)):
		return false
	return _move(world, owner, nation, fleet)


## The order dispatcher (1.3 0xe3910, 1.0 FUN_00012a20): 1 explore 0xe1890, 2 trade 0xe1aa0, 3 war
## 0xe2400, 4 and 5 privateer 0xe2b20, 6 patrol 0xe3160, every pirate fleet 0xe33c0.
static func choose(world: World, owner: String, fleet: Dictionary) -> void:
	if owner == Planner.PIRATES:
		pirate_turn(world, fleet)
		return
	match int(fleet.get("role", 0)):
		Planner.ORDER_EXPLORE:
			explore_turn(world, owner, fleet)
		Planner.ORDER_TRADE:
			trade_turn(world, owner, fleet)
		Planner.ORDER_WAR:
			war_turn(world, owner, fleet)
		ORDER_PRIVATEER, ORDER_PIRACY:
			privateer_turn(world, owner, fleet)
		ORDER_PATROL:
			patrol_turn(world, owner, fleet)


## The choosers' gate after their heads: under way (+0x1cd ≠ +0x1cc) or inside a cell (+0x1d7, the
## course's sub-step +0x47 set) the chooser ends.
static func _moving(world: World, fleet: Dictionary) -> bool:
	if (fleet.get("lane", []) as Array).size() >= 2:
		return true
	return inside_cell(world, fleet)


## +0x1d7 (the course's sub-step +0x47, 1.3 0x9a800's test): a fleet at rest at sea away from its
## cell's centre. The remake's fleets also lie on a port's own water spot, which counts as the
## port's point (World._on_point).
static func inside_cell(world: World, fleet: Dictionary) -> bool:
	if str(fleet.get("port_id", "")) != "" or (fleet.get("lane", []) as Array).size() >= 2:
		return false
	var at := world.fleet_position(fleet)
	if at == world._cell_center(world._sea_cell(at)):
		return false
	for port in world.ports:
		if at == Vector2(port.get("water", Vector2.ZERO)):
			return false
	return true


## 1.3 0x9a800 (1.0 FUN_0010c5c0): the port at the fleet's place, the berth, or at sea the port on its
## point; none inside a cell.
static func port_at_point(world: World, fleet: Dictionary) -> Dictionary:
	var berth := str(fleet.get("port_id", ""))
	if berth != "":
		return world.port_by_id(berth)
	if inside_cell(world, fleet) or (fleet.get("lane", []) as Array).size() >= 2:
		return {}
	var point := world.point_of(fleet)
	for port in world.ports:
		if world._on_point(port, point):
			return port
	return {}


## 1.3 0xe1470 (1.0 FUN_00010590), the care step, run after the order's chooser in phase 0 (0x8fc42)
## for a fleet with an order (+0x253; any pirate fleet) that is in use, not waiting (+0x24e) and at
## rest (+0x1cd = +0x1cc). Read whole on 2026-12-18:
## - Inside a cell (+0x1d7; 0xe1501..0xe157c) its course becomes one move back the way it came
##   ((+0x1d6 + 4) & 7 through 0x12490), to the cell's centre, and nothing more.
## - With no mark (+0x254 none; 0xe1581..0xe1592) it does nothing.
## - At sea on a port it may enter (0x9a800, 0x9aa50; 0xe15a1..0xe15de) it does nothing: the move
##   berths it (0x8e2dc..0x8e311).
## - On its mark, berthed (0x11e210) or at sea (0x11e1d0), it does nothing; at sea a mark it may not
##   enter is cleared (0xe183e..0xe1881).
## - When it can sail (0xd64f0 with 0, sails) and needs no care (0xd63f0), the course is laid to the
##   mark (0x999e0, 0xed6c0; 0xe161e..0xe1667), and where none can be laid the mark is cleared
##   (0xe187c).
## - Otherwise, at sea only (0xe166c): the nearest port it may enter (0x121220, the berth not
##   skipped), when the way there in weeks (0x9a290, _way_weeks) is within the stores (0x15530); lying
##   on it the fleet waits. Else the nearest port of all (0x1211d0): lying on its point (0x9a800, the
##   cell) the fleet attacks if it may (0xd6360, 0xb0b50, 0xe3ba0; once the battle is fought the
##   course and the mark are cleared, 0xe17c8..0xe17d9) and else waits; away from it the fleet sails
##   there. With neither the mark is cleared and the fleet waits (0xe1823). A refuge leaves the mark
##   as it was.
## The remake had run it before the choosers, without a mark, with fill / speed for the way, and took
## a fleet within LOOKOUT_RANGE of the nearest port as lying off it: a fleet short of stores one cell
## from its own port waited there and starved (seed 3's Portugal, month 42).
static func care_step(world: World, owner: String, fleet: Dictionary, master := "") -> void:
	if (fleet.get("ships", []) as Array).is_empty() or bool(fleet.get("stranded", false)):
		return
	if owner != Planner.PIRATES and int(fleet.get("role", 0)) == 0:
		return
	if (fleet.get("lane", []) as Array).size() >= 2:
		return
	var at_sea := str(fleet.get("port_id", "")) == ""
	if at_sea and inside_cell(world, fleet):
		var at := world.fleet_position(fleet)
		fleet["lane"] = [at, world._cell_center(world._sea_cell(at))]
		fleet["dest_id"] = ""
		fleet["wind"] = 1.0
		fleet["segment"] = 0
		fleet["segment_progress"] = 0.0
		return
	var mark := world.port_by_id(marked_id(fleet))
	if mark.is_empty():
		return
	var nation := world.record(owner)
	var here := port_at_point(world, fleet)
	if at_sea and not here.is_empty() and may_enter(here, owner, nation, master):
		return
	if not here.is_empty() and here == mark:
		if at_sea:
			set_mark(fleet, "")
		return
	if sails(world, fleet) and not world.fleet_needs_care(fleet):
		if not set_course(world, fleet, mark):
			set_mark(fleet, "")
		return
	if not at_sea:
		return
	var fill := reach(world, fleet)
	var open := nearest_open(world, owner, fleet, fill, false, master)
	if not open.is_empty():
		if open == here:
			fleet["stranded"] = true
			return
		if _way_weeks(world, fleet, int(fill.get(str(open["id"]), 600))) <= stores_weeks(fleet) and set_course(world, fleet, open):
			return
	var near := {}
	var best := 600
	for port in world.ports:
		var steps := int(fill.get(str(port["id"]), 600))
		if steps < best:
			best = steps
			near = port
	if not near.is_empty():
		if near == here:
			if switch_lets(world, owner, fleet) and may_attack_port(world, owner, fleet, near):
				if siege(world, owner, fleet, near) != null:
					_stop_here(world, fleet)
				return
			fleet["stranded"] = true
			return
		if set_course(world, fleet, near):
			return
	set_mark(fleet, "")
	fleet["stranded"] = true


## 1.3 0xd64f0 (1.0 FUN_00103980, read whole in 1.3 on 2026-12-18), whether a fleet may sail, by its
## order (+0x253). The weeks wanted are max(chop(TimeFact x 12) for the war orders 3..5, x 18 for the
## rest, 4), x 3 / 4 unless full is set (0xd6505..0xd656e), against the fleet's stores over its men
## (0x15530). Then every ship in use: with full or a fighting order (3..6) at least twice its least
## crew (0x14e90), else at least half as much again (0x844f0 is x 3, then >> 1; 0xd65f0..0xd6605);
## with full every gun served (0x14810), with a fighting order two thirds of them
## (0xd6653..0xd6670); and with either, as much shot (+7) as guns (0xd667c..0xd66b1). The choosers'
## waits and the care step pass 0, the patrol's wait in port 1. The remake had three tests of its own:
## the peaceful orders with half the least crew, the war orders with every gun served and no shot
## test, the patrol with 3 / 4 of the weeks and no guns, and all of them with each ship's own stores.
static func sails(world: World, fleet: Dictionary, full := false) -> bool:
	var role := int(fleet.get("role", 0))
	if role == 0 and str(fleet.get("owner", "")) == Planner.PIRATES:
		role = ORDER_PIRACY
	var fighting := role >= Planner.ORDER_WAR and role <= ORDER_PATROL
	var weeks := maxi(int((12.0 if role >= Planner.ORDER_WAR and role <= ORDER_PIRACY else 18.0) * Balance.time_fact), 4)
	if not full:
		weeks = weeks * 3 >> 2
	if stores_weeks(fleet) < weeks:
		return false
	for ship in fleet.get("ships", []):
		var least := Balance.crew_floor(str(ship.get("type", "")))
		var crew := int(ship.get("crew", 0))
		if full or fighting:
			if crew < least * 2:
				return false
		elif crew < least * 3 >> 1:
			return false
		var guns := int(ship.get("guns", 0))
		if full:
			if servable_guns(ship) < guns:
				return false
		elif fighting and servable_guns(ship) < guns * 2 / 3:
			return false
		if (full or fighting) and int(ship.get("shot", 0)) < guns:
			return false
	return true


## Phase 1 (1.3 0x8fcb0), the move: 0x8e270 once for each of the step's moves (0x15be0). Under way
## the fleet moves; the move after its course ends, or the first one of a fleet at rest, berths it
## when it lies on a port it may enter (0x8e2dc..0x8e311). A course that ends on the step's last move
## leaves the fleet lying on the port's point until the next step, whose phase 0 looks at the port
## from the sea first (the war chooser's attack 0xe28b9, the pirates' 0xe37db). The remake had
## berthed at the course's end at once and kept a war fleet out of the port it came to attack.
## True when the fleet berthed.
static func _move(world: World, owner: String, nation: Dictionary, fleet: Dictionary) -> bool:
	if str(fleet.get("port_id", "")) != "":
		return false
	if (fleet.get("lane", []) as Array).size() >= 2:
		var left := world.sail_moves(fleet, owner)
		if left < 0:
			return false
		arrive(world, nation, fleet)
		if left == 0:
			return false
	else:
		# A course laid and taken back before the move leaves no berth to leave.
		fleet.erase("leaving")
	return berth_here(world, owner, nation, fleet, str(fleet.get("master", "")))


## 1.3 0x8dde3..0x8debb for a computer's fleet that has just berthed: the arrival 0x8dca0 runs for
## every nation (0x8fe19), and a fleet under an order (+0x253) cashes every ship's chests, count x
## 10000 to the stepping nation's gold ([0x1a6c08] +0x303a, held to 0..99999999 by 0x843e0). Its
## booking (0x17f70) has no place in the remake's computers, which keep no books. Chests reach a
## computer on a fleet whose human left with no order running (Seats.to_computer), which then gets an
## order (give_orders). Returns the gold (issue #55).
static func cash_chests(world: World, nation: Dictionary, fleet: Dictionary) -> int:
	if int(fleet.get("role", 0)) <= 0:
		return 0
	var worth := world.take_chests(fleet)
	if worth > 0:
		nation["gold"] = clampi(int(nation.get("gold", 0)) + worth, 0, World.GOLD_HELD)
	return worth


## 1.3 0x8e2dc..0x8e311: a fleet at rest at sea on a port it may enter (0x9aa50) is berthed
## (+0x24c = 1). True when it berthed.
static func berth_here(world: World, owner: String, nation: Dictionary, fleet: Dictionary, master := "") -> bool:
	if str(fleet.get("port_id", "")) != "":
		return false
	var port := port_at_point(world, fleet)
	if port.is_empty() or not may_enter(port, owner, nation, master):
		return false
	fleet["port_id"] = str(port["id"])
	var known: Array = nation.get("known", [])
	if str(port["id"]) not in known:
		known.append(str(port["id"]))
	return true


## FUN_000a8be0 for a fleet not in port: every harbor the nation does not know comes into
## sight when the larger of |dx| and |dy| to it is LOOKOUT_RANGE or less (FUN_000d2460).
static func lookout(world: World, nation: Dictionary, fleet: Dictionary) -> void:
	var known: Array = nation.get("known", [])
	var berth := str(fleet.get("port_id", ""))
	if berth != "":
		if berth not in known:
			known.append(berth)
		return
	var at := world.fleet_position(fleet)
	for port in world.ports:
		var spot: Vector2 = port["map"]
		if maxf(absf(at.x - spot.x), absf(at.y - spot.y)) <= World.LOOKOUT_RANGE and str(port["id"]) not in known:
			known.append(str(port["id"]))


## The end of the course: the fleet lies at the lane's end, at sea, with no course. The move after
## berths it (_move, berth_here).
static func arrive(_world: World, _nation: Dictionary, fleet: Dictionary) -> void:
	var points: Array = fleet.get("lane", [])
	if not points.is_empty():
		fleet["anchor"] = points[points.size() - 1]
	fleet["port_id"] = ""
	fleet["dest_id"] = ""
	fleet["lane"] = []
	fleet["segment"] = 0
	fleet["segment_progress"] = 0.0


## FUN_0010c9a0 (1.3 0x9aa10, 0x9a9e0, 0x9a970): a known port that is the nation's own, open
## (+0x151 clear), or allied. The pirates need not know it. A pirate fleet goes into its master's
## ports (fleet +0x256, a hired captain), closed or not; else only into its own, or a neutral one
## that is not closed. So no pirate enters a nation's port but its master's.
## Either way a harbor where five of the nation's fleets lie is full to it (1.3 0x9aa75 → 0x9aa90,
## 1.0 FUN_0010cb30, read 2026-12-18; the remake had kept that rule for the player's arrivals only).
static func may_enter(port: Dictionary, owner: String, nation: Dictionary, master := "") -> bool:
	if not _may_enter_port(port, owner, nation, master):
		return false
	return _lying_at(nation, str(port["id"])) < HARBOR_FLEETS


static func _may_enter_port(port: Dictionary, owner: String, nation: Dictionary, master: String) -> bool:
	if owner == Planner.PIRATES:
		var held_by := str(port.get("owner", ""))
		if held_by == owner or (master != "" and held_by == master):
			return true
		return held_by == "neutral" and not bool(port.get("closed", false))
	if str(port["id"]) not in (nation.get("known", []) as Array):
		return false
	if str(port.get("owner", "")) == owner:
		return true
	# FUN_0010c9a0: an allied (cooperation) port takes the fleet even when closed.
	var partners: Array = (nation.get("treaties", {}) as Dictionary).get("coop", [])
	return not bool(port.get("closed", false)) or str(port.get("owner", "")) in partners


## 1.3 0x9aa90: the nation's fleets lying in the harbor (+0x24c, at the port's point).
static func _lying_at(nation: Dictionary, port_id: String) -> int:
	var count := 0
	for fleet in nation_fleets(nation):
		if str(fleet.get("port_id", "")) == port_id and not (fleet.get("ships", []) as Array).is_empty():
			count += 1
	return count


## FUN_000109c0 (1.3 0xe1890, read whole 2026-12-18), the explore chooser. Under way or inside a
## cell it does nothing. Berthed at its mark (0x11e210) the mark is cleared. In port it sells its
## goods (0x11e860, 0x120840), is trimmed (0xd7d40), re-armed (0xd7ce0) and fitted out (0xd6790), and
## waits while it cannot sail (0xd64f0 with 0) or is not whole (0xd66d0). With a mark it does nothing
## more. Else the mark becomes the nearest unknown port (0x121510: 0x121340, else the stepping stone
## 0x121410), else, with none, the nearest port it may enter with the berth not skipped (0x121220):
## at sea the mark, in port a human's fleet waits and a computer's turns to trade (0x15d30) with no
## course and no mark. With no port at all a human's fleet waits and a computer's is broken up
## (0xd92a0, 0x15060). The course is the care step's.
static func explore_turn(world: World, owner: String, fleet: Dictionary) -> void:
	if _moving(world, fleet):
		return
	var nation: Dictionary = world.nations[owner]
	var here := world.port_by_id(str(fleet.get("port_id", "")))
	if not here.is_empty() and marked_id(fleet) == str(here["id"]):
		set_mark(fleet, "")
	if not here.is_empty():
		if world.cargo_used(fleet) > 0:
			dump_all(world, owner, fleet, here)
		_trim_explorer(world, owner, fleet, here)
		if (fleet["ships"] as Array).is_empty():
			nation_fleets(nation).erase(fleet)
			return
		rearm(world, owner, fleet, here)
		fit_out(world, owner, fleet, here)
		fleet["waiting"] = not sails(world, fleet) or not war_ready(fleet)
		if bool(fleet["waiting"]):
			return
	if marked_id(fleet) != "":
		return
	var fill := reach(world, fleet)
	var target := nearest_unknown(world, owner, fleet, fill)
	if target.is_empty():
		target = stepping_stone(world, owner, fill)
	if not target.is_empty():
		set_mark(fleet, str(target["id"]))
		return
	var refuge := nearest_open(world, owner, fleet, fill, false)
	if refuge.is_empty():
		if bool(nation.get("human", false)):
			fleet["waiting"] = true
		else:
			_break_up(world, nation, fleet)
		return
	if here.is_empty():
		set_mark(fleet, str(refuge["id"]))
		return
	if bool(nation.get("human", false)):
		fleet["waiting"] = true
		return
	_set_order(fleet, Planner.ORDER_TRADE)
	_stop_here(world, fleet)


## FUN_00104fd0, an exploring fleet in port: with more than one ship the first (FUN_000d6740) is
## sold back to the yard (FUN_00126f30); then a first ship that is not a brig is sold and a
## finished brig bought (FUN_00126d60) when the yard has one (FUN_00126c00). Short of gold for
## the brig, the fleet is left empty, as the original sells before it buys.
static func _trim_explorer(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> void:
	var nation: Dictionary = world.nations[owner]
	if bool(nation.get("human", false)):
		return
	var ships: Array = fleet["ships"]
	if ships.size() > 1:
		sell_ship(world, nation, fleet, 0, port)
	if ships.is_empty() or str(ships[0].get("type", "")) == "brig" or not hull_for_sale(port, owner, "brig", world):
		return
	sell_ship(world, nation, fleet, 0, port)
	var price := world.hull_price("brig", str(port["id"]))
	if int(nation.get("gold", 0)) < price:
		return
	nation["gold"] = int(nation.get("gold", 0)) - price
	world.clear_hull(str(port["id"]), "brig")
	ships.append(new_ship(world, "brig", owner))


## FUN_0010e6d0 for every port: from a berth the port table (FUN_000d3220), at sea one
## flood fill from the fleet's cell.
static func reach(world: World, fleet: Dictionary) -> Dictionary:
	var berth := str(fleet.get("port_id", ""))
	if berth != "" and world._port_steps.has(berth):
		return world._port_steps[berth]
	var cell := world._sea_cell(world.fleet_position(fleet))
	if fleet.get("reach_cell", null) == cell:
		return fleet["reach"]
	var fill := world.sea_fill(cell)
	var out := {}
	for port in world.ports:
		out[str(port["id"])] = world.fill_steps(fill, port)
	fleet["reach_cell"] = cell
	fleet["reach"] = out
	return out


## FUN_00110100: of the ports the nation does not know and no other fleet of the same order
## is bound for (FUN_00108ce0), the one whose distance d > 0 plus random(60) is lowest,
## starting from 600.
static func nearest_unknown(world: World, owner: String, fleet: Dictionary, fill: Dictionary) -> Dictionary:
	var nation: Dictionary = world.nations[owner]
	var known: Array = nation.get("known", [])
	var best := 600
	var pick: Dictionary = {}
	for port in world.ports:
		var port_id := str(port["id"])
		if port_id in known or _bound_for(nation, fleet, port_id):
			continue
		var steps := int(fill.get(str(port["id"]), 600))
		if steps <= 0:
			continue
		var score := steps + world._roll(60)
		if score < best:
			best = score
			pick = port
	return pick


static func _bound_for(nation: Dictionary, fleet: Dictionary, port_id: String) -> bool:
	for other in nation_fleets(nation):
		if other != fleet and int(other.get("role", 0)) == int(fleet.get("role", 0)) and marked_id(other) == port_id:
			return true
	return false


## FUN_001101d0: with an unknown port left, the first port the nation may enter that is
## under 600 from the fleet and under 600 from the first unknown port.
static func stepping_stone(world: World, owner: String, fill: Dictionary) -> Dictionary:
	var nation: Dictionary = world.nations[owner]
	var known: Array = nation.get("known", [])
	var unknown: Dictionary = {}
	for port in world.ports:
		if str(port["id"]) not in known:
			unknown = port
			break
	if unknown.is_empty():
		return {}
	for port in world.ports:
		if not may_enter(port, owner, nation):
			continue
		if int(fill.get(str(port["id"]), 600)) < 600 and world.sea_distance(str(port["id"]), str(unknown["id"])) < 600:
			return port
	return {}


## FUN_0010fff0: the nearest port the nation may enter other than the one the fleet is in.
static func nearest_open(world: World, owner: String, fleet: Dictionary, fill: Dictionary, skip_berth := true, master := "") -> Dictionary:
	var nation := world.record(owner)
	var best := 600
	var pick: Dictionary = {}
	for port in world.ports:
		if (skip_berth and str(port["id"]) == str(fleet.get("port_id", ""))) or not may_enter(port, owner, nation, master):
			continue
		var steps := int(fill.get(str(port["id"]), 600))
		if steps < best:
			best = steps
			pick = port
	return pick


## The fleet leaves for the port along the fill's route (+0x254, FUN_0010f890).
static func set_course(world: World, fleet: Dictionary, port: Dictionary) -> bool:
	var points := world.sea_route(world.fleet_position(fleet), port)
	if points.size() < 2:
		return false
	mark_leaving(fleet)
	fleet["dest_id"] = str(port["id"])
	fleet["lane"] = points
	fleet["wind"] = 1.0
	fleet["segment"] = 0
	fleet["segment_progress"] = 0.0
	fleet["port_id"] = ""
	return true


## A berthed fleet given a course (1.3 0x8e31f..0x8e356): the next call of the move 0x8e270 takes it
## out of the berth and makes no step; the step comes on the call after. The remake clears the berth
## when the course is laid and keeps the berth left here (leave_berth).
static func mark_leaving(fleet: Dictionary) -> void:
	var berth := str(fleet.get("port_id", ""))
	if berth != "":
		fleet["leaving"] = berth


## 1.3 0x8e31f..0x8e356, the call of the move that leaves the berth: the fleet is fitted out
## (0xd6790: a fleet under an order, or any of the pirates', berthed in a port; the chooser's own
## fit-out comes before a course it lays, so this one matters for a course laid by hand), the berth
## +0x24c is cleared, and the call returns 1 with no step, so the human's chooser after the move runs
## (0x8fd24) and kind 4 [Hafenverlassen] follows (0x8fd17). Before it the calm pace 0x9a450 must not be
## 0 (the remake's World.apply_orders keeps a fleet with no speed in port). True when this call left.
static func leave_berth(world: World, owner: String, fleet: Dictionary) -> bool:
	if not fleet.has("leaving"):
		return false
	var berth := world.port_by_id(str(fleet["leaving"]))
	fleet.erase("leaving")
	if str(fleet.get("port_id", "")) != "" or (fleet.get("lane", []) as Array).size() < 2:
		return false
	var order := int(fleet.get("task", 0)) if owner == PLAYER else int(fleet.get("role", 0))
	if not berth.is_empty() and (order > 0 or owner == Planner.PIRATES):
		if owner != PLAYER:
			if world.nations.has(owner):
				fit_out(world, owner, fleet, berth)
		else:
			var proxy := {"gold": world.gold}
			world.nations[PLAYER] = proxy
			fleet["role"] = order
			fit_out(world, owner, fleet, berth)
			world.nations.erase(PLAYER)
			# The fit sells as well as buys (0xe9ed0 step 3 for a human under an order, #58).
			if int(proxy["gold"]) != world.gold:
				world.pay("orders", world.gold - int(proxy["gold"]))
	return true


## The fleet's byte +0x254, the port it is bound to ("" for none). The choosers write it and the care
## step (0xe1470) lays the course there, so it is apart from the course's end (+0x1cc, dest_id) and
## outlives it: a refuge on the way, the weekly warning (0x8e6f8..0x8e714) and the end of the course
## leave it as it is. A trade fleet keeps it as sell_id (its own course goes to the stop, 0xe22fb),
## every other fleet, the pirates' too, as mark_id. The remake had used the course's end for every
## order but trade.
static func marked_id(fleet: Dictionary) -> String:
	return str(fleet.get(_mark_key(fleet), ""))


static func set_mark(fleet: Dictionary, port_id: String) -> void:
	fleet[_mark_key(fleet)] = port_id


static func _mark_key(fleet: Dictionary) -> String:
	return "sell_id" if int(fleet.get("role", 0)) == Planner.ORDER_TRADE else "mark_id"


## 0x15d30: the fleet's order (+0x253). The callers clear the course and the mark after it.
static func _set_order(fleet: Dictionary, order: int) -> void:
	fleet["role"] = order
	fleet.erase("sell_id")
	fleet.erase("mark_id")


## FUN_00010bd0 (1.3 0xe1aa0), the trade chooser. It runs at every step of the nation's round for
## a fleet not waiting, under way too (sail_step, 1.3 0x8fc1d..0x8fc32). The merging at its head
## (FUN_00116c30, FUN_00116f60, FUN_00117190) is pair_trade; the ship service FUN_001050e0 is
## trade_service, and its yard stop FUN_00110b60 is yard_stop.
## - A sell port it may no longer enter is cleared, and the course with it (0xe1d73..0xe1dd9). Under
##   way or inside a cell (+0x1d7) the chooser ends there (0xe1ddd..0xe1e07), and at sea with a sell
##   port too (0xe1ed8): the care step that follows (FUN_00010590, 0xe1470, care_step) lays the
##   course to it.
## - In port: it sells (FUN_00106330), is fitted out, and waits while it cannot sail.
## - The route (FUN_00110cf0) gives a port to sell at and the next stop. With neither and
##   cargo aboard it sells everything here (FUN_00115db0); with neither in port it buys
##   both products here, the dearer first (FUN_00105e00). A human's fleet with no stop then takes
##   this port's first product with a market, buys it (FUN_00105ec0) and makes that market both
##   (0xe20b5..0xe211f).
## - With a route, in port it sells what pays better here than at the destination, buys
##   here for the sell port and for the next stop (FUN_00106230), and with an empty hold
##   tries the best market for each of this port's products (FUN_00110490,
##   FUN_00105ec0). +0x254 is the sell port, or the next stop without one; the course goes to the stop.
## - With no route it makes for the nearest own port (FUN_00110080), else the nearest port
##   it may enter (FUN_0010fff0), written as its sell port (0xe23ee); at that port it waits, and is
##   broken up when the nation has 20 fleets, as a computer's is with nowhere to go. A human's
##   waits there instead.
static func trade_turn(world: World, owner: String, fleet: Dictionary) -> void:
	var nation: Dictionary = world.nations[owner]
	if world.grudge_total(owner) > 0 and pair_trade(world, owner, fleet):
		return
	if not fleet.has("sell_id"):
		fleet["sell_id"] = ""
	var dest := world.port_by_id(str(fleet["sell_id"]))
	if not dest.is_empty() and not may_enter(dest, owner, nation):
		_stop_here(world, fleet)
	# 0xe1ddd..0xe1e07: under way (the course's place +0x1cd short of its end +0x1cc) or inside a cell
	# it ends here.
	if _moving(world, fleet):
		return
	var here := world.port_by_id(str(fleet.get("port_id", "")))
	if here.is_empty() and str(fleet["sell_id"]) != "":
		return
	if not here.is_empty():
		sell_here(world, owner, fleet, here)
		# Step 1: a fleet at its destination (+0x254) clears it, after the sale that treats it as none.
		if str(fleet["sell_id"]) == str(here["id"]):
			fleet["sell_id"] = ""
		trade_service(world, owner, fleet, here)
		rearm(world, owner, fleet, here)
		fit_out(world, owner, fleet, here)
		# 1.3 0xe1ea0..0xe1ec8: it waits until it can sail (0xd64f0) and is whole (0xd66d0).
		fleet["waiting"] = not sails(world, fleet) or not war_ready(fleet)
		if bool(fleet["waiting"]):
			return
	var route := trade_route(world, owner, fleet, here)
	var sell: Dictionary = route[0]
	var next: Dictionary = route[1]
	if not here.is_empty() and (next.is_empty() or next == here) and world.cargo_used(fleet) > 0:
		dump_all(world, owner, fleet, here)
		route = trade_route(world, owner, fleet, here)
		sell = route[0]
		next = route[1]
	if not here.is_empty() and (next.is_empty() or next == here):
		buy_products(world, owner, fleet, here)
		route = trade_route(world, owner, fleet, here)
		sell = route[0]
		next = route[1]
	# 0xe20b5..0xe211f: a human's fleet (nation +0x3034) with no stop takes this port's first product
	# with a market (FUN_00110490, slot 0, then 1), buys it (0xd8c90) and makes the market both its
	# sell port and its stop. The remake had sent it to the nearest own port.
	if next.is_empty() and not here.is_empty() and bool(nation.get("human", false)):
		for slot in 2:
			var market := best_market(world, owner, here, slot)
			if market.is_empty():
				continue
			fallback_buy(world, owner, fleet, here, slot)
			sell = market
			next = market
			break
	if next.is_empty():
		_trade_refuge(world, owner, fleet, here)
		return
	var loaded := false
	if not here.is_empty():
		sell_here(world, owner, fleet, here)
		if not sell.is_empty() and sell != here and sell != next:
			loaded = buy_for(world, owner, fleet, here, sell) or loaded
		if next != here:
			loaded = buy_for(world, owner, fleet, here, next) or loaded
		# 0xe21f6..0xe22a6: with the hold still empty, this port's first product with a market is
		# bought (0xd8c90, fallback_buy: own stock, the town, then nations 0..3) and for its market
		# (0xd9060); loaded, the market is both the sell port and the stop, else both stay as they
		# were. Neither purchase counts towards the wait at 0xe2308.
		if world.cargo_used(fleet) == 0:
			for slot in 2:
				var market := best_market(world, owner, here, slot)
				if market.is_empty():
					continue
				fallback_buy(world, owner, fleet, here, slot)
				buy_for(world, owner, fleet, here, market)
				if world.cargo_used(fleet) > 0:
					sell = market
					next = market
				break
	# 0x113e9: +0x254 is the sell port, else the stop. 0x1141d..0x1143a: the course goes to the
	# stop (FUN_0010b0d0 is handed the stop's record), so a yard stop or a buying port on the way
	# is visited, and an empty fleet whose market is this port sails to buy and comes back. With
	# the stop here and nothing loaded it waits (+0x24e, `0x11452`).
	fleet["sell_id"] = str(sell["id"]) if not sell.is_empty() else str(next["id"])
	if not here.is_empty() and next == here:
		fleet["waiting"] = not loaded
		return
	set_course(world, fleet, next)


static func _trade_refuge(world: World, owner: String, fleet: Dictionary, here: Dictionary) -> void:
	var nation: Dictionary = world.nations[owner]
	var fill := reach(world, fleet)
	# 0x11462: only a human's fleet passes its berth as the port to skip (EBX); a computer's
	# passes none, so its own berth counts and it waits there rather than breaking up.
	var skip := owner == PLAYER
	var refuge := nearest_own(world, owner, fleet, fill, skip)
	if refuge.is_empty():
		refuge = nearest_open(world, owner, fleet, fill, skip)
	# 0x1150f: with nowhere to go a human's fleet (nation +0x3034) waits (+0x24e) and keeps its
	# order; only a computer's is broken up (FUN_00106480, FUN_000d51d0).
	if refuge.is_empty():
		if bool(nation.get("human", false)):
			fleet["waiting"] = true
		else:
			_break_up(world, nation, fleet)
		return
	# 0xe2387..0xe23b9: already there a human's fleet waits; a computer's waits too, unless the
	# nation has 20 fleets, when it is broken up.
	if not here.is_empty() and refuge == here:
		if not bool(nation.get("human", false)) and nation_fleets(nation).size() >= MAX_FLEETS:
			_break_up(world, nation, fleet)
		else:
			fleet["waiting"] = true
		return
	# 0xe23ee: the refuge is written as the fleet's +0x254, its sell port, and the care step
	# (FUN_00010590) lays the course there in the same step. The remake had laid the course and kept
	# the old sell port.
	fleet["sell_id"] = str(refuge["id"])


## FUN_00110080: the nearest own port other than the berth.
static func nearest_own(world: World, owner: String, fleet: Dictionary, fill: Dictionary, skip_berth := true) -> Dictionary:
	var best := 600
	var pick: Dictionary = {}
	for port in world.ports:
		if (skip_berth and str(port["id"]) == str(fleet.get("port_id", ""))) or str(port.get("owner", "")) != owner:
			continue
		var steps := int(fill.get(str(port["id"]), 600))
		if steps < best:
			best = steps
			pick = port
	return pick


## FUN_00110cf0 (1.3 0x1220a0): [the port to sell at, the next stop]. With cargo the sell port is
## the destination while the cargo sells there (FUN_00109340), else the best market for it
## (FUN_001102e0); a yard stop on the way comes first (FUN_00110b60). The best buying port
## (FUN_00110700) is then weighed with the sell port as every product's market (0x122173 hands it the
## sell port, 0x121eb4), and where the cargo sells nowhere the buying port's market becomes the sell
## port (0x121ecb). The buying port is the next stop when it lies on the way: no farther from the
## sell port than here, and the two legs at most 5/4 of the direct one; else the stop is the sell
## port (0x12222b). Empty, the next stop is the best buying port, or its market when that is here.
## The remake had weighed each product's own market with cargo aboard, and left a fleet whose
## cargo sold nowhere without a sell port, so it dumped the cargo.
static func trade_route(world: World, owner: String, fleet: Dictionary, here: Dictionary) -> Array:
	var fill := reach(world, fleet)
	if world.cargo_used(fleet) > 0:
		var sell: Dictionary = {}
		var dest := world.port_by_id(marked_id(fleet))
		if not dest.is_empty() and _cargo_sells(world, owner, fleet, dest):
			sell = dest
		else:
			sell = best_cargo_market(world, owner, fleet, fill)
		var yard := yard_stop(world, owner, fleet, here, sell, fill)
		if not yard.is_empty():
			return [sell, yard]
		var pick := best_buy_port(world, owner, fleet, fill, sell)
		var buy: Dictionary = pick[0]
		if sell.is_empty():
			sell = pick[1]
		if not buy.is_empty() and not sell.is_empty() and not here.is_empty() and buy != here and here != sell and buy != sell:
			var direct := world.sea_distance(str(here["id"]), str(sell["id"]))
			var after := world.sea_distance(str(buy["id"]), str(sell["id"]))
			var before := world.sea_distance(str(here["id"]), str(buy["id"]))
			if after <= direct and (before + after) * 4 <= direct * 5:
				return [sell, buy]
		return [sell, sell]
	var found := best_buy_port(world, owner, fleet, fill)
	var buy_at: Dictionary = found[0]
	var sell_at: Dictionary = found[1]
	if not buy_at.is_empty() and buy_at != here:
		return [sell_at, buy_at]
	return [sell_at, sell_at]


## FUN_00110b60, a computer trade fleet's yard stop on the way to its sell port: of the ports with
## a yard (+0x150), neutral or its own, other than here and the sell port, that it may enter
## (FUN_0010c9a0), the one nearest the sell port (FUN_0010e6d0 yard to sell, under 600) that lies
## under 600 from here (FUN_000d3260), whose two legs, here to yard and yard to sell, are at most
## 5/4 of here to sell, and where the ship service would buy (FUN_001050e0 in test).
static func yard_stop(world: World, owner: String, fleet: Dictionary, here: Dictionary, sell: Dictionary, _fill: Dictionary) -> Dictionary:
	var nation: Dictionary = world.nations.get(owner, {})
	if owner == PLAYER or bool(nation.get("human", false)) or here.is_empty() or sell.is_empty() or here == sell:
		return {}
	var direct := world.sea_distance(str(here["id"]), str(sell["id"]))
	var best := 600
	var pick: Dictionary = {}
	for port in world.ports:
		if port == here or port == sell or not bool(port.get("has_shipyard", false)):
			continue
		var held := str(port.get("owner", ""))
		if held != "neutral" and held != owner:
			continue
		if not may_enter(port, owner, nation):
			continue
		var onward := world.sea_distance(str(port["id"]), str(sell["id"]))
		if onward >= best:
			continue
		var before := world.sea_distance(str(here["id"]), str(port["id"]))
		if before >= 600 or (before + onward) * 4 > direct * 5:
			continue
		if trade_service(world, owner, fleet, port, true):
			best = onward
			pick = port
	return pick


## FUN_00109340: some of the cargo fetches a price at the port.
static func _cargo_sells(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> bool:
	for ship in fleet["ships"]:
		for good_id in (ship.get("cargo", {}) as Dictionary).keys():
			if world.unit_sell_price(port, str(good_id), owner) > 0:
				return true
	return false


## FUN_001102e0: of the ports it may enter under 600 away, the best for the cargo: its
## value there × 1024 / chop(distance ^ 1.1), doubled in a neutral or allied port (1.3 0x121540;
## the power is chopped by 0x938a0 at 0x12165e).
static func best_cargo_market(world: World, owner: String, fleet: Dictionary, fill: Dictionary) -> Dictionary:
	var nation: Dictionary = world.nations[owner]
	var best := -0x80000000
	var pick: Dictionary = {}
	for port in world.ports:
		if not may_enter(port, owner, nation):
			continue
		var steps := int(fill.get(str(port["id"]), 600))
		if steps >= 600:
			continue
		var value := 0
		for ship in fleet["ships"]:
			var cargo: Dictionary = ship.get("cargo", {})
			for good_id in cargo.keys():
				value += world.unit_sell_price(port, str(good_id), owner) * int(cargo[good_id])
		if value <= 0:
			continue
		var weight := chopped_power(steps, 1.1)
		var score := (value << 10) / weight if weight > 0 else value << 10
		if _doubled(world, owner, port):
			score *= 2
		if score > best:
			best = score
			pick = port
	return pick


## FUN_00110490: where a port's product sells best: of the known ports under 600 from it,
## price × 1024 / chop(distance ^ 1.1) (1.3 0x121750, chopped at 0x1218e1), doubled in a neutral
## or allied port; a port that wants the good is preferred on a chart map.
static func best_market(world: World, owner: String, port: Dictionary, slot: int) -> Dictionary:
	# 0x2214cc: the answer is kept for the nation until the month word changes.
	var nation_cache: Dictionary = world.nations[owner]
	if int(nation_cache.get("market_month", -1)) != world.price_word:
		nation_cache["market_month"] = world.price_word
		nation_cache["market_cache"] = {}
	var cache: Dictionary = nation_cache["market_cache"]
	var key := "%s:%d" % [port["id"], slot]
	if not cache.has(key):
		cache[key] = _best_market(world, owner, port, slot)
	return world.port_by_id(str(cache[key]))


static func _best_market(world: World, owner: String, port: Dictionary, slot: int) -> String:
	var made: Array = (port.get("produces", []) as Array).slice(0, 2)
	if slot >= made.size():
		return ""
	var good_id := str(made[slot])
	var nation: Dictionary = world.nations[owner]
	var best := -0x80000000
	var best_want := -0x80000000
	var pick: Dictionary = {}
	var want: Dictionary = {}
	for other in world.ports:
		if not may_enter(other, owner, nation):
			continue
		var steps := world.sea_distance(str(port["id"]), str(other["id"]))
		if steps >= 600:
			continue
		var price := world.unit_sell_price(other, good_id, owner)
		if price <= 0:
			continue
		var weight := chopped_power(steps, 1.1)
		var score := (price << 10) / weight if weight > 0 else price << 10
		if _doubled(world, owner, other):
			score *= 2
		if score >= best:
			best = score
			pick = other
		if score >= best_want and good_id in (other.get("demands", []) as Array).slice(0, 2):
			best_want = score
			want = other
	return str((want if not want.is_empty() else pick).get("id", ""))


## FUN_00110700 (1.3 0x1219e0): [the best port to buy at, where to sell it]. It needs free hold
## (0x15900) and cargo budget (plan +0x30 less the trade fleets' cargo, cargo_room). Over the ports
## it may enter under 600 away, one is passed over when more of the nation's fleets of the order
## are bound there (FUN_00108d70) than the stock of the town, the nation and its trade partners
## (0x11ebf0, not the other nations' or the pirates') serves at 2 x the free hold a fleet. For each
## of its two products the market is the sell port when one is given (0x121eb4..0x121ec6: with
## cargo aboard the route hands in the cargo's), else the product's own best market (FUN_00110490).
## The hold is filled (fill_profit), the harbor fees of foreign ports come off (0x177c0), and a
## profit past 0x193434 (over Scale) scores profit x 128 / chop((the way there + on to the market)
## ^ 1.5), doubled in a neutral or allied port. With no sell port given, the winner's market is the
## one returned (0x121ecb writes it when the route's is unset).
## The remake had taken each product's best market with cargo aboard too, counted one seller's
## stock in the fill, and every nation's stock against the fleets bound there.
static func best_buy_port(world: World, owner: String, fleet: Dictionary, fill: Dictionary, sell: Dictionary = {}) -> Array:
	var nation: Dictionary = world.nations[owner]
	var free := world.free_cargo(fleet)
	var room := cargo_room(world, owner)
	if room <= 0 or free <= 0:
		return [{}, {}]
	var best := -0x80000000
	var pick: Array = [{}, {}]
	for port in world.ports:
		if not may_enter(port, owner, nation):
			continue
		var steps := int(fill.get(str(port["id"]), 600))
		if steps >= 600:
			continue
		var made: Array = (port.get("produces", []) as Array).slice(0, 2)
		if _bound_for_count(nation, fleet, str(port["id"])) > bound_stock(world, owner, port) / (2 * free):
			continue
		for slot in made.size():
			var market: Dictionary = sell if not sell.is_empty() else best_market(world, owner, port, slot)
			if market.is_empty():
				continue
			var good_id := str(made[slot])
			var profit := fill_profit(world, owner, port, market, good_id, free, room)
			profit -= harbor_fee(world, owner, fleet, port) + harbor_fee(world, owner, fleet, market)
			if profit <= Planner.total_least(world, owner):
				continue
			var weight := chopped_power(steps + world.sea_distance(str(port["id"]), str(market["id"])), 1.5)
			var score := (profit << 7) / weight if weight > 0 else profit << 7
			if _doubled(world, owner, port):
				score *= 2
			if score >= best:
				best = score
				pick = [port, market]
	return pick


## FUN_001094d0 (1.3 0x11ebf0), the stock FUN_00110700 weighs against the fleets bound for a port:
## both products, the town's (seller 5) and nations 0..3's through 0x11eb50, which counts only the
## nation itself and its trade partners (+0x303e). The remake had counted every nation's stock.
static func bound_stock(world: World, owner: String, port: Dictionary) -> int:
	var total := 0
	for good_id in (port.get("produces", []) as Array).slice(0, 2):
		for seller: String in _sellers_by_index(world, owner):
			total += world.stock(port, seller, str(good_id))
	return total


## 1.3 0x121c4f..0x121d38, the buying port's fill for one product, as FUN_00110700 counts it: the
## nation's own stock first (0x11eb50 with itself as the seller), free, up to the free hold, at the
## whole price the market pays and with no margin test. Then the sellers 5 (the town), 3, 2, 1 and 0,
## not 4 (the pirates) and not the nation itself: where the market's price less the seller's ask
## (0x120700) passes the least a load (0x152440 by level, over Scale), it takes the seller's stock
## (0x11eb50: the town's or a trade partner's, nothing from any other) held to the whole cargo budget
## / the ask (the budget is not drawn down from seller to seller) and to the hold still free. The
## profit is the sum. The remake had counted the one lowest-ask seller.
static func fill_profit(world: World, owner: String, port: Dictionary, market: Dictionary, good_id: String, free: int, room: int) -> int:
	var sells := world.unit_sell_price(market, good_id, owner)
	var filled := clampi(world.stock(port, owner, good_id), 0, free)
	var profit := sells * filled
	var least := Planner.unit_least(world, owner)
	var partners: Array = (world.treaties.get(owner, {}) as Dictionary).get("trade", [])
	var own_index := Balance.nation_index(owner)
	for index in [5, 3, 2, 1, 0]:
		if index == own_index:
			continue
		var seller := "neutral" if index == 5 else Balance.owner_for(index)
		var ask := world.unit_buy_price(port, good_id, owner, seller)
		if sells - ask <= least:
			continue
		var take := world.stock(port, seller, good_id) if index == 5 or seller in partners else 0
		if ask > 0:
			take = clampi(take, 0, room / ask)
		take = clampi(take, 0, maxi(free - filled, 0))
		filled += take
		profit += take * (sells - ask)
	return profit


## FUN_00108d70: the nation's other fleets of the same order (+0x253) whose +0x254 is the port.
static func _bound_for_count(nation: Dictionary, fleet: Dictionary, port_id: String) -> int:
	var count := 0
	for other in nation_fleets(nation):
		if other != fleet and int(other.get("role", 0)) == int(fleet.get("role", 0)) and marked_id(other) == port_id:
			count += 1
	return count


## FUN_000d8f60: the harbor fee for each ship in a port of another nation.
static func harbor_fee(_world: World, owner: String, fleet: Dictionary, port: Dictionary) -> int:
	var held := str(port.get("owner", ""))
	# FUN_000d8e00: free in the nation's own port, and when either side isn't a country.
	if held == owner or held == "neutral" or held == "" or held == Planner.PIRATES or owner == Planner.PIRATES:
		return 0
	return Balance.timed(int(port.get("harbor_fee", 0)) * (fleet["ships"] as Array).size())


## The cargo budget left: plan +0x30 less the cargo the nation's trade fleets hold (FUN_0014d140,
## 1.3 0xdd6d0: only the fleets whose order byte +0x253 is 2, 0xdd701; the remake had counted the
## cargo of every fleet).
static func cargo_room(world: World, owner: String) -> int:
	var nation: Dictionary = world.nations[owner]
	var held := 0
	for fleet in nation_fleets(nation):
		if int(fleet.get("role", 0)) == Planner.ORDER_TRADE:
			held += Planner.cargo_value(world, fleet)
	return maxi(0, int((nation.get("plan", {}) as Dictionary).get("trade_cargo", 0)) - held)


## FUN_00106230 with FUN_00105fc0 and FUN_00105e00 (1.3 0xd9060, 0xd8da0, 0xd8bd0): up to 20
## times, of the sellers 0..5 it may buy from (itself, its trade partners, the town) and the two
## products here, the one pair with the best margin at the target (selling there above its goods
## price, at an ask within the budget, the margin past 0x152440 by level: Planner.buy_least) is
## loaded from that seller alone, spending at most the cargo budget left. True when anything was
## bought.
static func buy_for(world: World, owner: String, fleet: Dictionary, here: Dictionary, target: Dictionary) -> bool:
	var bought := false
	for _round in 20:
		var best := 0
		var pick := ""
		var from := ""
		var budget := mini(int(world.nations[owner].get("gold", 0)), cargo_room(world, owner))
		for seller in _sellers_by_index(world, owner):
			for good_id in (here.get("produces", []) as Array).slice(0, 2):
				if world.stock(here, seller, str(good_id)) <= 0:
					continue
				var sells := world.unit_sell_price(target, str(good_id), owner)
				var costs := world.unit_buy_price(here, str(good_id), owner, seller)
				var base := Balance.goods_price(int(world.goods[good_id]["base_price"]), world.price_word)
				if costs > budget or sells <= base:
					continue
				if sells - costs > best:
					best = sells - costs
					pick = str(good_id)
					from = seller
		if pick == "" or best <= Planner.buy_least(world, owner):
			break
		if load_good(world, owner, fleet, here, pick, cargo_room(world, owner), from) <= 0:
			break
		bought = true
	return bought


## 0xd8e8c..0xd8ec1: the sellers in index order, the countries 0..3 that are the nation itself or
## its trade partners, then the town (5).
static func _sellers_by_index(world: World, owner: String) -> Array:
	var out: Array = []
	var partners: Array = (world.treaties.get(owner, {}) as Dictionary).get("trade", [])
	for index in 4:
		var other := Balance.owner_for(index)
		if other == owner or other in partners:
			out.append(other)
	out.append("neutral")
	return out


## FUN_00105e00 for each product here, the dearer first: the hold is filled from the nation's own
## stock (1.3 0xe2038..0xe2070 hands 0xd8bd0 the nation as the seller).
static func buy_products(world: World, owner: String, fleet: Dictionary, here: Dictionary, only: int = -1) -> void:
	var made: Array = (here.get("produces", []) as Array).slice(0, 2)
	var order: Array = []
	for slot in made.size():
		if only < 0 or slot == only:
			order.append(str(made[slot]))
	order.sort_custom(func(a, b): return int(world.goods[a]["base_price"]) > int(world.goods[b]["base_price"]))
	for good_id in order:
		load_good(world, owner, fleet, here, good_id, cargo_room(world, owner), owner)


## 1.3 0xd8bd0, the loader of every purchase (buy_for 0xd9060, buy_products 0xe2046..0xe2070,
## the fallback 0xd8c90): ship by ship in place order, only the fluyts and galleons when the fleet
## has any (0x11e6e0, 0xd8c26..0xd8c3d), each through 0x120ae0, which buys from the nation itself,
## a trade partner or the town (0x120b29) as many loads as that ship's hold, the stock and the
## money allow, at most 1000 (0x120b52), at the asking price before its own purchase. A purchase
## that loaded anything deals the fleet's goods again (0xd8c78, 0xebb70 share_cargo); the men,
## shot and stores stay where they are.
static func load_good(world: World, owner: String, fleet: Dictionary, port: Dictionary, good_id: String, budget: int, only := "") -> int:
	var nation: Dictionary = world.nations[owner]
	var total := 0
	var left := budget
	var ships: Array = fleet.get("ships", [])
	var holds: Array = ships.filter(func(ship: Dictionary) -> bool: return str(ship.get("type", "")) in TRADE_HULLS)
	if holds.is_empty():
		holds = ships
	for seller in ([only] if only != "" else sellers(world, owner)):
		for ship: Dictionary in holds.slice(0, SHIPS_PER_FLEET):
			var held: Dictionary = ship.get("cargo", {})
			# 0x11fd00 looks for the good's cell or an empty one in the two cells alone; unlike the
			# holders (World.takes_good) it does not count the object (#53).
			if not held.has(good_id) and held.size() >= 2:
				continue
			var price := world.unit_buy_price(port, good_id, owner, seller)
			var amount := mini(mini(world.free_cargo({"ships": [ship]}), world.stock(port, seller, good_id)), 1000)
			if price > 0:
				amount = mini(amount, mini(int(nation.get("gold", 0)), left) / price)
			if amount <= 0:
				continue
			nation["gold"] = int(nation["gold"]) - price * amount
			left -= price * amount
			world.pay_seller(seller, price * amount)
			world.set_stock(port, seller, good_id, world.stock(port, seller, good_id) - amount)
			held[good_id] = int(held.get(good_id, 0)) + amount
			ship["cargo"] = held
			total += amount
	if total > 0:
		share_cargo(world, fleet)
	return total


## FUN_00105ec0 (1.3 0xd8c90), the fallback purchase of one of this port's products: the nation's
## gold is held for it to min(gold, the cargo budget left), and the hold is filled from the
## nation's own stock, then the town's, then nations 0..3 in turn (0xd8ce9..0xd8d31, each through
## 0xd8bd0, which buys only from the nation itself, a trade partner or the town, 0x120b29). What was
## not spent stays with the nation. The remake had bought only the nation's own stock there.
static func fallback_buy(world: World, owner: String, fleet: Dictionary, here: Dictionary, slot: int) -> void:
	var made: Array = (here.get("produces", []) as Array).slice(0, 2)
	if slot < 0 or slot >= made.size():
		return
	var good_id := str(made[slot])
	var nation: Dictionary = world.nations[owner]
	var budget := mini(int(nation.get("gold", 0)), clampi(cargo_room(world, owner), 0, 99999999))
	var order: Array = [owner, "neutral"]
	var partners: Array = (world.treaties.get(owner, {}) as Dictionary).get("trade", [])
	for index in 4:
		var other := Balance.owner_for(index)
		if other == owner or other in partners:
			order.append(other)
	for seller: String in order:
		var gold := int(nation.get("gold", 0))
		load_good(world, owner, fleet, here, good_id, maxi(0, budget), seller)
		budget -= gold - int(nation.get("gold", 0))


## FUN_001168a0, FUN_00105fc0: who a nation buys from: itself (free), its trade partners,
## then the town.
static func sellers(world: World, owner: String) -> Array:
	var out: Array = [owner]
	for partner in (world.treaties.get(owner, {}) as Dictionary).get("trade", []):
		if str(partner) not in out:
			out.append(str(partner))
	out.append("neutral")
	return out


## The first of them with a load of the good, else the town.
static func best_seller(world: World, owner: String, port: Dictionary, good_id: String) -> String:
	var best := "neutral"
	var lowest := 0x7fffffff
	for seller in sellers(world, owner):
		if world.stock(port, seller, good_id) <= 0:
			continue
		var ask := world.unit_buy_price(port, good_id, owner, seller)
		if ask < lowest:
			lowest = ask
			best = seller
	return best


## FUN_00106330: with no destination, or at it, everything is sold (FUN_00116420);
## otherwise each good that fetches at least the destination's price here and more than
## its goods price (FUN_001166b0).
static func sell_here(world: World, owner: String, fleet: Dictionary, here: Dictionary) -> void:
	var dest := world.port_by_id(marked_id(fleet))
	if dest.is_empty() or dest == here:
		sell_all(world, owner, fleet, here)
		return
	for good_id in _cargo_goods(fleet):
		var price := world.unit_sell_price(here, good_id, owner)
		var base := Balance.goods_price(int(world.goods[good_id]["base_price"]), world.price_word)
		if price >= world.unit_sell_price(dest, good_id, owner) and price > base:
			unload_good(world, owner, fleet, here, good_id)


## FUN_00115db0: every ship's two hold slots sold here, up to 1000 loads each, at what the port
## pays, with no test against the goods price. The trade chooser does it with cargo and no stop
## (0x1109b), the war chooser in port.
static func dump_all(world: World, owner: String, fleet: Dictionary, here: Dictionary) -> void:
	for good_id in _cargo_goods(fleet):
		unload_good(world, owner, fleet, here, good_id)


## FUN_00116420: each hold slot whose market price here passes the goods price.
static func sell_all(world: World, owner: String, fleet: Dictionary, here: Dictionary) -> void:
	for good_id in _cargo_goods(fleet):
		var base := Balance.goods_price(int(world.goods[good_id]["base_price"]), world.price_word)
		if world.unit_sell_price(here, good_id, owner) > base:
			unload_good(world, owner, fleet, here, good_id)


static func _cargo_goods(fleet: Dictionary) -> Array:
	var held: Array = []
	for ship in fleet["ships"]:
		for good_id in (ship.get("cargo", {}) as Dictionary).keys():
			if str(good_id) not in held:
				held.append(str(good_id))
	return held


## FUN_00114ee0 with the visit's goods from FUN_00114240: the port's two wants (+0x1a, +0x1c),
## each replaced by the ship's hold good when that is not one of the port's products, priced once
## for the visit (FUN_001145a0). So any good but the port's own products sells.
## The pirates' branch (nation 4, read 2026-11-17): any good sells, the port's own products too, at
## the mean goods price (FUN_000d10d0) when the port does not take it.
static func unload_good(world: World, owner: String, fleet: Dictionary, port: Dictionary, good_id: String) -> void:
	var price := world.unit_sell_price(port, good_id, owner)
	if price <= 0 and owner == Planner.PIRATES:
		price = Balance.goods_price(int(world.goods[good_id]["base_price"]), world.price_word)
	if price <= 0:
		return
	var amount := world.cargo_amount(fleet, good_id)
	var nation: Dictionary = world.nations[owner]
	nation["gold"] = int(nation.get("gold", 0)) + price * amount
	world.remove_cargo(fleet, good_id, amount)


## FUN_00105410, a computer's war fleet in port, after its cargo is sold. The war value is the
## hull value of the order 3..6 fleets (FUN_0014c990) against the plan's war ship budget (+0x1c):
## - over the budget, under 150000 gold and with more than one ship, the first ship is sold and
##   that is all;
## - in a port with a yard, under 10 ships, it buys a galleon, a frigate, a corvette and a brig in
##   that order (0x1935dc), each one only while the value stays 40000 under the budget;
## - with 10 ships it swaps instead: for a galleon, a frigate, then a corvette for sale, the first
##   weaker hull it holds (brig, corvette, frigate, from the weakest) is sold and the better bought.
## First, its head: a war fleet holding a fluyt, while that fleet's value and the trade fleets'
## hull value (FUN_0014c7a0, FUN_0014c900) stay under the plan's trade ship budget (+0x18) and the
## nation has fewer than 20 fleets, hands its fluyts, then the escorts they want (corvettes, then
## brigs, cargo hulls x 2 less ships + 1, as FUN_00117190 counts them), to a new trade fleet in the
## port (FUN_000d2590, FUN_000d6730). Every fluyt still aboard is sold after (0x105624: ship
## byte +0x23 is the slot's in-use flag, as FUN_000d65c0 counts it), handed off or not.
static func war_service(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> void:
	var nation: Dictionary = world.nations.get(owner, {})
	if owner == PLAYER or bool(nation.get("human", false)) or port.is_empty():
		return
	var ships: Array = fleet["ships"]
	var plan: Dictionary = nation.get("plan", {})
	_hand_off_fluyts(world, owner, fleet, port)
	if ships.is_empty():
		return
	var budget := int(plan.get("war_ships", 0))
	var value := hull_value(world, nation_fleets(nation), Planner.WAR_ORDERS)
	if value > budget and int(nation.get("gold", 0)) < 150000 and ships.size() > 1:
		sell_ship(world, nation, fleet, 0, port)
		return
	if not bool(port.get("has_shipyard", false)):
		return
	var order := ["galleon", "frigate", "corvette", "brig"]
	if ships.size() < SHIPS_PER_FLEET:
		for hull: String in order:
			if value < budget - 40000 and _buy_hull(world, owner, fleet, port, hull):
				value = hull_value(world, nation_fleets(nation), Planner.WAR_ORDERS)
		return
	for better in 3:
		if not hull_for_sale(port, owner, order[better], world) or value >= budget - 40000:
			continue
		for weaker in range(3, better, -1):
			var index := -1
			for at in ships.size():
				if str(ships[at].get("type", "")) == order[weaker]:
					index = at
					break
			if index >= 0:
				sell_ship(world, nation, fleet, index, port)
				_buy_hull(world, owner, fleet, port, order[better])
				value = hull_value(world, nation_fleets(nation), Planner.WAR_ORDERS)
				break


## FUN_001050e0, a computer's trade fleet in port after its sale. The trade value is the hull
## value of the trade fleets (FUN_0014c900) against the plan's trade ship budget (+0x18):
## - over the budget and under 150000 gold, with more than one ship, the first ship is sold;
## - otherwise, at a port with a yard: in an own port while the nation resents no one
##   (FUN_000dbca0) and has under 20 fleets nothing happens, as the founder makes new fleets;
##   else, under 10 ships, it buys a fluyt and a galleon (0x1935c8), then a corvette, a brig and
##   a frigate (0x1935d0) while it holds no more than twice its cargo hulls, each only while
##   the value stays 10000 under the budget; still short of escorts in an own port, it orders a
##   corvette there (FUN_000d2290). With test set (the yard stop FUN_00110b60) it only says
##   whether it would buy. True when it bought.
static func trade_service(world: World, owner: String, fleet: Dictionary, port: Dictionary, test := false) -> bool:
	var nation: Dictionary = world.nations.get(owner, {})
	if owner == PLAYER or bool(nation.get("human", false)) or port.is_empty():
		return false
	var ships: Array = fleet["ships"]
	var budget := int((nation.get("plan", {}) as Dictionary).get("trade_ships", 0))
	var value := hull_value(world, nation_fleets(nation), [Planner.ORDER_TRADE])
	if value > budget and int(nation.get("gold", 0)) < 150000:
		if not test and ships.size() > 1:
			sell_ship(world, nation, fleet, 0, port)
		return false
	if not bool(port.get("has_shipyard", false)):
		return false
	var own := str(port.get("owner", "")) == owner
	if own and world.grudge_total(owner) < 1 and nation_fleets(nation).size() < MAX_FLEETS:
		return false
	if ships.size() >= SHIPS_PER_FLEET:
		return false
	var bought := false
	var cargo := ships.filter(func(ship: Dictionary) -> bool: return str(ship.get("type", "")) in TRADE_HULLS).size()
	for hull in ["fluyt", "galleon"]:
		if hull_for_sale(port, owner, hull, world) and value < budget - 10000:
			if test:
				return true
			if _buy_hull(world, owner, fleet, port, hull):
				value = hull_value(world, nation_fleets(nation), [Planner.ORDER_TRADE])
				cargo += 1
				bought = true
	for hull in ["corvette", "brig", "frigate"]:
		if ships.size() <= cargo * 2 and hull_for_sale(port, owner, hull, world) and value < budget - 10000:
			if test:
				return true
			if _buy_hull(world, owner, fleet, port, hull):
				value = hull_value(world, nation_fleets(nation), [Planner.ORDER_TRADE])
				bought = true
	# 0xd8132..0xd8153 (1.0 0x1053ed): hull 2, the frigate, and with no test for the probe.
	if ships.size() <= cargo * 2 and own:
		world.order_hull(str(port["id"]), "frigate")
	return bought


## The head of FUN_00105410 (see war_service).
static func _hand_off_fluyts(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> void:
	var nation: Dictionary = world.nations[owner]
	var ships: Array = fleet["ships"]
	var fluyts := ships.filter(func(ship: Dictionary) -> bool: return str(ship.get("type", "")) == "fluyt")
	if fluyts.is_empty():
		return
	_split_fluyts(world, owner, fleet, port, fluyts)
	for index in range(ships.size() - 1, -1, -1):
		if str(ships[index].get("type", "")) == "fluyt":
			sell_ship(world, nation, fleet, index, port)


## margin and escort_order: the war service's are 0 and corvettes, brigs, frigates (0xd81dd..0xd82dd);
## the privateer service's 5000 and frigates, corvettes, brigs (0xd86a5..0xd87c1).
static func _split_fluyts(world: World, owner: String, fleet: Dictionary, port: Dictionary, fluyts: Array, margin := 0, escort_order: Array = ["corvette", "brig", "frigate"]) -> void:
	var nation: Dictionary = world.nations[owner]
	var ships: Array = fleet["ships"]
	if nation_fleets(nation).size() >= MAX_FLEETS:
		return
	var own := 0
	for ship in ships:
		own += Planner.ship_value(world, ship)
	var budget := int((nation.get("plan", {}) as Dictionary).get("trade_ships", 0))
	if own + margin + hull_value(world, nation_fleets(nation), [Planner.ORDER_TRADE]) >= budget:
		return
	# 1.3 0xd828b..0xd82dd (1.0 0x10555f..0x1055b1, FUN_00117190): the fluyts go with a room of
	# min(10, ships - 1), so the war fleet keeps a ship; as many escorts as fluyts moved follow,
	# corvettes, then brigs, then frigates, each call held to the ships left less one.
	var moved: Array = []
	var room := mini(10, ships.size() - 1)
	for ship in fluyts:
		if room > 0:
			moved.append(ship)
			room -= 1
	if moved.is_empty():
		return
	var escorts := moved.size()
	for hull in escort_order:
		escorts = clampi(escorts, 0, ships.size() - moved.size() - 1)
		for ship in ships:
			if escorts > 0 and ship not in moved and str(ship.get("type", "")) == hull:
				moved.append(ship)
				escorts -= 1
	for ship in moved:
		ships.erase(ship)
	var number := int(nation.get("fleet_serial", 0)) + 1
	nation["fleet_serial"] = number
	nation_fleets(nation).append({
		"id": "%s-%d" % [owner, number],
		"owner": owner,
		"name": world.say(["nation_fleet", owner, number]),
		"name_said": ["nation_fleet", owner, number],
		"role": Planner.ORDER_TRADE,
		"port_id": str(port["id"]),
		"dest_id": "",
		"ships": moved,
	})
	share_out(world, fleet)
	share_out(world, nation_fleets(nation).back())


## 1.3 0xd8640 (1.0 FUN_001058d0, read 2026-12-19), a computer's privateer or piracy fleet berthed in
## port, after its sale (0xe2f74) and before the re-arm (0xe2f8e, 0xd7ce0). The war service's shape
## (war_service) with these differences:
## - its head runs when the fleet holds a cargo hull in use, a fluyt or a galleon (0x11e6e0), and
##   wants the trade ship budget over the fleet's value + 5000 + the trade fleets' hull value
##   (0xd86a5..0xd86c3). The fluyts, then the galleons, go to a new trade fleet (0xdbaf0 with hulls 3
##   and 4), and as many escorts as cargo hulls moved follow: frigates, corvettes, then brigs. Every
##   fluyt still aboard is sold after (0xd87c6..0xd883a), the galleons kept;
## - over the war ship budget, under 150000 gold and with more than one ship, the first ship is sold
##   (0xd883c..0xd88e5), as in the war service;
## - in a port with a yard (+0x150) and under 10 ships, it buys a corvette, then a brig (the table
##   0x15f464: 1, 0), each while the war hull value stays 40000 under the budget (0xd88ea..0xd89fe).
##   With 10 ships it swaps nothing.
## The remake had sold the cargo, re-armed and fitted out without it.
static func privateer_service(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> void:
	var nation: Dictionary = world.nations.get(owner, {})
	if owner == PLAYER or owner == Planner.PIRATES or bool(nation.get("human", false)) or port.is_empty():
		return
	var ships: Array = fleet["ships"]
	var cargo := ships.filter(func(ship: Dictionary) -> bool: return str(ship.get("type", "")) == "fluyt")
	cargo.append_array(ships.filter(func(ship: Dictionary) -> bool: return str(ship.get("type", "")) == "galleon"))
	if not cargo.is_empty():
		_split_fluyts(world, owner, fleet, port, cargo, 5000, ["frigate", "corvette", "brig"])
		for index in range(ships.size() - 1, -1, -1):
			if str(ships[index].get("type", "")) == "fluyt":
				sell_ship(world, nation, fleet, index, port)
	if ships.is_empty():
		return
	var budget := int((nation.get("plan", {}) as Dictionary).get("war_ships", 0))
	var value := hull_value(world, nation_fleets(nation), Planner.WAR_ORDERS)
	if value > budget and int(nation.get("gold", 0)) < 150000 and ships.size() > 1:
		sell_ship(world, nation, fleet, 0, port)
		return
	if not bool(port.get("has_shipyard", false)) or ships.size() >= SHIPS_PER_FLEET:
		return
	for hull: String in ["corvette", "brig"]:
		if value < budget - 40000 and _buy_hull(world, owner, fleet, port, hull):
			value = hull_value(world, nation_fleets(nation), Planner.WAR_ORDERS)


## FUN_00126c00 and FUN_00126d60: a finished hull of the yard bought into the fleet.
static func _buy_hull(world: World, owner: String, fleet: Dictionary, port: Dictionary, hull: String) -> bool:
	var nation: Dictionary = world.nations[owner]
	if not hull_for_sale(port, owner, hull, world) or (fleet["ships"] as Array).size() >= SHIPS_PER_FLEET:
		return false
	var price := world.hull_price(hull, str(port["id"]))
	if int(nation.get("gold", 0)) < price:
		return false
	nation["gold"] = int(nation.get("gold", 0)) - price
	world.clear_hull(str(port["id"]), hull)
	(fleet["ships"] as Array).append(new_ship(world, hull, owner))
	return true


## FUN_00011540 (1.3 0xe2400, read whole 2026-12-18), the war chooser (order 3), at every step:
## - The merge at its head (0xe2452..0xe25d4, war_merge).
## - A computer's fleet fit for privateering turns privateer (0xe25d5..0xe267c, _turn_privateer).
## - At sea, under way too, it fights the first fleet of nations 0..4 in sight that it may attack
##   (0xd62d0, 0xb0b50) at odds (0xb0a10) of 15 or more (0xe3ba0, war_target_fleet, engage).
## - Under way or inside a cell it ends (0xe279b..0xe27cc).
## - In port it sells its goods (0x11e860, 0x120840), takes its service (0xd8170, war_service), is
##   re-armed (0xd7ce0) and fitted out (0xd6790), and waits while it cannot sail (0xd64f0 with 0) or
##   is not whole (0xd66d0).
## - At sea on a port (0x9a800) that its attack chooser names (0x122b80: FUN_00110ed0 attack_port,
##   else the port by odds odds_port), it attacks when it may (0xd6360, 0xb0b50); once fought, +0x255
##   records it and the course and the mark are cleared (0xe28b9..0xe297f). The remake had kept a
##   target of its own (target_id) and held the fleet off the port it sailed to attack.
## - With no mark: a computer's fleet berthed in its own port that wants a guard (0x120f90) waits.
##   Else the war port (0x123340, war_port) becomes the mark, and the fleet waits when it lies there.
##   With none a human's fleet waits; a computer's is broken up when the nation has 20 fleets
##   (0x15e30), else turns privateer when it may (0xe2a9e..0xe2ad8) and waits.
## - Berthed at its mark it clears it (0xe2af1).
## The course is the care step's. A battle with the player waits for the pre-battle screen
## (World.call_battle).
static func war_turn(world: World, owner: String, fleet: Dictionary) -> void:
	var nation: Dictionary = world.nations[owner]
	if war_merge(world, owner, fleet):
		return
	if _turn_privateer(world, owner, fleet, true):
		_stop_here(world, fleet)
		return
	var here := world.port_by_id(str(fleet.get("port_id", "")))
	if here.is_empty():
		var foe := war_target_fleet(world, owner, fleet)
		if not foe.is_empty():
			engage(world, owner, fleet, foe)
			return
	if _moving(world, fleet):
		return
	if not here.is_empty():
		dump_all(world, owner, fleet, here)
		war_service(world, owner, fleet, here)
		if (fleet.get("ships", []) as Array).is_empty():
			_break_up(world, nation, fleet)
			return
		rearm(world, owner, fleet, here)
		fit_out(world, owner, fleet, here)
		fleet["waiting"] = not sails(world, fleet) or not war_ready(fleet)
		if bool(fleet["waiting"]):
			return
	else:
		var lying := port_at_point(world, fleet)
		if not lying.is_empty():
			var fill := reach(world, fleet)
			var pick := attack_port(world, owner, fleet, fill)
			if pick.is_empty():
				pick = odds_port(world, owner, fleet, fill)
			if pick == lying and switch_lets(world, owner, fleet) and may_attack_port(world, owner, fleet, lying):
				if siege(world, owner, fleet, lying) != null:
					_stop_here(world, fleet)
				return
		here = lying
	if marked_id(fleet) == "":
		if str(fleet.get("port_id", "")) != "" and not bool(nation.get("human", false)) and str(here.get("owner", "")) == owner and wants_guard(world, owner, fleet, here):
			fleet["waiting"] = true
			return
		var target := war_port(world, owner, fleet, reach(world, fleet))
		if target.is_empty():
			if bool(nation.get("human", false)):
				fleet["waiting"] = true
			elif nation_fleets(nation).size() >= MAX_FLEETS:
				_break_up(world, nation, fleet)
			else:
				_turn_privateer(world, owner, fleet, false)
				fleet["waiting"] = true
			return
		set_mark(fleet, str(target["id"]))
		if target == here:
			fleet["waiting"] = true
	if str(fleet.get("port_id", "")) != "" and marked_id(fleet) == str(here["id"]):
		set_mark(fleet, "")


## 1.3 0xe25d5..0xe267c and 0xe2a9e..0xe2ad8 (not in 1.0's FUN_00011540 head; read 2026-12-18): a
## computer's war fleet of 3 to 8 brigs and corvettes (0xd6730) turns privateer (0x15d30 with 4) when
## its nation and the neutrals hold more than 3 ports (0x14140 for the nation and for 5). At the head
## the nation must also have no privateer fleet in use (0x11e500 with 4), unless it is nation 1 with
## the chart-map byte 0x17b745 clear, as every remake map is (_found_piracy); there the course and
## the mark are cleared after (0xe2674..0xe2b09). With no war port the count is not asked. True when
## the order changed.
static func _turn_privateer(world: World, owner: String, fleet: Dictionary, head: bool) -> bool:
	var nation: Dictionary = world.nations[owner]
	if Planner.human(world, owner) or bool(nation.get("human", false)):
		return false
	if int(fleet.get("role", 0)) != Planner.ORDER_WAR or not privateer_hulls(fleet):
		return false
	if head and Balance.nation_index(owner) != 1:
		for other in nation_fleets(nation):
			if int(other.get("role", 0)) == ORDER_PRIVATEER and not (other.get("ships", []) as Array).is_empty():
				return false
	if world.ports_held(owner) + world.ports_held("neutral") <= 3:
		return false
	_set_order(fleet, ORDER_PRIVATEER)
	return true


## FUN_00103af0: every ship's morale at most 50, with no damage and no leaks.
static func war_ready(fleet: Dictionary) -> bool:
	for ship in fleet["ships"]:
		if int(ship.get("morale", 0)) > 50 or int(ship.get("damage", 0)) > 0 or int(ship.get("leaks", 0)) > 0:
			return false
	return true


## FUN_000d3de0: the guns the crew above the least can serve.
static func servable_guns(ship: Dictionary) -> int:
	var hands := int(ship.get("crew", 0)) - Balance.crew_floor(str(ship.get("type", "")))
	return mini(int(ship.get("guns", 0)), maxi(0, hands / Balance.gun_crew(int(ship.get("gun_type", 1)))))


## FUN_000d5b80 (1.3 0x15630), the fleet's fighting guns: the guns the crew can serve
## (FUN_000d3de0) on each ship under 80 damage, with more shot than 3 a gun so served and leaks
## under the hull's limit - 1. Its readers here: the may-attack and odds tests (0xb0940,
## 0xb09b0), the port odds (0xb04ab, 0xb04d2), the guard test (0x1210e4) and the raid guard
## (0x98216).
static func fleet_guns(fleet: Dictionary) -> int:
	var total := 0
	for ship in fleet.get("ships", []):
		var served := servable_guns(ship)
		var limit := int(Balance.hull_row(str(ship.get("type", ""))).get("leaks", 0))
		if int(ship.get("damage", 0)) < 80 and int(ship.get("shot", 0)) > served * 3 and int(ship.get("leaks", 0)) < limit - 1:
			total += served
	return total


## Every ship's servable guns, as the port chooser FUN_00111300 sums them (1.3 0x122888).
static func manned_guns(fleet: Dictionary) -> int:
	var total := 0
	for ship in fleet.get("ships", []):
		total += servable_guns(ship)
	return total


static func _speeds(world: World, fleet: Dictionary) -> Array:
	var out: Array = []
	for ship in fleet.get("ships", []):
		var spec: Dictionary = world.ships.get(str(ship.get("type", "")), {})
		out.append(Balance.passage_speed(int(spec.get("speed", 0)), int(ship.get("crew", 0)), int(spec.get("crew_min", 1)), int(spec.get("crew_max", 1)), int(ship.get("leaks", 0)), int(spec.get("leak_max", 1)), int(ship.get("damage", 0)), world.ship_fill(ship), int(ship.get("sail", 0))))
	return out


## FUN_00113e20's fleet branch for a computer attacker: another nation, not a peace
## partner (the pirates attack anyone), more than 3 guns manned, a ship that can sail, and
## the fastest ship faster than the target's slowest. A target in port only in the
## attacker's own port.
static func may_attack_fleet(world: World, owner: String, fleet: Dictionary, target_owner: String, target: Dictionary) -> bool:
	if target_owner == owner:
		return false
	# FUN_00113e20's head: the attacker must be at sea (+0x24c) and not stranded (+0x24e).
	if str(fleet.get("port_id", "")) != "" or bool(fleet.get("stranded", false)):
		return false
	# FUN_00113e20: a hired captain and its master (+0x256) leave each other alone.
	if str(fleet.get("master", "")) == target_owner or str(target.get("master", "")) == owner:
		return false
	# 0x113f0f: at level 4 the free pirates go only for human fleets.
	if world.difficulty >= 4 and owner == Planner.PIRATES and str(fleet.get("master", Planner.PIRATES)) == Planner.PIRATES and target_owner != PLAYER:
		return false
	if owner != Planner.PIRATES and Diplomacy.has(world, owner, "peace", target_owner):
		return false
	if fleet_guns(fleet) <= 3:
		return false
	var mine := _speeds(world, fleet)
	var theirs := _speeds(world, target)
	if mine.is_empty() or theirs.is_empty() or float(mine.max()) <= 0.0 or float(mine.max()) <= float(theirs.min()):
		return false
	# 0x11405e (1.3 0xb0ce2): a human's fleet only while this attacker has not fought it without
	# loss before (World.attack_marks).
	if (target_owner == PLAYER or Seats.parked(world, target_owner)) and int(world.attack_marks.get(world.attack_mark_key(fleet, target_owner, target), 0)) > 0:
		return false
	var berth := world.port_by_id(str(target.get("port_id", "")))
	return berth.is_empty() or str(berth.get("owner", "")) == owner


## FUN_0012dd20, the mutiny. The ship joins the pirate fleet lying at the same place with the
## fewest ships under 10; otherwise a new fleet in the first free place, or else the smallest
## under 10 is emptied and starts again there (1.3 0x990e7..0x99170). With no pirates in the
## game, or every fleet at 10 ships, it is simply gone.
static func take_mutineers(world: World, from: Dictionary, ship: Dictionary) -> void:
	if not pirates_active(world):
		return
	ship["morale"] = 0
	var rogues: Array = nation_fleets(world.pirates)
	var at := world.fleet_position(from)
	var best := {}
	var least := SHIPS_PER_FLEET
	for fleet in rogues:
		var count := (fleet.get("ships", []) as Array).size()
		if count > 0 and count < least and world.fleet_position(fleet) == at and str(fleet.get("port_id", "")) == str(from.get("port_id", "")):
			best = fleet
			least = count
	if best.is_empty():
		# The second loop (0x990e7): the first free place wins, a slot with no ships (0x15a50)
		# or one past the list; with none, the smallest fleet under 10. Either is reset by
		# 0x15060, which casts off all its ships, owned by the pirates (+0x256 = 4) and moved to
		# the mutiny's place (0x9b660).
		var place := {}
		for fleet in rogues:
			if (fleet.get("ships", []) as Array).is_empty():
				place = fleet
				break
		if place.is_empty() and rogues.size() < MAX_FLEETS:
			var number := int(world.pirates.get("fleet_serial", 0)) + 1
			world.pirates["fleet_serial"] = number
			place = {"id": "%s-%d" % [Planner.PIRATES, number], "name": world.say(["pirate_fleet", number]), "name_said": ["pirate_fleet", number]}
			rogues.append(place)
		if place.is_empty():
			for fleet in rogues:
				var count := (fleet.get("ships", []) as Array).size()
				if count < least:
					place = fleet
					least = count
		if place.is_empty():
			return
		var id := str(place["id"])
		var title := str(place.get("name", id))
		var title_said: Variant = place.get("name_said", title)
		place.clear()
		place.merge({
			"id": id,
			"owner": Planner.PIRATES,
			"name": title,
			"role": 0,
			"port_id": str(from.get("port_id", "")),
			"dest_id": "",
			"anchor": at,
			"ships": [],
		})
		if title_said is Array:
			place["name_said"] = title_said
		best = place
	(best["ships"] as Array).append(ship)


## FUN_000a9170 (1.3 0x8e0e0), for a fleet under way, before each move: when its roll comes up
## (hold_roll), a fleet on its very point (FUN_0010cd30) that may attack it (FUN_00113e20), does
## not have it on its own table (FUN_000d66f0, 0xa92c6) and has odds of 10 or more (FUN_00113c20)
## holds it. A berthed fleet (+0x24c) and one whose course has ended (route +0x3d = +0x3c) are
## never held (0x8e137..0x8e156). [Aufgehalten], news 0x19, is for a human: 1.3 asks again after
## each of its calls that counts (0x8fdb9, World._hold_news).
static func held_up(world: World, fleet: Dictionary, owner: String) -> bool:
	var lane: Array = fleet.get("lane", [])
	if str(fleet.get("port_id", "")) != "" or lane.size() < 2 or int(fleet.get("segment", 0)) >= lane.size() - 1:
		fleet["held"] = false
		return false
	if not hold_roll(world, fleet, owner):
		return false
	var point := world.point_of(fleet)
	var stopped := false
	var id := str(fleet.get("id", ""))
	for pair: Array in world.fleets_at(point):
		var foe: Dictionary = pair[1]
		if (foe.get("met", {}) as Dictionary).has(id) or (foe.get("ships", []) as Array).is_empty():
			continue
		if may_attack_fleet(world, str(pair[0]), foe, owner, fleet) and odds(world, str(pair[0]), foe, fleet) >= 10:
			stopped = true
			break
	fleet["held"] = stopped
	return stopped


## 0x8e15c..0x8e1a6: the fleet's point (0x99930, cell x 8 and the step offset) plus the local
## wind's direction and strength in its cell (0x99950, 0x166f0), odd, or 1 in the low two bits for
## the pirates. The remake had added the cell in place of the wind (read again 2026-12-18).
static func hold_roll(world: World, fleet: Dictionary, owner: String) -> bool:
	var point := world.point_of(fleet)
	var wind := world.local_wind(world.fleet_position(fleet))
	var sum := point.x + point.y + wind.x + wind.y
	return (sum & 3 if owner == Planner.PIRATES else sum & 1) == 1


## FUN_00113c20, the odds. Nothing unless the attacker has over 3 manned guns (a human's fleet
## with no order needs none), its fastest ship beats the target's slowest, and it can sail.
## Otherwise 1 + the guns of the attacker's fit ships with empty holds, x 10, over 1 + the target's
## fit guns x 0x1933bc[level] / 100, held to 1..100.
static func odds(world: World, owner: String, fleet: Dictionary, target: Dictionary) -> int:
	var fleet_task := int(fleet.get("task", 0))
	if not (owner == PLAYER and fleet_task == 0) and fleet_guns(fleet) <= 3:
		return 0
	var mine := _speeds(world, fleet)
	var theirs := _speeds(world, target)
	if mine.is_empty() or theirs.is_empty() or float(mine.max()) <= 0.0 or float(mine.max()) <= float(theirs.min()):
		return 0
	var range_of := _gun_range(world, target)
	var ours := 1
	for index in (fleet["ships"] as Array).size():
		var ship: Dictionary = fleet["ships"][index]
		if (ship.get("cargo", {}) as Dictionary).is_empty() and float(mine[index]) > 0.0 and _fights(world, ship, range_of):
			ours += servable_guns(ship)
	var foes := 1
	for index in (target["ships"] as Array).size():
		var ship: Dictionary = target["ships"][index]
		if float(theirs[index]) > 0.0 and _fights(world, ship, range_of):
			foes += servable_guns(ship)
	var level := 3 if owner == PLAYER else clampi(world.difficulty, 0, 4)
	return ours * 10 / clampi(ODDS_SHARE[level] * foes / 100, 1, 100)


## FUN_00112c20: the fewest and most guns, held to the shot, of a fleet's sound ships.
static func _gun_range(world: World, fleet: Dictionary) -> Array:
	var least := 100
	var most := 0
	for ship in fleet.get("ships", []):
		var spec: Dictionary = world.ships.get(str(ship.get("type", "")), {})
		if int(ship.get("damage", 0)) >= 66 or int(ship.get("leaks", 0)) >= int(spec.get("leak_max", 3)) * 2 / 3:
			continue
		if int(ship.get("crew", 0)) <= int(spec.get("crew_min", 0)) * 3 / 2 or int(ship.get("morale", 0)) >= 66:
			continue
		var guns := mini(servable_guns(ship), int(ship.get("shot", 0)))
		least = mini(least, guns)
		most = maxi(most, guns)
	return [0 if least == 100 else least, most]


## FUN_00112d10, inverted: a ship fit to fight. Not a fluyt; damage and morale up to 66, leaks up
## to 2/3 of the limit, 3/2 of the least crew, 2 weeks of stores unless morale is 20 or less,
## shot for its guns, and more guns than 3/2 of the fewest or half the most.
static func _fights(world: World, ship: Dictionary, range_of: Array) -> bool:
	var hull := str(ship.get("type", ""))
	var spec: Dictionary = world.ships.get(hull, {})
	if hull == "fluyt" or int(ship.get("damage", 0)) > 66 or int(ship.get("leaks", 0)) > int(spec.get("leak_max", 3)) * 2 / 3:
		return false
	var crew := int(ship.get("crew", 0))
	if crew < int(spec.get("crew_min", 0)) * 3 / 2 or int(ship.get("morale", 0)) > 66:
		return false
	if crew > 0 and int(ship.get("provisions", 0)) / crew < 2 and int(ship.get("morale", 0)) > 20:
		return false
	var guns := servable_guns(ship)
	if int(ship.get("shot", 0)) < guns:
		return false
	return guns > int(range_of[0]) * 3 / 2 or guns > int(range_of[1]) / 2


## The head of FUN_00010bd0 (1.3 0xe1aa0..0xe1d72), while the nation resents someone
## (FUN_000dbca0): a computer's trade fleet meets the nation's other fleets standing with it
## (FUN_0010e550: one point, both in port or both at sea; at sea only one on its table,
## FUN_000d66f0), under way too (I). A pair is passed over only when both are marked this nation
## step (0x364db8, World.pair_marks, cleared at each nation's round start; 0xe1b97..0xe1bb5).
## - Another trade fleet: under 9 ships between them it takes them all, in slot order (FUN_00116c30
##   with BL = 1, 0xe1be6 and 1.0 0x10d0a: the other's ships go to the first free places,
##   0xdb67e), and this fleet's sell port and course are cleared (0xe1bf4..0xe1c09). With the cargo
##   hulls or the ships more than one apart they are dealt out by hull (FUN_00116f60); both are
##   marked and both lose their sell port and course (0xe1c86..0xe1cce).
## - A fleet of a war order: it hands over corvettes, then brigs (FUN_00117190, 0xdbaf0), up to the
##   escorts the cargo hulls want, its cargo hulls x 2 less its ships + 1 (FUN_00109010), the
##   share-out running on both only when a ship moved (0xdbc65). An emptied war fleet is gone;
##   otherwise only the trade fleet is marked (0xe1d45) and only the war fleet loses its port and
##   course (0xe1d53..0xe1d66): the trade fleet keeps its own.
## Either way the chooser ends there. True when it did one. The remake had marked both fleets of a
## pair for good, stopped both after the escorts, left the sell ports, and sorted a merge by hull.
static func pair_trade(world: World, owner: String, fleet: Dictionary) -> bool:
	if owner == PLAYER or Seats.parked(world, owner):
		return false
	var nation: Dictionary = world.nations.get(owner, {})
	var ships: Array = fleet.get("ships", [])
	var cargo := func(group: Array) -> int:
		return group.filter(func(ship: Dictionary) -> bool: return str(ship.get("type", "")) in ["fluyt", "galleon"]).size()
	var mine := str(fleet.get("id", ""))
	for other: Dictionary in nation_fleets(nation).duplicate():
		var theirs: Array = other.get("ships", [])
		if is_same(other, fleet) or theirs.is_empty():
			continue
		if (str(fleet.get("port_id", "")) == "") != (str(other.get("port_id", "")) == "") or world.point_of(fleet) != world.point_of(other):
			continue
		if str(fleet.get("port_id", "")) == "" and not (fleet.get("met", {}) as Dictionary).has(str(other.get("id", ""))):
			continue
		if world.pair_marks.has(mine) and world.pair_marks.has(str(other.get("id", ""))):
			continue
		var role := int(other.get("role", 0))
		if role == Planner.ORDER_TRADE:
			if ships.size() + theirs.size() < 9:
				ships.append_array(theirs)
				theirs.clear()
				nation_fleets(nation).erase(other)
				share_out(world, fleet)
				_stop_here(world, fleet)
				return true
			if absi(int(cargo.call(ships)) - int(cargo.call(theirs))) > 1 or absi(ships.size() - theirs.size()) > 1:
				split_pair(world, fleet, other)
				world.pair_marks[mine] = true
				world.pair_marks[str(other.get("id", ""))] = true
				_stop_here(world, fleet)
				_stop_here(world, other)
				return true
		elif role != Planner.ORDER_EXPLORE:
			var need: int = int(cargo.call(ships)) * 2 - ships.size() + 1
			if need <= 0:
				continue
			var moved := false
			for hull in ["corvette", "brig"]:
				for ship in theirs.duplicate():
					if need > 0 and ships.size() < SHIPS_PER_FLEET and str(ship.get("type", "")) == hull:
						theirs.erase(ship)
						ships.append(ship)
						need -= 1
						moved = true
			if moved:
				share_out(world, fleet)
				share_out(world, other)
			if theirs.is_empty():
				nation_fleets(nation).erase(other)
				return true
			world.pair_marks[mine] = true
			_stop_here(world, other)
			return true
	return false


## 1.3 0xdb890 (FUN_00116f60), two trade fleets made even (read 2026-12-18). Both fleets' goods go
## into one pool (0xeb8c0). The ships are dealt by hull, brig, corvette, frigate, fluyt, galleon
## (0..4), and within a hull by place, A's ship then B's at each of the ten places, to the two
## halves in turn, the turn passing on each ship taken (0xdb907..0xdb9fa); the first half becomes
## A and the second B. Then A's men, stores and shot are taken into the pool and dealt over A, and
## B's are added and the whole pool dealt over B (0xdba5e..0xdbaa5): 0xeb980 deals from the pool
## without taking from it, so B is dealt both fleets' men, shot and stores, as far as its ships
## take them. Last, the goods fill A first and B takes the rest (0xdbaaa..0xdbacb).
static func split_pair(world: World, fleet: Dictionary, other: Dictionary) -> void:
	var ships: Array = fleet.get("ships", [])
	var theirs: Array = other.get("ships", [])
	var goods := {}
	for group: Array in [ships, theirs]:
		for ship: Dictionary in group:
			for good_id in (ship.get("cargo", {}) as Dictionary).keys():
				goods[good_id] = int(goods.get(good_id, 0)) + int(ship["cargo"][good_id])
			ship["cargo"] = {}
	var halves: Array = [[], []]
	var turn := 0
	for hull in ["brig", "corvette", "frigate", "fluyt", "galleon"]:
		for place in SHIPS_PER_FLEET:
			for group: Array in [ships, theirs]:
				if place < group.size() and str(group[place].get("type", "")) == hull and (halves[turn] as Array).size() < SHIPS_PER_FLEET:
					halves[turn].append(group[place])
					turn ^= 1
	ships.clear()
	ships.append_array(halves[0])
	theirs.clear()
	theirs.append_array(halves[1])
	var pool := {"crew": 0, "provisions": 0, "shot": 0}
	for group: Array in [ships, theirs]:
		for ship: Dictionary in group:
			for key in pool.keys():
				pool[key] = int(pool[key]) + int(ship.get(key, 0))
				ship[key] = 0
		deal_crew(world, group, int(pool["crew"]))
		deal_stock(world, group, "shot", int(pool["shot"]))
		deal_stock(world, group, "provisions", int(pool["provisions"]))
	deal_goods(world, ships, goods)
	deal_goods(world, theirs, goods)


## FUN_0013fde0..FUN_00140050, after ships change fleets (FUN_00117190, the merges): the fleet's
## men, stores, shot and goods are pooled (FUN_0013fe20, FUN_0013ff60) and dealt out again to
## the ships under 100 damage (FUN_00140020): the men by the least crew, then by guns (FUN_00140350),
## the shot by guns (FUN_00140a00), the stores by men (FUN_00140d70), deal_crew and deal_stock.
## Then the goods (FUN_00140050, 1.3 0xeb9b0, deal_goods).
static func share_out(world: World, fleet: Dictionary) -> void:
	var ships: Array = fleet.get("ships", [])
	if ships.size() < 2:
		return
	deal_pool(world, ships, take_pool(ships))


## 1.3 0xeb850 clears the pool, 0xeb890 takes every ship's men, stores and shot into it and
## 0xeb8c0 both cargo slots by good; the ships are left empty.
static func take_pool(ships: Array) -> Dictionary:
	var pool := {"crew": 0, "provisions": 0, "shot": 0, "goods": {}}
	for ship in ships:
		for key in ["crew", "provisions", "shot"]:
			pool[key] = int(pool[key]) + int(ship.get(key, 0))
			ship[key] = 0
		var goods: Dictionary = pool["goods"]
		for good_id in (ship.get("cargo", {}) as Dictionary).keys():
			goods[good_id] = int(goods.get(good_id, 0)) + int(ship["cargo"][good_id])
		ship["cargo"] = {}
	return pool


## 1.3 0xeb980 (the men, shot and stores) and 0xeb9b0 (the goods): a pool dealt out over ships.
static func deal_pool(world: World, ships: Array, pool: Dictionary) -> void:
	if ships.is_empty():
		return
	var crew := int(pool.get("crew", 0))
	var stores := int(pool.get("provisions", 0))
	var shot := int(pool.get("shot", 0))
	var goods: Dictionary = pool.get("goods", {})
	# FUN_00140350 (1.3 0xebc80) deals the men; what no ship takes is dropped.
	deal_crew(world, ships, crew)
	# The shot (0xec200) and the stores (0xec560); what no ship takes is dropped too.
	deal_stock(world, ships, "shot", shot)
	deal_stock(world, ships, "provisions", stores)
	deal_goods(world, ships, goods)


## 1.3 0xeb9b0, the goods of a pool dealt over the ships (read 2026-12-18). Each round takes the
## good with the most loads left (the lowest index on a tie, 0xeb9c0..0xeb9ec) and, over the ships
## in use under 100 damage that hold it or have a slot free, the one with the most free tons
## (0x14d20); a fluyt or galleon with 30 tons free comes first (0xebab3). With under 30 tons free
## anywhere the deal ends. That ship takes the good a load at a time, in the slot that holds it or
## the first free one, until 0x14a80 refuses (over 99 loads, or past the hold, 0x14dc0). Rounds go
## on while the chosen ship had more than 30 tons free. What finds no ship is lost.
static func deal_goods(world: World, ships: Array, goods: Dictionary) -> void:
	for _round in 512:
		var good_id := ""
		var most := 0
		for key: String in _goods_by_index(world, goods):
			if int(goods[key]) > most:
				most = int(goods[key])
				good_id = key
		if good_id == "":
			return
		var best: Dictionary = {}
		var best_free := 0
		var hull: Dictionary = {}
		var hull_free := 0
		for place in mini(ships.size(), SHIPS_PER_FLEET):
			var ship: Dictionary = ships[place]
			if int(ship.get("damage", 0)) >= 100:
				continue
			var held: Dictionary = ship.get("cargo", {})
			# 0xeba32..0xeba6a: a cell of count 0 or of this good, the object not counted (#53).
			if not held.has(good_id) and held.size() >= 2:
				continue
			var free := world.free_tons({"ships": [ship]})
			if free > best_free:
				best_free = free
				best = ship
			if str(ship.get("type", "")) in TRADE_HULLS and free > hull_free:
				hull_free = free
				hull = ship
		if hull_free >= Balance.LOAD_TONS:
			best_free = hull_free
			best = hull
		if best_free < Balance.LOAD_TONS:
			return
		var cargo: Dictionary = best["cargo"]
		var put := 0
		while int(goods[good_id]) > 0 and int(cargo.get(good_id, 0)) < 99 and world.free_tons({"ships": [best]}) >= Balance.LOAD_TONS:
			cargo[good_id] = int(cargo.get(good_id, 0)) + 1
			goods[good_id] = int(goods[good_id]) - 1
			put += 1
		if put == 0 or best_free <= Balance.LOAD_TONS:
			return


## The goods of a pool in the order of their index (the frame, 0..15).
static func _goods_by_index(world: World, goods: Dictionary) -> Array:
	var out: Array = goods.keys()
	out.sort_custom(func(a, b) -> bool: return int((world.goods.get(a, {}) as Dictionary).get("frame", 0)) < int((world.goods.get(b, {}) as Dictionary).get("frame", 0)))
	return out


## 1.3 0xebb70, after a purchase (0xd8bd0, 0x120bb0) and the hands' loading (0x11bdf0, 0x11be50,
## the fleet holder's goods put and take: Commands._share_goods):
## the goods alone are pooled (0xeb850, 0xeb8c0) and dealt again (0xeb9b0); the men, shot and
## stores stay on their ships. The full share-out (share_out, 0xdbd80) is for the merges.
static func share_cargo(world: World, fleet: Dictionary) -> void:
	var ships: Array = fleet.get("ships", [])
	if ships.size() < 2:
		return
	var goods := {}
	for ship: Dictionary in ships:
		for good_id in (ship.get("cargo", {}) as Dictionary).keys():
			goods[good_id] = int(goods.get(good_id, 0)) + int(ship["cargo"][good_id])
		ship["cargo"] = {}
	deal_goods(world, ships, goods)


## FUN_00140350 (1.3 0xebc80, read 2026-12-18): the men of a pool over the fleet's ten places, a
## ship at 100 damage closed from the start. Four rounds, each from a random place (0x84570(10)),
## and each ship's share given in halving steps through 0x14860 (share, then half of it, and so on,
## while the ship took less than its share): a ship that took less than its share is closed.
## 1. To the least crew (0xebc50), a share pool x want / all wants, held to 1..want, again while a
##    pass gave some ship its whole share. 2. The same to the largest of guns x (men per gun + 1),
##    3 x least and least + 30 (0xebbe0). 3. One pass by guns (+6) over the open ships, pool x guns
##    / the guns not yet dealt. 4. An even share, pool / open ships, while men and open ships are
##    left. Last, every ship in place order, closed or not, takes pool / 20 + 1 at a time while one
##    does. Returns the men left, which the share-out drops (0xeb980).
static func deal_crew(world: World, ships: Array, pool: int) -> int:
	var closed: Array[bool] = []
	var open := 0
	for place in SHIPS_PER_FLEET:
		var shut := place >= ships.size() or int(ships[place].get("damage", 0)) >= 100
		closed.append(shut)
		if not shut:
			open += 1
	var least := func(ship: Dictionary) -> int: return int(world.ships.get(str(ship.get("type", "")), {}).get("crew_min", 1))
	var want_least := func(ship: Dictionary) -> int:
		if int(ship.get("damage", 0)) >= 100:
			return 0
		return maxi(0, int(least.call(ship)) - int(ship.get("crew", 0)))
	var want_full := func(ship: Dictionary) -> int:
		if int(ship.get("damage", 0)) >= 100:
			return 0
		var low: int = least.call(ship)
		var per: int = BattleSim.MEN_PER_GUN[clampi(int(ship.get("gun_type", 1)) - 1, 0, 3)]
		return maxi(0, maxi(maxi(int(ship.get("guns", 0)) * (per + 1), low * 3), low + 30) - int(ship.get("crew", 0)))
	# 0x14860 in halving steps: the men the ship took.
	var give := func(ship: Dictionary, share: int) -> int:
		var given := 0
		var step := share
		while step > 0 and given < share:
			if int(ship.get("crew", 0)) + step <= crew_cap(world, ship):
				ship["crew"] = int(ship.get("crew", 0)) + step
				given += step
			step /= 2
		return given
	var wants_least := 0
	var wants_full := 0
	for ship: Dictionary in ships.slice(0, SHIPS_PER_FLEET):
		wants_least += int(want_least.call(ship))
		wants_full += int(want_full.call(ship))
	# Rounds 1 and 2.
	for round_index in 2:
		var first := round_index == 0
		var want: Callable = want_least if first else want_full
		var progress := true
		while pool > 0 and progress and (wants_least if first else wants_full) > 0:
			progress = false
			var start := world._roll(10)
			for k in SHIPS_PER_FLEET:
				var total := wants_least if first else wants_full
				if pool <= 0 or total <= 0:
					continue
				var place := (k + start) % SHIPS_PER_FLEET
				if closed[place]:
					continue
				var asked: int = want.call(ships[place])
				if asked <= 0:
					continue
				var share := clampi(clampi(pool * asked / total, 1, pool), 1, asked)
				var given: int = give.call(ships[place], share)
				pool -= given
				wants_full -= given
				if first:
					wants_least -= given
				if given < share:
					closed[place] = true
					open -= 1
				else:
					progress = true
	# Round 3: one pass by guns.
	var guns := 0
	for place in SHIPS_PER_FLEET:
		if not closed[place]:
			guns += int(ships[place].get("guns", 0))
	if pool > 0 and guns > 0:
		var start := world._roll(10)
		for k in SHIPS_PER_FLEET:
			if pool <= 0 or guns <= 0:
				continue
			var place := (k + start) % SHIPS_PER_FLEET
			if closed[place]:
				continue
			var weight := int(ships[place].get("guns", 0))
			if weight <= 0:
				continue
			var share := clampi(pool * weight / guns, 1, pool)
			guns -= weight
			var given: int = give.call(ships[place], share)
			pool -= given
			if given < share:
				closed[place] = true
				open -= 1
	# Round 4: even shares.
	while pool > 0 and open > 0:
		var start := world._roll(10)
		for k in SHIPS_PER_FLEET:
			if pool <= 0 or open <= 0:
				continue
			var place := (k + start) % SHIPS_PER_FLEET
			if closed[place]:
				continue
			var share := clampi(pool / open, 1, pool)
			var given: int = give.call(ships[place], share)
			pool -= given
			if given < share:
				closed[place] = true
				open -= 1
	# The last pass (0xec175): pool / 20 + 1 at a time, every ship present.
	var took := true
	while pool > 0 and took:
		took = false
		for place in mini(ships.size(), SHIPS_PER_FLEET):
			if pool <= 0:
				continue
			var ship: Dictionary = ships[place]
			var step := pool / 20 + 1
			if int(ship.get("crew", 0)) + step <= crew_cap(world, ship):
				ship["crew"] = int(ship.get("crew", 0)) + step
				pool -= step
				took = true
	return pool


## 1.3 0x14860, which every round of the crew deal (0xebc80) goes through: a ship takes more men
## only up to its most crew by its sails (0x14e40) and 999, and only while its load stays within its hold
## (0x14dc0: what it carries, its guns by their type and half its crew, against 0x14f20). The
## crew deal (deal_crew) asks it in halving steps.
static func crew_cap(world: World, ship: Dictionary) -> int:
	var kind := str(ship.get("type", ""))
	var most := Balance.crew_limit(kind, int(ship.get("sail", 0)))
	if Balance.hull_row(kind).is_empty():
		most = int(world.ships.get(kind, {}).get("crew_max", 1))
	most = mini(most, 999)
	var now := int(ship.get("crew", 0))
	if most <= now:
		return most
	var hold := world.ship_hold_tons(ship)
	var carried := 0
	for amount in (ship.get("cargo", {}) as Dictionary).values():
		carried += int(amount)
	var fits := func(crew: int) -> bool:
		return Balance.fitting_tons(crew, int(ship.get("provisions", 0)), int(ship.get("guns", 0)), int(ship.get("gun_type", 1)), int(ship.get("shot", 0)), carried) <= hold
	if not fits.call(now + 1):
		return now
	var low := now + 1
	var high := most
	while low < high:
		var middle := (low + high + 1) / 2
		if fits.call(middle):
			low = middle
		else:
			high = middle - 1
	return low


## 1.3 0xec200 (the shot, by guns, 1.0 FUN_00140a00) and 0xec560 (the stores, by men, 1.0
## FUN_00140d70), read 2026-12-18: a pool over the fleet's ten places, a ship at 100 damage closed,
## and the weights summed over every ship present, closed or not. 1. While a pass gave some ship
## its whole share, from a random place (0x84570(10)): shares of weight x (pool x 100 / the weights)
## / 100, held to 1..pool, each given in halving steps through the setter (0x14700, 0x14900), a ship
## that took less closed and its weight taken off. 2. Even shares, pool / open ships, while
## stock and open ships are left. 3. Every ship present takes pool / 20 + 1 at a time while one does.
## Returns what is left, which the share-out (0xeb980) and the harbor's buttons drop.
static func deal_stock(world: World, ships: Array, key: String, pool: int) -> int:
	var places := mini(ships.size(), SHIPS_PER_FLEET)
	var by := "guns" if key == "shot" else "crew"
	var closed: Array[bool] = []
	var open := 0
	var total := 0
	for place in SHIPS_PER_FLEET:
		var shut := place >= places
		if not shut:
			total += int(ships[place].get(by, 0))
			shut = int(ships[place].get("damage", 0)) >= 100
			if not shut:
				open += 1
		closed.append(shut)
	var give := func(ship: Dictionary, share: int) -> int:
		var given := 0
		var step := share
		while step > 0 and given < share:
			if stock_fits(world, ship, key, int(ship.get(key, 0)) + step):
				ship[key] = int(ship.get(key, 0)) + step
				given += step
			step /= 2
		return given
	var progress := true
	while pool > 0 and progress and total > 0:
		progress = false
		var per_hundred := pool * 100 / total
		var start := world._roll(10)
		for k in SHIPS_PER_FLEET:
			var place := (start + k) % SHIPS_PER_FLEET
			if closed[place] or pool <= 0:
				continue
			var weight := int(ships[place].get(by, 0))
			if weight <= 0:
				continue
			var share := clampi(weight * per_hundred / 100, 1, pool)
			var given: int = give.call(ships[place], share)
			pool -= given
			if given < share:
				closed[place] = true
				open -= 1
				total -= weight
			else:
				progress = true
	while pool > 0 and open > 0:
		var start := world._roll(10)
		for k in SHIPS_PER_FLEET:
			var place := (start + k) % SHIPS_PER_FLEET
			if closed[place] or open <= 0 or pool <= 0:
				continue
			var share := clampi(pool / open, 1, pool)
			var given: int = give.call(ships[place], share)
			pool -= given
			if given < share:
				closed[place] = true
				open -= 1
	var took := true
	while pool > 0 and took:
		took = false
		for place in places:
			if pool <= 0:
				continue
			var ship: Dictionary = ships[place]
			var step := pool / 20 + 1
			if stock_fits(world, ship, key, int(ship.get(key, 0)) + step):
				ship[key] = int(ship.get(key, 0)) + step
				pool -= step
				took = true
	return pool


## 0x14700 (shot, at most 999) and 0x14900 (stores, at most 65535): the new stock is refused over
## the most, or when it grows while the ship's load passes its hold (0x14dc0).
static func stock_fits(world: World, ship: Dictionary, key: String, value: int) -> bool:
	if value > (Balance.OUTFIT_MAX if key == "shot" else 0xffff):
		return false
	if value <= int(ship.get(key, 0)):
		return true
	var carried := 0
	for amount in (ship.get("cargo", {}) as Dictionary).values():
		carried += int(amount)
	var crew := int(ship.get("crew", 0))
	var provisions := value if key == "provisions" else int(ship.get("provisions", 0))
	var shot := value if key == "shot" else int(ship.get("shot", 0))
	return Balance.fitting_tons(crew, provisions, int(ship.get("guns", 0)), int(ship.get("gun_type", 1)), shot, carried) <= world.ship_hold_tons(ship)


## The harbor's three buttons (1.3 0xcd924, 0xcd964, 0xcd9a4; 1.0 FUN_000d0160, FUN_000d01f0,
## FUN_000d0280) call the deals with no pool: every ship present, a wreck too, gives in all of its
## men, shot or stores first (0xebcd9, 0xec25f, 0xec5bf), and what no ship takes back is lost.
static func spread(world: World, ships: Array, key: String) -> int:
	var pool := 0
	for ship: Dictionary in ships.slice(0, SHIPS_PER_FLEET):
		pool += int(ship.get(key, 0))
		ship[key] = 0
	if key == "crew":
		return deal_crew(world, ships, pool)
	return deal_stock(world, ships, key, pool)


## The course (+0x1cc, +0x1cd = 0) and the mark (+0x254) cleared, as 1.3 does after every merge
## (0xdb650, 0xdb890, 0xdbaf0), fight (0xe3ba0) and change of order (0x15d30). A fleet at sea stays
## where the course had brought it: the lane's point becomes its anchor, as the care warning does
## (World, the stores warning).
static func _stop_here(world: World, fleet: Dictionary) -> void:
	if str(fleet.get("port_id", "")) == "" and (fleet.get("lane", []) as Array).size() >= 2:
		fleet["anchor"] = world.fleet_position(fleet)
	set_mark(fleet, "")
	fleet["dest_id"] = ""
	fleet["lane"] = []
	fleet["segment"] = 0
	fleet["segment_progress"] = 0


## The head of FUN_00011540 (1.3 0xe2452..0xe25d4): a computer's war fleet under 10 ships meets
## the first other war fleet of its nation standing with it (in port, or at sea on its table,
## 0x15cf0; one point and both in port or both at sea, 0x9b600), unless both are marked this
## nation step (0x364db8). It reads no resentment. FUN_00116c30 (0xdb650) then takes the other's
## ships in slot order when the two hold 10 or fewer (BL = 1), else keeps the best 10 by hull
## (galleon, frigate, corvette, brig, fluyt, 0x15f4ac) and leaves the rest to the other. Both
## stop (+0x254 none, the route cleared), a pair still two is marked, and the chooser ends there.
## True when it merged.
static func war_merge(world: World, owner: String, fleet: Dictionary) -> bool:
	if owner == PLAYER or Seats.parked(world, owner) or str(owner) == Planner.PIRATES:
		return false
	var ships: Array = fleet.get("ships", [])
	if ships.size() >= SHIPS_PER_FLEET:
		return false
	var fleets: Array = nation_fleets(world.nations.get(owner, {}))
	var berthed := str(fleet.get("port_id", "")) != ""
	for other: Dictionary in fleets.duplicate():
		var theirs: Array = other.get("ships", [])
		if is_same(other, fleet) or theirs.is_empty():
			continue
		if not berthed and not (fleet.get("met", {}) as Dictionary).has(str(other.get("id", ""))):
			continue
		if (str(other.get("port_id", "")) != "") != berthed or world.point_of(fleet) != world.point_of(other):
			continue
		if int(other.get("role", 0)) != int(fleet.get("role", 0)):
			continue
		if world.pair_marks.has(str(fleet.get("id", ""))) and world.pair_marks.has(str(other.get("id", ""))):
			continue
		if ships.size() + theirs.size() <= SHIPS_PER_FLEET:
			while not theirs.is_empty():
				ships.append(theirs.pop_front())
		else:
			# 0xdb6fe: each hull in turn, slot by slot, this fleet's ship before the other's, into a
			# fleet of 10 (0x15160 refuses the 11th). 0xdb7cf: what is left of this fleet goes to
			# the other's first free slots; 0xdb811: the 10 come back to this fleet.
			var mine: Array = ships.duplicate()
			var others: Array = theirs.duplicate()
			others.resize(SHIPS_PER_FLEET)
			var best: Array = []
			for hull in WAR_MERGE_ORDER:
				for slot in SHIPS_PER_FLEET:
					for group: Array in [mine, others]:
						if slot < group.size() and group[slot] != null and str(group[slot].get("type", "")) == hull and best.size() < SHIPS_PER_FLEET:
							best.append(group[slot])
							group[slot] = null
			for ship: Variant in mine:
				if ship != null:
					others[others.find(null)] = ship
			ships.clear()
			ships.append_array(best)
			theirs.clear()
			theirs.append_array(others.filter(func(ship: Variant) -> bool: return ship != null))
		share_out(world, fleet)
		_stop_here(world, fleet)
		if theirs.is_empty():
			fleets.erase(other)
			return true
		share_out(world, other)
		_stop_here(world, other)
		world.pair_marks[str(fleet.get("id", ""))] = true
		world.pair_marks[str(other.get("id", ""))] = true
		return true
	return false


## 1.3 0x15f4ac, FUN_00116c30's hull order for a fleet not of the trade order (brig 0, corvette 1,
## frigate 2, fluyt 3, galleon 4).
const WAR_MERGE_ORDER: Array[String] = ["galleon", "frigate", "corvette", "brig", "fluyt"]


## FUN_0010fc60: a computer of the second temper, over 16 war fleets, over 20 fit hulls for sale,
## over 5000000 gold and more than 6 ships to a fleet, stops weighing the odds against ports.
static func no_holds(world: World, owner: String) -> bool:
	var nation: Dictionary = world.nations.get(owner, {})
	if nation.is_empty() or owner == Planner.PIRATES or int(nation.get("temper", 0)) == 0:
		return false
	var count := Planner.fleet_count(nation_fleets(nation), Planner.ORDER_WAR)
	if count <= 16 or int(nation.get("gold", 0)) <= 5000000:
		return false
	var hulls := 0
	for port in world.ports:
		for hull in Balance.YARD_HULLS:
			if hull != "fluyt" and hull_for_sale(port, owner, hull, world):
				hulls += 1
	var ships := 0
	for fleet in nation_fleets(nation):
		ships += (fleet.get("ships", []) as Array).size()
	return hulls > 20 and ships / count > 6


## FUN_00011540's sea loop: the first fleet of another nation in sight (FUN_001037b0,
## the lookout range) that it may attack with odds above 14. 1.3's hunt (0xe26f3, 0xe2db4) asks
## 0xd62d0 first. For a computer that is its table +0x1e7 (0x15cf0), which the remake reads as the
## look-out range. For a human (0xd630c..0xd634d, issue #41) it is a fleet not on that table, the
## fleet's "met" (World.look_out), standing on its very point with the hunter at sea (0x9abc0). So a
## human's fleet finds its prey in the call after its move, before the look-out has met it.
static func war_target_fleet(world: World, owner: String, fleet: Dictionary, least_odds: int = 14) -> Dictionary:
	var at := world.fleet_position(fleet)
	var human := owner == PLAYER
	if human and str(fleet.get("port_id", "")) != "":
		return {}
	var met: Dictionary = fleet.get("met", {})
	var point := world.point_of(fleet)
	for side in _fleet_sides(world):
		var other := str(side[0])
		if other == owner:
			continue
		for target in side[1]:
			if (target.get("ships", []) as Array).is_empty() or str(target.get("id", "")) == str(fleet.get("declined", "")):
				continue
			if human:
				if met.has(str(target.get("id", ""))) or world.point_of(target) != point:
					continue
			else:
				var spot := world.fleet_position(target)
				if maxf(absf(at.x - spot.x), absf(at.y - spot.y)) > World.LOOKOUT_RANGE:
					continue
			if may_attack_fleet(world, owner, fleet, other, target) and odds(world, owner, fleet, target) > least_odds:
				return {"owner": other, "fleet": target}
	return {}


## FUN_00012cb0 → FUN_00025de0: the battle, then its outcome (World.fight_battle). A
## battle with the player in it waits for the pre-battle screen when the game shows one.
## A fight fought (0xe3ba0 true) clears the attacker's course and mark, and the target's when it has
## an order (0xe274c..0xe278e, the privateers' 0xe2e16.., the pirates' 0xe3608..).
static func engage(world: World, owner: String, fleet: Dictionary, foe: Dictionary) -> BattleSim:
	var entry := {"owner": owner, "fleet": fleet, "target": foe["fleet"], "target_owner": str(foe["owner"])}
	if owner == PLAYER:
		world.offer_attack(entry)
		return null
	var battle := world.call_battle(entry)
	if battle != null:
		_stop_here(world, fleet)
		var target: Dictionary = foe["fleet"]
		if int(target.get("role", 0)) != 0 or str(foe["owner"]) == Planner.PIRATES:
			_stop_here(world, target)
	return battle


## FUN_001134e0, the odds against a port, 0..500. The defence is the owner's fleets lying there
## / 20, plus the fort's manned guns while it stands fit (FUN_00113480 is 0), scaled by the
## attacker's +0x3038. The attack is the fleet's guns: with a fit fort only the ships
## FUN_00112fb0 passes. No defence gives 500.
static func port_odds(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> int:
	var guard: int = 0
	var held_by := str(port.get("owner", ""))
	for side in _fleet_sides(world):
		if str(side[0]) == held_by:
			for other in side[1]:
				if str(other.get("port_id", "")) == str(port["id"]):
					guard += fleet_guns(other)
	guard /= 20
	var fort := fort_manned(port)
	var attack := 0
	if BattleSim.fort_beaten(port) == 0:
		guard += fort
		for ship in fleet.get("ships", []):
			if _storms(world, ship, fort):
				attack += servable_guns(ship)
	else:
		attack = fleet_guns(fleet)
	var against := _share(world, owner) * guard / 100
	if against == 0:
		return 500 if attack > 0 else 0
	return clampi(attack / against, 0, 500)


## FUN_000d1df0: the fort guns the garrison can serve. Port byte 0 is 0..3, one below a ship's.
static func fort_manned(port: Dictionary) -> int:
	return mini(int(port.get("fort_cannons", 0)), int(port.get("fort_garrison", 0)) / Balance.gun_crew(int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE)) + 1))


## Nation +0x3038. FUN_000d6ae0: a human's is 100.
static func _share(world: World, owner: String) -> int:
	return 100 if owner == PLAYER else int((world.nations.get(owner, {}) as Dictionary).get("strength", ODDS_SHARE[clampi(world.difficulty, 0, 4)]))


## FUN_00112fb0: a ship fit to storm a fort of so many guns, by the fort's tier: the most damage,
## the leaks under the limit, the men over the least crew. All need shot and FUN_0010c040, a pace of 1.
static func _storms(world: World, ship: Dictionary, fort: int) -> bool:
	var spec: Dictionary = world.ships.get(str(ship.get("type", "")), {})
	if servable_guns(ship) <= 0 or _speed_of(spec, ship) < 1.0:
		return false
	if fort <= 0:
		return true
	var tier := 0 if fort <= 2 else 1 if fort <= 4 else 2 if fort <= 6 else 3 if fort <= 8 else 4
	var leaks := int(spec.get("leak_max", 3)) - (fort if tier == 0 else STORM_LEAKS[tier])
	return int(ship.get("damage", 0)) <= STORM_DAMAGE[tier] and int(ship.get("leaks", 0)) < leaks and int(ship.get("crew", 0)) >= int(spec.get("crew_min", 0)) + 10 * (tier + 1) and int(ship.get("shot", 0)) > 0


static func _speed_of(spec: Dictionary, ship: Dictionary) -> float:
	return Balance.passage_speed(int(spec.get("speed", 0)), int(ship.get("crew", 0)), int(spec.get("crew_min", 1)), int(spec.get("crew_max", 1)), int(ship.get("leaks", 0)), int(spec.get("leak_max", 1)), int(ship.get("damage", 0)), 0, int(ship.get("sail", 0)))


## FUN_00113660: would the fleet take the port? A fleet there at odds under 13 says no. A fort of
## 8 scaled guns or more falls to a plain count: the fit ships' guns over its guns x 20 x what is
## left of it. A smaller one is played out ship by ship with the battle's tables. Each ship
## trades shots until it or the fort gives way. Its guns and the fort's are not recounted as men
## fall, because FUN_000d3de0 and FUN_000d1df0 read the real ship and port, not the running figures.
static func fort_falls(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> bool:
	if _guarded(world, owner, fleet, port):
		return false
	var manned := fort_manned(port)
	var fort := _share(world, owner) * manned / 100
	var damage := int(port.get("fort_damage", 0))
	if fort >= 8:
		var guns := 0
		for ship in fleet.get("ships", []):
			if _storms(world, ship, manned):
				guns += servable_guns(ship)
		return guns > (100 - damage) * fort * 20 / 100
	var garrison := int(port.get("fort_garrison", 0))
	var row := clampi(int(port.get("fort_level", 0)), 0, 11)
	var fort_kind := clampi(int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE)), 0, 3)
	var zones: Array = BattleSim.FORT_ZONES_LUCKY if (maxi(0, Balance.nation_index(owner)) + world.price_word + 2) % 5 == 0 else BattleSim.FORT_ZONES
	for ship in fleet.get("ships", []):
		if not _storms(world, ship, manned):
			continue
		var spec: Dictionary = world.ships.get(str(ship.get("type", "")), {})
		var hurt := int(ship.get("damage", 0))
		var leaks := int(ship.get("leaks", 0))
		var crew := int(ship.get("crew", 0))
		var kind := clampi(int(ship.get("gun_type", 1)) - 1, 0, 3)
		var guns := servable_guns(ship) / 2
		while hurt < 100 and leaks < int(spec.get("leak_max", 3)) and crew > int(spec.get("crew_min", 0)) and damage < 99 and garrison > 15 and guns > 0 and fort > 0:
			for shot in range(1, maxi(guns, fort) + 1):
				if shot <= fort:
					var zone := _fort_zone(world, zones)
					if zone < 4:
						hurt += int(BattleSim.DAMAGE_HIT[zone][fort_kind])
						crew -= int(BattleSim.CREW_HIT[zone][fort_kind])
						if zone == 3:
							leaks += 1
				if shot <= guns and world._roll(255) >= BattleSim.TOWN_ZONE:
					damage += int(BattleSim.FORT_HIT[row][kind])
					garrison -= world._roll(int(BattleSim.GARRISON_HIT[row][kind])) + 1
	return damage >= 99 or garrison < 16 or fort == 0


## FUN_001131f0: the zone of a fort's shot, 4 for a miss.
static func _fort_zone(world: World, limits: Array) -> int:
	var roll := world._roll(255)
	for zone in limits.size():
		if roll < int(limits[zone]):
			return 4 if zone == 0 else 4 - zone
	return 0


## 1.3 0xd6360, read 2026-12-19: a computer's fleet always may attack; a human's (0x948c0) only with
## the switch [0x364db4] (World.sea_attack, set only for the chooser after the move, 0x8fd3c) and
## while it lies at sea (+0x24c clear). Its callers are the care step (0xe1791), the war chooser's
## attack from the sea (0xe290d) and the pirates' (0xe3805). The hunt at sea takes 0xd62d0 instead.
static func switch_lets(world: World, owner: String, fleet: Dictionary) -> bool:
	if not Planner.human(world, owner) and not bool((world.nations.get(owner, {}) as Dictionary).get("human", false)):
		return true
	return world.sea_attack and str(fleet.get("port_id", "")) == ""


## 1.3 0xb0b50's port branch (0xb0d3c..0xb0dea, read 2026-12-19; 1.0 FUN_00113e20): not a fleet
## waiting (+0x24e) or berthed (+0x24c); not its own port; not the pirates against their fleet's master
## (+0x256); a nation that is not a human in play (0x948c0) must pass 0xb09b0 (4 guns or more,
## 0x15630, and a ship in use whose pace 0x9a2e0 is above 0 whole knots); and not a peace partner's
## (+0x3042) unless it is the pirates. A human's fleet has no gun test here. The remake had asked
## every owner for more than 3 guns and no pace.
static func may_attack_port(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> bool:
	if bool(fleet.get("stranded", false)) or str(fleet.get("port_id", "")) != "":
		return false
	var held_by := str(port.get("owner", ""))
	if held_by == owner:
		return false
	if owner == Planner.PIRATES and held_by == str(fleet.get("master", Planner.PIRATES)):
		return false
	var human := Planner.human(world, owner) or bool((world.nations.get(owner, {}) as Dictionary).get("human", false))
	if not human and not _may_fight(world, fleet):
		return false
	return owner == Planner.PIRATES or not Diplomacy.has(world, owner, "peace", held_by)


## 1.3 0xb09b0 for a computer's fleet: 4 guns or more (0x15630) and a ship in use whose pace in
## whole knots (0x9a2e0) is above 0.
static func _may_fight(world: World, fleet: Dictionary) -> bool:
	if fleet_guns(fleet) < 4:
		return false
	for ship: Dictionary in fleet.get("ships", []):
		if int(world.ship_pace(ship)) > 0:
			return true
	return false


## FUN_00012cb0 → FUN_00026390: the port battle and its outcome. Fleet +0x255 records
## the attack, 2 when the fort was beaten (FUN_00113480).
static func siege(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> BattleSim:
	var entry := {"owner": owner, "fleet": fleet, "port": port, "port_owner": str(port.get("owner", "neutral"))}
	if owner == PLAYER:
		world.offer_attack(entry)
		return null
	return world.call_battle(entry)


## FUN_00111d50 for a computer: the sub-choosers in the order the fleet's size and the temper set.
## The port by odds (FUN_00111300) is worked out first and handed to the later choosers.
static func war_port(world: World, owner: String, fleet: Dictionary, fill: Dictionary) -> Dictionary:
	var by_odds := odds_port(world, owner, fleet, fill)
	var pick := {}
	# The human branch (+0x3034): FUN_00110ed0, FUN_00111790, then the nearest of all.
	if owner == PLAYER:
		pick = attack_port(world, owner, fleet, fill)
		if pick.is_empty():
			pick = stage_port(world, owner, fleet, fill, by_odds)
		return pick if not pick.is_empty() else _nearest_entry(world, owner, fleet, fill, {})
	if (fleet.get("ships", []) as Array).size() < 5:
		pick = defend_port(world, owner, fleet, fill)
		if pick.is_empty():
			pick = stage_port(world, owner, fleet, fill, by_odds)
		if pick.is_empty():
			pick = attack_port(world, owner, fleet, fill)
	else:
		var first_attack := int(world.nations.get(owner, {}).get("temper", 0)) != 0
		pick = attack_port(world, owner, fleet, fill) if first_attack else defend_port(world, owner, fleet, fill)
		if pick.is_empty():
			pick = defend_port(world, owner, fleet, fill) if first_attack else attack_port(world, owner, fleet, fill)
		if pick.is_empty():
			pick = stage_port(world, owner, fleet, fill, by_odds)
	if pick.is_empty():
		pick = gather_port(world, owner, fleet, fill, by_odds)
	if pick.is_empty():
		pick = by_odds
	if pick.is_empty():
		pick = forward_port(world, owner, fleet, fill, by_odds)
	if pick.is_empty():
		pick = _nearest_entry(world, owner, fleet, fill, by_odds)
	return pick


## FUN_000d5a00 (1.3 0x15530, read 2026-12-18): the fleet's weeks of stores, the stores of its ships
## in use over their men (0x15420), held to 0..99 (0x843e0); 0 with no stores, 99 with no men. The
## remake had no cap and gave an empty fleet 99.
static func stores_weeks(fleet: Dictionary) -> int:
	var hands := 0
	var food := 0
	for ship in fleet.get("ships", []):
		hands += int(ship.get("crew", 0))
		food += int(ship.get("provisions", 0))
	if food <= 0:
		return 0
	return 99 if hands <= 0 else clampi(food / hands, 0, 99)


## FUN_0010c020 (1.3 0x9a290): the way in weeks, steps / speed over the map's Scale (0x9a2a9),
## cut to a whole number (0x938a0 runs frndint under rounding control 11, toward zero) and at
## least 1 (0x84440); 99 with no speed. Every caller (the care step 0xe16d7, 0x122280, 0x122bc0,
## 0x122cf0, 0x1235a0, 0x123aa0, 0x123c40, 0x123e00, 0x9a270) passes 0x9a450 (1.0 FUN_0010c1b0,
## read 2026-12-18): from 99, the least over the ships in use of 0x9a2e0, the pace 0x9a300 / 10 in
## whole knots, which takes no wind (World.calm_pace). The remake had taken World.fleet_speed, the
## pace times the local wind's curve (FUN_0010c330, 0.05 to 1), so in a calm or a storm a port a
## few cells off lay 20 to 99 weeks away: the care step passed over the ports the fleet could
## enter and made for the nearest of all, which it then attacked (seed 21 with the trace's tempers:
## the pirates took Cadiz at 34 weeks to Napoli, France's traders Fort James at 24 weeks to El
## Mina), and the pirates could reach only the ports beside them (_pirate_target).
static func _way_weeks(world: World, fleet: Dictionary, steps: int) -> int:
	var speed := 99
	if not (fleet.get("ships", []) as Array).is_empty():
		speed = mini(int(world.calm_pace(fleet)), 99)
	if speed <= 0:
		return 99
	return maxi(int(steps / float(speed) / Balance.map_scale), 1)


## FUN_0010c020 under two thirds of the stores.
static func _stores_reach(world: World, fleet: Dictionary, steps: int) -> bool:
	return _way_weeks(world, fleet, steps) < stores_weeks(fleet) * 2 / 3


## FUN_0010fd80: a port wants a guard when its fort is weak (no fort, under 4 cannons, damage over
## 40) or it is among the owner's few weakest, and no other war fleet of over 3 ships and at
## least ten guns a fort cannon stands there.
static func wants_guard(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> bool:
	var cannons := int(port.get("fort_cannons", 0))
	var lower := 0
	var own := 1
	var neutral := 0
	if cannons >= 4 and int(port.get("fort_damage", 0)) <= 40:
		own = 0
		if owner != Planner.PIRATES:
			for other in world.ports:
				if str(other.get("owner", "")) == "neutral":
					if int(other.get("fort_cannons", 0)) < cannons:
						neutral += 1
				elif str(other.get("owner", "")) == owner:
					own += 1
					if int(other.get("fort_cannons", 0)) <= cannons:
						lower += 1
	if lower >= 5 or lower >= own or neutral >= 9:
		return false
	for other in nation_fleets(world.nations.get(owner, {})):
		if other == fleet or int(other.get("role", 0)) != Planner.ORDER_WAR:
			continue
		if str(other.get("port_id", "")) == str(port["id"]) and (other.get("ships", []) as Array).size() > 3 and fleet_guns(other) >= cannons * 10:
			return false
	return true


## FUN_00111690: the nearest own port within 140 that wants a guard and lies in the stores' reach.
static func defend_port(world: World, owner: String, fleet: Dictionary, fill: Dictionary) -> Dictionary:
	var pick := {}
	var best := 0x7fffffff
	for port in world.ports:
		if str(port.get("owner", "")) != owner or not wants_guard(world, owner, fleet, port):
			continue
		var steps := int(fill.get(str(port["id"]), 600))
		if steps < 140 and _stores_reach(world, fleet, steps) and steps < best:
			best = steps
			pick = port
	return pick


## FUN_00111790, under 10 ships: a yard of its own or a neutral town near the port it has in mind,
## or else near the nearest foreign port. The weight is (24 − the sum of 1 + slot over the hulls
## for sale, without slot 3), or 1 close by, × (chop(way ^ 1.5) + 1), lowest first. A port
## farther from the goal than the goal is from the fleet adds that distance to the way.
## 1.3 0x122df0..0x122e1e (1.0 FUN_00111790): with no goal the yard stop measures from a foreign
## port; a peace partner's is passed over only by a human nation, a cooperation partner's always.
static func stage_reference(world: World, owner: String, held: String) -> bool:
	if held == owner:
		return false
	if owner == Planner.PIRATES:
		return true
	if owner == PLAYER and Diplomacy.has(world, owner, "peace", held):
		return false
	return not Diplomacy.has(world, owner, "coop", held)


static func stage_port(world: World, owner: String, fleet: Dictionary, fill: Dictionary, goal: Dictionary) -> Dictionary:
	if (fleet.get("ships", []) as Array).size() >= 10:
		return {}
	var nation: Dictionary = world.nations.get(owner, {})
	var base := goal
	var limit := int(fill.get(str(goal.get("id", "")), 600))
	if base.is_empty():
		for port in world.ports:
			if not stage_reference(world, owner, str(port.get("owner", ""))):
				continue
			var way := int(fill.get(str(port["id"]), 600))
			if way < limit:
				limit = way
				base = port
	if base.is_empty():
		return {}
	var pick := {}
	var best := limit
	for port in world.ports:
		var held := str(port.get("owner", ""))
		if str(port["id"]) == str(base["id"]) or not bool(port.get("has_shipyard", false)) or (held != owner and held != "neutral"):
			continue
		if not may_enter(port, owner, nation) or _same_order_bound(nation, fleet, str(port["id"])):
			continue
		var steps := int(fill.get(str(port["id"]), 600))
		var apart := world.sea_distance(str(base["id"]), str(port["id"]))
		if steps >= 600 or apart >= 600 or not _stores_reach(world, fleet, steps):
			continue
		var sum := 0
		for slot in STAGE_HULLS.size():
			if slot != 3 and hull_for_sale(port, owner, STAGE_HULLS[slot], world):
				sum += slot + 1
		if sum <= 0:
			continue
		var weight := 24 - sum
		if apart > limit:
			steps += apart
		elif steps < 14:
			weight = 1
		weight *= chopped_power(steps, 1.5) + 1
		if weight < best or pick.is_empty():
			best = weight
			pick = port
	return pick


## FUN_00111c10, under 10 ships and with at most two war fleets: the port it has in mind when that
## is its own yard, else its nearest yard.
static func gather_port(world: World, owner: String, fleet: Dictionary, fill: Dictionary, goal: Dictionary) -> Dictionary:
	if (fleet.get("ships", []) as Array).size() >= 10:
		return {}
	if Planner.fleet_count(nation_fleets(world.nations.get(owner, {})), Planner.ORDER_WAR) > 2:
		return {}
	if bool(goal.get("has_shipyard", false)) and str(goal.get("owner", "")) == owner:
		return goal
	var pick := {}
	var best := 600
	for port in world.ports:
		if bool(port.get("has_shipyard", false)) and str(port.get("owner", "")) == owner:
			var steps := int(fill.get(str(port["id"]), 600))
			if steps < best:
				best = steps
				pick = port
	return pick


## FUN_00111ad0: the farthest port it may enter under 600 from which a foreign port beyond its
## reach comes within 600.
static func forward_port(world: World, owner: String, _fleet: Dictionary, fill: Dictionary, goal: Dictionary) -> Dictionary:
	var nation: Dictionary = world.nations.get(owner, {})
	var pick := {}
	var best := 0
	for port in world.ports:
		var steps := int(fill.get(str(port["id"]), 600))
		if not may_enter(port, owner, nation) or steps >= 600 or steps <= best:
			continue
		for other in world.ports:
			if str(other["id"]) == str(goal.get("id", "")) or str(other["id"]) == str(port["id"]) or str(other.get("owner", "")) == owner:
				continue
			if int(fill.get(str(other["id"]), 600)) >= 600 and world.sea_distance(str(port["id"]), str(other["id"])) < 600:
				best = steps
				pick = port
				break
	return pick


## The end of FUN_00111d50: the nearest port it may enter (FUN_0010c9a0, FUN_0010e6d0).
static func _nearest_entry(world: World, owner: String, _fleet: Dictionary, fill: Dictionary, goal: Dictionary) -> Dictionary:
	var nation: Dictionary = world.nations.get(owner, {})
	var pick := {}
	var best := 600
	for port in world.ports:
		var steps := int(fill.get(str(port["id"]), 600))
		if str(port["id"]) != str(goal.get("id", "")) and may_enter(port, owner, nation) and steps < best:
			best = steps
			pick = port
	return pick


## FUN_00108ce0: another fleet of the same order is bound for the port.
static func _same_order_bound(nation: Dictionary, fleet: Dictionary, port_id: String) -> bool:
	for other in nation_fleets(nation):
		if other != fleet and int(other.get("role", 0)) == int(fleet.get("role", 0)) and marked_id(other) == port_id:
			return true
	return false


## FUN_0010fef0 (1.3 0x121110): the human resented most (0x19b50, humans only), else the other
## country with the fewest ports under 40.
static func chosen_enemy(world: World, owner: String) -> String:
	# FUN_0010fef0 (FUN_00109be0): a human's fleets have none.
	if Planner.human(world, owner):
		return ""
	var foe := world.worst_human_foe(owner)
	if foe != "":
		return foe
	# Else the country of 0..3, other than itself and in play or not, holding the fewest ports
	# under 40 (0x12111a), the first on a tie.
	var fewest := 40
	var mine := Balance.nation_index(owner)
	for index in 4:
		if index == mine:
			continue
		var other := Balance.owner_for(index)
		var held := 0
		for port in world.ports:
			if str(port.get("owner", "")) == other:
				held += 1
		if held < fewest:
			fewest = held
			foe = other
	return foe


## FUN_00110ed0 (1.3 0x122280), the port to attack: not its own, no cooperation partner's, for a
## human nation no peace partner's, known, under 600, no other
## fleet of the order bound there. The nation's and neutral ports must be over 30 % of all, or the
## way within 2/3 of the stores. The fort fight FUN_00113660 is stood in for by the fort's manned
## guns against 2/3 of the fleet's, after its first test: a fleet lying there at odds under 13
## rules the port out. The score is (the port's value + 500000) / (fort guns + 1) / ((100 - fort
## damage) / 8 + 1) / chop(way ^ 1.4), doubled with a yard, for the chosen enemy (FUN_0010fef0)
## and, for a computer nation, when the owner is falling behind (FUN_001089f0), and an eighth for a
## peace partner (read in 1.3 on 2026-12-19; the remake had passed over every peace partner's port,
## scored a trade partner's down and had no cooperation test). The
## value is the stock of its products (FUN_001092d0) under 150000 gold, else its sites' value
## (FUN_001091d0). The port by odds, FUN_00111300, is odds_port.
static func attack_port(world: World, owner: String, fleet: Dictionary, fill: Dictionary) -> Dictionary:
	var nation: Dictionary = world.nations[owner]
	var known: Array = nation.get("known", [])
	var best := 0
	var pick: Dictionary = {}
	var best_human := 0
	var human_pick: Dictionary = {}
	var enemy := chosen_enemy(world, owner)
	var human := bool(nation.get("human", false)) or Planner.human(world, owner)
	var held_share := 0
	for port in world.ports:
		if str(port.get("owner", "")) == owner or str(port.get("owner", "")) == "neutral":
			held_share += 1
	held_share = held_share * 100 / maxi(1, world.ports.size())
	for port in world.ports:
		var held_by := str(port.get("owner", ""))
		if held_by == owner or str(port["id"]) not in known or str(port["id"]) == str(fleet.get("declined", "")):
			continue
		# 0x110fd8: not the port the fleet lies in (+0x24c), which it could never leave to attack.
		if str(port["id"]) == str(fleet.get("port_id", "")):
			continue
		# 1.3 0x12256d..0x122584: a peace partner's port (+0x3042) is passed over by a human nation
		# (+0x3034) only; a computer's scores it down below (0xb0b50 then refuses the attack).
		if human and Diplomacy.has(world, owner, "peace", held_by):
			continue
		# 0x1225f4..0x122603: a cooperation partner's port (+0x3046) is passed over.
		if Diplomacy.has(world, owner, "coop", held_by):
			continue
		var steps := int(fill.get(str(port["id"]), 600))
		if steps >= 600:
			continue
		var fort_guns := fort_manned(port)
		if _same_order_bound(nation, fleet, str(port["id"])) or (held_share <= 30 and not _stores_reach(world, fleet, steps)):
			continue
		if not fort_falls(world, owner, fleet, port):
			continue
		# 0x110fe8: the port the fleet lies off at sea (EBX from FUN_00111d50) is taken at once.
		if str(fleet.get("port_id", "")) == "" and world.point_of(fleet) == Vector2i(Vector2(port.get("water", Vector2.ZERO)).floor()):
			return port
		var value := _port_loot(world, port) if int(nation.get("gold", 0)) < 150000 else Planner.town_output(world, port)
		var score := (value + 500000) / (fort_guns + 1) / ((100 - int(port.get("fort_damage", 0))) / 8 + 1)
		score /= maxi(1, chopped_power(steps, 1.4))
		if bool(port.get("has_shipyard", false)):
			score *= 2
		if held_by == enemy:
			score *= 2
		# 0x122367..0x1223a0, 0x1224c5..0x1224dc: a computer nation doubles the score of a country
		# falling behind (0x11e070, for countries 0..3, the human too); for a human nation the table is
		# all zero.
		if not human and Balance.nation_index(held_by) < 4 and Diplomacy.falling_behind(world, held_by):
			score *= 2
		# 0x1224de..0x1224ef: a peace partner's (+0x3042) score is divided by 8.
		if Diplomacy.has(world, owner, "peace", held_by):
			score >>= 3
		if score > best or pick.is_empty():
			best = score
			pick = port
		if held_by == PLAYER and (score > best_human or human_pick.is_empty()):
			best_human = score
			human_pick = port
	if not human_pick.is_empty() and not human and _goes_for_human(world, owner):
		return human_pick
	return pick


## 1.3 0x1227c0 (1.0 FUN_00111300), the port by odds (read 2026-12-18). None while the nation holds
## every port, or while the fleet mans under 75 % of its gun ports (0x14810 x 100 / 0x14e00). Each
## port not its own, known (0x13780), with fewer than the limit of the same order's fleets bound
## there (0x11e390; the limit 20 without holds, else the war fleets over the ports not held, 2..20),
## not the port the fleet lies in, not a cooperation partner's (+0x3046), and under 600 away: the
## odds (0xb0430) must pass 12 unless no holds are barred. The score is odds << 13 over the chopped
## way^1.2 (0x3ff3333333333333 = 1.2, 0xb693a, 0x938a0), doubled when another fleet of the order is
## bound there (0x11e2c0), when the owner falls behind (0x11e070, not asked for a human nation) and
## when the owner is the chosen enemy (0x121110), and >> 3 for a peace partner (+0x3042), whose
## ports a human nation passes over. The best score wins, the first on a tie.
static func odds_port(world: World, owner: String, fleet: Dictionary, fill: Dictionary) -> Dictionary:
	var nation: Dictionary = world.nations[owner]
	var known: Array = nation.get("known", [])
	var waved := no_holds(world, owner)
	var foreign_ports := world.ports.size() - world.ports_held(owner)
	if foreign_ports <= 0:
		return {}
	var ports := 0
	for ship: Dictionary in fleet.get("ships", []):
		ports += int(ship.get("guns", 0))
	if ports <= 0 or manned_guns(fleet) * 100 / ports < 75:
		return {}
	var human := Planner.human(world, owner) or bool(nation.get("human", false))
	var limit := 20 if waved else clampi(Planner.fleet_count(nation_fleets(nation), Planner.ORDER_WAR) / foreign_ports, 2, 20)
	var enemy := chosen_enemy(world, owner)
	var best := -0x80000000
	var pick: Dictionary = {}
	for port: Dictionary in world.ports:
		var held_by := str(port.get("owner", ""))
		var port_id := str(port["id"])
		if held_by == owner:
			continue
		var peace := Diplomacy.has(world, owner, "peace", held_by)
		if peace and human:
			continue
		if port_id not in known or port_id == str(fleet.get("declined", "")):
			continue
		if _bound_for_count(nation, fleet, port_id) >= limit:
			continue
		if port_id == str(fleet.get("port_id", "")):
			continue
		if Diplomacy.has(world, owner, "coop", held_by):
			continue
		var steps := int(fill.get(port_id, 600))
		if steps >= 600:
			continue
		var chance := port_odds(world, owner, fleet, port)
		if chance <= 12 and not waved:
			continue
		var score := chance << 13
		var way := chopped_power(steps, 1.2)
		if way > 0:
			score /= way
		if _same_order_bound(nation, fleet, port_id):
			score *= 2
		if not human and Balance.nation_index(held_by) < 4 and Diplomacy.falling_behind(world, held_by):
			score *= 2
		if held_by == enemy:
			score *= 2
		if peace:
			score >>= 3
		if score > best or pick.is_empty():
			best = score
			pick = port
	return pick


## The end of FUN_00110ed0: from level 3 the human's best port wins while the human leads
## (FUN_00108970 asks about the port's owner). At level 4 it also wins when the human holds more
## than 5 ports and over 3 more than this nation.
static func _goes_for_human(world: World, owner: String) -> bool:
	if world.difficulty >= 3 and PortAI.is_leading(world, PLAYER):
		return true
	var held := world.ports_held(PLAYER)
	return world.difficulty == 4 and held > 5 and held > world.ports_held(owner) + 3


static func _guarded(world: World, owner: String, fleet: Dictionary, port: Dictionary) -> bool:
	var held_by := str(port.get("owner", ""))
	if Balance.nation_index(held_by) > 3:
		return false
	for side in _fleet_sides(world):
		if str(side[0]) == held_by:
			for other in side[1]:
				if str(other.get("port_id", "")) == str(port["id"]) and odds(world, owner, fleet, other) < 13:
					return true
	return false


static func _port_loot(world: World, port: Dictionary) -> int:
	var total := 0
	for good_id in (port.get("produces", []) as Array).slice(0, 2):
		var good: Dictionary = world.goods.get(good_id, {})
		total += Balance.goods_price(int(good.get("base_price", 0)), world.price_word) * world.all_stock(port, str(good_id))
	return total


## The nation's fleet has nowhere to go and is broken up (FUN_00106480, FUN_000d51d0). The
## human's fleet keeps its ships; its order is dropped and the player told.
static func _break_up(world: World, nation: Dictionary, fleet: Dictionary) -> void:
	if not bool(nation.get("human", false)):
		nation_fleets(nation).erase(fleet)
		return
	_set_order(fleet, 0)
	fleet["waiting"] = false
	world.post_report(World.fleet_said(fleet, "The fleet"), ["ui", "We can find nothing more to do under our orders and await yours, sir!"])


## FUN_00012a20 for the human's fleets: the round loop at 0xabbf7 runs the same choosers on
## each fleet with an order that is not waiting, with 0x2132f0 set (FUN_00103850 then lets
## a human fleet choose any port). The handbook (2, 4.3): the order starts once a route
## the player set is done, and the officers fit the fleet out themselves. The remake lends
## the choosers a nation record made of the player's gold, known ports, fleets and treaties,
## and books the gold they spent or earned. The fleet's plank order is `task`:
## 1 explore, 2 trade, 3 war, 4 privateer, 5 piracy, 6 patrol.
## This runs phase 0 for every human fleet at once; World.tick_step runs it a fleet at a time,
## before that fleet's move (player_phase0, then World._player_moves).
static func player_orders(world: World) -> void:
	for fleet in world.fleets.duplicate():
		if world.fleets.has(fleet):
			player_phase0(world, fleet)


## Phase 0 of a human's fleet (1.3 0x8fc15..0x8fc47): a fleet with an order that is not waiting
## (+0x24e) runs the dispatcher 0xe3910 and then the care step 0xe1470, before it moves. The care
## step's attack needs the switch (0xd6360, switch_lets), which is off here, so a human's fleet
## lying on its nearest port waits there instead (0xe1798 → 0xe16be). The remake had moved the
## human's fleets first and run the chooser and the care step after the move, once a step.
static func player_phase0(world: World, fleet: Dictionary) -> void:
	var task := int(fleet.get("task", 0))
	if task <= 0 or (fleet.get("ships", []) as Array).is_empty():
		return
	if task == ORDER_PATROL and str(fleet.get("port_id", "")) == "":
		patrol_watch(world, PLAYER, fleet)
	if bool(fleet.get("stranded", false)):
		return
	_player_call(world, fleet, true)


## Phase 1 of a human's fleet, after each call of the move 0x8e270 that returned 1 (1.3 0x8fd24..
## 0x8fd5a: 0x948c0, the fleet not waiting): the dispatcher again, with the switch [0x364db4] set
## (World.sea_attack) so that the war chooser may attack the port it lies on from the sea (0xe290d).
## No care step. The arrival 0x8dca0 comes after it (0x8fe19).
static func player_after_move(world: World, fleet: Dictionary) -> void:
	if int(fleet.get("task", 0)) <= 0 or (fleet.get("ships", []) as Array).is_empty() or bool(fleet.get("stranded", false)):
		return
	world.sea_attack = true
	_player_call(world, fleet, false)
	world.sea_attack = false


## One chooser call for a human's fleet, with the nation record lent for it and the gold it spent or
## earned booked at once, so the moves between the calls pay from the player's own gold.
static func _player_call(world: World, fleet: Dictionary, care: bool) -> void:
	var task := int(fleet.get("task", 0))
	var proxy := {"gold": world.gold, "known": world.discovered, "fleets": world.fleets, "treaties": world.treaties.get(PLAYER, {}), "human": true}
	world.nations[PLAYER] = proxy
	# 0xaa5e0 runs the planner FUN_0014d9d0 at every nation's round start, the human's too, so a
	# human's ordered fleets are re-armed from its budgets (FUN_00104f70) with the human's gold.
	var key := "%d/%d" % [world.calendar_rounds, world.seat]
	if world.player_plan_at != key:
		world.player_plan_at = key
		world.player_plan = Planner.plan(world, PLAYER)
	proxy["plan"] = world.player_plan
	fleet["owner"] = PLAYER
	fleet["role"] = task
	fleet["waiting"] = false
	choose(world, PLAYER, fleet)
	fleet["task"] = int(fleet.get("role", task))
	if world.fleets.has(fleet) and not (fleet.get("ships", []) as Array).is_empty():
		if bool(fleet.get("waiting", false)):
			fleet["stranded"] = true
		elif care and not world.waits_for_battle(fleet):
			care_step(world, PLAYER, fleet)
	fleet.erase("owner")
	world.nations.erase(PLAYER)
	var change := int(proxy["gold"]) - world.gold
	if change < 0:
		world.pay("orders", -change)
	elif change > 0:
		world.earn("orders", change)


## FUN_00011c50 (1.3 0xe2b20, read whole 2026-12-18), the privateer and piracy chooser, at every
## step. A computer's privateer fleet that is no longer 3..8 brigs and corvettes (0xd6730) turns to
## trade when it carries goods (0x11e860), else to war, with no course and no mark (0xe2b91..0xe2be9,
## 0xe313c); one under 10 ships meets a fleet of its order standing with it as the war fleets do
## (0xe2bee.., 0xdb650 with BL = 1, war_merge). At sea, under way too, it hunts as the war fleet does
## (odds 15 or more). A mark it may not enter is dropped with the course, under way too
## (0xe2e5c..0xe2ecf). Under way or inside a cell it ends. In port it sells its goods (0x120840),
## takes its service (0xd8640, privateer_service), is re-armed and fitted out, and waits while it
## cannot sail (0xd64f0 with 0) or is not whole. With no mark: a computer's fleet
## berthed in its own port that wants a guard (0x120f90) waits; else FUN_00112110's port (0x1235a0,
## prey_port) is the mark, and the fleet waits when it lies there. With none a human's fleet waits,
## a computer's is broken up when the nation has 20 fleets, else turns to war (0x15d30 with 3) and
## waits (0xe30b6..0xe311d). Berthed at its mark it clears it (0xe312d). A human's piracy fleet runs
## this until a captain takes it over (hire_captains).
static func privateer_turn(world: World, owner: String, fleet: Dictionary) -> void:
	var nation: Dictionary = world.nations[owner]
	var human := Planner.human(world, owner) or bool(nation.get("human", false))
	if not human:
		if int(fleet.get("role", 0)) == ORDER_PRIVATEER and not privateer_hulls(fleet):
			_set_order(fleet, Planner.ORDER_TRADE if world.cargo_used(fleet) > 0 else Planner.ORDER_WAR)
			_stop_here(world, fleet)
			return
		if war_merge(world, owner, fleet):
			return
	var here := world.port_by_id(str(fleet.get("port_id", "")))
	if here.is_empty():
		var foe := war_target_fleet(world, owner, fleet)
		if not foe.is_empty():
			engage(world, owner, fleet, foe)
			return
	var mark := world.port_by_id(marked_id(fleet))
	if not mark.is_empty() and not may_enter(mark, owner, nation):
		_stop_here(world, fleet)
	if _moving(world, fleet):
		return
	if not here.is_empty():
		if world.cargo_used(fleet) > 0:
			dump_all(world, owner, fleet, here)
		privateer_service(world, owner, fleet, here)
		if (fleet.get("ships", []) as Array).is_empty():
			_break_up(world, nation, fleet)
			return
		rearm(world, owner, fleet, here)
		fit_out(world, owner, fleet, here)
		fleet["waiting"] = not sails(world, fleet) or not war_ready(fleet)
		if bool(fleet["waiting"]):
			return
	else:
		here = port_at_point(world, fleet)
	if marked_id(fleet) == "":
		if str(fleet.get("port_id", "")) != "" and not human and str(here.get("owner", "")) == owner and wants_guard(world, owner, fleet, here):
			fleet["waiting"] = true
			return
		var target := prey_port(world, owner, fleet, reach(world, fleet))
		if target.is_empty():
			if human:
				fleet["waiting"] = true
			elif nation_fleets(nation).size() >= MAX_FLEETS:
				_break_up(world, nation, fleet)
			else:
				_set_order(fleet, Planner.ORDER_WAR)
				fleet["waiting"] = true
			return
		set_mark(fleet, str(target["id"]))
		if target == here:
			fleet["waiting"] = true
	if str(fleet.get("port_id", "")) != "" and marked_id(fleet) == str(here["id"]):
		set_mark(fleet, "")


## 1.3 0xd6730: a fleet fit for privateering, 3 to 8 ships and every one a brig or a corvette.
static func privateer_hulls(fleet: Dictionary) -> bool:
	var ships: Array = fleet.get("ships", [])
	var light := 0
	for ship: Dictionary in ships.slice(0, SHIPS_PER_FLEET):
		if str(ship.get("type", "")) not in ["brig", "corvette"]:
			return false
		light += 1
	return light >= 3 and light <= 8


## FUN_00112110: for each fleet it could attack with odds above 14, the port nearest that
## fleet that it may enter; its own or an open neutral one is taken at once, else the
## nearest of them. With no such fleet, the same over the ports from a random start. The
## stores test (FUN_0010c020) is left out: a fitted fleet has 20 weeks.
static func prey_port(world: World, owner: String, fleet: Dictionary, fill: Dictionary) -> Dictionary:
	var nation: Dictionary = world.nations[owner]
	var berth := str(fleet.get("port_id", ""))
	var best := {}
	var best_steps := 0x7fffffff
	for side in _fleet_sides(world):
		if str(side[0]) == owner:
			continue
		for target in side[1]:
			if (target.get("ships", []) as Array).is_empty():
				continue
			if not may_attack_fleet(world, owner, fleet, str(side[0]), target) or odds(world, owner, fleet, target) <= 14:
				continue
			var spot := world.fleet_position(target)
			var near := {}
			for port in world.ports:
				if str(port["id"]) == berth or not may_enter(port, owner, nation):
					continue
				if near.is_empty() or Vector2(port["map"]).distance_to(spot) < Vector2(near["map"]).distance_to(spot):
					near = port
			if near.is_empty():
				continue
			var steps := int(fill.get(str(near["id"]), 600))
			if steps >= 600:
				continue
			if _friendly(near, owner):
				return near
			if steps < best_steps:
				best_steps = steps
				best = near
	if not best.is_empty():
		return best
	var start := world._roll(world.ports.size())
	for offset in world.ports.size():
		var port: Dictionary = world.ports[(start + offset) % world.ports.size()]
		if str(port["id"]) == berth or not may_enter(port, owner, nation):
			continue
		var steps := int(fill.get(str(port["id"]), 600))
		if steps >= 600:
			continue
		if _friendly(port, owner):
			return port
		if steps < best_steps:
			best_steps = steps
			best = port
	return best


static func _friendly(port: Dictionary, owner: String) -> bool:
	return str(port.get("owner", "")) == owner or (str(port.get("owner", "")) == "neutral" and not bool(port.get("closed", false)))


## Every side's fleets, as [owner, fleets] pairs.
static func _fleet_sides(world: World) -> Array:
	var sides: Array = [[PLAYER, world.fleets]]
	for other in world.nations.keys():
		if other != PLAYER and other != Planner.PIRATES:
			sides.append([other, nation_fleets(world.nations[other])])
	sides.append([Planner.PIRATES, nation_fleets(world.pirates)])
	return sides


## FUN_00012290 (1.3 0xe3160, read whole 2026-12-18), the patrol, at every step. A mark it may not
## enter is dropped with the course, under way too (0xe31aa..0xe320e). Under way or inside a cell it
## ends. In port it sells its goods (0x11e860, 0x120840), is fitted out (0xd6790) and waits while it
## cannot sail with full stores, crew, guns and shot (0xd64f0 with 1) or is not whole (0xd66d0). With
## no mark, while it can sail (0xd64f0 with 0) and needs no care (0xd63f0), it wanders a cell around
## its post (+0x257, 0x123910) on a course of its own (0xed6c0). Otherwise, with no mark, the nearest
## port it may enter (0x1238e0) is the mark, and the fleet waits when it lies there; with none a
## human's fleet waits. Berthed at its mark it clears it (0xe3392). The post is where the patrol
## began. No computer fleet is given this order (give_orders), so only the human's patrols.
static func patrol_turn(world: World, owner: String, fleet: Dictionary) -> void:
	var nation: Dictionary = world.nations[owner]
	if not fleet.has("patrol_at"):
		fleet["patrol_at"] = world.fleet_position(fleet)
	var mark := world.port_by_id(marked_id(fleet))
	if not mark.is_empty() and not may_enter(mark, owner, nation):
		_stop_here(world, fleet)
	if _moving(world, fleet):
		return
	var here := world.port_by_id(str(fleet.get("port_id", "")))
	if not here.is_empty():
		if world.cargo_used(fleet) > 0:
			dump_all(world, owner, fleet, here)
		fit_out(world, owner, fleet, here)
		fleet["waiting"] = not sails(world, fleet, true) or not war_ready(fleet)
		if bool(fleet["waiting"]):
			return
	else:
		here = port_at_point(world, fleet)
	if marked_id(fleet) == "" and sails(world, fleet) and not world.fleet_needs_care(fleet) and _wander(world, fleet):
		return
	if marked_id(fleet) == "":
		var refuge := nearest_open(world, owner, fleet, reach(world, fleet), false)
		if not refuge.is_empty():
			set_mark(fleet, str(refuge["id"]))
			if refuge == here:
				fleet["waiting"] = true
		elif bool(nation.get("human", false)):
			fleet["waiting"] = true
	if str(fleet.get("port_id", "")) != "" and marked_id(fleet) == str(here["id"]):
		set_mark(fleet, "")


## FUN_00112560: a sea cell within one of the post, not the one it is in.
static func _wander(world: World, fleet: Dictionary) -> bool:
	var post := world._sea_cell(fleet["patrol_at"])
	var at := world.fleet_position(fleet)
	var now := world._sea_cell(at)
	for attempt in 100:
		var cell: Vector2i = post + Vector2i(world._roll(3) - 1, world._roll(3) - 1)
		if cell == now or not world._sea_open(cell):
			continue
		var point := (Vector2(cell) + Vector2(0.5, 0.5)) * float(world.sea_cell)
		var points: Array = world.follow_water([at, point]).get("points", [])
		if points.size() < 2:
			continue
		fleet["port_id"] = ""
		fleet["dest_id"] = ""
		fleet["lane"] = points
		fleet["wind"] = 1.0
		fleet["segment"] = 0
		fleet["segment_progress"] = 0.0
		return true
	return false


## The remake's own, kept for play (2026-11-17): 1.3 has no patrol news (none of the 21 calls to
## its news post 0xd50a0 is in the patrol), only the lookout's [fleets in sight] on the very point.
## A patrol here also reports each foreign fleet once while it is within the lookout range.
static func patrol_watch(world: World, owner: String, fleet: Dictionary) -> void:
	var seen: Array = fleet.get("patrol_seen", [])
	var now: Array = []
	var at := world.fleet_position(fleet)
	for side in _fleet_sides(world):
		if str(side[0]) == owner:
			continue
		for target in side[1]:
			if (target.get("ships", []) as Array).is_empty():
				continue
			var spot := world.fleet_position(target)
			if maxf(absf(at.x - spot.x), absf(at.y - spot.y)) > World.LOOKOUT_RANGE:
				continue
			var id := str(target.get("id", ""))
			now.append(id)
			if id not in seen:
				world.post_report(World.fleet_said(fleet, "The patrol"), ["ui", "A %s fleet is coming into our area, sir!", ["nation", str(side[0])]], "battle")
	fleet["patrol_seen"] = now


## The fleets lying in a port for its owner (FUN_000d6550).
static func port_guards(world: World, port: Dictionary, owner: String) -> Array:
	var side: Array = []
	for pair in _fleet_sides(world):
		if str(pair[0]) == owner:
			side = pair[1]
	var found: Array = []
	for fleet in side:
		if str(fleet.get("port_id", "")) == str(port["id"]) and not (fleet.get("ships", []) as Array).is_empty():
			found.append(fleet)
	return found


## FUN_0002dcb0 for a computer owner: of the owner's fleets in the port, the one with the
## most guns manned (FUN_000d5b80), if any has one. Its call of FUN_00113c20 is not used. A
## pirate fleet serving the attacker (+0x256) stays out; the remake has no such fleets.
static func best_defender(world: World, port: Dictionary, owner: String) -> Dictionary:
	var best := 0
	var pick := {}
	for fleet in port_guards(world, port, owner):
		if fleet_guns(fleet) > best:
			best = fleet_guns(fleet)
			pick = fleet
	return pick


# 0x1a1498: the captains' names, by fleet slot (FUN_0010a340).
const CAPTAINS: Array[String] = ["Henry Morgan", "Blackbeard", "S. Bonnet", "J. Rackham", "Thomas Tew", "R. Worley", "Henry Every", "Charles Vane", "Howell Davis", "Edward Low", "Edward E.", "B. Roberts", "Dirk Chivers", "G. Lowther", "John Russell", "William Kidd", "W. Rogers", "R. Culliford", "John Taylor", "Nicholls"]
# 0x213184: the pirates are cleared at the two lowest levels (FUN_0010a840).
const PIRATE_DIFFICULTY := 2
const PIRATE_ODDS := 6
# FUN_001126f0: the pirates stop taking ports at 6.
const PIRATE_PORTS := 6
# 1.3 0x123c02: a port is a pirate target only at odds over 10.
const PIRATE_TARGET_ODDS := 10
# 1.3 0x9ab10: five of a nation's fleets fill a harbor to it.
const HARBOR_FLEETS := 5
# The handbook (2, 4.3): half of a hired captain's takings.
const PIRATE_SHARE := 2


static func pirates_active(world: World) -> bool:
	return world.difficulty >= PIRATE_DIFFICULTY


## Lends the pirates into world.nations for the call. Nested calls (pirate_turn founding a fleet
## through pirate_found) leave the loan to the outermost one.
static func _with_pirates(world: World, work: Callable) -> void:
	if world.nations.has(Planner.PIRATES):
		work.call()
		return
	world.nations[Planner.PIRATES] = world.pirates
	work.call()
	world.nations.erase(Planner.PIRATES)


## The phases for the pirates, daily (_phases, as the nations' fleets). A fleet with no ships left
## is gone; a hired captain's master hears of it ([Pirat vernichtet]).
static func pirate_step(world: World) -> bool:
	if not pirates_active(world):
		return true
	var whole := [true]
	_with_pirates(world, func() -> void:
		world.stand_fleets(Planner.PIRATES)
		var fleets := nation_fleets(world.pirates)
		var stepped := false
		for fleet in fleets.duplicate():
			if world.battle_waiting():
				whole[0] = false
				return
			if stepped and world.step_out_of_time() and not world.round_done.has(str(fleet.get("id", ""))):
				whole[0] = false
				return
			if not world.in_step(fleets, fleet):
				continue
			if not world.fleet_takes_step(fleet):
				continue
			stepped = true
			if (fleet.get("ships", []) as Array).is_empty():
				fleets.erase(fleet)
				if str(fleet.get("master", "")) == PLAYER:
					world.post_report(World.fleet_said(fleet), ["news", "Pirat vernichtet", World.fleet_said(fleet)], "bad", "escra10")
				continue
			if world.waits_for_battle(fleet):
				continue
			world.note_meetings(fleet)
			world.ship_step(fleet)
			# 1.3 FUN_0008dca0: a pirate fleet that has just berthed runs FUN_000da3d0 (1.0
			# FUN_001077c0), the fleet floor.
			if _phases(world, Planner.PIRATES, world.pirates, fleet):
				if nation_fleets(world.pirates).size() < pirate_floor(world):
					pirate_refound(world)
				# 0x8dd34 then 0x15a50 and the berth's cashing, as for the nations (issue #55).
				if fleet in nation_fleets(world.pirates):
					cash_chests(world, world.pirates, fleet)
		world.round_done.clear()
		world.step_roster.clear()
	)
	return bool(whole[0])


## FUN_000124f0 (1.3 0xe33c0, read whole 2026-12-18), the pirates' chooser, at every step:
## - The merge at its head (0xe341c..0xe353e, _merge_pirates).
## - At sea, under way too, it fights the first fleet of nations 0..3 in sight that it may attack
##   (0xd62d0 with 4) at odds (0xb0a10) of 7 or more (0xe353f..0xe364e).
## - Under way or inside a cell it ends.
## - In port it sells its hold (0x11e860, 0x120840) and pays a hired captain's master in play half
##   the takings (0x182b0); it is re-armed (0xd7ce0) and fitted out (0xd6790), goes to the yard
##   (0xd8a10, _pirate_yard) and, having bought, is re-armed and fitted out again; it waits while it
##   cannot sail (0xd64f0 with 0) or is not whole (0xd66d0).
## - At sea on a port (0x9a800) it may attack (0xd6360, 0xb0b50) that its target chooser names
##   (0x123aa0, _pirate_target), it attacks; once fought, +0x255 records it and the course and the
##   mark are cleared (0xe37db..0xe3895). The remake had kept a target of its own (target_id).
## - With no mark, 0x123fd0's port is its mark (_pirate_port), and it waits when that is here; with
##   none it waits.
## - Berthed at its mark it clears it (0xe38de).
## The course is the care step's. The remake had moved the pirates inside the chooser.
static func pirate_turn(world: World, fleet: Dictionary) -> void:
	var owner := Planner.PIRATES
	var nation := world.pirates
	if _merge_pirates(world, fleet):
		return
	var here := world.port_by_id(str(fleet.get("port_id", "")))
	if here.is_empty():
		var foe := war_target_fleet(world, owner, fleet, PIRATE_ODDS)
		if not foe.is_empty():
			engage(world, owner, fleet, foe)
			return
	if _moving(world, fleet):
		return
	var fill := reach(world, fleet)
	if not here.is_empty():
		if world.cargo_used(fleet) > 0:
			var before := int(nation.get("gold", 0))
			dump_all(world, owner, fleet, here)
			_pay_master(world, fleet, int(nation.get("gold", 0)) - before)
		rearm(world, owner, fleet, here)
		fit_out(world, owner, fleet, here)
		if _pirate_yard(world, fleet, here):
			rearm(world, owner, fleet, here)
			fit_out(world, owner, fleet, here)
		fleet["waiting"] = not sails(world, fleet) or not war_ready(fleet)
		if bool(fleet["waiting"]):
			return
	else:
		var lying := port_at_point(world, fleet)
		if not lying.is_empty() and may_attack_port(world, owner, fleet, lying) and _pirate_target(world, fleet, fill) == lying:
			if siege(world, owner, fleet, lying) != null:
				_stop_here(world, fleet)
			return
		here = lying
	if marked_id(fleet) == "":
		var target := _pirate_port(world, fleet, fill)
		if target.is_empty():
			fleet["waiting"] = true
			return
		set_mark(fleet, str(target["id"]))
		if target == here:
			fleet["waiting"] = true
	if str(fleet.get("port_id", "")) != "" and marked_id(fleet) == str(here["id"]):
		set_mark(fleet, "")


## 1.3 0x123fd0 (1.0 FUN_00112b70, read 2026-12-18): a free fleet (master 4) takes the port to
## attack (0x123aa0, _pirate_target), else a yard stop (0x123c40, _pirate_yard_stop); a hired one
## the yard first, then the port to attack; with neither, the refuge (0x123e00, _pirate_refuge).
static func _pirate_port(world: World, fleet: Dictionary, fill: Dictionary) -> Dictionary:
	var hired := str(fleet.get("master", Planner.PIRATES)) not in ["", Planner.PIRATES]
	var pick := _pirate_yard_stop(world, fleet, fill) if hired else _pirate_target(world, fleet, fill)
	if pick.is_empty():
		pick = _pirate_target(world, fleet, fill) if hired else _pirate_yard_stop(world, fleet, fill)
	if pick.is_empty():
		pick = _pirate_refuge(world, fleet, fill)
	return pick


## FUN_000124f0's merge (1.3 0xe341c..0xe353e, read 2026-12-18): a free pirate fleet (master 4) under
## 10 ships takes in a whole pirate fleet that is free too or whose master is out of play (0x94900),
## at the same point and both berthed or both at sea (0x9b600), at sea one it has met (its table,
## 0x15cf0), when the two make 10 or fewer (0xdb650 with BL = 1, which shares out). The course and
## the mark are cleared and the chooser ends. A hired captain never takes another in, so it grows
## only at the yards. The remake had merged in port only and gone on choosing. True on a merge.
static func _merge_pirates(world: World, fleet: Dictionary) -> bool:
	if not _free_pirate(world, fleet, false):
		return false
	var ships: Array = fleet.get("ships", [])
	if ships.size() >= SHIPS_PER_FLEET:
		return false
	var berth := str(fleet.get("port_id", ""))
	var fleets: Array = nation_fleets(world.pirates)
	for other in fleets.duplicate():
		var theirs: Array = other.get("ships", [])
		if is_same(other, fleet) or theirs.is_empty():
			continue
		if berth == "" and not (fleet.get("met", {}) as Dictionary).has(str(other.get("id", ""))):
			continue
		if not _free_pirate(world, other, true):
			continue
		if str(other.get("port_id", "")) != berth or (berth == "" and world.point_of(other) != world.point_of(fleet)):
			continue
		if ships.size() + theirs.size() > SHIPS_PER_FLEET:
			continue
		ships.append_array(theirs)
		theirs.clear()
		fleets.erase(other)
		share_out(world, fleet)
		_stop_here(world, fleet)
		return true
	return false


## A pirate fleet with no master; with lapsed, also one whose master is out of play (FUN_00109c20).
static func _free_pirate(world: World, fleet: Dictionary, lapsed: bool) -> bool:
	var master := str(fleet.get("master", Planner.PIRATES))
	if master == "" or master == Planner.PIRATES:
		return true
	return lapsed and not Planner.in_play(world, master)


## FUN_00105c70, in port: fluyts are sold while another ship stays, and at a yard the fleet
## buys frigates, corvettes and brigs (0x1935f4) under 8 ships. The 8 is tested once, before the
## three tries (1.3 0xd8b36, 1.0 0x105d98), so a fleet of 7 can come away with 10. True when it
## bought a ship (the chooser then re-arms and fits out again, 0xe3771).
static func _pirate_yard(world: World, fleet: Dictionary, here: Dictionary) -> bool:
	var nation := world.pirates
	var ships: Array = fleet["ships"]
	var gold_before := int(nation.get("gold", 0))
	# 1.3 0xd8aad: each fluyt through the computer's sale, 0xe9d70 (sell_ship).
	for ship in ships.duplicate():
		if ships.size() > 1 and str(ship.get("type", "")) == "fluyt":
			sell_ship(world, nation, fleet, ships.find(ship), here)
	# 0xd8ae4: the master's half of the fluyts' sale.
	_pay_master(world, fleet, int(nation.get("gold", 0)) - gold_before)
	if not bool(here.get("has_shipyard", false)) or ships.size() >= PIRATE_YARD_SHIPS:
		return false
	var bought := false
	for hull in PIRATE_YARD_HULLS:
		if not hull_for_sale(here, Planner.PIRATES, hull, world):
			continue
		var price := world.hull_price(hull, str(here["id"]))
		if price > int(nation.get("gold", 0)):
			continue
		nation["gold"] = int(nation["gold"]) - price
		world.clear_hull(str(here["id"]), hull)
		ships.append(new_ship(world, hull, Planner.PIRATES))
		bought = true
	return bought


## FUN_00112840: under 8 ships, the nearest port within reach with a yard that has a hull
## other than a fluyt or galleon, and that the stores reach.
static func _pirate_yard_stop(world: World, fleet: Dictionary, fill: Dictionary) -> Dictionary:
	if (fleet["ships"] as Array).size() >= PIRATE_YARD_SHIPS:
		return {}
	var best := 600
	var pick := {}
	for port in world.ports:
		if not bool(port.get("has_shipyard", false)) or str(port["id"]) == str(fleet.get("port_id", "")):
			continue
		if not may_enter(port, Planner.PIRATES, world.pirates, str(fleet.get("master", ""))):
			continue
		var steps := int(fill.get(str(port["id"]), 600))
		if steps >= best:
			continue
		for hull in ["brig", "corvette", "frigate"]:
			if hull_for_sale(port, Planner.PIRATES, hull, world):
				best = steps
				pick = port
				break
	return pick


## FUN_00113e20's master rule and the half share of sold loot ("Piratenbeute").
## 1.3 0x182b0 after both pirate sales (0xd8ae4, 0xe3729): half the gain leaves the pirates' gold
## (held to 0..99999999) for a master in play (0x94900), into its account +0x1e80, which only the
## human's settlement pays out.
static func _pay_master(world: World, fleet: Dictionary, takings: int) -> void:
	var master := str(fleet.get("master", ""))
	if takings <= 0 or master == "" or master == Planner.PIRATES:
		return
	if master != PLAYER and not world.nations.has(master):
		return
	var share := takings / PIRATE_SHARE
	world.pirates["gold"] = clampi(int(world.pirates["gold"]) - share, 0, 99999999)
	if master == PLAYER:
		world.earn("pirate booty", share)


## FUN_001126f0 (1.3 0x123aa0, read 2026-12-18): under 6 pirate ports, the port with the best
## odds (FUN_001134e0 with the pirates' record, port_odds) over 10, the first of equals, that is
## not the pirates' or the master's nor the berth (+0x24c), within 600 steps (FUN_0010e6d0), and
## whose way in weeks (FUN_0010c020) is under the fleet's weeks of stores (FUN_000d5a00, held to
## 99). The remake had chosen by the stock's value, with no stores test, and its pirates sailed for
## the far rich ports and starved on the way.
static func _pirate_target(world: World, fleet: Dictionary, fill: Dictionary) -> Dictionary:
	if world.ports_held(Planner.PIRATES) >= PIRATE_PORTS:
		return {}
	var best := 0
	var pick := {}
	var weeks := stores_weeks(fleet)
	for port in world.ports:
		var held_by := str(port.get("owner", ""))
		if held_by == Planner.PIRATES or held_by == str(fleet.get("master", "")) or str(port["id"]) == str(fleet.get("port_id", "")):
			continue
		var steps := int(fill.get(str(port["id"]), 600))
		if steps >= 600 or _way_weeks(world, fleet, steps) >= weeks:
			continue
		var odds := port_odds(world, Planner.PIRATES, fleet, port)
		if odds > PIRATE_TARGET_ODDS and (pick.is_empty() or odds > best):
			best = odds
			pick = port
	return pick


## FUN_001129e0: from a random start, the first port it may enter within 600 that is the
## pirates', neutral or the master's, in practice all of them.
static func _pirate_refuge(world: World, fleet: Dictionary, fill: Dictionary) -> Dictionary:
	var master := str(fleet.get("master", ""))
	var start := world._roll(world.ports.size())
	for offset in world.ports.size():
		var port: Dictionary = world.ports[(start + offset) % world.ports.size()]
		if str(port["id"]) == str(fleet.get("port_id", "")) or not may_enter(port, Planner.PIRATES, world.pirates, master):
			continue
		if int(fill.get(str(port["id"]), 600)) < 600:
			return port
	return {}


## FUN_00104d70: a fluyt's guns are byte 3, a galleon's 2, the others' 0 (the remake's ship
## types are that plus 1); guns of another type are sold, and the places filled as far as
## the gold goes.
static func _arm_pirate(world: World, fleet: Dictionary) -> void:
	var nation := world.pirates
	for ship in fleet["ships"]:
		var kind := {"fluyt": 4, "galleon": 3}.get(str(ship.get("type", "")), 1) as int
		if int(ship.get("gun_type", kind)) != kind and int(ship.get("guns", 0)) > 0:
			nation["gold"] = int(nation.get("gold", 0)) + int(ship["guns"]) * Balance.fort_gun_price(int(ship.get("gun_type", 1)) - 1)
			ship["guns"] = 0
		ship["gun_type"] = kind
		var room := Balance.gun_ports(str(ship.get("type", "")), int(ship.get("sail", 0))) - int(ship.get("guns", 0))
		var price := Balance.fort_gun_price(kind - 1)
		var buy := mini(room, int(nation.get("gold", 0)) / maxi(1, price))
		if buy <= 0:
			continue
		ship["guns"] = int(ship.get("guns", 0)) + buy
		nation["gold"] = int(nation["gold"]) - buy * price


## FUN_001077c0's floor: x = month word / 8, held to 0..20; by level 2x/8, 2x/7, 2x/5, 2x/3, x.
static func pirate_floor(world: World) -> int:
	var x := clampi(world.price_word >> 3, 0, 20)
	match clampi(world.difficulty, 0, 4):
		0:
			return 2 * x / 8
		1:
			return 2 * x / 7
		2:
			return 2 * x / 5
		3:
			return 2 * x / 3
	return x


## FUN_00107340, from FUN_001077c0 on a pirate phase below the floor: with a free fleet place,
## the pirate or neutral port with the most of the corvette and brig for sale (0x19362c: 1, 0;
## the first with both wins) founds a fleet of the corvette, else the brig (FUN_00106990),
## named (FUN_0010a340), armed (FUN_00104d70) and fitted out (FUN_00103b80); in a pirate port a
## corvette is then ordered (FUN_000d2290, hull 1). The original gives it order 3; the pirates'
## chooser ignores the order, and the remake keeps its piracy order for the hiring.
const PIRATE_FOUND_HULLS: Array[String] = ["corvette", "brig"]

static func pirate_found(world: World) -> void:
	if not pirates_active(world) or nation_fleets(world.pirates).size() >= MAX_FLEETS:
		return
	_with_pirates(world, func() -> void:
		var best: Dictionary = {}
		var most := 0
		for port in world.ports:
			if str(port.get("owner", "")) != Planner.PIRATES and str(port.get("owner", "")) != "neutral":
				continue
			var count := 0
			for hull in PIRATE_FOUND_HULLS:
				if hull_for_sale(port, Planner.PIRATES, hull, world):
					count += 1
			if count > most:
				most = count
				best = port
				if count == PIRATE_FOUND_HULLS.size():
					break
		if best.is_empty():
			return
		for hull in PIRATE_FOUND_HULLS:
			var fleet := make_fleet(world, Planner.PIRATES, best, hull, ORDER_PIRACY)
			if not fleet.is_empty():
				_name_captain(world, fleet)
				fleet["master"] = Planner.PIRATES
				if str(best.get("owner", "")) == Planner.PIRATES:
					world.order_hull(str(best["id"]), "corvette")
				return
	)


## 1.3 0xda3d0 (1.0 FUN_001077c0) below the floor: the founder (0xd9fb0, pirate_found); then, only
## when the pirates still hold no fleet at all (0xda464..0xda470), the fallback 0xda476..0xda549:
## from the last port down, the first the pirates may enter (0x9aa10, with nation 4) with a
## frigate, else a corvette, else a brig for sale (hulls 2, 1, 0; 0xda4b0..0xda4c4 skip the fluyt
## and the galleon; 0xe9ad0) founds a fleet there (0xd96e0, under 20), order 3 (0x15d30), armed
## (0xd7ce0) and fitted out (0xd6790). Unlike the founder it gives no name and orders no corvette.
## Read 2026-12-19.
const PIRATE_FALLBACK_HULLS: Array[String] = ["frigate", "corvette", "brig"]

static func pirate_refound(world: World) -> void:
	pirate_found(world)
	if not pirates_active(world) or not nation_fleets(world.pirates).is_empty():
		return
	_with_pirates(world, func() -> void:
		for index in range(world.ports.size() - 1, -1, -1):
			var port: Dictionary = world.ports[index]
			if not may_enter(port, Planner.PIRATES, world.pirates):
				continue
			for hull in PIRATE_FALLBACK_HULLS:
				if not hull_for_sale(port, Planner.PIRATES, hull, world):
					continue
				var fleet := make_fleet(world, Planner.PIRATES, port, hull, ORDER_PIRACY)
				if not fleet.is_empty():
					fleet["master"] = Planner.PIRATES
					return
	)


## FUN_0010a340: the slot's name; the first name no fleet has.
static func _name_captain(world: World, fleet: Dictionary) -> void:
	var used: Array = []
	for other in nation_fleets(world.pirates):
		used.append(str(other.get("name", "")))
	for captain in CAPTAINS:
		if captain not in used:
			fleet["name"] = captain
			fleet.erase("name_said")
			return


## FUN_0012e2a0 at each round end: every fleet with the piracy order goes to the pirates'
## free slot (FUN_001410f0) with its nation as master (+0x256), and the news [neuer Pirat].
static func hire_captains(world: World) -> void:
	if not pirates_active(world):
		return
	for fleet in world.fleets.duplicate():
		if int(fleet.get("task", 0)) != ORDER_PIRACY or (fleet.get("ships", []) as Array).is_empty():
			continue
		var fleets := nation_fleets(world.pirates)
		if fleets.size() >= MAX_FLEETS:
			return
		world.fleets.erase(fleet)
		var number := int(world.pirates.get("fleet_serial", 0)) + 1
		world.pirates["fleet_serial"] = number
		fleet["id"] = "pirates-%d" % number
		fleet["owner"] = Planner.PIRATES
		_set_order(fleet, ORDER_PIRACY)
		fleet["master"] = PLAYER
		fleet.erase("task")
		_name_captain(world, fleet)
		fleets.append(fleet)
		world.post_report(str(fleet["name"]), ["news", "neuer Pirat", str(fleet["name"])], "good", "escra08")
	# FUN_0012e2a0: nations 0..3 alike, with the fleet's nation as its master.
	for owner in world.nations.keys():
		var nation: Dictionary = world.nations[owner]
		for fleet in nation_fleets(nation).duplicate():
			if int(fleet.get("role", 0)) != ORDER_PIRACY or (fleet.get("ships", []) as Array).is_empty():
				continue
			var fleets := nation_fleets(world.pirates)
			if fleets.size() >= MAX_FLEETS:
				return
			nation_fleets(nation).erase(fleet)
			var number := int(world.pirates.get("fleet_serial", 0)) + 1
			world.pirates["fleet_serial"] = number
			fleet["id"] = "pirates-%d" % number
			fleet["owner"] = Planner.PIRATES
			fleet["master"] = owner
			_name_captain(world, fleet)
			fleets.append(fleet)

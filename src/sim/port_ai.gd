class_name PortAI
extends RefCounted

## FUN_001085e0 (a computer nation) and FUN_00108830 (the pirates) after each round end:
## which ports are open, the harbor fees, and a new yard.

const OPEN_STOCK := 5
const RATIO_OPEN := 10
const POOR_GOLD := 150000
const RICH_GOLD := 5000000
# FUN_000d27e0: the fee byte +0x13b is 1 step per 100000 of the products' stock value.
const FEE_VALUE := 100000
const YARD_MARGIN := 50000
# FUN_0012add0 looks from month 24 on.
const LEAD_MONTH := 24


## FUN_001085e0:
## 1. Each own port opens (FUN_000d2790) when its products' stock held by the nation,
##    per ship in its trade fleets plus one (FUN_00108fb0), passes 10 while the nation
##    has under 150000 gold; or, the nation not over 5000000, when 5 loads or more of
##    its products are in stock (FUN_001094d0) and the nation is not leading
##    (FUN_00108970). Otherwise it closes (FUN_000d25c0).
## 2. Each own port's fee is (the stock value of its products + 99999) / 100000 steps,
##    held to 0..10 (FUN_001092d0, FUN_000d27e0).
## 3. While the yards are worth less than the plan's (+0x38) less 50000 (FUN_0014d1c0),
##    the own port without a yard and with the most fort cannons gets one (FUN_001276f0).
static func run(world: World, owner: String) -> void:
	var nation: Dictionary = world.nations.get(owner, {})
	if nation.is_empty():
		return
	var gold := int(nation.get("gold", 0))
	var leading := is_leading(world, owner)
	var traders := 0
	for fleet in FleetAI.nation_fleets(nation):
		if int(fleet.get("role", 0)) == Planner.ORDER_TRADE:
			traders += (fleet["ships"] as Array).size()
	for port in world.ports:
		if str(port.get("owner", "")) != owner:
			continue
		# FUN_000d14e0: the nation's own stock of the port's two products.
		var own_stock := 0
		for good_id in (port.get("produces", []) as Array).slice(0, 2):
			own_stock += world.stock(port, owner, str(good_id))
		if own_stock / (traders + 1) > RATIO_OPEN and gold < POOR_GOLD:
			world.open_port(port, true)
		elif gold <= RICH_GOLD and product_stock(world, port) >= OPEN_STOCK and not leading:
			world.open_port(port, true)
		else:
			world.close_port(port)
	for port in world.ports:
		if str(port.get("owner", "")) == owner:
			port["harbor_fee"] = fee_steps(world, port) * Balance.HARBOR_FEE_STEP
	build_yard(world, owner)


## FUN_00108830 (1.3 0xdb470..0xdb579): the pirates close every port they hold, then take the
## nations' yard step for themselves (1.3 0xea4c0, 1.0 FUN_001276f0) with their own plan and gold.
static func run_pirates(world: World) -> void:
	for port in world.ports:
		if str(port.get("owner", "")) == Planner.PIRATES:
			world.close_port(port)
	build_yard(world, Planner.PIRATES, world.pirates)


## FUN_001094d0: the loads of the port's two products in stock, over the town and nations 0..3.
static func product_stock(world: World, port: Dictionary) -> int:
	var total := 0
	for good_id in (port.get("produces", []) as Array).slice(0, 2):
		total += world.all_stock(port, str(good_id))
	return total


## FUN_001092d0 over nations 0..3 and 5, and FUN_000d27e0.
static func fee_steps(world: World, port: Dictionary) -> int:
	var value := 0
	for good_id in (port.get("produces", []) as Array).slice(0, 2):
		var price := Balance.goods_price(int(world.goods[good_id]["base_price"]), world.price_word)
		value += price * world.all_stock(port, str(good_id))
	return clampi((value + FEE_VALUE - 1) / FEE_VALUE, 0, Balance.HARBOR_FEE_STEPS)


## FUN_0012add0 (through FUN_00108970, kept for the month): from month 24, against the
## best of the other nations 0..3 in ports P and wealth W, the nation leads with at least
## P + 5 ports and 2W / 3, or P - 3 ports and 1.5W, or P + 1 ports and W. Under the wealth goal
## (1.3 0x95ed9): P - 5 ports and over 1.5W, or 2W. The wealth is the month's kept one
## (0x18c30). Most readers take it as the nation step found it (0x11e040, World.standing); the
## give-up test asks it afresh (0x95f81, leading_now).
static func is_leading(world: World, owner: String) -> bool:
	return world.standing(owner, true)


static func leading_now(world: World, owner: String) -> bool:
	if world.price_word < LEAD_MONTH:
		return false
	var most_ports := 0
	var most_wealth := 0
	for index in 4:
		var other := Balance.owner_for(index)
		if other == owner:
			continue
		most_ports = maxi(most_ports, world.ports_held(other))
		if Planner.in_play(world, other):
			most_wealth = maxi(most_wealth, world.kept_wealth(other))
	var ports := world.ports_held(owner)
	var wealth := world.kept_wealth(owner)
	if world.goal == Balance.GOAL_WEALTH:
		return (ports >= most_ports - 5 and wealth > most_wealth * 3 / 2) or wealth >= most_wealth * 2
	if ports >= most_ports + 5 and wealth >= most_wealth * 2 / 3:
		return true
	if ports >= most_ports - 3 and wealth >= most_wealth * 3 / 2:
		return true
	return ports >= most_ports + 1 and wealth >= most_wealth


## FUN_001276f0 on the pick of pass 3: the yard price paid, the yard built with its five
## slots empty.
static func build_yard(world: World, owner: String, record: Dictionary = {}) -> Dictionary:
	var nation: Dictionary = record if not record.is_empty() else world.nations.get(owner, {})
	if nation.is_empty():
		return {}
	var yards := 0
	for port in world.ports:
		if str(port.get("owner", "")) == owner and bool(port.get("has_shipyard", false)):
			yards += Planner.yard_price(world, port)
	var planned := int((nation.get("plan", {}) as Dictionary).get("yards", 0))
	if yards >= planned - YARD_MARGIN:
		return {}
	var pick := {}
	for port in world.ports:
		if str(port.get("owner", "")) != owner or bool(port.get("has_shipyard", false)):
			continue
		if pick.is_empty() or int(port.get("fort_cannons", 0)) > int(pick.get("fort_cannons", 0)):
			pick = port
	if pick.is_empty():
		return {}
	var price := Planner.yard_price(world, pick)
	if int(nation.get("gold", 0)) < price:
		return {}
	nation["gold"] = int(nation["gold"]) - price
	pick["has_shipyard"] = true
	var work := {}
	for hull in Balance.YARD_HULLS:
		work[hull] = 0
	pick["yard_work"] = work
	return pick

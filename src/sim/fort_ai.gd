class_name FortAI
extends RefCounted

## FUN_001081b0, a computer nation's forts after each round end, spending the plan's fort
## budget (+0x2c, 0x3cabe8); with FUN_001275d0, the fort fit-out, and FUN_0012d9d0, the
## repair step.

# Each fort's share is the budget / the ports held, less 20.
const SHARE_MARGIN := 20
# A new place waits while the fort's places run 3 ahead of the nation's smallest fort.
const PLACES_AHEAD := 3
# A small fort (under 4 places) is manned up to 100 when its place cannot be paid.
const SMALL_FORT := 4
const SMALL_GARRISON := 100
# FUN_001275d0: shot to 100 a cannon (at most 999); garrison per cannon of
# 0x190874[gun type] + 5 men (the pirates twice the men, a human + 3), held to 45..800.
const SHOT_PER_CANNON := 100
const SHOT_MAX := 999
const GARRISON_MIN := 45
const GARRISON_MAX := 800
# FUN_0012c5d0 fits a fort out after a new place while its owner has more than this.
const FIT_GOLD := 20000


## FUN_001081b0 in four passes over the nation's ports:
## 1. The gun type becomes 2, and a fort whose value (FUN_0014d040) is under its share
##    buys a cannon (FUN_00128900) while it has fewer cannons than places.
## 2. From a random port on, a damaged fort not under repair starts its repair
##    (FUN_00127880) while the budget less the repair price stays above the nation's fort
##    value (FUN_0014d0a0).
## 3. From a random port on, a fort orders a place (FUN_00127780) while the nation's fort
##    value is under the budget less the place's price, its places are not 3 ahead of
##    the smallest, the technology cap holds and nothing is on order. Otherwise a small
##    fort with a garrison under 100 hires up to 100 (FUN_00128120), not for the pirates.
## 4. Every fort is fitted out without new cannons (FUN_001275d0).
static func run(world: World, owner: String) -> void:
	var nation: Dictionary = world.record(owner)
	if nation.is_empty():
		return
	var held := world.ports_held(owner)
	if held <= 0:
		return
	var budget := int((nation.get("plan", {}) as Dictionary).get("forts", 0))
	var share := budget / held - SHARE_MARGIN
	var smallest := 0xff
	var own: Array = []
	for port in world.ports:
		if str(port.get("owner", "")) == owner:
			own.append(port)
	for port in own:
		port["fort_gun_type"] = 2
		var ordered := int(port.get("fort_ordered", port.get("fort_level", 1)))
		if Planner.fort_value(world, port) < share and int(port.get("fort_cannons", 0)) < int(port.get("fort_level", 1)):
			buy_cannons(world, owner, port, 1)
		smallest = mini(smallest, ordered)
	var value := nation_fort_value(world, owner)
	var start := world._roll(world.ports.size())
	for step in world.ports.size():
		var port: Dictionary = world.ports[(start + step) % world.ports.size()]
		if str(port.get("owner", "")) != owner or not Planner.fort_counts(port):
			continue
		if int(port.get("fort_damage", 0)) <= 0 or bool(port.get("fort_repairing", false)):
			continue
		if budget - Planner.repair_price(world, port, 100) > value:
			start_repair(world, owner, port)
			value = nation_fort_value(world, owner)
	value = nation_fort_value(world, owner)
	var cap := ((world.tech + 1) >> 1) + 10
	start = world._roll(world.ports.size())
	for step in world.ports.size():
		var port: Dictionary = world.ports[(start + step) % world.ports.size()]
		if str(port.get("owner", "")) != owner:
			continue
		var room := budget - Balance.fort_expand_price(int(port.get("price_byte", 0)), world.price_word)
		var built := int(port.get("fort_level", 1))
		var ordered := int(port.get("fort_ordered", built))
		var garrison := int(port.get("fort_garrison", 0))
		if value < room and ordered <= smallest + PLACES_AHEAD and ordered < cap and ordered == built:
			order_place(world, owner, port)
			value = nation_fort_value(world, owner)
		elif owner != Planner.PIRATES and value >= room and ordered == built and built < SMALL_FORT and garrison < SMALL_GARRISON:
			hire_garrison(world, owner, port, SMALL_GARRISON - garrison)
	for port in own:
		fit_fort(world, owner, port, false)


## FUN_0014d0a0: the value of all the nation's forts (FUN_0014d040 each).
static func nation_fort_value(world: World, owner: String) -> int:
	var total := 0
	for port in world.ports:
		if str(port.get("owner", "")) == owner:
			total += Planner.fort_value(world, port)
	return total


## FUN_001275d0: with fill_guns the cannons up to the places; then shot to 100 a cannon
## (at most 999, FUN_001285b0) and the garrison to its target (FUN_00128120).
static func fit_fort(world: World, owner: String, port: Dictionary, fill_guns: bool) -> bool:
	if not Planner.fort_counts(port):
		return false
	var bought := false
	if fill_guns:
		bought = buy_cannons(world, owner, port, int(port.get("fort_level", 1)) - int(port.get("fort_cannons", 0))) or bought
	var cannons := int(port.get("fort_cannons", 0))
	var shot := clampi(cannons * SHOT_PER_CANNON, 0, SHOT_MAX) - int(port.get("fort_shot", 0))
	if shot > 0:
		shot = mini(shot, _gold(world, owner) / Balance.FORT_SHOT_PRICE)
		if shot > 0:
			_spend(world, owner, shot * Balance.FORT_SHOT_PRICE)
			port["fort_shot"] = int(port.get("fort_shot", 0)) + shot
			bought = true
	var men := Balance.gun_crew(int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE)) + 1)
	var per_cannon := men + 3
	if owner == Planner.PIRATES:
		per_cannon = men * 2
	elif owner != "player":
		per_cannon = men + 5
	var want := clampi(per_cannon * cannons, GARRISON_MIN, GARRISON_MAX)
	var garrison := int(port.get("fort_garrison", 0))
	if want > garrison:
		bought = hire_garrison(world, owner, port, want - garrison) or bought
	return bought


## FUN_00128900: cannons at the armory price, as many as the gold covers, never more
## than the built places (FUN_000d1da0).
static func buy_cannons(world: World, owner: String, port: Dictionary, count: int) -> bool:
	if not Planner.fort_counts(port) or count <= 0:
		return false
	var unit := Balance.fort_gun_price(int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE)))
	var room := int(port.get("fort_level", 1)) - int(port.get("fort_cannons", 0))
	var take := mini(count, room)
	if unit > 0:
		take = mini(take, _gold(world, owner) / unit)
	if take <= 0:
		return false
	_spend(world, owner, take * unit)
	port["fort_cannons"] = int(port.get("fort_cannons", 0)) + take
	return true


## FUN_00128120: garrison hired from the port's sailors at 25 a man.
static func hire_garrison(world: World, owner: String, port: Dictionary, count: int) -> bool:
	var take := mini(mini(count, int(port.get("sailors", 0))), _gold(world, owner) / Balance.FORT_GARRISON_PRICE)
	if take <= 0:
		return false
	_spend(world, owner, take * Balance.FORT_GARRISON_PRICE, "first_wages")
	port["sailors"] = int(port.get("sailors", 0)) - take
	port["fort_garrison"] = int(port.get("fort_garrison", 0)) + take
	return true


## FUN_00127780: one more place on order at the expansion price.
static func order_place(world: World, owner: String, port: Dictionary) -> bool:
	var price := Balance.fort_expand_price(int(port.get("price_byte", 0)), world.price_word)
	if _gold(world, owner) < price:
		return false
	_spend(world, owner, price, "fort")
	port["fort_ordered"] = int(port.get("fort_ordered", port.get("fort_level", 1))) + 1
	return true


## FUN_00127880: a damaged standing fort is put under repair (+0x138) for the full repair
## price.
static func start_repair(world: World, owner: String, port: Dictionary) -> bool:
	if not Planner.fort_counts(port):
		return false
	if bool(port.get("fort_repairing", false)):
		return true
	if int(port.get("fort_damage", 0)) <= 0:
		return false
	var price := Planner.repair_price(world, port, 100)
	if _gold(world, owner) < price:
		return false
	_spend(world, owner, price, "fort_repair")
	port["fort_repairing"] = true
	return true


## FUN_0012d9d0 on every port: a damaged fort under repair, or a neutral town's, mends
## by clamp(r, 1, damage) with w = clamp((population / 100 + garrison) / 2 / places,
## 10, 20) and r = ((100 / places) × w / 10 × 12 + 47) / 48. A standing fort with no
## damage left ends its repair.
static func repair_step(world: World) -> void:
	for port in world.ports:
		var damage := int(port.get("fort_damage", 0))
		# +0x160: a fort under fire mends nothing until four steps have passed.
		var under_fire := int(port.get("under_attack", 0))
		if Planner.fort_counts(port) and under_fire > 0:
			port["under_attack"] = under_fire - 1
		elif damage > 0 and Planner.fort_counts(port) and (bool(port.get("fort_repairing", false)) or str(port.get("owner", "")) == "neutral"):
			port["fort_repairing"] = true
			var _places := maxi(1, int(port.get("fort_level", 1)))
			port["fort_damage"] = clampi(damage - clampi(Planner.repair_rate(port), 1, damage), 0, 99)
		if Planner.fort_counts(port) and int(port.get("fort_damage", 0)) <= 0:
			port["fort_repairing"] = false


static func _gold(world: World, owner: String) -> int:
	if owner == "player":
		return world.gold
	return int(world.record(owner).get("gold", 0))


static func _spend(world: World, owner: String, amount: int, kind: String = "equipment") -> void:
	if owner == "player":
		world.pay(kind, amount)
	else:
		var nation: Dictionary = world.record(owner)
		nation["gold"] = int(nation.get("gold", 0)) - amount

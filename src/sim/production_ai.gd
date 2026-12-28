class_name ProductionAI
extends RefCounted

## FUN_001082e0, a computer nation's production sites, during the phases; FUN_00157bc0
## builds them.

# FUN_00157bc0's walk over the 10 x 5 plot grid.
const SITE_ROWS := 10
const SITE_COLUMNS := 5
const SITE_TRIES := 100
const SITE_TRIES_FLAGGED := 50
const GOLD_KEEP := 40000
const MIN_BUDGET := 2000
const SPARE_WORKERS := 5
const BEST_SITES := 4
const LOCAL_SITES := 1
const START_SITES := 2
const START_MONTHS := 6
const START_LIMIT := 4


## FUN_001082e0:
## - The budget is the plan's production (+0x34, 0x3cabf0) less the production held
##   (FUN_0014d180), held to the gold over 40000; under 2000 nothing is built.
## - Over the ports it knows and may enter that are its own, or neutral with a fleet of
##   its own lying there (FUN_00108c90), and that have a free plot (FUN_000d1c10): for
##   each product with a market (FUN_00110490) under 600 away that pays, the score is
##   price × 128 / distance. The best scorer gets 4 sites; any other product of an own
##   port with more than 5 % spare workforce (FUN_00109db0) gets 1 on the spot.
## - In the first 6 months, each own port where the nation has fewer than 4 sites
##   (FUN_000d19f0) gets 2 of its cheaper product (FUN_000d1130).
static func run(world: World, owner: String) -> void:
	var nation: Dictionary = world.nations.get(owner, {})
	if nation.is_empty():
		return
	var held := 0
	for port in world.ports:
		held += Planner.production_value(world, port, owner)
	var budget := [mini(int((nation.get("plan", {}) as Dictionary).get("production", 0)) - held, maxi(0, int(nation.get("gold", 0)) - GOLD_KEEP))]
	if int(budget[0]) < MIN_BUDGET:
		return
	var best_score := 0
	var best_port: Dictionary = {}
	var best_good := ""
	for port in world.ports:
		if not FleetAI.may_enter(port, owner, nation):
			continue
		var held_by := str(port.get("owner", ""))
		if held_by != owner and not (held_by == "neutral" and _fleet_in(nation, port)):
			continue
		if _free_plot(port) < 0:
			continue
		var made: Array = (port.get("produces", []) as Array).slice(0, 2)
		for slot in made.size():
			var market := FleetAI.best_market(world, owner, port, slot)
			if market.is_empty():
				continue
			var steps := world.sea_distance(str(port["id"]), str(market["id"]))
			if steps >= 600:
				continue
			var good_id := str(made[slot])
			var price := world.unit_sell_price(market, good_id, owner)
			if price <= 0:
				continue
			var score := (price << 7) / steps if steps > 0 else price << 7
			if score > best_score or best_port.is_empty():
				best_score = score
				best_port = port
				best_good = good_id
			elif held_by == owner and world.spare_workforce(port) > SPARE_WORKERS:
				build_sites(world, owner, port, good_id, budget, LOCAL_SITES)
	if not best_port.is_empty():
		build_sites(world, owner, best_port, best_good, budget, BEST_SITES)
	if world.price_word >= START_MONTHS:
		return
	for port in world.ports:
		if str(port.get("owner", "")) != owner or _sites_of(port, owner) >= START_LIMIT:
			continue
		var made: Array = (port.get("produces", []) as Array).slice(0, 2)
		if made.size() < 2:
			continue
		var first := Balance.month_scale(Balance.WEALTH_SITES[clampi(int(world.goods[made[0]].get("frame", 0)), 0, 15)], world.price_word, 400)
		var second := Balance.month_scale(Balance.WEALTH_SITES[clampi(int(world.goods[made[1]].get("frame", 0)), 0, 15)], world.price_word, 400)
		build_sites(world, owner, port, str(made[1]) if first > second else str(made[0]), budget, START_SITES)


## FUN_00157bc0: up to count sites of one of the port's products, each on an empty plot
## (the original tries 100 grid spots from a random one), while the build price
## (FUN_000d1c90, rising with each site) is within the budget and the gold.
static func build_sites(world: World, owner: String, port: Dictionary, good_id: String, budget: Array, count: int) -> int:
	if good_id not in (port.get("produces", []) as Array).slice(0, 2):
		return 0
	var nation: Dictionary = world.nations[owner]
	var built := 0
	# One walk of 100 steps down the columns from a random cell. For the first 50, which pass
	# every cell once, only a lot with plot bit 0x40 or 0x80 will do; after that any free lot.
	var cell := world._roll(SITE_ROWS) + world._roll(SITE_COLUMNS) * SITE_ROWS
	var tries := SITE_TRIES
	while built < count and tries > 0:
		var price := world.build_cost(str(port["id"]), good_id)
		if price > int(budget[0]) or price > int(nation.get("gold", 0)):
			break
		tries -= 1
		cell = (cell + 1) % (SITE_ROWS * SITE_COLUMNS)
		var plot := _plot_on_cell(port, cell)
		if plot < 0 or str(port["plots"][plot]) != "":
			continue
		if tries >= SITE_TRIES_FLAGGED and not _good_land(port, plot):
			continue
		nation["gold"] = int(nation["gold"]) - price
		budget[0] = int(budget[0]) - price
		port["plots"][plot] = good_id
		var owners: Array = port.get("plot_owners", [])
		if plot < owners.size():
			owners[plot] = owner
		var ruins: Array = port.get("plot_ruins", [])
		if plot < ruins.size():
			ruins[plot] = ""
		built += 1
	return built


## The plot on a scene cell, or -1. A port without lot_cells has them in order.
static func _plot_on_cell(port: Dictionary, cell: int) -> int:
	var cells: Array = port.get("lot_cells", [])
	if not cells.is_empty():
		return cells.find(cell)
	return cell if cell < (port.get("plots", []) as Array).size() else -1


static func _good_land(port: Dictionary, plot: int) -> bool:
	var flags: Array = port.get("lot_flags", [])
	return plot < flags.size() and int(flags[plot]) != 0


## The first empty plot from start on, or -1 (FUN_000d1c10 says whether there is one).
static func _free_plot(port: Dictionary, start: int = 0) -> int:
	var plots: Array = port.get("plots", [])
	for step in plots.size():
		var index := (start + step) % plots.size()
		if str(plots[index]) == "":
			return index
	return -1


static func _sites_of(port: Dictionary, owner: String) -> int:
	var count := 0
	var plots: Array = port.get("plots", [])
	var owners: Array = port.get("plot_owners", [])
	for index in plots.size():
		if str(plots[index]) != "" and index < owners.size() and str(owners[index]) == owner:
			count += 1
	return count


## FUN_00108c90: a fleet of the nation lies in the port.
static func _fleet_in(nation: Dictionary, port: Dictionary) -> bool:
	for fleet in FleetAI.nation_fleets(nation):
		if str(fleet.get("port_id", "")) == str(port["id"]):
			return true
	return false


## FUN_00010380, once a round for a computer nation or the pirates, against each other nation
## in play. The pirates burn its sites in every pirate port. A nation leaves a peace partner
## alone, and acts only while it resents the other (FUN_000dbb40) and the other's sites in its
## ports are worth more than its own in the other's (FUN_001096c0). The first temper also
## spares a trade partner while the two are within half. It then burns the port's sites worth
## the most without going over the difference. The owner hears [Prodkill] and resents it.
static func burn_sites(world: World, owner: String) -> void:
	for index in 4:
		var other := Balance.owner_for(index)
		if other == owner or not Planner.in_play(world, other):
			continue
		if owner == Planner.PIRATES:
			for port in world.ports:
				if str(port.get("owner", "")) == owner:
					_burn_port(world, port, owner, other)
			continue
		if Diplomacy.has(world, owner, "peace", other) or world.resentment_of(owner, other) <= 0:
			continue
		var ours := _sites_held(world, owner, other)
		var theirs := _sites_held(world, other, owner)
		if ours >= theirs:
			continue
		if int(world.nations.get(owner, {}).get("temper", 0)) == 0 and Diplomacy.has(world, owner, "trade", other) and ours * 3 / 2 >= theirs:
			continue
		var best := {}
		var most := 0
		for port in world.ports:
			if str(port.get("owner", "")) != owner:
				continue
			var value := _site_value(world, port, other)
			if value > most and value <= theirs - ours:
				best = port
				most = value
		if not best.is_empty():
			_burn_port(world, best, owner, other)


## FUN_001096c0: what builder's sites cost in all of host's ports.
static func _sites_held(world: World, builder: String, host: String) -> int:
	var total := 0
	for port in world.ports:
		if str(port.get("owner", "")) == host:
			total += _site_value(world, port, builder)
	return total


## FUN_00109640: the build price (FUN_000d1c90) of builder's sites in one port.
static func _site_value(world: World, port: Dictionary, builder: String) -> int:
	var total := 0
	var plots: Array = port.get("plots", [])
	var owners: Array = port.get("plot_owners", [])
	for index in mini(plots.size(), owners.size()):
		if str(plots[index]) != "" and str(owners[index]) == builder:
			total += world.site_price(port, str(plots[index]))
	return total


## FUN_00108210: all of victim's sites in the port become ruins (kind 0x10).
static func _burn_port(world: World, port: Dictionary, burner: String, victim: String) -> void:
	var plots: Array = port.get("plots", [])
	var owners: Array = port.get("plot_owners", [])
	var ruins: Array = port.get("plot_ruins", [])
	var burned := false
	var count := 0
	var worth := 0
	for index in mini(plots.size(), owners.size()):
		if str(plots[index]) == "" or str(owners[index]) != victim:
			continue
		count += 1
		var good := str(plots[index])
		if index < ruins.size():
			ruins[index] = plots[index]
		plots[index] = ""
		owners[index] = ""
		burned = true
		# 1.3 0xdade5: booked at the site's price once it is a ruin (0x12c30 clears the port's
		# free count, so 0x131b0 counts this lot free).
		worth += world.site_price(port, good)
	if not burned:
		return
	world.resent(victim, burner)
	# FUN_00108210: categories 8 and 11 of the war record, in a port the victim does not own.
	if str(port.get("owner", "")) != victim:
		var record: Dictionary = world.war_record.get(victim, {})
		world.war_record[victim] = record
		var entry: Array = record.get("sites_lost", [0, 0])
		entry[0] = int(entry[0]) + count
		entry[1] = int(entry[1]) + worth
		record["sites_lost"] = entry
	# News kind 0 [Prodkill] goes into the victim's own queue (FUN_00085e40), so a hot-seat human
	# not in the chair reads it at their own round.
	var news := {"title": ["port", str(port["id"])], "body": ["news", "Prodkill", ["owner", burner]], "mood": "bad", "film": "escra05"}
	if victim == "player":
		world.post_report(news["title"], news["body"], news["mood"], news["film"])
	elif Seats.parked(world, victim):
		Seats.hold_news(world, victim, news)

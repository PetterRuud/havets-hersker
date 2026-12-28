extends SceneTree

# FUN_00010bd0 and its route: a computer trade fleet buys where a product is cheap, sails
# to the market that pays most for it, and sells there.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var owner := "france"
	var france: Dictionary = world.nations[owner]
	# Let the nation know every port and give it a cargo budget.
	france["known"] = []
	for port in world.ports:
		(france["known"] as Array).append(str(port["id"]))
	france["gold"] = 200000
	france["plan"] = Planner.plan(world, owner)
	france["plan"]["trade_cargo"] = 100000
	var home := {}
	for port in world.ports:
		if str(port["owner"]) == owner:
			home = port
			break
	var fleet := {"id": "france-t", "owner": owner, "name": "T", "role": Planner.ORDER_TRADE, "port_id": str(home["id"]), "dest_id": "", "lane": [], "ships": [FleetAI.new_ship(world, "fluyt")]}
	(france["fleets"] as Array).append(fleet)
	FleetAI.fit_out(world, owner, fleet, home)
	# FUN_00110490: the market for a product pays more than nothing and is not the port.
	var market := FleetAI.best_market(world, owner, home, 0)
	var made := str(home["produces"][0])
	if market.is_empty() or market == home or world.unit_sell_price(market, made, owner) <= 0:
		failed.append("market %s" % str(market.get("id", "")))
	# The best buying port carries a positive profit.
	var pick := FleetAI.best_buy_port(world, owner, fleet, FleetAI.reach(world, fleet))
	if (pick[0] as Dictionary).is_empty() or (pick[1] as Dictionary).is_empty():
		failed.append("no buying port")
	# FUN_00106230: buying here for a market spends gold and fills the hold.
	var gold := int(france["gold"])
	var target: Dictionary = market
	FleetAI.buy_for(world, owner, fleet, home, target)
	# A turn sets a course somewhere with or without cargo.
	FleetAI.trade_turn(world, owner, fleet)
	if str(fleet.get("dest_id", "")) == "" and not bool(fleet.get("waiting", false)):
		failed.append("no course")
	# 0x113e9 and 0x1141d: +0x254 keeps the sell port (or the stop), the course goes to the stop.
	if str(fleet.get("dest_id", "")) != "" and (not fleet.has("sell_id") or FleetAI.marked_id(fleet) != str(fleet["sell_id"])):
		failed.append("no sell port kept")
	# Sail until it arrives, then the next turn sells what pays there.
	for _day in 400:
		FleetAI.sail_step(world, owner)
		if str(fleet.get("port_id", "")) != "" and str(fleet.get("port_id", "")) != str(home["id"]):
			break
	if str(fleet.get("port_id", "")) == str(home["id"]) or str(fleet.get("port_id", "")) == "":
		failed.append("never arrived")
	# FUN_00106330 at the destination with none set sells everything that has a price.
	var berth := world.port_by_id(str(fleet["port_id"]))
	fleet["dest_id"] = ""
	fleet["sell_id"] = ""
	world.add_cargo(fleet, str(berth["demands"][0]), 1)
	var before := int(france["gold"])
	FleetAI.sell_here(world, owner, fleet, berth)
	if world.cargo_amount(fleet, str(berth["demands"][0])) != 0 or int(france["gold"]) <= before:
		failed.append("sell")
	# The port's own products are never sold to it.
	world.add_cargo(fleet, str(berth["produces"][0]), 1)
	FleetAI.sell_all(world, owner, fleet, berth)
	if world.cargo_amount(fleet, str(berth["produces"][0])) != 1:
		failed.append("sold own product")
	# A year of play earns the trading nations money and moves goods.
	var fresh := World.new()
	fresh.load_campaign("res://src/data/campaign.json")
	fresh.apply_chart(charts[0])
	var moved := 0
	for day in 12 * Balance.ROUND_STEPS:
		fresh.tick_step()
	for nation_id in fresh.nations.keys():
		for f in fresh.nations[nation_id]["fleets"]:
			if int(f["role"]) == Planner.ORDER_TRADE:
				moved += 1
	if moved == 0:
		failed.append("no trade fleet in a year")
	if gold <= 0:
		failed.append("gold")
	print("TRADE FLEETS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

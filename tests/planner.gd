extends SceneTree

# FUN_0014d9d0, the computer nations' budgets.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var france: Dictionary = world.nations["france"]
	france["temper"] = 0
	var plan := Planner.plan(world, "france")
	for key in Planner.FIELDS:
		if not plan.has(key):
			failed.append("missing " + key)
	# Exploring: (4 * unknown / ports + 1) * (corvette + 1000), 98.5 % to ships, 1.5 % to guns.
	var unknown := Planner.unknown_ports(world, "france")
	var free := 100000 - Planner.RESERVE_BASE
	var target := mini((unknown * 4 / world.ports.size() + 1) * (Planner.corvette_value(world) + 1000), free)
	if int(plan["explore_ships"]) != roundi(target * 0.985) or int(plan["explore_guns"]) != roundi(target * 0.015):
		failed.append("explore %d %d for %d" % [plan["explore_ships"], plan["explore_guns"], target])
	# No trade fleet yet: the trade extra goes 89 % to ships, 1 % to guns, 10 % to production.
	var trade := free - target
	if int(plan["trade_ships"]) != roundi(trade * 0.89) or int(plan["production"]) != roundi(trade * 0.10):
		failed.append("trade %d %d for %d" % [plan["trade_ships"], plan["production"], trade])
	# Under 150000 gold a nation is not ready for war, and the first temper keeps all for peace.
	if Planner.war_readiness(world, "france") != 0.0 or int(plan["war_ships"]) != 0:
		failed.append("war %s" % str(plan["war_ships"]))
	# The second temper holds the peace share to 0.7.
	france["temper"] = 1
	var tempered := Planner.plan(world, "france")
	if int(tempered["trade_ships"]) != roundi(roundi(trade * 0.7) * 0.89):
		failed.append("temper %d" % tempered["trade_ships"])
	if int(tempered["war_ships"]) <= 0:
		failed.append("temper war 0")
	# FUN_0014d890: a rich nation with fewer ports than a rival leans to war.
	france["gold"] = 200000
	var lead := 0
	for owner in ["player", "spain", "portugal"]:
		lead = maxi(lead, world.ports_held(owner) - world.ports_held("france"))
	var ready := Planner.war_readiness(world, "france")
	if (lead > 0 and absf(ready - lead * 0.15) > 0.001) or (lead <= 0 and absf(ready - 0.1) > 0.001):
		failed.append("readiness %f lead %d" % [ready, lead])
	# Over 15000000 gold, production gets the sites held plus a 200th of the gold.
	france["gold"] = 20000000
	var rich := Planner.plan(world, "france")
	var sites := 0
	for port in world.ports:
		sites += Planner.production_value(world, port, "france")
	if int(rich["production"]) != sites + 20000000 / 200:
		failed.append("rich %d" % rich["production"])
	# A trade fleet's cargo enters the cargo budget.
	france["gold"] = 100000
	france["temper"] = 0
	var ship := {"type": "fluyt", "crew": 10, "guns": 2, "gun_type": 1, "cargo": {}}
	var good_id: String = world.goods.keys()[0]
	ship["cargo"][good_id] = 2
	var trader := {"id": "fr1", "owner": "france", "role": Planner.ORDER_TRADE, "ships": [ship], "port_id": ""}
	(france["fleets"] as Array).append(trader)
	var traded := Planner.plan(world, "france")
	var cargo := Planner.cargo_value(world, trader)
	if cargo <= 0 or int(traded["trade_cargo"]) < cargo:
		failed.append("cargo %d of %d" % [traded["trade_cargo"], cargo])
	# A nation's round starts with the planner.
	world._nation_turn("spain")
	if (world.nations["spain"]["plan"] as Dictionary).is_empty():
		failed.append("month plan")
	print("PLANNER " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

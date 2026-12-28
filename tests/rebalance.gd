extends SceneTree

# FUN_00106580, FUN_00106750, FUN_00105c70, FUN_00112840, FUN_00104d70.
func _ship(type: String) -> Dictionary:
	return {"type": type, "sail": 0, "crew": 20, "guns": 0, "shot": 10, "provisions": 10, "cargo": {}}


func _initialize() -> void:
	var failed := []
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 2})
	var owner: String = world.nations.keys()[0]
	var nation: Dictionary = world.nations[owner]
	var port: Dictionary = world.ports[0]
	var at := str(port["id"])
	var big := {"id": "a", "role": Planner.ORDER_TRADE, "port_id": at, "ships": [_ship("galleon"), _ship("frigate"), _ship("brig")]}
	var small := {"id": "b", "role": Planner.ORDER_TRADE, "port_id": at, "ships": [_ship("brig")]}
	nation["fleets"] = [big, small]
	nation["plan"] = {"war_ships": 10000000, "trade_ships": 0}

	# With room in the war budget the heaviest fleet turns to war.
	FleetAI.rebalance_trade(world, owner, true)
	if int(big["role"]) != Planner.ORDER_WAR or nation["fleets"].size() != 2:
		failed.append("turned %d" % int(big["role"]))

	# Without it, the smallest is sold in port as 1.3's 0xe9d70 sells a ship: the hull at the
	# yard's sale price, the men paid off at 25 and back in the port (0xeae80), and a sound hull
	# back on the list of a yard that has none of it (0x13480).
	big["role"] = Planner.ORDER_TRADE
	nation["plan"] = {"war_ships": 0, "trade_ships": 0}
	port["has_shipyard"] = true
	port["yard_work"] = {"brig": 0}
	port["sailors"] = 7
	var gold := int(nation["gold"])
	var bare: Dictionary = small["ships"][0]
	bare["sail"] = world.tech
	# The stores go back in whole months of the crew's eating (0xeaa30 with 0x148c0, issue #40):
	# 405 for a crew of 20 is 20 months, 400 back into the port's pool, and 5 go with the hull.
	bare["crew"] = 20
	bare["provisions"] = 405
	var pool := int(port.get("provision_pool", 0))
	var worth := world.ship_sale_price(bare, port) + int(bare.get("guns", 0)) * Balance.fort_gun_price(int(bare.get("gun_type", 1)) - 1) + int(bare.get("shot", 0)) * Balance.SHOT_PRICE + 400 * Balance.PROVISION_PRICE + 20 * Balance.SAILOR_PRICE
	FleetAI.rebalance_trade(world, owner, true)
	if nation["fleets"].size() != 1 or int(nation["gold"]) != gold + worth:
		failed.append("sold %d for %d, not %d" % [nation["fleets"].size(), int(nation["gold"]) - gold, worth])
	if int(port.get("provision_pool", 0)) != pool + 400:
		failed.append("the stores sold back to the pool: %d, not %d" % [int(port.get("provision_pool", 0)), pool + 400])
	if int(port["sailors"]) != 27 or int(port["yard_work"]["brig"]) != 1:
		failed.append("sale left sailors %d, yard %s" % [int(port["sailors"]), str(port["yard_work"])])
	# A damaged hull does not go back on the list.
	port["yard_work"] = {"brig": 0}
	var torn := {"id": "t", "role": Planner.ORDER_TRADE, "port_id": at, "ships": [_ship("brig")]}
	torn["ships"][0]["damage"] = 10
	torn["ships"][0]["sail"] = world.tech
	nation["fleets"].append(torn)
	FleetAI._sell_fleet(world, nation, torn)
	if int(port["yard_work"]["brig"]) != 0:
		failed.append("a damaged hull went back to the yard")
	port["has_shipyard"] = false

	# A war fleet with the fewest fit hulls turns to trade, or is sold.
	var war := {"id": "c", "role": 4, "port_id": at, "ships": [_ship("galleon")]}
	var good := {"id": "d", "role": 3, "port_id": at, "ships": [_ship("galleon"), _ship("frigate")]}
	nation["fleets"] = [war, good]
	nation["plan"] = {"war_ships": 0, "trade_ships": 10000000}
	FleetAI.rebalance_war(world, owner, true)
	if int(war["role"]) != Planner.ORDER_TRADE or int(good["role"]) != 3:
		failed.append("war to trade")
	# 1.3 0xd95cb: the trade budget must pass what is held + the fleet's value + 5000.
	war["role"] = 4
	var room := FleetAI.hull_value(world, [good], [Planner.ORDER_TRADE]) + FleetAI.hull_value(world, [war], [4])
	nation["plan"] = {"war_ships": 0, "trade_ships": room + FleetAI.REBALANCE_MARGIN}
	FleetAI.rebalance_war(world, owner, true)
	if nation["fleets"] != [good]:
		failed.append("war turned inside the margin")
	war = {"id": "c", "role": 4, "port_id": at, "ships": [_ship("galleon")]}
	nation["fleets"] = [war, good]
	nation["plan"] = {"war_ships": 0, "trade_ships": room + FleetAI.REBALANCE_MARGIN + 1}
	FleetAI.rebalance_war(world, owner, true)
	if int(war["role"]) != Planner.ORDER_TRADE:
		failed.append("war kept past the margin")
	war["role"] = 4
	FleetAI.rebalance_war(world, owner, false)
	if nation["fleets"] != [good]:
		failed.append("war sold")

	# Pirates: a fluyt goes while another ship stays; a yard sells them a frigate.
	world.pirates["gold"] = 1000000
	port["has_shipyard"] = true
	port["owner"] = "neutral"
	port["yard_work"] = {"frigate": 1}
	var pirate := {"id": "p", "master": Planner.PIRATES, "port_id": at, "ships": [_ship("fluyt"), _ship("brig")]}
	FleetAI._pirate_yard(world, pirate, port)
	var types: Array = pirate["ships"].map(func(ship: Dictionary) -> String: return str(ship["type"]))
	if types != ["brig", "frigate"]:
		failed.append("yard %s" % str(types))
	var lone := {"id": "q", "port_id": at, "ships": [_ship("fluyt")]}
	FleetAI._pirate_yard(world, lone, {"id": at})
	if lone["ships"].size() != 1:
		failed.append("last fluyt sold")

	# Their arming: a galleon's guns are byte 2, a fluyt's 3, others 0 (ship types one higher), of another type sold.
	var armed := _ship("galleon")
	armed["gun_type"] = 1
	armed["guns"] = 4
	FleetAI._arm_pirate(world, {"ships": [armed]})
	if int(armed["gun_type"]) != 3 or int(armed["guns"]) != Balance.gun_ports("galleon", 0):
		failed.append("arming %s" % str(armed))

	# The yard stop: only a yard with a brig, corvette or frigate.
	port["yard_work"] = {"galleon": 1}
	var fill := {at: 10}
	if not FleetAI._pirate_yard_stop(world, {"port_id": "", "ships": [_ship("brig")]}, fill).is_empty():
		failed.append("yard stop for a galleon")
	print("REBALANCE OK" if failed.is_empty() else "REBALANCE FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

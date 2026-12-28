extends SceneTree

# FUN_001042a0 (trade fleets) and FUN_001048b0 (war fleets): gun types by hull, and the
# limits by gun ports.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var owner := "spain"
	var spain: Dictionary = world.nations[owner]
	var port := {}
	for p in world.ports:
		if str(p["owner"]) == owner:
			port = p
			break
	spain["gold"] = 1000000
	# A trade fleet: a galleon and a fluyt with a large budget.
	spain["plan"] = {"trade_guns": 100000, "war_guns": 1000000}
	var galleon := FleetAI.new_ship(world, "galleon")
	var fluyt := FleetAI.new_ship(world, "fluyt")
	fluyt["guns"] = 4
	fluyt["gun_type"] = 3
	var trader := {"id": "t", "owner": owner, "role": Planner.ORDER_TRADE, "port_id": str(port["id"]), "ships": [galleon, fluyt]}
	(spain["fleets"] as Array).append(trader)
	FleetAI.arm_trader(world, owner, trader, port)
	# The fluyt's old guns become type 0 (gun_type 1); a galleon's are type 1.
	if int(fluyt["gun_type"]) != 1 or (int(galleon["guns"]) > 0 and int(galleon["gun_type"]) != 2):
		failed.append("types %d %d" % [fluyt["gun_type"], galleon["gun_type"]])
	# Two fluyts and galleons: the fluyt may take its full ports, the galleon half.
	var fluyt_ports := Balance.gun_ports("fluyt", int(fluyt["sail"]))
	var galleon_ports := Balance.gun_ports("galleon", int(galleon["sail"]))
	if int(fluyt["guns"]) > fluyt_ports or int(galleon["guns"]) > maxi((galleon_ports >> 2) * 2, galleon_ports / 5 * 4):
		failed.append("trade limits %d %d" % [fluyt["guns"], galleon["guns"]])
	if int(fluyt["guns"]) + int(galleon["guns"]) <= 4:
		failed.append("nothing bought")
	# A brig in a trade fleet carries none; its guns are sold.
	var brig := FleetAI.new_ship(world, "brig")
	brig["guns"] = 6
	var lone := {"id": "b", "owner": owner, "role": Planner.ORDER_TRADE, "port_id": str(port["id"]), "ships": [brig]}
	(spain["fleets"] as Array).append(lone)
	FleetAI.arm_trader(world, owner, lone, port)
	if int(brig["guns"]) != 0:
		failed.append("brig %d" % brig["guns"])
	# A war fleet: the frigate's type is 1, the galleon's 2. 1.3 0xd7570: with money each ship
	# arms to its full ports, 8 at a time, and never past them (0xeb4b0, 0x147b0 against 0x14e00).
	# The remake had stopped the first pass at half the ports and bought 8 whole, up to 7 past them.
	var frigate := FleetAI.new_ship(world, "frigate")
	var big := FleetAI.new_ship(world, "galleon")
	var war := {"id": "w", "owner": owner, "role": 3, "port_id": str(port["id"]), "ships": [frigate, big]}
	(spain["fleets"] as Array).append(war)
	FleetAI.arm_warship(world, owner, war, port)
	if int(frigate["gun_type"]) != 2 or int(big["gun_type"]) != 3:
		failed.append("war types %d %d" % [frigate["gun_type"], big["gun_type"]])
	var frigate_ports := Balance.gun_ports("frigate", int(frigate["sail"]))
	var big_ports := Balance.gun_ports("galleon", int(big["sail"]))
	if int(frigate["guns"]) != frigate_ports or int(big["guns"]) != big_ports:
		failed.append("war guns %d of %d, %d of %d" % [frigate["guns"], frigate_ports, big["guns"], big_ports])
	# Two ports free: 0xeb4b0 tries 8, then 7 down to 1, and buys the 2 that fit. The gold pays for
	# those 2.
	var near_full := FleetAI.new_ship(world, "frigate")
	var near_ports := Balance.gun_ports("frigate", int(near_full["sail"]))
	near_full["gun_type"] = 2
	near_full["guns"] = near_ports - 2
	var topped := {"id": "n", "owner": owner, "role": 3, "port_id": str(port["id"]), "ships": [near_full]}
	(spain["fleets"] as Array).append(topped)
	var gold_before := int(spain["gold"])
	FleetAI.arm_warship(world, owner, topped, port)
	if int(near_full["guns"]) != near_ports or gold_before - int(spain["gold"]) != 2 * Balance.fort_gun_price(1):
		failed.append("topped %d of %d, paid %d" % [near_full["guns"], near_ports, gold_before - int(spain["gold"])])
	# No budget: a war fleet buys nothing.
	spain["plan"] = {"war_guns": 0}
	var empty := FleetAI.new_ship(world, "corvette")
	var idle := {"id": "i", "owner": owner, "role": 3, "port_id": str(port["id"]), "ships": [empty]}
	(spain["fleets"] as Array).append(idle)
	FleetAI.arm_warship(world, owner, idle, port)
	if int(empty["guns"]) != 0:
		failed.append("no budget %d" % empty["guns"])
	print("FLEET ARMING " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

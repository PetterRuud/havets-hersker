extends SceneTree

## The trade chooser's head (FUN_00010bd0): a trade fleet takes escorts from a war fleet standing
## with it (FUN_00117190), joins a small trade fleet (FUN_00116c30) and evens out a large one
## (FUN_00116f60).

func _initialize() -> void:
	var failed: Array = []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5})
	var owner: String = world.nations.keys()[0]
	var nation: Dictionary = world.nations[owner]
	var port_id := ""
	for port in world.ports:
		if str(port["owner"]) == owner:
			port_id = str(port["id"])
	var hull := func(kind: String) -> Dictionary: return {"type": kind, "crew": 20, "provisions": 100, "guns": 4, "shot": 10, "cargo": {}}
	var trader := {"id": "t", "role": Planner.ORDER_TRADE, "port_id": port_id, "lane": [], "sell_id": "x", "ships": [hull.call("fluyt"), hull.call("galleon")]}
	var guard := {"id": "w", "role": Planner.ORDER_WAR, "port_id": port_id, "dest_id": "y", "lane": [], "ships": [hull.call("brig"), hull.call("corvette"), hull.call("corvette"), hull.call("frigate")]}
	nation["fleets"] = [trader, guard]
	world.pair_marks.clear()
	# Two cargo hulls and two ships want 2 x 2 - 2 + 1 = 3 escorts: both corvettes, then the brig.
	if not FleetAI.pair_trade(world, owner, trader):
		failed.append("no pairing")
	var kinds: Array = trader["ships"].map(func(ship: Dictionary) -> String: return str(ship["type"]))
	if kinds != ["fluyt", "galleon", "corvette", "corvette", "brig"]:
		failed.append("escorts %s" % str(kinds))
	# 1.3 0xe1d45..0xe1d66: only the trade fleet is marked (0x364db8), and only the war fleet loses
	# its port and course; the trade fleet keeps its sell port.
	if guard["ships"].size() != 1 or not world.pair_marks.has("t") or world.pair_marks.has("w"):
		failed.append("the war fleet kept %d, marks %s" % [guard["ships"].size(), str(world.pair_marks.keys())])
	if str(trader.get("sell_id", "")) != "x" or str(guard.get("dest_id", "")) != "":
		failed.append("escort stops: trader %s, guard %s" % [trader.get("sell_id", ""), guard.get("dest_id", "")])
	# The pair is not skipped (only one is marked), but 2 x 2 - 5 + 1 asks for no more escorts.
	if FleetAI.pair_trade(world, owner, trader):
		failed.append("paired twice")
	# A small trade fleet beside it is taken in, in slot order (FUN_00116c30 with BL = 1, 0xe1be6,
	# 0xdb67e): the galleon goes to the first free place, and the sell port and course are cleared.
	var small := {"id": "s", "role": Planner.ORDER_TRADE, "port_id": port_id, "lane": [], "ships": [hull.call("galleon")]}
	nation["fleets"].append(small)
	FleetAI.pair_trade(world, owner, trader)
	if nation["fleets"].has(small) or str(trader["ships"][0]["type"]) != "fluyt" or str(trader["ships"][5]["type"]) != "galleon" or trader["ships"].size() != 6:
		failed.append("the small fleet was not taken in: %d" % trader["ships"].size())
	if str(trader.get("sell_id", "x")) != "":
		failed.append("merge kept the sell port %s" % trader.get("sell_id", ""))
	# 0xe1c7d..0xe1cce: two trade fleets of 6 and 3 ships are dealt out by hull; both are marked and
	# both lose their sell ports. A pair both marked is passed over (0xe1b97..0xe1bb5).
	var third := {"id": "u", "role": Planner.ORDER_TRADE, "port_id": port_id, "lane": [], "sell_id": "z", "ships": [hull.call("brig"), hull.call("brig"), hull.call("brig")]}
	trader["sell_id"] = "x"
	nation["fleets"] = [trader, third]
	world.pair_marks.clear()
	if not FleetAI.pair_trade(world, owner, trader) or trader["ships"].size() + third["ships"].size() != 9 or absi(trader["ships"].size() - third["ships"].size()) > 1:
		failed.append("split %d/%d" % [trader["ships"].size(), third["ships"].size()])
	if not world.pair_marks.has("t") or not world.pair_marks.has("u") or str(trader.get("sell_id", "")) != "" or str(third.get("sell_id", "")) != "":
		failed.append("split marks %s, sell ports %s %s" % [str(world.pair_marks.keys()), trader.get("sell_id", ""), third.get("sell_id", "")])
	third["ships"] = [hull.call("brig")]
	if FleetAI.pair_trade(world, owner, trader):
		failed.append("a pair marked both ways met again")
	world.pair_marks.erase("u")
	if not FleetAI.pair_trade(world, owner, trader):
		failed.append("a pair marked one way was passed over")
	# 1.3 0xdb890: the ships go by hull, and within a hull by place, A's then B's, to the halves in
	# turn; A's men are dealt over A and both fleets' over B (the pool is not taken from); the goods
	# fill A first.
	var named := func(kind: String, tag: String) -> Dictionary:
		var ship: Dictionary = hull.call(kind)
		ship["name"] = tag
		ship["crew"] = 10
		ship["guns"] = 0
		ship["shot"] = 0
		ship["provisions"] = 0
		ship["damage"] = 0
		ship["sail"] = 0
		return ship
	var left_fleet := {"id": "a", "role": Planner.ORDER_TRADE, "port_id": port_id, "lane": [], "ships": [named.call("fluyt", "a0"), named.call("brig", "a1"), named.call("fluyt", "a2"), named.call("fluyt", "a3"), named.call("fluyt", "a4")]}
	var right_fleet := {"id": "b", "role": Planner.ORDER_TRADE, "port_id": port_id, "lane": [], "ships": [named.call("brig", "b0"), named.call("brig", "b1"), named.call("brig", "b2"), named.call("brig", "b3"), named.call("galleon", "b4")]}
	left_fleet["ships"][0]["cargo"] = {"grain": 6}
	nation["fleets"] = [left_fleet, right_fleet]
	world.pair_marks.clear()
	FleetAI.pair_trade(world, owner, left_fleet)
	var tags := func(group: Dictionary) -> Array: return group["ships"].map(func(ship: Dictionary) -> String: return str(ship["name"]))
	var men := func(group: Dictionary) -> int:
		var sum := 0
		for ship: Dictionary in group["ships"]:
			sum += int(ship["crew"])
		return sum
	if tags.call(left_fleet) != ["b0", "b1", "b3", "a2", "a4"] or tags.call(right_fleet) != ["a1", "b2", "a0", "a3", "b4"]:
		failed.append("split order %s / %s" % [str(tags.call(left_fleet)), str(tags.call(right_fleet))])
	if men.call(left_fleet) != 50 or men.call(right_fleet) != 100:
		failed.append("split men %d / %d" % [men.call(left_fleet), men.call(right_fleet)])
	if world.cargo_amount(left_fleet, "grain") != 6:
		failed.append("split goods %d on A" % world.cargo_amount(left_fleet, "grain"))
	# FUN_001050e0, the ship service: in a neutral yard under the budget less 10000 a lone fluyt
	# buys a fluyt and a galleon, then escorts while it holds no more than twice its cargo hulls.
	var yard := {}
	for port in world.ports:
		if bool(port.get("has_shipyard", false)) and str(port["owner"]) == "neutral":
			yard = port
			break
	if yard.is_empty():
		failed.append("no neutral yard")
	else:
		for kind in ["fluyt", "galleon", "corvette", "brig", "frigate"]:
			(yard["yard_work"] as Dictionary)[kind] = 1
		var lone := {"id": "l", "role": Planner.ORDER_TRADE, "port_id": str(yard["id"]), "lane": [], "ships": [hull.call("fluyt")]}
		nation["fleets"] = [lone]
		nation["gold"] = 1000000
		nation["plan"] = {"trade_ships": 10000000}
		if not FleetAI.trade_service(world, owner, lone, yard, true) or lone["ships"].size() != 1:
			failed.append("the test run bought or said no")
		FleetAI.trade_service(world, owner, lone, yard)
		var bought: Array = lone["ships"].map(func(ship: Dictionary) -> String: return str(ship["type"]))
		if bought != ["fluyt", "fluyt", "galleon", "corvette", "brig", "frigate"]:
			failed.append("service bought %s" % str(bought))
		# Over the budget and under 150000 gold, the first ship is sold.
		nation["plan"] = {"trade_ships": 0}
		nation["gold"] = 100000
		FleetAI.trade_service(world, owner, lone, yard)
		if lone["ships"].size() != 5:
			failed.append("over budget kept %d" % lone["ships"].size())
	# FUN_0013fde0..FUN_00140050: after a merge the men go by most crew, the shot by guns, the
	# stores by men, and the goods to the ship with the most free hold.
	var full := {"type": "fluyt", "crew": 100, "provisions": 2000, "guns": 4, "shot": 80, "cargo": {"grain": 10}, "damage": 0, "sail": 0}
	var bare := {"type": "fluyt", "crew": 0, "provisions": 0, "guns": 4, "shot": 0, "cargo": {}, "damage": 0, "sail": 0}
	var pair := {"ships": [full, bare]}
	FleetAI.share_out(world, pair)
	if int(full["crew"]) != 50 or int(bare["crew"]) != 50 or int(full["shot"]) != 40 or int(bare["provisions"]) != 1000:
		failed.append("shares %d/%d men, %d shot, %d stores" % [full["crew"], bare["crew"], full["shot"], bare["provisions"]])
	# 1.3 0xebc80: the second round's mark is the largest of guns x (men per gun + 1), 3 x least,
	# least + 30 (40 for a fluyt), dealt in shares of pool x want / all wants. 70 men: both to 10
	# in the first round, then 25 and 21 of the 50 left, and the 4 after that in small shares, so
	# the two end a few men apart whichever ship the random start takes first.
	var gunned := {"type": "fluyt", "crew": 70, "provisions": 0, "guns": 6, "shot": 0, "cargo": {}, "damage": 0, "sail": 0}
	var plain := {"type": "fluyt", "crew": 0, "provisions": 0, "guns": 0, "shot": 0, "cargo": {}, "damage": 0, "sail": 0}
	FleetAI.share_out(world, {"ships": [gunned, plain]})
	if int(plain["crew"]) + int(gunned["crew"]) != 70 or absi(int(plain["crew"]) - int(gunned["crew"])) > 6:
		failed.append("second round %d/%d men" % [gunned["crew"], plain["crew"]])
	# A ship that cannot take its whole share takes it in halving steps and is closed: a fluyt whose
	# hold leaves room for 9 men is offered 10, takes 5, 2 and 1, and gets no more.
	var laden := {"type": "fluyt", "crew": 0, "provisions": 0, "guns": 4, "shot": 0, "cargo": {}, "damage": 0, "sail": 0}
	for load in 400:
		laden["cargo"] = {"grain": load}
		if FleetAI.crew_cap(world, laden) < 10:
			laden["cargo"] = {"grain": maxi(0, load - 1)}
			break
	for stores in 2000:
		laden["provisions"] = stores
		if FleetAI.crew_cap(world, laden) <= 9:
			break
	if FleetAI.crew_cap(world, laden) != 9:
		failed.append("set-up: no hold for 9 men (%d)" % FleetAI.crew_cap(world, laden))
	else:
		var left := FleetAI.deal_crew(world, [laden], 100)
		if int(laden["crew"]) != 8 or left != 92:
			failed.append("halving steps: %d men aboard, %d left" % [laden["crew"], left])
	# 1.3 0xec200 and 0xec560: the shot and the stores are dealt in the same rounds, each ship held
	# by its setter (0x14700: 999 shot; 0x14900: 65535 stores, and the hold), and what no ship takes
	# comes back to the caller, which drops it.
	var gunner := {"type": "galleon", "crew": 30, "provisions": 0, "guns": 26, "gun_type": 1, "shot": 0, "cargo": {}, "damage": 0, "sail": 0}
	var shot_left := FleetAI.deal_stock(world, [gunner], "shot", 1500)
	if int(gunner["shot"]) != 999 or shot_left != 501:
		failed.append("shot held to 999: %d aboard, %d left" % [gunner["shot"], shot_left])
	var victualler := {"type": "fluyt", "crew": 20, "provisions": 0, "guns": 4, "gun_type": 1, "shot": 0, "cargo": {}, "damage": 0, "sail": 0}
	var stores_left := FleetAI.deal_stock(world, [victualler], "provisions", 100000)
	if stores_left <= 0 or stores_left + int(victualler["provisions"]) != 100000 or not FleetAI.stock_fits(world, victualler, "provisions", int(victualler["provisions"])):
		failed.append("stores past the hold: %d aboard, %d left" % [victualler["provisions"], stores_left])
	elif FleetAI.stock_fits(world, victualler, "provisions", int(victualler["provisions"]) + 10):
		failed.append("stores stopped short: %d aboard" % victualler["provisions"])
	# The harbor's buttons (0xcd964) pool a wreck's shot too, and it takes none back while another
	# ship is open.
	var sound := {"type": "brig", "crew": 20, "provisions": 0, "guns": 4, "gun_type": 1, "shot": 0, "cargo": {}, "damage": 0, "sail": 0}
	var wreck := {"type": "brig", "crew": 20, "provisions": 0, "guns": 4, "gun_type": 1, "shot": 100, "cargo": {}, "damage": 100, "sail": 0}
	FleetAI.spread(world, [sound, wreck], "shot")
	if int(sound["shot"]) != 100 or int(wreck["shot"]) != 0:
		failed.append("the wreck's shot: %d and %d" % [sound["shot"], wreck["shot"]])
	if int((full["cargo"] as Dictionary).get("grain", 0)) + int((bare["cargo"] as Dictionary).get("grain", 0)) != 10:
		failed.append("goods lost in the share")
	print("TRADE PAIRING " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

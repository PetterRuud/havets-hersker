extends SceneTree

# The human's fleets through a step (1.3 0x8fc15..0x8fe19, issue #16): phase 0 runs the chooser
# and the care step of a fleet under an order before it moves; phase 1 runs the move 0x8e270 once a
# move, the chooser again after each one that counts (with the switch [0x364db4] set, so only then
# may it attack a port from the sea), and berths a fleet lying at rest on a port's point once it
# may enter and can pay the fee (0x8e2dc..0x8e311, 0x99470).
func _initialize() -> void:
	var failed := []
	var world := _world()
	var home: Dictionary = world.ports[0]

	# Phase 0 before the move: a trader given its order in port sails in the same step. Its first call
	# leaves the berth (0x8e31f..0x8e356) and the calls after it step, so with two moves due it is under
	# way by the step's end.
	var trader := {"id": "fleet-t", "name": "Trader", "task": Planner.ORDER_TRADE, "port_id": str(home["id"]), "dest_id": "", "lane": [], "ships": [_ship("fluyt", 4)]}
	world.fleets.append(trader)
	var left_in_step := false
	var set_off := false
	var cost := maxi(1, int(Balance.MOVE_COST / Balance.range_fact))
	for step in 6:
		trader["move_left"] = -cost
		var lay_before := (trader.get("lane", []) as Array).size()
		world.tick_step()
		if lay_before < 2 and (trader.get("lane", []) as Array).size() >= 2:
			set_off = str(trader.get("port_id", "")) == "" and not trader.has("leaving")
			left_in_step = int(trader.get("segment", 0)) > 0 or int(trader.get("segment_progress", 0)) > 0
			break
	if not set_off or not left_in_step:
		failed.append("the trader did not sail in the step its order sent it off (set off %s, moved %s)" % [set_off, left_in_step])
	world.fleets.erase(trader)

	# Leaving a berth takes the step's first call (issue #42): a fleet given a course in port makes one
	# step fewer than the same fleet already at sea on that course, and with no move due it still
	# leaves (the leave is tested before the last call's DL, 0x8e361).
	world = _world()
	var from_port: Dictionary = world.ports[0]
	var lane: Dictionary = world.lane_between(str(from_port["id"]), str(world.ports[1]["id"]))
	var leaver := {"id": "fleet-l", "name": "Leaver", "task": 0, "port_id": str(from_port["id"]), "dest_id": "", "lane": [], "ships": [_ship("brig", 0)]}
	leaver["order"] = {"points": (lane["points"] as Array).duplicate(), "dest_id": str(world.ports[1]["id"]), "wind": 1.0}
	world.fleets.assign([leaver])
	world.apply_orders()
	var at_sea := leaver.duplicate(true)
	at_sea["id"] = "fleet-a"
	at_sea.erase("leaving")
	if str(leaver.get("leaving", "")) != str(from_port["id"]):
		failed.append("a course laid in port did not mark the berth left (%s)" % leaver.get("leaving", ""))
	world.fleets.append(at_sea)
	leaver["move_left"] = -cost
	at_sea["move_left"] = -cost
	world._player_moves(leaver)
	world._player_moves(at_sea)
	var behind := leaver.duplicate(true)
	world._move_once(behind, true)
	if leaver.has("leaving") or [int(behind["segment"]), int(behind["segment_progress"])] != [int(at_sea["segment"]), int(at_sea["segment_progress"])] \
			or [int(leaver["segment"]), int(leaver["segment_progress"])] == [int(at_sea["segment"]), int(at_sea["segment_progress"])]:
		failed.append("the leaver was not one step behind: %s against %s" % [[leaver["segment"], leaver["segment_progress"]], [at_sea["segment"], at_sea["segment_progress"]]])
	var idle := {"id": "fleet-i", "name": "Idle", "task": 0, "port_id": str(from_port["id"]), "dest_id": "", "lane": [], "ships": [_ship("brig", 0)]}
	idle["order"] = {"points": (lane["points"] as Array).duplicate(), "dest_id": str(world.ports[1]["id"]), "wind": 1.0}
	world.fleets.assign([idle])
	world.apply_orders()
	idle["move_left"] = 100000
	world._player_moves(idle)
	if idle.has("leaving") or int(idle["segment"]) != 0 or int(idle["segment_progress"]) != 0:
		failed.append("with no move due the call did not just leave the berth")
	# A computer's fleet leaves the same way (sail_moves).
	var spanish := {"id": "fleet-sp", "port_id": str(from_port["id"]), "dest_id": "", "lane": [], "role": 0, "ships": [_ship("brig", 0)]}
	var spanish_sea := spanish.duplicate(true)
	spanish["leaving"] = str(from_port["id"])
	for one in [spanish, spanish_sea]:
		one["lane"] = (lane["points"] as Array).duplicate()
		one["segment"] = 0
		one["segment_progress"] = 0
		one["port_id"] = ""
		one["move_left"] = -cost
		world.sail_moves(one, "spain")
	var spanish_behind := spanish.duplicate(true)
	world._move_once(spanish_behind, false)
	if spanish.has("leaving") or [int(spanish_behind["segment"]), int(spanish_behind["segment_progress"])] != [int(spanish_sea["segment"]), int(spanish_sea["segment_progress"])]:
		failed.append("the computer's leaver was not one step behind")
	# A fleet under an order given a course by hand is fitted out as it leaves (0xd6790): its men
	# short of the crew it wants are hired from the port with the player's gold.
	var ordered := {"id": "fleet-f", "name": "Fitted", "task": Planner.ORDER_TRADE, "port_id": str(from_port["id"]), "dest_id": "", "lane": [], "ships": [_ship("fluyt", 4)]}
	ordered["ships"][0]["crew"] = 15
	from_port["sailors"] = 500
	ordered["order"] = {"points": (lane["points"] as Array).duplicate(), "dest_id": str(world.ports[1]["id"]), "wind": 1.0}
	world.fleets.assign([ordered])
	world.apply_orders()
	var gold_before := world.gold
	world._player_moves(ordered)
	if int(ordered["ships"][0]["crew"]) <= 15 or world.gold >= gold_before:
		failed.append("the ordered fleet was not fitted out as it left: crew %d, gold %d to %d" % [ordered["ships"][0]["crew"], gold_before, world.gold])

	# The calls left after a question (issue #42): a fleet stopped by its attack question makes the
	# calls it had left as the clock runs again, before the next step's own; it ends where a fleet with
	# no question does.
	world = _world()
	var asked := {"id": "fleet-q", "name": "Asked", "task": 0, "port_id": "", "dest_id": "", "lane": (lane["points"] as Array).duplicate(), "segment": 0, "segment_progress": 0, "anchor": (lane["points"] as Array).back(), "move_left": -cost, "ships": [_ship("brig", 0)]}
	var free := asked.duplicate(true)
	free["id"] = "fleet-n"
	world.fleets.assign([asked, free])
	world.reports.append({"fleet_id": "fleet-q", "film": "escrd11"})
	world._player_moves(asked)
	world._player_moves(free)
	var owed_calls: Array = asked.get("calls_owed", [])
	if owed_calls.size() != 2 or int(owed_calls[0]) != 0 or int(owed_calls[1]) < 2 or int(asked["segment_progress"]) != 0 or int(asked["segment"]) != 0:
		failed.append("the asked fleet did not keep its calls: %s, at %s" % [owed_calls, [asked["segment"], asked["segment_progress"]]])
	# The question still waiting (the clock would not run, but a step forced through keeps them).
	world.fleets.erase(free)
	world.tick_step()
	world.fleets.append(free)
	if not asked.has("calls_owed") or int(asked["segment_progress"]) != 0:
		failed.append("the kept calls were made while the question waited")
	world.reports.clear()
	world.tick_step()
	if asked.has("calls_owed") or [int(asked["segment"]), int(asked["segment_progress"])] != [int(free["segment"]), int(free["segment_progress"])]:
		failed.append("after the question the asked fleet is at %s, the free one at %s" % [[asked["segment"], asked["segment_progress"]], [free["segment"], free["segment_progress"]]])

	# The switch: a war fleet lying on the point of the port its attack chooser names attacks only in
	# the chooser after the move (FleetAI.player_after_move), never in phase 0 or the care step.
	world = _world()
	# Every other port is the player's, so Cadiz is the one the attack chooser can name.
	var target := world.port_by_id("cadiz")
	for port in world.ports:
		if port != target:
			port["owner"] = "player"
	target["fort_cannons"] = 0
	var hunter := {"id": "fleet-w", "name": "Hunter", "task": Planner.ORDER_WAR, "port_id": "", "dest_id": "", "lane": [], "anchor": Vector2(target["water"]), "ships": [_ship("frigate", 26), _ship("frigate", 26), _ship("frigate", 26)]}
	world.fleets.assign([hunter])
	FleetAI.player_after_move(world, hunter)
	if _films(world, "escrd12") != 1:
		target = {}
	if target.is_empty():
		failed.append("no port the war chooser attacks from its point")
	else:
		var anchor := Vector2(target.get("water", target["map"]))
		hunter = {"id": "fleet-w", "name": "Hunter", "task": Planner.ORDER_WAR, "port_id": "", "dest_id": "", "lane": [], "anchor": anchor, "ships": [_ship("frigate", 26), _ship("frigate", 26), _ship("frigate", 26)]}
		world.fleets.assign([hunter])
		world.reports.clear()
		FleetAI.player_phase0(world, hunter)
		if world.reports.any(func(report: Dictionary) -> bool: return report.get("film", "") == "escrd12"):
			failed.append("phase 0 offered the attack from the sea")
		if world.sea_attack:
			failed.append("the switch left on")
		# Berthed, the switch does not let it attack (0xd6360 wants +0x24c clear).
		var berthed := hunter.duplicate(true)
		berthed["port_id"] = str(target["id"])
		world.fleets.assign([berthed])
		world.reports.clear()
		world.sea_attack = true
		if FleetAI.switch_lets(world, "player", berthed):
			failed.append("the switch let a berthed fleet attack")
		world.sea_attack = false
		if not FleetAI.switch_lets(world, "spain", berthed):
			failed.append("a computer's fleet needs no switch")

	# A fleet turned away from a full harbor goes in once there is room: one [ZielVoll], no news
	# while it waits, then one [ImHafen] and one fee.
	world = _world()
	var harbor := world.port_by_id("cadiz")
	harbor["harbor_fee"] = 50
	if harbor.is_empty():
		failed.append("no foreign open port with a fee")
	else:
		var spot := Vector2(harbor.get("water", harbor["map"]))
		var lying := []
		for n in 5:
			var other := {"id": "fleet-f%d" % n, "name": "F%d" % n, "task": 0, "port_id": str(harbor["id"]), "dest_id": "", "lane": [], "anchor": spot, "ships": [_ship("brig", 0)]}
			lying.append(other)
			world.fleets.append(other)
		var comer := {"id": "fleet-c", "name": "Comer", "task": 0, "port_id": "", "dest_id": str(harbor["id"]), "lane": [spot + Vector2(-1, 0), spot], "segment": 0, "segment_progress": 0.0, "anchor": spot, "ships": [_ship("brig", 0), _ship("brig", 0)]}
		world.fleets.append(comer)
		var due := world.harbor_due(comer, harbor)
		world.reports.clear()
		var fee_before := int((world.books["spend"] as Dictionary).get("harbor_fee", 0))
		for step in 4:
			comer["move_left"] = 1
			world.tick_step()
		if str(comer.get("port_id", "")) != "" or str(comer.get("refuse_reason", "")) != "full":
			failed.append("the comer was not turned away from the full harbor: berth '%s', reason '%s'" % [comer.get("port_id", ""), comer.get("refuse_reason", "")])
		if _films(world, "escrd07") != 1:
			failed.append("[ZielVoll] told %d times" % _films(world, "escrd07"))
		world.fleets.erase(lying[0])
		var gold_was := world.gold
		var orders_was := int((world.books["earn"] as Dictionary).get("orders", 0))
		world.tick_step()
		if str(comer.get("port_id", "")) != str(harbor["id"]):
			failed.append("the comer did not go in once there was room")
		if _films(world, "escrd09") != 1 or _films(world, "escrd07") != 1:
			failed.append("news on going in: [ImHafen] %d, [ZielVoll] %d" % [_films(world, "escrd09"), _films(world, "escrd07")])
		if int((world.books["spend"] as Dictionary).get("harbor_fee", 0)) - fee_before != due or world.gold != gold_was - due:
			failed.append("the fee: booked %d, gold %d to %d, due %d" % [int((world.books["spend"] as Dictionary).get("harbor_fee", 0)) - fee_before, gold_was, world.gold, due])
		if int((world.books["earn"] as Dictionary).get("orders", 0)) != orders_was:
			failed.append("the fee came back as orders income")

	# A fleet under an order whose course ends lies on the port's point; the next move takes it in.
	world = _world()
	var dest: Dictionary = world.ports[1]
	var spot2 := Vector2(dest.get("water", dest["map"]))
	var explorer := {"id": "fleet-e", "name": "Explorer", "task": Planner.ORDER_EXPLORE, "port_id": "", "dest_id": str(dest["id"]), "lane": [spot2 + Vector2(-1, 0), spot2], "segment": 0, "segment_progress": 0.0, "anchor": spot2, "ships": [_ship("brig", 0)]}
	world.fleets.append(explorer)
	world.step_in_round = 5
	world._arrive(explorer, false, true)
	if str(explorer.get("port_id", "")) != "":
		failed.append("an ordered fleet went in at the course's end")
	if not world.berth_lying(explorer, dest) or str(explorer.get("port_id", "")) != str(dest["id"]):
		failed.append("the next move did not take it in")

	# Through the step: a war fleet whose course ends on Cadiz's point with moves left asks, and lies
	# at sea until the question has been shown; it does not go in on the calls after.
	world = _world()
	var cadiz := world.port_by_id("cadiz")
	for port in world.ports:
		if port != cadiz:
			port["owner"] = "player"
	cadiz["fort_cannons"] = 0
	var water := Vector2(cadiz["water"])
	var raider := {"id": "fleet-w", "name": "Raider", "task": Planner.ORDER_WAR, "port_id": "", "dest_id": "cadiz", "lane": [water + Vector2(-1, 0), water], "segment": 0, "segment_progress": 0.0, "anchor": water, "move_left": -200, "ships": [_ship("frigate", 26), _ship("frigate", 26), _ship("frigate", 26)]}
	world.fleets.assign([raider])
	world.reports.clear()
	world.tick_step()
	if _films(world, "escrd12") != 1 or str(raider.get("port_id", "")) != "":
		failed.append("the raider's question: asked %d, berth '%s'" % [_films(world, "escrd12"), raider.get("port_id", "")])
	world.tick_step()
	if str(raider.get("port_id", "")) != "":
		failed.append("the raider went in while its question waited")

	# A trader under an order sails on a lane its chooser laid, goes in and trades. It goes in and
	# sets off again within one step (its chooser runs after each move call), so its [ImHafen] tells.
	world = _world()
	var trade_home: Dictionary = world.ports[0]
	var voyager := {"id": "fleet-v", "name": "Voyager", "task": Planner.ORDER_TRADE, "port_id": str(trade_home["id"]), "dest_id": "", "lane": [], "ships": [_ship("fluyt", 4)]}
	world.fleets.append(voyager)
	var went_in := false
	for step in 600:
		var cargo_before := world.cargo_used(voyager)
		world.tick_step()
		var told := world.reports.any(func(report: Dictionary) -> bool: return report.get("film", "") == "escrd09" and report.get("fleet_id", "") == "fleet-v")
		world.reports.clear()
		if told:
			went_in = true
			if world.cargo_used(voyager) == cargo_before:
				failed.append("the trader went in and did not trade")
			break
	if not went_in:
		failed.append("the trader never went into another port")

	# A course the player sets for a fleet under an order ends on the port, which takes it in.
	world = _world()
	var start: Dictionary = world.ports[0]
	var goal := world.port_by_id("trinidad")
	var sent := {"id": "fleet-s", "name": "Sent", "task": Planner.ORDER_EXPLORE, "port_id": str(start["id"]), "dest_id": "", "lane": [], "ships": [_ship("brig", 0)]}
	world.fleets.append(sent)
	var why := Commands.SailToPort.new("fleet-s", "trinidad").apply(world)
	var reached := false
	for step in 600:
		if why != "":
			break
		world.tick_step()
		world.reports.clear()
		if str(sent.get("port_id", "")) == "trinidad":
			reached = true
			break
		if (sent.get("lane", []) as Array).size() < 2 and str(sent.get("port_id", "")) == "" and FleetAI.port_at_point(world, sent).is_empty():
			break
	if why != "" or not reached:
		failed.append("the sent fleet did not go into Trinidad (%s; berth '%s', at %s, water %s)" % [why, sent.get("port_id", ""), world.fleet_position(sent), goal["water"]])

	# The fee of a fleet under an order is paid once from the player's gold, not booked back as orders.
	world = _world()
	var due_port := world.port_by_id("cadiz")
	due_port["harbor_fee"] = 50
	var waiter := {"id": "fleet-o", "name": "Waiter", "task": Planner.ORDER_WAR, "port_id": "", "dest_id": "", "lane": [], "anchor": Vector2(due_port["water"]), "stranded": true, "ships": [_ship("brig", 0), _ship("brig", 0)]}
	world.fleets.assign([waiter])
	var owed := world.harbor_due(waiter, due_port)
	var gold_then := world.gold
	var orders_then := int((world.books["earn"] as Dictionary).get("orders", 0))
	world.tick_step()
	if str(waiter.get("port_id", "")) != "cadiz" or world.gold != gold_then - owed or int((world.books["earn"] as Dictionary).get("orders", 0)) != orders_then:
		failed.append("the waiting ordered fleet's berth: '%s', gold %d to %d, fee %d" % [waiter.get("port_id", ""), gold_then, world.gold, owed])

	print("PLAYER STEPS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _world() -> World:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 7
	world.gold = 200000
	for port in world.ports:
		if str(port["id"]) not in world.discovered:
			world.discovered.append(str(port["id"]))
	world.step_in_round = 5
	return world


func _films(world: World, film: String) -> int:
	return world.reports.filter(func(report: Dictionary) -> bool: return report.get("film", "") == film).size()


func _ship(hull: String, guns: int) -> Dictionary:
	var crew: int = {"fluyt": 40, "frigate": 200, "brig": 40}[hull]
	return {"type": hull, "crew": crew, "guns": guns, "gun_type": 2, "shot": guns * 25, "morale": 0, "provisions": crew * 20, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}

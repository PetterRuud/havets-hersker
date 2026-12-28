extends SceneTree

# notes/multiplayer.md, step 5: a battle between two humans online is fought at the host. A host
# and two guests in one process, each with its own link; the guests are the two sides. The guest
# whose turn it is (Sweden, the world's "player") attacks the other guest's fleet (Spain's) and
# sends the battle to the host with its world. Each guest gets the opening with its own side, gives
# its orders over the wire, and sees them in the host's states; orders forged for the other side
# are refused, whatever side the wire claims. A truce offered by both ends the fight, and the world
# comes back to the guest that holds it, the outcome in it.

const PORT := 24741

var failed := []


func _branch(name: String) -> NetLink:
	var holder := Node.new()
	holder.name = name
	root.add_child(holder)
	set_multiplayer(SceneMultiplayer.new(), NodePath("/root/" + name))
	var link := NetLink.new()
	link.name = "Net"
	holder.add_child(link)
	return link


func _wait(check: Callable, frames := 400) -> bool:
	for _i in frames:
		if check.call():
			return true
		await process_frame
	return check.call()


func _ship() -> Dictionary:
	return {"type": "frigate", "crew": 80, "guns": 10, "gun_type": 2, "shot": 100, "morale": 0, "provisions": 800, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}


func _initialize() -> void:
	await process_frame
	var host := _branch("HostSide")
	var sweden := _branch("SwedenSide")
	var spain := _branch("SpainSide")
	await process_frame
	if host.host("Anna", PORT, "hav") != OK:
		failed.append("could not host")
	var joined := {}
	sweden.joined.connect(func() -> void: joined["sweden"] = true)
	spain.joined.connect(func() -> void: joined["spain"] = true)
	sweden.join("Bjørn", "127.0.0.1", PORT, "hav")
	spain.join("Carmen", "127.0.0.1", PORT, "hav")
	if not await _wait(func() -> bool: return joined.size() == 2 and host.players.size() == 3):
		failed.append("the guests did not join")
		_end()
		return
	host.take_nation(0)
	sweden.take_nation(1)
	spain.take_nation(2)
	if not await _wait(func() -> bool: return host.peer_of(1) == sweden.my_id() and host.peer_of(2) == spain.my_id()):
		failed.append("the nations were not taken: %s" % str(host.players))
	# Sweden's world: three human seats, Sweden in the chair.
	var charts: Array = BattleHost.charts()
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 9, "seats": [0, 1, 2], "level": 1})
	world.battle_screens = true
	Seats.sit(world, 1)
	if world.human_nation != 1 or not Seats.parked(world, Balance.NATION_IDS[2]):
		failed.append("Sweden is not in the chair")
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"])) + Vector2(40, 0)
	var ours := {"id": "sweden-1", "name": "Svea", "port_id": "", "lane": [], "anchor": at, "ships": [_ship(), _ship()]}
	world.fleets.append(ours)
	var theirs := {"id": "spain-1", "name": "Armada", "port_id": "", "lane": [], "anchor": at, "ships": [_ship(), _ship()], "owner": Balance.NATION_IDS[2]}
	FleetAI.nation_fleets(world.nations[Balance.NATION_IDS[2]]).append(theirs)
	# The game begins and the world goes to Sweden for its turn.
	host.start_game()
	var turns: Array = []
	sweden.turn_arrived.connect(func(bytes: PackedByteArray) -> void: turns.append(bytes))
	host.pass_world(SaveGame.to_bytes(world), 1)
	if not await _wait(func() -> bool: return not turns.is_empty()):
		failed.append("the turn did not reach Sweden")
	if host.holder != sweden.my_id():
		failed.append("the holder is %d" % host.holder)
	# Each machine's view of the battle.
	var opened := {}
	var states := {"sweden": [], "spain": []}
	var refusals := {"sweden": [], "spain": []}
	for pair in [["sweden", sweden], ["spain", spain]]:
		var key: String = pair[0]
		var link: NetLink = pair[1]
		link.battle_opened.connect(func(data: Dictionary) -> void: opened[key] = data)
		link.battle_state.connect(func(state: Dictionary) -> void: states[key].append(state))
		link.refused.connect(func(text: String) -> void: refusals[key].append(text))
	var host_opened := [false]
	host.battle_opened.connect(func(_data: Dictionary) -> void: host_opened[0] = true)
	var back: Array = []
	sweden.battle_back.connect(func(bytes: PackedByteArray, data: Dictionary) -> void: back.append([bytes, data]))
	var over: Array = []
	spain.battle_over.connect(func(data: Dictionary) -> void: over.append(data))
	# A machine not holding the world cannot start a battle.
	var entry := {"owner": "player", "fleet": ours, "target": theirs, "target_owner": Balance.NATION_IDS[2]}
	world.pending_battles.append(entry)
	spain.battle_to_host(SaveGame.to_bytes(world), world.battle_ids(entry))
	for _i in 20:
		await process_frame
	if host.battle_host.running() or not opened.is_empty():
		failed.append("a battle from a machine without the world was fought")
	# Sweden attacks: the battle goes to the host with the world.
	sweden.battle_to_host(SaveGame.to_bytes(world), world.battle_ids(entry))
	if not await _wait(func() -> bool: return opened.has("sweden") and opened.has("spain")):
		failed.append("the battle did not open on both sides: %s" % str(opened.keys()))
		_end()
		return
	if host_opened[0]:
		failed.append("the host, no side, was shown the battle")
	if int(opened["sweden"]["side"]) != 0 or int(opened["spain"]["side"]) != 1:
		failed.append("sides: Sweden %s, Spain %s" % [opened["sweden"]["side"], opened["spain"]["side"]])
	var battle: BattleSim = host.battle_host.battle
	if battle == null or battle.auto_sides != [false, false]:
		failed.append("the humans' sides are steered by the computer: %s" % (str(battle.auto_sides) if battle != null else "no battle"))
		_end()
		return
	# Each machine builds the battle from the opening, as the view will show it.
	var spain_world := World.new()
	if SaveGame.apply_bytes(spain_world, charts, opened["spain"]["world"]) != "":
		failed.append("Spain could not take the battle's world")
	var mirror := BattleSim.mirror(spain_world, opened["spain"]["battle"])
	if mirror.units.size() != battle.units.size() or mirror.attacker != "player" or mirror.defender != Balance.NATION_IDS[2]:
		failed.append("Spain's battle is not the host's: %d units, %s against %s" % [mirror.units.size(), mirror.attacker, mirror.defender])
	if spain_world.battle_from_ids(opened["spain"]["ids"]).is_empty():
		failed.append("Spain could not find the battle's fleets")
	var sweden_units: Array = []
	var spain_units: Array = []
	for index in battle.units.size():
		(sweden_units if int(battle.units[index]["side"]) == 0 else spain_units).append(index)
	# Honest orders, each for one's own ship, over the wire.
	var wire := func(command: Object, side := -1) -> Dictionary:
		var data := Commands.to_wire(command)
		if side >= 0:
			data["fields"]["side"] = side
		return data
	sweden.battle_order(wire.call(Commands.BattleOrder.new(sweden_units[0], {"kind": "hold"})))
	spain.battle_order(wire.call(Commands.BattleOrder.new(spain_units[0], {"kind": "attack", "target": sweden_units[1]})))
	if not await _wait(func() -> bool: return str(battle.units[sweden_units[0]]["order"].get("kind", "")) == "hold" and str(battle.units[spain_units[0]]["order"].get("kind", "")) == "attack"):
		failed.append("the orders did not reach the host's battle: %s, %s" % [battle.units[sweden_units[0]]["order"], battle.units[spain_units[0]]["order"]])
	# The states carry them back to both machines.
	if not await _wait(func() -> bool: return states["spain"].any(func(state: Dictionary) -> bool: return str(state["units"][spain_units[0]]["order"].get("kind", "")) == "attack" and str(state["units"][sweden_units[0]]["order"].get("kind", "")) == "hold")):
		failed.append("Spain's states do not show the orders")
	# Each machine's packets come by themselves: Sweden's may be a frame behind Spain's.
	if not await _wait(func() -> bool: return states["sweden"].any(func(state: Dictionary) -> bool: return int(state["clock"]) > 0)):
		failed.append("Sweden's states do not move")
	# ENet never holds a player's states back on a line whose delay varies (NetLink._keep_states).
	for link: NetLink in [sweden, spain]:
		var line := (host.multiplayer.multiplayer_peer as ENetMultiplayerPeer).get_peer(link.my_id())
		if line.get_statistic(ENetPacketPeer.PEER_PACKET_THROTTLE_DECELERATION) != 0 or line.get_statistic(ENetPacketPeer.PEER_PACKET_THROTTLE) != ENetPacketPeer.PACKET_THROTTLE_SCALE:
			failed.append("the line to a player is throttled: %s, falling by %s" % [line.get_statistic(ENetPacketPeer.PEER_PACKET_THROTTLE), line.get_statistic(ENetPacketPeer.PEER_PACKET_THROTTLE_DECELERATION)])
	# Forged orders: none changes the battle, and each is refused to its sender.
	var sweden_before: Dictionary = (battle.units[sweden_units[0]]["order"] as Dictionary).duplicate(true)
	var spain_before: Dictionary = (battle.units[spain_units[0]]["order"] as Dictionary).duplicate(true)
	var forged_by_spain := [
		# The other side's ship, honestly from Spain's side.
		[wire.call(Commands.BattleOrder.new(sweden_units[0], {"kind": "flee"})), "That ship is not yours."],
		# The other side's ship, claiming the other side.
		[wire.call(Commands.BattleOrder.new(sweden_units[0], {"kind": "flee"}), 0), "That ship is not yours."],
		# Its own ship against its own side.
		[wire.call(Commands.BattleOrder.new(spain_units[0], {"kind": "attack", "target": spain_units[1]})), "That order cannot be given."],
		# A course off the field.
		[wire.call(Commands.BattleOrder.new(spain_units[0], {"kind": "move", "cells": [BattleSim.COLS * BattleSim.ROWS + 5]})), "That order cannot be given."],
		# A port's defender, in a battle at sea (the port's owner chooses it, BattleHost.start).
		[wire.call(Commands.BattleGuard.new("", true)), "There is no defender to choose."],
		# Not a battle's command at all.
		[wire.call(Commands.SetHarborFee.new("x", 1)), "That order cannot be given."],
	]
	for pair in forged_by_spain:
		spain.battle_order(pair[0])
	sweden.battle_order(wire.call(Commands.BattleOrder.new(spain_units[0], {"kind": "hold"}), 1))
	if not await _wait(func() -> bool: return refusals["spain"].size() >= forged_by_spain.size() and refusals["sweden"].size() >= 1):
		failed.append("refusals: Spain %s, Sweden %s" % [refusals["spain"], refusals["sweden"]])
	else:
		for index in forged_by_spain.size():
			if str(refusals["spain"][index]) != GameText.ui(str(forged_by_spain[index][1])):
				failed.append("Spain's forgery %d refused with \"%s\"" % [index, refusals["spain"][index]])
		if str(refusals["sweden"][0]) != GameText.ui("That ship is not yours."):
			failed.append("Sweden's forgery refused with \"%s\"" % refusals["sweden"][0])
	if str(battle.units[sweden_units[0]]["order"].get("kind", "")) != str(sweden_before.get("kind", "")) or str(battle.units[spain_units[0]]["order"].get("kind", "")) != str(spain_before.get("kind", "")):
		failed.append("a forged order changed the battle: %s, %s" % [battle.units[sweden_units[0]]["order"], battle.units[spain_units[0]]["order"]])
	# The Computerkampf switch claimed for the other side switches only the sender's.
	spain.battle_order(wire.call(Commands.BattleAuto.new(true), 0))
	if not await _wait(func() -> bool: return bool(battle.auto_sides[1])):
		failed.append("Spain's Computerkampf did not switch")
	if bool(battle.auto_sides[0]):
		failed.append("Spain switched Sweden's side to the computer")
	spain.battle_order(wire.call(Commands.BattleAuto.new(false)))
	# The host's own player has no side in this battle.
	var host_refused: Array = []
	host.refused.connect(func(text: String) -> void: host_refused.append(text))
	host.battle_order(wire.call(Commands.BattleTruce.new(true), 0))
	if host_refused.is_empty() or bool(battle.truce[0]):
		failed.append("the host's own order was taken: %s" % str(battle.truce))
	# Both offer a truce; the fight ends, runs on for its close, and the world goes back to Sweden.
	host.battle_host.hurry = 40.0
	sweden.battle_order(wire.call(Commands.BattleTruce.new(true)))
	spain.battle_order(wire.call(Commands.BattleTruce.new(true)))
	if not await _wait(func() -> bool: return not back.is_empty() and not over.is_empty(), 1200):
		failed.append("the battle did not end (result %d, truce %s)" % [battle.result, str(battle.truce)])
		_end()
		return
	if host.battle_host.running():
		failed.append("the host's battle still runs")
	var told: Dictionary = back[0][1]
	if int(told["final"]["result"]) != BattleSim.TRUCE or int(over[0]["final"]["result"]) != BattleSim.TRUCE:
		failed.append("the result: Sweden %s, Spain %s" % [told["final"]["result"], over[0]["final"]["result"]])
	if over[0].has("world"):
		failed.append("Spain, not holding the world, was sent it")
	var after := World.new()
	if SaveGame.apply_bytes(after, charts, back[0][0]) != "":
		failed.append("the world that came back does not load")
	elif after.battle_from_ids(told["ids"]).is_empty():
		failed.append("the battle's fleets are not in the world that came back")
	elif after.human_nation != 1 or after.owner_fleet("player", "sweden-1").is_empty() or after.owner_fleet(Balance.NATION_IDS[2], "spain-1").is_empty():
		failed.append("the world came back changed in who holds what")
	# The fight's resentment is in it: Spain's against the attacker (FUN_00026940).
	if int(after.resentment.get(Balance.NATION_IDS[2], {}).get("player", 0)) <= int(world.resentment.get(Balance.NATION_IDS[2], {}).get("player", 0)):
		failed.append("the battle left no mark in the world: %s" % str(after.resentment.get(Balance.NATION_IDS[2], {})))
	# Orders after the end are refused.
	spain.battle_order(wire.call(Commands.BattleOrder.new(spain_units[0], {"kind": "hold"})))
	if not await _wait(func() -> bool: return refusals["spain"].size() > forged_by_spain.size()):
		failed.append("an order after the end was not answered")
	elif str(refusals["spain"][-1]) != GameText.ui("No battle is being fought."):
		failed.append("an order after the end: %s" % refusals["spain"][-1])
	_end()


func _end() -> void:
	print("ONLINE BATTLE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

extends SceneTree

# notes/multiplayer.md, steps 5 and 7: the battle fought at the host (BattleHost), without the
# network. England's player (the holder, peer 1) attacks a port held by France's player at another
# machine (peer 7).
# - The port's owner chooses its defender (FUN_0002dcb0, Commands.BattleGuard) from their own
#   machine, as a local human does; the battle stands at clock 0 until then. Only the port's side
#   may choose. A machine that goes before choosing has the fleet with the most guns chosen for it,
#   as a computer owner has; a port with no fleet lying there needs no choice.
# - One speed for the battle, set by any machine that shows it (as either half of the split screen),
#   back to the start level at a result; the battle stands while any machine holds it for a first
#   help, and a machine that goes lets its hold go.
# - Each event goes out in several states, numbered: a mirror that misses a state still gets its
#   shots from the next, and one that gets a state twice takes them once.
# - The mirror view of the port's owner shows the choice of defenders.

var failed := []


func _ship(guns := 10) -> Dictionary:
	return {"type": "frigate", "crew": 80, "guns": guns, "gun_type": 2, "shot": 100, "morale": 0, "provisions": 800, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}


## England in the chair, France parked; a Swedish port with two fleets lying there (the second
## with more guns), or none, and England's fleet off it.
func _setup(guards := true) -> Array:
	var world := World.new()
	world.new_game(BattleHost.charts()[0], {"map": 0, "year": 1540, "seed": 9, "seats": [0, 1], "level": 1})
	world.battle_screens = true
	var france := Balance.NATION_IDS[1]
	var port: Dictionary = {}
	for each in world.ports:
		if str(each["owner"]) == france:
			port = each
			break
	for fleet in FleetAI.nation_fleets(world.nations[france]):
		if str(fleet.get("port_id", "")) == str(port["id"]):
			fleet["port_id"] = ""
	if guards:
		FleetAI.nation_fleets(world.nations[france]).append({"id": "france-small", "name": "Lille", "port_id": str(port["id"]), "lane": [], "anchor": Vector2(port["map"]), "ships": [_ship(4)], "owner": france})
		FleetAI.nation_fleets(world.nations[france]).append({"id": "france-big", "name": "Store", "port_id": str(port["id"]), "lane": [], "anchor": Vector2(port["map"]), "ships": [_ship(20), _ship(20)], "owner": france})
	var at := Vector2(port.get("water", port["map"])) + Vector2(30, 0)
	var ours := {"id": "england-1", "name": "Home", "port_id": "", "lane": [], "anchor": at, "ships": [_ship(), _ship()]}
	world.fleets.append(ours)
	var entry := {"owner": "player", "fleet": ours, "port": port}
	world.pending_battles.append(entry)
	return [world, entry]


func _owner_of(nation: int) -> int:
	return {0: 1, 1: 7}.get(nation, 0)


func _start(guards := true) -> Array:
	var made := _setup(guards)
	var world: World = made[0]
	var bytes := SaveGame.to_bytes(world)
	var host := BattleHost.new()
	var err := host.start(bytes, world.battle_ids(made[1]), 1, _owner_of)
	if err != "":
		failed.append("the battle did not start: %s" % err)
	return [host, bytes, made]


func _wire(command: Object) -> Dictionary:
	return Commands.to_wire(command)


func _initialize() -> void:
	# --- The defender's choice -------------------------------------------------------------------
	var started := _start()
	var host: BattleHost = started[0]
	var battle := host.battle
	if host.sides.get(1, -1) != 0 or host.sides.get(7, -1) != 1:
		failed.append("sides %s" % str(host.sides))
	if battle.guard_chosen or not battle.port_battle:
		failed.append("the defender was chosen for the port's owner")
	var state := host.step(1.0)
	if battle.clock != 0 or not host.standing() or not bool(state.get("held", false)):
		failed.append("the battle ran before the defender was chosen (clock %d)" % battle.clock)
	if host.order(1, _wire(Commands.BattleGuard.new("france-big", true))) != GameText.ui("There is no defender to choose."):
		failed.append("the attacker chose the port's defender")
	if host.order(7, _wire(Commands.BattleGuard.new("england-1", true))) != GameText.ui("That fleet cannot defend the port."):
		failed.append("a fleet not in the port was taken")
	# A preview places the fleet on the field; the clock still stands.
	if host.order(7, _wire(Commands.BattleGuard.new("france-small"))) != "" or str(battle.defender_fleet.get("id", "")) != "france-small" or battle.guard_chosen:
		failed.append("the preview: %s" % battle.defender_fleet.get("id", ""))
	host.step(1.0)
	if battle.clock != 0:
		failed.append("the preview started the clock")
	if host.order(7, _wire(Commands.BattleGuard.new("france-small", true))) != "" or not battle.guard_chosen:
		failed.append("the owner's choice was not taken")
	if not host.entry.has("defended_port") or str((host.entry.get("target", {}) as Dictionary).get("id", "")) != "france-small":
		failed.append("the chosen fleet does not defend: %s" % str(host.entry.keys()))
	if host.order(7, _wire(Commands.BattleGuard.new("france-big", true))) == "":
		failed.append("a second choice was taken")
	host.step(1.0)
	if battle.clock <= 0 or host.standing():
		failed.append("the battle did not start after the choice")

	# The port's machine goes before it chooses: chosen for it, the fleet with the most guns.
	started = _start()
	host = started[0]
	host.drop(7)
	if not host.battle.guard_chosen or str(host.battle.defender_fleet.get("id", "")) != "france-big":
		failed.append("no defender chosen when the owner went: %s" % host.battle.defender_fleet.get("id", ""))
	if not host.battle.auto_sides[1]:
		failed.append("the side of the machine that went is not the computer's")

	# No fleet lying there: the fort defends, and nothing is waited for.
	started = _start(false)
	host = started[0]
	if not host.battle.guard_chosen or host.standing():
		failed.append("a port with no fleet waited for a choice")

	# --- The mirror view of the port's owner offers the choice -----------------------------------------
	started = _start()
	host = started[0]
	var charts := BattleHost.charts()
	var theirs := World.new()
	if SaveGame.apply_bytes(theirs, charts, started[1]) != "":
		failed.append("the world did not apply")
	var opening := host.opening_for(7, started[1])
	var view: Control = preload("res://src/view/battle/sea_battle.gd").new()
	root.add_child(view)
	var mirror := BattleSim.mirror(theirs, opening["battle"])
	view.open(theirs, mirror, theirs.battle_from_ids(opening["ids"]), int(opening["side"]))
	var offered: Array = view.guards.map(func(fleet: Dictionary) -> String: return str(fleet.get("id", "")))
	if offered != ["france-small", "france-big", ""]:
		failed.append("the owner's mirror offers %s" % str(offered))
	var given: Array = []
	view.submit = func(command: Object) -> String:
		given.append(Commands.to_wire(command))
		return ""
	view.step_guard(-1)
	view.take_guard()
	var taken: Dictionary = given[-1].get("fields", {}) if not given.is_empty() else {}
	if given.size() != 2 or str(taken.get("fleet_id", "")) != "france-big" or not bool(taken.get("take", false)):
		failed.append("the view's choice: %s" % str(given))
	for wire in given:
		host.order(7, wire)
	if not host.battle.guard_chosen or str(host.battle.defender_fleet.get("id", "")) != "france-big":
		failed.append("the view's choice did not reach the host's battle")
	var attacker_view: Control = preload("res://src/view/battle/sea_battle.gd").new()
	root.add_child(attacker_view)
	attacker_view.open(theirs, BattleSim.mirror(theirs, host.opening_for(1, started[1])["battle"]), {}, 0)
	if not attacker_view.guards.is_empty():
		failed.append("the attacker's mirror offers defenders")
	# A mirror's speed goes to the host.
	var paced: Array = []
	attacker_view.pace = func(level: int) -> void: paced.append(level)
	attacker_view._set_speed(2)
	if paced.size() != 1 or int(paced[0]) != attacker_view.speed:
		failed.append("the mirror's speed did not go out: %s" % str(paced))

	# --- One speed, and the hold for a first help ------------------------------------------------
	started = _start(false)
	host = started[0]
	battle = host.battle
	host.pace(7, 15, false)
	state = host.step(0.2)
	if host.speed != 15 or int(state.get("speed", -1)) != 15:
		failed.append("the speed from the defender's machine: %d" % host.speed)
	host.pace(99, 2, true)
	if host.speed != 15 or host.standing():
		failed.append("a machine not watching set the pace")
	host.pace(1, -1, true)
	var clock := battle.clock
	state = host.step(1.0)
	if battle.clock != clock or not bool(state.get("held", false)) or host.speed != 15:
		failed.append("the battle ran under a first help")
	host.pace(1, -1, false)
	host.step(1.0)
	if battle.clock <= clock:
		failed.append("the hold was not let go")
	host.pace(7, -1, true)
	host.drop(7)
	if host.standing():
		failed.append("the hold of a machine that went stays")
	# A result brings the speed back to the start level (0x38216).
	for unit: Dictionary in battle.units:
		if int(unit["side"]) == 0:
			unit["state"] = BattleSim.STRUCK
	for _i in 50:
		host.step(0.1)
		if battle.result != -1:
			break
	if battle.result == -1:
		failed.append("no result")
	elif host.speed != preload("res://src/view/battle/sea_battle.gd").start_speed():
		failed.append("the speed after the result: %d" % host.speed)

	# --- Events numbered and sent again -----------------------------------------------------------
	started = _start(false)
	host = started[0]
	host.battle.auto_sides = [true, true]
	var all := BattleSim.mirror(theirs, {})
	var lossy := BattleSim.mirror(theirs, {})
	var states: Array = []
	for _i in 600:
		var now := host.step(0.1)
		if not now.is_empty():
			states.append(now)
		if host.battle.result != -1:
			break
	for index in states.size():
		all.follow(states[index])
		# Every third state is lost on the line; the second of each pair is had twice.
		if index % 3 != 2:
			lossy.follow(states[index])
			if index % 3 == 1:
				lossy.follow(states[index])
	var numbers := func(mirror_battle: BattleSim) -> Array:
		return mirror_battle.events.map(func(event: Dictionary) -> int: return int(event.get("seq", 0)))
	var seen: Array = numbers.call(all)
	if seen.size() < 5:
		failed.append("too few events to test: %d" % seen.size())
	if numbers.call(lossy) != seen:
		failed.append("the lossy mirror took %d events of %d" % [numbers.call(lossy).size(), seen.size()])
	var unique := {}
	for number in seen:
		unique[number] = true
	if unique.size() != seen.size() or seen.has(0):
		failed.append("events taken twice or unnumbered")
	view.queue_free()
	attacker_view.queue_free()
	print("ONLINE BATTLE HOST " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

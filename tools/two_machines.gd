extends SceneTree

## Issue #4, the two-machine check (notes/multiplayer.md) without two people: this script is one of the two machines, and plays
## its side of an online game by itself against the other. Run it on any two machines, or twice on one. It has no window, and
## needs nothing of the original's, only tools/fetch-webrtc.sh for a game by code:
##
##   Godot --headless --path . -s tools/two_machines.gd -- host [port=24680] [say=FILE]          the host, by address
##   Godot --headless --path . -s tools/two_machines.gd -- host code [say=FILE]                  the host, by a code
##   Godot --headless --path . -s tools/two_machines.gd -- join=ADDRESS[:PORT] | join=CODE       the guest
##
## The host writes "READY" and its code, or its port, to FILE. Both play the same plan and check what the other did from the
## world they are handed: a wrong password is refused; MONTHS months, the guest and the host with their turns in each, the
## computers' rounds between; in month 2 the guest attacks the host's fleet and in month 3 the host the guest's, each side
## steering its own ships until both offer a truce; in month 4 the guest is gone in its own turn and comes back for it. How it goes:
##   (nothing)     it leaves, and joins again
##   gone=crash    the program is killed. Start the guest again with `back` added, and it takes its seat and goes on
##   gone=cut      it says "CUT NOW" (and writes it to say=FILE), and waits for the line to be cut (tools/bad_line.py)
## `relay` lets a game by code only through the TURN relay. Each line is a check, "ok" or "FAIL"; the last is TWO MACHINES OK
## or FAIL, and the program's answer 0 or 1.

const PASSWORD := "sjekk"
const NAMES := ["Mac", "PC"]
const MONTHS := 5
## The battles go on for this long before the truce, in seconds.
const FIGHT := 25.0
## How long a side waits for the other, in seconds: a turn of a month is some seconds on a slow machine.
const PATIENCE := 150.0

var link: NetLink
var world := World.new()
var seat := 0
var arguments := {}
var failed: Array = []
var turns: Array = []
var began := Time.get_ticks_msec()
var to_the_end := false


func _initialize() -> void:
	for word: String in OS.get_cmdline_user_args():
		arguments[word.get_slice("=", 0)] = word.substr(word.find("=") + 1) if "=" in word else ""
	if not arguments.has("host") and not arguments.has("join"):
		print("host or join=...? See the head of tools/two_machines.gd")
		quit(1)
		return
	seat = 0 if arguments.has("host") else 1
	await process_frame
	if not FileAccess.file_exists("res://src/data/worlds.json"):
		_make_up_a_chart()
	link = NetLink.new()
	link.name = "Net"
	link.upnp_on = false
	# A script is a new player each time (OnlinePlayer.mine). This one is known again when it is started anew, as a game is.
	link.me.id = ("two machines " + NAMES[seat]).md5_text()
	root.add_child(link)
	link.left.connect(func(reason: String) -> void: print("      the link has ended: ", reason))
	link.turn_arrived.connect(func(bytes: PackedByteArray) -> void: turns.append(bytes))
	print("%s on %s, Godot %s" % [NAMES[seat], OS.get_name(), Engine.get_version_info()["string"]])
	if seat == 0:
		await _host()
	else:
		await _guest()
	# A script error ends a side's part without a word.
	if failed.is_empty() and not to_the_end:
		failed.append("stopped before the end")
	if failed.is_empty():
		print("TWO MACHINES OK")
	else:
		print("TWO MACHINES FAIL ", "; ".join(failed))
	quit(0 if failed.is_empty() else 1)


# --- The two sides ---------------------------------------------------------------------------------

func _host() -> void:
	if arguments.has("code"):
		if arguments.has("relay"):
			_only_relay()
		link.host_code(NAMES[0], PASSWORD)
		if not await _wait(func() -> bool: return link.code != "", "the code server gives a code"):
			return
		_say("READY " + link.code)
	else:
		var port := int(arguments.get("port", NetLink.DEFAULT_PORT))
		if not _check(link.host(NAMES[0], port, PASSWORD) == OK, "hosts on port %d" % port):
			return
		_say("READY %d" % port)
	if not await _wait(func() -> bool: return link.peer_of(1) > 0, "the guest joins and takes a nation", 900.0):
		return
	print("      the guest is linked %s" % _line())
	link.take_nation(0)
	world.new_game(BattleHost.charts()[0], {"map": 0, "year": 1540, "seed": 4, "level": 1, "seats": [0, 1], "names": {0: NAMES[0], 1: NAMES[1]}})
	world.captain = NAMES[0]
	world.stop_for_battles = false
	link.start_game(world.seats)
	link.share_world(SaveGame.to_bytes(world))
	for month in range(1, MONTHS + 1):
		if month > 1 and not await _take_turn("month %d comes to the host" % month):
			return
		if month > 1:
			_check(_fee(Balance.owner_for(1)) == _fee_of(1, month - 1), "month %d: what the guest did last month is there" % month)
		if month == 3 and not await _attack():
			return
		_play_month(month)
		if month == 4:
			link.player_away.connect(func(_who: String) -> void: print("      the guest is gone after %.1f s of its turn" % _since(gone_at)), CONNECT_ONE_SHOT)
			gone_at = Time.get_ticks_msec()
		_hand_over()
		if month == 2 and not await _defend():
			return
	if await _take_turn("the last turn comes to the host"):
		_check(_fee(Balance.owner_for(1)) == _fee_of(1, MONTHS), "what the guest did in the last month is there")
	link.leave()
	await _rest(1.0)
	to_the_end = true


var gone_at := 0


func _guest() -> void:
	if arguments.has("relay"):
		_only_relay()
	var first := 1
	if arguments.has("back"):
		first = 4
	else:
		var reason := await _join("feil")
		_check(reason == "Wrong password.", "a wrong password is refused with the reason (%s)" % reason)
	var refused := await _join(PASSWORD)
	if not _check(refused == "", "joins%s (%s)" % [" again" if first > 1 else "", refused if refused != "" else _line()]):
		return
	if first == 1:
		link.take_nation(1)
	var ended := [false]
	link.left.connect(func(_reason: String) -> void: ended[0] = true)
	for month in range(first, MONTHS + 1):
		if not await _take_turn("month %d comes to the guest" % month):
			return
		_check(_fee(Balance.owner_for(0)) == _fee_of(0, month), "month %d: what the host did is there" % month)
		if month == 4 and not arguments.has("back"):
			if not await _go_and_come_back():
				return
			_check(_fee(Balance.owner_for(0)) == _fee_of(0, month), "month 4: the turn is given again as it was handed over")
		if month == 2 and not await _attack():
			return
		_play_month(month)
		ended[0] = false
		_hand_over()
		if month == 2 and not await _defend():
			return
	await _wait(func() -> bool: return ended[0], "hears that the host leaves")
	to_the_end = true


## In the guest's own turn: gone, and back for it.
func _go_and_come_back() -> bool:
	world.gold += 7777  # lost with the turn
	match str(arguments.get("gone", "")):
		"crash":
			_say("GONE")
			OS.kill(OS.get_process_id())
			await _rest(10.0)
			return false
		"cut":
			var lost := [""]
			link.left.connect(func(reason: String) -> void: lost[0] = reason, CONNECT_ONE_SHOT)
			_say("CUT NOW")
			var cut := Time.get_ticks_msec()
			if not await _wait(func() -> bool: return lost[0] != "", "notices that the line is gone"):
				return false
			print("      after %.1f s: %s" % [_since(cut), lost[0]])
		_:
			link.leave()
	turns.clear()
	var tries := 0
	var reason := "-"
	while reason != "" and tries < 30:
		tries += 1
		await _rest(2.0)
		reason = await _join(PASSWORD)
	if not _check(reason == "", "takes its seat back, try %d (%s)" % [tries, reason]):
		return false
	return await _take_turn("the turn comes back")


## "" when the host lets us in, or why not.
func _join(password: String) -> String:
	var said := ["-"]
	var is_in := func() -> void: said[0] = ""
	var is_out := func(reason: String) -> void: said[0] = reason
	link.joined.connect(is_in)
	link.join_failed.connect(is_out)
	var to := str(arguments["join"])
	if "." in to:
		link.join(NAMES[1], to.get_slice(":", 0), int(to.get_slice(":", 1)) if ":" in to else NetLink.DEFAULT_PORT, password)
	else:
		link.join_code(NAMES[1], to, password)
	var start := Time.get_ticks_msec()
	while said[0] == "-" and _since(start) < 60.0:
		await process_frame
	link.joined.disconnect(is_in)
	link.join_failed.disconnect(is_out)
	return said[0] if said[0] != "-" else "no answer in 60 s"


# --- The turns -------------------------------------------------------------------------------------

func _take_turn(what: String) -> bool:
	var start := Time.get_ticks_msec()
	if not await _wait(func() -> bool: return not turns.is_empty(), what):
		return false
	var bytes: PackedByteArray = turns.pop_front()
	var problem := SaveGame.apply_bytes(world, BattleHost.charts(), bytes)
	world.stop_for_battles = false
	Seats.remote = [1 - seat]
	print("      after %.1f s, %d KB" % [_since(start), bytes.size() / 1024])
	return _check(problem == "" and world.human_nation == seat, "the world is for nation %d %s" % [seat, problem])


## Something of its own each month, by which the other side sees that the world is the one handed over: the harbor's fee.
func _play_month(month: int) -> void:
	_own_port(world, "player")["harbor_fee"] = _fee_of(seat, month)
	for _step in Balance.ROUND_STEPS + 2:
		world.apply_orders()
		world.tick_step()
		world.reports.clear()
		if world.seat_due or world.rounds_open:
			break
	var guard := 0
	while world.rounds_open and guard < 200:
		guard += 1
		world.run_rounds()
		world.reports.clear()
	_check(world.seat_due, "month %d is played to its end" % month)


func _hand_over() -> void:
	world.take_seat()
	link.pass_world(SaveGame.to_bytes(world), world.human_nation, world.seats)


static func _fee_of(nation: int, month: int) -> int:
	return Balance.HARBOR_FEE_STEP * ((month * 2 + nation) % Balance.HARBOR_FEE_STEPS)


static func _own_port(in_world: World, owner: String) -> Dictionary:
	for port: Dictionary in in_world.ports:
		if str(port["owner"]) == owner:
			return port
	return {}


func _fee(owner: String) -> int:
	return int(_own_port(world, owner).get("harbor_fee", -1))


# --- The battles -----------------------------------------------------------------------------------

func _ship() -> Dictionary:
	return {"type": "frigate", "crew": 160, "guns": 20, "gun_type": 2, "shot": 400, "morale": 0, "provisions": 800, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}


## The holder of the world attacks the other's fleet, and gets the world back with the outcome.
func _attack() -> bool:
	var other := Balance.owner_for(1 - seat)
	var at := Vector2(_own_port(world, "player").get("water", Vector2(300, 200))) + Vector2(40, 0)
	var ours := {"id": "check-1", "name": "Svea", "port_id": "", "lane": [], "anchor": at, "ships": [_ship(), _ship()]}
	var theirs := {"id": "check-2", "name": "Armada", "port_id": "", "lane": [], "anchor": at, "ships": [_ship(), _ship()], "owner": other}
	world.fleets.append(ours)
	FleetAI.nation_fleets(world.nations[other]).append(theirs)
	var entry := {"owner": "player", "fleet": ours, "target": theirs, "target_owner": other}
	world.pending_battles.append(entry)
	var back: Array = []
	link.battle_back.connect(func(bytes: PackedByteArray, told: Dictionary) -> void: back.append([bytes, told]), CONNECT_ONE_SHOT)
	var bytes := SaveGame.to_bytes(world)
	var ids := world.battle_ids(entry)
	if not await _fight("attacks", func() -> bool: return not back.is_empty(), func() -> void: link.battle_to_host(bytes, ids)):
		return false
	var problem := SaveGame.apply_bytes(world, BattleHost.charts(), back[0][0])
	world.stop_for_battles = false
	_check(problem == "" and world.human_nation == seat and not world.battle_from_ids(back[0][1]["ids"]).is_empty(), "the world is back with the outcome %s" % problem)
	# They were made for this battle only.
	world.fleets.assign(world.fleets.filter(func(fleet: Dictionary) -> bool: return fleet["id"] != "check-1"))
	var fleets: Array = FleetAI.nation_fleets(world.nations[other])
	fleets.assign(fleets.filter(func(fleet: Dictionary) -> bool: return fleet["id"] != "check-2"))
	return true


func _defend() -> bool:
	var over: Array = []
	link.battle_over.connect(func(told: Dictionary) -> void: over.append(told), CONNECT_ONE_SHOT)
	return await _fight("is attacked", func() -> bool: return not over.is_empty(), func() -> void: pass)


## Both sides: orders for the own ships, FIGHT seconds of states, then the truce.
func _fight(what: String, ended: Callable, begin: Callable) -> bool:
	var opened: Array = []
	var states: Array = []
	var refusals: Array = []
	var on_open := func(data: Dictionary) -> void: opened.append(data)
	var on_state := func(state: Dictionary) -> void: states.append([Time.get_ticks_msec(), state])
	var on_refused := func(text: String) -> void: refusals.append(text)
	link.battle_opened.connect(on_open)
	link.battle_state.connect(on_state)
	link.refused.connect(on_refused)
	begin.call()
	if not await _wait(func() -> bool: return not opened.is_empty() and not states.is_empty(), "%s: the battle opens" % what):
		return false
	var side := int(opened[0]["side"])
	var there := World.new()
	SaveGame.apply_bytes(there, BattleHost.charts(), opened[0]["world"])
	var battle := BattleSim.mirror(there, opened[0]["battle"])
	var mine: Array = range(battle.units.size()).filter(func(i: int) -> bool: return int(battle.units[i]["side"]) == side)
	var foes: Array = range(battle.units.size()).filter(func(i: int) -> bool: return int(battle.units[i]["side"]) != side)
	var before: Array = mine.map(func(i: int) -> String: return str(states[0][1]["units"][i]["order"].get("kind", "none")))
	for i in mine.size():
		link.battle_order(Commands.to_wire(Commands.BattleOrder.new(mine[i], {"kind": "attack", "target": foes[i % foes.size()]})))
	var sent := Time.get_ticks_msec()
	var obeyed := func() -> bool: return mine.all(func(i: int) -> bool: return str(states[-1][1]["units"][i]["order"].get("kind", "")) == "attack")
	if await _wait(obeyed, "%s: its ships obey" % what, 20.0):
		print("      after %.2f s, orders before: %s" % [_since(sent), before])
	# The attacker sets the speed for both, the fastest.
	var fastest: int = BattleHost.BattleView.SPEED_LEVELS - 1
	if side == 0:
		link.battle_pace(fastest, false)
	await _wait(func() -> bool: return int(states[-1][1]["speed"]) == fastest, "%s: the speed is the attacker's" % what, 20.0)
	# An order for the other's ship is refused.
	link.battle_order(Commands.to_wire(Commands.BattleOrder.new(foes[0], {"kind": "hold"})))
	await _wait(func() -> bool: return refusals.size() == 1, "%s: an order for the other's ship is refused" % what, 20.0)
	while _since(sent) < FIGHT and not ended.call():
		await process_frame
	link.battle_order(Commands.to_wire(Commands.BattleTruce.new(true)))
	var raised := Time.get_ticks_msec()
	if not await _wait(ended, "%s: the battle ends" % what):
		return false
	var flags := {}
	for state: Array in states:
		flags[state[1]["truce"]] = "%.1f s" % ((int(state[0]) - raised) / 1000.0)
	print("      %.1f s after this side's white flag; last seen with the flags %s; refused: %s" % [_since(raised), flags, refusals.slice(1)])
	link.battle_opened.disconnect(on_open)
	link.battle_state.disconnect(on_state)
	link.refused.disconnect(on_refused)
	var longest := 0
	var backward := 0
	var numbers := {}
	var last := 0
	for i in states.size():
		if i > 0:
			longest = maxi(longest, int(states[i][0]) - int(states[i - 1][0]))
			backward += int(int(states[i][1]["clock"]) < int(states[i - 1][1]["clock"]))
		for event: Dictionary in states[i][1].get("events", []):
			numbers[int(event["seq"])] = true
			last = maxi(last, int(event["seq"]))
	var time := (int(states[-1][0]) - int(states[0][0])) / 1000.0
	print("      %d states in %.1f s, the longest wait %.1f s; %d of %d events seen" % [states.size(), time, longest / 1000.0, numbers.size(), last])
	_check(backward == 0, "%s: no state is older than the one before" % what)
	_check(numbers.size() == last and last > 0, "%s: every shot and hit is seen" % what)
	return true


# --- The line --------------------------------------------------------------------------------------

## The game's Rendezvous, but it tells the other side only the relay's addresses, so no direct link can form.
class RelayOnly extends Rendezvous:
	func _send(msg: Dictionary) -> void:
		if msg["t"] == "candidate" and not " typ relay" in str(msg["name"]):
			return
		if msg.has("sdp"):
			msg["sdp"] = "\r\n".join(Array(str(msg["sdp"]).split("\r\n")).filter(func(line: String) -> bool:
				return not line.begins_with("a=candidate") or " typ relay" in line))
		super(msg)


func _only_relay() -> void:
	link.child_entered_tree.connect(func(child: Node) -> void:
		if child is Rendezvous and not child is RelayOnly:
			# A new script starts with empty variables, so what the link has set is put back.
			var was := {}
			for property: Dictionary in child.get_property_list():
				if int(property["usage"]) & PROPERTY_USAGE_SCRIPT_VARIABLE:
					was[property["name"]] = child.get(property["name"])
			child.set_script(RelayOnly)
			for key: String in was:
				child.set(key, was[key])
			print("      only through the relay"))


## What is known of the line to the other machine.
func _line() -> String:
	var enet := link.multiplayer.multiplayer_peer as ENetMultiplayerPeer
	if enet == null:
		return "by code"
	var other := enet.get_peer(1 if seat == 1 else link.peer_of(1))
	return "by address, %d ms there and back" % other.get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME) if other != null else ""


# --- Without the original's files ------------------------------------------------------------------

## The charts and the battles' seas are the original's, so a checkout without them (GitHub's machines) plays on a sea of our
## own with a port for each nation. Both sides must be without them.
func _make_up_a_chart() -> void:
	var ports: Array = []
	for nation in 4:
		ports.append({"id": "port-%d" % nation, "name": "Port %d" % (nation + 1), "x": 120 + 400 * (nation % 2), "y": 100 + 280 * (nation / 2),
				"water": [120 + 400 * (nation % 2), 100 + 280 * (nation / 2)], "lots": [], "town": 18, "yard": true, "fort": 10, "fort_gun_type": 2,
				"fort_cannons": 10, "fort_shot": 400, "fort_garrison": 150, "population": 8000, "nation": nation, "town_level": 8,
				"gaps": [26, 28, 34, 99], "stocks": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 10, 4], "goods": [4, 11, 1, 3], "info_key": ""})
	BattleHost._charts = [{"id": "made-up", "name": "Made up", "nations": ["England", "Frankrike", "Spania", "Portugal", "Sjørøvere", "Nøytral"],
			"chronicle": false, "image": "", "width": 640, "height": 480, "cell": 8, "sea": "1".repeat(80 * 60), "currents": "8".repeat(80 * 60), "ports": ports}]
	var cells: Array = []
	for cell in BattleSim.COLS * BattleSim.ROWS:
		var at := Vector2i(cell % BattleSim.COLS, cell / BattleSim.COLS)
		cells.append(4 if at.x in [0, BattleSim.COLS - 1] or at.y in [0, BattleSim.ROWS - 1] else BattleSim.SEA)
	BattleSim._levels = [{"level": 8, "code": 0, "album": "", "width": BattleSim.COLS, "height": BattleSim.ROWS, "cells": cells,
			"attackers": [346, 300, 325, 279, 254, 257, 303, 349, 328, 282], "defenders": [43, 89, 65, 111, 135, 132, 40, 86, 62, 108], "fort": 195}]
	print("      without the original's files: on a sea made up")


# --- Small things ----------------------------------------------------------------------------------

func _wait(done: Callable, what: String, seconds := PATIENCE) -> bool:
	var start := Time.get_ticks_msec()
	while not done.call() and _since(start) < seconds:
		await process_frame
	return _check(done.call(), what)


func _rest(seconds: float) -> void:
	await create_timer(seconds).timeout


func _check(ok: bool, what: String) -> bool:
	print("%6.1f  %s  %s" % [_since(began), "ok  " if ok else "FAIL", what])
	if not ok:
		failed.append(what)
	return ok


func _say(word: String) -> void:
	print(word)
	if arguments.has("say"):
		var file := FileAccess.open(str(arguments["say"]), FileAccess.WRITE)
		file.store_line(word)


static func _since(msec: int) -> float:
	return (Time.get_ticks_msec() - msec) / 1000.0

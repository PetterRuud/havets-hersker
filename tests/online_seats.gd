extends SceneTree

# notes/multiplayer.md, step 6: the turn order at the host. A host (England) and two guests
# (France, Spain) in one process, each with its own link, the turn order [0, 1, 2].
# - The world goes only to the next seat in the order still in the game, and only from the machine
#   that holds it; a hand-over that breaks this is dropped whole.
# - The holder says which seats are left (with the world, or alone with `report_seats`); a seat no
#   longer among them is knocked out: its player is told (unless it is the holder's own, which saw
#   it), watches on, and keeps no seat. A seat outside the order, or knocked out already, cannot be
#   named, and a list naming nobody is refused.
# - A knocked-out player who leaves is gone, not away: no seat waits, and no saved game gives it out.
# It needs nothing of the original's.

const PORT := 24761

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


func _frames(count := 20) -> void:
	for _i in count:
		await process_frame


func _initialize() -> void:
	# The next seat, worked out alone.
	var nobody := func(_seat: int) -> bool: return false
	if NetLink.next_seat([0, 1, 2], [0, 1, 2], 0, nobody) != 1 or NetLink.next_seat([0, 1, 2], [0, 1, 2], 2, nobody) != 0:
		failed.append("the next seat in order")
	if NetLink.next_seat([0, 1, 2], [0, 2], 0, nobody) != 2 or NetLink.next_seat([0, 1, 2], [0, 2], 1, nobody) != 2:
		failed.append("a seat out of the game was not passed over")
	if NetLink.next_seat([0, 1, 2], [0, 1, 2], 2, func(seat: int) -> bool: return seat == 0) != 1:
		failed.append("the sender's own seat was not passed over")
	if NetLink.next_seat([0, 1, 3], [0, 1, 3], -1, func(seat: int) -> bool: return seat == 0) != 1:
		failed.append("the first hand-over of the game")
	if NetLink.next_seat([], [], 0, nobody) != -1 or NetLink.next_seat([0, 1], [0], 0, func(seat: int) -> bool: return seat == 0) != -1:
		failed.append("no next seat")

	await process_frame
	var host := _branch("HostSide")
	var france := _branch("FranceSide")
	var spain := _branch("SpainSide")
	await process_frame
	if host.host("Anna", PORT) != OK:
		failed.append("could not host")
	var joined := {}
	france.joined.connect(func() -> void: joined["france"] = true)
	spain.joined.connect(func() -> void: joined["spain"] = true)
	france.join("Bjørn", "127.0.0.1", PORT)
	spain.join("Carmen", "127.0.0.1", PORT)
	if not await _wait(func() -> bool: return joined.size() == 2 and host.players.size() == 3):
		failed.append("the guests did not join")
		_end()
		return
	host.take_nation(0)
	france.take_nation(1)
	spain.take_nation(2)
	if not await _wait(func() -> bool: return host.peer_of(1) == france.my_id() and host.peer_of(2) == spain.my_id()):
		failed.append("the nations were not taken")
	var turns := {"host": 0, "france": 0, "spain": 0}
	host.turn_arrived.connect(func(_bytes: PackedByteArray) -> void: turns["host"] += 1)
	france.turn_arrived.connect(func(_bytes: PackedByteArray) -> void: turns["france"] += 1)
	spain.turn_arrived.connect(func(_bytes: PackedByteArray) -> void: turns["spain"] += 1)
	var outs := {"host": [], "france": [], "spain": []}
	host.knocked_out.connect(func(nation: int) -> void: outs["host"].append(nation))
	france.knocked_out.connect(func(nation: int) -> void: outs["france"].append(nation))
	spain.knocked_out.connect(func(nation: int) -> void: outs["spain"].append(nation))
	host.start_game([0, 1, 2])
	if not await _wait(func() -> bool: return france.started and spain.started):
		failed.append("the game did not start")
	var world := PackedByteArray([1, 2, 3])

	# The host plays first; its world goes to France, not to Spain past it.
	host.pass_world(world, 2)
	await _frames()
	if host.holder != 1 or turns["spain"] != 0:
		failed.append("the world skipped a seat (holder %d)" % host.holder)
	host.pass_world(world, 1)
	if not await _wait(func() -> bool: return turns["france"] == 1):
		failed.append("the world did not reach France")
	# Only the holder hands on.
	spain.pass_world(world, 0)
	host.pass_world(world, 2)
	await _frames()
	if host.holder != france.my_id() or turns["spain"] != 0 or turns["host"] != 0:
		failed.append("a machine not holding the world handed it on (holder %d)" % host.holder)
	# France names a seat outside the order, or hands on past Spain: dropped, and nobody is out.
	france.pass_world(world, 2, [0, 1, 2, 3])
	france.pass_world(world, 0)
	# Spain's seat gone but the world to Spain: dropped whole, Spain still in.
	france.pass_world(world, 2, [0, 1])
	await _frames()
	if host.holder != france.my_id() or host.in_game() != [0, 1, 2] or not outs["spain"].is_empty():
		failed.append("a wrong hand-over was taken: holder %d, in game %s" % [host.holder, str(host.in_game())])
	# Spain was knocked out in France's round: the world goes past it to England, and Spain is told.
	france.pass_world(world, 0, [0, 1])
	if not await _wait(func() -> bool: return turns["host"] == 1 and outs["spain"] == [2]):
		failed.append("Spain's knock-out: host turns %d, Spain told %s" % [turns["host"], str(outs["spain"])])
	if host.in_game() != [0, 1] or not host.is_out(spain.my_id()) or host.online_seats().has(2):
		failed.append("Spain still has a seat: %s, %s" % [str(host.in_game()), str(host.online_seats())])
	if not outs["host"].is_empty() or not outs["france"].is_empty():
		failed.append("others were told they were out")
	# A knocked-out seat cannot come back.
	host.report_seats([0, 1, 2])
	if host.in_game() != [0, 1]:
		failed.append("a knocked-out seat came back")
	# Spain, out, leaves: gone for good, no seat waits.
	var gone: Array = []
	var away: Array = []
	host.player_gone.connect(func(who: String) -> void: gone.append(who))
	host.player_away.connect(func(who: String) -> void: away.append(who))
	var told_gone: Array = []
	france.player_gone.connect(func(who: String) -> void: told_gone.append(who))
	spain.leave()
	if not await _wait(func() -> bool: return gone == ["Carmen"] and told_gone == ["Carmen"]):
		failed.append("Spain's leaving: gone %s, France told %s" % [str(gone), str(told_gone)])
	if not away.is_empty() or host.absent.has(2) or host.online_seats().has(2):
		failed.append("a seat waits for a knocked-out player: %s" % str(host.absent))
	# Not the holder: France cannot knock England out.
	france.report_seats([1])
	await _frames()
	if host.in_game() != [0, 1] or not outs["host"].is_empty():
		failed.append("a machine not holding the world knocked a seat out")
	# A list naming nobody is refused.
	host.report_seats([])
	if host.in_game() != [0, 1]:
		failed.append("an empty list knocked everyone out")
	# France, knocked out in its own turn, names only England and hands the world on: out, and not
	# told, as its own machine saw it.
	host.pass_world(world, 1)
	if not await _wait(func() -> bool: return turns["france"] == 2):
		failed.append("the world did not go back to France")
	france.pass_world(world, 0, [0])
	if not await _wait(func() -> bool: return turns["host"] == 2):
		failed.append("the world did not go on from the knocked-out holder")
	await _frames()
	if host.in_game() != [0] or not host.is_out(france.my_id()) or not outs["france"].is_empty() or not outs["host"].is_empty():
		failed.append("France's own knock-out: %s, told %s" % [str(host.in_game()), str(outs["france"])])
	# A world from the knocked-out machine goes nowhere.
	france.pass_world(world, 0)
	await _frames()
	if host.holder != 1:
		failed.append("a knocked-out machine took the world")
	_end()


func _end() -> void:
	print("ONLINE SEATS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

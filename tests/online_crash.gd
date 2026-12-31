extends SceneTree

# A player whose game stops without a word, and who is back before the host has missed them, takes over
# their own dead link: the seat and the turn are theirs again. Nobody else can: a player of the same name
# on another machine and a wrong password are turned away, and the player who is there stays. A line that
# breaks is told apart from a host who leaves. Bare links on localhost; needs nothing of the original's.
# tools/two_machines.gd does the same with two real games.

const PORT := 24767

var failed := []
var world := "a world".to_utf8_buffer()


func _branch(name: String) -> NetLink:
	var holder := Node.new()
	holder.name = name
	root.add_child(holder)
	set_multiplayer(SceneMultiplayer.new(), NodePath("/root/" + name))
	var link := NetLink.new()
	link.name = "Net"
	link.upnp_on = false
	holder.add_child(link)
	return link


func _wait(check: Callable, seconds := 5.0) -> bool:
	var until := Time.get_ticks_msec() + int(seconds * 1000.0)
	while not check.call() and Time.get_ticks_msec() < until:
		await process_frame
	return check.call()


## "" when `link` comes in, or why not.
func _join(link: NetLink, player_name: String, password: String) -> String:
	var said := ["-"]
	var is_in := func() -> void: said[0] = ""
	var is_out := func(reason: String) -> void: said[0] = reason
	link.joined.connect(is_in)
	link.join_failed.connect(is_out)
	link.join(player_name, "127.0.0.1", PORT, password)
	await _wait(func() -> bool: return said[0] != "-")
	link.joined.disconnect(is_in)
	link.join_failed.disconnect(is_out)
	return said[0]


func _initialize() -> void:
	await process_frame
	var host := _branch("HostSide")
	var guest := _branch("GuestSide")
	var again := _branch("AgainSide")
	await process_frame
	guest.me.id = "bjorns machine"
	again.me.id = "another machine"
	if host.host("Anna", PORT, "hav") != OK:
		failed.append("could not host")
	var said := await _join(guest, "Bjørn", "hav")
	if said != "":
		failed.append("the guest did not join: %s" % said)
		_end()
		return
	host.take_nation(0)
	guest.take_nation(1)
	await _wait(func() -> bool: return host.peer_of(1) == guest.my_id())
	host.start_game([0, 1])
	host.pass_world(world, 1, [0, 1])
	if not await _wait(func() -> bool: return host.holder == guest.my_id()):
		failed.append("the turn is not the guest's")
	var old_id := guest.my_id()
	# While the guest plays, neither its name nor its id without the password takes its place.
	said = await _join(again, "Bjørn", "hav")
	if said != NetLink.BEGUN:
		failed.append("a stranger of the same name: %s" % said)
	again.me.id = guest.me.id
	said = await _join(again, "Bjørn", "sea")
	if said != "Wrong password.":
		failed.append("the id with a wrong password: %s" % said)
	if host.peer_of(1) != old_id or host.holder != old_id or not host.absent.is_empty():
		failed.append("the guest lost its seat to nobody")
	# The guest's game stops: its link is kept but never looked at again, so the host hears nothing.
	var dead := guest.multiplayer.multiplayer_peer
	guest.multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	var turns: Array = []
	again.turn_arrived.connect(func(bytes: PackedByteArray) -> void: turns.append(bytes))
	said = await _join(again, "Bjørn", "hav")
	if said != "":
		failed.append("the guest is not let back in: %s" % said)
		_end()
		return
	if not await _wait(func() -> bool: return not turns.is_empty()):
		failed.append("the turn did not come back")
	elif turns[0] != world:
		failed.append("another world came back")
	if host.peer_of(1) != again.my_id() or host.holder != again.my_id() or not host.absent.is_empty() or host.players.size() != 2:
		failed.append("the seat: peer %d, holder %d, absent %s" % [host.peer_of(1), host.holder, host.absent])
	if old_id in host.multiplayer.get_peers():
		failed.append("the host still sends to the dead link")
	dead.close()
	# The host's machine goes silent.
	var ends: Array = []
	again.left.connect(func(reason: String) -> void: ends.append(reason))
	dead = host.multiplayer.multiplayer_peer
	host.multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	if not await _wait(func() -> bool: return not ends.is_empty(), 45.0):
		failed.append("a broken line is not noticed")
	elif ends[0] != "The line to the host is broken.":
		failed.append("a broken line: %s" % ends[0])
	dead.close()
	host.leave()
	# A host who leaves says so.
	host.host("Anna", PORT, "hav")
	said = await _join(again, "Bjørn", "hav")
	await _wait(func() -> bool: return again.players.size() == 2)
	ends.clear()
	host.leave()
	if said != "" or not await _wait(func() -> bool: return not ends.is_empty()):
		failed.append("the host's leaving is not noticed (%s)" % said)
	elif ends[0] != "The host left the game.":
		failed.append("the host left: %s" % ends[0])
	_end()


func _end() -> void:
	print("ONLINE CRASH " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

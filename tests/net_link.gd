extends SceneTree

# notes/multiplayer.md, step 2: a host and clients in one process, each branch with its own
# SceneMultiplayer, over ENet on localhost. The node is "Net" under each branch root, so the RPC
# paths match as they will between machines.

const PORT := 24711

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


func _wait(check: Callable, frames := 300) -> bool:
	for _i in frames:
		if check.call():
			return true
		await process_frame
	return check.call()


func _initialize() -> void:
	await process_frame
	var host := _branch("HostSide")
	var guest := _branch("GuestSide")
	var other := _branch("OtherSide")
	await process_frame
	if host.host("Anna", PORT, "secret") != OK:
		failed.append("could not host")
	# A wrong password is turned away with the reason.
	var reasons: Array = []
	other.join_failed.connect(func(reason: String) -> void: reasons.append(reason))
	other.join("Mallory", "127.0.0.1", PORT, "guess")
	if not await _wait(func() -> bool: return not reasons.is_empty()):
		failed.append("a wrong password was not turned away")
	elif str(reasons[0]) != "Wrong password.":
		failed.append("reason %s" % reasons[0])
	if host.players.size() != 1:
		failed.append("the turned-away player was seated")
	# The right password joins, and both sides see the table.
	var joined := [false]
	guest.joined.connect(func() -> void: joined[0] = true)
	guest.join("  Bjørn  ", "127.0.0.1", PORT, "secret")
	if not await _wait(func() -> bool: return joined[0] and guest.players.size() == 2):
		failed.append("did not join (%s, %d players)" % [joined[0], guest.players.size()])
	var guest_id := guest.my_id()
	if not host.players.has(guest_id) or str(host.players[guest_id]["name"]) != "Bjørn":
		failed.append("table %s" % str(host.players))
	# Nations: each takes one; a taken nation is not given twice.
	host.take_nation(0)
	guest.take_nation(0)
	guest.take_nation(2)
	if not await _wait(func() -> bool: return int(guest.players.get(guest_id, {}).get("nation", -1)) == 2):
		failed.append("no nation for the guest: %s" % str(guest.players))
	if host.peer_of(0) != 1 or host.peer_of(2) != guest_id:
		failed.append("seats %s" % str(host.players))
	# A command goes to the host with the sender's id; the host refuses or sends the world.
	var arrived: Array = []
	host.command_arrived.connect(func(peer_id: int, wire: Dictionary) -> void: arrived.append([peer_id, wire]))
	guest.send_command(Commands.to_wire(Commands.RenameFleet.new("fleet-1", "Hope")))
	if not await _wait(func() -> bool: return not arrived.is_empty()):
		failed.append("the command did not arrive")
	elif int(arrived[0][0]) != guest_id or Commands.from_wire(arrived[0][1]) == null:
		failed.append("arrived %s" % str(arrived[0]))
	var refusals: Array = []
	guest.refused.connect(func(text: String) -> void: refusals.append(text))
	host.refuse(guest_id, "Not your turn.")
	var worlds: Array = []
	guest.world_arrived.connect(func(bytes: PackedByteArray) -> void: worlds.append(bytes))
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5, "level": 2})
	host.send_world(SaveGame.to_bytes(world))
	if not await _wait(func() -> bool: return not refusals.is_empty() and not worlds.is_empty()):
		failed.append("refusal %d, worlds %d" % [refusals.size(), worlds.size()])
	else:
		var copy := World.new()
		if SaveGame.apply_bytes(copy, charts, worlds[0]) != "" or SaveGame.state_of(copy) != SaveGame.state_of(world):
			failed.append("the world changed on the way")
	# A client cannot send the world or a refusal: those RPCs are the host's alone.
	guest._world.rpc_id(1, PackedByteArray([1, 2, 3]))
	# The guest leaves; the host's table drops it.
	guest.leave()
	if not await _wait(func() -> bool: return not host.players.has(guest_id)):
		failed.append("the host kept the guest")
	host.leave()
	# The other reasons a hello is turned away.
	var good := {"game": NetLink.GAME, "protocol": NetLink.PROTOCOL, "version": str(ProjectSettings.get_setting("application/config/version", "")), "save": SaveGame.VERSION, "name": "x", "password": ""}
	if NetLink.hello_problem(good, "", 1) != "":
		failed.append("a good hello refused")
	var old := good.duplicate()
	old["protocol"] = NetLink.PROTOCOL + 1
	var stranger := good.duplicate()
	stranger["game"] = "other"
	for bad in [old, stranger, "hello", null]:
		if NetLink.hello_problem(bad, "", 1) == "":
			failed.append("a bad hello taken: %s" % str(bad))
	if NetLink.hello_problem(good, "", NetLink.MAX_CLIENTS + 1) == "":
		failed.append("a full game took another")
	# An empty name means the player goes by the nation they take.
	if NetLink.clean_name("   ") != "" or NetLink.clean_name("x".repeat(40)).length() != NetLink.NAME_MAX:
		failed.append("names")
	print("NET LINK " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

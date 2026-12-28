extends SceneTree

# notes/multiplayer.md, step 4: two games in one process, each with its own link. The host's
# lobby starts the game, the world goes to the guest for its nation's turn and comes back, and
# the machine without the world waits.

var failed := []


func _branch(name: String) -> Array:
	var holder := Node.new()
	holder.name = name
	root.add_child(holder)
	set_multiplayer(SceneMultiplayer.new(), NodePath("/root/" + name))
	var link := NetLink.new()
	link.name = "Net"
	holder.add_child(link)
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	game.net_link = link
	holder.add_child(game)
	return [link, game]


func _wait(check: Callable, frames := 400) -> bool:
	for _i in frames:
		if check.call():
			return true
		await process_frame
	return check.call()


func _initialize() -> void:
	await process_frame
	var host_side := _branch("HostSide")
	var guest_side := _branch("GuestSide")
	var host: NetLink = host_side[0]
	var guest: NetLink = guest_side[0]
	var a: Node = host_side[1]
	var b: Node = guest_side[1]
	for _i in 4:
		await process_frame
	a._start_menu.net_link = host
	b._start_menu.net_link = guest
	a._watch_net()
	b._watch_net()
	# The host's board: the historical map, then the online board's "Lag nettspill".
	var menu = a._start_menu
	menu.settings.merge({"map": 0, "year": 1540, "seed": 77}, true)
	menu._press("new")
	menu.click(menu.BOARD_AT + menu.ONLINE_AT.get_center())
	menu.online.port = 24734
	menu.online.click(menu.online.row_rect(0).get_center())
	if not host.is_host():
		failed.append("did not host")
	guest.join("Bjørn", "127.0.0.1", 24734)
	if not await _wait(func() -> bool: return guest.is_online() and not guest.lobby.is_empty()):
		failed.append("the guest did not join")
	guest.take_nation(1)
	if not await _wait(func() -> bool: return host.peer_of(1) == guest.my_id()):
		failed.append("no nation for the guest")
	# The online board's tick starts: the host makes the world and plays the first seat, England.
	menu.online.click(menu.online.TICK.get_center())
	if not a._online or not a._game_running or a._waiting_online or a.world.seats != [0, 1]:
		failed.append("the host did not start: online %s running %s seats %s" % [a._online, a._game_running, a.world.seats])
	if not await _wait(func() -> bool: return b._online):
		failed.append("the guest did not hear the start")
	# The guest gets the world at once and waits behind the flag screen, England's flag up.
	if not await _wait(func() -> bool: return b._game_running and b._waiting_online and b._round_flags != null and b._round_flags.visible):
		failed.append("the guest is not waiting at the flag screen (running %s, waiting %s)" % [b._game_running, b._waiting_online])
	elif not b._round_flags.live or b._round_flags._shown_owner != Balance.NATION_IDS[0] or b._start_menu.visible:
		failed.append("the guest's flag screen shows %s, menu %s" % [b._round_flags._shown_owner, b._start_menu.visible])
	if a.world.human_nation != 0:
		failed.append("the first seat is %d" % a.world.human_nation)
	var guest_name := ""
	for owner in a.world.nations.keys():
		if Balance.NATION_IDS.find(owner) == 1:
			guest_name = str(a.world.nations[owner].get("captain", ""))
	if guest_name != "Bjørn":
		failed.append("the guest's captain is %s" % guest_name)
	# The host's turn ends: the world goes to the guest, the host waits.
	a.world.seat_due = true
	a._hand_over()
	if not a._waiting_online or not a._round_flags.visible or a._round_flags._shown_owner != Balance.NATION_IDS[1]:
		failed.append("the host did not wait at Sweden's flag")
	if not await _wait(func() -> bool: return b._game_running and not b._waiting_online):
		failed.append("the guest did not get the world")
	if b.world.human_nation != 1 or b._start_menu.visible:
		failed.append("the guest plays %d, menu %s" % [b.world.human_nation, b._start_menu.visible])
	if Seats.remote != [0]:
		failed.append("remote seats on the guest %s" % str(Seats.remote))
	# The guest changes something of its own, and hands the world on.
	var own_port := ""
	for port in b.world.ports:
		if str(port["owner"]) == "player":
			own_port = str(port["id"])
			break
	var before := int(b.world.port_by_id(own_port).get("harbor_fee", 0))
	if b.session.submit(Commands.SetHarborFee.new(own_port, Balance.HARBOR_FEE_STEP * 3)) != "":
		failed.append("the guest could not set its fee")
	var fee := int(b.world.port_by_id(own_port).get("harbor_fee", -1))
	if fee == before:
		failed.append("the fee did not change")
	b.world.seat_due = true
	b._hand_over()
	if not b._waiting_online:
		failed.append("the guest did not wait")
	if not await _wait(func() -> bool: return not a._waiting_online):
		failed.append("the world did not come back")
	if a.world.human_nation != 0 or int(a.world.port_by_id(own_port).get("harbor_fee", -2)) != fee:
		failed.append("back at the host: seat %d, fee %d (sent %d)" % [a.world.human_nation, int(a.world.port_by_id(own_port).get("harbor_fee", -2)), fee])
	# A guest that is not holding the world cannot hand one on.
	guest._pass.rpc_id(1, SaveGame.to_bytes(b.world), 1)
	for _i in 30:
		await process_frame
	if not b._waiting_online or a._waiting_online:
		failed.append("a stray hand-over was taken")
	# The host leaves; the guest's game ends and it is back at the menu.
	host.leave()
	if not await _wait(func() -> bool: return not b._online and b._start_menu.visible):
		failed.append("the guest did not go back to the menu")
	print("ONLINE TURNS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

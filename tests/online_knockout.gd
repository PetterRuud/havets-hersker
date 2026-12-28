extends SceneTree

# notes/multiplayer.md, step 6: a human knocked out at another machine. Two whole games in one
# process: the host (England) holds the world, and the guest (France) waits at the flag screen. In
# the host's round France loses everything; the round end (World._round_end, a human away from the
# chair, Seats.drop_parked) takes France's seat from the world. The host tells the link, which
# knocks the seat out: the guest gets the human's loss box (1.3: [TitleLooser], [TextLooser]) and
# watches on. When the guest leaves, it is gone: no seat waits for it, the host is told in a flash,
# and the host goes on alone. Then a second game, where the guest loses in its own turn.

const PORT := 24762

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


## A host (England) and a guest (France) in a game begun, the host holding the world.
func _game(tag: String, port: int, seed: int) -> Array:
	var host_side := _branch("HostSide" + tag)
	var guest_side := _branch("GuestSide" + tag)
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
	var menu = a._start_menu
	menu.settings.merge({"map": 0, "year": 1540, "seed": seed}, true)
	menu._press("new")
	menu.click(menu.BOARD_AT + menu.ONLINE_AT.get_center())
	menu.online.port = port
	menu.online.click(menu.online.row_rect(0).get_center())
	guest.join("Bjørn", "127.0.0.1", port)
	if not await _wait(func() -> bool: return guest.is_online() and not guest.lobby.is_empty()):
		failed.append("%s: the guest did not join" % tag)
	guest.take_nation(1)
	if not await _wait(func() -> bool: return host.peer_of(1) == guest.my_id()):
		failed.append("%s: no nation for the guest" % tag)
	menu.online.click(menu.online.TICK.get_center())
	if not await _wait(func() -> bool: return b._game_running and b._waiting_online and a._game_running):
		failed.append("%s: the game did not start" % tag)
		return []
	return [host, guest, a, b]


func _initialize() -> void:
	await process_frame
	var made: Array = await _game("", PORT, 52)
	if made.is_empty():
		_end()
		return
	var host: NetLink = made[0]
	var guest: NetLink = made[1]
	var a: Node = made[2]
	var b: Node = made[3]
	if host.seat_order != [0, 1] or host.in_game() != [0, 1]:
		failed.append("the turn order: %s" % str(host.seat_order))
	# France loses everything in England's round.
	var world: World = a.world
	if not Seats.parked(world, "france"):
		failed.append("France is not a human away from the chair")
	for port in world.ports:
		if str(port["owner"]) == "france":
			port["owner"] = "neutral"
	FleetAI.nation_fleets(world.nations["france"]).clear()
	world.reports.clear()
	world._round_end()
	if world.seats != [0] or world.game_over:
		failed.append("France's seat was not taken: %s" % str(world.seats))
	# The guest is told, at the flag screen, with the human's loss box.
	if not await _wait(func() -> bool: return b._report.visible):
		failed.append("the guest was not told it lost")
		_end()
		return
	if b._report_title.text != b.world.say(["news", "TitleLooser", "Bjørn"]) or b._report_body.text != b.world.say(["news", "TextLooser"]):
		failed.append("the guest's box: %s / %s" % [b._report_title.text, b._report_body.text])
	if host.in_game() != [0] or not host.is_out(guest.my_id()) or host.online_seats().has(1):
		failed.append("the host keeps France's seat: %s" % str(host.in_game()))
	if a._report.visible and a._report_title.text == a.world.say(["news", "TitleLooser", world.captain]):
		failed.append("the host was told it lost")
	b._dismiss_report()
	if not b._waiting_online or not b._game_running:
		failed.append("the guest does not watch on")
	# The guest leaves: gone, not away.
	guest.leave()
	if not await _wait(func() -> bool: return a._flash != null and a._flash.visible and a._flash.text == GameText.ui("%s left the game.") % "Bjørn"):
		failed.append("the host was not told the guest left: %s" % (a._flash.text if a._flash != null else "no flash"))
	if not host.absent.is_empty() or host.online_seats().has(1):
		failed.append("a seat waits for France: %s" % str(host.absent))
	if not a._online or not host.is_online() or a._waiting_online:
		failed.append("the host does not go on")
	host.leave()
	await _in_the_chair()
	_end()


# France loses everything in its own turn, at its own machine (World._round_end, Seats.drop_active):
# its world seats England, whose player is at the host, so the world goes there at once with the
# rest of the news; the loss box stays on France's machine, which watches on, told only once.
func _in_the_chair() -> void:
	var made: Array = await _game("2", PORT + 3, 53)
	if made.is_empty():
		return
	var host: NetLink = made[0]
	var guest: NetLink = made[1]
	var a: Node = made[2]
	var b: Node = made[3]
	var told: Array = []
	guest.knocked_out.connect(func(nation: int) -> void: told.append(nation))
	a.world.seat_due = true
	a._hand_over()
	if not await _wait(func() -> bool: return b._game_running and not b._waiting_online and b.world.human_nation == 1):
		failed.append("the turn did not reach France")
		return
	if b._round_flags != null and b._round_flags.visible:
		b._round_flags.close()
	var world: World = b.world
	for port in world.ports:
		if str(port["owner"]) == "player":
			port["owner"] = "neutral"
	world.fleets.clear()
	world.reports.clear()
	world._round_end()
	if world.seats != [0] or world.human_nation != 0:
		failed.append("France's world did not seat England: %s, %d" % [str(world.seats), world.human_nation])
	if not await _wait(func() -> bool: return not a._waiting_online and a.world.human_nation == 0 and host.holder == 1):
		failed.append("the world did not go on to England (holder %d)" % host.holder)
		return
	if not b._waiting_online or not b._report.visible or b._report_title.text != b.world.say(["news", "TitleLooser", "Bjørn"]):
		failed.append("France's machine: waiting %s, box '%s'" % [b._waiting_online, b._report_title.text])
	if host.in_game() != [0] or not host.is_out(guest.my_id()) or a.world.seats != [0] or Seats.parked(a.world, "france"):
		failed.append("France is still in the game: %s, %s" % [str(host.in_game()), str(a.world.seats)])
	for _i in 10:
		await process_frame
	if not told.is_empty():
		failed.append("France's machine was told twice: %s" % str(told))
	if a._report.visible and a._report_title.text == a.world.say(["news", "TitleLooser", "Bjørn"]):
		failed.append("the host shows France's loss box")
	b._dismiss_report()
	if not b._waiting_online:
		failed.append("France's machine does not watch on")
	host.leave()


func _end() -> void:
	print("ONLINE KNOCKOUT " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

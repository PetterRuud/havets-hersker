extends SceneTree

# notes/multiplayer.md: the game's end shows on every machine. Two whole games in one process. The
# guest (Sweden) holds the world when its round end finds the goal reached (World._round_end): its
# own game shows its win, and the host's game, waiting at the flag screen, is told and shows that
# Bjørn has won and it has lost. Both go back to the start menu, and the link closes without a
# "left the game" in place of the end.

const PORT := 24744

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
	var menu = a._start_menu
	menu.settings.merge({"map": 0, "year": 1540, "seed": 51}, true)
	menu._press("new")
	menu.click(menu.BOARD_AT + menu.ONLINE_AT.get_center())
	menu.online.port = PORT
	menu.online.click(menu.online.row_rect(0).get_center())
	guest.join("Bjørn", "127.0.0.1", PORT)
	if not await _wait(func() -> bool: return guest.is_online() and not guest.lobby.is_empty()):
		failed.append("the guest did not join")
	guest.take_nation(1)
	if not await _wait(func() -> bool: return host.peer_of(1) == guest.my_id()):
		failed.append("no nation for the guest")
	menu.online.click(menu.online.TICK.get_center())
	if not await _wait(func() -> bool: return b._game_running and b._waiting_online):
		failed.append("the guest is not waiting")
	a.world.seat_due = true
	a._hand_over()
	if not await _wait(func() -> bool: return b._game_running and not b._waiting_online and b.world.human_nation == 1):
		failed.append("the turn did not reach the guest")
		_end()
		return
	# Sweden's flag waits for a click as its turn begins (0xaa6e8).
	if b._round_flags != null and b._round_flags.visible:
		b._round_flags.close()
	# Sweden holds one port of the goal's one: its round end wins the game.
	var won: World = b.world
	won.reports.clear()
	won.goal = Balance.GOAL_PORTS
	won.goal_ports = 1
	won._round_end()
	if not won.game_over or won.winner != "player":
		failed.append("the goal did not end the game: over %s, winner %s" % [won.game_over, won.winner])
	var reasons: Array = []
	host.left.connect(func(reason: String) -> void: reasons.append(reason))
	# The host is told, and shows the end from its own seat.
	if not await _wait(func() -> bool: return a._report.visible and a.world.game_over):
		failed.append("the end did not show on the host (online %s, waiting %s)" % [a._online, a._waiting_online])
		_end()
		return
	if a._online or a._waiting_online or (a._round_flags != null and a._round_flags.visible):
		failed.append("the host still waits for a turn")
	if a._report_title.text != a.world.say(["news", "TitleWinner", "Bjørn"]):
		failed.append("the host's box: %s" % a._report_title.text)
	if a._report_body.text != GameText.ui("%s has reached the goal of the game. You have lost.") % "Bjørn":
		failed.append("the host's box says %s" % a._report_body.text)
	if a.world.winner == "player":
		failed.append("the host is told it won")
	# The guest shows its own win: the box goes straight to the start menu's film (EXTRO2).
	if b._online or not b._end_told:
		failed.append("the guest did not send the end")
	if not await _wait(func() -> bool: return b._start_menu.visible and b._ending):
		failed.append("the guest's own end did not show")
	# The link closes after the end; neither game turns it into a leaving.
	if not await _wait(func() -> bool: return not host.is_online() and not guest.is_online()):
		failed.append("the link did not close")
	if a._start_menu.visible or a._start_menu.message != "":
		failed.append("the link's close took the host's end away: %s" % a._start_menu.message)
	# The host reads its box and is back at the menu.
	a._dismiss_report()
	if not a._start_menu.visible or a._game_running:
		failed.append("the host is not back at the start menu")
	_end()


func _end() -> void:
	print("ONLINE END " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

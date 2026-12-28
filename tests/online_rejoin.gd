extends SceneTree

# notes/multiplayer.md, step 6: a player who leaves a game under way is waited for, and takes their
# seat back by id or name, and password. Two whole games in one process. The host types a password on the
# online board; the guest joins with it. The guest leaves in the middle of its turn: the game does
# not end, the host waits at Sweden's flag. A wrong password and a stranger's name are turned away;
# the guest's name (in other case) with the password takes the seat back from another machine, and the
# turn comes to it again as it was handed over. tests/online_save.gd takes one back by the id.

const PORT := 24743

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


func _type(board: Control, text: String) -> void:
	for letter in text:
		var key := InputEventKey.new()
		key.pressed = true
		key.unicode = letter.unicode_at(0)
		board._unhandled_key_input(key)
	var enter := InputEventKey.new()
	enter.pressed = true
	enter.keycode = KEY_ENTER
	board._unhandled_key_input(enter)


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
	# The host's board: the password typed on its plank, then "Lag nettspill".
	var menu = a._start_menu
	menu.settings.merge({"map": 0, "year": 1540, "seed": 41}, true)
	menu._press("new")
	menu.click(menu.BOARD_AT + menu.ONLINE_AT.get_center())
	menu.online.port = PORT
	menu.online.click(menu.online.row_rect(2).get_center())
	if not menu.online.typing_password:
		failed.append("the password plank does not type")
	_type(menu.online, "hav")
	if menu.online.password != "hav" or menu.online.typing_password:
		failed.append("the password typed is %s" % menu.online.password)
	if menu.online.password_line() != GameText.ui("Password: %s") % "***":
		failed.append("the password is shown as %s" % menu.online.password_line())
	menu.online.click(menu.online.row_rect(0).get_center())
	if not host.is_host() or host.password_hash != NetLink.hash_of("hav"):
		failed.append("not hosting with the password")
	# The guest joins from its own board, with the password typed there.
	var guest_menu = b._start_menu
	b._show_start_menu()
	guest_menu.settings["name"] = "Bjørn"
	guest_menu._press("new")
	guest_menu.click(guest_menu.BOARD_AT + guest_menu.ONLINE_AT.get_center())
	guest_menu.online.port = PORT
	guest_menu.online.click(guest_menu.online.row_rect(1).get_center())
	guest_menu.online.address = "127.0.0.1"
	guest_menu.online.click(guest_menu.online.row_rect(1).get_center())
	if not guest_menu.online.typing_password:
		failed.append("the joining board's password plank does not type")
	_type(guest_menu.online, "hav")
	if not await _wait(func() -> bool: return guest.is_online() and not guest.lobby.is_empty()):
		failed.append("the guest did not join with the password")
		_end()
		return
	guest.take_nation(1)
	if not await _wait(func() -> bool: return host.peer_of(1) == guest.my_id()):
		failed.append("no nation for the guest")
	menu.online.click(menu.online.TICK.get_center())
	if not await _wait(func() -> bool: return b._game_running and b._waiting_online):
		failed.append("the guest is not waiting")
	# The host's turn ends; the guest plays and leaves halfway.
	a.world.seat_due = true
	a._hand_over()
	if not await _wait(func() -> bool: return b._game_running and not b._waiting_online and b.world.human_nation == 1):
		failed.append("the turn did not reach the guest")
	var handed: PackedByteArray = host.kept
	var away_names: Array = []
	host.player_away.connect(func(player_name: String) -> void: away_names.append(player_name))
	var old_id := guest.my_id()
	guest.leave()
	if not await _wait(func() -> bool: return not host.players.has(old_id)):
		failed.append("the host did not see the guest go")
	if not a._online or a._start_menu.visible or not a._waiting_online:
		failed.append("the host's game ended or stopped waiting (online %s, menu %s)" % [a._online, a._start_menu.visible])
	if host.absent != {1: "Bjørn"} or host.holder != 0 or away_names != ["Bjørn"]:
		failed.append("the seat does not wait: absent %s, holder %d, told %s" % [host.absent, host.holder, away_names])
	if b._online or not b._start_menu.visible:
		failed.append("the guest who left is not back at its menu")
	# The guest's own board is back, not the host's it was shown: it joins again under its own name.
	if b._start_menu.settings["name"] != "Bjørn" or b._start_menu.online.my_name() != "Bjørn":
		failed.append("the guest who left is called '%s'" % b._start_menu.settings["name"])
	# A wrong password, then a stranger (another machine, another name), are turned away.
	var reasons: Array = []
	guest.join_failed.connect(func(reason: String) -> void: reasons.append(reason))
	guest.join("Bjørn", "127.0.0.1", PORT, "sea")
	if not await _wait(func() -> bool: return reasons.size() >= 1):
		failed.append("a wrong password was not turned away")
	elif reasons[0] != "Wrong password.":
		failed.append("a wrong password: %s" % reasons[0])
	guest.me = OnlinePlayer.new()
	guest.join("Mallory", "127.0.0.1", PORT, "hav")
	if not await _wait(func() -> bool: return reasons.size() >= 2):
		failed.append("a stranger was not turned away")
	elif reasons[1] != "The game has already begun.":
		failed.append("a stranger: %s" % reasons[1])
	if host.absent != {1: "Bjørn"}:
		failed.append("the seat was given away: %s" % host.absent)
	# A machine whose hello took the seat but that went away before the connection counted
	# (a failed authentication to Godot) leaves the seat waiting.
	host.players[777] = {"name": "Bjørn", "nation": 1}
	host.absent.erase(1)
	host._on_auth_failed(777)
	if host.absent != {1: "Bjørn"} or host.players.has(777):
		failed.append("a half-made rejoin kept the seat: %s" % host.absent)
	# The guest's name and the password, on a machine the host does not know: the seat comes back, and the turn with the world handed over.
	var back_names: Array = []
	host.player_back.connect(func(player_name: String) -> void: back_names.append(player_name))
	guest.join("bjørn", "127.0.0.1", PORT, "hav")
	if not await _wait(func() -> bool: return b._online and b._game_running and not b._waiting_online):
		failed.append("the guest did not get its turn back (online %s, waiting %s)" % [b._online, b._waiting_online])
		_end()
		return
	if not host.absent.is_empty() or host.peer_of(1) != guest.my_id() or host.holder != guest.my_id() or back_names != ["Bjørn"]:
		failed.append("the seat: absent %s, Sweden's peer %d, holder %d, told %s" % [host.absent, host.peer_of(1), host.holder, back_names])
	if str(host.players[guest.my_id()]["name"]) != "Bjørn":
		failed.append("the guest came back as %s" % host.players[guest.my_id()]["name"])
	if b.world.human_nation != 1 or b._start_menu.visible:
		failed.append("the guest plays %d, menu %s" % [b.world.human_nation, b._start_menu.visible])
	if SaveGame.state_of(b.world)["year"] != SaveGame.state_from_bytes(handed)["year"]:
		failed.append("the guest did not get the world as handed over")
	# The turn goes on: the guest hands back, the host plays.
	b.world.seat_due = true
	b._hand_over()
	if not await _wait(func() -> bool: return not a._waiting_online and a.world.human_nation == 0):
		failed.append("the world did not come back to the host")
	host.leave()
	_end()


func _end() -> void:
	print("ONLINE REJOIN " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

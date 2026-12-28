extends SceneTree

# notes/multiplayer.md, step 6: the host saves an online game, and loading it hosts it again with
# the seats. Two whole games in one process. While the guest (Sweden) plays its turn, the host saves:
# the world as it was handed to Sweden, with Sweden's seat by its player's name and the password's
# hash. The guest can neither save nor load. The host leaves; the guest is back at its menu. The
# host loads the save: nothing runs until the online board hosts it again (issue #38), by address
# (then the game counts as begun, Sweden's seat waits for Bjørn, and the host waits at Sweden's flag;
# Bjørn comes back with the password and gets the turn, known by the id with no name typed) or by a new code (when a code server answers).

const PORT := 24745
const SAVE := "Nett test"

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
	menu.settings.merge({"map": 0, "year": 1540, "seed": 61}, true)
	menu._press("new")
	menu.click(menu.BOARD_AT + menu.ONLINE_AT.get_center())
	menu.online.port = PORT
	menu.online.password = "hav"
	menu.online.click(menu.online.row_rect(0).get_center())
	guest.join("Bjørn", "127.0.0.1", PORT, "hav")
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
	var seats: Array = a.world.seats.duplicate()
	# The guest can neither save nor load an online game.
	if b._save_online(SAVE) != GameText.ui("Only the host can save an online game."):
		failed.append("the guest saved")
	b._on_menu_load(SAVE)
	if b._start_menu.message != GameText.ui("Leave the online game first."):
		failed.append("the guest's load: %s" % b._start_menu.message)
	# The host saves while Sweden plays: the world as handed to Sweden, and the seats.
	SaveGame.delete(SAVE)
	a._on_menu_save(SAVE)
	if not FileAccess.file_exists(SaveGame.path_of(SAVE)):
		failed.append("the host did not save: %s" % a._start_menu.message)
		_end()
		return
	var online := SaveGame.online_of(SAVE)
	if online.get("seats", {}) != {1: "Bjørn"} or str(online.get("password", "")) != NetLink.hash_of("hav"):
		failed.append("the save's seats: %s" % str(online))
	# The save knows Bjørn's id by its hash only.
	if online.get("ids", {}) != {1: NetLink.hash_of(guest.me.id)} or FileAccess.get_file_as_bytes(SaveGame.path_of(SAVE)).hex_encode().contains(guest.me.id.to_utf8_buffer().hex_encode()):
		failed.append("the save's ids: %s" % str(online))
	if var_to_str(guest.absent_ids).contains(NetLink.hash_of(host.me.id)) or var_to_str(guest.players).contains(NetLink.hash_of(guest.me.id)):
		failed.append("an id went out to the players")
	var saved := World.new()
	if SaveGame.load_game(saved, a._charts, SAVE) != "" or saved.human_nation != 1 or saved.seats != seats:
		failed.append("the save's world: seat %d, seats %s" % [saved.human_nation, saved.seats])
	if FileAccess.get_file_as_string(SaveGame.path_of(SAVE)).contains("hav\u0000") or var_to_str(SaveGame.online_of(SAVE)).contains("\"hav\""):
		failed.append("the password itself was saved")
	# The game ends for now: the host leaves.
	host.leave()
	if not await _wait(func() -> bool: return not b._online and b._start_menu.visible):
		failed.append("the guest is not back at its menu")
	a._game_running = false
	a._show_start_menu()
	# The host loads the save; nothing runs until it is hosted again, by address or by code as the
	# online board asks (issue #38).
	a._on_menu_load(SAVE)
	var board: Control = a._start_menu.online
	if host.is_online() or a._game_running or not board.visible or board.mode != "resume":
		failed.append("the loaded online game did not wait to be hosted: online %s, running %s, board %s" % [host.is_online(), a._game_running, board.mode])
	# By code with no code server set: the board says so, and the game still waits.
	host.relay_server = ""
	board.click(board.row_rect(1).get_center())
	if board.note != "Play by code is not set up yet." or board.mode != "resume" or a._game_running or host.is_online():
		failed.append("by code with no server: note '%s', board %s, running %s" % [board.note, board.mode, a._game_running])
	# By address: hosted at once, and it goes on.
	board.click(board.row_rect(0).get_center())
	if board.visible or not a._game_running:
		failed.append("hosting by address did not let the game go on")
	if not host.is_host() or not host.started or not a._online:
		failed.append("the loaded game is not hosted (host %s, begun %s)" % [host.is_host(), host.started])
	if host.absent != {1: "Bjørn"} or a.world.seats != seats or host.password_hash != NetLink.hash_of("hav"):
		failed.append("the seats: absent %s, seats %s" % [host.absent, a.world.seats])
	if not a._waiting_online or host.holder != 0 or host.turn_nation != 1:
		failed.append("the host does not wait for Sweden (waiting %s, holder %d, turn %d)" % [a._waiting_online, host.holder, host.turn_nation])
	# A stranger is turned away; Bjørn comes back with the password and gets the turn.
	var reasons: Array = []
	guest.join_failed.connect(func(reason: String) -> void: reasons.append(reason))
	guest.join("Bjørn", "127.0.0.1", PORT, "")
	if not await _wait(func() -> bool: return not reasons.is_empty()) or reasons[0] != "Wrong password.":
		failed.append("no password was let in: %s" % str(reasons))
	guest.join("", "127.0.0.1", PORT, "hav")
	if not await _wait(func() -> bool: return b._online and b._game_running and not b._waiting_online):
		failed.append("Bjørn did not get the turn of the loaded game")
	elif str(host.players[guest.my_id()]["name"]) != "Bjørn":
		failed.append("Bjørn came back as %s" % host.players[guest.my_id()]["name"])
	elif b.world.human_nation != 1 or host.holder != guest.my_id():
		failed.append("Bjørn plays %d, holder %d" % [b.world.human_nation, host.holder])
	host.leave()
	await _by_code(a, b, host, guest, seats)
	SaveGame.delete(SAVE)
	_end()


## The save hosted again by a new code (issue #38), when this build has WebRTC and a code server
## answers (tests/online_code.gd, DEVELOPMENT.md); else skipped, said so. The game goes on only once
## the code has come, and a box gives the host the code to share; Bjørn comes back by it.
func _by_code(a: Node, b: Node, host: NetLink, guest: NetLink, seats: Array) -> void:
	var server := OS.get_environment("HAVETS_RELAY") if OS.has_environment("HAVETS_RELAY") else "ws://127.0.0.1:8787"
	if not Rendezvous.available():
		print("skipped hosting again by code: no webrtc-native")
		return
	if not await _wait(func() -> bool: return not b._online and b._start_menu.visible):
		failed.append("the guest is not back at its menu before the code")
		return
	host.relay_server = server
	guest.relay_server = server
	a._game_running = false
	a._show_start_menu()
	a._on_menu_load(SAVE)
	var board: Control = a._start_menu.online
	board.click(board.row_rect(1).get_center())
	if a._game_running or board.note != "Getting a code...":
		failed.append("the game went on before the code came: running %s, note '%s'" % [a._game_running, board.note])
	if not await _wait(func() -> bool: return a._game_running or board.note == "Could not reach the code server.", 1200):
		failed.append("no code came")
		return
	if not a._game_running:
		print("skipped hosting again by code: no code server at %s" % server)
		host.leave()
		return
	var told: bool = a.world.reports.any(func(report: Dictionary) -> bool: return str(report.get("body", "")).contains(NetLink.pretty_code(host.code)))
	if host.code.length() != 6 or not told or host.absent != {1: "Bjørn"} or a.world.seats != seats:
		failed.append("hosted by code: code '%s', told %s, absent %s" % [host.code, told, host.absent])
	guest.join_code("", host.code, "hav")
	if not await _wait(func() -> bool: return b._online and b._game_running and not b._waiting_online, 1200):
		failed.append("Bjørn did not get the turn by the code")
	host.leave()


func _end() -> void:
	print("ONLINE SAVE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

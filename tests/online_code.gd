extends SceneTree

# notes/multiplayer.md, "A relay": a game hosted and joined by a code, through a godot-rendezvous
# server, over WebRTC (webrtc-native, tools/fetch-webrtc.sh). Host and guests in one process, each
# branch with its own SceneMultiplayer, as in tests/net_link.gd.
#
# The parts without a server always run: SplitPeer's parts put together (and thrown away past the
# cap), the board's texts for each refusal, no server set, and a server nobody answers at. The rest
# needs the server running locally (in godot-rendezvous/worker:
#   pnpm exec wrangler dev --port 8787 --ip 127.0.0.1 --var GAMES:havets-hersker
# or HAVETS_RELAY for another address) and is skipped, said so, when it is not there.
# It needs nothing of the original's.

const SERVER_DEFAULT := "ws://127.0.0.1:8787"
## How long a step may take, in milliseconds: a WebRTC link takes a moment even on localhost.
const WAIT_MSEC := 20000

var failed := []
var server := OS.get_environment("HAVETS_RELAY") if OS.has_environment("HAVETS_RELAY") else SERVER_DEFAULT


func _branch(name: String) -> NetLink:
	var holder := Node.new()
	holder.name = name
	root.add_child(holder)
	set_multiplayer(SceneMultiplayer.new(), NodePath("/root/" + name))
	var link := NetLink.new()
	link.name = "Net"
	link.relay_server = server
	holder.add_child(link)
	return link


func _wait(check: Callable, msec := WAIT_MSEC) -> bool:
	var start := Time.get_ticks_msec()
	while not check.call() and Time.get_ticks_msec() - start < msec:
		await process_frame
	return check.call()


func _check(ok: bool, what: String) -> void:
	print("%s  %s" % ["ok  " if ok else "FAIL", what])
	if not ok:
		failed.append(what)


func _initialize() -> void:
	await process_frame
	_split_peer()
	_texts()
	var webrtc := Rendezvous.available()
	var lonely := _branch("Lonely")
	lonely.relay_server = ""
	_check(lonely.host_code("Anna") == ERR_UNCONFIGURED and lonely.join_code("Anna", "ABCDEF") == ERR_UNCONFIGURED,
		"no code server set: hosting or joining by code says so")
	# A server nobody answers at. Windows never says that it was refused, only that the time is up: ten seconds, set in
	# project.godot (notes/multiplayer.md, "A relay").
	lonely.relay_server = "ws://127.0.0.1:9"
	var reasons: Array = []
	lonely.join_failed.connect(func(reason: String) -> void: reasons.append(reason))
	lonely.join_code("Anna", "ABCDEF")
	await _wait(func() -> bool: return not reasons.is_empty())
	var expected := "Could not reach the code server." if webrtc else "This copy of the game cannot play by code."
	_check(reasons == [expected] and not lonely.is_online() and not lonely.code_pending(), "no server: %s" % [reasons])
	if not webrtc:
		_finish("skipped the games by code: no webrtc-native (tools/fetch-webrtc.sh)")
		return
	await _games()
	_finish("")


## A message larger than a WebRTC message goes in parts and comes out whole; a message put together
## past the cap is thrown away, and what follows it still comes through.
func _split_peer() -> void:
	var peer := SplitPeer.new(OfflineMultiplayerPeer.new(), NetLink.SPLIT_MAX)
	var big := Crypto.new().generate_random_bytes(300 * 1024)
	var parts := SplitPeer.split(big)
	_check(parts.size() == 5 and parts.all(func(p: PackedByteArray) -> bool: return p.size() <= SplitPeer.PART + 1)
		and parts[0][0] == SplitPeer.FIRST and parts[1][0] == SplitPeer.MORE and parts[4][0] == SplitPeer.LAST, "300 KB goes in five parts of at most 64 KB")
	for part in parts:
		peer._take(part, 2, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	peer._take(SplitPeer.split(PackedByteArray([7, 8]))[0], 3, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	_check(peer._get_available_packet_count() == 2 and peer._get_packet_peer() == 2 and peer._get_packet_script() == big
		and peer._get_packet_peer() == 3 and peer._get_packet_script() == PackedByteArray([7, 8]), "the parts come out whole, from their sender")
	var chunk := PackedByteArray([SplitPeer.MORE])
	chunk.resize(SplitPeer.PART + 1)
	chunk[0] = SplitPeer.FIRST
	peer._take(chunk, 2, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	chunk[0] = SplitPeer.MORE
	for i in peer.assembly_max / SplitPeer.PART + 2:
		peer._take(chunk, 2, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	peer._take(PackedByteArray([SplitPeer.LAST, 1]), 2, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	peer._take(PackedByteArray([9, 1, 2]), 2, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	peer._take(SplitPeer.split(PackedByteArray([5]))[0], 2, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	peer._take(PackedByteArray([SplitPeer.WHOLE]), 2, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	peer._take(PackedByteArray([SplitPeer.LAST]), 2, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	_check(peer._get_available_packet_count() == 1 and peer._get_packet_script() == PackedByteArray([5]),
		"a message past the cap, one of no known kind, and empty ones are thrown away; the next comes through")
	# A message whose parts broke off (a send that failed half way) is not run into the next one.
	var first := SplitPeer.split(Crypto.new().generate_random_bytes(200 * 1024))
	var second_bytes := Crypto.new().generate_random_bytes(150 * 1024)
	peer._take(first[0], 4, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	peer._take(first[1], 4, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	for part in SplitPeer.split(second_bytes):
		peer._take(part, 4, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	peer._take(first[3], 4, 0, MultiplayerPeer.TRANSFER_MODE_RELIABLE)
	_check(peer._get_available_packet_count() == 1 and peer._get_packet_script() == second_bytes,
		"parts broken off are dropped when the next message begins, and a last part with no first goes too")


func _texts() -> void:
	for why in ["unreachable", "no-room", "version", "full", "closed", "timeout", "no-webrtc", "other"]:
		var text := NetLink.relay_reason(why)
		_check(text != "" and GameText.ui(text) != "" and _norwegian(text), "a refusal for \"%s\" has its Norwegian: %s" % [why, text])
	_check(NetLink.pretty_code("K7QXPM") == "K7Q-XPM", "the code is written in two threes")


func _norwegian(text: String) -> bool:
	return FileAccess.get_file_as_string("res://tools/ui_norwegian.txt").contains("\n%s|" % text)


## Three machines by code: the host's password, a nation, the lobby, a real world, and worlds above
## the data channel's limit sent to both guests at once and handed on both ways, a battle's state, a
## player who leaves the game under way and takes the seat back by the same code, the room ending
## with every player away (the game stays at the host), and in a second game the host leaving.
func _games() -> void:
	var host := _branch("HostSide")
	var guest := _branch("GuestSide")
	var other := _branch("OtherSide")
	var hosted := [false]
	var host_failed: Array = []
	host.hosted.connect(func() -> void: hosted[0] = true)
	host.join_failed.connect(func(reason: String) -> void: host_failed.append(reason))
	_check(host.host_code("Anna", "secret") == OK, "hosting by code starts")
	_check(host.code_pending() and not host.is_online(), "the host waits for the server's code")
	await _wait(func() -> bool: return hosted[0] or not host_failed.is_empty())
	if host_failed == ["Could not reach the code server."]:
		print("skipped the games by code: no code server at %s" % server)
		return
	_check(hosted[0] and host.is_host() and host.code.length() == 6, "the host gets a code: %s %s" % [host.code, host_failed])
	if not hosted[0]:
		return
	var typed := NetLink.pretty_code(host.code).to_lower()

	var reasons: Array = []
	other.join_failed.connect(func(reason: String) -> void: reasons.append(reason))
	var start := Time.get_ticks_msec()
	other.join_code("Mallory", typed, "guess")
	await _wait(func() -> bool: return not reasons.is_empty())
	_check(reasons == ["Wrong password."], "a wrong password is turned away with the reason: %s" % [reasons])
	print("      (turned away in %d ms)" % (Time.get_ticks_msec() - start))
	await _wait(func() -> bool: return host.players.size() == 1)
	_check(host.players.size() == 1, "the turned-away player was not seated")
	reasons.clear()
	other.join_code("Mallory", "ABCDEF")
	await _wait(func() -> bool: return not reasons.is_empty())
	_check(reasons == ["No game has that code."], "a code nobody hosts: %s" % [reasons])
	var other_in := [false]
	other.joined.connect(func() -> void: other_in[0] = true)
	other.join_code("Mallory", host.code, "secret")
	await _wait(func() -> bool: return other_in[0])
	_check(other_in[0], "a third machine joins with the right password")

	var joined := [false]
	guest.joined.connect(func() -> void: joined[0] = true)
	guest.join_code("Bjørn", typed, "secret")
	await _wait(func() -> bool: return joined[0] and guest.players.size() == 3)
	_check(joined[0] and guest.players.size() == 3, "the guest joins by the code typed in lower case with a dash")
	var guest_id := guest.my_id()
	_check(host.players.has(guest_id) and str(host.players[guest_id]["name"]) == "Bjørn", "the host's table: %s" % host.players)

	host.take_nation(0)
	guest.take_nation(2)
	await _wait(func() -> bool: return int(guest.players.get(guest_id, {}).get("nation", -1)) == 2)
	_check(host.peer_of(0) == 1 and host.peer_of(2) == guest_id, "each takes a nation: %s" % host.players)
	var lobbies := [0]
	guest.lobby_changed.connect(func() -> void: lobbies[0] += 1)
	host.send_lobby({"map": 0, "year": 1540, "level": 2, "human": 0, "seats": [0]})
	await _wait(func() -> bool: return lobbies[0] > 0)
	_check(int(guest.lobby.get("year", 0)) == 1540, "the host's settings reach the guest")

	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5, "level": 2})
	var real := SaveGame.to_bytes(world)
	var worlds: Array = []
	guest.world_arrived.connect(func(bytes: PackedByteArray) -> void: worlds.append(bytes))
	var started := [false]
	guest.game_started.connect(func() -> void: started[0] = true)
	host.start_game([0, 2])
	host.share_world(real)
	await _wait(func() -> bool: return started[0] and not worlds.is_empty())
	_check(started[0] and worlds.size() == 1 and worlds[0] == real, "the game starts and the world (%d bytes) arrives whole" % real.size())

	# Above the data channel's 256 KB: to both guests at once, and handed on to the guest's turn and back.
	var big := Crypto.new().generate_random_bytes(1536 * 1024)
	var others_worlds: Array = []
	other.world_arrived.connect(func(bytes: PackedByteArray) -> void: others_worlds.append(bytes))
	worlds.clear()
	host.send_world(big)
	await _wait(func() -> bool: return not worlds.is_empty() and not others_worlds.is_empty())
	_check(worlds.size() == 1 and worlds[0] == big and others_worlds.size() == 1 and others_worlds[0] == big,
		"a world of 1.5 MB goes to both guests at once, in parts")
	var turns: Array = []
	guest.turn_arrived.connect(func(bytes: PackedByteArray) -> void: turns.append(bytes))
	host.pass_world(big, 2)
	await _wait(func() -> bool: return not turns.is_empty())
	_check(turns.size() == 1 and turns[0] == big, "and to the guest's turn")
	var big_back := Crypto.new().generate_random_bytes(700 * 1024)
	var back: Array = []
	host.turn_arrived.connect(func(bytes: PackedByteArray) -> void: back.append(bytes))
	guest.pass_world(big_back, 0)
	await _wait(func() -> bool: return not back.is_empty())
	_check(back.size() == 1 and back[0] == big_back and host.holder == 1, "the guest hands a world of 700 KB back to the host")
	host.pass_world(real, 2)
	await _wait(func() -> bool: return turns.size() == 2)
	guest.pass_world(real, 0)
	await _wait(func() -> bool: return back.size() == 2)
	_check(host.kept == real and host.holder == 1, "and the real world goes round once more")

	# A battle's state goes unreliable and ordered, as the host's battle sends them.
	var states: Array = []
	guest.battle_state.connect(func(state: Dictionary) -> void: states.append(state))
	var packed := var_to_bytes({"time": 1.5, "ships": [1, 2, 3]}).compress(FileAccess.COMPRESSION_DEFLATE)
	for i in 5:
		host._battle_state.rpc_id(guest_id, packed)
		await process_frame
	await _wait(func() -> bool: return not states.is_empty(), 3000)
	_check(not states.is_empty() and float(states[0].get("time", 0)) == 1.5, "a battle's states arrive (%d of 5)" % states.size())

	# The guest leaves the game under way: the seat waits, and they take it back by the same code.
	var away: Array = []
	host.player_away.connect(func(who: String) -> void: away.append(who))
	guest.leave()
	await _wait(func() -> bool: return not away.is_empty())
	_check(away == ["Bjørn"] and host.absent.get(2, "") == "Bjørn", "the guest left; the seat waits: %s" % [host.absent])
	var back_again: Array = []
	host.player_back.connect(func(who: String) -> void: back_again.append(who))
	worlds.clear()
	guest.join_code("bjørn", typed, "secret")
	await _wait(func() -> bool: return not back_again.is_empty() and not worlds.is_empty())
	_check(back_again == ["Bjørn"] and host.absent.is_empty() and host.peer_of(2) == guest.my_id(), "the guest takes the seat back by the code")
	_check(worlds.size() == 1 and worlds[0] == real, "and gets the world as last handed over")

	# Every player away, and the host's room ends (its 6 hours, or the server gone): the game stays at
	# the host with the seat waiting and the world kept; only the code goes.
	var dead_code := host.code
	other.leave()
	away.clear()
	guest.leave()
	await _wait(func() -> bool: return not away.is_empty() and host.players.size() == 1)
	var lost := [false]
	host.code_changed.connect(func() -> void: lost[0] = host.code_lost)
	host._rendezvous._ws.close(1000, "test")
	await _wait(func() -> bool: return lost[0])
	_check(lost[0] and host.is_host() and host.code == "" and host.kept == real and host.absent.get(2, "") == "Bjørn",
		"the room ends with every player away: the host keeps the game (%s, %s)" % [host.is_host(), host.absent])
	reasons.clear()
	other.join_code("Mallory", dead_code, "secret")
	await _wait(func() -> bool: return not reasons.is_empty())
	_check(reasons == ["No game has that code."], "and nobody comes in by the old code: %s" % [reasons])
	host.leave()
	_check(not host.code_lost and not host.is_online(), "leaving forgets the lost code")

	# A second game: the host leaves, and the guest is told.
	hosted[0] = false
	host.host_code("Anna")
	await _wait(func() -> bool: return hosted[0])
	joined[0] = false
	guest.join_code("Bjørn", host.code)
	# Joined, but the table not yet come: the host leaving then is a join that failed, as over ENet.
	await _wait(func() -> bool: return joined[0] and guest.players.size() == 2)
	var lefts: Array = []
	guest.left.connect(func(reason: String) -> void: lefts.append(reason))
	host.leave()
	await _wait(func() -> bool: return not lefts.is_empty())
	_check(lefts == ["The host left the game."] and not guest.is_online(), "the host leaves; the guest is told: %s" % [lefts])
	_check(host.code == "" and not host.code_pending(), "the host's code is gone")

	# A third game: the guest's line to the code server drops but its link to the host holds, so the
	# host keeps them; then the host's room ends with the guest linked, and only the code goes.
	hosted[0] = false
	host.host_code("Anna")
	await _wait(func() -> bool: return hosted[0])
	joined[0] = false
	guest.join_code("Bjørn", host.code)
	await _wait(func() -> bool: return joined[0] and guest.players.size() == 2)
	_check(joined[0] and host.players.size() == 2, "the guest joins the third game")
	var dropped := [0]
	host.players_changed.connect(func() -> void: dropped[0] += int(host.players.size() < 2))
	guest._rendezvous._ws.close(1000, "test")
	await _wait(func() -> bool: return dropped[0] > 0, 3000)
	_check(dropped[0] == 0 and host.players.size() == 2 and guest.is_online(),
		"the guest's line to the code server drops; the host keeps them: %s" % host.players)
	lost[0] = false
	var third_code := host.code
	host._rendezvous._ws.close(1000, "test")
	await _wait(func() -> bool: return lost[0])
	_check(lost[0] and host.code == "" and host.is_host() and host.players.size() == 2 and guest.is_online(),
		"the room ends with the guest linked: the code goes, the game stays (%s)" % host.players)
	reasons.clear()
	other.join_code("Mallory", third_code)
	await _wait(func() -> bool: return not reasons.is_empty())
	_check(reasons == ["No game has that code."], "and nobody comes in by that code: %s" % [reasons])
	lobbies[0] = 0
	host.send_lobby({"map": 1})
	await _wait(func() -> bool: return lobbies[0] > 0)
	_check(int(guest.lobby.get("map", -1)) == 1, "the host still reaches the guest")
	guest.leave()
	await _wait(func() -> bool: return dropped[0] > 0)
	_check(dropped[0] > 0 and host.players.size() == 1, "and the guest leaving still takes them off the table")
	host.leave()


func _finish(skipped: String) -> void:
	if skipped != "":
		print(skipped)
	print("ONLINE CODE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

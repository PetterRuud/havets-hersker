class_name NetLink
extends Node

## The network link of an online game (notes/multiplayer.md), the autoload "Net". One player
## hosts (peer 1) and the others join. The world is passed whole to the machine whose player has
## the turn (pass_world, through the host); only the machine holding it plays. Every RPC of the
## game is in this one script, as Godot checks a checksum of a script's RPCs and needs the node at
## the same path on every peer. The link only carries things: what a world means is the game's.
##
## What comes from another peer is not trusted: the joining player's hello is checked before the
## connection counts, only the holder may pass the world on and only to the next seat of the turn
## order still in the game (`seat_order`, `next_seat`), the lobby is closed once the game has
## begun (but for a player taking back their seat, known by their id or name), and sizes are capped.
## A battle with a side played at another machine is fought here at the host (BattleHost, step 5),
## and a prize won in it at another machine has the world lent there for the transfer
## (`lend_prize`). A player who leaves a game under way is waited for (`absent`); the host keeps the
## world as it was last handed over (`kept`), for their return and for saving; a player knocked out
## of the game (`knock_out`, on the holder's word) watches on and keeps no seat (step 6); the host
## may give an away player's nation to the computer (`give_away`, issue #4). The host asks the
## router to open its port (`open_port`, UPnP, step 7). Or the game goes by a join code instead of an
## address (`host_code`, `join_code`): a godot-rendezvous server introduces the machines and the game
## runs over WebRTC, directly or through the server's TURN relay ("A relay"); the link is the same.
## The command RPCs (send_command, refuse) are the first design's, kept for tests/net_link.gd and
## tests/command_checks.gd; the game does not use them.

signal hosted
signal joined
## The host turned us away, or the connection failed; the reason is shown to the player.
signal join_failed(reason: String)
## The host or our own leaving ended the game online.
signal left(reason: String)
signal players_changed
## Host: a client sent a command (Commands.to_wire form) for the session to check and apply.
signal command_arrived(peer_id: int, wire: Dictionary)
## Client: the host refused our command.
signal refused(text: String)
## Client: the host's world (SaveGame.to_bytes) for the session to apply.
signal world_arrived(bytes: PackedByteArray)
## The host's new-game settings in the lobby (the start menu's board), shown read-only on a client.
signal lobby_changed
## Client: the host started the online game; wait for the world.
signal game_started
## The world comes to this machine for its player's turn (notes/multiplayer.md, step 4).
signal turn_arrived(bytes: PackedByteArray)
## Whose turn it is now, a nation number, for the others' waiting screen.
signal turn_moved(nation: int)
## A battle fought at the host is shown here (BattleHost.opening_for): the world it began in, the
## battle by its ids, the side this machine steers (-1 none) and the battle's opening.
signal battle_opened(data: Dictionary)
## The host's battle as it stands now (BattleSim.state).
signal battle_state(state: Dictionary)
## The holder: the battle is over and the world comes back with its outcome (BattleHost.finish).
signal battle_back(bytes: PackedByteArray, data: Dictionary)
## A side's machine that does not hold the world: the battle is over ("final" its last state), or
## was given up ("abandoned").
signal battle_over(data: Dictionary)
## A player left a game under way; their seat waits for them (`absent`).
signal player_away(player_name: String)
## A player who was out of the game (knocked out) left it; no seat waits for them.
signal player_gone(player_name: String)
## This machine's player is out of the game (World._round_end): their nation was knocked out during
## another machine's turn. They may watch on or leave; no seat waits for them.
signal knocked_out(nation: int)
## The host's port as the router opened it (UPnP, step 7): the address to share with players outside
## this network, or "" when no router opened it.
signal outside_changed
## The machine whose player won a prize at another machine's battle gets the world for the prize's
## fleet transfer (1.3 0xaeaa0), as the hot seat lends its chair; the prize fleet's id with it.
signal prize_lent(bytes: PackedByteArray, prize_id: String)
## The holder: the world comes back after the lent transfer, or empty when the winner's machine went
## away first (the holder then shares the prize out as for a fight fought unseen).
signal prize_back(bytes: PackedByteArray)
## A player who had left took their seat back.
signal player_back(player_name: String)
## The code to join by came from the server (`host_code`), or "" again; for the board to show.
signal code_changed
## The game is over: the world as it ended and the winner's nation (-1 for none), from the machine
## that held it, for every other machine to show.
signal game_ended(bytes: PackedByteArray, winner: int)

## Raised when the messages change shape; a client of another protocol is turned away.
const PROTOCOL := 5
## How often ENet looks at a line's delay (ENet's own default; _keep_states).
const THROTTLE_MSEC := 5000
const GAME := "havets-hersker"
const DEFAULT_PORT := 24680
## Four nations, so a host and three others.
const MAX_CLIENTS := 3
const NAME_MAX := 24
## A command is a few hundred bytes; a world 8 to 14 KB deflated after six rounds.
const COMMAND_MAX := 16 * 1024
const WORLD_MAX := 4 * 1024 * 1024
## The largest message SplitPeer puts together: a world and a little.
const SPLIT_MAX := WORLD_MAX + 64 * 1024
## How long a joining machine has for its hello. On a line that loses three packets of ten it takes over
## five seconds (tools/bad_line.py).
const AUTH_SECONDS := 20.0
## How long a refused machine has to take its answer and go before the host shuts the door.
const REFUSED_SECONDS := 3.0
## The answer to a hello once the game has begun and no seat waits for that player.
const BEGUN := "The game has already begun."
## A battle's state, deflated: a few hundred bytes for a few ships.
const STATE_MAX := 64 * 1024
## Host: how long after the game's end it waits for the others to have the end and go.
const END_WAIT := 10.0
## UPnP (step 7): how long the router search may take, in milliseconds, and the mapping's name.
const UPNP_WAIT := 2000
const UPNP_NAME := "Havets Hersker"
## The godot-rendezvous server that gives join codes (notes/multiplayer.md, "A relay"), the owner's
## Worker on Cloudflare since 2026-12-19. "" would make playing by code say it is not set up.
## HAVETS_RELAY in the environment stands in for it (a server run locally: `pnpm dev`).
const RELAY_SERVER := "wss://godot-rendezvous.productionas.workers.dev"

## Peer id -> {"name": String, "nation": int (-1 none)}. The host's table, copied to the clients.
var players: Dictionary = {}
## The host's new-game settings, as the start menu keeps them.
var lobby: Dictionary = {}
## Host: the peer that holds the world now, the only one whose hand-over is taken.
var holder := 1
## The nation whose turn it is, or -1 before the game.
var turn_nation := -1
## The nation in the chair at the machine that holds the world, for the flag screen of the waiting
## machines: the last hand-over's (`turn_nation`), or another seat played at that same machine
## (`show_turn`). -1 before the game.
var shown_nation := -1
## The game's password as its SHA-256 ("" for none): a save keeps it so, and a hello is checked
## against it. The password itself never leaves the host's link.
var password_hash := ""
## The game has begun: nobody new joins or changes nation, and a player who leaves is waited for.
var started := false
## Nation -> the name of the player who sat there and left (or has not come back to a loaded game).
## The host's, copied to everyone. Their seat waits: only they may take it again.
var absent: Dictionary = {}
## Host: nation -> the SHA-256 of the id of the player whose seat waits (OnlinePlayer), where known.
## Never sent to the others; only seats in `absent` count.
var absent_ids: Dictionary = {}
## Host: peer id -> the SHA-256 of that player's id, from their hello. Not in `players`, which everyone gets.
var _ids: Dictionary = {}
## Who this machine's player is, told to a host in the hello.
var me := OnlinePlayer.mine()
## Host: the world as it was last handed over (or the game began, or was loaded): what a player who
## comes back for their turn gets, and what is saved while another machine holds the world.
var kept := PackedByteArray()
## Host: the battle fought here for the machines at its sides (step 5).
var battle_host := BattleHost.new()
## Host: the human seats in the world's order (World.seats), as the game began or was loaded. A
## hand-over is taken only for the next of them still in the game (`next_seat`).
var seat_order: Array = []
## Host: the seats knocked out since (`knock_out`), out of the turn order for good.
var knocked: Array = []
## Host: the peer the world is lent to for a prize's transfer (0 none), and from whom.
var lent_to := 0
var lent_by := 0
## The outside address the router gave the host's port ("" none); see `open_port`.
var outside_address := ""
## UPnP is tried when hosting; off under -s, so a test does not map ports on the real router. A test
## sets it and gives its own `upnp_maker`.
var upnp_on := not OS.get_cmdline_args().has("-s")
## Makes the UPnP object (Godot's UPNP); a test gives a stand-in with the same calls.
var upnp_maker: Callable = func() -> Object: return UPNP.new()
var _upnp: Object
var _upnp_port := 0
## The router searches under way, by their number (`_upnp_serial`), each joined as it ends.
var _searches: Dictionary = {}
## Counts the port openings, so a search that ends after the host has left is dropped.
var _upnp_serial := 0
## The code server this link uses (RELAY_SERVER, or HAVETS_RELAY; a test sets its own).
var relay_server := OS.get_environment("HAVETS_RELAY") if OS.has_environment("HAVETS_RELAY") else RELAY_SERVER
## The game's join code while it is hosted or joined by one, else "".
var code := ""
## Host: the room of a game by code has ended (its 6 hours up, or the server gone) while the game
## goes on over the links already up: nobody comes in by the code any more.
var code_lost := false
## The code server's link while a game by code is hosted or joined (the host keeps its room open for
## the whole game, so a player who left can come back by the same code).
var _rendezvous: Rendezvous
var _host_name := ""
var _hello := {}
## Host: the game is over and the link closes once the others have gone.
var _ending := false
var _reason := ""
## A client on an ENet link that has ended: with no word from the host, so the line broke.
var _line_broke := false


func is_online() -> bool:
	return multiplayer.multiplayer_peer != null and not multiplayer.multiplayer_peer is OfflineMultiplayerPeer \
		and multiplayer.multiplayer_peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED


func is_host() -> bool:
	return is_online() and multiplayer.is_server()


func my_id() -> int:
	return multiplayer.get_unique_id() if is_online() else 1


## Starts a game as its host. Returns OK or the ENet error.
func host(player_name: String, port := DEFAULT_PORT, game_password := "") -> Error:
	leave()
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_server(port, MAX_CLIENTS)
	if err != OK:
		return err
	password_hash = hash_of(game_password)
	_set_up(peer)
	var scene := multiplayer as SceneMultiplayer
	scene.auth_callback = _host_auth
	players = {1: {"name": clean_name(player_name), "nation": -1}}
	open_port(port)
	hosted.emit()
	players_changed.emit()
	return OK


## Joins a host. The connection counts once the host has taken our hello (joined), or ends with
## join_failed and the reason.
func join(player_name: String, address: String, port := DEFAULT_PORT, game_password := "") -> Error:
	leave()
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_client(address, port)
	if err != OK:
		return err
	_hello = _hello_of(player_name, game_password)
	_set_up(peer)
	var scene := multiplayer as SceneMultiplayer
	scene.auth_callback = _client_auth
	return OK


## Starts a game as its host with a join code instead of an address (notes/multiplayer.md, "A relay").
## The code comes from the server a moment later (`code_changed`, then `hosted`); a server that cannot
## be reached, or this build without WebRTC, ends in join_failed with the reason. ERR_UNCONFIGURED when
## there is no code server.
func host_code(player_name: String, game_password := "") -> Error:
	leave()
	if relay_server == "":
		return ERR_UNCONFIGURED
	password_hash = hash_of(game_password)
	_host_name = clean_name(player_name)
	var r := _new_rendezvous()
	r.code_ready.connect(_on_code.bind(r))
	r.host(MAX_CLIENTS + 1)
	return OK


## Joins the host whose game has this code, as typed. As `join`: joined once the host has taken our
## hello, or join_failed with the reason (a code nobody hosts among them).
func join_code(player_name: String, room_code: String, game_password := "") -> Error:
	leave()
	if relay_server == "":
		return ERR_UNCONFIGURED
	_hello = _hello_of(player_name, game_password)
	var r := _new_rendezvous()
	r.step.connect(func(what: String, _peer: int) -> void:
		# The host's room is found: the WebRTC peer is made, and the link to the host comes next.
		if what == "found" and r == _rendezvous:
			code = r.code
			_set_up(SplitPeer.new(r.peer, SPLIT_MAX))
			(multiplayer as SceneMultiplayer).auth_callback = _client_auth)
	r.join(room_code)
	return OK


func _new_rendezvous() -> Rendezvous:
	var r := Rendezvous.new()
	r.server = relay_server
	r.game = GAME
	r.version = str(ProjectSettings.get_setting("application/config/version", ""))
	# NetLink attaches the peer itself, inside a SplitPeer, after its own checks are set.
	r.attach = false
	# Deferred: a failure inside host() or join() comes after the call has returned.
	r.failed.connect(_on_relay_failed.bind(r), CONNECT_DEFERRED)
	r.room_ended.connect(_on_room_ended.bind(r), CONNECT_DEFERRED)
	add_child(r)
	_rendezvous = r
	return r


## Host: the server opened the room; the game is hosted under its code.
func _on_code(room_code: String, r: Rendezvous) -> void:
	if r != _rendezvous:
		return
	code = room_code
	_set_up(SplitPeer.new(r.peer, SPLIT_MAX))
	(multiplayer as SceneMultiplayer).auth_callback = _host_auth
	players = {1: {"name": _host_name, "nation": -1}}
	code_changed.emit()
	hosted.emit()
	players_changed.emit()


## The room ended with players linked (its 6 hours up, or the server lost the host's socket): the game
## goes on over the links, and on the host the code goes.
func _on_room_ended(r: Rendezvous) -> void:
	if r != _rendezvous or not is_host() or code == "":
		return
	_end_rendezvous()
	code_lost = true
	code_changed.emit()


func _on_relay_failed(why: String, _detail: Dictionary, r: Rendezvous) -> void:
	if r != _rendezvous:
		return
	if is_host() and code != "":
		# The host's room ended with nobody linked (a lobby, or every player away): the game stays,
		# with its players' seats and the world kept, to save or give away; only the code goes.
		_end_rendezvous()
		code_lost = true
		code_changed.emit()
		return
	var reason := relay_reason(why)
	if multiplayer.multiplayer_peer != null and not multiplayer.multiplayer_peer is OfflineMultiplayerPeer:
		_drop(reason)
	else:
		_end_rendezvous()
		_forget()
		join_failed.emit(reason)


## What the board says when the code server turns a game by code away (Rendezvous.failed's `why`).
static func relay_reason(why: String) -> String:
	match why:
		"unreachable":
			return "Could not reach the code server."
		"no-room":
			return "No game has that code."
		"version":
			return "The host plays another version of the game."
		"full":
			return "The game is full."
		"closed":
			return "The host left the game."
		"timeout":
			return "Could not link to the host."
		"no-webrtc":
			return "This copy of the game cannot play by code."
	return "Could not reach the host."


## The code as the board writes it: "K7Q-XPM".
static func pretty_code(room_code: String) -> String:
	return room_code.insert(3, "-") if room_code.length() == 6 else room_code


## True while a game by code waits for the server or for its link to the host.
func code_pending() -> bool:
	return _rendezvous != null and not is_online()


func _end_rendezvous() -> void:
	if _rendezvous != null:
		_rendezvous.close()
		_rendezvous.queue_free()
		_rendezvous = null
	if code != "":
		code = ""
		code_changed.emit()


## What a joining machine says to the host first (checked in `hello_problem`).
func _hello_of(player_name: String, game_password: String) -> Dictionary:
	return {"game": GAME, "protocol": PROTOCOL, "version": str(ProjectSettings.get_setting("application/config/version", "")),
		"save": SaveGame.VERSION, "name": clean_name(player_name), "password": game_password, "id": me.id}


## Ends the online game on this machine.
func leave(reason := "") -> void:
	close_port()
	_end_rendezvous()
	if multiplayer.multiplayer_peer != null and not multiplayer.multiplayer_peer is OfflineMultiplayerPeer:
		multiplayer.multiplayer_peer.close()
		multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
		_forget()
		left.emit(reason)
	_forget()


## What one online game leaves behind, cleared so the next starts from nothing.
func _forget() -> void:
	code_lost = false
	players = {}
	lobby = {}
	holder = 1
	turn_nation = -1
	shown_nation = -1
	started = false
	absent = {}
	absent_ids = {}
	_ids = {}
	kept = PackedByteArray()
	battle_host = BattleHost.new()
	seat_order = []
	knocked = []
	lent_to = 0
	lent_by = 0
	_line_broke = false
	_ending = false


## A password as the link keeps it.
static func hash_of(text: String) -> String:
	return "" if text == "" else text.sha256_text()


## The link over a peer: ENet's (an address), or WebRTC's in a SplitPeer (a code).
func _set_up(peer: MultiplayerPeer) -> void:
	var scene := multiplayer as SceneMultiplayer
	# No client reaches another through the host; everything goes to the host.
	scene.server_relay = false
	scene.allow_object_decoding = false
	scene.auth_timeout = AUTH_SECONDS
	for pair in [[scene.peer_authenticating, _on_authenticating], [scene.peer_connected, _on_peer_connected],
			[scene.peer_disconnected, _on_peer_disconnected], [scene.peer_authentication_failed, _on_auth_failed],
			[scene.connected_to_server, _on_connected],
			[scene.connection_failed, _on_connection_failed], [scene.server_disconnected, _on_server_disconnected]]:
		if not (pair[0] as Signal).is_connected(pair[1]):
			(pair[0] as Signal).connect(pair[1])
	multiplayer.multiplayer_peer = peer


## A player's name: trimmed, at most NAME_MAX. Empty means the player goes by the nation they
## take, as the New game board names a row it has no name for.
static func clean_name(text: String) -> String:
	return text.strip_edges().replace("\n", " ").substr(0, NAME_MAX)


# --- Joining ----------------------------------------------------------------------------------

func _on_authenticating(peer_id: int) -> void:
	_keep_states(peer_id)
	# The client speaks first; the host waits for the hello in _host_auth.
	if not multiplayer.is_server() and peer_id == 1:
		(multiplayer as SceneMultiplayer).send_auth(1, var_to_bytes(_hello))


## Host: ENet drops unreliable packets by itself once a line's delay varies (its packet throttle, down
## to 0 on a line that loses nothing), and one player's battle stood still for seconds. The states are
## small and ten a second, so nothing is won by it: the throttle never falls, and one that fell while
## the players joined comes back at the next answer. ENet tells the other end the same. A link by code
## (WebRTC) has no throttle.
func _keep_states(peer_id: int) -> void:
	var enet := multiplayer.multiplayer_peer as ENetMultiplayerPeer
	if enet == null or not multiplayer.is_server():
		return
	var line := enet.get_peer(peer_id)
	if line != null:
		line.throttle_configure(THROTTLE_MSEC, ENetPacketPeer.PACKET_THROTTLE_SCALE, 0)


## Host: the joining player's hello, checked before the connection counts.
func _host_auth(peer_id: int, data: PackedByteArray) -> void:
	var scene := multiplayer as SceneMultiplayer
	var hello: Variant = bytes_to_var(data) if data.size() <= 1024 else null
	var reason := hello_problem(hello, password_hash, players.size(), started, absent, absent_ids)
	if reason == BEGUN and _take_over(hello):
		reason = hello_problem(hello, password_hash, players.size(), started, absent, absent_ids)
	if reason != "":
		scene.send_auth(peer_id, var_to_bytes({"ok": false, "reason": reason}))
		# They go by themselves once they have the answer (_client_auth); a door shut at once would lose it on a bad line.
		get_tree().create_timer(REFUSED_SECONDS).timeout.connect(func() -> void:
			if peer_id in scene.get_authenticating_peers():
				scene.disconnect_peer(peer_id))
		return
	var id_hash := hash_of(str(hello.get("id", "")))
	if started:
		# A player taking back their seat (step 6): by their id or name, with the password.
		var nation := seat_waiting(absent, str(hello["name"]), id_hash, absent_ids)
		players[peer_id] = {"name": str(absent[nation]), "nation": nation}
		absent.erase(nation)
	else:
		players[peer_id] = {"name": _unique_name(clean_name(str(hello["name"]))), "nation": -1}
	_ids[peer_id] = id_hash
	scene.send_auth(peer_id, var_to_bytes({"ok": true}))
	scene.complete_auth(peer_id)


## Host: a player whose game stopped, or whose line changed, is back before the host has missed them (ENet
## waits up to half a minute for a silent machine): the id says it is them, so their old link is dropped
## and their seat waits. Two copies of the game on one machine have one id; the name tells them apart.
func _take_over(hello: Dictionary) -> bool:
	var id_hash := hash_of(str(hello.get("id", "")))
	var theirs: Array = players.keys().filter(func(peer: int) -> bool: return id_hash != "" and str(_ids.get(peer, "")) == id_hash)
	var named: Array = theirs.filter(func(peer: int) -> bool: return str(players[peer]["name"]).to_lower() == clean_name(str(hello.get("name", ""))).to_lower())
	if named.size() != 1 and theirs.size() != 1:
		return false
	var old: int = named[0] if named.size() == 1 else theirs[0]
	(multiplayer as SceneMultiplayer).disconnect_peer(old)
	_on_peer_disconnected(old)
	return true


## Host: a hello was taken, but the machine went away before the connection counted (Godot tells
## that as a failed authentication, not as a leaving). A seat it took back waits again.
func _on_auth_failed(peer_id: int) -> void:
	if not multiplayer.is_server() or not players.has(peer_id):
		return
	var nation := int(players[peer_id]["nation"])
	if started and nation >= 0 and not is_out(peer_id):
		_seat_waits(nation, str(players[peer_id]["name"]), str(_ids.get(peer_id, "")))
	players.erase(peer_id)
	_ids.erase(peer_id)


## Host: the seat of a player who went away waits for them, by their name and id.
func _seat_waits(nation: int, player_name: String, id_hash: String) -> void:
	absent[nation] = player_name
	if id_hash != "":
		absent_ids[nation] = id_hash


## The seat that waits for a player (`absent`), or -1. The player's id (`id_hash`, against the seats'
## `ids`) finds it whatever name they type; of two seats with one id (two copies of the game on one
## machine) the one of their name comes first. Else the name finds it, without regard to case, as on
## another machine or from a save without ids. A player with no name and no known id takes back the
## first nameless seat, but none that waits for a known id.
static func seat_waiting(away: Dictionary, player_name: String, id_hash := "", ids: Dictionary = {}) -> int:
	var wanted := clean_name(player_name).to_lower()
	var nations: Array = away.keys()
	nations.sort()
	var by_id := -1
	var by_name := -1
	for nation in nations:
		var seat_id := str(ids.get(nation, ""))
		var named := str(away[nation]).to_lower() == wanted
		if id_hash != "" and seat_id == id_hash:
			if named:
				return int(nation)
			if by_id < 0:
				by_id = int(nation)
		elif named and by_name < 0 and (wanted != "" or seat_id == ""):
			by_name = int(nation)
	return by_id if by_id >= 0 else by_name


## Why a hello is turned away, or "" when it is welcome. Once the game has begun only a player
## whose seat waits for them (`away`, by their id in `ids` or by name) comes in.
static func hello_problem(hello: Variant, game_password: String, seated: int, begun := false, away: Dictionary = {}, ids: Dictionary = {}) -> String:
	if not hello is Dictionary or str((hello as Dictionary).get("game", "")) != GAME:
		return "That is not a game of Havets Hersker."
	for key in ["protocol", "save"]:
		if typeof(hello.get(key)) != TYPE_INT:
			return "The host plays another version of the game."
	for key in ["name", "version", "password", "id"]:
		if typeof(hello.get(key, "")) != TYPE_STRING:
			return "That is not a game of Havets Hersker."
	if int(hello.get("protocol", 0)) != PROTOCOL or int(hello.get("save", 0)) != SaveGame.VERSION \
			or str(hello.get("version", "")) != str(ProjectSettings.get_setting("application/config/version", "")):
		return "The host plays another version of the game."
	if game_password != "" and hash_of(str(hello.get("password", ""))) != game_password:
		return "Wrong password."
	if begun:
		return "" if seat_waiting(away, str(hello.get("name", "")), hash_of(str(hello.get("id", ""))), ids) >= 0 else BEGUN
	if seated > MAX_CLIENTS:
		return "The game is full."
	return ""


## Client: the host's answer to our hello.
func _client_auth(peer_id: int, data: PackedByteArray) -> void:
	if peer_id != 1:
		return
	var answer: Variant = bytes_to_var(data) if data.size() <= 1024 else null
	if answer is Dictionary and bool(answer.get("ok", false)):
		(multiplayer as SceneMultiplayer).complete_auth(1)
	else:
		_reason = str(answer.get("reason", "")) if answer is Dictionary else ""
		_go_refused.call_deferred()


func _go_refused() -> void:
	if _reason != "":
		_drop(_reason)


func _unique_name(player_name: String, except_peer := 0) -> String:
	if player_name == "":
		return ""
	var taken: Array = []
	for peer in players.keys():
		if int(peer) != except_peer:
			taken.append(str(players[peer]["name"]))
	var tried := player_name
	var number := 2
	while tried in taken:
		tried = "%s %d" % [player_name.substr(0, NAME_MAX - 3), number]
		number += 1
	return tried


func _on_peer_connected(peer_id: int) -> void:
	if multiplayer.is_server():
		_send_players()
		if not lobby.is_empty():
			_lobby.rpc_id(peer_id, lobby)
		if started:
			_welcome_back(peer_id)


## Host: a player took back their seat in a game under way. They are told it has begun, whose turn
## it is, and get the world: for their turn if it waits for them, else to wait with.
func _welcome_back(peer_id: int) -> void:
	if not players.has(peer_id):
		return
	_game_started.rpc_id(peer_id)
	_moved.rpc_id(peer_id, turn_nation)
	if holder == 0 and owner_of(turn_nation) == peer_id:
		holder = peer_id
		_turn.rpc_id(peer_id, kept)
	else:
		_world.rpc_id(peer_id, kept)
	var back := str(players[peer_id]["name"])
	player_back.emit(back)
	_back.rpc(back)


func _on_peer_disconnected(peer_id: int) -> void:
	if peer_id == 1:
		_line_broke = not _heard()
	if not multiplayer.is_server() or not players.has(peer_id):
		return
	var gone := str(players[peer_id]["name"])
	var nation := int(players[peer_id]["nation"])
	var was_out := is_out(peer_id)
	var id_hash := str(_ids.get(peer_id, ""))
	players.erase(peer_id)
	_ids.erase(peer_id)
	if peer_id == lent_to:
		# The prize's transfer is not finished: the holder shares it out itself.
		_prize_returned(peer_id, PackedByteArray())
	if started and was_out:
		# Knocked out, they keep no seat (step 6's wait is for players still in the game).
		battle_host.drop(peer_id)
		_send_players()
		player_gone.emit(gone)
		_gone.rpc(gone)
		_close_when_alone()
		return
	if started and nation >= 0:
		# The seat waits for them (step 6). If they held the world, their turn is lost and starts
		# again from the hand-over (`kept`) when they come back; a battle fought for them stops.
		_seat_waits(nation, gone, id_hash)
		if holder == peer_id:
			holder = 0
		var stopped := battle_host.running() and battle_host.drop(peer_id)
		if stopped:
			for watcher in battle_host.watchers:
				_send_battle_over(int(watcher), {"abandoned": true})
		_send_players()
		player_away.emit(gone)
		_away.rpc(gone)
		return
	_send_players()
	_close_when_alone()


@rpc("authority", "call_remote", "reliable")
func _away(player_name: Variant) -> void:
	if player_name is String:
		player_away.emit(player_name.substr(0, NAME_MAX))


@rpc("authority", "call_remote", "reliable")
func _back(player_name: Variant) -> void:
	if player_name is String:
		player_back.emit(player_name.substr(0, NAME_MAX))


@rpc("authority", "call_remote", "reliable")
func _gone(player_name: Variant) -> void:
	if player_name is String:
		player_gone.emit(player_name.substr(0, NAME_MAX))


## A player knocked out of the game (`knock_out`): they watch on, and keep no seat.
func is_out(peer_id: int) -> bool:
	return bool((players.get(peer_id, {}) as Dictionary).get("out", false))


func _on_connected() -> void:
	joined.emit()


func _on_connection_failed() -> void:
	_drop(_reason if _reason != "" else "Could not reach the host.")


func _on_server_disconnected() -> void:
	# A refused hello ends here too, after its answer.
	if _reason != "":
		_drop(_reason)
	elif players.is_empty():
		_drop("Could not reach the host.")
	else:
		_drop("The line to the host is broken." if _line_broke else "The host left the game.")


## Client: whether anything has come from the host on an ENet link since this was last asked, which is
## each frame. A host who leaves says so, and that comes in the same moment as the link's end; a line that
## breaks ends with nothing. How long it was silent does not tell: on a line that loses one packet of ten
## ENet is quiet for up to seven seconds while it waits to send again. A link by code has no such count.
func _heard() -> bool:
	var enet := multiplayer.multiplayer_peer as ENetMultiplayerPeer
	if enet == null or multiplayer.is_server() or enet.get_connection_status() != MultiplayerPeer.CONNECTION_CONNECTED:
		return true
	return enet.host.pop_statistic(ENetConnection.HOST_TOTAL_RECEIVED_PACKETS) > 0


func _drop(reason: String) -> void:
	_reason = ""
	_end_rendezvous()
	if multiplayer.multiplayer_peer is SplitPeer:
		# The WebRTC links still trying go too.
		multiplayer.multiplayer_peer.close()
	var was_joining := players.is_empty()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	_forget()
	if was_joining:
		join_failed.emit(reason)
	else:
		left.emit(reason)


# --- The table of players ---------------------------------------------------------------------

func _send_players() -> void:
	players_changed.emit()
	_players.rpc(players, absent)


@rpc("authority", "call_remote", "reliable")
func _players(table: Dictionary, away: Dictionary) -> void:
	players = table
	absent = away
	players_changed.emit()


## Asks for a nation (0..3), or -1 to stand up. The host gives it when nobody has it.
func take_nation(nation: int) -> void:
	if is_host():
		_seat(1, nation)
	elif is_online():
		_ask_nation.rpc_id(1, nation)


@rpc("any_peer", "call_remote", "reliable")
func _ask_nation(nation: int) -> void:
	if multiplayer.is_server():
		_seat(multiplayer.get_remote_sender_id(), nation)


func _seat(peer_id: int, nation: int) -> void:
	if started or not players.has(peer_id) or nation < -1 or nation > 3:
		return
	# A client takes any nation but the host's own humans; the host sits where it likes.
	if peer_id != 1 and nation >= 0 and nation in (lobby.get("seats", [lobby.get("human", 0)]) as Array):
		return
	for other in players.keys():
		if other != peer_id and int(players[other]["nation"]) == nation and nation >= 0:
			return
	players[peer_id]["nation"] = nation
	_send_players()


## Names this machine's player (the online board's own row); "" goes back to the nation's name.
func rename(player_name: String) -> void:
	if is_host():
		_set_name(1, player_name)
	elif is_online():
		_ask_name.rpc_id(1, player_name)


@rpc("any_peer", "call_remote", "reliable")
func _ask_name(player_name: Variant) -> void:
	if multiplayer.is_server() and player_name is String:
		_set_name(multiplayer.get_remote_sender_id(), player_name)


func _set_name(peer_id: int, player_name: String) -> void:
	if not players.has(peer_id):
		return
	players[peer_id]["name"] = _unique_name(clean_name(player_name), peer_id)
	_send_players()


## The peer sitting at a nation, or 0.
func peer_of(nation: int) -> int:
	for peer_id in players.keys():
		if int(players[peer_id]["nation"]) == nation:
			return int(peer_id)
	return 0


## Host: shares the new-game settings with everyone in the lobby.
func send_lobby(settings: Dictionary) -> void:
	if not is_host():
		return
	lobby = settings.duplicate(true)
	lobby_changed.emit()
	_lobby.rpc(lobby)


@rpc("authority", "call_remote", "reliable")
func _lobby(settings: Variant) -> void:
	if settings is Dictionary and var_to_bytes(settings).size() <= COMMAND_MAX and lobby_fits(settings):
		lobby = settings
		lobby_changed.emit()


## The host's board as a client may show it: numbers where the board reads numbers, and the
## seats a list of nations.
static func lobby_fits(settings: Dictionary) -> bool:
	for key in ["map", "human", "level", "goal", "year"]:
		if settings.has(key) and typeof(settings[key]) != TYPE_INT:
			return false
	if int(settings.get("map", 0)) < 0 or int(settings.get("map", 0)) > 63:
		return false
	var seats: Variant = settings.get("seats", [])
	if not seats is Array:
		return false
	for seat in seats:
		if typeof(seat) != TYPE_INT or seat < 0 or seat > 3:
			return false
	return true


## Host (step 7): asks the router to forward the game's UDP port here (Godot's UPNP), so players
## outside this network can join at `outside_address`. The search blocks for up to UPNP_WAIT, so it
## runs on a thread. No router, or one that will not, leaves the address empty and the game hosted
## on this network as before; nothing is said.
func open_port(port: int) -> void:
	close_port()
	if not upnp_on or not upnp_maker.is_valid():
		return
	var upnp: Object = upnp_maker.call()
	if upnp == null:
		return
	_upnp_serial += 1
	var thread := Thread.new()
	_searches[_upnp_serial] = thread
	thread.start(_search.bind(upnp, port, _upnp_serial))


## On the thread: the router's answer, then back on the main thread (`_port_opened`). Returns
## what it opened, for a link that goes before that call comes.
func _search(upnp: Object, port: int, serial: int) -> Array:
	var address := ""
	if int(upnp.call("discover", UPNP_WAIT, 2, "InternetGatewayDevice")) == UPNP.UPNP_RESULT_SUCCESS:
		var gateway: Object = upnp.call("get_gateway")
		if gateway != null and bool(gateway.call("is_valid_gateway")) \
				and int(upnp.call("add_port_mapping", port, port, UPNP_NAME, "UDP", 0)) == UPNP.UPNP_RESULT_SUCCESS:
			address = str(upnp.call("query_external_address"))
			if not reachable_address(address):
				# Forwarded, but the router will not say where from, or is itself behind another
				# (a private or carrier's address): the mapping is no use from outside.
				address = ""
				upnp.call("delete_port_mapping", port, "UDP")
	call_deferred("_port_opened", upnp, port, serial, address)
	return [upnp, port, address]


func _port_opened(upnp: Object, port: int, serial: int, address: String) -> void:
	if not _searches.has(serial):
		# Already joined, and its mapping given back, as the game quit (_notification).
		return
	(_searches[serial] as Thread).wait_to_finish()
	_searches.erase(serial)
	if serial != _upnp_serial or not is_host():
		# The host left (or hosted again) while the router was asked: the mapping goes again.
		if address != "":
			upnp.call("delete_port_mapping", port, "UDP")
		return
	if address == "":
		return
	_upnp = upnp
	_upnp_port = port
	outside_address = address
	outside_changed.emit()


## Gives the router's port back (on leaving and on quitting); a search still running is dropped
## when it ends (`_port_opened`), and its mapping with it.
func close_port() -> void:
	_upnp_serial += 1
	if _upnp != null:
		_upnp.call("delete_port_mapping", _upnp_port, "UDP")
		_upnp = null
	if outside_address != "":
		outside_address = ""
		outside_changed.emit()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST or what == NOTIFICATION_EXIT_TREE:
		close_port()
		# A search still under way is waited for: a thread must be joined before it goes.
		for serial in _searches.keys():
			var opened: Variant = (_searches[serial] as Thread).wait_to_finish()
			if opened is Array and str(opened[2]) != "":
				(opened[0] as Object).call("delete_port_mapping", int(opened[1]), "UDP")
		_searches.clear()


## An IPv4 address the internet can reach: not a private network's (10/8, 172.16/12,
## 192.168/16), a carrier's shared one (100.64/10), the machine's own or a link's.
static func reachable_address(address: String) -> bool:
	var parts := address.split(".")
	if parts.size() != 4 or not Array(parts).all(func(part: String) -> bool: return part.is_valid_int() and int(part) >= 0 and int(part) <= 255):
		return false
	var a := int(parts[0])
	var b := int(parts[1])
	return not (a == 0 or a == 10 or a == 127 or a >= 224 or (a == 100 and b >= 64 and b < 128) \
			or (a == 169 and b == 254) or (a == 172 and b >= 16 and b < 32) or (a == 192 and b == 168))


## The addresses others on this network can join this machine at.
static func local_addresses() -> Array:
	var found: Array = []
	for address in IP.get_local_addresses():
		if address.count(".") == 3 and not address.begins_with("127.") and not address.begins_with("169.254."):
			found.append(address)
	return found


# --- Passing the world --------------------------------------------------------------------------

## The peer playing a nation: its client, the host for the host's own seats, or 0 for a seat whose
## player is away.
func owner_of(nation: int) -> int:
	var peer := peer_of(nation)
	if peer > 1:
		return peer
	return 0 if absent.has(nation) else 1


## The nations played at other machines than the host and who plays them, the ones away too: the
## seats a saved online game gives out again.
func online_seats() -> Dictionary:
	var seats := absent.duplicate()
	for peer in players.keys():
		if int(peer) > 1 and int(players[peer]["nation"]) >= 0 and not is_out(int(peer)):
			seats[int(players[peer]["nation"])] = str(players[peer]["name"])
	return seats


## Host: whose seats those are (`online_seats`), nation -> the SHA-256 of the player's id, where known.
func online_ids() -> Dictionary:
	var ids := {}
	for nation in online_seats().keys():
		var known := str(absent_ids.get(nation, "")) if absent.has(nation) else str(_ids.get(peer_of(nation), ""))
		if known != "":
			ids[nation] = known
	return ids


## Host: a saved online game goes on (step 6). Hosting already, the game counts as begun, every
## seat of another machine waits for its player by id (`ids`, `online_ids`) or name, and the turn is
## the saved world's.
func resume(bytes: PackedByteArray, seats: Dictionary, nation: int, game_password_hash := "", order: Array = [], ids: Dictionary = {}) -> void:
	if not is_host():
		return
	password_hash = game_password_hash
	seat_order = order.duplicate()
	knocked = []
	started = true
	absent = {}
	absent_ids = ids.duplicate()
	for seat in seats.keys():
		if typeof(seat) == TYPE_INT and seats[seat] is String:
			absent[seat] = str(seats[seat])
	kept = bytes
	turn_nation = nation
	shown_nation = nation
	holder = owner_of(nation)
	_send_players()


## True when the nation's player sits at this machine.
func plays_here(nation: int) -> bool:
	return not is_online() or owner_of(nation) == my_id()


## Host: the game begins; the clients leave their lobby and wait for the world. `order` is the
## world's human seats (World.seats), the turn order a hand-over is checked against.
func start_game(order: Array = []) -> void:
	if is_host():
		holder = 1
		seat_order = order.duplicate()
		knocked = []
		started = true
		_game_started.rpc()


## Host: the world everyone gets at the start, kept as the first hand-over.
func share_world(bytes: PackedByteArray) -> void:
	if is_host():
		kept = bytes
		send_world(bytes)


@rpc("authority", "call_remote", "reliable")
func _game_started() -> void:
	started = true
	game_started.emit()


## The machine holding the world hands it on for the nation's turn (SaveGame.to_bytes). On the
## host the world goes straight to the nation's player; a client gives it to the host, which sends
## it on. `seats` is the world's human seats now (World.seats): a human knocked out during the turn
## is no longer among them, and the host frees their seat (`knock_out`).
func pass_world(bytes: PackedByteArray, nation: int, seats: Array = []) -> void:
	if is_host():
		_hand_on(1, bytes, nation, seats)
	elif is_online():
		_pass.rpc_id(1, bytes, nation, seats)


@rpc("any_peer", "call_remote", "reliable")
func _pass(bytes: Variant, nation: Variant, seats: Variant) -> void:
	if not multiplayer.is_server() or not bytes is PackedByteArray or typeof(nation) != TYPE_INT or not seats is Array or (seats as Array).size() > 4:
		return
	_hand_on(multiplayer.get_remote_sender_id(), bytes, nation, seats)


## Host: a hand-over. Only the machine that holds the world may hand it on, and only to the next
## seat in the turn order still in the game (`next_seat`); the seats it names may only be fewer,
## and the ones gone are knocked out. A hand-over that breaks these is dropped whole.
func _hand_on(sender: int, bytes: PackedByteArray, nation: int, seats: Array) -> bool:
	if sender != holder or bytes.size() > WORLD_MAX or nation < 0 or nation > 3:
		return false
	if not seat_order.is_empty():
		if not seats.is_empty() and not _seats_valid(seats):
			return false
		var left := in_game().filter(func(seat: int) -> bool: return seats.is_empty() or seat in seats)
		if nation != next_seat(seat_order, left, turn_nation, func(seat: int) -> bool: return owner_of(seat) == sender):
			return false
		if not seats.is_empty():
			_seats_from(sender, seats)
	_route(bytes, nation)
	return true


## The holder: the world's human seats as they stand (World.seats). A seat no longer among them was
## knocked out (World._round_end, Seats.drop_parked or drop_active), and the host frees it
## (`knock_out`). The game sends them whenever they change, as with a single human left the world
## is never handed on again.
func report_seats(seats: Array) -> void:
	if is_host():
		_seats_from(1, seats)
	elif is_online():
		_report_seats.rpc_id(1, seats)


@rpc("any_peer", "call_remote", "reliable")
func _report_seats(seats: Variant) -> void:
	if multiplayer.is_server() and seats is Array and (seats as Array).size() <= 4:
		_seats_from(multiplayer.get_remote_sender_id(), seats)


## Host: the seats the holder says are left; only the holder says it, and only of seats in the game.
func _seats_from(sender: int, seats: Array) -> bool:
	if seat_order.is_empty():
		# No turn order was given (the link's own tests): nothing to check against.
		return true
	if sender != holder or seats.is_empty() or not _seats_valid(seats):
		return false
	for seat in in_game():
		if seat not in seats:
			knock_out(int(seat), sender)
	return true


## Seats a holder may name: of the turn order, and none knocked out already.
func _seats_valid(seats: Array) -> bool:
	for seat in seats:
		if typeof(seat) != TYPE_INT or seat not in seat_order or seat in knocked:
			return false
	return true


## Host: the seats of the turn order not knocked out.
func in_game() -> Array:
	return seat_order.filter(func(seat: Variant) -> bool: return seat not in knocked)


## The seat a hand-over from the nation `from` goes to: the first after it in `order` (the seats
## as they were) that is still `left`, passing over the seats the sender plays itself (`own`), as a
## machine with two humans plays the second without a hand-over. -1 when there is none.
static func next_seat(order: Array, left: Array, from: int, own: Callable) -> int:
	if order.is_empty():
		return -1
	var at := order.find(from)
	for step in range(1, order.size() + 1):
		var seat := int(order[posmod(at + step, order.size())])
		if seat in left and not bool(own.call(seat)):
			return seat
	return -1


## Host: a human seat is out of the game. It leaves the turn order (`knocked`) and the seats waiting
## for a player; the player stays at the table as an onlooker (`is_out`), told unless their machine
## is the one that saw it (`seen_by`). A seat of the host's own is told here.
func knock_out(nation: int, seen_by := 0) -> void:
	if not is_host() or nation in knocked:
		return
	knocked.append(nation)
	var away := absent.has(nation)
	absent.erase(nation)
	var peer := peer_of(nation)
	if peer > 0 and players.has(peer):
		players[peer]["out"] = true
		if peer != seen_by:
			if peer == 1:
				knocked_out.emit(nation)
			else:
				_out.rpc_id(peer, nation)
	elif peer == 0 and not away and seen_by != 1:
		# Another of the host's own humans (the hot seat at the host).
		knocked_out.emit(nation)
	_send_players()


## Host: why the seat of a player who is away cannot be given to the computer now, or "" when it
## can (issue #4, `give_away`). Only the host's, only a seat that waits (`absent`), and only while
## the world is in the host's hands: held here (`holder` 1), or waiting here for a player who is
## away (`holder` 0, `kept`). While another machine holds it, its next hand-over would still name
## the seat, so the host waits for that turn to end; nor while a battle is fought here or a prize
## is lent, as the world that comes back from them would bring the seat back.
func give_away_problem(nation: int) -> String:
	if not is_host() or not started or not absent.has(nation):
		return "Players cannot be changed in an online game."
	if holder > 1 or battle_host.running() or lent_to != 0:
		return "Wait until the other player's turn is over."
	return ""


## Host: the nation of a player who is away goes to the computer, by the host's in-game menu, as a
## human at the table is given away (1.3 0xe0080, Commands.LeaveSeat; issue #4, decided 2026-12-19).
## The seat no longer waits: a hello by that name is turned away (`hello_problem`) and a save does
## not give it out (`online_seats`). It leaves the turn order as a knocked-out seat does
## (`knocked`), but nobody is told a loss. `bytes` is the host's world with the nation given away.
## When the world waited here (`holder` 0) it is kept so, for the player whose turn it waits for
## and for saving; when it waited for this very nation, the host takes it, the rest of that round
## the computer's (World.leave_chair), and the computers' rounds after it are played by the host
## or, when the next human sits elsewhere, by that machine, which gets the world at once (`holder` 1; `turn_nation` stays, the hand-over's
## `from`). False, and nothing changed, when `give_away_problem` says no.
func give_away(nation: int, bytes: PackedByteArray) -> bool:
	if give_away_problem(nation) != "":
		return false
	absent.erase(nation)
	if nation in seat_order and nation not in knocked:
		knocked.append(nation)
	if holder == 0:
		kept = bytes
		if turn_nation == nation:
			holder = 1
	_send_players()
	return true


@rpc("authority", "call_remote", "reliable")
func _out(nation: Variant) -> void:
	if typeof(nation) == TYPE_INT:
		knocked_out.emit(nation)


func _route(bytes: PackedByteArray, nation: int) -> void:
	var to := owner_of(nation)
	kept = bytes
	holder = to
	turn_nation = nation
	shown_nation = nation
	turn_moved.emit(nation)
	_moved.rpc(nation)
	if to == 1:
		turn_arrived.emit(bytes)
	elif to > 1:
		_turn.rpc_id(to, bytes)
	# A seat whose player is away: the world waits here for them (_welcome_back).


@rpc("authority", "call_remote", "reliable")
func _moved(nation: int) -> void:
	turn_nation = nation
	shown_nation = nation
	turn_moved.emit(nation)


## The holder: another of its own seats is in the chair now, with no hand-over (a second human at
## that machine, or the host's own seat after a give-away, issue #37). The waiting machines show
## that nation's flag; the turn order's `turn_nation` stays the last hand-over's.
func show_turn(nation: int) -> void:
	if is_host():
		_shown_from(1, nation)
	elif is_online():
		_show_turn.rpc_id(1, nation)


@rpc("any_peer", "call_remote", "reliable")
func _show_turn(nation: Variant) -> void:
	if multiplayer.is_server() and typeof(nation) == TYPE_INT:
		_shown_from(multiplayer.get_remote_sender_id(), nation)


## Host: taken only from the holder, and only for a seat it plays itself.
func _shown_from(sender: int, nation: int) -> bool:
	if sender != holder or nation < 0 or nation > 3 or owner_of(nation) != sender or nation == shown_nation:
		return false
	shown_nation = nation
	turn_moved.emit(nation)
	_shown.rpc(nation)
	return true


@rpc("authority", "call_remote", "reliable")
func _shown(nation: Variant) -> void:
	if typeof(nation) == TYPE_INT:
		shown_nation = nation
		turn_moved.emit(nation)


@rpc("authority", "call_remote", "reliable")
func _turn(bytes: PackedByteArray) -> void:
	if bytes.size() <= WORLD_MAX:
		turn_arrived.emit(bytes)


# --- Commands and the world -------------------------------------------------------------------

## Client: sends a command (Commands.to_wire) to the host.
func send_command(wire: Dictionary) -> void:
	if is_online() and not is_host():
		_command.rpc_id(1, wire)


@rpc("any_peer", "call_remote", "reliable")
func _command(wire: Variant) -> void:
	if not multiplayer.is_server() or not wire is Dictionary or var_to_bytes(wire).size() > COMMAND_MAX:
		return
	command_arrived.emit(multiplayer.get_remote_sender_id(), wire)


## Host: tells one client its command was refused.
func refuse(peer_id: int, text: String) -> void:
	if is_host() and peer_id != 1:
		_refused.rpc_id(peer_id, text.substr(0, 400))


@rpc("authority", "call_remote", "reliable")
func _refused(text: String) -> void:
	refused.emit(text)


## Host: sends the world to every client, or to one.
func send_world(bytes: PackedByteArray, peer_id := 0) -> void:
	if not is_host():
		return
	if peer_id == 0:
		_world.rpc(bytes)
	elif peer_id != 1:
		_world.rpc_id(peer_id, bytes)


@rpc("authority", "call_remote", "reliable")
func _world(bytes: PackedByteArray) -> void:
	if bytes.size() <= WORLD_MAX:
		world_arrived.emit(bytes)


# --- Battles fought at the host (step 5) --------------------------------------------------------

## The holder: a battle with a side played at another machine goes to the host, with the world it
## is fought in (SaveGame.to_bytes) and the battle by its ids (World.battle_ids).
func battle_to_host(bytes: PackedByteArray, ids: Dictionary) -> void:
	if is_host():
		_start_battle(1, bytes, ids)
	elif is_online():
		_battle_world.rpc_id(1, bytes, ids)


@rpc("any_peer", "call_remote", "reliable")
func _battle_world(bytes: Variant, ids: Variant) -> void:
	if multiplayer.is_server() and bytes is PackedByteArray and ids is Dictionary:
		_start_battle(multiplayer.get_remote_sender_id(), bytes, ids)


## Host: only the machine whose turn it is starts a battle, and one at a time.
func _start_battle(peer_id: int, bytes: PackedByteArray, ids: Dictionary) -> void:
	if peer_id != holder or battle_host.running() or bytes.size() > WORLD_MAX or var_to_bytes(ids).size() > COMMAND_MAX:
		return
	var err := battle_host.start(bytes, ids, peer_id, owner_of)
	if err != "":
		_send_battle_over(peer_id, {"abandoned": true, "reason": err})
		return
	for watcher in battle_host.watchers:
		var data := battle_host.opening_for(int(watcher), bytes)
		if int(watcher) == 1:
			battle_opened.emit(data)
		else:
			_battle_open.rpc_id(int(watcher), data)


@rpc("authority", "call_remote", "reliable")
func _battle_open(data: Variant) -> void:
	if data is Dictionary and (data as Dictionary).get("world", null) is PackedByteArray and (data as Dictionary).get("battle", null) is Dictionary:
		battle_opened.emit(data)


## A state goes deflated, so it fits a packet: an unreliable one is lost whole when split, and the
## next state stands in for it.
@rpc("authority", "call_remote", "unreliable_ordered")
func _battle_state(packed: Variant) -> void:
	if not packed is PackedByteArray or packed.size() > STATE_MAX:
		return
	var raw: PackedByteArray = packed.decompress_dynamic(STATE_MAX * 16, FileAccess.COMPRESSION_DEFLATE)
	var state: Variant = bytes_to_var(raw) if not raw.is_empty() else null
	if state is Dictionary:
		battle_state.emit(state)


@rpc("authority", "call_remote", "reliable")
func _battle_back(bytes: Variant, data: Variant) -> void:
	if bytes is PackedByteArray and data is Dictionary and bytes.size() <= WORLD_MAX:
		battle_back.emit(bytes, data)


@rpc("authority", "call_remote", "reliable")
func _battle_over(data: Variant) -> void:
	if data is Dictionary:
		battle_over.emit(data)


func _send_battle_over(peer_id: int, data: Dictionary) -> void:
	if peer_id == 1:
		battle_over.emit(data)
	elif players.has(peer_id):
		_battle_over.rpc_id(peer_id, data)


## A watcher's order for the battle at the host (a battle command, Commands.to_wire). A refusal
## comes back as `refused`.
func battle_order(wire: Dictionary) -> void:
	if is_host():
		var refused_text := battle_host.order(1, wire)
		if refused_text != "":
			refused.emit(refused_text)
	elif is_online():
		_battle_order.rpc_id(1, wire)


@rpc("any_peer", "call_remote", "reliable")
func _battle_order(wire: Variant) -> void:
	if not multiplayer.is_server() or not wire is Dictionary or var_to_bytes(wire).size() > COMMAND_MAX:
		return
	var peer_id := multiplayer.get_remote_sender_id()
	var refused_text := battle_host.order(peer_id, wire)
	if refused_text != "":
		refuse(peer_id, refused_text)


## A watcher's pace for the battle at the host: its speed level (-1 leaves it), as either half of
## the hot seat's split screen sets the one speed (0x2b, 0x2d), and whether this machine holds it
## while a first help is read (FUN_00022c80 waits for its click). See BattleHost.pace.
func battle_pace(level: int, hold: bool) -> void:
	if is_host():
		battle_host.pace(1, level, hold)
	elif is_online():
		_battle_pace.rpc_id(1, level, hold)


@rpc("any_peer", "call_remote", "reliable")
func _battle_pace(level: Variant, hold: Variant) -> void:
	if multiplayer.is_server() and typeof(level) == TYPE_INT and typeof(hold) == TYPE_BOOL:
		battle_host.pace(multiplayer.get_remote_sender_id(), level, hold)


# --- A prize won at another machine (1.3 0xaeaa0) -------------------------------------------------

## The holder: the world goes to the machine of the nation whose player won a prize, for its
## transfer, as the hot seat lends the chair (Game._on_results_closed). False when it cannot (no
## such machine), and the holder shares the prize out itself.
func lend_prize(bytes: PackedByteArray, nation: int, prize_id: String) -> bool:
	if not is_online() or owner_of(nation) <= 0 or owner_of(nation) == my_id():
		return false
	if is_host():
		return _lend(1, bytes, nation, prize_id)
	_lend_world.rpc_id(1, bytes, nation, prize_id)
	return true


@rpc("any_peer", "call_remote", "reliable")
func _lend_world(bytes: Variant, nation: Variant, prize_id: Variant) -> void:
	if not multiplayer.is_server() or not bytes is PackedByteArray or typeof(nation) != TYPE_INT or not prize_id is String:
		return
	var sender := multiplayer.get_remote_sender_id()
	if not _lend(sender, bytes, nation, prize_id) and players.has(sender):
		_prize_back.rpc_id(sender, PackedByteArray())


## Host: only the holder lends, one prize at a time, to a machine that is there.
func _lend(sender: int, bytes: PackedByteArray, nation: int, prize_id: String) -> bool:
	var to := owner_of(nation)
	if sender != holder or lent_to != 0 or to <= 0 or to == sender or bytes.size() > WORLD_MAX or prize_id.length() > 64:
		return false
	lent_to = to
	lent_by = sender
	if to == 1:
		prize_lent.emit(bytes, prize_id)
	else:
		_prize_lend.rpc_id(to, bytes, prize_id)
	return true


@rpc("authority", "call_remote", "reliable")
func _prize_lend(bytes: Variant, prize_id: Variant) -> void:
	if bytes is PackedByteArray and prize_id is String and bytes.size() <= WORLD_MAX:
		prize_lent.emit(bytes, prize_id)


## The winner's machine: the transfer is done and the world goes back to the holder.
func return_prize(bytes: PackedByteArray) -> void:
	if is_host():
		_prize_returned(1, bytes)
	elif is_online():
		_prize_return.rpc_id(1, bytes)


@rpc("any_peer", "call_remote", "reliable")
func _prize_return(bytes: Variant) -> void:
	if multiplayer.is_server() and bytes is PackedByteArray:
		_prize_returned(multiplayer.get_remote_sender_id(), bytes)


## Host: only the machine it was lent to gives it back, to the holder that lent it. Empty bytes: the
## winner's machine went away, and the holder settles the prize itself.
func _prize_returned(sender: int, bytes: PackedByteArray) -> void:
	if sender != lent_to or lent_to == 0 or bytes.size() > WORLD_MAX:
		return
	var to := lent_by
	lent_to = 0
	lent_by = 0
	if to != holder:
		# The holder left meanwhile; its turn starts again from the hand-over when it comes back.
		return
	if to == 1:
		prize_back.emit(bytes)
	elif players.has(to):
		_prize_back.rpc_id(to, bytes)


@rpc("authority", "call_remote", "reliable")
func _prize_back(bytes: Variant) -> void:
	if bytes is PackedByteArray and bytes.size() <= WORLD_MAX:
		prize_back.emit(bytes)


## Host: the battle steps each frame; its states go to the watchers, and at its end the world goes
## back to the holder and the others are told.
func _process(delta: float) -> void:
	_heard()
	if not battle_host.running() or not is_host():
		return
	var now := battle_host.step(delta)
	if not now.is_empty():
		var packed := var_to_bytes(now).compress(FileAccess.COMPRESSION_DEFLATE)
		for watcher in battle_host.watchers:
			if int(watcher) == 1:
				battle_state.emit(now)
			elif players.has(int(watcher)):
				_battle_state.rpc_id(int(watcher), packed)
	if battle_host.finished():
		var to := battle_host.holder
		var watchers: Array = battle_host.watchers.duplicate()
		var end := battle_host.finish()
		for watcher in watchers:
			if int(watcher) == to:
				continue
			_send_battle_over(int(watcher), {"final": end[1]["final"]})
		if to == 1:
			battle_back.emit(end[0], end[1])
		elif players.has(to):
			_battle_back.rpc_id(to, end[0], end[1])


# --- The end of the game ----------------------------------------------------------------------

## The holder: the game is over. The world as it ended and the winner's nation (-1 none) go to every
## other machine, through the host, and the link closes after.
func end_game(bytes: PackedByteArray, winner: int) -> void:
	if is_host():
		_announce_end(1, bytes, winner)
	elif is_online():
		_end.rpc_id(1, bytes, winner)


@rpc("any_peer", "call_remote", "reliable")
func _end(bytes: Variant, winner: Variant) -> void:
	if multiplayer.is_server() and bytes is PackedByteArray and typeof(winner) == TYPE_INT and bytes.size() <= WORLD_MAX:
		_announce_end(multiplayer.get_remote_sender_id(), bytes, winner)


## Host: only the holder ends the game. Everyone but the holder is told, with the world. Each
## machine closes its link once it has the end, and the host once they have gone (END_WAIT at
## most): closing an ENet link drops what it has not sent yet.
func _announce_end(peer_id: int, bytes: PackedByteArray, winner: int) -> void:
	if peer_id != holder or not started:
		return
	started = false
	_ending = true
	for peer in players.keys():
		if int(peer) == peer_id:
			_close.rpc_id(peer_id)
		elif int(peer) != 1:
			_game_over.rpc_id(int(peer), bytes, winner)
	if peer_id != 1:
		game_ended.emit(bytes, winner)
	_close_when_alone()
	get_tree().create_timer(END_WAIT).timeout.connect(func() -> void:
		if _ending:
			leave())


func _close_when_alone() -> void:
	if _ending and players.keys().all(func(peer: Variant) -> bool: return int(peer) == 1):
		call_deferred("leave")


@rpc("authority", "call_remote", "reliable")
func _game_over(bytes: Variant, winner: Variant) -> void:
	if bytes is PackedByteArray and typeof(winner) == TYPE_INT and bytes.size() <= WORLD_MAX:
		started = false
		game_ended.emit(bytes, winner)
		call_deferred("leave")


## The holder: the host has the end; the link can close.
@rpc("authority", "call_remote", "reliable")
func _close() -> void:
	call_deferred("leave")

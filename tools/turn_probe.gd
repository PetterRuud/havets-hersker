extends SceneTree

## Issue #5, one point of the two-machine check done on one machine: does the deployed server's TURN
## relay carry a link? A room is opened on the live server only for its relay credentials; then two
## WebRTC connections in this process are linked with only their relay candidates passed across, so
## the one pair that can work goes through Cloudflare's TURN. Not part of the suite (it needs the
## internet and the owner's server); run by hand:
##   Godot --headless --path . -s tools/turn_probe.gd

const TIMEOUT_SEC := 30.0

var room: Node
var a := WebRTCPeerConnection.new()
var b := WebRTCPeerConnection.new()
var chan_a: WebRTCDataChannel
var chan_b: WebRTCDataChannel
var ice: Array = []
var started := 0.0
var sent := false
var kinds := {"a": {}, "b": {}}


func _initialize() -> void:
	started = Time.get_ticks_msec() / 1000.0
	room = load("res://addons/rendezvous/rendezvous.gd").new()
	room.server = NetLink.RELAY_SERVER
	room.game = NetLink.GAME
	room.version = "turn-probe"
	room.attach = false
	room.code_ready.connect(_on_code)
	room.failed.connect(func(why: String, _detail: Dictionary) -> void: _end("the server refused: %s" % why))
	root.add_child.call_deferred(room)
	room.host.call_deferred(2)


func _on_code(code: String) -> void:
	ice = room._ice
	var turn := 0
	for server: Dictionary in ice:
		for url: String in server.get("urls", []):
			if url.begins_with("turn:"):
				turn += 1
	print("room %s, %d ICE servers, %d TURN addresses this build can use" % [code, ice.size(), turn])
	if turn == 0:
		_end("the server gave no TURN address")
		return
	_wire(a, b, "a")
	_wire(b, a, "b")
	chan_a = a.create_data_channel("probe", {"negotiated": true, "id": 1})
	chan_b = b.create_data_channel("probe", {"negotiated": true, "id": 1})
	a.create_offer()


func _wire(own: WebRTCPeerConnection, other: WebRTCPeerConnection, side: String) -> void:
	own.initialize({"iceServers": ice})
	own.session_description_created.connect(func(type: String, sdp: String) -> void:
		own.set_local_description(type, sdp)
		other.set_remote_description(type, sdp))
	own.ice_candidate_created.connect(func(media: String, index: int, name: String) -> void:
		var kind := name.get_slice(" typ ", 1).get_slice(" ", 0)
		kinds[side][kind] = int(kinds[side].get(kind, 0)) + 1
		# Only the relay's candidates cross, so no direct pair can form.
		if kind == "relay":
			other.add_ice_candidate(media, index, name))


func _process(_delta: float) -> bool:
	for conn in [a, b]:
		conn.poll()
	if chan_a and chan_a.get_ready_state() == WebRTCDataChannel.STATE_OPEN and not sent:
		sent = true
		print("linked through the relay after %.1f s (candidates made: a %s, b %s)" % [_age(), kinds["a"], kinds["b"]])
		chan_a.put_packet("over the TURN relay".to_utf8_buffer())
	if chan_b and chan_b.get_available_packet_count() > 0:
		var text := chan_b.get_packet().get_string_from_utf8()
		print("received: '%s'" % text)
		_end("")
		return true
	if _age() > TIMEOUT_SEC:
		_end("no link in %d s (candidates made: a %s, b %s)" % [TIMEOUT_SEC, kinds["a"], kinds["b"]])
	return false


func _age() -> float:
	return Time.get_ticks_msec() / 1000.0 - started


func _end(problem: String) -> void:
	for conn in [a, b]:
		conn.close()
	if problem == "":
		print("turn_probe ok")
		quit(0)
	else:
		print("TURN_PROBE FAIL ", problem)
		quit(1)

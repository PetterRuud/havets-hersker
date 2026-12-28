extends SceneTree

# notes/multiplayer.md, step 7: the host asks the router to open its port (UPnP). No real router
# here: a fake in Godot's UPNP's place (NetLink.upnp_maker) answers as a router would.
# - No router, a gateway that is not one, a router that refuses the mapping, or one that gives no
#   outside address or one the internet cannot reach (it is behind another router, or a carrier's
#   NAT): the game is hosted on this network as before, nothing is said, and a mapping made
#   without a usable address is given back.
# - A router that opens it: the host's board shows the outside address beside its own, and leaving
#   gives the port back.
# - A router that answers after the host has left, or after it hosted again, has its mapping given
#   back at once.
# - Under the tests (-s) UPnP is off unless a test turns it on.

const PORT := 24760

var failed := []


class FakeGateway:
	extends RefCounted
	var valid := true

	func is_valid_gateway() -> bool:
		return valid


class FakeRouter:
	extends RefCounted
	var how := "opens"
	var mapped: Array = []
	var deleted: Array = []
	var asked := false
	var gate: Semaphore
	var _lock := Mutex.new()

	func _init(p_how: String, p_gate: Semaphore = null) -> void:
		how = p_how
		gate = p_gate

	func discover(_timeout: int, _ttl: int, _device: String) -> int:
		asked = true
		if gate != null:
			gate.wait()
		return UPNP.UPNP_RESULT_NO_DEVICES if how == "none" else UPNP.UPNP_RESULT_SUCCESS

	func get_gateway() -> Object:
		var gateway := FakeGateway.new()
		gateway.valid = how != "invalid"
		return gateway

	func add_port_mapping(port: int, _internal: int, _name: String, proto: String, _duration: int) -> int:
		if how == "refuses":
			return UPNP.UPNP_RESULT_CONFLICT_WITH_OTHER_MAPPING
		_lock.lock()
		mapped.append([port, proto])
		_lock.unlock()
		return UPNP.UPNP_RESULT_SUCCESS

	func query_external_address() -> String:
		return {"no_address": "", "behind": "192.168.1.1", "carrier": "100.72.3.4"}.get(how, "203.0.113.7")

	func delete_port_mapping(port: int, proto: String) -> int:
		_lock.lock()
		deleted.append([port, proto])
		_lock.unlock()
		return UPNP.UPNP_RESULT_SUCCESS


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
	var side := _branch("HostSide")
	var net: NetLink = side[0]
	var game: Node = side[1]
	for _i in 4:
		await process_frame
	var menu = game._start_menu
	menu.net_link = net
	menu._watch_net()
	if net.upnp_on:
		failed.append("UPnP is on under the tests")
	# The fake answers to Godot's own UPNP and UPNPDevice, by name and number of arguments (the real
	# one is not run here: it would open a port on this machine's router).
	for pair in [["UPNP", "discover", 3], ["UPNP", "get_gateway", 0], ["UPNP", "add_port_mapping", 5], ["UPNP", "query_external_address", 0], ["UPNP", "delete_port_mapping", 2], ["UPNPDevice", "is_valid_gateway", 0]]:
		var found := ClassDB.class_get_method_list(str(pair[0])).filter(func(method: Dictionary) -> bool: return str(method["name"]) == str(pair[1]))
		if found.size() != 1 or (found[0]["args"] as Array).size() != int(pair[2]):
			failed.append("%s.%s is not as the fake has it" % [pair[0], pair[1]])
	# Off: the router is not asked.
	var made: Array = []
	net.upnp_maker = func() -> Object:
		made.append(true)
		return FakeRouter.new("opens")
	if net.host("Anna", PORT) != OK:
		failed.append("could not host")
	for _i in 4:
		await process_frame
	if not made.is_empty() or net.outside_address != "":
		failed.append("the router was asked with UPnP off")
	net.leave()
	net.upnp_on = true

	# The quiet ways out: hosted on this network, no address, no word.
	for how in ["none", "invalid", "refuses", "no_address", "behind", "carrier"]:
		var router := FakeRouter.new(how)
		var said: Array = []
		var changed := [0]
		net.upnp_maker = func() -> Object: return router
		var on_changed := func() -> void: changed[0] += 1
		net.outside_changed.connect(on_changed)
		var on_refused := func(text: String) -> void: said.append(text)
		net.refused.connect(on_refused)
		if net.host("Anna", PORT) != OK:
			failed.append("%s: could not host" % how)
		if not await _wait(func() -> bool: return router.asked and net._searches.is_empty()):
			failed.append("%s: the search did not end" % how)
		if net.outside_address != "" or changed[0] != 0 or not said.is_empty() or not net.is_host():
			failed.append("%s: address '%s', %d changes, said %s" % [how, net.outside_address, changed[0], str(said)])
		var maps: bool = how in ["no_address", "behind", "carrier"]
		if maps and router.deleted != [[PORT, "UDP"]]:
			failed.append("%s: a mapping with no address was kept: %s" % [how, str(router.deleted)])
		if not maps and not router.mapped.is_empty():
			failed.append("%s: mapped %s" % [how, str(router.mapped)])
		net.leave()
		net.outside_changed.disconnect(on_changed)
		net.refused.disconnect(on_refused)
	for pair in [["203.0.113.7", true], ["8.8.8.8", true], ["172.15.0.1", true], ["172.16.0.1", false], ["10.0.0.2", false], ["100.63.0.1", true], ["100.64.0.1", false], ["169.254.1.1", false], ["127.0.0.1", false], ["", false], ["1.2.3", false], ["fe80::1", false]]:
		if NetLink.reachable_address(pair[0]) != pair[1]:
			failed.append("reachable %s" % pair[0])
	# No UPNP at all (a build without it).
	net.upnp_maker = func() -> Object: return null
	if net.host("Anna", PORT) != OK or not net._searches.is_empty() or net.outside_address != "":
		failed.append("no UPNP: not hosted as before")
	net.leave()

	# The router opens the port: the outside address on the host's board, given back on leaving.
	var router := FakeRouter.new("opens")
	net.upnp_maker = func() -> Object: return router
	menu.settings.merge({"map": 0, "year": 1540, "seed": 51}, true)
	menu._press("new")
	menu.click(menu.BOARD_AT + menu.ONLINE_AT.get_center())
	menu.online.port = PORT
	menu.online.click(menu.online.row_rect(0).get_center())
	if not net.is_host():
		failed.append("the board did not host")
	if not await _wait(func() -> bool: return net.outside_address != ""):
		failed.append("the outside address did not come")
	if router.mapped != [[PORT, "UDP"]]:
		failed.append("mapped %s" % str(router.mapped))
	if menu.online.outside_line() != GameText.ui("From outside: %s") % ("203.0.113.7:%d" % PORT):
		failed.append("the board shows '%s'" % menu.online.outside_line())
	# At the default port, which a join takes when none is named, the address alone: the longest
	# fits the note's line.
	menu.online.port = NetLink.DEFAULT_PORT
	net.outside_address = "255.255.255.255"
	var line: String = menu.online.outside_line()
	var face := GFont.numbered(0)
	if line != GameText.ui("From outside: %s") % "255.255.255.255" or face.font.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x > menu.online.NOTE.size.x:
		failed.append("the outside line does not fit: '%s'" % line)
	net.outside_address = "203.0.113.7"
	menu.online.port = PORT
	if not menu.online.host_address().ends_with(":%d" % PORT):
		failed.append("the local address went: %s" % menu.online.host_address())
	menu.online.click(menu.online.CROSS.get_center())
	if net.is_online():
		failed.append("the board's cross did not leave")
		net.leave()
	if router.deleted != [[PORT, "UDP"]] or net.outside_address != "" or menu.online.outside_line() != "":
		failed.append("leaving did not give the port back: %s" % str(router.deleted))

	# The router answers after the host has left: its mapping goes at once.
	var gate := Semaphore.new()
	var late := FakeRouter.new("opens", gate)
	net.upnp_maker = func() -> Object: return late
	net.host("Anna", PORT)
	if not await _wait(func() -> bool: return late.asked):
		failed.append("the late router was not asked")
	net.leave()
	gate.post()
	if not await _wait(func() -> bool: return net._searches.is_empty()):
		failed.append("the late search did not end")
	if late.deleted != [[PORT, "UDP"]] or net.outside_address != "" or net._upnp != null:
		failed.append("a late mapping was kept: %s, '%s'" % [str(late.deleted), net.outside_address])

	# Hosted again while the first search was under way: the first's mapping goes, the second's stays.
	var first := FakeRouter.new("opens", gate)
	var second := FakeRouter.new("opens")
	var routers := [first, second]
	net.upnp_maker = func() -> Object: return routers.pop_front()
	net.host("Anna", PORT)
	await _wait(func() -> bool: return first.asked)
	net.host("Anna", PORT)
	if not await _wait(func() -> bool: return net.outside_address != ""):
		failed.append("the second search did not open the port")
	gate.post()
	if not await _wait(func() -> bool: return net._searches.is_empty()):
		failed.append("the first search did not end")
	if first.deleted != [[PORT, "UDP"]] or not second.deleted.is_empty() or net._upnp != second:
		failed.append("hosting again: first %s, second %s" % [str(first.deleted), str(second.deleted)])
	net.leave()
	if second.deleted != [[PORT, "UDP"]]:
		failed.append("the second mapping was not given back")

	# Quitting with a search under way: it is waited for and its mapping goes.
	var last := FakeRouter.new("opens", gate)
	net.upnp_maker = func() -> Object: return last
	net.host("Anna", PORT)
	await _wait(func() -> bool: return last.asked)
	gate.post()
	net._notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
	if not net._searches.is_empty() or last.deleted != [[PORT, "UDP"]]:
		failed.append("quitting kept a mapping: %s" % str(last.deleted))
	net.leave()
	print("ONLINE UPNP " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

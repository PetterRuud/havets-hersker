extends SceneTree

# notes/multiplayer.md, "Known again": the machine's player is kept in setup.ini beside the other
# settings (OnlinePlayer), and a waiting seat is found by the player's id before their name
# (NetLink.seat_waiting), four players on four machines among them.
# It needs nothing of the original's.

var failed := []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _initialize() -> void:
	await process_frame
	_file()
	_seats()
	_hello()
	print("ONLINE PLAYER " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _file() -> void:
	var path := UserFiles.at("online_player_test.ini")
	var file := ConfigFile.new()
	file.set_value("REMAKE", "language", "no")
	file.save(path)
	var first := OnlinePlayer.new(path)
	first.remember("  Bjørn ")
	var again := OnlinePlayer.new(path)
	_check(first.id.length() == OnlinePlayer.ID_LENGTH and again.id == first.id, "the id is not kept: %s, %s" % [first.id, again.id])
	_check(again.player_name == "Bjørn", "the name is not kept: %s" % again.player_name)
	file = ConfigFile.new()
	file.load(path)
	_check(file.get_value("REMAKE", "language", "") == "no", "the other settings are gone")
	# An id that is not one is made anew.
	file.set_value("ONLINE", "id", "x")
	file.save(path)
	_check(OnlinePlayer.new(path).id.length() == OnlinePlayer.ID_LENGTH, "a broken id stays")
	DirAccess.remove_absolute(path)
	_check(OnlinePlayer.mine().id != OnlinePlayer.mine().id, "two players of a test are one")


func _seats() -> void:
	var ids := {1: "b", 2: "c", 3: "d"}
	var nameless := {1: "", 2: "", 3: ""}
	for nation in ids:
		_check(NetLink.seat_waiting(nameless, "", ids[nation], ids) == nation, "a nameless player lost nation %d" % nation)
	_check(NetLink.seat_waiting(nameless, "", "x", ids) == -1, "a nameless stranger took a known player's seat")
	_check(NetLink.seat_waiting(nameless, "", "x", {}) == 1, "a save without ids gives no nameless seat")
	var named := {1: "Bjørn", 2: "Carl", 3: "Dina"}
	_check(NetLink.seat_waiting(named, "Bjørn", "d", ids) == 3, "the id does not come before the name")
	_check(NetLink.seat_waiting(named, "carl", "x", ids) == 2, "the name does not work on another machine")
	_check(NetLink.seat_waiting(named, "Mallory", "x", ids) == -1, "a stranger got a seat")
	_check(NetLink.seat_waiting({2: "Carl"}, "Mallory", "b", ids) == -1, "a seat that does not wait was given")
	# Two copies of the game on one machine.
	_check(NetLink.seat_waiting(named, "Carl", "b", {1: "b", 2: "b"}) == 2, "one machine's second player got the first's seat")


func _hello() -> void:
	var link := NetLink.new()
	var hello: Dictionary = link._hello_of("", "hav")
	var ids := {1: NetLink.hash_of(link.me.id)}
	_check(var_to_bytes(hello).size() <= 1024, "the hello is too large")
	_check(NetLink.hello_problem(hello, NetLink.hash_of("hav"), 1, true, {1: "Bjørn"}, ids) == "", "the known player is turned away")
	_check(NetLink.hello_problem(hello, NetLink.hash_of("sea"), 1, true, {1: "Bjørn"}, ids) == "Wrong password.", "the id stands in for the password")
	_check(NetLink.hello_problem(hello, NetLink.hash_of("hav"), 1, true, {1: "Bjørn"}) != "", "an unknown nameless player is let in")
	hello["id"] = 5
	_check(NetLink.hello_problem(hello, "", 1) != "", "an id that is no text is let in")
	link.free()

extends SceneTree

## RecompLauncher's line for achievements (Achievements, LauncherLine), with this test as the launcher at the other end
## of a socket, and the list in recomplauncher.json against the deeds the game knows and the launcher's rules for it.
## It needs nothing of the original's.

const FIELDS: Array[String] = ["id", "title", "description", "points", "type", "bonus", "event", "icon"]
## The launcher's own icons that the list uses, and the colours of their tiles (RecompAchievements, docs/SPEC.md).
const ICONS: Array[String] = ["medal", "award", "crown", "trophy", "anchor", "coins", "skull", "map", "done", "star", "crosshair",
	"gift", "swords", "castle", "flag", "shield", "compass", "together"]
const TILES: Array[String] = ["gold", "orange", "red", "pink", "purple", "blue", "cyan", "green", "gray"]

var _failed: Array[String] = []
var _server := UDSServer.new()
var _peer: StreamPeerUDS
var _heard := ""


func _initialize() -> void:
	Achievements.path = UserFiles.at("achievements_test.json")
	_remove(Achievements.path)
	if OS.get_cmdline_user_args().has("launcher"):
		_meet.call_deferred()
		return
	_check_list()
	_play.call_deferred()


## With tools/fake_launcher.py at the other end, the only one there is for a pipe on Windows.
func _meet() -> void:
	Achievements.start(root)
	Achievements.earn("sink_ship")
	await _until(func() -> bool: return Achievements._here.line._waiting.is_empty())
	Achievements.earn("treasure")
	await create_timer(0.5).timeout
	_check(Achievements._here.line._up and Achievements._here.line._waiting.is_empty(), "%d lines were not said" % Achievements._here.line._waiting.size())
	_end()


func _play() -> void:
	OS.unset_environment("RL_SESSION")
	Achievements.start(root)
	Achievements.earn("mission")
	_check(Achievements._here == null and not FileAccess.file_exists(Achievements.path), "something is kept without the launcher")
	# Godot has no pipe to stand in for the launcher's on Windows (_meet).
	if OS.get_name() != "Windows":
		await _talk()
	_end()


func _end() -> void:
	_remove(Achievements.path)
	print("ACHIEVEMENTS ", "OK" if _failed.is_empty() else "FAIL\n  " + "\n  ".join(_failed))
	quit(0 if _failed.is_empty() else 1)


func _talk() -> void:
	var at := OS.get_temp_dir().path_join("hh-%d.sock" % OS.get_process_id())
	_check(_server.listen(at) == OK, "no socket at " + at)
	OS.set_environment("RL_SESSION", at)
	Achievements.start(root)
	Achievements.start(root)
	_check(root.get_children().filter(func(node: Node) -> bool: return node is Achievements).size() == 1, "started twice")
	Achievements.earn("sink_ship")
	var said := await _lines(2)
	_check(said[0].get("t") == "hello" and said[0].get("sdk") == 1 and said[0].get("version") == NewerVersion.current(), "no hello first: %s" % [said])
	_check(said[1].get("name") == "sink_ship" and said[1].get("t") == "event" and not said[1].has("earlier"), "the ship was not told: %s" % [said])
	Achievements.loaded()
	Achievements.earn("sink_ship")
	said = await _lines(2)
	_check(said[0].get("t") == "save_loaded" and said[1].get("name") == "sink_ship", "a deed done again: %s" % [said])
	_peer.put_data('{"t":"quiet"}\n'.to_utf8_buffer())

	# The launcher goes and comes back: what was done meanwhile waits, and hello is said again.
	_peer.disconnect_from_host()
	_peer = null
	await _until(func() -> bool: return not Achievements._here.line._up)
	Achievements.earn("treasure")
	said = await _lines(2)
	_check(said[0].get("t") == "hello" and said[1].get("name") == "treasure" and not said[1].has("earlier"), "after a break: %s" % [said])

	# The next time the game starts it tells what it has, as done earlier.
	Achievements._here.free()
	_check(Achievements._here == null, "still there")
	_peer = null
	Achievements.start(root)
	said = await _lines(3)
	_check(said.slice(1).map(func(one: Dictionary) -> Array: return [one.get("name"), one.get("earlier")]) == [["sink_ship", true], ["treasure", true]], "earlier deeds: %s" % [said])

	# A launcher that is gone for good holds nothing up.
	_server.stop()
	_peer.disconnect_from_host()
	Achievements._here.line._next_try = 0.0
	for _n in 5:
		await process_frame
	Achievements._here.line._next_try = 0.0
	await process_frame
	Achievements.earn("truce")
	_check("truce" in Achievements._here.earned, "not kept without a line")
	Achievements._here.free()
	_remove(at)


func _check_list() -> void:
	var file: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://recomplauncher.json"))
	var rows: Array = file["achievements"]
	_check(rows.map(func(row: Dictionary) -> String: return row["event"]) == Array(Achievements.DEEDS), "the list's names are not the game's")
	_check(rows.map(func(row: Dictionary) -> int: return int(row["id"])) == range(1, rows.size() + 1), "the list's numbers")
	for row: Dictionary in rows:
		_check(int(row["points"]) in [5, 10, 25, 50] and str(row["title"]) != "" and str(row["description"]).ends_with("."), "the row %s" % row["event"])
		# With one wrong row the launcher uses none of them.
		_check(str(row["title"]).length() <= 80 and str(row["description"]).length() <= 240, "the row %s is too long" % row["event"])
		_check(row.keys().all(func(key: String) -> bool: return key in FIELDS), "a field of the row %s" % row["event"])
		_check(row.get("type", "win") == "win" and not (row.has("type") and row.has("bonus")), "the type of %s" % row["event"])
		_check(str(row["icon"]).get_slice(":", 0) in ICONS and (not ":" in row["icon"] or str(row["icon"]).get_slice(":", 1) in TILES), "the icon of %s" % row["event"])


## The next lines the game says, however many connections they take.
func _lines(count: int) -> Array:
	var said: Array = []
	await _until(func() -> bool:
		if _peer == null and _server.is_connection_available():
			_peer = _server.take_connection()
			_heard = ""
		if _peer != null:
			_peer.poll()
			if _peer.get_status() == StreamPeerSocket.STATUS_CONNECTED and _peer.get_available_bytes() > 0:
				_heard += (_peer.get_partial_data(_peer.get_available_bytes())[1] as PackedByteArray).get_string_from_utf8()
		while _heard.contains("\n") and said.size() < count:
			said.append(JSON.parse_string(_heard.get_slice("\n", 0)))
			_heard = _heard.substr(_heard.find("\n") + 1)
		return said.size() == count)
	while said.size() < count:
		said.append({})
	return said


func _until(done: Callable) -> void:
	var end := Time.get_ticks_msec() + 12000
	while not done.call() and Time.get_ticks_msec() < end:
		await process_frame


func _remove(path: String) -> void:
	if FileAccess.file_exists(path):
		DirAccess.remove_absolute(path)


func _check(good: bool, what: String) -> void:
	if not good:
		_failed.append(what)

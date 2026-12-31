extends SceneTree

## The download of a newer version (src/game_update.gd) from a small server in here that stands in for GitHub: by
## pieces where the release has them (src/update_pieces.gd), and the whole file where it has none, where a piece or a
## list is not the right one, and where the server gives no part of a file.
## It needs nothing of the original's.

const NEW := "9.9.9"

var failed: Array[String] = []
var home := ProjectSettings.globalize_path(UserFiles.at("update_download"))
var named: String = GameUpdate.PROGRAMS[OS.get_name()]
var server := TCPServer.new()
var thread := Thread.new()
var stop := false
## What it gives by name, what it was asked for, and whether it knows Range.
var files := {}
var asked := []
var parts := true


func _hold(what: String, right: bool) -> void:
	if not right:
		failed.append(what)


func _sum(bytes: PackedByteArray) -> String:
	var sum := HashingContext.new()
	sum.start(HashingContext.HASH_SHA256)
	sum.update(bytes)
	return sum.finish().hex_encode()


func _serve() -> void:
	while not stop:
		if not server.is_connection_available():
			OS.delay_msec(2)
			continue
		var peer := server.take_connection()
		var said := ""
		var until := Time.get_ticks_msec() + 3000
		while not "\r\n\r\n" in said and Time.get_ticks_msec() < until:
			peer.poll()
			if peer.get_available_bytes() > 0:
				said += peer.get_utf8_string(peer.get_available_bytes())
			else:
				OS.delay_msec(1)
		var name := said.get_slice(" ", 1).trim_prefix("/")
		var range := ""
		for line in said.split("\r\n"):
			if line.to_lower().begins_with("range: bytes="):
				range = line.substr(13)
		asked.append(name + (" " + range if range != "" else ""))
		var body: PackedByteArray = files.get(name, PackedByteArray())
		var status := "200 OK" if files.has(name) else "404 Not Found"
		if range != "" and parts and files.has(name):
			body = body.slice(range.get_slice("-", 0).to_int(), range.get_slice("-", 1).to_int() + 1)
			status = "206 Partial Content"
		peer.put_data(("HTTP/1.1 %s\r\nContent-Length: %d\r\nConnection: close\r\n\r\n" % [status, body.size()]).to_utf8_buffer())
		peer.put_data(body)
		peer.disconnect_from_host()


## A list as tools/update_pieces.py writes it, one piece a line of each file, and its file of pieces.
func _cut(version: String, release: Dictionary, before: Array) -> Array:
	var list := {"format": 1, "version": version, "files": [], "pieces": []}
	var heap := PackedByteArray()
	var numbers := {}
	for path: String in release:
		var used := []
		for text: String in release[path]:
			if not numbers.has(text):
				numbers[text] = numbers.size()
				list["pieces"].append([_sum(text.to_utf8_buffer()), text.length(), heap.size(), text.length(), "0.0.1" if text in before else version])
				heap.append_array(text.to_utf8_buffer())
			used.append(numbers[text])
		var whole := "".join(release[path]).to_utf8_buffer()
		list["files"].append({"path": path, "size": whole.size(), "sha256": _sum(whole), "runs": true, "pieces": used})
	return [JSON.stringify(list).to_utf8_buffer(), heap]


func _put_old(release: Dictionary) -> Dictionary:
	GameUpdate.remove(home.path_join("game"))
	DirAccess.make_dir_recursive_absolute(home.path_join("game"))
	for path: String in release:
		FileAccess.open(home.path_join("game").path_join(path), FileAccess.WRITE).store_string("".join(release[path]))
	return {"folder": home.path_join("game"), "program": home.path_join("game").path_join(named)}


## One update; what the server was asked for.
func _try(what: String, file: Dictionary, before: Dictionary, after: Dictionary, look_first := false) -> Array:
	var at := _put_old(before)
	var update := GameUpdate.new()
	root.add_child(update)
	asked = []
	var over := [""]
	update.installed.connect(func() -> void: over[0] = "installed")
	update.failed.connect(func(why: String) -> void: over[0] = why)
	if look_first:
		update.look(file, at)
		if update._looking:
			await update.looked
		_hold("%s: %d bytes to download, not under %d" % [what, update.size_of(file), file["size"]], update.size_of(file) < int(file["size"]))
	update._begin(file, at)
	var until := Time.get_ticks_msec() + 20000
	while over[0] == "" and Time.get_ticks_msec() < until:
		await process_frame
	_hold("%s: it ends with \"%s\"" % [what, over[0]], over[0] == "installed")
	for path: String in after:
		_hold("%s: %s is not the new one" % [what, path], FileAccess.get_file_as_string(at["folder"].path_join(path)) == "".join(after[path]))
	_hold("%s: the downloads are left" % what, DirAccess.get_files_at(at["folder"].path_join(GameUpdate.WORK)).is_empty())
	update.free()
	return asked


func _initialize() -> void:
	await process_frame
	GameUpdate.remove(home)
	DirAccess.make_dir_recursive_absolute(home)
	var same := "the same in both ".repeat(9000)
	var before := {named: ["engine", same, "old picture"], "library.so": ["library"]}
	var after := {named: ["engine", "a new picture ".repeat(40), same], "library.so": ["library", " two"]}
	var zip := ZIPPacker.new()
	zip.open(home.path_join("new.zip"))
	for path: String in after:
		zip.start_file(path)
		zip.write_file("".join(after[path]).to_utf8_buffer())
		zip.close_file()
	zip.close()
	var whole := FileAccess.get_file_as_bytes(home.path_join("new.zip"))
	var old := _cut(NewerVersion.current(), before, [])
	# The new pieces first, as the tool lays them.
	var new := _cut(NEW, {"licenses.txt": ["a new picture ".repeat(40), " two"], named: after[named], "library.so": after["library.so"]}, before[named])
	after["licenses.txt"] = ["a new picture ".repeat(40), " two"]
	var list := "HavetsHersker-v%s" + NewerVersion.LIST % OS.get_name()
	server.listen(0, "127.0.0.1")
	var address := "http://127.0.0.1:%d/" % server.get_local_port()
	files = {"new.zip": whole, "pieces.bin": new[1], list % NEW: new[0], list % NewerVersion.current(): old[0]}
	thread.start(_serve)
	var file := {"name": "new.zip", "url": address + "new.zip", "size": 100000, "digest": "sha256:" + _sum(whole),
		"pieces": {"url": address + "pieces.bin"}, "list": {"url": address + list % NEW, "digest": "sha256:" + _sum(new[0])}}
	var swapped := after.duplicate()
	var got := await _try("by pieces", file, before, swapped, true)
	_hold("by pieces it asked for %s" % str(got), got == [list % NEW, list % NewerVersion.current(), "pieces.bin 0-%d" % ("a new picture ".length() * 40 + 3)])

	swapped.erase("licenses.txt")
	var plain := file.duplicate(true)
	plain.erase("list")
	plain.erase("pieces")
	got = await _try("without pieces", plain, before, swapped)
	_hold("without pieces it asked for %s" % str(got), got == ["new.zip"])

	var other := file.duplicate(true)
	other["list"]["digest"] = "sha256:" + "0".repeat(64)
	got = await _try("another list than GitHub's", other, before, swapped)
	_hold("another list is used: %s" % str(got), got == [list % NEW, "new.zip"])

	files.erase(list % NewerVersion.current())
	got = await _try("an older game without a list", file, before, swapped)
	_hold("without the older list it asked for %s" % str(got), got.size() == 3 and got[2] == "new.zip")
	files[list % NewerVersion.current()] = old[0]

	parts = false
	got = await _try("a server without parts", file, before, swapped)
	_hold("without parts it asked for %s" % str(got), got.size() == 4 and got[3] == "new.zip")
	parts = true

	var bad: PackedByteArray = new[1].duplicate()
	bad[7] ^= 255
	files["pieces.bin"] = bad
	got = await _try("a wrong piece", file, before, swapped)
	_hold("after a wrong piece it asked for %s" % str(got), got.size() == 4 and got[3] == "new.zip")

	# Stopped while it looks, nothing comes of it.
	var at := _put_old(before)
	var update := GameUpdate.new()
	root.add_child(update)
	var said := [0]
	update.installed.connect(func() -> void: said[0] += 1)
	update.failed.connect(func(_why: String) -> void: said[0] += 1)
	update._begin(file, at)
	update.cancel()
	for i in 60:
		await process_frame
		OS.delay_msec(5)
	_hold("a stopped update goes on", said[0] == 0 and update._download == null and not DirAccess.dir_exists_absolute(at["folder"].path_join(GameUpdate.WORK)))
	update.free()

	stop = true
	thread.wait_to_finish()
	GameUpdate.remove(home)
	print("UPDATE DOWNLOAD " + ("OK" if failed.is_empty() else "FAIL\n  " + "\n  ".join(failed)))
	quit(0 if failed.is_empty() else 1)

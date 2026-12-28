extends SceneTree

## The change of the game for a newer version (src/game_update.gd), with small files in place of a release: a
## download is unpacked only when it is the right one, the files change places or all stay, the player's own
## and other programs' are left alone, and what is left over is removed. A whole update of an exported game is
## tools/update_test.py.
## It needs nothing of the original's.

const NAMED := "Havets Hersker.exe"
const OURS := '{"repo": "second-voyage/havets-hersker", "said": "%s"}'

var failed: Array[String] = []
var home := ProjectSettings.globalize_path(UserFiles.at("game_update"))
var folder := home.path_join("game")
var work := folder.path_join(GameUpdate.WORK)
var program := folder.path_join("My game.exe")


func _hold(what: String, right: bool) -> void:
	if not right:
		failed.append(what)


func _write(path: String, text: String) -> void:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	FileAccess.open(path, FileAccess.WRITE).store_string(text)


func _read(path: String) -> String:
	return FileAccess.get_file_as_string(path) if FileAccess.file_exists(path) else ""


func _initialize() -> void:
	GameUpdate.remove(home)
	var file := home.path_join("new.zip")
	DirAccess.make_dir_recursive_absolute(home)
	var zip := ZIPPacker.new()
	zip.open(file)
	for entry: Array in [[NAMED, "new"], ["library.dll", "new library"], ["LICENSE", "new license"], ["licenses/Godot.txt", "new text"], [GameUpdate.LAUNCHER, OURS % "new"]]:
		zip.start_file(entry[0])
		zip.write_file(str(entry[1]).to_utf8_buffer())
		zip.close_file()
	zip.close()
	var digest := "sha256:" + FileAccess.get_sha256(file)
	_hold("another file than GitHub's is taken", GameUpdate.check_and_unpack(file, "sha256:" + "0".repeat(64), home.path_join("a"), NAMED) == GameUpdate.DAMAGED)
	_hold("a file GitHub has no sum of is taken", GameUpdate.check_and_unpack(file, "", home.path_join("a"), NAMED) == GameUpdate.DAMAGED)
	_hold("something is unpacked of a wrong file", not DirAccess.dir_exists_absolute(home.path_join("a")))
	_hold("a file without the game is taken", GameUpdate.check_and_unpack(file, digest, home.path_join("b"), "Other.exe") == GameUpdate.NOT_UNPACKED)
	_hold("the right file is not taken", GameUpdate.check_and_unpack(file, digest, work.path_join("new"), NAMED) == "" and _read(work.path_join("new/licenses/Godot.txt")) == "new text")

	# The program alone, renamed, in a folder with another program's LICENSE.
	_write(program, "old")
	_write(folder.path_join("LICENSE"), "another's")
	_write(folder.path_join("mine.txt"), "mine")
	_hold("the files do not change places", GameUpdate.swap(work, folder, program, NAMED) == "")
	_hold("the new game has not the old one's name", _read(program) == "new" and not FileAccess.file_exists(folder.path_join(NAMED)))
	_hold("a library that was not there is missing", _read(folder.path_join("library.dll")) == "new library")
	_hold("another program's file is taken for the game's", _read(folder.path_join("LICENSE")) == "another's" and _read(folder.path_join("mine.txt")) == "mine")
	_hold("the files not needed to play are spread out", not FileAccess.file_exists(folder.path_join(GameUpdate.LAUNCHER)) and not DirAccess.dir_exists_absolute(folder.path_join("licenses")))
	_hold("the old game is not kept until the next start", _read(work.path_join("old").path_join(NAMED)) == "old")

	# The whole release in a folder of its own.
	GameUpdate.remove(work)
	GameUpdate.check_and_unpack(file, digest, work.path_join("new"), NAMED)
	_write(folder.path_join(GameUpdate.LAUNCHER), OURS % "old")
	_write(folder.path_join("licenses/Gone.txt"), "old text")
	_hold("a whole release does not change places", GameUpdate.swap(work, folder, program, NAMED) == "")
	_hold("the files beside the game are not the new ones", _read(folder.path_join(GameUpdate.LAUNCHER)) == OURS % "new" and _read(folder.path_join("LICENSE")) == "new license"
			and _read(folder.path_join("licenses/Godot.txt")) == "new text" and not FileAccess.file_exists(folder.path_join("licenses/Gone.txt")))

	# One file cannot be moved away: all goes back.
	GameUpdate.remove(work)
	_write(work.path_join("new").path_join(NAMED), "newer")
	_write(work.path_join("new/library.dll"), "newer library")
	_write(work.path_join("old/library.dll/in the way"), "x")
	_hold("a change that fails does not say so", GameUpdate.swap(work, folder, program, NAMED) == GameUpdate.NOT_MOVED)
	_hold("a change that fails leaves something changed", _read(program) == "new" and _read(folder.path_join("library.dll")) == "new library"
			and _read(work.path_join("new").path_join(NAMED)) == "newer" and _read(work.path_join("new/library.dll")) == "newer library")

	_hold("an ended update counts as under way", not GameUpdate.is_busy(work))
	_write(work.path_join("new.zip"), "the beginning")
	_hold("a download of another copy of the game is taken for left over", GameUpdate.is_busy(work))
	# What is removed ends at a link.
	if OS.get_name() != "Windows":
		DirAccess.open(work).create_link(folder.path_join("licenses"), work.path_join("link"))
		GameUpdate.remove(work)
		_hold("a link is followed", FileAccess.file_exists(folder.path_join("licenses/Godot.txt")))
	GameUpdate.remove(work)
	_hold("the work folder stays", not DirAccess.dir_exists_absolute(work))

	# From the source nothing is put in.
	var update := GameUpdate.new()
	root.add_child(update)
	var why := [""]
	update.failed.connect(func(said: String) -> void: why[0] = said)
	update.install({"name": "x.zip", "url": "https://example.invalid/x.zip", "size": 1, "digest": digest})
	_hold("the source takes an update", why[0] == GameUpdate.FROM_SOURCE and update._download == null)
	update.free()
	GameUpdate.remove(home)

	# All it can say is there in every language.
	for language: String in GameText.EDITIONS:
		var lines := GameText.interface_lines(language)
		for said: String in [GameUpdate.FROM_SOURCE, GameUpdate.NO_FILE, GameUpdate.NO_PLACE, GameUpdate.TRANSLOCATED, GameUpdate.LOCKED, GameUpdate.NO_ROOM,
				GameUpdate.NO_DOWNLOAD, GameUpdate.DAMAGED, GameUpdate.NOT_UNPACKED, GameUpdate.NOT_MOVED]:
			_hold("%s has not \"%s\"" % [language, said], lines.has(said))
	# The programs are the ones that are packed.
	var packing := FileAccess.get_file_as_string("res://tools/make_release.sh")
	for system: String in GameUpdate.PROGRAMS:
		_hold("no release has %s" % GameUpdate.PROGRAMS[system], GameUpdate.PROGRAMS[system] in packing)
	print("GAME UPDATE " + ("OK" if failed.is_empty() else "FAIL\n  " + "\n  ".join(failed)))
	quit(0 if failed.is_empty() else 1)

class_name GameUpdate
extends Node

## The remake's own: puts a newer version (NewerVersion) in the place of this one, after the updaters of Sea Legends
## and Open Fire. The release's file for this system is downloaded into a work folder beside the program, held
## against the SHA-256 GitHub keeps of it, and unpacked there. Then the program and what belongs to it are moved
## into the work folder, for a running program can be moved but not removed, the new ones take their places, and
## the new program is started. Its start removes the work folder (clean_up). If anything goes wrong before that,
## all is as it was.
## The player's own files are elsewhere (UserFiles) and are not touched.
##   --update-test=<address>   after the "--" of the command line: ask that address and not GitHub, and put in
##                             what it offers without a question (try_out; tools/update_test.py)

## The share of the download that is there, and 1 while it is checked and unpacked.
signal progress(share: float)
## Nothing has changed; `why` is one of the texts below, in English.
signal failed(why: String)
## The new version is in place: restart() starts it.
signal installed

const TEST := "--update-test="
const WORK := ".havets-hersker-update"
const PROGRAMS := {"macOS": "Havets Hersker.app", "Windows": "Havets Hersker.exe", "Linux": "HavetsHersker.x86_64"}
## In a release too, and not needed to play. They are put in only where the old ones lie: a player may have the
## program alone in a folder with other programs, as on a Mac.
const LAUNCHER := "recomplauncher.json"
const BESIDE: PackedStringArray = [LAUNCHER, "LICENSE", "CREDITS.md", "licenses"]
## Seconds without a new byte before the download is given up, and before a work folder nobody writes in is left over.
const STALLED := 60.0
const LEFT_OVER := 600.0

const FROM_SOURCE := "This copy of the game runs from its source."
const NO_FILE := "The new version has no file for this system."
const NO_PLACE := "Start the game from its own folder first."
const TRANSLOCATED := "macOS runs the game from a temporary place. Move it to Applications and start it there."
const LOCKED := "The game's folder cannot be changed."
const NO_ROOM := "There is not enough room on the disk."
const NO_DOWNLOAD := "The download failed."
const DAMAGED := "The download is damaged."
const NOT_UNPACKED := "The download cannot be unpacked."
const NOT_MOVED := "The old version cannot be replaced."

var _file := {}
var _work := ""
## Where this copy was at the start of it: once the running program is moved, the system tells its new place.
var _place := {}
var _download: HTTPRequest
var _thread: Thread
var _bytes := 0
var _since := 0.0


## The folder and the program of this copy; on macOS the program is the app. {} when that is not clear.
static func place() -> Dictionary:
	var program := OS.get_executable_path().replace("\\", "/")
	if OS.get_name() == "macOS":
		program = program.get_base_dir().get_base_dir().get_base_dir()
		if program.get_extension() != "app":
			return {}
	return {"folder": program.get_base_dir(), "program": program}


## Why a release's file cannot be put in from here, or "".
static func problem(file: Dictionary) -> String:
	if not OS.has_feature("template"):
		return FROM_SOURCE
	if file.is_empty():
		return NO_FILE
	var at := place()
	if at.is_empty() or ("/%s/" % WORK) in at["program"]:
		return NO_PLACE
	if "/AppTranslocation/" in at["program"]:
		return TRANSLOCATED
	var trial: String = at["folder"].path_join(WORK + "-trial")
	var written := FileAccess.open(trial, FileAccess.WRITE)
	if written == null:
		return LOCKED
	written.close()
	DirAccess.remove_absolute(trial)
	# The file, what is unpacked from it, and some more. A system that does not say has 0.
	var room := DirAccess.open(at["folder"]).get_space_left()
	return NO_ROOM if room > 0 and room < int(file["size"]) * 5 / 2 else ""


func install(file: Dictionary) -> void:
	var why := problem(file)
	if why != "":
		failed.emit(why)
		return
	cancel()
	_file = file
	_place = place()
	_work = str(_place["folder"]).path_join(WORK)
	remove(_work)
	DirAccess.make_dir_recursive_absolute(_work.path_join("new"))
	_download = HTTPRequest.new()
	_download.use_threads = true
	_download.download_chunk_size = 1 << 20
	_download.download_file = _work.path_join(str(file["name"]).get_file())
	# There from now on, so that another copy of the game leaves the folder alone (is_busy).
	FileAccess.open(_download.download_file, FileAccess.WRITE)
	add_child(_download)
	_download.request_completed.connect(_downloaded)
	_bytes = 0
	_since = 0.0
	if _download.request(str(file["url"]), [NewerVersion.AGENT]) != OK:
		_give_up(NO_DOWNLOAD)


## Stops the download; once that is done (is_checking) it is too late, and soon over.
func cancel() -> void:
	if _download != null:
		_end_download()
		remove(_work)


func is_checking() -> bool:
	return _thread != null


func _end_download() -> void:
	_download.cancel_request()
	_download.queue_free()
	_download = null


func _process(delta: float) -> void:
	if _download != null:
		var there := _download.get_downloaded_bytes()
		_since = 0.0 if there != _bytes else _since + delta
		_bytes = there
		if _since > STALLED:
			_give_up(NO_DOWNLOAD)
			return
		# Never whole before it is checked.
		progress.emit(minf(float(there) / maxi(1, maxi(_download.get_body_size(), int(_file["size"]))), 0.99))
	elif _thread != null and not _thread.is_alive():
		var why: String = _thread.wait_to_finish()
		_thread = null
		if why != "":
			_give_up(why)
			return
		why = swap(_work, _place["folder"], _place["program"], PROGRAMS[OS.get_name()])
		if why != "":
			# The work folder stays: if a file could not be moved back, it is there.
			failed.emit(why)
			return
		DirAccess.remove_absolute(_work.path_join(str(_file["name"]).get_file()))
		installed.emit()


func _downloaded(outcome: int, code: int, _headers: PackedStringArray, _body: PackedByteArray) -> void:
	if _download == null:
		return
	var there := _download.download_file
	_end_download()
	if outcome != HTTPRequest.RESULT_SUCCESS or code != 200:
		_give_up(NO_DOWNLOAD)
		return
	progress.emit(1.0)
	_thread = Thread.new()
	_thread.start(check_and_unpack.bind(there, str(_file["digest"]), _work.path_join("new"), PROGRAMS[OS.get_name()]))


func _give_up(why: String) -> void:
	if _download != null:
		_end_download()
	remove(_work)
	failed.emit(why)


func _exit_tree() -> void:
	cancel()
	if _thread != null:
		_thread.wait_to_finish()
		_thread = null


## What is wrong with it, or "". Runs on a thread.
static func check_and_unpack(file: String, digest: String, into: String, program: String) -> String:
	if not digest.begins_with("sha256:") or FileAccess.get_sha256(file) != digest.trim_prefix("sha256:").to_lower():
		return DAMAGED
	DirAccess.make_dir_recursive_absolute(into)
	var worked := false
	if file.ends_with(".tar.gz"):
		worked = OS.execute("tar", ["-xzf", file, "-C", into]) == 0
	elif OS.get_name() == "macOS":
		# It keeps an app's links and rights, which its signature needs.
		worked = OS.execute("/usr/bin/ditto", ["-x", "-k", file, into]) == 0
	else:
		worked = _unzip(file, into)
	return "" if worked and _exists(into.path_join(program)) else NOT_UNPACKED


static func _unzip(file: String, into: String) -> bool:
	var zip := ZIPReader.new()
	if zip.open(file) != OK:
		return false
	for path in zip.get_files():
		if path.is_absolute_path() or ".." in path or ":" in path:
			return false
		if path.ends_with("/"):
			continue
		DirAccess.make_dir_recursive_absolute(into.path_join(path).get_base_dir())
		var to := FileAccess.open(into.path_join(path), FileAccess.WRITE)
		if to == null or not to.store_buffer(zip.read_file(path)):
			return false
	return true


static func _exists(path: String) -> bool:
	return FileAccess.file_exists(path) or DirAccess.dir_exists_absolute(path)


## Puts what is in `work`/new into the game's folder and what was there into `work`/old. The new program, called
## `named` in the release, gets the name the player has given the old one. If something fails, all goes back.
static func swap(work: String, folder: String, program: String, named: String) -> String:
	var fresh := DirAccess.open(work.path_join("new"))
	if fresh == null:
		return NOT_MOVED
	fresh.include_hidden = true
	var old := work.path_join("old")
	DirAccess.make_dir_recursive_absolute(old)
	var ours := _has_ours_beside(folder)
	var done: Array[Array] = []
	for name in fresh.get_files() + fresh.get_directories():
		if name in BESIDE and not ours:
			continue
		var target := program if name == named else folder.path_join(name)
		var had := _exists(target)
		if had and not _move(target, old.path_join(name)):
			_undo(done)
			return NOT_MOVED
		done.append([target, old.path_join(name) if had else "", work.path_join("new").path_join(name)])
		if not _move(done[-1][2], target):
			_undo(done)
			return NOT_MOVED
		if name == named and OS.get_name() == "Linux":
			FileAccess.set_unix_permissions(target, 0b111_101_101)
	return ""


## Whether the release's other files lie beside the program: another program's LICENSE is left alone.
static func _has_ours_beside(folder: String) -> bool:
	var path := folder.path_join(LAUNCHER)
	var said: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	return said is Dictionary and said.get("repo") == NewerVersion.REPO


## Windows may hold a file for a moment, as when something looks through it for viruses.
static func _move(from: String, to: String) -> bool:
	for turn in 20 if OS.get_name() == "Windows" else 1:
		if turn > 0:
			OS.delay_msec(100)
		if DirAccess.rename_absolute(from, to) == OK:
			return true
	return false


static func _undo(done: Array[Array]) -> void:
	done.reverse()
	for move in done:
		if not _exists(move[2]):
			_move(move[0], move[2])
		if move[1] != "":
			_move(move[1], move[0])


## Starts the new version; this one has to end then.
func restart() -> void:
	var words: PackedStringArray = ["--"]
	for arg in OS.get_cmdline_user_args():
		if arg != Start.SETUP:
			words.append(arg)
	if OS.get_name() == "macOS":
		var how: PackedStringArray = ["-n", _place["program"]]
		var data := OS.get_environment("RECOMPLAUNCHER_DATA")
		if data != "":
			how.append_array(["--env", "RECOMPLAUNCHER_DATA=" + data])
		OS.create_process("/usr/bin/open", how + PackedStringArray(["--args"]) + words)
	else:
		OS.create_process(_place["program"], words)


## Removes what the last update left, once the program before it has ended. Where Windows still holds it, a
## later start does.
static func clean_up() -> void:
	var at := place()
	if not OS.has_feature("template") or at.is_empty() or ("/%s/" % WORK) in at["program"]:
		return
	var work: String = at["folder"].path_join(WORK)
	if not is_busy(work):
		remove(work)


## Whether an update is being put in there now, by this copy of the game or another: the download still lies there.
static func is_busy(work: String) -> bool:
	for file in DirAccess.get_files_at(work) if DirAccess.dir_exists_absolute(work) else PackedStringArray():
		if Time.get_unix_time_from_system() - FileAccess.get_modified_time(work.path_join(file)) < LEFT_OVER:
			return true
	return false


## Removes a folder with all that is in it, without following a link out of it.
static func remove(path: String) -> void:
	var folder := DirAccess.open(path) if path != "" and DirAccess.dir_exists_absolute(path) else null
	if folder == null:
		return
	folder.include_hidden = true
	for name in folder.get_files():
		folder.remove(name)
	for name in folder.get_directories():
		if folder.is_link(name):
			folder.remove(name)
		else:
			remove(path.path_join(name))
	DirAccess.remove_absolute(path)


## The address of --update-test, or "".
static func test_address() -> String:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with(TEST):
			return arg.trim_prefix(TEST)
	return ""


## Puts in what a test's address offers and starts it; with nothing newer there, the game goes on.
static func try_out(address: String, tree: SceneTree) -> void:
	var asked := NewerVersion.new()
	asked.address = address
	tree.root.add_child.call_deferred(asked)
	var release: Dictionary = await asked.answered
	if release.is_empty():
		return
	var update := GameUpdate.new()
	tree.root.add_child(update)
	update.installed.connect(func() -> void:
		update.restart()
		tree.quit())
	update.failed.connect(func(why: String) -> void:
		printerr("The update failed: ", why)
		tree.quit(1))
	update.install(release["file"])
	# Either way the program ends.
	await tree.create_timer(3600.0).timeout

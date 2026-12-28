extends SceneTree

## The player's copy found and read (OriginalCopy, OriginalDisc) on made-up ones: a folder pointed at from
## any level, an image as an .iso and as a .bin with its .cue, the installed game with the image in it, and
## what will not do. Then what the setup step says of those (OriginalPrepare). It needs nothing of the original's.

const DATA := 2048
## Bytes of a .bin's sector before and after its data.
const HEAD := 16
const TAIL := 288

## The shared files, and the Norwegian edition's own over them; the Swedish on the same disc, and a folder
## that is no edition.
const SHARED := {"PICTURES/PALETTE.PAL": "palette", "PICTURES/GFONT.FNT": "font", "DATA/WORLD01.MAP": "map",
	"ANIM/GANIM.ALB": "wheel", "TEXT/MAIN.TXT": "deutsch", "SOUND/BATTLE/SHOT.WAV": "shot"}
const OWN := {"NOR/TEXT/MAIN.TXT": "norsk"}
const SWEDISH := {"SVE/TEXT/MAIN.TXT": "svenska", "SVE/SOUND/BATTLE/SHOT.WAV": "skott", "SVE/PICTURES/GFONT.FNT": "font", "FIN/README.TXT": "nothing"}

var _failed: Array[String] = []
var _root := ProjectSettings.globalize_path(UserFiles.root).path_join("original_copy")


func _initialize() -> void:
	_clear(_root)
	var whole := SHARED.merged(OWN)
	# More than a sector, so a file's end and its sectors' joints are read too.
	whole["MUSIC/SONG.WAV"] = "la".repeat(3000)

	var disc := _root.path_join("disc")
	_write_folder(disc.path_join("Hdmeere"), whole, true)
	for from: String in [disc, disc.path_join("Hdmeere")]:
		_check_copy(from, whole)

	var image := _image(whole)
	var installed := _root.path_join("installed")
	_write_folder(installed, {"DATA/GAME.DAT": "game", "HDM.EXE": "game"}, false)
	_write(installed.path_join("target.iso"), image)
	for from: String in [installed.path_join("target.iso"), installed, installed.path_join("HDM.EXE"), _root.path_join("installed/")]:
		_check_copy(from, whole)

	var raw := _root.path_join("raw")
	_write(raw.path_join("Disc.BIN"), _with_heads(image))
	_write(raw.path_join("game.cue"), "FILE \"disc.bin\" BINARY\r\n  TRACK 01 MODE1/2352\r\n    INDEX 01 00:00:00\r\n".to_ascii_buffer())
	for from: String in [raw.path_join("game.cue"), raw.path_join("Disc.BIN"), raw]:
		_check_copy(from, whole)

	_write(_root.path_join("nordic.iso"), _image(whole.merged(SWEDISH)))
	_check_copy(_root.path_join("nordic.iso"), whole)
	_check(OriginalCopy.open(disc).languages().is_empty(), "the Norwegian disc has %s too" % [OriginalCopy.open(disc).languages()])
	var nordic := OriginalCopy.open(_root.path_join("nordic.iso"))
	_check(nordic.languages() == (["sv"] as Array[String]), "the Nordic disc has %s" % [nordic.languages()])
	var swedish := nordic.in_language("sv")
	_check(swedish.read("TEXT/MAIN.TXT").get_string_from_ascii() == "svenska" and swedish.read("SOUND/BATTLE/SHOT.WAV").get_string_from_ascii() == "skott"
			and swedish.read("ANIM/GANIM.ALB").get_string_from_ascii() == "wheel", "the Swedish files are not over the shared ones")
	_check(not swedish.is_same("TEXT/MAIN.TXT", nordic) and swedish.is_same("ANIM/GANIM.ALB", nordic) and swedish.is_same("PICTURES/GFONT.FNT", nordic),
			"which files are the same in both")

	var other := _root.path_join("other")
	_write_folder(other, {"README.TXT": "another game"}, false)
	_check_refused(other, OriginalCopy.NONE, "other")
	_check_refused(_root.path_join("nowhere"), OriginalCopy.NONE, "nowhere")
	var german := _root.path_join("german")
	_write_folder(german.path_join("HDMEERE"), SHARED, false)
	_check_refused(german, OriginalCopy.NOT_NORDIC, "german")
	_write(_root.path_join("images/german.iso"), _image(SHARED))
	_check_refused(_root.path_join("images"), OriginalCopy.NOT_NORDIC, "images")
	_write(_root.path_join("bad/short.iso"), image.slice(0, image.size() - DATA))
	_check_refused(_root.path_join("bad/short.iso"), OriginalCopy.CUT_SHORT, "short.iso")
	_write(_root.path_join("bad/text.iso"), "not a disc".to_ascii_buffer())
	_check_refused(_root.path_join("bad/text.iso"), OriginalCopy.NO_IMAGE, "text.iso")

	_check_prepare("", 1, [OriginalPrepare.ASK])
	_check_prepare(german, 1, ["progress 0.00 " + OriginalPrepare.TEXT, "wrong-input game german is not one of the Nordic editions: it has no folder NOR."])
	# The made-up disc has only the files that tell it is the game's.
	_check_prepare(disc, 1, ["progress 0.00 " + OriginalPrepare.TEXT, "wrong-input game The copy lacks TEXT/DESCRIBE.TXT."])

	_clear(_root)
	print("ORIGINAL COPY ", "OK" if _failed.is_empty() else "FAIL %d\n  %s" % [_failed.size(), "\n  ".join(_failed)])
	quit(0 if _failed.is_empty() else 1)


func _check(good: bool, what: String) -> void:
	if not good:
		_failed.append(what)


func _check_copy(from: String, whole: Dictionary) -> void:
	var copy := OriginalCopy.open(from)
	_check(copy.problem == "" and copy.source == from, "%s: %s" % [from, copy.problem])
	_check(copy.read("TEXT/MAIN.TXT").get_string_from_ascii() == "norsk", from + ": the Norwegian text is not over the shared one")
	_check(copy.read("SOUND/BATTLE/SHOT.WAV").get_string_from_ascii() == "shot", from + ": no file two folders down")
	_check(copy.read("MUSIC/SONG.WAV").get_string_from_ascii() == whole["MUSIC/SONG.WAV"], from + ": the song is another")
	_check(copy.names("PICTURES") == PackedStringArray(["GFONT.FNT", "PALETTE.PAL"]), "%s: the pictures are %s" % [from, copy.names("PICTURES")])
	_check(not copy.has("HDM.EXE") and copy.read("HDM.EXE").is_empty(), from + ": a file that is not the disc's")


func _check_refused(from: String, problem: String, about: String) -> void:
	var copy := OriginalCopy.open(from)
	_check(copy.problem == problem and copy.about == about, "%s is refused with %s (%s)" % [from, copy.problem, copy.about])


func _check_prepare(source: String, code: int, meant: Array) -> void:
	# A pack of the player's own would answer for a missing copy.
	if source == "" and not OriginalPack.about().is_empty():
		return
	var said := []
	var found := OriginalPrepare.run(source, func(line: String) -> void: said.append(line))
	_check(found == code and said == meant, "setup from \"%s\" ends with %d and says %s" % [source, found, said])


func _write_folder(root: String, files: Dictionary, odd_names: bool) -> void:
	for name: String in files:
		_write(root.path_join(name.capitalize().replace(" ", "") if odd_names else name), str(files[name]).to_ascii_buffer())


func _write(path: String, bytes: PackedByteArray) -> void:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_buffer(bytes)
	file.close()


func _clear(folder: String) -> void:
	if not DirAccess.dir_exists_absolute(folder):
		return
	for below in DirAccess.get_directories_at(folder):
		_clear(folder.path_join(below))
	for file in DirAccess.get_files_at(folder):
		DirAccess.remove_absolute(folder.path_join(file))
	DirAccess.remove_absolute(folder)


## An ISO 9660 image of a disc with the files in HDMEERE, a folder a sector.
func _image(files: Dictionary) -> PackedByteArray:
	var folders := {"": []}
	for name: String in files:
		var path := "HDMEERE/" + name
		folders.get_or_add(path.get_base_dir(), []).append(path)
		while path.get_base_dir() != "":
			path = path.get_base_dir()
			var above: Array = folders.get_or_add(path.get_base_dir(), [])
			folders.get_or_add(path, [])
			if path not in above:
				above.append(path)
	var at := {}
	var next := OriginalDisc.ABOUT + 2
	for folder: String in folders:
		at[folder] = Vector2i(next, DATA)
		next += 1
	for name: String in files:
		at["HDMEERE/" + name] = Vector2i(next, str(files[name]).length())
		next += ceili(str(files[name]).length() / float(DATA))
	var image := PackedByteArray()
	image.resize(next * DATA)
	var about := PackedByteArray([1]) + "CD001".to_ascii_buffer()
	_put(image, OriginalDisc.ABOUT * DATA, about)
	_put(image, OriginalDisc.ABOUT * DATA + 156, _record(PackedByteArray([0]), at[""], true))
	for folder: String in folders:
		var records := _record(PackedByteArray([0]), at[folder], true) + _record(PackedByteArray([1]), at[folder.get_base_dir()], true)
		for path: String in folders[folder]:
			records += _record((path.get_file() if path in folders else path.get_file() + ";1").to_ascii_buffer(), at[path], path in folders)
		_put(image, at[folder].x * DATA, records)
	for name: String in files:
		_put(image, at["HDMEERE/" + name].x * DATA, str(files[name]).to_ascii_buffer())
	return image


func _record(name: PackedByteArray, place: Vector2i, is_folder: bool) -> PackedByteArray:
	var record := PackedByteArray()
	record.resize(33)
	record.encode_u32(2, place.x)
	record.encode_u32(10, place.y)
	record[25] = OriginalDisc.FOLDER if is_folder else 0
	record[32] = name.size()
	record += name
	record.resize(record.size() + (record.size() & 1))
	record[0] = record.size()
	return record


func _put(image: PackedByteArray, at: int, bytes: PackedByteArray) -> void:
	for index in bytes.size():
		image[at + index] = bytes[index]


## The image as a .bin has it, each sector with a head and a check around it.
func _with_heads(image: PackedByteArray) -> PackedByteArray:
	var raw := PackedByteArray()
	var head := PackedByteArray()
	head.resize(HEAD)
	head.fill(0xff)
	var tail := PackedByteArray()
	tail.resize(TAIL)
	tail.fill(0xee)
	for at in range(0, image.size(), DATA):
		raw += head + image.slice(at, at + DATA) + tail
	return raw

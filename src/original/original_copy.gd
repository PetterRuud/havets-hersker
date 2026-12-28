class_name OriginalCopy
extends RefCounted

## The player's own copy of the original, read only: 1.3's disc, whose shared files lie in HDMEERE and
## those of each language that replace them in a folder of its own (GameText.EDITIONS), as SETUP.INI's
## Language = NO has the game do (tools/merge_norwegian.py). The Norwegian one is what the game is made
## of, and has to be there; in_language() gives the copy as another has it. It is the disc itself, a folder
## with its files, or an image of it (OriginalDisc). A file is asked for as "PICTURES/DBACK1.PIC", in
## capitals, whatever the case of the copy's own names. Reading is safe from several threads at once.

## Folders below the one a player points at that may be the disc's.
const PLACES := ["", "HDMEERE", "CD/HDMEERE", "CD"]
const FOLDERS := ["ANIM", "DATA", "MUSIC", "NOR", "SVE", "DAN", "FIN", "ONLINE", "PICTURES", "SOUND", "SPEECH", "TEXT"]
## What tells the disc from another folder.
const MARKS := ["PICTURES/PALETTE.PAL", "PICTURES/GFONT.FNT", "DATA/WORLD01.MAP", "ANIM/GANIM.ALB"]
## What makes a language's folder more than a name.
const EDITION_MARK := "TEXT/MAIN.TXT"

const NONE := "There is no Havets Hersker in %s."
const NOT_NORDIC := "%s is not one of the Nordic editions: it has no folder NOR."
const NO_IMAGE := "%s is not a disc image the game can read."
const CUT_SHORT := "The disc image %s is cut short."

## Why the copy cannot be used, as a line of the interface with a %s for `about`, or "".
var problem := ""
## What the player pointed at, by its last name.
var about := ""
## The whole path of it, to find it again.
var source := ""
## "PICTURES/DBACK1.PIC" -> the file on the player's machine, or its name in the image.
var _files := {}
## The same without any language's own, and each language's own.
var _shared := {}
var _editions := {}
var _disc: OriginalDisc


## The copy at a path: the disc or a folder with its files, the folders above those, the installed game
## with the disc's image in it, the image, or any file that lies beside them.
static func open(path: String) -> OriginalCopy:
	var copy := OriginalCopy.new()
	var folder := path
	if FileAccess.file_exists(path):
		if _is_image(path):
			copy._open_image(path)
			return copy._from(path)
		folder = path.get_base_dir()
	if copy._open_folder(folder):
		return copy._from(path)
	copy.problem = NONE
	for image in _images(folder):
		var inside := OriginalCopy.new()
		inside._open_image(image)
		if inside.problem == "":
			return inside._from(path)
		# An image of the game that will not do says more than that there is none.
		if inside.problem in [NOT_NORDIC, CUT_SHORT]:
			copy.problem = inside.problem
	return copy._from(path)


## Where the pack now loaded was made from, if that is still there, or "".
static func known() -> String:
	var path := str(OriginalPack.about().get("source", ""))
	return path if FileAccess.file_exists(path) or DirAccess.dir_exists_absolute(path) else ""


## The languages the copy has besides the Norwegian it is read in.
func languages() -> Array[String]:
	return GameText.LANGUAGES.filter(func(of: String) -> bool: return _editions.has(of) and of != GameText.LOCALE)


## The same copy as another of its languages has it.
func in_language(of: String) -> OriginalCopy:
	var copy := OriginalCopy.new()
	copy.problem = problem
	copy.about = about
	copy.source = source
	copy._disc = _disc
	copy._files = _shared.merged(_editions[of], true)
	return copy


## Whether a file is the same in this copy as in the other: each language's folder has some that are.
func is_same(name: String, other: OriginalCopy) -> bool:
	return _files.get(name) == other._files.get(name) or read(name) == other.read(name)


func has(name: String) -> bool:
	return _files.has(name)


## A file's bytes; none for one the copy does not have.
func read(name: String) -> PackedByteArray:
	if not _files.has(name):
		return PackedByteArray()
	return _disc.read(_files[name]) if _disc != null else FileAccess.get_file_as_bytes(_files[name])


## The names of a folder's files ("ANIM"), sorted, not those of the folders in it.
func names(folder: String) -> PackedStringArray:
	var found := PackedStringArray()
	for name: String in _files:
		if name.get_base_dir() == folder:
			found.append(name.get_file())
	found.sort()
	return found


func _from(path: String) -> OriginalCopy:
	source = path
	about = path.rstrip("/\\").get_file()
	if about == "":
		about = path
	return self


## Whether the folder, or one below it, is the game's, of whichever edition.
func _open_folder(path: String) -> bool:
	for place: String in PLACES:
		var root := _below(path, place)
		_files.clear()
		if root != "":
			_list(root, "")
		if _is_game():
			_lay_edition()
			return true
	_files.clear()
	return false


## A folder below another by its name in capitals, or "" when there is none.
static func _below(folder: String, place: String) -> String:
	if not DirAccess.dir_exists_absolute(folder):
		return ""
	for step in place.split("/", false):
		var found := Array(DirAccess.get_directories_at(folder)).filter(func(name: String) -> bool: return name.to_upper() == step)
		if found.is_empty():
			return ""
		folder = folder.path_join(found[0])
	return folder


func _open_image(path: String) -> void:
	_disc = OriginalDisc.open(path)
	if _disc == null:
		problem = NO_IMAGE
		return
	for place: String in PLACES:
		_files.clear()
		for name: String in _disc.files:
			if place == "" or name.begins_with(place + "/"):
				_files[name.trim_prefix(place + "/")] = name
		if _is_game():
			_lay_edition()
			if problem == "" and not _disc.whole:
				problem = CUT_SHORT
			return
	_files.clear()
	problem = NONE


func _is_game() -> bool:
	return MARKS.all(func(mark: String) -> bool: return has(mark))


static func _is_image(path: String) -> bool:
	return path.get_extension().to_lower() in OriginalDisc.ENDINGS


## The disc images in a folder and in those right below it.
static func _images(folder: String) -> PackedStringArray:
	var found := PackedStringArray()
	if not DirAccess.dir_exists_absolute(folder):
		return found
	var folders := [folder]
	for below in DirAccess.get_directories_at(folder):
		folders.append(folder.path_join(below))
	for place: String in folders:
		for file in DirAccess.get_files_at(place):
			if _is_image(file):
				found.append(place.path_join(file))
	return found


func _list(root: String, folder: String) -> void:
	var dir := DirAccess.open(root.path_join(folder))
	if dir == null:
		return
	for file in dir.get_files():
		_files[folder.path_join(file).to_upper()] = root.path_join(folder).path_join(file)
	# A folder pointed at by mistake may be a whole disk: the disc's own folders go three deep.
	if folder.count("/") < 3:
		for below in dir.get_directories():
			if folder != "" or below.to_upper() in FOLDERS:
				_list(root, folder.path_join(below))


## Lays the Norwegian edition's files over the shared ones, and puts the other languages' aside.
func _lay_edition() -> void:
	_shared = _files
	for of: String in GameText.EDITIONS:
		var folder: String = GameText.EDITIONS[of] + "/"
		var own := {}
		for name: String in _shared.keys():
			if name.begins_with(folder):
				own[name.trim_prefix(folder)] = _shared[name]
				_shared.erase(name)
		if own.has(EDITION_MARK):
			_editions[of] = own
	if not _editions.has(GameText.LOCALE):
		problem = NOT_NORDIC
		return
	_files = _shared.merged(_editions[GameText.LOCALE], true)

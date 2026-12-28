class_name OriginalDisc
extends RefCounted

## A disc image read where it lies (ISO 9660), with nothing unpacked: an .iso, or the .bin of a .cue, whose
## sectors have a head and a check around their 2048 bytes. Reading is safe from several threads at once.

const ENDINGS := ["iso", "cue", "bin", "img"]
const DATA := 2048
## The sector that tells what is on the disc.
const ABOUT := 16
## A sector's bytes and where its data starts: an .iso's, a .bin's of mode 1 and of mode 2.
const SECTORS := [[2048, 0], [2352, 16], [2352, 24]]
const FOLDER := 2
const DEEPEST := 8
## More than any disc's folder needs: a broken image must not have the game read on for ever.
const FOLDER_LIMIT := 1 << 20

## "HDMEERE/DATA/MAP.INI" -> its first sector and its bytes.
var files := {}
## Every file ends before the image does.
var whole := true
var _path := ""
var _sector := DATA
var _head := 0


## Null for a file that is not an image of a data disc.
static func open(path: String) -> OriginalDisc:
	var disc := OriginalDisc.new()
	disc._path = _image_of(path) if path.get_extension().to_lower() == "cue" else path
	var file := FileAccess.open(disc._path, FileAccess.READ)
	if file == null:
		return null
	for sector: Array in SECTORS:
		disc._sector = sector[0]
		disc._head = sector[1]
		var about := disc._take(file, ABOUT, DATA)
		if about.size() == DATA and about[0] == 1 and about.slice(1, 6).get_string_from_ascii() == "CD001":
			disc._list(file, about.decode_u32(158), about.decode_u32(166), "", 0)
			for place: Vector2i in disc.files.values():
				var last := place.x + (place.y + DATA - 1) / DATA
				disc.whole = disc.whole and last * disc._sector <= file.get_length()
			return disc
	return null


func read(name: String) -> PackedByteArray:
	var file := FileAccess.open(_path, FileAccess.READ)
	if file == null or not files.has(name):
		return PackedByteArray()
	return _take(file, files[name].x, files[name].y)


## The image a cue sheet names first, which is the data track's, beside the sheet.
static func _image_of(sheet: String) -> String:
	for line in FileAccess.get_file_as_string(sheet).split("\n"):
		line = line.strip_edges()
		if line.to_upper().begins_with("FILE "):
			var name := line.get_slice("\"", 1) if "\"" in line else line.get_slice(" ", 1)
			for beside in DirAccess.get_files_at(sheet.get_base_dir()):
				if beside.to_lower() == name.get_file().to_lower():
					return sheet.get_base_dir().path_join(beside)
	return ""


func _take(file: FileAccess, first: int, size: int) -> PackedByteArray:
	file.seek(first * _sector)
	if _sector == DATA:
		return file.get_buffer(size)
	var count := (size + DATA - 1) / DATA
	var raw := file.get_buffer(count * _sector)
	var bytes := PackedByteArray()
	for index in count:
		bytes.append_array(raw.slice(index * _sector + _head, index * _sector + _head + DATA))
	return bytes.slice(0, size)


func _list(file: FileAccess, first: int, size: int, folder: String, depth: int) -> void:
	if depth > DEEPEST or size > FOLDER_LIMIT:
		return
	var records := _take(file, first, size)
	var at := 0
	while at < records.size():
		var length := records[at]
		if length == 0:
			# A record never crosses a sector's end.
			at = (at / DATA + 1) * DATA
			continue
		if length < 34 or at + length > records.size():
			return
		var name := records.slice(at + 33, at + 33 + records[at + 32])
		var place := Vector2i(records.decode_u32(at + 2), records.decode_u32(at + 10))
		# The first two are the folder itself and the one above it.
		if name.size() > 1 or name[0] > 1:
			var path := folder.path_join(name.get_string_from_ascii().get_slice(";", 0).trim_suffix(".").to_upper())
			if records[at + 25] & FOLDER:
				_list(file, place.x, place.y, path, depth + 1)
			else:
				files[path] = place
		at += length

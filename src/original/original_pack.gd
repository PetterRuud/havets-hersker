class_name OriginalPack
extends RefCounted

## Writes the pack of what was made from the player's copy, as an export would hold it: a picture or a
## sound as the editor's importer keeps it (the .ctex Style.imported_image reads, a .sample) beside the
## .import that names it, so load() and everything else find it under its assets/ path. original_files.gd
## loads it at the start.

## Where the game keeps it (file()), in a folder of its own: what RecompLauncher looks in for something to
## make the game from again without the copy (recomplauncher.json, keeps_copy).
const FILE := "original/original.pck"
## In the pack: which import made it (OriginalImport.FORMAT), and from where.
const ABOUT := "res://original.json"
## A picture that is in assets/ whenever the decoded files are, as in a checkout that has them.
const DECODED := "res://assets/ui/phead.png.import"
## What sound() leaves when the game is ended in its midst.
const SCRAP := ".sample"
const TEXTURE_MAGIC := 0x32545347
const TEXTURE_HEAD := 56
const TEXTURE_WEBP := 2
const NO_LIMIT := 0xffffffff

var _packer: PCKPacker
var _target := ""
## The bytes put in it.
var _held := 0


static func file() -> String:
	return UserFiles.home + FILE


## What the pack now loaded says of itself; nothing when there is none.
static func about() -> Dictionary:
	if not FileAccess.file_exists(ABOUT):
		return {}
	var said: Variant = JSON.parse_string(FileAccess.get_file_as_string(ABOUT))
	return said if said is Dictionary else {}


## Whether the game has all it shows of the original: a pack of today's import, or the decoded files. A pack
## answers for itself, as an old one holds DECODED too.
static func is_ready() -> bool:
	var made := about()
	return FileAccess.file_exists(DECODED) if made.is_empty() else int(made.get("format", 0)) == OriginalImport.FORMAT


## Puts it under the paths the game asks for, unless the decoded files are there.
static func load_made() -> void:
	if not FileAccess.file_exists(DECODED) and FileAccess.file_exists(file()):
		ProjectSettings.load_resource_pack(file())


func start(target: String) -> Error:
	_target = target
	DirAccess.make_dir_recursive_absolute(target.get_base_dir())
	for file in DirAccess.get_files_at(target.get_base_dir()):
		if file.begins_with(target.get_file() + ".") and file.ends_with(SCRAP):
			DirAccess.remove_absolute(target.get_base_dir().path_join(file))
	_packer = PCKPacker.new()
	return _packer.pck_start(_target + ".part")


## A picture's bytes for add_texture(), as the importer keeps a lossless one. Safe on a worker thread.
static func texture(image: Image) -> PackedByteArray:
	if image.get_format() == Image.FORMAT_RGBA8:
		image.fix_alpha_edges()
	var webp := image.save_webp_to_buffer(false)
	var bytes := PackedByteArray()
	bytes.resize(TEXTURE_HEAD)
	bytes.encode_u32(0, TEXTURE_MAGIC)
	bytes.encode_u32(4, 1)
	bytes.encode_u32(8, image.get_width())
	bytes.encode_u32(12, image.get_height())
	bytes.encode_u32(20, NO_LIMIT)
	bytes.encode_u32(36, TEXTURE_WEBP)
	bytes.encode_u16(40, image.get_width())
	bytes.encode_u16(42, image.get_height())
	bytes.encode_u32(48, image.get_format())
	bytes.encode_u32(52, webp.size())
	return bytes + webp


## A sound's bytes for add_sound(), as the importer keeps it. Godot writes a resource only to a file, so it
## goes by way of one, `through` without its ending. Safe on a worker thread.
static func sound(stream: AudioStreamWAV, through: String) -> PackedByteArray:
	var file := through + SCRAP
	if ResourceSaver.save(stream, file) != OK:
		return PackedByteArray()
	var bytes := FileAccess.get_file_as_bytes(file)
	DirAccess.remove_absolute(file)
	return bytes


func add_texture(path: String, bytes: PackedByteArray) -> void:
	_add_imported(path, bytes, "ctex", "texture", "CompressedTexture2D")


func add_sound(path: String, bytes: PackedByteArray) -> void:
	_add_imported(path, bytes, "sample", "wav", "AudioStreamWAV")


func _add_imported(path: String, bytes: PackedByteArray, ending: String, importer: String, type: String) -> void:
	var file := "res://.godot/imported/%s-%s.%s" % [path.get_file(), path.md5_text(), ending]
	add_bytes(file, bytes)
	add_text(path + ".import", "[remap]\n\nimporter=\"%s\"\ntype=\"%s\"\npath=\"%s\"\n" % [importer, type, file])


func add_text(path: String, text: String) -> void:
	add_bytes(path, text.to_utf8_buffer())


func add_bytes(path: String, bytes: PackedByteArray) -> void:
	_held += bytes.size()
	_packer.add_file_from_buffer(path, bytes)


## Writes it out with what is to be known about it, and puts it in the old one's place.
func finish(known: Dictionary) -> Error:
	add_text(ABOUT, JSON.stringify(known))
	var error := _packer.flush()
	_packer = null
	# The packer does not tell when the disk is full.
	if error == OK and FileAccess.get_size(_target + ".part") < _held:
		error = ERR_FILE_CANT_WRITE
	if error == OK:
		error = DirAccess.rename_absolute(_target + ".part", _target)
	if error != OK:
		drop()
	return error


func drop() -> void:
	_packer = null
	DirAccess.remove_absolute(_target + ".part")

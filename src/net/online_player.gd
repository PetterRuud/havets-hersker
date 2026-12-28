class_name OnlinePlayer
extends RefCounted

## Who this machine's player is in online games (notes/multiplayer.md, "Known again"): an id made
## once, at random, by which a host knows the player whose seat waits, and the name last played
## under. Kept in user://setup.ini, section ONLINE, beside the machine's other settings. The id is
## told only to the host, and a save keeps only its SHA-256, so neither a save nor another player can
## be used to take the seat.

const ID_LENGTH := 32

var id := ""
var player_name := ""
## The file it is kept in, or "" for one that is not kept.
var path := ""


## This machine's player. Under a script (the tests) each is a new one and no file is touched, so two
## games in one process are two players.
static func mine() -> OnlinePlayer:
	return OnlinePlayer.new("" if OS.get_cmdline_args().has("-s") else UserFiles.at("setup.ini"))


func _init(file_path := "") -> void:
	path = file_path
	var file := ConfigFile.new()
	if path != "" and file.load(path) == OK:
		id = str(file.get_value("ONLINE", "id", ""))
		player_name = NetLink.clean_name(str(file.get_value("ONLINE", "name", "")))
	if id.length() != ID_LENGTH or not id.is_valid_hex_number():
		id = Crypto.new().generate_random_bytes(ID_LENGTH / 2).hex_encode()
		_save()


## Keeps the name for the next game.
func remember(text: String) -> void:
	var cleaned := NetLink.clean_name(text)
	if cleaned != player_name:
		player_name = cleaned
		_save()


func _save() -> void:
	if path == "":
		return
	var file := ConfigFile.new()
	# A file that is there but cannot be read is left alone, with the other settings in it.
	if FileAccess.file_exists(path) and file.load(path) != OK:
		return
	file.set_value("ONLINE", "id", id)
	file.set_value("ONLINE", "name", player_name)
	file.save(path)

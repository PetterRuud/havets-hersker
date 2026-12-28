class_name HallOfFame
extends RefCounted

## The Siegerliste, data\hiscore.dat: the winners of finished games, best score first. The
## file keeps the original's 49-byte record (FUN_00050300, FUN_00050450). See notes/ghidra/menus-sound.md
## "The hall of fame".

const RECORD := 0x31
const NAME_BYTES := 15
const MAX_READ := 100
const ROWS := 5
## FUN_00051b90: the first row of the board stops at 0x5e, so rows past 98 stay out of sight.
const TOP_MAX := 0x5e

static var path := UserFiles.at("hiscore.dat")


## FUN_00050590: the winner's record. The score is the banked score with one more month's
## step, plus the mission points.
static func entry(world: World, owner: String) -> Dictionary:
	var human := owner == "player"
	var nation: Dictionary = {} if human else world.nations.get(owner, {})
	var bank := world.score_bank if human else int(nation.get("score_bank", 0))
	var step := world.score_step(owner, world.price_word)
	var banked := clampi(bank + step, 1, 9999999)
	var points: int = world.missions.points if human else 0
	var goal_value := 0
	if world.goal == Balance.GOAL_PORTS:
		goal_value = world.goal_ports
	elif world.goal == Balance.GOAL_WEALTH:
		goal_value = world.goal_wealth
	var index := Balance.nation_index(owner)
	return {
		"name": (world.captain if human else str(Balance.nation_names[index])).left(NAME_BYTES - 1),
		"nation": index, "months": world.price_word, "start_year": world.year - world.price_word / 12,
		"score": banked + points, "banked": banked, "points": points, "goal": world.goal, "goal_value": goal_value,
		"level": world.difficulty, "map": world.map_number, "game": world.game_id,
		"rank": world.rank_index if human else int(nation.get("rank_index", 0)),
	}


## A record's name as the board shows it. The file keeps the name as it was written (FUN_00050590:
## a computer's nation, or the human's captain), in the original's 49 bytes with no field for
## the language or for a computer. A name that is the record's nation's own on its map, in either
## language (a computer, or a captain with no name typed), shows in the language chosen; any
## other is the name a player typed and shows as written.
static func shown_name(record: Dictionary) -> String:
	var name := str(record.get("name", ""))
	var map := int(record.get("map", -1))
	if _charts.is_empty():
		var parsed = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))
		_charts = parsed.get("maps", []) if parsed is Dictionary else []
	if map < 0 or map >= _charts.size():
		return name
	return World.nation_name_again(name, _charts[map], int(record.get("nation", -1)), NAME_BYTES - 1)


static var _charts: Array = []


## Every readable record, in file order.
static func entries() -> Array:
	var list := []
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return list
	while file.get_position() + RECORD <= file.get_length():
		list.append(_read(file))
	return list


## FUN_000508a0: true when the board should follow. A game is listed once, so a game already
## here adds nothing and shows nothing. A score under 1 is not written. Otherwise the record
## goes in front of the first lower score among the first 100; below all of a full list it
## stays out.
static func add(record: Dictionary) -> bool:
	if int(record["score"]) < 1:
		return true
	var list := entries().slice(0, MAX_READ)
	for old in list:
		if int(old["game"]) == int(record["game"]):
			return false
	var at := list.size()
	for index in list.size():
		if int(list[index]["score"]) < int(record["score"]):
			at = index
			break
	if at < MAX_READ:
		list.insert(at, record)
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return false
	for item in list:
		_write(file, item)
	return true


## FUN_00050220 through FUN_00051b90: the 1-based place of a record, 0 when it is not listed.
static func place_of(list: Array, record: Dictionary) -> int:
	for index in list.size():
		if int(list[index]["game"]) == int(record["game"]) and int(list[index]["score"]) == int(record["score"]):
			return index + 1
	return 0


## 0x51cb1: the first row when the board opens. A place past 5 opens at place - 5, which
## leaves the place itself one row below the board, as the original does.
static func first_row(place: int) -> int:
	return place - ROWS if place > ROWS else 1


## FUN_000512b0: the board goes down while a record lies under its last row.
static func last_first_row(count: int) -> int:
	return clampi(count - ROWS + 1, 1, TOP_MAX)


static func _write(file: FileAccess, record: Dictionary) -> void:
	# Latin-1, as the original's German names are.
	var text := str(record["name"]).left(NAME_BYTES - 1)
	var name_bytes := PackedByteArray()
	name_bytes.resize(NAME_BYTES)
	name_bytes.fill(0)
	for index in text.length():
		name_bytes[index] = text.unicode_at(index) if text.unicode_at(index) < 256 else 63
	file.store_buffer(name_bytes)
	file.store_16(int(record["nation"]))
	file.store_16(int(record["months"]))
	file.store_16(int(record["start_year"]))
	file.store_32(int(record["score"]))
	file.store_32(int(record["banked"]))
	file.store_32(int(record["points"]))
	file.store_16(int(record["goal"]))
	file.store_32(int(record["goal_value"]))
	file.store_16(int(record["level"]))
	file.store_16(int(record["map"]))
	file.store_32(int(record["game"]))
	file.store_16(int(record["rank"]))


static func _read(file: FileAccess) -> Dictionary:
	var name_bytes := file.get_buffer(NAME_BYTES)
	var text := ""
	for code in name_bytes:
		if code == 0:
			break
		text += String.chr(code)
	var record := {"name": text}
	for field in [["nation", 2], ["months", 2], ["start_year", 2], ["score", 4], ["banked", 4], ["points", 4], ["goal", 2], ["goal_value", 4], ["level", 2], ["map", 2], ["game", 4], ["rank", 2]]:
		record[field[0]] = file.get_16() if int(field[1]) == 2 else file.get_32()
	return record

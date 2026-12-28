class_name OriginalTables
extends RefCounted

## The tables the game reads that are the original's own: the texts, the charts with their ports, the
## missions, the battle's levels. Each comes out as the JSON the screens were built on, under the same
## path, held to it by tests/original_import.gd. What the numbers mean is in the tools they were first
## read with (tools/decode_worlds.py, decode_levels.py, decode_battles.py, decode_battle_art.py,
## convert_text.py, convert_audio.py, convert_video.py) and in notes/ghidra/.

const TEXT := "res://src/data/text/no.json"
## The tables another language of the copy has for itself.
const HELP_IN := "res://src/data/help_%s.json"
const CREDITS_IN := "res://src/data/credits_%s.json"
const WORLDS := "res://src/data/worlds.json"
const TOWNS := "res://src/data/towns.json"
const MISSIONS := "res://src/data/missions.json"
const SHIP_NAMES := "res://src/data/ship_names.json"
const CREDITS := "res://src/data/credits.json"
const CHRONICLE := "res://src/data/chronicle.json"
const MUSIC := "res://src/data/music.json"
const BATTLE_SPEECH := "res://src/data/battle_speech.json"
const BATTLE_PLACES := "res://src/data/battle_places.json"
const LEVELS := "res://src/data/battle_levels.json"
const BATTLES := "res://assets/battle/levels.json"
const HELP := "res://src/data/help.json"

## Code page 850 from 128 up.
const HIGH := "ÇüéâäàåçêëèïîìÄÅÉæÆôöòûùÿÖÜø£Ø×ƒáíóúñÑªº¿®¬½¼¡«»░▒▓│┤ÁÂÀ©╣║╗╝¢¥┐└┴┬├─┼ãÃ╚╔╩╦╠═╬¤ðÐÊËÈıÍÎÏ┘┌█▄¦Ì▀ÓßÔÒõÕµþÞÚÛÙýÝ¯´\u00ad±‗¾¶§÷¸°¨·¹³²■\u00a0"
## What ends of lines and the breaks between them hold.
const SPACE := " \t\n\r\u00a0"

const TEXT_FILES := ["DESCRIBE", "FIRST", "GEFECHT", "HISTORY", "INFO", "INFOVIEW", "MAIN", "MESSAGE", "MISSION", "MOUSE",
	"NEWS", "ONLINE", "SOBJNAME", "WELTINFO", "WHDM", "XWELT1", "GGOODS", "XGOODS1", "GFLAGS", "XFLAGS1", "XFLAGS2", "MAP", "WORLD01", "WORLD11"]
## Laid out by hand: these keep their lines.
const KEEP_FILES := ["WELTINFO", "XWELT1"]
const KEEP_SECTION := "Vorgeschichte"

const MAPS := 11
const WIDTH := 640
const HEIGHT := 480
const CELL := 8
const COLUMNS := 80
const LINES := 60
const PORT_BYTES := 317
const PORT_SLOTS := 40
## A port's fields from +0x46 on lie this much nearer the start in the map's record than in the game.
const PORT_GAP := 0x33
const TREASURES := 50
## The remake's names for the nations' ship lists, by the files' own.
const FLEETS := ["eng", "fra", "esp", "por", "pir", "swe", "dan", "han"]
const NORTHERN_FLEETS := ["eng", "swe", "dan", "han", "pir"]
## MISSION.INI's lines, by the field each fills.
const MISSION_FIELDS := {"type": "TYP", "object": "OBJEKT", "points": "PUNKTE", "time": "ZEIT", "start": "STARTHAFEN", "goal": "ZIELHAFEN",
	"land": "LAND", "fleet": "FLOTTE", "reward": "LOHN", "reward_gold": "LOHNGELD", "penalty": "STRAFE", "penalty_gold": "STRAFEGELD",
	"offer_key": "MELDUNG", "offer_picture": "MELDUNGBILD", "success_key": "ERFOLG", "success_picture": "ERFOLGBILD",
	"fail_key": "FAILED", "fail_picture": "FAILEDBILD"}
const MISSION_NUMBERS := ["points", "time", "reward_gold", "penalty_gold"]
## The songs FUN_001336d0 is asked for (notes/ghidra/menus-sound.md, "Music"); 5 and 6 are 1.3's.
const SONGS := [0, 1, 2, 3, 5, 6, 8, 9, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 25, 27, 28, 29, 35]
const SONG_SLOTS := 16
const SONG_BYTES := 88200.0
const SPEAKERS := ["player1", "player2", "pirat", "england", "france", "portugal", "spain"]
const BATTLE_SOUNDS := "SOUND/BATTLE/"
const HELP_PAGES := "ONLINE"
## The marks of a help page that HelpPage reads, by their codes (1.3 0x10651c). The ends of a table's
## cells and rows (0x4a, 0x4c) are left out, as the next one ends them.
const HELP_MARKS := {0x00: "\n", 0x02: "<ul>", 0x03: "</ul>", 0x04: "<ol>", 0x05: "</ol>", 0x06: "<li>", 0x0e: "<c>", 0x0f: "</c>", 0x2e: "</a>",
	0x45: "<table>", 0x46: "</table>", 0x49: "<td>", 0x4b: "<tr>"}
## Those that something is named in, up to an 0xff: the page's colours, a link or a named place, a picture.
const HELP_BODY := 0x25
const HELP_LINK := 0x2d
const HELP_LINK_END := 0x2e
const HELP_PICTURE := 0x2f
## The names the pages' editor gave to every paragraph, which nothing leads to.
const HELP_UNNAMED := "xxz"


## The files the tables are made from that a copy does not have.
static func lacking(copy: OriginalCopy) -> PackedStringArray:
	var names: Array = TEXT_FILES.map(func(name: String) -> String: return "TEXT/%s.TXT" % name)
	names.append_array(FLEETS.map(func(fleet: String) -> String: return "TEXT/SHIP%s.TXT" % fleet.to_upper()))
	names.append_array(["TEXT/CREDITS.TXT", "DATA/MAP.INI", "DATA/XGOODS1.INI", "DATA/MBUIL.DAT", "DATA/MISSION.INI", "DATA/HISTPIC.INI", "DATA/MUSIC.INI",
		"DATA/BANIM2L.DAT", "DATA/BANIM2R.DAT", "DATA/BANIM3X.DAT", "DATA/BLEVELS.DAT", BATTLE_SOUNDS + "SPEECH.DAT", "DATA/ONLINE.INI", "DATA/ONLINE.DAT", HELP_PAGES + "/HDM000.HTT"])
	for number in range(1, MAPS + 1):
		names.append_array(["DATA/WORLD%02d.MAP" % number, "DATA/WORLD%02d.LEV" % number])
	return PackedStringArray(names.filter(func(name: String) -> bool: return not copy.has(name)))


## Every table by its path.
static func make(copy: OriginalCopy) -> Dictionary:
	var texts := _texts(copy)
	return {
		TEXT: texts,
		WORLDS: {"maps": _maps(copy)},
		TOWNS: {"scenes": _scenes(copy)},
		MISSIONS: _missions(copy),
		SHIP_NAMES: _ship_names(copy),
		CREDITS: _credits(copy),
		CHRONICLE: _chronicle(copy),
		MUSIC: {"songs": _songs(copy)},
		BATTLE_SPEECH: _speech(copy),
		BATTLE_PLACES: {"left": _places(copy, "BANIM2L"), "right": _places(copy, "BANIM2R"), "smoke": _places(copy, "BANIM3X")},
		LEVELS: _battle_cells(copy),
		BATTLES: _battles(copy),
		HELP: _help(copy),
	}


## Another language's tables, from the copy as it has it. The rest is the same in all four: the charts
## name a port by its text's key (World.apply_names).
static func in_language(copy: OriginalCopy, of: String) -> Dictionary:
	return {GameText.TABLE % of: _texts(copy), HELP_IN % of: _help(copy), CREDITS_IN % of: _credits(copy)}


static func decode(bytes: PackedByteArray) -> String:
	var text := PackedInt32Array()
	for code in bytes:
		if code != 13:
			text.append(code if code < 128 else HIGH.unicode_at(code - 128))
	return text.to_byte_array().get_string_from_utf32()


static func lines(copy: OriginalCopy, name: String) -> PackedStringArray:
	return decode(copy.read(name)).split("\n")


## [key] and the lines under it, to the next. A key named twice goes on where it was.
static func sections(copy: OriginalCopy, name: String) -> Dictionary:
	var found := {}
	var current: Variant = null
	for line in lines(copy, name):
		var bare := _strip(line)
		if bare.length() > 2 and bare.begins_with("[") and bare.ends_with("]"):
			var key := bare.substr(1, bare.length() - 2)
			if not found.has(key):
				found[key] = PackedStringArray()
			current = key
		elif current != null:
			var under: PackedStringArray = found[current]
			under.append(line.rstrip(SPACE))
			found[current] = under
	return found


## A section of "key = value" lines.
static func _values(under: PackedStringArray) -> Dictionary:
	var values := {}
	for line in under:
		var at := line.find("=")
		if at > 0:
			values[_strip(line.left(at))] = _strip(line.substr(at + 1))
	return values


static func _strip(text: String) -> String:
	return text.lstrip(SPACE).rstrip(SPACE)


## Lines as one paragraph. | marks a place a word may break, 0x11 a place a line may.
static func flow(under: PackedStringArray) -> String:
	var text := "\n".join(under).replace("|\n", "").replace("|", "")
	text = RegEx.create_from_string("\\x11[ \\t\\n\\x{a0}]*").sub(text, "", true)
	return _strip(RegEx.create_from_string("[ \\t\\n\\x{a0}]*\\n[ \\t\\n\\x{a0}]*").sub(text, " ", true))


## The first line under each key, for the files that name things.
static func _names(copy: OriginalCopy, name: String) -> Dictionary:
	var names := {}
	var found := sections(copy, name)
	for key: String in found:
		names[key] = _strip((found[key] as PackedStringArray)[0]) if not (found[key] as PackedStringArray).is_empty() else ""
	return names


## The help on F1 (1.3 0xbd500): its pages, the order they are read in and which of that order stand apart
## (ONLINE.DAT, 0xbfba0, 0xc0300), and the page of each place and widget (ONLINE.INI, 0xbf100).
static func _help(copy: OriginalCopy) -> Dictionary:
	var pages := {}
	var marks := RegEx.create_from_string("<[^>]*>|\\s")
	for name in copy.names(HELP_PAGES):
		if name.get_extension() == "HTT":
			var page := help_page(copy.read(HELP_PAGES + "/" + name))
			# Nine of the 51 have no words, and nothing leads to them.
			if marks.sub(page, "", true) != "":
				pages[name.get_basename().to_lower()] = page
	var about := sections(copy, "DATA/ONLINE.DAT")
	var order: Array = []
	for line in about.get("files", PackedStringArray()):
		if _strip(line) != "":
			order.append(_strip(line).get_basename().to_lower())
	var places := {}
	var given := sections(copy, "DATA/ONLINE.INI")
	# "hdm025.htt#ankern". One of them lacks its #.
	var form := RegEx.create_from_string("^(hdm\\w+)\\.ht[tm]#?(.*)$")
	for place: String in given:
		var found := form.search(str(_values(given[place]).get("link", "")).to_lower())
		if found != null:
			places[place] = found.get_string(1) + ("#" + found.get_string(2) if found.get_string(2) != "" else "")
	return {"pages": pages, "order": order, "apart": Array(_strip(str((about.get("lineout", ["0,0"]) as Array)[0])).split_floats(",")), "places": places}


## A page (.HTT, HTML with its marks as an 0x00 and a code) as HelpPage reads it: the words with <c>, <li>,
## <a hdm005#place>, <at place>, <img name> among them, and a line's end for a break.
static func help_page(bytes: PackedByteArray) -> String:
	var page := ""
	var linked := false
	var at := 0
	while at < bytes.size():
		var end := bytes.find(0, at)
		if end < 0:
			end = bytes.size()
		# The file's own lines mean nothing.
		page += decode(bytes.slice(at, end)).replace("\n", " ")
		if end + 1 >= bytes.size():
			break
		var code := bytes[end + 1]
		at = end + 2
		if not code in [HELP_BODY, HELP_LINK, HELP_PICTURE]:
			# The end of a named place is one of a link too.
			if code != HELP_LINK_END or linked:
				page += str(HELP_MARKS.get(code, ""))
			linked = linked and code != HELP_LINK_END
			continue
		var values := {}
		while at < bytes.size() and bytes[at] != 0xff:
			var stop := bytes.find(0, at + 1)
			values[bytes[at]] = decode(bytes.slice(at + 1, stop)).to_lower()
			at = stop + 1
		at += 1
		if code == HELP_PICTURE:
			page += "<img %s>" % str(values.get(3, "")).get_basename()
		elif code == HELP_LINK and values.has(0):
			linked = true
			page += "<a %s>" % str(values[0]).replace(".htm", "").trim_suffix("#")
		elif code == HELP_LINK and values.has(1) and not str(values[1]).begins_with(HELP_UNNAMED):
			page += "<at %s>" % values[1]
	return page.rstrip(SPACE)


static func _sorted(table: Dictionary) -> Dictionary:
	var keys := table.keys()
	keys.sort()
	var sorted := {}
	for key: Variant in keys:
		sorted[key] = table[key]
	return sorted


static func _texts(copy: OriginalCopy) -> Dictionary:
	var texts := {}
	for name: String in TEXT_FILES:
		var table := {}
		var found := sections(copy, "TEXT/%s.TXT" % name)
		for key: String in found:
			if name in KEEP_FILES or key == KEEP_SECTION:
				table[key] = "\n".join(found[key]).replace("|", "").lstrip("\n").rstrip("\n")
			else:
				table[key] = flow(found[key])
		texts[name] = _sorted(table)
	return _sorted(texts)


## MAP.INI's maps in its order, but for the first, 1.3's northern one, which goes last: the older maps
## keep their numbers.
static func _maps(copy: OriginalCopy) -> Array:
	var maps: Array = []
	var names := _names(copy, "TEXT/MAP.TXT")
	var given := sections(copy, "DATA/MAP.INI")
	for place in MAPS:
		var number := (place + 1) % MAPS + 1
		var about := _values(given.get("MAP%d" % number, PackedStringArray()))
		if not about.is_empty():
			maps.append(_map(copy, about, "MAP%d" % number, names))
	return maps


static func _map(copy: OriginalCopy, about: Dictionary, key: String, names: Dictionary) -> Dictionary:
	var file := _file_of(about["File"])
	var number := int(file)
	var id := "world%02d" % number
	var bytes := copy.read("DATA/%s.MAP" % id.to_upper())
	if bytes.is_empty():
		return {}
	var flags := _file_of(about["FlagsAlb"])
	var films: Array = []
	for film in range(1, 6):
		films.append(int(_file_of(about["FlagSmk%d" % film])))
	var nations := _sorted(_names(copy, "TEXT/%s.TXT" % flags))
	var lands := nations.keys().filter(func(land: String) -> bool: return land.ends_with(".Land"))
	var ports := _ports(bytes)
	var at := WIDTH * HEIGHT + OriginalArt.PALETTE_BYTES + 1 + PORT_SLOTS * PORT_BYTES
	var chart := {
		"id": id, "name": names[key],
		# The name's key in MAP.TXT, for the language chosen (World.apply_names).
		"name_key": key,
		"nations": lands.map(func(land: String) -> String: return nations[land]),
		"flag_set": {"XFLAGS1": "_n", "XFLAGS2": "_x"}.get(flags, ""),
		"flag_films": films,
		"chronicle": number == 1,
		"port_texts": {1: "WELTINFO", 11: "XWELT1"}.get(number, ""),
		"image": "res://assets/maps/%s.png" % id,
		"width": WIDTH, "height": HEIGHT, "cell": CELL,
		"sea": _cells(bytes, at, func(cell: int) -> int: return 48 if cell & 1 else 49),
		"currents": _cells(bytes, at + COLUMNS * LINES, func(cell: int) -> int: return 48 + cell),
		"treasures": _treasures(bytes, at + 2 * COLUMNS * LINES + 3200 + 1),
		"ports": ports,
	}
	if number == MAPS:
		chart["goods"] = _goods(copy)
		chart["ship_lists"] = NORTHERN_FLEETS
		chart["basic_year"] = int(about["BasicYear"])
		chart["time_fact"] = int(about["TimeFact"]) / 100.0
		chart["range_fact"] = int(about["RangeFact"]) / 100.0
		chart["scale"] = int(about["Scale"])
	# World01.txt and World11.txt give the names to show; the map's own stays the key to the town texts.
	if about.has("HarbnamesTxt"):
		var shown := _names(copy, "TEXT/%s.TXT" % _file_of(about["HarbnamesTxt"]))
		for port: Dictionary in ports:
			port["info_key"] = port["name"]
			port["name"] = shown.get(port["name"], port["name"])
	return chart


## "NOR\text\world11.txt" -> "WORLD11".
static func _file_of(path: String) -> String:
	return path.replace("\\", "/").get_file().get_basename().to_upper()


## A map's grid lies column by column; the game's strings go row by row.
static func _cells(bytes: PackedByteArray, at: int, letter: Callable) -> String:
	var cells := PackedByteArray()
	for y in LINES:
		for x in COLUMNS:
			cells.append(letter.call(bytes[at + x * LINES + y]))
	return cells.get_string_from_ascii()


static func _treasures(bytes: PackedByteArray, at: int) -> Array:
	var found: Array = []
	for index in TREASURES:
		var x := bytes.decode_s32(at + index * 10)
		var y := bytes.decode_s32(at + index * 10 + 4)
		if x > 0 and x < COLUMNS and y > 0 and y < LINES:
			found.append([x, y])
	return found


static func _ports(bytes: PackedByteArray) -> Array:
	var ports: Array = []
	var used := {}
	var start := WIDTH * HEIGHT + OriginalArt.PALETTE_BYTES
	for index in bytes[start]:
		var at := start + 1 + index * PORT_BYTES
		var letters := bytes.slice(at + 8, at + 20)
		var end := letters.find(0)
		var name := _strip(decode(letters.slice(0, end) if end >= 0 else letters))
		if name == "":
			continue
		var id := _slug(name)
		if used.has(id):
			id = "%s-%d" % [id, index]
		used[id] = true
		var place := Vector2i(bytes[at + 299], bytes[at + 300]) * CELL + Vector2i(CELL, CELL) / 2
		var water := _water(bytes, place)
		var goods: Array = []
		for slot: int in [23, 25, 27, 29]:
			var good := bytes[at + slot]
			if good >= 1 and good <= 15 and good not in goods:
				goods.append(good)
		var lots: Array = []
		for column in 5:
			for row in 10:
				lots.append(bytes[at + 0x3a + row * 5 + column] & 0x1f)
		var stocks: Array = []
		for slot in 12:
			stocks.append(bytes.decode_s16(at + 0x22 + slot * 2))
		ports.append({
			"id": id, "name": name, "x": place.x, "y": place.y, "water": [water.x, water.y],
			"lots": lots,
			# +0x15d and +0x166, the town's scene in MBUIL.DAT, and +0x150, a yard.
			"town": bytes[at + 0x15d - PORT_GAP] * 10 + bytes[at + 0x166 - PORT_GAP],
			"yard": bytes[at + 0x150 - PORT_GAP] != 0,
			"fort": bytes[at + 0x136 - PORT_GAP],
			"fort_gun_type": bytes[at], "fort_cannons": bytes[at + 1],
			"fort_shot": bytes.decode_u16(at + 2), "fort_garrison": bytes.decode_u16(at + 4),
			"population": bytes.decode_u32(at + 0x162 - PORT_GAP),
			"nation": bytes[at + 0x13a - PORT_GAP],
			"town_level": bytes[at + 0x139 - PORT_GAP],
			"gaps": Array(bytes.slice(at + 0x1e, at + 0x22)),
			"stocks": stocks, "goods": goods,
		})
	return ports


## "S. Domingo" -> "s-domingo".
static func _slug(name: String) -> String:
	var slug := ""
	for letter in name.to_lower():
		if letter in " .'’-":
			slug += "-" if not slug.ends_with("-") else ""
		elif letter.is_valid_int() or letter.to_upper() != letter:
			slug += letter
	return slug.lstrip("-").rstrip("-")


## The sea nearest a port, where its ships lie: the first blue pixel, ring by ring.
static func _water(bytes: PackedByteArray, place: Vector2i) -> Vector2i:
	var colors := WIDTH * HEIGHT
	for radius in 48:
		for y in range(-radius, radius + 1):
			for x in range(-radius, radius + 1):
				var at := place + Vector2i(x, y)
				if maxi(absi(x), absi(y)) != radius or at.x < 0 or at.x >= WIDTH or at.y < 0 or at.y >= HEIGHT:
					continue
				var color := colors + bytes[at.y * WIDTH + at.x] * 3
				if bytes[color + 2] > bytes[color] + 8 and bytes[color + 2] > bytes[color + 1]:
					return at
	return Vector2i(place.x, mini(HEIGHT - 1, place.y + CELL))


## The northern map's own goods.
static func _goods(copy: OriginalCopy) -> Array:
	var goods: Array = []
	var names := _names(copy, "TEXT/XGOODS1.TXT")
	var given := sections(copy, "DATA/XGOODS1.INI")
	for key: String in given:
		if key.ends_with(".Ware"):
			var good := _values(given[key])
			goods.append({"frame": int(key), "name": names.get(key, ""), "price": int(good["Price"]), "factory": int(good["Factory"]), "output": int(good["Production"]), "food": good["Food"] == "1"})
	return goods


## MBUIL.DAT: a town's lots, each its class, x, y and flags (rules.md, "the scene file").
static func _scenes(copy: OriginalCopy) -> Array:
	var scenes := {}
	var given := sections(copy, "DATA/MBUIL.DAT")
	for key: String in given:
		if not key.is_valid_int():
			continue
		var lots: Array = []
		for line in given[key]:
			var numbers := _numbers(line)
			if numbers.size() == 5:
				lots.append(numbers.slice(0, 4))
		scenes[int(key)] = lots
	return _sorted(scenes).values()


static func _numbers(line: String) -> Array:
	var numbers: Array = []
	for word in line.split(","):
		if _strip(word).is_valid_int():
			numbers.append(int(word))
	return numbers


static func _missions(copy: OriginalCopy) -> Dictionary:
	var given := sections(copy, "DATA/MISSION.INI")
	var most := int(_values(given.get("GENERAL", PackedStringArray())).get("MAXMISSIONS", "0"))
	var missions: Array = []
	for number in range(1, most + 1):
		var about := _values(given.get("MISSION_%03d" % number, PackedStringArray()))
		var mission := {"id": number}
		for field: String in MISSION_FIELDS:
			var value: String = about.get(MISSION_FIELDS[field], "")
			mission[field] = int(value) if field in MISSION_NUMBERS else value
		missions.append(mission)
	return {"max": most, "missions": missions}


static func _ship_names(copy: OriginalCopy) -> Dictionary:
	var names := {}
	for fleet: String in FLEETS:
		names[fleet] = Array(lines(copy, "TEXT/SHIP%s.TXT" % fleet.to_upper())).map(_strip).filter(func(name: String) -> bool: return name != "")
	return names


## FUN_00016ac0: a line of # < or > alone sets the font of the plain lines after it to 3, 1 or 2.
static func _credits(copy: OriginalCopy) -> Array:
	var credits: Array = []
	var plain := 0
	var given := lines(copy, "TEXT/CREDITS.TXT")
	if given[-1] == "":
		given.remove_at(given.size() - 1)
	for raw in given:
		var line := raw.rstrip(SPACE)
		if line in ["#", "<", ">"]:
			plain = {"#": 3, "<": 1, ">": 2}[line]
			credits.append({"font": plain, "text": ""})
		elif line.left(1).is_valid_int():
			credits.append({"font": int(line.left(1)), "text": line.substr(1)})
		else:
			credits.append({"font": plain, "text": line})
	return credits


static func _chronicle(copy: OriginalCopy) -> Dictionary:
	var given := sections(copy, "TEXT/HISTORY.TXT")
	var pictures := {}
	for line in lines(copy, "DATA/HISTPIC.INI"):
		var row := RegEx.create_from_string("^\\[(\\d\\d\\.\\d{4})\\](\\d+)\\s*$").search(line)
		if row != null:
			pictures[row.get_string(1)] = int(row.get_string(2))
	var entries := {}
	for key: String in given:
		if RegEx.create_from_string("^\\d\\d\\.\\d{4}$").search(key) == null:
			continue
		var voice := "%s_%s" % [key.substr(3), key.left(2)]
		entries[key] = {"text": flow(given[key]), "picture": pictures.get(key, -1),
			"voice": "res://assets/speech/%s.mp3" % voice if copy.has("SPEECH/%s.WAV" % voice) else ""}
	return {
		"title": _strip("\n".join(given.get("Das Jahr", PackedStringArray()))),
		"first_title": _strip("\n".join(given.get("bis 1550", PackedStringArray()))),
		"first": "\n".join(given.get(KEEP_SECTION, PackedStringArray())).replace("|", ""),
		"entries": entries,
	}


## MUSIC.INI: each song the game asks for or that may follow one, and null for the rest.
static func _songs(copy: OriginalCopy) -> Array:
	var given := sections(copy, "DATA/MUSIC.INI")
	var last := -1
	for key: String in given:
		if key.begins_with("SONG"):
			last = maxi(last, int(key))
	var songs: Array = []
	songs.resize(last + 1)
	var waiting := SONGS.duplicate()
	while not waiting.is_empty():
		var number: int = waiting.pop_back()
		var about := _values(given.get("SONG%d" % number, PackedStringArray()))
		if number > last or songs[number] != null or about.is_empty():
			continue
		var next := _followers(about.get("SuccList", ""))
		var starts: Array = []
		for start: String in str(about.get("StartList", "")).split(":", false):
			starts.append(int(start) / SONG_BYTES)
		songs[number] = {"file": "res://assets/music/%s.mp3" % _file_of(about["MusicFile"]).to_lower(), "next": next, "start": starts}
		waiting.append_array(next.filter(func(song: int) -> bool: return song >= 0))
	return songs


## FUN_00132540: of n songs that may follow, the k-th fills the table from slot 16k / n to the end.
static func _followers(text: String) -> Array:
	var table: Array = []
	table.resize(SONG_SLOTS)
	table.fill(-1)
	var songs := text.split(":", false)
	for k in songs.size():
		for slot in range(k * SONG_SLOTS / songs.size(), SONG_SLOTS):
			table[slot] = int(songs[k])
	return table


## SPEECH.DAT names each speaker's file (0x4346c); a speaker's has its events, and under each a [start]
## before every set of voices.
static func _speech(copy: OriginalCopy) -> Dictionary:
	var files := {}
	var current := ""
	for line: String in _speech_lines(copy, "SPEECH.DAT"):
		if line.begins_with("[") and line != "[start]":
			current = line.substr(1, line.length() - 2).to_lower()
		elif current != "" and line != "[start]":
			files[current] = line.replace("\\", "/").get_file().to_upper()
	var speech := {}
	for speaker: String in SPEAKERS:
		var events := {}
		var sets: Variant = null
		for line: String in _speech_lines(copy, files.get(speaker, "")):
			if line == "[start]":
				if sets != null:
					(sets as Array).append([])
			elif line == "[biggest]":
				sets = null
			elif line.begins_with("["):
				var event := line.substr(1, line.length() - 2)
				if not events.has(event):
					events[event] = []
				sets = events[event]
			elif sets != null and not (sets as Array).is_empty() and line.to_lower().ends_with(".wav"):
				var sound := battle_sound(line)
				if copy.has(BATTLE_SOUNDS + sound):
					((sets as Array)[-1] as Array).append("res://assets/sound/battle/" + sound.to_lower())
		speech[speaker] = events
	return speech


## A line of a speaker's file as a name under SOUND/BATTLE: its folder and the file.
static func battle_sound(line: String) -> String:
	var path := line.replace("\\", "/").to_upper()
	return path.get_base_dir().get_file().path_join(path.get_file())


static func _speech_lines(copy: OriginalCopy, name: String) -> Array:
	return Array(lines(copy, BATTLE_SOUNDS + name)).map(_strip).filter(func(line: String) -> bool: return line != "" and not line.to_lower().begins_with("rem"))


## A place file: [size] and its rows and headings, then under each [row,heading] a count and lines of
## delay, x, y and layer.
static func _places(copy: OriginalCopy, name: String) -> Array:
	var given := sections(copy, "DATA/%s.DAT" % name)
	var size := _numbers((given.get("size", PackedStringArray(["0,0"])) as PackedStringArray)[0])
	var table: Array = []
	for row in size[0]:
		var headings: Array = []
		for heading in size[1]:
			var places: Array = []
			for line in given.get("%d,%d" % [row, heading], PackedStringArray()):
				var place := _numbers(line)
				if place.size() == 4:
					places.append([place[1], place[2], place[0], place[3]])
			headings.append(places)
		table.append(headings)
	return table


## WORLDnn.LEV, the battle's level in every cell of the chart (FUN_00042050), a letter each.
static func _battle_cells(copy: OriginalCopy) -> Dictionary:
	var worlds := {}
	for number in range(1, MAPS + 1):
		var letters := PackedByteArray()
		for level: int in _numbers(",".join(lines(copy, "DATA/WORLD%02d.LEV" % number))):
			letters.append(48 + level)
		worlds["world%02d" % number] = letters.get_string_from_ascii()
	return worlds


## BLEVELS.DAT: each level's land code, picture and BBACKnn.HEX, whose grid has the cells (0 sea,
## 1 land, 4 edge), ten attackers' and ten defenders' places and the fort's.
static func _battles(copy: OriginalCopy) -> Array:
	var battles: Array = []
	var given := sections(copy, "DATA/BLEVELS.DAT")
	for key: String in given:
		if not key.is_valid_int():
			continue
		var about: PackedStringArray = given[key]
		var grid := copy.read("DATA/%s.HEX" % _file_of(_strip(about[2])))
		if grid.size() < 6:
			continue
		var size := Vector2i(grid.decode_u16(2), grid.decode_u16(4))
		var places: Array = []
		for slot in 21:
			places.append(grid.decode_s16(6 + size.x * size.y + slot * 2))
		battles.append({"level": int(key), "code": int(about[0]), "album": _strip(about[1]).replace("\\", "/"), "width": size.x, "height": size.y,
			"cells": Array(grid.slice(6, 6 + size.x * size.y)), "attackers": places.slice(0, 10), "defenders": places.slice(10, 20), "fort": places[20]})
	return battles

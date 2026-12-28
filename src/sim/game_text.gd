class_name GameText
extends RefCounted
## The game's own texts by TEXT file and key, from src/data/text/<language>.json
## (tools/convert_text.py). A text the language lacks comes back empty, and the caller keeps what
## it has. Norwegian is the game's own language. The remake comes up in English (FIRST) until the
## player chooses, on the first screen or the Innstillinger board (RemakeOptions keeps it in
## setup.ini, section REMAKE).
##
## The Nordic disc has 1.3 in four languages, a folder each (EDITIONS): the import makes the texts of
## those the player's copy has, and what else differs, pictures and speech, under assets/<language>/
## (own()). A copy may have fewer, so ask there() for what can be chosen.
##
## English is the fan translation (en.json, which convert_text.py writes again from oldgame-en/TEXT)
## with the remake's own English over it (en_own.json, written by hand): what the fan translation
## lacks (the Chronik from 1565 on, 1.3's new list heads, the names of goods, nations and maps, the
## credits' headings) and what it has wrong for 1.3 or too long for its board.
##
## The remake's own interface strings stay English in the scripts and are keys in
## src/data/text/ui_<language>.json (tools/ui_norwegian.txt and its like). start() hands them to Godot,
## which then translates labels and buttons itself and shows the keys as they are in English;
## ui() is for a string that is formatted first.

const LOCALE := "no"
## The languages of the choice, the game's own first.
const LANGUAGES: Array[String] = ["no", "sv", "da", "fi", "en"]
## The one the game comes up in before any is chosen (the owner's word, 2026-12-28).
const FIRST := "en"
## Each language's name, in itself, as the Innstillinger board shows it.
const LANGUAGE_NAMES := {"no": "norsk", "sv": "svenska", "da": "dansk", "fi": "suomi", "en": "English"}
## The original's own languages and the disc's folder of each: Havets Hersker, Havets Vargar, Havets
## Herre and Merien Valtias.
const EDITIONS := {"no": "NOR", "sv": "SVE", "da": "DAN", "fi": "FIN"}
const TABLE := "res://src/data/text/%s.json"
const ASSETS := "res://assets/"

## The game's own until RemakeOptions has read the choice, so also under a script (the tests).
static var language := LOCALE
static var _tables := {}
static var _started := false
## The files a language adds over its table, by hand: the remake's own words.
const OWN := {"en": "res://src/data/text/en_own.json"}


## tests/language.gd counts the texts a tour of the screens asks for.
static var recording := false
static var asked := {}


static func text(file: String, key: String) -> String:
	if recording:
		asked[file + "|" + key] = true
	return text_in(language, file, key)


## The languages that can be chosen here: English, and those the player's copy has.
static func there() -> Array[String]:
	return LANGUAGES.filter(func(of: String) -> bool: return FileAccess.file_exists(TABLE % of))


## A picture or a sound of assets/ as the language chosen has it: its own where it has one, else the
## one they share. English has the Norwegian edition's.
static func own(path: String) -> String:
	if language == LOCALE or not EDITIONS.has(language):
		return path
	var of := path_in(language, path)
	return of if ResourceLoader.exists(of) or FileAccess.file_exists(of) else path


static func path_in(of: String, path: String) -> String:
	return path.replace(ASSETS, ASSETS + of + "/")


## A date as 1.3 writes it: Swedish has no point after the day (0x26fa0, 0x27180 and 0x27450 ask for
## the language "svenska").
static func day(number: int) -> String:
	return "%d" % number if language == "sv" else "%d." % number


## A text in a given language, whichever is chosen: to know a name written in another.
static func text_in(of: String, file: String, key: String) -> String:
	return str((table(of).get(file, {}) as Dictionary).get(key, ""))


## A language's whole table, file by file, with its own words over it.
static func table(of: String) -> Dictionary:
	if not _tables.has(of):
		var parsed = JSON.parse_string(FileAccess.get_file_as_string(TABLE % of)) if FileAccess.file_exists(TABLE % of) else null
		var merged: Dictionary = parsed if parsed is Dictionary else {}
		if OWN.has(of):
			var own = JSON.parse_string(FileAccess.get_file_as_string(str(OWN[of])))
			if own is Dictionary:
				for file in own:
					if not merged.has(file):
						merged[file] = {}
					(merged[file] as Dictionary).merge(own[file], true)
		_tables[of] = merged
	return _tables[of]


## Writes a text into a node's property (a label's text, a button's tooltip) and remembers its key,
## for a node built once and kept: say_again writes it anew in the language switched to.
static func keep(node: Object, file: String, key: String, property := "text") -> void:
	var kept: Dictionary = node.get_meta(KEPT, {})
	kept[property] = [file, key]
	node.set_meta(KEPT, kept)
	node.set(property, text(file, key))


## Every text keep() wrote under node, again in the language now chosen (Game._follow_language).
static func say_again(node: Node) -> void:
	if node.has_meta(KEPT):
		var kept: Dictionary = node.get_meta(KEPT)
		for property in kept:
			node.set(property, text(str(kept[property][0]), str(kept[property][1])))
	for child in node.get_children(true):
		say_again(child)


const KEPT := &"game_text"


## A name from a TEXT file of names (GGOODS, GFLAGS, MAP, ...), or the data's own when the language
## has none.
static func name_of(file: String, key: String, fallback: String, of := "") -> String:
	var found := text(file, key) if of == "" else text_in(of, file, key)
	return found if found != "" else fallback


## The remake's own lines alone, by their English, which need nothing of the original's: the first screen
## asks for these. English has none, as its lines are the keys.
static func interface_lines(of := LOCALE) -> Dictionary:
	if not EDITIONS.has(of):
		return {}
	var parsed = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/text/ui_%s.json" % of))
	return parsed if parsed is Dictionary else {}


## The interface in a language by its English. A line that is the original's own is only named there, as
## "@INFO/HVAngebot", and comes from its texts, whose # is the name the scripts put in.
static func interface_table(of := LOCALE) -> Dictionary:
	var lines := interface_lines(of)
	for english: String in lines:
		var line := str(lines[english])
		if line.begins_with("@"):
			lines[english] = text_in(of, line.get_slice("/", 0).substr(1), line.get_slice("/", 1)).replace("#", "%s")
	return lines


## The game turns this on; the rules' own tests keep the English keys.
static func start() -> void:
	if _started:
		return
	_started = true
	for of in there():
		if EDITIONS.has(of):
			var translation := Translation.new()
			translation.locale = of
			var ui_table := interface_table(of)
			for english: String in ui_table:
				translation.add_message(english, ui_table[english])
			TranslationServer.add_translation(translation)
	TranslationServer.set_locale(language)


## Switches every text: the game's own tables at once, and Godot's labels and buttons, which
## translate themselves again, once start() has run. The screens drawn by hand redraw themselves.
static func set_language(to: String) -> void:
	language = to if to in LANGUAGES else FIRST
	if _started:
		TranslationServer.set_locale(language)


static func ui(english: String) -> String:
	return str(TranslationServer.translate(english))

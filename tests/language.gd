extends SceneTree

# The language choice (GameText, the Innstillinger board's last row, setup.ini [REMAKE] language):
# the setting is saved and read, a sample from every source of text turns from Norwegian to
# English (the game's tables, the interface table, the names of nations, goods and maps, the
# credits), every text the Norwegian edition has is there in English, and after a switch on the
# board no screen of a game shows a Norwegian word in a label or a tooltip.
var failed := []


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _initialize() -> void:
	_setting()
	_samples()
	_complete()
	_kept()
	_battle_words()
	await _tour()
	GameText.set_language("no")
	if failed.is_empty():
		print("PASS language")
		quit(0)
	else:
		for line in failed:
			print("FAIL ", line)
		quit(1)


## Saved by the board's tick (RemakeOptions.save) and read before the game asks for any text.
func _setting() -> void:
	var kept := RemakeOptions.path
	var scratch := UserFiles.at("language_setup.ini")
	DirAccess.remove_absolute(scratch)
	RemakeOptions.path = scratch
	RemakeOptions.keep_language()
	_expect(GameText.language == "en", "with nothing chosen the game comes up in %s" % GameText.language)
	GameText.set_language("no")
	RemakeOptions.save()
	RemakeOptions.keep_language()
	_expect(GameText.language == "no", "the chosen Norwegian became %s" % GameText.language)
	GameText.set_language("en")
	RemakeOptions.save()
	GameText.set_language("no")
	RemakeOptions.read()
	_expect(GameText.language == "en", "the saved English was read back as %s" % GameText.language)
	var file := ConfigFile.new()
	file.load(scratch)
	_expect(str(file.get_value("REMAKE", "language", "")) == "en", "setup.ini holds %s" % file.encode_to_text())
	# A language the game has not falls back to the first.
	file.set_value("REMAKE", "language", "de")
	file.save(scratch)
	GameText.set_language("no")
	RemakeOptions.read()
	_expect(GameText.language == "en", "an unknown language gave %s" % GameText.language)
	DirAccess.remove_absolute(scratch)
	RemakeOptions.path = kept
	GameText.set_language("no")


## A text from each source in both languages.
func _samples() -> void:
	GameText.start()
	var game_texts := [["MAIN", "Kapital"], ["MAIN", "Warnung"], ["NEWS", "Sturm"], ["MISSION", "Mission01A"],
		["INFO", "Zugende"], ["MESSAGE", "MinOnePlayer"], ["MOUSE", "Steuerrad"], ["DESCRIBE", "Die Fregatte"],
		["GEFECHT", "beide geben auf1"], ["INFOVIEW", "Vermoegen"], ["INFOVIEW", "Werftenliste"], ["FIRST", "First Help"],
		["HISTORY", "09.1540"], ["HISTORY", "05.1652"], ["WELTINFO", "Daten"], ["SOBJNAME", "NAME1"]]
	for pair in game_texts:
		GameText.set_language("no")
		var norsk: String = GameText.text(pair[0], pair[1])
		GameText.set_language("en")
		var english: String = GameText.text(pair[0], pair[1])
		_expect(norsk != "" and english != "" and norsk != english, "%s [%s]: %s / %s" % [pair[0], pair[1], norsk.left(40), english.left(40)])
	# The interface table: Godot's own translation follows, and ui() with it.
	for pair in [["Settings", "Innstillinger"], ["Hall of fame", ""], ["%d weeks", "%d uker"], ["Language", "Språk"]]:
		GameText.set_language("no")
		var norsk: String = GameText.ui(pair[0])
		_expect(norsk != pair[0] and (pair[1] == "" or norsk == pair[1]), "ui %s in Norwegian: %s" % [pair[0], norsk])
		GameText.set_language("en")
		_expect(GameText.ui(pair[0]) == pair[0], "ui %s in English: %s" % [pair[0], GameText.ui(pair[0])])
	# Names: the chart's nations, its own name, the goods, the credits' headings.
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var historic: Dictionary = charts[0]
	var baltic: Dictionary = charts[10]
	var riesland: Dictionary = charts[1]
	var world := World.new()
	world.load_campaign()
	for language in ["no", "en"]:
		GameText.set_language(language)
		var norsk: bool = language == "no"
		_expect(World.chart_nations(historic)[1] == ("Frankrike" if norsk else "France"), "%s: France is %s" % [language, World.chart_nations(historic)[1]])
		_expect(World.chart_nations(baltic)[3] == ("Hanseatene" if norsk else "The Hansa"), "%s: the Hansa is %s" % [language, World.chart_nations(baltic)[3]])
		_expect(World.chart_nations(riesland)[4] == ("Sjørøvere" if norsk else "Pirates"), "%s: the pirates are %s" % [language, World.chart_nations(riesland)[4]])
		_expect(World.chart_nations(riesland)[1] == "Kreuzheim", "%s: a made-up house keeps its name: %s" % [language, World.chart_nations(riesland)[1]])
		_expect(World.chart_title(baltic) == ("Østersjøen" if norsk else "Baltic Sea"), "%s: the map is %s" % [language, World.chart_title(baltic)])
		world.apply_chart(historic)
		_expect(str(world.goods["cotton"]["name"]) == ("bomull" if norsk else "Cotton"), "%s: cotton is %s" % [language, world.goods["cotton"]["name"]])
		_expect(str(Balance.nation_names[2]) == ("Spania" if norsk else "Spain"), "%s: Spain is %s" % [language, Balance.nation_names[2]])
		world.apply_chart(baltic)
		_expect(str(world.goods["cotton"]["name"]) == ("fisk" if norsk else "Fish"), "%s: the Baltic's first good is %s" % [language, world.goods["cotton"]["name"]])
		var credits: GDScript = preload("res://src/view/ui/credits_board.gd")
		_expect(credits.heading("Takk til") == ("Takk til" if norsk else "Thanks to"), "%s: the credits say %s" % [language, credits.heading("Takk til")])
		_expect(credits.heading("Guido Henkel") == "Guido Henkel", "a name in the credits stays")
	# The language switched with a world laid out: its names follow (World.apply_names).
	GameText.set_language("no")
	world.apply_chart(historic)
	GameText.set_language("en")
	world.apply_names(historic)
	_expect(str(world.goods["sugar"]["name"]) == "Sugar" and str(Balance.nation_names[1]) == "France", "the names did not follow the switch: %s, %s" % [world.goods["sugar"]["name"], Balance.nation_names[1]])
	GameText.set_language("no")


## Every text the Norwegian edition has, English has too (the fan translation and the remake's own
## over it), and every key the scripts ask for by name is in both.
func _complete() -> void:
	var norsk: Dictionary = GameText.table("no")
	var english: Dictionary = GameText.table("en")
	var missing := []
	var count := 0
	for file in norsk:
		for key in norsk[file]:
			if str(norsk[file][key]) == "":
				continue
			count += 1
			if str((english.get(file, {}) as Dictionary).get(key, "")) == "":
				missing.append("%s [%s]" % [file, key])
	_expect(missing.is_empty(), "%d texts have no English: %s" % [missing.size(), ", ".join(missing.slice(0, 12))])
	_expect(count > 1500, "only %d Norwegian texts were compared" % count)
	# The English has no Norwegian letters but in proper names (a Swedish province in XWELT1).
	for file in english:
		for key in english[file]:
			var text := str(english[file][key]).replace("Skåne", "")
			if text.contains("æ") or text.contains("ø") or text.contains("å") or text.contains("Ø"):
				failed.append("English %s [%s] has Norwegian letters: %s" % [file, key, text.left(60)])
	_no_leftovers(norsk, english)
	# The keys the scripts ask by name.
	var asked := RegEx.create_from_string("GameText\\.(?:text|name_of)\\(\"([A-Z0-9]+)\", \"([^\"]+)\"")
	var scripts := 0
	for path in _scripts("res://src"):
		var source := FileAccess.get_file_as_string(path)
		for found in asked.search_all(source):
			scripts += 1
			var file := found.get_string(1)
			var key := found.get_string(2)
			if key.contains("%"):
				continue
			for table in [norsk, english]:
				if str((table.get(file, {}) as Dictionary).get(key, "")) == "":
					failed.append("%s asks %s [%s], which %s lacks" % [path.get_file(), file, key, "Norwegian" if table == norsk else "English"])
	_expect(scripts > 100, "only %d named keys were found in the scripts" % scripts)
	# The texts kept to be said again (World.say): ["news", key, ...] and ["text", file, key, ...].
	var recipes := RegEx.create_from_string("\\[\"(news|text)\", \"([^\"]+)\"(?:, \"([^\"]+)\")?")
	var kept := 0
	for path in _scripts("res://src"):
		for found in recipes.search_all(FileAccess.get_file_as_string(path)):
			var file := "NEWS" if found.get_string(1) == "news" else found.get_string(2)
			var key := found.get_string(2) if found.get_string(1) == "news" else found.get_string(3)
			if key == "" or key.contains("%"):
				continue
			kept += 1
			for table in [norsk, english]:
				if str((table.get(file, {}) as Dictionary).get(key, "")) == "":
					failed.append("%s keeps %s [%s], which %s lacks" % [path.get_file(), file, key, "Norwegian" if table == norsk else "English"])
	_expect(kept > 30, "only %d kept texts were found in the scripts" % kept)
	# The interface table's keys are the English: none is Norwegian.
	var ui_table: Dictionary = GameText.interface_table()
	for key in ui_table:
		if str(key).contains("ø") or str(key).contains("å") or str(key).contains("æ"):
			failed.append("the interface key %s is Norwegian" % key)


## Letters and words that only German has. "die" and "der" are left out: English has the one, and the
## game's own name and Dutch names the other.
const GERMAN_LETTERS := "\\w*[äöüßÄÖÜ]\\w*"
const GERMAN_WORDS := "\\b(und|das|dem|den|ist|sind|nicht|eine|einen|sich|wird|wurde|werden|haben|mit|auf|zu|im|für|aus|nach|bei)\\b"
## Names that keep their letters in English.
const LETTERED_NAMES: Array[String] = ["Königsberg", "Lübeck", "Jörg"]


## The English has nothing left of its making (issue #91): no German sentence, no question mark or
## stray sign of the translator's, and in the letters only marks the game can fill.
func _no_leftovers(norsk: Dictionary, english: Dictionary) -> void:
	var letters := RegEx.create_from_string(GERMAN_LETTERS)
	var words := RegEx.create_from_string(GERMAN_WORDS)
	var marks := RegEx.create_from_string("@(\\w+)@")
	var fills := ["starthafen", "zielhafen", "bshafen", "objekt", "flotte", "schiff", "land", "zeit", "lohngeld", "strafegeld"]
	for file in english:
		for key in english[file]:
			var text := str(english[file][key])
			var where := "English %s [%s]" % [file, key]
			for found in letters.search_all(text):
				_expect(found.get_string() in LETTERED_NAMES, "%s has the word %s: %s" % [where, found.get_string(), text.left(60)])
			_expect(words.search(text) == null, "%s is German: %s" % [where, text.left(60)])
			if text.contains("?"):
				_expect(str((norsk.get(file, {}) as Dictionary).get(key, "?")).contains("?"), "%s asks where the Norwegian does not: %s" % [where, text.left(60)])
			_expect(not text.contains("¿"), "%s has a stray sign: %s" % [where, text.left(60)])
			if file == "MISSION":
				for found in marks.search_all(text):
					_expect(found.get_string(1).to_lower() in fills, "%s has the mark %s, which nothing fills" % [where, found.get_string()])
				_expect(text.count("@") == 2 * marks.search_all(text).size(), "%s has a broken mark" % where)


## What the world wrote keeps how it was made and follows a switch (World.apply_names, World.say):
## the fleets' own names, a report and a seat's news still waiting, the month's statement, the
## mission's names, and the ports of the historical map and Østersjøen. A fleet name the player
## typed stays as typed. A save made in Norwegian loads in English, and one from before the
## recipes keeps its words. The hall of fame shows a nation's name in the language chosen.
func _kept() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var historic: Dictionary = charts[0]
	GameText.set_language("no")
	var world := World.new()
	world.new_game(historic, {"seed": 1540, "map": 0, "goal": Balance.GOAL_WORLD, "level": 2, "year": 1540, "players": [true, true, true]})
	world.gold = 10000000
	var home := str(world.ports.filter(func(port: Dictionary) -> bool: return str(port["owner"]) == "player")[0]["id"])
	var made: Array = []
	world.port_by_id(home)["has_shipyard"] = true
	for number in 2:
		world.port_by_id(home)["yard_work"] = {"brig": 1}
		var error := Commands.FoundFleet.new(home, "brig").apply(world)
		_expect(error == "", "a fleet could not be bought: %s" % error)
		made.append(world.fleets.back())
	var first: Dictionary = made[0]
	_expect(str(first["name"]) == "Flåte A", "the first fleet is %s" % first["name"])
	Commands.RenameFleet.new(str(made[1]["id"]), "Sjøulken").apply(world)
	var french: Dictionary = FleetAI.make_fleet(world, "france", world.ports[1], "brig", 0) if FleetAI.nation_fleets(world.nations["france"]).is_empty() else FleetAI.nation_fleets(world.nations["france"])[0]
	if french.is_empty():
		french = {"id": "france-9", "owner": "france", "name": world.say(["nation_fleet", "france", 9]), "name_said": ["nation_fleet", "france", 9], "ships": []}
		FleetAI.nation_fleets(world.nations["france"]).append(french)
	_expect(str(french["name"]).begins_with("Frankrike "), "a French fleet is %s" % french["name"])
	_expect(str(world.port_by_id("kapstadt")["name"]) == "Kappstaden", "the Cape is %s in Norwegian" % world.port_by_id("kapstadt")["name"])
	world.reports.clear()
	world.post_report(World.fleet_said(first), ["news", "HafeninSicht", ["port", "kapstadt"]], "good", "escrc01")
	world.fleet_news(first, ["news", "Sturm"], "escrd13")
	Seats.hold_news(world, "france", {"title": ["port", "kapstadt"], "body": ["news", "Newship", ["hull", "brig"]], "mood": "good"})
	world._settle()
	world.missions.start_port = "kapstadt"
	world.missions.goal_port = "hudsonbay"
	world.missions.reward_port = "lissabon"
	world.missions.target_owner = "france"
	world.missions.target_said = World.fleet_said(french)
	world.missions.target_land = "Frankrike"
	world.missions.deadline_round = world.calendar_rounds + 4
	world.missions.name_again(world)
	_expect(world.missions.goal_name == "Hudsonbukta" and world.missions.reward_name == "Lisboa", "the mission's harbors in Norwegian: %s, %s" % [world.missions.goal_name, world.missions.reward_name])
	var norsk_body := str(world.reports[0]["body"])
	_expect(norsk_body == 'Ny havn, "Kappstaden", i sikte!', "the report in Norwegian: %s" % norsk_body)
	var saved := SaveGame.state_of(world)

	# The switch, as the Innstillinger board makes it (Game._follow_language).
	GameText.set_language("en")
	world.apply_names(historic)
	_english_world(world, "after the switch")
	_expect(str(made[1]["name"]) == "Sjøulken", "a typed name changed to %s" % made[1]["name"])
	_expect(str(french["name"]).begins_with("France "), "the French fleet is %s" % french["name"])
	_expect(str(world.reports[1]["title"]) == "Convoy A", "the storm's board is titled %s" % world.reports[1]["title"])
	var held: Dictionary = world.held_news["1"][0]
	_expect(str(held["title"]) == "Cape City" and str(held["body"]) == "A new Brig was completed.", "a seat's news: %s / %s" % [held["title"], held["body"]])
	_expect(world.statement["month"] == world.round_text(int(world.statement["round"])) and world.statement["last_month"] == world.period_text(int(world.statement["round"])), "the statement's months: %s, %s" % [world.statement["month"], world.statement["last_month"]])
	_expect(world.statement["protection_by"].has("France") and not world.statement["protection_by"].has("Frankrike"), "the statement's payers: %s" % str(world.statement["protection_by"].keys()))
	_expect(world.missions.start_name == "Cape City" and world.missions.goal_name == "Hudson Bay" and world.missions.reward_name == "Lisbon", "the mission's harbors: %s, %s, %s" % [world.missions.start_name, world.missions.goal_name, world.missions.reward_name])
	_expect(world.missions.target_name.begins_with("France ") and world.missions.target_land == "France", "the mission's target: %s of %s" % [world.missions.target_name, world.missions.target_land])
	_expect(world.missions.deadline_text == world.round_end_text(world.missions.deadline_round), "the deadline: %s" % world.missions.deadline_text)
	_expect(HallOfFame.shown_name({"name": "Frankrike", "nation": 1, "map": 0}) == "France", "the hall's France: %s" % HallOfFame.shown_name({"name": "Frankrike", "nation": 1, "map": 0}))
	_expect(HallOfFame.shown_name({"name": "Sjøulken", "nation": 1, "map": 0}) == "Sjøulken", "a typed name in the hall changed")
	# And back: nothing sticks in English.
	GameText.set_language("no")
	world.apply_names(historic)
	_expect(str(first["name"]) == "Flåte A" and str(world.port_by_id("kapstadt")["name"]) == "Kappstaden", "back in Norwegian: %s, %s" % [first["name"], world.port_by_id("kapstadt")["name"]])
	_expect(str(world.reports[0]["body"]) == norsk_body, "the report back in Norwegian: %s" % world.reports[0]["body"])

	# A game saved in Norwegian, loaded in English.
	GameText.set_language("en")
	var loaded := World.new()
	loaded.load_campaign()
	var error := SaveGame.apply_state(loaded, charts, saved.duplicate(true), true)
	_expect(error == "", "the save did not load: %s" % error)
	_english_world(loaded, "loaded in English")
	# A save from before the recipes: no name_said, said, statement round or mission extras. It
	# loads, and keeps its Norwegian words; the ports follow, being named by id.
	var old := saved.duplicate(true)
	for fleet: Dictionary in old["fleets"]:
		fleet.erase("name_said")
	for report: Dictionary in old["reports"]:
		report.erase("said")
	old["statement"].erase("round")
	old["statement"].erase("support")
	for key in SaveGame.MISSION_KEPT:
		old["missions"].erase(key)
	var before := World.new()
	before.load_campaign()
	error = SaveGame.apply_state(before, charts, old, true)
	_expect(error == "", "an old save did not load: %s" % error)
	_expect(str(before.fleets[0]["name"]) == "Flåte A" and str(before.reports[0]["body"]) == norsk_body, "an old save's words changed: %s, %s" % [before.fleets[0]["name"], before.reports[0]["body"]])
	_expect(str(before.port_by_id("kapstadt")["name"]) == "Cape City", "an old save's Cape is %s" % before.port_by_id("kapstadt")["name"])
	_expect(before.missions.reward_name == "Lisboa" and before.statement["protection_by"].has("Frankrike"), "an old save's letter and statement: %s, %s" % [before.missions.reward_name, before.statement["protection_by"].keys()])
	# Østersjøen's ports by XWELT1's keys; a map with no WORLD file keeps the chart's names.
	var baltic := World.new()
	baltic.load_campaign()
	baltic.apply_chart(charts[10])
	_expect(str(baltic.port_by_id("kopenhagen")["name"]) == "Copenhagen" and str(baltic.port_by_id("faeroe-i")["name"]) == "Faeroe I.", "Østersjøen in English: %s, %s" % [baltic.port_by_id("kopenhagen")["name"], baltic.port_by_id("faeroe-i")["name"]])
	var riesland := World.new()
	riesland.load_campaign()
	riesland.apply_chart(charts[1])
	var listed: Array = charts[1]["ports"]
	_expect(str(riesland.ports[0]["name"]) == str(listed[0]["name"]), "Riesland's first port: %s" % riesland.ports[0]["name"])
	GameText.set_language("no")
	baltic.apply_names(charts[10])
	_expect(str(baltic.port_by_id("kopenhagen")["name"]) == "København", "Østersjøen in Norwegian: %s" % baltic.port_by_id("kopenhagen")["name"])


## The sea battle's words in English: the ship board's title, the order (GEFECHT, face 2 in 160
## pixels), the AUSWERTUNG's ship states (face 0, centred under the icon, one column of 90 pixels)
## and fort states (280), the box after the battle
## (face 0, wrapped at 264), the defence board, and the corner panel's hints (MOUSE "b:"). Each is
## English and not the Norwegian, and fits where 1.3's Norwegian fits.
func _battle_words() -> void:
	var results: GDScript = preload("res://src/view/battle/battle_results.gd")
	var sea: GDScript = preload("res://src/view/battle/sea_battle.gd")
	var body := GFont.numbered(0)
	var title := GFont.numbered(2)
	var asked: Array = []
	for key in sea.ORDER_NAMES.values():
		asked.append(["GEFECHT", key, title, 160.0])
	for key in results.SHIP_STATES.values():
		asked.append(["GEFECHT", key, body, results.COLUMN_STEP])
	for key in results.FORT_STATES:
		asked.append(["GEFECHT", key, body, 280.0])
	for key in results.EVENT_KEYS:
		asked.append(["GEFECHT", key, body, -264.0])
	for key in ["AUSWERTUNG", "select defend fleet", "Verteidiger", "keine Festung vorhanden"]:
		asked.append(["GEFECHT", key, null, 0.0])
	for key in ["b: cap", "b: cpu battle", "b: speeddown", "b: speedup", "b: windrose", "b: speed"]:
		asked.append(["MOUSE", key, null, 0.0])
	for item: Array in asked:
		var norsk := GameText.text_in("no", item[0], item[1])
		var english := GameText.table("en").get(item[0], {}).get(item[1], "") as String
		_expect(english != "" and english != norsk, "battle %s [%s]: %s / %s" % [item[0], item[1], english, norsk])
		_expect(not _is_norsk(english, {}), "battle %s [%s] reads Norwegian: %s" % [item[0], item[1], english])
		if item[2] == null:
			continue
		var face: GFont.Face = item[2]
		var width: float = item[3]
		if width > 0.0:
			var wide := face.font.get_string_size(english, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x
			var room := maxf(width, face.font.get_string_size(norsk, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x)
			_expect(wide <= room, "battle %s [%s] %s is %d wide in %d" % [item[0], item[1], english, wide, room])
		else:
			var lines := _wrapped(english, face, -width)
			_expect(lines <= maxi(_wrapped(norsk, face, -width), 3), "battle %s [%s] takes %d lines: %s" % [item[0], item[1], lines, english])


## BattleResults._draw_lines' count of lines.
func _wrapped(text: String, face: GFont.Face, width: float) -> int:
	var lines := 1
	var line := ""
	for word in text.split(" "):
		var trial := word if line == "" else line + " " + word
		if face.font.get_string_size(trial, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x > width and line != "":
			lines += 1
			line = word
		else:
			line = trial
	return lines


## The historical map's game after a switch or a load in English.
func _english_world(world: World, step: String) -> void:
	_expect(str(world.fleets[0]["name"]) == "Convoy A", "%s: the first fleet is %s" % [step, world.fleets[0]["name"]])
	_expect(str(world.port_by_id("kapstadt")["name"]) == "Cape City" and str(world.port_by_id("hudsonbay")["name"]) == "Hudson Bay", "%s: the ports are %s, %s" % [step, world.port_by_id("kapstadt")["name"], world.port_by_id("hudsonbay")["name"]])
	_expect(str(world.reports[0]["title"]) == "Convoy A" and str(world.reports[0]["body"]) == "New port 'Cape City' in sight.", "%s: the report is %s / %s" % [step, world.reports[0]["title"], world.reports[0]["body"]])
	_expect(str(world.nations["france"]["name"]) == "France", "%s: France is %s" % [step, world.nations["france"]["name"]])
	_expect(world.missions.start_name == "Cape City", "%s: the mission starts at %s" % [step, world.missions.start_name])


func _scripts(folder: String) -> Array:
	var found := []
	for name in DirAccess.get_files_at(folder):
		if name.ends_with(".gd"):
			found.append(folder.path_join(name))
	for sub in DirAccess.get_directories_at(folder):
		found.append_array(_scripts(folder.path_join(sub)))
	return found


## Words that only the Norwegian tables have: every Norwegian text and interface translation that
## is not also an English one.
var _norsk_only := {}
## The single words of those texts that no English text has, for a label put together of several.
var _norsk_tokens := {}


func _norsk_words() -> void:
	var english_said := {}
	for file in GameText.table("en").values():
		for text in file.values():
			english_said[str(text)] = true
	var ui_table: Dictionary = GameText.interface_table()
	for key in ui_table:
		english_said[str(key)] = true
	var candidates: Array = ui_table.values()
	for file in GameText.table("no").values():
		candidates.append_array(file.values())
	for text in candidates:
		var said := str(text).strip_edges()
		if said.length() >= 4 and not english_said.has(said) and not english_said.has(str(text)):
			_norsk_only[said] = true
	var token := RegEx.create_from_string("[a-zæøå]{4,}")
	var english_words := {}
	for text in english_said:
		for found in token.search_all(str(text).to_lower()):
			english_words[found.get_string()] = true
	for text in _norsk_only:
		for found in token.search_all(str(text).to_lower()):
			if not english_words.has(found.get_string()):
				_norsk_tokens[found.get_string()] = true


## The proper names a screen may show in any language: ports, ships, captains, fleets.
func _is_norsk(text: String, names: Dictionary) -> bool:
	var said := text.strip_edges()
	if said == "" or names.has(said):
		return false
	if _norsk_only.has(said):
		return true
	# A name stays as it was given: a fleet named "Flåte A" in a Norwegian game keeps it.
	var bare := said
	for name in names:
		if str(name) != "":
			bare = bare.replace(str(name), "")
	for word in [" og ", " på ", " ikke ", " til ", " har ", " med ", " fra ", " av ", " skip ", " flåte"]:
		if (" " + bare.to_lower() + " ").contains(word):
			return true
	for found in RegEx.create_from_string("[a-zæøå]{4,}").search_all(bare.to_lower()):
		if _norsk_tokens.has(found.get_string()):
			return true
	return bare.contains("æ") or bare.contains("ø") or bare.contains("å") or bare.contains("Ø") or bare.contains("Å")


var _seen_norsk := {}


## Every visible label, button, field and tooltip under the game, by its raw text: a key Godot
## translates is English already, and anything a screen wrote in Norwegian stays as written.
func _scan(node: Node, step: String, names: Dictionary) -> void:
	if node is CanvasItem and not (node as CanvasItem).visible:
		return
	if node is Control:
		var shown := []
		for property in ["text", "tooltip_text", "placeholder_text"]:
			if property in node:
				shown.append(str(node.get(property)))
		for text in shown:
			if _is_norsk(text, names) and not _seen_norsk.has(text):
				_seen_norsk[text] = true
				failed.append("%s: %s shows Norwegian: %s" % [step, node.get_path(), text.left(70)])
	for child in node.get_children():
		_scan(child, step, names)


func _names(game: Node) -> Dictionary:
	var names := {}
	for port in game.world.ports:
		names[str(port.get("name", ""))] = true
	for fleet in game.world.fleets:
		names[str(fleet.get("name", ""))] = true
		for ship in fleet.get("ships", []):
			names[str(ship.get("name", ""))] = true
	for owner in game.world.nations:
		for fleet in FleetAI.nation_fleets(game.world.nations[owner]):
			names[str(fleet.get("name", ""))] = true
			for ship in fleet.get("ships", []):
				names[str(ship.get("name", ""))] = true
	names[str(game.world.captain)] = true
	return names


## A game started and played through its screens in Norwegian, so every board is built in it; then
## the start menu over the game (the bar's Hauptmenue), its Innstillinger board switched to
## English and ticked, the game taken up again and every screen visited anew and scanned.
func _tour() -> void:
	_norsk_words()
	GameText.set_language("no")
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await process_frame
	var menu: Control = game._start_menu
	_expect(GameText.ui("Settings") == "Innstillinger", "the game did not start in Norwegian")
	menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	menu.fresh = true
	menu.new_game.emit(menu.settings.duplicate(true))
	menu.click(Vector2(100, 228))
	await process_frame
	for port in game.world.ports:
		port["closed"] = false
	game._chronicle_month = game.world.year * 12 + game.world.month
	game._show_harbor("portsmouth")
	await process_frame
	game._on_buy_ship("brig", true)
	Commands.AutoFit.new(game.selected_fleet_id).apply(game.world)
	await _visit(game, false)
	_expect(str(Balance.nation_names[1]) == "Frankrike", "the Norwegian game's France is %s" % Balance.nation_names[1])

	# The menu over the game; the language row and the tick, kept in the test's own setup.ini.
	GameText.recording = true
	game._on_maps_button()
	await process_frame
	var kept := RemakeOptions.path
	RemakeOptions.path = UserFiles.at("language_tour_setup.ini")
	menu._press("options")
	var board: Control = menu.options
	# English is the last of them, the one before the first.
	board.show_tab("game")
	board.click(Vector2(board.ARROW_X + 5, board.ROW_Y + board.ROW_STEP * board.rows().find("language") + 13))
	_expect(GameText.language == "en", "the board's language row gave %s" % GameText.language)
	board.click(board.TICK.get_center())
	DirAccess.remove_absolute(RemakeOptions.path)
	RemakeOptions.path = kept
	await process_frame
	_expect(str(Balance.nation_names[1]) == "France", "after the switch France is %s" % Balance.nation_names[1])
	_expect(str(game.world.goods["cotton"]["name"]) == "Cotton", "after the switch cotton is %s" % game.world.goods["cotton"]["name"])
	_expect(menu._nation_name(1) == "France", "the menu's France is %s" % menu._nation_name(1))
	_scan(game, "menu over the game", _names(game))
	for plank in ["load", "save", "options", "scores", "credits"]:
		menu._press(plank)
		await process_frame
		_scan(game, "menu: " + plank, _names(game))
		menu.open(menu.charts, true)
		await process_frame
	menu._press("start")
	await process_frame
	await _visit(game, true)
	game._open_chronicle()
	await process_frame
	_scan(game, "Chronik", _names(game))
	var page: Dictionary = game._chronicle.entry_for(1652, 5)
	_expect(not _is_norsk(str(page.get("text", "")), {}), "the last Chronik entry: %s" % str(page.get("text", "")).left(60))
	_expect(not _is_norsk(str(page.get("title", "")), {}), "the Chronik's title: %s" % str(page.get("title", "")))
	game._show_warning("MinOnePlayer")
	await process_frame
	_scan(game, "warning", _names(game))
	print("language: %d texts asked in English on the tour" % GameText.asked.size())
	GameText.recording = false
	game.queue_free()
	await process_frame


## The screens tests/screens.gd opens, and the chart's boards; scan says whether to look.
func _visit(game: Node, scan: bool) -> void:
	var names := _names(game)
	var look := func(step: String) -> void:
		if scan:
			_scan(game, step, names)
	game._show_harbor("portsmouth")
	await process_frame
	look.call("harbor")
	game._on_building("market")
	await process_frame
	look.call("kontor")
	game._close_modal()
	game._on_building("shipyard")
	await process_frame
	look.call("shipyard")
	game._close_modal()
	game._on_building("fort")
	await process_frame
	look.call("fort")
	game._close_modal()
	game._show_transfer(game.selected_fleet_id)
	await process_frame
	look.call("transfer")
	game._close_modal()
	game._show_yard()
	await process_frame
	look.call("yard")
	game._close_modal()
	game._show_plots()
	await process_frame
	look.call("town")
	game._show_chart()
	await process_frame
	look.call("chart")
	game._show_port_info("cadiz")
	await process_frame
	look.call("port card")
	game._show_chart()
	game._show_fleet_card()
	await process_frame
	look.call("fleet card")
	game._show_chart()
	# Every page of the book: the topics' tabs, then a fleet's, a ship's and the pages of a port with
	# a yard and a fort.
	var pages := []
	for spec: Dictionary in game._market.INFO_TOPICS:
		for tab in (spec["tabs"] as Array).size():
			pages.append([str(spec["id"]), "", tab])
	pages.append(["fleets", str(game.selected_fleet_id), 0])
	for tab in 3:
		pages.append(["ships", str(game.selected_fleet_id) + ":0", tab])
		pages.append(["ports", "portsmouth", tab])
	pages.append(["ports", "portsmouth:yard", 0])
	pages.append(["ports", "portsmouth:fort", 0])
	game._show_info("goal", "")
	for page: Array in pages:
		game._market.show_info(game.world, page[0], page[1], page[2])
		await process_frame
		look.call("book: %s %s, tab %d" % page)
	game._close_modal()
	game._on_options()
	await process_frame
	look.call("options board")
	game._on_options()
	game._on_treaties()
	await process_frame
	look.call("treaty board")
	game._close_boards()
	game._on_missions()
	await process_frame
	look.call("missions")
	game._close_boards()
	game._show_chart()
	await process_frame

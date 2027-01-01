extends SceneTree

## Swedish, Danish and Finnish beside the Norwegian (issue #7). What git holds of them is there in every
## checkout: the remake's own lines, the titles and the help's pictures in "Grafikk: ny", and the order in
## which the news board's sailor shows his pictures. With the Nordic disc's texts in the checkout
## (tools/original_languages.gd) they have all that the Norwegian has, and with the disc itself
## (oldgame-nordic/CD) the import makes the four languages from it.

const COPY := "res://oldgame-nordic/CD"
const NY := "res://assets/%s/menu/ny/x4/%s.jpg"
const SHOTS := "res://assets/help/shots/ny/x4/"
## The marks in the mission letters that Missions.fill_marks knows.
const FILLS: Array[String] = ["starthafen", "zielhafen", "bshafen", "objekt", "flotte", "schiff", "land", "zeit", "lohngeld", "strafegeld"]
## The online board's planks and its note (OnlineBoard.ROW, NOTE).
const PLANK_WIDE := 210.0
const NOTE_WIDE := 158.0
const NOTE_LINES := 3
## The sailor's films: ESCRD01..15, 17 and 19..21.
const SAILOR_FILMS := 19

var _failed: Array[String] = []


func _initialize() -> void:
	# A Theora film's player wants a tree.
	await process_frame
	var others: Array[String] = []
	for language: String in GameText.EDITIONS:
		if language != "no":
			others.append(language)
	_lines(others)
	_pictures(others)
	_words(others)
	_fit(others)
	var here := others.filter(func(language: String) -> bool: return language in GameText.there())
	for language: String in here:
		_texts(language)
	var disc := _disc(others)
	print("LANGUAGES ", ("OK (texts of %s; %s)" % [", ".join(here) if not here.is_empty() else "none", disc]) if _failed.is_empty() else "FAIL %d\n  %s" % [_failed.size(), "\n  ".join(_failed.slice(0, 40))])
	quit(0 if _failed.is_empty() else 1)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failed.append(what)


## The remake's own lines (tools/build_ui_text.py) have the same keys and marks in every language, and
## name the same of the original's texts.
func _lines(others: Array[String]) -> void:
	var norsk := _json("res://src/data/text/ui_no.json")
	var marks := RegEx.create_from_string("%[sd%]")
	for language in others:
		var own := _json("res://src/data/text/ui_%s.json" % language)
		_check(own.size() == norsk.size(), "%s has %d lines, not %d" % [language, own.size(), norsk.size()])
		for english: String in norsk:
			var line := str(own.get(english, ""))
			_check(line != "", "%s has not \"%s\"" % [language, english])
			if str(norsk[english]).begins_with("@"):
				_check(line == norsk[english], "%s: \"%s\" is %s" % [language, english, line])
				continue
			var meant := marks.search_all(english).map(func(found: RegExMatch) -> String: return found.get_string())
			var said := marks.search_all(line).map(func(found: RegExMatch) -> String: return found.get_string())
			_check(said == meant, "%s: \"%s\" fills in %s" % [language, english, said])


## The titles in "Grafikk: ny", and every picture of the help's pages that has words on it.
func _pictures(others: Array[String]) -> void:
	var english: Array[String] = []
	for file in ResourceLoader.list_directory(SHOTS):
		if file.ends_with("_en.webp"):
			english.append(file.trim_suffix("_en.webp"))
	_check(english.size() == 26, "%d pictures of the help with words" % english.size())
	for language in others:
		for name: String in ["back", "back2", "hall", "credits"]:
			_check(ResourceLoader.exists(NY % [language, name]), "%s has no title on %s" % [language, name])
		for name in english:
			_check(ResourceLoader.exists("%s%s_%s.webp" % [SHOTS, name, language]), "%s has no %s in the help" % [language, name])


## The sailor's order (tools/comfyui/news_ny/sailor_words.py): pictures that ny's film has, begun as it begins.
func _words(others: Array[String]) -> void:
	var table := _json(FilmStrip.WORDS)
	var was := GameText.language
	var scenes := GraphicsOptions.scenes
	GraphicsOptions.scenes = true
	for language in others:
		var films: Dictionary = table.get(language, {})
		_check(films.size() == SAILOR_FILMS, "%s has %d of the sailor's films" % [language, films.size()])
		for film: String in films:
			GameText.language = "no"
			var norsk := FilmStrip.new()
			if not norsk.open(film):
				_check(false, "no film " + film)
				continue
			GameText.language = language
			var strip := FilmStrip.new()
			_check(strip.open(film) and strip.frames == (films[film] as Array).size(), "%s in %s is %d frames" % [film, language, strip.frames])
			var highest: int = (films[film] as Array).max()
			_check(int(films[film][0]) == 0 and highest < norsk.frames, "%s in %s goes to picture %d of %d" % [film, language, highest, norsk.frames])
			_check(strip.image(strip.frames - 1) != null, "%s in %s has no last picture" % [film, language])
			var disc := GameText.path_in(language, OriginalFilm.PATH % film)
			if FileAccess.file_exists(disc):
				var own := OriginalFilm.open(FileAccess.get_file_as_bytes(disc))
				_check(own.frames == strip.frames, "%s in %s is %d frames, and on the disc %d" % [film, language, strip.frames, own.frames])
	GameText.language = was
	GraphicsOptions.scenes = scenes


## The online board's own lines on its planks and in its note.
func _fit(others: Array[String]) -> void:
	var face := GFont.numbered(0)
	if face.font == null:
		return
	var notes := RegEx.create_from_string("\"([A-Z][^\"]+[.!?])\"").search_all(FileAccess.get_file_as_string("res://src/view/ui/online_board.gd"))
	var high := face.font.get_height(face.px)
	for language: String in ["no", "en"] + others:
		var own := _json("res://src/data/text/ui_%s.json" % language) if language != "en" else {}
		for plank: String in ["Host an online game", "Join an online game", "Host with a code", "Join with a code", "Password: none", "Take a free nation."]:
			var wide := face.font.get_string_size(own.get(plank, plank), HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x
			_check(wide <= PLANK_WIDE, "%s: %s is %d wide on its plank" % [language, own.get(plank, plank), wide])
		for found in notes:
			var note: String = own.get(found.get_string(1), found.get_string(1))
			var lines := roundi(face.font.get_multiline_string_size(note, HORIZONTAL_ALIGNMENT_LEFT, NOTE_WIDE, face.px).y / high)
			_check(lines <= NOTE_LINES, "%s: %s takes %d lines" % [language, note, lines])


## Every text the Norwegian has, and in the letters only marks the game can fill.
func _texts(language: String) -> void:
	var norsk: Dictionary = GameText.table("no")
	var own: Dictionary = GameText.table(language)
	var marks := RegEx.create_from_string("@(\\w+)@")
	var formats := RegEx.create_from_string("%[0-9.]*[sdif]")
	var count := 0
	for file: String in norsk:
		for key: String in norsk[file]:
			var meant := str(norsk[file][key])
			var text := str((own.get(file, {}) as Dictionary).get(key, ""))
			if meant == "":
				continue
			count += 1
			_check(text != "", "%s has no %s [%s]" % [language, file, key])
			_check(formats.search_all(text).size() == formats.search_all(meant).size(), "%s %s [%s] fills in others: %s" % [language, file, key, text.left(60)])
			if file == "MISSION":
				for found in marks.search_all(text):
					var mark := found.get_string(1).to_lower()
					_check(str(Missions.MISSPELT.get(mark, mark)) in FILLS, "%s [%s] has the mark %s, which nothing fills" % [language, key, found.get_string()])
	_check(count > 1500, "only %d texts were compared with the %s" % [count, language])
	# The interface's lines that are the original's own are found in its tables.
	var lines := GameText.interface_table(language)
	for english: String in lines:
		_check(str(lines[english]) != "" and not str(lines[english]).begins_with("@"), "%s: \"%s\" is %s" % [language, english, lines[english]])


## The import from the disc with the four languages.
func _disc(others: Array[String]) -> String:
	var copy := OriginalCopy.open(ProjectSettings.globalize_path(COPY))
	if copy.problem != "":
		return "no disc in oldgame-nordic"
	_check(copy.languages() == others, "beside the Norwegian the disc has %s" % [copy.languages()])
	var texts := {}
	for language in ["no"] + others:
		texts[language] = GameText.table(language) if language in GameText.there() else {}
	var target := ProjectSettings.globalize_path(UserFiles.root.path_join("nordic.pck"))
	var began := Time.get_ticks_msec()
	var making := OriginalImport.new()
	_check(making.run(copy, target), "the import: %s %s" % [making.problem, making.about])
	var took := Time.get_ticks_msec() - began
	_check(ProjectSettings.load_resource_pack(target, true), "the pack loads")
	for language: String in ["no"] + others:
		var made := _json(GameText.TABLE % language)
		_check(made.size() > 20, "the pack has no texts in %s" % language)
		if not (texts[language] as Dictionary).is_empty():
			for file: String in made:
				_check(made[file] == texts[language][file], "%s in %s is another than the checkout's" % [file, language])
	for language in others:
		for path: String in ["menu/back.png", "menu/credits.png", "menu/hall.png", "help/startscr.png", "video/escrd01.mp3", "speech/hiseven1.mp3"]:
			var place := "res://assets/%s/%s" % [language, path]
			_check(ResourceLoader.exists(place), "the pack has no %s" % place)
		_check(FileAccess.file_exists(GameText.path_in(language, OriginalFilm.PATH % "escrd01")), "the pack has no news in %s" % language)
		for table: String in [OriginalTables.HELP_IN, OriginalTables.CREDITS_IN]:
			_check(FileAccess.file_exists(table % language), "the pack has no %s" % (table % language))
	var megabytes := FileAccess.get_size(target) / 1000000
	DirAccess.remove_absolute(target)
	return "the disc in %.1f s, %d MB" % [took / 1000.0, megabytes]


func _json(path: String) -> Dictionary:
	var read: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	return read if read is Dictionary else {}

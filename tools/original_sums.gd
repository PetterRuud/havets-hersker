extends SceneTree

## Writes tests/original_import.json: the size and the sum of each decoded picture in assets/ that the
## import makes (OriginalPictures), and of each table (OriginalTables), for tests/original_import.gd to
## hold the import against. Only where the decoded files still are.
##   godot --headless --path . -s tools/original_sums.gd

const Test := preload("res://tests/original_import.gd")
const TABLES := [OriginalFont.METRICS, OriginalTables.TEXT, OriginalTables.WORLDS, OriginalTables.TOWNS, OriginalTables.MISSIONS, OriginalTables.SHIP_NAMES,
	OriginalTables.CREDITS, OriginalTables.CHRONICLE, OriginalTables.MUSIC, OriginalTables.BATTLE_SPEECH, OriginalTables.BATTLE_PLACES,
	OriginalTables.LEVELS, OriginalTables.BATTLES, OriginalTables.HELP]


func _initialize() -> void:
	var sums := {}
	for path: String in OriginalPictures.rows():
		# From the file on the disk, not through load(): what the import made must not be read here.
		var file := ProjectSettings.globalize_path("res://assets/%s.png" % path)
		if not FileAccess.file_exists(file):
			print("no ", file)
			continue
		sums[path] = Test.sum_of(path, Image.load_from_file(file))
	var paths := sums.keys()
	paths.sort()
	var sorted := {}
	for path: String in paths:
		sorted[path] = sums[path]
	var tables := {}
	for path: String in TABLES:
		tables[path] = Test.sum_of_json(path)
	# A sound's seconds: the disc's own files are in assets/ as they were, or as MP3.
	var sounds := {}
	for folder: String in ["res://assets/sound/", "res://assets/sound/battle/player1/", "res://assets/sound/battle/player2/", "res://assets/speech/", "res://assets/music/", "res://assets/video/"]:
		for file in ResourceLoader.list_directory(folder):
			var path := folder + file
			if file.get_extension() in ["wav", "mp3"] and file != "chart.wav" and (not folder.contains("battle") or FileAccess.get_file_as_string(OriginalTables.BATTLE_SPEECH).contains(path)):
				sounds[path] = snappedf((load(path) as AudioStream).get_length(), 0.01)
	# The films' are ffmpeg's (tools/original_film_sums.py).
	var films: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Test.SUMS)).get("films", {})
	FileAccess.open(Test.SUMS, FileAccess.WRITE).store_string(JSON.stringify({"films": films, "pictures": sorted, "sounds": sounds, "tables": tables}, "\t") + "\n")
	print(sorted.size(), " pictures, ", sounds.size(), " sounds, ", tables.size(), " tables")
	quit()

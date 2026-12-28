extends SceneTree

## Writes what the import makes of the copy in oldgame-no/ where the project reads it, for a picture or a
## table that no tool decoded before: rows of OriginalPictures to assets/ by the start of their paths, and
## tables of OriginalTables by theirs. Then --import, and tools/original_sums.gd for the test's sums.
##   godot --headless --path . -s tools/original_decoded.gd -- help/ ui/controls_lit src/data/help.json

const COPY := "res://oldgame-no/CD"


func _initialize() -> void:
	var copy := OriginalCopy.open(ProjectSettings.globalize_path(COPY))
	if copy.problem != "":
		print(copy.problem % copy.about)
		quit(1)
		return
	var asked := OS.get_cmdline_user_args()
	var wanted := func(path: String) -> bool:
		return Array(asked).any(func(start: String) -> bool: return path.trim_prefix("res://").begins_with(start))
	for path: String in OriginalPictures.rows():
		if wanted.call(path):
			var file := ProjectSettings.globalize_path("res://assets/%s.png" % path)
			DirAccess.make_dir_recursive_absolute(file.get_base_dir())
			OriginalPictures.make(copy, path).save_png(file)
			print(file)
	var tables := OriginalTables.make(copy)
	for path: String in tables:
		if wanted.call(path):
			FileAccess.open(path, FileAccess.WRITE).store_string(JSON.stringify(tables[path], "", false))
			print(path)
	quit()

extends SceneTree

## Writes what the import makes of the Nordic disc's other languages (OriginalImport._add_language) where the
## project reads it, so a checkout can be played, tested and shown in them: src/data/text/<language>.json,
## help_<language>.json and credits_<language>.json, and what differs of pictures, speech and films under
## assets/<language>/. All of it is the original's and none of it in git. Then --import. ffmpeg makes the
## speech MP3, as tools/convert_audio.py does.
##   godot --headless --path . -s tools/original_languages.gd [-- <the copy>]

const COPY := "res://oldgame-nordic/CD"
const WAV := "user://language.wav"


func _initialize() -> void:
	var given := OS.get_cmdline_user_args()
	var copy := OriginalCopy.open(given[0] if not given.is_empty() else ProjectSettings.globalize_path(COPY))
	if copy.problem != "":
		print(copy.problem % copy.about)
		quit(1)
		return
	var tables := {OriginalTables.BATTLE_SPEECH: OriginalTables._speech(copy), OriginalTables.MUSIC: {"songs": []}}
	for of in copy.languages():
		var spoken := copy.in_language(of)
		var own := OriginalTables.in_language(spoken, of)
		for path: String in own:
			_file(path).store_string(JSON.stringify(own[path], "", false))
		var pictures := 0
		for path: String in OriginalPictures.rows():
			var image := OriginalPictures.in_language(spoken, path, copy)
			if image != null:
				_file(GameText.path_in(of, "res://assets/%s.png" % path)).store_buffer(image.save_png_to_buffer())
				pictures += 1
		var films := 0
		for name in OriginalSounds.films(spoken):
			if not spoken.is_same("ANIM/" + name, copy):
				_file(GameText.path_in(of, OriginalFilm.PATH % name.get_basename().to_lower())).store_buffer(spoken.read("ANIM/" + name))
				films += 1
		var sounds := OriginalSounds.in_language(spoken, of, tables, copy)
		for path: String in sounds:
			_write_sound(path, OriginalSounds.wav(spoken, sounds[path]))
		print("%s: %d pictures, %d films, %d sounds" % [of, pictures, films, sounds.size()])
	quit()


func _file(path: String) -> FileAccess:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(path.get_base_dir()))
	return FileAccess.open(path, FileAccess.WRITE)


func _write_sound(path: String, bytes: PackedByteArray) -> void:
	var file := _file(path if path.get_extension() == "wav" else WAV)
	file.store_buffer(bytes)
	file.close()
	if path.get_extension() != "wav":
		var plain := ProjectSettings.globalize_path(WAV)
		OS.execute("ffmpeg", ["-v", "error", "-y", "-i", plain, "-codec:a", "libmp3lame", "-q:a", "2", ProjectSettings.globalize_path(path)])
		DirAccess.remove_absolute(plain)

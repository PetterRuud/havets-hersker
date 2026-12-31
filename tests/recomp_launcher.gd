extends SceneTree

## recomplauncher.json, by which RecompLauncher sets the game up and starts it, against the game itself: the
## programs, the files, what a copy may be, and each row of its page with the key, the values and the default
## the game writes in setup.ini. Then the launcher's own folder for the game's files (UserFiles).
## It needs nothing of the original's.

const DATA := "{data}/"

var _failed: Array[String] = []


func _initialize() -> void:
	var said: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://recomplauncher.json"))
	var presets := ConfigFile.new()
	presets.load("res://export_presets.cfg")
	var programs := [str(ProjectSettings.get_setting("application/config/name")) + ".app"]
	for section in presets.get_sections():
		if presets.get_value(section, "platform", "") in ["Windows Desktop", "Linux"]:
			programs.append(str(presets.get_value(section, "export_path")).get_file())
	for part: String in ["start", "prepare"]:
		_same("the programs of " + part, _sorted(said[part]["program"]), _sorted(programs))
	_same("the kinds of image", _sorted(said["inputs"][0]["formats"][0]["extensions"]), _sorted(OriginalDisc.ENDINGS))
	_same("what the setup leaves", said["prepare"]["done"], [DATA + OriginalPack.FILE])
	_same("where it leaves it", said["folders"]["game"][0]["path"], DATA + OriginalPack.FILE.get_base_dir())
	_same("the setup's name", said["prepare"]["label"], OriginalPrepare.TEXT)
	_same("the word for a game not set up", said["exit_codes"].get(str(load("res://src/original/start.gd").NOT_MADE)), OriginalPrepare.ASK)
	var kept: Array = [SaveGame.FOLDER, HallOfFame.path, FirstHelp.file_path, RemakeOptions.path, Achievements.path]
	_same("the saves", said["saves"], kept.map(func(path: String) -> String: return DATA + path.trim_prefix(UserFiles.root)))
	_same("the settings' file", said["config"][0]["file"][0]["path"], DATA + RemakeOptions.path.trim_prefix(UserFiles.root))
	for path: String in [SoundOptions.path, WindowPlace.path]:
		_same("one file of settings", path, RemakeOptions.path)
	_check_settings(said["settings"])
	_check_home()
	print("RECOMP LAUNCHER ", "OK" if _failed.is_empty() else "FAIL\n  " + "\n  ".join(_failed))
	quit(0 if _failed.is_empty() else 1)


func _check_settings(settings: Array) -> void:
	var file := UserFiles.at("recomp_launcher.ini")
	RemakeOptions.path = file
	SoundOptions.path = file
	# Setting -> the values it is given, in the order of its choices, and how the game is given them.
	var turned := {
		"graphics": [[false, true], func(value: bool) -> void: GraphicsOptions.scenes = value],
		"fullscreen": [[false, true], func(_value: bool) -> void: pass],
		"language": [GameText.LANGUAGES, GameText.set_language],
	}
	for key: String in ["effects", "speech", "music"]:
		turned[key] = [[0, SoundOptions.VOLUME_STEP, 100], func(value: int) -> void: SoundOptions.values[key] = value]
	_same("the settings", _sorted(settings.map(func(setting: Dictionary) -> String: return setting["id"])), _sorted(turned.keys()))
	GameText.set_language(GameText.FIRST)
	var first := _written(file, false)
	for setting: Dictionary in settings:
		var id: String = setting["id"]
		for key: String in setting["defaults"]:
			_same("%s before it is chosen" % id, setting["defaults"][key], first.get(key))
		for index: int in turned[id][0].size():
			var value: Variant = turned[id][0][index]
			turned[id][1].call(value)
			var written := _written(file, id == "fullscreen" and value)
			if setting.has("choices"):
				for key: String in setting["choices"][index]["set"]:
					_same("%s, %s" % [id, setting["choices"][index]["label"]], setting["choices"][index]["set"][key], written.get(key))
			else:
				var slider: Dictionary = setting["slider"]
				_same("%s at %d" % [id, value], str(slider["format"]) % value, written.get(slider["key"]))
				_same("%s: the steps" % id, [slider["min"], slider["max"], slider["step"]], [0.0, 100.0, float(SoundOptions.VOLUME_STEP)])
	DirAccess.remove_absolute(file)


## setup.ini as the game writes it now, "SECTION/key" -> the words after the =, which is all the launcher reads.
func _written(path: String, full: bool) -> Dictionary:
	DirAccess.remove_absolute(path)
	RemakeOptions.save()
	GraphicsOptions.save()
	SoundOptions.save()
	var file := ConfigFile.new()
	file.load(path)
	WindowPlace.keep_full(file, full)
	file.save(path)
	var found := {}
	var section := ""
	for line in FileAccess.get_file_as_string(path).split("\n", false):
		if line.begins_with("["):
			section = line.trim_prefix("[").trim_suffix("]")
		else:
			found[section + "/" + line.get_slice("=", 0)] = line.get_slice("=", 1)
	return found


func _check_home() -> void:
	const NAMED := "RECOMPLAUNCHER_DATA"
	var before := OS.get_environment(NAMED)
	for given: Array in [["", "user://"], ["/games/Havets Hersker/recompdata", "/games/Havets Hersker/recompdata/"], ["Z:\\games\\recompdata", "Z:/games/recompdata/"]]:
		OS.set_environment(NAMED, given[0])
		_same("the folder for \"%s\"" % given[0], UserFiles._home(), given[1])
	OS.set_environment(NAMED, before)
	_same("the import's place", OriginalPack.file(), UserFiles.home + OriginalPack.FILE)


func _sorted(names: Array) -> Array:
	var sorted := names.duplicate()
	sorted.sort()
	return sorted


func _same(what: String, found: Variant, meant: Variant) -> void:
	if str(found) != str(meant):
		_failed.append("%s: %s, not %s" % [what, found, meant])

extends SceneTree

## The screen that asks for the player's copy (FirstScreen): every line of it in both languages, a wrong
## folder refused in the one chosen, and the way back after a stopped import.
## It needs nothing of the original's.


func _initialize() -> void:
	var failed: Array[String] = []
	var norwegian := GameText.interface_lines()
	for english: String in [FirstScreen.AGAIN, OriginalCopy.NONE, OriginalCopy.NOT_NORWEGIAN, OriginalCopy.NO_IMAGE, OriginalCopy.CUT_SHORT,
			OriginalImport.LACKS, OriginalImport.CANNOT_WRITE, "Disc images", FirstScreen.SMALL, FirstScreen.LEAVE, "Drawing the pictures …",
			"Play now", "Less than a minute left", "About a minute left", "About %d minutes left"]:
		if not norwegian.has(english) or english.count("%") != str(norwegian[english]).count("%"):
			failed.append("no Norwegian for \"%s\"" % english)
	RemakeOptions.path = UserFiles.at("first_screen.ini")
	DirAccess.remove_absolute(RemakeOptions.path)
	var screen := FirstScreen.new()
	root.add_child(screen)
	await process_frame
	screen.open(ProjectSettings.globalize_path("res://tests"))
	while screen._thread != null:
		await process_frame
	for language in GameText.LANGUAGES:
		screen._say_in(language)
		for node: Control in screen._written:
			var english: String = screen._written[node]
			var meant := str(norwegian.get(english, "nothing")) if language == "no" else english
			if node.get("text") != meant:
				failed.append("%s: \"%s\" says \"%s\"" % [language, english, node.get("text")])
		var problem: String = norwegian[OriginalCopy.NONE] if language == "no" else OriginalCopy.NONE
		if screen._problem.text != problem % "tests":
			failed.append("%s: the wrong folder is refused with \"%s\"" % [language, screen._problem.text])
		var kept := ConfigFile.new()
		kept.load(RemakeOptions.path)
		if kept.get_value("REMAKE", "language", "") != language:
			failed.append("the language %s is not kept" % language)
	if not screen._asking.visible or screen._working.visible:
		failed.append("no way on after a wrong folder")
	screen._say_in("en")
	for time: Array in [[20.0, "Less than a minute left"], [70.0, "About a minute left"], [170.0, "About 3 minutes left"]]:
		if screen._time_left(time[0]) != time[1]:
			failed.append("%d seconds: \"%s\"" % [time[0], screen._time_left(time[0])])
	screen.free()
	# With only the sharp pictures left, here with nothing to draw them on, the game comes at once.
	screen = FirstScreen.new()
	root.add_child(screen)
	var on := [false]
	screen.done.connect(func() -> void: on[0] = true)
	screen.open_sharp()
	if screen._asking.visible or screen._stop.text != "Play now":
		failed.append("the sharp pictures' step does not offer to play")
	for frame in 600:
		if on[0]:
			break
		await process_frame
	if not on[0]:
		failed.append("the game does not come after the sharp pictures")
	screen.free()
	OriginalSharp._remove(OriginalSharp.folder())
	DirAccess.remove_absolute(RemakeOptions.path)
	if failed.is_empty():
		print("FIRST SCREEN OK")
	else:
		print("FIRST SCREEN FAIL\n  " + "\n  ".join(failed))
	quit(0 if failed.is_empty() else 1)

extends SceneTree

## The screen that asks for the player's copy (FirstScreen): every line of it in all the languages, a wrong
## folder refused in the one chosen, and the way back after a stopped import.
## It needs nothing of the original's.


func _initialize() -> void:
	var failed: Array[String] = []
	var lines := {}
	for language in GameText.LANGUAGES:
		lines[language] = GameText.interface_lines(language)
	for english: String in ["Back to the game", FirstScreen.AGAIN, OriginalCopy.NONE, OriginalCopy.NOT_NORDIC, OriginalCopy.NO_IMAGE, OriginalCopy.CUT_SHORT,
			OriginalImport.LACKS, OriginalImport.CANNOT_WRITE, "Disc images", FirstScreen.SMALL, FirstScreen.LEAVE, "Drawing the pictures …",
			"Play now", "Less than a minute left", "About a minute left", "About %d minutes left"]:
		for language: String in GameText.EDITIONS:
			if english.count("%") != str(lines[language].get(english, "%%%")).count("%"):
				failed.append("%s has not \"%s\"" % [language, english])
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
			var meant := str(lines[language].get(english, "nothing")) if language != "en" else english
			if node.get("text") != meant:
				failed.append("%s: \"%s\" says \"%s\"" % [language, english, node.get("text")])
		var problem: String = lines[language].get(OriginalCopy.NONE, OriginalCopy.NONE)
		if screen._problem.text != problem % "tests":
			failed.append("%s: the wrong folder is refused with \"%s\"" % [language, screen._problem.text])
		var title := "title_%s.webp" % language if language in ["sv", "da", "fi"] else "title.webp"
		if screen._title.texture == null or screen._title.texture.resource_path != FirstScreen.PICTURES + title:
			failed.append("%s has not its own title" % language)
		if screen._version.text != str(lines[language].get("Version %s", "Version %s")) % NewerVersion.current():
			failed.append("%s: the version is \"%s\"" % [language, screen._version.text])
		# Whatever it has to say, it keeps to the scroll.
		for told: Array in [[FirstScreen.FROM_YOURS, FirstScreen.POINT], [FirstScreen.AGAIN, FirstScreen.POINT], [FirstScreen.SMALL, FirstScreen.LEAVE]]:
			screen._write(screen._told, told[0])
			screen._write(screen._point, told[1])
			screen._say_in(language)
			for refused: String in [OriginalCopy.NONE, OriginalCopy.NOT_NORDIC, OriginalImport.CANNOT_WRITE]:
				screen._problem.text = lines[language].get(refused, refused) % "a folder with a rather long name, as they can be"
				for working in [false, true]:
					screen._working.visible = working
					await process_frame
					await process_frame
					var column: Control = screen._told.get_parent()
					var needs := column.get_combined_minimum_size().max(screen._working.get_combined_minimum_size()).max(screen._asking.get_combined_minimum_size())
					if needs.x > FirstScreen.ROOM.size.x or needs.y > FirstScreen.ROOM.size.y:
						failed.append("%s: \"%s\" with \"%s\" needs %s" % [language, told[0].left(20), refused, needs])
		screen._working.visible = false
		screen._write(screen._told, FirstScreen.FROM_YOURS)
		screen._write(screen._point, FirstScreen.POINT)
		screen._say_in(language)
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
	# Asked for from the Settings board, it leads back to the game too.
	screen = FirstScreen.new()
	root.add_child(screen)
	var back := [false]
	screen.done.connect(func() -> void: back[0] = true)
	screen.open_again()
	if screen._leave.text != "Back to the game" or not screen._asking.visible or screen._thread != null:
		failed.append("asked for again, the screen does not wait for a copy")
	screen._leave.pressed.emit()
	if not back[0]:
		failed.append("no way back to the game")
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

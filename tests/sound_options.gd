extends SceneTree

# FUN_0001f6c0 and FUN_0001f3a0: the sound options, the settings board's third tab: their steps, the cross, and setup.ini.
func _initialize() -> void:
	var failed := []
	SoundOptions.path = UserFiles.at("setup_test.ini")
	DirAccess.remove_absolute(SoundOptions.path)
	SoundOptions.load_file()
	var values := SoundOptions.values
	if values != {"effects": 80, "speech": 100, "music": 100, "clicks": true, "ticks": true}:
		failed.append("defaults %s" % str(values))

	var menu: Control = preload("res://src/view/ui/start_menu.gd").new()
	root.add_child(menu)
	await process_frame
	menu.open([], false)
	menu.click(Vector2(100, 285))
	var board: Control = menu.options
	if not board.visible:
		failed.append("board shut")
	board.show_tab("sound")
	if menu.help_place() != "SoundSieger":
		failed.append("the help opens at %s" % menu.help_place())

	# The lower arrow takes 5, the upper adds 5; both turn a switch over.
	var down := func(row: int) -> Vector2: return Vector2(425, board.ROW_Y + 36 * row + 12)
	var up := func(row: int) -> Vector2: return Vector2(425, board.ROW_Y + 36 * row + 2)
	menu.click(down.call(2))
	menu.click(down.call(2))
	menu.click(up.call(2))
	menu.click(up.call(0))
	if SoundOptions.values["music"] != 95 or SoundOptions.values["effects"] != 85:
		failed.append("steps %s" % str(SoundOptions.values))
	menu.click(up.call(3))
	menu.click(down.call(4))
	if SoundOptions.values["clicks"] or SoundOptions.values["ticks"]:
		failed.append("switches %s" % str(SoundOptions.values))
	var bus := AudioServer.get_bus_index("Music")
	# The music's gain, measured on the real game: a line from 1 at 100% to 0 at 47%.
	if bus < 0 or absf(AudioServer.get_bus_volume_db(bus) - linear_to_db(48.0 / 53.0)) > 0.01:
		failed.append("music bus")

	# A volume's name is no arrow.
	menu.click(Vector2(250, board.ROW_Y + 5))
	if SoundOptions.values["effects"] != 85:
		failed.append("a volume's name turned it")

	# Down to nothing: silent, and no lower.
	for _click in 22:
		menu.click(down.call(1))
	if SoundOptions.values["speech"] != 0 or not AudioServer.is_bus_mute(AudioServer.get_bus_index("Speech")):
		failed.append("speech %s" % str(SoundOptions.values))

	# The cross puts everything back and writes nothing.
	menu.click(board.CROSS.get_center())
	if board.visible or SoundOptions.values["music"] != 100 or not SoundOptions.values["ticks"] or FileAccess.file_exists(SoundOptions.path):
		failed.append("cross %s" % str(SoundOptions.values))

	# The tick keeps it, and it comes back from the file. The board opens at the tab it was left at.
	menu.click(Vector2(100, 285))
	menu.click(down.call(0))
	menu.click(up.call(3))
	menu.click(board.TICK.get_center())
	if board.visible or not FileAccess.file_exists(SoundOptions.path):
		failed.append("tick")
	SoundOptions.values = {"effects": 100, "speech": 100, "music": 100, "clicks": true, "ticks": true}
	SoundOptions.load_file()
	if SoundOptions.values["effects"] != 75 or SoundOptions.values["clicks"]:
		failed.append("file %s" % str(SoundOptions.values))

	# The switches silence their sounds, and the rest go to their buses.
	var voices := Voices.new()
	root.add_child(voices)
	await process_frame
	voices.play("change")
	if voices._shot.playing:
		failed.append("click played")
	SoundOptions.values["ticks"] = false
	voices.play("clock")
	if voices._shot.playing:
		failed.append("tick played")
	voices.play("message")
	if voices._shot.bus != "Effects" or voices._shot.stream == null:
		failed.append("effect")
	# The weather's voices each have a panned bus of their own, sent to Effects.
	voices.weather_beds(WeatherSounds.beds("transfer", 8, 2))
	var weather_bus := AudioServer.get_bus_index(voices._weather[0].bus)
	if not voices.weather_playing("wind", WeatherSounds.NOTE) or not voices.weather_playing("wind", WeatherSounds.LOW_NOTE) \
			or AudioServer.get_bus_send(weather_bus) != "Effects" or not AudioServer.get_bus_effect(weather_bus, 0) is AudioEffectPanner:
		failed.append("wind bed")
	# The bed fades out (0x7f1f0, 20 a tenth of a second) and then frees its voices.
	voices.weather_beds([])
	if voices.free_voices() == Voices.WEATHER_VOICES:
		failed.append("wind bed cut, not faded")
	for _tick in 5:
		voices.fade_tick()
	if voices.free_voices() != Voices.WEATHER_VOICES:
		failed.append("wind bed stopped")

	DirAccess.remove_absolute(SoundOptions.path)
	if SoundOptions.volume_db("music", 45) > -79.0 or absf(SoundOptions.volume_db("music", 100)) > 0.01:
		failed.append("music silent at 45%, full at 100%")
	print("SOUND OPTIONS OK" if failed.is_empty() else "SOUND OPTIONS FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

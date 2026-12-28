extends SceneTree

## The weather's sounds by screen, local wind and level (WeatherSounds, "Weather sounds" in
## notes/ghidra/menus-sound.md): the beds each screen loads and starts, its gulls and thunder, the
## lookout's storm bolts, and Game._ambience choosing the screen.

var failed: Array = []


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


## The voice given a sound that ends of itself (a one-shot) holds it until the voice is wanted again,
## so this asks what was started, not whether it is still heard: moveship.wav lasts 46 ms, and the
## transfer's redraw after it can take longer, so `weather_playing` found it over (issue #35).
func _started(voices: Voices, sound_name: String, note: int) -> bool:
	for on: Dictionary in voices._weather_on:
		if str(on.get("sound", "")) == sound_name and int(on.get("note", -1)) == note and not bool(on.get("fading", false)):
			return true
	return false


func _names(screen: String, wind: int, level: int, place := {}) -> Array[String]:
	return WeatherSounds.names(screen, wind, level, place)


## The beds left behind die away (0x7f1f0: from 127, seven ticks), as half a second of play does.
func _fade_out(voices: Voices) -> void:
	for _tick in 7:
		voices.fade_tick()


## random(n) answered from `values` in turn (then 0), for the town's choices.
func _rolls(values: Array) -> Callable:
	return func(n: int) -> int: return int(values.pop_front()) % n if not values.is_empty() else 0


func _initialize() -> void:
	# The chart plays only its clock.
	_expect(_names("chart", 16, 4).is_empty(), "the chart has no weather")
	# 0xcbb30 at sea (the transfer): the storm from 14, nothing under 2, both from level 2.
	_expect(_names("transfer", 14, 2) == ["storm"], "a transfer's storm at 14: %s" % str(_names("transfer", 14, 2)))
	_expect(_names("transfer", 13, 2) == ["wind"], "a transfer's breeze at 13")
	_expect(_names("transfer", 1, 2).is_empty(), "a transfer's calm under 2 is silent")
	_expect(_names("transfer", 2, 2) == ["wind"], "a transfer's breeze at 2")
	_expect(_names("transfer", 16, 1) == ["wind"] and _names("transfer", 0, 1) == ["wind"], "no storm or calm under level 2")
	var pair := WeatherSounds.beds("transfer", 8, 2)
	_expect(pair.size() == 2 and int(pair[0]["note"]) == 0x3c and int(pair[1]["note"]) == 0x38 and int(pair[0]["volume"]) == 100, "the bed is a pair at 0x3c and 0x38: %s" % str(pair))

	# The harbor: the coast whatever the wind, thunder in a storm, gulls but not in a storm.
	_expect(_names("harbor", 16, 2) == ["coast", "thunder"], "a stormy harbor: %s" % str(_names("harbor", 16, 2)))
	_expect(_names("harbor", 16, 1) == ["coast", "seagull"], "no storm under level 2: %s" % str(_names("harbor", 16, 1)))
	_expect(_names("harbor", 0, 2) == ["coast", "seagull"], "a calm harbor keeps its coast")
	var burning := WeatherSounds.beds("harbor", 8, 2, {"fire": true})
	_expect(burning.size() == 2 and str(burning[1]["sound"]) == "fire" and int(burning[1]["note"]) == 0x3c, "a fallen fort burns over the coast's low voice: %s" % str(burning))
	var ringing := WeatherSounds.beds("harbor", 8, 2, {"church": true})
	_expect(ringing.size() == 1 and int(ringing[0]["note"]) == 0x3c, "the bells hold the coast's low voice off")
	_expect(not WeatherSounds.gulls("harbor", 8, 2, {"church": true}), "no gulls while the bells ring")
	# The kontor loads the harbor's set but has no bolts.
	_expect(_names("kontor", 16, 2) == ["coast"], "a stormy kontor: %s" % str(_names("kontor", 16, 2)))

	# A battle: a port's is the coast whatever the wind; its fort burns from 80 damage.
	_expect(_names("battle", 16, 2, {"port": true}) == ["coast"], "a port's battle in a storm is the coast")
	var fort := WeatherSounds.beds("battle", 8, 2, {"port": true, "fire": true})
	_expect(fort.size() == 3 and str(fort[2]["sound"]) == "fire" and int(fort[2]["volume"]) == 96, "the fort's fire at 96: %s" % str(fort))
	_expect(_names("battle", 15, 2) == ["storm"] and _names("battle", 1, 2).is_empty() and _names("battle", 8, 2) == ["wind"], "a sea battle's weather")

	# The fleet's lookout: storm, then a harbor on its cell, then the calm, then the wind.
	_expect(_names("lookout", 16, 2, {"harbor": true}) == ["storm"], "the storm comes before the harbor, with no gulls and no bolts")
	_expect(_names("lookout", 16, 2) == ["storm", "thunder"], "a storm at sea has its bolts: %s" % str(_names("lookout", 16, 2)))
	_expect(_names("lookout", 0, 2, {"harbor": true}) == ["coast", "seagull"], "a calm at a harbor is the coast")
	_expect(_names("lookout", 0, 2).is_empty(), "a calm at sea is silent")
	_expect(_names("lookout", 8, 2) == ["wind"], "the wind at sea, no gulls")
	var left_right := WeatherSounds.beds("lookout", 8, 2, {"x": 7})
	_expect(int(left_right[0]["note"]) == 0x38 + 2 and int(left_right[1]["note"]) == 0x38 + 4 and int(left_right[0]["pan"]) == 0 and int(left_right[1]["pan"]) == 0xffff,
		"the pair by the map's x: %s" % str(left_right))
	# The port's lookout: the calm's coast at 40, then the storm, then the coast.
	var still := WeatherSounds.beds("lookout", 1, 2, {"port": true})
	_expect(still.size() == 2 and str(still[0]["sound"]) == "coast" and int(still[0]["volume"]) == 40, "a calm port is the coast at 40: %s" % str(still))
	_expect(_names("lookout", 15, 2, {"port": true}) == ["storm"], "a stormy port, no bolts")
	_expect(_names("lookout", 8, 2, {"port": true}) == ["coast", "seagull"] and int(WeatherSounds.beds("lookout", 8, 2, {"port": true})[0]["volume"]) == 100, "a port's coast")
	_expect(_names("lookout", 1, 1, {"port": true}) == ["coast", "seagull"] and int(WeatherSounds.beds("lookout", 1, 1, {"port": true})[0]["volume"]) == 100, "no calm under level 2")

	# The town: its land by kind, the stream, thunder in a storm.
	_expect(_names("town", 8, 2, {"kind": 2}) == ["jungle"] and _names("town", 8, 2, {"kind": 4}) == ["mountain"] and _names("town", 8, 2, {"kind": 5}) == ["forest"] and _names("town", 8, 2, {"kind": 0}) == ["meadow"], "the land by kind")
	_expect(_names("town", 15, 2, {"kind": 1, "stream": true}) == ["meadow", "stream", "thunder"], "a stormy town by water: %s" % str(_names("town", 15, 2, {"kind": 1, "stream": true})))
	# 0x1377d0: the town's one-shots, chosen once a visit, by kind and water.
	var farm := WeatherSounds.town_set(0, true, _rolls([0, 0, 0, 0]))
	_expect(farm == {0xb: "toat1", 0xf: "bird6", 0xc: "dog", 0x11: "pig", 0x12: "horse", 0x13: "cow2"}, "a farm town by water: %s" % str(farm))
	var dry_farm := WeatherSounds.town_set(0, false, _rolls([1, 1, 1]))
	_expect(dry_farm == {0xf: "bird5", 0xc: "dog", 0x11: "cock", 0x12: "goose", 0x13: "cow1"}, "a dry farm town: %s" % str(dry_farm))
	var works := WeatherSounds.town_set(1, true, _rolls([2, 0]))
	_expect(works == {0xb: "duck", 0xc: "dog", 0x11: "saw", 0x12: "knock1", 0x13: "dog"}, "a kind-1 town's pond and works: %s" % str(works))
	var jungle := WeatherSounds.town_set(2, false, _rolls([1, 0]))
	_expect(jungle == {0xd: "bird7", 0xc: "dog", 0x11: "knock2", 0x12: "knock2", 0x13: "dog"}, "a jungle town: %s" % str(jungle))
	var wood := WeatherSounds.town_set(5, false, _rolls([0, 1]))
	_expect(wood.get(0xe) == "bird3" and wood.get(0xf) == "bird5" and not wood.has(0xd), "a forest town's birds: %s" % str(wood))
	var hills := WeatherSounds.town_set(4, false, _rolls([0, 0]))
	_expect(hills.get(0xf) == "bird6" and hills.get(0x10) == "partridg", "a mountain town's birds: %s" % str(hills))
	# 0x137e30: a cell with no lot runs the chain from random(6), a link that fails handing on.
	var dog := WeatherSounds.town_shot(3, 0, false, farm, false, _rolls([2, 0, 1, 0x4f]))
	_expect(dog == WeatherSounds.layer("dog", 0x3b, 0x30, 0), "the chain's first link, the dog: %s" % str(dog))
	var bird := WeatherSounds.town_shot(3, 0, false, farm, false, _rolls([0, 1, 0, 0]))
	_expect(bird == WeatherSounds.layer("bird6", 0x3c, 0x7f, 0xffff), "past the pond and the other birds to 0xf, at 0x3c: %s" % str(bird))
	var pond := WeatherSounds.town_shot(3, 0, true, farm, false, _rolls([0, 1, 0, 0]))
	_expect(str(pond.get("sound", "")) == "toat1" and int(pond["note"]) == 0x3d, "the pond by water: %s" % str(pond))
	_expect(WeatherSounds.town_shot(3, 1, false, works, false, _rolls([0, 1])).is_empty(), "a kind-1 town past the dog: nothing")
	var site := WeatherSounds.town_shot(1, 1, false, works, false, _rolls([0, 2, 0, 0]))
	_expect(site == WeatherSounds.layer("dog", 0x3d, 0x7f, 0xffff), "a site's works, slot 0x13: %s" % str(site))
	_expect(str(WeatherSounds.town_shot(2, 1, false, works, false, _rolls([0, 0])).get("sound", "")) == "saw", "a second site's works")
	var bang := WeatherSounds.town_shot(0, 1, false, works, true, _rolls([0, 49, 3, 4]))
	_expect(bang == WeatherSounds.layer("thunder", 0x2e, 23), "thunder over a free lot: %s" % str(bang))
	_expect(WeatherSounds.town_shot(0, 1, false, works, true, _rolls([0, 50])).is_empty() and WeatherSounds.town_shot(0, 1, false, works, false).is_empty(), "thunder half the time, in a storm only")
	# 0xc65b0: the yard's state is 0 (at work) only with a yard and a hull over 1.
	_expect(World.yard_busy({"has_shipyard": true, "yard_work": {"brig": 2}}) and not World.yard_busy({"has_shipyard": true, "yard_work": {"brig": 1}}) \
		and not World.yard_busy({"yard_work": {"brig": 2}}), "a yard at work")

	# The mixer: the lookout's pair plays at its notes, and the beds wanted stop the rest.
	var voices := Voices.new()
	root.add_child(voices)
	await process_frame
	voices.weather_beds(WeatherSounds.beds("lookout", 8, 2, {"x": 7}))
	_expect(voices.weather_playing("wind", 0x3a) and voices.weather_playing("wind", 0x3c) and voices.free_voices() == 4, "the pair plays")
	var low := -1.0
	for index in Voices.WEATHER_VOICES:
		if voices._weather[index].playing and int(voices._weather_on[index].get("note", 0)) == 0x3a:
			low = voices._weather[index].pitch_scale
	_expect(absf(low - pow(2.0, -2.0 / 12.0)) < 0.001, "note 0x3a is two semitones down: %f" % low)
	voices.weather_beds(WeatherSounds.beds("harbor", 8, 2))
	_expect(not voices.weather_playing("wind") and voices.weather_playing("coast", 0x3c) and voices.weather_playing("coast", 0x38), "the harbor's beds replace the lookout's")
	# 0x7f1f0: a bed no longer wanted fades by 20 a tenth of a second and stops at 0x15 or under;
	# while it fades its voice is not free.
	_expect(voices.weather_fading("wind") and voices.free_voices() == 2, "the lookout's pair fades: %d free" % voices.free_voices())
	voices.weather_beds([])
	voices.fade_tick()
	var level := -1
	for on: Dictionary in voices._weather_on:
		if str(on.get("sound", "")) == "coast":
			level = int(on.get("level", -1))
	_expect(level == 80 and voices.free_voices() == 2, "a tick takes 20: %d" % level)
	for _tick in 4:
		voices.fade_tick()
	_expect(voices.free_voices() == Voices.WEATHER_VOICES, "no beds, no voices half a second on")
	# The lookout's close cuts (0xb1c70).
	voices.weather_beds(WeatherSounds.beds("lookout", 8, 2, {"x": 7}))
	voices.weather_beds([], true)
	_expect(voices.free_voices() == Voices.WEATHER_VOICES, "the lookout's pair cut")
	# The bells stop the low coast by fading it (0xcc180); a one-shot stops at once. A bed still
	# fading counts as playing, so it is not started again until it has died away (0x82a10, 0xcc0e0).
	voices.weather_beds(WeatherSounds.beds("harbor", 8, 2))
	voices.weather_shot("dog", 0x3c, 100)
	voices.weather_stop("dog")
	voices.weather_stop("coast", WeatherSounds.LOW_NOTE)
	_expect(not voices.weather_playing("dog") and voices.weather_fading("coast") and voices.weather_playing("coast", 0x3c) and voices.free_voices() == 4, "the low coast fades, the dog is cut")
	voices.weather_beds(WeatherSounds.beds("harbor", 8, 2))
	_expect(voices.free_voices() == 4 and not voices.weather_playing("coast", 0x38), "the low coast waits for its fade")
	for _tick in 5:
		voices.fade_tick()
	voices.weather_beds(WeatherSounds.beds("harbor", 8, 2))
	_expect(voices.weather_playing("coast", 0x38), "and then comes back")
	voices.weather_quiet()
	# The harbor set's one-shots (0xcc6a0..0xcc790): the sink always, moveship and next with clicks.
	var clicks: bool = SoundOptions.values["clicks"]
	SoundOptions.values["clicks"] = false
	_expect(not voices.harbor_shot("moveship") and not voices.harbor_shot("state") and voices.harbor_shot("sink"), "without clicks only the sink")
	SoundOptions.values["clicks"] = true
	_expect(voices.harbor_shot("moveship") and _started(voices, "moveship", 0x3c) and voices.harbor_shot("state"), "moveship and next with clicks")
	SoundOptions.values["clicks"] = clicks
	voices.weather_quiet()
	# The bells have rung this hour, so they keep out of the count.
	WeatherSounds._bell_hour = int(Time.get_time_dict_from_system()["hour"])
	# The timers: the town's cells (0x137e30) on free voices only, the harbor's wharf only at work,
	# the gulls but not in a storm.
	seed(7)
	var timers := WeatherSounds.new()
	for _second in 12:
		timers.run(1.01, voices, "town", 15, 2, {"kind": 1}, func(_cell: int) -> int: return 3)
	_expect(voices.weather_playing("dog") and not voices.weather_playing("thunder"), "a kind-1 town's land is the dog, no thunder")
	voices.weather_quiet()
	for _second in 12:
		timers.run(1.01, voices, "town", 15, 2, {"kind": 1}, func(_cell: int) -> int: return 1)
	_expect((voices.weather_playing("saw") or voices.weather_playing("knock1")) and not voices.weather_playing("thunder"), "its sites' works")
	voices.weather_quiet()
	for _second in 12:
		timers.run(1.01, voices, "town", 15, 2, {"kind": 1}, func(_cell: int) -> int: return 0)
	_expect(voices.weather_playing("thunder"), "thunder over the town's free lots in a storm")
	voices.weather_quiet()
	seed(11)
	for _second in 40:
		timers.run(1.01, voices, "harbor", 16, 2, {})
	_expect(not voices.weather_playing("saw") and not voices.weather_playing("knock1"), "an idle yard is silent")
	voices.weather_quiet()
	for _second in 40:
		timers.run(1.01, voices, "harbor", 16, 2, {"building": true})
	_expect(voices.weather_playing("saw") or voices.weather_playing("knock1"), "a yard at work saws or knocks")
	timers.run(0.01, voices, "harbor", 16, 2, {})
	_expect(not voices.weather_playing("saw") and not voices.weather_playing("knock1"), "the work done, the wharf stops (0xcc470)")
	voices.weather_quiet()
	# The kontor's gulls are the harbor's, without its dog and wharf (whose one-shots would fill the
	# voices here, where no sound ever ends).
	for _second in 30:
		timers.run(1.01, voices, "kontor", 16, 2)
	_expect(not voices.weather_playing("seagull"), "no gulls in a storm")
	for _second in 30:
		timers.run(1.01, voices, "kontor", 8, 2)
	_expect(voices.weather_playing("seagull") and not voices.weather_playing("dog"), "the kontor's gulls, no dog")
	voices.queue_free()

	# The game: the screen in front chooses, and the lookout's bolts only in a storm at sea.
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var world: World = game.world
	# Past the start menu and the opening news, as a game in play.
	if game._start_menu != null:
		game._start_menu.visible = false
	game._report.visible = false
	game._news_box.visible = false
	world.difficulty = 2
	world.wind_strength = 8
	game._show_harbor(game.current_port_id)
	game._ambience()
	_expect(game.voices.weather_playing("coast", 0x3c), "the harbor's coast plays: %s %s" % [str(game._weather_screen()), str(game.voices._weather_on)])
	# 0xc72e1..0xc73b7: with no storm, seven birds fly over the harbor, each in its own box.
	var flock: PixelBirds = game.harbor._birds
	_expect(flock != null and flock.running and flock.birds.size() == 7 and not game.harbor._bolts.running, "a calm harbor's seven birds fly")
	if flock != null and flock.birds.size() == 7:
		var inside := true
		for one in flock.birds:
			var box: Rect2i = one["box"]
			inside = inside and int(one["x"]) >= box.position.x and int(one["x"]) <= box.end.x and int(one["y"]) >= box.position.y and int(one["y"]) <= box.end.y
		_expect(inside and flock.birds[6]["box"] == Rect2i(0xfa, 0x4b, 0x140 - 0xfa, 0x78 - 0x4b), "the birds start in their boxes")
	# The board's rebuild within the visit keeps them (1.3 makes them once, 0xc7020).
	game.harbor._signature = ""
	game.harbor.refresh(game.world, game.current_port_id)
	_expect(game.harbor._birds == flock and flock.get_parent() != null, "the harbor's rebuild made new birds")
	world.wind_strength = 40
	game._show_chart()
	game._ambience()
	_expect(game.voices.free_voices() == Voices.WEATHER_VOICES or not game.voices.weather_playing("coast"), "the chart stops the harbor's beds")
	game._show_harbor(game.current_port_id)
	game.harbor.refresh(world, game.current_port_id)
	game._ambience()
	_expect(game.harbor._storm and game.harbor._bolts.running, "a stormy harbor's bolts run")
	_expect(not game.harbor._birds.running, "a stormy harbor has no birds")
	var port := world.port_by_id(game.current_port_id)
	# The harbor's song (0xcbf40): 6 for a port of cotton, slaves, spices, coffee, tobacco, sugar,
	# ivory or carpets among its first two products, else 5.
	_expect(Jukebox.harbor_song(world, {"produces": ["metal", "coffee"]}) == 6 and Jukebox.harbor_song(world, {"produces": ["metal", "food", "coffee"]}) == 5, "the harbor's songs by its products")
	_expect(game.jukebox.current == Jukebox.harbor_song(world, port) and game.jukebox.is_playing(), "the harbor asks its song: %d" % game.jukebox.current)
	# "Grafikk: ny" draws the same bolts over its 3D harbor.
	var look := GraphicsOptions.scenes
	GraphicsOptions.scenes = true
	game.harbor._signature = ""
	game.harbor.refresh(world, game.current_port_id)
	_expect(game.harbor._storm and game.harbor._bolts.shown and game.harbor._bolts.art != null and game.harbor._bolts.art.get_size() == Vector2(124, 73), "the new look's harbor draws the bolts")
	GraphicsOptions.scenes = look
	game.harbor._signature = ""
	game.harbor.refresh(world, game.current_port_id)
	# The transfer: its song 12 unless in a storm at its spot (0xaed58); the harbor's stopped first.
	var docked := ""
	for fleet: Dictionary in world.fleets:
		if str(fleet.get("port_id", "")) == game.current_port_id:
			docked = str(fleet["id"])
	if docked == "":
		game._on_buy_ship("brig", true)
		docked = str(game.harbor.selected_fleet)
	game._show_transfer(docked)
	game._ambience()
	_expect(game._transfer_open and game.jukebox.current == -1, "no transfer song in a storm: %d" % game.jukebox.current)
	game._close_modal()
	game._ambience()
	_expect(game.jukebox.current == Jukebox.harbor_song(world, port), "back in the harbor its song again")
	# The kontor asks the harbor's song again (0x10f449).
	game._office_open = true
	game._ambience()
	_expect(game.jukebox.current == Jukebox.harbor_song(world, port) and game._music_key.begins_with("kontor"), "the kontor's song")
	game._office_open = false
	game._ambience()
	# From the chart a stormy transfer is silent: the chart's ways into a screen stop the song (0xf2130).
	game._show_chart()
	game._ambience()
	game.jukebox.request(1)
	game._show_transfer(docked)
	game._ambience()
	_expect(game.jukebox.current == -1, "a stormy transfer from the chart stops its song: %d" % game.jukebox.current)
	# The chart's loop (0x9b3b1) does not run under the transfer, so no main song starts there.
	game._chart_music()
	_expect(game.jukebox.current == -1 and not game.jukebox.is_playing(), "the chart's main song stays out of a stormy transfer: %d" % game.jukebox.current)
	game._close_modal()
	game._show_harbor(game.current_port_id)
	game._ambience()
	world.wind_strength = 8
	game._show_transfer(docked)
	game._ambience()
	_expect(game.jukebox.current == Jukebox.TRANSFER, "the transfer's song: %d" % game.jukebox.current)
	# Its arrows click "next" (0xae460) and leave the song; a ship moved across sounds moveship and
	# not "change" (0xadf96); the harbor's fleet arrows click "next" too (0xc6fd8).
	var clicks_on: bool = SoundOptions.values["clicks"]
	SoundOptions.values["clicks"] = true
	game.voices.weather_quiet()
	game._market._transfer_step(1, "")
	# Read before _ambience: state.wav lasts 46 ms, and once it has ended the wind may take its voice.
	var clicked := _started(game.voices, "state", 0x3c)
	game._ambience()
	_expect(clicked, "a side's arrow clicks next")
	_expect(game.jukebox.current == Jukebox.TRANSFER and game.jukebox.is_playing(), "a side's arrow keeps the song: %d" % game.jukebox.current)
	game.voices.weather_quiet()
	game.voices._shot.stream = null
	game._on_transfer(Commands.MoveShip.new(docked, 0, ""))
	_expect(_started(game.voices, "moveship", 0x3c) and game.voices._shot.stream == null, "a ship moved across: moveship, no change (%s, %d ships)" % ["" if game.voices._shot.stream == null else game.voices._shot.stream.resource_path.get_file(), (world.fleet_by_id(docked).get("ships", []) as Array).size()])
	# A wreck at damage 100 on either side sinks with sink.wav as the transfer closes (0xaddbb).
	# A copy of a side's ship is the wreck, so the scrapping leaves the test's fleets as they were.
	var side_ships: Array = world.fleet_by_id(str(game._market.transfer_fleet_ids()[0]))["ships"]
	var wreck: Dictionary = (side_ships[0] as Dictionary).duplicate(true)
	wreck["damage"] = 100
	side_ships.append(wreck)
	game.voices.weather_quiet()
	game._close_modal()
	_expect(game.voices.weather_playing("sink", 0x3c), "a wreck sinks as the transfer closes")
	side_ships.erase(wreck)
	# Issue #25: the player's own close (the board's exit) lets each wreck go down first, a sink.wav
	# each (0xaddbb), the slot's picture a row lower every tenth of a second for 0x24 steps (0xcca00),
	# and closes once none sinks (0xade20); a key ends the wait (0x7b900).
	var was_paused := world.paused
	world.paused = true
	# The game's own frames run in the waits: the month's Chronik is not due in them.
	game._chronicle_month = world.year * 12 + world.month
	game._chronicle_humans = []
	for skip in [false, true]:
		game._show_harbor(game.current_port_id)
		var crewed: Array = world.fleets.filter(func(f: Dictionary) -> bool: return str(f.get("port_id", "")) == game.current_port_id and not (f.get("ships", []) as Array).is_empty())
		game._show_transfer(str(crewed[0]["id"]))
		var shown_ships: Array = world.fleet_by_id(str(game._market.transfer_fleet_ids()[0])).get("ships", [])
		var wrecks: Array = []
		for copy in 2:
			var sunk_one: Dictionary = (shown_ships[0] as Dictionary).duplicate(true)
			sunk_one["damage"] = 100
			shown_ships.append(sunk_one)
			wrecks.append(sunk_one)
		game._market.refresh_transfer(world)
		game.voices.weather_quiet()
		game._market.closed.emit()
		var sinks: int = game.voices._weather_on.filter(func(on: Dictionary) -> bool: return str(on.get("sound", "")) == "sink").size()
		_expect(game._transfer_open and game._wrecks_sinking and game._market.sinking() and sinks == 2,
			"the exit lets the two wrecks go down first, a sink each (%s, %d)" % [game._transfer_open, sinks])
		var started := Time.get_ticks_msec()
		if skip:
			await create_timer(0.3).timeout
			var key := InputEventKey.new()
			key.keycode = KEY_SPACE
			key.pressed = true
			game._input(key)
		while game._transfer_open and Time.get_ticks_msec() - started < 6000:
			await process_frame
		var took: float = (Time.get_ticks_msec() - started) / 1000.0
		_expect(not game._transfer_open and not game._wrecks_sinking and (took < 1.0 if skip else took > 3.4),
			"%s: the transfer closes after %.1f s" % ["a key ends the wait" if skip else "the wrecks have gone down", took])
		for sunk_one in wrecks:
			shown_ships.erase(sunk_one)
	# Issue #47: a scuttled ship (0xadc00, after the yes) sinks with sink.wav (0xadc74) and its slot's
	# picture goes down (0xcc880 at 0xadca1) while the board runs on; the ship is gone at once, and a
	# redraw of the board keeps it going down. An empty copy of a side's ship is scuttled.
	game._show_harbor(game.current_port_id)
	var manned: Array = world.fleets.filter(func(f: Dictionary) -> bool: return str(f.get("port_id", "")) == game.current_port_id and not (f.get("ships", []) as Array).is_empty())
	game._show_transfer(str(manned[0]["id"]))
	var scuttle_id := str(game._market.transfer_fleet_ids()[0])
	var scuttle_ships: Array = world.fleet_by_id(scuttle_id)["ships"]
	var hulk: Dictionary = (scuttle_ships[0] as Dictionary).duplicate(true)
	hulk["crew"] = 0
	hulk["cargo"] = {}
	scuttle_ships.append(hulk)
	game._market.refresh_transfer(world)
	var slot_at: Vector2 = (game._market._tr_ship_buttons[0][scuttle_ships.size() - 1] as Control).position
	game.voices.weather_quiet()
	var scuttle := Commands.SinkShip.new(scuttle_id, scuttle_ships.size() - 1)
	game._on_transfer(scuttle)
	game._on_transfer(scuttle)
	var sinker: Dictionary = game._market._sinkers[0] if not game._market._sinkers.is_empty() else {}
	_expect(game.voices.weather_playing("sink", 0x3c) and not scuttle_ships.has(hulk) and game._transfer_open and game._market.sinking() and not sinker.is_empty()
		and Vector2(sinker["at"]) == slot_at, "a scuttled ship sinks: the sound, the ship gone, its slot's picture going down on the open board")
	game._market.refresh_transfer(world)
	var node: TextureRect = game._market._sinkers[0]["node"] if game._market.sinking() else null
	_expect(node != null and is_instance_valid(node) and node.visible and node.get_parent() == game._market._fit, "a redraw of the board keeps the scuttled ship going down")
	await create_timer(0.75).timeout
	node = game._market._sinkers[0]["node"] if game._market.sinking() else null
	_expect(node != null and node.size.y < 40.0 and node.size.y > 20.0 and node.position.y > slot_at.y, "it goes down a row a tenth of a second (%s)" % (str(node.size) if node != null else "gone"))
	var going := Time.get_ticks_msec()
	while game._market.sinking() and Time.get_ticks_msec() - going < 5000:
		await process_frame
	_expect(not game._market.sinking() and game._transfer_open, "it has gone down after 3.6 s and the board stays open")
	game._close_modal()
	world.paused = was_paused
	world.reports.clear()
	game._report.visible = false
	game._news_box.visible = false
	world.wind_strength = 40
	game._ambience()
	game.voices.weather_quiet()
	game.harbor.stepped.emit()
	_expect(_started(game.voices, "state", 0x3c), "the harbor's arrows click next")
	SoundOptions.values["clicks"] = clicks_on
	# The town plays its land's bed, and in the storm its timer asks the town's cells.
	game._show_plots()
	game._ambience()
	_fade_out(game.voices)
	for _frame in 3:
		game._ambience()
	var land := str(WeatherSounds.TOWN_BEDS.get(world.town_kind(world.port_by_id(game.current_port_id)), "meadow"))
	_expect(game.voices.weather_playing(land, 0x3c) and not game.voices.weather_playing("coast"), "the town's %s: %s" % [land, str(game.voices._weather_on)])
	_expect(game.jukebox.current == Jukebox.TOWN, "the town's song: %d" % game.jukebox.current)
	_expect(not game.harbor._bolts.running, "the harbor's bolts stop off the harbor")
	_expect(not game.harbor._birds.running, "the harbor's birds stop off the harbor")
	# Issue #25: the harbor's way into the kontor fades every voice, a one-shot too (0xc9382 →
	# 0x82b90), and the kontor takes its own at once; its close fades them again, and the harbor
	# waits for silence before its set comes again (0x10f570, 0xc93d8 → 0x82be0).
	world.wind_strength = 8
	game._show_harbor(game.current_port_id)
	game._ambience()
	_fade_out(game.voices)
	game._ambience()
	_expect(game.voices.weather_playing("coast"), "the harbor's coast before the kontor: %s" % str(game.voices._weather_on))
	game.voices.harbor_shot("sink")
	game._open_modal()
	game._reshow_office()
	game._ambience()
	_expect(game.voices.weather_fading("sink") and game.voices.weather_fading("coast") and not game._weather_hush,
		"the way into the kontor fades every voice, the one-shot too, and waits for nothing: %s" % str(game.voices._weather_on))
	_fade_out(game.voices)
	game._ambience()
	_expect(game.voices.weather_playing("coast"), "the kontor's coast: %s" % str(game.voices._weather_on))
	# 0x110403 then 0x110a14: a kontor fleet arrow plays "next" twice, each on a voice of its own.
	var moored: Array = world.fleets.filter(func(f: Dictionary) -> bool: return str(f.get("port_id", "")) == game.current_port_id)
	var second: Dictionary = (moored[0] as Dictionary).duplicate(true) if not moored.is_empty() else {}
	second["id"] = "fleet-kontor-second"
	world.fleets.append(second)
	game.selected_fleet_id = str(moored[0]["id"]) if not moored.is_empty() else ""
	game._reshow_office()
	var nexts := [0]
	game._market.stepped.connect(func() -> void: nexts[0] += 1)
	var arrow: TextureButton = null
	for child in game._market._fit.get_children():
		if child is TextureButton and (child as TextureButton).tooltip_text == "Next fleet" and not (child as TextureButton).disabled:
			arrow = child
	if arrow != null:
		arrow.pressed.emit()
	world.fleets.erase(second)
	_expect(arrow != null and nexts[0] == 2, "a kontor fleet arrow plays next twice (%d, %d fleets moored)" % [nexts[0], moored.size()])
	game._close_modal()
	game._ambience()
	_expect(game._weather_hush and not game.voices.weather_playing("coast"), "back in the harbor its set waits for silence: %s" % str(game.voices._weather_on))
	_fade_out(game.voices)
	game._ambience()
	_expect(not game._weather_hush and game.voices.weather_playing("coast"), "then the harbor's set comes again: %s" % str(game.voices._weather_on))
	# The harbor's way into the book fades its sounds (0xc96f9) and the book takes none (0x115fd0);
	# back in the harbor its set waits for silence (0xc9749), which the silent book has left.
	game._show_info("ships", "")
	game._ambience()
	_expect(game.voices.weather_fading("coast") and not game._weather_hush, "the way into the book fades the harbor's coast: %s" % str(game.voices._weather_on))
	_fade_out(game.voices)
	for i in 4:
		game._ambience()
	_expect(not game.voices.weather_playing("coast") and not game.voices.weather_playing("seagull"), "the book over the harbor is silent: %s" % str(game.voices._weather_on))
	# The book left nothing playing, so the wait for silence is over at once.
	game._close_modal()
	game._ambience()
	_expect(game.voices.weather_playing("coast"), "back from the book the harbor's set comes again: %s" % str(game.voices._weather_on))
	# A berthed fleet's board: the coast in a breeze; when the wind turns a storm, the board's
	# picture and its sounds turn together, and a fleet in port has no bolts.
	world.wind_strength = 8
	game._show_harbor(game.current_port_id)
	game._on_buy_ship("brig", true)
	var berthed := str(game.harbor.selected_fleet)
	game._show_chart()
	game.selected_fleet_id = berthed
	game._show_fleet_card()
	game._ambience()
	_fade_out(game.voices)
	game._ambience()
	_expect(berthed != "" and game.voices.weather_playing("coast") and not game.voices.weather_playing("storm"), "a berthed fleet's board in a breeze is the coast: %s" % str(game.voices._weather_on))
	world.wind_strength = 40
	game._fleet_card.show_fleet(world, berthed)
	game._ambience()
	_fade_out(game.voices)
	game._ambience()
	_expect(game.voices.weather_playing("storm") and not game.voices.weather_playing("coast") and not game._fleet_card.view.bolts.running,
		"a berthed fleet's board in a storm: the storm, no bolts")
	game._fleet_card.visible = false
	game.voices.weather_quiet()
	var view = load("res://src/view/map/fleet_view.gd").new()
	root.add_child(view)
	var at_sea := {"id": "test", "ships": [], "anchor": Vector2(84, 84)}
	view.show_view(world, at_sea)
	_expect(view.bolts.running and bool(view.sound_place.get("harbor", true)) == false and int(view.sound_place.get("wind", 0)) == 16, "the lookout's bolts at sea in a storm: %s" % str(view.sound_place))
	# A bolt flashes with its thunder (0xcdf50): five in a hundred, a try a second.
	_expect(view.bolts.art != null and view.bolts.art.get_size() == Vector2(64, 24), "the lookout's bolts' art")
	seed(3)
	for _try in 600:
		view.bolts._process(0.1)
		if view.bolts.flashing():
			break
	_expect(view.bolts.flashing() and game.voices.weather_playing("thunder"), "a bolt flashes with thunder")
	view.show_port(world, world.port_by_id(game.current_port_id))
	_expect(not view.bolts.running and bool(view.sound_place.get("port", false)), "no bolts on a port's board")
	world.difficulty = 1
	view.show_view(world, at_sea)
	_expect(not view.bolts.running, "no bolts under level 2")
	var town := world.port_by_id(game.current_port_id)
	var kinds := {}
	for cell in 50:
		kinds[world.town_cell_kind(town, cell)] = true
	_expect(kinds.has(3) and (kinds.has(0) or kinds.has(1)), "the town's cells: %s" % str(kinds.keys()))

	print("WEATHER SOUNDS OK" if failed.is_empty() else "WEATHER SOUNDS FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

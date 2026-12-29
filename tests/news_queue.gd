extends SceneTree

# The small news's queue and its large boards, read in 1.3 on 2026-12-18 (notes/ghidra/screens.md,
# "Closing boards"; TODO "Closing boards"): the kinds 0xd5d70 puts on a large board wait and drop
# like the small news and open the fleet's card after the board (0xc1af0, 0xf7430); a news with no
# fleet goes (0xc1b9b); the sight news counts as its board opens (0xd57fd); the arrival tells an
# ordered fleet [ZielVoll] (0x8dca0, 0xc1c17..0xc1c91); the escort takes the first free slot
# (0xef610); [Aufgehalten] names its holder and takes the waiting sight news of it (0x8e0e0,
# 0xd51d0, 0x8fe07); the close's [HafenAnlaufen] help (0xd60db..0xd615d); the chart's set-up after
# a battle and the town boards (0xc23e0); the hold steps' change sound (0xc7740..0xc7dd0); the
# lookout's birds (0xcda00, 0xcddf0, 0xcdb10); the harbor's ship board arrows (0xc6f70); and the
# round end at a human's round end (0x8f5f0, 0x8f200).
const FLEET_VIEW := preload("res://src/view/map/fleet_view.gd")

var failed := []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _played(game: Node) -> String:
	var shot: AudioStreamPlayer = game.voices._shot
	return "" if shot.stream == null else shot.stream.resource_path.get_file()


func _initialize() -> void:
	SoundOptions.path = UserFiles.at("news_queue_setup.ini")
	DirAccess.remove_absolute(SoundOptions.path)
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	for _i in 4:
		await process_frame
	var world: World = game.world
	world.has_chronicle = false
	game._chronicle_month = world.year * 12 + world.month
	world.reports.clear()
	world.first_tips.clear()
	game._first_help.active = false
	game._first_help.visible = false
	if game._chronicle != null and game._chronicle.visible:
		game._chronicle.close()
	game._show_chart()
	await process_frame
	SoundOptions.values["clicks"] = true
	if world.fleets.is_empty():
		game._show_harbor("portsmouth")
		await process_frame
		game._on_buy_ship("brig", true)
		await process_frame
		game._show_chart()
		await process_frame
	_check(not world.fleets.is_empty(), "no fleet")
	if world.fleets.is_empty():
		_finish()
		return
	var fleet: Dictionary = world.fleets[0]
	var fleet_id := str(fleet["id"])
	world.paused = true
	game._close_boards()

	# --- A fleet's news on a large board (0xd5d70), kind 0x13 [VVerpflegung]. -------------------
	world.fleet_board(fleet, ["news", "VVerpflegung"], "bad", "escrb03", 0x13)
	var board: Dictionary = world.reports.back()
	_check(int(board.get("news_code", 0)) == 0x13 and str(board.get("fleet_id", "")) == fleet_id and int(board.get("nation", -1)) == world.human_nation, "the large board's news has no kind, fleet or nation: %s" % str(board))
	_check(NewsBox.is_queued(board) and not NewsBox.is_note(board), "the large board's news is not queued, or is small")
	_check(world.first_tips.is_empty(), "[Verhungern1] came where the news was made")
	game._present_report()
	await process_frame
	_check(game._news_holds() and not game._note_up(), "the fleet's large board did not hold the screen")
	_check(not (game._fleet_card != null and game._fleet_card.visible), "the fleet's card opened before its large board")
	game._dismiss_report()
	_check(game._fleet_card != null and game._fleet_card.visible and game._fleet_card.fleet_id == fleet_id, "the fleet's card did not open after its large board")
	_check("Verhungern1" in world.first_tips, "[Verhungern1] did not come after the board: %s" % str(world.first_tips))
	world.first_tips.clear()
	game._close_boards()
	# Another nation's goes unshown (0xc1bdd), and it waits behind a port's card (0xc1b36).
	world.fleet_board(fleet, ["news", "VSturm"], "bad", "escrb02", 0xf)
	world.reports.back()["nation"] = world.human_nation + 1
	_check(world.note_dropped(world.reports.back()), "another nation's large board was not dropped")
	world.reports.clear()
	game._show_port_info(str(world.ports[0]["id"]))
	world.fleet_board(fleet, ["news", "VSturm"], "bad", "escrb02", 0xf)
	await process_frame
	await process_frame
	_check(not game._news_holds() and world.reports.size() == 1, "the large board did not wait behind the port card")
	game._close_boards()
	await process_frame
	_check(game._news_holds(), "the large board did not come when the port card went")
	game._dismiss_report()
	game._close_boards()
	world.reports.clear()

	# --- A news with no fleet goes (0xc1b9b); one whose fleet has gone is still told. ------------
	_check(world.note_dropped({"film": "escrd09", "title": "", "body": ""}), "a small news with no fleet was kept")
	_check(not world.note_dropped({"film": "escrd20", "title": "", "body": "", "fleet_id": "gone", "nation": world.human_nation}), "[Flottenverlust] of a gone fleet was dropped")

	# --- The sight news counts the fleets in sight as its board opens (0xd57fd). ----------------
	var sight := world.said({"title": "A", "body": ["news", "FlottenInSicht", 3], "film": "escrd02", "at": Vector2(100, 100), "fleet_id": fleet_id, "nation": world.human_nation, "sighted": {"owner": "england", "id": "nobody"}})
	world.count_sighting(sight)
	_check(str(sight["body"]) == world.say(["news", "FlotteInSicht"]), "the sight news was not counted again: %s" % str(sight["body"]))

	# --- The arrival tells an ordered fleet [ZielVoll] (kind 8) and drops [ZielGes] (6). --------
	var target: Dictionary = {}
	for port in world.ports:
		if str(port.get("owner", "")) not in ["player"] and str(port.get("id", "")) != str(fleet.get("port_id", "")):
			target = port
			break
	var ordered := {"id": "ordered", "name": "O", "ships": [(fleet["ships"][0] as Dictionary).duplicate(true)], "port_id": "", "dest_id": str(target["id"]), "anchor": Vector2(target["water"]), "lane": [], "segment": 0, "segment_progress": 0, "task": 1}
	world.fleets.append(ordered)
	var lying: Array = []
	for index in 5:
		var other := {"id": "lying-%d" % index, "name": "L", "ships": [], "port_id": str(target["id"]), "lane": []}
		lying.append(other)
		world.fleets.append(other)
	world.reports.clear()
	var owner_before := str(target.get("owner", ""))
	var closed_before := bool(target.get("closed", false))
	target["closed"] = false
	world._arrive(ordered)
	var full_news: Dictionary = world.reports.back() if not world.reports.is_empty() else {}
	_check(str(full_news.get("film", "")) == "escrd07" and not world.note_dropped(full_news), "an ordered fleet at a full harbor was not told [ZielVoll]: %s" % str(world.reports))
	for other in lying:
		world.fleets.erase(other)
	world.reports.clear()
	target["owner"] = "spain"
	target["closed"] = true
	ordered["dest_id"] = str(target["id"])
	world._arrive(ordered)
	var shut_news: Dictionary = world.reports.back() if not world.reports.is_empty() else {}
	_check(str(shut_news.get("film", "")) == "escrd05" and world.note_dropped(shut_news), "an ordered fleet's [ZielGes] was not made, or not dropped: %s" % str(world.reports))
	_check(str(shut_news.get("port_id", "")) == str(target["id"]), "[ZielGes] does not name its harbor")
	target["owner"] = owner_before
	target["closed"] = closed_before
	world.fleets.erase(ordered)
	world.reports.clear()

	# --- The close's first help for [ZielBef] and [ZielGes] (0xd60db..0xd615d). ------------------
	var neutral: Dictionary = {}
	for port in world.ports:
		if str(port.get("owner", "")) == "neutral":
			neutral = port
			break
	if not neutral.is_empty():
		if str(neutral["id"]) not in world.discovered:
			world.discovered.append(str(neutral["id"]))
		var reached := {"film": "escrd04", "fleet_id": fleet_id, "port_id": str(neutral["id"])}
		_check(world.port_help(reached) == "HafenAnlaufen2", "a neutral harbor gave %s" % world.port_help(reached))
		neutral["owner"] = "spain"
		var at_peace := Diplomacy.has(world, "player", "peace", "spain")
		_check(world.port_help(reached) == ("" if at_peace else "HafenAnlaufen1"), "a foreign harbor gave %s" % world.port_help(reached))
		neutral["owner"] = "player"
		_check(world.port_help(reached) == "", "the nation's own harbor gave a help")
		neutral["owner"] = "neutral"
		_check(world.port_help({"film": "escrd09", "fleet_id": fleet_id, "port_id": str(neutral["id"])}) == "", "[ImHafen] gave a harbor help")
		# The board's close gives it.
		var shown := world.said({"title": "A", "body": ["news", "ZielBef"], "film": "escrd04", "at": Vector2(100, 100), "fleet_id": "gone", "nation": world.human_nation, "port_id": str(neutral["id"])})
		world.reports.append(shown)
		game._present_report()
		await process_frame
		_check(game._note_up(), "[ZielBef] did not open the small board")
		game._drop_note()
		_check("HafenAnlaufen2" in world.first_tips, "the close gave no [HafenAnlaufen2]: %s" % str(world.first_tips))
		world.first_tips.clear()
	game._close_boards()
	world.reports.clear()

	# --- The escort takes the first free slot (0xef610, 0x15a50). --------------------------------
	var taken: Array = world.fleets.map(World.fleet_letter)
	var free := world.first_free_slot()
	_check(free >= 0 and free not in taken, "the first free slot %d is taken: %s" % [free, str(taken)])
	world.missions.start_port = str(fleet.get("port_id", "")) if str(fleet.get("port_id", "")) != "" else str(world.ports[0]["id"])
	var escort_id: String = world.missions._launch_escort(world)
	var escort := world.fleet_by_id(escort_id)
	_check(not escort.is_empty() and World.fleet_letter(escort) == free, "the escort has no slot: %s" % str(escort.get("letter", "none")))
	_check(str(escort.get("name", "")) == GameText.text("SOBJNAME", "NAME15"), "the escort's name: %s" % str(escort.get("name", "")))
	_check(not world.next_fleet_said().has(char(65 + free)), "a new fleet would take the escort's letter")
	world.fleets.erase(escort)

	# --- [Aufgehalten] names its holder and takes the waiting sight news of it. -----------------
	var holder := _hold_case(world)
	_check(holder != "", "no fleet held the test fleet up")
	if holder != "":
		var held: Dictionary = world.fleet_by_id("held")
		world.reports.clear()
		world.reports.append({"film": "escrd02", "fleet_id": "held", "sighted": {"owner": "pirates", "id": holder}, "title": "", "body": ""})
		world.reports.append({"film": "escrd02", "fleet_id": "held", "sighted": {"owner": "pirates", "id": "someone-else"}, "title": "", "body": ""})
		world._hold_news(held)
		var hold_news: Dictionary = world.reports.back()
		_check(str(hold_news.get("film", "")) == "escrd21" and str((hold_news.get("second", {}) as Dictionary).get("fleet", "")) == holder, "[Aufgehalten] does not name its holder: %s" % str(hold_news))
		var sights := world.reports.filter(func(report: Dictionary) -> bool: return str(report.get("film", "")) == "escrd02")
		_check(sights.size() == 1 and str(sights[0]["sighted"]["id"]) == "someone-else", "the holder's sight news stayed, or another went: %s" % str(sights))
		# 1.3 0x8e137..0x8e156: a fleet at rest or berthed is never held.
		var lane: Array = held["lane"]
		held["lane"] = []
		_check(not FleetAI.held_up(world, held, "player"), "a fleet at rest was held")
		held["lane"] = lane
		held["port_id"] = str(world.ports[0]["id"])
		_check(not FleetAI.held_up(world, held, "player"), "a berthed fleet was held")
		held["port_id"] = ""
		held["stranded"] = true
		world.reports.clear()
		world._hold_news(held)
		_check(world.reports.is_empty(), "a waiting fleet was told [Aufgehalten]")
		world.fleets.erase(held)
		world.reports.clear()

	# --- The chart is set up again after a battle and the town boards (0xc23e0). ---------------
	game._own_sightings["a|b"] = 3
	game._after_town_board(world.said({"title": ["port", str(world.ports[0]["id"])], "body": ["news", "Prodkill", ["owner", "spain"]], "film": "escra05"}))
	_check(game._own_sightings.is_empty(), "[Prodkill]'s board did not set the sighting table back")
	game._own_sightings["a|b"] = 3
	game._after_town_board(world.said({"title": "x", "body": ["news", "Dessert"], "film": "escra07"}))
	_check(game._own_sightings.is_empty(), "[Dessert]'s board did not set the sighting table back")
	game._own_sightings["a|b"] = 3
	game._battle_results.notice = false
	game._results_elsewhere = false
	game._on_results_closed()
	_check(game._own_sightings.is_empty(), "the battle's end did not set the sighting table back")
	game._close_boards()
	world.reports.clear()

	# --- The hold steps play change.wav only when they moved something. ------------------------
	game.voices._shot.stream = null
	game._hold_step_sound(5, 5)
	_check(_played(game) == "", "a step that moved nothing played %s" % _played(game))
	game._hold_step_sound(5, 6)
	_check(_played(game) == "change.wav", "a step that moved something played %s" % _played(game))

	# --- The lookout's birds (0xcda00, 0xcddf0, 0xcdb10). ---------------------------------------
	var birds := PixelBirds.new()
	birds.setup(FLEET_VIEW.LOOKOUT_BIRDS)
	birds.set_running(true)
	_check(birds.birds.size() == 3, "the lookout has %d birds" % birds.birds.size())
	for _step in 200:
		for bird in birds.birds:
			birds.step(bird)
			var box: Rect2i = bird["box"]
			if int(bird["x"]) < box.position.x or int(bird["x"]) > box.end.x or int(bird["y"]) < box.position.y or int(bird["y"]) > box.end.y:
				failed.append("a bird left its box: %s" % str(bird))
	_check(PixelBirds.pixels(0, 0).is_empty(), "folded wings drew something")
	_check(PixelBirds.pixels(7, 1) == PixelBirds.pixels(1, 1) and PixelBirds.pixels(5, 0) == PixelBirds.pixels(3, 0), "wing states 7 and 5 are not 1's and 3's")
	_check(PixelBirds.pixels(4, 1).size() == 7 and PixelBirds.pixels(2, 0) == [Vector2i(2, 0), Vector2i(3, 1), Vector2i(4, 0)], "the wing patterns are not 0xcdb10's")
	# "Grafikk: ny" draws a gull that glides after the same bird, as wide as its pixels are.
	var bird := birds.make(FLEET_VIEW.LOOKOUT_BIRDS[0])
	for _frame in 4000:
		bird["clock"] = float(bird["clock"]) + 0.05
		if float(bird["clock"]) > PixelBirds.STEP:
			bird["clock"] = 0.0
			birds.step(bird)
		PixelBirds.glide(bird, 0.05)
		var off := Vector2(bird["seen"]) - Vector2(int(bird["x"]), int(bird["y"]))
		if maxf(absf(off.x), absf(off.y)) > 1.01 or absf(float(bird["span"]) - PixelBirds.SPANS[int(bird["wings"])]) > 2.01:
			failed.append("the gull is not with its bird: %s" % str(bird))
			break
	for wings in range(1, 8):
		var wide := 0
		for pixel: Vector2i in PixelBirds.pixels(wings, 0):
			wide = maxi(wide, absi(pixel.x - 3) * 2 + 1)
		_check(PixelBirds.SPANS[wings] == float(wide), "the gull is %s wide at wing state %d, its pixels %d" % [PixelBirds.SPANS[wings], wings, wide])
	_check(PixelBirds.beat({"clock": PixelBirds.STEP, "flip": 0}) == 0 and PixelBirds.beat({"clock": PixelBirds.STEP, "flip": 1}) == PixelBirds.GULL_FRAMES - 1, "a step does not end in the form of its flip")
	birds.free()
	var view: Control = FLEET_VIEW.new()
	view.show_port(world, world.ports[0])
	_check(view.birds.running, "a port's board has no birds")
	var at_sea := {"id": "sea", "name": "S", "ships": [], "port_id": "", "anchor": Vector2(4, 4), "lane": []}
	view.show_view(world, at_sea)
	_check(view.birds.running == (view.shown_port != "" and not WeatherSounds.storm(world.local_wind(Vector2(4, 4)).y, world.difficulty)), "a fleet's board's birds do not follow its harbor")
	view.free()

	# --- The harbor's ship board arrows step the fleets, as the fleet board's (0xc6f70). ---------
	await _ship_board_arrows(game, world)

	# --- The round end runs as the human's round ends (0x8f5f0 → 0x8f200). ----------------------
	var loser: String = world.nations.keys()[0]
	for port in world.ports:
		if str(port.get("owner", "")) == loser:
			port["owner"] = "neutral"
	FleetAI.nation_fleets(world.nations[loser]).clear()
	world.spread_rounds = true
	var month_before := world.price_word
	# The round end steps the human's rank first (0x8ed70 at 0x8f206), dated by the running month.
	var rank_before := world.rank_index
	world.score_bank = 9000000
	world.reports.clear()
	world._human_round_over()
	_check(not world.nations.has(loser), "a nation with nothing was not out at the human's round end")
	_check(world.price_word == month_before and world.rounds_open, "the round end waited for the month's turn")
	_check(world.human_month_at_turn, "a lone human's month end left the month's turn")
	var boxes := world.reports.filter(func(report: Dictionary) -> bool: return str(report.get("body", "")) == world.say(["news", "TextComputerLooser"]))
	_check(boxes.size() == 1, "the computer's loss box came %d times" % boxes.size())
	_check(world.rank_index == rank_before + 1 and int(world.rank_months.get(world.rank_index, -1)) == month_before,
		"the human's rank did not step at the round end: %d → %d, %s" % [rank_before, world.rank_index, str(world.rank_months)])
	world._on_new_month()
	_check(world.rank_index == rank_before + 1, "the month's turn stepped the human's rank again")
	_finish()


## A fleet of the player's under way held up by a pirate fleet on its point; returns the pirate's id.
func _hold_case(world: World) -> String:
	var at := Vector2(89, 84)
	world.wind_strength = 40
	var mine := {"type": "fluyt", "cargo": {}}
	world.prepare_ship(mine)
	mine["guns"] = 0
	var held := {"id": "held", "name": "H", "ships": [mine], "port_id": "", "anchor": at, "lane": [at, at + Vector2(8, 0)], "segment": 0, "segment_progress": 0}
	world.fleets.append(held)
	var foes: Array = []
	for index in 3:
		var ship := {"type": "frigate", "cargo": {}}
		world.prepare_ship(ship)
		var spec: Dictionary = world.ships.get("frigate", {})
		ship["guns"] = int(spec.get("guns_max", spec.get("guns", 20)))
		ship["shot"] = 500
		ship["crew"] = int(spec.get("crew_max", 200))
		foes.append(ship)
	var pirate := {"id": "holder", "name": "P", "ships": foes, "port_id": "", "anchor": at, "lane": [], "segment": 0, "segment_progress": 0}
	FleetAI.nation_fleets(world.pirates).append(pirate)
	world.stand_fleets("player")
	if not FleetAI.held_up(world, held, "player"):
		return ""
	return str(world._holder_of(held).get("id", ""))


func _ship_board_arrows(game: Node, world: World) -> void:
	var port_id := ""
	for port in world.ports:
		if str(port.get("owner", "")) == "player":
			port_id = str(port["id"])
			break
	if port_id == "":
		return
	var first: Dictionary = world.fleets[0]
	var second: Dictionary = first.duplicate(true)
	second["id"] = "second-fleet"
	second.erase("letter")
	second["name_said"] = ["fleet", "Q"]
	first["port_id"] = port_id
	second["port_id"] = port_id
	world.fleets.append(second)
	game._show_harbor(port_id)
	await process_frame
	game._on_harbor_fleet(str(first["id"]))
	game.harbor.mark_ship(0)
	await process_frame
	var next: TextureButton = null
	for node in game.harbor.find_children("*", "TextureButton", true, false):
		if (node as TextureButton).tooltip_text == "Next" and (node as TextureButton).is_visible_in_tree():
			next = node
	_check(next != null, "the ship board has no fleet arrow")
	if next != null:
		next.pressed.emit()
		await process_frame
		_check(game.harbor.selected_ship == -1, "the ship board's arrow kept the ship marked")
		_check(game.selected_fleet_id != str(first["id"]) or game.harbor.fort_open, "the ship board's arrow did not step to the next fleet or the fort")
	world.fleets.erase(second)
	game._show_chart()
	await process_frame


func _finish() -> void:
	print("NEWS QUEUE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

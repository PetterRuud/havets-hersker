extends SceneTree

## Issue #45: 1.3 shows the Chronik at each human's round start (0xdf310, called from the round start
## 0x8f350 as the cursor reaches the nation), with no once-a-month guard of its own. So in the hot
## seat the second human sees the month's Chronik too, once, and the first does not see it again.

var failed: Array[String] = []


func _initialize() -> void:
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 5, "seats": [0, 1], "human": 0}, true)
	game._on_menu_new_game(game._start_menu.settings.duplicate(true))
	game._start_menu.visible = false
	await process_frame
	var world: World = game.world
	_check(world.has_chronicle and Seats.several(world), "a hot seat on the historical chart")
	game._check_month()
	_check(game._chronicle != null and game._chronicle.visible, "the first human sees the month's Chronik")
	_close(game)
	game._check_month()
	_check(not game._chronicle.visible, "and only once")

	# The next human sits down: their flag, then their Chronik.
	world.reports.clear()
	world.seat_due = true
	game._hand_over()
	await process_frame
	_check(world.human_nation == 1 and game._round_flags.visible, "the second human's flag (nation %d)" % world.human_nation)
	await create_timer(0.1).timeout
	var click := InputEventMouseButton.new()
	click.pressed = true
	game._round_flags._gui_input(click)
	game._round_flags._gui_input(click)
	for i in 10:
		await process_frame
		if game._chronicle.visible:
			break
	_check(game._chronicle.visible and world.human_nation == 1, "the second human sees the month's Chronik at their round start")
	_close(game)
	game._check_month()
	_check(not game._chronicle.visible, "and only once too")

	# A loaded game's month is marked whole: nobody sees it again.
	game._chronicle_month = world.year * 12 + world.month
	game._chronicle_humans = []
	world.human_nation = 0
	game._check_month()
	_check(not game._chronicle.visible, "a loaded game's month shows no Chronik")

	_rows_by_seat(game._charts)
	print("HOT SEAT CHRONICLE " +("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


## The options board's rows are each human's (1.3: by nation, 0x1a74b4, 0x1a74b8, 0x1a74bc), the
## owner's choice for the remake being each from this machine's rows as they stand (issue #45).
func _rows_by_seat(charts: Array) -> void:
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5, "seats": [0, 2], "level": 1})
	world.options["chronicle"] = false
	Seats.next(world)
	_check(world.human_nation == 2 and not bool(world.options["chronicle"]), "the second human starts from the rows as they stand")
	world.options["chronicle"] = true
	world.options["finance"] = false
	Seats.next(world)
	_check(world.human_nation == 0 and not bool(world.options["chronicle"]) and bool(world.options["finance"]),
		"the first human has their own rows back: %s" % world.options)
	var back := World.new()
	var error := SaveGame.save(world, "hot_seat_rows_test")
	error += SaveGame.load_game(back, charts, "hot_seat_rows_test")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.path_of("hot_seat_rows_test")))
	_check(error == "", "the game saves and loads: %s" % error)
	Seats.next(back)
	_check(back.human_nation == 2 and bool(back.options["chronicle"]) and not bool(back.options["finance"]),
		"and the second human's rows come through the save: %s" % back.options)


func _close(game) -> void:
	if game._chronicle != null and game._chronicle.visible:
		game._chronicle.visible = false
		game._on_chronicle_closed()


func _check(ok: bool, what: String) -> void:
	print(("ok    " if ok else "FAIL  ") + what)
	if not ok:
		failed.append(what)

extends SceneTree

## Times the one-off waits: the game's first frame, a new game, each screen's first and second
## opening, the information book, and save and load. Run windowed for the real cost:
## Godot --path . --resolution 1280x720 -s tools/profile_hitches.gd

var game: Node


func _initialize() -> void:
	var t := Time.get_ticks_usec()
	var packed: PackedScene = load("res://src/view/game.tscn")
	_report("load game.tscn", t)
	t = Time.get_ticks_usec()
	game = packed.instantiate()
	root.add_child(game)
	_report("instantiate and ready", t)
	t = Time.get_ticks_usec()
	await process_frame
	_report("first frame", t)
	for _i in 3:
		await process_frame
	await create_timer(1.0).timeout
	for map in [10, 0]:
		t = Time.get_ticks_usec()
		game._on_menu_new_game({"map": map, "year": 1540, "level": 3, "seed": 1540})
		_report("new game, map %d" % map, t)
	game._start_menu.visible = false
	t = Time.get_ticks_usec()
	game._on_menu_start()
	await process_frame
	_report("menu start + frame", t)
	# As a player would: a moment on the chart before the first harbor.
	await create_timer(1.5).timeout
	for round in 2:
		await _time("harbor #%d" % round, func() -> void: game._show_harbor(game.current_port_id))
		await _time("town #%d" % round, func() -> void: game._show_plots())
		await _time("chart #%d" % round, func() -> void: game._show_chart())
		await _time("book #%d" % round, func() -> void: game._show_info("", ""))
		game._close_modal()
	t = Time.get_ticks_usec()
	var err: String = SaveGame.save(game.world, "profile")
	_report("save (%s)" % err, t)
	t = Time.get_ticks_usec()
	err = SaveGame.load_game(game.world, game._charts, "profile")
	_report("load (%s)" % err, t)
	SaveGame.delete("profile")
	quit(0)


func _time(label: String, action: Callable) -> void:
	var t := Time.get_ticks_usec()
	action.call()
	var mid := Time.get_ticks_usec()
	await process_frame
	print("%-26s %8.1f ms call, %8.1f ms with its frame" % [label, (mid - t) / 1000.0, (Time.get_ticks_usec() - t) / 1000.0])


func _report(label: String, since: int) -> void:
	print("%-26s %8.1f ms" % [label, (Time.get_ticks_usec() - since) / 1000.0])

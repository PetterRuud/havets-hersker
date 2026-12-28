extends SceneTree

## Times the game's frames on each screen of a fresh game, the clock running.
## Run: Godot --path . --resolution 1280x720 -s tools/profile_frames.gd  (or --headless for logic only)

var game: Node


func _initialize() -> void:
	var packed: PackedScene = load("res://src/view/game.tscn")
	Engine.max_fps = 0
	game = packed.instantiate()
	root.add_child(game)
	for _i in 3:
		await process_frame
	game._on_menu_new_game({"map": 0, "year": 1540, "level": 3, "seed": 1540})
	game._start_menu.visible = false
	game._on_menu_start()
	for _i in 10:
		await process_frame
	await _measure("start menu closed")
	game.world.paused = false
	await _measure("chart, clock running")
	game._show_harbor(game.current_port_id)
	await _measure("harbor")
	game._show_plots()
	await _measure("town")
	quit(0)


func _measure(label: String) -> void:
	var times: Array = []
	print("measuring ", label)
	for _i in 120:
		var before := Time.get_ticks_usec()
		await process_frame
		times.append((Time.get_ticks_usec() - before) / 1000.0)
	times.sort()
	var total := 0.0
	for t in times:
		total += t
	var calls: Array = []
	for _i in 60:
		var b := Time.get_ticks_usec()
		game._process(1.0 / 60.0)
		calls.append((Time.get_ticks_usec() - b) / 1000.0)
	calls.sort()
	var parts := {}
	for name in ["bar", "chart", "harbor", "plots"]:
		var b := Time.get_ticks_usec()
		for _i in 20:
			match name:
				"bar": game.bar.refresh(game.world)
				"chart": game.chart.refresh(game.world, game.selected_fleet_id)
				"harbor": game.harbor.refresh(game.world, game.current_port_id)
				"plots": game.plots.refresh(game.world, game.current_port_id)
		parts[name] = "%.2f" % ((Time.get_ticks_usec() - b) / 20000.0)
	print("   game._process median %.2f ms max %.2f; refresh ms %s" % [calls[30], calls[59], parts])
	print("%-24s avg %6.2f ms  median %6.2f  p95 %6.2f  max %6.2f  objects %d  nodes %d" % [label, total / times.size(), times[60], times[113], times[119], Performance.get_monitor(Performance.OBJECT_COUNT), Performance.get_monitor(Performance.OBJECT_NODE_COUNT)])

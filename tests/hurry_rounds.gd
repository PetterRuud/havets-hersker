extends SceneTree

## The remake's own hurry on the computers' flags (round_flags.gd): a click or key on the live
## screen lets the rounds run without each flag's FLAG_TIME and with more of each frame, to the
## same end.

func _initialize() -> void:
	var failed: Array[String] = []
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	var times: Array = []
	var months: Array = []
	for hurried in [false, true]:
		game.world.new_game(game._charts[0], {"map": 0, "year": 1540, "seed": 5, "level": 1})
		game.world.spread_rounds = true
		for step in Balance.ROUND_STEPS:
			game.world.tick_step()
		game.world.reports.clear()
		if not game.world.rounds_open:
			failed.append("the rounds did not open")
		var began := Time.get_ticks_msec()
		var frames := 0
		while game.world.rounds_open and frames < 3000:
			frames += 1
			game._play_rounds_slice()
			if hurried and frames == 1:
				var press := InputEventKey.new()
				press.keycode = KEY_SPACE
				press.pressed = true
				game._round_flags._unhandled_key_input(press)
				if not game._round_flags.hurry:
					failed.append("Space did not hurry")
			game.world.reports.clear()
			await process_frame
		times.append(Time.get_ticks_msec() - began)
		months.append([game.world.month, game.world.year])
		if game._round_flags.visible:
			game._round_flags.close()
		if game._round_flags.hurry:
			failed.append("the hurry outlived the screen")
	# Three computer nations and the pirates each stand a second unhurried.
	if times[0] < 3000:
		failed.append("unhurried rounds took only %d ms" % times[0])
	if times[1] > 1500:
		failed.append("hurried rounds took %d ms" % times[1])
	if months[0] != months[1]:
		failed.append("the rounds ended apart: %s %s" % [months[0], months[1]])
	# On the flag list, not live, a key skips as the click does.
	game._round_flags.open(["france", "spain"])
	var key := InputEventKey.new()
	key.keycode = KEY_ENTER
	key.pressed = true
	game._round_flags._unhandled_key_input(key)
	if game._round_flags.visible:
		failed.append("keys did not pass the flag list")
	print("HURRY ROUNDS " + ("OK %s" % str(times) if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(1 if not failed.is_empty() else 0)

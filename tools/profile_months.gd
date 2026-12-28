extends SceneTree

## Times the simulation: a fresh game per map, a number of months, the player's 64 steps and the
## computers' rounds apart. Run: Godot --headless --path . -s tools/profile_months.gd [-- months map]

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var months := int(args[0]) if args.size() > 0 else 12
	var map_index := int(args[1]) if args.size() > 1 else 0
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var t0 := Time.get_ticks_usec()
	var world := World.new()
	world.new_game(charts[map_index], {"seed": 1540, "level": 3})
	print("new_game: %.1f ms" % ((Time.get_ticks_usec() - t0) / 1000.0))
	var step_total := 0
	var round_total := 0
	var worst_step := 0
	world.stop_for_battles = false
	for month in months:
		var steps := 0
		var rounds := 0
		for i in Balance.ROUND_STEPS:
			var wraps := world.step_in_round >= Balance.ROUND_STEPS
			var s := Time.get_ticks_usec()
			world.apply_orders()
			world.tick_step()
			var guard := 0
			while world.rounds_open and guard < 50:
				guard += 1
				world.run_rounds()
				world.reports.clear()
			world.seat_due = false
			var took := Time.get_ticks_usec() - s
			world.reports.clear()
			if wraps:
				rounds += took
			else:
				steps += took
				worst_step = maxi(worst_step, took)
		step_total += steps
		round_total += rounds
		print("month %2d  %d/%d  steps %7.1f ms  rounds %7.1f ms  fleets %d" % [month, world.month, world.year, steps / 1000.0, rounds / 1000.0, world.fleets.size()])
	print("avg steps %.1f ms, avg rounds %.1f ms, worst step %.1f ms" % [step_total / 1000.0 / months, round_total / 1000.0 / months, worst_step / 1000.0])
	quit(0)

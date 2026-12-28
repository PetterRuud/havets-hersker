extends SceneTree

## Plays the remake's computers for some months and counts what the chart's lookout and holds do:
## new sightings (a fleet's table gaining another), fleets held on a move, and the news a human
## would get. Run: Godot --headless --path . -s tools/watch_sightings.gd [-- months map seed]

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var months := int(args[0]) if args.size() > 0 else 24
	var map_index := int(args[1]) if args.size() > 1 else 0
	var seed := int(args[2]) if args.size() > 2 else 1540
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.new_game(charts[map_index], {"seed": seed, "level": 2})
	world.stop_for_battles = false
	var met_before := {}
	var sightings := 0
	var holds := 0
	var held_moves := 0
	var hold_news := 0
	var sight_news := 0
	var battles := 0
	var held_now := {}
	for month in months:
		for i in Balance.ROUND_STEPS:
			world.apply_orders()
			world.tick_step()
			var guard := 0
			while world.rounds_open and guard < 50:
				guard += 1
				world.run_rounds()
			world.seat_due = false
			var every: Array = world.fleets.duplicate()
			for pair: Array in world.foreign_fleets():
				every.append(pair[1])
			for fleet in every:
				var id := str(fleet.get("id", ""))
				var met: Dictionary = fleet.get("met", {})
				for other: String in met:
					var key := id + ">" + other
					if not met_before.has(key):
						met_before[key] = true
						sightings += 1
				var held := bool(fleet.get("held", false)) and str(fleet.get("port_id", "")) == ""
				if held:
					held_moves += 1
					if not held_now.has(id):
						holds += 1
				if held:
					held_now[id] = true
				else:
					held_now.erase(id)
			for report: Dictionary in world.reports:
				if str(report.get("film", "")) == "escrd21":
					hold_news += 1
				var text := str(report)
				if text.find("battle") >= 0 or text.find("Battle") >= 0:
					battles += 1
				if text.find("sight") >= 0 or text.find("Sight") >= 0:
					sight_news += 1
			world.reports.clear()
	var sailing := 0
	var every: Array = world.fleets.duplicate()
	for pair: Array in world.foreign_fleets():
		every.append(pair[1])
	for fleet in every:
		if str(fleet.get("port_id", "")) == "":
			sailing += 1
	print("map %d seed %d, %d months: fleets %d (%d at sea at the end), sightings %d (%.1f a month), holds %d (%.2f a month, %d held moves), hold news %d, sighting news %d, battle reports %d" % [map_index, seed, months, every.size(), sailing, sightings, sightings / float(months), holds, holds / float(months), held_moves, hold_news, sight_news, battles])
	quit(0)

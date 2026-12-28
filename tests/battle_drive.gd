extends SceneTree

# Issue #15: the shown fight runs BattleSim.SHOWN_PASSES passes on each BIOS tick of real time
# (SeaBattle._process, BattleSim.Pace.passes), and the clock moves on one pass in four by the
# tick's units at the view's speed (seen_level, set before each pass). A real fight through the
# view: a second of frames moves the clock by about a second of its speed's ticks, at 9, 15 and 21,
# and the ships sail.


func _initialize() -> void:
	var failed: Array[String] = []
	for speed in [9, 15, 21]:
		var fight := _fight()
		var view: Control = preload("res://src/view/battle/sea_battle.gd").new()
		root.add_child(view)
		await process_frame
		view.open(_world_of[0], fight, _entry_of[0])
		view.speed = speed
		var start: Array = []
		for unit: Dictionary in fight.units:
			start.append(Vector2(unit["pos"]))
		var clock_was := fight.clock
		var passes_was := fight.passes
		for frame in 60:
			view._process(1.0 / 60.0)
		var expected := 0
		for tick in range(1, 19):
			expected += BattleSim.tick_units(tick, speed)
		var gained := fight.clock - clock_was
		var passes := fight.passes - passes_was
		print("speed %d: clock %d (about %d), passes %d (about 73)" % [speed, gained, expected, passes])
		if absi(passes - 73) > 2:
			failed.append("speed %d ran %d passes in a second" % [speed, passes])
		if fight.seen_level != speed:
			failed.append("speed %d left the fight at level %d" % [speed, fight.seen_level])
		if absf(float(gained) - float(expected)) > float(BattleSim.tick_units(19, speed)) + 1.0:
			failed.append("speed %d moved the clock %d in a second, not about %d" % [speed, gained, expected])
		if speed == 21:
			for frame in 60 * 20:
				view._process(1.0 / 60.0)
				if fight.result != -1:
					break
		var sailed := false
		for index in fight.units.size():
			if not bool(fight.units[index]["fort"]) and Vector2(fight.units[index]["pos"]) != Vector2(start[index]):
				sailed = true
		if speed == 21 and not sailed:
			failed.append("at speed 21 no ship sailed")
		view.queue_free()
		await process_frame
	print("BATTLE DRIVE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


var _world_of: Array = [null]
var _entry_of: Array = [null]


func _fight() -> BattleSim:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 3
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"]))
	var ours := {"id": "fleet-9", "name": "Ours", "port_id": "", "lane": [], "anchor": at, "ships": [_frigate(), _frigate()]}
	var theirs := {"id": "spain-r", "owner": "spain", "name": "Armada", "role": 3, "port_id": "", "lane": [], "anchor": at, "ships": [_frigate()]}
	world.fleets.append(ours)
	(world.nations["spain"]["fleets"] as Array).append(theirs)
	var entry := {"owner": "spain", "fleet": theirs, "target": ours, "target_owner": "player"}
	world.pending_battles.append(entry)
	var fight := world.begin_battle(entry)
	fight.kraken_battle = false
	_world_of[0] = world
	_entry_of[0] = entry
	return fight


func _frigate() -> Dictionary:
	return {"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}

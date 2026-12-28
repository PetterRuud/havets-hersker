extends SceneTree

# Issue #33: 1.3's battle clock moves on the BIOS tick, so its ships go in jumps. With "Seiling i slag:
# jevn" (RemakeOptions.battle_smooth) the view draws each ship on its way from where it stood before
# the clock's last steps to where it stands, by the time since them over the time between the two
# before; "rykkvis", a mirror (the host's clock) and a jump further than SMOOTH_LIMIT draw where it
# stands. The fight itself is the same either way. A real fight, frame by frame through the view,
# draws a ship between its steps with jevn and never with rykkvis.

var failed: Array[String] = []


func _check(ok: bool, what: String) -> void:
	print(("ok    " if ok else "FAIL  ") + what)
	if not ok:
		failed.append(what)


func _initialize() -> void:
	var smooth_was := RemakeOptions.battle_smooth
	var view = preload("res://src/view/battle/sea_battle.gd").new()
	var fight := BattleSim.new()
	var from := Vector2(100, 100)
	var to := Vector2(104, 102)
	fight.units = [{"fort": false, "state": BattleSim.FIGHTING, "pos": to}]
	view.battle = fight
	view._drawn_from = {0: from}
	view._step_gap = 0.05
	view._stepped_at = 1.0
	view._time = 1.025
	RemakeOptions.battle_smooth = true
	_check(view.drawn_at(0).is_equal_approx(from.lerp(to, 0.5)), "halfway to the next step it is drawn halfway: %s" % view.drawn_at(0))
	view._time = 1.2
	_check(view.drawn_at(0) == to, "past the step's time it stands where it is")
	view._time = 1.0
	_check(view.drawn_at(0) == from, "as the step is taken it is drawn where it stood")
	view._time = 1.025
	RemakeOptions.battle_smooth = false
	_check(view.drawn_at(0) == to, "rykkvis: drawn where it stands")
	RemakeOptions.battle_smooth = true
	view.mirror = true
	_check(view.drawn_at(0) == to, "a mirror draws where it stands")
	view.mirror = false
	view._drawn_from = {0: from - Vector2(view.SMOOTH_LIMIT + 1.0, 0)}
	_check(view.drawn_at(0) == to, "a jump further than the limit is drawn where it lands")
	view._drawn_from = {}
	_check(view.drawn_at(0) == to, "a unit with nothing kept is drawn where it stands")
	view.free()
	await _real_fight()
	RemakeOptions.battle_smooth = smooth_was
	print("BATTLE SMOOTH " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


## A real fight driven frame by frame through the view: once a ship has moved, some frame draws it
## strictly between where it stood and where it stands, and "rykkvis" never does. The passes
## (SHOWN_PASSES on a BIOS tick) come on nearly every frame; the drawing glides from one move of
## the clock to the next.
func _real_fight() -> void:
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
	var view: Control = preload("res://src/view/battle/sea_battle.gd").new()
	root.add_child(view)
	await process_frame
	view.open(world, fight, entry)
	var counts := {}
	for smooth in [true, false]:
		RemakeOptions.battle_smooth = smooth
		var between := 0
		var moved := 0
		for frame in 60 * 40:
			view._process(1.0 / 60.0)
			for index in fight.units.size():
				var from: Vector2 = view._drawn_from.get(index, Vector2(fight.units[index]["pos"]))
				var to := Vector2(fight.units[index]["pos"])
				if from == to:
					continue
				moved += 1
				var drawn: Vector2 = view.drawn_at(index)
				if drawn != from and drawn != to and drawn.distance_to(from) + drawn.distance_to(to) <= from.distance_to(to) + 0.001:
					between += 1
			if fight.result != -1:
				break
		counts[smooth] = [moved, between]
	_check(int(counts[true][0]) > 0, "the ships move in the fight (%d frames with a step taken)" % int(counts[true][0]))
	_check(int(counts[true][1]) > 0, "jevn: some frame draws a ship between its steps (%d)" % int(counts[true][1]))
	_check(int(counts[false][1]) == 0, "rykkvis: no frame draws a ship between its steps (%d)" % int(counts[false][1]))
	view.queue_free()


func _frigate() -> Dictionary:
	return {"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}

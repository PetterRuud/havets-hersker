extends SceneTree

# Issue #44: 1.3's step loop 0x8fb76 makes one fleet phase, one move call, per pass, and only while
# the clock runs; the news dispatcher 0xc1af0 stops the clock for every kind it shows. So when a
# news comes in the middle of the human's walk, the fleets after it move only once the clock runs
# again. With World.stop_mid_step (set by the game) tick_step stops after the stage or call that
# posted a news and the next tick_step goes on from there (World.step_walk, saved). Without it a
# step is whole, and resuming at once gives the same world (tools/step_equivalence.gd).

var failed: Array[String] = []


func _check(ok: bool, what: String) -> void:
	print(("ok    " if ok else "FAIL  ") + what)
	if not ok:
		failed.append(what)


func _initialize() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]

	# A arrives this step ([ImHafen]); B, after it in the walk, sails on at sea.
	var world := _world(charts)
	world.stop_mid_step = true
	var b_before := _spot(world.fleet_by_id("fleet-b"))
	world.tick_step()
	_check(world.reports.any(func(r: Dictionary) -> bool: return str(r.get("fleet_id", "")) == "fleet-a"), "A's arrival posted a news: %s" % str(world.reports.map(func(r: Dictionary) -> String: return str(r.get("film", "")))))
	_check(not world.step_walk.is_empty(), "the walk stopped after the news")
	_check(_spot(world.fleet_by_id("fleet-b")) == b_before, "B has not moved while the news waits")
	var step_at := world.step_in_round

	# Saved and loaded mid-walk, the walk goes on from B, in the same step.
	var bytes := SaveGame.to_bytes(world)
	var loaded := World.new()
	var problem := SaveGame.apply_bytes(loaded, charts, bytes)
	_check(problem == "" and loaded.step_walk == world.step_walk, "the walk is saved: %s %s" % [problem, str(loaded.step_walk)])
	loaded.stop_mid_step = true
	loaded.reports.clear()
	loaded.tick_step()
	_check(loaded.step_walk.is_empty(), "the walk ends once resumed")
	_check(_spot(loaded.fleet_by_id("fleet-b")) != b_before, "B moves as the walk goes on")
	_check(loaded.step_in_round == step_at, "resuming takes no new step (%d, %d)" % [loaded.step_in_round, step_at])

	# The same in one go without the flag, and the same world after it.
	var whole := _world(charts)
	whole.tick_step()
	_check(whole.step_walk.is_empty() and _spot(whole.fleet_by_id("fleet-b")) != b_before, "without the flag the step is whole")
	_check(_spot(whole.fleet_by_id("fleet-b")) == _spot(loaded.fleet_by_id("fleet-b")), "B ends where the whole step put it")

	# A fleet gone during the pause is passed over; one founded during it waits for the next step.
	var paused := _world(charts)
	paused.stop_mid_step = true
	paused.tick_step()
	paused.fleets.erase(paused.fleet_by_id("fleet-b"))
	var founded: Dictionary = _fleet(paused, "fleet-c", 0)
	paused.fleets.append(founded)
	var c_before := _spot(founded)
	paused.reports.clear()
	paused.tick_step()
	_check(paused.step_walk.is_empty() and _spot(founded) == c_before, "a fleet founded in the pause waits for the next step")

	# An old save has no walk; a malformed one is refused.
	var state := SaveGame.state_of(world)
	state.erase("step_walk")
	var older := World.new()
	older.step_walk = {"ids": ["x"], "index": 0, "stage": 0, "call": 0, "due": 0, "ended": false, "lost": []}
	_check(SaveGame.apply_state(older, charts, state, true) == "" and older.step_walk.is_empty(), "an older save starts between steps")
	state["step_walk"] = {"ids": "fleet-a", "index": 0}
	_check(SaveGame.apply_state(World.new(), charts, state, true) != "", "a malformed walk is refused")

	_attack_question(charts)

	# [Aufgehalten] takes the pair's sight news as it comes, so the queue's length may stay.
	var held := _world(charts)
	var old_news := {"film": "escrd02", "fleet_id": "fleet-a"}
	held.reports.assign([old_news])
	var before := held.reports.duplicate()
	held.reports.erase(old_news)
	held.reports.append({"film": "escrd21", "fleet_id": "fleet-a"})
	_check(held._posted_since(before), "a news posted as another is taken counts as posted")
	held.reports.clear()
	_check(not held._posted_since(before), "a news taken counts as none posted")

	_sightings(charts)

	await _view()

	# A seeded game of traders: the walk resumed at once leaves the world a whole step leaves.
	var equivalence := load("res://tools/step_equivalence.gd")
	var whole_run: Array = equivalence.run(2, false)
	var walked_run: Array = equivalence.run(2, true)
	_check(int(walked_run[1]) > 0 and walked_run[0] == whole_run[0], "two months walked with %d stops end as the whole steps do" % int(walked_run[1]))

	print("STEP WALK " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _world(charts: Array) -> World:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	world.apply_chart(charts[0])
	world.rng.seed = 7
	world.gold = 200000
	for port in world.ports:
		if str(port["id"]) not in world.discovered:
			world.discovered.append(str(port["id"]))
	world.options["port_reached"] = true
	world.step_in_round = 5
	var a := _fleet(world, "fleet-a", -1)
	var b := _fleet(world, "fleet-b", 0)
	world.fleets.assign([a, b])
	return world


## A fleet on the lane from the first port to the second: a step short of its end (at -1), about
## to arrive, or at its start.
func _fleet(world: World, id: String, at: int) -> Dictionary:
	var lane: Dictionary = world.lane_between(str(world.ports[0]["id"]), str(world.ports[1]["id"]))
	var points: Array = (lane["points"] as Array).duplicate()
	var ship := {"type": "brig", "crew": 40, "guns": 0, "gun_type": 2, "shot": 0, "morale": 0, "provisions": 800, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
	var segment := points.size() - 2 if at < 0 else 0
	var cost := maxi(1, int(Balance.MOVE_COST / Balance.range_fact))
	return {"id": id, "name": id, "task": 0, "port_id": "", "dest_id": str(world.ports[1]["id"]), "lane": points, "wind": 1.0,
		"segment": segment, "segment_progress": maxf(0.0, Vector2(points[segment]).distance_to(Vector2(points[segment + 1])) - 1.0) if at < 0 else 0.0, "move_left": -cost * 4, "ships": [ship]}


func _spot(fleet: Dictionary) -> Array:
	return [int(fleet.get("segment", -1)), snappedf(float(fleet.get("segment_progress", 0.0)), 0.0001), str(fleet.get("port_id", ""))]


## The attack question (issue #42's case): the war fleet's chooser asks after the move that brings it
## to Cadiz's point, and the walk stops at its next call with the fleet after it unmoved. A "no"
## goes on from that call in the same step, with nothing kept for the next; a battle still waiting
## keeps the calls left on the fleet (calls_owed), and one that sank it lets the walk go on.
func _attack_question(charts: Array) -> void:
	for answer in ["no", "waiting", "sunk"]:
		var world := _world(charts)
		var target := world.port_by_id("cadiz")
		for port in world.ports:
			if port != target:
				port["owner"] = "player"
		target["fort_cannons"] = 0
		var water := Vector2(target["water"])
		var ship := {"type": "frigate", "crew": 200, "guns": 26, "gun_type": 2, "shot": 650, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
		var hunter := {"id": "fleet-w", "name": "Hunter", "task": Planner.ORDER_WAR, "port_id": "", "dest_id": "cadiz", "lane": [water + Vector2(-2, 0), water],
			"segment": 0, "segment_progress": 0.0, "wind": 1.0, "move_left": -400, "anchor": water, "ships": [ship, ship.duplicate(), ship.duplicate()]}
		var b := world.fleet_by_id("fleet-b")
		var b_before := _spot(b)
		world.fleets.assign([hunter, b])
		world.stop_mid_step = true
		world.tick_step()
		var step_at := world.step_in_round
		var asked := world.attack_offered(hunter)
		_check(asked and int(world.step_walk.get("call", -1)) == 1 and _spot(b) == b_before and not hunter.has("calls_owed"),
			"%s: the question stops the walk at the asker's next call, the next fleet unmoved: %s" % [answer, str(world.step_walk)])
		world.reports.clear()
		if answer == "waiting":
			world.pending_battles.append({"owner": "player", "fleet": hunter, "port": target})
		elif answer == "sunk":
			hunter["ships"] = []
		var guard := 0
		while not world.step_walk.is_empty() and guard < 20:
			guard += 1
			world.tick_step()
			world.reports.clear()
		_check(world.step_walk.is_empty() and world.step_in_round == step_at and _spot(b) != b_before, "%s: the walk goes on in the same step and the next fleet moves" % answer)
		match answer:
			"no":
				_check(not hunter.has("calls_owed"), "no: the calls left were made in the walk, none kept: %s" % str(hunter.get("calls_owed")))
			"waiting":
				_check(hunter.get("calls_owed", []) is Array and (hunter.get("calls_owed", []) as Array).size() == 2 and int(hunter["calls_owed"][0]) == 1,
					"waiting: a battle still to come keeps the calls left on the fleet: %s" % str(hunter.get("calls_owed")))
			"sunk":
				_check(world.fleet_by_id("fleet-w").is_empty() and not hunter.has("calls_owed"), "sunk: the fleet with no ships goes at the step's end")


## The game's clock (Game._process): a news mid-walk stops it with the next fleet unmoved; when it
## runs again the walk goes on at once, in the same step; a news the options drop stops nothing.
func _view() -> void:
	SoundOptions.path = UserFiles.at("step_walk_setup.ini")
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
	world.paused = true
	world.has_chronicle = false
	game._chronicle_month = world.year * 12 + world.month
	world.first_tips.clear()
	game._first_help.active = false
	game._first_help.visible = false
	if game._chronicle != null and game._chronicle.visible:
		game._chronicle.close()
	game._show_chart()
	await process_frame
	game._close_boards()
	for told in [true, false]:
		world.paused = true
		world.reports.clear()
		world.step_walk = {}
		world.step_in_round = 5
		world.options["port_reached"] = told
		# The player's own harbor gives [ZielBef] (a foreign one [ZielGes], which no option drops).
		world.ports[1]["owner"] = "player"
		world.fleets.assign([_fleet(world, "fleet-a", -1), _fleet(world, "fleet-b", 0)])
		var b_before := _spot(world.fleet_by_id("fleet-b"))
		game._step_bank = 0.0
		game._turn_ended = false
		world.paused = false
		game._process(game.step_seconds() + 0.001)
		if told:
			_check(world.paused and not world.step_walk.is_empty() and _spot(world.fleet_by_id("fleet-b")) == b_before and game._note_up(),
				"the view: [ZielBef] mid-walk stops the clock, B unmoved (paused %s, walk %s, note %s)" % [world.paused, str(world.step_walk), game._note_up()])
			var step_at: int = world.step_in_round
			game._drop_note()
			world.paused = false
			game._process(0.001)
			_check(world.step_walk.is_empty() and world.step_in_round == step_at and _spot(world.fleet_by_id("fleet-b")) != b_before,
				"the view: the clock running again ends the walk at once, in the same step (%d, %d)" % [world.step_in_round, step_at])
		else:
			_check(world.step_walk.is_empty() and _spot(world.fleet_by_id("fleet-b")) != b_before,
				"the view: a news the options drop does not stop the walk, which ends in the same frame (paused %s, walk %s, news %s)" % [world.paused, str(world.step_walk), str(world.reports.map(func(r: Dictionary) -> String: return str(r.get("film", ""))))])
		world.paused = true
		game._close_boards()
	game.queue_free()
	await process_frame


## Issue #48: the human's fleets look out in the walk, as 1.3's 0x8d9d0 at the fleet's turn
## (0x8fc7a) and after each call that counts (0x8fd9e), not once at the step's end. A sighting at
## A's turn stops the walk with B unmoved; a fleet sails past a foreign one in the middle of its
## moves and sights it; a look-out with no news (0x8dd1c) fills the tables only.
func _sightings(charts: Array) -> void:
	var world := _world(charts)
	var a := world.fleet_by_id("fleet-a")
	var b := world.fleet_by_id("fleet-b")
	# A lies still on a Spanish fleet's point; B sails after it.
	a["lane"] = []
	a["anchor"] = Vector2(b["lane"][0]) + Vector2(30, 30)
	a["dest_id"] = ""
	var spanish := {"id": "spain-eq", "name": "Armada", "port_id": "", "lane": [], "anchor": a["anchor"], "ships": [(a["ships"][0] as Dictionary).duplicate()]}
	(world.nations["spain"]["fleets"] as Array).append(spanish)
	var b_before := _spot(b)
	world.stop_mid_step = true
	world.tick_step()
	var sight: Array = world.reports.filter(func(r: Dictionary) -> bool: return str(r.get("film", "")) == "escrd02" and str(r.get("fleet_id", "")) == "fleet-a")
	_check(sight.size() == 1 and str((sight[0]["sighted"] as Dictionary).get("id", "")) == "spain-eq" and not world.step_walk.is_empty() and _spot(b) == b_before,
		"a sighting at A's turn stops the walk with B unmoved (%d, %s)" % [sight.size(), str(world.step_walk)])
	world.reports.clear()
	while not world.step_walk.is_empty():
		world.tick_step()
		world.reports.clear()
	world.tick_step()
	_check(not world.reports.any(func(r: Dictionary) -> bool: return str(r.get("film", "")) == "escrd02" and str(r.get("fleet_id", "")) == "fleet-a"),
		"the next step tells it no more: it is on A's table")

	# A sails past a Spanish fleet lying on the point of its first move.
	world = _world(charts)
	b = world.fleet_by_id("fleet-b")
	world.fleets.assign([b])
	var probe: Dictionary = b.duplicate(true)
	world._move_once(probe, true)
	var passed := world.point_of(probe)
	var lying := {"id": "spain-way", "name": "Armada", "port_id": "", "lane": [], "anchor": Vector2(passed) + Vector2(0.5, 0.5), "ships": [(b["ships"][0] as Dictionary).duplicate()]}
	(world.nations["spain"]["fleets"] as Array).append(lying)
	_check(world.point_of(lying) == passed, "the Spanish fleet lies on B's way")
	world.tick_step()
	var told: Array = world.reports.filter(func(r: Dictionary) -> bool: return str(r.get("film", "")) == "escrd02" and str((r.get("sighted", {}) as Dictionary).get("id", "")) == "spain-way")
	_check(told.size() == 1 and world.point_of(b) != passed, "a fleet sights one it sails past in the middle of its moves (%d told, at %s, passed %s)" % [told.size(), world.point_of(b), passed])

	# No news: the tables only.
	world = _world(charts)
	a = world.fleet_by_id("fleet-a")
	var quiet := {"id": "spain-quiet", "name": "Armada", "port_id": "", "lane": [], "anchor": world.fleet_position(a), "ships": [(a["ships"][0] as Dictionary).duplicate()]}
	(world.nations["spain"]["fleets"] as Array).append(quiet)
	world.stand_fleets("player")
	world.look_out_fleet(a, false)
	_check(world.reports.is_empty() and (a.get("met", {}) as Dictionary).has("spain-quiet"), "a look-out with no news fills the table only")

	# The arrival's news comes after the call's look-out (1.3 0x8fe19 after 0x8fd9e): A's course
	# ends at sea on a Spanish fleet's point, and the sight is told before [ZielSee].
	world = _world(charts)
	a = world.fleet_by_id("fleet-a")
	world.fleets.assign([a])
	a["dest_id"] = ""
	var end := {"id": "spain-end", "name": "Armada", "port_id": "", "lane": [], "anchor": Vector2(a["lane"].back()), "ships": [(a["ships"][0] as Dictionary).duplicate()]}
	(world.nations["spain"]["fleets"] as Array).append(end)
	world.tick_step()
	var films: Array = world.reports.filter(func(r: Dictionary) -> bool: return str(r.get("fleet_id", "")) == "fleet-a").map(func(r: Dictionary) -> String: return str(r.get("film", "")))
	_check(films.find("escrd02") >= 0 and films.find("escrd02") < films.find("escrd08"), "the sight at the course's end comes before [ZielSee]: %s" % str(films))

	_hold_after_move(charts)


## 1.3 0x8fda3..0x8fe07: the hold is asked after the look-out of a call that counts, where the fleet
## now stands. B's first move brings it onto a pirate's point; [Aufgehalten] names the pirate, takes
## the sight news of it, and the move's own hold (0x8e389) keeps B there for the calls left.
func _hold_after_move(charts: Array) -> void:
	var world := _world(charts)
	var b := world.fleet_by_id("fleet-b")
	world.fleets.assign([b])
	var hull := {"type": "fluyt", "cargo": {}}
	world.prepare_ship(hull)
	hull["guns"] = 0
	b["ships"] = [hull]
	var probe: Dictionary = b.duplicate(true)
	world._move_once(probe, true)
	var passed := world.point_of(probe)
	var rolled := false
	for strength in range(0, 80):
		world.wind_strength = strength
		if FleetAI.hold_roll(world, probe, "player"):
			rolled = true
			break
	_check(rolled, "no wind rolls the hold on B's way")
	var foes: Array = []
	for index in 3:
		var ship := {"type": "frigate", "cargo": {}}
		world.prepare_ship(ship)
		var spec: Dictionary = world.ships.get("frigate", {})
		ship["guns"] = int(spec.get("guns_max", spec.get("guns", 20)))
		ship["shot"] = 500
		ship["crew"] = int(spec.get("crew_max", 200))
		foes.append(ship)
	var pirate := {"id": "holder", "name": "P", "ships": foes, "port_id": "", "lane": [], "anchor": Vector2(passed) + Vector2(0.5, 0.5)}
	FleetAI.nation_fleets(world.pirates).append(pirate)
	world.tick_step()
	var mine: Array = world.reports.filter(func(r: Dictionary) -> bool: return str(r.get("fleet_id", "")) == "fleet-b")
	var hold: Array = mine.filter(func(r: Dictionary) -> bool: return str(r.get("film", "")) == "escrd21")
	var sight: Array = mine.filter(func(r: Dictionary) -> bool: return str(r.get("film", "")) == "escrd02" and str((r.get("sighted", {}) as Dictionary).get("id", "")) == "holder")
	_check(hold.size() == 1 and str((hold[0].get("second", {}) as Dictionary).get("fleet", "")) == "holder" and sight.is_empty() and world.point_of(b) == passed,
		"B is told [Aufgehalten] once on the pirate's point, the sight taken (%d held, %d sights, at %s, passed %s)" % [hold.size(), sight.size(), world.point_of(b), passed])
	world.reports.clear()
	world.tick_step()
	_check(not world.reports.any(func(r: Dictionary) -> bool: return str(r.get("film", "")) == "escrd21"), "a fleet still held where it stands is not told again")

extends SceneTree

## The round's 64 steps: moves and points from FUN_000d0c70, the move counter FUN_00015be0,
## sighting on the very point (FUN_0010cd30) and the hold FUN_000a9170.

var failed: Array = []


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _world() -> World:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	return world


func _initialize() -> void:
	var world := _world()
	var a := Vector2(84, 84)
	_expect(world._segment_moves(a, a + Vector2(8, 0)) == 5, "a straight cell is 5 moves")
	_expect(world._segment_moves(a, a + Vector2(8, 8)) == 7, "a diagonal cell is 7 moves")
	var path: Array = []
	var lane := {"lane": [a, a + Vector2(8, 0)], "segment": 0, "segment_progress": 0, "port_id": ""}
	for done in 5:
		lane["segment_progress"] = done
		path.append(int(world.fleet_position(lane).x))
	_expect(path == [84, 86, 87, 88, 90], "east runs the table's points: %s" % str(path))
	path.clear()
	lane = {"lane": [a, a + Vector2(0, -8)], "segment": 0, "segment_progress": 0, "port_id": ""}
	for done in 5:
		lane["segment_progress"] = done
		path.append(int(world.fleet_position(lane).y))
	_expect(path == [84, 82, 80, 79, 78], "north runs the table's points: %s" % str(path))

	# 12 knots: 120 off a counter of 32 is 3 or 4 moves a step, 232 in 62 steps.
	Balance.range_fact = 1.0
	var moves := 0
	var left := 32
	for step in Balance.SAILING_STEPS:
		left -= 120
		while left <= 0:
			left += 32
			moves += 1
	_expect(moves == 232, "62 steps at 12 knots are 232 moves, had %d" % moves)

	# A route is walked a cell at a time.
	var cells: Array = world._cell_by_cell([Vector2i(1, 1), Vector2i(5, 3)])
	for index in range(1, cells.size()):
		var gap: Vector2i = (cells[index] - cells[index - 1]).abs()
		_expect(maxi(gap.x, gap.y) == 1, "a lane leg is one cell")

	# The weeks of a round: 62 steps of 16.
	var fleet := {"id": "week", "name": "W", "ships": [], "port_id": "", "lane": []}
	var weeks := 0
	fleet["week_steps"] = Balance.WEEK_STEPS
	for step in Balance.SAILING_STEPS:
		var was := int(fleet["week_steps"])
		world.ship_step(fleet)
		if int(fleet["week_steps"]) > was:
			weeks += 1
	_expect(weeks == 3, "62 steps turn a fleet's week over 3 times, had %d" % weeks)

	# No fleet sails on the round's first and last step.
	world.step_in_round = 1
	_expect(not world.fleets_sail_now(), "the first step is the nation's own")
	world.step_in_round = Balance.ROUND_STEPS
	_expect(not world.fleets_sail_now(), "the last step is the nation's own")
	world.step_in_round = 2
	_expect(world.fleets_sail_now(), "the second step sails")

	# The hold wants an odd sum of point and cell.
	world = _world()
	var owner: String = world.nations.keys()[0]
	var ship := {"type": "brig", "crew": 40, "morale": 0, "damage": 0, "leaks": 0}
	var mine := {"id": "mine", "name": "A", "ships": [ship.duplicate()], "port_id": "", "anchor": Vector2(85, 84), "lane": [], "segment": 0, "segment_progress": 0}
	world.stand_fleets("player")
	_expect(not FleetAI.held_up(world, mine, "player"), "nobody on the point holds nobody")
	# 1.3 0x8e15c..0x8e1a6: the roll is the point plus the local wind's direction and strength.
	var calm := world.wind_strength
	world.wind_strength = -1
	mine["anchor"] = Vector2(88, 84)
	_expect(not FleetAI.hold_roll(world, mine, "player"), "an even point with no wind does not roll")
	world.wind_strength = 40
	mine["anchor"] = Vector2(89, 84)
	_expect(world.local_wind(Vector2(89, 84)) == Vector2i(0, 16), "a gale's wind is (0, 16)")
	_expect(FleetAI.hold_roll(world, mine, "player"), "an odd point plus the gale's 16 rolls")
	_expect(FleetAI.hold_roll(world, mine, Planner.PIRATES), "the pirates roll on 1 in the low two bits")
	world.wind_strength = calm
	mine["anchor"] = Vector2(85, 84)

	# Sighting is the very point, and a meeting goes on the fleet's own table.
	var foe := {"id": "foe", "name": "F", "ships": [ship.duplicate()], "port_id": "", "anchor": Vector2(86, 84), "lane": [], "segment": 0, "segment_progress": 0}
	FleetAI.nation_fleets(world.nations[owner]).append(foe)
	world.fleets.append(mine)
	world.look_out()
	_expect(world.sighted.is_empty(), "a fleet one pixel off is not sighted")
	foe["anchor"] = mine["anchor"]
	world.look_out()
	_expect(world.sighted.has("foe"), "a fleet on the very point is sighted")
	_expect((mine.get("met", {}) as Dictionary).has("foe"), "the meeting is on the fleet's table")

	# They part, and the fleet's table lets go after the move.
	foe["anchor"] = mine["anchor"] + Vector2(8, 0)
	world.stand_fleets("player")
	world._prune_met(mine)
	_expect(not (mine.get("met", {}) as Dictionary).has("foe"), "a fleet that has parted leaves the table")

	# The round's end keeps what is still there, and a fleet at the nation's port.
	world.sighted = {"foe": owner}
	world._close_sightings()
	_expect(not world.sighted.has("foe"), "the round's end drops a fleet out of touch")
	mine["anchor"] = foe["anchor"]
	world.look_out()
	world._close_sightings()
	_expect(world.sighted.has("foe"), "the round's end keeps a fleet on the point")
	var port: Dictionary = world.ports[0]
	port["owner"] = "player"
	foe["anchor"] = Vector2(port["water"])
	mine["anchor"] = Vector2(4, 4)
	world.stand_fleets("player")
	world._close_sightings()
	_expect(world.sighted.has("foe"), "a fleet lying at the nation's port shows")

	# The hold reads the foe's table, not the fleet's.
	world = _world()
	owner = world.nations.keys()[0]
	var at := Vector2(85, 84)
	mine = {"id": "mine", "name": "A", "ships": [ship.duplicate()], "port_id": "", "anchor": at, "lane": [], "segment": 0, "segment_progress": 0}
	foe = {"id": "foe", "name": "F", "ships": [ship.duplicate()], "port_id": "", "anchor": at, "lane": [], "segment": 0, "segment_progress": 0, "met": {"mine": true}}
	FleetAI.nation_fleets(world.nations[owner]).append(foe)
	world.stand_fleets("player")
	_expect(not FleetAI.held_up(world, mine, "player"), "a foe that has the fleet on its table does not hold")

	# A new course from inside a cell goes back to the centre first.
	var centre := Vector2(84, 84)
	var side := {"lane": [Vector2(86, 84), centre, centre + Vector2(0, 8)], "segment": 0, "segment_progress": 0, "port_id": ""}
	_expect(world._segment_moves(Vector2(86, 84), centre) == 1, "sub-step 1 is one move back")
	_expect(world._segment_moves(Vector2(87, 84), centre) == 2, "sub-step 2 is two moves back")
	_expect(world.fleet_position(side) == Vector2(86, 84), "the leg back starts where the fleet is")
	side["segment_progress"] = 1
	_expect(world.fleet_position(side) == centre, "the leg back ends on the centre")

	# The lookout's fleet stands small in the board's view (0xa458a).
	var view_script: GDScript = load("res://src/view/map/fleet_view.gd")
	# 1.3 0xf5845..0xf58c6: the storm and the calm rows of the pan need the storm option.
	var sea_level := world.difficulty
	world.difficulty = 1
	_expect(view_script.sea_weather(world, Vector2i(0, 16)) == 0 and view_script.sea_weather(world, Vector2i(0, 0)) == 0, "no storm or calm below level 2")
	world.difficulty = Balance.STORM_LEVEL
	_expect(view_script.sea_weather(world, Vector2i(0, 14)) == 1 and view_script.sea_weather(world, Vector2i(0, 1)) == 2 and view_script.sea_weather(world, Vector2i(0, 8)) == 0, "storm from 14, calm under 2")
	world.difficulty = sea_level
	var view = view_script.new()
	view.show_far(world, {"ships": [{"type": "galleon", "slot": 2}, {"type": "brig", "slot": 7}]})
	if view.far_ships[2] != 4 or view.far_ships[7] != 0 or view.far_place(2) != Vector2(0x2e + 48, 0x17 + 4) or view.far_place(7) != Vector2(0x3a + 48, 0x17 + 14):
		failed.append("far ships %s" % str(view.far_ships))
	view.free()
	print("FLEET STEPS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

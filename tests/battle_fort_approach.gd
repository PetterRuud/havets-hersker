extends SceneTree

# How the computer's ships close with a fort (notes/ghidra/battle.md, "The approach to a fort"):
# the join opens the fort's land cell (1.3 0x4bfba..0x4bfd3), the search refuses any other land
# goal (0xa4c2b..0xa4c56), the attack is in reach at or within chop(R x 0.074) (0x5a460, 0x5a51b),
# exactly at it a ship sails its way on (0x5a449), and within it a ship under way sails its run
# to the end unless it is a corvette or lies abeam (0x5a100, 0x5a042..0x5a054, 0x58ae0). Dublin's own field (Østersjøen, level 9) as watched in
# DOSBox on 2026-12-18, with save 2's Flåte A.
func _initialize() -> void:
	var failed := []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]

	# The join: the fort's cell 58 on level 9 is land in the table and open sea in the fight.
	var world := _world(charts)
	var battle := _dublin(world, "player")
	var table := {}
	for entry: Dictionary in BattleSim.levels():
		if int(entry["level"]) == 9:
			table = entry
	if int(battle.level.get("level", 0)) != 9 or int(battle.level.get("fort", 0)) != 58:
		failed.append("Dublin is level %d with the fort on %d" % [int(battle.level.get("level", 0)), int(battle.level.get("fort", 0))])
	if int(table["cells"][58]) != 1:
		failed.append("the shared level table lost the fort's land: %d" % int(table["cells"][58]))
	if not battle.open_cell(58):
		failed.append("the fort's cell is not open after its join")

	# The search: a way to the fort's cell, ending beside it (the fort holds it); none to land.
	var fort := battle.units.size() - 1
	var start := battle.cell_at(battle.units[9]["pos"])
	var way := battle._path(9, start, 58, false)
	if way.is_empty() or not BattleSim.neighbours(58).has(int(way[-1])):
		failed.append("no way to the fort's side: %s" % [way])
	# A land cell on the shore, beside open sea, so only the goal test can refuse it.
	var land := -1
	for cell in (battle.level["cells"] as Array).size():
		if int(battle.level["cells"][cell]) != 1:
			continue
		for near in BattleSim.neighbours(cell):
			if battle.open_cell(int(near)) and not battle._search(9, start, int(near), false).is_empty():
				land = cell
		if land >= 0:
			break
	if land < 0 or not battle._search(9, start, land, false).is_empty():
		failed.append("a way to land cell %d" % land)

	# In reach at the reach itself: a galleon (original gun type 2, R 2285) opens at 169.
	var ship: Dictionary = battle.units[0]
	var reach := battle.open_reach(ship)
	if reach != 169:
		failed.append("galleon reach %d" % reach)
	var at := Vector2(battle.units[fort]["pos"])
	ship["pos"] = at + Vector2(float(reach), 0.0)
	if battle.gap(ship, battle.units[fort]) != reach or not battle._in_reach(ship, fort):
		failed.append("not in reach at %d" % battle.gap(ship, battle.units[fort]))
	ship["pos"] = at + Vector2(float(reach + 1), 0.0)
	if battle._in_reach(ship, fort):
		failed.append("in reach at %d" % battle.gap(ship, battle.units[fort]))

	# Under way in reach: a galleon sails its run to the end; a corvette, or a galleon abeam,
	# stops where it is. With no human side no ship is under way at the test.
	var run := _run_into_reach(battle, 0, fort)
	if run.is_empty():
		failed.append("no run into the fort's reach found")
	else:
		var moved := _try_run(battle, 0, fort, run, "galleon", false)
		if moved != "arrived":
			failed.append("galleon under way: %s" % moved)
		moved = _try_run(battle, 0, fort, run, "corvette", false)
		if moved != "stopped":
			failed.append("corvette under way: %s" % moved)
		moved = _try_run(battle, 0, fort, run, "galleon", true)
		if moved != "stopped":
			failed.append("galleon abeam: %s" % moved)
		battle.unseen = true
		moved = _try_run(battle, 0, fort, run, "galleon", false)
		if moved != "stopped":
			failed.append("galleon with no human side: %s" % moved)
		battle.unseen = false

		# Exactly at the reach the chase says "in reach" (0x5a51b, jge) but does not stop the way
		# (0x5a449, jle): a ship sailing a way, corvette or not, seen or not, sails it on and
		# holds its fire; one with no way turns to fire.
		var edge := _at_reach(battle, 0, fort, run)
		if edge == Vector2.INF:
			failed.append("no point exactly at the reach on the run")
		else:
			for hull in ["galleon", "corvette"]:
				for hidden in [false, true]:
					battle.unseen = hidden
					var ship_here: Dictionary = battle.units[0]
					ship_here["ship"]["type"] = hull
					ship_here["pos"] = edge
					ship_here["path"] = [run[1]]
					ship_here["goal"] = run[1]
					ship_here["leg"] = run[1]
					ship_here["firing"] = -1
					ship_here["heading"] = BattleSim.bearing(edge, battle.units[fort]["pos"])
					# Unseen the whole run is sailed in the pass (0x59689), so the way is spent on L.
					var sailing := battle._run_on(0, fort)
					var on_way := not (ship_here["path"] as Array).is_empty() or Vector2(ship_here["pos"]).is_equal_approx(BattleSim.cell_center(int(run[1])))
					if not sailing or not on_way or int(ship_here["firing"]) != -1:
						failed.append("%s at the reach (unseen %s) dropped its way" % [hull, hidden])
					ship_here["pos"] = edge
					ship_here["path"] = []
					if battle._run_on(0, fort):
						failed.append("%s at the reach with no way sailed on" % hull)
			battle.unseen = false

	# The whole approach, seen, both sides the computer's: every ship opens fire on the fort
	# within its own reach, and those that finish a run come well inside it (the fluyt, type 0,
	# reach 96, to 92 or under).
	world = _world(charts)
	battle = _dublin(world, "player")
	fort = battle.units.size() - 1
	var opened := []
	for unit in battle.units:
		opened.append(-1)
	var seen := 0
	while battle.clock < 12000:
		battle.tick()
		while seen < battle.events.size():
			var event: Dictionary = battle.events[seen]
			seen += 1
			if str(event.get("kind", "")) == "fire" and int(event["target"]) == fort and int(opened[int(event["shooter"])]) < 0:
				opened[int(event["shooter"])] = battle.gap({"pos": event["from"]}, battle.units[fort])
		if battle.result != -1:
			break
	var inside := 0
	for index in fort:
		var reach_here := battle.open_reach(battle.units[index])
		if int(opened[index]) < 0:
			failed.append("ship %d never fired on the fort" % index)
		elif int(opened[index]) > reach_here:
			failed.append("ship %d fired from %d past its reach %d" % [index, opened[index], reach_here])
		elif int(opened[index]) <= reach_here - 10:
			inside += 1
	if inside < 3:
		failed.append("only %d ships came 10 pixels inside their reach: %s" % [inside, opened])
	# The cell it opens from goes by the passes a tick: 84 at the fixed pass, 91 at SHOWN_PASSES,
	# 67 at 8 (2026-12-20); the DOSBox run saw ships about 85 field pixels from the fort.
	if int(opened[5]) < 0 or int(opened[5]) > 92:
		failed.append("the fluyt opened fire at %d" % int(opened[5]))

	if failed.is_empty():
		print("BATTLE FORT APPROACH OK")
	else:
		print("BATTLE FORT APPROACH FAIL ", failed)
	quit(0 if failed.is_empty() else 1)


func _world(charts: Array) -> World:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	world.apply_chart(charts[10])
	world.rng.seed = 7
	seed(7)
	return world


## Save 2's Flåte A against Dublin's fort (225 men, 999 shot, 15 cannons).
func _dublin(world: World, owner: String) -> BattleSim:
	var port: Dictionary = {}
	for each: Dictionary in world.ports:
		if str(each.get("name", "")) == "Dublin":
			port = each
	port["owner"] = "spain"
	port["fort_level"] = 15
	port["fort_garrison"] = 225
	port["fort_cannons"] = 15
	port["fort_shot"] = 999
	port["fort_damage"] = 0
	port["fort_morale"] = 0
	var rows := [
		["galleon", 377, 52, 3, 986], ["galleon", 333, 49, 3, 930], ["galleon", 309, 50, 3, 949],
		["galleon", 211, 50, 2, 949], ["galleon", 271, 50, 3, 948], ["fluyt", 45, 12, 1, 288],
		["galleon", 373, 49, 3, 929], ["frigate", 236, 40, 2, 758], ["galleon", 383, 50, 3, 933],
		["corvette", 160, 28, 2, 508],
	]
	var ships := []
	for row in rows:
		ships.append({"type": row[0], "name": "S%d" % ships.size(), "crew": row[1], "guns": row[2], "gun_type": row[3], "shot": row[4], "provisions": 3000, "morale": 0, "damage": 0, "leaks": 0, "sail": 0})
	var battle := BattleSim.setup(world, {"ships": ships}, owner, {}, "spain", port)
	battle.kraken_battle = false
	return battle


## An open cell P and its open neighbour L nearer the fort, with a point on the run from P to L
## inside the unit's reach and short of L: [P, L, point].
func _run_into_reach(battle: BattleSim, index: int, fort: int) -> Array:
	var unit: Dictionary = battle.units[index]
	var reach := battle.open_reach(unit)
	var cells: Array = battle.level["cells"]
	for from in cells.size():
		if not battle.open_cell(from) or from == 58:
			continue
		unit["pos"] = BattleSim.cell_center(from)
		if battle.gap(unit, battle.units[fort]) <= reach:
			continue
		for leg in BattleSim.neighbours(from):
			if not battle.open_cell(int(leg)) or int(leg) == 58:
				continue
			for step in range(1, 9):
				var point := BattleSim.cell_center(from).lerp(BattleSim.cell_center(int(leg)), step / 10.0)
				unit["pos"] = point
				if battle.gap(unit, battle.units[fort]) <= reach - 2:
					return [from, int(leg), point]
	return []


## A point on the run from P toward L whose gap to the fort is exactly the unit's reach.
func _at_reach(battle: BattleSim, index: int, fort: int, run: Array) -> Vector2:
	var unit: Dictionary = battle.units[index]
	var reach := battle.open_reach(unit)
	for step in range(0, 1001):
		var point := BattleSim.cell_center(int(run[0])).lerp(BattleSim.cell_center(int(run[1])), step / 1000.0)
		unit["pos"] = point
		if battle.gap(unit, battle.units[fort]) == reach:
			return point
	return Vector2.INF


## Puts the ship on the run and lets the attack run for a while: "arrived" when it ends on L,
## "stopped" when it stays where it was, else where it is.
func _try_run(battle: BattleSim, index: int, fort: int, run: Array, hull: String, abeam: bool) -> String:
	var unit: Dictionary = battle.units[index]
	unit["ship"]["type"] = hull
	unit["pos"] = run[2]
	unit["path"] = [run[1]]
	unit["goal"] = run[1]
	unit["leg"] = run[1]
	unit["firing"] = -1
	unit["order"] = {"kind": "attack", "target": fort}
	# Bow on to the fort is as far from abeam as a heading gets; abeam() picks the nearer beam.
	unit["heading"] = BattleSim.bearing(unit["pos"], battle.units[fort]["pos"])
	if abeam:
		unit["heading"] = battle.abeam(unit, battle.units[fort])
	battle.clock = 10000
	unit["sailed"] = battle.clock
	unit["moved"] = battle.clock
	for step in 200:
		battle.clock += BattleSim.CLOCK_STEP
		battle._obey(index)
		if Vector2(unit["pos"]).is_equal_approx(BattleSim.cell_center(int(run[1]))):
			return "arrived" if (unit["path"] as Array).is_empty() else "arrived with a way left"
		if not Vector2(unit["pos"]).is_equal_approx(run[2]) and (unit["path"] as Array).is_empty() and step > 0 and hull == "corvette":
			return "corvette moved"
	if Vector2(unit["pos"]).is_equal_approx(run[2]) and (unit["path"] as Array).is_empty():
		return "stopped"
	return "at %s, path %s" % [unit["pos"], unit["path"]]

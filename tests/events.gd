extends SceneTree

# FUN_000c4a30's events, the honour for a rank, treasure, and the fleets' warnings.
func _world() -> World:
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 4})
	world.fleets = []
	world.reports.clear()
	for port in world.ports:
		port["owner"] = "neutral"
	return world


func _initialize() -> void:
	var failed := []
	var world := _world()
	var port: Dictionary = world.ports[5]
	port["owner"] = "player"
	var good := str(port["produces"][0])

	# Before month 24 nothing happens but the technology.
	world.price_word = 23
	port["population"] = 40000
	port["fort_garrison"] = 0
	world._month_event()
	if not world.reports.is_empty():
		failed.append("event too early")

	# A revolt: idle people, no garrison, no fleet: stocks gone, people halved, fort hurt.
	world.price_word = 25
	world.set_stock(port, "player", good, 50)
	port["warehouse"][good] = 40
	port["fort_damage"] = 0
	port["fort_level"] = 2
	# 1.3 0x98420: a revolt ruins no site (0x98600 is the raid's alone).
	var level_before := world.difficulty
	world.difficulty = 4
	for index in 8:
		port["plots"][index] = good
		port["plot_owners"][index] = "player"
	if not world._revolt():
		failed.append("no revolt")
	if int(port["population"]) != 20000 or world.stock(port, "player", good) != 0 or int(port["warehouse"][good]) != 0 or int(port["fort_damage"]) < 10:
		failed.append("revolt %s" % str(port["population"]))
	if (port["plots"] as Array).slice(0, 8).any(func(g): return str(g) != good):
		failed.append("a revolt ruined a site")
	world.difficulty = level_before
	# A strong garrison, or a fleet in harbor, prevents it.
	world.reports.clear()
	port["population"] = world.workforce_needed(port) * 3 / 2
	port["months_away"] = {"player": 0, "france": 0, "spain": 0, "portugal": 0}
	port["fort_garrison"] = 500
	if world._revolt():
		failed.append("revolt past the garrison")
	port["fort_garrison"] = 0
	port["population"] = 40000
	world.fleets = [{"id": "f", "port_id": str(port["id"]), "ships": [{"type": "brig"}]}]
	if world._revolt():
		failed.append("revolt past a fleet")
	world.fleets = []

	# The fire: a stock above the limit is gone (level 4 gives it a one in ten chance a try).
	var burnt := false
	for _try in 400:
		world.set_stock(port, "player", good, 60)
		if world._warehouse_fire():
			burnt = true
			break
	if not burnt or world.stock(port, "player", good) != 0:
		failed.append("fire")
	# 1.3 0x97e75: the limit is random(50) + 10, so a stock of 10 never burns.
	for _try in 400:
		world.set_stock(port, "player", good, 10)
		if world._warehouse_fire():
			failed.append("a stock of 10 burnt")
			break

	# The epidemic: over 5000 people halve; under it there is none.
	var sick := false
	for _try in 400:
		port["population"] = 8000
		port["sailors"] = 300
		if world._epidemic():
			sick = true
			break
	if not sick or int(port["population"]) != 4000:
		failed.append("epidemic")
	# 1.3 0x97fde: the sailors for hire go to 0, not half.
	if int(port.get("sailors", -1)) != 0:
		failed.append("epidemic sailors %d" % int(port.get("sailors", -1)))

	# The raid: only past the first four ports, under 4 places and 100 men, with no fleet by.
	world.fleets = []
	for other in world.ports:
		other["owner"] = "neutral"
	var target: Dictionary = world.ports[6]
	target["owner"] = "player"
	world.price_word = 30
	target["fort_level"] = 5
	target["fort_garrison"] = 200
	for _try in 300:
		if world._native_raid():
			failed.append("raid past the fort")
			break
	target["fort_level"] = 2
	target["fort_garrison"] = 0
	world.last_raid = -1
	var raided := false
	for _try in 3000:
		if world._native_raid():
			raided = true
			break
	if not raided or world.last_raid != 6:
		failed.append("no raid")

	# The honour: 1000 for each 20000 of wealth, held to 1000.
	world = _world()
	world.score_bank = 9999
	world.gold = 2000000
	var wealth := world.total_wealth()
	var before := world.gold
	world.missions.points = 0
	world.score_bank = 10001
	world.reports.clear()
	world.update_rank()
	var honour := clampi(wealth / 20000 * 1000, 1000, 10000000)
	if world.rank_index != 1 or world.reports.is_empty():
		failed.append("no rank box")
	elif int(world.reports[0]["song"]) != 28 or str(world.reports[0]["body"]).find("gull") < 0:
		failed.append("rank box %s" % str(world.reports[0]))
	if world.gold < before + honour - 1:
		failed.append("honour %d" % (world.gold - before))

	# Treasure (1.3 0x8dfa1..0x8e053, seen 2026-12-19, issue #7): a fleet sailing over a place's
	# exact point (cell, direction, sub-step) finds 20000..150000 and sails on to its course's end.
	# A course through the same cell another way finds nothing. An order offered with two months
	# or more to run, or one running, bars the find (0x9bff0), as does a Schatz aboard (0x9bd80).
	world = _world()
	var place: Array = world.treasures[world.treasure_index(Vector2i(int(world.treasures[0][0]), int(world.treasures[0][1])))]
	var cell := Vector2i(int(place[0]), int(place[1]))
	var heading: Vector2i = Balance.DIRECTIONS[int(place[2])]
	var centre := world._cell_center(cell)
	var fleet := {"name": "F", "port_id": "", "dest_id": "", "lane": [centre, centre + Vector2(heading) * world.sea_cell], "segment": 0, "segment_progress": 0, "anchor": centre, "ships": [{"type": "brig", "crew": 10}]}
	world.fleets = [fleet]
	if not world.at_treasure(centre):
		failed.append("not at the treasure")
	# Barred: an order offered with time to run, one running, a Schatz aboard. The offer is the
	# start's (a ware order), which still holds when 0x9bff0 asks 0xef280 again (issue #50).
	var bars := [["offered", 3, ""], ["active", 0, ""], ["", 0, "schatz"]]
	for bar: Array in bars:
		world.missions.phase = str(bar[0])
		world.missions.deadline = world.price_word + int(bar[1])
		fleet["ships"][0]["mission_object"] = str(bar[2])
		var probe: Dictionary = fleet.duplicate(true)
		world.fleets = [probe]
		for _move in 8:
			if world._move_once(probe, true) or world.pass_treasure(probe):
				break
		if world.treasure_index(cell) < 0:
			failed.append("found while barred by %s" % str(bar))
	world.missions.phase = "offered"
	world.missions.deadline = world.price_word + 1
	fleet["ships"][0].erase("mission_object")
	world.fleets = [fleet]
	var gold_before := world.gold
	world.reports.clear()
	var found_at := -1
	var ended := false
	for move in 8:
		if world._move_once(fleet, true):
			ended = true
			break
		if world.pass_treasure(fleet):
			found_at = move
	# 1.3 0x8e034..0x8e053: random(14) + 2 chests, paid nowhere yet (issue #29: the transfer puts
	# them on the clipboard after the board, tests/chests.gd).
	var chests: Dictionary = fleet.get("chests_found", {})
	var found := int(chests.values()[0]) if chests.size() == 1 else 0
	var boards := world.reports.filter(func(r: Dictionary) -> bool: return str(r.get("treasure", "")) != "")
	if boards.size() != 1 or not chests.has(str(boards[0]["treasure"])):
		failed.append("the treasure's board does not name its find: %s" % str(chests))
	if found_at < 0 or not ended or found < 2 or found > 15 or world.gold != gold_before:
		failed.append("the fleet did not find the treasure and sail on (at %d, ended %s, chests %s, gold %d)" % [found_at, ended, str(chests), world.gold - gold_before])
	if not world.reports.any(func(r: Dictionary) -> bool: return str(r.get("film", "")) == "escrb01"):
		failed.append("no treasure box")
	if world.treasure_index(cell) >= 0 or world.find_treasure(fleet) != 0:
		failed.append("treasure twice")
	world.missions.phase = ""
	# Another place, crossed at right angles: nothing found.
	var other: Array = world.treasures[0]
	world.treasure_index(Vector2i(int(other[0]), int(other[1])))
	var across: Vector2i = Balance.DIRECTIONS[(int(other[2]) + 2) % 8]
	var other_centre := world._cell_center(Vector2i(int(other[0]), int(other[1])))
	var passer := {"name": "P", "port_id": "", "dest_id": "", "lane": [other_centre, other_centre + Vector2(across) * world.sea_cell], "segment": 0, "segment_progress": 0, "anchor": other_centre, "ships": [{"type": "brig", "crew": 10}]}
	world.fleets = [passer]
	for _move in 8:
		if world._move_once(passer, false):
			break
		if world.pass_treasure(passer):
			failed.append("a fleet crossing the cell another way found the treasure")
			break
	fleet = passer
	world.fleets = [fleet]

	# Warnings: on the change only, once for the fleet.
	world.reports.clear()
	fleet["port_id"] = ""
	fleet["dest_id"] = "x"
	fleet["lane"] = [Vector2(0, 0), Vector2(800, 0)]
	fleet["segment"] = 0
	fleet["segment_progress"] = 0.0
	fleet["ships"] = [{"type": "brig", "cargo": {}, "crew": 40, "provisions": 230, "morale": 79}]
	world.fleet_week(fleet, true)
	var count := world.reports.size()
	if count != 2:
		failed.append("warnings %s" % str(world.reports))
	world.fleet_week(fleet, true)
	if world.reports.size() != count:
		failed.append("warned twice %s" % str(world.reports))
	# 1.3 0x18050: the king's support is 500 x TimeFact, and the discovery bonus comes unscaled.
	world = _world()
	world.outfitting = true
	var time_was := Balance.time_fact
	Balance.time_fact = 0.5
	world.discovery_bonus = 1000
	var protection_was := int((world.books["earn"] as Dictionary).get("protection", 0))
	world._settle()
	var protection := int((world.books["earn"] as Dictionary).get("protection", 0)) - protection_was
	Balance.time_fact = time_was
	if protection != Balance.KING_PROTECTION / 2 + 1000:
		failed.append("the king's support at half time %d" % protection)
	# 1.3 0x8f3af: the month's event comes at a human's round start (the dispatcher 0x78320 with
	# the cursor's nation), a parked hot-seat human's on sitting down, and not at the month's turn.
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var seated := World.new()
	seated.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5, "seats": [0, 2], "level": 4})
	# The turn makes it month 30, a month of progress.
	seated.price_word = 29
	seated.tech = 0
	seated.reports.clear()
	seated._on_new_month()
	var progress := func(w: World) -> bool: return w.reports.any(func(r: Dictionary) -> bool: return str(r.get("film", "")) == "escra01")
	if progress.call(seated):
		failed.append("the month's turn brought the event")
	seated.price_word = 60
	seated.reports.clear()
	Seats.sit(seated, seated.seats.find(2))
	if not progress.call(seated):
		failed.append("the parked human's round start brought no event")
	print("EVENTS OK" if failed.is_empty() else "EVENTS FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

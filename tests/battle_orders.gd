extends SceneTree

# The ships' commands as 1.3 runs them (notes/ghidra/battle.md, "The commands in 1.3"): the hold's
# reach, firing once engaged, the shot under way of a fleeing ship, and boarding abeam.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 5
	var failed := []
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"]))

	# The reaches in whole pixels: a long gun (type 2, R 1828) opens fire within chop(1828 x 0.074)
	# = 135 and, engaged, keeps on to 1828 x 0.111 = 202.9.
	var fight := _fight(world, at)
	var a: Dictionary = fight.units[0]
	var b: Dictionary = fight.units[1]
	if fight.open_reach(a) != 135 or absf(fight.keep_reach(a) - 202.908) > 0.01:
		failed.append("reaches %d %.3f" % [fight.open_reach(a), fight.keep_reach(a)])
	# The distance: the differences to the other's chopped point are chopped, then the root.
	a["pos"] = Vector2(100.9, 100.0)
	b["pos"] = Vector2(130.7, 140.2)
	if fight.gap(a, b) != 49:
		failed.append("gap %d" % fight.gap(a, b))

	# I, 1.3 0x5bf00: a holding ship engaged with an enemy 150 pixels off (inside 0.111 R but past
	# 0.074 R) lets it go and stops.
	a["pos"] = Vector2(300, 300)
	b["pos"] = Vector2(450, 300)
	a["order"] = {"kind": "hold"}
	a["firing"] = 1
	fight._fire_in_range(0)
	if int(a["firing"]) != -1 or int(a["target"]) != -1:
		failed.append("hold kept a target past the opening reach (%d, %d)" % [a["firing"], a["target"]])
	# Within 135 it is the target; not abeam the ship turns and does not fire.
	b["pos"] = Vector2(400, 300)
	a["heading"] = 9
	a["last_shot"] = 0
	var shot := int(a["ship"]["shot"])
	fight.clock = 1000
	fight._fire_in_range(0)
	if int(a["target"]) != 1 or int(a["ship"]["shot"]) != shot or int(a["aim"]) != fight.abeam(a, b):
		failed.append("hold: target %d, fired %s, aim %d" % [a["target"], int(a["ship"]["shot"]) != shot, a["aim"]])
	# Abeam it engages and fires.
	a["heading"] = fight.abeam(a, b)
	fight._fire_in_range(0)
	if int(a["firing"]) != 1 or int(a["ship"]["shot"]) >= shot:
		failed.append("hold abeam did not engage and fire")
	# F, 1.3 0x59106: engaged, it fires again off the beam once its interval is up, and still
	# aims abeam.
	a["heading"] = (int(a["heading"]) + 4) % 24
	shot = int(a["ship"]["shot"])
	a["volleys"] = []
	fight.clock = int(a["last_shot"]) + fight.interval(a) * 60
	fight._fire_in_range(0)
	if int(a["ship"]["shot"]) >= shot:
		failed.append("engaged ship did not fire off the beam")
	if int(a["aim"]) != fight.abeam(a, b):
		failed.append("engaged ship stopped turning abeam")

	# G, 1.3 0x59cb0: a fleeing ship fires on the move at the nearest enemy within the opening
	# reach 45 to 135 degrees off its bow, and its course stays its own.
	var run := _fight(world, at)
	var fleeing: Dictionary = run.units[0]
	var chaser: Dictionary = run.units[1]
	fleeing["pos"] = Vector2(300, 300)
	fleeing["heading"] = 3
	chaser["pos"] = Vector2(400, 300)
	var order := {"kind": "flee", "shoot": 1}
	fleeing["order"] = order
	run.clock = 1000
	shot = int(fleeing["ship"]["shot"])
	run._fire_under_way(0, order)
	if not bool(order.get("engaged", false)) or int(fleeing["ship"]["shot"]) >= shot:
		failed.append("fleeing ship did not fire abeam")
	# Dead ahead (east, heading 9) is out of the arc: no longer engaged, no shot.
	fleeing["heading"] = 9
	fleeing["last_shot"] = 0
	fleeing["volleys"] = []
	shot = int(fleeing["ship"]["shot"])
	run._fire_under_way(0, order)
	if bool(order.get("engaged", false)) or int(fleeing["ship"]["shot"]) != shot:
		failed.append("fleeing ship fired over the bow")
	# Out of the opening reach: nothing.
	fleeing["heading"] = 3
	chaser["pos"] = Vector2(450, 300)
	run._fire_under_way(0, order)
	if bool(order.get("engaged", false)) or int(fleeing["ship"]["shot"]) != shot:
		failed.append("fleeing ship fired past the reach")
	# The flight picks the nearest unit of another owner every pass.
	run.units[1]["pos"] = Vector2(320, 300)
	if run._nearest_other(0) != 1:
		failed.append("nearest other %d" % run._nearest_other(0))
	# Arc: 3 to 9 steps off the bow, either side.
	fleeing["heading"] = 3
	chaser["pos"] = Vector2(400, 300)
	var arcs := []
	for heading in [3, 6, 7, 9, 12, 15, 21, 0]:
		fleeing["heading"] = heading
		arcs.append(run._in_arc(fleeing, 1))
	if arcs != [true, true, false, false, true, true, false, true]:
		failed.append("arcs %s" % str(arcs))

	# H, 1.3 0x583c0: alongside, the boarder first keeps the target's cell and sets its clock
	# back; then it turns abeam and boards only abeam, each round more than 120 after the last.
	var raid := _fight(world, at)
	var boarder: Dictionary = raid.units[0]
	var boarded: Dictionary = raid.units[1]
	boarder["pos"] = BattleSim.cell_center(200)
	boarded["pos"] = BattleSim.cell_center(201)
	boarded["order"] = {"kind": "hold"}
	raid.command(0, {"kind": "board", "target": 1})
	raid.clock = 500
	var crew := int(boarded["ship"]["crew"])
	raid._obey(0)
	if int(boarder["order"].get("held", -1)) != 201 or int(boarder["board_time"]) != 500 - BattleSim.BOARD_STEP or int(boarded["ship"]["crew"]) != crew:
		failed.append("coming alongside: %s, clock %d" % [boarder["order"], boarder["board_time"]])
	# 0x5a250: the boarded ship, which held, boards back.
	if str(boarded["order"].get("kind", "")) != "board" or int(boarded["order"].get("target", -1)) != 0:
		failed.append("boarded ship did not board back: %s" % boarded["order"])
	boarder["heading"] = (raid.abeam(boarder, boarded) + 3) % 24
	raid.clock = 502
	raid._obey(0)
	if int(boarded["ship"]["crew"]) != crew or int(boarder["aim"]) != raid.abeam(boarder, boarded):
		failed.append("boarded off the beam")
	boarder["heading"] = raid.abeam(boarder, boarded)
	raid._obey(0)
	if int(boarded["ship"]["crew"]) >= crew:
		failed.append("no round abeam")
	crew = int(boarded["ship"]["crew"])
	raid.clock = 502 + BattleSim.BOARD_STEP
	raid._obey(0)
	if int(boarded["ship"]["crew"]) != crew:
		failed.append("a round at exactly 120")
	raid.clock = 504 + BattleSim.BOARD_STEP
	raid._obey(0)
	if int(boarded["ship"]["crew"]) >= crew:
		failed.append("no round past 120")
	# The target leaves its cell: chase again.
	boarded["pos"] = BattleSim.cell_center(202)
	raid._obey(0)
	if boarder["order"].has("held"):
		failed.append("boarder kept the old cell")

	print("BATTLE ORDERS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _fight(world: World, at: Vector2) -> BattleSim:
	var fight := BattleSim.setup(world, _fleet(at), "spain", _fleet(at), "france")
	fight.unseen = false
	return fight


func _fleet(at: Vector2) -> Dictionary:
	var ship := {"type": "frigate", "crew": 250, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
	return {"id": "t", "port_id": "", "lane": [], "pos": at, "anchor": at, "ships": [ship]}

extends SceneTree

## The step of a computer fleet as 1.3 runs it (0x8f905): the chooser and the care step 0xe1470 in
## phase 0, the move 0x8e270 in phase 1. The care step's branches (the step back inside a cell, no
## mark, a port it may enter, a mark it may not enter, the course to the mark, the refuge and the
## nearest port), the berth one move after the course's end, the sail test 0xd64f0, the choosers
## writing only the mark, the war chooser's turn to privateer and the patrol's shut mark under way,
## and the pirates' merge at sea.

var world: World
var failed: Array = []


func _initialize() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world = World.new()
	world.load_campaign("res://src/data/campaign.json")
	world.apply_chart(charts[0])
	var owner := "france"
	var nation: Dictionary = world.nations[owner]
	nation["known"] = world.ports.map(func(port: Dictionary) -> String: return str(port["id"]))
	nation["fleets"] = []
	nation["gold"] = 0
	var home := {}
	for port in world.ports:
		if str(port["owner"]) == owner:
			home = port
			break
	var far := {}
	for port in world.ports:
		if port != home and str(port["owner"]) == "neutral" and (far.is_empty() or world.sea_distance(str(home["id"]), str(port["id"])) > world.sea_distance(str(home["id"]), str(far["id"]))):
			far = port
	var spot := _open_water(home)

	# 0xd64f0: the weeks of stores are max(chop(TimeFact x 12) for orders 3..5, x 18 for the rest, 4),
	# x 3 / 4 unless full; the crew twice the least for full or a fighting order (3..6), else half as
	# much again; two thirds of the guns served for a fighting order, all for full; shot for every gun
	# for either.
	var brig := _ship("brig", 30, 30 * 13)
	var least := Balance.crew_floor("brig")
	var peaceful := {"role": Planner.ORDER_TRADE, "ships": [brig]}
	if not FleetAI.sails(world, peaceful):
		failed.append("13 weeks do not sail a trader")
	brig["provisions"] = 30 * 12
	if FleetAI.sails(world, peaceful):
		failed.append("12 weeks sail a trader")
	brig["provisions"] = 30 * 9
	var warlike := {"role": Planner.ORDER_WAR, "ships": [brig]}
	if not FleetAI.sails(world, warlike):
		failed.append("9 weeks do not sail a war fleet")
	brig["provisions"] = 30 * 8
	if FleetAI.sails(world, warlike):
		failed.append("8 weeks sail a war fleet")
	brig["provisions"] = 30 * 11
	if FleetAI.sails(world, warlike, true):
		failed.append("11 weeks sail a war fleet with full stores (12 x 3 / 4 is only without)")
	brig["provisions"] = 30 * 12
	if not FleetAI.sails(world, warlike, true):
		failed.append("12 weeks do not sail a war fleet with full stores")
	brig["crew"] = least * 3 / 2
	brig["provisions"] = int(brig["crew"]) * 20
	if not FleetAI.sails(world, peaceful) or FleetAI.sails(world, warlike):
		failed.append("one and a half times the least crew")
	brig["crew"] = 30
	brig["provisions"] = 30 * 20
	brig["guns"] = 6
	brig["shot"] = 5
	if FleetAI.sails(world, warlike) or not FleetAI.sails(world, peaceful):
		failed.append("the shot is asked of the war orders only")
	brig["shot"] = 100
	brig["guns"] = 99
	var served := FleetAI.servable_guns(brig)
	brig["guns"] = served * 3 / 2
	if not FleetAI.sails(world, warlike) or FleetAI.sails(world, warlike, true):
		failed.append("two thirds of the guns for a war order, all of them full (%d of %d)" % [served, brig["guns"]])
	brig["guns"] = 2

	# 0xe1581..0xe1592: no mark, nothing.
	var idle := _fleet("idle", Planner.ORDER_WAR, spot)
	FleetAI.care_step(world, owner, idle)
	if (idle["lane"] as Array).size() >= 2 or bool(idle.get("stranded", false)):
		failed.append("the care step acted with no mark")

	# 0xe1501..0xe157c: inside a cell (+0x1d7) the course is one move back to the cell's centre.
	var inside := _fleet("inside", Planner.ORDER_WAR, spot + Vector2(2, 0))
	FleetAI.set_mark(inside, str(far["id"]))
	FleetAI.care_step(world, owner, inside)
	var back: Array = inside["lane"]
	if back.size() != 2 or back[1] != spot or str(inside.get("dest_id", "")) != "" or FleetAI.marked_id(inside) != str(far["id"]):
		failed.append("inside a cell: lane %s, mark %s" % [back, FleetAI.marked_id(inside)])

	# 0xe161e..0xe1667: able to sail and in no need of care, the course goes to the mark.
	var bound := _fleet("bound", Planner.ORDER_WAR, spot)
	FleetAI.set_mark(bound, str(far["id"]))
	FleetAI.care_step(world, owner, bound)
	if str(bound.get("dest_id", "")) != str(far["id"]):
		failed.append("a sound fleet did not sail for its mark")

	# 0xe15a1..0xe15de: at sea on a port it may enter it does nothing, and the move berths it.
	var lying := _fleet("lying", Planner.ORDER_WAR, Vector2(home["water"]))
	FleetAI.set_mark(lying, str(far["id"]))
	nation["fleets"] = [lying]
	FleetAI.care_step(world, owner, lying)
	if (lying["lane"] as Array).size() >= 2:
		failed.append("a fleet on a port it may enter was sent on")
	if not FleetAI.berth_here(world, owner, nation, lying) or str(lying["port_id"]) != str(home["id"]):
		failed.append("the move did not berth a fleet on its own port")

	# 0xe183e..0xe1881: on its mark at sea, a mark it may not enter is cleared.
	var shut := _fleet("shut", Planner.ORDER_WAR, Vector2(far["water"]))
	FleetAI.set_mark(shut, str(far["id"]))
	far["closed"] = true
	FleetAI.care_step(world, owner, shut)
	if FleetAI.marked_id(shut) != "" or (shut["lane"] as Array).size() >= 2:
		failed.append("a shut mark was kept")
	far["closed"] = false

	# 0xe166c..0xe1823: with no stores, one cell from its own port, the fleet sails for the nearest
	# port on another cell. The remake had taken a fleet within LOOKOUT_RANGE as lying off it and left
	# it waiting there until it starved (seed 3's Portugal, month 42).
	var hungry := _fleet("hungry", Planner.ORDER_TRADE, spot)
	hungry["ships"][0]["provisions"] = 0
	FleetAI.set_mark(hungry, str(far["id"]))
	nation["fleets"] = [hungry]
	FleetAI.care_step(world, owner, hungry)
	var fill := FleetAI.reach(world, hungry)
	var nearest := {}
	var steps := 600
	for port in world.ports:
		if int(fill.get(str(port["id"]), 600)) < steps:
			steps = int(fill.get(str(port["id"]), 600))
			nearest = port
	if bool(hungry.get("stranded", false)) or str(hungry.get("dest_id", "")) != str(nearest.get("id", "")):
		failed.append("a starving fleet next to a port: course %s, waiting %s, nearest %s" % [hungry.get("dest_id", ""), hungry.get("stranded", false), nearest.get("id", "")])
	if FleetAI.marked_id(hungry) != str(far["id"]):
		failed.append("the refuge cleared the mark")

	# 0xe2a28 and the care step: the war chooser writes its port to the mark, and the care step lays
	# the course.
	var hunter := _fleet("hunter", Planner.ORDER_WAR, spot)
	hunter["ships"] = [_frigate(), _frigate()]
	nation["fleets"] = [hunter]
	FleetAI.war_turn(world, owner, hunter)
	if FleetAI.marked_id(hunter) == "" or (hunter["lane"] as Array).size() >= 2:
		failed.append("the war chooser: mark %s, lane %d" % [FleetAI.marked_id(hunter), (hunter["lane"] as Array).size()])
	else:
		FleetAI.care_step(world, owner, hunter)
		if str(hunter.get("dest_id", "")) != FleetAI.marked_id(hunter):
			failed.append("no course to the war chooser's mark")

	# 0xe25d5..0xe267c: under way, a computer's war fleet of 3 to 8 brigs and corvettes turns
	# privateer when the nation has none, with its course and mark cleared.
	var light := _fleet("light", Planner.ORDER_WAR, spot)
	light["ships"] = [_ship("brig", 40, 800), _ship("brig", 40, 800), _ship("corvette", 60, 1200)]
	FleetAI.set_mark(light, str(far["id"]))
	FleetAI.set_course(world, light, far)
	nation["fleets"] = [light]
	if world.ports_held(owner) + world.ports_held("neutral") > 3:
		FleetAI.war_turn(world, owner, light)
		if int(light["role"]) != FleetAI.ORDER_PRIVATEER or (light["lane"] as Array).size() >= 2 or FleetAI.marked_id(light) != "":
			failed.append("the war fleet under way did not turn privateer: role %d" % int(light["role"]))

	# 0xe3160 under way: a patrol whose mark has shut drops the course and the mark at once, as every
	# chooser now runs at each step (the remake's patrol had chosen only at the end of a course).
	var watch := _fleet("watch", FleetAI.ORDER_PATROL, spot)
	FleetAI.set_mark(watch, str(far["id"]))
	if not FleetAI.set_course(world, watch, far) or (watch["lane"] as Array).size() < 2:
		failed.append("no course for the patrol")
	nation["fleets"] = [watch]
	far["closed"] = true
	FleetAI.patrol_turn(world, owner, watch)
	far["closed"] = false
	if FleetAI.marked_id(watch) == str(far["id"]) or str(watch.get("dest_id", "")) == str(far["id"]):
		failed.append("a patrol under way kept a shut mark: mark %s, course %s" % [FleetAI.marked_id(watch), watch.get("dest_id", "")])

	# 0x8e2dc..0x8e311: the move after the course's end berths the fleet; a course that ends on the
	# step's last move leaves it lying on the port's point.
	for extra in [0, 1]:
		var coming := _fleet("coming-%d" % extra, Planner.ORDER_TRADE, Vector2(home["water"]) + Vector2(world.sea_cell, 0))
		coming["lane"] = [coming["anchor"], Vector2(home["water"])]
		coming["segment"] = 0
		coming["segment_progress"] = 0
		var need := world._segment_moves(coming["lane"][0], coming["lane"][1])
		var cost := maxi(1, int(Balance.MOVE_COST / Balance.range_fact))
		coming["move_left"] = roundi(world.fleet_speed(coming) * 10.0) - (need + extra - 1) * cost
		nation["fleets"] = [coming]
		var berthed := FleetAI._move(world, owner, nation, coming)
		if extra == 0 and (berthed or str(coming["port_id"]) != "" or world.fleet_position(coming) != Vector2(home["water"])):
			failed.append("a course ending on the last move berthed (%s)" % coming["port_id"])
		if extra == 1 and (not berthed or str(coming["port_id"]) != str(home["id"])):
			failed.append("a course ending with a move left did not berth")
	nation["fleets"] = []

	# 0xe341c..0xe353e: a free pirate fleet under 10 ships takes in a free one it has met at its point
	# at sea, under way too, and ends its chooser with no course and no mark.
	var pirates := world.pirates
	var sea := _open_water(far)
	var one := {"id": "pirates-a", "owner": Planner.PIRATES, "name": "A", "role": FleetAI.ORDER_PIRACY, "master": Planner.PIRATES, "port_id": "", "dest_id": "", "lane": [], "anchor": sea, "ships": [_frigate()]}
	var two := {"id": "pirates-b", "owner": Planner.PIRATES, "name": "B", "role": FleetAI.ORDER_PIRACY, "master": Planner.PIRATES, "port_id": "", "dest_id": "", "lane": [], "anchor": sea, "ships": [_frigate(), _frigate()]}
	one["met"] = {"pirates-b": true}
	FleetAI.set_mark(one, str(far["id"]))
	pirates["fleets"] = [one, two]
	world.nations[Planner.PIRATES] = pirates
	FleetAI.pirate_turn(world, one)
	world.nations.erase(Planner.PIRATES)
	if (one["ships"] as Array).size() != 3 or FleetAI.nation_fleets(pirates).has(two) or FleetAI.marked_id(one) != "":
		failed.append("pirates at sea: %d ships, the other kept %s" % [(one["ships"] as Array).size(), FleetAI.nation_fleets(pirates).has(two)])
	pirates["fleets"] = []

	# 0x9a290, the way in weeks to the nearest open port, takes 0x9a450 from every caller: the slowest
	# ship's pace with no wind (0x9a2e0, 0x9a300 / 10), held to 99. Under way in any wind the weeks are
	# the same. The remake had taken the speed in the local wind, so a fleet in a light wind found the
	# way past its stores and attacked the port it lay off (seed 21's pirates at Cadiz, 34 weeks to
	# Napoli on 12).
	var sailing := _fleet("sailing", Planner.ORDER_TRADE, spot)
	sailing["lane"] = [spot, spot + Vector2(world.sea_cell * 4, world.sea_cell)]
	var calm_weeks := maxi(int(300 / float(mini(int(world.calm_pace(sailing)), 99)) / Balance.map_scale), 1)
	var speeds := {}
	for strength in [1, 6, 16]:
		for direction in [0, 3, 6]:
			world.wind_strength = strength
			world.wind_dir = direction
			speeds[snappedf(world.fleet_speed(sailing), 0.01)] = true
			var way := FleetAI._way_weeks(world, sailing, 300)
			if way != calm_weeks:
				failed.append("way %d weeks in wind %d from %d, %d calm" % [way, strength, direction, calm_weeks])
	if speeds.size() < 2:
		failed.append("the wind did not change the speed under way (%s)" % str(speeds.keys()))

	print("CARE STEP " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _ship(hull: String, crew: int, provisions: int) -> Dictionary:
	return {"type": hull, "crew": crew, "provisions": provisions, "guns": 2, "gun_type": 1, "shot": 100, "morale": 0, "damage": 0, "leaks": 0, "cargo": {}, "sail": 0}


func _frigate() -> Dictionary:
	return {"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}


func _fleet(id: String, role: int, at: Vector2) -> Dictionary:
	return {"id": id, "owner": "france", "name": id, "role": role, "port_id": "", "dest_id": "", "lane": [], "anchor": at, "ships": [_ship("brig", 40, 800)]}


## The centre of an open sea cell next to the port's, on no port's point.
func _open_water(port: Dictionary) -> Vector2:
	var cell := world._sea_cell(Vector2(port["water"]))
	for dx in range(-1, 2):
		for dy in range(-1, 2):
			var next := cell + Vector2i(dx, dy)
			if next == cell or not world._sea_open(next):
				continue
			var centre := world._cell_center(next)
			var taken := false
			for other in world.ports:
				if world._on_point(other, Vector2i(centre.floor())):
					taken = true
			if not taken:
				return centre
	return Vector2(port["water"])

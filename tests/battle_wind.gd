extends SceneTree

# FUN_0003e750, the battle wind, and FUN_0003ef40, turning abeam to fire.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 6
	var failed := []
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"]))

	# 0x28691: (direction + 5) % 8, 8 for 0; a calm is 0.
	if BattleSim.battle_wind(Vector2i(0, 10)) != 5 or BattleSim.battle_wind(Vector2i(3, 10)) != 8 or BattleSim.battle_wind(Vector2i(7, 10)) != 4 or BattleSim.battle_wind(Vector2i(3, 0)) != 0:
		failed.append("battle wind")
	var battle := BattleSim.setup(world, _fleet(at, 1), "player", _fleet(at, 1), "spain")
	var computers := BattleSim.setup(world, _fleet(at, 1), "france", _fleet(at, 1), "spain")
	if computers.wind != 0:
		failed.append("wind with no human")

	# Wind 1: 2 slower sailing into hex 1, 1 beside it on 0 and 2, 1 faster on 3, 4 and 5.
	battle.wind = 1
	var expect := [1, 2, 1, -1, -1, -1]
	for hex in 6:
		if battle.wind_term(hex) != int(expect[hex]):
			failed.append("wind 1 hex %d: %d" % [hex, battle.wind_term(hex)])
	# Wind 4 lies between hexes 3 and 4: there is no head-on heading.
	battle.wind = 4
	expect = [-1, -1, 0, 1, 1, 0]
	for hex in 6:
		if battle.wind_term(hex) != int(expect[hex]):
			failed.append("wind 4 hex %d: %d" % [hex, battle.wind_term(hex)])
	battle.wind = 0
	if battle.wind_term(1) != 0:
		failed.append("calm")
	if battle.rose_frame() != 0:
		failed.append("calm rose")
	battle.wind = 1
	if battle.rose_frame() != 5:
		failed.append("rose %d" % battle.rose_frame())

	# The six headings: pictures 1, 5, 9, 13, 17, 21.
	if BattleSim.hex_toward(Vector2(1, 0)) != 2 or BattleSim.hex_toward(Vector2(-1, 0)) != 5 or BattleSim.hex_toward(Vector2(15, -30)) != 1 or BattleSim.hex_toward(Vector2(-15, 30)) != 4:
		failed.append("hex headings")

	# A ship is quicker with the wind behind it.
	var ship: Dictionary = battle.units[0]["ship"]
	battle.wind = 2
	if battle.pixel_time(ship, 2) - battle.pixel_time(ship, 5) != 6:
		failed.append("pixel times %d %d" % [battle.pixel_time(ship, 2), battle.pixel_time(ship, 5)])

	# Abeam: a target due east, heading east: the nearer of north and south. The ship turns
	# at most two pictures every 8 units and holds its fire until it is there.
	var a: Dictionary = battle.units[0]
	var b: Dictionary = battle.units[1]
	a["pos"] = Vector2(100, 200)
	b["pos"] = Vector2(180, 200)
	a["heading"] = 4
	if battle.abeam(a, b) != 3:
		failed.append("abeam %d" % battle.abeam(a, b))
	a["heading"] = 14
	if battle.abeam(a, b) != 15:
		failed.append("abeam south %d" % battle.abeam(a, b))
	a["heading"] = 9
	var shot := int(a["ship"]["shot"])
	battle.clock = 1000
	battle._broadside(0, 1)
	if int(a["ship"]["shot"]) != shot or int(a["aim"]) != battle.abeam(a, b):
		failed.append("fired off the beam")
	var aim := int(a["aim"])
	for step in 40:
		battle._turn(a)
	if int(a["heading"]) != aim:
		failed.append("heading %d not %d" % [a["heading"], aim])
	battle._broadside(0, 1)
	if int(a["ship"]["shot"]) >= shot:
		failed.append("did not fire abeam")
	# The long way round goes two pictures a step. 1.3 0x5976a: a step only once more than 8 has
	# built up, so 6 + 2 is not yet one and 7 + 2 is.
	a["heading"] = 0
	a["aim"] = 12
	a["turn_wait"] = 6
	battle._turn(a)
	if int(a["heading"]) != 0:
		failed.append("turned at 8 %d" % a["heading"])
	a["turn_wait"] = 7
	battle._turn(a)
	if int(a["heading"]) != 2:
		failed.append("fast turn %d" % a["heading"])
	# 1.3 0x598f0: the bearing is chopped. 7 pixels down on 40 east is 9.9 degrees below east,
	# sector 9 (the rounding gave 10 for 8 degrees and more); straight up is 3, a hair left of
	# straight down 15, and west 21.
	if BattleSim.bearing(Vector2(100, 100), Vector2(140, 107)) != 9:
		failed.append("bearing east %d" % BattleSim.bearing(Vector2(100, 100), Vector2(140, 107)))
	if BattleSim.bearing(Vector2(100, 100), Vector2(140, 112)) != 10:
		failed.append("bearing 16.7 %d" % BattleSim.bearing(Vector2(100, 100), Vector2(140, 112)))
	if BattleSim.bearing(Vector2(100, 100), Vector2(100, 50)) != 3 or BattleSim.bearing(Vector2(100, 100), Vector2(99, 150)) != 15 or BattleSim.bearing(Vector2(100, 100), Vector2(50, 100)) != 21:
		failed.append("bearings")
	# Up and right: atan(50 / -50) is -45, +360 gives 315, and (21 + 9) mod 24 is 6.
	if BattleSim.bearing(Vector2(100, 100), Vector2(150, 50)) != 6:
		failed.append("bearing north-east %d" % BattleSim.bearing(Vector2(100, 100), Vector2(150, 50)))
	print("BATTLE WIND " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _fleet(at: Vector2, count: int) -> Dictionary:
	var ships: Array = []
	for n in count:
		ships.append({"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0})
	return {"id": "t", "port_id": "", "lane": [], "pos": at, "anchor": at, "ships": ships}

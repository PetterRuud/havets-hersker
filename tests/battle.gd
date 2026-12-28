extends SceneTree

# The unseen battle (FUN_000320a0) and its hit routines FUN_00013bd0, FUN_00014050 and
# FUN_000147b0.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 7
	var failed := []

	if BattleSim.levels().size() != 40:
		failed.append("levels %d" % BattleSim.levels().size())
	# The hex layout: cell 24 (row 1, column 1) sits at x 30 + 15 - 15 - 2, y 30.
	if BattleSim.cell_pixel(24) != Vector2(28, 30):
		failed.append("cell pixel %s" % BattleSim.cell_pixel(24))
	var battle := BattleSim.new()
	battle.world = world
	battle.level = BattleSim.levels()[7]
	if battle.cell_at(BattleSim.cell_center(24)) != 24 or battle.cell_at(BattleSim.cell_center(47)) != 47:
		failed.append("cell at")
	if BattleSim.scaled(0) != 0 or BattleSim.scaled(3) != 1 or BattleSim.scaled(26) != 5:
		failed.append("scaled")

	# Interval: a type-1 gun (remake 2) waits 7 / 2 + 99 * 3 / 99 = 6 s with a steady crew.
	var steady := {"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "cargo": {}}
	var unit := {"fort": false, "ship": steady}
	if battle.interval(unit) != 6:
		failed.append("interval %d" % battle.interval(unit))
	steady["morale"] = 99
	if battle.interval(unit) != 3:
		failed.append("broken interval %d" % battle.interval(unit))
	steady["morale"] = 0
	# Servable: (200 - 20) / 7 = 25, held to the 20 guns.
	if battle.servable(unit) != 20:
		failed.append("servable %d" % battle.servable(unit))

	# A volley always lowers the target somewhere and never breaks the bounds.
	var target := {"type": "brig", "crew": 60, "guns": 6, "gun_type": 1, "shot": 100, "morale": 0, "provisions": 600, "leaks": 0, "damage": 0, "cargo": {"cloth": 5, "rum": 3}}
	for volley in 30:
		battle.ship_on_ship(steady, target)
	if int(target["crew"]) >= 60 or int(target["damage"]) <= 0 or int(target["morale"]) <= 0:
		failed.append("no harm %s" % target)
	if int(target["damage"]) > 100 or int(target["morale"]) > 99 or int(target["leaks"]) > int(world.ships["brig"]["leak_max"]):
		failed.append("bounds %s" % target)

	# Ship on fort: the garrison, damage and morale move, the town loses people.
	var port: Dictionary = world.ports[0].duplicate(true)
	port["fort_level"] = 4
	port["fort_cannons"] = 4
	port["fort_shot"] = 200
	port["fort_garrison"] = 300
	port["fort_damage"] = 0
	port["fort_morale"] = 0
	port["population"] = 20000
	battle.port = port
	for volley in 20:
		battle.ship_on_fort(steady, port)
	if int(port["fort_garrison"]) >= 300 or int(port["fort_damage"]) <= 0 or int(port["population"]) >= 20000:
		failed.append("fort untouched %d %d %d" % [port["fort_garrison"], port["fort_damage"], port["population"]])
	if BattleSim.fort_beaten({"fort_level": 0}) != 5 or BattleSim.fort_beaten({"fort_level": 3, "fort_garrison": 10}) != 2:
		failed.append("fort beaten")

	# Fleet against fleet: three armed frigates against one brig. The battle ends, the
	# stronger side wins, and the loser's ship is out of the fight.
	var strong := {"ships": [], "pos": Vector2(world.ports[0].get("water", world.ports[0]["map"]))}
	for n in 3:
		strong["ships"].append({"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}})
	var weak := {"ships": [{"type": "brig", "crew": 60, "guns": 6, "gun_type": 1, "shot": 100, "morale": 0, "provisions": 600, "leaks": 0, "damage": 0, "cargo": {}}]}
	var started := Time.get_ticks_msec()
	var fight := BattleSim.fight(world, strong, "spain", weak, "england")
	if fight.result != BattleSim.ATTACKER_WON:
		failed.append("result %d after %d" % [fight.result, fight.clock])
	if fight.winner() != "spain":
		failed.append("winner %s" % fight.winner())
	if int(fight.side_units(1)[0]["state"]) == BattleSim.FIGHTING:
		failed.append("loser still fighting")
	print("battle took %d clock units, %d ms" % [fight.clock, Time.get_ticks_msec() - started])

	# Unarmed against unarmed: with no shot left they ram and board (FUN_000211a0).
	var a := {"ships": [{"type": "brig", "crew": 60, "guns": 0, "gun_type": 1, "shot": 0, "provisions": 600, "cargo": {}}], "pos": strong["pos"]}
	var b := {"ships": [{"type": "brig", "crew": 60, "guns": 0, "gun_type": 1, "shot": 0, "provisions": 600, "cargo": {}}]}
	var idle := BattleSim.fight(world, a, "spain", b, "england")
	# It settles by itself: with no clock limit (issue #15) a stuck fight would never return.
	if idle.result not in [BattleSim.ATTACKER_WON, BattleSim.DEFENDER_WON, BattleSim.DRAW]:
		failed.append("idle %d" % idle.result)

	# Port battle: the frigates against a weak fort take it.
	var target_port: Dictionary = {}
	for candidate in world.ports:
		if str(candidate.get("owner", "")) != "spain":
			target_port = candidate
			break
	target_port["fort_level"] = 1
	target_port["fort_cannons"] = 1
	target_port["fort_shot"] = 20
	target_port["fort_garrison"] = 30
	target_port["fort_damage"] = 0
	target_port["fort_morale"] = 0
	for ship in strong["ships"]:
		ship["crew"] = 200
		ship["shot"] = 500
		ship["morale"] = 0
		ship["damage"] = 0
		ship["leaks"] = 0
	var siege := BattleSim.fight(world, strong, "spain", {}, str(target_port.get("owner", "neutral")), target_port)
	if siege.result != BattleSim.ATTACKER_WON or BattleSim.fort_beaten(target_port) == 0:
		failed.append("siege %d beaten %d" % [siege.result, BattleSim.fort_beaten(target_port)])
	print("BATTLE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

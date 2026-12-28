extends SceneTree

## 1.3 0x59470 (1.0 FUN_0003ea80): a ship's count gets the whole time since its last pixel on
## every pass, so it sails quicker than its period. 1.3 0x59534: a straight run takes a step for
## each pixel of the longer distance. 1.3 0x5a6d1: a ship with a volley in the air fires nothing.

func _initialize() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	world.apply_chart(charts[0])
	world.rng.seed = 5
	var failed: Array = []

	# The count at a period of 10 and a pass of 2 (seen_passes 0, the fixed pass): 0, 2, 6, 12 -> a
	# pixel at 8, then 14, 20, 24.
	var battle := BattleSim.new()
	battle.world = world
	battle.seen_passes = 0
	var unit := {"wait": 0}
	var taken: Array = []
	for pass_index in 12:
		battle.clock += BattleSim.CLOCK_STEP
		if battle._pixel_steps(unit, 10, 7) > 0:
			taken.append(battle.clock)
	if taken != [8, 14, 20, 24]:
		failed.append("pixels at %s, not 8, 14, 20, 24" % str(taken))
	# A ship that lay still starts its run with nothing counted for the time it lay.
	battle.clock += 500
	if battle._pixel_steps(unit, 10, 7) != 0:
		failed.append("a ship that lay still jumped")
	# A new run keeps the count but starts its time again.
	unit = {"wait": 9, "leg": 3, "moved": 0, "sailed": battle.clock}
	battle.clock += BattleSim.CLOCK_STEP
	if battle._pixel_steps(unit, 10, 4) != 0 or int(unit["wait"]) != 9:
		failed.append("a new run did not start its time again: %s" % str(unit))

	# At SHOWN_PASSES the clock moves on one pass in four, and the count still gains the whole wait
	# on every pass: 0, 2, 4, 6, 8, then 12 -> a pixel as the clock next moves. A ship that lay
	# still for passes starts again with nothing counted.
	var shown := BattleSim.new()
	shown.world = world
	var sailor := {"wait": 0}
	var counts: Array = []
	for pass_index in 9:
		shown.passes += 1
		if pass_index % 4 == 0:
			shown.clock += 2
		var took := shown._pixel_steps(sailor, 10, 7)
		counts.append(-1 if took > 0 else int(sailor["wait"]))
	if counts != [0, 0, 0, 0, 2, 4, 6, 8, -1]:
		failed.append("the shown count went %s" % str(counts))
	shown.passes += 50
	shown.clock += 500
	shown.passes += 1
	if shown._pixel_steps(sailor, 10, 7) != 0:
		failed.append("a ship that lay still for passes jumped")

	# A run down a hex side, 15 across and 30 down, is 30 steps.
	var runner := {"pos": Vector2(100, 100)}
	var steps := 0
	while not battle._step_toward(runner, Vector2(115, 130)):
		steps += 1
	if steps + 1 != 30 or Vector2(runner["pos"]) != Vector2(115, 130):
		failed.append("the run took %d steps to %s" % [steps + 1, str(runner["pos"])])

	# Under a move order a brig covers its first cell in well under 30 periods.
	var ship := {"type": "brig", "name": "Test", "crew": 60, "guns": 10, "gun_type": 2, "shot": 50, "provisions": 500, "morale": 0, "damage": 0, "leaks": 0}
	var foe := {"type": "brig", "name": "Foe", "crew": 60, "guns": 0, "gun_type": 2, "shot": 0, "provisions": 500, "morale": 0, "damage": 0, "leaks": 0}
	var fight := BattleSim.setup(world, {"ships": [ship]}, "player", {"ships": [foe]}, "spain")
	fight.auto_sides = [false, false]
	fight.wind = 0
	fight.kraken_battle = false
	var mover: Dictionary = fight.units[0]
	var here := fight.cell_at(mover["pos"])
	var goal := -1
	for next in BattleSim.neighbours(here):
		if next / BattleSim.COLS == here / BattleSim.COLS and fight.open_cell(next):
			goal = next
	if goal < 0:
		failed.append("no open cell beside the start")
	else:
		var period := fight.pixel_time(ship, 2)
		fight.command(0, {"kind": "move", "cells": [goal]})
		var began := fight.clock
		# The move order is done within a pixel of the cell's middle.
		while Vector2(mover["pos"]).distance_to(BattleSim.cell_center(goal)) > 1.0 and fight.clock < began + 30 * period:
			fight.tick()
		var took := fight.clock - began
		if took >= 30 * period * 3 / 4:
			failed.append("a cell took %d clock units at a period of %d" % [took, period])

	# A ship with a volley in the air does not fire, and waits its interval again.
	var shooter: Dictionary = fight.units[0]
	var target: Dictionary = fight.units[1]
	shooter["pos"] = Vector2(300, 240)
	target["pos"] = Vector2(300, 340)
	shooter["heading"] = fight.abeam(shooter, target)
	shooter["last_shot"] = 0
	shooter["volleys"] = []
	fight.clock += 2000
	fight._broadside(0, 1)
	var shot := int(ship["shot"])
	if (shooter["volleys"] as Array).size() != 1:
		failed.append("the first broadside did not fire")
	fight.clock += fight.interval(shooter) * 60
	fight._broadside(0, 1)
	if int(ship["shot"]) != shot or (shooter["volleys"] as Array).size() != 1:
		failed.append("a ship fired with a volley in the air")
	if int(shooter["last_shot"]) != fight.clock:
		failed.append("the interval did not start again")

	if failed.is_empty():
		print("BATTLE PACE OK")
		quit(0)
	else:
		for line in failed:
			print("FAIL ", line)
		quit(1)

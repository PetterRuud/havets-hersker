extends SceneTree

# FUN_00041510 (1.3 0x5ba70): a struck ship, and a wreck once it is 0x0b, go with the wind until land,
# the edge or a ship's cell stops them. FUN_00041d60 (1.3 0x5c290): a ship at its leak limit sinks
# when its timer runs out, and a wreck turns 0x0b only when its sinking film is over.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var failed := []
	var battle := BattleSim.new()
	battle.world = world
	battle.level = BattleSim.levels()[7]
	battle.wind = 6
	if BattleSim.hex_step(24, 2) != 25 or BattleSim.hex_step(0, 5) != -1:
		failed.append("hex step")
	var start := -1
	for cell in (battle.level["cells"] as Array).size():
		var right := BattleSim.hex_step(cell, 2)
		if battle.open_cell(cell) and right >= 0 and battle.open_cell(right) and BattleSim.hex_step(right, 2) >= 0 and battle.open_cell(BattleSim.hex_step(right, 2)):
			start = cell
			break
	var from := BattleSim.cell_center(start)
	var wreck := {"fort": false, "state": BattleSim.SUNK, "ship": {"type": "brig", "damage": 100, "leaks": 0}, "pos": from}
	battle.units = [wreck]
	# The pace is counted on the battle clock (BattleSim._pixel_steps).
	for step in 20:
		battle.clock += BattleSim.CLOCK_STEP
		battle._drift(0)
	if not Vector2(wreck["pos"]).x > from.x:
		failed.append("the wreck stayed: %s" % str(wreck["pos"]))
	var fighting := {"fort": false, "state": BattleSim.FIGHTING, "ship": {"type": "brig", "damage": 100, "leaks": 0}, "pos": from}
	battle.units = [fighting]
	battle._drift(0)
	if fighting["pos"] != from:
		failed.append("a fighting ship drifted")

	# A ship at its leak limit sinks as its timer runs out, and nothing of it drifts.
	var leak_max := int(world.ships["brig"].get("leak_max", 1))
	battle.shown = true
	var sinking := {"fort": false, "state": BattleSim.SINKING, "sink_clock": battle.clock, "ship": {"type": "brig", "damage": 100, "leaks": leak_max}, "pos": from}
	battle.units = [sinking]
	var began := battle.clock
	while int(sinking["state"]) == BattleSim.SINKING and battle.clock < began + 1000:
		battle.clock += BattleSim.CLOCK_STEP
		battle._sinking(sinking)
		battle._drift(0)
	if int(sinking["state"]) != BattleSim.SUNK or battle.clock - began != BattleSim.SINK_TIME:
		failed.append("a leaking ship sank in %d, state %d" % [battle.clock - began, int(sinking["state"])])
	for step in 100:
		battle.clock += BattleSim.CLOCK_STEP
		battle._drift(0)
	if sinking["pos"] != from:
		failed.append("a sunk ship drifted")

	# A wreck stays put while its film plays, turns 0x0b when it is over, and then drifts.
	var film_end := BattleSim.SINK_TIME + BattleSim.SINK_FILM_FRAMES * BattleSim.SINK_FILM_STEP
	var hulk := {"fort": false, "state": BattleSim.SINKING, "sink_clock": battle.clock, "ship": {"type": "brig", "damage": 100, "leaks": 0}, "pos": from}
	battle.units = [hulk]
	began = battle.clock
	var frames := []
	while int(hulk["state"]) == BattleSim.SINKING and battle.clock < began + 1000:
		battle.clock += BattleSim.CLOCK_STEP
		battle._sinking(hulk)
		battle._drift(0)
		var frame := battle.sink_film_frame(hulk)
		if not frame in frames:
			frames.append(frame)
	if battle.clock - began != film_end or hulk["pos"] != from:
		failed.append("the wreck turned after %d at %s, not %d" % [battle.clock - began, str(hulk["pos"]), film_end])
	if frames != [-1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9]:
		failed.append("the film's frames %s" % str(frames))
	for step in 40:
		battle.clock += BattleSim.CLOCK_STEP
		battle._drift(0)
	if not Vector2(hulk["pos"]).x > from.x:
		failed.append("the wreck did not drift after its film")

	# Unseen, no film plays and the wreck turns with the timer.
	battle.shown = false
	hulk = {"fort": false, "state": BattleSim.SINKING, "sink_clock": battle.clock, "ship": {"type": "brig", "damage": 100, "leaks": 0}, "pos": from}
	battle.units = [hulk]
	began = battle.clock
	while int(hulk["state"]) == BattleSim.SINKING and battle.clock < began + 1000:
		battle.clock += BattleSim.CLOCK_STEP
		battle._sinking(hulk)
	if battle.clock - began != BattleSim.SINK_TIME:
		failed.append("an unseen wreck turned after %d" % (battle.clock - began))

	# A ship in the next cell stops the drift; a wreck there does not, so wrecks heap up.
	var next := BattleSim.hex_step(start, 2)
	var drifting := {"fort": false, "state": BattleSim.SUNK, "ship": {"type": "brig", "damage": 100, "leaks": 0}, "pos": from}
	var blocker := {"fort": false, "state": BattleSim.FIGHTING, "ship": {"type": "brig", "damage": 0, "leaks": 0}, "pos": BattleSim.cell_center(next)}
	battle.units = [drifting, blocker]
	for step in 40:
		battle.clock += BattleSim.CLOCK_STEP
		battle._drift(0)
	if drifting["pos"] != from:
		failed.append("a wreck drifted into a ship's cell: %s" % str(drifting["pos"]))
	blocker["state"] = BattleSim.SUNK
	blocker["ship"]["damage"] = 100
	for step in 40:
		battle.clock += BattleSim.CLOCK_STEP
		battle._drift(0)
	if not Vector2(drifting["pos"]).x > from.x:
		failed.append("a wreck stopped at another wreck")
	# Nor does a ship that sailed off the field (0x0e), whose place is left at the edge.
	drifting["pos"] = from
	drifting["drift"] = -1
	blocker["state"] = BattleSim.ESCAPED
	blocker["pos"] = BattleSim.cell_center(next)
	for step in 40:
		battle.clock += BattleSim.CLOCK_STEP
		battle._drift(0)
	if not Vector2(drifting["pos"]).x > from.x:
		failed.append("a wreck stopped at a ship that sailed off")

	# The sinking film's chunk by the heading (1.3 0x4fa11).
	var view_script: Variant = load("res://src/view/battle/sea_battle.gd")
	var sheets := []
	for heading in 24:
		sheets.append(view_script.sink_sheet(heading))
	if sheets != [0, 0, 0, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 0, 0, 0]:
		failed.append("sinking sheets %s" % str(sheets))
	print("BATTLE DRIFT OK" if failed.is_empty() else "BATTLE DRIFT FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

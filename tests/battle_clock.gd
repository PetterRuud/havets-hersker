extends SceneTree

## The battle clock (notes/ghidra/battle.md, "The battle clock"). 1.3 0x46c70 reads DOS's time
## of day, which moves only on the BIOS tick, and adds chop(the sixtieths gone by x the speed
## scale 0x1a7900); the scale is the table 0x565f0 builds, i^5 x 30 / 22^5 + 0.5. 1.3 0x510a0,
## the unseen loop, takes the last level (0x48f8b) and runs its controllers every pass; the shown
## loop runs them on the timer +0x9e756 (period 300, 0x49462) or when the call +0x9e766 is above
## 2 (0x55658..0x556b2), set at the start (0x51ced..0x51d31). 1.3 0x574b3, 0x5a59a..0x5a5bb: the
## first volley comes as the unit engages.

func _initialize() -> void:
	var failed: Array = []

	# The speed table: level 9, the start, 0.8437; level 8 0.6907; the last, 21, 24.274.
	for row in [[8, 0.6907], [9, 0.8437], [21, 24.274]]:
		if absf(BattleSim.speed_scale(int(row[0])) - float(row[1])) > 0.001:
			failed.append("speed scale %d is %f, not %f" % [row[0], BattleSim.speed_scale(int(row[0])), row[1]])

	# A tick is 3 or 4 sixtieths, so level 9 moves the clock 2 or 3, level 8 always 2, level 21
	# 72 or 97; 182 ticks (ten seconds) at level 9 come to about 418.
	var sums := {8: 0, 9: 0, 21: 0}
	for tick in range(1, 183):
		for level in sums:
			var units := BattleSim.tick_units(tick, level)
			var allowed: Array = {8: [2], 9: [2, 3], 21: [72, 97]}[level]
			if not units in allowed:
				failed.append("tick %d at level %d moved the clock %d" % [tick, level, units])
			sums[level] += units
	if absi(int(sums[9]) - 418) > 6:
		failed.append("ten seconds at level 9 came to %d, not about 418" % sums[9])
	# The view's pace: about 41.8 units a second at level 9, however the frames fall.
	var pace := BattleSim.Pace.new()
	var paced := 0
	for frame in 600:
		paced += pace.units(1.0 / 60.0, 9)
	if absi(paced - 418) > 6:
		failed.append("ten seconds of frames at level 9 came to %d, not about 418" % paced)

	# The unseen loop: the clock moves on one pass in unseen_passes, by level 21's 72 or 97.
	var battle := _fight("england")
	if not battle.unseen:
		failed.append("a fight of two computer sides is shown")
	battle.unseen_passes = 5
	var before := battle.clock
	for pass_index in range(1, 21):
		battle.tick()
		var moved := battle.clock - before
		before = battle.clock
		if battle.result != -1:
			break
		if pass_index % 5 == 0 and not moved in [72, 97]:
			failed.append("unseen pass %d moved the clock %d, not 72 or 97" % [pass_index, moved])
		if pass_index % 5 != 0 and moved != 0:
			failed.append("unseen pass %d moved the clock %d between ticks" % [pass_index, moved])

	# The first volley comes at once, and the next waits the whole interval x 60.
	battle = _fight("england")
	var fort := -1
	var ship := -1
	for index in battle.units.size():
		if bool(battle.units[index]["fort"]):
			fort = index
		elif ship < 0:
			ship = index
	battle.clock = 500
	if int(battle.units[fort]["last_shot"]) != -1:
		failed.append("the fort's last shot starts at %d, not -1" % int(battle.units[fort]["last_shot"]))
	battle._fire(fort, ship)
	if int(battle.units[fort]["last_shot"]) != 500:
		failed.append("the fort's first volley did not come at once: last shot %d" % int(battle.units[fort]["last_shot"]))
	battle.clock = 500 + battle.interval(battle.units[fort]) * 60 - 1
	battle._fire(fort, ship)
	if int(battle.units[fort]["last_shot"]) != 500:
		failed.append("the fort fired again before its interval")
	battle.clock += 1
	battle._fire(fort, ship)
	if int(battle.units[fort]["last_shot"]) != battle.clock:
		failed.append("the fort did not fire at its interval")

	# The shown loop: a human attacker under Computerkampf at a port, so the start call is 3
	# (1, both sides on Computerkampf, a port fight with one human side) and the controllers run
	# on the first pass, the call dropping to 1; then they wait for the timer's 300.
	battle = _fight("player")
	if battle.unseen:
		failed.append("a fight with a human side is not shown")
	if battle._start_wake() != 3:
		failed.append("the start call is %d, not 3" % battle._start_wake())
	battle.tick()
	if battle.wake != 1:
		failed.append("after the first pass the call is %d, not 1" % battle.wake)
	# The controllers' own orders add nothing; a menu order adds 1 (0x5342d, ... 0x55087).
	var own := -1
	for index in battle.units.size():
		if int(battle.units[index]["side"]) == 0 and own < 0:
			own = index
	var hold := Commands.BattleOrder.new(own, {"kind": "hold"})
	hold.side = 0
	var problem := hold.on(battle)
	if problem != "" or battle.wake != 2:
		failed.append("a menu order left the call at %d (%s), not 2" % [battle.wake, problem])
	battle.tick()
	if battle.wake != 2:
		failed.append("the call moved to %d with no order and no timer" % battle.wake)
	# 0x52531..0x52543: Computerkampf turned on brings the timer round, so the controllers run
	# on the next pass and the call drops by 2.
	battle.auto_sides[0] = false
	var auto := Commands.BattleAuto.new(true)
	auto.side = 0
	auto.on(battle)
	battle.tick()
	if battle.wake != 0 or not bool(battle.auto_sides[0]):
		failed.append("Computerkampf on did not run the controllers on the next pass: call %d" % battle.wake)
	# With seen_passes the clock moves on the tick, by level 9's 2 or 3, on one pass in that many.
	battle.seen_passes = 4
	before = battle.clock
	for repeat in 12:
		battle.tick()
		var pass_index := battle.passes
		var moved := battle.clock - before
		before = battle.clock
		if pass_index % 4 == 0 and not moved in [2, 3]:
			failed.append("shown pass %d moved the clock %d, not 2 or 3" % [pass_index, moved])
		if pass_index % 4 != 0 and moved != 0:
			failed.append("shown pass %d moved the clock %d between ticks" % [pass_index, moved])

	# The game's drive (SeaBattle._process, BattleHost.step): SHOWN_PASSES passes on each BIOS tick
	# of real time, the clock moving on the tick at the view's speed. Ten seconds of frames at level
	# 9 are about 728 passes and 418 clock units, at level 8 about 364.
	for row in [[9, 418], [8, 364]]:
		var drive := _fight("player")
		if drive.unseen or drive.seen_passes != BattleSim.SHOWN_PASSES:
			failed.append("the human's fight is not shown at SHOWN_PASSES")
		var drive_pace := BattleSim.Pace.new()
		var start_clock := drive.clock
		var driven := 0
		for frame in 600:
			var due := drive_pace.passes(1.0 / 60.0, int(row[0]), drive.seen_passes)
			for each in due:
				drive.seen_level = int(row[0])
				drive.close_tick()
				driven += 1
		if absi(driven - 728) > 4:
			failed.append("ten seconds of frames came to %d passes, not about 728" % driven)
		if absi(drive.clock - start_clock - int(row[1])) > 6:
			failed.append("ten seconds at level %d came to %d units, not about %d" % [row[0], drive.clock - start_clock, row[1]])

	if failed.is_empty():
		print("PASS battle_clock")
		quit(0)
	else:
		for line in failed:
			print("FAIL battle_clock: ", line)
		quit(1)


## Dublin's fort (Spain's here) against two of save 2's Flåte A, the attacker's owner given.
func _fight(owner: String) -> BattleSim:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	world.apply_chart(charts[0])
	world.rng.seed = 7
	seed(7)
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
	var ships: Array = []
	for row in [["frigate", 300, 40, 3, 999], ["galleon", 400, 50, 3, 999]]:
		ships.append({"type": row[0], "name": "S%d" % ships.size(), "crew": row[1], "guns": row[2], "gun_type": row[3], "shot": row[4], "provisions": 3000, "morale": 0, "damage": 0, "leaks": 0, "sail": 0})
	var battle := BattleSim.setup(world, {"ships": ships}, owner, {}, "spain", port)
	battle.kraken_battle = false
	return battle

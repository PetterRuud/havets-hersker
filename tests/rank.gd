extends SceneTree

func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var failed := []
	# FUN_000a9e00: thresholds 0, 10000, 25000, 50000, 100000, 200000, 300000, 500000.
	if Balance.rank_for(9999) != 0 or Balance.rank_for(10000) != 1 or Balance.rank_for(600000) != 7:
		failed.append("thresholds")
	# The score is banked month by month, and a promotion is one rank at a time.
	world.score_bank = 499000
	world.update_rank()
	if world.rank_index != 1 or world.rank != "Trader" or world.missions.rank != 1:
		failed.append("one step %d %s" % [world.rank_index, world.rank])
	if not world.rank_months.has(1):
		failed.append("rank month not kept")
	var banked := world.score_bank
	world.update_rank()
	if world.score_bank <= banked or world.rank_index != 2:
		failed.append("second month %d %d" % [world.score_bank, world.rank_index])
	# The step shrinks as the months go by and grows with wealth.
	if Balance.rank_step(2000000, 1, 100) >= Balance.rank_step(2000000, 1, 1) or Balance.rank_step(5000000, 1, 12) <= Balance.rank_step(600000, 1, 12):
		failed.append("step shape")
	# The real game's saves (tools/rank_from_saves.py, .shots/dosbox/traces/historisk, level 2): idle
	# England banks 282, 558, 828, 1093: one port, wealth under 500 000, three other nations in play,
	# month words 0..3, cut to whole numbers.
	var banked_real := [282, 558, 828, 1093]
	var sum := 0
	for word in 4:
		sum += Balance.rank_step(400000, 1, word, Balance.GOAL_WORLD, 0, 2, 3)
		if sum != banked_real[word]:
			failed.append("real game month %d: %d, not %d" % [word, sum, banked_real[word]])
			break
	# A nation out of play counts no more: D falls from 16 to 11.
	if Balance.rank_step(400000, 1, 0, Balance.GOAL_WORLD, 0, 2, 2) >= Balance.rank_step(400000, 1, 0, Balance.GOAL_WORLD, 0, 2, 3):
		failed.append("others in play")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var game := World.new()
	game.new_game(charts[0], {"map": 0, "year": 1540, "seed": 7, "level": 2})
	if game.score_step("player", 0) != 282:
		failed.append("a new game's first step %d" % game.score_step("player", 0))
	# A month of play banks one step of month word 0: 282 at the least, as the real game's first
	# save, and more only as far as the drifting price bytes raise a nation's wealth past 500 000.
	_play_month(game)
	for bank in [game.score_bank] + game.nations.values().map(func(n: Dictionary) -> int: return int(n["score_bank"])):
		if bank < 282 or bank >= 2 * 282:
			failed.append("first month banked %d" % bank)
	# Several humans: each nation still takes one step a month (FUN_000a9e00 at its own round's end).
	var table := World.new()
	table.new_game(charts[0], {"map": 0, "year": 1540, "seed": 7, "level": 2, "seats": [0, 1]})
	var before := {}
	for owner in table.nations.keys():
		before[owner] = int(table.nations[owner]["score_bank"])
	_play_month(table)
	for owner in table.nations.keys():
		var gained := int(table.nations[owner]["score_bank"]) - int(before[owner])
		if gained < 282 or gained >= 2 * 282:
			failed.append("%s gained %d in a month at the table" % [owner, gained])
	if table.score_bank < 282 or table.score_bank >= 2 * 282:
		failed.append("the seated human gained %d" % table.score_bank)
	# 1.3 0x8f69d and 0x8ed70: a computer banks its score as its round ends, and its rank never steps
	# (the month-28 dump: banks over 10000, every rank 0).
	var rich: String = game.nations.keys()[0]
	game.nations[rich]["score_bank"] = 400000
	_play_month(game)
	if int(game.nations[rich]["rank_index"]) != 0 or int(game.nations[rich]["score_bank"]) <= 400000:
		failed.append("the computer's rank %d, bank %d" % [int(game.nations[rich]["rank_index"]), int(game.nations[rich]["score_bank"])])
	# The top rank needs the world goal won: every other nation gone and a port held.
	game.score_bank = 600000
	game.rank_index = 6
	game.update_rank()
	if game.rank_index != 6:
		failed.append("rank 7 with nations left")
	game.nations.clear()
	game.update_rank()
	if game.rank_index != 7 or game.rank != Balance.RANK_NAMES[7]:
		failed.append("rank 7 with the world won: %d" % game.rank_index)
	print("RANK " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _play_month(world: World) -> void:
	var start := world.price_word
	var guard := 0
	while world.price_word == start and guard < 400:
		guard += 1
		world.tick_step()
		while world.rounds_open:
			world.run_rounds()
			world.reports.clear()
		world.reports.clear()
		if world.seat_due:
			world.take_seat()

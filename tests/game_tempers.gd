extends SceneTree

# 1.3 0x8d8b0: a new game reseeds the generator (0xd35a0 → 0x84530) before its rules (0x95460) set
# up the nations (0x95090 → 0x16170 → 0x15db0), so each nation's temper +0x3037 = random(2)
# (0x15e0b..0x15e15) is the game's own. The remake had drawn the tempers before the seed was set,
# and every game had France 0, Spain 1 and Portugal 1; the original's 10-year trace has Portugal 0.
func _initialize() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var failed := []
	var seen := {"france": {}, "spain": {}, "portugal": {}}
	for seed in range(1, 25):
		var world := World.new()
		world.new_game(charts[0], {"map": 0, "seed": seed, "level": 2})
		var again := World.new()
		again.new_game(charts[0], {"map": 0, "seed": seed, "level": 2})
		for owner in seen.keys():
			var temper := int(world.nations[owner].get("temper", -1))
			if temper not in [0, 1]:
				failed.append("seed %d %s temper %d" % [seed, owner, temper])
			(seen[owner] as Dictionary)[temper] = true
			# The same seed gives the same game.
			if int(again.nations[owner].get("temper", -1)) != temper:
				failed.append("seed %d %s not repeated" % [seed, owner])
	# Over 24 games every country draws both tempers.
	for owner in seen.keys():
		if (seen[owner] as Dictionary).size() != 2:
			failed.append("%s always temper %s" % [owner, str((seen[owner] as Dictionary).keys())])
	# A temper of 0 keeps a nation under 300000 free gold out of war (Planner.peace_share 1.0); the
	# old fixed draw gave Portugal 1, a share held to 0.7.
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "seed": 11, "level": 2})
	var portugal: Dictionary = world.nations["portugal"]
	portugal["temper"] = 0
	if Planner.peace_share(world, "portugal", 100000) != 1.0:
		failed.append("temper 0 share %s" % Planner.peace_share(world, "portugal", 100000))
	portugal["temper"] = 1
	if absf(Planner.peace_share(world, "portugal", 100000) - 0.7) > 0.0001:
		failed.append("temper 1 share %s" % Planner.peace_share(world, "portugal", 100000))
	if failed.is_empty():
		print("game_tempers: ok")
		quit(0)
	else:
		for line in failed:
			print("FAIL " + str(line))
		quit(1)

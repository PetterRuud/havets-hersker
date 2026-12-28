extends SceneTree

# FUN_0014c500 (offers), FUN_000a9950 (delivery) and the wants tests FUN_0014c1b0,
# FUN_0014c390 and FUN_0014c0d0.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	# Before month 24 a nation wants peace and trade with everyone, and cooperation with no
	# one while there is no peace.
	if not Diplomacy.wants(world, "spain", "trade", "france") or not Diplomacy.wants(world, "spain", "peace", "player"):
		failed.append("early wants")
	if Diplomacy.wants(world, "spain", "coop", "player") or Diplomacy.wants(world, "spain", "coop", "france"):
		failed.append("coop early")
	# An offer between computer nations is taken at delivery when the receiver wants it.
	Diplomacy.send(world, "spain", "france", "trade", false)
	Diplomacy.deliver(world)
	if not Diplomacy.has(world, "spain", "trade", "france") or not Diplomacy.has(world, "france", "trade", "spain"):
		failed.append("signed")
	# A cancellation ends it on both sides.
	Diplomacy.send(world, "france", "spain", "trade", true)
	Diplomacy.deliver(world)
	if Diplomacy.has(world, "spain", "trade", "france") or Diplomacy.has(world, "france", "trade", "spain"):
		failed.append("cancelled")
	# An offer to the player waits as a question; yes signs it.
	world.reports.clear()
	Diplomacy.send(world, "portugal", "player", "peace", false)
	Diplomacy.deliver(world)
	if world.reports.is_empty() or not (world.reports[0] as Dictionary).has("treaty"):
		failed.append("no question")
	else:
		var offer: Dictionary = world.reports[0]["treaty"]
		Diplomacy.answer(world, str(offer["from"]), str(offer["kind"]), true)
		if not Diplomacy.has(world, "player", "peace", "portugal") or not Diplomacy.has(world, "portugal", "peace", "player"):
			failed.append("answer")
	# A cooperation partner's closed port takes the fleet.
	var port := {}
	for p in world.ports:
		if str(p["owner"]) == "portugal":
			port = p
			break
	port["closed"] = true
	var france: Dictionary = world.nations["france"]
	(france["known"] as Array).append(str(port["id"]))
	if FleetAI.may_enter(port, "france", france):
		failed.append("closed port open")
	Diplomacy.sign_treaty(world, "france", "portugal", "coop")
	if not FleetAI.may_enter(port, "france", france):
		failed.append("coop refused")
	# After month 24, a rich leader under 5000000 that holds half the ports or more wants
	# no trade treaty; one under 150000 gold does.
	world.price_word = 30
	world.nations["spain"]["gold"] = 100000
	if not Diplomacy.wants_trade(world, "spain", "france"):
		failed.append("poor refuses trade")
	world.nations["spain"]["gold"] = 6000000
	if Diplomacy.wants_trade(world, "spain", "france"):
		failed.append("rich wants trade")
	# 1.3 0xdcd90 from level 3: a computer never cooperates with a human, and cooperates with any
	# computer while a human holds more ports than it.
	world.difficulty = 3
	var owners := {}
	for p in world.ports:
		owners[str(p["id"])] = str(p["owner"])
	var hand := func(from: String, to: String) -> void:
		for p in world.ports:
			if str(p["owner"]) == from:
				p["owner"] = to
	var restore := func() -> void:
		for p in world.ports:
			p["owner"] = owners[str(p["id"])]
	# The player takes Portugal's and France's ports and so holds more than Spain.
	hand.call("portugal", "player")
	hand.call("france", "player")
	if world.ports_held("player") <= world.ports_held("spain"):
		failed.append("set-up: player not ahead")
	if not Diplomacy.wants_coop(world, "spain", "france") or Diplomacy.wants_coop(world, "spain", "player"):
		failed.append("level 3 coop")
	restore.call()
	hand.call("player", "spain")
	if Diplomacy.wants_coop(world, "spain", "france"):
		failed.append("level 3 coop with the human behind")
	restore.call()
	world.difficulty = 1
	# 1.3 0xdde98: war readiness counts only a human's lead in ports.
	hand.call("portugal", "france")
	world.nations["spain"]["gold"] = 200000
	var ready := Planner.war_readiness(world, "spain")
	if world.ports_held("spain") == 0 or world.ports_held("france") <= world.ports_held("spain") or world.ports_held("player") > world.ports_held("spain"):
		failed.append("set-up: readiness")
	elif ready > 0.21:
		failed.append("a computer's lead counted: %.2f" % ready)
	restore.call()
	# 1.3 0x121110 through 0x19b50: the chosen enemy is the most resented human.
	world.resentment["spain"] = {"france": 50, "player": 10}
	if FleetAI.chosen_enemy(world, "spain") != "player":
		failed.append("enemy %s, not the human" % FleetAI.chosen_enemy(world, "spain"))
	world.resentment["spain"] = {"france": 50}
	if FleetAI.chosen_enemy(world, "spain") == "france" and world.ports_held("france") > 0:
		var fewest := true
		for index in 4:
			var other := Balance.owner_for(index)
			if other != "spain" and world.ports_held(other) < world.ports_held("france"):
				fewest = false
		if not fewest:
			failed.append("resented computer taken over the fewest ports")
	world.resentment.erase("spain")
	# The rounds make offers: within a year some treaty is signed or offered.
	var fresh := World.new()
	fresh.load_campaign("res://src/data/campaign.json")
	fresh.apply_chart(charts[0])
	var questions := 0
	for _m in 12:
		for _step in Balance.ROUND_STEPS:
			fresh.tick_step()
		for report in fresh.reports:
			if (report as Dictionary).has("treaty"):
				questions += 1
		fresh.reports.clear()
	var signed := 0
	for owner in fresh.treaties.keys():
		for kind in Diplomacy.KINDS:
			signed += (fresh.treaties[owner][kind] as Array).size()
	if signed == 0 and questions == 0:
		failed.append("no diplomacy in a year")
	print("DIPLOMACY " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)) + " (signed %d, asked %d)" % [signed, questions])
	quit(0 if failed.is_empty() else 1)

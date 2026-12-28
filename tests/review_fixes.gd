extends SceneTree

## The fixes from the 2026-11-18 review, one check each, so they stay fixed.
func _initialize() -> void:
	var failed := []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]

	# A script run with -s keeps its files apart from the player's.
	var apart := UserFiles.home + "tests/"
	if UserFiles.root != apart or not SaveGame.FOLDER.begins_with(apart) or not HallOfFame.path.begins_with(apart):
		failed.append("test files in the player's folder: %s" % UserFiles.root)

	var world := World.new()
	world.new_game(charts[0], {"seed": 1540, "level": 2})

	# Selling a ship sells its own hold, not the first ship's.
	var port: Dictionary = world.ports[0]
	port["owner"] = "player"
	var good := ""
	for good_id in world.goods.keys():
		if world.unit_sell_price(port, str(good_id)) > 0:
			good = str(good_id)
			break
	var fleet := {"id": "t", "name": "T", "port_id": str(port["id"]), "dest_id": "", "lane": [], "ships": [
		{"type": "fluyt", "cargo": {good: 5}, "sail": world.tech, "crew": 0, "provisions": 0, "guns": 0, "gun_type": 1, "shot": 0, "damage": 0, "leaks": 0, "morale": 0},
		{"type": "fluyt", "cargo": {good: 5}, "sail": world.tech, "crew": 0, "provisions": 0, "guns": 0, "gun_type": 1, "shot": 0, "damage": 0, "leaks": 0, "morale": 0},
	]}
	world.fleets = [fleet]
	if good == "" or Commands.SellShip.new("t", 1).apply(world) != "":
		failed.append("ship sale refused (%s)" % good)
	elif int((fleet["ships"][0]["cargo"] as Dictionary).get(good, 0)) != 5:
		failed.append("the first ship's hold was sold: %s" % str(fleet["ships"][0]["cargo"]))

	# Men no ship has room for leave the fleet after a share-out (1.3 0xeb980 drops 0xebc80's rest).
	var crowd := {"ships": []}
	for _n in 2:
		crowd["ships"].append({"type": "brig", "cargo": {}, "sail": world.tech, "crew": 0, "provisions": 0, "guns": 0, "gun_type": 1, "shot": 0, "damage": 0, "leaks": 0, "morale": 0})
	crowd["ships"][0]["crew"] = 5000
	FleetAI.share_out(world, crowd)
	var room := int(world.ships["brig"]["crew_max"])
	for ship in crowd["ships"]:
		if int(ship["crew"]) != room:
			failed.append("share-out crew %d, room %d" % [int(ship["crew"]), room])

	# Month 0 is no 30th month.
	world.price_word = 0
	world.tech = 0
	if world._technology_step():
		failed.append("technology report at month 0")

	# The computers bank their scores on while the human waits for the top rank.
	world.rank_index = 6
	world.score_bank = 9000000
	var owner: String = world.nations.keys()[0]
	var bank := int(world.nations[owner]["score_bank"])
	world.update_rank()
	if int(world.nations[owner]["score_bank"]) == bank:
		failed.append("the computers' score froze")

	# The pirates' loan survives a nested loan.
	var after_inner: Array = []
	FleetAI._with_pirates(world, func() -> void:
		FleetAI._with_pirates(world, func() -> void: pass)
		after_inner.append(world.nations.has(Planner.PIRATES)))
	if after_inner != [true] or world.nations.has(Planner.PIRATES):
		failed.append("the pirates' loan")

	# A battle with no human is fought on the open sea.
	if int(BattleSim.choose_level(world, Vector2(port.get("map", Vector2.ZERO)), false).get("level", 0)) != 8:
		failed.append("a computer battle's level")

	# FUN_000d25c0: a town's port closed by a battle stays shut for 5 x 4 nation steps, which the
	# nations' own opening waits out; a peace partner's fleet stays in a nation's closed port.
	var town: Dictionary = {}
	var held: Dictionary = {}
	for each in world.ports:
		if str(each.get("owner", "")) == "neutral" and town.is_empty():
			town = each
		elif world.nations.has(str(each.get("owner", ""))) and held.is_empty():
			held = each
	town["closed"] = false
	world.close_port(town, 5)
	world.open_port(town, true)
	if not bool(town["closed"]) or int(town.get("close_timer", 0)) != 20:
		failed.append("town port timer %s" % str(town.get("close_timer")))
	for _step in 20:
		world.step_close_timers()
	if bool(town["closed"]):
		failed.append("the town port did not open again")
	var lord := str(held["owner"])
	held["closed"] = false
	var friend := {"id": "fleet-f", "name": "F", "port_id": str(held["id"]), "lane": [], "ships": []}
	world.fleets.append(friend)
	Diplomacy.sign_treaty(world, lord, "player", "peace")
	world.close_port(held)
	if str(friend["port_id"]) != str(held["id"]):
		failed.append("a peace partner's fleet was put out")
	world.fleets.erase(friend)

	# The wealth goal keeps a computer's peace share at 0.5 or more (0x14e492).
	var rival: String = world.nations.keys()[0]
	world.goal = Balance.GOAL_WEALTH
	var calm := Planner.peace_share(world, rival, 50000000)
	world.goal = Balance.GOAL_WORLD
	var keen := Planner.peace_share(world, rival, 50000000)
	if calm < 0.5 or keen > 0.7:
		failed.append("peace share %.2f under the wealth goal, %.2f under the world goal" % [calm, keen])

	# A malformed world is refused whole.
	var state := SaveGame.state_of(world)
	var bad := state.duplicate(true)
	(bad["missions"] as Dictionary).erase("phase")
	bad["gold"] = 1
	var gold_before := world.gold
	if SaveGame.apply_state(world, charts, bad) == "" or world.gold != gold_before:
		failed.append("a world with a short mission table")
	bad = state.duplicate(true)
	bad["human_nation"] = 77
	if SaveGame.apply_state(world, charts, bad) == "":
		failed.append("a world with nation 77")
	bad = state.duplicate(true)
	bad["gold"] = "a lot"
	if SaveGame.apply_state(world, charts, bad) == "":
		failed.append("a world with gold as text")
	if SaveGame.apply_state(world, charts, state) != "":
		failed.append("the good world was refused")

	# A new game starts clean.
	world.fees_due = 99
	world.sighted["x"] = 1
	world.rounds_open = true
	world.new_game(charts[0], {"seed": 7, "level": 2})
	if world.fees_due != 0 or not world.sighted.is_empty() or world.rounds_open or world.missions.rank != world.rank_index:
		failed.append("the last game's state reached the new one")

	# Hot seat: money for a parked human waits for them; every seat is offered orders.
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5, "seats": [0, 2], "level": 1})
	var parked := Balance.owner_for(2)
	world.pay_seller(parked, 500)
	world.missions.phase = ""
	Seats.next(world)
	if world.kontor_due != 500:
		failed.append("kontor sale to a parked human %d" % world.kontor_due)
	if world.missions.phase == "" and world.missions.offered == 0:
		failed.append("the second seat was offered no orders")

	# Nobody joins a game that has begun.
	var hello := {"game": NetLink.GAME, "protocol": NetLink.PROTOCOL, "save": SaveGame.VERSION, "name": "x", "password": "",
		"version": str(ProjectSettings.get_setting("application/config/version", ""))}
	if NetLink.hello_problem(hello, "", 1) != "" or NetLink.hello_problem(hello, "", 1, true) == "":
		failed.append("the lobby after the start")
	hello.erase("name")
	hello["name"] = 5
	if NetLink.hello_problem(hello, "", 1) == "":
		failed.append("a hello with a number for a name")

	print("REVIEW FIXES OK" if failed.is_empty() else "REVIEW FIXES FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

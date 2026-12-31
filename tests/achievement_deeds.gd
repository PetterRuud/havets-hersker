extends SceneTree

## What earns each achievement (Achievements.DEEDS), by the rules' own functions: a human's deeds at this machine, and
## nobody else's.

var _failed: Array[String] = []
var _charts: Array = []
var _keeper: Achievements


func _initialize() -> void:
	_charts = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	Achievements.path = UserFiles.at("achievement_deeds_test.json")
	_keeper = Achievements.new()
	_keeper._enter_tree()
	_check(_charts.size() == Achievements.CHARTS, "%d charts" % _charts.size())
	_ranks()
	_wins()
	_missions()
	_battles()
	_nations()
	_company()
	Seats.remote = []
	_keeper.free()
	if FileAccess.file_exists(Achievements.path):
		DirAccess.remove_absolute(Achievements.path)
	print("ACHIEVEMENT DEEDS ", "OK" if _failed.is_empty() else "FAIL\n  " + "\n  ".join(_failed))
	quit(0 if _failed.is_empty() else 1)


func _world(settings := {}) -> World:
	var world := World.new()
	world.new_game(_charts[int(settings.get("map", 0))], {"map": 0, "year": 1500, "seed": 5}.merged(settings, true))
	_keeper.earned = []
	return world


func _ranks() -> void:
	var world := _world()
	world.score_bank = 499000
	for rank in range(1, 7):
		_keeper.earned = []
		world.update_rank()
		_expect("rank %d" % rank, ["rank_%d" % rank])
	_keeper.earned = []
	world.update_rank()
	_expect("the top rank before the world is won", [])
	world.nations.clear()
	world.ports[0]["owner"] = "player"
	world.update_rank()
	_expect("the top rank", ["rank_7"])
	# It is another machine's player in the chair.
	world = _world({"seats": [0, 1]})
	Seats.remote = [0]
	world.score_bank = 499000
	world.update_rank()
	_expect("a rank of another machine's player", [])
	Seats.remote = []


func _wins() -> void:
	for goal: Array in [[Balance.GOAL_WORLD, "win_world"], [Balance.GOAL_PORTS, "win_ports"], [Balance.GOAL_WEALTH, "win_wealth"]]:
		_world({"goal": goal[0]})._human_wins()
		_expect("a win by goal %d" % goal[0], [goal[1]])
	_world({"goal": Balance.GOAL_PORTS, "level": 4})._human_wins()
	_expect("a win at the top level", ["win_hardest", "win_ports"])
	_keeper.charts = []
	for index in _charts.size():
		_world({"map": index, "goal": Balance.GOAL_PORTS})._human_wins()
		_expect("%d charts won" % (index + 1), ["win_ports"] if index < _charts.size() - 1 else ["win_all_charts", "win_ports"])
	_keeper.charts = []
	# A computer's win is nobody's here.
	var world := _world({"goal": Balance.GOAL_PORTS, "ports": 3})
	for index in 3:
		world.ports[index]["owner"] = "spain"
	world.fleets.append(_fleet("ours", 1))
	world._round_end()
	_check(world.game_over and world.winner == "spain", "Spain has not won")
	_expect("a computer's win", [])


func _missions() -> void:
	var world := _world()
	for count in range(1, 11):
		_keeper.earned = []
		world.missions.phase = "active"
		world.missions.mission_id = int(world.missions.catalog[0]["id"])
		world.missions.complete(world)
		_expect("%d missions" % count, ["mission"] if count < 10 else ["mission", "missions_10"])


func _battles() -> void:
	var world := _world()
	var ours := _fleet("ours", 4)
	world.fleets.append(ours)
	var theirs := _fleet("theirs", 2)
	theirs["owner"] = "france"
	FleetAI.nation_fleets(world.nations["france"]).append(theirs)
	for ship: Dictionary in theirs["ships"]:
		ship["crew"] = int(world.ships["frigate"]["crew_min"]) + 1
		ship["morale"] = 70
	var fight := BattleSim.fight(world, ours, "player", theirs, "france")
	_check(fight.winner() == "player", "the duel was not won")
	# As it stood: one down, the other afloat.
	theirs["ships"][0]["leaks"] = int(world.ships["frigate"]["leak_max"])
	theirs["ships"][1]["leaks"] = 0
	theirs["ships"][1]["damage"] = 10
	BattleOutcome.apply(world, fight)
	Achievements.fought(world, fight)
	_expect("a ship sunk", ["sink_ship"])
	_keeper.earned = []
	BattleOutcome.close_prize(world, true)
	_expect("a ship taken", ["take_ship"])

	# Nobody sunk, told for the side that lost.
	_keeper.earned = []
	for unit: Dictionary in fight.units:
		unit["ship"]["leaks"] = 0
	Achievements.fought(world, fight, "france")
	_expect("the beaten side", [])

	fight.defender = Planner.PIRATES
	Achievements.fought(world, fight)
	_expect("pirates beaten", ["beat_pirates"])

	var siege := BattleSim.new()
	siege.world = world
	siege.attacker = "player"
	siege.defender = "france"
	siege.port_battle = true
	siege.port = {"fort_level": 0}
	siege.result = BattleSim.ATTACKER_WON
	_keeper.earned = []
	Achievements.fought(world, siege)
	_expect("a port without a fort", [])
	siege.port["fort_level"] = 3
	Achievements.fought(world, siege)
	_expect("a port with a fort", ["take_fort"])
	_keeper.earned = []
	siege.attacker = "france"
	siege.defender = "spain"
	Achievements.fought(world, siege)
	_expect("a battle between computers", [])
	siege.attacker = "player"
	siege.result = BattleSim.TRUCE
	Achievements.fought(world, siege)
	_expect("a truce", ["truce"])

	_keeper.earned = []
	var place: Array = world.treasures[0]
	var cell := Vector2i(int(place[0]), int(place[1]))
	world.treasure_index(cell)  # gives the place its direction and its step
	_check(world.find_treasure({"id": "finder", "treasure_at": [cell, int(place[2]), int(place[3])], "ships": []}) > 0, "no treasure found")
	_expect("a treasure", ["treasure"])


func _nations() -> void:
	for ours in [false, true]:
		var world := _world()
		world.fleets.append(_fleet("ours", 1))
		if ours:
			world.war_record["player"] = {"sunk": {"france": [1, 1000]}}
		FleetAI.nation_fleets(world.nations["france"]).clear()
		for port in world.ports:
			if str(port["owner"]) == "france":
				port["owner"] = "neutral"
		world._round_end()
		_check(not world.nations.has("france"), "France is still there")
		_expect("a nation out, %s" % ("fought" if ours else "never met"), ["nation_out"] if ours else [])


func _company() -> void:
	var world := _world({"goal": Balance.GOAL_PORTS, "seats": [0, 1]})
	world._human_wins()
	_expect("a win at a table for two", ["company", "win_ports"])
	for far: Array in [[], [1]]:
		world = _world({"seats": [0, 1]})
		Seats.remote = far
		var other := Balance.owner_for(1)
		FleetAI.nation_fleets(world.nations[other]).clear()
		for port in world.ports:
			if str(port["owner"]) == other:
				port["owner"] = "neutral"
		world._round_end()
		_check(world.seats == [0], "the other human is still at the table")
		_expect("the other human out, %s" % ("at this table" if far.is_empty() else "online"), ["company"] if far.is_empty() else [])
		Seats.remote = []
	world = _world({"seats": [0, 1]})
	Seats.remote = [1]
	_check(Achievements.ours(world, "player") and not Achievements.ours(world, Balance.owner_for(1)), "whose deeds, online")
	Seats.remote = []
	_check(Achievements.ours(world, Balance.owner_for(1)) and not Achievements.ours(world, Balance.owner_for(2)), "whose deeds, in the hot seat")


func _fleet(id: String, ships: int) -> Dictionary:
	var list: Array = []
	for _n in ships:
		list.append({"type": "frigate", "crew": 200, "guns": 20, "gun_type": 1, "shot": 400, "provisions": 400, "morale": 10, "damage": 0, "leaks": 0, "cargo": {}})
	return {"id": id, "name": id, "role": 2, "port_id": "", "anchor": Vector2(300, 200), "pos": Vector2(300, 200), "lane": [], "dest_id": "", "ships": list}


## What has been earned since the world was made, and nothing else.
func _expect(what: String, deeds: Array) -> void:
	var got := _keeper.earned.duplicate()
	got.sort()
	_check(got == deeds, "%s gave %s, not %s" % [what, got, deeds])


func _check(good: bool, what: String) -> void:
	if not good:
		_failed.append(what)

extends SceneTree

# A fleeing ship sails for the side of the field opposite where its side started (the handbook,
# "Strid, våpenhvile"). A hired captain fights unseen (1.3 FUN_000559c0: no human nation in it),
# flies the pirates' flag with its master's in the corner (FUN_000b84d0), and never takes other
# pirate fleets in (FUN_000124f0).
func _initialize() -> void:
	var failed := []
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 11
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"]))
	var hunter := {"id": "pirate-1", "owner": "pirates", "name": "Henry Morgan", "role": 4, "port_id": "", "pos": at, "anchor": at, "master": "player",
		"ships": [_ship("corvette")]}
	var trader := {"id": "france-7", "owner": "france", "name": "Frankrike 3", "role": 2, "port_id": "", "pos": at, "anchor": at, "ships": []}
	for n in 10:
		trader["ships"].append(_ship("fluyt"))

	# The flight: the trader's whole side flees; the hunter holds, so only the flight is tested.
	var battle := BattleSim.setup(world, hunter, "pirates", trader, "france")
	battle.auto_sides = [false, false]
	battle.kraken_battle = false
	var own_start := Vector2.ZERO
	var count := 0
	for index in battle.units.size():
		var unit: Dictionary = battle.units[index]
		if int(unit["side"]) == 1:
			battle.command(index, {"kind": "flee"})
			own_start += Vector2(unit["start"])
			count += 1
	own_start /= count
	var edge := battle.cell_center(battle._flee_edge(battle.units.size() - 1))
	var cells: Array = battle.level.get("cells", [])
	var middle := (battle.cell_center(0) + battle.cell_center(cells.size() - 1)) / 2.0
	if edge.distance_to(own_start) <= edge.distance_to(middle * 2.0 - own_start):
		failed.append("the flight edge %s is on the side the fleet started (%s)" % [edge, own_start])
	var ticks := 0
	while battle.result == -1 and ticks < 200000:
		battle.tick()
		ticks += 1
	if battle.result != BattleSim.ATTACKER_WON:
		failed.append("result %d" % battle.result)
	# The crossing passes the hunter's guns, so not every trader gets away.
	var away := 0
	for unit in battle.units:
		if int(unit["side"]) == 1 and int(unit["state"]) == BattleSim.ESCAPED:
			away += 1
			if Vector2(unit["pos"]).distance_to(own_start) <= Vector2(unit["pos"]).distance_to(middle * 2.0 - own_start):
				failed.append("a trader left by its own side at %s" % unit["pos"])
	if away == 0:
		failed.append("no trader got away")

	# Seen or unseen: only a fight with a human nation's side comes to the screen.
	if world.involves_player({"owner": "pirates", "fleet": hunter, "target": trader, "target_owner": "france"}):
		failed.append("a hired captain's fight is shown")
	if not world.involves_player({"owner": "pirates", "fleet": {}, "target": {}, "target_owner": "player"}):
		failed.append("a fight against the player is not shown")

	# The flag: the pirates' with the master's in the corner, grey when the master is out.
	if Balance.fleet_flag_frame("pirates", {"master": "spain"}) != 13 or Balance.fleet_flag_frame("pirates", {"master": "spain"}, false) != 17:
		failed.append("hired flag %d / %d" % [Balance.fleet_flag_frame("pirates", {"master": "spain"}), Balance.fleet_flag_frame("pirates", {"master": "spain"}, false)])
	if Balance.fleet_flag_frame("pirates", {}) != 9 or Balance.fleet_flag_frame("france", {"master": "spain"}) != Balance.flag_frame("france"):
		failed.append("plain flags changed")

	# The merge: two hired captains in one port stay apart; two free pirate fleets join.
	var port_id := str(world.ports[0]["id"])
	var morgan := {"id": "pirates-a", "owner": "pirates", "master": "player", "port_id": port_id, "ships": [_ship("corvette")]}
	var kidd := {"id": "pirates-b", "owner": "pirates", "master": "player", "port_id": port_id, "ships": [_ship("brig")]}
	FleetAI.nation_fleets(world.pirates).append_array([morgan, kidd])
	FleetAI._merge_pirates(world, morgan)
	if (morgan["ships"] as Array).size() != 1 or (kidd["ships"] as Array).size() != 1:
		failed.append("hired captains merged")
	var free_a := {"id": "pirates-c", "owner": "pirates", "port_id": port_id, "ships": [_ship("corvette")]}
	var free_b := {"id": "pirates-d", "owner": "pirates", "port_id": port_id, "ships": [_ship("brig"), _ship("brig")]}
	FleetAI.nation_fleets(world.pirates).append_array([free_a, free_b])
	FleetAI._merge_pirates(world, free_a)
	if (free_a["ships"] as Array).size() != 3 or FleetAI.nation_fleets(world.pirates).has(free_b):
		failed.append("free pirates did not merge: %d ships" % (free_a["ships"] as Array).size())
	print("BATTLE FLEE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _ship(hull: String) -> Dictionary:
	if hull == "corvette":
		return {"type": "corvette", "crew": 120, "guns": 12, "gun_type": 1, "shot": 300, "morale": 0, "provisions": 2000, "leaks": 0, "damage": 0, "cargo": {}}
	if hull == "brig":
		return {"type": "brig", "crew": 60, "guns": 6, "gun_type": 1, "shot": 100, "morale": 0, "provisions": 600, "leaks": 0, "damage": 0, "cargo": {}}
	return {"type": "fluyt", "crew": 30, "guns": 0, "gun_type": 1, "shot": 0, "morale": 0, "provisions": 800, "leaks": 0, "damage": 0, "cargo": {}}

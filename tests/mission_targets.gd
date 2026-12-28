extends SceneTree

## The capture and fleet orders, and the rewards and penalties that aren't gold.
func _initialize() -> void:
	var failed := []
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 2})
	var france := Balance.owner_for(1)
	var prey := {"id": "prey", "name": "Prey", "owner": france, "role": Planner.ORDER_TRADE, "port_id": str(world.ports[1]["id"]), "dest_id": "", "lane": [], "ships": [{"type": "brig", "cargo": {}, "crew": 30}]}
	FleetAI.nation_fleets(world.nations[france]).append(prey)
	var m := world.missions
	# A new game brings the first order; this test offers its own.
	m.phase = ""
	Diplomacy.clear_treaties(world)
	# Mission 6: a trade fleet of an enemy.
	if not m.offer(world, 6) or m.target_fleet == "":
		failed.append("no fleet order offered")
	var other: Dictionary = m._target(world)
	m.accept(world)
	if m.stage != "hunt":
		failed.append("stage %s" % m.stage)
	(other["ships"] as Array).clear()
	var gold := world.gold
	m.check_hunt(world)
	if m.phase != "success" or m.succeeded != 1:
		failed.append("the fleet's end is the success")
	m.dismiss()
	# Mission 15: capture and bring home.
	(prey["ships"] as Array).append({"type": "brig", "cargo": {}, "crew": 30})
	FleetAI.nation_fleets(world.nations[france]).clear()
	FleetAI.nation_fleets(world.nations[france]).append(prey)
	if not m.offer(world, 15):
		failed.append("no capture offered")
	m.accept(world)
	var marked: Dictionary = prey["ships"][0]
	if m.stage != "capture" or not marked.has("mission_object"):
		failed.append("the object is on the ship")
	var mine := {"id": "mine", "name": "Mine", "port_id": m.goal_port, "dest_id": "", "lane": [], "ships": [marked]}
	world.fleets.append(mine)
	m.on_arrival(world, "mine", m.goal_port)
	if m.phase != "success" or marked.has("mission_object"):
		failed.append("capture home")
	m.dismiss()
	# Rewards and penalties.
	var port: Dictionary = world.ports[3]
	port["owner"] = "player"
	port["has_shipyard"] = false
	m.goal_port = str(port["id"])
	m._reward(world, {"reward": "werft"})
	if not bool(port["has_shipyard"]):
		failed.append("yard reward")
	port["fort_level"] = 2
	port["fort_ordered"] = 2
	var was := 2
	m._reward(world, {"reward": "ausbau"})
	if int(port.get("fort_ordered", 0)) != was + 1:
		failed.append("fort reward")
	m.completed_by = "mine"
	var hulls := (mine["ships"] as Array).size()
	m._reward(world, {"reward": "schiff"})
	if (mine["ships"] as Array).size() != hulls + 1:
		failed.append("ship reward")
	mine["ships"][0]["morale"] = 10
	m._penalty(world, {"penalty": "moral"})
	if int(mine["ships"][0]["morale"]) != 80:
		failed.append("morale penalty")
	m._penalty(world, {"penalty": "brandwerft"})
	if bool(port["has_shipyard"]):
		failed.append("yard penalty")
	world.gold = 100
	m._penalty(world, {"penalty": "geld", "penalty_gold": 500})
	if world.gold != 0:
		failed.append("penalty held to the gold %d" % world.gold)
	print("MISSION TARGETS OK" if failed.is_empty() else "MISSION TARGETS FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

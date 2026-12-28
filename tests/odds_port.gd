extends SceneTree

## 1.3 0x1227c0 (1.0 FUN_00111300), the port by odds that the war chooser (0x123340) and the
## diplomacy's question (0x122b80) take: a computer passes over a cooperation partner's port but not
## a peace partner's, whose score is only cut to an eighth; a human nation passes over both.

func _initialize() -> void:
	var failed: Array = []
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 5
	var owner := "spain"
	var nation: Dictionary = world.nations[owner]
	var home := {}
	for port in world.ports:
		if str(port["owner"]) == owner:
			home = port
			break
	var ships: Array = []
	for _i in 3:
		ships.append({"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0})
	var fleet := {"id": "spain-w", "owner": owner, "name": "W", "role": Planner.ORDER_WAR, "port_id": str(home["id"]), "dest_id": "", "lane": [], "ships": ships}
	nation["fleets"] = [fleet]
	var fill := FleetAI.reach(world, fleet)
	# Two ports in reach held by two other countries, their forts weak enough for the odds.
	var peace_port := {}
	var coop_port := {}
	for port in world.ports:
		var held := str(port["owner"])
		if Balance.nation_index(held) > 3 or held == owner or int(fill.get(str(port["id"]), 600)) >= 600:
			continue
		if peace_port.is_empty():
			peace_port = port
		elif held != str(peace_port["owner"]):
			coop_port = port
			break
	if coop_port.is_empty():
		failed.append("set-up: no two foreign countries' ports in reach")
	else:
		for port: Dictionary in [peace_port, coop_port]:
			port["fort_level"] = 1
			port["fort_cannons"] = 1
			port["fort_shot"] = 10
			port["fort_garrison"] = 20
			port["fort_damage"] = 0
		nation["known"] = [str(peace_port["id"]), str(coop_port["id"])]
		world.treaties[owner] = {"trade": [], "peace": [str(peace_port["owner"])], "coop": [str(coop_port["owner"])]}
		if FleetAI.port_odds(world, owner, fleet, peace_port) <= 12:
			failed.append("set-up: odds %d" % FleetAI.port_odds(world, owner, fleet, peace_port))
		var pick := FleetAI.odds_port(world, owner, fleet, fill)
		if str(pick.get("id", "")) != str(peace_port["id"]):
			failed.append("a computer picked %s, not the peace partner's %s" % [pick.get("id", ""), peace_port["id"]])
		# 0x122995: a human nation (+0x3034) passes over the peace partner's port as well.
		nation["human"] = true
		pick = FleetAI.odds_port(world, owner, fleet, fill)
		nation.erase("human")
		if not pick.is_empty():
			failed.append("a human nation picked %s" % pick.get("id", ""))
		# 0x1228b4: under 75 % of the gun ports manned, no port.
		for ship: Dictionary in ships:
			ship["crew"] = 0
		if not FleetAI.odds_port(world, owner, fleet, fill).is_empty():
			failed.append("an unmanned fleet picked a port")
	print("ODDS PORT " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

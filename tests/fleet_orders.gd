extends SceneTree

# The order plank for the player's fleets (FUN_00012a20 run for a human, 0xabbf7): trade,
# war with the "ready to attack" question, privateers and patrols.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 7
	var failed := []
	world.gold = 200000
	for port in world.ports:
		if str(port["id"]) not in world.discovered:
			world.discovered.append(str(port["id"]))
	var home: Dictionary = world.ports[0]

	# 0x1150f: knowing only its berth, a human's trader has nowhere to go and waits with its
	# order kept, without a report.
	var known := world.discovered.duplicate()
	world.discovered.assign([str(home["id"])])
	var lonely := {"id": "fleet-l", "name": "Lonely", "task": Planner.ORDER_TRADE, "port_id": str(home["id"]), "dest_id": "", "lane": [], "ships": [_ship("fluyt", 4)]}
	world.fleets.append(lonely)
	FleetAI.player_orders(world)
	if int(lonely.get("task", 0)) != Planner.ORDER_TRADE or not bool(lonely.get("waiting", false)) or not world.reports.is_empty():
		failed.append("lone trader dropped its order: task %s, waiting %s, reports %d" % [lonely.get("task"), lonely.get("waiting"), world.reports.size()])
	world.fleets.erase(lonely)
	world.discovered.assign(known)
	world.reports.clear()

	# Trade: in port the officers buy for a market and set sail on their own.
	var trader := {"id": "fleet-t", "name": "Trader", "task": Planner.ORDER_TRADE, "port_id": str(home["id"]), "dest_id": "", "lane": [], "ships": [_ship("fluyt", 4)]}
	world.fleets.append(trader)
	var gold_before := world.gold
	for day in 3:
		world.tick_step()
		if str(trader.get("dest_id", "")) != "" or world.cargo_used(trader) > 0:
			break
	if str(trader.get("dest_id", "")) == "" and world.cargo_used(trader) == 0:
		failed.append("trader idle")
	if world.gold == gold_before:
		failed.append("no gold spent")
	if world.nations.has("player"):
		failed.append("player record left in nations")
	if int(trader.get("task", 0)) != Planner.ORDER_TRADE:
		failed.append("task lost")
	world.reports.clear()

	# War: an enemy fleet in sight is not attacked at once; the player is asked.
	var at := Vector2(home.get("water", home["map"]))
	var hunter := {"id": "fleet-w", "name": "Hunter", "task": Planner.ORDER_WAR, "port_id": "", "dest_id": "", "lane": [], "anchor": at, "ships": [_ship("frigate", 20), _ship("frigate", 20)]}
	world.fleets.append(hunter)
	var prey := {"id": "spain-p", "owner": "spain", "name": "Prey", "role": Planner.ORDER_TRADE, "port_id": "", "dest_id": "", "lane": [], "anchor": at + Vector2(3, 0), "ships": [_ship("fluyt", 2)]}
	(world.nations["spain"]["fleets"] as Array).append(prey)
	world.nations["spain"]["known"] = []
	# 1.3 0xd62d0 for a human (issue #41): only a fleet on its very point, not yet on its table. Three
	# pixels away it is not prey, nor on the point once met.
	if not FleetAI.war_target_fleet(world, "player", hunter).is_empty():
		failed.append("a human's fleet hunted beyond its point")
	prey["anchor"] = at
	hunter["met"] = {"spain-p": true}
	if not FleetAI.war_target_fleet(world, "player", hunter).is_empty():
		failed.append("a human's fleet hunted a fleet it had met")
	hunter.erase("met")
	FleetAI.player_orders(world)
	var told := world.reports.filter(func(report: Dictionary) -> bool: return report.get("film", "") == "escrd11")
	if told.size() != 1 or world.reports.any(func(report: Dictionary) -> bool: return report.has("attack")):
		failed.append("the fleet did not just report it is ready: %d" % told.size())
	# Left alone, the fleet passes this prey over and looks for another target.
	if str(hunter.get("declined", "")) != "spain-p":
		failed.append("decline not kept")
	FleetAI.player_orders(world)
	if world.reports.filter(func(report: Dictionary) -> bool: return report.get("film", "") == "escrd11").size() != 1:
		failed.append("told twice")
	# 1.3 0xe2a28: the war chooser writes its new port to the mark (+0x254); the care step lays the
	# course there.
	if str(hunter.get("dest_id", "")) == "" and FleetAI.marked_id(hunter) == "":
		failed.append("no new target after the news")

	# Privateer: hunts fleets like the war fleet, so a weak fleet in sight brings the question.
	world.reports.clear()
	var raider := {"id": "fleet-k", "name": "Raider", "task": FleetAI.ORDER_PRIVATEER, "port_id": "", "dest_id": "", "lane": [], "anchor": at + Vector2(40, 40), "ships": [_ship("frigate", 20)]}
	world.fleets.append(raider)
	var mark := {"id": "france-m", "owner": "france", "name": "Mark", "role": Planner.ORDER_TRADE, "port_id": "", "dest_id": "", "lane": [], "anchor": at + Vector2(40, 40), "ships": [_ship("fluyt", 0)]}
	(world.nations["france"]["fleets"] as Array).append(mark)
	FleetAI.player_orders(world)
	var privateer_asked := false
	for report in world.reports:
		if report.get("fleet_id", "") == "fleet-k" and report.get("film", "") == "escrd11":
			privateer_asked = true
	if not privateer_asked:
		failed.append("privateer did not ask")

	# Patrol: holds its post and reports a foreign fleet coming into the area, once.
	world.reports.clear()
	var post := at + Vector2(-80, 30)
	var watch := {"id": "fleet-p", "name": "Watch", "task": FleetAI.ORDER_PATROL, "port_id": "", "dest_id": "", "lane": [], "anchor": post, "ships": [_ship("brig", 4)]}
	world.fleets.append(watch)
	FleetAI.player_orders(world)
	if Vector2(watch.get("patrol_at", Vector2.ZERO)) != post:
		failed.append("patrol post")
	var stranger := {"id": "portugal-s", "owner": "portugal", "name": "S", "role": Planner.ORDER_TRADE, "port_id": "", "dest_id": "", "lane": [], "anchor": post + Vector2(5, 0), "ships": [_ship("fluyt", 0)]}
	(world.nations["portugal"]["fleets"] as Array).append(stranger)
	FleetAI.player_orders(world)
	FleetAI.player_orders(world)
	var sightings := 0
	for report in world.reports:
		if str(report.get("title", "")) == "Watch":
			sightings += 1
	if sightings != 1:
		failed.append("patrol sightings %d" % sightings)
	# 1.3 0xd7ce0 (1.0 FUN_00104f70): the re-arm tests only that the nation is in play, so a human's
	# ordered fleet in port is armed from the human's own plan with the human's gold.
	world.fleets.clear()
	var armed := {"id": "fleet-r", "name": "Armed", "task": Planner.ORDER_WAR, "port_id": str(home["id"]), "dest_id": "", "lane": [], "ships": [_ship("frigate", 0), _ship("frigate", 0)]}
	# 60 men and 20 weeks, which the fit keeps for 5 guns a frigate, so the fit neither pays men off
	# nor sells stores (0xe9ed0, #58) and the gold only falls by the guns.
	for ship in armed["ships"]:
		ship["crew"] = 60
		ship["provisions"] = 1200
	world.fleets.append(armed)
	world.gold = 500000
	world.player_plan_at = "%d/%d" % [world.calendar_rounds, world.seat]
	var budget := {}
	for field in Planner.FIELDS:
		budget[field] = 0
	budget["war_guns"] = 200000
	world.player_plan = budget
	var gold_was := world.gold
	FleetAI.player_orders(world)
	var guns := 0
	for ship in armed["ships"]:
		guns += int(ship.get("guns", 0))
	if guns <= 0 or world.gold >= gold_was or int((world.books["spend"] as Dictionary).get("orders", 0)) <= 0:
		failed.append("the ordered fleet was not re-armed from the human's plan (guns %d, gold %d of %d)" % [guns, world.gold, gold_was])
	print("FLEET ORDERS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _ship(hull: String, guns: int) -> Dictionary:
	var crew: int = {"fluyt": 40, "frigate": 200, "brig": 40}[hull]
	return {"type": hull, "crew": crew, "guns": guns, "gun_type": 2, "shot": guns * 25, "morale": 0, "provisions": crew * 20, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}

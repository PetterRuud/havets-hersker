extends SceneTree

# FUN_00011540, computer war fleets: readiness in port, the port to attack, the siege, and
# meeting an enemy fleet at sea; and the phase steps FUN_0012dd20 / FUN_0012d650.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 5
	var failed := []
	var owner := "spain"
	var spain: Dictionary = world.nations[owner]
	spain["known"] = []
	for port in world.ports:
		(spain["known"] as Array).append(str(port["id"]))
	spain["gold"] = 500000
	var home := {}
	for port in world.ports:
		if str(port["owner"]) == owner:
			home = port
			break

	# Morale: -7 a week in port, +1 at sea. Repair: a yard mends d x 24 / 100 + 1.
	var ship := _frigate()
	ship["morale"] = 30
	world._morale_step({}, ship, true)
	world._morale_step({}, ship, false)
	if int(ship["morale"]) != 24:
		failed.append("morale %d" % ship["morale"])
	ship["damage"] = 50
	world._repair_step(ship, {"has_shipyard": true})
	if int(ship["damage"]) != 37:
		failed.append("yard repair %d" % ship["damage"])
	ship["damage"] = 50
	world._repair_step(ship, {"has_shipyard": false})
	if int(ship["damage"]) != 41:
		failed.append("port repair %d" % ship["damage"])

	# Readiness (1.3 0xd64f0 with 0 for a war order, 0xd66d0): twice the least crew, two thirds of
	# the guns served, shot for every gun, no damage, morale at most 50.
	var fleet := {"id": "spain-w", "owner": owner, "name": "W", "role": Planner.ORDER_WAR, "port_id": str(home["id"]), "dest_id": "", "lane": [], "ships": [_frigate(), _frigate()]}
	if not FleetAI.sails(world, fleet) or not FleetAI.war_ready(fleet):
		failed.append("ready fleet refused")
	fleet["ships"][0]["morale"] = 60
	if FleetAI.war_ready(fleet):
		failed.append("demoralised fleet ready")
	fleet["ships"][0]["morale"] = 0
	fleet["ships"][1]["crew"] = 30
	if FleetAI.sails(world, fleet):
		failed.append("thin crew sails")
	fleet["ships"][1]["crew"] = 200
	fleet["ships"][1]["shot"] = 19
	if FleetAI.sails(world, fleet):
		failed.append("a war fleet sails with less shot than guns")
	fleet["ships"][1]["shot"] = 500

	# FUN_00111d50's choosers.
	var guard_fill := FleetAI.reach(world, fleet)
	var weak_home := {"id": "x", "owner": owner, "fort_cannons": 1, "fort_damage": 0}
	if not FleetAI.wants_guard(world, owner, fleet, weak_home):
		failed.append("a weak fort wants no guard")
	var sound := {"id": "y", "owner": owner, "fort_cannons": 99, "fort_damage": 0}
	var owned := 0
	for held_port in world.ports:
		if str(held_port.get("owner", "")) == owner:
			owned += 1
	if owned <= 1 and FleetAI.wants_guard(world, owner, fleet, sound):
		failed.append("a sound lone fort wants a guard")
	var defended := FleetAI.defend_port(world, owner, fleet, guard_fill)
	if not defended.is_empty() and (str(defended["owner"]) != owner or int(guard_fill.get(str(defended["id"]), 600)) >= 140):
		failed.append("defends %s" % str(defended["id"]))
	# 1.3 0x15530: no stores give 0 weeks, no men 99, and at most 99.
	if FleetAI.stores_weeks({"ships": [{"crew": 10, "provisions": 100}]}) != 10 or FleetAI.stores_weeks({"ships": []}) != 0 or FleetAI.stores_weeks({"ships": [{"crew": 0, "provisions": 5}]}) != 99 or FleetAI.stores_weeks({"ships": [{"crew": 1, "provisions": 500}]}) != 99:
		failed.append("stores weeks")
	var gathered := FleetAI.gather_port(world, owner, fleet, guard_fill, {})
	if not gathered.is_empty() and (str(gathered["owner"]) != owner or not bool(gathered["has_shipyard"])):
		failed.append("gathers at %s" % str(gathered["id"]))
	var big := fleet.duplicate()
	big["ships"] = []
	for index in 10:
		big["ships"].append(fleet["ships"][0])
	if not FleetAI.gather_port(world, owner, big, guard_fill, {}).is_empty() or not FleetAI.stage_port(world, owner, big, guard_fill, {}).is_empty():
		failed.append("a full fleet went to gather")
	if FleetAI.war_port(world, owner, fleet, guard_fill).is_empty():
		failed.append("no port at all")
	# 1.3 0x122df0: with no goal a computer measures its yard stop from a peace partner's port too,
	# the human does not, and neither from a cooperation partner's.
	var partner := "france" if owner != "france" else "portugal"
	Diplomacy.sign_treaty(world, owner, partner, "peace")
	Diplomacy.sign_treaty(world, "player", partner, "peace")
	if not FleetAI.stage_reference(world, owner, partner) or FleetAI.stage_reference(world, "player", partner):
		failed.append("the yard stop's peace rule")
	Diplomacy.sign_treaty(world, owner, partner, "coop")
	if FleetAI.stage_reference(world, owner, partner) or FleetAI.stage_reference(world, owner, owner):
		failed.append("the yard stop's cooperation rule")

	# The port to attack: a weak foreign port in reach, never its own.
	(spain["fleets"] as Array).append(fleet)
	var fill := FleetAI.reach(world, fleet)
	var target := FleetAI.attack_port(world, owner, fleet, fill)
	if target.is_empty():
		failed.append("no port to attack")
	elif str(target["owner"]) == owner:
		failed.append("attacks %s" % target["owner"])
	else:
		# Make it easy prey, then sail there and lay siege.
		target["fort_level"] = 1
		target["fort_cannons"] = 1
		target["fort_shot"] = 10
		target["fort_garrison"] = 20
		target["fort_damage"] = 0
		# Send the fleet at it, as war_turn and the care step do for its pick (the mark +0x254 and the
		# course). It sails alone and Spain is rich, so no other fleet's purchases bring Spain's war
		# logic to regroup it on the way. The port is shut to it, as a nation's port is (+0x151), so
		# the move leaves it lying on the port's point (0x8e2dc..0x8e311) and the war chooser attacks
		# from there (0xe28b9); 1.3 berths a fleet in an open port when its course ends with moves left.
		spain["fleets"] = [fleet]
		spain["gold"] = 5000000
		target["closed"] = true
		FleetAI.set_mark(fleet, str(target["id"]))
		fleet["dest_id"] = str(target["id"])
		fleet["lane"] = world.sea_route(world.fleet_position(fleet), target)
		fleet["segment"] = 0
		fleet["segment_progress"] = 0.0
		fleet["port_id"] = ""
		var taken := false
		for day in 4 * Balance.ROUND_STEPS:
			world.tick_step()
			if str(target["owner"]) == owner:
				taken = true
				break
		if not taken:
			failed.append("port %s not taken (fleet at %s dest %s mark %s waiting %s)" % [target["id"], fleet.get("port_id", ""), fleet.get("dest_id", ""), FleetAI.marked_id(fleet), fleet.get("stranded", false)])

	# At sea: a weaker French fleet in sight is attacked when the odds are above 14.
	# The days above may have brought a treaty, which would spare the fleet, and another French
	# fleet near the home port, which would be sighted first.
	world.treaties.clear()
	(world.nations["france"]["fleets"] as Array).clear()
	var at: Vector2 = Vector2(home.get("water", home["map"]))
	var hunter := {"id": "spain-h", "owner": owner, "name": "H", "role": Planner.ORDER_WAR, "port_id": "", "dest_id": "", "lane": [], "anchor": at, "ships": [_frigate(), _frigate()]}
	var prey := {"id": "france-p", "owner": "france", "name": "P", "role": Planner.ORDER_TRADE, "port_id": "", "dest_id": "", "lane": [], "anchor": at + Vector2(2, 0), "ships": [_slow_trader()]}
	(spain["fleets"] as Array).append(hunter)
	(world.nations["france"]["fleets"] as Array).append(prey)
	if FleetAI.odds(world, owner, hunter, prey) <= 14:
		failed.append("odds %d" % FleetAI.odds(world, owner, hunter, prey))
	# A laden ship and an unfit one add nothing to the attacker's side.
	hunter["ships"][0]["cargo"] = {"food": 1}
	var laden := FleetAI.odds(world, owner, hunter, prey)
	hunter["ships"][0]["cargo"] = {}
	if laden >= FleetAI.odds(world, owner, hunter, prey):
		failed.append("laden odds %d" % laden)
	var foe := FleetAI.war_target_fleet(world, owner, hunter)
	if foe.is_empty() or foe["fleet"] != prey:
		failed.append("prey not sighted")
	else:
		var battle := FleetAI.engage(world, owner, hunter, foe)
		if battle.result != BattleSim.ATTACKER_WON:
			failed.append("sea battle %d" % battle.result)
	# A peace treaty spares the prey.
	Diplomacy.sign_treaty(world, "spain", "france", "peace")
	var calm := {"id": "france-q", "owner": "france", "role": Planner.ORDER_TRADE, "port_id": "", "lane": [], "anchor": at, "ships": [_slow_trader()]}
	(world.nations["france"]["fleets"] as Array).append(calm)
	if not FleetAI.war_target_fleet(world, owner, hunter).is_empty():
		failed.append("attacks a peace partner")

	# A computer fleet attacks the player's fleet too. With the game's screens the battle
	# waits as a report for the pre-battle screen; without, it is fought at once.
	var mine := {"id": "fleet-x", "name": "Ours", "port_id": "", "lane": [], "anchor": at + Vector2(-60, 0), "ships": [_slow_trader()]}
	world.fleets.append(mine)
	var raider := {"id": "portugal-r", "owner": "portugal", "role": Planner.ORDER_WAR, "port_id": "", "dest_id": "", "lane": [], "anchor": at + Vector2(-60, 0), "ships": [_frigate(), _frigate()]}
	(world.nations["portugal"]["fleets"] as Array).append(raider)
	world.battle_screens = true
	world.reports.clear()
	var seen := FleetAI.war_target_fleet(world, "portugal", raider)
	if seen.is_empty() or seen["fleet"] != mine:
		failed.append("player fleet not sighted")
	else:
		FleetAI.engage(world, "portugal", raider, seen)
		if world.pending_battles.size() != 1 or world.reports.is_empty() or not world.reports[-1].has("battle"):
			failed.append("player battle not queued")
		else:
			var fought := world.fight_battle(world.pending_battles[0])
			if fought.result != BattleSim.ATTACKER_WON or not world.pending_battles.is_empty():
				failed.append("player battle %d" % fought.result)
			if world.fleets.has(mine):
				failed.append("our beaten fleet stays listed")
			# 1.3 0x9ba40: only a fight the target came out of with every ship marks it.
			if not world.attack_marks.is_empty():
				failed.append("a lost fleet was marked %s" % str(world.attack_marks))
	world.battle_screens = false
	# 1.3 0x9ba10: a human's fleet this raider fought without loss is not attacked by it again.
	var spared := {"id": "fleet-y", "name": "Spared", "port_id": "", "lane": [], "anchor": raider["anchor"], "ships": [_slow_trader()]}
	world.fleets.append(spared)
	if not FleetAI.may_attack_fleet(world, "portugal", raider, "player", spared):
		failed.append("the raider may not attack a fresh fleet")
	world.attack_marks[world.attack_mark_key(raider, "player", spared)] = 1
	if FleetAI.may_attack_fleet(world, "portugal", raider, "player", spared):
		failed.append("the raider attacks a marked fleet")
	world.fleets.erase(spared)
	world.attack_marks.clear()

	# The map's harbor record holds each fort: Portsmouth 10 cannons, 400 shot, 150 men; Kalkutta none.
	var first: Dictionary = world.port_by_id("portsmouth")
	if int(first["fort_cannons"]) != 10 or int(first["fort_shot"]) != 400 or int(first["fort_garrison"]) != 150:
		failed.append("map fort %d %d %d" % [first["fort_cannons"], first["fort_shot"], first["fort_garrison"]])
	if int(world.port_by_id("kalkutta")["fort_level"]) != 0:
		failed.append("Kalkutta has a fort")

	# 0x110fd8: a fleet never picks the port it lies in, even a foreign one it could beat.
	var lying := {}
	for port in world.ports:
		if str(port["owner"]) == "neutral":
			lying = port
			break
	var berthed := {"id": "spain-b", "owner": owner, "role": Planner.ORDER_WAR, "port_id": str(lying["id"]), "dest_id": "", "lane": [], "ships": [_frigate(), _frigate()]}
	var picked := FleetAI.attack_port(world, owner, berthed, FleetAI.reach(world, berthed))
	if str(picked.get("id", "")) == str(lying["id"]):
		failed.append("the fleet attacks the port it lies in")

	# FUN_00113660: a big fort by the plain count, a small one played out.
	spain["strength"] = 100
	var storm := {"id": "spain-s", "owner": owner, "role": Planner.ORDER_WAR, "port_id": "", "ships": [_frigate(), _frigate()]}
	var fort := {"id": "x", "owner": "neutral", "fort_cannons": 30, "fort_garrison": 3000, "fort_gun_type": 2, "fort_damage": 0, "fort_level": 30}
	if FleetAI.fort_manned(fort) != 30 or FleetAI.fort_manned({"fort_cannons": 10, "fort_garrison": 40, "fort_gun_type": 2}) != 4:
		failed.append("manned fort guns")
	if FleetAI.fort_falls(world, owner, storm, fort):
		failed.append("big fort falls to two frigates")
	fort["fort_damage"] = 98
	if not FleetAI.fort_falls(world, owner, storm, fort):
		failed.append("ruined big fort holds")
	var small := {"id": "y", "owner": "neutral", "fort_cannons": 7, "fort_garrison": 800, "fort_gun_type": 3, "fort_damage": 0, "fort_level": 11}
	var lone := {"id": "spain-l", "owner": owner, "role": Planner.ORDER_WAR, "port_id": "", "ships": [_frigate()]}
	lone["ships"][0]["guns"] = 2
	for attempt in 20:
		if FleetAI.fort_falls(world, owner, lone, small):
			failed.append("two guns beat a full fort")
			break
	small["fort_garrison"] = 70
	small["fort_cannons"] = 1
	small["fort_level"] = 1
	var falls := 0
	for attempt in 20:
		falls += 1 if FleetAI.fort_falls(world, owner, storm, small) else 0
	if falls < 15:
		failed.append("weak fort stands %d" % (20 - falls))
	small["fort_garrison"] = 15
	if not FleetAI.fort_falls(world, owner, lone, small):
		failed.append("empty fort stands")
	# FUN_00112fb0's upper tiers: 9 guns allow 19 damage and want 50 men over the least.
	var tiered := _frigate()
	tiered["damage"] = 20
	if FleetAI._storms(world, tiered, 9) or not FleetAI._storms(world, tiered, 8):
		failed.append("storm tiers by damage")

	# The end of FUN_00110ed0: at level 4 a human with over 5 ports and 3 more than the nation.
	var held: Dictionary = {}
	for port in world.ports:
		held[port["id"]] = port["owner"]
		port["owner"] = "neutral"
	world.difficulty = 4
	for index in 6:
		world.ports[index]["owner"] = "player"
	world.ports[6]["owner"] = owner
	if not FleetAI._goes_for_human(world, owner):
		failed.append("level 4 ignores the human's lead")
	world.difficulty = 3
	if FleetAI._goes_for_human(world, owner):
		failed.append("level 3 goes for the ports alone")
	world.difficulty = 0
	for port in world.ports:
		port["owner"] = held[port["id"]]

	# FUN_00105410, the war fleet's service: under the budget less 40000 it buys from the yard,
	# galleon first; over the budget and under 150000 gold it sells its first ship.
	var yard := {}
	for port in world.ports:
		if str(port["owner"]) == owner and bool(port.get("has_shipyard", false)):
			yard = port
			break
	if yard.is_empty():
		failed.append("no own yard for the service")
	else:
		(yard["yard_work"] as Dictionary)["galleon"] = 1
		(yard["yard_work"] as Dictionary)["frigate"] = 0
		(yard["yard_work"] as Dictionary)["corvette"] = 0
		(yard["yard_work"] as Dictionary)["brig"] = 0
		var service := {"id": "spain-s", "owner": owner, "name": "S", "role": Planner.ORDER_WAR, "port_id": str(yard["id"]), "dest_id": "", "lane": [], "ships": [_frigate()]}
		var keep: Array = FleetAI.nation_fleets(spain).duplicate()
		FleetAI.nation_fleets(spain).clear()
		FleetAI.nation_fleets(spain).append(service)
		spain["gold"] = 500000
		spain["plan"] = {"war_ships": 10000000}
		FleetAI.war_service(world, owner, service, yard)
		if (service["ships"] as Array).size() != 2 or str(service["ships"][1]["type"]) != "galleon":
			failed.append("service bought %s" % str((service["ships"] as Array).map(func(s): return s["type"])))
		spain["plan"] = {"war_ships": 0}
		spain["gold"] = 100000
		FleetAI.war_service(world, owner, service, yard)
		if (service["ships"] as Array).size() != 1 or str(service["ships"][0]["type"]) != "galleon":
			failed.append("over budget the first ship is not sold")
		# The head: fluyts under the trade budget go to a new trade fleet with an escort.
		service["ships"] = [_frigate(), _slow_trader(), _slow_trader()]
		service["ships"].append({"type": "corvette", "crew": 60, "guns": 8, "gun_type": 1, "shot": 100, "morale": 0, "provisions": 900, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0})
		spain["plan"] = {"war_ships": 0, "trade_ships": 10000000}
		spain["gold"] = 500000
		FleetAI._hand_off_fluyts(world, owner, service, yard)
		var traders := FleetAI.nation_fleets(spain).filter(func(f): return int(f.get("role", 0)) == Planner.ORDER_TRADE)
		if traders.size() != 1 or (traders[0]["ships"] as Array).size() != 3 or (service["ships"] as Array).size() != 1:
			failed.append("fluyt hand-off left %d war ships" % (service["ships"] as Array).size())
		# 1.3 0xd828b: with no corvette or brig a frigate escorts, and the war fleet keeps one ship.
		FleetAI.nation_fleets(spain).clear()
		FleetAI.nation_fleets(spain).append(service)
		service["ships"] = [_frigate(), _frigate(), _slow_trader()]
		FleetAI._hand_off_fluyts(world, owner, service, yard)
		var escorted := FleetAI.nation_fleets(spain).filter(func(f): return int(f.get("role", 0)) == Planner.ORDER_TRADE)
		if escorted.size() != 1 or (escorted[0]["ships"] as Array).map(func(x): return x["type"]) != ["fluyt", "frigate"] or (service["ships"] as Array).size() != 1:
			failed.append("the frigate escort: %s" % str(escorted.map(func(f): return (f["ships"] as Array).map(func(x): return x["type"]))))
		# 1.3 0xd8640, the privateer's service: a fluyt and a galleon go to a new trade fleet with a
		# frigate before the corvette; under the budget less 40000 it buys a corvette, then a brig.
		var corvette := {"type": "corvette", "crew": 60, "guns": 8, "gun_type": 1, "shot": 100, "morale": 0, "provisions": 900, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
		var galleon := _frigate()
		galleon["type"] = "galleon"
		var corsair := {"id": "spain-k", "owner": owner, "name": "K", "role": FleetAI.ORDER_PRIVATEER, "port_id": str(yard["id"]), "dest_id": "", "lane": [], "ships": [corvette.duplicate(), corvette.duplicate(), _frigate(), _slow_trader(), galleon]}
		FleetAI.nation_fleets(spain).clear()
		FleetAI.nation_fleets(spain).append(corsair)
		spain["plan"] = {"war_ships": 0, "trade_ships": 10000000}
		spain["gold"] = 500000
		FleetAI.privateer_service(world, owner, corsair, yard)
		var handed := FleetAI.nation_fleets(spain).filter(func(f): return int(f.get("role", 0)) == Planner.ORDER_TRADE)
		if handed.size() != 1 or (handed[0]["ships"] as Array).map(func(x): return x["type"]) != ["fluyt", "galleon", "frigate", "corvette"] \
				or (corsair["ships"] as Array).map(func(x): return x["type"]) != ["corvette"]:
			failed.append("the privateer's hand-off: %s, kept %s" % [str(handed.map(func(f): return (f["ships"] as Array).map(func(x): return x["type"]))), str((corsair["ships"] as Array).map(func(x): return x["type"]))])
		# The margin: a trade budget not over the fleet's value + 5000 sells the fluyt instead.
		FleetAI.nation_fleets(spain).clear()
		FleetAI.nation_fleets(spain).append(corsair)
		corsair["ships"] = [corvette.duplicate(), _slow_trader()]
		var worth := 0
		for kept in corsair["ships"]:
			worth += Planner.ship_value(world, kept)
		spain["plan"] = {"war_ships": 0, "trade_ships": worth + 5000}
		FleetAI.privateer_service(world, owner, corsair, yard)
		if FleetAI.nation_fleets(spain).size() != 1 or (corsair["ships"] as Array).map(func(x): return x["type"]) != ["corvette"]:
			failed.append("the privateer's margin: %d fleets, kept %s" % [FleetAI.nation_fleets(spain).size(), str((corsair["ships"] as Array).map(func(x): return x["type"]))])
		# The buys: a corvette, then a brig; no galleon or frigate.
		(yard["yard_work"] as Dictionary)["galleon"] = 1
		(yard["yard_work"] as Dictionary)["frigate"] = 1
		(yard["yard_work"] as Dictionary)["corvette"] = 1
		(yard["yard_work"] as Dictionary)["brig"] = 1
		spain["plan"] = {"war_ships": 10000000, "trade_ships": 0}
		FleetAI.privateer_service(world, owner, corsair, yard)
		if (corsair["ships"] as Array).map(func(x): return x["type"]) != ["corvette", "corvette", "brig"]:
			failed.append("the privateer bought %s" % str((corsair["ships"] as Array).map(func(x): return x["type"])))
		FleetAI.nation_fleets(spain).clear()
		FleetAI.nation_fleets(spain).append_array(keep)

	# 1.3 0x122280's treaty tests: a computer still names a peace partner's port (its score an
	# eighth), a human does not, and neither names a cooperation partner's.
	var treaty_world := World.new()
	treaty_world.load_campaign("res://src/data/campaign.json")
	treaty_world.apply_chart(charts[0])
	var prey_port := treaty_world.port_by_id("nantes")
	for port in treaty_world.ports:
		if port != prey_port:
			port["owner"] = "spain"
	prey_port["fort_cannons"] = 0
	var raiders := {"id": "spain-t", "owner": "spain", "role": Planner.ORDER_WAR, "port_id": "", "dest_id": "", "lane": [], "anchor": Vector2(treaty_world.port_by_id("cadiz")["water"]), "ships": [_frigate(), _frigate(), _frigate()]}
	var spain_record: Dictionary = treaty_world.nations["spain"]
	spain_record["known"] = treaty_world.ports.map(func(port: Dictionary) -> String: return str(port["id"]))
	spain_record["gold"] = 500000
	(spain_record["fleets"] as Array).append(raiders)
	Diplomacy.sign_treaty(treaty_world, "spain", "france", "peace")
	if FleetAI.attack_port(treaty_world, "spain", raiders, FleetAI.reach(treaty_world, raiders)) != prey_port:
		failed.append("a computer passed over its peace partner's port")
	treaty_world.nations["player"] = {"gold": 500000, "known": spain_record["known"], "fleets": [], "treaties": {}, "human": true}
	for port in treaty_world.ports:
		if port != prey_port:
			port["owner"] = "player"
	var player_raiders := raiders.duplicate(true)
	player_raiders["owner"] = "player"
	if FleetAI.attack_port(treaty_world, "player", player_raiders, FleetAI.reach(treaty_world, player_raiders)) != prey_port:
		failed.append("a human passed over a port with no treaty")
	Diplomacy.sign_treaty(treaty_world, "player", "france", "peace")
	treaty_world.nations["player"]["treaties"] = treaty_world.treaties.get("player", {})
	if not FleetAI.attack_port(treaty_world, "player", player_raiders, FleetAI.reach(treaty_world, player_raiders)).is_empty():
		failed.append("a human named its peace partner's port")
	treaty_world.nations.erase("player")
	for port in treaty_world.ports:
		if port != prey_port:
			port["owner"] = "spain"
	Diplomacy.sign_treaty(treaty_world, "spain", "france", "coop")
	if not FleetAI.attack_port(treaty_world, "spain", raiders, FleetAI.reach(treaty_world, raiders)).is_empty():
		failed.append("a computer named its cooperation partner's port")

	# 1.3 0xb0b50 → 0xb09b0: a computer's fleet attacks a port only with 4 guns and a ship that
	# makes headway; a human's has no gun test; none while berthed or waiting.
	var nantes := treaty_world.port_by_id("nantes")
	treaty_world.nations["france"]["treaties"] = {}
	treaty_world.treaties.erase("france")
	treaty_world.treaties.erase("spain")
	treaty_world.treaties.erase("player")
	var stalled := {"id": "spain-z", "owner": "spain", "role": Planner.ORDER_WAR, "port_id": "", "ships": [_frigate()]}
	if not FleetAI.may_attack_port(treaty_world, "spain", stalled, nantes):
		failed.append("a whole frigate may not attack")
	stalled["ships"][0]["crew"] = 0
	if FleetAI.may_attack_port(treaty_world, "spain", stalled, nantes):
		failed.append("a frigate that cannot sail attacked")
	var unarmed := {"id": "fleet-z", "owner": "player", "task": Planner.ORDER_WAR, "port_id": "", "ships": [_slow_trader()]}
	unarmed["ships"][0]["guns"] = 0
	if not FleetAI.may_attack_port(treaty_world, "player", unarmed, nantes):
		failed.append("a human's fleet was asked for guns")
	unarmed["port_id"] = "cadiz"
	if FleetAI.may_attack_port(treaty_world, "player", unarmed, nantes):
		failed.append("a berthed fleet attacked")

	print("WAR FLEETS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _frigate() -> Dictionary:
	return {"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}


func _slow_trader() -> Dictionary:
	# A fluyt: slower than the frigates, so they can catch it (FUN_00113e20).
	return {"type": "fluyt", "crew": 40, "guns": 4, "gun_type": 1, "shot": 60, "morale": 0, "provisions": 600, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}

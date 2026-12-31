extends SceneTree

# FUN_0002dcb0: a fleet in the port takes the fort's place. A computer owner sends the fleet
# with the most guns manned; the human chooses on the battle screen.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 9
	var failed := []
	var port: Dictionary = {}
	for candidate in world.ports:
		if str(candidate.get("owner", "")) == "spain":
			port = candidate
			break
	port["fort_level"] = 4
	port["fort_cannons"] = 10
	port["fort_garrison"] = 200
	port["fort_shot"] = 300
	var id := str(port["id"])
	var at := Vector2(port.get("water", port["map"]))
	var attackers := {"id": "fleet-a", "name": "Attackers", "port_id": "", "anchor": at, "lane": [], "ships": [_frigate(), _frigate(), _frigate()]}
	world.fleets.append(attackers)
	var spain: Array = FleetAI.nation_fleets(world.nations["spain"])
	spain.clear()
	var unarmed := {"id": "spain-u", "owner": "spain", "role": 2, "name": "U", "port_id": id, "lane": [], "ships": [_frigate()]}
	unarmed["ships"][0]["guns"] = 0
	var small := {"id": "spain-s", "owner": "spain", "role": 3, "name": "S", "port_id": id, "lane": [], "ships": [_frigate()]}
	small["ships"][0]["guns"] = 6
	var strong := {"id": "spain-g", "owner": "spain", "role": 3, "name": "G", "port_id": id, "lane": [], "ships": [_frigate()]}
	var away := {"id": "spain-a", "owner": "spain", "role": 3, "name": "A", "port_id": "", "anchor": at, "lane": [], "ships": [_frigate(), _frigate()]}
	spain.append_array([unarmed, small, strong, away])
	if FleetAI.best_defender(world, port, "spain") != strong:
		failed.append("best defender")

	# The computer's fleet comes out: no fort on the field, a fleet battle, the port safe.
	var entry := {"owner": "player", "fleet": attackers, "port": port}
	world.pending_battles.append(entry)
	var battle := world.begin_battle(entry)
	if battle.port_battle or not bool(entry.get("defended", false)) or entry.has("port") or entry["target"] != strong:
		failed.append("not a fleet battle")
	for unit in battle.units:
		if bool(unit["fort"]):
			failed.append("fort on the field")
	battle.run()
	world.finish_battle(entry, battle)
	if str(port["owner"]) != "spain":
		failed.append("port lost in the fleet battle")

	# No armed fleet: the fort fights alone.
	spain.erase(small)
	spain.erase(strong)
	var alone := {"owner": "spain", "fleet": away, "port": world.ports[0].duplicate(true)}
	var bare: Dictionary = {}
	for candidate in world.ports:
		if str(candidate.get("owner", "")) == "france":
			bare = candidate
			break
	FleetAI.nation_fleets(world.nations["france"]).clear()
	alone["port"] = bare
	var fort_battle := world.begin_battle(alone)
	if not fort_battle.port_battle or alone.has("target"):
		failed.append("fort battle changed")

	# The human: the board steps through the fleets and the fort, the field following.
	world.battle_screens = true
	var mine: Dictionary = world.ports[0]
	mine["owner"] = "player"
	mine["fort_level"] = 2
	mine["fort_cannons"] = 4
	mine["fort_garrison"] = 100
	var home := {"id": "fleet-h", "name": "Home", "port_id": str(mine["id"]), "lane": [], "ships": [_frigate(), _frigate()]}
	world.fleets.append(home)
	var raid := {"id": "spain-r", "owner": "spain", "role": 3, "name": "R", "port_id": "", "anchor": mine.get("water", mine["map"]), "lane": [], "ships": [_frigate()]}
	spain.append(raid)
	var attack := {"owner": "spain", "fleet": raid, "port": mine}
	world.pending_battles.append(attack)
	var defended := world.begin_battle(attack)
	if not defended.port_battle:
		failed.append("human not asked")
	var view: Control = preload("res://src/view/battle/sea_battle.gd").new()
	root.add_child(view)
	await process_frame
	view.open(world, defended, attack)
	if view.guards.size() != 2 or view.guards[view.guard_index] != {}:
		failed.append("choices %d" % view.guards.size())
	var clock := defended.clock
	view._process(1.0)
	if defended.clock != clock:
		failed.append("clock ran during the choice")
	view.step_guard(1)
	if defended.port_battle or defended.side_units(1).size() != 2:
		failed.append("fleet not placed")
	view.step_guard(1)
	if not defended.port_battle or not bool(defended.side_units(1)[0]["fort"]):
		failed.append("fort not back")
	# 1.3 0x4ead0: the fort is always in hand, so a click on a foe is its order, answered with its
	# own line (0x53a14), or the one of missing shot (0x53a38). A click on the fort shows its board.
	var fort := defended.units.find(defended.side_units(1)[0])
	var foe := 1 - fort
	var heard := []
	view.speak.connect(func(event: String, owner: String, mood: int) -> void: heard.append([event, owner, mood]))
	mine["fort_damage"] = 30
	for shot in [300, 0]:
		mine["fort_shot"] = shot
		defended.units[fort]["order"] = {}
		view._quick({"unit": foe, "shift": false, "at": Vector2.ZERO})
		if str(defended.units[fort]["order"].get("kind", "")) != ("attack" if shot > 0 else ""):
			failed.append("the fort's order with %d shot: %s" % [shot, defended.units[fort]["order"]])
	if heard != [["fort_att", "player", 30], ["nomuni", "player", 30]]:
		failed.append("the fort said %s" % str(heard))
	view._quick({"unit": fort, "shift": false, "at": Vector2.ZERO})
	if view.info_unit != fort or not view.selected.is_empty():
		failed.append("a click on the fort: board %d, in hand %s" % [view.info_unit, view.selected])
	view.info_unit = -1
	mine["fort_damage"] = 0
	view.step_guard(1)
	view.take_guard()
	if not view.guards.is_empty() or attack.has("port") or attack["target"] != home:
		failed.append("choice not taken")
	view._process(1.0)
	if defended.clock == clock:
		failed.append("clock stands after the choice")
	print("PORT DEFENCE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _frigate() -> Dictionary:
	return {"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}

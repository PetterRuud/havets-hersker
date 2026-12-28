extends SceneTree

## A hot-seat human who is not in the chair: a battle they win opens the prize for them (1.3
## 0xaeaa0 reads the winner's human byte), and news of their burned sites waits for their round
## (FUN_00085e40 keeps news per nation).

func _initialize() -> void:
	var failed: Array[String] = []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5, "seats": [0, 2], "names": {2: "Bjarne"}, "level": 1})
	var parked := Balance.NATION_IDS[2]
	if not Seats.parked(world, parked):
		failed.append("no parked human")

	# The player attacks the parked human's fleet and loses: the prize is the parked human's.
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"]))
	var ours := {"id": "fleet-ours", "name": "A", "port_id": "", "lane": [], "anchor": at, "ships": [_frigate(), _frigate()]}
	var theirs := {"id": "fleet-theirs", "name": "B", "port_id": "", "lane": [], "anchor": at, "ships": [_frigate()], "owner": parked}
	world.fleets.append(ours)
	(world.nations[parked]["fleets"] as Array).append(theirs)
	var battle := BattleSim.setup(world, ours, "player", theirs, parked)
	for unit: Dictionary in battle.units:
		if int(unit["side"]) == 0:
			unit["state"] = BattleSim.STRUCK
	battle.result = BattleSim.DEFENDER_WON
	BattleOutcome.apply(world, battle)
	if world.prize_fleet_id != BattleOutcome.PRIZE_ID or BattleOutcome.prize_holder(world) != parked:
		failed.append("the parked winner has no prize: %s, holder %s" % [world.prize_fleet_id, BattleOutcome.prize_holder(world)])
	if not world.fleet_by_id(BattleOutcome.PRIZE_ID).is_empty():
		failed.append("the prize lies with the human in the chair")
	# The game lends the chair for the transfer: the prize and the winner's fleet come with it.
	var back := world.seat
	Seats.sit(world, world.seats.find(2), true)
	var prize := world.fleet_by_id(BattleOutcome.PRIZE_ID)
	if prize.is_empty() or (prize["ships"] as Array).size() != 2 or world.fleet_by_id("fleet-theirs").is_empty():
		failed.append("the lent chair has no prize: %s" % str(world.fleets.map(func(f: Dictionary) -> String: return str(f["id"]))))
	# The new human in the chair takes one ship; the other goes back to the beaten fleet, which
	# is the parked one's now.
	(world.fleet_by_id("fleet-theirs")["ships"] as Array).append((prize["ships"] as Array).pop_front())
	BattleOutcome.close_prize(world)
	Seats.sit(world, back, true)
	if world.prize_fleet_id != "" or (ours["ships"] as Array).size() != 1 or (theirs["ships"] as Array).size() != 2:
		failed.append("after the transfer: ours %d, theirs %d" % [(ours["ships"] as Array).size(), (theirs["ships"] as Array).size()])
	if Balance.player_nation != 0 or world.fleet_by_id("fleet-ours").is_empty():
		failed.append("the chair did not come back")

	# Unseen, the parked human's prize fills their fleet at once.
	var third := {"id": "fleet-third", "name": "C", "port_id": "", "lane": [], "anchor": at, "ships": [_frigate()]}
	world.fleets.append(third)
	var again := BattleSim.setup(world, third, "player", theirs, parked)
	for unit: Dictionary in again.units:
		if int(unit["side"]) == 0:
			unit["state"] = BattleSim.STRUCK
	again.result = BattleSim.DEFENDER_WON
	BattleOutcome.apply(world, again)
	BattleOutcome.close_prize(world, true)
	if world.prize_fleet_id != "" or (theirs["ships"] as Array).size() != 3 or BattleOutcome.prize_holder(world) != "":
		failed.append("unseen prize: theirs %d" % (theirs["ships"] as Array).size())
	for fleet: Dictionary in world.nations[parked]["fleets"]:
		if str(fleet["id"]) == BattleOutcome.PRIZE_ID:
			failed.append("the prize fleet stayed")

	# Burned sites: the news waits for the parked human and comes at their round.
	var port: Dictionary = {}
	for candidate: Dictionary in world.ports:
		if not (candidate.get("plots", []) as Array).is_empty():
			port = candidate
			break
	var plots: Array = port["plots"]
	var owners: Array = port.get("plot_owners", [])
	while owners.size() < plots.size():
		owners.append("")
	port["plot_owners"] = owners
	plots[0] = "grain" if str(plots[0]) == "" else plots[0]
	owners[0] = parked
	world.reports.clear()
	ProductionAI._burn_port(world, port, "france", parked)
	if not world.reports.is_empty() or (world.held_news.get("2", []) as Array).size() != 1:
		failed.append("burn news: reports %d, held %s" % [world.reports.size(), str(world.held_news)])
	Seats.sit(world, world.seats.find(2), true)
	if not world.reports.is_empty():
		failed.append("the news came with a lent chair")
	Seats.sit(world, world.seats.find(0), true)
	Seats.sit(world, world.seats.find(2))
	var heard := world.reports.filter(func(report: Dictionary) -> bool: return str(report.get("film", "")) == "escra05")
	if heard.size() != 1 or world.held_news.has("2"):
		failed.append("the news did not come at the round: %s" % str(world.reports))
	print("HOT SEAT PRIZE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _frigate() -> Dictionary:
	return {"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}

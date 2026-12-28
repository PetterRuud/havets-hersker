extends SceneTree

# FUN_00029450, the battle outcome.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 11
	var failed := []

	# Fleet against fleet between two computer nations: the beaten fleet's ships that did
	# not sink join the winner's fleet (FUN_00117430).
	var spain: Dictionary = world.nations["spain"]
	var france: Dictionary = world.nations["france"]
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"]))
	var strong := {"id": "spain-90", "owner": "spain", "role": 3, "port_id": "", "pos": at, "anchor": at, "ships": []}
	for n in 3:
		strong["ships"].append(_frigate())
	var weak := {"id": "france-90", "owner": "france", "role": 2, "port_id": "", "pos": at, "anchor": at, "ships": [_frigate(), _frigate()]}
	# Thin crews near the least crew strike their flags before the hulls give out. Frigates
	# stay and fight; small ships on a side this far behind would guard or flee.
	var thin := int(world.ships["frigate"]["crew_min"]) + 1
	for ship in weak["ships"]:
		ship["crew"] = thin
		ship["morale"] = 70
	FleetAI.nation_fleets(spain).append(strong)
	FleetAI.nation_fleets(france).append(weak)
	var spain_fleets := FleetAI.nation_fleets(spain).size()
	var fight := BattleSim.fight(world, strong, "spain", weak, "france")
	if fight.result != BattleSim.ATTACKER_WON:
		failed.append("result %d" % fight.result)
	var afloat := 0
	for unit in fight.side_units(1):
		var leak_max := int(world.ships["frigate"]["leak_max"])
		if int(unit["ship"].get("leaks", 0)) < leak_max:
			afloat += 1
	if afloat == 0:
		failed.append("no beaten ship stayed afloat")
	# The winner keeps the ships that did not go down at their limits.
	var winners := 0
	for unit in fight.side_units(0):
		if int(unit["ship"].get("leaks", 0)) < int(world.ships["frigate"]["leak_max"]) and int(unit["ship"].get("damage", 0)) < 100:
			winners += 1
	BattleOutcome.apply(world, fight)
	if FleetAI.nation_fleets(france).has(weak):
		failed.append("the beaten fleet is still listed with %d ships" % (weak["ships"] as Array).size())
	if afloat > 0:
		if FleetAI.nation_fleets(spain).size() != spain_fleets or (strong["ships"] as Array).size() != winners + afloat:
			failed.append("prize not merged: %d ships" % (strong["ships"] as Array).size())
		if int(world.war_record["spain"]["taken"]["france"][0]) != afloat:
			failed.append("taken record %s" % world.war_record)
	# 0x29b91..0x29dd9: every ship of the beaten side is booked once, sunk or taken, and none
	# keeps the booking's mark afterwards.
	var spain_record: Dictionary = world.war_record.get("spain", {})
	var bookings := 0
	for kind in ["sunk", "taken"]:
		bookings += int((spain_record.get(kind, {}) as Dictionary).get("france", [0, 0])[0])
	if bookings != 2:
		failed.append("the beaten side booked %d times for 2 ships" % bookings)
	for ship in strong["ships"]:
		if ship.has(BattleOutcome.BOOKED):
			failed.append("a ship kept its booking mark")
	for ship in strong["ships"]:
		if int(ship.get("morale", 0)) > 80:
			failed.append("morale %d" % ship["morale"])

	# A port battle won by the attacker: the port changes hands, places ordered drop to the
	# built ones, the population falls to two thirds.
	var port: Dictionary = {}
	for candidate in world.ports:
		if str(candidate.get("owner", "")) != "spain":
			port = candidate
			break
	port["fort_level"] = 2
	port["fort_ordered"] = 4
	port["fort_cannons"] = 1
	port["fort_shot"] = 20
	port["fort_garrison"] = 30
	port["fort_damage"] = 0
	port["fort_morale"] = 0
	port["population"] = 9000
	var siege_fleet := {"id": "spain-91", "owner": "spain", "role": 3, "port_id": "", "ships": [_frigate(), _frigate()]}
	FleetAI.nation_fleets(spain).append(siege_fleet)
	var siege := BattleSim.fight(world, siege_fleet, "spain", {}, str(port.get("owner", "neutral")), port)
	if siege.result != BattleSim.ATTACKER_WON:
		failed.append("siege %d" % siege.result)
	var population := int(port["population"])
	BattleOutcome.apply(world, siege)
	if str(port["owner"]) != "spain" or int(port["fort_ordered"]) != 2:
		failed.append("port %s ordered %d" % [port["owner"], port["fort_ordered"]])
	if int(port["population"]) != clampi(population * 2 / 3, 100, 50000):
		failed.append("population %d from %d" % [port["population"], population])

	if BattleSim.fort_stands({"fort_level": 3, "fort_damage": 99}) or not BattleSim.fort_stands({"fort_level": 3, "fort_damage": 98}):
		failed.append("fort stands")
	# A fort beaten to damage 99 is ruined.
	var ruin := {"fort_level": 3, "fort_damage": 99, "fort_ordered": 3, "fort_cannons": 5, "fort_shot": 90, "fort_garrison": 200, "fort_repairing": true, "population": 5000, "owner": "france"}
	var held := BattleSim.new()
	held.world = world
	held.port = ruin
	held.port_battle = true
	held.attacker = "spain"
	held.defender = "france"
	held.result = BattleSim.DEFENDER_WON
	BattleOutcome.apply(world, held)
	if int(ruin["fort_cannons"]) != 0 or int(ruin["fort_garrison"]) != 0 or int(ruin["fort_ordered"]) != 0 or bool(ruin["fort_repairing"]) or str(ruin["owner"]) != "france":
		failed.append("ruin %s" % ruin)

	# FUN_00117430 with too many ships: the most damaged go first, from both fleets, until
	# 10 fit; what still does not fit goes back to the loser.
	var big := {"ships": []}
	var catch: Array = []
	for n in 8:
		big["ships"].append(_frigate())
		catch.append(_brig())
	big["ships"][0]["damage"] = 99
	catch[0]["damage"] = 95
	catch[1]["damage"] = 70
	BattleOutcome._computer_prize(world, "spain", big, catch)
	if (big["ships"] as Array).size() != 10:
		failed.append("merged %d" % (big["ships"] as Array).size())
	for ship in big["ships"]:
		if int(ship.get("damage", 0)) >= 90:
			failed.append("damaged ship kept")
	# FUN_00116c30 with BL = 1: after the merge the crew is shared out, so a taken ship with no
	# crew of its own gets some.
	var crewless := _brig()
	crewless["crew"] = 0
	var small := {"ships": [_frigate()]}
	BattleOutcome._computer_prize(world, "spain", small, [crewless])
	if (small["ships"] as Array).size() != 2 or int(small["ships"][1].get("crew", 0)) <= 0:
		failed.append("the prize was not shared out: %s" % str((small["ships"] as Array).map(func(x): return x.get("crew", 0))))

	# The player beats a French fleet: the beaten ships wait under "Prise" beside the
	# winner's fleet. What is left there goes back with its booking taken back.
	var ours := {"id": "fleet-50", "name": "Ours", "port_id": "", "anchor": at, "lane": [], "ships": [_frigate(), _frigate(), _frigate()]}
	world.fleets.append(ours)
	var french := {"id": "france-92", "owner": "france", "role": 2, "port_id": "", "anchor": at, "ships": [_frigate(), _frigate()]}
	for ship in french["ships"]:
		ship["crew"] = thin
		ship["morale"] = 70
	FleetAI.nation_fleets(france).append(french)
	var duel := BattleSim.fight(world, ours, "player", french, "france")
	BattleOutcome.apply(world, duel)
	var prize := world.fleet_by_id(world.prize_fleet_id)
	if duel.result != BattleSim.ATTACKER_WON or prize.is_empty():
		failed.append("player duel %d" % duel.result)
	else:
		var caught := (prize["ships"] as Array).size()
		if str(prize["name"]) != "Prize" or caught == 0 or not (french["ships"] as Array).is_empty():
			failed.append("prize %s" % prize["name"])
		var booked := int(world.war_record["player"]["taken"]["france"][0])
		# One ship taken at sea, the rest left behind.
		# A frigate of ours may sink in the duel, so count from what came through it.
		var kept := (ours["ships"] as Array).size()
		var move := Commands.MoveShip.new(world.prize_fleet_id, 0, "fleet-50")
		var err := str(move.apply(world))
		if err != "" or (ours["ships"] as Array).size() != kept + 1:
			failed.append("take: %s" % err)
		var left := caught - 1
		BattleOutcome.close_prize(world)
		if world.prize_fleet_id != "" or not world.fleet_by_id("prize").is_empty():
			failed.append("prize not closed")
		if (french["ships"] as Array).size() != left:
			failed.append("given back %d" % (french["ships"] as Array).size())
		if int(world.war_record["player"]["taken"]["france"][0]) != booked - left:
			failed.append("booking not undone")
		if left > 0 and not FleetAI.nation_fleets(france).has(french):
			failed.append("french fleet dropped")

	# Taking every ship leaves the Prise empty but open, and the beaten fleet is dropped.
	var last := {"id": "france-93", "owner": "france", "role": 2, "port_id": "", "anchor": at, "ships": []}
	FleetAI.nation_fleets(france).append(last)
	BattleOutcome._open_prize(world, "player", ours, "france", last, [_brig()])
	if str(Commands.MoveShip.new("prize", 0, "fleet-50").apply(world)) != "" or world.fleet_by_id("prize").is_empty():
		failed.append("emptied prize gone")
	BattleOutcome.close_prize(world)
	if FleetAI.nation_fleets(france).has(last) or not world.fleet_by_id("prize").is_empty():
		failed.append("empty beaten fleet stays")

	# FUN_0012b6e0: taking a port brings its two products' stock, but not from a trade
	# partner or the town, nor a port with no fort; the pirates carry it off.
	var target: Dictionary = {}
	for candidate in world.ports:
		if str(candidate.get("owner", "")) == "france" and (candidate.get("produces", []) as Array).size() >= 2:
			target = candidate
			break
	var goods: Array = (target["produces"] as Array).slice(0, 2)
	world.set_stock(target, "france", goods[0], 30)
	world.set_stock(target, "france", goods[1], 12)
	target["fort_level"] = 4
	var raid := BattleSim.setup(world, {"ships": [_frigate()]}, "spain", {}, "france", target)
	var booty_before := int((world.war_record.get("spain", {}) as Dictionary).get("booty", [0, 0])[0])
	var lost_before := int((world.war_record.get("france", {}) as Dictionary).get("plundered", [0, 0])[0])
	var loads := BattleOutcome._plunder(world, raid)
	if loads != 42 or int(world.war_record["spain"]["booty"][0]) != booty_before + 42 or int(world.war_record["france"]["plundered"][0]) != lost_before + 42:
		failed.append("plunder %d, was %d / %d, now %s" % [loads, booty_before, lost_before, world.war_record["spain"]["booty"]])
	if world.stock(target, "france", goods[0]) != 0 or world.stock(target, "spain", goods[0]) != 30:
		failed.append("the stock did not fall to the attacker")
	world.set_stock(target, "france", goods[0], 30)
	world.set_stock(target, "france", goods[1], 12)
	Diplomacy.sign_treaty(world, "spain", "france", "trade")
	if BattleOutcome._plunder(world, raid) != 0:
		failed.append("trade partner plundered")
	var pirates := BattleSim.setup(world, {"ships": [_frigate()]}, Planner.PIRATES, {}, "france", target)
	if BattleOutcome._plunder(world, pirates) != 42 or world.stock(target, "france", goods[0]) != 0 or world.stock(target, Planner.PIRATES, goods[0]) != 0:
		failed.append("pirates' plunder")
	# 1.3 0x96960..0x96978: a hired captain's master is credited the full value as pirate booty,
	# with no news; a computer master's account is never paid out, so nothing reaches the player.
	var value := 0
	for good in goods:
		value += 20 * Balance.goods_price(int(world.goods[good]["base_price"]), world.price_word)
	var hired: Dictionary = pirates.attacker_fleet
	for master in ["player", "spain"]:
		hired["master"] = master
		world.set_stock(target, "france", goods[0], 20)
		world.set_stock(target, "france", goods[1], 20)
		var booty_was := int((world.books["earn"] as Dictionary).get("pirate booty", 0))
		var reports_were := world.reports.size()
		BattleOutcome._plunder(world, pirates)
		var gained := int((world.books["earn"] as Dictionary).get("pirate booty", 0)) - booty_was
		if gained != (value if master == "player" else 0) or world.reports.size() != reports_were:
			failed.append("a %s master's plunder share %d (value %d)" % [master, gained, value])
	hired.erase("master")
	target["fort_level"] = 0
	world.set_stock(target, "france", goods[0], 30)
	if BattleOutcome._plunder(world, pirates) != 0:
		failed.append("no fort plundered")

	# 1.3 0xacf40: with no prize the list at sea still has "ny flåte" for a free record, founded at
	# the fleet's point (0x9b660); a fleet at another point is not on it (0x9b600).
	(ours["ships"] as Array).append(_frigate())
	var fleets_were := world.fleets.size()
	var sea_move := Commands.MoveShip.new("fleet-50", 0, "")
	if str(sea_move.apply(world)) != "" or world.fleets.size() != fleets_were + 1:
		failed.append("no new fleet at sea without a prize")
	else:
		var split := world.fleet_by_id(sea_move.to_fleet)
		if not world.same_place(split, ours) or str(split.get("port_id", "")) != "":
			failed.append("the new fleet is not at the fleet's point")
		split["anchor"] = Vector2(at) + Vector2(40, 0)
		if str(Commands.MoveShip.new("fleet-50", 0, sea_move.to_fleet).apply(world)) == "":
			failed.append("a ship moved to a fleet at another point")
		world.fleets.erase(split)
	# The prize lies at the winner's place, at a port's gate too, so a ship moves between them.
	var gate_winner := {"id": "fleet-52", "name": "Gate", "port_id": str(world.ports[0]["id"]), "at_gate": true, "lane": [], "ships": [_frigate()]}
	world.fleets.append(gate_winner)
	BattleOutcome._open_prize(world, "player", gate_winner, "france", {"id": "france-93", "owner": "france", "ships": []}, [_frigate()])
	var gate_prize := world.fleet_by_id(world.prize_fleet_id)
	if gate_prize.is_empty() or not world.same_place(gate_prize, gate_winner):
		failed.append("the prize at a gate is not at the winner's place")
	elif str(Commands.MoveShip.new(world.prize_fleet_id, 0, "fleet-52").apply(world)) != "":
		failed.append("a prize ship at a gate did not move to the winner")
	world.fleets.erase(gate_prize)
	world.fleets.erase(gate_winner)
	world.prize_fleet_id = ""

	# A wreck ends a fight as 0x0b once its sinking film is over (BattleSim._sinking). The outcome
	# (FUN_00029450) and the report (FUN_00024d60) read the ship, not the state: the winner's wreck
	# stays in its fleet as damaged, and only a ship at its leak limit leaves, sunk.
	var victors := {"id": "fleet-51", "name": "Victors", "port_id": "", "anchor": at, "lane": [], "ships": [_frigate(), _frigate(), _frigate()]}
	world.fleets.append(victors)
	var beaten := {"id": "france-94", "owner": "france", "role": 2, "port_id": "", "anchor": at, "ships": [_frigate()]}
	FleetAI.nation_fleets(france).append(beaten)
	var won := BattleSim.setup(world, victors, "player", beaten, "france")
	won.shown = false
	var hulk: Dictionary = won.side_units(0)[0]
	var drowned: Dictionary = won.side_units(0)[1]
	hulk["ship"]["damage"] = 100
	drowned["ship"]["leaks"] = int(world.ships["frigate"]["leak_max"])
	for unit in [hulk, drowned]:
		unit["state"] = BattleSim.SINKING
		unit["sink_clock"] = won.clock
	won.result = BattleSim.ATTACKER_WON
	var sinking_report := world.battle_result({"owner": "player"}, won)
	for step in BattleSim.SINK_TIME / BattleSim.CLOCK_STEP:
		won.clock += BattleSim.CLOCK_STEP
		won._sinking(hulk)
		won._sinking(drowned)
	if int(hulk["state"]) != BattleSim.SUNK or int(drowned["state"]) != BattleSim.SUNK:
		failed.append("unseen, the wreck and the sunk ship are %d and %d" % [int(hulk["state"]), int(drowned["state"])])
	var sunk_report := world.battle_result({"owner": "player"}, won)
	for report in [sinking_report, sunk_report]:
		if report.count(": damaged") != 1 or report.count(": sunk") != 1:
			failed.append("the report reads %s" % report.replace("\n", " / "))
	BattleOutcome.apply(world, won)
	var kept_hulk := (victors["ships"] as Array).any(func(ship): return is_same(ship, hulk["ship"]))
	var kept_drowned := (victors["ships"] as Array).any(func(ship): return is_same(ship, drowned["ship"]))
	if not kept_hulk or kept_drowned or int(hulk["ship"].get("damage", 0)) != 100:
		failed.append("after the fight the wreck is %s and the sunk ship %s" % ["kept" if kept_hulk else "gone", "kept" if kept_drowned else "gone"])
	BattleOutcome.close_prize(world)

	# 1.3 0xdbcd0: a computer winner's prize. A wreck at 99 leaves even when all fit; men and goods
	# of both fleets are pooled first, so a dropped ship's are not lost; what does not fit is lost.
	var hull := func(damage: int, leaks: int, crew: int) -> Dictionary:
		return {"type": "brig", "damage": damage, "leaks": leaks, "crew": crew, "provisions": 10, "shot": 0, "guns": 0, "gun_type": 1, "sail": 0, "cargo": {}}
	var victor := {"id": "t-win", "ships": [hull.call(0, 0, 20), hull.call(99, 0, 15)]}
	(victor["ships"][1] as Dictionary)["cargo"] = {"cloth": 1}
	var prizes := [hull.call(10, 0, 5)]
	BattleOutcome._computer_prize(world, "spain", victor, prizes)
	var men := 0
	var cloth := 0
	for ship in victor["ships"]:
		men += int(ship["crew"])
		cloth += int((ship["cargo"] as Dictionary).get("cloth", 0))
		if int(ship["damage"]) >= 99:
			failed.append("wreck kept")
	if (victor["ships"] as Array).size() != 2 or not prizes.is_empty():
		failed.append("small prize: %d ships, %d left" % [(victor["ships"] as Array).size(), prizes.size()])
	if men != 40 or cloth != 1:
		failed.append("pool lost: %d men, %d cloth" % [men, cloth])
	# Over ten: leaking ships go from the second pass on, and what is left over is not given back.
	victor = {"id": "t-win2", "ships": []}
	for i in 8:
		(victor["ships"] as Array).append(hull.call(0, 0, 10))
	prizes = []
	for i in 4:
		prizes.append(hull.call(0, 3 if i == 0 else 0, 0))
	BattleOutcome._computer_prize(world, "spain", victor, prizes)
	if (victor["ships"] as Array).size() != 10 or not prizes.is_empty():
		failed.append("full prize: %d ships, %d left" % [(victor["ships"] as Array).size(), prizes.size()])
	for ship in victor["ships"]:
		if int(ship["leaks"]) >= 3:
			failed.append("leaking prize kept")
	print("BATTLE OUTCOME " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _frigate() -> Dictionary:
	return {"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}}


func _brig() -> Dictionary:
	return {"type": "brig", "crew": 60, "guns": 6, "gun_type": 1, "shot": 100, "morale": 0, "provisions": 600, "leaks": 0, "damage": 0, "cargo": {"cloth": 4}}

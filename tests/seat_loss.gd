extends SceneTree

# Hot seat (issue #20): a human who loses in the chair while another plays on is out of the game, as
# 1.3's loss test removes a human like a computer (0x8ef00: the box 0x7abe0, then 0x951f0). One loss
# box, the nation gone, and no second box at the next round end.
func _initialize() -> void:
	var failed := []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 7, "level": 2, "seats": [0, 1]})
	var loser := Balance.NATION_IDS[world.human_nation]
	world.fleets.clear()
	for port in world.ports:
		if str(port.get("owner", "")) == "player":
			port["owner"] = "neutral"
	world.reports.clear()
	world.held_news[str(world.seats[1])] = [{"title": "for the next", "body": "held", "mood": "", "film": ""}]
	var loser_number := world.human_nation
	# A computer that has lost in the same round end is tested and goes too (1.3 0x8f20b..0x8f21a
	# tests nations 0..3 all; issue #43).
	var fallen := ""
	for id in world.nations.keys():
		if not Seats.parked(world, str(id)) and str(id) != Planner.PIRATES and Balance.NATION_IDS.find(str(id)) < 4:
			fallen = str(id)
			break
	for port in world.ports:
		if str(port.get("owner", "")) == fallen:
			port["owner"] = "neutral"
	FleetAI.nation_fleets(world.nations[fallen]).clear()
	var beaten_before := world.nations_beaten
	world._round_end()
	if world.nations.has(fallen) or world.nations_beaten != beaten_before + 2:
		failed.append("the computer %s that lost with the seated human was not tested: beaten %d to %d" % [fallen, beaten_before, world.nations_beaten])
	var boxes := world.reports.filter(func(report: Dictionary) -> bool: return report.has("lost"))
	if boxes.size() != 1:
		failed.append("loss boxes %d" % boxes.size())
	if world.nations.has(loser):
		failed.append("the loser's nation is still in the game")
	if Balance.NATION_IDS[world.human_nation] == loser or world.seats.size() != 1:
		failed.append("the chair did not pass on: seats %s" % str(world.seats))
	# The next human's round starts as the cursor reaches them, once, not also as they sit down.
	if not world.seat_arriving or not world.held_news.has(str(world.human_nation)):
		failed.append("the next human's round started at the loss: arriving %s, held %s" % [world.seat_arriving, str(world.held_news)])
	world.reports.clear()
	world._open_rounds(loser_number)
	var told := world.reports.filter(func(report: Dictionary) -> bool: return str(report.get("title", "")) == "for the next")
	if world.rounds_open or world.seat_arriving or told.size() != 1:
		failed.append("the next human's round at the cursor: open %s, arriving %s, told %d" % [world.rounds_open, world.seat_arriving, told.size()])
	var beaten := world.nations_beaten
	world.reports.clear()
	world._round_end()
	if world.nations_beaten != beaten or world.reports.any(func(report: Dictionary) -> bool: return str(report.get("film", "")) == "extro1"):
		failed.append("the loser was counted again: beaten %d to %d" % [beaten, world.nations_beaten])
	# The wins after a loss in the chair (1.3 0x8f234..0x8f252): only the computers are tested, so a
	# computer at its goal wins, and the human who took the chair does not, though at the goal too.
	world = _lost_chair(charts)
	world.goal = Balance.GOAL_PORTS
	world.goal_ports = 3
	var computer := ""
	for id in world.nations.keys():
		if not Seats.parked(world, str(id)) and Balance.NATION_IDS.find(str(id)) < 4:
			computer = str(id)
	var next_human := Balance.NATION_IDS[int(world.seats[1])]
	var given := {computer: 0, next_human: 0}
	for port in world.ports:
		for id: String in given.keys():
			if int(given[id]) < 3 and str(port.get("owner", "")) in ["neutral", ""]:
				port["owner"] = id
				given[id] = int(given[id]) + 1
				break
	world._round_end()
	if not world.game_over or world.winner != computer:
		failed.append("the computer at its goal did not win with the seated loss: over %s, winner '%s'" % [world.game_over, world.winner])
	# The next human's number is above the loser's, so the same pass tests them as "player": with
	# nothing left either, they lose, and with no seat left the game is over.
	world = _lost_chair(charts)
	var second := Balance.NATION_IDS[int(world.seats[1])]
	for port in world.ports:
		if str(port.get("owner", "")) == second:
			port["owner"] = "neutral"
	FleetAI.nation_fleets(world.nations[second]).clear()
	world._round_end()
	if not world.game_over or world.nations.has(Balance.NATION_IDS[0]):
		failed.append("the next human, out too, was not tested in the same pass: over %s, seats %s" % [world.game_over, str(world.seats)])
	print("SEAT LOSS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


## A two-seat game whose human in the chair (nation 0) has nothing left.
func _lost_chair(charts: Array) -> World:
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 7, "level": 2, "seats": [0, 1]})
	world.fleets.clear()
	for port in world.ports:
		if str(port.get("owner", "")) == "player":
			port["owner"] = "neutral"
	world.reports.clear()
	return world

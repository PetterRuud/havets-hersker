extends SceneTree

## Hot seat by the original's cursor (FUN_000aa910): the computers between two humans sail between
## them, the month turns where the cursor wraps, a parked human fights on the spot, and the new
## game board's arrows run the three kinds as on the real game.

var failed: Array = []


func _initialize() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5, "seats": [0, 2], "names": {2: "B"}})
	var first: Array = world.round_order()
	if first.size() != 1:
		failed.append("between the humans: %s" % str(first))
	var month := world.calendar_rounds
	for step in Balance.ROUND_STEPS:
		world.tick_step()
	if world.calendar_rounds != month:
		failed.append("the month turned at the first human")
	if not world.seat_due:
		failed.append("no seat change")
	world.reports.clear()
	world.take_seat()
	var second: Array = world.round_order()
	if second.size() != 2 or second[1] != Planner.PIRATES:
		failed.append("after the second human: %s" % str(second))
	for step in Balance.ROUND_STEPS:
		world.tick_step()
	if world.calendar_rounds != month + 1:
		failed.append("the month did not turn at the wrap")

	# A computer's battle with a parked human: that human has the chair, then gives it back.
	world.reports.clear()
	world.take_seat()
	var parked := Balance.NATION_IDS[int(world.seats[1])]
	var computer: String = first[0]
	var entry := {"owner": computer, "fleet": {}, "target": {}, "target_owner": parked}
	world.pending_battles.append(entry)
	var back := Seats.lend_for(world, entry)
	if back != 0 or str(entry["target_owner"]) != "player" or world.seat != 1:
		failed.append("no chair for the battle: %d %s" % [back, str(entry["target_owner"])])
	Seats.sit(world, back, true)
	if world.seat != 0 or str(entry["target_owner"]) != parked:
		failed.append("the chair did not come back")
	world.pending_battles.clear()

	# A fleet that has had the step does not get it again after the battle.
	var once := {"id": "once"}
	if not world.fleet_takes_step(once) or world.fleet_takes_step(once):
		failed.append("a fleet took the step twice")
	world.round_done.clear()

	# With the screens up a battle stops the round at its fleet, and it goes on from there.
	world.stop_for_battles = true
	world.reports.append({"title": "Battle", "battle": {}})
	world._open_rounds()
	if not world.rounds_open or world.round_left != Balance.SAILING_STEPS:
		failed.append("the round did not stop: %d" % world.round_left)
	var held := world.step_in_round
	world.tick_step()
	if world.step_in_round != held:
		failed.append("the clock ran under a battle")
	world.reports.clear()
	world.run_rounds()
	if world.rounds_open or not world.seat_due:
		failed.append("the round did not go on")
	world.stop_for_battles = false

	# Portugal played, England a computer: the human knows Lisbon, not England's Portsmouth.
	var portugal := World.new()
	portugal.new_game(charts[0], {"map": 0, "year": 1540, "level": 1, "seed": 5, "seats": [3], "human": 3})
	if portugal.discovered != ["lissabon"]:
		failed.append("Portugal starts knowing %s" % str(portugal.discovered))

	# Up: computer, out, human, computer. Down the other way.
	var menu = load("res://src/view/ui/start_menu.gd").new()
	menu.settings["seats"] = [0]
	menu.settings["human"] = 0
	var up := Vector2(menu.PLAYER_ARROWS + 4, float(menu.PLAYER_ARROW_Y[1]) + 3)
	var down := up + Vector2(0, 16)
	menu._board_click(up)
	if menu._plays(1) or 1 in menu._seats():
		failed.append("up from the computer goes out")
	menu._board_click(up)
	if not 1 in menu._seats():
		failed.append("up from out is a human: %s" % str(menu._seats()))
	menu._board_click(up)
	if 1 in menu._seats() or not menu._plays(1):
		failed.append("up from a human is the computer")
	menu._board_click(down)
	if not 1 in menu._seats():
		failed.append("down from the computer is a human")
	var first_row := Vector2(menu.PLAYER_ARROWS + 4, float(menu.PLAYER_ARROW_Y[0]) + 16)
	menu._board_click(first_row)
	menu._board_click(up + Vector2(0, 16))
	if not menu._seats().is_empty() and menu._seats() != [1]:
		failed.append("kinds %s" % str(menu._seats()))
	menu.free()
	print("SEAT ORDER " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

extends SceneTree

# After the visible battle: FUN_00038a40's box, chosen as FUN_0002bc40 does, and the
# AUSWERTUNG rows of FUN_00024d60.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 4
	var failed := []
	var Results := preload("res://src/view/battle/battle_results.gd")
	var ours := {"name": "Ours", "ships": [_frigate(), _frigate()]}
	var theirs := {"name": "Armada", "ships": [_frigate()]}
	var battle := BattleSim.setup(world, theirs, "spain", ours, "player")
	battle.result = BattleSim.DEFENDER_WON
	if Results.event_for(battle, {}) != 0:
		failed.append("won at sea %d" % Results.event_for(battle, {}))
	battle.result = BattleSim.ATTACKER_WON
	if Results.event_for(battle, {}) != 6:
		failed.append("lost at sea")
	battle.units[1]["state"] = BattleSim.ESCAPED
	if Results.event_for(battle, {}) != 10:
		failed.append("escaped")
	battle.result = BattleSim.TRUCE
	if Results.event_for(battle, {}) != 3:
		failed.append("truce")
	battle.result = BattleSim.DRAW
	if Results.event_for(battle, {}) != 2:
		failed.append("draw")
	var port: Dictionary = world.ports[1]
	var siege := BattleSim.setup(world, {"ships": [_frigate()]}, "player", {}, "spain", port)
	siege.result = BattleSim.ATTACKER_WON
	if Results.event_for(siege, {}) != 9 or Results.event_for(siege, {"no_fort": true}) != 5:
		failed.append("port taken")
	# 1.3 0x4c49f: a lost attack on a port is 6, or 10 when one of the human's ships got away.
	siege.result = BattleSim.DEFENDER_WON
	if Results.event_for(siege, {}) != 6:
		failed.append("port attack lost %d" % Results.event_for(siege, {}))
	var state_was: int = int(siege.units[0]["state"])
	siege.units[0]["state"] = BattleSim.ESCAPED
	if Results.event_for(siege, {}) != 10:
		failed.append("port attack lost with a ship away %d" % Results.event_for(siege, {}))
	siege.units[0]["state"] = state_was
	siege.result = BattleSim.ATTACKER_WON
	var defended := BattleSim.setup(world, {"ships": [_frigate()]}, "spain", {}, "player", port)
	defended.result = BattleSim.DEFENDER_WON
	if Results.event_for(defended, {}) != 1:
		failed.append("fort held")
	defended.result = BattleSim.ATTACKER_WON
	if Results.event_for(defended, {}) != 7:
		failed.append("fort lost")

	# A taken port with booty: its box follows the victory's, then the table.
	var taken: Control = Results.new()
	root.add_child(taken)
	siege.loot = 12
	taken.open(world, siege, {})
	taken._click(Vector2(5, 5))
	if taken.event != 8 or taken.phase != 0:
		failed.append("no booty box")
	taken._click(Vector2(5, 5))
	if taken.phase != 1:
		failed.append("booty box stays")
	siege.loot = 0
	taken.open(world, siege, {})
	taken._click(Vector2(5, 5))
	if taken.phase != 1:
		failed.append("empty booty box")

	# The rows: the frigate's GSHIPS pair is 3 (frame 6); a ship at damage 100 shows the
	# wreck (10), a sunk one the whirlpool (22); later tests override earlier ones.
	var view: Control = Results.new()
	root.add_child(view)
	view.open(world, battle, {})
	var unit: Dictionary = battle.units[0]
	unit["state"] = BattleSim.FIGHTING
	if view.ship_row(unit) != [6, "successful"]:
		failed.append("row %s" % [view.ship_row(unit)])
	unit["ship"]["morale"] = 99
	if view.ship_row(unit)[1] != "demoralised":
		failed.append("demoralised")
	unit["ship"]["damage"] = 100
	if view.ship_row(unit) != [10, "damaged"]:
		failed.append("damaged %s" % [view.ship_row(unit)])
	unit["ship"]["leaks"] = 99
	if view.ship_row(unit) != [22, "sunk"]:
		failed.append("sunk")
	# A click goes from the box to the table, a click on a row opens its board, and a click
	# elsewhere closes the screen.
	var shut := [false]
	view.closed.connect(func() -> void: shut[0] = true)
	view._click(Vector2(5, 5))
	if view.phase != 1:
		failed.append("box stays")
	# 0x2c166 and the real game: the winner has the left page, a draw the defender.
	var kept: int = view.battle.result
	view.battle.result = BattleSim.ATTACKER_WON
	if view.page(0) != 0 or view.page(1) != 1:
		failed.append("the winning attacker is not left")
	view.battle.result = BattleSim.DEFENDER_WON
	if view.page(1) != 0:
		failed.append("the winning defender is not left")
	view.battle.result = BattleSim.DRAW
	if view.page(1) != 0:
		failed.append("a draw has not the defender left")
	view.battle.result = kept
	# Seen on the real game: a wreck is [skadd], and only the leak limit makes [sunket].
	var hull: Dictionary = view.battle.units[0]
	var was := [hull["ship"].get("damage", 0), hull["ship"].get("leaks", 0), hull["state"]]
	hull["ship"]["damage"] = 100
	hull["ship"]["leaks"] = 0
	# It is 0x15 while its sinking film plays and 0x0b after (BattleSim._sinking); the row reads the
	# ship either way.
	for state in [BattleSim.SINKING, BattleSim.SUNK]:
		hull["state"] = state
		if str(view.ship_row(hull)[1]) != "damaged":
			failed.append("a wreck in state %d reads %s" % [state, str(view.ship_row(hull)[1])])
	hull["ship"]["damage"] = was[0]
	hull["ship"]["leaks"] = was[1]
	hull["state"] = was[2]
	# 0x24820: the enemy's row opens nothing, the viewer's own opens its board.
	view._click(view.cell(view.page(0), 0) + Vector2(10, 10))
	if view.board_unit != -1:
		failed.append("an enemy's board %d" % view.board_unit)
	var own: int = battle.units.find(battle.side_units(1)[0])
	view._click(view.cell(view.page(1), 0) + Vector2(10, 10))
	if view.board_unit != own:
		failed.append("board %d" % view.board_unit)
	# FUN_00024730 and the real game: inside the panel a click only closes the board.
	view._click(Vector2(320, 240))
	if shut[0] or view.board_unit != -1:
		failed.append("a click in the panel left or kept the board")
	view._click(Vector2(320, 470))
	if not shut[0] or view.visible:
		failed.append("not closed")
	print("BATTLE RESULTS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _frigate() -> Dictionary:
	return {"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}

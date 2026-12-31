extends SceneTree

# FUN_00032510, the visible battle: the engine stepped with the human's commands, and the
# screen that draws it and takes the clicks.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 3
	var failed := []
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"]))
	var ours := {"id": "fleet-9", "name": "Ours", "port_id": "", "lane": [], "anchor": at, "ships": [_frigate(), _frigate()]}
	var theirs := {"id": "spain-r", "owner": "spain", "name": "Armada", "role": 3, "port_id": "", "lane": [], "anchor": at, "ships": [_frigate()]}
	world.fleets.append(ours)
	(world.nations["spain"]["fleets"] as Array).append(theirs)
	var entry := {"owner": "spain", "fleet": theirs, "target": ours, "target_owner": "player"}
	world.pending_battles.append(entry)
	var battle := world.begin_battle(entry)
	# The kraken comes to about one battle in 55 (randi, not the world's seed); this test is about
	# the orders, so it fights without one. It made "attack order" fail now and then (2026-11-09).
	battle.kraken_battle = false
	if battle.result != -1 or battle.clock != 0:
		failed.append("begin fought already")
	# The start headings: an attacker faces 13, 9 or 5, a defender 17, 21 or 1.
	for unit in battle.units:
		if not int(unit["heading"]) in BattleSim.START_HEADINGS[int(unit["side"])]:
			failed.append("start heading %d" % unit["heading"])
	if BattleSim.heading_toward(Vector2(1, 0)) != 9 or BattleSim.heading_toward(Vector2(0, -1)) != 3 or BattleSim.heading_toward(Vector2(-1, 0)) != 21:
		failed.append("headings")

	var view: Control = preload("res://src/view/battle/sea_battle.gd").new()
	root.add_child(view)
	view.open(world, battle, entry)
	# The field on the picture, measured on the real Dublin field (notes/ghidra/battle.md, "The
	# field"): the corner x 1.6. Cell 259's ship had its frame's middle at (262, 240) at scroll
	# (23, 288), and a click goes back to the same point.
	var was_scroll: Vector2 = view.scroll
	view.scroll = Vector2(23, 288)
	var dublin: Vector2 = view._screen(BattleSim.cell_center(259))
	if dublin.distance_to(Vector2(261.8, 240)) > 0.01:
		failed.append("cell 259 on the screen at %s" % str(dublin))
	var probe := Vector2(321.5, 207.25)
	if view._field_at(view._screen(probe)).distance_to(probe) > 0.001:
		failed.append("a click does not go back to its field point")
	if battle.cell_at(view._field_at(dublin)) != 259:
		failed.append("a click on cell 259's ship is not cell 259")
	# The opening view (1.3 0x4bae2): the first ship's corner, unscaled, held in the field. The real
	# Dublin field opened at (43, 288) for a first ship on cell 278.
	var first_pos: Vector2 = battle.units[0]["pos"]
	battle.units[0]["pos"] = BattleSim.cell_center(278)
	view.open_on(0)
	if view.scroll != Vector2(43, 288):
		failed.append("opening view %s" % str(view.scroll))
	# The ship board's place (1.3 0x53a58): the unit's box in the field's own pixels as a screen
	# place, the board under it or, past the screen's foot, over it. The real Dublin board for the
	# corvette on cell 259 stood at (139, 42).
	var corvette := {"fort": false, "pos": BattleSim.cell_center(259)}
	if view.unit_box(corvette) != Rect2(139, 291, 79, 79):
		failed.append("cell 259's box %s" % str(view.unit_box(corvette)))
	if view.info_place(view.unit_box(corvette), Vector2(640, 480)) != Vector2(139, 42):
		failed.append("Dublin's ship board at %s" % str(view.info_place(view.unit_box(corvette), Vector2(640, 480))))
	if view.info_place(Rect2(20, 30, 79, 79), Vector2(640, 480)) != Vector2(20, 109):
		failed.append("a board near the top does not stand under its ship")
	if view.info_place(Rect2(600, 30, 79, 79), Vector2(640, 480)).x != 640 - 234:
		failed.append("a board past the right edge is not held in")
	battle.units[0]["pos"] = first_pos
	view.scroll = was_scroll
	var own := -1
	for index in battle.units.size():
		if view._is_own(index) and not bool(battle.units[index]["fort"]):
			own = index
			break
	# 0x124e64: the menu stands from the press, so a click on a foe shows the sword under the
	# pointer while the button is down, and the quick release attacks.
	var foe := -1
	for index in battle.units.size():
		if not view._is_own(index) and not battle.out_of_fight(battle.units[index]):
			foe = index
			break
	if foe < 0 or own < 0:
		failed.append("no own ship and foe for the click")
	else:
		var order_was: Dictionary = battle.units[own]["order"].duplicate(true)
		view.selected = [own]
		var press := InputEventMouseButton.new()
		press.button_index = MOUSE_BUTTON_LEFT
		press.pressed = true
		press.position = view._screen(battle.units[foe]["pos"])
		view._gui_input(press)
		var middle := -1
		if view._hover >= 0:
			middle = int(view._menu[view._hover]["icon"])
		if middle != view.ATTACK:
			failed.append("press on a foe shows %d under the pointer" % middle)
		var release := press.duplicate()
		release.pressed = false
		view._gui_input(release)
		if not view._menu.is_empty() or str(battle.units[own]["order"].get("kind", "")) != "attack":
			failed.append("click on a foe gave %s" % str(battle.units[own]["order"]))
		# 1.3 0x53863: the order lets the ship go.
		if not view.selected.is_empty():
			failed.append("the ship stayed in hand after its order")
		battle.units[own]["order"] = order_was
		view.selected = []
	# 0x336fc: a press off the ship board closes it, and opens no menu.
	view.info_unit = own
	view._update_info(1.0)
	var away := InputEventMouseButton.new()
	away.button_index = MOUSE_BUTTON_LEFT
	away.pressed = true
	away.position = view._info_panel.position + view._info_panel.size + Vector2(40, 40)
	view._gui_input(away)
	if view.info_unit != -1 or not view._menu.is_empty():
		failed.append("ship board kept open by a press beside it")
	var away_up := away.duplicate()
	away_up.pressed = false
	view._gui_input(away_up)
	# FUN_00044340: a broadside goes off at BANIM2L/R's places, half the guns at most, and each
	# place fires a ball. FUN_00044520: the smoke's places by hull and heading.
	var gunner: Dictionary = battle.units[0]
	gunner["heading"] = BattleSim.HEADING_UP
	var aim := Vector2(gunner["pos"]) + Vector2(100, 0)
	view._fire({"shooter": 0, "from": gunner["pos"], "to": aim, "clock": 0, "land": 60})
	var row := clampi(Balance.YARD_HULLS.find(str(gunner["ship"].get("type", ""))), 0, 4)
	var side: Array = view._places("right", row, BattleSim.HEADING_UP)
	var kinds := {"puff": 0, "ball": 0}
	var last_start := 0
	for effect in view._effects:
		kinds[effect["kind"]] = int(kinds.get(effect["kind"], 0)) + 1
		last_start = maxi(last_start, int(effect["start"]))
	if side.is_empty() or int(kinds["puff"]) != side.size() or int(kinds["ball"]) != side.size() or last_start != int(side[-1][2]):
		failed.append("broadside puffs %s of %d" % [kinds, side.size()])
	view._effects.clear()
	view._fire({"shooter": 0, "from": gunner["pos"], "to": Vector2(gunner["pos"]) - Vector2(100, 0), "clock": 0, "land": 60})
	if Vector2(view._effects[0]["place"]) + Vector2(view.SHIP) / 2.0 != Vector2(view._places("left", row, BattleSim.HEADING_UP)[0][0], view._places("left", row, BattleSim.HEADING_UP)[0][1]):
		failed.append("the left broadside uses the wrong table")
	view._effects.clear()
	# FUN_00044ed0: sea life starts only on open water, after its wait, and plays once.
	var clock_was := battle.clock
	var seen := 0
	for step in 4000:
		battle.clock = clock_was + step
		view._step_sea_life()
		for item in view._sea_life:
			if int(item["start"]) == battle.clock:
				seen += 1
				if int(battle.level["cells"][int(item["cell"])]) != BattleSim.SEA:
					failed.append("sea life on land")
	battle.clock = clock_was
	for item in view._sea_life:
		item["start"] = -1
	if seen < 10:
		failed.append("sea life seldom seen: %d" % seen)
	# 0x29185: the kraken's arm swims only in a kraken battle.
	for item in view._sea_life:
		if int(item["chunk"]) == 6:
			failed.append("the kraken's arm outside a kraken battle")
	if view._places("smoke", 4, 23).size() != 4 or view._places("left", 5, 9).size() != 3:
		failed.append("place tables")
	# A fort's guns stand partly left of and above its picture.
	if view._places("left", 5, 0) != [[34.0, -7.0, 0.0, 1.0], [42.0, -4.0, 1.0, 1.0], [49.0, -1.0, 2.0, 1.0]]:
		failed.append("a fort's guns outside its picture")
	if view.human_side != 1 or bool(battle.auto_sides[1]) or not bool(battle.auto_sides[0]):
		failed.append("human side")
	# A move order: the ship sails onto the cell and then holds.
	var mine: Array = view._own_units()
	var first: int = mine[0]
	var here := battle.cell_at(battle.units[first]["pos"])
	var goal := -1
	for cell in BattleSim.neighbours(here):
		for next in BattleSim.neighbours(cell):
			if next != here and battle.open_cell(next) and not battle._held_by_other(first, next):
				goal = next
	battle.command(first, {"kind": "move", "cells": [goal]})
	# Until the ship holds on its cell: the fight goes on meanwhile, and the orders below need it
	# still running (the battle commands refuse an ended fight).
	for step in 3000:
		battle.tick()
		if battle.cell_at(battle.units[first]["pos"]) == goal and str(battle.units[first]["order"].get("kind", "")) == "hold":
			break
	if battle.result != -1:
		failed.append("the fight ended during the move (result %d), the orders cannot be tried" % battle.result)
	if battle.cell_at(battle.units[first]["pos"]) != goal or str(battle.units[first]["order"].get("kind", "")) != "hold":
		failed.append("move: at %d not %d, %s" % [battle.cell_at(battle.units[first]["pos"]), goal, battle.units[first]["order"]])
	# Selecting by the quick click, then the speed arrows and the truce flag on the panel.
	view.selected.clear()
	view._quick({"unit": first, "shift": false, "at": Vector2.ZERO})
	if view.selected != [first]:
		failed.append("select %s" % [view.selected])
	view._panel_click(view._panel_shift() + view.PANEL + view.FASTER_AT + Vector2(2, 2))
	if view.speed != view.start_speed() + 1:
		failed.append("speed %d" % view.speed)
	view._panel_click(view._panel_shift() + view.PANEL + view.TRUCE_AT[0] + Vector2(2, 2))
	if not bool(battle.truce[1]):
		failed.append("truce flag")
	view._panel_click(view._panel_shift() + view.PANEL + view.TRUCE_AT[0] + Vector2(2, 2))
	# (Before the fight, while both ships of ours are in it.) 0x34d46..0x34ecd (1.3 0x533ed..0x533f8): an order to several ships is one line, its mood
	# their mean harm, not their morale.
	var speakers := []
	for index in battle.units.size():
		if view._is_own(index) and not bool(battle.units[index]["fort"]) and not battle.out_of_fight(battle.units[index]):
			speakers.append(index)
	if speakers.size() >= 2:
		var kept := []
		for index in speakers:
			kept.append((battle.units[index]["ship"] as Dictionary).duplicate())
		for pair in [[speakers[0], 10, 20, 0], [speakers[1], 50, 0, 3]]:
			var ship: Dictionary = battle.units[pair[0]]["ship"]
			ship["morale"] = pair[1]
			ship["damage"] = pair[2]
			ship["leaks"] = pair[3]
		var heard := []
		view.speak.connect(func(event: String, _owner: String, mood: int) -> void: heard.append([event, mood]))
		view.selected = [speakers[0], speakers[1]]
		view._order_selected({"kind": "hold"})
		if heard.size() != 1 or int(heard[0][1]) != 35:
			failed.append("order speech %s, not the mean harm 35" % str(heard))
		_check_orders(view, battle, speakers, heard, failed)
		for n in speakers.size():
			(battle.units[speakers[n]]["ship"] as Dictionary).merge(kept[n], true)
			battle.units[speakers[n]]["order"] = {"kind": "hold"}
		view.selected.clear()
	else:
		failed.append("two own ships for the speech")
	# Attack: every ship of ours on the enemy, then fight it out.
	var enemy := 0
	view.selected = mine.duplicate()
	view._act(view.ATTACK, {"unit": enemy, "at": Vector2.ZERO})
	for index in mine:
		if str(battle.units[index]["order"].get("kind", "")) != "attack":
			failed.append("attack order")
	var fired := false
	for step in 40000:
		battle.tick()
		for event in battle.events:
			if str(event["kind"]) == "fire" and int(event["shooter"]) in mine:
				fired = true
		view._take_events()
		if battle.result != -1:
			break
	if not fired:
		failed.append("ours never fired")
	if battle.result == -1:
		failed.append("no result")
	world.finish_battle(entry, battle)
	if world.reports.is_empty():
		failed.append("no report")
	# A computer defender far behind offers a truce (FUN_00020eb0); the human's flag ends it.
	var many := {"ships": []}
	for n in 7:
		many["ships"].append(_frigate())
		many["ships"][n]["type"] = "galleon"
	var weak := BattleSim.setup(world, many, "player", {"ships": [_frigate()]}, "spain")
	weak.auto_sides[0] = false
	# 1.3 0x51ced..0x51d31: with the human off Computerkampf and no port, the controllers' call
	# starts at 1, so the computer's controller first runs when its timer of 300 comes round.
	weak.tick()
	if bool(weak.truce[1]):
		failed.append("a computer truce before the controllers' timer")
	while weak.clock < BattleSim.CONTROL_PERIOD:
		weak.tick()
	if not bool(weak.truce[1]):
		failed.append("no computer truce at clock %d" % weak.clock)
	weak.truce[0] = true
	weak.tick()
	if weak.result != BattleSim.TRUCE:
		failed.append("truce result %d" % weak.result)
	# Seen on the real game: a held own ship with nothing in hand is taken in hand, and its menu is
	# anchor, select and i (SeaBattle._open_menu), in a fight at sea as in the port scene.
	own = -1
	for index in battle.units.size():
		if view._is_own(index) and not bool(battle.units[index]["fort"]) and not battle.out_of_fight(battle.units[index]):
			own = index
			break
	if own < 0:
		failed.append("no own ship for the menu")
	else:
		view.selected = []
		view._press = {"at": Vector2(battle.units[own]["pos"]), "unit": own}
		view._open_menu()
		var icons := []
		for item in view._menu:
			icons.append(int(item["icon"]))
		icons.sort()
		var want := [view.SELECT, view.HOLD, view.INFO]
		want.sort()
		if view.selected != [own] or icons != want:
			failed.append("held own ship menu %s, selected %s" % [icons, view.selected])
	# FUN_000d47f0 (1.3 0x14bf0): the harm is the damage and the leaks' share of the rest.
	# A frigate's leak limit is 6.
	var harms := []
	for marks in [[0, 0], [0, 3], [20, 3], [100, 0], [0, 6], [60, 1]]:
		harms.append(battle.harm({"type": "frigate", "damage": marks[0], "leaks": marks[1]}))
	if harms != [0, 50, 60, 100, 100, 66]:
		failed.append("harm %s" % str(harms))
	print("SEA BATTLE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


## 1.3 0x5338d..0x53a4d, the menu's orders: who takes them, who leaves the hand, the line and the
## controllers' call. The two ships are ours, in the fight.
func _check_orders(view: Control, battle: BattleSim, two: Array, heard: Array, failed: Array) -> void:
	var a: Dictionary = battle.units[two[0]]
	var b: Dictionary = battle.units[two[1]]
	var foe := 0
	var here: Vector2 = view._screen(a["pos"])
	var kinds := func() -> Array: return [str(a["order"].get("kind", "")), str(b["order"].get("kind", ""))]
	var give := func(icon: int, hand: Array, unit: int, called: int, want: Array, line: String, left: Array) -> void:
		a["order"] = {"kind": "hold"}
		b["order"] = {"kind": "hold"}
		heard.clear()
		var wake: int = battle.wake
		view.selected = hand.duplicate()
		view._act(icon, {"unit": unit, "at": here})
		var said: Array = heard.map(func(row: Array) -> String: return row[0])
		if kinds.call() != want or said != [line] or view.selected != left or battle.wake != wake + called:
			failed.append("symbol %d: orders %s, said %s, in hand %s, called %d" % [icon, kinds.call(), said, view.selected, battle.wake - wake])
	# The sword (0x537c5): only a ship with shot takes it, and no line of missing shot while one has.
	give.call(view.ATTACK, two, foe, 1, ["attack", "attack"], "att", [])
	var shot := int(a["ship"]["shot"])
	a["ship"]["shot"] = 0
	give.call(view.ATTACK, two, foe, 1, ["hold", "attack"], "att", [])
	give.call(view.ATTACK, [two[0]], foe, 1, ["hold", "hold"], "nomuni", [])
	# Grappling and ramming need none.
	give.call(view.BOARD, two, foe, 1, ["board", "board"], "boarding", [])
	give.call(view.RAM, two, foe, 1, ["ram", "ram"], "ram", [])
	a["ship"]["shot"] = shot
	# The anchor (0x5338d) is for the ships in hand and the one pressed, and calls for each.
	give.call(view.HOLD, [two[0]], two[1], 2, ["hold", "hold"], "stop", [])
	# The shield (0x5347a): not for the ship that is guarded, which stays in hand.
	give.call(view.GUARD, two, two[1], 1, ["guard", "hold"], "def", [two[1]])
	# Sail (0x53552) lets go; a route's point (0x536e8) does not.
	give.call(view.SAIL, two, -1, 1, ["move", "move"], "nav", [])
	give.call(view.ROUTE, two, -1, 1, ["move", "move"], "nav", two)
	# The keys (0x5476f, 0x54868) take the highlighted ship in hand first.
	view.selected = []
	view._cursor = two[0]
	view._key_stage = 0
	view._key_space()
	view._grid = Vector2i(0, -1)
	view._light_grid()
	view._key_space()
	if view.selected != [two[0]] or view._key_stage != 2:
		failed.append("the keys' sword: in hand %s, stage %d" % [view.selected, view._key_stage])
	view._key_space()
	if kinds.call()[0] != "attack" or not view.selected.is_empty():
		failed.append("the keys' attack: %s, in hand %s" % [kinds.call(), view.selected])


func _frigate() -> Dictionary:
	return {"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}

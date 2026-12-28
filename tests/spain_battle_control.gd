extends SceneTree

## Spain as the human: the battle must leave that side under the player's hand.
func _initialize() -> void:
	var failed: Array = []
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	var charts: Array = game._charts
	var world := World.new()
	world.new_game(charts[0], {"human": 2, "seats": [2], "players": [true, true, true], "name": "Test", "level": 1, "first": true, "seed": 7})
	world.battle_screens = true
	game.world = world
	if world.human_nation != 2 or Balance.player_nation != 2:
		failed.append("spain not seated")
	if world.nations.has("spain"):
		failed.append("spain still a computer nation")
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"])) + Vector2(4, 0)
	var hull := func() -> Dictionary:
		return {"type": "frigate", "crew": 80, "guns": 12, "gun_type": 2, "shot": 200, "morale": 0, "provisions": 800, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
	var ours := {"id": "spain-1", "name": "Armada", "port_id": "", "lane": [], "anchor": at, "ships": [hull.call()]}
	world.fleets.append(ours)
	var theirs := {"id": "eng-1", "owner": "england", "name": "Enemy", "role": 3, "port_id": "", "lane": [], "anchor": at, "ships": [hull.call()]}
	(world.nations["england"]["fleets"] as Array).append(theirs)
	# Player attacks.
	var entry := {"owner": "player", "fleet": ours, "target": theirs, "target_owner": "england"}
	world.pending_battles.append(entry)
	world.reports.clear()
	world.reports.append({"title": "Battle", "body": "fight", "battle": entry})
	game._present_report()
	if not game._battle_intro.visible:
		failed.append("no intro")
	game._on_battle_start()
	var view = game._sea_battle
	if not view.visible:
		failed.append("battle not shown")
	if view.human_side != 0 or view.cpu or bool(view.battle.auto_sides[0]) or not bool(view.battle.auto_sides[1]):
		failed.append("attack control human=%d cpu=%s auto=%s attacker=%s defender=%s" % [view.human_side, view.cpu, view.battle.auto_sides, view.battle.attacker, view.battle.defender])
	# A human order must stick while the clock runs (AI must not overwrite it).
	var mine: int = view._first_of(0)
	if mine < 0:
		failed.append("no attacker unit")
	else:
		view.selected = [mine]
		var here: int = view.battle.cell_at(view.battle.units[mine]["pos"])
		var goal := -1
		for cell in BattleSim.neighbours(here):
			if view.battle.open_cell(cell) and not view.battle._held_by_other(mine, cell):
				goal = cell
				break
		if goal < 0:
			failed.append("no open cell")
		else:
			view.battle.command(mine, {"kind": "move", "cells": [goal]})
			view.battle.kraken_battle = false
			for _step in 60:
				view.battle.tick()
			if str(view.battle.units[mine]["order"].get("kind", "")) == "attack":
				failed.append("AI overwrote move with attack")
			if bool(view.battle.auto_sides[0]):
				failed.append("human side flipped to auto during fight")
	# Defence when England attacks Spain.
	view.visible = false
	var defence := {"owner": "england", "fleet": theirs, "target": ours, "target_owner": "player"}
	world.pending_battles.append(defence)
	world.reports.clear()
	world.reports.append({"title": "Battle", "body": "defend", "battle": defence})
	game._present_report()
	game._on_battle_start()
	if view.human_side != 1 or bool(view.battle.auto_sides[1]) or not bool(view.battle.auto_sides[0]):
		failed.append("defence control human=%d auto=%s" % [view.human_side, view.battle.auto_sides])
	# A window wider than 4:3 sees more of the field, not a mirror of it.
	var room: Vector2 = root.get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	var want: Vector2 = (room / fit).clamp(view.SIZE, view.FIELD)
	if view.view.distance_to(want) > 0.5 or view.position.distance_to((room - want * fit) * 0.5) > 0.5:
		failed.append("wide view %s at %s, not %s" % [view.view, view.position, want])
	# The window's right edge scrolls the field.
	view.scroll = Vector2.ZERO
	view._edge_scroll(0.1, Vector2(view.view.x - 1.0, view.view.y * 0.5))
	if want.x < view.FIELD.x and view.scroll.x <= 0.0:
		failed.append("no scroll at the window's edge")
	# The results come over the battle, which was raised as it opened, in the middle of its view.
	view.battle.result = BattleSim.DEFENDER_WON
	game._on_battle_finished(view.battle)
	var results: Control = game._battle_results
	if not results.visible or results.get_index() < view.get_index():
		failed.append("results under the battle")
	if results.position.distance_to(view.position + (view.view - Vector2(640, 480)) * 0.5 * view.scale) > 0.5:
		failed.append("results at %s" % results.position)
	# In a wide window the table's door goes out over the strips: a click beside it leaves.
	results._advance()
	results.queue_redraw()
	await process_frame
	await process_frame
	var margin: Control = results._margin
	if margin == null or not margin.visible or margin.size.x * results.scale.x < room.x - 1.0:
		failed.append("no door beside the table")
	else:
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.pressed = true
		click.position = Vector2(1, 240)
		margin.gui_input.emit(click)
		if results.phase == 1 and results.visible:
			failed.append("a click beside the table left it open")
	if failed.is_empty():
		print("SPAIN BATTLE CONTROL OK")
	else:
		print("FAIL %s" % ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

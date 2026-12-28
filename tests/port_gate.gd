extends SceneTree

## Seen on the real game at neutral Bristol: a fleet reaching a port stands on its point with the
## sword lit until the clock runs; berthed there is nothing in sight, and one cell off neither.

func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[10])
	var failed: Array = []
	var port: Dictionary = {}
	for candidate: Dictionary in world.ports:
		if str(candidate.get("name", "")) == "Bristol":
			port = candidate
	port["owner"] = "neutral"
	var water := Vector2(port.get("water", port.get("map", Vector2.ZERO)))
	var fleet := {"id": "fleet-9", "name": "Ours", "port_id": str(port["id"]), "lane": [], "anchor": water, "ships": []}
	world.fleets.append(fleet)
	if not world.in_sight(fleet).is_empty():
		failed.append("a berthed fleet sees the port")
	fleet["at_gate"] = true
	var seen: Array = world.in_sight(fleet)
	if seen.is_empty() or not bool(seen[0]["hostile"]):
		failed.append("the port's point shows no hostile port: %s" % str(seen))
	fleet.erase("at_gate")
	fleet["port_id"] = ""
	fleet["anchor"] = water + Vector2(9, 0)
	if not world.in_sight(fleet).is_empty():
		failed.append("a fleet a cell off sees the port")
	# FUN_0010cd30 and FUN_0010d710 ask no owner: off its own port the fleet sees the port, not as a
	# foe, and with only that in sight the lookout is grey (0xa508b; seen in DOSBox leaving London).
	port["owner"] = "player"
	fleet["anchor"] = water
	var own_seen: Array = world.in_sight(fleet)
	if own_seen.size() != 1 or bool(own_seen[0]["hostile"]):
		failed.append("off its own port: %s" % str(own_seen))
	var card = preload("res://src/view/map/fleet_card.gd").new()
	root.add_child(card)
	await process_frame
	fleet["ships"] = [{"type": "fluyt", "crew": 10, "provisions": 100}]
	card.show_fleet(world, "fleet-9")
	if not card._lookout.disabled or card.view.scene != 2:
		failed.append("the lookout is lit with only the own port in sight (scene %d)" % card.view.scene)
	# 0xa4767..0xa497d: off its own harbor (scene 2) the fleet's picture has the fort widget with
	# [Festung] and the town widget, whose click goes in but which has no hint there.
	var view = card.view
	var pan := float(view.PANS[view.scene])
	var move := InputEventMouseMotion.new()
	port["fort_level"] = maxi(1, int(port.get("fort_level", 1)))
	port["fort_damage"] = 0
	card.show_fleet(world, "fleet-9")
	move.position = view.FORT_AT - Vector2(pan, 0) + Vector2(5, 5)
	view._gui_input(move)
	if view.tooltip_text != GameText.text("MOUSE", "Festung") or view.shown_port != str(port["id"]):
		failed.append("no [Festung] off the own harbor: '%s'" % view.tooltip_text)
	move.position = view.TOWN_AT - Vector2(pan, 0) + Vector2(5, 5)
	view._gui_input(move)
	if view.tooltip_text != "":
		failed.append("the town has a hint off the harbor: '%s'" % view.tooltip_text)
	# Seen in DOSBox: over the harbor's widgets the board's name is the harbor's, and back after.
	if card._name.text != str(port["name"]):
		failed.append("the name did not show the harbor: %s" % card._name.text)
	var away := InputEventMouseMotion.new()
	away.position = Vector2(10, 90)
	view._gui_input(away)
	if card._name.text != "Ours":
		failed.append("the name did not come back: %s" % card._name.text)
	view._gui_input(move)
	var went := []
	card.town_pressed.connect(func(id: String) -> void: went.append(id))
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	press.position = move.position
	view._gui_input(press)
	if went != [str(port["id"])]:
		failed.append("a click on the town did not go in: %s" % str(went))
	card.queue_free()
	fleet["ships"] = []
	port["owner"] = "neutral"
	fleet["anchor"] = water + Vector2(9, 0)
	# The map's own table, checked against the real battles.
	for pair in [["Færøyene", 30], ["Liverpool", 11], ["Königsberg", 35]]:
		for candidate: Dictionary in world.ports:
			if str(candidate.get("name", "")) == str(pair[0]):
				var level: Dictionary = BattleSim.choose_level(world, Vector2(candidate.get("water", Vector2.ZERO)))
				if int(level.get("level", 0)) != int(pair[1]):
					failed.append("%s is level %s" % [pair[0], level.get("level", 0)])
	# An attack drops the news of the fleet's coming in.
	world.reports.clear()
	world.post_report("Ours", "in", "", "escrd09")
	world.post_report("Ours", "other", "", "escrd20")
	world.drop_passage_news(fleet)
	if world.reports.size() != 1 or str(world.reports[0]["body"]) != "other":
		failed.append("reports left %s" % str(world.reports))
	# Arriving gives the first box alone, the fleet at the gate; going in gives "docked" (ESCRD09).
	var films := func() -> Array: return world.reports.map(func(r: Dictionary) -> String: return str(r.get("film", "")))
	world.reports.clear()
	fleet["port_id"] = ""
	fleet["dest_id"] = str(port["id"])
	fleet["task"] = 0
	world.arrive_now(fleet)
	var first: Array = films.call()
	if not bool(fleet.get("at_gate", false)) or "escrd09" in first or (bool(world.options["port_reached"]) and not "escrd04" in first):
		failed.append("arrival gave %s, at the gate %s" % [first, fleet.get("at_gate", false)])
	world.reports.clear()
	world.dock(fleet)
	if bool(fleet.get("at_gate", false)) or films.call() != ["escrd09"]:
		failed.append("going in gave %s" % str(films.call()))
	# The InHafen symbol from the sea beside the port goes straight in, with the docked box alone.
	# The symbol shows on the port's own point only (1.3 0xf4de0), so the fleet lies there.
	world.reports.clear()
	fleet["port_id"] = ""
	fleet["anchor"] = water
	Commands.EnterHarbor.new(str(fleet["id"]), str(port["id"])).apply(world)
	if bool(fleet.get("at_gate", false)) or films.call() != ["escrd09"] or str(fleet.get("port_id", "")) != str(port["id"]):
		failed.append("entering from the sea gave %s" % str(films.call()))
	print("PORT GATE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

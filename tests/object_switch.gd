extends SceneTree

# Objekt_wechseln (FUN_000a3770, FUN_0010d1b0) and own fleets meeting at sea (FUN_000a8a50).
func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var menu = game._start_menu
	menu.board_open = true
	menu._accept()
	for _i in 8:
		await process_frame
	game._first_help.visible = false
	var failed: Array[String] = []
	var world: World = game.world
	if world.fleets.is_empty():
		world.fleets.append({"id": "fleet-first", "name": "First", "port_id": str(game.current_port_id), "lane": [], "anchor": world.port_by_id(game.current_port_id).get("map", Vector2.ZERO), "ships": [{"type": "brig", "crew": 30, "guns": 0, "gun_type": 1, "shot": 0, "provisions": 100}]})
	var fleet: Dictionary = world.fleets[0]
	var home := str(fleet.get("port_id", ""))
	var lone := ""
	for port in world.ports:
		var taken := false
		for item in game.chart.company("port", str(port["id"])):
			taken = taken or item["kind"] == "fleet"
		if not taken and game.chart.company("port", str(port["id"])).size() == 1:
			lone = str(port["id"])
			break
	# A port alone keeps its arrows off; one with a fleet walks to the fleet and back.
	game._port_card.show_port(world, lone, "")
	if not game._port_card._switch_up.disabled:
		failed.append("arrows live at a lone port")
	game._port_card.visible = true
	game._port_card.show_port(world, home, "")
	if game._port_card._switch_up.disabled:
		failed.append("arrows off beside a fleet")
	game._on_object_switch("port", home, 1)
	if game._fleet_card == null or not game._fleet_card.visible or game._fleet_card.fleet_id != str(fleet["id"]) or game._port_card.visible:
		failed.append("the arrow did not reach the fleet")
	game._on_object_switch("fleet", str(fleet["id"]), 1)
	if game._fleet_card.visible or not game._port_card.visible or game._port_card.port_id != home:
		failed.append("the arrow did not come back to the port")
	# Own fleets in one cell at sea report, by EigeneFlotten.
	var second: Dictionary = fleet.duplicate(true)
	second["id"] = "fleet-second"
	var spot: Vector2 = world.fleet_position(fleet)
	for one in [fleet, second]:
		one["port_id"] = ""
		one["lane"] = []
		one["anchor"] = spot
	world.fleets.append(second)
	world.sighted.clear()
	world.reports.clear()
	world.stand_fleets("player")
	# The look-out posts code 2 once a call (1.3 0x8db22); EigeneFlotten holds it back when it is
	# taken from the queue (0xc1cc3, World.note_dropped).
	world.options["sight_own"] = false
	world.look_out()
	if world.reports.size() != 1 or not world.note_dropped(world.reports[0]):
		failed.append("EigeneFlotten off still reported")
	world.reports.clear()
	world.sighted.clear()
	for one in world.fleets:
		one.erase("met")
	world.options["sight_own"] = true
	world.look_out()
	if world.reports.size() != 1 or world.note_dropped(world.reports[0]):
		failed.append("own fleets met without a report: %d" % world.reports.size())
	world.look_out()
	if world.reports.size() != 1:
		failed.append("the meeting reported twice")
	# 0xa37b5, 0xa38e8: a port's and a fleet's card put the name and the arrows in one place, so
	# stepping between them changes only the text.
	var port_card: Script = load("res://src/view/map/port_card.gd")
	var fleet_card: Script = load("res://src/view/map/fleet_card.gd")
	var port_consts := port_card.get_script_constant_map()
	var fleet_consts := fleet_card.get_script_constant_map()
	if port_consts["NAME_AT"] != fleet_consts["NAME_AT"] or port_consts["SWITCH_UP"] != fleet_consts["SWITCH_AT"]:
		failed.append("the port card's name or arrows are not the fleet card's")
	if failed.is_empty():
		print("OBJECT SWITCH OK")
	else:
		print("OBJECT SWITCH FAIL ", failed)
	quit(1 if not failed.is_empty() else 0)

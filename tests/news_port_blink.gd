extends SceneTree

## While a Newship board is up, that harbor's chart icon blinks; closing the board clears it.


func _initialize() -> void:
	var failed: Array[String] = []
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	game._on_menu_new_game({"map": 0, "year": 1540, "level": 1, "seed": 3, "seats": [0]})
	game._on_menu_start()
	game._start_menu.visible = false
	var world: World = game.world
	var port: Dictionary = {}
	for entry in world.ports:
		if str(entry["owner"]) == "player":
			port = entry
			break
	if port.is_empty():
		failed.append("no own port")
		print("NEWS PORT BLINK FAIL " + ", ".join(failed))
		quit(1)
		return
	world.reports.clear()
	world.post_report(str(port["name"]), "A new fluyt has been completed.", "good", "escra06d", port.get("water", World.NO_SPOT))
	game._present_report()
	if not game._news_box.visible:
		failed.append("no Newship board")
	if game.chart.blink_port_id != str(port["id"]):
		failed.append("blink %s want %s" % [game.chart.blink_port_id, port["id"]])
	# A second present of fleet news must clear the harbor blink.
	# A small news names its fleet (1.3 0xc1b85 drops one that names none); a fleet since lost keeps it.
	world.reports = [{"title": "F", "body": "At sea.", "film": "escrd05", "at": Vector2(10, 10), "fleet_id": "gone-fleet"}]
	game._present_report()
	if game.chart.blink_port_id != "":
		failed.append("fleet news still blinks %s" % game.chart.blink_port_id)
	world.reports = [{"title": str(port["name"]), "body": "Done.", "mood": "good", "film": "escra06d", "at": port.get("water", World.NO_SPOT)}]
	game._present_report()
	game._dismiss_report()
	if game.chart.blink_port_id != "":
		failed.append("dismiss left blink %s" % game.chart.blink_port_id)
	print("NEWS PORT BLINK OK" if failed.is_empty() else "NEWS PORT BLINK FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

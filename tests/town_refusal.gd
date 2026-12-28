extends SceneTree

## The town's build buttons refuse at once: mess17 with too little gold, mess18 with no free lot.


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	game._start_menu.board_open = true
	game._start_menu._accept()
	for _i in 6:
		await process_frame
	var w: World = game.world
	var port: Dictionary = w.ports[0]
	for candidate in w.ports:
		if str(candidate.get("owner", "")) == "player":
			port = candidate
	var id := str(port["id"])
	var good := str(port["produces"][0])
	var failed: Array = []
	w.gold = 100000000
	if w.build_refusal(id, good) != "":
		failed.append("refused with gold and lots: " + w.build_refusal(id, good))
	var keep: Array = (port["plots"] as Array).duplicate()
	for index in (port["plots"] as Array).size():
		port["plots"][index] = good
	if w.build_refusal(id, good) != "mess18":
		failed.append("no lots: " + w.build_refusal(id, good))
	port["plots"] = keep
	w.gold = 0
	if w.build_refusal(id, good) != "mess17":
		failed.append("no gold: " + w.build_refusal(id, good))
	var plots: Node = game.plots
	plots._world = w
	plots._port_id = id
	var heard: Array = []
	plots.refused.connect(func(key: String) -> void: heard.append(key))
	plots._choose(good)
	if heard != ["mess17"] or plots.selected_good != "":
		failed.append("the button armed: %s %s" % [heard, plots.selected_good])
	w.reports.clear()
	w.gold = -1000
	w.settle_debt()
	if w.reports.is_empty() or str(w.reports[0].get("warning", "")) != "mess1":
		failed.append("no mess1 box after an unsettled month")
	w.reports.clear()
	var box := WarningBox.new()
	box.warn("mess18")
	if box._box.position != WarningBox.CENTRED:
		failed.append("the box is not in the true middle")
	box.free()
	print("TOWN REFUSAL " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

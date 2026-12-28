extends SceneTree

## A burning site's fire goes round as long as the town is shown (FUN_00080090's widget flags 0x835,
## bit 1): the town's refresh, which builds the lots again, keeps it, ten burn at most (the oldest
## gives way), and leaving the town puts them out (FUN_0007f090).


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
	var id := str(port["id"])
	var plots: Node = game.plots
	var failed: Array = []
	plots.set_active(true)
	plots.refresh(w, id)
	plots.pending_fire = 0
	w.gold += 1
	plots.refresh(w, id)
	await process_frame
	if plots._fires.size() != 1 or not (plots._fires[0][1] as FilmLoop).loops:
		failed.append("no fire going round: %s" % [plots._fires])
	var fire: FilmLoop = plots._fires[0][1] if not plots._fires.is_empty() else null
	w.gold += 1
	plots.refresh(w, id)
	await process_frame
	if fire == null or not is_instance_valid(fire) or plots._fires.size() != 1 or plots._fires[0][1] != fire:
		failed.append("the town's refresh put the fire out")
	for k in 11:
		plots.play_fire(0, plots._scene_slots(int(port.get("town", -1))))
	if plots._fires.size() != plots.FIRE_SLOTS:
		failed.append("%d fires burn, not ten" % plots._fires.size())
	plots.set_active(false)
	if not plots._fires.is_empty():
		failed.append("leaving the town left %d fires" % plots._fires.size())
	print("TOWN FIRE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

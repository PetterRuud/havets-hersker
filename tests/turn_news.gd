extends SceneTree

## A human's news waits for their own round start (FUN_000a9950 at 0xaa5e0). Playing Portugal, the
## month turns before England, France and Spain sail; a hull finished then is not shown over their
## flags but when Portugal's round begins. A battle still stops the computers' rounds.

func _initialize() -> void:
	var failed: Array[String] = []
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	game._on_menu_new_game({"map": 0, "year": 1540, "level": 1, "seed": 3, "seats": [3], "human": 3})
	game._on_menu_start()
	game._start_menu.visible = false
	var world: World = game.world
	for port in world.ports:
		if str(port["owner"]) == "player":
			port["has_shipyard"] = true
			port["yard_work"] = {"fluyt": 2}
	world.reports.clear()
	world.step_in_round = Balance.ROUND_STEPS
	world.paused = false
	var news_seen := false
	var news_in_rounds := false
	var rounds_seen := false
	for frame in 1200:
		if game._first_help != null and game._first_help.visible:
			game._first_help.visible = false
		if game._chronicle != null and game._chronicle.visible:
			game._chronicle.visible = false
		# The statement comes first at the round start (0xa98d4), then the news.
		if game._finance != null and game._finance.visible:
			game._finance.close()
		if game._treaty_question.visible:
			game._on_treaty_answer(true)
			game._treaty_question.visible = false
		var shown: bool = game._report.visible or game._news_box.visible
		rounds_seen = rounds_seen or world.rounds_open
		if shown and world.rounds_open:
			news_in_rounds = true
		if shown and not world.rounds_open and rounds_seen:
			news_seen = true
			break
		await process_frame
	if not rounds_seen:
		failed.append("the computers' rounds never ran")
	if news_in_rounds:
		failed.append("the month's news broke into the computers' rounds")
	if not news_seen:
		failed.append("the hull's news never came: %s" % str(world.reports))
	print("TURN NEWS OK" if failed.is_empty() else "TURN NEWS FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

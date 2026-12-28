extends SceneTree

## The remake's own quick save (F5) and quick load (F9, after MAIN.TXT [DiskLaden]): the game
## comes back as it was saved, and nothing is written during a prize transfer or a battle.
func _initialize() -> void:
	var failed := []
	var kept := FileAccess.get_file_as_bytes(SaveGame.path_of(SaveGame.QUICKSAVE))
	SaveGame.delete(SaveGame.QUICKSAVE)
	var game: Node = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	for _i in 3:
		await process_frame
	if game.quick_disk_ready():
		failed.append("ready before a game")
	game._on_menu_new_game({"map": 0, "year": 1540, "level": 3, "seed": 1540})
	game._start_menu.visible = false
	game._on_menu_start()
	await process_frame
	if not game.quick_disk_ready():
		failed.append("not ready in a running game")

	var press := func(key: Key) -> void:
		var event := InputEventKey.new()
		event.keycode = key
		event.pressed = true
		game._unhandled_input(event)
	press.call(KEY_F5)
	if SaveGame.QUICKSAVE not in SaveGame.names():
		failed.append("F5 wrote nothing")
	if not game._flash.visible or game._flash.text != GameText.ui("Game saved."):
		failed.append("no word of the save")
	var gold: int = game.world.gold
	var month: int = game.world.month
	game.world.gold = gold + 12345
	game.world.paused = false
	press.call(KEY_F9)
	if not game._quick_box.visible or not game.world.paused:
		failed.append("F9 did not ask, the clock stopped")
	game._quick_box._close(false)
	if game.world.gold != gold + 12345 or game.world.paused:
		failed.append("a no loaded or kept the clock stopped")
	press.call(KEY_F9)
	game._quick_box._close(true)
	if game.world.gold != gold or game.world.month != month:
		failed.append("the yes did not bring the game back: %d %d" % [game.world.gold, gold])
	if game.screen != game.Screen.CHART:
		failed.append("not on the chart after loading")

	game.world.prize_fleet_id = "x"
	if game.quick_disk_ready():
		failed.append("ready during a prize transfer")
	game.world.prize_fleet_id = ""
	await create_timer(game.FLASH_SECONDS + 0.4).timeout
	await process_frame
	if game._flash.visible:
		failed.append("the line did not fade")

	SaveGame.delete(SaveGame.QUICKSAVE)
	if not kept.is_empty():
		var back := FileAccess.open(SaveGame.path_of(SaveGame.QUICKSAVE), FileAccess.WRITE)
		back.store_buffer(kept)
		back.close()
	print("QUICK SAVE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

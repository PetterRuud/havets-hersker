extends SceneTree

# FUN_000bc370: a refusal the original names opens the [Warnung] box; others pass silently.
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
	var box: WarningBox = game._warning
	game._refuse("Unknown fleet.")
	if box.visible:
		failed.append("a remake refusal opened the box")
	# The fort's expansion with no gold is mess9.
	var port: Dictionary = world.port_by_id(game.current_port_id)
	world.gold = 0
	port["fort_level"] = 1
	port["fort_ordered"] = 1
	game._apply(Commands.AdjustFort.new(str(port["id"]), "expand", 1))
	if not box.visible or box._title.text != GameText.text("MAIN", "Warnung") or box._text.text != GameText.text("MESSAGE", "mess9"):
		failed.append("no mess9 box: %s" % box._text.text)
	var click := InputEventMouseButton.new()
	click.pressed = true
	click.button_index = MOUSE_BUTTON_LEFT
	box._gui_input(click)
	if box.visible:
		failed.append("a click did not close the box")
	if failed.is_empty():
		print("WARNING BOX OK")
	else:
		print("WARNING BOX FAIL ", failed)
	quit(1 if not failed.is_empty() else 0)

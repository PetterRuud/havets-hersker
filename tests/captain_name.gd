extends SceneTree

# The bar's country name (0x983fb, [BezLand]): Return or a click outside takes the typed name and
# the bar shows it; Escape keeps the old one.
var failed: Array[String] = []


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	game._on_menu_new_game({"map": 0, "year": 1540, "seed": 7, "level": 1})
	game._show_chart()
	var bar = game.bar
	var world: World = game.world

	# Return.
	var field: LineEdit = bar.edit_name()
	field.text = "Ruud"
	field.text_submitted.emit(field.text)
	await process_frame
	if world.captain != "Ruud" or bar._title.text != "Ruud":
		failed.append("Return: %s, bar %s" % [world.captain, bar._title.text])
	if not bar._title.visible:
		failed.append("Return: the title stayed hidden")

	# A click outside the field.
	field = bar.edit_name()
	field.text = "Bjarne"
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	bar._input(click)
	await process_frame
	if world.captain != "Bjarne" or bar._title.text != "Bjarne":
		failed.append("click outside: %s, bar %s" % [world.captain, bar._title.text])

	# Escape.
	field = bar.edit_name()
	field.text = "Nobody"
	var cancel := InputEventAction.new()
	cancel.action = "ui_cancel"
	cancel.pressed = true
	field.gui_input.emit(cancel)
	await process_frame
	if world.captain != "Bjarne" or bar._title.text != "Bjarne":
		failed.append("Escape: %s, bar %s" % [world.captain, bar._title.text])

	# An empty name is refused and the bar keeps the old one.
	field = bar.edit_name()
	field.text = "   "
	field.text_submitted.emit(field.text)
	await process_frame
	if world.captain != "Bjarne" or bar._title.text != "Bjarne":
		failed.append("empty: %s, bar %s" % [world.captain, bar._title.text])

	if failed.is_empty():
		print("CAPTAIN NAME OK")
	else:
		print("CAPTAIN NAME FAIL ", failed)
	quit(1 if not failed.is_empty() else 0)

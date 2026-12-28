extends SceneTree

## The boards' view draws the towns of the look now on in their own place (issue #71): the original's
## PHARBS cell (125 x 53 at pan x 394, y 5) in classic, the painted sheet's cells, the window's whole
## land at the harbor's pan, in ny; and a switch of "Grafikk" shows at the next opening. The town's
## widget is the original's in both.


func _initialize() -> void:
	var failed: Array[String] = []
	GraphicsOptions.scenes = false
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	game._on_menu_new_game({"map": 0, "year": 1540, "level": 1, "seed": 3, "seats": [0]})
	game._on_menu_start()
	game._start_menu.visible = false
	var world: World = game.world
	var port: Dictionary = world.ports[0]
	var view = load("res://src/view/map/fleet_view.gd").new()
	root.add_child(view)
	var classic := Rect2(394, 5, 125, 53)
	var ny := Rect2(351, 0, 175, 64)
	for look: bool in [false, true, false]:
		GraphicsOptions.scenes = look
		view.show_port(world, port)
		if view.harbor_place != (ny if look else classic):
			failed.append("the towns stand at %s with ny %s" % [view.harbor_place, look])
		if view.at_town(Vector2(54, 20)) or not view.at_town(Vector2(56, 20)):
			failed.append("the town's widget moved with ny %s" % look)
	# The sheet itself: seven cells of that size at four times the units, or the towns are drawn askew.
	var sheet: Texture2D = load("res://assets/map/ny/x4/harbors.png")
	if sheet.get_size() != Vector2(ny.size.x * 7, ny.size.y) * Style.NY_SHEET_SCALE:
		failed.append("the painted towns' sheet is %s" % sheet.get_size())
	GraphicsOptions.scenes = false
	print("FLEET VIEW LOOK OK" if failed.is_empty() else "FLEET VIEW LOOK FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

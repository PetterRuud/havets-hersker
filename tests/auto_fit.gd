extends SceneTree

# Auto utrust against the real game (London, a new game on Østersjøen, 1.3): every hull bought
# empty, then the fit, with gold and the port's pools checked as they were on the screen.
var failed: Array[String] = []
var game: Node
var world: World
var port: Dictionary


func _buy(type: String) -> Dictionary:
	world.fleets.clear()
	port["yard_work"] = {type: 1}
	port["sailors"] = 100
	port["provision_pool"] = 5000
	world.gold = 100000
	game._on_buy_ship(type, true)
	var fleet := world.fleet_by_id(game.selected_fleet_id)
	var ship: Dictionary = fleet["ships"][0]
	if int(ship["crew"]) != 0 or int(ship["provisions"]) != 0:
		failed.append("%s not empty: %d %d" % [type, ship["crew"], ship["provisions"]])
	if game.harbor.selected_ship != 0:
		failed.append("%s: the bought hull's board did not follow" % type)
	return fleet


func _expect(label: String, ship: Dictionary, crew: int, food: int, shot: int) -> void:
	if int(ship["crew"]) != crew or int(ship["provisions"]) != food or int(ship["shot"]) != shot:
		failed.append("%s: %d men, %d food, %d shot, not %d, %d, %d" % [label, ship["crew"], ship["provisions"], ship["shot"], crew, food, shot])


func _initialize() -> void:
	game = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var menu = game._start_menu
	menu.board_open = true
	menu._accept()
	for _i in 8:
		await process_frame
	game._first_help.visible = false
	world = game.world
	port = world.port_by_id(game.current_port_id)
	game._show_harbor(str(game.current_port_id))
	for _i in 3:
		await process_frame
	for row in [["brig", 40], ["corvette", 45], ["fluyt", 40], ["frigate", 60], ["galleon", 90]]:
		var fleet := _buy(str(row[0]))
		var ship: Dictionary = fleet["ships"][0]
		var before := world.gold
		game._on_harbor_outfit_ship(str(fleet["id"]), 0)
		_expect(str(row[0]), ship, int(row[1]), int(row[1]) * 10, 0)
		if before - world.gold != int(row[1]) * 25 + int(row[1]) * 10:
			failed.append("%s cost %d" % [row[0], before - world.gold])
		if int(port["sailors"]) != 100 - int(row[1]) or int(port["provision_pool"]) != 5000 - int(row[1]) * 10:
			failed.append("%s pools %d %d" % [row[0], port["sailors"], port["provision_pool"]])
	# The frigate with 55 sailors left in the port takes them all and feeds them.
	var short := _buy("frigate")
	port["sailors"] = 55
	game._on_harbor_outfit_ship(str(short["id"]), 0)
	_expect("frigate, 55 sailors", short["ships"][0], 55, 550, 0)
	# The same for the galleon with the 60 sailors it found on the real game.
	var big := _buy("galleon")
	port["sailors"] = 60
	game._on_harbor_outfit_ship(str(big["id"]), 0)
	_expect("galleon, 60 sailors", big["ships"][0], 60, 600, 0)
	# The brig: six light guns, fit, the next size, fit. The hold stops the food at nine weeks.
	var fleet := _buy("brig")
	var brig: Dictionary = fleet["ships"][0]
	game._on_harbor_outfit_ship(str(fleet["id"]), 0)
	game._on_harbor_fit_ship(str(fleet["id"]), 0, "guns", 6)
	game._on_harbor_outfit_ship(str(fleet["id"]), 0)
	_expect("brig, six guns", brig, 46, 492, 150)
	game._on_harbor_fit_ship(str(fleet["id"]), 0, "gun_type", 1)
	var before_fit := world.gold
	game._on_harbor_outfit_ship(str(fleet["id"]), 0)
	_expect("brig, next size", brig, 58, 550, 150)
	if before_fit - world.gold != 358:
		failed.append("the second fit cost %d, not 358" % (before_fit - world.gold))
	if failed.is_empty():
		print("AUTO FIT OK")
	else:
		print("AUTO FIT FAIL ", failed)
	quit(1 if not failed.is_empty() else 0)

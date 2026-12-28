extends SceneTree

## Far ships only when both fleets are at sea (0xa458a). In a berth or at the gate the other
## fleet must not stand small in the harbor pan.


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
	var port: Dictionary = world.ports[0]
	var a := {"id": "a", "name": "A", "ships": [{"type": "brig", "slot": 0, "crew": 10, "cargo": {}}], "port_id": "", "anchor": Vector2(port["water"]), "lane": [], "segment": 0, "segment_progress": 0}
	var b := {"id": "b", "name": "B", "ships": [{"type": "fluyt", "slot": 1, "crew": 10, "cargo": {}}], "port_id": "", "anchor": Vector2(port["water"]), "lane": [], "segment": 0, "segment_progress": 0}
	world.fleets = [a, b]
	game.selected_fleet_id = "a"
	game._show_fleet_card()
	var card = game._fleet_card
	card.sighted = [{"name": "B", "fleet": b, "owner": "player", "hostile": false}]
	card.sight_index = 0
	card._own_fleet = a
	card._world = world
	card._show_sight()
	if card.view.far_ships.is_empty() or int(card.view.far_ships[1]) < 0:
		failed.append("at sea the other fleet stands far")
	a["port_id"] = str(port["id"])
	a["at_gate"] = true
	card._own_fleet = a
	card.view.show_view(world, a)
	card._show_sight()
	var any_far := false
	for hull in card.view.far_ships:
		if int(hull) >= 0:
			any_far = true
	if any_far:
		failed.append("at the gate the other fleet still stands far")
	a.erase("at_gate")
	b["port_id"] = str(port["id"])
	card.sighted = [{"name": "B", "fleet": b, "owner": "player", "hostile": false}]
	card._show_sight()
	any_far = false
	for hull in card.view.far_ships:
		if int(hull) >= 0:
			any_far = true
	if any_far:
		failed.append("berthed still shows far ships")
	print("FLEET VIEW FAR OK" if failed.is_empty() else "FLEET VIEW FAR FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

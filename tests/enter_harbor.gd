extends SceneTree

# 0xa3210 (1.3 0xf4de0): a fleet on a harbor's point goes straight in; a closed one leaves it
# outside, and one off the point is refused.
func _initialize() -> void:
	var failed := []
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	await process_frame
	var world: World = game.world
	var open_port: Dictionary = {}
	var shut_port: Dictionary = {}
	for port: Dictionary in world.ports:
		if str(port.get("owner", "")) == "neutral" and not bool(port.get("closed", false)) and open_port.is_empty():
			open_port = port
		elif str(port.get("owner", "")) not in ["neutral", "player"] and shut_port.is_empty():
			shut_port = port
	shut_port["closed"] = true
	world.gold = 1000000
	var ship := {"type": "brig", "crew": 20, "guns": 0, "gun_type": 0, "shot": 0, "morale": 0, "provisions": 2000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
	var fleet := {"id": "beside", "name": "Beside", "color": Color.WHITE, "port_id": "", "anchor": Vector2(open_port["water"]) + Vector2(1, 0), "dest_id": "", "lane": [], "wind": 1.0, "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [ship]}
	world.fleets.append(fleet)
	# A pixel off the point there is no harbor to go into, and nothing changes.
	var lane_before: Array = fleet["lane"]
	if Commands.EnterHarbor.new("beside", str(open_port["id"])).apply(world) == "" or str(fleet.get("port_id", "")) != "" or not is_same(fleet["lane"], lane_before):
		failed.append("went in from off the point")
	fleet["anchor"] = Vector2(open_port["water"])
	if world.port_near_fleet(fleet) != str(open_port["id"]):
		failed.append("the fleet is not near")
	Commands.EnterHarbor.new("beside", str(open_port["id"])).apply(world)
	if str(fleet.get("port_id", "")) != str(open_port["id"]):
		failed.append("a neutral harbor did not take the fleet: %s" % str(fleet.get("refuse_reason", "")))
	fleet["port_id"] = ""
	fleet["anchor"] = Vector2(shut_port["water"])
	Commands.EnterHarbor.new("beside", str(shut_port["id"])).apply(world)
	if str(fleet.get("port_id", "")) != "" or str(fleet.get("refuse_reason", "")) != "closed":
		failed.append("a closed harbor took the fleet")
	print("ENTER HARBOR OK" if failed.is_empty() else "ENTER HARBOR FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

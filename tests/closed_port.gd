extends SceneTree

## The sword (0xa5029, FUN_00113e20): a closed port is no shelter, only a peace treaty is. A fleet
## turned away lies on the port's point at sea.

func _initialize() -> void:
	var failed: Array = []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5})
	var target: Dictionary = {}
	for port in world.ports:
		if str(port["owner"]) != "player" and str(port["owner"]) != "neutral":
			target = port
			break
	target["closed"] = true
	var ship := {"type": "brig", "crew": 40, "morale": 0, "damage": 0, "leaks": 0, "provisions": 900, "guns": 0, "shot": 0, "sail": 0}
	var fleet := {"id": "t", "name": "T", "color": Color.WHITE, "ships": [ship], "port_id": "", "anchor": Vector2(target["water"]), "lane": [Vector2(target["water"]), Vector2(target["water"])], "dest_id": str(target["id"]), "segment": 0, "segment_progress": 0, "wind": 1.0}
	world.fleets.append(fleet)
	world._arrive(fleet)
	if str(fleet["port_id"]) != "" or str(fleet.get("entry_refused", "")) != str(target["id"]):
		failed.append("the closed port let the fleet in")
	var seen: Array = world.in_sight(fleet)
	if seen.is_empty() or bool(seen[0]["hostile"]):
		failed.append("a port at peace can be attacked: %s" % str(seen))
	Diplomacy.send(world, "player", str(target["owner"]), "peace", true)
	Diplomacy.deliver(world)
	seen = world.in_sight(fleet)
	if seen.is_empty() or not bool(seen[0]["hostile"]):
		failed.append("a closed port without peace cannot be attacked")
	print("CLOSED PORT " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

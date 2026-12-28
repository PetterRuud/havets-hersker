extends SceneTree

## SeaBattle.picture_paths: what is queued for decoding while a battle's intro box stands is what the
## battle then draws: the sea BattleSim.setup chooses for the place, both sides' ship albums, the
## fort's sheet at a port, and the sheets every fight shows, all of them pictures that exist.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var sea: Control = preload("res://src/view/battle/sea_battle.gd").new()
	var bib := "res://assets/battle/"
	var seas := {}
	for index in [0, 5, 11, 17]:
		var port: Dictionary = world.ports[index % world.ports.size()]
		var at := Vector2(port.get("water", port["map"]))
		for at_port in [false, true]:
			var ours := {"id": "fleet-9", "name": "Ours", "port_id": "", "lane": [], "anchor": at, "ships": [{"type": "fluyt", "crew": 40, "guns": 6, "gun_type": 1, "shot": 60, "provisions": 800, "cargo": {}}]}
			var raider := {"id": "spain-r", "owner": "spain", "name": "Armada", "role": 3, "port_id": "", "lane": [], "anchor": at, "ships": [{"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "provisions": 4000, "cargo": {}}]}
			var held := port.duplicate(true)
			held["owner"] = "player"
			var entry := {"owner": "spain", "fleet": raider, "port": held} if at_port else {"owner": "spain", "fleet": raider, "target": ours, "target_owner": "player"}
			var paths: Array = sea.picture_paths(world, entry)
			var battle := world.begin_battle(entry)
			var album := bib + "back/%s.png" % str(battle.level.get("album", "")).get_file().get_basename().to_lower()
			seas[album] = true
			if paths.is_empty() or paths[0] != album:
				failed.append("%s %s: queued %s, fought on %s" % [port.get("id"), "port" if at_port else "sea", paths[0] if not paths.is_empty() else "nothing", album])
			for owner: String in ["spain", "player"]:
				if not (bib + "ships_%d.png" % Balance.nation_index(owner)) in paths:
					failed.append("no album for %s" % owner)
			if (bib + "fort.png" in paths) != at_port:
				failed.append("fort sheet %s at %s" % [bib + "fort.png" in paths, "a port" if at_port else "sea"])
			for path: String in paths:
				if not ResourceLoader.exists(path):
					failed.append("no picture %s" % path)
	if seas.size() < 2:
		failed.append("every place had the same sea: %s" % [seas.keys()])
	sea.free()
	print("BATTLE PICTURES " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

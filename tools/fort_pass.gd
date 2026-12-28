extends SceneTree

## A brig sails straight past a fort (Dublin's 225 men, 15 cannons, 999 shot) at a set distance,
## at its own pace with no wind (BattleSim._pixel_steps), firing back as it can (10 guns, 50 shot). Prints, by distance in cells (30 px), the
## volleys fired, those that struck, and the brig's damage and crew lost, over a number of seeds.
## Run: Godot --headless --path . -s tools/fort_pass.gd

func _initialize() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	for cells in [2, 3, 4, 5, 6, 7, 8]:
		var fired := 0
		var struck := 0
		var damage := 0
		var lost := 0
		var out := 0
		for seed in 10:
			var world := World.new()
			world.load_campaign("res://src/data/campaign.json")
			world.apply_chart(charts[0])
			world.rng.seed = seed + 7
			var port: Dictionary = world.ports[0]
			port["owner"] = "spain"
			port["fort_level"] = 15
			port["fort_garrison"] = 225
			port["fort_cannons"] = 15
			port["fort_shot"] = 999
			port["fort_damage"] = 0
			port["fort_morale"] = 0
			port["fort_gun_type"] = 2
			var ship := {"type": "brig", "name": "Test", "crew": 60, "guns": 10, "gun_type": 2, "shot": 50, "provisions": 500, "morale": 0, "damage": 0, "leaks": 0}
			var battle := BattleSim.setup(world, {"ships": [ship]}, "player", {}, "spain", port)
			battle.kraken_battle = false
			battle.wind = 0
			# The tool sails the brig itself; left to its side's controller it would sail for the fort.
			battle.auto_sides = [false, true]
			var fort: Dictionary = {}
			var brig: Dictionary = {}
			var fort_index := -1
			for index in battle.units.size():
				var unit: Dictionary = battle.units[index]
				if bool(unit["fort"]):
					fort = unit
					fort_index = index
				else:
					brig = unit
			var centre: Vector2 = fort["pos"]
			# Kept on the field: past its edge cell_at holds the last column, and a ship there is never missed.
			var pos := Vector2(maxf(centre.x - 300.0, 15.0), centre.y + cells * 30)
			var period := battle.pixel_time(ship, 2)
			while pos.x < minf(centre.x + 300.0, 660.0) and not battle.out_of_fight(brig) and battle.result == -1:
				battle.tick()
				pos.x += battle._pixel_steps(brig, period, 1)
				brig["pos"] = pos
				for event in battle.events:
					if int(event.get("shooter", -1)) != fort_index:
						continue
					if str(event["kind"]) == "fire":
						fired += 1
					elif str(event["kind"]) == "land" and int(event["hits"]) > 0:
						struck += 1
				battle.events.clear()
			damage += int(ship["damage"])
			lost += 60 - int(ship["crew"])
			out += 1 if battle.out_of_fight(brig) else 0
		print("%d cells: %d volleys, %d struck, damage %d, crew lost %d, out %d (10 runs)" % [cells, fired, struck, damage, lost, out])
	quit(0)

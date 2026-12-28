extends SceneTree

## The real fight of 2026-11-09 set again in the remake: Flåte I's fluyt (77 men, 12 cannons, 288
## shot) against Dublin's fort (225 men, 15 cannons, 999 shot), the fluyt sailing in and holding.
## Prints the battle clock when the fluyt is out, over a number of seeds.
## Run: Godot --headless --path . -s tools/fort_fight.gd

func _initialize() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var times := []
	for seed in 8:
		var world := World.new()
		world.load_campaign("res://src/data/campaign.json")
		world.apply_chart(charts[0])
		seed(seed + 11)
		world.rng.seed = seed + 11
		var port: Dictionary = world.ports[0]
		port["owner"] = "spain"
		port["fort_level"] = 15
		port["fort_garrison"] = 225
		port["fort_cannons"] = 15
		port["fort_shot"] = 999
		port["fort_damage"] = 0
		var ship := {"type": "fluyt", "name": "Axe", "crew": 77, "guns": 12, "gun_type": 2, "shot": 288, "provisions": 1078, "morale": 0, "damage": 0, "leaks": 0}
		var battle := BattleSim.setup(world, {"ships": [ship]}, "player", {}, "spain", port)
		battle.kraken_battle = false
		var out := -1
		var first_hit := -1
		var far := 0.0
		for step in 20000:
			battle.tick()
			if first_hit < 0 and int(ship.get("damage", 0)) > 0:
				first_hit = battle.clock
				for unit in battle.units:
					if bool(unit["fort"]):
						for other in battle.units:
							if not bool(other["fort"]):
								far = Vector2(unit["pos"]).distance_to(other["pos"])
			for unit in battle.units:
				if not bool(unit["fort"]) and int(unit["side"]) == 0 and battle.out_of_fight(unit) and out < 0:
					out = battle.clock
			if battle.result != -1 or out >= 0:
				break
		times.append([first_hit, out, out - first_hit, roundi(far)])
	print("first hit, out, out - first hit (clock, 84 a second), distance at first hit: ", times)
	quit(0)

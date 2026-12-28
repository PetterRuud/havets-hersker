extends SceneTree

## 1.3 reads an order for its offer (0xee44e..0xee482) and stores LOHNGELD x (the cursor's rank + 1),
## held to 0..99999999, at +0x2f. A rank gained while the order runs does not raise the pay.

var failed: Array = []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _initialize() -> void:
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 4})
	var missions: Missions = world.missions
	missions.rank = 2
	var offered: Dictionary = {}
	for id in range(1, missions.catalog.size() + 1):
		var mission: Dictionary = missions._by_id.get(id, {})
		if mission.is_empty() or int(mission.get("reward_gold", 0)) <= 0:
			continue
		missions.reset()
		missions.rank = 2
		if missions.offer(world, id):
			offered = mission
			break
	_check(not offered.is_empty(), "no order with a pay could be offered")
	if not offered.is_empty():
		var base := int(offered["reward_gold"])
		_check(missions.reward_gold(offered) == base * 3, "the pay is not LOHNGELD x (rank + 1): %d of %d" % [missions.reward_gold(offered), base])
		missions.rank = 5
		_check(missions.reward_gold(offered) == base * 3, "a rank gained after the offer raised the pay: %d" % missions.reward_gold(offered))
		var again := World.new()
		var err := SaveGame.apply_bytes(again, charts, SaveGame.to_bytes(world))
		_check(err == "" and again.missions.offer_pay == base * 3, "the offer's pay did not come through a save: %s %d" % [err, again.missions.offer_pay])
		missions.reset()
		_check(missions.offer_pay == -1 and missions.reward_gold(offered) == base * 6, "with no offer the pay is not at the rank now")

	print("OFFER_PAY " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

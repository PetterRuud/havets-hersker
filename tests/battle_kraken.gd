extends SceneTree

# FUN_00040cb0 at 0x40d6a: in a kraken battle one ship on the film's diagonal may be taken, its
# leaks go to the limit and, when the battle is shown, it goes down under BFUN chunk 4.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var failed := []
	var battle := BattleSim.new()
	battle.world = world
	battle.level = BattleSim.levels()[7]
	battle.shown = true
	var ship := {"type": "brig", "damage": 0, "leaks": 0, "crew": 40, "morale": 0}
	var unit := {"fort": false, "state": BattleSim.FIGHTING, "ship": ship, "pos": Vector2(100, 100), "heading": 12, "kraken_at": BattleSim.KRAKEN_STEP}
	# 1.3 0x48f57: a fight with no human side never has the kraken.
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	for _try in 300:
		var unseen := BattleSim.setup(world, {"ships": [ship.duplicate()]}, "spain", {"ships": [ship.duplicate()]}, "france")
		if unseen.kraken_battle:
			failed.append("an unseen fight had the kraken")
			break
	# Not a kraken battle: nothing happens however long it lasts.
	battle.clock = 50000
	for step in 100:
		battle._status(unit)
	if int(unit["state"]) != BattleSim.FIGHTING or int(ship["leaks"]) != 0:
		failed.append("a plain battle took a ship")
	# A ship off the diagonal is never taken.
	battle.kraken_battle = true
	unit["heading"] = 6
	unit["kraken_at"] = BattleSim.KRAKEN_STEP
	for step in 200:
		battle.clock = BattleSim.KRAKEN_STEP * (step + 1)
		battle._status(unit)
	if int(unit["state"]) != BattleSim.FIGHTING:
		failed.append("heading 6 was taken")
	# A ship under way to its next cell (byte +1 = 4, 0x40d90) is never taken.
	unit["heading"] = 12
	unit["path"] = [5]
	for step in 1000:
		battle.clock = BattleSim.KRAKEN_STEP * (step + 1)
		battle._status(unit)
	if int(unit["state"]) != BattleSim.FIGHTING or battle.kraken_done:
		failed.append("a ship under way was taken")
	unit["path"] = []
	# On the diagonal it is taken within a few hundred tries, sinks under the film, and once only.
	for step in 2000:
		battle.clock = BattleSim.KRAKEN_STEP * (step + 201)
		battle._status(unit)
		if int(unit["state"]) != BattleSim.FIGHTING:
			break
	if int(unit["state"]) != BattleSim.SUNK or not unit.has("kraken") or not battle.kraken_done:
		failed.append("the kraken did not take it: state %d" % int(unit["state"]))
	if int(ship["leaks"]) != int(battle._spec(ship).get("leak_max", 1)):
		failed.append("leaks %d" % int(ship["leaks"]))
	var other := {"fort": false, "state": BattleSim.FIGHTING, "ship": ship.duplicate(), "pos": Vector2(200, 100), "heading": 12, "kraken_at": BattleSim.KRAKEN_STEP}
	(other["ship"] as Dictionary)["leaks"] = 0
	for step in 500:
		battle.clock += BattleSim.KRAKEN_STEP
		battle._status(other)
	if int(other["state"]) != BattleSim.FIGHTING:
		failed.append("a second ship was taken")
	# Unseen, the ship sinks the ordinary way.
	battle.shown = false
	battle.kraken_done = false
	var unseen := {"fort": false, "state": BattleSim.FIGHTING, "ship": {"type": "brig", "damage": 0, "leaks": 0, "crew": 40, "morale": 0}, "pos": Vector2(100, 100), "heading": 0, "kraken_at": BattleSim.KRAKEN_STEP}
	for step in 2000:
		battle.clock += BattleSim.KRAKEN_STEP
		battle._status(unseen)
		if int(unseen["state"]) != BattleSim.FIGHTING:
			break
	if int(unseen["state"]) != BattleSim.SINKING or unseen.has("kraken"):
		failed.append("unseen state %d" % int(unseen["state"]))
	print("BATTLE KRAKEN OK" if failed.is_empty() else "BATTLE KRAKEN FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

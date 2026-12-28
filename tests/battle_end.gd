extends SceneTree

# FUN_0002a620, FUN_00041d60 and 0x38216: a sinking ship counts until its timer ends, and a result
# leaves the fight only after the closing time, at the start speed.
func _ship() -> Dictionary:
	return {"type": "brig", "name": "Test", "crew": 40, "guns": 0, "gun_type": 1, "shot": 0, "damage": 0, "leaks": 0, "morale": 50, "provisions": 100, "cargo": {}}


# As the real attack on Færøyene: seven wrecks and one sunk leave, two ships stay, the port changes
# hands closed, and the ruin leaves the sea view.
func _won_attack(world: World, failed: Array) -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var port: Dictionary = world.ports[0]
	port["owner"] = "spain"
	port["closed"] = true
	port["fort_level"] = 14
	port["fort_cannons"] = 14
	port["fort_garrison"] = 210
	port["fort_shot"] = 999
	port["fort_morale"] = 50
	port["fort_damage"] = 0
	var ships := []
	for n in 10:
		ships.append(_ship())
	var fleet := {"name": "Flåte A", "ships": ships}
	var fight := BattleSim.setup(world, fleet, "player", {}, "spain", port)
	fight.auto_sides[0] = false
	fight.auto_sides[1] = false
	var leak_max := int(world.ships["brig"].get("leak_max", 1))
	for n in 8:
		ships[n]["damage"] = 100
		ships[n]["leaks"] = leak_max if n == 7 else 0
	port["fort_damage"] = 99
	fight.tick()
	if fight.result != BattleSim.ATTACKER_WON:
		failed.append("the won attack's result %d" % fight.result)
	fight.result = BattleSim.ATTACKER_WON
	BattleOutcome.apply(world, fight)
	if ships.size() != 2:
		failed.append("%d ships stayed" % ships.size())
	if str(port["owner"]) != "player" or not bool(port["closed"]):
		failed.append("the port is %s closed %s" % [port["owner"], port["closed"]])
	if BattleSim.fort_stands(port) or int(port["fort_cannons"]) != 0:
		failed.append("the fort stands")
	var picture: Variant = load("res://src/view/map/fleet_view.gd").new()
	picture.show_port(world, port)
	if picture.fort_frame != Vector2i(-1, -1):
		failed.append("the ruin in the view: %s" % str(picture.fort_frame))
	picture.free()
	# A fleet in a berth looks out for nothing.
	var berthed := {"port_id": str(port["id"]), "ships": ships}
	if not world.in_sight(berthed).is_empty():
		failed.append("a berthed fleet looks out")


func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var failed := []
	var battle := BattleSim.setup(world, {"ships": [_ship()]}, "player", {"ships": [_ship()]}, "spain")
	battle.auto_sides[0] = false
	battle.auto_sides[1] = false
	battle.units[1]["ship"]["damage"] = 100
	battle.units[1]["ship"]["leaks"] = int(world.ships["brig"].get("leak_max", 1))
	battle.tick()
	var start := battle.clock
	if int(battle.units[1]["state"]) != BattleSim.SINKING:
		failed.append("not sinking: %d" % int(battle.units[1]["state"]))
	if battle.result != -1:
		failed.append("the result came as it began to sink")
	while battle.result == -1 and battle.clock < start + 200:
		battle.tick()
	if battle.result != BattleSim.ATTACKER_WON:
		failed.append("result %d" % battle.result)
	# The clock moves by a BIOS tick, 2 or 3 units at level 9, on one pass in SHOWN_PASSES.
	if battle.clock - start < BattleSim.SINK_TIME or battle.clock - start > BattleSim.SINK_TIME + 3:
		failed.append("sank in %d" % (battle.clock - start))
	var view: Variant = load("res://src/view/battle/sea_battle.gd").new()
	view.battle = battle
	view.speed = 20
	view._close_clock = 0
	battle.result = -1
	battle.clock -= BattleSim.CLOCK_STEP
	var done := [false]
	view.finished.connect(func(_b: BattleSim) -> void: done[0] = true)
	view._step_clock()
	if view.speed != view.start_speed() or view._close_clock != battle.clock + BattleSim.CLOSE_TIME:
		failed.append("closing not begun: %d %d" % [view.speed, view._close_clock])
	var close_at: int = view._close_clock
	var steps := 0
	while not done[0] and steps < 4000:
		view._step_clock()
		steps += 1
	if not done[0] or battle.clock < close_at or battle.clock > close_at + 3:
		failed.append("closed at %d, not %d, in %d passes" % [battle.clock, close_at, steps])
	view.free()
	_won_attack(world, failed)
	print("BATTLE END OK" if failed.is_empty() else "BATTLE END FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

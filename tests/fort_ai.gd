extends SceneTree

# FUN_001081b0 (computer forts), FUN_001275d0 (fort fit-out) and FUN_0012d9d0 (repair).
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var owner := "spain"
	var spain: Dictionary = world.nations[owner]
	var fort := {}
	for port in world.ports:
		if str(port["owner"]) == owner:
			fort = port
			break
	# A small fort with a budget: cannons up to the places and one place on order.
	fort["fort_level"] = 3
	fort["fort_ordered"] = 3
	fort["fort_cannons"] = 1
	fort["fort_shot"] = 0
	fort["fort_garrison"] = 0
	fort["fort_damage"] = 0
	fort["sailors"] = 500
	spain["gold"] = 500000
	spain["plan"] = {"forts": 2000000}
	for port in world.ports:
		if str(port["owner"]) == owner and port != fort:
			port["fort_ordered"] = int(port["fort_level"])
	var gold := int(spain["gold"])
	FortAI.run(world, owner)
	if int(fort["fort_gun_type"]) != 2:
		failed.append("gun type")
	if int(fort["fort_cannons"]) != 2:
		failed.append("cannons %d" % fort["fort_cannons"])
	if int(fort["fort_ordered"]) != 4:
		failed.append("ordered %d" % fort["fort_ordered"])
	# The fit-out: shot to 100 a cannon, garrison (men per gun + 5) per cannon, 45..800.
	var men := Balance.gun_crew(3)
	if int(fort["fort_shot"]) != 200 or int(fort["fort_garrison"]) != clampi((men + 5) * 2, 45, 800):
		failed.append("fit %d shot %d men" % [fort["fort_shot"], fort["fort_garrison"]])
	if int(spain["gold"]) >= gold:
		failed.append("nothing paid")
	# With no budget: no new place, but a small fort mans itself to 100.
	var other := {}
	for port in world.ports:
		if str(port["owner"]) == owner and port != fort:
			other = port
			break
	if not other.is_empty():
		other["fort_level"] = 2
		other["fort_ordered"] = 2
		other["fort_cannons"] = 0
		other["fort_garrison"] = 10
		other["sailors"] = 500
		spain["plan"] = {"forts": 0}
		FortAI.run(world, owner)
		if int(other["fort_ordered"]) != 2 or int(other["fort_garrison"]) < 100:
			failed.append("small fort %d %d" % [other["fort_ordered"], other["fort_garrison"]])
	# The repair: under repair it mends by r = ((100 / places) × w / 10 × 12 + 47) / 48.
	fort["fort_damage"] = 50
	fort["fort_repairing"] = true
	fort["fort_level"] = 4
	fort["population"] = 4000
	fort["fort_garrison"] = 60
	var w := clampi(((4000 / 100 + 60) >> 1) / 4, 10, 20)
	var r := ((100 / 4) * w / 10 * 12 + 47) / 48
	FortAI.repair_step(world)
	if int(fort["fort_damage"]) != 50 - r:
		failed.append("repair %d want %d" % [fort["fort_damage"], 50 - r])
	fort["fort_damage"] = 1
	FortAI.repair_step(world)
	if int(fort["fort_damage"]) != 0 or bool(fort["fort_repairing"]):
		failed.append("repair end")
	# Not under repair, a nation's damaged fort does not mend.
	fort["fort_damage"] = 30
	fort["fort_repairing"] = false
	FortAI.repair_step(world)
	if int(fort["fort_damage"]) != 30:
		failed.append("mended without repair")
	# FUN_00127880 charges the full repair price.
	spain["gold"] = 1000000
	var price := Planner.repair_price(world, fort, 100)
	FortAI.start_repair(world, owner, fort)
	if not bool(fort["fort_repairing"]) or int(spain["gold"]) != 1000000 - price:
		failed.append("start repair")
	# FUN_0012c5d0: the player's new place is fitted out while the gold passes 20000.
	var mine := {}
	for port in world.ports:
		if str(port["owner"]) == "player":
			mine = port
			break
	mine["fort_level"] = 2
	mine["fort_ordered"] = 3
	mine["fort_cannons"] = 0
	mine["fort_damage"] = 0
	world.gold = 100000
	world.advance_fort_construction()
	if int(mine["fort_level"]) != 3 or int(mine["fort_cannons"]) != 3:
		failed.append("player fit %d %d" % [mine["fort_level"], mine["fort_cannons"]])
	print("FORT AI " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

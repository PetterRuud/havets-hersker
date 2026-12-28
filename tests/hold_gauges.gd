extends SceneTree

# FUN_000b17c0's five gauges.
func _ship(type: String) -> Dictionary:
	return {"type": type, "name": "Test", "crew": 60, "guns": 0, "gun_type": 1, "shot": 0, "damage": 0, "leaks": 0, "morale": 50, "provisions": 0, "cargo": {}, "sail": 0}


func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var ship := _ship("fluyt")
	var fleet := {"ships": [ship], "port_id": "", "lane": [], "anchor": Vector2(100, 100)}
	var rows: Array = HoldBoard.rows(world, fleet)
	# Men and stores fill the hold though no goods are aboard.
	var empty_ship := float(rows[1][1])
	if empty_ship <= 0.0:
		failed.append("the load ignores the men")
	ship["provisions"] = 2000
	ship["shot"] = 500
	if float(HoldBoard.rows(world, fleet)[1][1]) <= empty_ship:
		failed.append("the load ignores the stores")
	if HoldBoard.rows(world, fleet)[1][2] != HoldBoard.Harbor.GAUGE_GREEN:
		failed.append("the load is red with room left")
	ship["provisions"] = 0
	ship["shot"] = 0
	# Full: not one more load fits, and the bar turns red.
	ship["cargo"] = {"grain": world.ship_goods_loads(ship)}
	var full: Array = HoldBoard.rows(world, fleet)[1]
	if full[2] != HoldBoard.Harbor.GAUGE_RED:
		failed.append("a full hold is not red")
	if float(full[1]) <= 0.5:
		failed.append("a full hold reads %s" % str(full[1]))
	ship["cargo"] = {}
	# Speed: the pace over the cap, without the wind; a ship that cannot sail stops it.
	var pace := world.calm_pace(fleet)
	var speed := float(HoldBoard.rows(world, fleet)[0][1])
	if pace <= 0.0 or absf(speed - pace / 12.0) > 0.001:
		failed.append("speed %.3f of pace %.3f" % [speed, pace])
	fleet["wind"] = 0.2
	if absf(float(HoldBoard.rows(world, fleet)[0][1]) - speed) > 0.001:
		failed.append("the wind moved the gauge")
	var idle := _ship("fluyt")
	idle["crew"] = 0
	fleet["ships"] = [ship, idle]
	if float(HoldBoard.rows(world, fleet)[0][1]) != 0.0:
		failed.append("a ship without men left speed")
	fleet["ships"] = [ship]
	# Damage and leaks.
	ship["damage"] = 50
	if absf(float(HoldBoard.rows(world, fleet)[2][1]) - 0.5) > 0.001:
		failed.append("damage %s" % str(HoldBoard.rows(world, fleet)[2][1]))
	# Repair: at sea by the hands, in a berth by the yard, and 0 with nothing to mend.
	var at_sea := float(HoldBoard.rows(world, fleet)[4][1])
	if at_sea <= 0.0 or at_sea > 8.0 / 24.0:
		failed.append("repair at sea %.3f" % at_sea)
	var yard: Dictionary = world.ports[0]
	yard["has_shipyard"] = true
	if world.repair_rate(ship, yard) != 24:
		failed.append("the yard's rate")
	yard["has_shipyard"] = false
	if world.repair_rate(ship, yard) != 16:
		failed.append("the berth's rate")
	ship["damage"] = 0
	if world.repair_rate(ship, yard) != 0:
		failed.append("a sound ship repairs")
	print("HOLD GAUGES OK" if failed.is_empty() else "HOLD GAUGES FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

extends SceneTree

## It needs nothing of the original's.

var failures: Array[String] = []


func _initialize() -> void:
	_run()
	if failures.is_empty():
		print("VOYAGE OK")
		quit(0)
	else:
		for failure in failures:
			print("FAIL: ", failure)
		quit(1)


func _run() -> void:
	var trader := World.new()
	trader.load_campaign("res://src/data/campaign.json")
	_expect(trader.gold == 100000, "starts with 100000 gold")
	_expect(str(trader.fleet_by_id("fleet-1")["port_id"]) == "home", "brig starts in the home port")

	var bought := Commands.BuyGood.new("fleet-1", "home", "grain", 20).apply(trader)
	_expect(bought == "", "buy grain at home: %s" % bought)
	# Seen on the real game: a hull with no crew stays in port.
	var brig: Dictionary = trader.fleet_by_id("fleet-1")["ships"][0]
	var crew_before := int(brig.get("crew", 0))
	brig["crew"] = 0
	Commands.SailToPort.new("fleet-1", "east").apply(trader)
	_expect(str(trader.fleet_by_id("fleet-1")["port_id"]) == "home", "an empty hull stays in port")
	trader.ships["brig"].merge({"crew_min": 10, "crew_max": 60, "leak_max": 4}, true)
	brig["crew"] = maxi(crew_before, 20)
	var expected_days := trader.voyage_days("fleet-1", "east")
	var sailed := Commands.SailToPort.new("fleet-1", "east").apply(trader)
	_expect(sailed == "", "sail for the east port: %s" % sailed)
	_expect(trader.days_remaining("fleet-1") == expected_days, "days remaining match the passage")
	var arrived := false
	var counted := 0
	for _step in 600:
		counted += 1
		var events := trader.tick_step()
		for event in events:
			if str(event["fleet_id"]) == "fleet-1" and str(event["port_id"]) == "east":
				arrived = true
		if arrived:
			break
	_expect(arrived, "fleet reaches Ostervik")
	var days := ceili(counted * 30.0 / Balance.ROUND_STEPS)
	_expect(absi(days - expected_days) <= 1, "the passage takes %d days, the chart said %d" % [days, expected_days])
	var sold := Commands.SellGood.new("fleet-1", "east", "grain", 20).apply(trader)
	_expect(sold == "", "sell grain in the east: %s" % sold)
	_expect(trader.cargo_amount(trader.fleet_by_id("fleet-1"), "grain") == 0, "hold is empty after the sale")
	_expect(trader.gold > 100000, "round trip increases gold to %d" % trader.gold)

	var home := trader.port_by_id("home")
	var grain_before := trader.build_cost("home", "grain")
	var timber_before := trader.build_cost("home", "timber")
	var free: int = home["plots"].count("")
	var fullness := float(maxi(0, 24 - free) ** 2) * 0.004347826 + 0.5
	var site := Balance.month_scale(int(trader.goods["grain"]["base_build_cost"]), trader.price_word, 400)
	_expect(grain_before == clampi(roundi(fullness * mini(site, 35000)), 0, 70000), "grain build cost follows FUN_000d1c90")
	var built := Commands.BuildFactory.new("home", 2, "grain").apply(trader)
	_expect(built == "", "build a grain factory: %s" % built)
	var grain_after := trader.build_cost("home", "grain")
	var timber_after := trader.build_cost("home", "timber")
	_expect(grain_after > grain_before, "grain build cost rises")
	_expect(timber_after > timber_before, "timber build cost rises with the same clearing")
	var burned := Commands.BurnFactory.new("home", 2).apply(trader)
	_expect(burned == "", "owner burns the new factory: %s" % burned)
	_expect(trader.build_cost("home", "grain") == grain_before, "grain cost falls back after the burn")
	_expect(trader.build_cost("home", "timber") == timber_before, "timber cost falls back after the burn")

	var east_plot := str(trader.port_by_id("east")["plots"][0])
	trader.port_by_id("east")["plot_owners"][0] = "neutral"
	var refused := Commands.BurnFactory.new("east", 0).apply(trader)
	_expect(refused != "", "neutral port refuses the burn")
	_expect(str(trader.port_by_id("east")["plots"][0]) == east_plot, "neutral factory stays standing")

	var foreign := Commands.BuildFactory.new("home", 3, "cloth").apply(trader)
	_expect(foreign != "", "a third good cannot be built")
	_expect(str(trader.port_by_id("home")["plots"][3]) == "", "refused build leaves the clearing empty")

	var empty := Balance.ship_speed(100.0, 1.0, 0, 40)
	var full := Balance.ship_speed(100.0, 1.0, 40, 40)
	_expect(full < empty, "a full hold is slower than an empty one")
	_expect(is_equal_approx(full, empty * 0.6), "full hold applies the cargo penalty")
	_plan_then_go()


func _plan_then_go() -> void:
	var trader := World.new()
	trader.load_campaign("res://src/data/campaign.json")
	# The test campaign has no other nation, so the world goal would end the game at the human's
	# round end (1.3 0x8f200 at 0x8f671), before the month turns.
	trader.goal = Balance.GOAL_PORTS
	trader.goal_ports = 999
	var second: Dictionary = trader.fleet_by_id("fleet-1").duplicate(true)
	second["id"] = "fleet-2"
	second["name"] = "Fleet 2"
	second["order"] = {}
	trader.fleets.append(second)
	var traded := Commands.BuyGood.new("fleet-1", "home", "grain", 1).apply(trader)
	_expect(traded == "" and trader.step_in_round == 1 and trader.month == 1, "port trade does not spend a day")
	var east: Dictionary = trader.lane_between("home", "east")
	var south: Dictionary = trader.lane_between("home", "south")
	var first := Commands.PlanCourse.new("fleet-1", east["points"], "east", float(east["wind"])).apply(trader)
	var other := Commands.PlanCourse.new("fleet-2", south["points"], "south", float(south["wind"])).apply(trader)
	_expect(first == "" and other == "", "each fleet can be given a course")
	_expect(str(trader.fleet_by_id("fleet-1")["port_id"]) == "home", "planning leaves the fleet in port")
	_expect(str(trader.fleet_by_id("fleet-2")["port_id"]) == "home", "the second fleet stays in port too")
	_expect(trader.order_days("fleet-1") == trader.voyage_days("fleet-1", "east"), "the planned passage matches the chart")
	_expect(trader.paused, "time waits for the wheel")
	trader.apply_orders()
	_expect(str(trader.fleet_by_id("fleet-1")["port_id"]) == "", "the first fleet leaves when the clock runs")
	_expect(str(trader.fleet_by_id("fleet-2")["port_id"]) == "", "the second fleet leaves when the clock runs")
	var changed := Commands.PlanCourse.new("fleet-1", east["points"], "east", 1.0).apply(trader)
	_expect(changed == "", "a new route may be set at any time: %s" % changed)
	for _step in Balance.ROUND_STEPS:
		trader.tick_step()
	_expect(trader.month == 2 and trader.step_in_round == 1, "64 steps carry the date into the next month")
	_expect_open_water_arrival()


func _expect_open_water_arrival() -> void:
	var trader := World.new()
	trader.load_campaign("res://src/data/campaign.json")
	var start := trader.fleet_position(trader.fleet_by_id("fleet-1"))
	var planned := Commands.PlanCourse.new("fleet-1", [start, start + Vector2(10, 0)], "", 1.0).apply(trader)
	_expect(planned == "", "a short sea course can be planned: %s" % planned)
	trader.apply_orders()
	var events: Array = []
	for _step in 8:
		events = trader.tick_step()
		if not events.is_empty():
			break
	_expect(events.size() == 1, "reaching open water is reported")
	_expect(str(events[0]["fleet_id"]) == "fleet-1" and str(events[0]["port_id"]) == "", "an open-water arrival has no harbor")
	_expect_waypoints()


func _expect_waypoints() -> void:
	var trader := World.new()
	trader.load_campaign("res://src/data/campaign.json")
	var start := trader.fleet_position(trader.fleet_by_id("fleet-1"))
	var bend := start + Vector2(0, 200)
	var end := start + Vector2(200, 200)
	var direct := Commands.PlanCourse.new("fleet-1", [start, end], "", 1.0, true).apply(trader)
	var direct_days := trader.order_days("fleet-1")
	var via := Commands.PlanCourse.new("fleet-1", [start, bend, end], "", 1.0, false).apply(trader)
	_expect(direct == "" and via == "", "a route can bend through a waypoint")
	_expect(trader.order_days("fleet-1") > direct_days, "the waypoint makes the passage longer")
	_expect(str(trader.fleet_by_id("fleet-1")["port_id"]) == "home", "the waypoint stays a plan")
	_expect(Balance.week_count(7) == 1 and Balance.week_count(10) == 2, "arrival estimates are counted in weeks")
	var cleared := Commands.ClearCourse.new("fleet-1").apply(trader)
	_expect(cleared == "" and trader.order_days("fleet-1") == 0, "the route can be cleared before the month begins")
	_expect_harbor_fee()
	_expect_lookout()


func _expect_lookout() -> void:
	var trader := World.new()
	trader.load_campaign("res://src/data/campaign.json")
	trader.outfitting = true
	var fleet := trader.fleet_by_id("fleet-1")
	var target: Dictionary = trader.ports[trader.ports.size() - 1]
	var spot: Vector2 = target["map"]
	trader.discovered.clear()
	fleet["port_id"] = ""
	fleet["lane"] = []
	fleet["anchor"] = spot + Vector2(9, -3)
	trader._sight_ports(fleet)
	_expect(str(target["id"]) not in trader.discovered, "a harbor nine pixels off stays unseen")
	fleet["anchor"] = spot + Vector2(8, -8)
	trader._sight_ports(fleet)
	_expect(str(target["id"]) in trader.discovered, "the lookout sees a harbor within eight pixels each way")
	_expect_storm(trader, fleet)


func _expect_storm(trader: World, fleet: Dictionary) -> void:
	var ship: Dictionary = fleet["ships"][0]
	trader.prepare_ship(ship)
	trader.difficulty = 2
	ship["crew"] = 1000
	ship["damage"] = 0
	ship["leaks"] = 0
	# FUN_000d7540: open sea halves the global wind; a current with it and the storm zone add up.
	# The land and open-water terms (tests/local_wind.gd) are left out with no mask, and from
	# month 12 at this level the bounds are 0..16.
	trader.sea_cols = 80
	trader.sea_rows = 60
	trader.sea_cell = 8
	trader.sea_mask = ""
	trader.price_word = 12
	trader.currents = "8".repeat(80 * 60)
	trader.wind_dir = 0
	trader.wind_strength = 13
	trader.storm_zone = 6
	trader.calm_zone = 6
	fleet["anchor"] = Vector2(4, 4)
	_expect(trader.local_wind_strength(Vector2(4, 4)) == 6, "open sea halves the global wind")
	trader.wind_dir = 1
	# (9, 9) >> 1 = (4, 4): a length of 5.66, chopped (1.3 0x167da).
	_expect(trader.local_wind_strength(Vector2(4, 4)) == 5, "a diagonal wind takes three quarters on each axis")
	trader.wind_dir = 0
	trader.storm_zone = 0
	_expect(trader.local_wind_strength(Vector2(4, 4)) == 12, "the storm zone adds 6")
	trader._weather_step(fleet)
	_expect(not bool(fleet.get("storm", false)) and int(ship["damage"]) == 0, "wind below 14 is no storm")
	trader.currents[0] = "0"
	_expect(trader.local_wind_strength(Vector2(4, 4)) == 16, "a current with the wind lifts it to 16")
	trader.step_in_round = 2
	trader._weather_step(fleet)
	_expect(bool(fleet.get("storm", false)), "wind of 14 puts the fleet in a storm")
	trader.fleet_week(fleet)
	_expect(int(ship["crew"]) < 1000 or int(ship["damage"]) > 0 or (fleet["ships"] as Array).is_empty(), "the storm wears the ships in the week")
	_expect(Balance.SAILING_STEPS == Balance.ROUND_STEPS - 2, "a fleet sails all a round's steps but the first and last")
	ship["damage"] = 100
	(fleet["ships"] as Array).clear()
	(fleet["ships"] as Array).append(ship)
	trader.fleet_week(fleet)
	_expect((fleet["ships"] as Array).is_empty(), "a ship past 100 damage sinks")


func _expect_harbor_fee() -> void:
	var trader := World.new()
	trader.load_campaign("res://src/data/campaign.json")
	var fleet := trader.fleet_by_id("fleet-1")
	var home := trader.port_by_id(str(fleet["port_id"]))
	for _step in 15:
		Commands.SetHarborFee.new(str(home["id"]), 20).apply(trader)
	_expect(int(home["harbor_fee"]) == 200, "the harbor fee stops at ten steps of 20")
	home["owner"] = "neutral"
	_expect(trader.harbor_due(fleet, home) == 0, "a neutral harbor charges no fee")
	home["owner"] = "rival"
	var ships := (fleet["ships"] as Array).size()
	_expect(trader.harbor_due(fleet, home) == 200 * ships, "a rival harbor charges the fee per ship")
	trader.gold = 100000
	trader.fleet_week(fleet, true)
	_expect(trader.gold == 100000 - 200 * ships, "a berthed fleet pays the fee each week")
	trader.gold = 0
	trader.fleet_week(fleet, true)
	_expect(str(fleet["port_id"]) == "", "a fleet that cannot pay loses its berth")


func _expect(condition: bool, message: String) -> void:
	if condition:
		print("OK: ", message)
	else:
		failures.append(message)

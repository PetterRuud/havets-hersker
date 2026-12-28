extends SceneTree

## Issue #58: 1.3's fit (0xe9ed0) for a computer's ship: the surplus sales, the men paid off five at
## a time while the stores fall short of the order's weeks, and the hire back toward the target.

var failed: Array = []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _brig(crew: int, guns: int, shot: int, provisions: int) -> Dictionary:
	return {"type": "brig", "crew": crew, "guns": guns, "gun_type": 2, "shot": shot, "morale": 0, "provisions": provisions, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}


func _initialize() -> void:
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 4})
	Balance.time_fact = 1.0
	var owner := "spain"
	var nation: Dictionary = world.nations[owner]
	var port: Dictionary = world.ports[0]
	var least := Balance.crew_floor("brig")
	var most := Balance.crew_limit("brig", 0)
	_check(least == 10 and most == 60, "the brig's crew range is not 10..60: %d..%d" % [least, most])

	# The sales (step 3): 8 guns with 50 men serve 5 (0x14810), so 3 go back; the shot past 5 x 25;
	# the stores past the cap. The second crew target is 50, so nobody is paid off.
	var ship := _brig(50, 8, 300, 50 * 45)
	nation["gold"] = 0
	port["sailors"] = 100
	var pool := int(port.get("provision_pool", 0))
	FleetAI.fit_ship(world, owner, nation, port, ship, 18, 1)
	var food_back := 50 * 45 - int(ship["provisions"])
	_check(int(ship["guns"]) == 5 and int(ship["shot"]) == 125 and int(ship["crew"]) == 50, "the surplus was not sold: %s" % str(ship))
	var weeks := int(ship["provisions"]) / 50
	_check(weeks >= 20 and weeks <= 40 and food_back > 0, "the stores past the cap stayed: %d weeks" % weeks)
	_check(int(nation["gold"]) == 3 * Balance.gun_price(2) + 175 + food_back, "the sales were not paid back: %d" % int(nation["gold"]))
	_check(int(port["provision_pool"]) == pool + food_back, "the stores sold did not go to the port's pool")

	# The men paid off five at a time (steps 3, 5 and 6), traced by hand from 0xe9ed0. No guns, 40
	# men and no stores, no gold: 10 men go at the second target (30); 240 rations are bought (the
	# gold pays 250); then 5 men go and 125 rations come, 5 more and 80 rations, at 22 weeks of 18;
	# last, the hire back toward 40 men takes 2 for the 55 gold left.
	ship = _brig(40, 0, 0, 0)
	nation["gold"] = 0
	port["sailors"] = 100
	FleetAI.fit_ship(world, owner, nation, port, ship, 18, 1)
	_check(int(ship["crew"]) == 22 and int(ship["provisions"]) == 445 and int(nation["gold"]) == 5, "the paying off went otherwise: crew %d, provisions %d, gold %d" % [int(ship["crew"]), int(ship["provisions"]), int(nation["gold"])])
	_check(int(port["sailors"]) == 118, "the men paid off did not go to the port: %d" % int(port["sailors"]))

	# A computer's stores come whatever the port's pool holds (0xea810 raises it first).
	ship = _brig(40, 0, 0, 0)
	nation["gold"] = 100000
	port["provision_pool"] = 0
	FleetAI.fit_ship(world, owner, nation, port, ship, 18, 1)
	_check(int(ship["provisions"]) / maxi(1, int(ship["crew"])) >= 18, "a computer's stores waited on the pool: %s" % str(ship))

	# The pirates and orders 4 and 5 take the most men and pay nobody off at the second target.
	ship = _brig(60, 0, 0, 60 * 20)
	nation["gold"] = 100000
	port["sailors"] = 100
	FleetAI.fit_ship(world, owner, nation, port, ship, 12, FleetAI.ORDER_PIRACY)
	_check(int(ship["crew"]) == 60, "an order-5 ship paid men off: %d" % int(ship["crew"]))

	# A human with no order (the Ausruesten of Commands.AutoFit) skips the sales and the paying off.
	var stand_in := {"gold": 0}
	ship = _brig(60, 0, 300, 60 * 45)
	FleetAI.fit_ship(world, FleetAI.PLAYER, stand_in, port, ship, 18, 0)
	_check(int(ship["shot"]) == 300 and int(ship["crew"]) == 60 and int(ship["provisions"]) == 60 * 45, "a human's fit with no order sold or paid off: %s" % str(ship))

	# The fleet's fit shares the fleet out after (0xdbd80).
	var fleet := {"id": "fit", "owner": owner, "role": 1, "port_id": str(port["id"]), "ships": [_brig(60, 0, 0, 0), _brig(0, 0, 0, 0)]}
	nation["gold"] = 100000
	port["sailors"] = 1000
	FleetAI.fit_out(world, owner, fleet, port)
	_check(int(fleet["ships"][1]["crew"]) > 0, "the fleet was not fitted and shared out: %s" % str(fleet["ships"]))

	print("COMPUTER_FIT " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

extends SceneTree

## The trade chooser re-read in 1.3 (FUN_00010bd0, 0xe1aa0) and its helpers: the chopped powers and
## Scale (0x938a0), the cargo budget (0xdd6d0), the buying port's fill and stock (0x1219e0,
## 0x11ebf0), the cargo's sell port as the buying port's market (0x122173, 0x121ecb), the fallback
## purchase (0xd8c90) and the share-out after a purchase (0xd8c78), the refuge as the sell port
## (0xe23ee), a human's fleet with no stop (0xe20b5), and the chooser under way (0x8fc1d, 0xe1d73).

var world: World
var failed: Array = []


func _initialize() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world = World.new()
	world.load_campaign("res://src/data/campaign.json")
	world.apply_chart(charts[0])
	var owner := "france"
	var nation: Dictionary = world.nations[owner]
	nation["known"] = world.ports.map(func(port: Dictionary) -> String: return str(port["id"]))
	nation["fleets"] = []
	world.resentment[owner] = {}
	Diplomacy.sign_treaty(world, owner, "spain", "trade")
	var home := {}
	for port in world.ports:
		if str(port["owner"]) == owner:
			home = port
			break

	# F: 0x938a0 cuts a power and the Scale division toward zero. 10 ^ 1.1 = 12.59 and 7 ^ 1.5 =
	# 18.52 (rounded: 13 and 19); on a Scale of 8, 60 is 7 (7.5 rounded: 8).
	if FleetAI.chopped_power(10, 1.1) != 12 or FleetAI.chopped_power(7, 1.5) != 18:
		failed.append("powers %d %d" % [FleetAI.chopped_power(10, 1.1), FleetAI.chopped_power(7, 1.5)])
	Balance.map_scale = 8.0
	if Planner.route_least(60) != 7:
		failed.append("Scale %d" % Planner.route_least(60))
	Balance.map_scale = 1.0

	var made := str((home["produces"] as Array)[0])
	var sellers_all: Array = ["neutral", "player", "france", "spain", "portugal", "pirates"]

	# M: 0xdd6d0 counts the cargo of the trade fleets only (0xdd701).
	var trader := _fleet("m-t", Planner.ORDER_TRADE, home)
	var warship := _fleet("m-w", Planner.ORDER_WAR, home)
	world.add_cargo(trader, made, 5)
	world.add_cargo(warship, made, 7)
	nation["fleets"] = [trader, warship]
	nation["plan"] = {"trade_cargo": 100000}
	if Planner.cargo_value(world, warship) <= 0:
		failed.append("set-up: no cargo value")
	elif FleetAI.cargo_room(world, owner) != 100000 - Planner.cargo_value(world, trader):
		failed.append("cargo room %d" % FleetAI.cargo_room(world, owner))
	nation["fleets"] = []

	# O: 0x11ebf0 weighs the town's, the nation's and its trade partners' stock of both products,
	# not another nation's or the pirates'.
	var second := str((home["produces"] as Array)[1])
	for seller: String in sellers_all:
		for good_id in [made, second]:
			world.set_stock(home, seller, good_id, 0)
	world.set_stock(home, "neutral", made, 3)
	world.set_stock(home, owner, made, 4)
	world.set_stock(home, "spain", second, 5)
	world.set_stock(home, "portugal", made, 100)
	world.set_stock(home, "pirates", second, 50)
	if FleetAI.bound_stock(world, owner, home) != 12:
		failed.append("bound stock %d" % FleetAI.bound_stock(world, owner, home))

	# D: 0x121c4f..0x121d38 fills the hold from the own stock first, at the whole price, then the
	# town, then nations 3, 2, 1, 0 (a partner's stock only), each up to the hold left: 30 loads are
	# 10 own, 15 the town's and 5 of Spain's 20; Portugal's 50 count for nothing.
	var fill_case := _fill_case(owner, sellers_all)
	if fill_case.is_empty():
		failed.append("set-up: no port and market for the fill")
	else:
		var sells := int(fill_case["sells"])
		var expected := sells * 10 + 15 * (sells - int(fill_case["town"])) + 5 * (sells - int(fill_case["spain"]))
		var got := FleetAI.fill_profit(world, owner, fill_case["port"], fill_case["market"], str(fill_case["good"]), 30, 10000000)
		if got != expected:
			failed.append("fill %d, not %d" % [got, expected])
		# The budget / ask caps each seller, and the whole budget is offered to each.
		var room := int(fill_case["town"]) * 4
		var town_take := 4
		var spain_take := mini(20, mini(room / int(fill_case["spain"]), 30 - 10 - town_take))
		expected = sells * 10 + town_take * (sells - int(fill_case["town"])) + spain_take * (sells - int(fill_case["spain"]))
		got = FleetAI.fill_profit(world, owner, fill_case["port"], fill_case["market"], str(fill_case["good"]), 30, room)
		if got != expected:
			failed.append("fill on a budget %d, not %d" % [got, expected])

	# C: 0x122173 hands the route's sell port to FUN_00110700 as every product's market; with cargo
	# that sells nowhere the buying port's market becomes the sell port (0x121ecb) and the stop, so
	# the cargo stays aboard.
	nation["gold"] = 1000000
	nation["plan"] = {"trade_cargo": 1000000}
	var pair := _cargo_nowhere(owner)
	if pair.is_empty():
		failed.append("set-up: no two ports sharing a product")
	else:
		var keep: Array = nation["known"]
		nation["known"] = [str(pair["a"]["id"]), str(pair["b"]["id"])]
		var laden := _fleet("c", Planner.ORDER_TRADE, pair["a"])
		laden["sell_id"] = ""
		world.add_cargo(laden, str(pair["shared"]), 3)
		nation["fleets"] = [laden]
		var route := FleetAI.trade_route(world, owner, laden, pair["a"])
		if route[0] != pair["b"] or route[1] != pair["b"]:
			failed.append("cargo that sells nowhere: %s" % str(route.map(func(port: Dictionary) -> String: return str(port.get("id", "")))))
		nation["known"] = keep
		nation["fleets"] = []
	var bound := _fleet("c2", Planner.ORDER_TRADE, home)
	var market := FleetAI.best_market(world, owner, home, 0)
	world.set_stock(home, owner, made, 300)
	if market.is_empty():
		failed.append("set-up: no market for the home port's product")
	else:
		var pick := FleetAI.best_buy_port(world, owner, bound, FleetAI.reach(world, bound), market)
		if (pick[0] as Dictionary).is_empty() or pick[1] != market:
			failed.append("the given sell port is not the market: %s" % str((pick[1] as Dictionary).get("id", "")))

	# N: 0xd8c90 buys its own stock, then the town's, then nations 0..3 (partners only), within
	# min(gold, cargo budget): with gold for the town's 3, Spain's stock is left.
	for seller: String in sellers_all:
		world.set_stock(home, seller, made, 0)
	world.set_stock(home, owner, made, 2)
	world.set_stock(home, "neutral", made, 3)
	world.set_stock(home, "spain", made, 3)
	world.set_stock(home, "portugal", made, 3)
	var ask := world.unit_buy_price(home, made, owner, "neutral")
	nation["gold"] = ask * 3
	nation["plan"] = {"trade_cargo": 10000000}
	var buyer := _fleet("n", Planner.ORDER_TRADE, home)
	FleetAI.fallback_buy(world, owner, buyer, home, 0)
	if world.cargo_amount(buyer, made) != 5 or world.stock(home, "spain", made) != 3 or world.stock(home, "portugal", made) != 3 or int(nation["gold"]) != 0:
		failed.append("fallback bought %d, Spain kept %d, gold %d" % [world.cargo_amount(buyer, made), world.stock(home, "spain", made), nation["gold"]])

	# P: 0xd8bd0 loads only the fluyts and galleons when the fleet has any (0xd8c26..0xd8c3d), and
	# a purchase deals the goods alone again (0xd8c78, 0xebb70): the brig's men stay aboard it.
	var two := _fleet("p", Planner.ORDER_TRADE, home)
	var brig := FleetAI.new_ship(world, "brig", owner)
	brig["crew"] = 60
	brig["provisions"] = 0
	two["ships"].push_front(brig)
	var fluyt_room := world.free_cargo({"ships": [two["ships"][1]]})
	var fluyt_crew := int(two["ships"][1]["crew"])
	world.set_stock(home, owner, made, 1000)
	var loaded := FleetAI.load_good(world, owner, two, home, made, 1000000, owner)
	if loaded != fluyt_room or int(brig["crew"]) != 60 or int(two["ships"][1]["crew"]) != fluyt_crew or not (brig["cargo"] as Dictionary).is_empty():
		failed.append("purchase loaded %d of the fluyt's %d, brig crew %d cargo %s" % [loaded, fluyt_room, brig["crew"], brig["cargo"]])

	# Q: 0xeb9b0 deals the good with the most loads first to the roomiest ship, a fluyt with 30 tons
	# free before any other, and fills that ship before the next; what finds no room is lost.
	var deal := [FleetAI.new_ship(world, "brig", owner), FleetAI.new_ship(world, "fluyt", owner)]
	for ship: Dictionary in deal:
		ship["crew"] = 10
		ship["provisions"] = 0
	var room_fluyt := world.ship_goods_loads(deal[1])
	var room_brig := world.ship_goods_loads(deal[0])
	var goods_ids: Array = world.goods.keys()
	FleetAI.deal_goods(world, deal, {goods_ids[0]: room_fluyt + room_brig + 5})
	if int(deal[1]["cargo"].get(goods_ids[0], 0)) != room_fluyt or int(deal[0]["cargo"].get(goods_ids[0], 0)) != room_brig:
		failed.append("deal gave the fluyt %s of %d, the brig %s of %d" % [deal[1]["cargo"], room_fluyt, deal[0]["cargo"], room_brig])

	# K: 0xe23ee: with no route the refuge, the nearest own port, is written as the sell port, and the
	# care step that follows the chooser (0xe1470) lays the course there.
	nation["plan"] = {"trade_cargo": 0}
	nation["gold"] = 0
	var near := {}
	var nearest := 600
	for port in world.ports:
		if str(port["owner"]) == "neutral" and world.sea_distance(str(home["id"]), str(port["id"])) < nearest:
			nearest = world.sea_distance(str(home["id"]), str(port["id"]))
			near = port
	var idle := _fleet("k", Planner.ORDER_TRADE, home)
	idle["port_id"] = str(near.get("id", ""))
	for good_id in (near.get("produces", []) as Array):
		world.set_stock(near, owner, str(good_id), 0)
	nation["fleets"] = [idle]
	FleetAI.trade_turn(world, owner, idle)
	if str(idle.get("dest_id", "")) != "":
		failed.append("the trade chooser laid the refuge's course itself")
	FleetAI.care_step(world, owner, idle)
	if str(idle.get("sell_id", "")) != str(home["id"]) or str(idle.get("dest_id", "")) != str(home["id"]):
		failed.append("refuge: sell %s, course %s" % [idle.get("sell_id", ""), idle.get("dest_id", "")])
	nation["fleets"] = []

	# Q: 0xe20b5..0xe211f: a human's trade fleet with no stop takes the first product with a market
	# and sails to that market, which is its sell port.
	var human := {"gold": 0, "known": nation["known"], "fleets": [], "treaties": {}, "human": true, "plan": {"trade_cargo": 0}}
	world.nations[FleetAI.PLAYER] = human
	var asked := _human_case()
	if asked.is_empty():
		failed.append("set-up: no port for the human's fleet")
	else:
		var mine := _fleet("q", Planner.ORDER_TRADE, asked["port"])
		mine["owner"] = FleetAI.PLAYER
		human["fleets"] = [mine]
		FleetAI.trade_turn(world, FleetAI.PLAYER, mine)
		var goal := str(asked["market"]["id"])
		if str(mine.get("sell_id", "")) != goal or str(mine.get("dest_id", "")) != goal:
			failed.append("human with no stop: sell %s, course %s, not %s" % [mine.get("sell_id", ""), mine.get("dest_id", ""), goal])
	world.nations.erase(FleetAI.PLAYER)

	# I: 0x8fc1d runs the chooser under way, and 0xe1d73..0xe1dd9 stop a course whose sell port has
	# closed. A course to an open port goes on.
	nation["plan"] = {"trade_cargo": 0}
	var target := {}
	var open_target := {}
	for port in world.ports:
		if port != home and str(port["owner"]) == "neutral" and not bool(port.get("closed", false)) and world.sea_distance(str(home["id"]), str(port["id"])) < 400:
			if target.is_empty():
				target = port
			elif open_target.is_empty():
				open_target = port
	if target.is_empty() or open_target.is_empty():
		failed.append("set-up: no ports to sail to")
	else:
		var sailing := _fleet("i", Planner.ORDER_TRADE, home)
		var going := _fleet("i2", Planner.ORDER_TRADE, home)
		nation["fleets"] = [sailing, going]
		if not FleetAI.set_course(world, sailing, target) or not FleetAI.set_course(world, going, open_target):
			failed.append("set-up: no course")
		sailing["sell_id"] = str(target["id"])
		going["sell_id"] = str(open_target["id"])
		target["owner"] = "portugal"
		target["closed"] = true
		world.round_done.clear()
		world.step_roster.clear()
		FleetAI.sail_step(world, owner)
		if str(sailing.get("sell_id", "")) == str(target["id"]) or str(sailing.get("dest_id", "")) == str(target["id"]):
			failed.append("a closed sell port kept the course")
		if str(going.get("dest_id", "")) != str(open_target["id"]) or str(going.get("sell_id", "")) != str(open_target["id"]):
			failed.append("a course to an open port was dropped")
		# S: 0x8fd24: a human's trade fleet under way runs its chooser after the move, and a sell
		# port it may no longer enter stops its course (0xe1d73).
		var mine := _fleet("s", Planner.ORDER_TRADE, home)
		mine.erase("owner")
		mine["task"] = Planner.ORDER_TRADE
		FleetAI.set_course(world, mine, target)
		mine["sell_id"] = str(target["id"])
		world.fleets = [mine]
		world.discovered = world.ports.map(func(port: Dictionary) -> String: return str(port["id"]))
		if not world.treaties.has("player"):
			world.treaties["player"] = {"trade": [], "peace": [], "coop": []}
		FleetAI.player_orders(world)
		if str(mine.get("sell_id", "")) == str(target["id"]) or str(mine.get("dest_id", "")) == str(target["id"]):
			failed.append("a human's fleet under way kept a closed sell port")
		# 0xf4e50..0xf4e6d: a course set by hand clears the port the fleet was bound to.
		mine["port_id"] = str(home["id"])
		mine["sell_id"] = str(open_target["id"])
		mine["order"] = {"points": world.sea_route(Vector2(home["water"]), open_target), "dest_id": str(open_target["id"]), "wind": 1.0}
		world.apply_orders()
		if mine.has("sell_id") or (mine.get("lane", []) as Array).size() < 2:
			failed.append("a course set by hand kept the sell port %s" % mine.get("sell_id", ""))
		world.fleets = []
		target["owner"] = "neutral"
		target["closed"] = false
	# R: 0x8fc15: the choosers and the care step run in phase 0, before the move (phase 1), so an
	# explorer stopped at sea, off any port's point, sails in the step its chooser sends it off.
	var known_all: Array = nation["known"]
	nation["known"] = [str(home["id"])]
	var scout := _fleet("r", Planner.ORDER_EXPLORE, home)
	scout["port_id"] = ""
	scout["anchor"] = _open_water(home)
	nation["fleets"] = [scout]
	world.round_done.clear()
	world.step_roster.clear()
	FleetAI.sail_step(world, owner)
	if (scout.get("lane", []) as Array).size() < 2:
		failed.append("set-up: the explorer found no course")
	elif not scout.has("move_left"):
		# The move counter (+0x251, World._moves_due) runs only in the move phase.
		failed.append("the explorer chose and did not sail in the same step")
	nation["known"] = known_all
	print("TRADE CHOOSER " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


## The centre of an open sea cell next to the port's, on no port's point.
func _open_water(port: Dictionary) -> Vector2:
	var cell := world._sea_cell(Vector2(port["water"]))
	for dx in range(-1, 2):
		for dy in range(-1, 2):
			var next := cell + Vector2i(dx, dy)
			if next == cell or not world._sea_open(next):
				continue
			var centre := world._cell_center(next)
			var taken := false
			for other in world.ports:
				if world._on_point(other, Vector2i(centre.floor())):
					taken = true
			if not taken:
				return centre
	return Vector2(port["water"])


func _fleet(id: String, role: int, port: Dictionary) -> Dictionary:
	var ship := FleetAI.new_ship(world, "fluyt", "france")
	var spec: Dictionary = world.ships["fluyt"]
	# A fluyt with 30 men and 30 weeks' stores has room for about 8 loads.
	ship["crew"] = maxi(30, int(spec.get("crew_min", 10)) * 2)
	ship["provisions"] = int(ship["crew"]) * 30
	ship["morale"] = 0
	return {"id": id, "owner": "france", "name": id, "role": role, "port_id": str(port.get("id", "")), "dest_id": "", "lane": [], "ships": [ship]}


## A port, one of its products and a market where the town's and Spain's asks both leave a margin
## past the least, with the stocks of the fill test set.
func _fill_case(owner: String, sellers_all: Array) -> Dictionary:
	var least := Planner.unit_least(world, owner)
	for port in world.ports:
		for good_id in (port.get("produces", []) as Array).slice(0, 2):
			for seller: String in sellers_all:
				world.set_stock(port, seller, str(good_id), 0)
			world.set_stock(port, owner, str(good_id), 10)
			world.set_stock(port, "neutral", str(good_id), 15)
			world.set_stock(port, "spain", str(good_id), 20)
			world.set_stock(port, "portugal", str(good_id), 50)
			var town := world.unit_buy_price(port, str(good_id), owner, "neutral")
			var spain := world.unit_buy_price(port, str(good_id), owner, "spain")
			var portugal := world.unit_buy_price(port, str(good_id), owner, "portugal")
			for market in world.ports:
				var sells := world.unit_sell_price(market, str(good_id), owner)
				if town > 0 and spain > 0 and sells - maxi(maxi(town, spain), portugal) > least:
					return {"port": port, "good": str(good_id), "market": market, "sells": sells, "town": town, "spain": spain}
	return {}


## Two ports under 600 apart that make the same good, where the first's other product sells at the
## second; the nation's own stock of it is set, the second's stocks emptied.
func _cargo_nowhere(owner: String) -> Dictionary:
	for a in world.ports:
		var made_a: Array = (a.get("produces", []) as Array).slice(0, 2)
		if not FleetAI.may_enter(a, owner, world.nations[owner]):
			continue
		for b in world.ports:
			if a == b or world.sea_distance(str(a["id"]), str(b["id"])) >= 600 or not FleetAI.may_enter(b, owner, world.nations[owner]):
				continue
			var made_b: Array = (b.get("produces", []) as Array).slice(0, 2)
			for shared in made_a:
				if shared not in made_b:
					continue
				for other in made_a:
					if other == shared or world.unit_sell_price(b, str(other), owner) <= 0:
						continue
					for seller in ["neutral", "player", "france", "spain", "portugal", "pirates"]:
						for good_id in made_b:
							world.set_stock(b, seller, str(good_id), 0)
					world.set_stock(a, owner, str(other), 300)
					return {"a": a, "b": b, "shared": shared}
	return {}


## A port where the human holds nothing and whose first product's market is not the refuge.
func _human_case() -> Dictionary:
	for port in world.ports:
		for slot in 2:
			var market := FleetAI.best_market(world, FleetAI.PLAYER, port, slot)
			if market.is_empty():
				continue
			for good_id in (port.get("produces", []) as Array).slice(0, 2):
				world.set_stock(port, FleetAI.PLAYER, str(good_id), 0)
			var probe := _fleet("probe", Planner.ORDER_TRADE, port)
			var fill := FleetAI.reach(world, probe)
			var refuge := FleetAI.nearest_own(world, FleetAI.PLAYER, probe, fill)
			if refuge.is_empty():
				refuge = FleetAI.nearest_open(world, FleetAI.PLAYER, probe, fill)
			if refuge != market:
				return {"port": port, "market": market}
			break
	return {}

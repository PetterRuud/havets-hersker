extends SceneTree

## The harbor actions: buying a yard, repairing a fort, selling a ship.
func _initialize() -> void:
	var failed := []
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 2})
	var port: Dictionary = world.ports[0]
	port["owner"] = "player"
	port["has_shipyard"] = false
	world.gold = 10
	if Commands.BuyYard.new(str(port["id"])).apply(world) == "":
		failed.append("yard with no gold")
	world.gold = 200000
	var price := Planner.yard_price(world, port)
	if Commands.BuyYard.new(str(port["id"])).apply(world) != "" or not bool(port["has_shipyard"]) or world.gold != 200000 - price:
		failed.append("yard")
	if Commands.BuyYard.new(str(port["id"])).apply(world) == "":
		failed.append("a second yard")
	# Fort repair.
	port["fort_level"] = 4
	port["fort_damage"] = 40
	port["fort_repairing"] = false
	var cost := Planner.repair_price(world, port, 100)
	var before := world.gold
	if Commands.AdjustFort.new(str(port["id"]), "repair", 1).apply(world) != "" or not bool(port["fort_repairing"]) or world.gold != before - cost:
		failed.append("repair start")
	if Commands.AdjustFort.new(str(port["id"]), "repair", -1).apply(world) != "" or bool(port["fort_repairing"]) or world.gold != before:
		failed.append("repair stop")
	# The ship's sale value.
	var sound := {"type": "frigate", "sail": world.tech, "damage": 0, "leaks": 0}
	var worn := {"type": "frigate", "sail": world.tech, "damage": 50, "leaks": 4}
	var wreck := {"type": "frigate", "sail": world.tech, "damage": 100, "leaks": 0}
	var full := world.ship_sale_price(sound, port)
	if full <= world.ship_sale_price(worn, port) or world.ship_sale_price(wreck, port) >= full / 10:
		failed.append("sale by state %d" % full)
	var fleet := {"id": "t", "name": "T", "port_id": str(port["id"]), "dest_id": "", "lane": [], "ships": [
		{"type": "frigate", "cargo": {}, "sail": world.tech, "crew": 50, "provisions": 100, "guns": 4, "gun_type": 1, "shot": 20, "damage": 0, "leaks": 0, "morale": 0},
		{"type": "brig", "cargo": {}, "sail": world.tech, "crew": 20, "provisions": 100, "guns": 0, "gun_type": 1, "shot": 0, "damage": 0, "leaks": 0, "morale": 0},
	]}
	world.fleets = [fleet]
	world.outfitting = true
	port["yard_work"] = {}
	var had := world.gold
	var value := world.ship_sale_price(fleet["ships"][0], port)
	if Commands.SellShip.new("t", 0).apply(world) != "":
		failed.append("sale refused")
	if world.gold <= had + value or (fleet["ships"] as Array).size() != 1:
		failed.append("sale pays the gear too %d" % (world.gold - had - value))
	if not world.hull_ready(str(port["id"]), "frigate"):
		failed.append("a sound hull goes back on the list")
	# The own kontor stores the port's goods for nothing; others are paid only by the books.
	var product := str(port["produces"][0])
	var other := ""
	for id in world.goods.keys():
		if id not in port["produces"]:
			other = id
	fleet["ships"][0]["cargo"] = {product: 5, other: 5}
	world.set_stock(port, "player", product, 0)
	var gold := world.gold
	if Commands.ReturnGood.new("t", str(port["id"]), product, 5, "player").apply(world) != "" or world.stock(port, "player", product) != 5 or world.gold != gold:
		failed.append("store")
	if Commands.ReturnGood.new("t", str(port["id"]), other, 5, "player").apply(world) == "":
		failed.append("a foreign good stored")
	var france: String = Balance.owner_for(1)
	var rich := int(world.nations[france]["gold"])
	world.pay_seller(france, 500)
	world.pay_seller("player", 700)
	if int(world.nations[france]["gold"]) != rich or world.kontor_due != 700:
		failed.append("seller books")
	# The refusals: the cap rises with technology, an order comes back a place at a time.
	if Balance.fort_cap(0) != 10 or Balance.fort_cap(5) != 13:
		failed.append("fort cap")
	port["fort_damage"] = 0
	port["fort_level"] = 3
	port["fort_ordered"] = 5
	world.gold = 1000000
	var refund := Balance.fort_expand_price(int(port.get("price_byte", 0)), world.price_word)
	if Commands.AdjustFort.new(str(port["id"]), "expand", -1).apply(world) != "" or int(port["fort_ordered"]) != 4 or world.gold != 1000000 + refund:
		failed.append("one place back")
	world.fleets = []
	for number in FleetAI.MAX_FLEETS:
		world.fleets.append({"id": "x%d" % number, "ships": []})
	port["yard_work"]["brig"] = 1
	if Commands.FoundFleet.new(str(port["id"]), "brig").apply(world) != "mess20":
		failed.append("twenty fleets")
	# A fort of any strength keeps a fleet off; an empty port does not.
	var hunter := {"ships": [{"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 100, "damage": 0, "leaks": 0}]}
	port["owner"] = "spain"
	port["fort_cannons"] = 10
	port["fort_garrison"] = 200
	port["fort_level"] = 10
	port["fort_damage"] = 0
	port["fort_morale"] = 0
	var strong := FleetAI.port_odds(world, "france", hunter, port)
	port["fort_cannons"] = 0
	port["fort_garrison"] = 0
	var empty := FleetAI.port_odds(world, "france", hunter, port)
	if strong > 12 or empty != 500:
		failed.append("port odds %d %d" % [strong, empty])
	print("PLAYER ACTIONS OK" if failed.is_empty() else "PLAYER ACTIONS FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

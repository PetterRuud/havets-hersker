extends SceneTree

# The market: FUN_00149e00's distance bytes, FUN_00114410 (the port asks) and
# FUN_001145a0 (the port pays), with the duty FUN_000d8840.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	# The town's stock of each product comes from the map record (+0x22, nation 5).
	var file_port: Dictionary = charts[0]["ports"][0]
	var first: Dictionary = world.ports[0]
	if int(first["warehouse"][str(first["produces"][0])]) != int(file_port["stocks"][10]) or int(first["warehouse"][str(first["produces"][1])]) != int(file_port["stocks"][11]):
		failed.append("file stock")
	# The formulas against hand figures.
	# v = 4 + (100 - 50) / 2 = 29; m = 29 + 7424 / 800 = 38; 800 × 492 / 512.
	if Balance.market_ask(800, 4, 50, 0) != 800 * (530 - 38) >> 9:
		failed.append("ask %d" % Balance.market_ask(800, 4, 50, 0))
	if Balance.market_bid_wanted(800, 6, 50) != 800 * 174 >> 7:
		failed.append("wanted %d" % Balance.market_bid_wanted(800, 6, 50))
	# v = 8 × 10 + 50 = 130; m = 266240 / 1000 + 130 = 396; 1000 × 471 / 256.
	if Balance.market_bid_other(1000, 10, 50) != 1000 * 471 >> 8:
		failed.append("other %d" % Balance.market_bid_other(1000, 10, 50))
	var home: Dictionary = world.ports[0]
	var foreign := {}
	for port in world.ports:
		if str(port["owner"]) == "spain":
			foreign = port
			break
	# The distance bytes are 0..99 and even.
	for port in world.ports:
		for gap in (port["demand_gap"] as Array) + (port["supply_gap"] as Array):
			if int(gap) < 0 or int(gap) > 99 or (int(gap) % 2 != 0 and int(gap) != 99):
				failed.append("gap %s %d" % [port["name"], gap])
	# A product: the ask falls as the stock rises; anything else costs four times.
	var made := str(home["produces"][0])
	var price := Balance.goods_price(int(world.goods[made]["base_price"]), world.price_word)
	home["warehouse"][made] = 0
	var scarce := world.unit_buy_price(home, made)
	home["warehouse"][made] = 200
	var plenty := world.unit_buy_price(home, made)
	if plenty >= scarce:
		failed.append("stock %d %d" % [scarce, plenty])
	var other := ""
	for good_id in world.goods.keys():
		if good_id not in home["produces"]:
			other = good_id
			break
	if world.unit_buy_price(home, other) != mini(4 * Balance.goods_price(int(world.goods[other]["base_price"]), world.price_word), 99999):
		failed.append("four times")
	# Own goods are free and the port pays nothing for its products.
	if world.unit_buy_price(home, made, "player", "player") != 0 or world.unit_sell_price(home, made) != 0:
		failed.append("own goods")
	# The duty: none at home, value × 50 / 1000 in a foreign port.
	var wanted := str(foreign["demands"][0])
	var value := Balance.goods_price(int(world.goods[wanted]["base_price"]), world.price_word)
	if world.duty(home, wanted, "player", "neutral") != 0 or world.duty(foreign, wanted, "player", "neutral") != value * 50 / 1000:
		failed.append("duty")
	var bid := Balance.market_bid_wanted(value, int(foreign["supply_gap"][0]), int(foreign["market_byte"]))
	if world.unit_sell_price(foreign, wanted) != bid - value * 50 / 1000:
		failed.append("foreign bid %d vs %d" % [world.unit_sell_price(foreign, wanted), bid])
	# The producer distance for other goods is at most 60.
	for port in world.ports:
		var gap := world.producer_gap(port, other)
		if gap < 0 or gap > 60:
			failed.append("producer gap %d" % gap)
	# The port refuses to buy its own product.
	var fleet := {"id": "fleet-1", "name": "Fleet 1", "port_id": str(home["id"]), "dest_id": "", "lane": [], "ships": [{"type": "fluyt", "cargo": {}}]}
	world.fleets.append(fleet)
	world.add_cargo(fleet, made, 1)
	if Commands.SellGood.new(str(fleet["id"]), str(home["id"]), made, 1).apply(world) == "":
		failed.append("sold own product")
	if price <= 0:
		failed.append("price")
	print("MARKET PRICE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

extends SceneTree

# The words at port +0x22: a stock per owner, the kontor's sellers, and who is paid.
func _initialize() -> void:
	var failed := []
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540})
	var port: Dictionary = world.ports[0]
	var good := str(port["produces"][0])
	var nation: String = world.nations.keys()[0]
	port["owner"] = "neutral"

	# FUN_000d1500: per owner, held to 0..999, the town's apart; the pirates not in the sum.
	world.set_stock(port, "neutral", good, 10)
	world.set_stock(port, "player", good, 3)
	world.set_stock(port, nation, good, 2000)
	world.set_stock(port, Planner.PIRATES, good, 7)
	if world.stock(port, "neutral", good) != 10 or world.stock(port, nation, good) != 999 or world.all_stock(port, good) != 1012:
		failed.append("stock %d %d" % [world.stock(port, nation, good), world.all_stock(port, good)])

	# The ask follows the seller's own stock; one's own costs nothing.
	world.set_stock(port, nation, good, 0)
	var scarce := world.unit_buy_price(port, good, "player", nation)
	world.set_stock(port, nation, good, 200)
	if world.unit_buy_price(port, good, "player", nation) >= scarce:
		failed.append("ask does not fall with the seller's stock")
	if world.unit_buy_price(port, good, "player", "player") != 0:
		failed.append("own stock not free")

	Diplomacy.clear_treaties(world)
	# Buying: from a nation only with a treaty. A computer seller gets no gold (FUN_000d7fc0 only books it).
	world.fleets = [{"id": "f", "port_id": str(port["id"]), "ships": [{"type": "brig", "cargo": {}}], "cargo": {}}]
	world.gold = 10000000
	var buy := Commands.BuyGood.new("f", str(port["id"]), good, 2, nation)
	if buy.apply(world) == "":
		failed.append("bought with no treaty")
	Diplomacy.sign_treaty(world, "player", nation, "trade")
	var before := int(world.nations[nation]["gold"])
	var answer: String = buy.apply(world)
	if answer != "" or world.stock(port, nation, good) != 198 or int(world.nations[nation]["gold"]) != before:
		failed.append("bought from the nation: %s" % answer)

	# Undo gives the goods and money back to the same seller.
	if Commands.ReturnGood.new("f", str(port["id"]), good, 2, nation).apply(world) != "" or world.stock(port, nation, good) != 200 or int(world.nations[nation]["gold"]) != before:
		failed.append("undo")

	# Production goes to the site's owner, the wealth counts the stock, and a fallen nation loses it.
	world.set_stock(port, "player", good, 0)
	var plain := world.total_wealth(nation)
	port["owner"] = nation
	var held := world.total_wealth(nation)
	world.set_stock(port, nation, good, 0)
	if world.total_wealth(nation) >= held:
		failed.append("wealth ignores the stock %d %d" % [plain, held])
	world.set_stock(port, nation, good, 50)
	port["owner"] = "neutral"
	world._remove_nation(nation)
	if world.stock(port, nation, good) != 0:
		failed.append("fallen nation kept its stock")

	# The kontor's sellers: own first, partners, the town last.
	var other: String = world.nations.keys()[0]
	var third: String = world.nations.keys()[1]
	Diplomacy.sign_treaty(world, other, third, "trade")
	if FleetAI.sellers(world, other) != [other, third, "neutral"]:
		failed.append("sellers %s" % str(FleetAI.sellers(world, other)))
	world.set_stock(port, third, good, 5)
	world.set_stock(port, "neutral", good, 0)
	if FleetAI.best_seller(world, other, port, good) != third:
		failed.append("best seller")
	print("NATION STOCK OK" if failed.is_empty() else "NATION STOCK FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

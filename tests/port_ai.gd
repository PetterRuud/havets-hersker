extends SceneTree

# FUN_001085e0 / FUN_00108830: computer ports open with stock to sell, the fee follows the
# products' stock value, and a yard is bought when the plan asks for one.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var owner := "spain"
	var spain: Dictionary = world.nations[owner]
	var port := {}
	for p in world.ports:
		if str(p["owner"]) == owner:
			port = p
			break
	var made: Array = (port["produces"] as Array).slice(0, 2)
	spain["gold"] = 100000
	spain["plan"] = {"yards": 0}
	# Five loads of its products in stock: open.
	port["warehouse"][made[0]] = 3
	port["warehouse"][made[1]] = 2
	port["closed"] = true
	PortAI.run(world, owner)
	if bool(port["closed"]):
		failed.append("closed with stock")
	# Fewer than five: closed.
	port["warehouse"][made[1]] = 1
	PortAI.run(world, owner)
	if not bool(port["closed"]):
		failed.append("open without stock")
	# Over 5000000 gold: closed whatever the stock.
	port["warehouse"][made[1]] = 50
	spain["gold"] = 6000000
	PortAI.run(world, owner)
	if not bool(port["closed"]):
		failed.append("open while rich")
	spain["gold"] = 100000
	# The fee: one step per 100000 of the products' stock value, at most 10.
	var value := 0
	for good_id in made:
		value += Balance.goods_price(int(world.goods[good_id]["base_price"]), world.price_word) * int(port["warehouse"][good_id])
	if int(port["harbor_fee"]) != clampi((value + 99999) / 100000, 0, 10) * Balance.HARBOR_FEE_STEP:
		failed.append("fee %d for %d" % [port["harbor_fee"], value])
	port["warehouse"][made[0]] = 5000
	PortAI.run(world, owner)
	if int(port["harbor_fee"]) != 10 * Balance.HARBOR_FEE_STEP:
		failed.append("fee cap %d" % port["harbor_fee"])
	# A yard when the plan's yards pass the held ones by 50000: the port with most cannons.
	var candidates: Array = []
	for p in world.ports:
		if str(p["owner"]) == owner:
			p["has_shipyard"] = false
			candidates.append(p)
	(candidates[-1] as Dictionary)["fort_cannons"] = 9
	spain["plan"] = {"yards": 500000}
	spain["gold"] = 500000
	var price := Planner.yard_price(world, candidates[-1])
	PortAI.run(world, owner)
	if not bool((candidates[-1] as Dictionary)["has_shipyard"]) or int(spain["gold"]) != 500000 - price:
		failed.append("yard %s gold %d" % [str(candidates[-1]["has_shipyard"]), spain["gold"]])
	var empty := true
	for hull in (candidates[-1] as Dictionary)["yard_work"].keys():
		if int(candidates[-1]["yard_work"][hull]) != 0:
			empty = false
	if not empty:
		failed.append("yard slots")
	# The pirates close their ports.
	var pirate := {}
	for p in world.ports:
		if str(p["owner"]) == "neutral":
			pirate = p
			break
	pirate["owner"] = "pirates"
	pirate["closed"] = false
	PortAI.run_pirates(world)
	if not bool(pirate["closed"]):
		failed.append("pirates open")
	# 1.3 0xdb470..0xdb579: then they buy a yard as a nation does, from their own plan and gold.
	var had_yard: bool = bool(pirate.get("has_shipyard", false))
	pirate["has_shipyard"] = false
	world.pirates["gold"] = 0
	world.pirates["plan"] = {"yards": 1000000}
	PortAI.run_pirates(world)
	if bool(pirate["has_shipyard"]):
		failed.append("the pirates bought a yard with no gold")
	world.pirates["gold"] = 1000000
	world.pirates["plan"] = {"yards": 0}
	PortAI.run_pirates(world)
	if bool(pirate["has_shipyard"]):
		failed.append("the pirates bought a yard their plan has no room for")
	world.pirates["plan"] = {"yards": 1000000}
	PortAI.run_pirates(world)
	if not bool(pirate["has_shipyard"]) or int(world.pirates["gold"]) != 1000000 - Planner.yard_price(world, pirate):
		failed.append("the pirates bought no yard (gold %d)" % int(world.pirates["gold"]))
	pirate["has_shipyard"] = had_yard
	# No one leads before month 24.
	if PortAI.is_leading(world, owner):
		failed.append("leading early")
	print("PORT AI " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

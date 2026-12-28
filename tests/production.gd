extends SceneTree

# FUN_0012b020 (production), FUN_00109d00 / FUN_00109db0 (workforce) and FUN_001082e0 /
# FUN_00157bc0 (computer sites).
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var port: Dictionary = world.ports[0]
	var plots: Array = port["plots"]
	var owners: Array = port["plot_owners"]
	var good := str(port["produces"][0])
	for i in plots.size():
		plots[i] = ""
		owners[i] = ""
	plots[0] = good
	owners[0] = "neutral"
	port["has_shipyard"] = false
	port["population"] = 5000
	port["fort_repairing"] = false
	port["warehouse"][good] = 0
	port.erase("plot_points")
	# The need: 1000 and 1000 a site; the spare: 100 - need × 100 / (population + 1).
	if world.workforce_needed(port) != 2000 or world.spare_workforce(port) != 100 - 2000 * 100 / 5001:
		failed.append("workforce %d %d" % [world.workforce_needed(port), world.spare_workforce(port)])
	# Base 5000 × 7 / 2001 held to 7; with no stock the rate is 7, so the points grow by
	# round(value × 7 × 0.1) a step, and every 100 add one load.
	var value := Balance.SITE_OUTPUT[int(world.goods[good]["frame"])]
	var per_step := roundi(value * 7.0 * 0.1)
	var steps := 0
	while int(port["warehouse"][good]) == 0 and steps < 200:
		world.production_step()
		steps += 1
	var expected := ceili(101.0 / per_step)
	if steps != expected:
		failed.append("first load after %d steps, want %d" % [steps, expected])
	# 1.3 0x960b8: the town's site gets the level x 0.5 too; only a human's goes without.
	world.difficulty = 2
	port["warehouse"][good] = 0
	port["plot_points"][0] = 0
	world.production_step()
	if int(port["plot_points"][0]) != roundi(value * 8.0 * 0.1):
		failed.append("the town's site has no level boost (%d)" % int(port["plot_points"][0]))
	owners[0] = "player"
	port["plot_points"][0] = 0
	world.production_step()
	if int(port["plot_points"][0]) != per_step:
		failed.append("a human's site has the level boost (%d)" % int(port["plot_points"][0]))
	owners[0] = "neutral"
	world.difficulty = 0
	# One load a step at most, however rich the site.
	port["plot_points"][0] = 100
	var before := int(port["warehouse"][good])
	world.production_step()
	if int(port["warehouse"][good]) - before > 1:
		failed.append("more than one load")
	# At the town's cap of 80 nothing more is made.
	port["warehouse"][good] = 80
	port["plot_points"][0] = 0
	for _i in 20:
		world.production_step()
	if int(port["warehouse"][good]) != 80:
		failed.append("past the cap %d" % port["warehouse"][good])
	# A computer nation with a production budget builds sites in its own port.
	var owner := "france"
	var france: Dictionary = world.nations[owner]
	var home := {}
	for p in world.ports:
		if str(p["owner"]) == owner:
			home = p
			break
	france["gold"] = 300000
	france["plan"] = {"production": 200000}
	var sites_before := ProductionAI._sites_of(home, owner)
	ProductionAI.run(world, owner)
	var sites_after := ProductionAI._sites_of(home, owner)
	if sites_after <= sites_before or int(france["gold"]) >= 300000:
		failed.append("no sites %d -> %d" % [sites_before, sites_after])
	for i in (home["plots"] as Array).size():
		if str(home["plots"][i]) != "" and str(home["plot_owners"][i]) == owner and str(home["plots"][i]) not in (home["produces"] as Array).slice(0, 2):
			failed.append("site of a good the port does not make")
	# Under 2000 to spend: nothing.
	france["gold"] = 41000
	var gold := int(france["gold"])
	ProductionAI.run(world, owner)
	if int(france["gold"]) != gold:
		failed.append("built under the floor")
	print("PRODUCTION " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

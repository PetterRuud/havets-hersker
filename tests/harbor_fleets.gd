extends SceneTree

# 1.3 0x9aa50 → 0x9aa90 (1.0 FUN_0010c9a0 → FUN_0010cb30): a computer nation's fleet may not
# enter a harbor where five of its fleets lie, its own port or not; the pirates too.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var owner := "france"
	var france: Dictionary = world.nations[owner]
	var home := {}
	for port in world.ports:
		if str(port["owner"]) == owner:
			home = port
	var fleets := FleetAI.nation_fleets(france)
	fleets.clear()
	for number in 4:
		fleets.append({"id": "f%d" % number, "ships": [{"type": "brig"}], "port_id": str(home["id"])})
	if not FleetAI.may_enter(home, owner, france):
		failed.append("four fleets already fill the home port")
	fleets.append({"id": "f4", "ships": [{"type": "brig"}], "port_id": str(home["id"])})
	if FleetAI.may_enter(home, owner, france):
		failed.append("a sixth fleet enters beside five")
	# A fleet with no ships left is not counted.
	fleets[4]["ships"] = []
	if not FleetAI.may_enter(home, owner, france):
		failed.append("an empty fleet counts")
	# The pirates: a neutral open port, full at five of theirs.
	var town := {}
	for port in world.ports:
		if str(port["owner"]) == "neutral":
			town = port
			break
	town["closed"] = false
	var pirates := FleetAI.nation_fleets(world.pirates)
	pirates.clear()
	for number in 5:
		pirates.append({"id": "p%d" % number, "ships": [{"type": "brig"}], "port_id": str(town["id"])})
	if FleetAI.may_enter(town, Planner.PIRATES, world.pirates):
		failed.append("the pirates enter beside five of theirs")
	pirates.pop_back()
	if not FleetAI.may_enter(town, Planner.PIRATES, world.pirates):
		failed.append("the pirates kept out by four")
	if failed.is_empty():
		print("HARBOR FLEETS OK")
	else:
		print("HARBOR FLEETS FAIL ", failed)
	quit(0 if failed.is_empty() else 1)

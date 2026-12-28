extends SceneTree

# 1.3 0x14860 in the crew share-out (0xebc80): a ship takes men up to its most crew and only
# while its load stays within its hold.
# It needs nothing of the original's.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var failed := []
	var brig := {"type": "brig", "crew": 0, "guns": 0, "gun_type": 1, "shot": 0, "provisions": 0, "cargo": {}, "sail": 0}
	var most := Balance.crew_limit("brig", 0)
	if FleetAI.crew_cap(world, brig) != most:
		failed.append("empty brig %d, not %d" % [FleetAI.crew_cap(world, brig), most])
	# A hold nearly full of goods leaves room for fewer men.
	var hold := world.ship_hold_tons(brig)
	brig["cargo"] = {"cloth": 0}
	var loads := 0
	while Balance.fitting_tons(most, 0, 0, 1, 0, loads + 1) <= hold:
		loads += 1
	brig["cargo"]["cloth"] = loads + 1
	var cap := FleetAI.crew_cap(world, brig)
	if cap >= most:
		failed.append("full brig still takes %d" % cap)
	if Balance.fitting_tons(cap, 0, 0, 1, 0, loads + 1) > hold and cap > 0:
		failed.append("full brig over its hold at %d" % cap)
	if cap + 1 <= most and Balance.fitting_tons(cap + 1, 0, 0, 1, 0, loads + 1) <= hold:
		failed.append("full brig could take one more than %d" % cap)
	# A crew already over its most keeps its number and gets no more.
	brig["cargo"] = {}
	brig["crew"] = most + 5
	if FleetAI.crew_cap(world, brig) != most:
		failed.append("over the most: %d" % FleetAI.crew_cap(world, brig))
	if failed.is_empty():
		print("CREW CAP OK")
	else:
		print("CREW CAP FAIL ", failed)
	quit(0 if failed.is_empty() else 1)

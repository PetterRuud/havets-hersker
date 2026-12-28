extends SceneTree

## FUN_000b89b0's frames by hull, and FUN_000d5320's slots.
## It needs nothing of the original's.

func _init() -> void:
	var failed: Array[String] = []
	var order := ["brig", "corvette", "frigate", "fluyt", "galleon"]
	var harbor := [2, 1, 3, 4, 0]
	var left := [2, 1, 3, 0, 4]
	var right := [7, 6, 8, 5, 9]
	for hull in 5:
		var ship := {"type": order[hull], "damage": 98}
		if Style.tships_frame(ship, false) != left[hull] or Style.tships_frame(ship, true) != right[hull]:
			failed.append("tships %s" % order[hull])
		var art := Style.fleet_ship(order[hull], false)
		if int(art.region.position.x) != harbor[hull] * 44 or Style.ship_portrait(order[hull]).region != art.region:
			failed.append("harbor %s" % order[hull])
	var wreck := {"type": "brig", "damage": 99}
	if Style.tships_frame(wreck, false) != 11 or Style.tships_frame(wreck, true) != 10:
		failed.append("tships wreck")
	if Style.fleet_ship("brig", false, 99).region != Rect2(770, 0, 70, 48) or Style.fleet_ship("brig", true, 99).region != Rect2(770, 48, 70, 48):
		failed.append("harbor wreck")
	var fleet := {"ships": []}
	for index in 10:
		fleet["ships"].append({"type": "brig"})
	var slots := World.ship_slots(fleet)
	if slots[0] != 2:
		failed.append("first ship in slot 2")
	var seen := {}
	for slot in slots:
		seen[slot] = true
	if seen.size() != 10:
		failed.append("ten slots %s" % str(slots))
	var kept: int = slots[5]
	(fleet["ships"] as Array).remove_at(0)
	if World.ship_slots(fleet)[4] != kept or World.ship_slots(fleet).has(2):
		failed.append("a lost ship leaves a gap")
	(fleet["ships"] as Array).append({"type": "brig"})
	if World.ship_slots(fleet)[-1] != 2:
		failed.append("the next ship fills slot 2")
	# A ship moved into another fleet picks its place again there (every caller of FUN_000d5320).
	var mover := {"type": "corvette"}
	var from := {"id": "a", "ships": [{"type": "brig"}, mover]}
	World.ship_slots(from)
	var into := {"id": "b", "ships": []}
	(from["ships"] as Array).erase(mover)
	(into["ships"] as Array).append(mover)
	if World.ship_slots(into) != [2] or str(mover.get("slot_of", "")) != "b":
		failed.append("a moved ship takes slot 2 in its new fleet %s" % str(World.ship_slots(into)))
	print("SHIP PICTURES OK" if failed.is_empty() else "SHIP PICTURES FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

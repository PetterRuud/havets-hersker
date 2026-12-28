extends SceneTree

## The ship's speed page, [ShipSpeed] and 0x701ba, against the real brig: 40 men and 40 tons
## aboard pace 11.6 knots, and one step off the wind at strength 4 makes 8.3.
## It needs nothing of the original's.

func _initialize() -> void:
	var world := World.new()
	world.apply_chart({})
	world.ships = {"brig": {"speed": 12, "crew_min": 10, "crew_max": 60, "leak_max": 4}}
	var ship := {"type": "brig", "crew": 40, "provisions": 400, "sail": 0, "guns": 0, "gun_type": 1, "shot": 0, "cargo": {}, "leaks": 0, "damage": 0, "morale": 0}
	var fleet := {"ships": [ship]}
	var curves: Array = world.speed_curves(fleet, ship)
	assert(curves.size() == 5)
	assert((curves[0] as Array).size() == 17)
	var top: int = curves[0].max()
	if top < 115 or top > 116:
		push_error("FAIL top pace %d" % top)
		quit(1)
		return
	if curves[1][4] != 83:
		push_error("FAIL one step off at strength 4: %d" % curves[1][4])
		quit(1)
		return
	print("speed_page ok")
	quit(0)

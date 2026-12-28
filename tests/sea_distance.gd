extends SceneTree

func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var a := str(world.ports[0]["id"])
	var b := str(world.ports[1]["id"])
	# FUN_0010f9f0: 0 to itself, a cell count by sea otherwise, 600 when none.
	if world.sea_distance(a, a) != 0:
		failed.append("self")
	var d := world.sea_distance(a, b)
	var pa: Vector2 = world.ports[0]["water"]
	var pb: Vector2 = world.ports[1]["water"]
	var straight := int(maxf(absf(pa.x - pb.x), absf(pa.y - pb.y)) / world.sea_cell)
	if d < straight or d > 600:
		failed.append("distance %d straight %d" % [d, straight])
	# FUN_0010f020: a straight step costs 5, a diagonal one 7.
	var open := Vector2i(-1, -1)
	for y in range(World.SEA_FIRST_ROW + 1, world.sea_rows - 1):
		for x in range(1, world.sea_cols - 1):
			var all_water := true
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					if world.sea_mask[(y + dy) * world.sea_cols + x + dx] != "1":
						all_water = false
			if all_water:
				open = Vector2i(x, y)
				break
		if open.x >= 0:
			break
	var fill := world.sea_fill(open)
	if world.fill_at(fill, open + Vector2i(1, 0)) != 5 or world.fill_at(fill, open + Vector2i(1, 1)) != 7:
		failed.append("step costs %s %s" % [world.fill_at(fill, open + Vector2i(1, 0)), world.fill_at(fill, open + Vector2i(1, 1))])
	# Rows above 9 are never sailed.
	for index in World.SEA_FIRST_ROW * world.sea_cols:
		if fill[index] != World.FILL_NONE:
			failed.append("row %d" % (index / world.sea_cols))
			break
	# The harbor order needs five ports that are not yours.
	for port in world.ports:
		port["owner"] = "player"
	var harbor_order := {"type": "hafen", "start": "none", "goal": "none", "id": 999}
	if world.missions._fits(world, harbor_order):
		failed.append("harbor order with no foreign port")
	# FUN_0010f9f0: the player's course keeps to rows 9..59 as the fill does, so Lisboa to
	# Deshima goes round Africa, not through the Arctic.
	var lisboa := {}
	var deshima := {}
	for port in world.ports:
		if str(port["name"]).begins_with("Lisboa"):
			lisboa = port
		elif str(port["name"]).begins_with("Deshima"):
			deshima = port
	var course: Array = world.follow_water([Vector2(lisboa["water"]), Vector2(deshima["water"])])["points"]
	for point in course:
		if int(point.y) / world.sea_cell < World.SEA_FIRST_ROW:
			failed.append("the course crosses row %d" % (int(point.y) / world.sea_cell))
			break
	if course.size() < 2:
		failed.append("no course from Lisboa to Deshima")
	print("SEA DISTANCE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

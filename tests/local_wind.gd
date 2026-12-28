extends SceneTree

## 1.3 0x166f0, the local wind: the 2:1 sectors (0x16590), the chopped length, -2 beside land in
## the wind's direction (0x16630), +3 in open water (0x13d60), and the bounds by month and level.

var failed := 0


func _initialize() -> void:
	_sectors()
	_wind()
	print("local_wind: ", "OK" if failed == 0 else "%d failed" % failed)
	quit(1 if failed > 0 else 0)


func _expect(condition: bool, text: String) -> void:
	if not condition:
		failed += 1
		print("FAILED: ", text)


func _sectors() -> void:
	var cases := {Vector2i(0, 0): 0, Vector2i(1, 5): 0, Vector2i(2, 4): 0, Vector2i(5, 1): 2, Vector2i(4, 2): 1, Vector2i(0, -5): 4, Vector2i(-5, 0): 6, Vector2i(3, 3): 1, Vector2i(3, -3): 3, Vector2i(-3, -3): 5, Vector2i(-3, 3): 7}
	for vector: Vector2i in cases:
		_expect(Balance.wind_sector(vector.x, vector.y) == int(cases[vector]), "sector of %s is %d, had %d" % [vector, int(cases[vector]), Balance.wind_sector(vector.x, vector.y)])


func _wind() -> void:
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 3, "level": 2})
	world.currents = ""
	world.storm_zone = 99
	world.calm_zone = 99
	world.price_word = 0
	var open := Vector2i(-1, -1)
	var coast := Vector2i(-1, -1)
	for cy in world.sea_rows:
		for cx in world.sea_cols:
			var cell := Vector2i(cx, cy)
			if world._wind_land(cell):
				continue
			if open.x < 0 and world._open_water(cell):
				open = cell
			if coast.x < 0 and world._wind_land(cell + World.WIND_SIDE[2]):
				coast = cell
	_expect(open.x >= 0 and coast.x >= 0, "the chart has open water and a coast")
	var at_open := (Vector2(open) + Vector2(0.5, 0.5)) * world.sea_cell
	var at_coast := (Vector2(coast) + Vector2(0.5, 0.5)) * world.sea_cell
	world.wind_dir = 2
	world.wind_strength = 8
	_expect(world.local_wind(at_open) == Vector2i(2, 7), "open water: half of 8, +3, had %s" % world.local_wind(at_open))
	_expect(world.local_wind(at_coast) == Vector2i(2, 3), "beside land: half of 8, -2, held to 3, had %s" % world.local_wind(at_coast))
	world.price_word = 12
	_expect(world.local_wind(at_coast) == Vector2i(2, 2), "from month 12 at level 2 the floor is 0, had %s" % world.local_wind(at_coast))
	world.wind_dir = 0
	world.wind_strength = 31
	_expect(world.local_wind(at_open) == Vector2i(0, 16), "15 + 3 held to 16, had %s" % world.local_wind(at_open))
	world.price_word = 11
	_expect(world.local_wind(at_open) == Vector2i(0, 13), "held to 13 before month 12, had %s" % world.local_wind(at_open))
	world.price_word = 12
	world.difficulty = 1
	_expect(world.local_wind(at_open) == Vector2i(0, 13), "held to 13 without the storm option, had %s" % world.local_wind(at_open))
	world.difficulty = 2
	world.wind_dir = 1
	world.wind_strength = 9
	# (6, 6) >> 1 = (3, 3): the diagonal, length chopped from 4.24.
	_expect(world.local_wind(at_open) == Vector2i(1, 7), "the length is chopped, had %s" % world.local_wind(at_open))

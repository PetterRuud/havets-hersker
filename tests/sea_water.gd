extends SceneTree

## The moving sea of a battle in "Grafikk: ny" (SeaWater): its waves go where the battle's wind blows,
## every sea a level uses says where its water lies, a strong wind reaches it (also on a machine that only
## shows the battle), and on the classic look the sea is the original's still picture.
func _initialize() -> void:
	var failed := []
	# BattleSim.wind says where the wind comes from; a wreck drifts with it (_drift_hex), and so do
	# the waves: 1 is a wind from the north-east, which goes down to the left.
	var steps := {1: Vector2(-1, 1), 2: Vector2(-1, 0), 3: Vector2(-1, -1), 4: Vector2(0, -1), 5: Vector2(1, -1), 6: Vector2(1, 0), 7: Vector2(1, 1), 8: Vector2(0, 1)}
	for wind: int in steps:
		if not SeaWater.direction(wind).is_equal_approx((steps[wind] as Vector2).normalized()):
			failed.append("wind %d goes %s" % [wind, SeaWater.direction(wind)])

	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	world.rng.seed = 6
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"]))
	var battle := BattleSim.setup(world, _fleet(at), "player", _fleet(at), "spain")
	if battle.wind_strength != world.local_wind(at).y:
		failed.append("strength %d, the place has %d" % [battle.wind_strength, world.local_wind(at).y])
	var shown := BattleSim.mirror(world, battle.opening())
	if shown.wind != battle.wind or shown.wind_strength != battle.wind_strength:
		failed.append("another machine's wind %d, %d" % [shown.wind, shown.wind_strength])

	var sea := SeaWater.new()
	root.add_child(sea)
	var albums := {}
	for level: Dictionary in BattleSim.levels():
		albums[str(level.get("album", "")).get_file().get_basename().to_lower()] = true
	GraphicsOptions.scenes = true
	for album: String in albums:
		var back := Style.art("res://assets/battle/back/%s.png" % album)
		sea.show_sea(album, back, 1, 10)
		if not sea.visible:
			failed.append("%s stands still" % album)
			continue
		var map := Style.imported_size(SeaWater.WATER % album)
		if Vector2(map) != Vector2(back.get_size()):
			failed.append("%s: the map of its water is %s" % [album, map])
	if albums.size() < 40:
		failed.append("only %d seas" % albums.size())
	var water := sea.material as ShaderMaterial
	sea.show_sea("bback09", Style.art("res://assets/battle/back/bback09.png"), 7, 16)
	if water.get_shader_parameter("force") != 1.0 or not (water.get_shader_parameter("wind") as Vector2).is_equal_approx(Vector2.ONE.normalized()):
		failed.append("a storm: %s %s" % [water.get_shader_parameter("force"), water.get_shader_parameter("wind")])
	sea.show_sea("bback09", Style.art("res://assets/battle/back/bback09.png"), 0, 0)
	if water.get_shader_parameter("force") != 0.0:
		failed.append("a calm: %s" % water.get_shader_parameter("force"))
	GraphicsOptions.scenes = false
	sea.show_sea("bback09", Style.art("res://assets/battle/back/bback09.png"), 1, 10)
	if sea.visible:
		failed.append("the classic sea moves")
	sea.free()
	print("SEA WATER " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _fleet(at: Vector2) -> Dictionary:
	return {"id": "f", "name": "F", "port_id": "", "lane": [], "anchor": at, "pos": at, "ships": [{"type": "fluyt", "crew": 40, "guns": 6, "gun_type": 1, "shot": 60, "provisions": 800, "cargo": {}}]}

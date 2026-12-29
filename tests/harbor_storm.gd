extends SceneTree

## The harbor of "Grafikk: ny" has the original's three weathers (Harbor._weather_letter): the bay's picture with
## its wings by the town's stage and the wind, and in the storm (from level 2) the storm's colour change over all
## that is drawn on it. Every one of the 21 pictures is there with its wings.

const HarborView := preload("res://src/view/port/harbor.gd")

var failed: Array = []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _initialize() -> void:
	var was_scenes := GraphicsOptions.scenes
	GraphicsOptions.scenes = true
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	for i in 6:
		await process_frame
	for stage in range(1, 8):
		for letter in ["a", "b", "c"]:
			var path := "res://assets/harbor/hback%d%s.png" % [stage, letter]
			var wings: Array = HarborView.wing_paths(path)
			_check(Style.redrawn(path) and wings.size() == 2 and wings.all(func(wing: String) -> bool: return ResourceLoader.exists(wing)), "%s has not its three pictures" % path)
	var world: World = game.world
	var port_id := ""
	for port in world.ports:
		if str(port.get("owner", "")) == "player":
			port_id = str(port["id"])
			break
	var port: Dictionary = world.port_by_id(port_id)
	port["has_shipyard"] = true
	port["yard_work"] = {"brig": 1}
	var ship := {"type": "frigate", "crew": 40, "guns": 2, "gun_type": 1, "shot": 17, "morale": 0, "provisions": 400, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
	world.fleets.append({"id": "fleet-1", "name": "A", "color": Color.WHITE, "port_id": port_id, "dest_id": "", "lane": [], "wind": 1.0, "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [ship]})
	var harbor = game.harbor
	harbor.selected_fleet = "fleet-1"
	var change := HarborPart.storm()
	_check(change.has("row_r") and change.has("row_g") and change.has("row_b") and change.has("offset"), "the storm's colour change does not read")
	# [the level, the wind's strength, the picture's letter]
	for each: Array in [[2, 32, "b"], [2, 0, "c"], [2, 8, "a"], [1, 32, "a"]]:
		world.difficulty = each[0]
		world.wind_strength = each[1]
		var letter: String = harbor._weather_letter(world.local_wind_strength(port.get("map", Vector2.ZERO))) if each[0] >= Balance.STORM_LEVEL else "a"
		harbor.refresh(world, port_id)
		var path: String = harbor.picture_path(world, port)
		_check(path.ends_with(letter + ".png") and harbor._picture.texture == Style.art(path), "%s does not show %s" % [each, path])
		var wings: Array = harbor._wings
		_check(wings.size() == 2 and wings[0].visible and [wings[0].texture, wings[1].texture] == HarborView.wing_paths(path).map(func(wing: String) -> Texture2D: return Style.art(wing)), "%s has not its wings" % path)
		_check(harbor.picture_paths(world, port) == [path] + HarborView.wing_paths(path), "%s is not all made ready" % path)
		_check(harbor._picture.material is ShaderMaterial, "the water of %s lies still" % path)
		_check(harbor._storm == (letter == "b"), "%s: the bolts" % path)
		var parts: Array = harbor._fit.find_children("*", "HarborPart", true, false)
		var names: Array = parts.map(func(part: HarborPart) -> String: return str(part.get_meta("part")))
		for due in ["kontor", "piers", "far/0", "hull/brig", "fleet/frigate"]:
			_check(due in names, "%s has no %s, only %s" % [path, due, names])
		for part: HarborPart in parts:
			var row: Variant = (part.material as ShaderMaterial).get_shader_parameter("row_r")
			_check((row == change["row_r"]) if letter == "b" else row == null, "%s of %s in the wrong weather's colours" % [part.get_meta("part"), path])
	# The classic look has the original's picture, still and without wings.
	GraphicsOptions.scenes = false
	harbor.refresh(world, port_id)
	_check(harbor._picture.material == null and not harbor._wings[0].visible and harbor._picture.texture == Style.art(harbor.picture_path(world, port)), "the classic harbor is not the original's picture")
	_check(harbor._fit.find_children("*", "HarborPart", true, false).is_empty(), "the classic harbor has the new look's things")
	GraphicsOptions.scenes = was_scenes
	for line in failed:
		print("HARBOR_STORM FAIL ", line)
	if failed.is_empty():
		print("harbor_storm ok")
	quit(0 if failed.is_empty() else 1)

extends SceneTree

## Issue #24: the storm look of "Grafikk: ny". In a storm (the weather letter "b", from level 2) the
## harbor shows the storm picture and its wings, and lays the storm's colour change over the patches,
## the lit patch and the fleet groups; in fair weather, the fair picture and no colour change. With
## no storm files, the storm keeps the fair picture. The fair files stand in for the storm's first,
## then the storm's own, whose yard patches are already in its colours.

const HarborView := preload("res://src/view/port/harbor.gd")

var failed: Array = []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _initialize() -> void:
	var was_scenes := GraphicsOptions.scenes
	var was_root := HarborView.storm_root
	var was_grade := HarborView.storm_grade_path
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
	var world: World = game.world
	var port_id := ""
	for port in world.ports:
		if str(port.get("owner", "")) == "player":
			port_id = str(port["id"])
			break
	var ship := {"type": "frigate", "crew": 40, "guns": 2, "gun_type": 1, "shot": 17, "morale": 0, "provisions": 400, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
	world.fleets.append({"id": "fleet-1", "name": "A", "color": Color.WHITE, "port_id": port_id, "dest_id": "", "lane": [], "wind": 1.0, "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [ship]})
	var harbor = game.harbor
	_check(HarborView.bare_picture() and HarborView.painted_buildings(), "the look's bare picture and patches are not there")

	# No storm files: a storm keeps the fair picture.
	HarborView.storm_root = "res://assets/harbor/ny/no_storm/"
	_check(not HarborView.storm_picture() and not HarborView.storm_look("b"), "a storm look without its files")
	world.difficulty = 2
	world.wind_strength = 32
	harbor.refresh(world, port_id)
	_check(harbor._storm_material == null and _path(harbor._picture.texture) == HarborView.BACKDROP_BARE, "a storm with no storm files did not keep the fair picture: %s" % _path(harbor._picture.texture))

	# The storm's files (the fair ones standing in) and a colour change that halves every colour.
	DirAccess.make_dir_recursive_absolute("user://tests")
	var grade := FileAccess.open("user://tests/harbor_storm.json", FileAccess.WRITE)
	grade.store_string(JSON.stringify({"rows": [[0.5, 0, 0], [0, 0.5, 0], [0, 0, 0.5]], "offset": [0, 0, 0.02]}))
	grade.close()
	HarborView.storm_root = "res://assets/harbor/ny/"
	HarborView.storm_grade_path = "user://tests/harbor_storm.json"
	_check(HarborView.storm_picture() and HarborView.storm_look("b") and not HarborView.storm_look("a") and not HarborView.storm_look("c"), "the storm look is not the stormy letter's alone")
	_check(HarborView.storm_paths()[0] == "res://assets/harbor/ny/harbor_bare.png", "the storm's picture is not under storm_root")

	# A storm: the storm's colour change on the patches, the fleet group and the lit patch.
	harbor._signature = ""
	harbor.refresh(world, port_id)
	var material: ShaderMaterial = harbor._storm_material
	_check(material != null and material.get_shader_parameter("row_g") == Vector3(0, 0.5, 0) and material.get_shader_parameter("offset") == Vector3(0, 0, 0.02), "the storm's colour change was not read")
	_check(_path(harbor._picture.texture) == HarborView.storm_paths()[0], "the storm picture is not shown")
	var patches: Array = harbor._patches.values().filter(func(rect: TextureRect) -> bool: return rect.visible)
	_check(not patches.is_empty() and patches.all(func(rect: TextureRect) -> bool: return rect.material == material), "a patch is drawn without the storm's colour change")
	var groups := _fleet_groups(harbor)
	_check(not groups.is_empty() and groups.all(func(button: TextureButton) -> bool: return button.material == material), "the fleet group is drawn without the storm's colour change")
	harbor._light_patch("market", true)
	_check(harbor._lit_rect != null and harbor._lit_rect.visible and harbor._lit_rect.material == material, "the kontor's lit patch is drawn without the storm's colour change")
	harbor._light_patch("market", false)
	var wings: Array = harbor._wings
	_check(wings.size() == 2 and _path(wings[0].texture) == HarborView.storm_paths()[1] and _path(wings[1].texture) == HarborView.storm_paths()[2], "the storm's wings are not shown")
	_check(harbor._storm, "the bolts are not kept in the storm")
	var prefetched: Array = harbor.picture_paths(world, world.port_by_id(port_id))
	_check(prefetched == HarborView.storm_paths(), "the prefetch does not take the storm's pictures: %s" % str(prefetched))

	# The weather turns fair with the harbor open: the fair picture and no colour change.
	world.difficulty = 1
	harbor.refresh(world, port_id)
	_check(harbor._storm_material == null and _path(harbor._picture.texture) == HarborView.BACKDROP_BARE, "fair weather kept the storm look")
	patches = harbor._patches.values().filter(func(rect: TextureRect) -> bool: return rect.visible)
	_check(patches.all(func(rect: TextureRect) -> bool: return rect.material == null), "a patch kept the storm's colour change in fair weather")
	_check(_fleet_groups(harbor).all(func(button: TextureButton) -> bool: return button.material == null), "the fleet group kept the storm's colour change")
	_check(harbor.picture_paths(world, world.port_by_id(port_id)) == [HarborView.BACKDROP_BARE] + HarborView.WINGS, "the fair prefetch is not the fair pictures")

	# The storm's own files: three pictures in the fair ones' sizes, and the yard's own patches, which
	# go without the colour change while the fort's keeps it.
	HarborView.storm_root = was_root
	HarborView.storm_grade_path = was_grade
	_check(HarborView.storm_picture(), "the storm's own files are not all there")
	var fair: Array = [HarborView.BACKDROP_BARE] + HarborView.WINGS
	for index in fair.size():
		var stormy: Texture2D = load(HarborView.storm_paths()[index])
		_check(stormy.get_size() == (load(fair[index]) as Texture2D).get_size(), "%s is not in the fair picture's size" % HarborView.storm_paths()[index])
	world.difficulty = 2
	harbor.refresh(world, port_id)
	material = harbor._storm_material
	_check(material != null and _path(harbor._picture.texture) == "res://assets/harbor/ny/storm/harbor_bare.png", "the storm's own picture is not shown")
	for state in ["idle", "none", "idle_lit", "work_lit"]:
		_check(harbor.patch_look("yard", state) == ["res://assets/harbor/ny/storm/yard/%s.png" % state, null], "the yard's %s has no storm patch of its own" % state)
	_check(harbor.patch_look("fort", "3/stage1") == ["res://assets/harbor/ny/fort/3/stage1.png", material], "the fort's patch is not under the storm's colour change")

	GraphicsOptions.scenes = was_scenes
	if failed.is_empty():
		print("harbor_storm ok")
		quit(0)
	else:
		for line in failed:
			print("HARBOR_STORM FAIL ", line)
		quit(1)


func _path(texture: Texture2D) -> String:
	return str(texture.get_meta(Style.ART_PATH, "")) if texture != null else ""


func _fleet_groups(harbor: Node) -> Array:
	var out: Array = []
	for child in harbor._fit.get_children():
		if child is TextureButton and child.has_meta("fleet_id"):
			out.append(child)
	return out

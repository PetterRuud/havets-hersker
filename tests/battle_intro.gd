extends SceneTree

# FUN_00026db0, the pre-battle screen: the background, the chart frame with the blinking
# mark, and the two boards; a click goes on to the battle.
func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"]))
	var ours := {"id": "fleet-9", "name": "Ours", "port_id": "", "lane": [], "anchor": at, "ships": [{"type": "fluyt", "crew": 40, "guns": 6, "gun_type": 1, "shot": 60, "provisions": 800, "cargo": {}}]}
	var raider := {"id": "spain-r", "owner": "spain", "name": "Armada", "role": 3, "port_id": "", "lane": [], "anchor": at, "ships": [{"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "provisions": 4000, "cargo": {}}]}
	var intro: Control = preload("res://src/view/map/battle_intro.gd").new()
	root.add_child(intro)
	intro.open(world, {"owner": "spain", "fleet": raider, "target": ours, "target_owner": "player"})
	if not intro.visible or intro.size != Vector2(640, 480):
		failed.append("not shown")
	var panels := 0
	for child in intro.get_children():
		if child is TextureRect and child.texture != null and child.texture.resource_path.ends_with("panel.png"):
			panels += 1
			if child.position != Vector2(50, 218) and child.position != Vector2(370, 218):
				failed.append("panel at %s" % child.position)
	if panels != 2:
		failed.append("panels %d" % panels)
	var mark: TextureRect = intro._mark
	var expect := Vector2(190, 24) + Vector2(at.x * 260.0 / world.chart_size.x, at.y * 192.0 / world.chart_size.y) - Vector2(7.5, 7.5)
	if mark == null or mark.position.distance_to(expect) > 0.5:
		failed.append("mark at %s, not %s" % [mark.position if mark else Vector2.ZERO, expect])
	# A port without a fort says so.
	var bare: Dictionary = world.ports[1].duplicate(true)
	bare["fort_level"] = 0
	intro.open(world, {"owner": "spain", "fleet": raider, "port": bare})
	var said := false
	for label in intro.find_children("*", "Label", true, false):
		if (label as Label).text == GameText.text("GEFECHT", "keine Festung vorhanden"):
			said = true
	if not said:
		failed.append("no-fort line missing")
	var started := [false]
	intro.start.connect(func() -> void: started[0] = true)
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	intro._gui_input(click)
	if not started[0] or intro.visible:
		failed.append("click does not start")
	print("BATTLE INTRO " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

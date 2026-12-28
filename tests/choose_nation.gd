extends SceneTree

## Spielerart_aendern: the human can play any country, and the rest go to the computer.

func _initialize() -> void:
	var failed: Array[String] = []
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"] if false else []
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	charts = game._charts
	var map: int = charts.size() - 1
	world.new_game(charts[map], {"map": map, "year": 1500, "seed": 7, "human": 1})
	if Balance.nation_index("player") != 1 or Balance.owner_for(0) != "england" or Balance.flag_frame("player") != 1:
		failed.append("the human is nation %d" % Balance.nation_index("player"))
	if not world.nations.has("england") or world.nations.has("france"):
		failed.append("nations are %s" % str(world.nations.keys()))
	var own: Array = []
	for port in world.ports:
		if str(port["owner"]) == "player":
			own.append(str(port["name"]))
	if not "Stockholm" in own:
		failed.append("the human's ports are %s" % str(own))
	var english := 0
	for port in world.ports:
		if str(port["owner"]) == "england":
			english += 1
	if english == 0:
		failed.append("England has no ports")
	Balance.player_nation = 0
	print("FAILED: %s" % ", ".join(failed) if not failed.is_empty() else "choose_nation ok")
	quit(1 if not failed.is_empty() else 0)

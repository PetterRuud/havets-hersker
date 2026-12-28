extends SceneTree

# FUN_0006a870, 0x6ab0d and 0x6b94d: what a port's pages show depends on whose port it is.
func _texts(node: Node, into: Array) -> void:
	if node is Label:
		into.append((node as Label).text)
	for child in node.get_children():
		_texts(child, into)


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var world: World = game.world
	var failed := []
	var market = game._market
	var own := {}
	var foreign := {}
	for port in world.ports:
		if own.is_empty() and str(port.get("owner", "")) == "player":
			own = port
		if foreign.is_empty() and str(port.get("owner", "")) not in ["player", "neutral", ""]:
			foreign = port
	if foreign.is_empty():
		foreign = world.ports[0]
		foreign["owner"] = "spain"
	if own.is_empty():
		own = world.ports[1]
		own["owner"] = "player"
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	for case in [[own, 0, "Stadt", true], [foreign, 0, "Stadt", false], [own, 1, "Einkaufsware", true], [foreign, 1, "Einkaufsware", false], [foreign, 1, "Produktionsstaetten", true], [own, 1, "Produktionsstaetten", false]]:
		market.show_info(world, "ports", str(case[0]["id"]), int(case[1]))
		var seen := []
		_texts(market, seen)
		if (word.call(str(case[2])) in seen) != bool(case[3]):
			failed.append("%s tab %d %s" % [str(case[0]["id"]), int(case[1]), str(case[2])])
	market.show_info(world, "ports", str(foreign["id"]), 2)
	print("PORT PAGES OWNER OK" if failed.is_empty() else "PORT PAGES OWNER FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

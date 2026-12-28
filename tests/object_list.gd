extends SceneTree

## FUN_000995d0: a lone object opens no list; company does, and a row opens that object.


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	game._chronicle_month = game.world.year * 12 + game.world.month
	game._show_chart()
	await process_frame
	var chart: Control = game.chart
	var world = game.world
	var first_port: Dictionary = world.ports[0]
	var near: Array = chart.objects_near("port", str(first_port["id"]))
	_check(near.size() >= 1 and near[0]["id"] == first_port["id"], "the clicked object comes first")
	var lonely := ""
	for port in world.ports:
		if chart.objects_near("port", str(port["id"])).size() == 1:
			lonely = str(port["id"])
			break
	_check(lonely != "", "some town stands alone")
	chart.open_list("port", lonely)
	_check(chart._list == null or not chart._list.visible, "a lone object opens no list")
	var items: Array = []
	for index in 7:
		items.append({"kind": "port", "id": "p%d" % index, "name": "P%d" % index, "owner": "player"})
	var list := ObjectList.new()
	root.add_child(list)
	var chosen: Array = []
	list.picked.connect(func(kind: String, id: String) -> void: chosen.append(id))
	list.open(items, "p0")
	list.click(Vector2(60, 20))
	_check(chosen.is_empty(), "the open row does nothing")
	list.click(Vector2(60, 45))
	_check(chosen == ["p1"], "a row opens its object")
	list.click(Vector2(170, 120))
	_check(list.first == 1, "the lower arrow scrolls")
	list.scroll(99)
	_check(list.first == 2, "the list stops at its end")
	print("object_list FAIL" if _failed else "object_list OK")
	quit(1 if _failed else 0)


var _failed := false


func _check(ok: bool, what: String) -> void:
	if not ok:
		print("FAIL ", what)
		_failed = true

extends SceneTree

# Spiel sichern and Spiel laden: a game comes back as it was, and plays on the same.
func _world(charts: Array) -> World:
	var world := World.new()
	world.new_game(charts[2], {"seed": 1540, "map": 2, "goal": Balance.GOAL_PORTS, "ports": 14, "wealth": 30000000, "level": 3, "year": 1560, "players": [true, true, false]})
	return world


func _summary(world: World) -> Array:
	var fleets: Array = []
	for owner in world.nations.keys():
		fleets.append([owner, FleetAI.nation_fleets(world.nations[owner]).size(), int(world.nations[owner]["gold"])])
	var owners: Array = []
	for port in world.ports:
		owners.append(str(port["owner"]))
	return [world.gold, world.year, world.month, world.step_in_round, world.price_word, world.goal, world.difficulty, world.chart_name, fleets, owners, FleetAI.nation_fleets(world.pirates).size(), world.score_bank, world.total_wealth(), world.discovered.size()]


func _initialize() -> void:
	var failed := []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var name := "test-roundtrip"
	var world := _world(charts)
	world.rng.seed = 12
	world.fleets.append({"id": "fleet-z", "name": "Z", "task": 2, "port_id": str(world.ports[0]["id"]), "dest_id": "", "lane": [], "anchor": Vector2(world.ports[0]["map"]), "ships": [{"type": "fluyt", "crew": 40, "guns": 4, "gun_type": 1, "shot": 80, "morale": 0, "provisions": 800, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}]})
	world.missions.offered = 3
	Diplomacy.sign_treaty(world, "france", "spain", "peace")
	for day in 70:
		world.tick_step()
		world.reports.clear()
	world.reports.append({"title": "Note", "body": "kept"})
	world.reports.append({"title": "Battle", "body": "dropped", "battle": {"fleet": {}}})
	# A yard row's cancelled order (1.3 0xc8ed0, the hull's +0x141 flag) is the port's own.
	world.ports[1]["yard_held"] = {"frigate": true}
	var error := SaveGame.save(world, name)
	if error != "":
		failed.append("save: %s" % error)
	if name not in SaveGame.names():
		failed.append("not listed")
	var before := _summary(world)

	# Into another world, as after a restart.
	var other := World.new()
	other.load_campaign()
	error = SaveGame.load_game(other, charts, name)
	if error != "":
		failed.append("load: %s" % error)
	if _summary(other) != before:
		failed.append("differs:\n%s\n%s" % [before, _summary(other)])
	if other.reports.size() != 1 or str(other.reports[0]["title"]) != "Note":
		failed.append("reports %d" % other.reports.size())
	if other.missions.offered != world.missions.offered or other.missions.offered < 3:
		failed.append("missions")
	if not Diplomacy.has(other, "france", "peace", "spain") or not is_same(other.nations["france"]["treaties"], other.treaties["france"]):
		failed.append("treaties")
	if typeof(other.fleets[-1].get("anchor")) != TYPE_VECTOR2:
		failed.append("vector lost")
	if not bool((other.ports[1].get("yard_held", {}) as Dictionary).get("frigate", false)):
		failed.append("the yard's cancelled order was lost: %s" % str(other.ports[1].get("yard_held")))

	# Both play on alike: the random numbers are saved too.
	world.reports.clear()
	other.reports.clear()
	for day in 45:
		world.tick_step()
		other.tick_step()
		world.reports.clear()
		other.reports.clear()
	if _summary(other) != _summary(world):
		failed.append("drifted:\n%s\n%s" % [_summary(world), _summary(other)])

	# Refusals.
	if SaveGame.save(world, "") == "" or SaveGame.save(world, "a/b") == "":
		failed.append("bad name saved")
	world.prize_fleet_id = "prize"
	if SaveGame.save(world, name) == "":
		failed.append("saved during the transfer")
	world.prize_fleet_id = ""
	if SaveGame.load_game(other, charts, "no-such-game") == "":
		failed.append("loaded nothing")

	# The board: load, a name from the list, the tick; deleting asks first.
	var menu: Control = preload("res://src/view/ui/start_menu.gd").new()
	root.add_child(menu)
	await process_frame
	menu.open(charts, true)
	var asked := [""]
	menu.load_game.connect(func(n: String) -> void: asked[0] = n)
	menu.click(Vector2(100, 156))
	if menu.disk_mode != "load":
		failed.append("board shut")
	var row: int = menu.saves.find(name)
	menu.click(menu.DISK_AT + menu.DISK_ROWS + Vector2(5, menu.DISK_ROW * row + 5))
	if menu.disk_name != name:
		failed.append("row %s" % menu.disk_name)
	menu.click(menu.DISK_AT + menu.DISK_OK.get_center())
	if asked[0] != "" or not menu._box.visible:
		failed.append("load while running did not ask")
	menu._box.visible = false
	menu._on_box(true)
	if asked[0] != name:
		failed.append("load not sent")
	menu.click(menu.DISK_AT + menu.DISK_DELETE.get_center())
	if name not in SaveGame.names():
		failed.append("deleted without asking")
	menu._box.visible = false
	menu._on_box(true)
	if name in SaveGame.names():
		failed.append("not deleted")
	# The remake's autosave: one slot, written at the month's start, never mid-battle or at the end.
	var kept_auto := FileAccess.get_file_as_bytes(SaveGame.path_of(SaveGame.AUTOSAVE))
	if SaveGame.autosave(world) != "" or SaveGame.AUTOSAVE not in SaveGame.names():
		failed.append("autosave not written")
	var third := World.new()
	third.load_campaign()
	if SaveGame.load_game(third, charts, SaveGame.AUTOSAVE) != "" or third.year != world.year:
		failed.append("autosave did not load")
	# Read the table itself: the rules' tests keep the English keys (GameText.start() is not
	# called), so the system locale must not decide whether this is checked.
	var ui_no = GameText.interface_table()
	for slot in [SaveGame.AUTOSAVE, SaveGame.QUICKSAVE]:
		if not ui_no is Dictionary or str(ui_no.get(slot, slot)) == slot:
			failed.append("%s has no Norwegian name" % slot)
	world.game_over = true
	if SaveGame.autosave(world) == "":
		failed.append("autosaved a finished game")
	world.game_over = false
	world.prize_fleet_id = "x"
	if SaveGame.autosave(world) == "":
		failed.append("autosaved during a prize transfer")
	world.prize_fleet_id = ""
	if kept_auto.is_empty():
		SaveGame.delete(SaveGame.AUTOSAVE)
	else:
		var back := FileAccess.open(SaveGame.path_of(SaveGame.AUTOSAVE), FileAccess.WRITE)
		back.store_buffer(kept_auto)
		back.close()
	print("SAVE GAME " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

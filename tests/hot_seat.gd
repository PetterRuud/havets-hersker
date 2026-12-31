extends SceneTree

## Two humans at one table: each plays the month in turn, keeps their own gold, fleets and ports,
## and the computers leave a parked human alone.

func _initialize() -> void:
	var failed: Array[String] = []
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	var charts: Array = game._charts
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5, "seats": [0, 2], "names": {2: "Bjarne"}, "level": 1})
	var mine: int = world.ports_held("player")
	var theirs: int = world.ports_held("spain")
	if world.seats != [0, 2] or not Seats.parked(world, "spain") or Balance.player_nation != 0:
		failed.append("seats %s" % str(world.seats))
	var fleet := {"id": "fleet-1", "name": "A", "color": Color.WHITE, "port_id": str(world.ports[0]["id"]), "dest_id": "", "lane": [], "wind": 1.0, "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [{"type": "brig", "crew": 30, "guns": 2, "gun_type": 1, "shot": 20, "morale": 0, "provisions": 400, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}]}
	world.fleets.append(fleet)
	world.gold = 12345
	var month := world.month
	Diplomacy.send(world, "player", "spain", "trade", false)
	for day in Balance.ROUND_STEPS:
		world.tick_step()
	world.reports.clear()
	if not world.seat_due or world.seat != 0:
		failed.append("the seat changed before its reports were read")
	# What the first human left on the transfer's clipboard does not pass to the second.
	world.clipboard["provisions"] = 5
	world.clipboard_place = str(world.ports[0]["id"])
	world.take_seat()
	if not world.clipboard.is_empty() or world.clipboard_place != "":
		failed.append("the clipboard passed to the next human: %s" % str(world.clipboard))
	if world.seat != 1 or Balance.player_nation != 2 or world.month != month:
		failed.append("after one round: seat %d nation %d month %d" % [world.seat, Balance.player_nation, world.month])
	var offers: Array = world.reports.filter(func(report: Dictionary) -> bool: return report.has("treaty"))
	if offers.size() != 1 or str(offers[0]["treaty"]["from"]) != "england":
		failed.append("the offer did not reach the second human: %s" % str(world.reports))
	# The answer is checked against the offers this human was put (World.treaty_offers).
	if Commands.AnswerTreaty.new("england", "trade", true).apply(world) != "" or not world.treaty_offers.is_empty():
		failed.append("the second human could not answer: %s" % str(world.treaty_offers))
	world.reports.clear()
	if not Diplomacy.has(world, "player", "trade", "england"):
		failed.append("the treaty was not signed")
	if world.captain != "Bjarne":
		failed.append("the second human is called %s" % world.captain)
	if world.ports_held("player") != theirs or world.ports_held("england") != mine:
		failed.append("ports %d %d" % [world.ports_held("player"), world.ports_held("england")])
	if not world.fleets.is_empty() or world.nations["england"]["fleets"].size() != 1 or str(fleet.get("owner", "")) != "england":
		failed.append("the fleets did not change hands")
	if world.nations.has("spain") or world.nations.has("player") or not Seats.parked(world, "england"):
		failed.append("nations %s" % str(world.nations.keys()))
	if world.gold == 12345:
		failed.append("the gold did not change hands")
	world.gold = 777
	(world.nations["england"]["fleets"][0]["ships"] as Array).clear()
	for day in Balance.ROUND_STEPS:
		world.tick_step()
	world.reports.clear()
	world.take_seat()
	if not Diplomacy.has(world, "player", "trade", "spain"):
		failed.append("the treaty did not survive the swap")
	if world.reports.filter(func(report: Dictionary) -> bool: return str(report.get("body", "")).contains("godtatt") or str(report.get("title", "")) != "").is_empty():
		failed.append("no reply came back")
	world.reports.clear()
	if world.seat != 0 or Balance.player_nation != 0 or world.month == month:
		failed.append("after the table: seat %d month %d" % [world.seat, world.month])
	if world.fleets.size() != 1 or fleet.has("owner") or world.ports_held("player") != mine:
		failed.append("the first human did not come back")
	if int(world.nations["spain"]["gold"]) > 777 + 100000 or world.nations.has("england"):
		failed.append("the parked human: %s" % str(world.nations.keys()))
	for day in Balance.ROUND_STEPS * 24:
		world.tick_step()
		world.reports.clear()
		if world.game_over:
			break
	var error := SaveGame.save(world, "hot_seat_test")
	var back := World.new()
	error += SaveGame.load_game(back, charts, "hot_seat_test")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.path_of("hot_seat_test")))
	if error != "" or back.seats != world.seats or back.seat != world.seat:
		failed.append("the save: %s" % error)
	# The game hands over: the boards shut and the next human's flag waits for a click.
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 5, "seats": [0, 1], "human": 0}, true)
	game._on_menu_new_game(game._start_menu.settings.duplicate(true))
	await process_frame
	game._chronicle_month = game.world.year * 12 + game.world.month
	game.world.has_chronicle = false
	if game._chronicle != null:
		game._chronicle.visible = false
	game.world.reports.clear()
	game.world.seat_due = true
	game._hand_over()
	await process_frame
	if Balance.player_nation != 1 or not game._round_flags.visible or not game._round_flags.waiting:
		failed.append("the handover: nation %d" % Balance.player_nation)
	await create_timer(0.1).timeout
	var click := InputEventMouseButton.new()
	click.pressed = true
	game._round_flags._gui_input(click)
	game._round_flags._gui_input(click)
	if game._round_flags.visible:
		failed.append("the flag stayed after the click")
	# Two humans in one battle: a split screen, the second half by keyboard.
	var ship := {"type": "frigate", "crew": 200, "guns": 20, "gun_type": 2, "shot": 500, "morale": 0, "provisions": 4000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
	var live: World = game.world
	var other := ""
	for owner in live.nations.keys():
		if Seats.parked(live, str(owner)):
			other = str(owner)
	var port_id := str(live.ports[0]["id"])
	var ours := {"id": "fleet-ours", "name": "A", "color": Color.WHITE, "port_id": port_id, "dest_id": "", "lane": [], "wind": 1.0, "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [ship.duplicate(true)]}
	var foes := ours.duplicate(true)
	foes["id"] = "fleet-theirs"
	foes["owner"] = other
	live.fleets.append(ours)
	# The lookout's Angriff, then the click on the pre-battle screen.
	var entry := {"owner": "player", "fleet": ours, "target": foes, "target_owner": other}
	live.pending_battles.append(entry)
	live.reports.clear()
	live.reports.push_front({"title": "Battle", "body": "", "battle": entry})
	game._on_battle_start()
	var battle: BattleSim = game._sea_battle.battle
	await process_frame
	await process_frame
	var right = game._second_battle
	if not game._sea_battle.split or not right.visible or right.human_side == game._sea_battle.human_side:
		failed.append("no split screen")
	var left = game._sea_battle
	var press := func(code: Key, shift := false, echo := false) -> void:
		var key := InputEventKey.new()
		key.keycode = code
		key.pressed = true
		key.shift_pressed = shift
		key.echo = echo
		right._unhandled_key_input(key)
	# 0x32a98: the left half's mouse is held at 315 and the view scrolls right from there.
	# (Headless the warp itself does nothing; the view scrolling right shows the hold: a mouse at
	# x 500 outside the half would scroll nothing.)
	left.scroll.x = 0.0
	left._edge_scroll(0.2, Vector2(500, 240))
	if left.scroll.x <= 0.0:
		failed.append("the mouse left the left half: scroll %s" % str(left.scroll))
	left.scroll.x = 0.0
	left._edge_scroll(0.2, Vector2(200, 240))
	if left.scroll.x != 0.0:
		failed.append("the left half scrolled with the mouse inside it")
	# FUN_0002c420: 0..315, ten dark columns, then 325..640.
	if right.view != Vector2(315, 480) or absf(right.position.x - left.position.x - 325.0 * left.scale.x) > 0.5 or not right._gap.visible:
		failed.append("the halves: %s at %s" % [str(right.view), str(right.position)])
	var speed: int = left.speed
	press.call(KEY_MINUS)
	await process_frame
	if left.speed != speed - 1 or right.speed != left.speed:
		failed.append("the keyboard's speed did not hold: %d" % right.speed)
	press.call(KEY_1)
	if right.selected.size() != 1:
		failed.append("1 chose nothing")
	var own: int = right.selected[0]
	# The ship's menu, attack and the nearest foe.
	press.call(KEY_SPACE)
	var icons: Array = right._menu.map(func(item: Dictionary) -> int: return int(item["icon"]))
	if not icons.has(right.SAIL) or not icons.has(right.ATTACK) or right._key_stage != 1:
		failed.append("the menu: %s" % str(icons))
	# Mode 7's grid starts on the middle: up is the sword.
	if int(right._menu[right._hover]["icon"]) != right.SELECT:
		failed.append("the grid opens on %d" % right._hover)
	press.call(KEY_UP)
	press.call(KEY_SPACE)
	if right._key_stage != 2 or right._is_own(right._cursor):
		failed.append("no target stage: %d" % right._key_stage)
	press.call(KEY_SPACE)
	if str((battle.units[own].get("order", {}) as Dictionary).get("kind", "")) != "attack":
		failed.append("the keyboard gave no order: %s" % str(battle.units[own].get("order", {})))
	# Sail: the pointer gathers speed, and Space sends the ship there.
	right._cursor = own
	press.call(KEY_SPACE)
	press.call(KEY_DOWN)
	press.call(KEY_SPACE)
	var start: Vector2 = right._pointer
	press.call(KEY_LEFT)
	press.call(KEY_LEFT, false, true)
	if right._key_stage != 3 or absf(start.x - right._pointer.x - 11.0) > 0.01:
		failed.append("the pointer: %s from %s" % [str(right._pointer), str(start)])
	right._pointer = right.view * 0.5
	press.call(KEY_SPACE)
	if not ["move", "flee"].has(str((battle.units[own].get("order", {}) as Dictionary).get("kind", ""))):
		failed.append("no sail order: %s" % str(battle.units[own].get("order", {})))
	# The order let the ship go (1.3 0x54b8e); the menu's middle takes it in hand again (0x5457c).
	if not right.selected.is_empty():
		failed.append("in hand after the order: %s" % str(right.selected))
	press.call(KEY_SPACE)
	press.call(KEY_SPACE)
	# Esc steps back, then lets go; Shift scrolls by 20; C is the truce; the left takes no keys.
	press.call(KEY_SPACE)
	press.call(KEY_ESCAPE)
	if right._key_stage != 0 or not right._menu.is_empty() or right.selected.is_empty():
		failed.append("Esc from the menu")
	press.call(KEY_ESCAPE)
	if not right.selected.is_empty():
		failed.append("Esc kept the ships")
	var was: Vector2 = right.scroll
	right.scroll = Vector2(100, 100)
	press.call(KEY_RIGHT, true)
	if right.scroll != Vector2(120, 100):
		failed.append("Shift+arrow: %s" % str(right.scroll))
	right.scroll = was
	press.call(KEY_C)
	if not bool(battle.truce[right.human_side]) or bool(battle.truce[left.human_side]):
		failed.append("C: %s" % str(battle.truce))
	press.call(KEY_C)
	right._cursor = own
	press.call(KEY_RIGHT)
	if right._cursor >= 0 and right._cursor != own and Vector2(battle.units[right._cursor]["pos"]).x <= Vector2(battle.units[own]["pos"]).x:
		failed.append("the arrow went the wrong way")
	# Over: the one result counts for both, and the second half goes with the first.
	game._sea_battle.visible = false
	game._on_battle_finished(battle)
	await process_frame
	await process_frame
	if not game._battle_results.visible:
		failed.append("no results after the split battle")
	if right.visible:
		failed.append("the second half stayed")
	# A parked human's port: the keyboard chooses its defender, and the clock waits for it.
	var held_port: Dictionary = live.ports[1]
	held_port["owner"] = other
	var guard_fleet := ours.duplicate(true)
	guard_fleet["id"] = "fleet-guard"
	guard_fleet["port_id"] = str(held_port["id"])
	(live.nations[other]["fleets"] as Array).append(guard_fleet)
	ours["port_id"] = str(held_port["id"])
	var raid := {"owner": "player", "fleet": ours, "port": held_port}
	live.pending_battles.append(raid)
	live.reports.clear()
	live.reports.push_front({"title": "Battle", "body": "", "battle": raid})
	game._on_battle_start()
	await process_frame
	await process_frame
	if raid.has("defended") or right.guards.is_empty() or not game._sea_battle.held:
		failed.append("no choice for the port: %s, %d" % [str(raid.get("defended", false)), right.guards.size()])
	press.call(KEY_LEFT)
	press.call(KEY_ENTER)
	if not right.guards.is_empty() or game._sea_battle.held or str(raid.get("target_owner", "")) != other:
		failed.append("the choice did not stand: %s" % str(raid.get("target_owner", "")))
	game._sea_battle.visible = false
	Balance.player_nation = 0
	print("FAILED: %s" % ", ".join(failed) if not failed.is_empty() else "hot_seat ok")
	quit(1 if not failed.is_empty() else 0)

extends SceneTree

# The chart's keys (1.3 0xc2680): 'a'..'t' open a fleet's card by its slot, the arrows step
# through the player's fleets and harbors (0x9ad20's round). The lookout's right click steps back
# (0xf4d65, 0x9b220). The sight news names its fleet and opens the card on the fleet sighted
# (0xc210a: 0xf7060, 0xf7de0), and the dispatcher drops some small news as it takes them
# (0xc1af0 after 0xd50f0). notes/ghidra/screens.md, "Closing boards".
var failed := []


func _key(keycode: Key, unicode := 0) -> void:
	var event := InputEventKey.new()
	event.keycode = keycode
	event.unicode = unicode
	event.pressed = true
	root.push_input(event)
	await process_frame
	var up := InputEventKey.new()
	up.keycode = keycode
	up.unicode = unicode
	root.push_input(up)
	await process_frame


func _letter(slot: int) -> void:
	await _key((KEY_A + slot) as Key, 0x61 + slot)


func _click(canvas_at: Vector2, button := MOUSE_BUTTON_LEFT) -> void:
	var at: Vector2 = root.get_final_transform() * canvas_at
	var move := InputEventMouseMotion.new()
	move.position = at
	move.global_position = at
	root.push_input(move)
	await process_frame
	var down := InputEventMouseButton.new()
	down.button_index = button
	down.pressed = true
	down.position = at
	down.global_position = at
	root.push_input(down)
	await process_frame
	var up := InputEventMouseButton.new()
	up.button_index = button
	up.position = at
	up.global_position = at
	root.push_input(up)
	await process_frame


func _played(game: Node) -> String:
	var shot: AudioStreamPlayer = game.voices._shot
	return "" if shot.stream == null else shot.stream.resource_path.get_file()


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


## The id of the fleet whose card is up, or "".
func _card_fleet(game: Node) -> String:
	return str(game._fleet_card.fleet_id) if game._fleet_card != null and game._fleet_card.visible else ""


## What is up: "fleet:<id>", "port:<id>" or "".
func _up(game: Node) -> String:
	if _card_fleet(game) != "":
		return "fleet:" + _card_fleet(game)
	if game._port_card.visible:
		return "port:" + str(game._port_card.port_id)
	return ""


func _initialize() -> void:
	SoundOptions.path = UserFiles.at("chart_keys_setup.ini")
	DirAccess.remove_absolute(SoundOptions.path)
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	for _i in 4:
		await process_frame
	var world: World = game.world
	world.has_chronicle = false
	game._chronicle_month = world.year * 12 + world.month
	world.reports.clear()
	world.first_tips.clear()
	game._first_help.active = false
	game._first_help.visible = false
	if game._chronicle != null and game._chronicle.visible:
		game._chronicle.close()
	game._show_chart()
	await process_frame
	SoundOptions.values["clicks"] = true
	if world.fleets.is_empty():
		game._show_harbor("portsmouth")
		await process_frame
		game._on_buy_ship("brig", true)
		await process_frame
		game._show_chart()
		await process_frame
	_check(not world.fleets.is_empty(), "no fleet")
	if world.fleets.is_empty():
		_finish()
		return

	# --- The letters (0xc2703): the fleet in the slot, by the letter the game named it by. ------
	var fleet_a: Dictionary = world.fleets[0]
	fleet_a.erase("letter")
	fleet_a["name_said"] = ["fleet", "A"]
	fleet_a["name"] = world.say(["fleet", "A"])
	var fleet_c: Dictionary = fleet_a.duplicate(true)
	fleet_c["id"] = "fleet-c"
	fleet_c["name_said"] = ["fleet", "C"]
	fleet_c["name"] = world.say(["fleet", "C"])
	var fleet_b: Dictionary = fleet_a.duplicate(true)
	fleet_b["id"] = "fleet-b"
	fleet_b["name_said"] = ["fleet", "B"]
	fleet_b["name"] = world.say(["fleet", "B"])
	# Made out of order: the slot, not the list, gives the letter and the arrows' order.
	world.fleets.append(fleet_c)
	world.fleets.append(fleet_b)
	var id_a := str(fleet_a["id"])
	_check(World.fleet_letter(fleet_a) == 0 and World.fleet_letter(fleet_b) == 1 and World.fleet_letter(fleet_c) == 2, "the slots are not A, B, C")
	game._close_boards()
	root.gui_release_focus()
	world.paused = false
	game.voices._shot.stream = null
	await _letter(0)
	_check(_card_fleet(game) == id_a, "'a' did not open fleet A's card: %s" % _up(game))
	_check(_played(game) == "mark.wav", "'a' did not click: %s" % _played(game))
	_check(world.paused, "'a' did not stop the clock")
	_check(not game.chart.list_open(), "'a' opened the list")
	game.voices._shot.stream = null
	await _letter(0)
	_check(_up(game) == "", "'a' again did not close the card: %s" % _up(game))
	_check(_played(game) == "mark.wav", "'a' again did not click")
	await _letter(2)
	_check(_card_fleet(game) == "fleet-c", "'c' did not open fleet C: %s" % _up(game))
	await _letter(1)
	_check(_card_fleet(game) == "fleet-b", "'b' did not go from C's card to B's: %s" % _up(game))
	# A slot with no fleet (0x15a50) does nothing.
	game.voices._shot.stream = null
	await _letter(4)
	_check(_card_fleet(game) == "fleet-b" and _played(game) == "", "'e' with no fleet E did something: %s" % _up(game))
	# 0x6f830 renames, the slot stays: 'b' still opens it, and a new fleet is not named B.
	game._apply(Commands.RenameFleet.new("fleet-b", "Sjøormen"))
	_check(str(fleet_b.get("name", "")) == "Sjøormen" and World.fleet_letter(fleet_b) == 1, "the rename lost the slot")
	_check(world.next_fleet_said() == ["fleet", "D"], "a new fleet is named %s beside A, a renamed B and C" % str(world.next_fleet_said()))
	game._close_boards()
	await _letter(1)
	_check(_card_fleet(game) == "fleet-b", "'b' did not open the renamed fleet")
	# Typed into a field, a letter is the field's.
	var field := LineEdit.new()
	game.ui.add_child(field)
	field.grab_focus()
	await _letter(2)
	_check(_card_fleet(game) == "fleet-b", "a letter typed in a field opened a card")
	await _key(KEY_RIGHT)
	_check(_card_fleet(game) == "fleet-b", "an arrow in a field stepped the objects")
	field.queue_free()
	await process_frame
	# With a modifier the letter is not the chart's.
	var ctrl := InputEventKey.new()
	ctrl.keycode = KEY_C
	ctrl.unicode = 0x63
	ctrl.ctrl_pressed = true
	ctrl.pressed = true
	root.push_input(ctrl)
	await process_frame
	_check(_card_fleet(game) == "fleet-b", "Ctrl+c opened a card")

	# --- The arrows (0xc27e3, 0xc28bf): the player's fleets by slot, then the known harbors. -----
	var round: Array = ["fleet:" + id_a, "fleet:fleet-b", "fleet:fleet-c"]
	for port in world.ports:
		if str(port.get("owner", "")) == "player" and world.port_known(str(port["id"])):
			round.append("port:" + str(port["id"]))
	game._close_boards()
	root.gui_release_focus()
	var seen: Array = []
	var listed := false
	for _i in round.size() + 1:
		await _key(KEY_RIGHT)
		seen.append(_up(game))
		listed = listed or game.chart.list_open()
	_check(not listed, "an arrow opened the list with the card")
	var wanted: Array = round + [round[0]]
	_check(seen == wanted, "the right arrow went %s, not %s" % [str(seen), str(wanted)])
	seen.clear()
	game._close_boards()
	for _i in round.size() + 1:
		await _key(KEY_LEFT)
		seen.append(_up(game))
	wanted = []
	for index in round.size() + 1:
		wanted.append(round[posmod(-1 - index, round.size())])
	_check(seen == wanted, "the left arrow went %s, not %s" % [str(seen), str(wanted)])
	# A button with the focus does not take the arrows.
	game._close_boards()
	await _letter(0)
	game._fleet_card._route.grab_focus()
	game.voices._shot.stream = null
	await _key(KEY_RIGHT)
	_check(_card_fleet(game) == "fleet-b", "the right arrow with a button focused went to %s" % _up(game))
	_check(_played(game) == "mark.wav", "the arrow did not click")
	root.gui_release_focus()
	game._close_boards()

	# --- The lookout's right click (0xf4d65): one back through what is in sight. -----------------
	var spot := Vector2(-1, -1)
	for port in world.ports:
		var at: Vector2 = Vector2(port.get("water", Vector2.ZERO)) + Vector2(48, 0)
		fleet_a["port_id"] = ""
		fleet_a["lane"] = []
		fleet_a["anchor"] = at
		if world.in_sight(fleet_a).is_empty():
			spot = at
			break
	_check(spot.x >= 0, "no spot at sea away from the harbors")
	var owners: Array = world.nations.keys()
	owners.sort_custom(func(a: String, b: String) -> bool: return Balance.nation_index(a) < Balance.nation_index(b))
	var low: String = owners[0]
	var high: String = owners[owners.size() - 1]
	var foe_high := {"id": "foe-high", "name": "Høy", "port_id": "", "lane": [], "anchor": spot, "ships": [{"type": "brig", "crew": 10}]}
	var foe_low := {"id": "foe-low", "name": "Lav", "port_id": "", "lane": [], "anchor": spot, "ships": [{"type": "brig", "crew": 10}]}
	# Made high first: the lookout walks the nations by number, not as the fleets were made.
	FleetAI.nation_fleets(world.nations[high]).append(foe_high)
	FleetAI.nation_fleets(world.nations[low]).append(foe_low)
	fleet_c["port_id"] = ""
	fleet_c["lane"] = []
	fleet_c["anchor"] = spot
	var order: Array = world.in_sight(fleet_a).map(func(item: Dictionary) -> String: return str(item["fleet"]["id"]) if item.has("fleet") else "port")
	_check(order == ["fleet-c", "foe-low", "foe-high"], "in sight in the order %s" % str(order))
	game._close_boards()
	await _letter(0)
	var card: Control = game._fleet_card
	_check(card.sight_index == 0, "the lookout did not open on the first in sight")
	var lookout_at: Vector2 = card._lookout.get_global_rect().get_center()
	await _click(lookout_at)
	_check(card.sight_index == 1, "the lookout's left click did not step on: %d" % card.sight_index)
	game.voices._shot.stream = null
	await _click(lookout_at, MOUSE_BUTTON_RIGHT)
	_check(card.sight_index == 0, "the lookout's right click did not step back: %d" % card.sight_index)
	_check(_played(game) == "mark.wav", "the lookout's right click did not click: %s" % _played(game))
	_check(not game._market.visible and card.visible, "the lookout's right click opened the book or closed the card")
	await _click(lookout_at, MOUSE_BUTTON_RIGHT)
	_check(card.sight_index == 2, "the right click did not go round to the last: %d" % card.sight_index)
	game._close_boards()
	if game._market.visible:
		game._on_back()

	# --- The sight news (code 2): its fleet, the fleet sighted, the card on it. -------------------
	fleet_c["port_id"] = str(world.ports[0]["id"])
	fleet_c["anchor"] = world.ports[0].get("water", Vector2.ZERO)
	for one in world.fleets:
		one.erase("met")
	world.sighted.clear()
	world.reports.clear()
	world.notices.clear()
	world.options["sight_own"] = true
	world.options["sight_foe"] = true
	Diplomacy.clear_treaties(world)
	world.look_out()
	var news: Dictionary = world.reports[0] if world.reports.size() == 1 else {}
	_check(world.reports.size() == 1, "the look-out posted %d news, not one" % world.reports.size())
	_check(str(news.get("film", "")) == "escrd02" and str(news.get("fleet_id", "")) == id_a and int(news.get("nation", -1)) == world.human_nation,
		"the sight news's fleet or nation: %s" % str(news))
	var sighted: Dictionary = news.get("sighted", {})
	_check(str(sighted.get("owner", "")) == low and str(sighted.get("id", "")) == "foe-low", "the sight news names %s, not the lower nation's fleet" % str(sighted))
	_check(World.kept(news, "body") == ["news", "FlottenInSicht", 2], "the sight news's text: %s" % str(World.kept(news, "body")))
	# Shown: the card comes with the lookout on the fleet sighted, here the higher nation's.
	news["sighted"] = {"owner": high, "id": "foe-high"}
	game._close_boards()
	game._present_report()
	_check(game._note_up() and _card_fleet(game) == id_a, "the sight news did not come with fleet A's card")
	_check(str(card.sight().get("fleet", {}).get("id", "")) == "foe-high", "the card did not look at the fleet sighted: %s" % str(card.sight().get("name", "")))
	game._drop_note()
	# The card up turns its lookout (0xf7de0).
	card.sight_index = 0
	card._show_sight()
	world.reports.append({"title": "A", "body": ["news", "FlottenInSicht", 2], "film": "escrd02", "fleet_id": id_a, "nation": world.human_nation,
		"sighted": {"owner": low, "id": "foe-low"}})
	card.sight_index = 2
	card._show_sight()
	game._present_report()
	_check(game._note_up() and _card_fleet(game) == id_a and str(card.sight().get("fleet", {}).get("id", "")) == "foe-low", "the card up did not turn its lookout")
	game._drop_note()
	game._close_boards()
	# An attack offer (code 0xc) opens the card on its target (0xc1ded).
	world.reports.clear()
	world.offer_attack({"fleet": fleet_a, "target": foe_high, "target_owner": high})
	_check(not world.reports.is_empty() and world.reports.back().get("second", {}) == {"fleet": "foe-high"}, "the attack offer names no target")
	game._present_report()
	_check(game._note_up() and _card_fleet(game) == id_a and str(card.sight().get("fleet", {}).get("id", "")) == "foe-high", "the attack offer's card did not look at its target")
	game._drop_note()
	game._close_boards()
	fleet_a.erase("declined")
	world.reports.clear()

	# --- What the dispatcher drops (0xc1af0 after 0xd50f0). ---------------------------------------
	var note := func(film: String, extra := {}) -> Dictionary:
		var report := {"title": "A", "body": ["news", "FlotteInSicht"], "film": film, "fleet_id": id_a, "nation": world.human_nation}
		report.merge(extra, true)
		return report
	# GegnerFlotten (bit 4) for a foe, never for a partner in peace; EigeneFlotten (bit 2).
	world.options["sight_foe"] = false
	_check(world.note_dropped(note.call("escrd02", {"sighted": {"owner": low, "id": "foe-low"}})), "GegnerFlotten off kept a foe in sight")
	Diplomacy.sign_treaty(world, "player", low, "peace")
	_check(not world.note_dropped(note.call("escrd02", {"sighted": {"owner": low, "id": "foe-low"}})), "a partner in peace in sight was dropped")
	Diplomacy.clear_treaties(world)
	world.options["sight_foe"] = true
	world.options["sight_own"] = false
	_check(world.note_dropped(note.call("escrd02", {"sighted": {"owner": "player", "id": "fleet-c"}})), "EigeneFlotten off kept an own fleet in sight")
	world.options["sight_own"] = true
	# An order (+0x253): fleets in sight only on the patrol (6), and seven other codes not at all.
	fleet_a["task"] = 2
	_check(world.note_dropped(note.call("escrd02", {"sighted": {"owner": low, "id": "foe-low"}})), "a fleet under an order was told of a fleet in sight")
	_check(world.note_dropped(note.call("escrd05")), "a fleet under an order was told [ZielGes]")
	_check(not world.note_dropped(note.call("escrd07")), "a fleet under an order was not told code 8")
	fleet_a["task"] = FleetAI.ORDER_PATROL
	_check(not world.note_dropped(note.call("escrd02", {"sighted": {"owner": low, "id": "foe-low"}})), "a fleet on patrol was not told of a fleet in sight")
	fleet_a["task"] = 0
	# The first help of [Verpflegung] (0xd616f) comes as its board goes, so a dropped one gives none.
	world.first_tips.clear()
	world.reports.clear()
	fleet_a["task"] = 2
	world.reports.append(note.call("escrd15"))
	game._shed_notes()
	_check(world.reports.is_empty() and world.first_tips.is_empty(), "a dropped [Verpflegung] gave its first help")
	fleet_a["task"] = 0
	world.reports.append(note.call("escrd15"))
	game._present_report()
	_check(game._note_up() and world.first_tips.is_empty(), "the first help of [Verpflegung] came before its board went")
	game._drop_note()
	_check(world.first_tips.size() == 1 and world.first_tips[0] == "ProviantEnde1", "the first help of [Verpflegung] did not come as its board went: %s" % str(world.first_tips))
	world.first_tips.clear()
	game._close_boards()
	# Another nation's news (0xc1bdd).
	_check(world.note_dropped(note.call("escrd07", {"nation": world.human_nation + 1})), "another nation's news was kept")
	# HafenVerlassen (bit 8) and HafenErreicht (bit 0x10), dropped unshown and without the clock's stop.
	world.options["port_left"] = false
	world.reports.clear()
	world.reports.append(note.call("escrd03"))
	world.paused = false
	game._process(0.0)
	_check(world.reports.is_empty() and not game._news_box.visible, "HafenVerlassen off still showed [Hafenverlassen]")
	_check(not world.paused, "the dropped news stopped the clock")
	world.options["port_left"] = true
	world.options["port_reached"] = false
	_check(world.note_dropped(note.call("escrd04")), "HafenErreicht off kept [ZielBef]")
	world.options["port_reached"] = true
	# Held behind the options board, a news goes by the options as they are when it closes.
	game._on_options()
	world.reports.clear()
	world.reports.append(note.call("escrd03"))
	_check(not game._reports_due(), "the small news did not wait behind the options board")
	world.options["port_left"] = false
	game._on_options()
	_check(not game._options.visible, "the options board did not close")
	_check(game._shed_notes() and world.reports.is_empty(), "the news held behind the options board was not dropped by its new option")
	world.options["port_left"] = true
	# An own fleet in sight again within 16 steps of the round (0xc1d4f..0xc1dbc). Through the
	# chart's loop, which asks before it shows (Game._shed_notes in _process and _present_report).
	world.reports.clear()
	var own_seen: Dictionary = note.call("escrd02", {"sighted": {"owner": "player", "id": "fleet-c"}})
	world.reports.append(own_seen)
	world.paused = false
	game._process(0.0)
	_check(game._note_up(), "the own fleet in sight was not shown the first time")
	game._drop_note()
	game._close_boards()
	world.reports.append(own_seen.duplicate(true))
	_check(game._shed_notes() and world.reports.is_empty(), "the own fleet in sight was told again within 16 steps")
	# The options board opened on the chart does not set the table back (0xc23e0 is the chart's
	# set-up, not the board's).
	game._on_options()
	game._on_options()
	world.reports.append(own_seen.duplicate(true))
	_check(game._shed_notes() and world.reports.is_empty(), "the options board set the own sightings back")
	world.step_in_round += 16
	world.reports.append(own_seen.duplicate(true))
	_check(not game._shed_notes() and world.reports.size() == 1, "the own fleet in sight was not told again after 16 steps")
	world.reports.clear()
	_finish()


func _finish() -> void:
	DirAccess.remove_absolute(SoundOptions.path)
	if failed.is_empty():
		print("CHART KEYS OK")
	else:
		print("CHART KEYS FAIL ", failed)
	quit(0 if failed.is_empty() else 1)

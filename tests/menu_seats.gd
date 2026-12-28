extends SceneTree

## The in-game start menu's nation rows (1.3 0xe0240, 0xe0080, 0xe0110, 0xdf700, 0xe0df0): a
## human's nation given to the computer, a human's name, and an online game refusing both.

const MENU := preload("res://src/view/ui/start_menu.gd")

var failed: Array[String] = []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)
		print("FAIL ", what)


func _world(charts: Array, humans: Array) -> World:
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 7, "seats": humans, "names": {1: "Bjarne", 2: "Carl"}, "level": 1, "players": [true, true, true]})
	return world


## Who sits in the chair, from now over `hand_overs` hand-overs (World.take_seat), months at most.
func _sittings(world: World, hand_overs: int, months := 8) -> Array:
	var order: Array = [world.human_nation]
	var ticks := 0
	while order.size() <= hand_overs and ticks < Balance.ROUND_STEPS * months:
		world.tick_step()
		world.reports.clear()
		ticks += 1
		# With the rounds spread over frames (the game's) tick_step makes the hand-over itself.
		if world.seat_due:
			world.take_seat()
			world.reports.clear()
		if world.human_nation != int(order[-1]):
			order.append(world.human_nation)
	return order


## A human's fleet at sea under an order, its course laid, as the human's fleets are kept.
func _fleet_at_sea(world: World, id: String) -> Dictionary:
	var water: Vector2 = world.ports[3]["water"]
	return {"id": id, "name": "S", "color": Color.WHITE, "port_id": "", "dest_id": str(world.ports[5]["id"]), "lane": [water, water], "wind": 1.0, "segment": 0, "segment_progress": 0.0, "order": {"to": str(world.ports[5]["id"])}, "task": 3, "stranded": false, "met": {},
		"ships": [{"type": "brig", "crew": 30, "guns": 2, "gun_type": 1, "shot": 20, "morale": 0, "provisions": 400, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}, {"type": "brig", "crew": 30, "guns": 2, "gun_type": 1, "shot": 20, "morale": 0, "provisions": 400, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}]}


## Whether the computer has given the fleet an order of its own, or it is gone (sunk, merged).
func _ordered_or_gone(world: World, owner: String, id: String) -> bool:
	for each: Dictionary in FleetAI.nation_fleets(world.nations.get(owner, {})):
		if str(each.get("id", "")) == id:
			return int(each.get("role", 0)) != 0
	return true


## A fleet of a parked human under an order, its course laid and a mission's object aboard.
func _ordered_fleet(world: World, owner: String) -> Dictionary:
	var home := ""
	var other := ""
	for port in world.ports:
		if str(port["owner"]) == owner and home == "":
			home = str(port["id"])
		elif other == "":
			other = str(port["id"])
	var fleet := {"id": "fleet-77", "name": "Z", "owner": owner, "port_id": home, "dest_id": other, "lane": [Vector2(10, 10), Vector2(20, 20)], "segment": 0, "segment_progress": 0.0, "order": {"to": other}, "task": 2, "role": 2,
		"ships": [{"type": "fluyt", "crew": 40, "guns": 4, "gun_type": 1, "shot": 80, "morale": 0, "provisions": 800, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0, "mission_object": "schatz", "mission_owner": owner},
			{"type": "brig", "crew": 30, "guns": 2, "gun_type": 1, "shot": 20, "morale": 0, "provisions": 400, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}]}
	FleetAI.nation_fleets(world.nations[owner]).append(fleet)
	return fleet


## The first order of the catalog of that type (MISSION.INI).
func _mission_of(world: World, kind: String) -> int:
	for entry: Dictionary in world.missions.catalog:
		if str(entry.get("type", "")) == kind:
			return int(entry.get("id", 0))
	return 0


func _key(menu: Control, code: Key, letter := "") -> void:
	var key := InputEventKey.new()
	key.keycode = code
	key.unicode = letter.unicode_at(0) if letter != "" else 0
	key.pressed = true
	menu._unhandled_key_input(key)


func _type(menu: Control, text: String) -> void:
	for letter in text:
		_key(menu, KEY_A, letter)


func _played(game: Node) -> String:
	var shot: AudioStreamPlayer = game.voices._shot
	return "" if shot.stream == null else shot.stream.resource_path.get_file()


func _icon(row: int) -> Vector2:
	return Vector2(MENU.NATION_ICON_X + 6, float(MENU.NATION_Y[row]) + 6)


func _name(row: int) -> Vector2:
	return Vector2(MENU.NATION_NAME_X + 60, float(MENU.NATION_Y[row]) + 10)


func _initialize() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	Seats.remote = []

	# --- A parked human given to the computer (0xdf819): the seat goes at once, the fleets lose
	# their order and course (+0x253, +0x1cc, +0x1cd), the mission's object comes off (0xefb60).
	var world := _world(charts, [0, 1, 2])
	var third: String = Balance.NATION_IDS[2]
	var fleet := _ordered_fleet(world, third)
	world.held_news["2"] = [{"title": "Held", "body": "for Carl"}]
	var at_sea := _fleet_at_sea(world, "fleet-78")
	at_sea["owner"] = third
	FleetAI.nation_fleets(world.nations[third]).append(at_sea)
	_check(Commands.LeaveSeat.new(2).apply(world) == "", "a parked human could not leave")
	_check(int(at_sea.get("role", -1)) == 0 and (at_sea["lane"] as Array).is_empty() and at_sea.get("anchor") == world.ports[3]["water"], "the fleet at sea kept its course or lost its place: %s" % str(at_sea))
	_check(world.seats == [0, 1] and not Seats.parked(world, third), "the seats after a parked human left: %s" % str(world.seats))
	var entry: Dictionary = world.nations[third]
	_check(not entry.has("seat") and not entry.has("captain") and not entry.has("human"), "the computer's entry kept the human's: %s" % str(entry.keys()))
	_check(int(fleet.get("role", -1)) == 0 and not fleet.has("task") and (fleet["lane"] as Array).is_empty() and str(fleet["dest_id"]) == "" and (fleet["order"] as Dictionary).is_empty(), "the fleet kept its order or course: %s" % str(fleet))
	# 0xefb60 takes the cursor's objects (the chair's), never the leaving row's own, and only when the
	# leaving row's order is at status 8 to 11; this one has none.
	_check((fleet["ships"][0] as Dictionary).has("mission_object"), "a parked human's own object came off as they left")
	_check(not world.held_news.has("2"), "the news held for the human stayed")
	_check(_sittings(world, 4) == [0, 1, 0, 1, 0], "the chair after a parked human left: %s" % str(_sittings(world, 0)))
	# The computer gives the fleets an order of its own (FUN_00107dd0, FleetAI.give_orders).
	var unordered := 0
	for each: Dictionary in FleetAI.nation_fleets(world.nations[third]):
		if not (each.get("ships", []) as Array).is_empty() and int(each.get("role", 0)) == 0:
			unordered += 1
	_check(unordered == 0 and _ordered_or_gone(world, third, "fleet-78"), "%d of the computer's fleets have no order after two months" % unordered)
	# Seats.sit keeps the leaving human's own captain in their entry, not the next one's.
	_check(world.human_nation == 0 and str(world.nations[Balance.NATION_IDS[1]].get("captain", "")) == "Bjarne" and Seats.captain_of(world, 1) == "Bjarne", "the parked captain is %s" % str(world.nations[Balance.NATION_IDS[1]].get("captain", "")))

	# --- 0xefc30 under a parked human's order at status 10 (a capture) or 8 (a ware order's object
	# aboard): the chair's objects come off its ships (0xefb60 with 0), the ships stay. Under an
	# escort (status 9) each ship that bore one is freed (0x145d0 with 0xff), and a fleet left with
	# none is gone (issue #36, with the object per ship of #29).
	for leaving_kind in ["kapern", "ware", "eskort"]:
		world = _world(charts, [0, 1, 2])
		third = Balance.NATION_IDS[2]
		var leaving_id := _mission_of(world, leaving_kind)
		world.nations[third]["seat"] = {"missions": {"phase": "active", "stage": "capture" if leaving_kind == "kapern" else "carrying", "mission_id": leaving_id}}
		var chest_fleet := _fleet_at_sea(world, "fleet-90")
		(chest_fleet["ships"][0] as Dictionary)["mission_object"] = "schatz"
		(chest_fleet["ships"][0] as Dictionary)["mission_owner"] = "player"
		# The leaving human's own object on the chair's other ship (+0xb theirs) stays: 0xefb60 takes
		# the cursor's alone, and the chair does not carry it (0xefaa0).
		(chest_fleet["ships"][1] as Dictionary)["mission_object"] = "schatz"
		(chest_fleet["ships"][1] as Dictionary)["mission_owner"] = "player"
		world.fleets.append(chest_fleet)
		var lone := _fleet_at_sea(world, "fleet-91")
		(lone["ships"] as Array).resize(1)
		(lone["ships"][0] as Dictionary)["mission_object"] = "schatz"
		(lone["ships"][0] as Dictionary)["mission_owner"] = "player"
		world.fleets.append(lone)
		(chest_fleet["ships"][1] as Dictionary)["mission_owner"] = third
		_check(not Missions.carries_own({"ships": [chest_fleet["ships"][1]]}), "the chair carries another nation's object")
		_check(Commands.LeaveSeat.new(2).apply(world) == "", "a parked human under an order could not leave")
		_check(str((chest_fleet["ships"].back() as Dictionary).get("mission_owner", "")) == third, "the leaving human's object on the chair's ship came off")
		if leaving_kind != "eskort":
			_check(not (chest_fleet["ships"][0] as Dictionary).has("mission_object") and (chest_fleet["ships"] as Array).size() == 2, "%s: the chair's chest stayed or its ship went: %s" % [leaving_kind, str(chest_fleet["ships"])])
			_check(world.fleets.has(lone) and not (lone["ships"][0] as Dictionary).has("mission_object"), "%s: the lone ship's chest stayed or its fleet went" % leaving_kind)
		else:
			_check((chest_fleet["ships"] as Array).size() == 1 and Missions.owner_of(chest_fleet["ships"][0]) == third, "status 9: the chest's ship was not freed, or the other was: %s" % str(chest_fleet["ships"]))
			_check(not world.fleets.has(lone), "status 9: a fleet with no ship left stayed")
	# A parked human with no order running leaves the chair's chests alone.
	world = _world(charts, [0, 1, 2])
	var kept_chest := _fleet_at_sea(world, "fleet-92")
	(kept_chest["ships"][0] as Dictionary)["mission_object"] = "schatz"
	(kept_chest["ships"][0] as Dictionary)["mission_owner"] = "player"
	world.fleets.append(kept_chest)
	_check(Commands.LeaveSeat.new(2).apply(world) == "" and (kept_chest["ships"][0] as Dictionary).has("mission_object"), "with no order the chair's chest came off")

	# --- An object's nation (+0xb) follows its human through the seats: the chair's capture object
	# on its prey is "player" while they sit and their nation's while parked (Seats._rename).
	var seated := _world(charts, [0, 1, 2])
	var prey := _ordered_fleet(seated, Balance.NATION_IDS[3])
	(prey["ships"][1] as Dictionary)["mission_object"] = "krone"
	(prey["ships"][1] as Dictionary)["mission_owner"] = "player"
	Seats.sit(seated, seated.seats.find(1))
	_check(Missions.owner_of(prey["ships"][1]) == Balance.NATION_IDS[0] and Missions.owner_of(prey["ships"][0]) == Balance.NATION_IDS[3], "a parked human's object did not take their nation: %s" % str(prey["ships"]))
	Seats.sit(seated, seated.seats.find(0))
	_check(Missions.owner_of(prey["ships"][1]) == "player", "the object did not come back to the chair: %s" % str(prey["ships"][1]))

	# --- The names (0xe0110, 0x161b0): the chair's, a parked human's, 15 letters.
	_check(Commands.NameCaptain.new(0, "Ada").apply(world) == "" and world.captain == "Ada", "the chair's captain was not named")
	_check(Commands.NameCaptain.new(1, "Bo").apply(world) == "" and Seats.captain_of(world, 1) == "Bo", "the parked captain was not named")
	_check(Commands.NameCaptain.new(0, "Adalbert von Hohenstein").apply(world) == "" and world.captain == "Adalbert von Ho", "a long name was not cut to 15: %s" % world.captain)
	_check(Commands.NameCaptain.new(0, "  ").apply(world) != "" and world.captain == "Adalbert von Ho", "an empty name was taken")
	_check(Commands.NameCaptain.new(2, "Cid").apply(world) != "", "a computer's nation was named")
	_check(_sittings(world, 1) == [0, 1] and world.captain == "Bo", "the parked captain's name did not come with the chair: %s" % world.captain)

	# --- The human in the chair given to the computer: at Continue (World.leave_chair, issue #26) the
	# rest of the round is the computer's and the next human has the chair, whose round starts as the
	# cursor reaches them.
	world = _world(charts, [0, 1, 2])
	var first: String = Balance.NATION_IDS[0]
	world.step_in_round = 20
	var chair_fleet := _fleet_at_sea(world, "fleet-1")
	world.fleets.append(chair_fleet)
	# Under its own capture (status 10) the chair's human leaves at the hand-over, and the cursor is
	# then theirs: their own chest comes off (0xefb60), the ship stays.
	world.missions.phase = "active"
	world.missions.stage = "capture"
	world.missions.mission_id = _mission_of(world, "kapern")
	world.missions.deadline = world.price_word + 1000
	(chair_fleet["ships"][1] as Dictionary)["mission_object"] = "schatz"
	(chair_fleet["ships"][1] as Dictionary)["mission_owner"] = "player"
	_check(Commands.LeaveSeat.new(0).apply(world) == "", "the chair's human could not leave")
	_check(world.seat_leaving == 0 and world.step_in_round == 20 and world.seats == [0, 1, 2], "the leave was not marked: %d %d %s" % [world.seat_leaving, world.step_in_round, str(world.seats)])
	# Bjarne's news waits for his round, which comes after the rest of the leaving round.
	world.held_news["1"] = [{"title": "for Bjarne", "body": "held", "mood": "", "film": ""}]
	world.leave_chair()
	# 1.3 steps 20 to 62 sailed as the computer's, and its round end on 0x3f: the planner's step
	# counter (0x1a6c0c, round_phase) stands at 63 as at a computer's round end.
	_check(world.round_phase == Balance.SAILING_STEPS + 1 and world.human_nation == 1 and world.seats == [1, 2] and world.seat_leaving == -1 and not world.rounds_open and world.seat_due and not world.seat_arriving, "the rest of the leaving round: phase %d, chair %d, seats %s, open %s, due %s" % [world.round_phase, world.human_nation, str(world.seats), world.rounds_open, world.seat_due])
	_check(world.held_news.is_empty() and world.reports.filter(func(report: Dictionary) -> bool: return str(report.get("title", "")) == "for Bjarne").size() == 1, "Bjarne's round did not start once as the cursor reached him: %s" % str(world.reports))
	_check(world.nations.has(first) and not Seats.parked(world, first) and (world.nations[first].get("plan", {}) as Dictionary).size() > 0, "the leaving nation is not the computer's")
	world.reports.clear()
	var chair := _sittings(world, 2)
	_check(chair == [1, 2, 1], "the chair after the chair's human left: %s" % str(chair))
	_check(world.seats == [1, 2] and world.seat_leaving == -1 and not world.seat_taken, "the seats after the chair's human left: %s %d" % [str(world.seats), world.seat_leaving])
	_check((chair_fleet["ships"] as Array).size() == 2 and not (chair_fleet["ships"][1] as Dictionary).has("mission_object"), "the leaving chair's own chest stayed aboard: %s" % str(chair_fleet["ships"]))
	# Its fleet went with the nation to the computer, its order and course gone.
	_check(FleetAI.nation_fleets(world.nations[first]).has(chair_fleet) and str(chair_fleet.get("owner", "")) == first and (chair_fleet["lane"] as Array).is_empty() and not chair_fleet.has("task"), "the chair's fleet: %s" % str(chair_fleet))
	_sittings(world, 4)
	_check(_ordered_or_gone(world, first, "fleet-1"), "the chair's fleet has no order from the computer after two months")
	# The other human beaten before the hand-over: the mark goes, the one left stays.
	world = _world(charts, [0, 2])
	_check(Commands.LeaveSeat.new(0).apply(world) == "", "one of two humans could not leave")
	Seats.drop_parked(world, Balance.NATION_IDS[2])
	world.take_seat()
	_check(world.seat_leaving == -1 and world.seats == [0], "the mark outlived the other human: %d %s" % [world.seat_leaving, str(world.seats)])

	# --- The last human stays (0xe00dc), and only a human's nation leaves.
	world = _world(charts, [0, 2])
	_check(Commands.LeaveSeat.new(0).apply(world) == "", "one of two humans could not leave")
	_check(Commands.LeaveSeat.new(2).apply(world) != "" and world.seats == [0, 2], "the last human left")
	_check(Commands.LeaveSeat.new(1).apply(world) != "", "a computer's nation left a seat")
	# Saved between the mark and the hand-over, the leave goes on in the loaded game.
	var name := "test-menu-seats"
	_check(SaveGame.save(world, name) == "", "not saved")
	var other := World.new()
	other.load_campaign()
	_check(SaveGame.load_game(other, charts, name) == "", "not loaded")
	SaveGame.delete(name)
	_check(other.seat_leaving == 0 and other.step_in_round == world.step_in_round, "the leave was not saved: %d %d" % [other.seat_leaving, other.step_in_round])
	other.leave_chair()
	_check(other.human_nation == 2 and other.seats == [2] and not other.rounds_open, "the loaded leave: %d %s" % [other.human_nation, str(other.seats)])
	var alone := _sittings(other, 1, 3)
	_check(alone == [2] and other.human_nation == 2 and not other.seat_due, "the one human left had the chair passed: %s" % str(alone))

	# --- Online the seats are the other machines' (notes/multiplayer.md): both refuse.
	world = _world(charts, [0, 1, 2])
	Seats.remote = [1]
	_check(Commands.LeaveSeat.new(2).apply(world) != "" and world.seats == [0, 1, 2], "a seat changed online")
	_check(Commands.NameCaptain.new(0, "Ada").apply(world) != "" and world.captain != "Ada", "a captain was named online")
	Seats.remote = []
	# Both go over the wire as plain data.
	var leave = Commands.from_wire(Commands.to_wire(Commands.LeaveSeat.new(2)))
	var named = Commands.from_wire(Commands.to_wire(Commands.NameCaptain.new(1, "Bo")))
	_check(leave is Commands.LeaveSeat and leave.nation == 2 and named is Commands.NameCaptain and named.nation == 1 and named.captain_name == "Bo", "the wire lost a row's command")

	await _menu(charts)
	if failed.is_empty():
		print("MENU SEATS OK")
	quit(0 if failed.is_empty() else 1)


## The rows on the menu over a running game.
func _menu(_charts: Array) -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await process_frame
	var menu: Control = game._start_menu
	menu.settings.merge({"map": 0, "year": 1540, "seed": 1540, "seats": [0, 1, 2], "human": 0, "names": {1: "Bjarne", 2: "Carl"}, "players": [true, true, true]}, true)
	menu.fresh = true
	menu.new_game.emit(menu.settings.duplicate(true))
	menu.click(Vector2(100, 228))
	for _i in 4:
		await process_frame
	var world: World = game.world
	world.reports.clear()
	world.first_tips.clear()
	game._first_help.active = false
	game._first_help.visible = false
	if game._chronicle != null and game._chronicle.visible:
		game._chronicle.close()
	game._show_chart()
	game._show_start_menu()
	_check(menu.visible and menu._in_game() and menu._switchable == [0, 1, 2], "the in-game rows: %s" % str(menu._switchable))
	_check(menu._world_name(1) == "Bjarne" and menu._world_kind(3) == MENU.KIND_COMPUTER, "the rows' names or kinds: %s" % menu._world_name(1))

	# The name (0xe0110): no sound as the typing starts; Return clicks and takes two letters or
	# more, under two [KurzerName] and the old name; Escape clicks and keeps it.
	game.voices._shot.stream = null
	menu.click(_name(1))
	_check(menu.row_naming == 1 and menu._typed == "Bjarne" and _played(game) == "", "the typing did not start quietly: %d %s" % [menu.row_naming, _played(game)])
	for _i in 6:
		_key(menu, KEY_BACKSPACE)
	_type(menu, "Q")
	game.voices._shot.stream = null
	_key(menu, KEY_ENTER)
	_check(menu.row_naming == -1 and Seats.captain_of(world, 1) == "Bjarne" and menu._warn.visible, "a one-letter name was taken")
	menu._warn.visible = false
	menu.click(_name(1))
	_type(menu, "x")
	game.voices._shot.stream = null
	_key(menu, KEY_ESCAPE)
	_check(menu.row_naming == -1 and Seats.captain_of(world, 1) == "Bjarne" and _played(game) == "mark.wav", "Escape did not keep the old name: %s %s" % [Seats.captain_of(world, 1), _played(game)])
	# Another human's name: what was typed goes and the typing moves (0xe0f4d..0xe0fe2).
	menu.click(_name(1))
	_type(menu, "a")
	menu.click(_name(2))
	_check(menu.row_naming == 2 and menu._typed == "Carl" and Seats.captain_of(world, 1) == "Bjarne", "the typing did not move: %d %s" % [menu.row_naming, Seats.captain_of(world, 1)])
	for _i in 4:
		_key(menu, KEY_BACKSPACE)
	_type(menu, "Dag")
	_key(menu, KEY_ENTER)
	_check(Seats.captain_of(world, 2) == "Dag", "the parked captain was not renamed: %s" % Seats.captain_of(world, 2))
	# A computer's name is not typed.
	menu.click(_name(3))
	_check(menu.row_naming == -1, "a computer's name was typed")
	# Save under a name being typed takes it as it stands (0xe0e7f..0xe0ebb).
	menu.click(_name(0))
	for _i in 20:
		_key(menu, KEY_BACKSPACE)
	_type(menu, "E")
	menu._press("save")
	_check(world.captain == "E" and menu.disk_mode == "save", "Save did not take the typed name: %s" % world.captain)
	menu.disk_mode = ""

	# The symbol (0xe0080): a human turns computer with a click, and back; the last human does not
	# turn and nothing sounds; a computer at the opening does not turn.
	game.voices._shot.stream = null
	menu.click(_icon(2))
	_check(menu.leaving == [2] and _played(game) == "mark.wav" and menu._world_kind(2) == MENU.KIND_COMPUTER, "the row did not turn: %s %s" % [str(menu.leaving), _played(game)])
	menu.click(_icon(2))
	_check(menu.leaving.is_empty() and world.seats == [0, 1, 2], "the row did not turn back: %s" % str(menu.leaving))
	menu.click(_icon(1))
	menu.click(_icon(2))
	game.voices._shot.stream = null
	menu.click(_icon(0))
	_check(menu.leaving == [1, 2] and _played(game) == "", "the last human turned: %s" % str(menu.leaving))
	menu.click(_icon(3))
	_check(menu.leaving == [1, 2], "a computer turned")
	# Online nothing turns.
	Seats.remote = [1]
	menu.click(_icon(1))
	_check(menu.leaving == [1, 2] and menu.message != "", "a row turned online")
	Seats.remote = []
	menu.click(_icon(1))
	# Continue gives the rows away: the parked one at once, and the chair's, whose round goes on as
	# the computer's behind its flag (World.leave_chair) while the next human has the chair.
	menu.click(_icon(0))
	_check(menu.leaving == [2, 0], "the rows to give: %s" % str(menu.leaving))
	world.step_in_round = 30
	# The leaver's choices and unread news do not pass to the next human.
	game.selected_fleet_id = "leaver's fleet"
	world.reports.append({"title": "for the leaver", "body": "unread"})
	menu._press("start")
	_check(game.selected_fleet_id == "" and world.reports.is_empty() and str(world.port_by_id(game.current_port_id).get("owner", "")) == "player", "the leaver's view stayed: %s %d %s" % [game.selected_fleet_id, world.reports.size(), game.current_port_id])
	_check(not menu.visible and world.seats == [1] and world.human_nation == 1 and world.seat_leaving == -1 and world.rounds_open and world.round_playing == Balance.NATION_IDS[0] and world.round_left == Balance.SAILING_STEPS + 1 - 30 and not game._turn_ended and world.paused, "Continue did not give the rows away: %s %d %d %s %s %s" % [str(world.seats), world.human_nation, world.seat_leaving, world.rounds_open, game._turn_ended, world.paused])
	# The view plays the rest of the round and the computers' behind the flags, a slice a frame.
	for _frame in 3000:
		if not world.rounds_open:
			break
		if game._chronicle != null and game._chronicle.visible:
			game._chronicle.close()
		if game._report.visible:
			game._dismiss_report()
		await process_frame
	_check(not world.rounds_open and world.human_nation == 1 and not world.seat_due and world.seats == [1], "the chair after Continue: %d %s open %s" % [world.human_nation, str(world.seats), world.rounds_open])
	# Opened again, the one human left has no symbol to switch.
	game._show_start_menu()
	_check(menu._switchable.is_empty() and menu._world_kind(0) == MENU.KIND_COMPUTER and menu._world_kind(1) == MENU.KIND_HUMAN, "the rows after the leave: %s" % str(menu._switchable))
	game.queue_free()
	await process_frame

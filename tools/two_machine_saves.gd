extends SceneTree

## Issue #5, step 9 of the two-machine check (notes/multiplayer.md): the two prepared saves of an online
## game, written among this machine's saves (the host's, the Mac). Not part of the suite; run by hand,
## again after a change of SaveGame.VERSION:
##   Godot --headless --path . -s tools/two_machine_saves.gd [-- check]
##
## Both: the historical map, the host England, the other player France by the name "PC", password
## "sjekk". Load one, host it by address or by code, and join as "PC" with the password.
## - "Sjekk seier": France's turn. The goal is one port more than France holds; its war fleet lies at
##   Bahia's gate, which has no fort. The PC attacks the port, ends its round and wins; the Mac loses.
## - "Sjekk tap": England's turn. France has no port and one crippled brig, on the same spot of the sea
##   as England's war fleet. The Mac attacks it, ends its round, and the PC is out.
## `check` then plays both through two whole games in this process, the battles fought unseen.

const PLAYER := "PC"
const PASSWORD := "sjekk"
const WIN := "Sjekk seier"
const LOSS := "Sjekk tap"
const PORT := 24791
const SAVES := "user://saves"

var failed := []
var charts: Array = []


func _initialize() -> void:
	charts = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	_write(_win(), WIN)
	_write(_loss(), LOSS)
	if OS.get_cmdline_user_args().has("check"):
		await process_frame
		await _check(WIN, 1)
		await _check(LOSS, 0)
	# A script saves in a folder of its own (UserFiles); the game reads this one.
	if failed.is_empty():
		DirAccess.make_dir_recursive_absolute(SAVES)
		for save_name: String in [WIN, LOSS]:
			var file := "%s/%s%s" % [SAVES, save_name, SaveGame.EXTENSION]
			if DirAccess.copy_absolute(SaveGame.path_of(save_name), file) != OK:
				failed.append("%s was not copied" % save_name)
			print("wrote ", ProjectSettings.globalize_path(file))
	print("TWO MACHINE SAVES " + ("OK" if failed.is_empty() else "FAIL " + "; ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _new_world(seed_value: int) -> World:
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": seed_value, "level": 2, "seats": [0, 1], "names": {0: "Mac", 1: PLAYER}})
	world.captain = "Mac"
	return world


func _win() -> World:
	var world := _new_world(91)
	Seats.next(world)
	world.goal = Balance.GOAL_PORTS
	world.goal_ports = world.ports_held("player") + 1
	var bahia: Dictionary = world.port_by_id("bahia")
	# Each new game rolls its forts (PortRoll).
	for key: String in ["fort_level", "fort_ordered", "fort_cannons", "fort_shot", "fort_garrison", "fort_damage"]:
		bahia[key] = 0
	if not world.discovered.has("bahia"):
		world.discovered.append("bahia")
	var fleet := _fleet(world, bahia.get("water", bahia["map"]), ["frigate", "frigate"], 0)
	fleet["port_id"] = "bahia"
	fleet["at_gate"] = true
	world.fleets.append(fleet)
	return world


func _loss() -> World:
	var world := _new_world(92)
	var at := Vector2(world.port_by_id("portsmouth")["water"]) + Vector2(-30, 10)
	world.fleets.append(_fleet(world, at, ["galleon", "galleon", "frigate"], 0))
	for port: Dictionary in world.ports:
		if str(port["owner"]) == "france":
			port["owner"] = "neutral"
	var last := _fleet(world, at, ["brig"], 90)
	last["owner"] = "france"
	last["id"] = "france-1"
	# A new game starts at peace (Diplomacy.start_treaties), and the lookout offers only foes.
	for kind: String in Diplomacy.KINDS:
		for pair: Array in [["player", "france"], ["france", "player"]]:
			if Diplomacy.has(world, pair[0], kind, pair[1]):
				(world.treaties[pair[0]][kind] as Array).erase(pair[1])
	var theirs: Array = FleetAI.nation_fleets(world.nations["france"])
	theirs.clear()
	theirs.append(last)
	return world


func _fleet(world: World, at: Vector2, kinds: Array, damage: int) -> Dictionary:
	var ships: Array = []
	for kind: String in kinds:
		var ship := {"type": kind, "cargo": {}}
		world.name_ship(ship, "player")
		world.prepare_ship(ship)
		ship.merge({"crew": 20 if damage > 0 else 120, "guns": 0 if damage > 0 else 20, "gun_type": 2, "shot": 0 if damage > 0 else 300,
			"provisions": 2000, "damage": damage, "morale": 0}, true)
		ships.append(ship)
	var named: Variant = world.next_fleet_said()
	return {"id": world.next_fleet_id(), "name": world.say(named), "name_said": named, "color": "red", "port_id": "", "dest_id": "",
		"lane": [], "anchor": at, "task": 2, "ships": ships}


func _write(world: World, save_name: String) -> void:
	var state := SaveGame.state_of(world)
	state["online"] = {"seats": {1: PLAYER}, "ids": {}, "password": NetLink.hash_of(PASSWORD)}
	var problem := SaveGame.write(state, save_name)
	if problem != "":
		failed.append("%s: %s" % [save_name, problem])


func _branch(branch_name: String) -> Array:
	var holder := Node.new()
	holder.name = branch_name
	root.add_child(holder)
	set_multiplayer(SceneMultiplayer.new(), NodePath("/root/" + branch_name))
	var link := NetLink.new()
	link.name = "Net"
	holder.add_child(link)
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	game.net_link = link
	holder.add_child(game)
	return [link, game, holder]


func _wait(check: Callable, frames := 600) -> bool:
	for _i in frames:
		if check.call():
			return true
		await process_frame
	return check.call()


## Loads the save on the host's game, joins as the PC, fights the prepared battle at the machine whose
## turn it is, ends the round, and looks at both screens.
func _check(save_name: String, attacker: int) -> void:
	var host_side := _branch("Host" + str(attacker))
	var guest_side := _branch("Guest" + str(attacker))
	var host: NetLink = host_side[0]
	var guest: NetLink = guest_side[0]
	var a: Node = host_side[1]
	var b: Node = guest_side[1]
	for _i in 4:
		await process_frame
	a._start_menu.net_link = host
	b._start_menu.net_link = guest
	a._watch_net()
	b._watch_net()
	a._start_menu.online.port = PORT + attacker
	a._on_menu_load(save_name)
	var board: Control = a._start_menu.online
	board.click(board.row_rect(0).get_center())
	guest.join(PLAYER, "127.0.0.1", PORT + attacker, PASSWORD)
	if not await _wait(func() -> bool: return b._online and b._game_running and a._game_running):
		failed.append("%s: the PC did not get its seat (%s)" % [save_name, a._start_menu.message])
		return
	var at: Node = b if attacker == 1 else a
	var other: Node = a if attacker == 1 else b
	if not await _wait(func() -> bool: return not at._waiting_online and other._waiting_online):
		failed.append("%s: the turn is not at the attacker's machine" % save_name)
		return
	var world: World = at.world
	var refused := "no target"
	if attacker == 1:
		refused = at.session.submit(Commands.AttackPort.new(str(world.fleets[-1]["id"]), "bahia"))
	else:
		for seen: Dictionary in world.in_sight(world.fleets[-1]):
			if seen.has("fleet") and bool(seen["hostile"]):
				refused = at.session.submit(Commands.AttackFleet.new(str(world.fleets[-1]["id"]), str(seen["fleet"]["id"]), str(seen["owner"]), str(seen["name"])))
	if refused != "":
		failed.append("%s: no attack: %s" % [save_name, refused])
		return
	var entry: Dictionary = world.pending_battles.pop_back()
	world.reports.clear()
	world.fight_battle(entry)
	if attacker == 1 and str(world.port_by_id("bahia")["owner"]) != "player":
		failed.append("%s: Bahia held" % save_name)
	if attacker == 0 and world._nation_alive("france"):
		failed.append("%s: France still has a ship" % save_name)
	world.prize_fleet_id = ""
	world.reports.clear()
	world._round_end()
	if attacker == 1:
		if not world.game_over or world.winner != "player":
			failed.append("%s: France did not win (over %s, winner %s)" % [save_name, world.game_over, world.winner])
		if not await _wait(func() -> bool: return a._report.visible and a._report_body.text == GameText.ui("%s has reached the goal of the game. You have lost.") % PLAYER):
			failed.append("%s: the Mac was not told it lost" % save_name)
	else:
		if not await _wait(func() -> bool: return b._report.visible and b._report_body.text == b.world.say(["news", "TextLooser"])):
			failed.append("%s: the PC was not told it is out" % save_name)
		if world.game_over or host.online_seats().has(1):
			failed.append("%s: a seat still waits for France" % save_name)
	print("checked ", save_name)
	host.leave()
	guest.leave()
	for _i in 10:
		await process_frame
	host_side[2].queue_free()
	guest_side[2].queue_free()
	await process_frame

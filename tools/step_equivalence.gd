extends SceneTree

## Runs a seeded game for some months with the human's fleets under trade orders and prints the
## save's hash, so a change to the step can be checked to leave the simulation as it was. With
## "walk" the step stops after every news (World.stop_mid_step) and is resumed at once.
## Run: Godot --headless --path . -s tools/step_equivalence.gd [-- months off|walk]

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var months := int(args[0]) if args.size() > 0 else 4
	var walk := args.size() > 1 and args[1] == "walk"
	var result := run(months, walk, args[2] if args.size() > 2 else "")
	print("EQ months %d %s stops %d hash %s" % [months, "walk" if walk else "off", result[1], result[0]])
	quit()


## [the save's hash, the walk's stops]; with dump, the state key by key into that file.
static func run(months: int, walk: bool, dump := "") -> Array:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.new_game(charts[0], {"seed": 1540, "level": 3})
	world.stop_for_battles = false
	world.stop_mid_step = walk
	world.gold = 200000
	for port in world.ports:
		if str(port["id"]) not in world.discovered:
			world.discovered.append(str(port["id"]))
	for index in 8:
		var hull: String = ["fluyt", "brig", "frigate"][index % 3]
		var crew: int = {"fluyt": 40, "frigate": 200, "brig": 40}[hull]
		var ship := {"type": hull, "crew": crew, "guns": 4, "gun_type": 2, "shot": 100, "morale": 0, "provisions": crew * 20, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
		world.fleets.append({"id": "fleet-eq-%d" % index, "name": "Eq %d" % index, "task": Planner.ORDER_TRADE if index < 6 else 0,
			"port_id": str(world.ports[index % world.ports.size()]["id"]), "dest_id": "", "lane": [], "ships": [ship, ship.duplicate()]})
	var stops := 0
	for month in months:
		for i in Balance.ROUND_STEPS:
			world.apply_orders()
			world.tick_step()
			while not world.step_walk.is_empty():
				stops += 1
				world.tick_step()
			var guard := 0
			while world.rounds_open and guard < 50:
				guard += 1
				world.run_rounds()
				world.reports.clear()
			world.seat_due = false
			world.reports.clear()
	# The game's id comes from the clock.
	world.game_id = 0
	if dump != "":
		var state := SaveGame.state_of(world)
		var out := FileAccess.open(dump, FileAccess.WRITE)
		for key in state.keys():
			out.store_line("%s %s" % [key, var_to_str(state[key]).sha256_text()])
		out.store_line(var_to_str(state))
	return [SaveGame.to_bytes(world).hex_encode().sha256_text(), stops]

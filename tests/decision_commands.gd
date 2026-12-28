extends SceneTree

# notes/multiplayer.md, step 1: the player's decisions that the view used to make on the world
# itself are commands now, so a host can check them; and the view gives them to its Session.
func _initialize() -> void:
	var failed := []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 21, "level": 2})
	var session := Session.new(world)
	var home := {}
	var foreign := {}
	for port in world.ports:
		if str(port["owner"]) == "player" and home.is_empty():
			home = port
		elif str(port["owner"]) != "player" and foreign.is_empty():
			foreign = port
	var bought := Commands.FoundFleet.new(str(home["id"]), "brig")
	world.gold = 1000000
	if session.submit(bought) != "":
		failed.append("no fleet bought")
	var fleet: Dictionary = world.fleets[world.fleets.size() - 1]
	var fleet_id := str(fleet["id"])
	# AttackPort: not one's own port, not from afar; at the port it queues the battle and its box.
	if session.submit(Commands.AttackPort.new(fleet_id, str(home["id"]))) == "":
		failed.append("attacked its own port")
	if session.submit(Commands.AttackPort.new(fleet_id, str(foreign["id"]))) == "":
		failed.append("attacked from afar")
	fleet["port_id"] = str(foreign["id"])
	fleet["at_gate"] = true
	var reports := world.reports.size()
	if session.submit(Commands.AttackPort.new(fleet_id, str(foreign["id"]))) != "":
		failed.append("no attack at the port")
	if world.pending_battles.size() != 1 or world.reports.size() != reports + 1 or fleet.has("at_gate") or str(fleet["port_id"]) != "":
		failed.append("the attack left %d battles, gate %s" % [world.pending_battles.size(), fleet.has("at_gate")])
	world.pending_battles.clear()
	world.reports.clear()
	# AttackFleet: only a foe the lookout shows.
	if session.submit(Commands.AttackFleet.new(fleet_id, "nobody", "spain", "x")) == "":
		failed.append("attacked a fleet out of sight")
	# DockFleet: only at a gate.
	fleet["port_id"] = str(home["id"])
	if session.submit(Commands.DockFleet.new(fleet_id)) == "":
		failed.append("docked away from a gate")
	fleet["at_gate"] = true
	if session.submit(Commands.DockFleet.new(fleet_id)) != "" or fleet.has("at_gate"):
		failed.append("did not dock at the gate")
	# The treaty commands refuse what is not a nation or a treaty.
	Diplomacy.clear_treaties(world)
	if session.submit(Commands.ToggleTreaty.new("atlantis", "peace")) == "" or session.submit(Commands.ToggleTreaty.new("spain", "war")) == "":
		failed.append("a false treaty was taken")
	if session.submit(Commands.ToggleTreaty.new("spain", "peace")) != "" or world.treaty_inbox.size() != 1:
		failed.append("the offer was not queued")
	if session.submit(Commands.ToggleTreaty.new("spain", "peace")) != "" or not world.treaty_inbox.is_empty():
		failed.append("the offer was not taken back")
	if session.submit(Commands.AnswerTreaty.new("nobody", "peace", true)) == "":
		failed.append("an answer to nobody was taken")
	# PayProtections drops what is not a nation or a positive whole number.
	var gold := world.gold
	session.submit(Commands.PayProtections.new({"atlantis": 500, "spain": "lots", "france": -5}))
	if world.gold != gold:
		failed.append("junk protection paid %d" % (gold - world.gold))
	# SetOption: only the board's own options.
	if session.submit(Commands.SetOption.new("cheat", true)) == "":
		failed.append("an unknown option was set")
	var key: String = world.options.keys()[0]
	var was := bool(world.options[key])
	if session.submit(Commands.SetOption.new(key, not was)) != "" or bool(world.options[key]) == was:
		failed.append("the option did not change")
	if not session.runs_rules():
		failed.append("the local session does not run the rules")
	print("DECISION COMMANDS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

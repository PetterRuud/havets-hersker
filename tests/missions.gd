extends SceneTree


func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	if world.missions.catalog.size() != 52:
		print("FAIL catalog ", world.missions.catalog.size())
		quit(1)
		return
	if world.missions.offer(world, 44):
		print("FAIL deleted mission was offered")
		quit(1)
		return
	var sample := 0
	for id in range(1, 53):
		world.missions.reset()
		world.missions.seed(world.seed_value)
		if not world.missions.offer(world, id):
			continue
		var mission := world.missions.current()
		if str(mission.get("reward", "")) == "geld" and str(mission.get("penalty", "")) == "geld":
			sample = id
			break
	if sample == 0:
		print("FAIL no gold mission fits the campaign ports")
		quit(1)
		return
	world.missions.reset()
	world.missions.seed(world.seed_value)
	var gold := world.gold
	if not world.missions.offer(world, sample):
		print("FAIL offer ", sample)
		quit(1)
		return
	if world.missions.offer(world, sample):
		print("FAIL a second offer was accepted")
		quit(1)
		return
	world.missions.refuse(world)
	if world.gold != gold or world.missions.refused != 1 or world.missions.phase != "":
		print("FAIL refuse ", world.gold, " ", world.missions.refused)
		quit(1)
		return
	world.missions.offer(world, sample)
	world.missions.accept(world)
	var reward := int(world.missions.current().get("reward_gold", 0))
	var penalty := int(world.missions.current().get("penalty_gold", 0))
	var score := int(world.missions.current().get("points", 0))
	var limit := int(world.missions.current().get("time", 0))
	world.missions.complete(world)
	if world.gold != gold + reward or world.missions.points != score or world.missions.phase != "success":
		print("FAIL complete ", world.gold, " ", world.missions.points)
		quit(1)
		return
	# 0x89b97: a reward paid as gold brings STDLOHN with the sum, and the coins on the board.
	if world.missions.gold_letter != "STDLOHN" or world.missions.paid_gold != reward or Balance.format_gold(reward) not in world.missions.letter():
		print("FAIL gold letter ", world.missions.gold_letter, " ", world.missions.letter())
		quit(1)
		return
	world.missions.dismiss()
	world.missions.offer(world, sample)
	world.missions.accept(world)
	world.missions.stop(world)
	if world.gold != gold + reward - penalty or world.missions.phase != "failed":
		print("FAIL stop ", world.gold)
		quit(1)
		return
	if world.missions.gold_letter != "STDSTRAFE" or world.missions.paid_gold != penalty:
		print("FAIL fine letter ", world.missions.gold_letter)
		quit(1)
		return
	# 0x88cec: with no gold to take, the fine is the stdpleite letter and nothing is paid.
	world.missions.dismiss()
	var kept := world.gold
	world.gold = 0
	world.missions.offer(world, sample)
	world.missions.accept(world)
	world.missions.stop(world)
	if world.missions.gold_letter != "stdpleite" or world.gold != 0:
		print("FAIL broke letter ", world.missions.gold_letter, " ", world.gold)
		quit(1)
		return
	world.gold = kept
	world.missions.dismiss()
	world.gold = gold
	world.missions.offer(world, sample)
	# 0xef1c0 / 0xee640: the letter's date is the last day of the last open round, word + ZEIT,
	# the round whose end the order still lives through.
	var last_open: String = world.round_text(world.calendar_rounds + limit)
	var last_month: String = last_open.substr(last_open.find(" ") + 1)
	if not world.missions.deadline_text.ends_with(last_month) or world.missions.deadline != world.price_word + limit:
		print("FAIL deadline ", world.missions.deadline_text, " for the round of ", last_open)
		quit(1)
		return
	world.missions.accept(world)
	for _month in limit:
		world.price_word += 1
		world.missions.tick_month(world)
	if world.missions.phase != "active":
		print("FAIL the last month of ZEIT closed the order ", world.missions.phase)
		quit(1)
		return
	world.price_word += 1
	world.missions.tick_month(world)
	if world.missions.phase != "failed" or world.gold != gold - penalty:
		print("FAIL time ", world.missions.phase, " ", world.gold, " ", world.missions.months_left)
		quit(1)
		return
	if not _carry_checks(world):
		quit(1)
		return
	# 0x890d7: ausruestung adds a man, else a ration, until neither fits; seen in DOSBox, a brig of
	# 40 men and 9 weeks came out with 60 men and 18 weeks.
	var brig := FleetAI.new_ship(world, "brig", "player")
	brig["crew"] = 40
	brig["provisions"] = 360
	world.missions._fill_up(brig)
	if int(brig["crew"]) != 60 or int(brig["provisions"]) / 60 != 18:
		print("FAIL ausruestung ", brig["crew"], " ", brig["provisions"])
		quit(1)
		return
	print("MISSIONS OK")
	quit(0)


func _first_of(world: World, kind: String) -> int:
	for id in range(1, 53):
		world.missions.reset()
		if world.missions.offer(world, id) and str(world.missions.current().get("type", "")) == kind:
			return id
	return 0


func _carry_checks(world: World) -> bool:
	var ware := _first_of(world, "ware")
	if ware == 0:
		print("FAIL no ware mission fits the campaign ports")
		return false
	world.missions.accept(world)
	var missions := world.missions
	var fleet: Dictionary = world.fleets[0]
	var fleet_id := str(fleet["id"])
	fleet["port_id"] = missions.goal_port
	world.missions.on_arrival(world, fleet_id, missions.goal_port)
	if missions.phase != "active":
		print("FAIL ware finished without the object on board")
		return false
	if missions.can_pick_up(world, fleet_id):
		print("FAIL the object loaded away from the start harbor")
		return false
	fleet["port_id"] = missions.start_port
	if Commands.PickUpMission.new(fleet_id).apply(world) != "" or not missions.bears(world, fleet_id):
		print("FAIL pickup at the start harbor ", missions.stage)
		return false
	fleet["port_id"] = missions.goal_port
	missions.on_arrival(world, fleet_id, missions.goal_port)
	if missions.phase != "success":
		print("FAIL ware did not finish at the goal ", missions.phase)
		return false

	var escort := _first_of(world, "eskort")
	if escort != 0:
		var fleets_before := world.fleets.size()
		missions.accept(world)
		if world.fleets.size() != fleets_before + 1 or missions.carrier == "":
			print("FAIL escort fleet was not built")
			return false
		var escort_id := missions.carrier
		var escort_fleet := world.fleet_by_id(escort_id)
		var ship: Dictionary = escort_fleet["ships"][0]
		if str(escort_fleet["port_id"]) != missions.start_port or str(ship["type"]) != "fluyt" or int(ship["crew"]) != 40:
			print("FAIL escort fleet ", escort_fleet)
			return false
		missions.on_arrival(world, escort_id, missions.goal_port)
		if missions.phase != "success":
			print("FAIL escort did not finish at the goal")
			return false
		if not world.fleet_by_id(escort_id).is_empty() or world.fleets.size() != fleets_before:
			print("FAIL escort fleet stayed after success")
			return false

	# The campaign has no rival harbor, so no hafen order fits. Set one up by hand.
	missions.reset()
	for entry in missions.catalog:
		if str(entry.get("type", "")) == "hafen":
			missions.mission_id = int(entry["id"])
			break
	var target: Dictionary = world.ports[world.ports.size() - 1]
	missions.goal_port = str(target["id"])
	missions.phase = "offered"
	missions.accept(world)
	missions.tick_month(world)
	if missions.phase != "active":
		print("FAIL the harbor order finished before the harbor changed hands")
		return false
	target["owner"] = "player"
	var succeeded := missions.succeeded
	missions.tick_month(world)
	# With fewer than five harbors left not the player's, 1.3's second 0xef280 drops the paid end
	# (reason 0x17, Missions._still_holds; tests/order_recheck.gd); the success is counted either way.
	var holds := world.ports.size() - world.ports_held() >= 5
	if missions.succeeded != succeeded + 1 or missions.phase != ("success" if holds else ""):
		print("FAIL taking the harbor did not finish the order: ", missions.phase)
		return false
	return true

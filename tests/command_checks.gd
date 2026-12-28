extends SceneTree

# notes/multiplayer.md: a host that applies a peer's commands takes nothing on the sender's word.
# Each command checks what it changes against the world: a treaty answer against the offers put
# (World.treaty_offers), the transfer's loads against the clipboard (World.clipboard), a kontor's
# prices and undos against its visit (World.kontor_visit), InHafen against the harbor on the
# fleet's point, a split against the twenty fleets (1.3 0xacf40), and the mission board and the
# prize's close by their phase. Then a client sends forged commands and the host refuses them.

const PORT := 24712

var failed := []


func _initialize() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 21, "level": 2})
	world.gold = 1000000
	var home := {}
	var away := {}
	for port in world.ports:
		if str(port["owner"]) == "player" and home.is_empty():
			home = port
		elif str(port["owner"]) != "player" and away.is_empty():
			away = port
	_treaty(world, charts)
	_clipboard(world, home, away)
	_kontor(world, home)
	_enter_harbor(world, home)
	_split(world, home)
	_missions_and_prize(world, str(home["id"]))
	await _forged(world, charts, home)
	_removal(world)
	print("COMMAND CHECKS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _fleet(world: World, id: String, port_id: String, cargo := {}) -> Dictionary:
	var fleet := {"id": id, "name": id, "color": "red", "port_id": port_id, "dest_id": "", "lane": [], "wind": 1.0, "segment": 0, "segment_progress": 0.0, "order": {},
		"ships": [{"type": "fluyt", "crew": 20, "guns": 0, "gun_type": 1, "shot": 0, "provisions": 20, "damage": 0, "leaks": 0, "sail": 0, "cargo": cargo.duplicate()}]}
	world.fleets.append(fleet)
	return fleet


## AnswerTreaty: only an offer the box put, once, and it survives a save.
func _treaty(world: World, charts: Array) -> void:
	Diplomacy.clear_treaties(world)
	var nation: String = world.nations.keys()[0]
	if Commands.AnswerTreaty.new(nation, "trade", true).apply(world) == "" or Diplomacy.has(world, "player", "trade", nation):
		failed.append("an answer with no offer signed")
	Diplomacy.send(world, nation, "player", "trade", false)
	Diplomacy.deliver(world)
	if world.treaty_offers.size() != 1 or not world.reports.any(func(report: Dictionary) -> bool: return report.has("treaty")):
		failed.append("the offer was not kept: %s" % str(world.treaty_offers))
	if Commands.AnswerTreaty.new(nation, "peace", true).apply(world) == "":
		failed.append("an answer to another kind was taken")
	# Saved and loaded with the offer waiting, the answer still meets it.
	var copy := World.new()
	if SaveGame.apply_state(copy, charts, SaveGame.state_of(world), true) != "" or copy.treaty_offers.size() != 1:
		failed.append("the offer did not survive the save")
	elif Commands.AnswerTreaty.new(nation, "trade", true).apply(copy) != "" or not Diplomacy.has(copy, "player", "trade", nation):
		failed.append("the loaded offer could not be answered")
	# A save from before the offers were kept: the asking box gives the offer back.
	var older := SaveGame.state_of(world)
	older.erase("treaty_offers")
	var old_copy := World.new()
	SaveGame.apply_state(old_copy, charts, older, true)
	if old_copy.treaty_offers.size() != 1:
		failed.append("an older save lost the offer: %s" % str(old_copy.treaty_offers))
	if Commands.AnswerTreaty.new(nation, "trade", true).apply(world) != "" or not Diplomacy.has(world, "player", "trade", nation):
		failed.append("the offer was not signed")
	if Commands.AnswerTreaty.new(nation, "trade", true).apply(world) == "" or not world.treaty_offers.is_empty():
		failed.append("one offer answered twice")
	world.reports.clear()


## MoveLoad: loading takes no more than the clipboard holds, and only at the place it was filled.
func _clipboard(world: World, home: Dictionary, away: Dictionary) -> void:
	var good := str(world.goods.keys()[0])
	var a := _fleet(world, "clip-a", str(home["id"]), {good: 6})
	var b := _fleet(world, "clip-b", str(home["id"]))
	var far := _fleet(world, "clip-far", str(away["id"]))
	var load := Commands.MoveLoad.new("clip-b", -1, good, 10)
	if load.apply(world) == "" or world.cargo_amount(b, good) != 0:
		failed.append("loaded from an empty clipboard")
	if Commands.MoveLoad.new("clip-b", -1, "crew", 50).apply(world) == "" or int(b["ships"][0]["crew"]) != 20:
		failed.append("men out of nothing")
	if Commands.MoveLoad.new("clip-a", -1, good, -4).apply(world) != "" or int(world.clipboard.get(good, 0)) != 4 or world.cargo_amount(a, good) != 2:
		failed.append("unload %s" % str(world.clipboard))
	if Commands.MoveLoad.new("clip-far", -1, good, 4).apply(world) == "" or world.cargo_amount(far, good) != 0:
		failed.append("loaded in another port")
	load = Commands.MoveLoad.new("clip-b", -1, good, 10)
	if load.apply(world) != "" or load.moved != 4 or world.cargo_amount(b, good) != 4 or not world.clipboard.is_empty():
		failed.append("load %d, clipboard %s" % [load.moved, str(world.clipboard)])
	if Commands.MoveLoad.new("clip-b", -1, "mission", 1).apply(world) == "":
		failed.append("a mission object not on the clipboard was loaded")
	# Closing the screen loses what is left.
	Commands.MoveLoad.new("clip-a", -1, good, -2).apply(world)
	if Commands.CloseTransfer.new("clip-a", "clip-b").apply(world) != "" or not world.clipboard.is_empty() or world.clipboard_place != "":
		failed.append("the close kept the clipboard")
	for fleet in [a, b, far]:
		world.fleets.erase(fleet)


## BuyGood, ReturnGood, BuyBack: the visit's price, and undo only what the visit did.
func _kontor(world: World, home: Dictionary) -> void:
	var port_id := str(home["id"])
	var good := str(home["produces"][0])
	var fleet := _fleet(world, "trader", port_id)
	world.set_stock(home, "neutral", good, 300)
	if Commands.from_wire({"kind": "BuyGood", "fields": {"fleet_id": "trader", "port_id": port_id, "good_id": good, "amount": 5, "seller": "neutral", "fixed": 0}}) != null:
		failed.append("a price from the sender was taken")
	if Commands.OpenKontor.new(port_id, "trader").apply(world) != "":
		failed.append("the kontor did not open")
	var price := world.visit_price(port_id, "trader", good, "neutral")
	# The stock falls, the market's price rises; the visit's holds.
	world.set_stock(home, "neutral", good, 20)
	if world.unit_buy_price(home, good, "player", "neutral") == price:
		failed.append("the market price did not move")
	var gold := world.gold
	var bought: String = Commands.BuyGood.new("trader", port_id, good, 5, "neutral").apply(world)
	if bought != "" or gold - world.gold != price * 5:
		failed.append("bought at %d, the visit's price %d: %s" % [gold - world.gold, price * 5, bought])
	if Commands.ReturnGood.new("trader", port_id, good, 6, "neutral").apply(world) == "" or world.cargo_amount(fleet, good) != 5:
		failed.append("returned more than was bought")
	if Commands.ReturnGood.new("trader", port_id, good, 5, "neutral").apply(world) != "" or world.gold != gold:
		failed.append("the return did not pay back the price %d" % (gold - world.gold))
	if Commands.ReturnGood.new("trader", port_id, good, 1, "neutral").apply(world) == "":
		failed.append("returned twice")
	# A good never sold here cannot be bought back, at any price. One the port wants is paid for
	# (FUN_001145a0 pays nothing for its own products).
	var other := str(home["demands"][0])
	if Commands.BuyBack.new("trader", port_id, other, 3).apply(world) == "" or world.cargo_amount(fleet, other) != 0:
		failed.append("bought back what was never sold")
	world.add_cargo(fleet, other, 4)
	if world.unit_sell_price(home, other) <= 0:
		failed.append("the port pays nothing for %s" % other)
	gold = world.gold
	if Commands.SellGood.new("trader", port_id, other, 4).apply(world) != "" or world.gold <= gold:
		failed.append("the sale")
	if Commands.BuyBack.new("trader", port_id, other, 5).apply(world) == "":
		failed.append("bought back more than was sold")
	if Commands.BuyBack.new("trader", port_id, other, 4).apply(world) != "" or world.gold != gold or world.cargo_amount(fleet, other) != 4:
		failed.append("the buy-back did not undo the sale")
	# A new visit starts a new ledger.
	Commands.BuyGood.new("trader", port_id, good, 2, "neutral").apply(world)
	Commands.OpenKontor.new(port_id, "trader").apply(world)
	if Commands.ReturnGood.new("trader", port_id, good, 2, "neutral").apply(world) == "":
		failed.append("an undo from an earlier visit")
	if Commands.OpenKontor.new(port_id, "nobody").apply(world) == "":
		failed.append("a kontor opened for a fleet not in the port")
	# The visit ends with the month, and when its fleet leaves the berth (World.end_stale_visit).
	Commands.BuyGood.new("trader", port_id, good, 1, "neutral").apply(world)
	world.end_stale_visit()
	if world.visit_here(port_id, "trader").is_empty():
		failed.append("the visit ended with the fleet still in the berth")
	world.end_stale_visit(true)
	if not world.kontor_visit.is_empty():
		failed.append("the visit outlived the month")
	Commands.OpenKontor.new(port_id, "trader").apply(world)
	fleet["port_id"] = ""
	world.end_stale_visit()
	fleet["port_id"] = port_id
	if not world.kontor_visit.is_empty():
		failed.append("the visit outlived the fleet's leaving")
	world.fleets.erase(fleet)


## EnterHarbor: only the harbor on the fleet's point (1.3 0xf4de0).
func _enter_harbor(world: World, home: Dictionary) -> void:
	var fleet := _fleet(world, "sailor", "")
	var water := Vector2(home["water"])
	fleet["anchor"] = water + Vector2(40, 0)
	if Commands.EnterHarbor.new("sailor", str(home["id"])).apply(world) == "" or str(fleet["port_id"]) != "":
		failed.append("went in from afar")
	fleet["anchor"] = water
	if Commands.EnterHarbor.new("sailor", str(home["id"])).apply(world) != "" or str(fleet["port_id"]) != str(home["id"]):
		failed.append("did not go in from the harbor's point: %s" % str(fleet.get("refuse_reason", "")))
	world.fleets.erase(fleet)


## MoveShip into "ny flåte": a free record of twenty, and under five fleets in the berth.
func _split(world: World, home: Dictionary) -> void:
	var port_id := str(home["id"])
	var kept: Array = world.fleets.duplicate()
	world.fleets.clear()
	var source := _fleet(world, "big", port_id)
	(source["ships"] as Array).append((source["ships"][0] as Dictionary).duplicate(true))
	for number in 3:
		_fleet(world, "lying-%d" % number, port_id)
	if Commands.MoveShip.new("big", 1, "").apply(world) != "" or world.fleets.size() != 5:
		failed.append("a fourth fleet in the berth was refused")
	(source["ships"] as Array).append((source["ships"][0] as Dictionary).duplicate(true))
	var before := world.fleets.size()
	if Commands.MoveShip.new("big", 1, "").apply(world) == "" or world.fleets.size() != before:
		failed.append("a sixth fleet founded in the berth")
	# At the twentieth fleet there is no free record, wherever the fleets lie.
	while world.fleets.size() < FleetAI.MAX_FLEETS:
		_fleet(world, "elsewhere-%d" % world.fleets.size(), "")
	for fleet in world.fleets:
		if str(fleet["port_id"]) == port_id and str(fleet["id"]) != "big":
			fleet["port_id"] = ""
	if Commands.MoveShip.new("big", 1, "").apply(world) != "mess20" or world.fleets.size() != FleetAI.MAX_FLEETS:
		failed.append("a twenty-first fleet founded")
	# The prize is a record of its own, not one of the twenty.
	world.fleets.pop_back()
	var prize := _fleet(world, BattleOutcome.PRIZE_ID, port_id)
	world.prize_fleet_id = str(prize["id"])
	if world.room_for_fleet(source) != "":
		failed.append("the prize counted among the twenty")
	world.prize_fleet_id = ""
	world.fleets.clear()
	_split_at_sea(world, home)
	world.fleets = kept


## At sea "ny flåte" is a free record too (0xacf40), founded at the fleet's point (0x9b660), and a
## ship moves only between the fleets at one place: one point, both berthed or both not (0x9b600).
func _split_at_sea(world: World, home: Dictionary) -> void:
	var water: Vector2 = home["water"]
	var at := water + Vector2(30, 30)
	var source := _fleet(world, "sailing", "")
	source["anchor"] = at
	for _i in 2:
		(source["ships"] as Array).append((source["ships"][0] as Dictionary).duplicate(true))
	var split := Commands.MoveShip.new("sailing", 1, "")
	if split.apply(world) != "" or world.fleets.size() != 2:
		failed.append("no new fleet at sea")
		return
	var founded := world.fleet_by_id(split.to_fleet)
	if str(founded.get("port_id", "")) != "" or world.point_of(founded) != world.point_of(source) or (founded["ships"] as Array).size() != 1:
		failed.append("the fleet founded at sea is not at the fleet's point: %s" % str(founded))
	# 0x15060 clears the new record's met tables, so at sea the next look-out tells of the two as
	# own fleets in sight (0xa8b8c) unless EigeneFlotten holds it back (0x9a7af); once.
	var sight_own: bool = world.options.get("sight_own", true)
	world.options["sight_own"] = true
	world.notices.clear()
	var reports_were := world.reports.size()
	world.look_out()
	if world.notices.size() != 1 or world.reports.size() != reports_were + 1:
		failed.append("the split was not told as an own fleet in sight: %s" % str(world.notices))
	world.notices.clear()
	world.look_out()
	if not world.notices.is_empty():
		failed.append("the split was told twice: %s" % str(world.notices))
	world.options["sight_own"] = sight_own
	# Alongside, ships go both ways and swap.
	if Commands.MoveShip.new(split.to_fleet, 0, "sailing").apply(world) != "" or (source["ships"] as Array).size() != 3:
		failed.append("a ship did not go back alongside")
	var back := Commands.MoveShip.new("sailing", 0, "")
	back.apply(world)
	if Commands.SwapShips.new("sailing", 0, back.to_fleet, 0).apply(world) != "":
		failed.append("no swap alongside")
	# A fleet at another point is not on the list: no move, no swap.
	var away := _fleet(world, "away", "")
	away["anchor"] = at + Vector2(40, 0)
	if Commands.MoveShip.new("sailing", 0, "away").apply(world) == "" or Commands.SwapShips.new("sailing", 0, "away", 0).apply(world) == "":
		failed.append("a ship changed fleets with a fleet at another point")
	# At a port's gate the fleet stands on the port's point unberthed: no trade with a berthed
	# fleet there, and its new fleet stands at the gate too.
	var gate := _fleet(world, "gate", str(home["id"]))
	gate["at_gate"] = true
	(gate["ships"] as Array).append((gate["ships"][0] as Dictionary).duplicate(true))
	var berthed := _fleet(world, "berthed", str(home["id"]))
	if Commands.MoveShip.new("gate", 0, "berthed").apply(world) == "":
		failed.append("a ship went from the gate into the berth")
	var off_gate := Commands.MoveShip.new("gate", 0, "")
	if off_gate.apply(world) != "" or not bool(world.fleet_by_id(off_gate.to_fleet).get("at_gate", false)):
		failed.append("the fleet founded at the gate is berthed")
	# The twentieth fleet leaves no free record at sea either.
	while world.fleets.size() < FleetAI.MAX_FLEETS:
		_fleet(world, "more-%d" % world.fleets.size(), "")
	if Commands.MoveShip.new("sailing", 0, "").apply(world) != "mess20" or world.fleets.size() != FleetAI.MAX_FLEETS:
		failed.append("a twenty-first fleet founded at sea")


## The mission board's four buttons and the prize's close go by the phase. Each goes as a wire
## (Commands.apply_wire), as a host would apply it.
func _missions_and_prize(world: World, port_id: String) -> void:
	var missions := world.missions
	missions.reset()
	missions.seed(world.seed_value)
	for command in [Commands.AcceptMission.new(), Commands.RefuseMission.new(), Commands.StopMission.new(), Commands.DismissMission.new()]:
		if _wire(world, command) == "":
			failed.append("%s with no mission" % Commands.to_wire(command)["kind"])
	var offered := false
	for entry in missions.catalog:
		if missions.offer(world, int(entry["id"])):
			offered = true
			break
	if not offered:
		failed.append("no mission could be offered")
		return
	if _wire(world, Commands.StopMission.new()) == "" or _wire(world, Commands.DismissMission.new()) == "":
		failed.append("an offer stopped or dismissed")
	if _wire(world, Commands.AcceptMission.new()) != "" or missions.phase != "active":
		failed.append("accept %s" % missions.phase)
	if _wire(world, Commands.AcceptMission.new()) == "" or _wire(world, Commands.RefuseMission.new()) == "":
		failed.append("a running order accepted or refused again")
	if _wire(world, Commands.StopMission.new()) != "" or missions.phase != "failed":
		failed.append("stop %s" % missions.phase)
	if _wire(world, Commands.DismissMission.new()) != "" or missions.phase != "":
		failed.append("dismiss %s" % missions.phase)
	missions.reset()
	missions.seed(world.seed_value)
	for entry in missions.catalog:
		if missions.offer(world, int(entry["id"])):
			break
	if _wire(world, Commands.RefuseMission.new()) != "" or missions.phase == "offered":
		failed.append("refuse %s" % missions.phase)
	if _wire(world, Commands.ClosePrize.new()) == "":
		failed.append("a prize closed with none open")
	# A prize open: the close sends it back and ends it.
	var victor := _fleet(world, "victor", port_id)
	var prize := _fleet(world, BattleOutcome.PRIZE_ID, port_id)
	prize["ships"] = []
	prize["winner_id"] = "victor"
	prize["loser"] = "player"
	prize["loser_fleet"] = {"ships": []}
	world.prize_fleet_id = BattleOutcome.PRIZE_ID
	if _wire(world, Commands.ClosePrize.new()) != "" or world.prize_fleet_id != "" or not world.fleet_by_id(BattleOutcome.PRIZE_ID).is_empty():
		failed.append("the prize did not close")
	world.fleets.erase(victor)


func _wire(world: World, command: Object) -> String:
	return Commands.apply_wire(world, Commands.to_wire(command))


## A client's forged commands reach the host, which applies them to its world and refuses them:
## the world is as it was, and each refusal comes back to the sender.
func _forged(world: World, charts: Array, home: Dictionary) -> void:
	var host := _branch("HostSide")
	var guest := _branch("GuestSide")
	await process_frame
	if host.host("Anna", PORT) != OK:
		failed.append("could not host")
		return
	var joined := [false]
	guest.joined.connect(func() -> void: joined[0] = true)
	guest.join("Bjørn", "127.0.0.1", PORT)
	if not await _wait(func() -> bool: return joined[0]):
		failed.append("did not join")
		return
	var refusals: Array = []
	guest.refused.connect(func(text: String) -> void: refusals.append(text))
	var applied: Array = []
	host.command_arrived.connect(func(peer_id: int, wire: Dictionary) -> void:
		var refused := Commands.apply_wire(world, wire)
		applied.append(refused)
		if refused != "":
			host.refuse(peer_id, refused))
	world.clipboard.clear()
	world.clipboard_place = ""
	var trader := _fleet(world, "forger", str(home["id"]))
	var before := SaveGame.state_of(world)
	var good := str(home["produces"][0])
	# Each forged wire, and the refusal the host must send back for it.
	var forged := [
		# A treaty no one offered.
		[Commands.to_wire(Commands.AnswerTreaty.new(world.nations.keys()[1], "coop", true)), GameText.ui("No such offer is waiting.")],
		# Goods off a clipboard that holds nothing.
		[Commands.to_wire(Commands.MoveLoad.new("forger", -1, good, 50)), "Nothing to move."],
		# A purchase at the sender's price: the field is gone, so the wire does not rebuild.
		[{"kind": "BuyGood", "fields": {"fleet_id": "forger", "port_id": str(home["id"]), "good_id": good, "amount": 5, "seller": "neutral", "fixed": 0}}, GameText.ui("That command is not known.")],
		# Goods back from a sale that never was.
		[Commands.to_wire(Commands.BuyBack.new("forger", str(home["id"]), good, 50)), GameText.ui("That much was not sold on this visit.")],
		# A purchase returned that was never made.
		[Commands.to_wire(Commands.ReturnGood.new("forger", str(home["id"]), good, 50, "neutral")), GameText.ui("That much was not bought on this visit.")],
		# A mission accepted with none offered.
		[Commands.to_wire(Commands.AcceptMission.new()), GameText.ui("No mission is offered.")],
	]
	for pair in forged:
		guest.send_command(pair[0])
	if not await _wait(func() -> bool: return refusals.size() >= forged.size()):
		failed.append("refusals %d of %d (applied %s)" % [refusals.size(), forged.size(), str(applied)])
	else:
		for index in forged.size():
			if str(refusals[index]) != str(forged[index][1]):
				failed.append("%s refused with \"%s\"" % [forged[index][0]["kind"], refusals[index]])
	if applied.has(""):
		failed.append("the host took a forged command: %s" % str(applied))
	if SaveGame.state_of(world) != before:
		failed.append("a forged command changed the host's world")
	world.fleets.erase(trader)
	guest.leave()
	host.leave()


## A nation that leaves the game takes its waiting offers with it (World._remove_nation, 1.3
## 0x95274), so no answer signs with a nation that is gone.
func _removal(world: World) -> void:
	var nation: String = world.nations.keys()[0]
	world.treaty_offers = []
	Diplomacy.send(world, nation, "player", "trade", false)
	Diplomacy.deliver(world)
	if world.treaty_offers.is_empty():
		failed.append("no offer to take away")
	world._remove_nation(nation)
	if not world.treaty_offers.is_empty() or Commands.AnswerTreaty.new(nation, "trade", true).apply(world) == "":
		failed.append("an offer outlived its nation: %s" % str(world.treaty_offers))


func _branch(name: String) -> NetLink:
	var holder := Node.new()
	holder.name = name
	root.add_child(holder)
	set_multiplayer(SceneMultiplayer.new(), NodePath("/root/" + name))
	var link := NetLink.new()
	link.name = "Net"
	holder.add_child(link)
	return link


func _wait(check: Callable, frames := 300) -> bool:
	for _i in frames:
		if check.call():
			return true
		await process_frame
	return check.call()

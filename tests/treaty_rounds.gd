extends SceneTree

## 1.3's treaty delivery and the war chooser's merge: FUN_000a9950 (0x8e8e0) delivers a nation's
## own inboxes at its round start, offers of peace, trade and cooperation before the
## cancellations, lowest sender first; a computer's answer to a parked human waits for their
## round. The peace test 0xdd040 runs each war fleet's whole chooser (0xe2400), whose head merges
## two war fleets standing together (0xe2452..0xe25d4, FUN_00116c30).

func _initialize() -> void:
	var failed: Array[String] = []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	world.apply_chart(charts[0])

	# Offers before cancellations: an offer and a cancellation of the same treaty in one round
	# end with no treaty, whatever order they came in.
	Diplomacy.sign_treaty(world, "spain", "france", "trade")
	world.treaty_inbox.append({"from": "france", "to": "spain", "kind": "trade", "cancel": true})
	world.treaty_inbox.append({"from": "france", "to": "spain", "kind": "trade", "cancel": false})
	Diplomacy.deliver_to(world, "spain")
	if Diplomacy.has(world, "spain", "trade", "france"):
		failed.append("the cancellation came before the offer")
	# Peace before trade, the lowest sender first, for the player's questions.
	world.reports.clear()
	world.treaty_inbox.append({"from": "portugal", "to": "player", "kind": "trade", "cancel": false})
	world.treaty_inbox.append({"from": "portugal", "to": "player", "kind": "peace", "cancel": false})
	world.treaty_inbox.append({"from": "france", "to": "player", "kind": "peace", "cancel": false})
	Diplomacy.deliver_to(world, "player")
	var asked: Array = world.reports.filter(func(r: Dictionary) -> bool: return r.has("treaty")).map(func(r: Dictionary) -> String: return "%s %s" % [r["treaty"]["kind"], r["treaty"]["from"]])
	if asked != ["peace france", "peace portugal", "trade portugal"]:
		failed.append("question order %s" % str(asked))
	world.reports.clear()

	# Only the recipient's own inbox, at its own round start.
	Diplomacy.send(world, "portugal", "france", "peace", false)
	Diplomacy.send(world, "france", "spain", "coop", true)
	world._nation_turn("spain")
	if world.treaty_inbox.size() != 1 or str(world.treaty_inbox[0]["to"]) != "france":
		failed.append("spain's round left %s" % str(world.treaty_inbox))
	world._nation_turn("france")
	if not world.treaty_inbox.is_empty() or not Diplomacy.has(world, "france", "peace", "portugal"):
		failed.append("france's round: %s, peace %s" % [str(world.treaty_inbox), Diplomacy.has(world, "france", "peace", "portugal")])
	# The month's turn delivers nothing of itself.
	Diplomacy.send(world, "spain", "portugal", "trade", false)
	world._on_new_month()
	if world.treaty_inbox.size() != 1:
		failed.append("the month delivered the inbox")
	world.treaty_inbox.clear()

	# A computer's answer to a parked human is held for their round, with the treaty board.
	var seated := World.new()
	seated.new_game(charts[0], {"map": 0, "year": 1540, "seed": 5, "seats": [0, 2], "names": {2: "Bjarne"}, "level": 1})
	var parked := Balance.NATION_IDS[2]
	seated.treaty_inbox.append({"from": parked, "to": "france", "kind": "trade", "cancel": false})
	seated.reports.clear()
	Diplomacy.deliver_to(seated, "france")
	var held: Array = seated.held_news.get("2", [])
	if held.size() != 1 or str(held[0].get("board", "")) != "treaty" or str(held[0].get("flag_owner", "")) != "france":
		failed.append("no answer held: %s" % str(held))
	if seated.reports.any(func(r: Dictionary) -> bool: return r.has("board")):
		failed.append("the answer went to the human in the chair")
	Seats.sit(seated, seated.seats.find(2))
	var boards: Array = seated.reports.filter(func(r: Dictionary) -> bool: return str(r.get("board", "")) == "treaty")
	if boards.size() != 1 or str(boards[0]["flag_owner"]) != "france" or seated.held_news.has("2"):
		failed.append("the answer at the round: %s" % str(boards))

	# The war merge. Two war fleets in one port, 7 ships between them: one fleet, both stopped.
	var owner := "spain"
	var home := {}
	for port in world.ports:
		if str(port["owner"]) == owner:
			home = port
			break
	var fleets: Array = FleetAI.nation_fleets(world.nations[owner])
	fleets.clear()
	var a := _war("spain-a", home, ["frigate", "frigate", "brig"])
	var b := _war("spain-b", home, ["galleon", "corvette", "brig", "fluyt"])
	a["dest_id"] = "somewhere"
	fleets.append_array([a, b])
	world.pair_marks.clear()
	if not FleetAI.war_merge(world, owner, a) or fleets.size() != 1 or (a["ships"] as Array).size() != 7 or str(a["dest_id"]) != "":
		failed.append("merge of 7: %d fleets, %d ships" % [fleets.size(), (a["ships"] as Array).size()])
	elif _types(a) != ["frigate", "frigate", "brig", "galleon", "corvette", "brig", "fluyt"]:
		failed.append("BL 1 takes the other's in slot order: %s" % str(_types(a)))
	# Over 10: the best 10 by hull, slot by slot, this fleet's before the other's.
	fleets.clear()
	a = _war("spain-a", home, ["brig", "galleon", "fluyt", "frigate", "corvette", "brig"])
	b = _war("spain-b", home, ["galleon", "brig", "frigate", "frigate", "fluyt", "corvette"])
	fleets.append_array([a, b])
	var mine: Array = (a["ships"] as Array).duplicate()
	var others: Array = (b["ships"] as Array).duplicate()
	FleetAI.war_merge(world, owner, a)
	var kept: Array = a["ships"]
	# This fleet's fluyt (slot 2) fills the other's first free slot, before its own at slot 4.
	if not _same(kept, [others[0], mine[1], others[2], mine[3], others[3], mine[4], others[5], mine[0], others[1], mine[5]]) or not _same(b["ships"], [mine[2], others[4]]):
		failed.append("best 10: %s / %s" % [str(_types(a)), str(_types(b))])
	if not world.pair_marks.has("spain-a") or not world.pair_marks.has("spain-b"):
		failed.append("the pair is not marked")
	# A marked pair stays apart this nation step; the step's turn clears the marks.
	(b["ships"] as Array).append(_ship("brig"))
	if FleetAI.war_merge(world, owner, b):
		failed.append("a marked pair merged again")
	# No merge at 10 ships, with another role, or at sea out of sight.
	world.pair_marks.clear()
	fleets.clear()
	a = _war("spain-a", home, ["frigate", "frigate"])
	b = _war("spain-b", home, ["frigate"])
	b["role"] = Planner.ORDER_TRADE
	fleets.append_array([a, b])
	if FleetAI.war_merge(world, owner, a):
		failed.append("a trade fleet merged")
	b["role"] = Planner.ORDER_WAR
	var at := Vector2(home.get("water", home["map"]))
	for fleet: Dictionary in [a, b]:
		fleet["port_id"] = ""
		fleet["anchor"] = at
	if FleetAI.war_merge(world, owner, a):
		failed.append("merged at sea unseen")
	a["met"] = {"spain-b": true}
	if not FleetAI.war_merge(world, owner, a) or fleets.size() != 1:
		failed.append("no merge at sea in sight")

	# The peace test runs the chooser: two war fleets in port merge while it asks.
	world.pair_marks.clear()
	fleets.clear()
	a = _war("spain-a", home, ["frigate", "frigate"])
	b = _war("spain-b", home, ["frigate"])
	fleets.append_array([a, b])
	world.price_word = Diplomacy.OPEN_MONTHS + 6
	Diplomacy.wants_peace(world, owner, "france")
	if fleets.size() != 1 or (a["ships"] as Array).size() != 3:
		failed.append("the peace test ran no chooser: %d fleets" % fleets.size())

	# Alone, the fleet runs the rest of the chooser: in port it is serviced and fitted out, and
	# waits or sails.
	world.pair_marks.clear()
	fleets.clear()
	a = _war("spain-a", home, ["frigate", "frigate"])
	fleets.append(a)
	Diplomacy.wants_peace(world, owner, "france")
	if not a.has("waiting"):
		failed.append("the peace test stopped at the merge")

	print("TREATY ROUNDS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _war(id: String, port: Dictionary, types: Array) -> Dictionary:
	var ships: Array = []
	for type in types:
		ships.append(_ship(str(type)))
	return {"id": id, "owner": "spain", "name": id, "role": Planner.ORDER_WAR, "port_id": str(port["id"]), "dest_id": "", "lane": [], "segment": 0, "segment_progress": 0, "ships": ships}


func _ship(type: String) -> Dictionary:
	return {"type": type, "crew": 100, "guns": 10, "gun_type": 2, "shot": 200, "morale": 0, "provisions": 1000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}


func _same(list: Array, want: Array) -> bool:
	if list.size() != want.size():
		return false
	for index in list.size():
		if not is_same(list[index], want[index]):
			return false
	return true


func _types(fleet: Dictionary) -> Array:
	return (fleet["ships"] as Array).map(func(ship: Dictionary) -> String: return str(ship["type"]))

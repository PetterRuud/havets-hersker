class_name Seats
extends RefCounted

## More than one human (FUN_00109b70). The active human is always "player" to the rules; the
## others are parked as nations with "human" set, which the computer's code leaves alone. Each
## human plays the month in turn, as the original's nation cursor does: when a seat's round ends
## its state goes into its nation entry, the next seat's comes out, and every owner in the
## world is renamed to match. A seat is only a nation number, so version two can put a
## remote player in one.

const MARK := "\u0001seen"
## What belongs to a human and has no place in a nation's entry.
const SEAT_VARS: Array[String] = [
	"books", "rank", "rank_months", "statement", "captain", "fees_due", "kontor_due",
	"discovery_bonus", "sighted", "book_rounds", "book_base", "trade_log", "treaty_offers", "options",
]


## Online (notes/multiplayer.md): the nations whose player sits at another machine. They are not
## lent the chair for a battle here, and fight it as the computer would.
static var remote: Array = []


## A parked human who sits at this machine.
static func at_table(world: World, owner: String) -> bool:
	return parked(world, owner) and Balance.NATION_IDS.find(owner) not in remote


static func begin(world: World, humans: Array, names: Dictionary = {}) -> void:
	world.seats = humans.duplicate()
	world.seat = 0
	for number in world.seats.slice(1):
		var owner := Balance.owner_for(int(number))
		if world.nations.has(owner):
			world.nations[owner]["human"] = true
			world.nations[owner]["gold"] = world.gold
			world.nations[owner]["captain"] = str(names.get(number, Balance.nation_names[int(number)]))


static func several(world: World) -> bool:
	return world.seats.size() > 1


static func parked(world: World, owner: String) -> bool:
	return bool((world.nations.get(owner, {}) as Dictionary).get("human", false))


## News for a parked human, read when they sit down for their round (the original queues news
## per nation, FUN_00085e40). Each is the post_report's title, body, mood and film, kept by
## nation number in World.held_news, so it is not lost while the chair is lent. A title or body
## made by World.say keeps how it was made, and follows the language until it is read.
static func hold_news(world: World, owner: String, news: Dictionary) -> void:
	var key := str(Balance.NATION_IDS.find(owner))
	if not world.held_news.has(key):
		world.held_news[key] = []
	(world.held_news[key] as Array).append(world.said(news))


## The computers and the month's turning wait for the last seat of the month.
static func last_seat(world: World) -> bool:
	return world.seat >= world.seats.size() - 1


## The next human takes over.
static func next(world: World) -> void:
	if several(world):
		sit(world, (world.seat + 1) % world.seats.size())


## A computer's battle against a human who isn't at the table is fought on the spot (0x12d99,
## 0x3840d), so that human takes the chair for it: the seat to go back to, or -1 if no such human.
static func lend_for(world: World, entry: Dictionary) -> int:
	var sides: Array = [str(entry.get("owner", "")), str(entry.get("target_owner", ""))]
	if entry.has("port"):
		sides.append(str((entry["port"] as Dictionary).get("owner", "")))
	if "player" in sides:
		return -1
	for side: String in sides:
		if at_table(world, side):
			var back := world.seat
			sit(world, world.seats.find(Balance.NATION_IDS.find(side)), true)
			return back
	return -1


## A lent chair changes hands and nothing else: what waits for a human comes at their own round.
static func sit(world: World, to_index: int, lent := false) -> void:
	var to_nation := int(world.seats[to_index])
	var from_id := Balance.NATION_IDS[world.human_nation]
	var to_id := Balance.NATION_IDS[to_nation]
	# The clipboard is this human's: the view hands over only with it empty (Game, seat_due), and
	# what is left on it is lost here, before the mission is packed with the seat.
	world.drop_clipboard()
	# The calls a question left (World._owed_calls) belong to the round they were left in.
	for fleet in world.fleets:
		fleet.erase("calls_owed")
	var incoming: Dictionary = world.nations[to_id]
	var outgoing := incoming.duplicate()
	outgoing["name"] = Balance.nation_names[world.human_nation]
	# The entry is the next human's copied, so their captain would stay in it.
	outgoing["captain"] = world.captain
	outgoing["gold"] = world.gold
	outgoing["rank_index"] = world.rank_index
	outgoing["score_bank"] = world.score_bank
	outgoing["known"] = world.discovered
	outgoing["fleets"] = world.fleets
	outgoing["human"] = true
	outgoing["seat"] = _pack(world)
	for fleet in world.fleets:
		fleet["owner"] = from_id
	world.nations.erase(to_id)
	world.nations[from_id] = outgoing
	world.gold = int(incoming.get("gold", 0))
	world.rank_index = int(incoming.get("rank_index", 0))
	world.score_bank = int(incoming.get("score_bank", 0))
	world.discovered = incoming.get("known", [])
	world.fleets = incoming.get("fleets", [])
	for fleet in world.fleets:
		fleet.erase("owner")
	_unpack(world, incoming.get("seat", {}), str(incoming.get("captain", Balance.nation_names[to_nation])))
	_rename(world, {"player": from_id, to_id: "player"})
	Balance.player_nation = to_nation
	world.human_nation = to_nation
	world.seat = to_index
	# A kontor visit is the human's who opened it.
	world.kontor_visit = {}
	outgoing.erase("support_waiting")
	# What other nations paid this human while parked (World._owe_parked).
	world.kontor_due += int(outgoing.get("kontor_waiting", 0))
	world.fees_due += int(outgoing.get("fees_waiting", 0))
	outgoing.erase("kontor_waiting")
	outgoing.erase("fees_waiting")
	var waiting: Dictionary = incoming.get("support_waiting", {})
	for payer in waiting.keys():
		world.book_support(str(payer), int(waiting[payer]))
	for owner in world.nations.keys():
		if world.treaties.has(owner):
			world.nations[owner]["treaties"] = world.treaties[owner]
	if not lent:
		arrive(world)


## The human now in the chair starts their round: FUN_000a9950 and the king's orders, FUN_0009d4f0,
## at the human's round start (0xaa5e0, 1.3 0x9c390 from 0x8f350), with the news held for them.
static func arrive(world: World, offer := true) -> void:
	var key := str(world.human_nation)
	for news: Dictionary in world.held_news.get(key, []):
		if str(news.get("board", "")) == "treaty":
			world.treaty_news(World.kept(news, "title"), World.kept(news, "body"), str(news.get("mood", "")), str(news["flag_owner"]), int(news.get("box_song", -1)))
		else:
			world.post_report(World.kept(news, "title"), World.kept(news, "body"), str(news.get("mood", "")), str(news.get("film", "")), news.get("at", World.NO_SPOT))
	world.held_news.erase(key)
	world.human_round_start()
	if offer:
		world.missions.consider_offer(world)


## A human who has lost leaves the table; the game goes on while one is left. With `arrive_now` the
## next human's round starts here, as at the hand-over, where the cursor has reached them. Without
## it the chair only changes hands (a lent sit) and their round starts as the cursor reaches them
## (World.seat_arriving): a human who leaves in their own round, the computers between the two sail
## first.
static func drop_active(world: World, arrive_now := true) -> void:
	var gone := world.human_nation
	var at := world.seat
	if several(world):
		sit(world, (world.seat + 1) % world.seats.size(), not arrive_now)
		world.seat_arriving = not arrive_now
	world.seats.remove_at(at)
	world.seat = world.seats.find(world.human_nation)
	world.seat_taken = several(world)
	world.nations[Balance.NATION_IDS[gone]].erase("human")
	if world.seat_leaving == gone:
		world.seat_leaving = -1


## A parked human who has lost leaves the table too: their seat goes, and the seat now playing
## keeps its place in the order.
static func drop_parked(world: World, owner: String) -> void:
	var at := world.seats.find(Balance.NATION_IDS.find(owner))
	if at < 0:
		return
	world.seats.remove_at(at)
	if at < world.seat:
		world.seat -= 1
	world.seat = clampi(world.seat, 0, maxi(0, world.seats.size() - 1))
	if world.nations.has(owner):
		world.nations[owner].erase("human")


## The name a human's row shows: the captain's, kept with the seat while it is packed (1.3
## 0x1ee10: a human's own name +0x3062, else the nation's).
static func captain_of(world: World, nation: int) -> String:
	if nation == world.human_nation:
		return world.captain
	var entry: Dictionary = world.nations.get(Balance.NATION_IDS[nation], {})
	var packed: Dictionary = entry.get("seat", {})
	var name := str(packed.get("captain", entry.get("captain", "")))
	return name if name != "" else str(Balance.nation_names[nation])


## The in-game start menu's row (1.3 0xe0080, Commands.LeaveSeat) has given a human's nation to the
## computer, its seat gone (drop_parked, or drop_active at the hand-over). It is cleaned as 0xdf700
## cleans a nation turned to the computer (0xdf819..0xdf762): every fleet's order +0x253 goes
## (0x15d30), so the computer's FUN_00107dd0 (FleetAI.give_orders) gives it one, and its course
## ends (+0x1cc, +0x1cd); then the nation's order ends (0xefc30, _strip_objects). `cursor` is the
## owner of 1.3's nation cursor [0x1a6c08] as the row is given away: the human in the chair
## ("player") for a parked human, the leaving human for the chair's own. What was kept for the
## human (the packed seat, the news held for them, what was paid to them while parked) goes too.
static func to_computer(world: World, owner: String, cursor := "player") -> void:
	var entry: Dictionary = world.nations.get(owner, {})
	if entry.is_empty():
		return
	var packed: Dictionary = entry.get("seat", {})
	var order: Dictionary = packed.get("missions", {})
	for key in ["human", "seat", "captain", "kontor_waiting", "fees_waiting", "support_waiting"]:
		entry.erase(key)
	world.held_news.erase(str(Balance.NATION_IDS.find(owner)))
	for fleet: Dictionary in FleetAI.nation_fleets(entry):
		fleet["role"] = 0
		fleet.erase("task")
		fleet["order"] = {}
		if str(fleet.get("port_id", "")) == "":
			fleet["anchor"] = world.fleet_position(fleet)
		fleet["lane"] = []
		fleet["segment"] = 0
		fleet["segment_progress"] = 0.0
		fleet["dest_id"] = ""
	_strip_objects(world, order, cursor)


## 1.3 0xefc30 on the leaving nation's order (read 2026-12-19): at status 8 to 11 (an object
## carried, an escort, a capture, a fleet hunted; +0xa4) 0xefb60 takes the object (+9, +10) off
## every ship of the five nations whose object nation (+0xb) is the cursor's, not the leaving
## nation's; at status 9 it also frees each such ship (0x145d0 with 0xff: the nation +0x1f is 0xff,
## so the in-use byte +0x23 clears and the ship is gone). Then the order is failed (status 3, +0xb9
## 0), which the remake drops with the packed seat. So a parked human who leaves keeps their own
## objects where they lie, and the chair's go: the owner's word on issue #3 was "exactly as 1.3".
## The remake's objects carry their nation (`mission_owner`, Missions.owner_of), so every ship
## of every side with one of the cursor's is found as in 1.3; every ship of a hunted fleet is added
## (1.3 marks them all, object 15); the escort's fluyt holds object 15 (issue #65). A ware order's
## object and chests lie on their ships (Missions.object_kind, since issue #29), so at status 9 the
## ships that bear the cursor's objects are freed too, as 0xefb60 with 1 does (issue #36).
static func _strip_objects(world: World, leaving: Dictionary, cursor: String) -> void:
	var status := _order_status(world, leaving)
	if status < 8 or status > 11:
		return
	var free_ships := status == 9
	var chair := cursor == "player"
	var order: Dictionary = leaving
	if chair:
		order = {}
		for key in SaveGame.MISSION_VARS:
			order[key] = world.missions.get(key)
	# 0xefb60 walks every ship of the five nations for an object whose nation (+0xb) is the
	# cursor's: the capture's object on its prey and any the cursor's fleets carry.
	var bearers: Array = []
	for list: Array in _fleet_lists(world):
		for fleet: Dictionary in list:
			for ship: Dictionary in fleet.get("ships", []):
				if ship.has("mission_object") and Missions.owner_of(ship) == cursor:
					bearers.append([fleet, ship])
	var carried := _order_status(world, order)
	var target := _any_fleet(world, str(order.get("target_fleet", "")))
	if carried == 11:
		for ship: Dictionary in target.get("ships", []):
			bearers.append([target, ship])
	# The escort's fluyt bears object 15 (Eskorte, issue #65), so it is among the bearers. A packed
	# seat from before that has a fluyt with none: the escort fleet's ships are added for it.
	var escort_borne := bearers.any(func(pair: Array) -> bool: return Missions.object_kind(pair[1]) == Missions.ESCORT_OBJECT)
	if carried == 9 and not escort_borne:
		var escort := _any_fleet(world, str(order.get("carrier", "")))
		for ship: Dictionary in escort.get("ships", []):
			bearers.append([escort, ship])
	if carried == 9 and chair:
		world.missions.carrier = ""
	for pair: Array in bearers:
		var fleet: Dictionary = pair[0]
		var ship: Dictionary = pair[1]
		Missions.drop_object(ship)
		if not free_ships:
			continue
		var ships: Array = fleet.get("ships", [])
		for index in ships.size():
			if is_same(ships[index], ship):
				ships.remove_at(index)
				break
		if ships.is_empty():
			_drop_fleet(world, fleet)


## 1.3's order status of a kept order: 8 an object carried, 9 an escort, 10 a capture, 11 a hunt.
static func _order_status(world: World, order: Dictionary) -> int:
	if str(order.get("phase", "")) != "active":
		return 0
	match str(order.get("stage", "")):
		"carrying":
			var kind := str((world.missions._by_id.get(int(order.get("mission_id", 0)), {}) as Dictionary).get("type", ""))
			return 9 if kind == "eskort" else 8
		"capture":
			return 10
		"hunt":
			return 11
	return 0


static func _fleet_lists(world: World) -> Array:
	var lists: Array = [world.fleets, FleetAI.nation_fleets(world.pirates)]
	for other in world.nations.keys():
		lists.append(FleetAI.nation_fleets(world.nations[other]))
	return lists


static func _any_fleet(world: World, id: String) -> Dictionary:
	if id == "":
		return {}
	for list: Array in _fleet_lists(world):
		for fleet: Dictionary in list:
			if str(fleet.get("id", "")) == id:
				return fleet
	return {}


static func _drop_fleet(world: World, fleet: Dictionary) -> void:
	for list: Array in _fleet_lists(world):
		list.erase(fleet)


static func _pack(world: World) -> Dictionary:
	var kept := {}
	for key in SEAT_VARS:
		kept[key] = world.get(key)
	var mission := {}
	for key in SaveGame.MISSION_VARS:
		mission[key] = world.missions.get(key)
	mission["offer_pay"] = world.missions.offer_pay
	kept["missions"] = mission
	# The options board's rows are each human's (1.3 keeps them by nation: 0x1a74b4, 0x1a74b8 and
	# 0x1a74bc, read at 0x109cc0 with the cursor's nation), and the next human's must not share them.
	kept["options"] = world.options.duplicate()
	return kept


static func _unpack(world: World, kept: Dictionary, name: String) -> void:
	if kept.is_empty():
		world.books = {"earn": {}, "spend": {}, "month_earn": 0, "month_spend": 0, "month_start": world.gold}
		world.rank = Balance.RANK_NAMES[world.rank_index]
		world.rank_months = {0: 0}
		world.statement = {}
		world.captain = name
		world.fees_due = 0
		world.kontor_due = 0
		world.discovery_bonus = 0
		world.sighted = {}
		world.book_rounds = []
		world.book_base = {}
		world.trade_log = {"sold": {}, "bought": {}, "ships_sold": {}, "ships_bought": {}, "built": {}}
		world.treaty_offers = []
		world.missions.reset()
		# A human's first round starts with the rows as they stand, which the options board keeps in
		# step with this machine's setup.ini (issue #45).
		world.options = world.options.duplicate()
		return
	# A seat packed before a key joined SEAT_VARS (an older save) keeps the shared value; but the
	# offers put to another human are not this one's.
	for key in SEAT_VARS:
		if kept.has(key):
			world.set(key, kept[key])
	if not kept.has("treaty_offers"):
		world.treaty_offers = []
	for key in SaveGame.MISSION_VARS:
		world.missions.set(key, kept["missions"][key])
	world.missions.offer_pay = int((kept["missions"] as Dictionary).get("offer_pay", -1))
	world.missions.adopt_carrier(world)


## Every owner in the shared state, once each: a dictionary reached twice (the treaty lists, a
## battle's fleets) would be turned back. What is kept for a parked human stays as it is.
static func _rename(world: World, names: Dictionary) -> void:
	var marked: Array = []
	# The wealth graph's months are keyed by owner, so each human's history follows them.
	for value in [world.ports, world.nations, world.treaties, world.resentment, world.war_record, world.pirates, world.pending_battles, world.fleets, world.treaty_inbox, world.wealth_log]:
		_walk(value, names, marked)
	for table in marked:
		table.erase(MARK)


static func _walk(value: Variant, names: Dictionary, marked: Array) -> void:
	if value is Array:
		var list: Array = value
		for index in list.size():
			if list[index] is String and names.has(list[index]):
				list[index] = names[list[index]]
			else:
				_walk(list[index], names, marked)
	elif value is Dictionary:
		var table: Dictionary = value
		if table.has(MARK):
			return
		table[MARK] = true
		marked.append(table)
		for key in table.keys():
			if key is String and (key == MARK or key == "seat"):
				continue
			var item: Variant = table[key]
			if item is String and names.has(item):
				table[key] = names[item]
			else:
				_walk(item, names, marked)
		var moved := {}
		for key in table.keys():
			if key is String and names.has(key):
				moved[key] = table[key]
		for key in moved.keys():
			table.erase(key)
		for key in moved.keys():
			table[names[key]] = moved[key]

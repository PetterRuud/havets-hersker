class_name BattleOutcome
extends RefCounted

## A ship's war-record booking in this battle, "sunk" or "taken", until the prize is settled.
const BOOKED := "war_booked"

## FUN_00029450, what a battle leaves behind: sunk ships, the beaten side's ships for the
## winner, a taken or ruined fort, and the war record (0x211f40). See notes/ghidra/battle.md
## "Battles: the map".

const MORALE_AFTER := 80
const POPULATION_MIN := 100
const POPULATION_MAX := 50000
const PRIZE_ID := "prize"
# FUN_00117430: the damage at which a computer winner lets ships go.
const DAMAGE_DROP_START := 99
const DAMAGE_DROP_STEP := 5
const DAMAGE_DROP_END := 10


static func apply(world: World, battle: BattleSim) -> void:
	var result := battle.result
	if result != BattleSim.ATTACKER_WON and result != BattleSim.DEFENDER_WON:
		# A draw (99) or both sides out of moves: only the sunk ships are booked.
		for unit in battle.units:
			if not bool(unit["fort"]) and _sank(world, unit["ship"]):
				_book(world, "sunk", _other(battle, unit), str(unit["owner"]), unit["ship"])
		return
	var winner := battle.winner()
	var loser := battle.defender if winner == battle.attacker else battle.attacker
	var winner_side := 0 if winner == battle.attacker else 1
	var loser_fleet: Dictionary = battle.defender_fleet if winner_side == 0 else battle.attacker_fleet
	# Ships sinking (leaks at the limit, or damage at 100) lose their men and stores; at
	# the leak limit the hold too.
	for unit in battle.units:
		if bool(unit["fort"]):
			continue
		var ship: Dictionary = unit["ship"]
		var leak_max := int(world.ships.get(str(ship.get("type", "")), {}).get("leak_max", 1))
		if int(ship.get("leaks", 0)) >= leak_max or int(ship.get("damage", 0)) >= 100:
			ship["crew"] = 0
			ship["shot"] = 0
			ship["guns"] = 0
			ship["provisions"] = 0
		if int(ship.get("leaks", 0)) >= leak_max:
			ship["cargo"] = {}
	if battle.port_battle:
		_port_after(world, battle, winner_side)
		# 0x29a3a (1.3 0x4a504): a port battle in which a shot was fired closes the port
		# (FUN_000d25c0), 5 months for a town's port; a defended port is a fleet battle by now.
		if battle.fired:
			world.close_port(battle.port, 5 if str(battle.port.get("owner", "")) == "neutral" else 0)
	# Each ship, once (0x29b91..0x29dd9; FUN_000db450 and FUN_000db710 are the two halves of
	# one booking): a wreck of either side (leak limit or damage 100), or a ship of the losing
	# side that struck or was beaten (state, morale over 98, or under its least crew). A ship
	# that sailed off is not booked. The remake keeps the wrecks as "sunk" and the others as
	# "taken" for its book; the ship carries its kind until the prize is settled, so a ship given
	# back is unbooked as it was booked. Sunk ships leave their fleet, and in a port battle so
	# do the winner's wrecks; morale over 80 comes down.
	for unit in battle.units:
		if bool(unit["fort"]):
			continue
		var ship: Dictionary = unit["ship"]
		var owner := str(unit["owner"])
		var leak_max := int(world.ships.get(str(ship.get("type", "")), {}).get("leak_max", 1))
		var sank := int(ship.get("leaks", 0)) >= leak_max
		var kind := ""
		if sank or int(ship.get("damage", 0)) > 99:
			kind = "sunk"
		elif int(unit["state"]) != BattleSim.ESCAPED and int(unit["side"]) != winner_side and (int(unit["state"]) == BattleSim.STRUCK \
				or int(ship.get("morale", 0)) > 98 or int(ship.get("crew", 0)) < Balance.crew_floor(str(ship.get("type", "")))):
			kind = "taken"
		if kind != "":
			_book(world, kind, _other(battle, unit), owner, ship)
			ship[BOOKED] = kind
		if sank or (battle.port_battle and int(ship.get("damage", 0)) > 99 and int(unit["side"]) == winner_side):
			_remove(_fleet_of(battle, unit), ship)
		if int(ship.get("morale", 0)) > MORALE_AFTER:
			ship["morale"] = MORALE_AFTER
	if loser_fleet.is_empty():
		_settled(battle)
		return
	# A ship that sailed off the field (the original's state 0x0e, the remake's 0x13) is set
	# aside and stays with its fleet.
	var escaped: Array = []
	for unit in battle.units:
		if not bool(unit["fort"]) and int(unit["state"]) == BattleSim.ESCAPED and is_same(_fleet_of(battle, unit), loser_fleet):
			escaped.append(unit["ship"])
	var taken: Array = []
	for ship in loser_fleet.get("ships", []):
		if not escaped.any(func(kept: Dictionary) -> bool: return is_same(kept, ship)):
			taken.append(ship)
	(loser_fleet["ships"] as Array).clear()
	for ship in escaped:
		(loser_fleet["ships"] as Array).append(ship)
	if battle.port_battle:
		_drop_empty(world, loser, loser_fleet)
		_settled(battle)
		return
	var winner_fleet: Dictionary = battle.attacker_fleet if winner_side == 0 else battle.defender_fleet
	# 1.3 0xaeaa0: the transfer screen goes by the winner's human byte (+0x3034), so a hot-seat
	# human who is not in the chair gets it too; the game lends them the chair for it
	# (`prize_holder`). A human at another machine has the computer's share-out.
	if winner == "player" or Seats.at_table(world, winner):
		_open_prize(world, winner, winner_fleet, loser, loser_fleet, taken)
		return
	_computer_prize(world, winner, winner_fleet, taken)
	_give_back(world, winner, loser, loser_fleet, taken)
	_settled(battle)


## FUN_00117430 (1.3 0xdbcd0), the computer's side of the transfer FUN_00095ce0. The men, stores,
## shot and goods of both fleets go into one pool first (0xdbcdb..0xdbd01). Then, at least once
## (a do-while, 0xdbd06..0xdbd4f), the ships at damage 99 or more leave both fleets, and from the
## second pass on (0xdb5d0) those whose leaks + the pass, at most 2/3 of their leak limit, reach
## the limit; again at 94, 89 and so on while the two hold more than 10 ships and the mark is
## over 10. FUN_00116c30 (BL = 1) fills the winner's free places from the prize in slot order,
## the pool is dealt to the winner (0xeb980, 0xeb9b0), and the prize fleet is wiped (0x15060):
## what did not fit is lost, not given back.
static func _computer_prize(world: World, _winner: String, winner_fleet: Dictionary, taken: Array) -> void:
	var own: Array = winner_fleet.get("ships", [])
	var pool := FleetAI.take_pool(own + taken)
	var limit := DAMAGE_DROP_START
	var sweep := 0
	while true:
		for list in [own, taken]:
			for ship in (list as Array).duplicate():
				if int(ship.get("damage", 0)) >= limit or _leak_dropped(ship, sweep):
					(list as Array).erase(ship)
		limit -= DAMAGE_DROP_STEP
		sweep += 1
		if own.size() + taken.size() <= FleetAI.MAX_SHIPS or limit <= DAMAGE_DROP_END:
			break
	while own.size() < FleetAI.MAX_SHIPS and not taken.is_empty():
		own.append(taken.pop_front())
	FleetAI.deal_pool(world, own, pool)
	taken.clear()


## 1.3 0xdb5d0 on pass k (none on the first): leaks + clamp(k, 0, 2/3 of the leak limit 0x1521cc)
## at the limit or over.
static func _leak_dropped(ship: Dictionary, sweep: int) -> bool:
	if sweep <= 0:
		return false
	var row := Balance.hull_row(str(ship.get("type", "")))
	if row.is_empty():
		return false
	var most := int(row["leaks"])
	return int(ship.get("leaks", 0)) + clampi(sweep, 0, most * 2 / 3) >= most


## The human's side: the template fleet of FUN_00029450 becomes the "Prise" fleet beside the
## winner's for the transfer screen (handbook 2, 5.3). The transfer is left out when the
## winner's fleet was destroyed, and the ships go back. A parked human's prize lies among
## their own fleets until they take the chair for it.
static func _open_prize(world: World, winner: String, winner_fleet: Dictionary, loser: String, loser_fleet: Dictionary, taken: Array) -> void:
	if (winner_fleet.get("ships", []) as Array).is_empty():
		_give_back(world, winner, loser, loser_fleet, taken)
		return
	var prize := {
		"id": PRIZE_ID, "name": "Prize", "color": str(winner_fleet.get("color", "red")),
		"port_id": str(winner_fleet.get("port_id", "")), "at_gate": bool(winner_fleet.get("at_gate", false)),
		"anchor": world.fleet_position(winner_fleet), "dest_id": "", "lane": [], "wind": 1.0, "segment": 0, "segment_progress": 0.0, "order": {},
		"ships": taken, "winner_id": str(winner_fleet.get("id", "")), "loser": loser, "loser_fleet": loser_fleet,
	}
	if winner == "player":
		world.fleets.append(prize)
	else:
		prize["owner"] = winner
		FleetAI.nation_fleets(world.nations[winner]).append(prize)
	world.prize_fleet_id = PRIZE_ID


## The parked human whose fleets hold the open prize, who must take the chair for its
## transfer; "" when it is the human in the chair's, or none is open.
static func prize_holder(world: World) -> String:
	if world.prize_fleet_id == "" or not world.fleet_by_id(world.prize_fleet_id).is_empty():
		return ""
	for owner: String in world.nations.keys():
		for fleet: Dictionary in FleetAI.nation_fleets(world.nations[owner]):
			if str(fleet.get("id", "")) == world.prize_fleet_id:
				return owner
	return ""


## A world that crossed the wire (SaveGame.to_bytes) holds the prize's beaten fleet as a copy of
## it: the prize is tied to the world's own fleet again, by its owner and id, so that what is left
## under "Prise" goes back to that fleet (close_prize).
static func relink_prize(world: World) -> void:
	var lists: Array = [world.fleets]
	for owner: String in world.nations.keys():
		lists.append(FleetAI.nation_fleets(world.nations[owner]))
	for list: Array in lists:
		for fleet: Dictionary in list:
			if str(fleet.get("id", "")) == PRIZE_ID and fleet.get("loser_fleet", null) is Dictionary:
				var beaten := world.owner_fleet(str(fleet.get("loser", "")), str((fleet["loser_fleet"] as Dictionary).get("id", "")))
				if not beaten.is_empty():
					fleet["loser_fleet"] = beaten


## The prize fleet of this id lies with a human, the one in the chair or one parked, so its
## transfer can be opened (a world that crossed the wire keeps no open prize, SaveGame.apply_state).
static func reopen_prize(world: World, prize_id: String) -> bool:
	if prize_id == "":
		return false
	relink_prize(world)
	world.prize_fleet_id = prize_id
	if world.fleet_by_id(prize_id).is_empty() and prize_holder(world) == "":
		world.prize_fleet_id = ""
		return false
	return true


## What the player left under "Prise" goes back to the beaten fleet (0x2a0a8). With
## take_all, as when no screen was shown, the winner's free places are filled first.
static func close_prize(world: World, take_all := false) -> void:
	# A parked human's prize closed without the screen (a fight fought unseen) is settled
	# among their own fleets, as take_all.
	var holder := prize_holder(world)
	var fleets: Array = world.fleets if holder == "" else FleetAI.nation_fleets(world.nations[holder])
	var prize := _fleet_in(fleets, world.prize_fleet_id)
	world.prize_fleet_id = ""
	if prize.is_empty():
		return
	if holder != "":
		take_all = true
	var winner_fleet := _fleet_in(fleets, str(prize["winner_id"]))
	var left: Array = prize["ships"]
	if take_all:
		var own: Array = winner_fleet.get("ships", [])
		while own.size() < FleetAI.MAX_SHIPS and not left.is_empty():
			own.append(left.pop_front())
	scrap_wrecks(world, winner_fleet)
	scrap_wrecks(world, prize)
	fleets.erase(prize)
	_give_back(world, "player" if holder == "" else holder, str(prize["loser"]), prize["loser_fleet"], left)
	for ship in winner_fleet.get("ships", []):
		if ship.erase(BOOKED) and Achievements.ours(world, "player" if holder == "" else holder):
			Achievements.earn("take_ship")


static func _fleet_in(fleets: Array, fleet_id: String) -> Dictionary:
	for fleet: Dictionary in fleets:
		if str(fleet.get("id", "")) == fleet_id:
			return fleet
	return {}


## 1.3 0xaf045..0xaf059: when the transfer screen (0xaea60, the prize and the harbour's) closes,
## every ship at damage 99 or more leaves both its fleets (0xdb580 with 99). A fleet left with no
## ship is gone; the prize fleet is left to close_prize.
static func scrap_wrecks(world: World, fleet: Dictionary) -> void:
	if fleet.is_empty():
		return
	var ships: Array = fleet.get("ships", [])
	for ship in ships.duplicate():
		if int(ship.get("damage", 0)) >= DAMAGE_DROP_START:
			ships.erase(ship)
	if ships.is_empty() and str(fleet.get("id", "")) != PRIZE_ID:
		_drop_empty(world, str(fleet.get("owner", "player")), fleet)


## The booking's kind is dropped from every ship once the prize is settled.
static func _settled(battle: BattleSim) -> void:
	for unit in battle.units:
		if not bool(unit["fort"]):
			(unit["ship"] as Dictionary).erase(BOOKED)


## The ships not taken return to the loser's fleet and their bookings are taken back
## (FUN_000db520, FUN_000db7e0). A beaten fleet with no ship left is dropped.
static func _give_back(world: World, winner: String, loser: String, loser_fleet: Dictionary, ships: Array) -> void:
	for ship in ships:
		var kind := str(ship.get(BOOKED, ""))
		if kind != "":
			_unbook(world, kind, winner, loser, ship)
		ship.erase(BOOKED)
		(loser_fleet["ships"] as Array).append(ship)
	_drop_empty(world, loser, loser_fleet)


## A port battle: the attacker's win hands the port over; a fort beaten to damage 99 is
## ruined (FUN_000d12b0).
static func _port_after(world: World, battle: BattleSim, winner_side: int) -> void:
	var port := battle.port
	if winner_side == 0:
		battle.loot = _plunder(world, battle)
		port["owner"] = battle.attacker
		port["fort_ordered"] = int(port.get("fort_level", 0))
		port["population"] = clampi(int(port.get("population", 0)) * 2 / 3, POPULATION_MIN, POPULATION_MAX)
	if BattleSim.fort_beaten(port) == 3:
		port["fort_repairing"] = false
		port["under_attack"] = 0
		port["fort_damage"] = 99
		port["fort_ordered"] = 0
		port["fort_cannons"] = 0
		port["fort_shot"] = 0
		port["fort_garrison"] = 0


## FUN_0012b6e0, before the port changes hands: the old owner's stock of the port's two
## products falls to the attacker, unless the owner is the town or a trade partner. It
## goes to the attacker's own stock there, and the pirates only carry it off. The war
## record gets the loads and their value at the goods price for both sides (FUN_000db9d0,
## categories 0, 3, 6, 9). A port without a fort ends with 0x65 and is not plundered.
## Returns the loads (0x1b4940).
static func _plunder(world: World, battle: BattleSim) -> int:
	var port := battle.port
	var owner := battle.defender
	if int(port.get("fort_level", 0)) <= 0 or owner == "neutral" or owner == "":
		return 0
	if battle.attacker != Planner.PIRATES and Diplomacy.has(world, battle.attacker, "trade", owner):
		return 0
	var loads := 0
	var value := 0
	for good_id in (port.get("produces", []) as Array).slice(0, 2):
		var stock := world.stock(port, owner, str(good_id))
		loads += stock
		value += stock * Balance.goods_price(int(world.goods.get(good_id, {}).get("base_price", 0)), world.price_word)
		world.set_stock(port, owner, str(good_id), 0)
		if battle.attacker != Planner.PIRATES:
			world.set_stock(port, battle.attacker, str(good_id), world.stock(port, battle.attacker, str(good_id)) + stock)
	# 0x2a..: a hired captain's master is credited the value (FUN_000d9b00, Piratenbeute).
	if battle.attacker == Planner.PIRATES and str(battle.attacker_fleet.get("master", "")) == "player":
		world.earn("pirate booty", value)
	for side in [[battle.attacker, "booty"], [owner, "plundered"]]:
		var record: Dictionary = world.war_record.get(side[0], {})
		world.war_record[side[0]] = record
		var entry: Array = record.get(side[1], [0, 0])
		entry[0] = int(entry[0]) + loads
		entry[1] = int(entry[1]) + value
		record[side[1]] = entry
	return loads


static func _drop_empty(world: World, owner: String, fleet: Dictionary) -> void:
	if not (fleet.get("ships", []) as Array).is_empty():
		return
	if world.nations.has(owner):
		FleetAI.nation_fleets(world.nations[owner]).erase(fleet)
	elif owner == "player":
		world.fleets.erase(fleet)


static func _fleet_of(battle: BattleSim, unit: Dictionary) -> Dictionary:
	return battle.attacker_fleet if int(unit["side"]) == 0 else battle.defender_fleet


static func _remove(fleet: Dictionary, ship: Dictionary) -> void:
	var ships: Array = fleet.get("ships", [])
	for index in ships.size():
		if is_same(ships[index], ship):
			ships.remove_at(index)
			return


static func _sank(world: World, ship: Dictionary) -> bool:
	var leak_max := int(world.ships.get(str(ship.get("type", "")), {}).get("leak_max", 1))
	return int(ship.get("leaks", 0)) >= leak_max or int(ship.get("damage", 0)) > 99


static func _other(battle: BattleSim, unit: Dictionary) -> String:
	return battle.defender if int(unit["side"]) == 0 else battle.attacker


## The war record (0x211f40, FUN_000db450 / FUN_000db710): by nation and opponent, the
## count and value of ships sunk and taken. world.war_record[by][kind][from] = [count, value].
static func _book(world: World, kind: String, by: String, from: String, ship: Dictionary) -> void:
	var record: Dictionary = world.war_record.get(by, {})
	world.war_record[by] = record
	var table: Dictionary = record.get(kind, {})
	record[kind] = table
	var entry: Array = table.get(from, [0, 0])
	entry[0] = int(entry[0]) + 1
	entry[1] = int(entry[1]) + Planner.ship_value(world, ship)
	table[from] = entry
	_book_hull(world, by, "won_hulls", ship, 1)
	_book_hull(world, from, "lost_hulls", ship, 1)
	_book_versus(world, by, from, ship, 0, 1)
	_book_versus(world, from, by, ship, 1, 1)


## The book's war page: per opponent and hull, how many were won and lost, as on the real game.
static func _book_versus(world: World, owner: String, other: String, ship: Dictionary, column: int, side_sign: int) -> void:
	var record: Dictionary = world.war_record.get(owner, {})
	world.war_record[owner] = record
	var table: Dictionary = record.get("versus", {})
	record["versus"] = table
	var row: Dictionary = table.get(other, {})
	table[other] = row
	var hull := str(ship.get("type", ""))
	var entry: Array = row.get(hull, [0, 0])
	entry[column] = maxi(0, int(entry[column]) + side_sign)
	row[hull] = entry


## The Gefechtsbilanz lists gains and losses by hull ([Schiffstyp], [Anzahl], [Wert]).
static func _book_hull(world: World, owner: String, kind: String, ship: Dictionary, side_sign: int) -> void:
	var record: Dictionary = world.war_record.get(owner, {})
	world.war_record[owner] = record
	var table: Dictionary = record.get(kind, {})
	record[kind] = table
	var hull := str(ship.get("type", ""))
	var entry: Array = table.get(hull, [0, 0])
	entry[0] = maxi(0, int(entry[0]) + side_sign)
	entry[1] = maxi(0, int(entry[1]) + side_sign * Planner.ship_value(world, ship))
	table[hull] = entry


static func _unbook(world: World, kind: String, by: String, from: String, ship: Dictionary) -> void:
	var table: Dictionary = (world.war_record.get(by, {}) as Dictionary).get(kind, {})
	if not table.has(from):
		return
	var entry: Array = table[from]
	entry[0] = maxi(0, int(entry[0]) - 1)
	entry[1] = maxi(0, int(entry[1]) - Planner.ship_value(world, ship))
	_book_hull(world, by, "won_hulls", ship, -1)
	_book_hull(world, from, "lost_hulls", ship, -1)
	_book_versus(world, by, from, ship, 0, -1)
	_book_versus(world, from, by, ship, 1, -1)

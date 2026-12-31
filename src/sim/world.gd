class_name World
extends RefCounted

const NO_SPOT := Vector2(-1, -1)
const LOOKOUT_RANGE := 8.0
# FUN_0010f020: a straight step costs 5, a diagonal one 7; rows above 9 are not sailed.
const SEA_STEP := 5
const SEA_STEP_DIAGONAL := 7
const SEA_FIRST_ROW := 9

var seed_value := 1540
var rng := RandomNumberGenerator.new()
var gold := 0
## The money books (FUN_000d9240 income, FUN_000d9260 spending, at 0x1f6fdc), by the
## kinds INFOVIEW.TXT names. Each kind keeps the total since the start of the game; the
## month figures restart with every month.
var books := {"earn": {}, "spend": {}, "month_earn": 0, "month_spend": 0, "month_start": 0}
## The book's goods and hull tabs: what was sold, bought and built, as [count, gold].
## WORLDnn, which of DATA/*.LEV the battles read.
var chart_id := ""
var trade_log := {"sold": {}, "bought": {}, "ships_sold": {}, "ships_bought": {}, "built": {}}
## The branch under income and spending, seen on the real game: the rounds just past, newest
## first, each with what it earned, spent and traded. book_base is the books at this round's start.
const BOOK_ROUNDS_KEPT := 11
## A goods cell on a ship holds at most 99 loads (1.3 0x14990, 0x14a80).
const CELL_LOADS := 99
var book_rounds: Array = []
var book_base := {}
var rank := "Merchant"
## The rank index (dword 0x212910) and the month word each rank was reached (0x2130f0).
var rank_index := 0
var rank_months: Dictionary = {0: 0}
## The banked score at 0x1bbb84.
var score_bank := 0
## The computer nations, by owner id: gold, rank and banked score (nation table 0x1e7630).
var nations: Dictionary = {}
# Diplomacy: each country's treaty partners by kind, and the offers and cancellations
# waiting for the round end.
var treaties: Dictionary = {}
var treaty_inbox: Array = []
## The offers put to the human at the table, {from, kind}, each asked in its box
## (Diplomacy.deliver). An answer (Commands.AnswerTreaty) must meet one of them.
var treaty_offers: Array = []
# The war record (0x211f40): war_record[by]["sunk" or "taken"][from] = [count, value].
var war_record: Dictionary = {}
# The table at 0x21282c: resentment[victim][aggressor]. See resent().
var resentment: Dictionary = {}
# Nation +0x1eb0 in the books: FUN_000d9990's bonus, paid with the next protection.
var discovery_bonus := 0
# FUN_000d7fc0's book: what others bought from the player's kontor, paid at the settlement
# (FUN_000d7cc0). Only a human settles, so a computer seller gets no gold.
var kontor_due := 0
# 0x2128c4: the last port raided.
var last_raid := -1
var captain := "Captain"
var year := 1540
var month := 1
## 0x2128e4 + 1: the step of the round, 1 to its 64.
var step_in_round := 1

var paused := true
## 0x2128fc: the wait of each of a round's 64 steps in 1/100 s, 50 at the start, 0 at the
## fastest, in steps of 5.
var run_speed := Balance.SLOWEST_SPEED
var plot_count := 8
var factory_output := 24
var outfitting := false
var discovered: Array = []
var notices: Array[String] = []
var reports: Array = []
# A computer fleet's attack on the player (FUN_00012cb0 with a human involved) waits here
# for the pre-battle screen (FUN_00026db0) when the game shows one; headless runs fight
# it at once.
var battle_screens := false
## The "Prise" fleet while the player's transfer after a won sea battle is open.
var prize_fleet_id := ""
## The fleet transfer's clipboard (handbook 4.3): item to amount, the goods and stores taken off
## a ship, and "mission" for an object cell's count. Whatever is left when the screen closes is lost
## (drop_clipboard), and it holds to the place it was filled at (place_of). Not saved.
var clipboard: Dictionary = {}
var clipboard_place := ""
## The object cell on the clipboard (1.3's store at +0x20ec holds one, 0xa5d20): {"kind", "count",
## "owner"} as Missions.cell_of, its count also under clipboard["mission"]. Not saved.
var clipboard_object: Dictionary = {}
## The kontor's visit (1.3 0x1176b0, 1.0 FUN_00076ed0): opening the kontor clears the price
## table (0x396828) and the ledger (0x396858), then fixes each seller's price for the port's two
## products (0x120700). {port, fleet, prices: "seller|good" to price, bought: "seller|good" to
## [count, value], sold: good to [count, value]}. Not saved.
var kontor_visit: Dictionary = {}
var pending_battles: Array = []
## The battle on the screen, which the battle's orders (Commands.BattleOrder and the rest) act on.
## Not saved: a battle cannot be saved halfway.
var live_battle: BattleSim = null
const WEALTH_MONTHS := 118
var wealth_log: Array = []
## The game goal (0x2128d0), its figures, the nations beaten (0x2128dc), and the end.
var goal := Balance.GOAL_WORLD
var goal_ports := Balance.GOAL_PORTS_DEFAULT
var goal_wealth := Balance.GOAL_WEALTH_DEFAULT
var nations_beaten := 0
## The level (0x213184 by flags), 0 Landratte. The start menu would set it; campaign.json can.
var difficulty := 0
## The pirates (nation 4): a nation record, kept out of `nations` because they are no player
## in the goals, the planner or diplomacy. Active from level 2 (FleetAI.pirates_active).
var pirates: Dictionary = {}
var game_over := false
## 0x213187, FUN_000c4a30: the random events start at this month.
const EVENT_MONTH := 24
## Map block +0x6c22: the cells where treasure still lies.
var treasures: Array = []
## FUN_000a8a50's table: the foreign fleets sighted this round, id to owner.
var sighted := {}
## The other nations' fleets by point, for the nation sailing now. Not saved.
var _stand := {}
## The month's statement (FUN_00014f00), filled by the settlement.
var statement := {}
var options := {"finance": true, "chronicle": true, "sight_own": true, "sight_foe": true, "port_left": true, "port_reached": true, "tips": true, "tips_delayed": true}
## 0x2128c8, the technology 0..9 (FUN_0012c9c0).
var tech := 0
## 0x2128f8, the clock when the game began: the hall of fame lists a game once.
var game_id := 0
## The owner who reached the goal, for the hall of fame (0xaa262).
var winner := ""
## 0x1e7425, the map's number on the new game board.
var map_number := 0
var wind_dir := 0
var wind_strength := 8
## The weather record at 0x212820: storm zone at +0, calm zone at +1. A zone below 6 is active.
var storm_zone := 6
var calm_zone := 6
## The current at each sea cell, row by row: direction 0..7, 8 for none. WORLD??.MAP after the harbors.
var currents := ""
var starting_stock := 80
var chart_name := ""
# Rounds played, and the date they count from (FUN_00016420).
var calendar_rounds := 0
# Harbor fees computer fleets have paid in the player's ports this month.
var fees_due := 0
# HistoricalTxt in MAP.INI: the file of the ports' stories, on the maps that have one.
var port_texts := ""
var ship_name_turn := {}
var _ship_names := {}
var calendar_start := 0
var human_nation := 0
## The humans at the table, by nation, and whose round it is (Seats).
var seats: Array = [0]
var seat := 0
var seat_due := false
## Set when a human who lost left the chair and the next one was seated at once, so the coming
## hand-over must not move on again.
var seat_taken := false
## Whether the month's turn (_on_new_month) is the seated human's month end too: false when that
## human's own came at their round's end (_seat_month) or the one whose round it was lost there.
var human_month_at_turn := true

## The nation of the human in the chair whom the start menu's row gave to the computer
## (Commands.LeaveSeat), or -1: at the hand-over that human leaves the table (Seats.drop_active)
## instead of only passing the chair on.
var seat_leaving := -1
## The human whom a lent sit put in the chair (Seats.drop_active without arrive_now): their round
## starts (Seats.arrive) as the cursor reaches them, not as they sat down.
var seat_arriving := false
## 1.3 0x1a6c48 (1.0 0x212920): fleet battles a computer fleet fought without the target losing a
## ship, by attacker fleet, target nation and target fleet (attack_mark_key). A human's fleet is
## attacked only while its mark is 0 (FleetAI.may_attack_fleet). Cleared only with a new game.
var attack_marks := {}
## News waiting for a parked hot-seat human, by nation number as text (Seats.hold_news).
var held_news := {}
## 1.3 0x364db8: the fleets paired this nation step (FleetAI.war_merge), by fleet id; cleared at
## each step of the nation cursor.
var pair_marks := {}
## 1.3 0x18ab90 (1.0 FUN_000da800's ring): the wealth each country keeps for the month, by nation
## number as text: [month word, wealth]. 0x18d60 (FUN_000da930) writes it afresh; 0x18c30 reads
## it, working it out on a nation's first ask in a month (wealth_asked, 0x18cbe's slot mark).
var wealth_kept := {}
var wealth_asked := {}
## 1.3 0x11dfe0: the four countries' standings (leading 0x95df0, falling behind 0x95cf0), worked
## out once a month word and nation step (0x164b50, 0x164b54) and read through 0x11e040 / 0x11e070.
var standings := {}
## The cursor between two humans' rounds: the nation sailing and the steps it has left.
var rounds_open := false
var round_cursor := 0
var round_left := 0
## Set by the game: the computers' rounds run a slice a frame (run_rounds with a budget) instead of
## all at once when the human's round ends. Off for the tests and scripts, which step whole months.
var spread_rounds := false
## Whose round is under way while rounds are open: a nation, the pirates, or "" between rounds.
var round_playing := ""
## The phase counter 0x2128e4 inside a computer nation's round.
var round_phase := 0
## The human's planner budgets (FUN_0014d9d0 at its round start) and the round they were made.
var player_plan := {}
var player_plan_at := ""
## 1.3 [0x364db4]: on only while a human's fleet runs its chooser after a move (FleetAI.player_after_move),
## so that it may attack the port it lies on from the sea (FleetAI.switch_lets).
var sea_attack := false
## The fleets that have had the step a battle stopped.
var round_done := {}
## While run_rounds has a time budget, the moment it runs out: a step of the fleets stops at the
## next fleet once it has passed and goes on from there next time (round_done), so no frame holds
## a whole step of a large nation. 0 is no limit.
var step_deadline_usec := 0
## The fleets a step of the fleets began with: a fleet founded during the step (a berthing
## explorer runs the manager) waits for the next one, however the step is split.
var step_roster := {}

## The game's screens fight a computer's battle inside its round. Not saved.
var stop_for_battles := false
## Set by the game: the human's walk of a step stops after a fleet's stage or call that posted a
## news, and the next tick_step goes on from there (step_walk), so the fleets after it move only
## once the clock runs again (1.3's step loop 0x8fb76, issue #44). Off for the tests and scripts,
## whose tick_step is a whole step. Not saved.
var stop_mid_step := false
## The human's walk a news stopped, saved: the fleets' ids it set out with ("ids"), the one at the
## cursor ("index"), its stage ("stage": 0 before its moves, 1 its calls, 2 after them), the next
## call and the calls due ("call", "due"), whether its course ended ("ended") and the fleets it has
## seen lose their last ship ("lost"). Empty between steps.
var step_walk: Dictionary = {}
var first_tips: Array[String] = []
## The small news with a first help of their own, given as the board closes (1.3 0xd5fb0:
## code 0x12 at 0xd616f, 0x19 at 0xd618b, 0x14 at 0xd61a7; 1.0 0x9cd11 in FUN_0009cb60), so a
## news the dispatcher drops gives none (Game._drop_note).
const FIRST_HELP := {"escrd15": "ProviantEnde1", "escrd17": "Moral1", "escrd21": "FeindFlotte1"}
# ChronicleTxt in 1.3's MAP.INI: only Historisk has a Chronik.
var has_chronicle := true
var chart_image := ""
var chart_size := Vector2.ZERO
var sea_mask := ""
var sea_cols := 80
var sea_rows := 60
var sea_cell := 8
var _sea_waters := PackedInt32Array()
var _sea_waters_mask := ""
var shipyard: Array = []
var yard_ready: Array = ["brig", "fluyt"]
## The word at 0x1f6868. FUN_000aa910 adds 1 when the nation cursor wraps, once
## per round, and a round is a month. Prices scale by it and mission deadlines count in it.
var price_word := 0
var missions := Missions.new()
var goods: Dictionary = {}
var ships: Dictionary = {}
var buildings: Dictionary = {}
var _port_steps: Dictionary = {}
## The flood fills by start cell. The sea mask never changes in a game, so a fill depends only on
## where it starts; the original keeps its last fill for its source too (0x2133c0, 0x2133c4).
## Up to FILL_CACHE_SIZE, the oldest dropped first, and emptied when the mask changes.
const FILL_CACHE_SIZE := 64
var _fill_cache: Dictionary = {}
var _fill_cache_mask := ""
## The sea mask as a bordered grid for the fill (`_sea_open_grid`).
var _sea_grid := PackedByteArray()
var _sea_grid_mask := ""
var _town_scenes: Array = []
var ports: Array = []
var lanes: Array = []
var fleets: Array = []


func load_campaign(path: String = "res://src/data/campaign.json") -> void:
	var text := FileAccess.get_file_as_string(path)
	if text == "":
		push_error("Campaign file is missing: %s" % path)
		return
	var data = JSON.parse_string(text)
	if typeof(data) != TYPE_DICTIONARY:
		push_error("Campaign file is not an object: %s" % path)
		return
	_apply_campaign(data)


func _apply_campaign(data: Dictionary) -> void:
	seed_value = int(data.get("seed", 1540))
	rng.seed = seed_value
	gold = int(data.get("start_gold", 100000))
	books = {"earn": {}, "spend": {}, "month_earn": 0, "month_spend": 0, "month_start": gold}
	trade_log = {"sold": {}, "bought": {}, "ships_sold": {}, "ships_bought": {}, "built": {}}
	book_rounds = []
	book_base = {}
	rank = str(data.get("rank", "Merchant"))
	rank_index = maxi(0, Balance.RANK_NAMES.find(rank))
	rank_months = {rank_index: 0}
	score_bank = 0
	# What a game left behind must not reach the next one started in the same session.
	kontor_due = 0
	fees_due = 0
	sighted.clear()
	statement = {}
	seat_due = false
	seat_taken = false
	seat_leaving = -1
	seat_arriving = false
	rounds_open = false
	round_cursor = 0
	round_left = 0
	round_playing = ""
	round_done = {}
	step_roster = {}
	step_walk = {}
	player_plan = {}
	player_plan_at = ""
	attack_marks = {}
	held_news = {}
	pair_marks = {}
	wealth_kept = {}
	wealth_asked = {}
	standings = {}
	captain = str(data.get("captain", "Captain"))
	difficulty = int(data.get("difficulty", 0))
	year = int(data.get("start_year", 1540))
	month = int(data.get("start_month", 1))
	step_in_round = int(data.get("start_day", 1))
	paused = true
	run_speed = Balance.SLOWEST_SPEED
	plot_count = int(data.get("plot_count", 8))
	factory_output = int(data.get("factory_output", 24))
	starting_stock = int(data.get("starting_stock", 80))
	sea_mask = ""
	var held := starting_stock
	price_word = 0
	tech = Balance.technology(year, 0)
	game_id = int(Time.get_unix_time_from_system())
	winner = ""
	yard_ready = data.get("shipyard", ["brig", "fluyt"])
	shipyard = yard_ready.duplicate()
	goods.clear()
	for entry in data.get("goods", []):
		goods[str(entry["id"])] = entry
	ships.clear()
	for entry in data.get("ships", []):
		ships[str(entry["id"])] = entry
	_name_hulls()
	buildings = data.get("buildings", {})
	ports.clear()
	for entry in data.get("ports", []):
		ports.append(_make_port(entry, held))
	_port_steps.clear()
	set_market_gaps()
	lanes.clear()
	for entry in data.get("lanes", []):
		var points: Array = []
		for pair in entry.get("points", []):
			points.append(Vector2(float(pair[0]), float(pair[1])))
		lanes.append({
			"from": str(entry["from"]),
			"to": str(entry["to"]),
			"wind": float(entry.get("wind", 1.0)),
			"points": points,
		})
	fleets.clear()
	var fleet_data: Dictionary = data.get("fleet", {})
	var fleet_ships: Array = []
	for ship_type in fleet_data.get("ships", []):
		var first_ship := {"type": str(ship_type), "cargo": {}}
		name_ship(first_ship, "player")
		fleet_ships.append(first_ship)
	var fleet_name := str(fleet_data.get("name", "")).strip_edges()
	var first_said: Variant = fleet_name
	if fleet_name == "":
		first_said = next_fleet_said()
		fleet_name = say(first_said)
	fleets.append({
		"id": str(fleet_data.get("id", "fleet-1")),
		"name": fleet_name,
		"color": str(fleet_data.get("color", "red")),
		"port_id": str(fleet_data.get("port", "home")),
		"dest_id": "",
		"lane": [],
		"wind": 1.0,
		"segment": 0,
		"segment_progress": 0.0,
		"order": {},
		"ships": fleet_ships,
	})
	if first_said is Array:
		fleets.back()["name_said"] = first_said
	else:
		# A name typed on the new game board is the first slot's all the same (0x15db0 names
		# slot n 'A' + n before the name is written).
		fleets.back()["letter"] = 0
	outfitting = false
	discovered.clear()
	missions.load_catalog()
	missions.reset()
	missions.rank = rank_index
	missions.seed(seed_value)


func _make_port(entry: Dictionary, held: int) -> Dictionary:
	var produces: Array = entry.get("produces", [])
	var demands: Array = entry.get("demands", [])
	if demands.is_empty():
		for good_id in goods.keys():
			if good_id not in produces:
				demands.append(good_id)
			if demands.size() >= 2:
				break
	var slots := maxi(1, int(entry.get("plot_slots", plot_count)))
	var plots: Array = []
	var plot_owners: Array = []
	var plot_ruins: Array = []
	plots.resize(slots)
	plot_owners.resize(slots)
	plot_ruins.resize(slots)
	for i in slots:
		plots[i] = ""
		plot_owners[i] = ""
		plot_ruins[i] = ""
	var starter_owner := str(entry.get("starter_owner", "player"))
	var starters: Array = entry.get("starter_factories", [])
	for i in starters.size():
		if i < plots.size() and str(starters[i]) != "":
			plots[i] = str(starters[i])
			plot_owners[i] = starter_owner
	var warehouse := {}
	var town_stock: Array = entry.get("town_stock", [])
	for good_id in goods.keys():
		warehouse[good_id] = held if good_id in produces else 0
		var slot := produces.find(good_id)
		if slot >= 0 and slot < town_stock.size():
			warehouse[good_id] = int(town_stock[slot])
	var map_pair: Array = entry.get("map", [0, 0])
	var water_pair: Array = entry.get("water", map_pair)
	var population := clampi(int(entry.get("population", Balance.YARD_PASS_POPULATION)), Balance.POPULATION_MIN, Balance.POPULATION_MAX)
	# FUN_00149e00: port bytes +0x14 and +0x15 are 20 and 50 in a nation's port, random
	# 0..99 otherwise. +0x14 scales the fort and yard prices (FUN_000d1370, FUN_000da930).
	var price_byte := 20 if str(entry.get("owner", "neutral")) != "neutral" else _roll(100)
	var market_byte := 50 if str(entry.get("owner", "neutral")) != "neutral" else _roll(100)
	# FUN_001499e0: a nation's port starts full, any other with a random handful.
	var pools := [Balance.NATION_PORT_SAILORS, Balance.NATION_PORT_PROVISIONS]
	if str(entry.get("owner", "neutral")) == "neutral":
		pools = [_roll(Balance.FREE_PORT_SAILORS), _roll(Balance.FREE_PORT_PROVISIONS)]
	return {
		"id": str(entry["id"]),
		"name": str(entry.get("name", entry["id"])),
		"owner": str(entry.get("owner", "neutral")),
		"produces": produces,
		"demands": demands,
		"harbor_fee": int(entry.get("harbor_fee", 0)),
		# The map's built places; Kalkutta and Bahia have none.
		"fort_level": clampi(int(entry.get("fort_level", 1)), 0, Balance.FORT_LEVEL_MAX),
		"fort_ordered": clampi(int(entry.get("fort_ordered", entry.get("fort_level", 1))), 0, Balance.FORT_LEVEL_MAX),
		"fort_garrison": int(entry.get("fort_garrison", 0)),
		"fort_cannons": int(entry.get("fort_cannons", entry.get("fort_level", 1))),
		"fort_shot": int(entry.get("fort_shot", 0)),
		"fort_gun_type": int(entry.get("fort_gun_type", Balance.FORT_GUN_TYPE)),
		"fort_damage": int(entry.get("fort_damage", 0)),
		"closed": bool(entry.get("closed", false)),
		"plots": plots,
		"plot_owners": plot_owners,
		"plot_ruins": plot_ruins,
		"warehouse": warehouse,
		"map": Vector2(float(map_pair[0]), float(map_pair[1])),
		"water": Vector2(float(water_pair[0]), float(water_pair[1])),
		"town": int(entry.get("town", -1)),
		"lot_cells": entry.get("lot_cells", []),
		"info_key": str(entry.get("info_key", "")),
		"has_shipyard": bool(entry.get("has_shipyard", false)),
		"yard_work": _yard_work(bool(entry.get("has_shipyard", false))),
		"population": population,
		"town_level": int(entry.get("town_level", -1)) if int(entry.get("town_level", -1)) >= 0 else Balance.town_level_for(population),
		"price_byte": int(entry.get("price_byte", price_byte)),
		"market_byte": int(entry.get("market_byte", market_byte)),
		"sailors": int(entry.get("sailors", pools[0])),
		"provision_pool": int(entry.get("provision_pool", pools[1])),
	}


func _yard_work(has_yard: bool) -> Dictionary:
	var work := {}
	if not has_yard:
		return work
	for hull in Balance.YARD_HULLS:
		work[hull] = 1 if hull in yard_ready else 0
	return work


func hull_ready(port_id: String, hull: String) -> bool:
	var port := port_by_id(port_id)
	if port.is_empty() or not bool(port.get("has_shipyard", false)):
		return false
	return int(port.get("yard_work", {}).get(hull, 0)) == 1


## 1.3 0x13660, the computer's yard order (from 0xd8153, 0xd9961, 0xd9a66, 0xd9c46, 0xd9df9 and
## 0xda12b): every hull's order is cancelled first (0x13520 on all five, the flag +0x141 only),
## then this hull is ordered (0x13540): one in work is flagged again, an empty slot starts
## (0x134e0 copies the work and sets the flag), and a finished hull is left as it is, so then no
## hull is ordered and the yard's pass picks one (advance_yards, 0x973ba). So a computer's yard
## works one hull at a time.
func order_hull(port_id: String, hull: String) -> String:
	var port := port_by_id(port_id)
	if port.is_empty() or not bool(port.get("has_shipyard", false)):
		return GameText.ui("This port has no shipyard.")
	var amount := Balance.yard_work_for(hull)
	if amount == 0:
		return GameText.ui("Unknown ship.")
	var work: Dictionary = port["yard_work"]
	var held := _yard_held(port)
	for each in Balance.YARD_HULLS:
		if int(work.get(each, 0)) > 1:
			held[each] = true
	var left := int(work.get(hull, 0))
	if left == 1:
		return GameText.ui("That hull is finished.")
	if left == 0:
		work[hull] = amount
	held.erase(hull)
	return ""


## 1.3 0x13580: a hull in work (byte +0x13c over 1) whose order stands (+0x141). The yard's pass
## works only these (0x13610), and its workers, months and film count only these (0x97170,
## 0xc4680, 0xc65b0). A hull whose order the player cancelled keeps its work and waits; the remake
## keeps those hulls in "yard_held".
static func hull_ordered(port: Dictionary, hull: String) -> bool:
	return int((port.get("yard_work", {}) as Dictionary).get(hull, 0)) > 1 and not (port.get("yard_held", {}) as Dictionary).has(hull)


func _yard_held(port: Dictionary) -> Dictionary:
	if not port.get("yard_held", null) is Dictionary:
		port["yard_held"] = {}
	return port["yard_held"]


## 1.3 0xc8ed0, the yard board's row in the nation's own port: a finished hull's row does nothing
## (0x13450); an ordered hull's order is cancelled (0x13520: the flag only, the work stays and no
## gold comes back); any other hull is ordered (0x13540): one in work goes on, an empty slot starts
## (0x134e0, the work from the table 0x152154).
func toggle_hull_order(port_id: String, hull: String) -> String:
	var port := port_by_id(port_id)
	if port.is_empty() or not bool(port.get("has_shipyard", false)):
		return GameText.ui("This port has no shipyard.")
	var amount := Balance.yard_work_for(hull)
	if amount == 0:
		return GameText.ui("Unknown ship.")
	var work: Dictionary = port["yard_work"]
	var left := int(work.get(hull, 0))
	if left == 1:
		return GameText.ui("That hull is finished.")
	if hull_ordered(port, hull):
		_yard_held(port)[hull] = true
	elif left > 1:
		_yard_held(port).erase(hull)
	else:
		work[hull] = amount
		_yard_held(port).erase(hull)
	return ""


## FUN_00126c70, what a yard pays for a ship: the yard's price of the ship's own value, by its
## sail byte against the technology, its damage and its leaks; a fiftieth at 100 damage.
func ship_sale_price(ship: Dictionary, port: Dictionary) -> int:
	var value := Balance.yard_hull_price(Planner.ship_value(self, ship), int(port.get("town_level", 0)), int(port.get("price_byte", 0)), tech)
	value = (int(ship.get("sail", tech)) + 20 - tech) * value / 20
	var damage := int(ship.get("damage", 0))
	if damage >= 100:
		return value / 50
	return (value * (150 - damage) / 180 * (16 - int(ship.get("leaks", 0)))) >> 4


func clear_hull(port_id: String, hull: String) -> void:
	var port := port_by_id(port_id)
	if port.is_empty():
		return
	var work: Dictionary = port.get("yard_work", {})
	if work.has(hull):
		work[hull] = 0


## One pass of FUN_0012c190: FUN_000d2240 once per point from FUN_0012bfa0, which
## grows with the port's population.
func advance_yards() -> void:
	for port in ports:
		if not bool(port.get("has_shipyard", false)):
			continue
		var work: Dictionary = port["yard_work"]
		# FUN_0012c190 (1.3 0x97230): a yard with no ordered hull in work (0x13580, 0x9735b) orders
		# one itself, the first unfinished slot from a random one onward (0x13540, 0x973ba): a hull
		# whose order was cancelled goes on, an empty slot starts (FUN_000d2120 copies the work).
		var busy := false
		for hull in Balance.YARD_HULLS:
			if hull_ordered(port, hull):
				busy = true
		if not busy:
			var start := _roll(5)
			for step in 5:
				var hull := Balance.YARD_HULLS[(start + step) % 5]
				if int(work.get(hull, 0)) != 1:
					if int(work.get(hull, 0)) == 0:
						work[hull] = Balance.yard_work_for(hull)
					_yard_held(port).erase(hull)
					break
		# A parked human's yards work as a human's do.
		var yard_owner := str(port.get("owner", ""))
		if Seats.parked(self, yard_owner):
			yard_owner = "player"
		var points := Balance.yard_pass_work(int(port.get("population", 0)), Balance.yard_level_work(yard_owner, difficulty))
		while points > 0:
			var applied := false
			for index in range(Balance.YARD_HULLS.size() - 1, -1, -1):
				var hull := Balance.YARD_HULLS[index]
				var left := int(work.get(hull, 0))
				# 0x13610 works only an ordered hull.
				if not hull_ordered(port, hull):
					continue
				work[hull] = left - 1
				# [Newship]: a hull finished in the player's yard; a parked human's waits for
				# their round (news kind 1, FUN_00085e40).
				if left == 2 and (str(port.get("owner", "")) == "player" or Seats.parked(self, str(port.get("owner", "")))):
					var news := {"title": ["port", str(port["id"])], "body": ["news", "Newship", ["hull", hull]], "mood": "good", "film": "escra06%s" % "abcde"[_hull_index(hull)], "at": port.get("water", NO_SPOT)}
					if str(port.get("owner", "")) == "player":
						post_report(news["title"], news["body"], news["mood"], news["film"], news["at"])
					else:
						Seats.hold_news(self, str(port.get("owner", "")), news)
				points -= 1
				applied = true
				if points == 0:
					break
			if not applied:
				break


## The second half of a FUN_0012c190 pass: each port's sailors and provisions may grow
## toward caps set by its population. It runs from the first month on.
func refill_pools() -> void:
	if price_word <= 0:
		return
	# 1.3 0x9727b (1.0 0x12c1ae): k is the ships of every nation 0..3 in play, the human's and
	# the computers', not the pirates'.
	var ships_out := 0
	for fleet in fleets:
		ships_out += (fleet.get("ships", []) as Array).size()
	for owner in nations.keys():
		if owner == Planner.PIRATES:
			continue
		for fleet in nations[owner].get("fleets", []):
			ships_out += (fleet.get("ships", []) as Array).size()
	for port in ports:
		var population := int(port.get("population", 0))
		var sailors := int(port.get("sailors", 0))
		if Balance.sailor_cap(population) > sailors and _roll(sailors) < 50:
			var spread := (3 if _free_port(port) else 6) * ships_out + 20
			sailors += floori(floori(_roll(spread) * population / 2000.0) / 48.0) + 20
		port["sailors"] = clampi(sailors, 0, Balance.POOL_MAX)
		var food := int(port.get("provision_pool", 0))
		var cap := Balance.provision_cap(population)
		if food < cap and floori(cap / 300.0) > _roll(floori(food / 100.0)):
			food += floori(floori(_roll(2 * ships_out + 10) * population / 40.0) / 48.0) + 200
		port["provision_pool"] = clampi(food, 0, Balance.POOL_MAX)


## FUN_001178d0: 0 to n - 1, or 0 when n is not positive.
func _roll(n: int) -> int:
	return rng.randi_range(0, n - 1) if n > 0 else 0


## A port held by the player or by no nation. FUN_00109bc0 and FUN_00109be0 put the
## computer nations' ports apart.
func _free_port(port: Dictionary) -> bool:
	var owner := str(port.get("owner", ""))
	return owner == "player" or owner == "neutral" or owner == "" or Seats.parked(self, owner)


func _trade_catalog(chart: Dictionary = {}) -> Array:
	var text := FileAccess.get_file_as_string("res://src/data/trade_goods.json")
	var parsed = JSON.parse_string(text)
	if typeof(parsed) != TYPE_ARRAY:
		return []
	# GGOODS.INI marks Mat alone as food (Food = 1); 1.3 0x128b0 reads the flags (0x152670).
	for item in parsed:
		item["food"] = int(item["frame"]) == Balance.FOOD_FRAME
	# MAP.INI's GoodsPara: a map's own goods stand in the same frames under the same ids.
	for own in chart.get("goods", []):
		for item in parsed:
			if int(item["frame"]) == int(own["frame"]):
				item["name"] = own["name"]
				item["base_price"] = own["price"]
				item["base_build_cost"] = own["factory"]
				item["food"] = bool(own.get("food", item["food"]))
				Balance.site_output[int(own["frame"])] = int(own["output"])
	return parsed


## "Flotte A" in the shots: the first free letter after the word.
func next_fleet_name() -> String:
	return say(next_fleet_said())


## The same name as it is made, ["fleet", letter], for the fleet's name_said: a name the game gave
## follows the language, one the player typed (Commands.RenameFleet) does not. A letter a renamed
## fleet still holds (fleet_letter) is not given again.
func next_fleet_said() -> Array:
	var taken: Array = fleets.map(func(fleet: Dictionary) -> String: return str(fleet.get("name", "")))
	var letters: Array = fleets.map(fleet_letter)
	for index in 26:
		var said := ["fleet", char(65 + index)]
		if say(said) not in taken and index not in letters:
			return said
	return ["fleet", ""]


## The fleet's slot among the nation's 20 (1.3 0x17b950 + nation × 0x3071 + slot × 0x264), as its
## letter: 0 for A. The game names a new fleet by its slot ('A' + slot, 0x15230, from the first
## free slot at 0xc6a9f), and a rename (0x6f830) changes the name, not the slot; the chart's keys
## 'a'..'t' open a fleet by it (0xc2703). The remake keeps it as the letter it named the fleet
## by, and a rename keeps it in "letter". -1 for a fleet named otherwise.
static func fleet_letter(fleet: Dictionary) -> int:
	if fleet.has("letter"):
		return int(fleet["letter"])
	var said: Variant = fleet.get("name_said")
	if said is Array and (said as Array).size() == 2 and str(said[0]) == "fleet" and str(said[1]).length() == 1:
		return str(said[1]).unicode_at(0) - 65
	return -1


## 1.3 0x15a50 over the nation's twenty slots: the first that no fleet holds (fleet_letter), or
## -1 with all taken. The escort takes it (Missions._launch_escort); the prize is no slot's (the
## transfer builds it apart, 0xae9e0), so it has no letter.
func first_free_slot() -> int:
	var letters: Array = fleets.map(fleet_letter)
	for index in 20:
		if index not in letters:
			return index
	return -1


func next_fleet_id() -> String:
	var number := fleets.size() + 1
	var fleet_id := "fleet-%d" % number
	while not fleet_by_id(fleet_id).is_empty():
		number += 1
		fleet_id = "fleet-%d" % number
	return fleet_id


func _arm_chart_ships() -> void:
	outfitting = true
	for ship_id in ships.keys():
		var row := Balance.hull_row(str(ship_id))
		if row.is_empty():
			continue
		ships[ship_id]["cargo"] = maxi(1, int(row["tons"]) / Balance.LOAD_TONS)
		ships[ship_id]["crew_min"] = int(row["crew_min"])
		ships[ship_id]["crew_max"] = int(row["crew_max"])
		ships[ship_id]["gun_max"] = int(row["guns"])
		ships[ship_id]["leak_max"] = int(row["leaks"])
	for fleet in fleets:
		for ship in fleet["ships"]:
			prepare_ship(ship)
	# Port +0x153 + nation: the human, like every nation, starts knowing its own ports, which
	# are England's only when England is played.
	discovered.clear()
	for port in ports:
		if str(port.get("owner", "")) == "player":
			discovered.append(str(port["id"]))
	if discovered.is_empty() and not ports.is_empty():
		discovered.append(str(ports[0]["id"]))


func prepare_ship(ship: Dictionary) -> void:
	if not outfitting or ship.has("crew"):
		return
	var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
	var hands := int(spec.get("crew_min", 0))
	ship["sail"] = tech
	ship["crew"] = hands
	ship["provisions"] = hands * 8
	ship["guns"] = 0
	ship["gun_type"] = 1
	ship["shot"] = 0


func ship_hold_tons(ship: Dictionary) -> int:
	return Balance.hold_tons(str(ship.get("type", "")), int(ship.get("sail", 0)))


func ship_goods_loads(ship: Dictionary) -> int:
	var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
	if not ship.has("crew"):
		return int(spec.get("cargo", 0))
	var _goods := 0
	for amount in (ship.get("cargo", {}) as Dictionary).values():
		_goods += int(amount)
	var fittings := Balance.fitting_tons(
		int(ship.get("crew", 0)),
		int(ship.get("provisions", 0)),
		int(ship.get("guns", 0)),
		int(ship.get("gun_type", 1)),
		int(ship.get("shot", 0)),
		0
	)
	return maxi(0, int((ship_hold_tons(ship) - fittings) / float(Balance.LOAD_TONS)))


func port_known(port_id: String) -> bool:
	if not outfitting:
		return true
	return port_id in discovered


func port_by_id(port_id: String) -> Dictionary:
	for port in ports:
		if str(port["id"]) == port_id:
			return port
	return {}


func fleet_by_id(fleet_id: String) -> Dictionary:
	for fleet in fleets:
		if str(fleet["id"]) == fleet_id:
			return fleet
	return {}


## The map's own sites, lot by lot: 1 and 2 are the town's first and second good.
static func _map_sites(lots: Array, produces: Array) -> Array:
	if lots.is_empty():
		return produces.duplicate()
	var sites: Array = []
	for kind in lots:
		var slot := int(kind) - 1
		sites.append(str(produces[slot]) if slot >= 0 and slot < 2 and slot < produces.size() else "")
	return sites


func _town_scene(town_index: int) -> Array:
	if _town_scenes.is_empty():
		var parsed = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/towns.json"))
		if parsed is Dictionary:
			_town_scenes = parsed.get("scenes", [])
	if town_index < 0 or town_index >= _town_scenes.size():
		return []
	return _town_scenes[town_index]


func _town_slot_count(town_index: int) -> int:
	return _town_scene(town_index).size()


## 0x81aeb, GebaeudeAbreissen on the site panel: the human burns its own site in any port.
## In its own port it also burns another's, unless that owner is on its peace list +0x3042.
func may_burn(port: Dictionary, plot_index: int) -> bool:
	var owners: Array = port.get("plot_owners", [])
	var site_owner := str(owners[plot_index]) if plot_index < owners.size() else ""
	if site_owner == "player":
		return true
	if str(port.get("owner", "")) != "player":
		return false
	return site_owner not in (treaties.get("player", {}).get("peace", []) as Array)


## The port's plots from a 50-cell lot table (0 free, 1 and 2 the products, 3 no lot), each
## with the scene cell it stands on and that cell's flags: FUN_0013fa00 tests 2 for plot bit
## 0x40, FUN_0013fa40 tests 1 for 0x80.
func place_lots(port: Dictionary, lots: Array) -> void:
	var scene := _town_scene(int(port.get("town", -1)))
	var cells: Array = []
	var kinds: Array = []
	var flags: Array = []
	for cell in mini(scene.size(), lots.size()):
		if int(lots[cell]) != 3:
			cells.append(cell)
			kinds.append(lots[cell])
			flags.append(int((scene[cell] as Array)[3]))
	var sites := _map_sites(kinds, port.get("produces", []))
	var owners: Array = []
	var ruins: Array = []
	var points: Array = []
	for site in sites:
		owners.append("neutral" if str(site) != "" else "")
		ruins.append("")
		points.append(0)
	port["lot_cells"] = cells
	port["lot_flags"] = flags
	port["plots"] = sites
	port["plot_owners"] = owners
	port["plot_ruins"] = ruins
	port["plot_points"] = points


## The chart's nations, goods and hulls by name in the language chosen: GFLAGS.TXT, or the map's own
## XFLAGS1 or XFLAGS2 (MAP.INI's FlagsTxt), and GGOODS.TXT or XGOODS1.TXT, each by its [NN.Land] or
## [NN.Ware] key. The chart's data keeps the Norwegian edition's names for a language without them.
## Called by apply_chart, again when the language is switched on the Innstillinger board, and after
## a save or a peer's world is put in (SaveGame.apply_state). Then everything the world wrote to
## show later is written again from how it was made (say): the ports (port_title), the nations,
## the fleets' own names (name_said), the reports waiting and the news held for a seat, the
## mission's names and the month's statement. Words kept without that, a name the player typed or
## a save from before, stay as they were written.
func apply_names(chart: Dictionary) -> void:
	Balance.nation_names = chart_nations(chart)
	var wares := "XGOODS1" if chart.has("goods") else "GGOODS"
	for item: Dictionary in goods.values():
		item["name"] = GameText.name_of(wares, "%02d.Ware" % int(item.get("frame", 0)), str(item.get("name", "")))
	_name_hulls()
	var listed := {}
	for entry: Dictionary in chart.get("ports", []):
		listed[str(entry.get("id", ""))] = entry
	for port: Dictionary in ports:
		if listed.has(str(port.get("id", ""))):
			port["name"] = port_title(chart, listed[str(port["id"])])
	for owner: String in nations.keys():
		var index := Balance.nation_index(owner)
		if index >= 0 and index < Balance.nation_names.size():
			nations[owner]["name"] = Balance.nation_names[index]
		if nations[owner].has("captain"):
			nations[owner]["captain"] = nation_name_again(str(nations[owner]["captain"]), chart, index)
	captain = nation_name_again(captain, chart, Balance.player_nation)
	for fleet: Dictionary in _every_fleet():
		if fleet.has("name_said"):
			fleet["name"] = say(fleet["name_said"])
		# A ship the game named from its texts (the escort's fluyt, SOBJNAME [NAME15]).
		for ship: Dictionary in fleet.get("ships", []):
			if ship.has("name_said"):
				ship["name"] = say(ship["name_said"])
	for report: Dictionary in reports:
		say_again(report)
	for waiting: Array in held_news.values():
		for news: Dictionary in waiting:
			say_again(news)
	missions.name_again(self)
	if statement.has("round"):
		statement["last_month"] = period_text(int(statement["round"]))
		statement["month"] = round_text(int(statement["round"]))
	if statement.get("support", null) is Dictionary:
		var protection_by := {}
		for number: int in statement["support"]:
			if number >= 0 and number < Balance.nation_names.size():
				protection_by[Balance.nation_names[number]] = int(statement["support"][number])
		statement["protection_by"] = protection_by


## A port's name in the language chosen: WORLD01.TXT and WORLD11.TXT name the historical map's and
## Østersjøen's by the port's WELTINFO / XWELT1 key, the file by the chart's id. The other maps have
## no such file in either edition, so their ports keep the chart's names, as 1.3 gives them.
static func port_title(chart: Dictionary, entry: Dictionary) -> String:
	var key := str(entry.get("info_key", entry.get("name", "")))
	return GameText.name_of(str(chart.get("id", "")).to_upper(), key, str(entry.get("name", "")))


func _every_fleet() -> Array:
	var all: Array = fleets.duplicate()
	for owner: String in nations.keys():
		all.append_array(FleetAI.nation_fleets(nations[owner]))
	all.append_array(FleetAI.nation_fleets(pirates))
	return all


## The hulls by MAIN.TXT [1.Schiffstyp] .. [5.Schiffstyp], in the language chosen.
func _name_hulls() -> void:
	for id in ships:
		var hull := Balance.YARD_HULLS.find(str(id))
		if hull >= 0:
			ships[id]["name"] = GameText.name_of("MAIN", "%d.Schiffstyp" % (hull + 1), str(ships[id].get("name", id)))


## The chart's six nations by name in the language chosen, England (or the map's first) to Neutral;
## in another language when one is given.
static func chart_nations(chart: Dictionary, of := "") -> Array:
	var flags := {"_x": "XFLAGS2", "_n": "XFLAGS1"}.get(str(chart.get("flag_set", "")), "GFLAGS") as String
	var listed: Array = chart.get("nations", Balance.REAL_NATIONS)
	var named: Array = []
	for index in listed.size():
		named.append(GameText.name_of(flags, "%02d.Land" % (index + 1), str(listed[index]), of))
	return named


## A nation's name as the game gave it (a captain with no name typed takes the nation's, and the
## hall of fame keeps a computer's), in the language chosen; any other text as it is. The name
## is known in any language there is, cut as the hall's file cuts it (cut > 0).
static func nation_name_again(text: String, chart: Dictionary, index: int, cut := 0) -> String:
	if index < 0:
		return text
	for language in GameText.there():
		var named := chart_nations(chart, language)
		if index < named.size() and _cut_name(str(named[index]), cut) == text:
			var now := chart_nations(chart)
			return _cut_name(str(now[index]), cut) if index < now.size() else text
	return text


static func _cut_name(text: String, cut: int) -> String:
	if cut <= 0:
		return text
	var out := ""
	for index in mini(text.length(), cut):
		out += text[index] if text.unicode_at(index) < 256 else "?"
	return out


## The map's name in the language chosen (MAP.TXT); chart "name" is the Norwegian edition's, by
## which a save names its map.
static func chart_title(chart: Dictionary) -> String:
	return GameText.name_of("MAP", str(chart.get("name_key", "")), str(chart.get("name", "")))


func apply_chart(chart: Dictionary) -> void:
	chart_name = str(chart.get("name", ""))
	chart_id = str(chart.get("id", ""))
	Balance.nation_names = chart_nations(chart)
	Balance.flag_set = str(chart.get("flag_set", ""))
	Balance.ship_lists = chart.get("ship_lists", Balance.USUAL_SHIP_LISTS)
	ship_name_turn.clear()
	Balance.time_fact = float(chart.get("time_fact", 1.0))
	Balance.map_scale = float(chart.get("scale", 1.0))
	Balance.range_fact = float(chart.get("range_fact", 1.0))
	calendar_rounds = 0
	Balance.flag_films = chart.get("flag_films", Balance.REAL_FLAG_FILMS)
	Balance.goods_set = "_x" if chart.has("goods") else ""
	Balance.site_output = Balance.SITE_OUTPUT.duplicate()
	has_chronicle = bool(chart.get("chronicle", true))
	port_texts = str(chart.get("port_texts", ""))
	chart_image = str(chart.get("image", ""))
	chart_size = Vector2(float(chart.get("width", 0)), float(chart.get("height", 0)))
	sea_cell = maxi(1, int(chart.get("cell", 8)))
	sea_cols = int(chart.get("width", 640)) / sea_cell
	sea_rows = int(chart.get("height", 480)) / sea_cell
	var mask := str(chart.get("sea", ""))
	sea_mask = mask if mask.length() == sea_cols * sea_rows else ""
	treasures = (chart.get("treasures", []) as Array).duplicate(true)
	for place in treasures.size():
		treasures[place] = [int(treasures[place][0]), int(treasures[place][1])]
	var flow := str(chart.get("currents", ""))
	currents = flow if flow.length() == sea_cols * sea_rows else ""
	var catalog := _trade_catalog(chart)
	if not catalog.is_empty():
		goods.clear()
		for item in catalog:
			goods[str(item["id"])] = item
		shipyard.clear()
		for ship_id in ["brig", "corvette", "frigate", "fluyt", "galleon"]:
			if ships.has(ship_id):
				shipyard.append(ship_id)
	apply_names(chart)
	var good_ids: Array = goods.keys()
	ports.clear()
	var index := 0
	for entry in chart.get("ports", []):
		var listed: Array = []
		for slot in entry.get("goods", []):
			var slot_index := int(slot) - 1
			if slot_index >= 0 and slot_index < catalog.size():
				var good_id := str(catalog[slot_index]["id"])
				if good_id not in listed:
					listed.append(good_id)
		# The harbor board lists two goods for sale and two that sell best.
		var produces: Array = []
		var demands: Array = []
		if listed.size() >= 2:
			produces = [listed[0], listed[1]]
		if listed.size() >= 4:
			demands = [listed[2], listed[3]]
		if produces.is_empty() and good_ids.size() >= 2:
			produces.append(good_ids[index % good_ids.size()])
			produces.append(good_ids[(index + 1) % good_ids.size()])
		if demands.is_empty():
			for good_id in good_ids:
				if good_id not in produces:
					demands.append(good_id)
				if demands.size() >= 2:
					break
		# Port +0x13a from the map: the human is nation 0, the others are computer nations.
		var owner := Balance.owner_for(int(entry.get("nation", 0 if index == 0 else 5)))
		# The MBUIL.DAT scene its town is, by the two digits at +0x15d and +0x166 of the map's port.
		var town_index := int(entry.get("town", -1))
		var has_shipyard := bool(entry.get("yard", false))
		var slots_here := 4 if not produces.is_empty() else plot_count
		if town_index >= 0:
			var counted := _town_slot_count(town_index)
			if counted > 0:
				slots_here = counted
		# The town's scene cells the map leaves as lots (3 is none); plot n stands on lot_cells[n].
		var lot_kinds: Array = []
		var lot_cells: Array = []
		var map_lots: Array = entry.get("lots", [])
		for cell in mini(slots_here, map_lots.size()):
			if int(map_lots[cell]) != 3:
				lot_cells.append(cell)
				lot_kinds.append(map_lots[cell])
		if not lot_cells.is_empty():
			slots_here = lot_cells.size()
		var placed := {
			"id": str(entry["id"]),
			"name": port_title(chart, entry),
			"owner": owner,
			"produces": produces,
			"demands": demands,
			"starter_factories": _map_sites(lot_kinds, produces),
			"lot_cells": lot_cells,
			"info_key": str(entry.get("info_key", entry["name"])),
			"starter_owner": "neutral",
			"plot_slots": slots_here,
			"town": town_index,
			"has_shipyard": has_shipyard,
			"fort_level": int(entry.get("fort", 1)),
			"fort_gun_type": int(entry.get("fort_gun_type", Balance.FORT_GUN_TYPE)),
			"fort_cannons": int(entry.get("fort_cannons", entry.get("fort", 1))),
			"fort_shot": int(entry.get("fort_shot", 0)),
			"fort_garrison": int(entry.get("fort_garrison", 0)),
			"population": int(entry.get("population", Balance.YARD_PASS_POPULATION)),
			"town_level": int(entry.get("town_level", -1)),
			# Port +0x22: the stock of each product by nation; the town is nation 5.
			"town_stock": (entry.get("stocks", []) as Array).slice(10, 12),
			"map": [entry["x"], entry["y"]],
			"water": entry.get("water", [entry["x"], entry["y"]]),
		}
		ports.append(_make_port(placed, starting_stock))
		index += 1
	lanes.clear()
	# A chart is a new game. The player starts with gold and buys the first ship.
	fleets.clear()
	if ports.is_empty():
		return
	_fill_port_steps()
	set_market_gaps()
	_arm_chart_ships()
	_found_nations()
	roll_wind()


## Anchors are the clicked points. With a chart loaded, each leg is threaded through sea cells.
## Wind is the length-weighted average of the eight-point factors along the legs.
## Returns wind -1 when the chart has no sea mask, so the caller's wind is kept.
func follow_water(anchors: Array) -> Dictionary:
	if sea_mask.is_empty() or anchors.size() < 2:
		return {"points": anchors.duplicate(), "wind": -1.0}
	var course: Array = [anchors[0]]
	for index in range(anchors.size() - 1):
		var leg: Array = _sea_leg(anchors[index], anchors[index + 1])
		if leg.is_empty():
			return {"points": [], "wind": -1.0}
		for point_index in range(1, leg.size()):
			course.append(leg[point_index])
	return {"points": course, "wind": _route_wind(course)}


## A cell a course may cross. FUN_0010f9f0 and the fill FUN_0010f020 take only rows 9..59, so
## the rows above SEA_FIRST_ROW (the Arctic on the historical map) are closed to every course,
## the player's too: no passage north of Europe and Asia.
func _sea_open(cell: Vector2i) -> bool:
	if cell.x < 0 or cell.y < SEA_FIRST_ROW or cell.x >= sea_cols or cell.y >= sea_rows:
		return false
	return sea_mask[cell.y * sea_cols + cell.x] == "1"


func _sea_cell(at: Vector2) -> Vector2i:
	return Vector2i(
		clampi(int(at.x) / sea_cell, 0, sea_cols - 1),
		clampi(int(at.y) / sea_cell, 0, sea_rows - 1)
	)


func _nearest_sea(cell: Vector2i) -> Vector2i:
	if _sea_open(cell):
		return cell
	for radius in range(1, 16):
		for dy in range(-radius, radius + 1):
			for dx in range(-radius, radius + 1):
				if maxi(absi(dx), absi(dy)) != radius:
					continue
				var next := Vector2i(cell.x + dx, cell.y + dy)
				if _sea_open(next):
					return next
	return cell


func _cell_center(cell: Vector2i) -> Vector2:
	return Vector2(cell.x * sea_cell + sea_cell * 0.5, cell.y * sea_cell + sea_cell * 0.5)


func _sea_clear(a: Vector2i, b: Vector2i) -> bool:
	var x := a.x
	var y := a.y
	var dx := absi(b.x - a.x)
	var dy := absi(b.y - a.y)
	var sx := 1 if a.x < b.x else -1
	var sy := 1 if a.y < b.y else -1
	var err := dx - dy
	while true:
		if not _sea_open(Vector2i(x, y)):
			return false
		if x == b.x and y == b.y:
			return true
		var doubled := err * 2
		if doubled > -dy:
			err -= dy
			x += sx
		if doubled < dx:
			err += dx
			y += sy
	return false


## 0x9f6e0: a sailing fleet taken as a route's target is led by one step of its own path.
func fleet_lead(fleet: Dictionary) -> Vector2:
	var at := fleet_position(fleet)
	var lane: Array = fleet.get("lane", [])
	if str(fleet.get("port_id", "")) != "" or lane.size() < 2:
		return at
	var segment := clampi(int(fleet.get("segment", 0)), 0, lane.size() - 2)
	var ahead: Vector2 = at + (Vector2(lane[segment + 1]) - Vector2(lane[segment])).normalized() * float(sea_cell)
	return ahead if _sea_open(_sea_cell(ahead)) else at


func sea_leg(start_at: Vector2, end_at: Vector2) -> Array:
	return _sea_leg(start_at, end_at)


func _sea_leg(start_at: Vector2, end_at: Vector2) -> Array:
	var start := _nearest_sea(_sea_cell(start_at))
	var aim := _nearest_sea(_sea_cell(end_at))
	if not _sea_open(start) or not _sea_open(aim):
		return []
	var cells := _sea_astar(start, aim)
	if cells.is_empty():
		cells = _sea_astar_near(_sea_cell(start_at), aim)
	if cells.is_empty():
		return []
	cells = _cell_by_cell(_pull_sea(cells))
	var points: Array = []
	for index in cells.size():
		var cell: Vector2i = cells[index]
		if index == 0 and _sea_cell(start_at) == cell:
			points.append(start_at)
			if start_at != _cell_center(cell) and cells.size() > 1:
				points.append(_cell_center(cell))
		elif index == cells.size() - 1 and _sea_cell(end_at) == cell:
			points.append(end_at)
		else:
			points.append(_cell_center(cell))
	if points.size() == 1:
		points.append(points[0])
	return points


func _sea_joined(a: Vector2i, b: Vector2i) -> bool:
	if _sea_waters_mask != sea_mask:
		_label_sea_waters()
	var first := a.y * sea_cols + a.x
	var second := b.y * sea_cols + b.x
	return _sea_waters[first] != 0 and _sea_waters[first] == _sea_waters[second]


## Each open cell gets the number of its body of water, by the steps of FUN_0010f020.
func _label_sea_waters() -> void:
	_sea_waters_mask = sea_mask
	_sea_waters = PackedInt32Array()
	_sea_waters.resize(sea_cols * sea_rows)
	var number := 0
	for y in sea_rows:
		for x in sea_cols:
			if _sea_waters[y * sea_cols + x] != 0 or not _sea_open(Vector2i(x, y)):
				continue
			number += 1
			_sea_waters[y * sea_cols + x] = number
			var open: Array = [Vector2i(x, y)]
			while not open.is_empty():
				var cell: Vector2i = open.pop_back()
				for dy in range(-1, 2):
					for dx in range(-1, 2):
						var next := Vector2i(cell.x + dx, cell.y + dy)
						if _sea_open(next) and _sea_waters[next.y * sea_cols + next.x] == 0:
							_sea_waters[next.y * sea_cols + next.x] = number
							open.append(next)


## A fleet between two points of its route can stand beside a pocket of water that joins
## nothing; the nearest cell that does reach the goal is its start.
func _sea_astar_near(cell: Vector2i, aim: Vector2i) -> Array:
	for radius in range(1, 8):
		for dy in range(-radius, radius + 1):
			for dx in range(-radius, radius + 1):
				if maxi(absi(dx), absi(dy)) != radius:
					continue
				var next := Vector2i(cell.x + dx, cell.y + dy)
				if _sea_open(next):
					var cells := _sea_astar(next, aim)
					if not cells.is_empty():
						return cells
	return []


func _sea_astar(start: Vector2i, aim: Vector2i) -> Array:
	if start == aim:
		return [start]
	# A failed search walks all the water, so waters that do not join are told apart first.
	if not _sea_joined(start, aim):
		return []
	var count := sea_cols * sea_rows
	var gscore := PackedInt32Array()
	gscore.resize(count)
	gscore.fill(-1)
	var came := PackedInt32Array()
	came.resize(count)
	came.fill(-1)
	var start_index := start.y * sea_cols + start.x
	var goal_index := aim.y * sea_cols + aim.x
	gscore[start_index] = 0
	var heap: Array = [Vector3i(_sea_heuristic(start, aim), 0, start_index)]
	var steps := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]
	var costs := [10, 10, 10, 10, 14, 14, 14, 14]
	while not heap.is_empty():
		var item := _heap_pop(heap)
		var current := item.z
		if item.y != gscore[current]:
			continue
		if current == goal_index:
			var path: Array = []
			var walk := current
			while walk != -1:
				path.append(Vector2i(walk % sea_cols, walk / sea_cols))
				if walk == start_index:
					break
				walk = came[walk]
			path.reverse()
			return path
		var cx := current % sea_cols
		var cy := current / sea_cols
		for step_index in steps.size():
			var step: Vector2i = steps[step_index]
			var next := Vector2i(cx + step.x, cy + step.y)
			if not _sea_open(next):
				continue
			# FUN_0010f020 tests only the cell stepped to, so a diagonal may pass between two land
			# corners. The way into the Baltic is such a step.
			var next_index := next.y * sea_cols + next.x
			var grown: int = int(gscore[current]) + int(costs[step_index])
			if gscore[next_index] != -1 and grown >= gscore[next_index]:
				continue
			gscore[next_index] = grown
			came[next_index] = current
			_heap_push(heap, Vector3i(grown + _sea_heuristic(next, aim), grown, next_index))
	return []


func _sea_heuristic(cell: Vector2i, aim: Vector2i) -> int:
	return (absi(aim.x - cell.x) + absi(aim.y - cell.y)) * 10


func _pull_sea(cells: Array) -> Array:
	if cells.size() < 3:
		return cells
	var pulled: Array = [cells[0]]
	var index := 0
	while index < cells.size() - 1:
		var farthest := cells.size() - 1
		while farthest > index + 1 and not _sea_clear(cells[index], cells[farthest]):
			farthest -= 1
		pulled.append(cells[farthest])
		index = farthest
	return pulled


## The original's route is a direction for each cell (+0x190), so a straight pull is walked out
## again a cell at a time.
func _cell_by_cell(cells: Array) -> Array:
	if cells.size() < 2:
		return cells
	var out: Array = [cells[0]]
	for index in range(1, cells.size()):
		var from: Vector2i = cells[index - 1]
		var to: Vector2i = cells[index]
		var count := maxi(absi(to.x - from.x), absi(to.y - from.y))
		for part in range(1, count + 1):
			out.append(Vector2i(Vector2(from).lerp(Vector2(to), float(part) / count).round()))
	return out


func _route_wind(points: Array) -> float:
	var length := 0.0
	var weighted := 0.0
	for index in range(points.size() - 1):
		var start: Vector2 = points[index]
		var finish: Vector2 = points[index + 1]
		var span := start.distance_to(finish)
		if span <= 0.0:
			continue
		length += span
		weighted += span * _wind_factor((start + finish) * 0.5, finish - start)
	if length <= 0.0:
		return 1.0
	return weighted / length


## FUN_0010c330 takes the wind where the ship is (FUN_000d7540), so each leg is judged
## by the local wind at its middle.
func _wind_factor(at: Vector2, heading: Vector2) -> float:
	if heading.length_squared() < 0.001:
		return 1.0
	return Balance.wind_angle(local_wind(at).x, _compass(heading))


func _compass(direction: Vector2) -> int:
	return posmod(int(round(atan2(direction.y, direction.x) / (PI / 4.0))), 8)


func _heap_push(heap: Array, item: Vector3i) -> void:
	heap.append(item)
	var index := heap.size() - 1
	while index > 0:
		var parent := (index - 1) >> 1
		var above: Vector3i = heap[parent]
		if above.x <= (heap[index] as Vector3i).x:
			break
		heap[parent] = heap[index]
		heap[index] = above
		index = parent


func _heap_pop(heap: Array) -> Vector3i:
	var top: Vector3i = heap[0]
	var last: Vector3i = heap[heap.size() - 1]
	heap.remove_at(heap.size() - 1)
	if heap.is_empty():
		return top
	heap[0] = last
	var index := 0
	while true:
		var left := index * 2 + 1
		var right := left + 1
		var smallest := index
		if left < heap.size() and (heap[left] as Vector3i).x < (heap[smallest] as Vector3i).x:
			smallest = left
		if right < heap.size() and (heap[right] as Vector3i).x < (heap[smallest] as Vector3i).x:
			smallest = right
		if smallest == index:
			break
		var swap: Vector3i = heap[smallest]
		heap[smallest] = heap[index]
		heap[index] = swap
		index = smallest
	return top


func lane_between(from_id: String, to_id: String) -> Dictionary:
	for lane in lanes:
		if str(lane["from"]) == from_id and str(lane["to"]) == to_id:
			return lane
	var origin := port_by_id(from_id)
	var destination := port_by_id(to_id)
	if origin.is_empty() or destination.is_empty():
		return {}
	return {
		"from": from_id,
		"to": to_id,
		"wind": 1.0,
		"points": [origin["water"], destination["water"]],
	}


## FUN_000d1c90, the price of a production site, charged by FUN_00082140: the site value
## 0x193228 by the month word (0..400), held to 35000, times n² × 0.004347826 + 0.5, with n
## 24 less the free plots and at least 0, rounded and held to 70000.
func site_price(port: Dictionary, good_id: String) -> int:
	var free := 0
	for good in port.get("plots", []):
		if str(good) == "":
			free += 1
	var n := maxi(0, 24 - free)
	var site := clampi(Balance.month_scale(int(goods.get(good_id, {}).get("base_build_cost", 0)), price_word, 400), 0, 35000)
	# FUN_000d1c90 drops the fraction: the real London asks 29.034 for 18000 at factor 1.613.
	return clampi(int((float(n * n) * 0.004347826 + 0.5) * site), 0, 70000)


## 0x1137e4 and 0x11386d: a build button stays dull with too little gold (mess17) or with no free
## lot left in the town (mess18). The remake builds on a ruin, so a ruin counts as free here.
func build_refusal(port_id: String, good_id: String) -> String:
	if build_cost(port_id, good_id) > gold:
		return "mess17"
	var port := port_by_id(port_id)
	return "" if "" in (port.get("plots", []) as Array) else "mess18"


func build_cost(port_id: String, good_id: String) -> int:
	var port := port_by_id(port_id)
	var good: Dictionary = goods.get(good_id, {})
	if port.is_empty() or good.is_empty():
		return 0
	return site_price(port, good_id)


## FUN_000d14e0: a seller's stock of a good in a port, the words at port +0x22. The town's
## is the port's "warehouse", the others' are under "stocks" by owner.
func stock(port: Dictionary, owner: String, good_id: String) -> int:
	if owner == "neutral" or owner == "":
		return int(port.get("warehouse", {}).get(good_id, 0))
	return int((port.get("stocks", {}) as Dictionary).get(owner, {}).get(good_id, 0))


## FUN_000d1500: held to 0..999.
func set_stock(port: Dictionary, owner: String, good_id: String, amount: int) -> void:
	var held := clampi(amount, 0, Balance.STOCK_MAX)
	if owner == "neutral" or owner == "":
		port["warehouse"][good_id] = held
		return
	if not port.has("stocks"):
		port["stocks"] = {}
	if not port["stocks"].has(owner):
		port["stocks"][owner] = {}
	port["stocks"][owner][good_id] = held


## 1.3 0x1176b0 (1.0 FUN_00076ed0), the kontor opening: the visit's price table (0x396828) and
## ledger (0x396858) are cleared, and each of the six sellers' price for the port's two products
## is fixed (0x120700) for as long as the visit lasts, whatever the stock does meanwhile. The
## remake keys a visit by port and fleet, as the kontor's view starts a new one for either.
func open_kontor(port_id: String, fleet_id: String) -> void:
	var port := port_by_id(port_id)
	var prices := {}
	var sellers: Array = ["player", "neutral"]
	sellers.append_array(nations.keys())
	for good_id in port.get("produces", []):
		for seller in sellers:
			prices["%s|%s" % [seller, good_id]] = unit_buy_price(port, str(good_id), "player", str(seller))
	kontor_visit = {"port": port_id, "fleet": fleet_id, "prices": prices, "bought": {}, "sold": {}}


## The visit at this port with this fleet, or {} when the open one is another's.
func visit_here(port_id: String, fleet_id: String) -> Dictionary:
	if str(kontor_visit.get("port", "")) == port_id and str(kontor_visit.get("fleet", "")) == fleet_id:
		return kontor_visit
	return {}


## The visit at this port with this fleet, opened now when the open one is another's: a trade is
## only made in an open kontor.
func visit_for(port_id: String, fleet_id: String) -> Dictionary:
	if visit_here(port_id, fleet_id).is_empty():
		open_kontor(port_id, fleet_id)
	return kontor_visit


## The original's kontor is a screen the clock does not run under (1.3 0x1176b0); the remake's
## follows the clock. So a visit ends with the month, and when its fleet no longer lies in that
## berth: its prices and what it may take back are not kept for a later call.
func end_stale_visit(month_over := false) -> void:
	if kontor_visit.is_empty():
		return
	var fleet_id := str(kontor_visit.get("fleet", ""))
	if month_over or (fleet_id != "" and str(fleet_by_id(fleet_id).get("port_id", "")) != str(kontor_visit.get("port", ""))):
		kontor_visit = {}


## The visit's price of a good from a seller (0x396828), or the market's own when no visit is open
## here, which is what opening one would fix.
func visit_price(port_id: String, fleet_id: String, good_id: String, seller: String) -> int:
	var prices: Dictionary = visit_here(port_id, fleet_id).get("prices", {})
	var key := "%s|%s" % [seller, good_id]
	if prices.has(key):
		return int(prices[key])
	return unit_buy_price(port_by_id(port_id), good_id, "player", seller)


## The visit's ledger keeps per key [count, total value]. Trades at different prices are undone at
## their average: up for a buy-back, down for a return, so an undo never pays more than the trades took.
static func ledger_add(book: Dictionary, key: String, amount: int, value: int) -> void:
	var held: Array = book.get(key, [0, 0])
	book[key] = [int(held[0]) + amount, int(held[1]) + value]


static func ledger_take(book: Dictionary, key: String, amount: int, round_up: bool) -> void:
	var held: Array = book.get(key, [0, 0])
	var count := int(held[0])
	var unit := ledger_unit(count, int(held[1]), round_up)
	var left := maxi(0, count - amount)
	if left == 0:
		book.erase(key)
		return
	book[key] = [left, maxi(0, int(held[1]) - unit * mini(amount, count))]


static func ledger_unit(count: int, value: int, round_up: bool) -> int:
	if count <= 0:
		return 0
	return (value + count - 1) / count if round_up else value / count


## Where a fleet's transfer happens: its port, or its point at sea (the prize, or two fleets
## alongside). The clipboard holds to one place.
func place_of(fleet: Dictionary) -> String:
	var port_id := str(fleet.get("port_id", ""))
	if port_id != "":
		return port_id
	var point := point_of(fleet)
	return "%d,%d" % [point.x, point.y]


## The transfer screen closes: what is left on the clipboard is lost (handbook 4.3), chests too, and a
## ware order's object as well. 1.3's transfer touches the order only through events 5 and 6
## (0xabc84.., 0xae371..), and the kontor's waiting object (0x396888) is set only at status 7
## (0x1176b0 → 0xefa80), so nothing puts it back: the order stays carried with no ship bearing it,
## and the chart's next pass fails it (Missions.check_object, issue #64). Returns the loads lost.
func drop_clipboard() -> int:
	var lost := 0
	for item in clipboard.keys():
		if item != "mission":
			lost += int(clipboard[item])
	clipboard_object = {}
	clipboard.clear()
	clipboard_place = ""
	return lost


## FUN_001094d0: a good's stock over the town and nations 0..3, so not the pirates'.
func all_stock(port: Dictionary, good_id: String) -> int:
	var total := stock(port, "neutral", good_id)
	for owner in (port.get("stocks", {}) as Dictionary).keys():
		if owner != Planner.PIRATES:
			total += stock(port, str(owner), good_id)
	return total


## FUN_00114900 and the kontor: a nation that sells is paid; the town's money is not kept.
func pay_seller(seller: String, amount: int) -> void:
	if seller == "player":
		kontor_due += amount
	else:
		_owe_parked(seller, "kontor_waiting", amount)


## Money for a human who is not at the chair now: kept in their nation entry and taken into
## their own books when they sit down (Seats.sit), as the support is.
func _owe_parked(owner: String, key: String, amount: int) -> void:
	if amount != 0 and Seats.parked(self, owner):
		nations[owner][key] = int(nations[owner].get(key, 0)) + amount


## FUN_00115a30 / FUN_00114410: what the port asks for a good, bought by trader from
## seller's stock there. Only its two products sell at the market price; anything else
## costs four times the goods price. Buying one's own goods costs 0; the pirates sell
## nothing. The remake's port has one stock, the town's (seller "neutral").
func unit_buy_price(port: Dictionary, good_id: String, trader: String = "player", seller: String = "neutral") -> int:
	if good_id not in goods or port.is_empty():
		return 0
	if seller == trader:
		return 0
	if seller == "pirates":
		return 0x7fffffff
	var price := Balance.goods_price(int(goods[good_id]["base_price"]), price_word)
	var slot := (port.get("produces", []) as Array).slice(0, 2).find(good_id)
	if slot < 0:
		return clampi(price * 4, 0, Balance.MARKET_PRICE_MAX)
	var gap := int((port.get("demand_gap", [0, 0]) as Array)[slot])
	var held := clampi(stock(port, seller, good_id), 0, Balance.MARKET_STOCK_MAX)
	var asked := Balance.market_scaled(Balance.market_ask(price, gap, int(port.get("market_byte", 0)), held), price)
	asked += duty(port, good_id, trader, seller)
	asked += _trade_edge(trader, asked)
	return clampi(asked, 0, Balance.MARKET_PRICE_MAX)


## FUN_00115ac0 / FUN_001145a0: what the port pays a trader for a good. Nothing for its own
## products; its two wants pay by how far their nearest producer is (+0x20, +0x21), every
## other good by the distance FUN_00115820 finds. The duty in a foreign nation's port is
## taken off.
func unit_sell_price(port: Dictionary, good_id: String, trader: String = "player") -> int:
	if good_id not in goods or port.is_empty():
		return 0
	if good_id in (port.get("produces", []) as Array).slice(0, 2):
		return 0
	var price := Balance.goods_price(int(goods[good_id]["base_price"]), price_word)
	if price <= 0:
		return 0
	var slot := (port.get("demands", []) as Array).slice(0, 2).find(good_id)
	var offered := 0
	if slot >= 0:
		offered = Balance.market_bid_wanted(price, int((port.get("supply_gap", [0, 0]) as Array)[slot]), int(port.get("market_byte", 0)))
	else:
		offered = Balance.market_bid_other(price, producer_gap(port, good_id), int(port.get("market_byte", 0)))
	offered = Balance.market_scaled(offered, price)
	offered -= duty(port, good_id, trader, "neutral")
	offered -= _trade_edge(trader, offered)
	return clampi(offered, 0, Balance.MARKET_PRICE_MAX)


## 0x114550, 0x11474b: a computer trader's price moves by 0x1933d0[goal][level] x price / 64,
## added when buying, taken off when selling, so the higher levels trade at an advantage.
func _trade_edge(trader: String, price: int) -> int:
	if trader == "player":
		return 0
	return (price >> 6) * int(Balance.TRADE_EDGE[clampi(goal, 0, 2)][clampi(difficulty, 0, 4)])


## FUN_000d8840: no duty in the trader's own port, a neutral port, or the seller's own
## port; otherwise the good's value (0x1931a8 by the month word) × 50 / 1000 (0x193368 by
## difficulty, all 50).
func duty(port: Dictionary, good_id: String, trader: String, other: String) -> int:
	var owner := str(port.get("owner", ""))
	if owner == trader or owner == "neutral" or owner == other:
		return 0
	var value := Balance.goods_price(int(goods[good_id]["base_price"]), price_word)
	return value * Balance.DUTY_PER_MILLE / 1000


## FUN_00115820: from this port to the nearest other port producing the good, the sea
## distance / 6, or twice the straight map distance when no sea route joins them, at most 60.
func producer_gap(port: Dictionary, good_id: String) -> int:
	var best := Balance.MARKET_GAP_MAX
	for other in ports:
		if other == port or good_id not in (other.get("produces", []) as Array).slice(0, 2):
			continue
		var steps := sea_distance(str(port["id"]), str(other["id"]))
		var gap := steps / 6
		if steps <= 0 or steps >= 600:
			gap = _map_gap(port, other)
		best = mini(best, gap)
	return clampi(best, 0, Balance.MARKET_GAP_MAX)


## FUN_0010e640 on the map cells (+0x15e, +0x15f), doubled.
func _map_gap(a: Dictionary, b: Dictionary) -> int:
	var ca := _sea_cell(Vector2(a.get("map", Vector2.ZERO)))
	var cb := _sea_cell(Vector2(b.get("map", Vector2.ZERO)))
	return roundi(Vector2(ca).distance_to(Vector2(cb))) * 2


## FUN_00149e00 for every port: +0x1e/+0x1f, twice the distance (FUN_00149c60) from each
## product to the nearest port that wants it, and +0x20/+0x21, twice the distance
## (FUN_00149b40) from each want to the nearest port that makes it, each held to 0..99.
## Only sea routes under 600 count, at sea distance / 6, at most 60.
func set_market_gaps() -> void:
	for port in ports:
		var demand_gap := [0, 0]
		var supply_gap := [0, 0]
		var made: Array = (port.get("produces", []) as Array).slice(0, 2)
		var wanted: Array = (port.get("demands", []) as Array).slice(0, 2)
		for slot in 2:
			if slot < made.size():
				demand_gap[slot] = mini(_nearest_gap(port, str(made[slot]), "demands") * 2, 99)
			if slot < wanted.size():
				supply_gap[slot] = mini(_nearest_gap(port, str(wanted[slot]), "produces") * 2, 99)
		port["demand_gap"] = demand_gap
		port["supply_gap"] = supply_gap


func _nearest_gap(port: Dictionary, good_id: String, side: String) -> int:
	var best := Balance.MARKET_GAP_MAX
	for other in ports:
		if good_id not in (other.get(side, []) as Array).slice(0, 2):
			continue
		var steps := sea_distance(str(port["id"]), str(other["id"]))
		if steps <= 0 or steps >= 600:
			continue
		var gap := steps / 6
		if gap > 0:
			best = mini(best, gap)
	return clampi(best, 0, Balance.MARKET_GAP_MAX)


## Without a port, the hull's value (FUN_000d5140). In a port, the yard's price for it,
## FUN_00126ae0: the value raised by the town level and port byte +0x14.
func hull_price(hull: String, port_id: String = "") -> int:
	var spec: Dictionary = ships.get(hull, {})
	if spec.is_empty():
		return 0
	var value := Balance.ship_price(int(spec["price"]), price_word)
	var port := port_by_id(port_id) if port_id != "" else {}
	if port.is_empty():
		return value
	return Balance.yard_hull_price(value, int(port.get("town_level", 0)), int(port.get("price_byte", 0)), tech)


## The kontor's marked ship (+0x88) as a fleet of one, or the fleet with none marked.
func ship_view(fleet: Dictionary, index: int) -> Dictionary:
	var ships_of: Array = fleet.get("ships", [])
	if index < 0 or index >= ships_of.size():
		return fleet
	var view := fleet.duplicate()
	view["ships"] = [ships_of[index]]
	return view


func cargo_capacity(fleet: Dictionary) -> int:
	var total := 0
	for ship in fleet["ships"]:
		total += ship_goods_loads(ship)
	return total


func cargo_used(fleet: Dictionary) -> int:
	var total := 0
	for ship in fleet["ships"]:
		for amount in (ship.get("cargo", {}) as Dictionary).values():
			total += int(amount)
	return total


func free_cargo(fleet: Dictionary) -> int:
	return maxi(0, cargo_capacity(fleet) - cargo_used(fleet))


## 1.3's two goods cells on a ship ({count, kind} at +0x1b and +0x1d), as 0x11b250 picks one: the
## cell that holds this good, else a free cell (0x11b2b0). A ship that holds an object (+0xa set)
## has a free cell only while both are empty, so the object takes one of the two. Read 2026-12-20
## (#53): notes/ghidra/rules.md, "Missions", the object cell bullet.
static func goods_cells_used(ship: Dictionary) -> int:
	var used := 0 if Missions.object_kind(ship) == "" else 1
	for amount in (ship.get("cargo", {}) as Dictionary).values():
		if int(amount) > 0:
			used += 1
	return used


static func takes_good(ship: Dictionary, good_id: String) -> bool:
	if int((ship.get("cargo", {}) as Dictionary).get(good_id, 0)) > 0:
		return true
	return goods_cells_used(ship) < 2


## The ship's can-put 0x11b5d0: its free loads (0x14d70) when it has a cell for the good, else 0;
## a cell holds at most 99 loads (0x14990 refuses more).
func ship_good_room(ship: Dictionary, good_id: String) -> int:
	if not takes_good(ship, good_id):
		return 0
	var cargo: Dictionary = ship.get("cargo", {})
	var used := 0
	for amount in cargo.values():
		used += int(amount)
	return maxi(0, mini(ship_goods_loads(ship) - used, CELL_LOADS - int(cargo.get(good_id, 0))))


## The fleet's can-put for a good (0x11bd40): each ship's room for it, summed.
func goods_room(fleet: Dictionary, good_id: String) -> int:
	var total := 0
	for ship: Dictionary in fleet.get("ships", []):
		total += ship_good_room(ship, good_id)
	return total


## FUN_000d5db0: how much of the fleet's holds all it carries takes up, in percent.
func load_percent(fleet: Dictionary) -> int:
	var hold := 0
	for ship: Dictionary in fleet.get("ships", []):
		hold += ship_hold_tons(ship)
	if hold <= 0:
		return 0
	return clampi((hold - free_tons(fleet)) * 100 / hold, 0, 100)


func ship_fill(ship: Dictionary) -> int:
	return load_percent({"ships": [ship]})


## A fleet of bought hulls, with no man aboard any of them.
func unmanned(fleet: Dictionary) -> bool:
	for ship: Dictionary in fleet.get("ships", []):
		if int(ship.get("crew", 0)) > 0:
			return false
	return true


## FUN_0010c4f0: the slowest ship's own pace, without the wind. A ship that cannot sail makes it 0.
## 1.3's 0x9a450 takes the ships in use (+0x23); the remake's fleets hold no other.
func calm_pace(fleet: Dictionary) -> float:
	var slowest := INF
	for ship: Dictionary in fleet.get("ships", []):
		slowest = minf(slowest, ship_pace(ship))
	return 0.0 if slowest == INF else slowest


## 1.3 0x9a300 / 10 (0x9a2e0): a ship's own pace in knots, without the wind.
func ship_pace(ship: Dictionary) -> float:
	var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
	# Seen on the real game: the load in the pace is all a ship carries, as the Last gauge shows.
	var fill := ship_fill(ship)
	return Balance.passage_speed(int(spec.get("speed", 0)), int(ship.get("crew", 0)), int(spec.get("crew_min", 1)), int(spec.get("crew_max", 1)), int(ship.get("leaks", 0)), int(spec.get("leak_max", 1)), int(ship.get("damage", 0)), fill, int(ship.get("sail", 0)), int(ship.get("morale", 0)))


## FUN_0012d580: how fast a ship mends. Only one with work to do counts: damage under 100, or
## a leak that has not sunk it. In a berth 24 with a yard and 16 without, at sea by its spare hands.
func repair_rate(ship: Dictionary, berth: Dictionary) -> int:
	var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
	var damage := int(ship.get("damage", 0))
	var leaks := int(ship.get("leaks", 0))
	if (damage > 99 or damage == 0) and (leaks == 0 or leaks >= int(spec.get("leak_max", 1))):
		return 0
	if not berth.is_empty():
		return 24 if bool(berth.get("has_shipyard", false)) else 16
	var crew := int(ship.get("crew", 0))
	if crew - Balance.crew_floor(str(ship.get("type", ""))) <= 0:
		return 0
	var most := Balance.crew_limit(str(ship.get("type", "")), int(ship.get("sail", 0)))
	return clampi(8 - (most / crew >> 2), 1, 8)


## FUN_000d5fb0: each ship's hold less all it carries, held to 0..the hold, in tons.
func free_tons(fleet: Dictionary) -> int:
	var total := 0
	for ship: Dictionary in fleet.get("ships", []):
		var carried := 0
		for amount in (ship.get("cargo", {}) as Dictionary).values():
			carried += int(amount)
		var used := Balance.fitting_tons(int(ship.get("crew", 0)), int(ship.get("provisions", 0)), int(ship.get("guns", 0)), int(ship.get("gun_type", 1)), int(ship.get("shot", 0)), carried)
		total += clampi(ship_hold_tons(ship) - used, 0, ship_hold_tons(ship))
	return total


func cargo_amount(fleet: Dictionary, good_id: String) -> int:
	var total := 0
	for ship in fleet["ships"]:
		total += int((ship.get("cargo", {}) as Dictionary).get(good_id, 0))
	return total


## The fleet's goods put (0x11bdf0): ship by ship (0x11b7f0), each to its room for the good.
func add_cargo(fleet: Dictionary, good_id: String, amount: int) -> void:
	var left := amount
	for ship in fleet["ships"]:
		if left <= 0:
			break
		var taken := mini(ship_good_room(ship, good_id), left)
		if taken <= 0:
			continue
		ship["cargo"][good_id] = int(ship["cargo"].get(good_id, 0)) + taken
		left -= taken


func remove_cargo(fleet: Dictionary, good_id: String, amount: int) -> void:
	var left := amount
	for ship in fleet["ships"]:
		if left <= 0:
			break
		var held := int((ship["cargo"] as Dictionary).get(good_id, 0))
		var taken := mini(held, left)
		if taken <= 0:
			continue
		var remain := held - taken
		if remain == 0:
			(ship["cargo"] as Dictionary).erase(good_id)
		else:
			ship["cargo"][good_id] = remain
		left -= taken


## FUN_0010c330 on each step: the heading the fleet sails now (FUN_000d0b70) against the local
## wind where it is (FUN_000d7540). A fleet in port or with no course has heading 8, which the
## wind's difference treats as 0, so the full factor. Until 2026-11-07 the remake held one factor
## for the whole voyage, 1.0 for every computer fleet, so they sailed about 40 % too fast.
func fleet_speed(fleet: Dictionary) -> float:
	var wind := 1.0
	if str(fleet.get("port_id", "")) == "" and (fleet.get("lane", []) as Array).size() >= 2:
		wind = _wind_factor(fleet_position(fleet), fleet_heading(fleet))
	return speed_with_wind(fleet, wind)


## FUN_000d5320: a fleet has ten slots. A ship joining takes slot 2, or if that is held the first
## free one after a random slot, and keeps it, so a lost ship leaves a gap. The slot is only the
## ship's place in the pictures, so it is settled when first shown and uses no roll of the game's:
## the random(10) is a hash of the fleet, the ship's name and its place in the list, the same on
## every machine that shows it.
## Every move into a fleet goes through it in the original (the yard, merges and splits, the war
## moves, a mutiny: FUN_00126d80, FUN_00116c30, FUN_00116f60, FUN_00117190, FUN_0012dd20,
## FUN_00094fb0), so a ship that changes fleet picks its place again ("slot_of" is whose it is).
static func ship_slots(fleet: Dictionary) -> Array[int]:
	var ship_list: Array = fleet.get("ships", [])
	var slots: Array[int] = []
	var taken: Array[int] = []
	var fleet_id := str(fleet.get("id", ""))
	for ship in ship_list:
		var slot := int(ship.get("slot", -1))
		if str(ship.get("slot_of", fleet_id)) != fleet_id:
			slot = -1
		if slot < 0 or slot > 9 or taken.has(slot):
			slot = -1
		else:
			taken.append(slot)
		slots.append(slot)
	for index in slots.size():
		if slots[index] >= 0 or taken.size() >= 10:
			continue
		var slot := 2
		if taken.has(slot):
			slot = absi(hash("%s:%s:%d" % [fleet_id, str(ship_list[index].get("name", "")), index])) % 10
			for step in 10:
				slot = (slot + 1) % 10
				if not taken.has(slot):
					break
		taken.append(slot)
		slots[index] = slot
		ship_list[index]["slot"] = slot
		ship_list[index]["slot_of"] = fleet_id
	return slots


func ship_can_sail(ship: Dictionary) -> bool:
	if not outfitting or not ship.has("crew"):
		return true
	var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
	return int(ship.get("crew", 0)) >= int(spec.get("crew_min", 1))


## FUN_000d45d0: enough hands for the ship and its guns, at least twice the least crew. The hold
## shows the crew in red below it.
func ship_well_manned(ship: Dictionary) -> bool:
	if not outfitting or not ship.has("crew"):
		return true
	var least := int(ships.get(str(ship.get("type", "")), {}).get("crew_min", 0))
	var need := int(ship.get("guns", 0)) * Balance.gun_crew(int(ship.get("gun_type", 1))) + least
	return int(ship.get("crew", 0)) >= maxi(need, least * 2)


func _ship_pace(ship: Dictionary, spec: Dictionary, wind: float, fleet_used: int, fleet_capacity: int, strength: int = -1) -> float:
	if not ship.has("crew"):
		return Balance.ship_speed(float(spec.get("speed", spec.get("hull", 0.0))), wind, fleet_used, fleet_capacity)
	var fill := ship_fill(ship)
	var pace := Balance.passage_speed(
		int(spec.get("speed", 0)),
		int(ship.get("crew", 0)),
		int(spec.get("crew_min", 1)),
		int(spec.get("crew_max", 1)),
		int(ship.get("leaks", 0)),
		int(spec.get("leak_max", 1)),
		int(ship.get("damage", 0)),
		fill,
		int(ship.get("sail", 0)),
		int(ship.get("morale", 0))
	)
	# FUN_0010c330 ends in fistp under chop mode (FUN_00126a3a): tenths of a knot, cut, not rounded.
	return floorf(pace * wind * Balance.wind_curve(_hull_index(str(ship.get("type", ""))), wind_strength if strength < 0 else strength) * 10.0 + 0.0001) / 10.0


## The ship page's wind: FUN_0010c330 takes it where the fleet is.
func speed_page_wind(fleet: Dictionary) -> int:
	return local_wind_strength(fleet_position(fleet))


## FUN_0010c330 for each angle and strength, in tenths of a knot, as the ship page draws them.
func speed_curves(_fleet: Dictionary, ship: Dictionary) -> Array:
	var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
	var curves: Array = []
	for angle: float in Balance.WIND_ANGLE:
		var curve: Array = []
		for strength in 17:
			curve.append(roundi(_ship_pace(ship, spec, angle, 0, 0, strength) * 10.0))
		curves.append(curve)
	return curves


## FUN_000d0b70 gives a fleet with no course heading 8, which sits on the rose as 0.
func speed_page_now(fleet: Dictionary, ship: Dictionary) -> int:
	var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
	var heading := fleet_heading(fleet)
	var course := _compass(heading) if heading.length_squared() >= 0.001 else 0
	var at := local_wind(fleet_position(fleet))
	return roundi(_ship_pace(ship, spec, Balance.wind_angle(at.x, course), 0, 0, at.y) * 10.0)


func speed_with_wind(fleet: Dictionary, wind: float) -> float:
	var slowest := INF
	var used := cargo_used(fleet)
	var capacity := cargo_capacity(fleet)
	# The wind curve takes the local strength where the fleet is (FUN_0010c330).
	var strength := local_wind_strength(fleet_position(fleet)) if fleet.has("ships") and (fleet.has("port_id") or fleet.has("lane")) else wind_strength
	for ship in fleet["ships"]:
		if not ship_can_sail(ship):
			continue
		var spec: Dictionary = ships.get(str(ship["type"]), {})
		var pace := _ship_pace(ship, spec, wind, used, capacity, strength)
		slowest = minf(slowest, pace)
	if slowest == INF:
		return 0.0
	return slowest


func voyage_days(fleet_id: String, dest_id: String) -> int:
	var fleet := fleet_by_id(fleet_id)
	if fleet.is_empty():
		return 0
	var origin := str(fleet.get("port_id", ""))
	if origin == "" or origin == dest_id:
		return 0
	var lane := lane_between(origin, dest_id)
	if lane.is_empty():
		return 0
	return lane_days(fleet, lane.get("points", []))


func order_days(fleet_id: String) -> int:
	var fleet := fleet_by_id(fleet_id)
	if fleet.is_empty():
		return 0
	var order: Dictionary = fleet.get("order", {})
	var points: Array = order.get("points", [])
	if points.size() < 2:
		return 0
	return lane_days(fleet, points)


## Longest course that will be sailed when the turn begins.
func planned_span() -> int:
	var longest := 0
	for fleet in fleets:
		var ordered := order_days(str(fleet["id"]))
		if ordered > 0:
			longest = maxi(longest, ordered)
		else:
			longest = maxi(longest, days_remaining(str(fleet["id"])))
	return longest


## A route takes effect as soon as the clock runs (the original's fleet takes it at once).
func apply_orders() -> void:
	for fleet in fleets:
		var order: Dictionary = fleet.get("order", {})
		var course: Array = order.get("points", [])
		if course.size() < 2:
			continue
		var was_in_port := str(fleet.get("port_id", "")) != ""
		# 0x8fc98 takes the speed off the move counter, so at speed 0 (under the least crew,
		# FUN_0010c060) it never runs out: the route waits and the fleet stays in its berth until
		# it can sail (seen on the real game 2026-11-06 with an empty hull).
		if was_in_port and fleet_speed(fleet) <= 0.0:
			continue
		fleet["dest_id"] = str(order.get("dest_id", ""))
		FleetAI.mark_leaving(fleet)
		# 1.3 0xf4e50..0xf4e6d: a course set by hand clears the old one and the port the fleet was
		# bound to (+0x254), a trade fleet's sell port too.
		fleet.erase("sell_id")
		fleet.erase("mark_id")
		fleet["lane"] = course.duplicate()
		fleet["wind"] = float(order.get("wind", 1.0))
		fleet["segment"] = 0
		fleet["segment_progress"] = 0.0
		fleet["port_id"] = ""
		fleet["anchor"] = course[course.size() - 1]
		fleet["order"] = {}
		# [Hafenverlassen] is posted always; the dispatcher holds it back by HafenVerlassen or the
		# fleet's order when it comes to be shown (note_dropped, 0xc1d0f).
		if was_in_port:
			fleet_news(fleet, ["news", "Hafenverlassen"], "escrd03", "")


func days_remaining(fleet_id: String) -> int:
	var fleet := fleet_by_id(fleet_id)
	if fleet.is_empty() or str(fleet.get("port_id", "")) != "":
		return 0
	return lane_days(fleet, fleet.get("lane", []), int(fleet.get("segment", 0)), int(fleet.get("segment_progress", 0)))


## The days a lane takes from one of its legs, each leg at its own speed: the fleet sails every
## step at its heading against the local wind (FUN_0010c330), so the legs' times add up, not their
## speeds. 0 when a leg cannot be sailed.
func lane_days(fleet: Dictionary, points: Array, segment := 0, progress := 0) -> int:
	var steps := 0.0
	var any := false
	for index in range(segment, points.size() - 1):
		var start: Vector2 = points[index]
		var finish: Vector2 = points[index + 1]
		var moves := _segment_moves(start, finish) - (progress if index == segment else 0)
		if moves <= 0:
			continue
		var speed := speed_with_wind(fleet, _wind_factor((start + finish) * 0.5, finish - start))
		if speed <= 0.0:
			return 0
		steps += moves * (Balance.MOVE_COST / Balance.range_fact) / (speed * 10.0)
		any = true
	if not any:
		return 1 if points.size() >= 2 else 0
	return ceili(steps * 30.0 / Balance.SAILING_STEPS)


func route_length(points: Array, segment: int, progress: float) -> float:
	if points.size() < 2:
		return 0.0
	var index := clampi(segment, 0, points.size() - 2)
	var start: Vector2 = points[index]
	var finish: Vector2 = points[index + 1]
	var total := maxf(start.distance_to(finish) - progress, 0.0)
	for i in range(index + 1, points.size() - 1):
		var here: Vector2 = points[i]
		var there: Vector2 = points[i + 1]
		total += here.distance_to(there)
	return total


func fleet_position(fleet: Dictionary) -> Vector2:
	if str(fleet.get("port_id", "")) != "":
		var port := port_by_id(str(fleet["port_id"]))
		if port.is_empty():
			return Vector2.ZERO
		return port["water"]
	var points: Array = fleet.get("lane", [])
	if points.size() < 2:
		var anchor = fleet.get("anchor", null)
		if anchor is Vector2:
			return anchor
		return Vector2.ZERO
	var segment := clampi(int(fleet.get("segment", 0)), 0, points.size() - 2)
	var start: Vector2 = points[segment]
	var finish: Vector2 = points[segment + 1]
	if int(fleet.get("segment", 0)) >= points.size() - 1:
		return finish
	var need := _segment_moves(start, finish)
	if need <= 0:
		return finish
	var done := clampi(int(fleet.get("segment_progress", 0)), 0, need)
	var back := _way_back(start, finish)
	if not back.is_empty():
		var cell := _sea_cell(start)
		var sub := int(back[1]) - done
		return Vector2(cell.x * 8 + Balance.STEP_X[back[0]][sub], cell.y * 8 + Balance.STEP_Y[back[0]][sub])
	if sea_cell == 8 and _one_cell(start, finish):
		return _move_point(start, finish, done)
	return start.lerp(finish, float(done) / need)


func fleet_heading(fleet: Dictionary) -> Vector2:
	if str(fleet.get("port_id", "")) != "":
		var port := port_by_id(str(fleet["port_id"]))
		if port.is_empty():
			return Vector2.RIGHT
		var away: Vector2 = port["water"] - port["map"]
		if away.length_squared() < 1.0:
			return Vector2.DOWN
		return away.normalized()
	var points: Array = fleet.get("lane", [])
	if points.size() < 2:
		return Vector2.RIGHT
	var segment := clampi(int(fleet.get("segment", 0)), 0, points.size() - 2)
	var heading: Vector2 = points[segment + 1] - points[segment]
	if heading.length_squared() < 0.001:
		return Vector2.RIGHT
	return heading.normalized()


func time_scale() -> int:
	if paused:
		return 0
	return 1


## FUN_00016420, FUN_000162b0: the date is the round count × TimeFact, so a round on
## Østersjøen is half a month.
func _turn_the_calendar() -> void:
	_close_book_rounds()
	calendar_rounds += 1
	var months := month + 1 + (year * 12) - 1
	if Balance.time_fact != 1.0:
		# Truncated: at 0.5 the second round is still January, as `_round_start` has it.
		months = calendar_start + int(calendar_rounds * Balance.time_fact)
	year = months / 12
	month = months % 12 + 1


## 0x2128e4: how far the round has gone, 0 to its 64 steps (FUN_000aac40).
func round_step() -> int:
	return clampi((step_in_round - 1) * Balance.ROUND_STEPS / (Balance.ROUND_STEPS - 1), 0, Balance.ROUND_STEPS)


## 1.3's date (0x26fa0, `0x162b0`): the day comes from the step in the round and the month's
## days, shared out by the time factor. Only "svenska" has no point after the day.
func date_text(long := false) -> String:
	var length := int(Balance.MONTH_DAYS[month - 1])
	var step := float(clampi(step_in_round - 1, 0, Balance.ROUND_STEPS - 1))
	var through := 0.0
	if Balance.time_fact < 1.0:
		var share := length * Balance.time_fact
		through = (calendar_rounds % maxi(1, roundi(1.0 / Balance.time_fact))) * share + step * (share - 1.0) / Balance.ROUND_STEPS
	elif Balance.time_fact > 1.0:
		var span := Balance.time_fact * Balance.DATE_MONTH_DAYS
		through = fmod(calendar_rounds * span + step * (span - 1.0) / Balance.ROUND_STEPS, 31.0)
	else:
		through = step * (length - 1.0) / Balance.ROUND_STEPS
	var name := GameText.text("MAIN", Balance.LONG_MONTHS[month - 1]) if long else Balance.month_name(month)
	return "%s %s %d" % [GameText.day(clampi(int(through), 0, length - 1) + 1), name, year]


## The next human sits down, once the last one has read their reports.
func take_seat() -> void:
	if seat_due:
		seat_due = false
		# Seats.drop_active has already seated the next human.
		if seat_taken:
			seat_taken = false
		elif seat_leaving == human_nation and Seats.several(self):
			# The start menu gave this human's nation to the computer: the next human sits down,
			# and the nation's next round is the computer's.
			var gone: String = Balance.NATION_IDS[human_nation]
			Seats.drop_active(self)
			seat_taken = false
			# 1.3 gives the row away under its own cursor, the leaving human (0xdf700, 0xefb60).
			Seats.to_computer(self, gone, gone)
		else:
			Seats.next(self)
		seat_leaving = -1
	elif not Seats.several(self):
		seat_taken = false
		# The other human was beaten before the hand-over: the one left stays.
		seat_leaving = -1


## The start menu gave the chair's own nation to the computer (Commands.LeaveSeat) and Continue was
## taken (1.3 DContinue 0xdfd6d, read 2026-12-19, issue #26). 0xe0080 has flipped the human flag
## +0x3034 at the click, and Continue runs 0x8f350 with 0 for the cursor's nation, now the
## computer's: its branch (0x8f564) puts the flag screen up (0xb67e0) with no inbox delivery and no
## 0x78320, the cursor and the round's step [0x1a6c0c] staying; the planner ran first (0xddf40 at
## 0x8f3a5). The step loop (0x8fb76) reads +0x3034 at every step, so the rest of the round is the
## computer's: its fleet phases on the steps left and its round end at step 0x3f (0x8fb22..0x8fb5e,
## which a human skips, 0x8fb20). At the cursor's step 0x8f5f0 a non-human is not asked [Zugende],
## and with the flag screen up the round end 0x8f200 does not run (0x8f648); then 0xd3620 banks its
## score. So no round end, no rank step and no month end of the human's: the next human's round
## end tests the losses. The remake cleans the row now, as the owner chose (notes/remake.md, issue
## #3: given away at Continue as at Save; 1.3 cleans it only at Save, 0xdf700), so the fleets have no
## orders for the rest of the round: they lie or drift, see, are seen, weather and fight. The chair
## passes to the next human at once (a lent sit), whose round starts as the cursor reaches them.
func leave_chair() -> void:
	if seat_leaving != human_nation or rounds_open or seat_due or not Seats.several(self):
		return
	var gone := human_nation
	var owner: String = Balance.NATION_IDS[gone]
	# The steps of the human's round already run: step_in_round counts 1.3's steps 0..0x3f from 1.
	var done := clampi(step_in_round, 1, Balance.ROUND_STEPS)
	# A walk a news stopped ends here: its fleets go to the computer, which sails the rest. Its
	# lookout's news are the leaving human's, and go with the rest below.
	if not step_walk.is_empty():
		_walk_end()
	# What waited for the leaving human to read goes unread, as when the host gives a seat away.
	reports.clear()
	Seats.drop_active(self, false)
	# 1.3 gives the row away under its own cursor, the leaving human (0xdf700, 0xefb60).
	Seats.to_computer(self, owner, owner)
	seat_leaving = -1
	step_in_round = 1
	# The month's turn, if the cursor passes it before the next human, is no human's month end.
	human_month_at_turn = false
	nations[owner]["plan"] = Planner.plan(self, owner)
	rounds_open = true
	round_cursor = gone
	round_playing = owner
	round_done = {}
	step_roster = {}
	pair_marks.clear()
	round_phase = done
	# 1.3's sailing steps are 1 to 62 (Balance.SAILING_STEPS), the round end on 0x3f.
	round_left = maxi(0, Balance.SAILING_STEPS + 1 - done)
	if round_left == 0:
		if done < Balance.ROUND_STEPS:
			_nation_round_end(owner)
		else:
			bank_score(owner, price_word)
	if not spread_rounds:
		run_rounds()


## One of the round's 64 steps (FUN_000ab095). Fleets sail on steps 1 to 62 of the original's count:
## step 0 opens the nation's round and step 0x3f closes it. Returns arrival records: {fleet_id, port_id}.
func tick_step() -> Array:
	if not step_walk.is_empty():
		return _walk_step(true)
	if rounds_open:
		run_rounds()
		if rounds_open:
			return []
	var arrivals: Array = []
	# The chart's pass before the step (0x9d1a0 → 0x9bc80): a carried object gone fails its order.
	missions.check_object(self)
	_owed_calls(arrivals)
	take_seat()
	for fleet in fleets:
		dock(fleet)
	step_in_round += 1
	var month_over := step_in_round > Balance.ROUND_STEPS
	if month_over:
		step_in_round = 1
		_close_sightings()
		_human_round_over()
	end_stale_visit(month_over)
	if not fleets_sail_now():
		return arrivals
	stand_fleets("player")
	var ids: Array = []
	for fleet in fleets:
		ids.append(str(fleet["id"]))
	step_walk = {"ids": ids, "index": 0, "stage": 0, "call": 0, "due": 0, "ended": false, "lost": []}
	arrivals.append_array(_walk_step())
	return arrivals


## The human's fleets through the step, from the cursor of step_walk: each fleet's stage before its
## moves, its calls one by one, and its stage after them. With stop_mid_step it returns after a
## stage or call that posted a news (_posted_since), the cursor past it; the last fleet's end
## closes the step (the fleets that lost their last ship go, then the lookout). A fleet gone since
## is passed over, and one founded during the walk waits for the next step. Returns the arrivals made in this part.
##
## Resumed, the fleet at the cursor in its calls makes none while a battle of its waits, and none
## once its ships are gone: the calls left wait on the fleet as calls_owed (_owed_calls).
func _walk_step(resumed := false) -> Array:
	var arrivals: Array = []
	var walk := step_walk
	# The other nations' fleets lie still through the human's steps, but a battle fought while the
	# walk stood may have taken some.
	if resumed:
		stand_fleets("player")
	var ids: Array = walk["ids"]
	while int(walk["index"]) < ids.size():
		var fleet := fleet_by_id(str(ids[int(walk["index"])]))
		if fleet.is_empty():
			_walk_next(walk)
			continue
		var before := reports.duplicate()
		match int(walk["stage"]):
			0:
				# 1.3 0x8fc15: phase 0, the chooser and the care step of a fleet under an order, before it moves.
				FleetAI.player_phase0(self, fleet)
				if not fleets.has(fleet):
					_walk_next(walk)
				elif (fleet["ships"] as Array).is_empty():
					walk["stage"] = 2
				else:
					# 0x8fc7a: the fleet looks out before its moves.
					look_out_fleet(fleet)
					walk["stage"] = 1
					walk["call"] = 0
					walk["due"] = 0 if bool(fleet.get("stranded", false)) else _moves_due(fleet)
					walk["ended"] = false
			1:
				var call := int(walk["call"])
				var due := int(walk["due"])
				var made := {"ended": bool(walk["ended"])}
				var waiting := resumed and ((fleet["ships"] as Array).is_empty() or waits_for_battle(fleet))
				if waiting and not (fleet["ships"] as Array).is_empty() and not fleet.has("calls_owed"):
					fleet["calls_owed"] = [call, due]
				var more := not waiting and call < maxi(due, 1) and _player_call(fleet, call, due, made)
				walk["ended"] = bool(made["ended"])
				walk["call"] = call + 1
				if waiting or not more or int(walk["call"]) >= maxi(due, 1):
					if bool(walk["ended"]):
						arrivals.append(_arrival_of(fleet))
					walk["stage"] = 2
			_:
				if str(fleet.get("port_id", "")) == "":
					_weather_step(fleet)
				ship_step(fleet, true)
				if (fleet["ships"] as Array).is_empty():
					fleet_news(fleet, ["news", "Flottenverlust"], "escrd20")
					(walk["lost"] as Array).append(str(fleet["id"]))
				_walk_next(walk)
		resumed = false
		if stop_mid_step and _posted_since(before) and int(walk["index"]) < ids.size():
			return arrivals
	_walk_end()
	return arrivals


## A report is in the queue that was not in before. [Aufgehalten] takes the pair's waiting sight
## news as it comes (_hold_news), so the queue's length can stay as it was; the arrival's news is
## taken out and put back (_player_call), the same reports.
func _posted_since(before: Array) -> bool:
	for report in reports:
		if not before.any(func(old: Dictionary) -> bool: return is_same(old, report)):
			return true
	return false


func _walk_next(walk: Dictionary) -> void:
	walk["index"] = int(walk["index"]) + 1
	walk["stage"] = 0


## The step's end: the fleets that lost their last ship go. The fleets have looked out in the walk.
func _walk_end() -> void:
	var lost: Array = step_walk.get("lost", [])
	step_walk = {}
	for fleet_id in lost:
		var fleet := fleet_by_id(str(fleet_id))
		if not fleet.is_empty() and (fleet["ships"] as Array).is_empty():
			fleets.erase(fleet)


func _arrival_of(fleet: Dictionary) -> Dictionary:
	return {
		"fleet_id": str(fleet["id"]),
		"port_id": str(fleet.get("port_id", "")),
		"refused_port": str(fleet.get("entry_refused", "")),
		"refuse_reason": str(fleet.get("refuse_reason", "")),
	}


## The calls a human's fleet had left in the step when an attack question stopped it (_player_calls),
## made as the clock runs again, before the next step: once the question is no longer waiting and no
## battle the fleet is in waits. 1.3 makes them in the same step, before the fleets after it in the
## cursor's walk (0x8fb76), as the game's walk does when it stops after the question (step_walk);
## these are what is left without stop_mid_step, or for a question still up when the clock runs.
func _owed_calls(arrivals: Array) -> void:
	for fleet in fleets.duplicate():
		if not fleet.has("calls_owed") or not fleets.has(fleet):
			continue
		if attack_offered(fleet) or waits_for_battle(fleet):
			continue
		var owed: Array = fleet["calls_owed"]
		fleet.erase("calls_owed")
		if (fleet.get("ships", []) as Array).is_empty() or owed.size() < 2:
			continue
		if _player_calls(fleet, int(owed[0]), int(owed[1])):
			arrivals.append(_arrival_of(fleet))


## Steps 0 and 0x3f of FUN_000ab095 are the nation's own: no fleet sails on them.
func fleets_sail_now() -> bool:
	return step_in_round > 1 and step_in_round < Balance.ROUND_STEPS


## A human's round is over (1.3's cursor step 0x8f5f0, on the chart): a seat that is not the
## table's last has its own month end (_seat_month), then the round end runs (0x8f200 at 0x8f671:
## the losses of all four, the win of the nation whose round it was, the computers' wins), and the
## computers sail on from that nation. 1.3 runs the round end only for a round played on the chart:
## a computer's round keeps the flag screen up (0xb67e0 at 0x8f572 and 0x8f57e; only a battle in it
## takes the screen down and puts it back, 0xe3c6f..0xe3c7d), and with it up the cursor step goes
## past the round end (0xb68a0 at 0x8f648). So it runs once a month with one human, after every
## human's round with several, and never after a computer's.
func _human_round_over() -> void:
	var over_before := game_over
	var playing := human_nation
	var settled := not Seats.last_seat(self)
	if settled:
		_seat_month()
	else:
		# 0x8f200 steps the rank of the nation whose round it was first (0x8ed70 at 0x8f206), dated
		# by the month still running (0x18ab88 into 0x1a7418 at 0x8ee59); _seat_month does it too.
		update_rank(price_word, false)
	_round_end()
	# The month's turn settles the human still in the chair after the table's last round; one who
	# lost here has left it, and the one now sitting (or the only one left) settled at their own.
	human_month_at_turn = not settled and human_nation == playing
	# A round end that ended the game ends it here; no computer sails after it.
	if over_before or not game_over:
		_open_rounds(playing)


## FUN_000aa910: the cursor (0x2128e0) goes on by number from the human whose round is over, and
## turns the month where it wraps past the pirates. It stops at the next human, so the computers
## between two humans sail between them.
func _open_rounds(from := -1) -> void:
	rounds_open = true
	round_cursor = Balance.player_nation if from < 0 else from
	round_left = 0
	round_playing = ""
	if not spread_rounds:
		run_rounds()


## FUN_000ab095 walks the fleets of the nation at the cursor only: while a human plays the rest lie
## still, and each computer sails its whole round behind its flag. A computer's battle is fought
## inside its round (0x12d99, 0x3840d), so with the screens up the rounds stop at the fleet that
## brought one, and go on from the next fleet when it is over.
##
## With budget_usec above 0 it returns once that much time has gone, rounds still open, so the
## game can run them a slice a frame. With hold_at_turn it also returns as a nation's round ends,
## before the next starts, so that nation's flag can stand a while (round_left is then 0).
func run_rounds(budget_usec := 0, hold_at_turn := false) -> void:
	var began := Time.get_ticks_usec()
	step_deadline_usec = began + budget_usec if budget_usec > 0 else 0
	_run_rounds(budget_usec, hold_at_turn, began)
	step_deadline_usec = 0


## A step of the fleets out of time: it stops before the next fleet and is taken up again later.
func step_out_of_time() -> bool:
	return step_deadline_usec > 0 and Time.get_ticks_usec() >= step_deadline_usec


func _run_rounds(budget_usec: int, hold_at_turn: bool, began: int) -> void:
	while rounds_open:
		if budget_usec > 0 and Time.get_ticks_usec() - began >= budget_usec:
			return
		if round_left > 0:
			var whole := FleetAI.pirate_step(self) if round_cursor == 4 else FleetAI.sail_step(self, Balance.owner_for(round_cursor))
			if whole:
				round_left -= 1
				if round_cursor == 4:
					_pirate_phase()
					if round_left == 0:
						_pirate_round_end()
				else:
					_nation_phase(Balance.owner_for(round_cursor))
					if round_left == 0:
						_nation_round_end(Balance.owner_for(round_cursor))
			if battle_waiting():
				return
			if hold_at_turn and round_left == 0:
				return
			continue
		round_cursor = (round_cursor + 1) % 5
		# 1.3 0x8f2e6 in the nation step 0x8f270: the pairing marks 0x364db8 are cleared.
		pair_marks.clear()
		if round_cursor == 0:
			_turn_the_calendar()
			_on_new_month()
			# FUN_0009d4f0 at the human's round start (0xaa5e0). With several humans each one's
			# round starts when they sit down, so Seats.sit rolls it for them.
			# A human a lent sit put in the chair rolls it on arriving (Seats.arrive), not twice.
			if not Seats.several(self) and not seat_arriving:
				missions.consider_offer(self)
			log_wealth()
		round_playing = ""
		if round_cursor == 4:
			round_playing = Planner.PIRATES
			_pirate_turn()
			round_left = Balance.SAILING_STEPS
			continue
		var owner := Balance.owner_for(round_cursor)
		if owner == "player" or Seats.parked(self, owner):
			# 1.3 0x8f350 (cl = 1 from the cursor's step 0x8f70b): the round start delivers the
			# nation's own treaty inboxes (0x8e8e0). A parked human gets theirs on sitting down, and
			# one a lent sit put in the chair gets theirs now (seat_arriving).
			if owner == "player" and seat_arriving:
				seat_arriving = false
				Seats.arrive(self)
			elif owner == "player":
				human_round_start()
			rounds_open = false
			seat_due = Seats.several(self)
		elif nations.has(owner):
			round_playing = owner
			_nation_turn(owner)
			round_left = Balance.SAILING_STEPS
			# The round start's treaty answers run the war chooser (Diplomacy.wants_peace), which
			# may bring a battle before the first step.
			if battle_waiting():
				return


func battle_waiting() -> bool:
	return stop_for_battles and reports.any(func(report: Dictionary) -> bool: return report.has("battle"))


## A round stopped by a battle goes on from the fleets that have not had this step.
func fleet_takes_step(fleet: Dictionary) -> bool:
	var id := str(fleet.get("id", ""))
	if round_done.has(id):
		return false
	round_done[id] = true
	return true


## At a step's start (nothing done yet) the fleets it walks are fixed; returns whether a fleet is
## one of them.
func in_step(fleet_list: Array, fleet: Dictionary) -> bool:
	if round_done.is_empty() and step_roster.is_empty():
		for each in fleet_list:
			step_roster[str(each.get("id", ""))] = true
	return step_roster.has(str(fleet.get("id", "")))


## A computer nation's round start: FUN_000aa5e0 runs the planner FUN_0014d9d0 and delivers the
## nation's treaty inboxes (FUN_000a9950), then phase 0 of
## FUN_000ab095 (0xab294, 1.3 0x8faa0), the only phase with the nation's own work: FUN_00107dd0
## gives a fleet with no order one, FUN_001082e0 builds sites and FUN_001074e0 manages the
## fleets. So a nation's first round plans with the month word still 0, when no route pays.
func _nation_turn(owner: String) -> void:
	nations[owner]["plan"] = Planner.plan(self, owner)
	# FUN_000a9950 (1.3 0x8e8e0) after the planner: the nation's own treaty inboxes.
	Diplomacy.deliver_to(self, owner)
	round_phase = 0
	FleetAI.give_orders(self, owner)
	ProductionAI.run(self, owner)
	FleetAI.manage(self, owner)
	_step_phase(nations[owner])


## Phases 1 to 62 move the fleets; after each the counter 0x2128e4 steps, and at 7 mod 8 the
## planner runs again (0xab329, 1.3 FUN_0008f720), eight times a round.
func _nation_phase(owner: String) -> void:
	_step_phase(nations[owner], owner)


func _step_phase(record_of: Dictionary, owner := "") -> void:
	round_phase += 1
	if owner != "" and round_phase % 8 == 7:
		record_of["plan"] = Planner.plan(self, owner)


## Phase 0x3f: the round end (0xab398..0xab3d4): the forts (FUN_001081b0), ports and yards
## (FUN_001085e0), treaties (FUN_0014c500) and the sites burned (FUN_00010380).
func _nation_round_end(owner: String) -> void:
	FortAI.run(self, owner)
	PortAI.run(self, owner)
	Diplomacy.make_offers(self, owner)
	ProductionAI.burn_sites(self, owner)
	# 1.3 0x8f69d: the cursor's step banks the nation's score as its round ends.
	bank_score(owner, price_word)


## A computer nation's record, or the pirates'.
func record(owner: String) -> Dictionary:
	if owner == Planner.PIRATES:
		return pirates
	return nations.get(owner, {})


## The pirates' round start: the planner (FUN_000aa5e0), the captains for hire (FUN_0012e2a0, in
## the nation step), then phase 0 (0xab27e): FUN_001077c0 founds a fleet while they keep fewer
## than the level's floor. FUN_00107cf0, the service of fleets in port, is their sail step's.
func _pirate_turn() -> void:
	pirates["plan"] = Planner.plan(self, Planner.PIRATES)
	FleetAI.hire_captains(self)
	round_phase = 0
	if FleetAI.pirates_active(self) and FleetAI.nation_fleets(pirates).size() < FleetAI.pirate_floor(self):
		FleetAI.pirate_refound(self)
	_step_phase(pirates)


## A pirate phase that moved the fleets, with the planner at 7 mod 8.
func _pirate_phase() -> void:
	_step_phase(pirates, Planner.PIRATES)


## After the pirates' round (0xab382..0xab3d4): their forts (FUN_001081a0), ports (FUN_00108830)
## and burned sites (FUN_00010380).
func _pirate_round_end() -> void:
	FortAI.run(self, Planner.PIRATES)
	PortAI.run_pirates(self)
	if FleetAI.pirates_active(self):
		ProductionAI.burn_sites(self, Planner.PIRATES)


## A battle waiting for its screens: the fleets in it stay where it began until then.
func waits_for_battle(fleet: Dictionary) -> bool:
	for entry: Dictionary in pending_battles:
		if entry.get("fleet") == fleet or entry.get("target") == fleet:
			return true
	return false


## The cursor runs on from the human, through the nations by number and the pirates, to the next
## human.
func round_order() -> Array:
	var order: Array = []
	for step in range(1, 6):
		var number := (Balance.player_nation + step) % 5
		if number == 4:
			order.append(Planner.PIRATES)
			continue
		var owner := Balance.owner_for(number)
		if owner == "player" or Seats.parked(self, owner):
			break
		if nations.has(owner):
			order.append(owner)
	return order


## One built cannon place toward each order. FUN_0012c5d0, once a month on the owner's step.
func advance_fort_construction() -> void:
	for port in ports:
		var level := int(port.get("fort_level", 1))
		var ordered := int(port.get("fort_ordered", level))
		# FUN_0012c5d0 builds only while the fort's damage byte is 0.
		if ordered <= level or int(port.get("fort_damage", 0)) != 0:
			continue
		var built := level + 1
		if built > Balance.fort_cap(tech):
			continue
		port["fort_level"] = built
		# FUN_0012c5d0: after the new place, FUN_001275d0 fits the fort out, cannons
		# included, while its owner has more than 20000 gold.
		var owner := str(port.get("owner", ""))
		if (owner == "player" or nations.has(owner)) and FortAI._gold(self, owner) > FortAI.FIT_GOLD:
			FortAI.fit_fort(self, owner, port, true)


## Phase 1 of a human's fleet (1.3 0x8fcb0..0x8fe19, read 2026-12-19): the move 0x8e270 once for each
## of the step's moves (0x15be0), or once when there are none (DL set; a waiting fleet makes no move).
## A call counts (0x8e270 returns 1) when:
## - the fleet lies at rest at sea on a port's point (0x9a800). It goes in when it may (0x9aa50; the
##   order and the wait are not asked, 0x8e2dc..0x8e311) and the fee can be paid (the arrival's 0x99470
##   takes the berth back silently when 0x176d0 cannot pay it); berth_lying. So a fleet turned away
##   from a full harbor goes in once there is room, with no news while it waits;
## - it lies berthed at rest (0x8e318);
## - it steps along its course (0x12520 returns 1).
## It does not when no move is left, the fleet is held (0x8e0e0) or waiting (0x8e3a5), or it lies at
## rest in open sea (0x12520 returns 0). After a call that counts, a fleet under an order runs its
## chooser again (FleetAI.player_after_move, 0x8fd24..0x8fd5a). A course under an order ends with
## the fleet lying on the port's point (_arrive with lie), and the next call takes it in; a fleet with
## no order goes in at once as before (at_gate, dock). True when the fleet came to the end of its lane.
func _player_moves(fleet: Dictionary) -> bool:
	var due := 0 if bool(fleet.get("stranded", false)) else _moves_due(fleet)
	return _player_calls(fleet, 0, due)


## The calls first .. max(due, 1) - 1 of a human's fleet in a step (1.3 phase 1, 0x8fcb0, the sub
## counter [0x1a6c1c]); a call below due may step. True when a course ended.
func _player_calls(fleet: Dictionary, first: int, due: int) -> bool:
	var made := {"ended": false}
	for call in range(first, maxi(due, 1)):
		if not _player_call(fleet, call, due, made):
			break
	return bool(made["ended"])


## One call of _player_calls; made["ended"] turns true when the course ended. False when the
## fleet's calls stop here.
func _player_call(fleet: Dictionary, call: int, due: int, made: Dictionary) -> bool:
	# 1.3 runs one move call per cursor step, so a question the chooser posted (kind 0xc or 0xd,
	# 0xe3c0c) is on the screen with the clock stopped (0xc1e43, as for every kind) before the
	# next call, and the calls left are made once the clock runs again. The game's walk stops after
	# the call that posted it (stop_mid_step); otherwise the calls left are kept on the fleet
	# (calls_owed) and made at the head of the next step (_owed_calls), once it has been shown.
	if attack_offered(fleet):
		if not fleet.has("calls_owed"):
			fleet["calls_owed"] = [call, due]
		return false
	var counts := false
	var turned_away := false
	var arrival: Array = []
	if FleetAI.leave_berth(self, FleetAI.PLAYER, fleet):
		counts = true
	elif (fleet.get("lane", []) as Array).size() < 2:
		if str(fleet.get("port_id", "")) != "":
			counts = true
		else:
			var lying := FleetAI.port_at_point(self, fleet)
			if not lying.is_empty():
				counts = true
				# 0x8e2dc berths it when it may enter; the arrival's fee (0x99470) can turn it away.
				turned_away = not berth_lying(fleet, lying) and may_enter(lying, fleet)
	elif call < due:
		# A hold makes only this call return 0 (0x8e389); the next call rolls again, on the same
		# point and wind (0x8e0e0 writes nothing but its out ref), so it is held again.
		if FleetAI.held_up(self, fleet, "player"):
			return false
		counts = true
		var from := reports.size()
		var arrived := _move_once(fleet, true)
		_prune_met(fleet)
		if arrived:
			made["ended"] = true
		pass_treasure(fleet)
		arrival = _arrival_news(from)
	if not counts:
		return false
	FleetAI.player_after_move(self, fleet)
	if not fleets.has(fleet) or (fleet["ships"] as Array).is_empty():
		reports.append_array(arrival)
		return false
	# 0x8fd91, 0x8fd9e: after a call that counts, the port discovery and the look-out; one berthed
	# finds nothing, and one the fee turned away looks out with no news (0x8dd1c). Then the hold
	# (0x8fda3..0x8fe07), and last the arrival 0x8dca0 (0x8fe19) with its news.
	_sight_ports(fleet)
	look_out_fleet(fleet, not turned_away)
	_hold_news(fleet)
	reports.append_array(arrival)
	if bool(made["ended"]) and int(fleet.get("task", 0)) <= 0:
		return false
	return true


## The news the move's arrival (World._arrive, pass_treasure) posted from index from on, taken out
## of the queue: 1.3 makes the arrival 0x8dca0 after the call's look-out and hold (0x8fe19), so
## _player_call puts them back after those. A harbor sighted on the way (kind 3, the discovery
## 0x8db60 at 0x8fd91) stays where it is.
func _arrival_news(from: int) -> Array:
	var taken: Array = []
	for index in range(reports.size() - 1, from - 1, -1):
		if int(reports[index].get("news_code", 0)) != 3:
			taken.push_front(reports[index])
			reports.remove_at(index)
	return taken


## An attack question for this fleet (offer_attack) waits to be shown.
func attack_offered(fleet: Dictionary) -> bool:
	var id := str(fleet.get("id", ""))
	for report: Dictionary in reports:
		if str(report.get("fleet_id", "")) == id and str(report.get("film", "")) in ["escrd11", "escrd12"]:
			return true
	return false


## 1.3 0x8e2dc..0x8e311 with the arrival's 0x99470 for a human's fleet lying at rest at sea on a port's
## point: it goes in when it may (0x9aa50: the port known, not closed to it, and fewer than five of
## its fleets there, may_enter) and the fee is paid (0x176d0, pay_harbor_due); else it stays out with
## no news. Going in gives [ImHafen] (kind 0xa at 0x8ddb5) and starts the counter +0x24f (0x8dd26).
func berth_lying(fleet: Dictionary, port: Dictionary) -> bool:
	if not may_enter(port, fleet) or not pay_harbor_due(fleet, port):
		return false
	var port_id := str(port["id"])
	fleet["port_id"] = port_id
	fleet["entry_refused"] = ""
	fleet["refuse_reason"] = ""
	fleet["week_steps"] = Balance.WEEK_STEPS
	fleet_news(fleet, ["news", "ImHafen"], "escrd09", "")
	_sight_ports(fleet)
	missions.on_arrival(self, str(fleet["id"]), port_id)
	cash_chests(fleet)
	return true


## Phase 1 of a computer's or the pirates' fleet under way (1.3 0x8fcb0..0x8fd1f): 0x8e270 once for
## each of the step's moves (0x15be0, counted by 0x8f870 from 0, the last call's DL set only when
## there are none), the hold (0x8e0e0) before each advance (0x12520). -1 while the course goes on or
## the fleet is held; else the calls left after the one that ended the course. With one or more left
## the next call finds the fleet at rest on the port and berths it when it may enter (0x8e2dc..
## 0x8e311); with none it lies at sea on the port's point until the next step.
func sail_moves(fleet: Dictionary, owner: String) -> int:
	var due := _moves_due(fleet)
	# 0x8e31f..0x8e356: the first call leaves the berth with no step, the last call's DL call too.
	if FleetAI.leave_berth(self, owner, fleet):
		due = maxi(due - 1, 0)
	for move in due:
		if FleetAI.held_up(self, fleet, owner):
			return -1
		var ended := _move_once(fleet, false)
		_prune_met(fleet)
		if ended:
			return due - move - 1
	return -1


## FUN_00015be0: the fleet's speed in tenths comes off its counter +0x251, and each time that runs
## out a move is made and it gets 32 / RangeFact again.
func _moves_due(fleet: Dictionary) -> int:
	var cost := maxi(1, int(Balance.MOVE_COST / Balance.range_fact))
	var left := int(fleet.get("move_left", cost)) - roundi(fleet_speed(fleet) * 10.0)
	var moves := 0
	while left <= 0:
		left += cost
		moves += 1
	fleet["move_left"] = left
	return moves


## FUN_000d0c70: one move along the lane.
func _move_once(fleet: Dictionary, land: bool) -> bool:
	var points: Array = fleet.get("lane", [])
	if points.size() < 2:
		return false
	var left := true
	while left:
		left = false
		var segment := int(fleet["segment"])
		if segment >= points.size() - 1:
			if land:
				_arrive(fleet, false, int(fleet.get("task", 0)) > 0)
			return true
		var need := _segment_moves(points[segment], points[segment + 1])
		if need <= 0:
			fleet["segment"] = segment + 1
			left = true
			continue
		var done := int(fleet["segment_progress"]) + 1
		fleet["segment_progress"] = done
		if done >= need:
			fleet["segment"] = segment + 1
			fleet["segment_progress"] = 0
			if int(fleet["segment"]) >= points.size() - 1:
				if land:
					_arrive(fleet, false, int(fleet.get("task", 0)) > 0)
				return true
	return false


## FUN_000d0f10: a cell is 5 moves, or 7 on the diagonal. A leg that is neither costs the same by
## its length.
func _segment_moves(start: Vector2, finish: Vector2) -> int:
	var gap := finish - start
	if gap.is_zero_approx():
		return 0
	var back := _way_back(start, finish)
	if not back.is_empty():
		return int(back[1])
	if _one_cell(start, finish):
		return Balance.DIAGONAL_MOVES if gap.x != 0.0 and gap.y != 0.0 else Balance.STRAIGHT_MOVES
	return maxi(1, roundi(gap.length() * Balance.STRAIGHT_MOVES / sea_cell))


## 0x10f96a: a new course from inside a cell starts with the reverse of the fleet's direction, so
## FUN_000d0c70 counts the sub-steps down to the centre. This finds the direction and sub-step of a
## point on the way to its own cell's centre.
func _way_back(start: Vector2, finish: Vector2) -> Array:
	if sea_cell != 8 or start == finish or _sea_cell(start) != _sea_cell(finish) or finish != _cell_center(_sea_cell(finish)):
		return []
	var inside := Vector2i(start.floor()) - _sea_cell(start) * 8
	for direction in 8:
		for sub in range(1, 4):
			if sub == 3 and direction % 2 == 0:
				continue
			if Vector2i(Balance.STEP_X[direction][sub], Balance.STEP_Y[direction][sub]) == inside:
				return [direction, sub]
	return []


func _one_cell(start: Vector2, finish: Vector2) -> bool:
	var gap := (finish - start).abs()
	var cell := float(sea_cell)
	return start == _cell_center(_sea_cell(start)) and maxf(gap.x, gap.y) == cell and (gap.x == cell or gap.x == 0.0) and (gap.y == cell or gap.y == 0.0)


## FUN_000d0e90: cell x 8 and the sub-step's place from the tables 0x193490 and 0x193510. Half way
## over, the fleet takes the next cell and its direction turns round (FUN_000d0c70).
func _move_point(start: Vector2, finish: Vector2, done: int) -> Vector2:
	var cell := _sea_cell(start)
	var gap := Vector2i(((finish - start) / float(sea_cell)).round())
	var direction: int = Balance.DIRECTIONS.find(gap)
	var top := 3 if direction % 2 == 1 else 2
	if done > top:
		cell += gap
		direction = (direction + 4) % 8
		done = (Balance.DIAGONAL_MOVES if top == 3 else Balance.STRAIGHT_MOVES) - done
	return Vector2(cell.x * 8 + Balance.STEP_X[direction][done], cell.y * 8 + Balance.STEP_Y[direction][done])


## FUN_000d25c0: a port closes, and the fleets of nations that aren't the owner's cooperation
## partners, lying there, are put to sea (+0x24c = 0).
## FUN_000d25c0 (1.3 0x13900): closes the port, with a timer of months × 4 nation steps when it
## was open (only the outcome passes months, 5 for a town's port). A town's port puts nobody
## out; otherwise every other nation's fleets lying there go to sea (+0x24c = 0), but for a
## nation that has the owner on its peace list (+0x3042) or its cooperation list (+0x3046).
## Nations 0..4, so the pirates too.
func close_port(port: Dictionary, months := 0) -> void:
	if not bool(port.get("closed", false)):
		port["close_timer"] = months * 4
	port["closed"] = true
	var owner := str(port.get("owner", ""))
	if owner == "neutral":
		return
	var sides: Array = [["player", fleets]]
	for nation in nations.keys():
		sides.append([nation, FleetAI.nation_fleets(nations[nation])])
	if not nations.has(Planner.PIRATES):
		sides.append([Planner.PIRATES, FleetAI.nation_fleets(pirates)])
	for side in sides:
		var other := str(side[0])
		if other == owner or Diplomacy.has(self, other, "peace", owner) or Diplomacy.has(self, other, "coop", owner):
			continue
		for fleet in side[1]:
			if str(fleet.get("port_id", "")) == str(port["id"]):
				fleet["port_id"] = ""
				fleet["anchor"] = port.get("water", Vector2.ZERO)


## FUN_000d2790: opens the port. With respect_timer (the nations' own opening, (port, 1)) a
## close timer still running keeps it shut.
func open_port(port: Dictionary, respect_timer := false) -> void:
	if respect_timer and int(port.get("close_timer", 0)) > 0:
		return
	port["closed"] = false
	port["close_timer"] = 0


## FUN_0012e260 on each nation step: every port's close timer runs down (FUN_000d27b0), and
## the port opens as it reaches 0.
func step_close_timers() -> void:
	for port in ports:
		var left := int(port.get("close_timer", 0))
		if left <= 0:
			continue
		port["close_timer"] = left - 1
		if left == 1:
			port["closed"] = false


## FUN_0010c830 / FUN_0010cb30: a nation may have 5 fleets lying in a harbor, and the next is
## turned away ([ZielVoll], news 8).
## 0xa0bda, 0xa18c3: the picture on the board opens the harbor screen when the port is the
## player's, or when the board is the player's fleet docked there (scene 3). Seen in DOSBox
## 2026-11-17: with Flåte A docked at neutral Shannon, Shannon's own card and a double click on
## Shannon did not go in; Flåte A's card did.
func may_open_harbor(port_id: String, fleet_id := "") -> bool:
	if str(port_by_id(port_id).get("owner", "")) == "player":
		return true
	var fleet := fleet_by_id(fleet_id) if fleet_id != "" else {}
	return not fleet.is_empty() and str(fleet.get("port_id", "")) == port_id and not bool(fleet.get("at_gate", false))


## Fleet byte +0x24c: lying in a berth. A fleet at a port's gate stands on the port's point unberthed.
static func is_berthed(fleet: Dictionary) -> bool:
	return str(fleet.get("port_id", "")) != "" and not bool(fleet.get("at_gate", false))


## 1.3 0x9b600 (1.0 FUN_0010e550): two fleets at one place, as the transfer's list (0xacf40) takes
## them: one point (0x99930, the cells at +0x1c4 and +0x1c8) and both berthed or both not (+0x24c).
func same_place(a: Dictionary, b: Dictionary) -> bool:
	return point_of(a) == point_of(b) and is_berthed(a) == is_berthed(b)


## 1.3 0xacf40 (1.0 FUN_00092d50), the transfer's list of fleets: the fleet, the other side's,
## the nation's other fleets at the same place (0x9b600: one point, both berthed or both not),
## then each of the nation's twenty records that holds no ship (0x15a50) as "ny flåte", while the
## list has fewer than 21 entries at sea, or fewer than five in a berth (+0x24c). So a split needs
## a free record, and in a harbor fewer than five of the nation's fleets lying there. The prize
## is a record of its own (0xae9e0 builds it on the stack), not one of the twenty. "" when a new
## fleet may be founded beside this one, else the refusal.
func room_for_fleet(fleet: Dictionary) -> String:
	var port_id := str(fleet.get("port_id", ""))
	var berthed := port_id != "" and not bool(fleet.get("at_gate", false))
	var own := 0
	var lying := 0
	for other in fleets:
		if str(other.get("id", "")) == prize_fleet_id:
			continue
		own += 1
		if berthed and str(other.get("port_id", "")) == port_id and not bool(other.get("at_gate", false)):
			lying += 1
	if own >= FleetAI.MAX_FLEETS:
		return "mess20"
	if berthed and lying >= FleetAI.HARBOR_FLEETS:
		return GameText.ui("Five of your fleets lie in this harbor already.")
	return ""


func harbor_full(fleet: Dictionary, port_id: String) -> bool:
	var lying := 0
	for other in fleets:
		if not is_same(other, fleet) and str(other.get("port_id", "")) == port_id:
			lying += 1
	return lying > 4


## FUN_000d8f60: the fee for each ship in the fleet. FUN_000d8e00 charges
## nothing in the fleet's own harbor or in one whose owner is not one of the
## four nations, so a neutral harbor is free.
func harbor_due(fleet: Dictionary, port: Dictionary) -> int:
	if port.is_empty():
		return 0
	var owner := str(port.get("owner", ""))
	if owner == "player" or owner == "neutral" or owner == "":
		return 0
	var fee := int(port.get("harbor_fee", 0))
	if fee <= 0:
		return 0
	return Balance.timed(fee * (fleet["ships"] as Array).size())


## FUN_0012e180 for a computer fleet, each week it lies in a harbor: it pays the fee or puts
## to sea. The fee goes in the books at +0xf10, which only the human's settlement reads, so
## a human owner collects it at the month change and a computer owner never does.
func computer_harbor_fee(fleet: Dictionary, port: Dictionary) -> void:
	var owner := str(fleet.get("owner", ""))
	var due := FleetAI.harbor_fee(self, owner, fleet, port)
	if due <= 0 or not nations.has(owner):
		return
	if due > int(nations[owner].get("gold", 0)):
		fleet["port_id"] = ""
		return
	nations[owner]["gold"] = int(nations[owner]["gold"]) - due
	if str(port.get("owner", "")) == "player":
		fees_due += due
	else:
		_owe_parked(str(port.get("owner", "")), "fees_waiting", due)


func pay_harbor_due(fleet: Dictionary, port: Dictionary) -> bool:
	var due := harbor_due(fleet, port)
	if due <= 0:
		return true
	if due > gold:
		return false
	pay("harbor_fee", due)
	return true


## The income and spending tabs. Goods are kept by good and nation, hulls and sites by type.
func log_trade(book: String, key: String, count: int, value: int) -> void:
	var entries: Dictionary = trade_log[book]
	var entry: Array = entries.get(key, [0, 0])
	entries[key] = [int(entry[0]) + count, int(entry[1]) + value]
	if int(entries[key][0]) <= 0:
		entries.erase(key)


## The books as they stand, to measure a round against.
func _book_snapshot(earned: Dictionary, spend: Dictionary) -> Dictionary:
	return {"earn": earned.duplicate(), "spend": spend.duplicate(), "trade": trade_log.duplicate(true)}


static func _book_gain(now: Dictionary, then: Dictionary) -> Dictionary:
	var gain := {}
	for key in now.keys():
		var change := int(now[key]) - int(then.get(key, 0))
		if change != 0:
			gain[key] = change
	return gain


## What the books gained since the base: money by kind, and trades as [count, value].
func _book_since(earned: Dictionary, spend: Dictionary, base: Dictionary) -> Dictionary:
	var trade := {}
	var old: Dictionary = base.get("trade", {})
	for book in trade_log.keys():
		var entries := {}
		var was: Dictionary = old.get(book, {})
		for key in (trade_log[book] as Dictionary).keys():
			var entry: Array = trade_log[book][key]
			var before: Array = was.get(key, [0, 0])
			if int(entry[0]) != int(before[0]) or int(entry[1]) != int(before[1]):
				entries[key] = [int(entry[0]) - int(before[0]), int(entry[1]) - int(before[1])]
		trade[book] = entries
	return {"earn": _book_gain(earned, base.get("earn", {})), "spend": _book_gain(spend, base.get("spend", {})), "trade": trade}


## "16. 9. - 30. 9. 1511", the round's own days.
func _book_span(from: Array, last_day: int, last_month: int, last_year: int) -> String:
	return "%d. %d. - %d. %d. %d" % [int(from[0]), int(from[1]), last_day, last_month, last_year]


## Closes the round for a seat's books, in place.
func _close_book_round(kept: Dictionary, span: String) -> void:
	var books_now: Dictionary = kept["books"]
	var entry := _book_since(books_now["earn"], books_now["spend"], kept.get("book_base", {}))
	entry["span"] = span
	var rounds: Array = kept.get("book_rounds", [])
	rounds.push_front(entry)
	kept["book_rounds"] = rounds.slice(0, BOOK_ROUNDS_KEPT)
	kept["book_base"] = _book_snapshot(books_now["earn"], books_now["spend"])


func _close_book_rounds() -> void:
	var next: Array = _round_start(calendar_rounds + 1)
	var last_day := int(next[0]) - 1
	var last_month := int(next[1])
	var last_year := int(next[2])
	if last_day < 1:
		last_month = posmod(last_month - 2, 12) + 1
		last_day = int(Balance.MONTH_DAYS[last_month - 1])
		last_year -= 1 if last_month == 12 else 0
	var span := _book_span(_round_start(calendar_rounds), last_day, last_month, last_year)
	var mine := {"books": books, "book_base": book_base, "book_rounds": book_rounds}
	_close_book_round(mine, span)
	book_base = mine["book_base"]
	book_rounds = mine["book_rounds"]
	for owner in nations.keys():
		var at_seat: Dictionary = (nations[owner] as Dictionary).get("seat", {})
		if at_seat.has("books"):
			_close_book_round(at_seat, span)


## The rounds in the branch: this one, then those past.
func book_round_spans() -> Array:
	var at: Array = _round_start(calendar_rounds)
	var spans: Array = [_book_span(at, int(at[0]), int(at[1]), int(at[2]))]
	for entry: Dictionary in book_rounds:
		spans.append(str(entry["span"]))
	return spans


## One line of the branch; 0 is the round under way.
func book_round(index: int) -> Dictionary:
	if index > 0:
		return book_rounds[clampi(index - 1, 0, book_rounds.size() - 1)]
	var entry := _book_since(books["earn"], books["spend"], book_base)
	entry["span"] = book_round_spans()[0]
	return entry


## Spends gold and books it. A negative amount takes back an earlier entry, such as an
## undone purchase.
func pay(kind: String, amount: int) -> void:
	# FUN_000d9240: gear sold back and men paid off count as income, [Verkauf Ausruestung].
	if amount < 0 and kind in ["equipment", "first_wages"]:
		earn("equipment_sale", -amount)
		return
	gold -= amount
	var spend: Dictionary = books["spend"]
	spend[kind] = int(spend.get(kind, 0)) + amount
	books["month_spend"] = int(books["month_spend"]) + amount


func earn(kind: String, amount: int) -> void:
	gold += amount
	var income: Dictionary = books["earn"]
	income[kind] = int(income.get(kind, 0)) + amount
	books["month_earn"] = int(books["month_earn"]) + amount


## FUN_000d91a0: another human's protection, already in this seat's gold, in the books at +0x1e20.
func book_support(from_nation: String, amount: int) -> void:
	var income: Dictionary = books["earn"]
	var key := "support_" + from_nation
	income[key] = int(income.get(key, 0)) + amount
	books["month_earn"] = int(books["month_earn"]) + amount
	var month_support: Dictionary = books.get("month_support", {})
	month_support[from_nation] = int(month_support.get(from_nation, 0)) + amount
	books["month_support"] = month_support


## 0xa2d00: an attack drops the fleet's waiting news of its coming and going.
func drop_passage_news(fleet: Dictionary) -> void:
	var name := str(fleet.get("name", ""))
	reports = reports.filter(func(report: Dictionary) -> bool:
		return not (str(report.get("title", "")) == name and str(report.get("film", "")) in ["escrd03", "escrd04", "escrd09"]))


## entering: the InHafen symbol from the sea beside a port, so the fleet goes in at once with the
## docked news alone and does not wait at the gate.
func arrive_now(fleet: Dictionary, entering := false) -> void:
	_arrive(fleet, entering)


## The fleet waiting at a port's gate goes in (the InHafen symbol, or the clock running on): the
## second box, [ImHafen] (news 0xa, ESCRD09). Seen on the real game: arriving gives [ZielBef] with
## the harbor symbol lit, and only going in gives "docked", the symbol then gone.
func dock(fleet: Dictionary) -> void:
	if not bool(fleet.get("at_gate", false)):
		return
	fleet.erase("at_gate")
	if str(fleet.get("port_id", "")) != "":
		fleet_news(fleet, ["news", "ImHafen"], "escrd09", "")
		# FUN_000a8d00's event 1 is the berthing: a carried order ends here, not at the mouth
		# (seen in DOSBox 2026-11-17, the ambassador into London).
		missions.on_arrival(self, str(fleet["id"]), str(fleet["port_id"]))
		cash_chests(fleet)


## lie: a human's fleet under an order (1.3 0x8dca0, kinds 5..9): the course ends on the port's point
## and the next call of the move takes it in (_player_moves, berth_lying), so the fee is only asked
## after here (0x17770) and paid there (0x176d0).
func _arrive(fleet: Dictionary, entering := false, lie := false) -> void:
	var dest := str(fleet.get("dest_id", ""))
	var points: Array = fleet.get("lane", [])
	if not points.is_empty():
		fleet["anchor"] = points[points.size() - 1]
	var _fleet_name := str(fleet.get("name", "The fleet"))
	# 1.3's arrival 0x8dca0 pushes its news with no order test (kinds 5..9 at 0x8de0c..0x8dfb2,
	# [ImHafen] at 0x8ddb5): the dispatcher drops what a fleet under an order is not told
	# (note_dropped, 0xc1bfc..0xc1c91), and [ZielVoll] (kind 8) is not among those. The move
	# (0x8e2dc..0x8e311) leaves a fleet that may not enter lying on the port's point, and the war
	# chooser attacks from there (0xe28b9).
	fleet["entry_refused"] = ""
	fleet["refuse_reason"] = ""
	var port := port_by_id(dest)
	# A cooperation treaty lets the fleet into the partner's closed port.
	if dest != "" and not port.is_empty() and bool(port.get("closed", false)) and str(port.get("owner", "")) != "player" and not Diplomacy.has(self, "player", "coop", str(port.get("owner", ""))):
		fleet["port_id"] = ""
		fleet["entry_refused"] = dest
		fleet["refuse_reason"] = "closed"
		fleet_news(fleet, ["news", "ZielGes"], "escrd05", "")
		_news_port(fleet, dest)
	elif dest != "" and not port.is_empty() and harbor_full(fleet, dest):
		fleet["port_id"] = ""
		fleet["entry_refused"] = dest
		fleet["refuse_reason"] = "full"
		fleet_news(fleet, ["news", "ZielVoll"], "escrd07", "")
	elif dest != "" and not port.is_empty() and not (harbor_due(fleet, port) <= gold if lie else pay_harbor_due(fleet, port)):
		fleet["port_id"] = ""
		fleet["entry_refused"] = dest
		fleet["refuse_reason"] = "fee"
		fleet_news(fleet, ["news", "ZielGeb"], "escrd06", "")
	elif dest == "":
		fleet["port_id"] = ""
		fleet_news(fleet, ["news", "ZielSee"], "escrd08", "")
	elif lie:
		fleet["port_id"] = ""
		fleet_news(fleet, ["news", "ZielBef"], "escrd04", "")
		_news_port(fleet, dest)
		_sight_ports(fleet)
	else:
		fleet["port_id"] = dest
		# FUN_000a8d00: the counter +0x24f starts again on berthing.
		fleet["week_steps"] = Balance.WEEK_STEPS
		if dest != "":
			var _harbor_name := str(port.get("name", "the harbor"))
			if entering:
				fleet_news(fleet, ["news", "ImHafen"], "escrd09", "")
			else:
				# Seen on the real game: until it goes in (dock) the fleet stands on the port's
				# point, with the harbor symbol and, at a port without peace, the sword lit. A fleet
				# under an order lies on the point (lie) and goes in on the next move.
				if int(fleet.get("task", 0)) <= 0:
					fleet["at_gate"] = true
				# HafenErreicht holds it back when it comes to be shown (note_dropped, 0xc1d2f).
				fleet_news(fleet, ["news", "ZielBef"], "escrd04", "")
				_news_port(fleet, dest)
			_sight_ports(fleet)
			if not bool(fleet.get("at_gate", false)):
				missions.on_arrival(self, str(fleet["id"]), dest)
				cash_chests(fleet)
	fleet["dest_id"] = ""
	fleet["lane"] = []
	fleet["segment"] = 0
	fleet["segment_progress"] = 0.0
	fleet["wind"] = 1.0


## 1.3 0x8dde3..0x8debb, in the arrival's berth branch after the order's check (0x9bed0, so an
## order's Schatz delivered here is taken first): a fleet under a fleet order (+0x253, "task",
## tested at 0x8ddd5) cashes every ship's object of kind 1 with a count, count x 10000 to its
## nation's gold (held to 0..99999999 by 0x843e0) and booked by 0x17f70 as [Einnahmen Schatz], and
## the cell is cleared. A fleet sailed by hand keeps its chests; it sells them in a kontor's Market
## (Commands.SellChests). The chests' nation (+0xb) is not tested. A computer's fleet cashes them
## the same way when it berths (FleetAI.cash_chests, issue #55). Returns the gold.
func cash_chests(fleet: Dictionary) -> int:
	if int(fleet.get("task", 0)) <= 0:
		return 0
	var worth := take_chests(fleet)
	if worth > 0:
		earn_treasure(worth)
	return worth


## The walk of 0x8de58..0x8debb: every ship's chests (kind 1, a count above 0) come off, and the
## worth is count x 10000 each.
func take_chests(fleet: Dictionary) -> int:
	var worth := 0
	for ship: Dictionary in fleet.get("ships", []):
		if Missions.object_kind(ship) == "schatz" and Missions.object_count(ship) > 0:
			worth += Missions.object_count(ship) * Balance.CHEST_WORTH
			Missions.drop_object(ship)
	return worth


## The treasure's gold for the chair (0x17f70 into +0x1e90, [Einnahmen Schatz]), the gold held to
## 0..99999999 (0x843e0).
func earn_treasure(worth: int) -> void:
	var room := maxi(0, GOLD_HELD - gold)
	earn("treasure", mini(worth, room))


## FUN_000a8be0, for a fleet that is not berthed: a harbor the nation does not
## know comes into sight when FUN_0010add0, the larger of |dx| and |dy|, from the
## fleet to the harbor's map cell center (cell * 8 + 4) is LOOKOUT_RANGE or less.
func _sight_ports(fleet: Dictionary) -> void:
	if not outfitting:
		return
	var at := fleet_position(fleet)
	var berth := str(fleet.get("port_id", ""))
	if berth != "" and berth not in discovered:
		discovered.append(berth)
	for port in ports:
		var spot: Vector2 = port["map"]
		if maxf(absf(at.x - spot.x), absf(at.y - spot.y)) > LOOKOUT_RANGE:
			continue
		var port_id := str(port["id"])
		if port_id not in discovered:
			discovered.append(port_id)
			if first_to_find(port_id):
				discovery_bonus += Balance.DISCOVERY_BONUS
			if port_id == str(fleet.get("dest_id", "")) or port_id == str(fleet.get("port_id", "")):
				continue
			# 1.3 0x8dc8b: kind 3, the fleet's news with the port and its town kind (0x79f60's board).
			fleet_board(fleet, ["news", "HafeninSicht", ["port", port_id]], "good", "escrc0%d" % (town_kind(port) + 1), 3)


## FUN_000d7540 (1.3 0x166f0): the local wind's strength. See local_wind.
func local_wind_strength(at: Vector2) -> int:
	return local_wind(at).y


## 0x16604's cases in 0x16630: the cell beside a point in each wind direction, as (dx, dy).
const WIND_SIDE: Array[Vector2i] = [Vector2i(0, 1), Vector2i(-1, 1), Vector2i(-1, 0), Vector2i(-1, -1), Vector2i(0, -1), Vector2i(1, -1), Vector2i(1, 0), Vector2i(1, 1)]


## FUN_000d7540 (1.3 0x166f0): the wind at a point, as (direction, strength). The cell's current
## (strength 8, none when the grid holds 8) and the global wind are averaged as vectors, each
## axis >> 1. The direction is 0x16590's sectors (Balance.wind_sector), in the wind_vector
## convention (0 = +y, 2 = +x); the strength is the length, chopped (0x167d5, 0x938a0), +6 in the
## storm zone and -3 in the calm zone; then -2 when the cell beside it in the wind's direction is
## land or off the chart (0x16630), else +3 with no land or edge within two cells (0x13d60).
## Held to 3..13 before month 12 or without the storm option (from level 2, 0x1a74ad), else
## 0..16 (0x168a7..0x168ed). A global wind of 32 or more is (0, 16), one below 0 is (0, 0).
## Read in 1.3 on 2026-12-18; the remake had rounded the length, taken the nearest of eight
## directions, and had no land, open sea or bounds.
func local_wind(at: Vector2) -> Vector2i:
	if wind_strength >= 32:
		return Vector2i(0, 16)
	if wind_strength < 0:
		return Vector2i(0, 0)
	var cell := Vector2i(floori(at.x / sea_cell), floori(at.y / sea_cell))
	var flow := 8
	if currents != "" and cell.x >= 0 and cell.y >= 0 and cell.x < sea_cols and cell.y < sea_rows:
		flow = int(currents[cell.y * sea_cols + cell.x])
	var here := Vector2i.ZERO if flow == 8 else Balance.wind_vector(flow, 8)
	var sum := here + Balance.wind_vector(wind_dir, wind_strength)
	var x := sum.x >> 1
	var y := sum.y >> 1
	var direction := Balance.wind_sector(x, y)
	var strength := int(sqrt(float(x * x + y * y)))
	if Balance.in_weather_zone(storm_zone, cell):
		strength += 6
	if Balance.in_weather_zone(calm_zone, cell):
		strength -= 3
	if sea_mask != "":
		if _wind_land(cell + WIND_SIDE[direction]):
			strength -= 2
		elif _open_water(cell):
			strength += 3
	if price_word < 12 or difficulty < Balance.STORM_LEVEL:
		return Vector2i(direction, clampi(strength, 3, 13))
	return Vector2i(direction, clampi(strength, 0, 16))


## 0x166b0: land (bit 0 of the mask) or off the chart.
func _wind_land(cell: Vector2i) -> bool:
	if cell.x < 0 or cell.y < 0 or cell.x >= sea_cols or cell.y >= sea_rows:
		return true
	return sea_mask[cell.y * sea_cols + cell.x] != "1"


## 0x13d60: no land or edge in the 5 x 5 cells round a point.
func _open_water(cell: Vector2i) -> bool:
	for dx in range(-2, 3):
		for dy in range(-2, 3):
			if _wind_land(cell + Vector2i(dx, dy)):
				return false
	return true


## The storm byte and FUN_0012dfc0 for one step at sea. The step takes its share
## of the round's 64 phase steps.
## FUN_000a8d00 on each step: the storm byte +0x24d and its news. The damage is FUN_0012dfc0,
## once a week in fleet_week.
func _weather_step(fleet: Dictionary, human := true) -> void:
	if not outfitting:
		return
	if difficulty < Balance.STORM_LEVEL or local_wind_strength(fleet_position(fleet)) < Balance.STORM_STRENGTH:
		fleet["storm"] = false
		return
	var _fleet_name := str(fleet.get("name", "The fleet"))
	if not bool(fleet.get("storm", false)):
		fleet["storm"] = true
		if human:
			fleet_news(fleet, ["news", "Sturm"], "escrd13")


## Phase 2 of FUN_000ab095: each step takes one off the fleet's counter +0x24f (FUN_000d6600).
## At 0 it goes back to 16 and FUN_000a9460 runs, so a fleet's week is 16 of the round's 64
## steps, and with 62 sailing steps a round the week drifts through the rounds. That is the week of the handbook's man-weeks and of the
## harbor fee "pro Schiff und Woche". The news is for a human's fleets only.
func ship_step(fleet: Dictionary, human := false) -> void:
	if not outfitting:
		return
	var left := int(fleet.get("week_steps", Balance.WEEK_STEPS)) - 1
	if left >= 1:
		fleet["week_steps"] = left
		return
	fleet["week_steps"] = Balance.WEEK_STEPS
	fleet_week(fleet, human)


## FUN_000a9460, one fleet week, and FUN_0012e180 after it. For each ship: repair, hunger, the crew, morale, and the storm. Each can lose the ship, with
## its own news. The warnings come on a change only, once for the fleet.
func fleet_week(fleet: Dictionary, human := false) -> void:
	if not human:
		_drop_wrecks(fleet)
	var berth := port_by_id(str(fleet.get("port_id", "")))
	var at_sea := berth.is_empty()
	var name_text := str(fleet.get("name", "The fleet"))
	var ticks := route_ticks(fleet)
	var plundered := false
	var short_food := false
	var short_crew := false
	var low_morale := false
	for ship in (fleet["ships"] as Array).duplicate():
		if not ship.has("crew"):
			continue
		var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
		var crew_min := int(spec.get("crew_min", 0))
		var was_short: bool = Balance.timed(int(ship.get("crew", 0)) * 5) >= int(ship.get("provisions", 0)) and ticks >= Balance.FOOD_WARN_TICKS
		var was_undermanned := int(ship.get("crew", 0)) < crew_min
		var was_restless := int(ship.get("morale", 0)) > Balance.MORALE_WARN
		_repair_step(ship, berth)
		_leak_spoil(ship)
		var news := ""
		var film := ""
		if at_sea:
			var fed := _hunger_step(fleet, ship)
			if fed == Balance.HUNGER_LOST:
				# Kind 0x13; its first help [Verhungern1] comes after the board (0xd5ee1,
				# Game._after_fleet_board), so a dropped news gives none.
				news = "VVerpflegung"
				film = "escrb03"
			else:
				plundered = plundered or fed == Balance.HUNGER_PLUNDER
				var crew := int(ship.get("crew", 0))
				if not was_short and crew > 0 and int(ship.get("provisions", 0)) <= Balance.timed(crew * 5) and (ticks >= Balance.FOOD_WARN_TICKS or str(fleet.get("dest_id", "")) == ""):
					short_food = true
				if _crew_step(ship, spec):
					news = "VBesatzung"
					film = "escrb03"
				elif not was_undermanned and int(ship.get("crew", 0)) < crew_min:
					short_crew = true
		if news == "":
			if _morale_step(fleet, ship, not at_sea):
				news = "VMoral"
				film = "escrb04"
			elif not was_restless and int(ship.get("morale", 0)) > Balance.MORALE_WARN:
				# 1.3 0x8e593..0x8e5a8: the flag at every level; only its news waits on the
				# mutiny option (0x8e6a7, byte 0x1a74ae, the remake's level 3).
				low_morale = true
		if news == "" and at_sea and bool(fleet.get("storm", false)):
			if _storm_step(ship):
				news = "VSturm"
				film = "escrb02"
			elif not was_undermanned and int(ship.get("crew", 0)) < crew_min:
				# 1.3 0x8e5d8..0x8e5ec: men lost to the storm can set the short-crew flag too.
				short_crew = true
		if news != "":
			(fleet["ships"] as Array).erase(ship)
			if human:
				fleet_board(fleet, ["news", news], "bad", film, SHIP_LOSS_CODES[news], name_text)
	if human:
		if plundered:
			# 1.3 0x8e686: kind 0x1a when the goods changed (0x14a70), else 0x12 below.
			fleet_board(fleet, ["news", "WarenPluendern"], "bad", "escrb06", 0x1a, name_text)
		elif short_food:
			fleet_news(fleet, ["news", "Verpflegung"], "escrd15")
		if short_crew:
			fleet_news(fleet, ["news", "Besatzung"], "escrd14")
		if low_morale and difficulty >= Balance.MUTINY_LEVEL:
			fleet_news(fleet, ["news", "Moral"], "escrd17")
	# FUN_001038e0: a warned fleet with an order, or a computer's, gives up its route when it
	# needs care. A human's fleet with no order keeps sailing. 1.3 0x8e6f8 shares the fleet out
	# first (0xdbd80, 1.0 FUN_00117580: only with more than one ship), so the care test reads the
	# pooled stores and men.
	var warned := at_sea and (short_food or short_crew or low_morale) and (not human or int(fleet.get("task", 0)) > 0)
	if warned and (fleet["ships"] as Array).size() > 1:
		FleetAI.share_out(self, fleet)
	if warned and fleet_needs_care(fleet):
		fleet["anchor"] = fleet_position(fleet)
		fleet["dest_id"] = ""
		fleet["lane"] = []
		fleet["segment"] = 0
		fleet["segment_progress"] = 0.0
	if human:
		if not at_sea and not (fleet["ships"] as Array).is_empty() and not pay_harbor_due(fleet, berth):
			fleet["port_id"] = ""
			fleet["anchor"] = berth.get("water", Vector2.ZERO)
			fleet_news(fleet, ["news", "Gebuehr"], "escrd19")
	elif not at_sea and not (fleet["ships"] as Array).is_empty():
		computer_harbor_fee(fleet, berth)
		if str(fleet.get("port_id", "")) == "":
			fleet["anchor"] = berth.get("water", Vector2.ZERO)


## FUN_001038e0 (1.3 0xd63f0): under chop(TimeFact x 6.0) weeks of stores (0xd63fa..0xd6416,
## 0x15530: the fleet's stores / men, 0 with no stores, 99 with no men), or any ship under 4/3 of
## its least crew, with morale past 79, damage past 50, or leaks at half the limit.
func fleet_needs_care(fleet: Dictionary) -> bool:
	var hands := 0
	var food := 0
	for ship in fleet.get("ships", []):
		hands += int(ship.get("crew", 0))
		food += int(ship.get("provisions", 0))
	var weeks := 0 if food <= 0 else (99 if hands <= 0 else mini(food / hands, 99))
	if weeks < int(Balance.time_fact * 6.0):
		return true
	for ship in fleet.get("ships", []):
		var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
		if int(ship.get("crew", 0)) < int(spec.get("crew_min", 0)) * 4 / 3 or int(ship.get("morale", 0)) > Balance.MORALE_WARN or int(ship.get("damage", 0)) > 50:
			return true
		if int(ship.get("leaks", 0)) >= int(spec.get("leak_max", 2)) >> 1:
			return true
	return false


## FUN_001175d0 (1.3 0xdbdd0), before a computer fleet's week (0x8e77c), only when a ship has no
## speed (the fleet's slowest, 0x9a450, is 0): the ships with none (0x9a2e0, the pace / 10) are
## marked first, the fleet's men, stores, shot and goods are pooled (0xeb890, 0xeb8c0), the marked
## ships are cast off while more than one is left, and the pool is dealt to the rest (0xeb980,
## 0xeb9b0). The remake had pooled only the crew, by least crew, and marked after.
func _drop_wrecks(fleet: Dictionary) -> void:
	var fleet_ships: Array = fleet.get("ships", [])
	if fleet_ships.is_empty():
		return
	var wrecks: Array = fleet_ships.filter(func(ship: Dictionary) -> bool: return _no_speed(ship))
	if wrecks.is_empty():
		return
	var pool := FleetAI.take_pool(fleet_ships)
	for ship in wrecks:
		if fleet_ships.size() > 1:
			fleet_ships.erase(ship)
	FleetAI.deal_pool(self, fleet_ships, pool)


## 0x9a300's zero: under the least crew, leaks at the hull's limit, or damage 100. Every other
## pace is at least 16 tenths, so 0x9a2e0's pace / 10 is 0 only here.
func _no_speed(ship: Dictionary) -> bool:
	var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
	return int(ship.get("crew", 0)) < int(spec.get("crew_min", 1)) or int(ship.get("leaks", 0)) >= int(spec.get("leak_max", 1)) or int(ship.get("damage", 0)) >= 100


## FUN_000d0f10: what is left of the route, 5 a cell straight and 7 on the diagonal. The remake
## takes the lane's length, 5 a cell.
func route_ticks(fleet: Dictionary) -> int:
	return maxi(0, lane_moves(fleet.get("lane", []), int(fleet.get("segment", 0))) - int(fleet.get("segment_progress", 0)))


## FUN_000d0f10: the moves along a lane from one of its legs.
func lane_moves(points: Array, segment := 0) -> int:
	var total := 0
	for index in range(segment, points.size() - 1):
		total += _segment_moves(points[index], points[index + 1])
	return total


## FUN_0012d2f0, at sea. The crew eats crew man-weeks. When that is more than is left, the
## provisions go to 0 and the crew breaks open one load of food from the holds for 750
## ([WarenPluendern], the 0x1a news). Without food, FUN_00140d70 shares out what the fleet
## has. With nothing there either, those who could eat stay alive, and with none of them
## the ship is lost ([VVerpflegung]).
func _hunger_step(fleet: Dictionary, ship: Dictionary) -> int:
	if not ship.has("provisions"):
		return Balance.HUNGER_FED
	var had := int(ship.get("provisions", 0))
	# 0x9869f: a crew's week eats its number × TimeFact.
	var left := had - Balance.timed(int(ship.get("crew", 0)))
	if left >= 0:
		ship["provisions"] = left
		return Balance.HUNGER_FED
	ship["provisions"] = 0
	var cargo: Dictionary = ship.get("cargo", {})
	for good_id in cargo.keys():
		if is_food(good_id) and int(cargo[good_id]) > 0:
			cargo[good_id] = int(cargo[good_id]) - 1
			if int(cargo[good_id]) <= 0:
				cargo.erase(good_id)
			ship["provisions"] = Balance.PLUNDER_PROVISIONS
			return Balance.HUNGER_PLUNDER
	_share_provisions(fleet)
	if int(ship.get("provisions", 0)) > 0:
		return Balance.HUNGER_FED
	# 1.3 0x98791..0x987af: the crew less what it could not eat, crew + provisions - chop(crew x
	# TimeFact), which at TimeFact 1 is the provisions.
	var fed_crew := int(ship.get("crew", 0)) + left
	if fed_crew <= 0:
		return Balance.HUNGER_LOST
	ship["crew"] = fed_crew
	return Balance.HUNGER_FED


## 1.3 0x128b0: a good a starving crew can eat, Food = 1 in the map's goods INI (Mat on the usual
## maps; fish, Mat and the fifteenth on Østersjøen). A good saved without the flag is Mat's frame.
func is_food(good_id: String) -> bool:
	var good: Dictionary = goods.get(good_id, {})
	return bool(good.get("food", int(good.get("frame", 0)) == Balance.FOOD_FRAME))


## FUN_00140d70 (1.3 0x9877d calls 0xec560 with no pool): every ship gives in its stores and the
## stock deal shares them back by men (FleetAI.spread); what no ship takes is lost.
func _share_provisions(fleet: Dictionary) -> void:
	var fed: Array = (fleet.get("ships", []) as Array).filter(func(ship: Dictionary) -> bool: return ship.has("provisions"))
	if not fed.is_empty():
		FleetAI.spread(self, fed, "provisions")


## FUN_0012d430, at sea. Above the least crew, sickness: with rate = crew x 0x193a14[level] / 3,
## 1..5 men die on random(10000) < rate, held to least..most. At the least crew or under it,
## a fifth goes each week, and with none left the ship is lost ([VBesatzung]).
func _crew_step(ship: Dictionary, spec: Dictionary) -> bool:
	var crew := int(ship.get("crew", 0))
	var crew_min := int(spec.get("crew_min", 0))
	if crew <= crew_min:
		ship["crew"] = crew * 4 / 5
	else:
		# 0x98822 in 1.3: × TimeFact × 0.33 (0x16c750), chopped (0x98843, 0x938a0), where 1.0
		# divided by 3. In whole numbers at TimeFact 1, as the x87's longer product never falls
		# under the whole number that 0.33's double just exceeds.
		var rate := crew_loss_rate(crew)
		var loss := 0
		if rate > 10000:
			loss = _roll(rate / 100 * 2) / 100
		elif _roll(10000) < rate:
			loss = _roll(5) + 1
		if loss > 0:
			var most := Balance.crew_limit(str(ship.get("type", "")), int(ship.get("sail", 0)))
			ship["crew"] = clampi(crew - loss, crew_min, maxi(crew_min, most))
	return int(ship.get("crew", 0)) <= 0


## 1.3 0x98822: the sickness rate, crew x 0x15eacc[level] x TimeFact x 0.33, chopped.
func crew_loss_rate(crew: int) -> int:
	var weighted := crew * Balance.CREW_LOSS_BY_LEVEL[clampi(difficulty, 0, 4)]
	if Balance.time_fact == 1.0:
		return weighted * 33 / 100
	return int(weighted * Balance.time_fact * Balance.CREW_LOSS_SHARE + 1e-9)


## FUN_0012dd20: the crew's morale +2 falls by 7 a week in port and rises by 1 at sea, and
## high is bad. At 99, from level 3 (the option byte 0x213186), the crew mutinies: the ship goes to the
## pirates, when they are in the game, and is lost to its owner either way ([VMoral]).
func _morale_step(fleet: Dictionary, ship: Dictionary, in_port: bool) -> bool:
	var morale := maxi(0, int(ship.get("morale", 0)) - (7 if in_port else -1))
	if morale < 99:
		ship["morale"] = morale
		return false
	if difficulty < Balance.MUTINY_LEVEL:
		return false
	FleetAI.take_mutineers(self, fleet, ship)
	return true


## FUN_0012d650 (1.3 0x98a00), one repair step. Nothing at damage 100 or more (0x98a66), not
## even a leak. Damage +0x21 d falls by d x 24 / 100 + 1 in a port with a yard, d x 16 / 100 + 1
## in one without; a leak is mended on random(90) < 72 or < 32 (3 and 2 times the rate,
## 0x98ac6..0x98ae1, 0x98b11..0x98b23). At sea, with crew above the least: d > 20 mends
## clamp(d x 8 / 100 - (most crew / spare hands) / 4, 1, 6), else 1 on random(100) < 15, and a
## leak on random(80) < 8. The rates 8, 16, 24 are chop(RealFact x 8, 16, 24), and no map sets
## RealFact (notes/ghidra/norwegian.md).
## In HDM.EXE the phase step (0xa94d9) passes the ship pointer where FUN_0012d650 wants a
## count under 100 (the yard board's estimate FUN_0012d810 passes its step), so as
## written it returns at once; the remake runs it, or no ship would ever mend.
func _repair_step(ship: Dictionary, berth: Dictionary) -> void:
	var damage := int(ship.get("damage", 0))
	var leaks := int(ship.get("leaks", 0))
	if damage >= 100 or (damage <= 0 and leaks <= 0):
		return
	var mend := 0
	var patch := 0
	if not berth.is_empty():
		var yard := bool(berth.get("has_shipyard", false))
		mend = damage * (24 if yard else 16) / 100 + 1
		patch = 1 if _roll(90) < (72 if yard else 32) else 0
	else:
		var spare := int(ship.get("crew", 0)) - Balance.crew_floor(str(ship.get("type", "")))
		if spare > 0:
			if damage > 20:
				var most := Balance.crew_limit(str(ship.get("type", "")), int(ship.get("sail", 0)))
				mend = clampi(damage * 8 / 100 - (most / spare >> 2), 1, 6)
			else:
				mend = 1 if _roll(100) < 15 else 0
			patch = 1 if _roll(80) < 8 else 0
	var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
	ship["damage"] = clampi(damage - mend, 0, 100)
	ship["leaks"] = clampi(leaks - patch, 0, int(spec.get("leak_max", 1)))


## 1.3 0x993b0 (called at 0x8e446, in port too): on random(4) == 0 each hold loses
## random(leaks) x random(2) loads, and one at 0 or less is emptied (0x993c1..0x99404). Both
## losses are drawn before either is taken. 1.0's FUN_0012e0c0 drew random(1), so never. The
## original's two holds are the ship's cargo entries here.
func _leak_spoil(ship: Dictionary) -> void:
	if _roll(4) != 0:
		return
	var cargo: Dictionary = ship.get("cargo", {})
	var leaks := int(ship.get("leaks", 0))
	var losses: Array[int] = []
	for _good in cargo.keys():
		losses.append(_roll(leaks) * _roll(2))
	var index := 0
	for good_id in cargo.keys():
		var left := int(cargo[good_id]) - losses[index]
		index += 1
		if left <= 0:
			cargo.erase(good_id)
		else:
			cargo[good_id] = left


## One step of FUN_0012dfc0. Returns true when the ship goes down.
func _storm_step(ship: Dictionary) -> bool:
	var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
	var down := false
	var damage := int(ship.get("damage", 0)) + rng.randi_range(0, Balance.STORM_DAMAGE_ROLL - 1)
	if damage > 100:
		down = true
	ship["damage"] = clampi(damage, 0, 100)
	var leaks := int(ship.get("leaks", 0)) + (1 if rng.randi_range(0, Balance.STORM_LEAK_ROLL - 1) == 0 else 0)
	var leak_max := int(spec.get("leak_max", 0))
	if leak_max > 0 and leaks >= leak_max:
		down = true
	ship["leaks"] = leaks
	var crew := int(ship.get("crew", 0)) - rng.randi_range(0, Balance.STORM_CREW_ROLL - 1)
	if crew <= 0:
		down = true
	ship["crew"] = maxi(0, crew)
	return down


## FUN_000d78e0 on the month change, for a chart map (byte 0x1e7425 is 0).
func roll_wind() -> void:
	wind_strength = rng.randi_range(0, 7) + 6
	storm_zone = rng.randi_range(0, 11)
	calm_zone = rng.randi_range(0, 11)
	wind_dir = posmod(wind_dir + rng.randi_range(0, 4) - 2, 8)


func _hull_index(ship_type: String) -> int:
	match ship_type:
		"corvette":
			return 1
		"frigate":
			return 2
		"fluyt":
			return 3
		"galleon":
			return 4
		_:
			return 0


## A battle the player is in: queued for the pre-battle screen, or fought at once.
func call_battle(entry: Dictionary) -> BattleSim:
	if battle_screens and involves_player(entry):
		pending_battles.append(entry)
		reports.append({"title": "Battle", "body": battle_summary(entry), "battle": entry})
		return null
	return fight_battle(entry)


## A battle shown on the screen: one side's nation is a human's (1.3 0x48f57 -> FUN_000559c0, 1.0
## 0x2828b: the human byte +0x3034 of the two side nations). Any other fight runs unseen. A hired
## captain fights for the pirates' nation (0x12b61..0x12bcc passes the fleet's own), so its
## fights are unseen too, and its master only hears of them ([Piratengefecht1/2]).
func involves_player(entry: Dictionary) -> bool:
	var port: Dictionary = entry.get("port", {})
	for owner in [str(entry.get("owner", "")), str(entry.get("target_owner", "")), str(port.get("owner", ""))]:
		if owner == "player" or (owner != "" and owner != "neutral" and Seats.parked(self, owner)):
			return true
	return false


## FUN_00012cb0 with a human attacker: the player's own war or privateer fleet only reports it
## is ready to attack (codes 0xc and 0xd, NEWS.TXT [FlottenAngriff] / [HafenAngriff]) and returns 0.
## The player attacks with the sword on the fleet's board (handbook 2, "Erobern", "Kapern"), and a
## fleet left alone looks for another target, so this one is passed over. FUN_0009bd40 keeps one
## waiting news for the fleet.
func offer_attack(entry: Dictionary) -> void:
	var fleet: Dictionary = entry["fleet"]
	var film := "escrd12" if entry.has("port") else "escrd11"
	fleet["declined"] = str(entry["port"].get("id", "")) if entry.has("port") else str(entry["target"].get("id", ""))
	for report: Dictionary in reports:
		if report.get("film", "") == film and report.get("fleet_id", "") == str(fleet.get("id", "")):
			return
	fleet_news(fleet, ["news", "HafenAngriff" if entry.has("port") else "FlottenAngriff"], film, "")
	# 0xc1ded, 0xc1e0a: the news's second object is the target, a fleet for code 0xc and a port for
	# 0xd, and the card opens with it in its lookout (Game._present_report, FleetCard.look_at).
	if not reports.is_empty() and str(reports.back().get("fleet_id", "")) == str(fleet.get("id", "")):
		reports.back()["second"] = {"port": str(entry["port"].get("id", ""))} if entry.has("port") \
			else {"fleet": str(entry["target"].get("id", ""))}


## The battle and its outcome (FUN_00026940 / FUN_00026ab0, then FUN_00029450), with a
## report of the result. The unseen engine fights it at once.
func fight_battle(entry: Dictionary) -> BattleSim:
	var battle := begin_battle(entry)
	battle.run()
	finish_battle(entry, battle)
	return battle


## The battle placed on its field and not yet fought. The visible battle steps it and then
## calls finish_battle.
func begin_battle(entry: Dictionary) -> BattleSim:
	pending_battles.erase(entry)
	var fleet: Dictionary = entry["fleet"]
	var owner := str(entry["owner"])
	if entry.has("port"):
		var port: Dictionary = entry["port"]
		var held_by := str(port.get("owner", "neutral"))
		entry["port_owner"] = held_by
		entry["no_fort"] = int(port.get("fort_level", 0)) <= 0
		var battle := BattleSim.setup(self, fleet, owner, {}, held_by, port)
		battle.entry = entry
		# The human chooses on the battle screen; a computer owner at once.
		if (held_by != "player" and not Seats.parked(self, held_by)) or not battle_screens:
			battle.guard_chosen = true
			var guard := FleetAI.best_defender(self, port, held_by)
			if not guard.is_empty():
				defend_port(entry, battle, guard)
				entry["defended"] = true
		return battle
	fleet["pos"] = fleet_position(fleet)
	entry["target_ships"] = (entry["target"].get("ships", []) as Array).size()
	var fight := BattleSim.setup(self, fleet, owner, entry["target"], str(entry["target_owner"]), {})
	fight.entry = entry
	return fight


## FUN_0002dcb0: the fleet defends the port. From here on it is a fleet battle, and the
## port itself is not at stake; the attacker may come again.
func defend_port(entry: Dictionary, battle: BattleSim, guard: Dictionary) -> void:
	battle.set_defender(guard)
	entry["defended_port"] = entry["port"]
	entry.erase("port")
	entry["target"] = guard
	entry["target_owner"] = battle.defender


## A pending battle as plain data (notes/multiplayer.md, step 5): its fleets and port by their
## ids, for a world that crosses the wire, which keeps no battle (SaveGame.state_of).
func battle_ids(entry: Dictionary) -> Dictionary:
	var ids := {"owner": str(entry.get("owner", "")), "fleet": str((entry.get("fleet", {}) as Dictionary).get("id", ""))}
	if entry.has("port"):
		ids["port"] = str((entry["port"] as Dictionary).get("id", ""))
	if entry.has("target"):
		ids["target"] = str((entry["target"] as Dictionary).get("id", ""))
		ids["target_owner"] = str(entry.get("target_owner", ""))
	if entry.has("defended_port"):
		ids["defended_port"] = str((entry["defended_port"] as Dictionary).get("id", ""))
	for key in ["defended", "port_owner", "no_fort", "target_ships"]:
		if entry.has(key):
			ids[key] = entry[key]
	return ids


## The pending battle back from battle_ids in this world, or {} when its fleets or port are gone.
func battle_from_ids(ids: Variant) -> Dictionary:
	if not ids is Dictionary:
		return {}
	var owner := str(ids.get("owner", ""))
	var fleet := owner_fleet(owner, str(ids.get("fleet", "")))
	if fleet.is_empty():
		return {}
	var entry := {"owner": owner, "fleet": fleet}
	if ids.has("port"):
		entry["port"] = port_by_id(str(ids["port"]))
		if (entry["port"] as Dictionary).is_empty():
			return {}
	if ids.has("target"):
		entry["target_owner"] = str(ids.get("target_owner", ""))
		entry["target"] = owner_fleet(str(entry["target_owner"]), str(ids["target"]))
		if (entry["target"] as Dictionary).is_empty():
			return {}
	if not entry.has("port") and not entry.has("target"):
		return {}
	if ids.has("defended_port"):
		entry["defended_port"] = port_by_id(str(ids["defended_port"]))
	for key in ["defended", "port_owner", "no_fort", "target_ships"]:
		if ids.has(key):
			entry[key] = ids[key]
	return entry


## A fleet of an owner by its id: the seated human's own, or a nation's or the pirates'.
func owner_fleet(owner: String, fleet_id: String) -> Dictionary:
	var list: Array = fleets
	if owner == Planner.PIRATES:
		list = FleetAI.nation_fleets(pirates)
	elif owner != "player":
		if not nations.has(owner):
			return {}
		list = FleetAI.nation_fleets(nations[owner])
	for fleet: Dictionary in list:
		if str(fleet.get("id", "")) == fleet_id:
			return fleet
	return {}


## FUN_00029450 after the fight, the fleets stopped where they are, and the report. The
## visible battle shows its own results screen instead, and the transfer with the prize.
func finish_battle(entry: Dictionary, battle: BattleSim, report := true) -> void:
	var fleet: Dictionary = entry["fleet"]
	var owner := str(entry["owner"])
	BattleOutcome.apply(self, battle)
	if report:
		Achievements.fought(self, battle)
	if entry.has("port"):
		fleet["attacked"] = 2 if BattleSim.fort_beaten(entry["port"]) != 0 else 1
	else:
		var target: Dictionary = entry["target"]
		for side in [fleet, target]:
			if str(side.get("port_id", "")) == "":
				side["anchor"] = fleet_position(side)
				side["dest_id"] = ""
				side["lane"] = []
	# FUN_00012af0 (1.3 0xe3ad6 to 0x9ba40): after a computer's fight with a fleet, a target that
	# lost no ship is marked against this attacker, which does not attack it again.
	if not entry.has("port") and entry.has("target_ships") and owner != "player":
		var target_left := (entry["target"].get("ships", []) as Array).size()
		if target_left == int(entry["target_ships"]):
			var key := attack_mark_key(fleet, str(entry["target_owner"]), entry["target"])
			attack_marks[key] = int(attack_marks.get(key, 0)) + 1
	# 0xa2eaf, 0xa2fe2: after the attack the order is checked (events 3 and 4), so a won harbor
	# or a sunk prey ends it at once.
	missions.check_after_battle(self)
	# 0x2a4xx: a captain who fought its own master goes free (+0x256 = 4).
	var other_side: Dictionary = entry.get("target", {})
	if str(fleet.get("master", "")) == str(entry.get("target_owner", "?")) or str(other_side.get("master", "")) == owner:
		fleet.erase("master")
		other_side.erase("master")
	if entry.has("port"):
		_book_fort(owner, str(entry.get("port_owner", "")), Planner.fort_value(self, entry["port"]), battle.fort_worth)
	# [Piratengefecht1] / [Piratengefecht2]: the master hears of a hired captain's battles.
	if str(fleet.get("master", "")) == "player":
		var fought: Array = ["news", "Piratengefecht1", fleet_said(fleet), ["port", str(entry["port"].get("id", ""))]] if entry.has("port") else ["news", "Piratengefecht2", fleet_said(fleet)]
		post_report(fleet_said(fleet), fought, "", "escra09", fleet_position(fleet))
	if report and prize_fleet_id != "":
		BattleOutcome.close_prize(self, true)
	if report and (owner == "player" or str(entry.get("target_owner", "")) == "player" or str(entry.get("port_owner", "")) == "player"):
		post_report("Battle", battle_result(entry, battle))


## The original's index is attacker fleet slot × 100 + target nation × 20 + target fleet slot; the
## attacker's nation is not in it. The remake keys by fleet id, which stands in for the slot.
func attack_mark_key(attacker: Dictionary, target_owner: String, target: Dictionary) -> String:
	return "%s|%d|%s" % [str(attacker.get("id", "")), Balance.nation_index(target_owner), str(target.get("id", ""))]


## FUN_00039100, categories 1 and 7: what a fort lost in a battle.
func _book_fort(attacker: String, defender: String, after: int, before: int) -> void:
	var lost := before - after
	if lost <= 0:
		return
	for side in [[attacker, "forts_won"], [defender, "forts_lost"]]:
		var entry: Dictionary = war_record.get(side[0], {})
		war_record[side[0]] = entry
		entry[side[1]] = int(entry.get(side[1], 0)) + lost


## A country's name in the books.
func owner_name(owner: String) -> String:
	if owner == "player":
		return GameText.ui("We")
	if owner == Planner.PIRATES:
		return GameText.ui("Pirates")
	return _nation_title(owner)


## The harbor of the InHafen symbol, for a fleet at sea: one on the fleet's very point, as the
## lookout takes it (_on_point). Read 2026-12-18: the card's harbor (1.0 0x1d63cc, 1.3 0x383f34)
## is the view's second object, the one the lookout shows (1.0 FUN_000a0370, FUN_000a3010 with
## FUN_0010de50), and Ankern goes in only with that harbor, out of a berth (+0x24c clear), and
## where the port allows the fleet (1.0 0xa3210, 1.3 0xf4de0 with 0x9aa50). A berthed fleet's
## harbor is the map's cell table at its cell (1.0 FUN_0010c5c0, 1.3 0x9a800), which Ankern
## never enters. The remake had taken any harbor within 8 pixels of the water spot.
func port_near_fleet(fleet: Dictionary) -> String:
	if fleet.is_empty() or str(fleet.get("port_id", "")) != "":
		return ""
	var point := point_of(fleet)
	for port in ports:
		if _on_point(port, point):
			return str(port["id"])
	return ""


## 0x9a800 (1.0 FUN_0010c5c0): a harbor on the fleet's cell, by cell and not by point; a berthed
## fleet lies in one. The lookout's sounds and bolts ask it (FleetView.show_view).
func harbor_on_cell(fleet: Dictionary) -> bool:
	if str(fleet.get("port_id", "")) != "":
		return true
	var cell := _sea_cell(fleet_position(fleet))
	for port in ports:
		if _sea_cell(Vector2(port.get("water", Vector2.ZERO))) == cell:
			return true
	return false


## FUN_0010cd30 for a harbor: its point (FUN_000d2560, the cell's centre) is the fleet's. The
## remake's fleets also stop on the port's own water spot, which counts as well.
func _on_point(port: Dictionary, point: Vector2i) -> bool:
	var water := Vector2(port.get("water", Vector2.ZERO))
	return Vector2i(water.floor()) == point or Vector2i(_cell_center(_sea_cell(water)).floor()) == point


## FUN_0010de50, what the fleet's lookout sees: harbors and fleets on its own point, the player's
## own among them, the fleet itself left out (FUN_0010d710).
func in_sight(fleet: Dictionary) -> Array:
	var seen: Array = []
	# 0xa8a50 and the real game: only a fleet at sea (+0x24c clear) looks out. In a berth the
	# lookout and the sword go grey.
	if str(fleet.get("port_id", "")) != "" and not bool(fleet.get("at_gate", false)):
		return seen
	var point := point_of(fleet)
	# FUN_0010de50 walks the objects (FUN_0010d030) for those FUN_0010cd30 puts on the fleet's very
	# point. A port's point is its cell's centre (FUN_000d2560); the remake's fleets also stop on the
	# port's own water spot, which counts as well. Seen on the real game: a fleet six pixels from a
	# hostile port has nothing in sight.
	var close := func(there: Vector2) -> bool: return Vector2i(there.floor()) == point
	# In the order the objects are walked (1.3 0x9ad20, from 0x9b0d0 and the lookout's 0x9b180 and
	# 0x9b220): the nation's own fleets by slot, then each other nation's, 0..4 with the pirates
	# last, then the harbors by number. The lookout shows the first as the card opens.
	# The player's own other fleets there count too (FUN_0010cd30 asks no owner), never as foes.
	for own in own_fleets_by_slot():
		if own != fleet and not (own.get("ships", []) as Array).is_empty() and close.call(fleet_position(own)):
			seen.append({"name": str(own.get("name", "")), "fleet": own, "owner": "player", "hostile": false})
	for owner in other_nations_in_order():
		for other in FleetAI.nation_fleets(pirates if owner == Planner.PIRATES else nations[owner]):
			if not (other.get("ships", []) as Array).is_empty() and close.call(fleet_position(other)):
				seen.append({"name": str(other.get("name", "")), "fleet": other, "owner": owner, "hostile": not Diplomacy.has(self, "player", "peace", owner)})
	for port in ports:
		var held_by := str(port.get("owner", ""))
		# FUN_0010cd30 asks no owner, so the player's own harbor is in sight too (never hostile).
		if _on_point(port, point):
			seen.append({"name": str(port.get("name", "")), "port": port, "owner": held_by, "hostile": held_by != "player" and not Diplomacy.has(self, "player", "peace", held_by)})
	return seen


## The player's fleets in slot order (fleet_letter), a fleet with no letter after them as made.
func own_fleets_by_slot() -> Array:
	var ordered := fleets.duplicate()
	var rank := func(fleet: Dictionary) -> int:
		var letter := fleet_letter(fleet)
		return letter if letter >= 0 else 100 + fleets.find(fleet)
	ordered.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return rank.call(a) < rank.call(b))
	return ordered


## The other nations with fleets, by number (0..4, the pirates 4), the player's own left out: the
## order 0x9ad20 walks them in after the nation's own.
func other_nations_in_order() -> Array:
	var owners: Array = nations.keys()
	owners.append(Planner.PIRATES)
	owners.sort_custom(func(a: String, b: String) -> bool: return Balance.nation_index(a) < Balance.nation_index(b))
	return owners


## A nation's name, the player's own included (Balance.nation_index gives the player's nation; this
## had said the English "our", which no language's sentence takes).
func _nation_title(owner: String) -> String:
	var index := Balance.nation_index(owner)
	if index >= 0 and index < Balance.nation_names.size():
		return str(Balance.nation_names[index])
	return owner.capitalize()


func battle_summary(entry: Dictionary) -> String:
	var who := _nation_title(str(entry["owner"]))
	if entry.has("port"):
		return GameText.ui("A %s war fleet attacks %s!") % [who, str(entry["port"].get("name", "the port"))]
	return GameText.ui("A %s war fleet attacks %s!") % [who, str(entry["target"].get("name", "our fleet"))]


## The result in GEFECHT.TXT's words, from the player's side, then the AUSWERTUNG: each of
## the player's ships with its state (erfolgreich, beschädigt, gesunken, demoralisiert,
## unterbesetzt, geflohen).
func battle_result(entry: Dictionary, battle: BattleSim) -> String:
	var won := battle.winner()
	var ours_attack := str(entry["owner"]) == "player"
	var lines: PackedStringArray = []
	if battle.result == BattleSim.TRUCE:
		lines.append("Both sides agreed to a truce.")
	elif won == "":
		lines.append("The battle could not be decided.")
	elif entry.has("port"):
		var port: Dictionary = entry["port"]
		if int(port.get("fort_level", 0)) <= 0 and won == str(entry["owner"]):
			lines.append("With no fort, the townspeople surrender without a fight.")
		elif ours_attack:
			lines.append("Your fleet took the port." if won == "player" else "Your fleet was beaten off.")
			if won == "player" and battle.loot > 0:
				lines.append(GameText.ui("%d loads of goods fall into your hands and go to your warehouse.") % battle.loot)
		else:
			lines.append("Your fort could not hold off the attack." if won != "player" else "The fort held off the attack.")
	else:
		lines.append("Your fleet was victorious." if won == "player" else "Your fleet was defeated by the enemy.")
	for unit in battle.units:
		if str(unit["owner"]) != "player" or bool(unit["fort"]):
			continue
		var ship: Dictionary = unit["ship"]
		var spec: Dictionary = ships.get(str(ship.get("type", "")), {})
		# FUN_00024d60's order: each later test overrides the earlier ones.
		var state := "successful"
		if int(ship.get("crew", 0)) < int(spec.get("crew_min", 0)):
			state = "undermanned"
		if int(ship.get("morale", 0)) >= 99:
			state = "demoralised"
		if int(ship.get("damage", 0)) >= 100:
			state = "damaged"
		if int(ship.get("leaks", 0)) >= int(spec.get("leak_max", 1)):
			state = "sunk"
		if int(unit["state"]) == BattleSim.ESCAPED:
			state = "escaped"
		lines.append("%s: %s" % [str(spec.get("name", ship.get("type", "Ship"))), state])
	return "\n".join(lines)


## The mood picks the box's song: "good", "bad", "battle" or "pirate".
## A film names the news board it goes on (NewsBox); the place decides the board's side.
## The title and body are words, or how to make them (say), so a report still waiting when the
## language changes, or in a save, is said again in the new one (apply_names).
func post_report(title: Variant, body: Variant, mood := "", film := "", at: Vector2 = NO_SPOT) -> void:
	var report := said({"title": title, "body": body, "mood": mood})
	if film != "":
		report["film"] = film
		report["at"] = at
	reports.append(report)
	# The small board has no name on it, so the log keeps the fleet's.
	notices.append("%s: %s" % [report["title"], report["body"]] if film.begins_with("escrd") else str(report["body"]))


## The treaty board (FUN_000bd090, FUN_000bd450), with the other nation's flag.
func treaty_news(title: Variant, body: Variant, mood: String, owner: String, box_song := -1) -> void:
	reports.append(said({"title": title, "body": body, "mood": mood, "board": "treaty", "flag_owner": owner}))
	if box_song >= 0:
		reports[reports.size() - 1]["box_song"] = box_song
	notices.append(str(reports.back()["body"]))


## The small board's news (FUN_0009bf00) for a fleet.
func fleet_news(fleet: Dictionary, body: Variant, film: String, mood := "bad") -> void:
	post_report(fleet_said(fleet, "The fleet"), body, mood, film, fleet_position(fleet))
	_news_object(fleet)


## The news's object is the fleet, by nation and slot (0xd50a0): the dispatcher drops a news of
## another nation (note_dropped, 0xc1bdd), and the fleet's card opens beside its news (seen on the
## real game).
func _news_object(fleet: Dictionary) -> void:
	if not reports.is_empty() and fleet in fleets:
		reports[reports.size() - 1]["fleet_id"] = str(fleet.get("id", ""))
		reports[reports.size() - 1]["nation"] = human_nation


## The kinds of the ship lost in the fleet's week (1.3 0x8e3d0's pushes: 0x13 at 0x8e48d, 0x11
## at 0x8e548, 0x15 at 0x8e58c, 0xf at 0x8e5d1).
const SHIP_LOSS_CODES := {"VVerpflegung": 0x13, "VBesatzung": 0x11, "VMoral": 0x15, "VSturm": 0xf}
## The queued kinds 0xd5380 has no film or text for (its tables 0xd524c and 0xd52b0 send them
## past, to 0xd547f and 0xd57e8): 0xd5d70 shows them on a large board instead, and its first
## help (0xd5ee1) is [Verhungern1] after kind 0x13's.
const BOARD_HELP := {0x13: "Verhungern1"}
## Kind 0x17 [Schatzinsel], the treasure's board (0x78410), pushed at 0x8e053.
const TREASURE_CODE := 0x17
## A nation's gold +0x303a is held to this where the chests are paid (0x843e0 with 0x5f5e0ff).
const GOLD_HELD := 99999999


## A fleet's news on a large board (1.3 0xd5d70 for kinds 3, 0xf, 0x11, 0x13, 0x15, 0x17 and
## 0x1a: 0x79f60, 0x78a00, 0x78e40, 0x796c0, 0x79280, 0x78410 and 0x79b00). They go through the
## small news's queue (0x364110) and its dispatcher (0xc1af0) like the rest: they wait behind a
## chart board, go unshown for another nation or no fleet (note_dropped), and stop the clock; the
## board holds the screen, and the fleet's card opens after it if none is up (0xf7430), with no
## turn of its lookout (Game._after_fleet_board). "news_code" is the kind.
func fleet_board(fleet: Dictionary, body: Variant, mood: String, film: String, code: int, none := "The fleet") -> void:
	post_report(fleet_said(fleet, none), body, mood, film, fleet_position(fleet))
	reports.back()["news_code"] = code
	_news_object(fleet)


## [ZielBef] and [ZielGes] (kinds 5 and 6) carry the harbor as their parameter 1 ([0x36410c]),
## which the board's close reads for its first help (port_help).
func _news_port(fleet: Dictionary, port_id: String) -> void:
	if not reports.is_empty() and str(reports.back().get("fleet_id", "")) == str(fleet.get("id", "")):
		reports.back()["port_id"] = port_id


## 1.3 0xd60db..0xd615d, the small board's close for kinds 5 and 6: [HafenAnlaufen2] for a harbor
## of the town (nation 5) the nation may enter (0x9aa10), else [HafenAnlaufen1] for one whose
## owner is not on the nation's peace list (0x12360 on +0x3042; the list holds the nation itself,
## so its own harbor gives nothing). "" for none.
func port_help(report: Dictionary) -> String:
	var code := int(NOTE_CODES.get(str(report.get("film", "")), 0))
	if code != 5 and code != 6:
		return ""
	var port := port_by_id(str(report.get("port_id", "")))
	if port.is_empty():
		return ""
	var owner := str(port.get("owner", ""))
	if owner == "neutral":
		return "HafenAnlaufen2" if may_enter(port, fleet_by_id(str(report.get("fleet_id", "")))) else ""
	if owner != "player" and not Diplomacy.has(self, "player", "peace", owner):
		return "HafenAnlaufen1"
	return ""


## 1.3 0x9aa10 for the human nation: a harbor it knows (0x13780; the pirates know every one), open
## to it (0x9a970: its own, or not closed +0x151, or a cooperation partner's for a human), and with
## fewer than five of its fleets lying there (0x9aa90; the fleet asking left out).
func may_enter(port: Dictionary, fleet: Dictionary = {}) -> bool:
	var port_id := str(port.get("id", ""))
	if port_id not in discovered:
		return false
	var owner := str(port.get("owner", ""))
	if owner != "player" and bool(port.get("closed", false)) and not Diplomacy.has(self, "player", "coop", owner):
		return false
	return not harbor_full(fleet, port_id)


## Texts the world writes now and shows later (notes/remake.md, "Text and language"). A said text
## is plain data, kept by a save and sent over the wire: a String is words as they stand (an
## English key the board translates, a name the player typed), and an Array is a kind with its
## parts, each part said in turn:
##   ["news", key, #...]           NEWS.TXT's text, each # filled in order
##   ["text", file, key, #...]     any TEXT file's, the same
##   ["ui", english, %...]         the remake's own interface string, formatted
##   ["port", id], ["hull", id], ["nation", owner], ["owner", owner], ["gold", amount]
##   ["fleet", letter], ["nation_fleet", owner, number], ["pirate_fleet", number]: the names
##   the game gives fleets (next_fleet_said, FleetAI)
##   ["treaty", kind, part, owner], ["treaty_title", kind, happened]: INFO.TXT's treaty boxes
##   ["rank", index, honour], ["rank_title", index]: the promotion
func say(said_text: Variant) -> String:
	if not said_text is Array:
		return str(said_text)
	var parts: Array = said_text
	if parts.is_empty():
		return ""
	var tail := parts.slice(1)
	match str(parts[0]):
		"news":
			return _fill(GameText.text("NEWS", str(parts[1])), _said_parts(tail.slice(1)), str(parts[1]))
		"text":
			return _fill(GameText.text(str(parts[1]), str(parts[2])), _said_parts(tail.slice(2)), str(parts[2]))
		"ui":
			var args := _said_parts(tail.slice(1))
			return GameText.ui(str(parts[1])) % args if not args.is_empty() else GameText.ui(str(parts[1]))
		"port":
			return str(port_by_id(str(parts[1])).get("name", parts[1]))
		"hull":
			return str(ships.get(str(parts[1]), {}).get("name", parts[1]))
		"nation":
			return _nation_title(str(parts[1]))
		"owner":
			return owner_name(str(parts[1]))
		"gold":
			return Balance.format_gold(int(parts[1]))
		"fleet":
			var word := GameText.text("MAIN", "Flotte").capitalize()
			if word == "":
				word = "Fleet"
			return word if str(parts[1]) == "" else "%s %s" % [word, str(parts[1])]
		"nation_fleet":
			return "%s %d" % [_nation_title(str(parts[1])), int(parts[2])]
		"pirate_fleet":
			return "%s %d" % [GameText.ui("Pirates"), int(parts[1])]
		"treaty":
			return Diplomacy.treaty_text(str(parts[1]), str(parts[2]), str(parts[3]))
		"treaty_title":
			return Diplomacy.treaty_title(str(parts[1]), str(parts[2]))
		"rank":
			return _rank_text(int(parts[1])).replace("#", Balance.format_gold(int(parts[2])))
		"rank_title":
			var title := GameText.text("NEWS", "TitelRank%d" % int(parts[1])).strip_edges()
			return title if title != "" else str(Balance.RANK_NAMES[clampi(int(parts[1]), 0, Balance.RANK_NAMES.size() - 1)])
	return " ".join(_said_parts(parts))


func _said_parts(parts: Array) -> Array:
	return parts.map(func(part: Variant) -> String: return say(part))


## NEWS.TXT's # marks, filled in order; a key the language lacks shows itself.
static func _fill(text: String, args: Array, key: String) -> String:
	if text == "":
		text = key
	var out := ""
	for arg in args:
		var at := text.find("#")
		if at < 0:
			break
		out += text.substr(0, at) + str(arg)
		text = text.substr(at + 1)
	return out + text


## A report or a held news with its title and body said (say), and kept as they were made, so
## apply_names can say them again. Words that are already words stay as they are.
func said(entry: Dictionary) -> Dictionary:
	for key in ["title", "body"]:
		if entry.get(key, null) is Array:
			var made: Dictionary = entry.get("said", {})
			made[key] = entry[key]
			entry["said"] = made
			entry[key] = say(entry[key])
	return entry


## An entry's title or body as it was made, or its words when it was not kept that way.
static func kept(entry: Dictionary, key: String) -> Variant:
	return (entry.get("said", {}) as Dictionary).get(key, entry.get(key, ""))


## An entry's words again, in the language now chosen.
func say_again(entry: Dictionary) -> void:
	var made: Variant = entry.get("said", null)
	if made is Dictionary:
		for key: String in made:
			entry[key] = say(made[key])


## A fleet's name as it was made: the game's own (name_said) follows the language; one the player
## typed, or one from a save before 2026-12-18, is the words.
static func fleet_said(fleet: Dictionary, none := "") -> Variant:
	if fleet.has("name_said"):
		return fleet["name_said"]
	return str(fleet.get("name", none))


## Port byte +0x15d, the tens digit of the town index (map byte 298): 0..6. It picks the harbor
## film ESCRC, and MPRODS and PSIGHT.
func town_kind(port: Dictionary) -> int:
	return clampi(int(port.get("town", 0)) / 10, 0, 6)


## 0x12bf0, the kind of the town's cell 0..49 (x * 5 + y, byte +0x3a & 0x1f): 3 no lot, 1 and 2 a
## product's site, 0 a free lot. The remake keeps the lots (lot_cells) and their sites (plots), so
## a lot whose site has a product counts as 1. The town's weather asks it (WeatherSounds.run).
func town_cell_kind(port: Dictionary, cell: int) -> int:
	var cells: Array = port.get("lot_cells", [])
	for index in cells.size():
		if int(cells[index]) == cell:
			var sites: Array = port.get("plots", [])
			return 1 if index < sites.size() and str(sites[index]) != "" else 0
	return 3


## 1.3 0xc65b0's yard state (+0x2219's +0x114, the harbor's +0x232d): 0 while a hull is in work
## (0x13580: a work byte +0x13c + hull over 1 with its order standing, +0x141), 1 idle, 2 no yard. The harbor's yard film and the
## wharf's saw and hammer (WeatherSounds "building") need 0.
static func yard_busy(port: Dictionary) -> bool:
	if not bool(port.get("has_shipyard", false)):
		return false
	for hull in (port.get("yard_work", {}) as Dictionary).keys():
		if hull_ordered(port, str(hull)):
			return true
	return false


## 0x12d50: whether a cell of the town has plot bit 0x40, which 0xd2680 sets from the town's scene
## on every cell, lot or not (the scene's flag 2, as place_lots reads it). The town then has
## stream.wav (0x1377d0).
func town_has_stream(port: Dictionary) -> bool:
	for cell in _town_scene(int(port.get("town", -1))):
		if cell is Array and (cell as Array).size() > 3 and int((cell as Array)[3]) & 2:
			return true
	return false


## FUN_000aa910 at the end of a round: the yard pass on each of the five
## nation-cursor steps, the fort step on the owner's step, and the month word on the wrap.
## FUN_0010ab00 / FUN_0010a6b0: England is the human nation; France, Spain and Portugal
## play as computer nations, each with 100000 gold.
## 1.3 0x8d8b0, a new game: 0xd35a0 reseeds the generator (0x84530) and rolls the world, and only
## then the new game's rules (0x95460) set up nations 0..4 in turn (0x95587..0x955b7, 0x95090 →
## 0x16170 → 0x15db0), each drawing its temper +0x3037 = random(2) (0x15e0b..0x15e15). So each game
## has its own tempers. The remake drew them in _found_nations, from apply_chart, before new_game
## set the seed, and every game had France 0, Spain 1 and Portugal 1. The original's 10-year trace
## has France 0, Spain 1 and Portugal 0 (+0x3037, 43 bytes before a nation's name in the save).
func draw_tempers() -> void:
	for index in 5:
		var temper := _roll(2)
		var owner := Balance.owner_for(index)
		if nations.has(owner):
			nations[owner]["temper"] = temper


func _found_nations() -> void:
	nations.clear()
	treaties.clear()
	treaty_inbox.clear()
	war_record.clear()
	resentment.clear()
	discovery_bonus = 0
	kontor_due = 0
	last_raid = -1
	for nation in 4:
		if nation == Balance.player_nation:
			continue
		nations[Balance.owner_for(nation)] = {
			"name": Balance.nation_names[nation],
			"gold": Balance.NATION_START_GOLD,
			"rank_index": 0,
			"score_bank": 0,
			"rank_months": {0: 0},
			# FUN_000d6800: nation byte +0x3037 is random(2), the planner's temper. A new game draws
			# it again from its own generator (draw_tempers); this one serves a chart loaded alone.
			"temper": _roll(2),
			# Port +0x153 + nation: the nation knows its own ports.
			"known": [],
			"running_costs": 0,
			"plan": {},
			"fleets": [],
		}
	# 1.3 0x950e5: nation 4 skips the 100000 at +0x303a (0x9512a), so the pirates start with
	# nothing and live on FUN_0012df60's monthly 5000 x level + 1000 (the 1.3 trace: 44000 at month 4).
	pirates = {"name": "Pirates", "gold": 0, "known": [], "fleets": [], "treaties": {}, "plan": {}}
	for port in ports:
		var owner := str(port.get("owner", ""))
		if nations.has(owner):
			(nations[owner]["known"] as Array).append(str(port["id"]))


## FUN_0012b020, on each nation step, for every site of every port:
## - the port's base rate is population × 7 / (the workforce it needs, FUN_00109d00,
##   + 1), × 0.7 while its fort is under repair, held to 1..7, × 1.2 with a plot flag
##   0x40 or 0x80 anywhere in town
## - a site's rate is that, plus difficulty × 0.5 for any owner but a human, × 1.3 /
##   × 1.2 for its own lot's flags (the scene's, see place_lots), / (port byte +0x160 + 1), held to 0.5..10, then × (1 -
##   stock / cap), the cap 80 for the town's sites and 200 for a nation's
## - the site's points (+0xd1) grow by round(the good's value 0x1931e8 × rate × 0.1);
##   past 100 the stock gains one load and the points lose 100 until they are 100 or
##   less. One load a step at most.
## The load goes to the site owner's stock, the town's in the warehouse.
func production_step() -> void:
	for port in ports:
		var plots: Array = port.get("plots", [])
		var owners: Array = port.get("plot_owners", [])
		if not port.has("plot_points") or (port["plot_points"] as Array).size() != plots.size():
			var fresh: Array = []
			fresh.resize(plots.size())
			fresh.fill(0)
			port["plot_points"] = fresh
		var points: Array = port["plot_points"]
		var base := _town_rate(port)
		var rate_sum := 0.0
		var rated := 0
		for index in plots.size():
			var good_id := str(plots[index])
			if good_id == "" or not goods.has(good_id):
				continue
			var site_owner := str(owners[index]) if index < owners.size() else "neutral"
			if site_owner == "":
				site_owner = "neutral"
			# An owner out of play loses its stock of the good, and the site goes on idle.
			if site_owner not in ["neutral", "player", Planner.PIRATES] and not nations.has(site_owner):
				set_stock(port, site_owner, good_id, 0)
				continue
			var cap := Balance.TOWN_STOCK_CAP if site_owner == "neutral" else Balance.NATION_STOCK_CAP
			var held := stock(port, site_owner, good_id)
			# 1.3 0x96088..0x960ce: the level x 0.5 for every owner but a human nation in play
			# (0x948c0), so the town's (0x960b8) and the pirates' sites too; a parked human is a human.
			var boost := 0.0 if Planner.human(self, site_owner) else float(difficulty) * 0.5
			var site_rate := _site_rate(port, index, base + boost)
			rate_sum += site_rate
			rated += 1
			var rate := site_rate * (1.0 - float(held) / float(cap))
			var value := int(Balance.site_output[clampi(int(goods[good_id].get("frame", 0)), 0, 15)])
			var gained := int(points[index]) + roundi(value * rate * 0.1)
			if gained > 100:
				set_stock(port, site_owner, good_id, held + 1)
				while gained > 100:
					gained -= 100
			points[index] = maxi(0, gained)
		# +0x161: the average rate before the stock's brake, × 0.1 × 100.
		port["output_rate"] = roundi(rate_sum / float(maxi(1, rated)) * 10.0)


## The town's rate of FUN_0012b020: people for the work, held to 1..7. Any flagged lot in town
## lifts the whole town (FUN_000d1770, FUN_000d18b0).
func town_rate(port: Dictionary) -> float:
	return _town_rate(port)


func _town_rate(port: Dictionary) -> float:
	var base := float(int(port.get("population", 0))) * Balance.PRODUCTION_BASE / float(workforce_needed(port) + 1)
	if bool(port.get("fort_repairing", false)):
		base *= Balance.PRODUCTION_REPAIR
	base = clampf(base, 1.0, Balance.PRODUCTION_BASE)
	var lot_flags: Array = port.get("lot_flags", [])
	if lot_flags.any(func(flag): return int(flag) != 0):
		base *= Balance.PRODUCTION_GOOD_LAND
	return base


## FUN_000d1730 and FUN_000d1870: a site's own lot, 0x40 and 0x80, held to 0.5..10.
func _site_rate(port: Dictionary, index: int, rate: float) -> float:
	var lot_flags: Array = port.get("lot_flags", [])
	var flag := int(lot_flags[index]) if index < lot_flags.size() else 0
	if flag & 2:
		rate *= Balance.PRODUCTION_LOT_40
	if flag & 1:
		rate *= Balance.PRODUCTION_LOT_80
	# +0x160: a town under fire works at a fraction.
	return clampf(rate / float(int(port.get("under_attack", 0)) + 1), 0.5, 10.0)


## FUN_00109fa0, the site panel's bar in percent: the site's rate out of 10, without the
## level's boost or the stock. 0 when the owner has no fleets or ports left.
func site_productivity(port: Dictionary, index: int) -> int:
	var plots: Array = port.get("plots", [])
	if index < 0 or index >= plots.size() or str(plots[index]) == "":
		return 0
	var owners: Array = port.get("plot_owners", [])
	var site_owner := str(owners[index]) if index < owners.size() else "neutral"
	if site_owner != "neutral" and site_owner != "" and not _nation_alive(site_owner):
		return 0
	return roundi(_site_rate(port, index, _town_rate(port)) * 10.0)


## NEWS.TXT [TextRank1..7], the promotion's letter. Its heading is [TitelRank n] ("Utpekt til
## mesterkjøpmann", FUN_000c6cb0); MAIN.TXT's short name ("mesterkjpm.") is the bar's.
func _rank_text(index: int) -> String:
	var text := GameText.text("NEWS", "TextRank%d" % index)
	return text if text != "" else Balance.RANK_TEXTS[index]


## FUN_0010a200: the mean of the working sites' productivity, 0 with none.
func town_productivity(port: Dictionary) -> int:
	var total := 0
	var counted := 0
	var owners: Array = port.get("plot_owners", [])
	for index in (port.get("plots", []) as Array).size():
		if str(port["plots"][index]) == "":
			continue
		var site_owner := str(owners[index]) if index < owners.size() else "neutral"
		if site_owner == "neutral" or site_owner == "" or _nation_alive(site_owner):
			total += site_productivity(port, index)
			counted += 1
	return total / counted if counted > 0 else 0


## FUN_00109d00: 1000 men (3000 with a yard) and 1000 for each site.
func workforce_needed(port: Dictionary) -> int:
	var need := 3000 if bool(port.get("has_shipyard", false)) else 1000
	for good_id in port.get("plots", []):
		if str(good_id) != "":
			need += 1000
	return need


## FUN_00109db0: the spare workforce in percent, 0 when the population is no larger
## than the need.
func spare_workforce(port: Dictionary) -> int:
	var need := workforce_needed(port)
	var people := int(port.get("population", 0))
	if people <= need:
		return 0
	return 100 - need * 100 / (people + 1)


## FUN_0012c540, on each nation step: both port bytes walk by random(41) - 20, held to 0..99.
func drift_port_bytes() -> void:
	for port in ports:
		for field in ["price_byte", "market_byte"]:
			port[field] = clampi(int(port.get(field, 0)) + _roll(41) - 20, 0, 99) % 100


## FUN_0012c5d0, on each nation step: a town rises a level (at most 15) when its
## population reaches (level² + 1) × 200, its population then held above
## (new level² + 1) × 100; it falls a level (not below 1) when the population is at most
## (level² + 1) × 100, the population then held below (new level² + 1) × 200.
func step_town_levels() -> void:
	for port in ports:
		var level := int(port.get("town_level", 0))
		var people := int(port.get("population", 0))
		if people >= (level * level + 1) * 200 and level < Balance.TOWN_LEVEL_MAX:
			level += 1
			people = clampi(maxi(people, (level * level + 1) * 100 + 1), Balance.POPULATION_MIN, Balance.POPULATION_MAX)
		if people <= (level * level + 1) * 100 and level > 1:
			level -= 1
			people = clampi(mini(people, (level * level + 1) * 200 - 1), Balance.POPULATION_MIN, Balance.POPULATION_MAX)
		port["town_level"] = level
		port["population"] = people
		fort_fall_step(port)


## FUN_0012c5d0 at `0x12c755`, after the build: a port with no places, or with places and damage
## of 99 or more, has its fort fall (FUN_000d1250): places, damage, repair and the hit timer
## +0x160 go to 0, and cannons, shot and garrison too. The order (+0x137) stays, so a fort that
## fell in battle builds back to it place by place, while a razed one (order 0, FUN_000d12b0)
## waits for the expansion arrows.
static func fort_fall_step(port: Dictionary) -> void:
	if int(port.get("fort_level", 1)) > 0 and Balance.fort_standing(int(port.get("fort_damage", 0))):
		return
	port["fort_level"] = 0
	port["fort_damage"] = 0
	port["fort_repairing"] = false
	port["under_attack"] = 0
	port["fort_cannons"] = 0
	port["fort_shot"] = 0
	port["fort_garrison"] = 0
	port["fort_ordered"] = int(port.get("fort_ordered", 0))


## FUN_000da930, the nation's wealth:
## - gold
## - for each port held: the yard, 50000 * (word + 400) / 400 rounded down to the
##   thousand, held to 50000..95000; the fort's built places at the expansion price,
##   less two thirds of that times damage / 100 while it is damaged; its cannons at the
##   armory price, its shot, and its garrison at 25; each production site at
##   (n * n / 230 + 0.5) * clamp(site value * (word + 400) / 400, 0, 35000), held to
##   70000, where n is 24 less the town's free plots
## - for each ship: the cargo at the goods value * (word, at most 300, + 400) / 400,
##   held to 75000 a load; the cannons, shot and crew as for the fort; and the hull,
##   clamp(hull value * (word + 400) / 400, 5000, 50000) less a 1/18 for every
##   technology level it is behind, held to 1000..50000
## The human's round start (FUN_000a9850, 1.3 0x8e7e0) as the cursor reaches them: the settlement
## (0x8e864, FUN_00015fc0) ends by keeping every country's wealth afresh (0xdcc42 -> 0xdbf50), the
## month's one event picks among the ports of the nation at the cursor (0x8f3af: a human; the
## dispatcher 0x78320 with [0x1a6c08]), and the round start delivers their treaty inboxes
## (0x8e8e0). A parked human has it on sitting down.
func human_round_start() -> void:
	for number in 4:
		keep_wealth(Balance.owner_for(number))
	_month_event()
	Diplomacy.deliver_to(self, "player")


## 1.3 0x18d60 (FUN_000da930): a country's wealth worked out now and kept for the month.
func keep_wealth(owner: String) -> int:
	var number := Balance.nation_index(owner)
	if number >= 4:
		return 0
	var wealth := total_wealth(owner) if Planner.in_play(self, owner) else 0
	wealth_kept[str(number)] = [price_word, wealth]
	return wealth


## 1.3 0x18c30 (FUN_000da800) for this month: a country out of play has 0 (0x18c8d); one in
## play works it out on its first ask of the month (0x18cbe) and reads what was kept after that,
## which the settlement, the rank, the score and the wealth goal write afresh.
func kept_wealth(owner: String) -> int:
	var number := Balance.nation_index(owner)
	if number >= 4:
		return 0
	var key := str(number)
	if not Planner.in_play(self, owner):
		wealth_kept[key] = [price_word, 0]
		return 0
	if int(wealth_asked.get(key, -1)) != price_word:
		wealth_asked[key] = price_word
		return keep_wealth(owner)
	var kept: Array = wealth_kept.get(key, [])
	return int(kept[1]) if kept.size() == 2 and int(kept[0]) == price_word else 0


## 1.3 0x11e040 (leading) and 0x11e070 (falling behind): from month 24, a country's standing as
## the month word and the nation step (the cursor 0x1a6c08) last found it (0x11dfe0).
func standing(owner: String, leading: bool) -> bool:
	if price_word < 24:
		return false
	var number := Balance.nation_index(owner)
	if number >= 4:
		return false
	if int(standings.get("month", -1)) != price_word or int(standings.get("cursor", -1)) != round_cursor:
		var leads: Array = []
		var behind: Array = []
		for each in 4:
			leads.append(PortAI.leading_now(self, Balance.owner_for(each)))
			behind.append(Diplomacy.behind_now(self, Balance.owner_for(each)))
		standings = {"month": price_word, "cursor": round_cursor, "leading": leads, "behind": behind}
	return bool((standings["leading" if leading else "behind"] as Array)[number])


func total_wealth(owner: String = "player") -> int:
	var total := gold if owner == "player" else int(nations.get(owner, {}).get("gold", 0))
	# FUN_000da930 counts the ships of every nation's fleets, a computer's as well as a human's.
	for fleet in (fleets if owner == "player" else FleetAI.nation_fleets(nations.get(owner, {}))):
		for ship in fleet["ships"]:
			for good_id in (ship.get("cargo", {}) as Dictionary).keys():
				total += good_value(str(good_id)) * int(ship["cargo"][good_id])
			total += ship_value(ship)
	for port in ports:
		if str(port.get("owner", "")) != owner:
			continue
		total += yard_value(port) + fort_value(port)
		var plots: Array = port.get("plots", [])
		var owners: Array = port.get("plot_owners", [])
		for index in plots.size():
			if str(plots[index]) == "" or (index < owners.size() and str(owners[index]) != owner):
				continue
			total += site_price(port, str(plots[index]))
		# The nation's stock in the kontor, at the goods values.
		for good_id in (port.get("produces", []) as Array).slice(0, 2):
			total += stock(port, owner, str(good_id)) * good_value(str(good_id))
	return total


## A load of a good in FUN_000da930.
func good_value(good_id: String) -> int:
	var number := clampi(int(goods.get(good_id, {}).get("frame", 0)), 0, 15)
	return clampi(Balance.month_scale(Balance.WEALTH_GOODS[number], price_word, 300), 0, 75000)


## A ship's hull, cannons, shot and crew in FUN_000da930.
func ship_value(ship: Dictionary) -> int:
	var value := int(ship.get("guns", 0)) * Balance.fort_gun_price(int(ship.get("gun_type", 1)) - 1)
	value += int(ship.get("shot", 0)) + int(ship.get("crew", 0)) * Balance.SAILOR_PRICE
	var hull := clampi(Balance.month_scale(int(Balance.WEALTH_HULLS.get(str(ship.get("type", "")), 0)), price_word, 300), 5000, 50000)
	hull -= hull * (tech - int(ship.get("sail", tech))) / 18
	return value + clampi(hull, 1000, 50000)


func yard_value(port: Dictionary) -> int:
	if not bool(port.get("has_shipyard", false)):
		return 0
	var yard := 50000 * (clampi(int(port.get("price_byte", 0)), 0, 255) + 400) / 400
	return clampi(Balance.month_scale(yard, price_word, 400) / 1000 * 1000, 50000, 95000)


func fort_value(port: Dictionary) -> int:
	var damage := int(port.get("fort_damage", 0))
	if not Balance.fort_standing(damage):
		return 0
	var places := int(port.get("fort_level", 1)) * Balance.fort_expand_price(int(port.get("price_byte", 0)), price_word)
	var value := places
	if damage > 0:
		value -= places * mini(damage, 100) / 100 * 2 / 3
	value += int(port.get("fort_cannons", 0)) * Balance.fort_gun_price(int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE)))
	return value + int(port.get("fort_shot", 0)) + int(port.get("fort_garrison", 0)) * Balance.FORT_GARRISON_PRICE


## FUN_0010e680 / FUN_0010f9f0: the sea-route distance between two harbors, from the
## flood fill FUN_0010f020 (table 0x2133d4): 0 for the same cell, 600 when no water path
## joins them under 600. A chart keeps the port-to-port table (FUN_000d3220).
func sea_distance(from_id: String, to_id: String) -> int:
	if _port_steps.has(from_id):
		return int((_port_steps[from_id] as Dictionary).get(to_id, 600))
	var a := port_by_id(from_id)
	var b := port_by_id(to_id)
	if a.is_empty() or b.is_empty() or sea_mask.length() != sea_cols * sea_rows:
		return 600
	var start := Vector2i(Vector2(a.get("water", a.get("map", Vector2.ZERO))) / sea_cell)
	return fill_steps(sea_fill(start), b)


## FUN_000d3220's table: the sea distance between every two ports (map block +0x5fa1),
## filled once per chart from one flood fill a port.
func _fill_port_steps() -> void:
	_port_steps.clear()
	if sea_mask.length() != sea_cols * sea_rows:
		return
	for port in ports:
		var start := Vector2i(Vector2(port.get("water", port.get("map", Vector2.ZERO))) / sea_cell)
		var fill := sea_fill(start)
		var row := {}
		for other in ports:
			row[str(other["id"])] = 0 if other == port else fill_steps(fill, other)
		_port_steps[str(port["id"])] = row


## FUN_0010f020's flood fill from one cell: the cheapest cost to every water cell, 5 for a
## straight step and 7 for a diagonal one, over the grid's columns 0..79 and rows 9..59
## (FUN_000d2b10 for the water), up to 600. A cell's cost is at row * sea_cols + column, and
## FILL_NONE where the fill does not reach (`fill_at`). Shared from the cache, so callers must
## not change it.
func sea_fill(start: Vector2i) -> PackedInt32Array:
	if _fill_cache_mask != sea_mask:
		_fill_cache.clear()
		_fill_cache_mask = sea_mask
	if _fill_cache.has(start):
		return _fill_cache[start]
	var filled := _sea_fill_new(start)
	if _fill_cache.size() >= FILL_CACHE_SIZE:
		_fill_cache.erase(_fill_cache.keys()[0])
	_fill_cache[start] = filled
	return filled


const FILL_NONE := 0x7fffffff
## The fill's ceiling: a cell that would cost this much or more is left out.
const FILL_LIMIT := 600


## A cell's cost in a fill, or -1 off the grid or where the fill does not reach.
func fill_at(fill: PackedInt32Array, cell: Vector2i) -> int:
	if cell.x < 0 or cell.y < 0 or cell.x >= sea_cols or cell.y >= sea_rows:
		return -1
	var index := cell.y * sea_cols + cell.x
	if index >= fill.size() or fill[index] == FILL_NONE:
		return -1
	return fill[index]


## Dial's buckets: the steps cost only 5 or 7 and the fill stops at 600, so the cells are taken
## cost by cost, which gives the same cheapest costs as the original's search in less time.
func _sea_fill_new(start: Vector2i) -> PackedInt32Array:
	var size := sea_cols * sea_rows
	var best := PackedInt32Array()
	best.resize(size)
	best.fill(FILL_NONE)
	if sea_mask.length() != size:
		if start.x >= 0 and start.y >= 0 and start.x < sea_cols and start.y < sea_rows:
			best[start.y * sea_cols + start.x] = 0
		return best
	var first := start.y * sea_cols + start.x
	if first < 0 or first >= size:
		return best
	best[first] = 0
	# On a grid with a land border and the rows above SEA_FIRST_ROW as land, so no step needs a
	# bounds test.
	var wide := sea_cols + 2
	var water := _sea_open_grid()
	var cost_at := PackedInt32Array()
	cost_at.resize(water.size())
	cost_at.fill(FILL_NONE)
	var origin := (start.y + 1) * wide + start.x + 1
	cost_at[origin] = 0
	var offsets := PackedInt32Array([-wide - 1, -wide, -wide + 1, -1, 1, wide - 1, wide, wide + 1])
	var prices := PackedInt32Array([SEA_STEP_DIAGONAL, SEA_STEP, SEA_STEP_DIAGONAL, SEA_STEP, SEA_STEP, SEA_STEP_DIAGONAL, SEA_STEP, SEA_STEP_DIAGONAL])
	var buckets: Array[PackedInt32Array] = []
	buckets.resize(FILL_LIMIT)
	buckets[0].append(origin)
	for cost in FILL_LIMIT:
		for at in buckets[cost]:
			if cost_at[at] != cost:
				continue
			for k in 8:
				var index := at + offsets[k]
				if water[index] == 0:
					continue
				var grown := cost + prices[k]
				if grown >= FILL_LIMIT or grown >= cost_at[index]:
					continue
				cost_at[index] = grown
				buckets[grown].append(index)
	for row in sea_rows:
		var from := (row + 1) * wide + 1
		var to := row * sea_cols
		for column in sea_cols:
			var cost := cost_at[from + column]
			if cost != FILL_NONE:
				best[to + column] = cost
	return best


## The sea mask with a border of land around it and the rows above SEA_FIRST_ROW made land:
## 1 for water, 0 for land, (sea_cols + 2) wide. Built once per mask.
func _sea_open_grid() -> PackedByteArray:
	if _sea_grid_mask == sea_mask and not _sea_grid.is_empty():
		return _sea_grid
	var wide := sea_cols + 2
	_sea_grid = PackedByteArray()
	_sea_grid.resize(wide * (sea_rows + 2))
	var bytes := sea_mask.to_ascii_buffer()
	for row in range(SEA_FIRST_ROW, sea_rows):
		for column in sea_cols:
			if bytes[row * sea_cols + column] == 49:
				_sea_grid[(row + 1) * wide + column + 1] = 1
	_sea_grid_mask = sea_mask
	return _sea_grid


## FUN_0010f890: the route out of the fill, walked back from the goal along each cell's
## cheapest neighbour (the fill keeps the previous cell, table 0x2133d4), as cell centres
## from the start to the port's water.
func sea_route(from_at: Vector2, port: Dictionary) -> Array:
	var start := _sea_cell(from_at)
	var fill := sea_fill(start)
	var aim := Vector2i(Vector2(port.get("water", port.get("map", Vector2.ZERO))) / sea_cell)
	if fill_at(fill, aim) < 0:
		var best := 0x7fffffff
		var near := aim
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var next := aim + Vector2i(dx, dy)
				var cost := fill_at(fill, next)
				if cost >= 0 and cost < best:
					best = cost
					near = next
		if fill_at(fill, near) < 0:
			return []
		aim = near
	var cells: Array = [aim]
	var at := aim
	while at != start:
		var step := at
		var here := fill_at(fill, at)
		var lowest := here
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var prev := at + Vector2i(dx, dy)
				var cost := fill_at(fill, prev)
				if cost >= 0 and cost + (SEA_STEP_DIAGONAL if dx != 0 and dy != 0 else SEA_STEP) == here and cost < lowest:
					lowest = cost
					step = prev
		if step == at:
			break
		at = step
		cells.push_front(at)
	var points: Array = [from_at]
	for index in range(1, cells.size()):
		points.append(_cell_center(cells[index]))
	points.append(Vector2(port.get("water", port.get("map", Vector2.ZERO))))
	return points


## A port's distance in a fill: its own cell, or one step past a filled neighbour, or 600.
func fill_steps(fill: PackedInt32Array, port: Dictionary) -> int:
	var aim := Vector2i(Vector2(port.get("water", port.get("map", Vector2.ZERO))) / sea_cell)
	var here := fill_at(fill, aim)
	if here >= 0:
		return here
	var best := FILL_LIMIT
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			var cost := fill_at(fill, aim + Vector2i(dx, dy))
			if cost >= 0:
				best = mini(best, cost + (SEA_STEP_DIAGONAL if dx != 0 and dy != 0 else SEA_STEP))
	return best


## The game points: the banked score plus the mission points (FUN_00050590 +0x15).
func score() -> int:
	return score_bank + missions.points


func ports_held(owner: String = "player") -> int:
	var held := 0
	for port in ports:
		if str(port.get("owner", "")) == owner:
			held += 1
	return held


## FUN_000a9e00's test for rank 7: the goal world rule, no other nation left, a port held.
func _top_rank_open() -> bool:
	return goal == Balance.GOAL_WORLD and nations.is_empty() and ports_held() > 0


## FUN_00050590's step for one nation at a month word: its wealth and ports, and the other nations
## 0..3 still in play.
func score_step(owner: String, month_word: int) -> int:
	var others := 0
	for index in 4:
		var other := Balance.owner_for(index)
		if other != owner and Planner.in_play(self, other):
			others += 1
	# 1.3 0xd3ae6: the score works the wealth out afresh and keeps it.
	return Balance.rank_step(keep_wealth(owner), ports_held(owner), month_word, goal, nations_beaten, difficulty, others)


## FUN_000a9e00: one rank higher when the score reaches the next threshold. The top rank
## needs the world won (_top_rank_open). The step takes the month word the round ran in: 0 in the
## first (the real game's saves). A human's round end steps that human only (_human_round_over,
## _seat_month, 1.3 0x8ed70 at 0x8f206). computers banks every computer's score (bank_score), as
## each one's own round end does in the game (_nation_round_end).
func update_rank(month_word: int = price_word, computers := true, human := true) -> void:
	if human:
		_human_rank_step(month_word)
	if not computers:
		return
	for owner in nations.keys():
		if not bool((nations[owner] as Dictionary).get("human", false)):
			bank_score(owner, month_word)


func _human_rank_step(month_word: int) -> void:
	score_bank = clampi(score_bank + score_step("player", month_word), 1, 9999999)
	var reached := mini(Balance.rank_for(score()), rank_index + 1)
	# The top rank waits for the world won; the computers still take their own step below.
	if reached == 7 and not _top_rank_open():
		reached = rank_index
	if reached > rank_index:
		rank_index = reached
		rank = Balance.RANK_NAMES[rank_index]
		rank_months[rank_index] = price_word
		missions.rank = rank_index
		_rank_earned()
		# 0xa9f1a: the honour is the wealth / 20000 x 1000, held to 1000..10000000; FUN_000c6cb0
		# shows the box to song 28. The top rank has no gold.
		# 1.3 0x8ee76 works the wealth out afresh and keeps it (0x18d60).
		var honour := clampi(keep_wealth("player") / 20000 * 1000, 1000, 10000000)
		if rank_index < 7:
			earn("mission", honour)
		reports.append(said({"title": ["rank_title", rank_index], "body": ["rank", rank_index, honour], "song": 28, "film": "rank%d" % rank_index, "first": true}))


## 1.3 0xd3620, called from the cursor's step at the end of every nation's round (0x8f69d, after the
## round end 0x8f200 for a human's), for nations 0..3: the bank (0x363c24) takes the score step
## (0xd3a50's +0x1d: bank + step, held to 1..9999999). A computer's rank never steps: 0x8ed70, the
## only writer of the ranks 0x1a6c38 besides the new game's clearing (0x955e7, 0x128275), is called
## only from the round end (0x8f206) for the nation at the cursor, and the round end runs only after
## a human's round. The month-28 dump of hist10/m40.sav bears it out: banks 10776, 10149 and 10325
## for the three computers, every rank 0 and no rank month (0x1a7418) written. The remake had banked
## the computers at the month's turn and stepped their ranks by the human's rule.
func bank_score(owner: String, month_word: int) -> void:
	var nation: Dictionary = nations.get(owner, {})
	if nation.is_empty() or not Planner.in_play(self, owner):
		return
	nation["score_bank"] = clampi(int(nation.get("score_bank", 0)) + score_step(owner, month_word), 1, 9999999)


## A game from the new game board (FUN_0001d480): the map, the goal and its value, the level,
## the start year, and which of the three computer countries take part.
func new_game(chart: Dictionary, settings: Dictionary) -> void:
	var humans: Array = settings.get("seats", [int(settings.get("human", 0))])
	human_nation = int(humans[0])
	Balance.player_nation = human_nation
	load_campaign()
	battle_screens = true
	live_battle = null
	# The bar names the country until the human has given a name.
	captain = str(settings.get("name", "")).strip_edges()
	difficulty = int(settings.get("level", 0))
	map_number = int(settings.get("map", 0))
	goal = int(settings.get("goal", Balance.GOAL_WORLD))
	goal_ports = int(settings.get("ports", Balance.GOAL_PORTS_DEFAULT))
	goal_wealth = int(settings.get("wealth", Balance.GOAL_WEALTH_DEFAULT))
	# 0xe5273: never before the map's BasicYear, 1540 but for Østersjøen's 1500.
	var basic := int(chart.get("basic_year", Balance.BASIC_YEAR))
	year = maxi(int(settings.get("year", basic)), basic)
	tech = Balance.technology(year, 0)
	nations_beaten = 0
	game_over = false
	prize_fleet_id = ""
	wealth_log.clear()
	pending_battles.clear()
	reports.clear()
	treaty_offers = []
	clipboard.clear()
	clipboard_object = {}
	clipboard_place = ""
	kontor_visit = {}
	notices.clear()
	apply_chart(chart)
	calendar_start = year * 12 + month - 1
	# FUN_00117890 at the head of FUN_0014c030: each new game has its own world.
	if settings.has("seed"):
		rng.seed = int(settings["seed"])
	else:
		rng.randomize()
	# FUN_0010ab00, the new game's rules, rolls the first month's weather (FUN_000d78e0) from the
	# running generator, so each game opens with its own wind. apply_chart rolled it before the
	# seed was set, which gave every game the same first month.
	roll_wind()
	PortRoll.run(self)
	draw_tempers()
	var players: Array = settings.get("players", [true, true, true])
	for index in players.size():
		if not bool(players[index]) and index + 1 != human_nation:
			_remove_nation(Balance.owner_for(index + 1))
	if not bool(settings.get("first", true)) and human_nation != 0:
		_remove_nation(Balance.owner_for(0))
	if captain == "":
		captain = str(Balance.nation_names[Balance.player_nation])
	Seats.begin(self, humans, settings.get("names", {}))
	# 0x1bb3f: at level 0 (Landratte) every nation starts knowing every port.
	if difficulty == 0:
		for port in ports:
			if str(port["id"]) not in discovered:
				discovered.append(str(port["id"]))
			for owner in nations.keys():
				if str(port["id"]) not in (nations[owner]["known"] as Array):
					(nations[owner]["known"] as Array).append(str(port["id"]))
	Diplomacy.start_treaties(self)
	# 1.3 0x951da: the nation set-up (FUN_0010a6b0) keeps each country's first wealth.
	for number in 4:
		keep_wealth(Balance.owner_for(number))
	# The orders are drawn from the game's own generator (seen in DOSBox 2026-11-17: each new
	# game offers others), not from the campaign file's fixed seed.
	missions.seed(rng.randi())
	# The first round starts here: its roll, FUN_0009d4f0, waits behind the symbol.
	missions.consider_offer(self)


## The end of a round (0xaa3c0; 1.3 0x8f200, as each human's round ends, _human_round_over): a
## nation with no fleets and no ports is out, and a computer nation may give up first
## (FUN_0012af00); then the goals are tested, the human first (FUN_000aa0d0).
func _round_end() -> void:
	if game_over:
		return
	# 1.3 0x8f20b..0x8f21a tests the loss of nations 0..3 in turn, all of them, whoever loses: the keys
	# are taken by the nation's number as the loop comes to it, since a hand-over below renames them
	# (Seats.sit swaps "player" with the next human's key).
	var handed := false
	for index in 4:
		if game_over:
			return
		var owner := "player" if index == human_nation else Balance.NATION_IDS[index]
		if owner != "player" and not nations.has(owner):
			continue
		if (_nation_alive(owner) and not gives_up(owner)):
			continue
		nations_beaten += 1
		if owner == "player" and Seats.several(self):
			# "lost": the nation out, for an online game, where the box stays on the loser's machine.
			reports.append(said({"title": ["news", "TitleLooser", captain], "body": ["news", "TextLooser"], "lost": human_nation}))
			_company_kept()
			# 1.3 0x8ef00 removes a human who loses as it removes a computer (0x951f0 at 0x8ef93, after
			# the loss box 0x7abe0), so it is out of play (0x94900) and never counted again. The remake
			# had left the nation in `nations` as a computer with nothing, which the next round end
			# counted as beaten again, with a [TextComputerLooser] box (issue #20).
			# The next human's round starts as the cursor reaches them, after the computers between
			# (a lent sit): taken here at once, it came twice, here and from _run_rounds.
			var gone := Balance.NATION_IDS[human_nation]
			Seats.drop_active(self, false)
			_remove_nation(gone)
			# The loop goes on with the rest (issue #43); the remake had stopped here.
			handed = true
			continue
		if owner == "player":
			game_over = true
			reports.append(said({"title": ["news", "TitleLooser", captain], "body": ["news", "TextLooser"], "song": 25, "speech": "looser", "film": "extro1"}))
			return
		if Seats.parked(self, owner):
			# A human who is not at the chair loses like the one who is, and leaves the table.
			_company_kept(owner)
			reports.append(said({"title": ["news", "TitleLooser", nations[owner]["captain"] if nations[owner].has("captain") else ["nation", owner]], "body": ["news", "TextLooser"]}))
			Seats.drop_parked(self, owner)
			_remove_nation(owner)
			continue
		reports.append(said({"title": ["news", "TitleLooser", ["nation", owner]], "body": ["news", "TextComputerLooser"], "song": 25, "speech": "comploos", "film": "extro1", "flag_owner": owner}))
		if _fought_against(owner) and Achievements.ours(self, "player"):
			Achievements.earn("nation_out")
		_remove_nation(owner)
	var testing: Array = [] if handed else ["player"]
	for index in 4:
		if index != human_nation and nations.has(Balance.NATION_IDS[index]):
			testing.append(Balance.NATION_IDS[index])
	for owner: String in testing:
		# 1.3 0x8f200 tests the nation whose round it is (0x8f221) and then only the nations 0..3 that
		# are not human (0x8f240, 0x948c0): a human away from the chair wins at their own round's end
		# (_human_round_over), never as the computer here. A human who lost in the chair is out, and
		# the one who took it over is a human, so neither is tested then.
		if owner != "player" and Seats.parked(self, owner):
			continue
		if goal_reached(owner):
			if owner == "player":
				_human_wins()
				return
			game_over = true
			winner = owner
			_company_kept()
			reports.append(said({"title": ["news", "TitleWinner", ["nation", owner]], "body": ["news", "TextComputerWinner"], "song": 25, "speech": "compwin", "film": "extro1", "flag_owner": owner}))
			return


func _rank_earned() -> void:
	if Achievements.ours(self, "player"):
		Achievements.earn("rank_%d" % rank_index)


## The game is over for a human who had others at the table. Online the other machines hear of it themselves
## (Game._on_knocked_out, _on_game_ended).
func _company_kept(owner := "player") -> void:
	if Seats.several(self) and Achievements.ours(self, owner):
		Achievements.earn("company")


## The human in the chair has reached the goal (1.3 0x8efa0 for a human, 0x7b180: [TitleWinner],
## [TextWinner*], the win film; 1.0 FUN_000c7a90).
func _human_wins() -> void:
	game_over = true
	winner = "player"
	# The last nation falls after this round's rank step, so the top rank comes here.
	if _top_rank_open() and rank_index == 6 and Balance.rank_for(score()) == 7:
		rank_index = 7
		rank = Balance.RANK_NAMES[7]
		rank_months[7] = price_word
		_rank_earned()
	Achievements.won(self)
	_company_kept()
	reports.append(said({"title": ["news", "TitleWinner", captain], "body": ["news", _win_key()], "song": 35, "win_film": ["winworld", "winharbr", "winfortu"][goal]}))


## The human in the chair has sunk or taken a ship of this nation in this game (war_record).
func _fought_against(owner: String) -> bool:
	var record: Dictionary = war_record.get("player", {})
	return ["sunk", "taken"].any(func(kind: String) -> bool: return int((record.get(kind, {}) as Dictionary).get(owner, [0, 0])[0]) > 0)


## FUN_00109c50: fleets with ships, or ports.
func _nation_alive(owner: String) -> bool:
	if ports_held(owner) > 0:
		return true
	var side: Array = fleets if owner == "player" else FleetAI.nation_fleets(nations[owner])
	for fleet in side:
		if not (fleet.get("ships", []) as Array).is_empty():
			return true
	return false


## FUN_0012af00: a computer nation under world rule gives up from month 24 unless leading,
## with P the most ports and W the most wealth of the others: under an eighth of P with less
## wealth than W, or under a fifth of P with W above 1.5 x its own, and P over half the map.
##
## 1.3 0x95f20 asks the leading test itself (0x95df0, not the step's 0x11e040) and reads the kept
## wealth (0x18c30).
func gives_up(owner: String) -> bool:
	if owner == "player" or Seats.parked(self, owner) or goal != Balance.GOAL_WORLD or price_word < 24 or PortAI.leading_now(self, owner):
		return false
	var most_ports := 0
	var most_wealth := 0
	for other in ["player"] + nations.keys():
		if other != owner:
			most_ports = maxi(most_ports, ports_held(other))
			most_wealth = maxi(most_wealth, kept_wealth(other))
	if most_ports <= ports.size() >> 1:
		return false
	var held := ports_held(owner)
	var wealth := kept_wealth(owner)
	return (held * 8 < most_ports and wealth < most_wealth) or (held * 5 < most_ports and wealth * 3 / 2 < most_wealth)


## FUN_0010a840: the nation leaves the game. Its ports go to the town (5), its treaties end.
func _remove_nation(owner: String) -> void:
	for port in ports:
		# FUN_0010a840: its ports go to the town, open and free, and so do its sites.
		if str(port.get("owner", "")) == owner:
			port["owner"] = "neutral"
			port["closed"] = false
			port["harbor_fee"] = 0
		var site_owners: Array = port.get("plot_owners", [])
		for index in site_owners.size():
			if str(site_owners[index]) == owner:
				site_owners[index] = "neutral"
		(port.get("stocks", {}) as Dictionary).erase(owner)
	treaties.erase(owner)
	for other in treaties.keys():
		for kind in treaties[other].keys():
			(treaties[other][kind] as Array).erase(owner)
	# 1.3 0x95274..0x9532c also empties the offer inboxes both ways (+0x304a, +0x304e, +0x3052),
	# not the cancellations.
	treaty_inbox = treaty_inbox.filter(func(item: Dictionary) -> bool: return bool(item.get("cancel", false)) or (str(item.get("from", "")) != owner and str(item.get("to", "")) != owner))
	# Its offers waiting for a human's answer go too, a parked human's among them.
	var not_its := func(offer: Dictionary) -> bool: return str(offer.get("from", "")) != owner
	treaty_offers = treaty_offers.filter(not_its)
	for other in nations.values():
		var seat: Dictionary = other.get("seat", {})
		if seat.has("treaty_offers"):
			seat["treaty_offers"] = (seat["treaty_offers"] as Array).filter(not_its)
	pending_battles = pending_battles.filter(func(entry: Dictionary) -> bool: return str(entry["owner"]) != owner and str(entry.get("target_owner", "")) != owner)
	nations.erase(owner)
	# 1.3 0x95450: the month keeps what is left, nothing.
	keep_wealth(owner)


## FUN_0012c9c0 every 30 months while under 9, and the box FUN_000bd810 ([Technologie]).
func _technology_step() -> bool:
	# Month 0 is the start, not a 30th month: a human whose round opens before the first
	# turn of the month (several humans) must not be told of progress then.
	if price_word <= 0 or price_word % 30 != 0 or tech >= 9:
		return false
	tech = Balance.technology(year, price_word)
	# FUN_000c4a30 hands the box port 0x28, no port: in place of a name the box writes NEWS
	# [technologischer Fortschritt] at the name line's place, +26, +32, in face 2 (1.0
	# 0xbd9e0..0xbda13, 1.3 0x7150f..0x71544), and 1.3 says "Statsverft" there.
	post_report(["news", "technologischer Fortschritt"], ["news", "Technologie", tech + 1], "good", "escra01")
	return true


## FUN_000c4a30, at the start of a human's round: the first of these that happens is the
## month's one event. All but the technology wait for month 24.
func _month_event() -> void:
	if _technology_step() or price_word < EVENT_MONTH or difficulty < Balance.EVENTS_LEVEL:
		return
	if _revolt() or _native_raid() or _epidemic():
		return
	_warehouse_fire()


## FUN_0012c790: the spare workforce in percent, 2 more in a closed port, up to 6 for each
## nation in play by a quarter of its months away from the port (no more than the game's
## months), less 16 - level x 4. Held to 0..75 in a nation's port, 0..25 otherwise. The town
## page shows contentment as (75 - unrest) x 4 / 3 percent (0x6afa5).
func port_unrest(port: Dictionary) -> int:
	var unrest := spare_workforce(port)
	if bool(port.get("closed", false)):
		unrest += 2
	var away: Dictionary = port.get("months_away", {})
	for index in 4:
		var owner := Balance.owner_for(index)
		if Planner.in_play(self, owner):
			unrest += clampi(mini(int(away.get(owner, price_word)), price_word) / 4, 0, 6)
	unrest -= 16 - difficulty * 4
	return clampi(unrest, 0, 75 if Balance.nation_index(str(port.get("owner", ""))) < 4 else 25)


## FUN_0012d0e0: from a random port on, one of the player's with no fleet in it, unrest of 30
## or more, and fewer men x (75 - unrest) than people.
func _revolt() -> bool:
	var start := _roll(ports.size())
	for offset in ports.size():
		var port: Dictionary = ports[(start + offset) % ports.size()]
		if str(port.get("owner", "")) != "player" or _fleet_in_port(port):
			continue
		var unrest := port_unrest(port)
		if unrest >= 30 and int(port.get("fort_garrison", 0)) * (75 - unrest) < int(port.get("population", 0)):
			_port_harmed(port, false)
			post_report(["port", str(port["id"])], ["news", "Revolte"], "bad", "escra07", port.get("water", NO_SPOT))
			return true
	return false


## FUN_0012ccc0: on random(20) <= level, once a month, a quarter of the ports from a random one,
## past the first four and not the last one raided, held by a nation, of under 8 fort places. The
## weakest with under 4 places and 100 men is the target, unless a fleet of its owner lies at it
## whose fighting guns (FUN_000d5b80) reach random(20) + 10 (1.3 0x981e4..0x98220). Failing that,
## on random(100) < 20 - places and past month 48 (rolled in that order, 0x9828b..0x982a3), the
## one with the fewest men or places and no fleet there, if its owner isn't falling behind.
## Only a port of the player's is harmed: this runs in the human's round.
func _native_raid() -> bool:
	if _roll(20) > difficulty:
		return false
	var count := ports.size()
	var start := _roll(count)
	var pick := -1
	var spare := -1
	var fewest_men := 0x7fffffff
	var fewest_places := 0x7fffffff
	var most_places := 4
	var most_men := 100
	for offset in count >> 2:
		var index := (start + offset) % count
		var candidate: Dictionary = ports[index]
		var held_by := str(candidate.get("owner", ""))
		var places := int(candidate.get("fort_level", 0))
		if index <= 3 or index == last_raid or Balance.nation_index(held_by) >= 4 or places >= 8:
			continue
		var men := int(candidate.get("fort_garrison", 0))
		var guards := _owner_guns_at(candidate, held_by)
		if guards < 0:
			if men < fewest_men:
				fewest_men = men
				spare = index
			if places < fewest_places:
				fewest_places = places
				spare = index
		if places < most_places and men < most_men:
			if guards >= 0 and guards >= _roll(20) + 10:
				continue
			most_places = places
			most_men = men
			pick = index
	if pick < 0 and spare >= 0 and _roll(100) < 20 - int(ports[spare].get("fort_level", 0)) and price_word > 48:
		# 1.3 0x982ad asks the test itself (0x95cf0), not the step's.
		if not Diplomacy.behind_now(self, str(ports[spare].get("owner", ""))):
			pick = spare
	if pick < 0 or str(ports[pick].get("owner", "")) != "player":
		return false
	last_raid = pick
	var port: Dictionary = ports[pick]
	_port_harmed(port, true)
	post_report(["port", str(port["id"])], ["news", "Ueberfall"], "bad", "escra02", port.get("water", NO_SPOT))
	return true


## FUN_0010bd80 with the distance under 2: the guns of the owner's fleet lying at the port, or -1.
func _owner_guns_at(port: Dictionary, owner: String) -> int:
	var side: Array = fleets if owner == "player" else FleetAI.nation_fleets(nations.get(owner, {}))
	var spot: Vector2 = port.get("water", Vector2.ZERO)
	for fleet in side:
		if (fleet.get("ships", []) as Array).is_empty():
			continue
		var at := fleet_position(fleet)
		if str(fleet.get("port_id", "")) == str(port["id"]) or maxf(absf(at.x - spot.x), absf(at.y - spot.y)) < 2.0:
			return FleetAI.fleet_guns(fleet)
	return -1


## FUN_0012cbb0 (1.3 0x97f10): in each of a quarter of the ports from a random one, the human's
## port loses its sailors for hire (+0x146 set to 0, 0x97fd0..0x97fde), and one of over 5000
## people loses half of them, which ends it. The remake had halved the sailors (read 2026-12-18).
func _epidemic() -> bool:
	if _roll(50) > difficulty:
		return false
	var start := _roll(ports.size())
	for offset in ports.size() >> 2:
		var port: Dictionary = ports[(start + offset) % ports.size()]
		if str(port.get("owner", "")) != "player":
			continue
		port["sailors"] = 0
		if int(port.get("population", 0)) > 5000:
			port["population"] = clampi(int(port["population"]) >> 1, Balance.POPULATION_MIN, Balance.POPULATION_MAX)
			post_report(["port", str(port["id"])], ["news", "Epidemie"], "bad", "escra03", port.get("water", NO_SPOT))
			return true
	return false


## FUN_0012cac0 (1.3 0x97e10): from a random port (rolled first, 0x97e5b), in a quarter of the
## ports, the human's stock of a product above random(50) + 10 (0x97e6b..0x97e75) burns. The
## remake's limit had been random(50), rolled before the port (read 2026-12-18).
func _warehouse_fire() -> bool:
	if _roll(50) > difficulty:
		return false
	var start := _roll(ports.size())
	var limit := _roll(50) + 10
	for offset in ports.size() >> 2:
		var port: Dictionary = ports[(start + offset) % ports.size()]
		for good_id in (port.get("produces", []) as Array).slice(0, 2):
			if stock(port, "player", str(good_id)) > limit:
				set_stock(port, "player", str(good_id), 0)
				post_report(["port", str(port["id"])], ["news", "Brand"], "bad", "escra04", port.get("water", NO_SPOT))
				return true
	return false


## FUN_0010bd80: a fleet of the player's in the port or under 5 pixels off it.
func _fleet_in_port(port: Dictionary) -> bool:
	var spot: Vector2 = port.get("water", Vector2.ZERO)
	for fleet in fleets:
		if (fleet.get("ships", []) as Array).is_empty():
			continue
		if str(fleet.get("port_id", "")) == str(port["id"]):
			return true
		var at := fleet_position(fleet)
		if maxf(absf(at.x - spot.x), absf(at.y - spot.y)) < 5.0:
			return true
	return false


## The harm of 0x12cf9c and 0x12d1c8: the fort is damaged and may fall, the garrison shrinks
## to a quarter plus a random half, every stock goes and the people halve. Only a raid then
## ruins sites, each on random(100) < level x 10 (1.3 0x98600, called at 0x983ed from the raid
## alone; the revolt 0x98420..0x985e0 has no such call, read 2026-12-18), and takes the yard
## half the time.
func _port_harmed(port: Dictionary, raid: bool) -> void:
	if Balance.fort_standing(int(port.get("fort_damage", 0))):
		port["fort_damage"] = clampi(int(port.get("fort_damage", 0)) + 10 + _roll((20 - int(port.get("fort_level", 0))) * 5), 0, 99)
		if int(port["fort_damage"]) >= 99:
			port["fort_repairing"] = false
			port["under_attack"] = 0
			port["fort_ordered"] = int(port.get("fort_level", 0))
			port["fort_cannons"] = 0
			port["fort_shot"] = 0
			port["fort_garrison"] = 0
		var men := int(port.get("fort_garrison", 0))
		port["fort_garrison"] = (men >> 2) + _roll(maxi(1, men >> 1))
	if raid and _roll(100) < 50:
		port["has_shipyard"] = false
	for good_id in (port.get("produces", []) as Array).slice(0, 2):
		set_stock(port, "neutral", str(good_id), 0)
		for owner in (port.get("stocks", {}) as Dictionary).keys():
			set_stock(port, str(owner), str(good_id), 0)
	port["population"] = clampi(int(port.get("population", 0)) >> 1, Balance.POPULATION_MIN, Balance.POPULATION_MAX)
	if not raid:
		return
	var plots: Array = port.get("plots", [])
	var ruins: Array = port.get("plot_ruins", [])
	for index in plots.size():
		if str(plots[index]) != "" and _roll(100) < difficulty * 10:
			if index < ruins.size():
				ruins[index] = plots[index]
			plots[index] = ""
			var owners: Array = port.get("plot_owners", [])
			if index < owners.size():
				owners[index] = ""


## The place in this cell, or -1. A place is [x, y, direction, sub-step]; one from an old save
## has its cell alone and takes a direction and sub-step now.
func treasure_index(cell: Vector2i, direction := -1, sub := -1) -> int:
	for index in treasures.size():
		var place: Array = treasures[index]
		if int(place[0]) != cell.x or int(place[1]) != cell.y:
			continue
		if place.size() < 4:
			place.append_array([_roll(8), _roll(2) + 1])
		if direction < 0 or (int(place[2]) == direction and int(place[3]) == sub):
			return index
	return -1


## The fleet's cell, direction and sub-step (FUN_000d0e90's +0x3e..+0x47) while it is between a
## cell's centre and the next on a one-cell leg, else []. Half way over it has the next cell and the
## turned direction (FUN_000d0c70).
func fleet_step_state(fleet: Dictionary) -> Array:
	var points: Array = fleet.get("lane", [])
	if sea_cell != 8 or str(fleet.get("port_id", "")) != "" or points.size() < 2:
		return []
	var segment := int(fleet.get("segment", 0))
	if segment < 0 or segment >= points.size() - 1:
		return []
	var start: Vector2 = points[segment]
	var finish: Vector2 = points[segment + 1]
	var done := int(fleet.get("segment_progress", 0))
	if done <= 0 or not _one_cell(start, finish):
		return []
	var cell := _sea_cell(start)
	var gap := Vector2i(((finish - start) / float(sea_cell)).round())
	var direction: int = Balance.DIRECTIONS.find(gap)
	var top := 3 if direction % 2 == 1 else 2
	if done > top:
		cell += gap
		direction = (direction + 4) % 8
		done = (Balance.DIAGONAL_MOVES if top == 3 else Balance.STRAIGHT_MOVES) - done
	if done <= 0:
		return []
	return [cell, direction, done]


## 1.3's arrival 0x8dca0 tests every move of the cursor's fleets at 0x8dfb7..0x8e053: at sea with no
## harbor on the cell, the place that matches the fleet's cell, direction and sub-step exactly
## (0x13fa0) is found, worth (random(14) + 2) x 10000. Nothing in the arrival, the board or the
## transfer touches the route: seen on 1.3 (2026-12-19, issue #7), the fleet sails on to its
## course's end with the chests aboard. Not while the human's order bars it (0x9bff0,
## _order_bars_treasure) or a ship of theirs carries object 1, the Schatz (0x9bd80). True when found.
func pass_treasure(fleet: Dictionary) -> bool:
	if _order_bars_treasure() or _carries_schatz():
		return false
	var state := fleet_step_state(fleet)
	if state.is_empty() or treasure_index(state[0], int(state[1]), int(state[2])) < 0:
		return false
	fleet["treasure_at"] = state
	return find_treasure(fleet) > 0


## 1.3 0x9bff0 for the human at the cursor: their order offered and still standing (status 1, which
## 0xef280 at 0x9c01e checks again and lapses if it no longer holds, Missions.lapse_offer) or
## running (status 6 and up, 0xef294). A refused, lapsed or finished order (2..5) bars nothing.
func _order_bars_treasure() -> bool:
	missions.lapse_offer(self)
	return missions.phase in ["active", "offered"]


## 1.3 0x9bd80: a ship in use of the nation's fleets whose object (+0xa) is 1, the Schatz, of any
## nation: chests aboard, or an order's Schatz.
func _carries_schatz() -> bool:
	for fleet: Dictionary in fleets:
		for ship: Dictionary in fleet.get("ships", []):
			if str(ship.get("mission_object", "")) == "schatz":
				return true
	return false


## FUN_000a8d00 at 0xa90a8 (1.3 0x8e02b): a fleet on a place finds random(14) + 2 chests, each
## worth 10000 (0x8e034..0x8e053). Returns the chests. Only the exact point counts (pass_treasure);
## a course ending on a cell's centre finds none. Nothing is paid here: after the board (kind 0x17,
## 0x78410) the transfer opens with the chests on its clipboard (open_treasure), and they are paid
## where they are sold (the kontor's Market, Commands.SellChests) or cashed (cash_chests). Kept on
## the fleet as "chests_found" until then, one count for each board.
## 1.3 strikes nothing off here; the chests aboard bar the next find (0x9bd80, _carries_schatz),
## and the only strike-off is the fleet card's view chooser (0xf2bc2 → 0x14040), which the remake
## has not built. So the place is struck off here in its stead, or a place left behind on the
## clipboard, sold or cashed would pay every time the fleet came back.
## The find is keyed by its place ("x,y", struck off so it is not found twice), which its board
## carries as "treasure", so each board opens its own chests (open_treasure).
func find_treasure(fleet: Dictionary) -> int:
	var state: Array = fleet.get("treasure_at", [])
	fleet.erase("treasure_at")
	if state.is_empty():
		return 0
	var index := treasure_index(state[0], int(state[1]), int(state[2]))
	if index < 0:
		return 0
	var key := "%d,%d" % [int(treasures[index][0]), int(treasures[index][1])]
	treasures.remove_at(index)
	var chests := _roll(14) + 2
	var found: Dictionary = fleet.get("chests_found", {})
	found[key] = chests
	fleet["chests_found"] = found
	# 1.3 0x8e053: kind 0x17, a large board for the fleet (0x78410), which names count x 10000.
	fleet_board(fleet, ["news", "Schatzinsel", ["gold", chests * Balance.CHEST_WORTH]], "good", "escrb01", TREASURE_CODE)
	if Achievements.ours(self, "player"):
		Achievements.earn("treasure")
	reports.back()["treasure"] = key
	return chests


## 1.3 0x78410 after its board, for a human (0x788cb, 0x78922): the transfer (0xae9e0) with the
## fleet and an empty prize side, and the chests of the find on its clipboard (0xa5d20 copies the
## cell into the store at +0x20ec). What is left there at the close is lost (drop_clipboard).
## False when the fleet has no such find waiting (key, its board's "treasure").
func open_treasure(fleet: Dictionary, key: String) -> bool:
	var found: Dictionary = fleet.get("chests_found", {})
	if fleet.is_empty() or not found.has(key):
		return false
	var chests := int(found[key])
	found.erase(key)
	if found.is_empty():
		fleet.erase("chests_found")
	drop_clipboard()
	clipboard_object = {"kind": "schatz", "count": chests, "owner": "player"}
	clipboard["mission"] = chests
	clipboard_place = place_of(fleet)
	return true


## The fleet view's scene 1: FUN_000d3000 on the same list, by the cell.
func at_treasure(at: Vector2) -> bool:
	return treasure_index(Vector2i(int(at.x) / maxi(1, sea_cell), int(at.y) / maxi(1, sea_cell))) >= 0


## FUN_000d6ae0: a computer nation's +0x3038 is 0x1933bc[level]. At level 4 it moves instead: a
## fort beaten by one of its fleets takes off 2, an attack that failed adds 4 (fleet +0x255).
func _nation_nerve() -> void:
	for owner in nations.keys():
		var nation: Dictionary = nations[owner]
		if difficulty < 4:
			nation["strength"] = FleetAI.ODDS_SHARE[clampi(difficulty, 0, 3)]
			continue
		var nerve := int(nation.get("strength", FleetAI.ODDS_SHARE[4]))
		for fleet in FleetAI.nation_fleets(nation):
			nerve += {2: -2, 1: 4}.get(int(fleet.get("attacked", 0)), 0)
			fleet.erase("attacked")
		nation["strength"] = nerve


## FUN_0012c840 at the month change: a town's people follow its work. With r the workforce
## needed (FUN_00109d00) over people + 1: under 1, v = clamp((1 / r - 1) x 8, 0.1, 8) and, over
## 100 people, people - people x v / 100 - v x 15 - random(50); otherwise v = clamp((r - 1) x 4,
## 0.1, 8) and people + people x v / 100 + v x 15 + random(50). Held to 100..50000.
func _people_step() -> void:
	for port in ports:
		var people := int(port.get("population", 0))
		var ratio := float(workforce_needed(port)) / (people + 1.0)
		var next := people
		if ratio < 1.0:
			var pull := clampf((1.0 / ratio - 1.0) * 8.0, 0.1, 8.0)
			if people > 100:
				next = roundi(people - people * pull * 0.01)
				next = roundi(next - pull * 15.0) - _roll(50)
		else:
			var push := clampf((ratio - 1.0) * 4.0, 0.1, 8.0)
			next = roundi(people + people * push * 0.01)
			next = roundi(next + push * 15.0) + _roll(50)
		port["population"] = clampi(next, Balance.POPULATION_MIN, Balance.POPULATION_MAX)


## FUN_0012df60 at the month change: pirates under 500000 gold gain 5000 x level + 1000.
func _pirate_income() -> void:
	if int(pirates.get("gold", 0)) < Balance.PIRATE_RICH_GOLD:
		pirates["gold"] = int(pirates.get("gold", 0)) + Balance.timed(5000 * difficulty + 1000)


## FUN_0012e200, on each nation step: a fort's morale +6 eases by 4 (high is bad).
func _steady_garrisons() -> void:
	for port in ports:
		port["fort_morale"] = clampi(int(port.get("fort_morale", 0)) - 4, 0, 99)


## FUN_000dbad0: 10 on the table at 0x21282c, row the nation wronged, column the one who did it.
## Each battle does this (FUN_00026940, FUN_00026ab0), and each burned site (FUN_00010380,
## FUN_00081dd0).
func resent(victim: String, aggressor: String) -> void:
	var row: Dictionary = resentment.get(victim, {})
	row[aggressor] = int(row.get(aggressor, 0)) + 10
	resentment[victim] = row


## FUN_000dbb40.
func resentment_of(victim: String, aggressor: String) -> int:
	return int((resentment.get(victim, {}) as Dictionary).get(aggressor, 0))


## FUN_000dbb00 at the month change (0xaab8f): every entry falls by 1 down to 0.
func _cool_resentment() -> void:
	for row in resentment.values():
		for aggressor in (row as Dictionary).keys():
			row[aggressor] = maxi(0, int(row[aggressor]) - 1)


## FUN_000dbca0: a row's sum over the nations in play.
func grudge_total(owner: String) -> int:
	var total := 0
	var row: Dictionary = resentment.get(owner, {})
	for aggressor in row.keys():
		# FUN_000dbca0: the nations in play (+0x3035), the pirates only while they are in play.
		if Planner.in_play(self, str(aggressor)) or (str(aggressor) == Planner.PIRATES and FleetAI.pirates_active(self)):
			total += int(row[aggressor])
	return total


## FUN_000dbcf0: of nations 0..3, the row with the largest sum over the nations in play, from
## 20 up, or "".
func most_wronged() -> String:
	var worst := ""
	var most := 0
	for index in 4:
		var owner := Balance.owner_for(index)
		var total := 0
		var row: Dictionary = resentment.get(owner, {})
		for aggressor in row.keys():
			# FUN_000dbca0: the nations in play (+0x3035), the pirates only while they are in play.
			if Planner.in_play(self, str(aggressor)) or (str(aggressor) == Planner.PIRATES and FleetAI.pirates_active(self)):
				total += int(row[aggressor])
		if total > most and total >= 20:
			worst = owner
			most = total
	return worst


## FUN_000dbba0: the nation in play this one resents most, or "".
func worst_foe(owner: String) -> String:
	var worst := ""
	var most := 0
	var row: Dictionary = resentment.get(owner, {})
	for index in 5:
		var other := Planner.PIRATES if index == 4 else Balance.owner_for(index)
		var playing := FleetAI.pirates_active(self) if index == 4 else Planner.in_play(self, other)
		if int(row.get(other, 0)) > most and playing:
			worst = other
			most = int(row[other])
	return worst


## 1.3 0x19b50 (1.0 FUN_000dbc20): the country of 0..3 in play with a human at it that the owner
## resents most, "" when it resents none of them.
func worst_human_foe(owner: String) -> String:
	var worst := ""
	var most := 0
	var row: Dictionary = resentment.get(owner, {})
	for index in 4:
		var other := Balance.owner_for(index)
		if int(row.get(other, 0)) > most and Planner.human(self, other):
			worst = other
			most = int(row[other])
	return worst


## FUN_0012b5e0 at the month change (0xaab79): every plot's age +0x9f and each nation's months
## away from each port, +0x158, grow by one up to 255. A nation with a fleet lying in the port
## starts again at 0. FUN_000d1610 sets the age to 0 when a plot changes; plot_seen stands in
## for that, since the remake changes plots in many places.
func _age_sites() -> void:
	for port in ports:
		var away: Dictionary = port.get("months_away", {})
		for owner in away.keys():
			away[owner] = mini(255, int(away[owner]) + 1)
		# A nation not yet counted has never been here (FUN_000d24a0's 255 at the new game).
		for owner in nations.keys():
			if not away.has(owner):
				away[owner] = 255
		if not away.has("player"):
			away["player"] = 255
		port["months_away"] = away
		var plots: Array = port.get("plots", [])
		var ruins: Array = port.get("plot_ruins", [])
		var ages: Array = port.get("plot_ages", [])
		var seen: Array = port.get("plot_seen", [])
		ages.resize(plots.size())
		seen.resize(plots.size())
		for index in plots.size():
			var state := str(plots[index])
			if state == "" and index < ruins.size() and str(ruins[index]) != "":
				state = "ruin"
			if state != str(seen[index] if seen[index] != null else ""):
				seen[index] = state
				ages[index] = 0
			else:
				ages[index] = mini(255, int(ages[index] if ages[index] != null else 0) + 1)
		port["plot_ages"] = ages
		port["plot_seen"] = seen
	for fleet in fleets:
		_back_in_port(fleet, "player")
	for owner in nations.keys():
		for fleet in FleetAI.nation_fleets(nations[owner]):
			_back_in_port(fleet, owner)


## 1.3 0x963e3..0x96421: chop(12 / TimeFact × 5) × 10, 600 with no TimeFact.
func _site_decay_roll() -> int:
	if Balance.time_fact == 0.0:
		return Balance.SITE_DECAY_BASE * 10
	return int(12.0 / Balance.time_fact * 5.0) * 10


func _back_in_port(fleet: Dictionary, owner: String) -> void:
	var port := port_by_id(str(fleet.get("port_id", "")))
	if not port.is_empty():
		(port.get("months_away", {}) as Dictionary)[owner] = 0


## FUN_0012b3d0 (1.3 0x963d0), on each of the five nation steps. The roll is random(r × 10), r =
## chop(12 / TimeFact × 5), 60 with no TimeFact (0x963e3..0x96421); 1.0 rolled random(480). A site
## 120 months old or more closes on a roll under 5 (1.0: 4); one in a closed port (+0x151) whose
## owner has been away over 24 months closes on a roll under 2. The months away (0x13860) are 0
## for the port's owner and for any owner past 4, so the town's sites never close that way. A
## ruin over 3 months old clears on a roll under 10. The closed sites' owner hears [ProdOld], news 8.
func _decay_sites() -> void:
	var closed := 0
	var old_port := ""
	var parked_closed := {}
	var roll := _site_decay_roll()
	for port in ports:
		var plots: Array = port.get("plots", [])
		var owners: Array = port.get("plot_owners", [])
		var ruins: Array = port.get("plot_ruins", [])
		var ages: Array = port.get("plot_ages", [])
		var away: Dictionary = port.get("months_away", {})
		for index in mini(plots.size(), ages.size()):
			var age := int(ages[index] if ages[index] != null else 0)
			if str(plots[index]) != "":
				var owner := str(owners[index]) if index < owners.size() else ""
				var gone := 0
				if owner != str(port.get("owner", "")) and (owner == "player" or nations.has(owner) or owner == Planner.PIRATES):
					gone = int(away.get(owner, 255))
				var falls := age > Balance.SITE_OLD_MONTHS and _roll(roll) < Balance.SITE_OLD_ROLL
				if bool(port.get("closed", false)) and gone > Balance.SITE_AWAY_MONTHS and _roll(roll) < 2:
					falls = true
				if falls:
					if index < ruins.size():
						ruins[index] = plots[index]
					plots[index] = ""
					if index < owners.size():
						owners[index] = ""
					if owner == "player":
						closed += 1
						if old_port == "":
							old_port = str(port["id"])
					elif Seats.parked(self, owner) and not owner in parked_closed:
						parked_closed[owner] = str(port["id"])
			elif index < ruins.size() and str(ruins[index]) != "" and age > 3 and _roll(roll) < 10:
				ruins[index] = ""
	if closed > 0:
		post_report(["port", old_port], ["news", "ProdOld"], "bad", "escra05")
	# [ProdOld], news kind 8, waits in a parked human's own queue.
	for owner: String in parked_closed:
		Seats.hold_news(self, owner, {"title": ["port", parked_closed[owner]], "body": ["news", "ProdOld"], "mood": "bad", "film": "escra05"})


## FUN_0012b9c0 (1.3 0x96af0), for a human whose month ends below 0. The debt is divided by
## (4 - level) x 2, held to 2..8. While any is left: each ship's crew forgives crew x W and its
## morale worsens by 35; each fort over 25 men likewise; each fort over 25 men loses half of them
## ([0xa] for each such port). Then passes over all the ports, each closing one of the human's
## sites a port, found from a random cell (random(10), random(5)) on, the next cell first, and
## crediting its cost without TimeFact (0x12870), with [9] for each port: while debt is left and
## the last pass closed one (0x96f6b..0x970c4). The gold is then 0 (0x970c9): what the men and
## sites covered past the debt is lost. The queue (0xb4600) takes an entry once, so each port has
## one box of each. The site pass at 0x96c00 is the computers' (+0x3034 clear), who never settle.
func settle_debt() -> void:
	var rate := Balance.WAGE_BY_LEVEL[clampi(difficulty, 0, 4)]
	var debt := -gold / clampi((4 - difficulty) * 2, 2, 8)
	for fleet in fleets:
		for ship in fleet["ships"]:
			if debt > 0:
				debt -= int(ship.get("crew", 0)) * rate
				ship["morale"] = mini(99, int(ship.get("morale", 0)) + 35)
	var mine: Array = ports.filter(func(port: Dictionary) -> bool: return str(port.get("owner", "")) == "player")
	for port in mine:
		if debt > 0 and int(port.get("fort_garrison", 0)) > 25:
			debt -= int(port["fort_garrison"]) * rate
			port["fort_morale"] = mini(99, int(port.get("fort_morale", 0)) + 35)
	# The news queue's entries carry the port (0x12bdc2, 0x12bc1c), which the board names.
	var deserted: Array = []
	for port in mine:
		if debt > 0 and int(port.get("fort_garrison", 0)) > 25:
			var men := int(port["fort_garrison"])
			port["fort_garrison"] = men >> 1
			debt -= (men - (men >> 1)) * rate
			deserted.append(str(port["id"]))
	var ruined: Array = []
	var closing := true
	while debt > 0 and closing:
		closing = false
		for port in ports:
			var plots: Array = port.get("plots", [])
			var owners: Array = port.get("plot_owners", [])
			var column := _roll(10)
			var cell := column + _roll(5) * 10
			for tries in 50:
				if debt <= 0:
					break
				cell = (cell + 1) % 50
				if cell >= plots.size() or str(plots[cell]) == "" or cell >= owners.size() or str(owners[cell]) != "player":
					continue
				debt -= site_cost(str(plots[cell]), false)
				var ruins: Array = port.get("plot_ruins", [])
				if cell < ruins.size():
					ruins[cell] = plots[cell]
				plots[cell] = ""
				owners[cell] = ""
				closing = true
				if str(port["id"]) not in ruined:
					ruined.append(str(port["id"]))
				break
	gold = 0
	# mess1 (0x160e7, 1.3's 0xdcce1) follows every unsettled month, in the warning box.
	reports.append(said({"warning": "mess1", "title": "", "body": ["text", "MESSAGE", "mess1"], "mood": "bad"}))
	notices.append(str(reports.back()["body"]))
	for port_id in deserted:
		post_report(["port", port_id], ["news", "Dessert"], "bad", "escra07")
		# FUN_000c14a0 asks 15 + i % 3 (read 2026-11-09).
		reports[reports.size() - 1].merge({"box_song": 15, "box_spread": 3})
	for port_id in ruined:
		post_report(["port", port_id], ["news", "ProdCost"], "bad", "escra04")
		# FUN_000c0620 asks 15 + i % 3 (read 2026-11-09).
		reports[reports.size() - 1].merge({"box_song": 15, "box_spread": 3})


## FUN_000d92a0, the month's pay: the crews at the level's rate, halved as one sum.
## FUN_000d9a20: a quarter of the people of each of the player's ports, a month (FUN_000d9ab0).
## The goal page's table, nation by nation: the shares of the ships and the ports, and the two
## together at one to five ([SzielGewichtung]). Read off the real game: a nation with no ship
## still shows 1%.
func goal_shares() -> Array:
	# 0x5e360..0x5e4cb: the nations in play (+0x3035) only; each one's ships present in its fleets
	# (FUN_000d65c0) and its ports (FUN_000d3160). A share is 100 × its count / all, 0 with none
	# while others have some, and 100 / the nations in play when nobody has any; the goal's figure
	# is (ships + 5 × ports) / 6.
	var owners: Array = []
	for number in 4:
		var owner := Balance.owner_for(number)
		if owner == "player" or nations.has(owner):
			owners.append(owner)
	var ship_list := {}
	var ports_held_by := {}
	var all_ships := 0
	var all_ports := 0
	for owner: String in owners:
		var count := 0
		var fleets_of: Array = fleets if owner == "player" else FleetAI.nation_fleets(nations.get(owner, {}))
		for fleet in fleets_of:
			count += (fleet.get("ships", []) as Array).size()
		ship_list[owner] = count
		ports_held_by[owner] = ports_held(owner)
		all_ships += count
		all_ports += int(ports_held_by[owner])
	var even := 100 / maxi(1, owners.size())
	var share := func(count: int, total: int) -> int:
		if count > 0:
			return 100 * count / total
		return 0 if total > 0 else even
	var out: Array = []
	for owner: String in owners:
		var ship_share: int = share.call(int(ship_list[owner]), all_ships)
		var port_share: int = share.call(int(ports_held_by[owner]), all_ports)
		out.append([owner, ship_share, port_share, (ship_share + 5 * port_share) / 6])
	return out


## The last day before a round starts, in the long form: a letter's deadline, "14. Februar 1500".
func round_end_text(round_number: int) -> String:
	var next := _round_start(round_number)
	var last_day := int(next[0]) - 1
	var month_number := int(next[1])
	var the_year := int(next[2])
	if last_day < 1:
		month_number = posmod(month_number - 2, 12) + 1
		the_year -= 1 if month_number == 12 else 0
		last_day = int(Balance.MONTH_DAYS[month_number - 1])
	return "%s %s %d" % [GameText.day(last_day), GameText.text("MAIN", Balance.LONG_MONTHS[month_number - 1]), the_year]


## The book's graph: each round's wealth by nation. FUN_000da800 keeps 118 months.
func log_wealth() -> void:
	var entry := {"at": date_text()}
	for number in 4:
		var owner := Balance.owner_for(number)
		entry[owner] = total_wealth(owner)
	wealth_log.append(entry)
	if wealth_log.size() > WEALTH_MONTHS:
		wealth_log.pop_front()


## When the present rank was reached, for the book.
func rank_since_text() -> String:
	return rank_date_text(maxi(Balance.RANK_NAMES.find(rank), 0))


func rank_date_text(index: int) -> String:
	var at: Array = _round_start(int(rank_months.get(index, 0)))
	return "%s %s %d" % [GameText.day(int(at[0])), Balance.month_name(int(at[1])), int(at[2])]


func port_taxes() -> int:
	var total := 0
	for port in ports:
		if str(port.get("owner", "")) == "player":
			# 1.3 at 0x18243: population x 0.25 x TimeFact, chopped port by port (0x126a3a).
			total += int(int(port.get("population", 0)) * 0.25 * Balance.time_fact)
	return total


## FUN_000d1180 and FUN_000d94c0: a site's month, its output 0x1931e8 x the good's price / 80,
## held to 1..2000, x TimeFact (0x17e8b). Without by_time it is 0x12870, as the debt credits it.
func site_cost(good_id: String, by_time := true) -> int:
	var good: Dictionary = goods.get(good_id, {})
	var output := int(Balance.site_output[clampi(int(good.get("frame", 0)), 0, 15)])
	var cost := clampi(output * Balance.goods_price(int(good.get("base_price", 0)), price_word) / 80, 1, 2000)
	return Balance.timed(cost) if by_time else cost


## FUN_0010e9b0: no other nation knows the port (FUN_000d2430).
func first_to_find(port_id: String) -> bool:
	for nation in nations.values():
		if port_id in (nation.get("known", []) as Array):
			return false
	return true


func ship_wages() -> int:
	var men := 0
	for fleet in fleets:
		for ship in fleet["ships"]:
			men += int(ship.get("crew", 0))
	return Balance.timed((men * Balance.WAGE_BY_LEVEL[clampi(difficulty, 0, 4)]) >> 1)


## The book's [Monatssold]: a whole month for one ship, whatever the map's round.
func ship_month_pay(ship: Dictionary) -> int:
	return (int(ship.get("crew", 0)) * Balance.WAGE_BY_LEVEL[clampi(difficulty, 0, 4)]) >> 1


## FUN_000d92a0: the garrisons of the nation's ports at twice the rate, halved as one sum.
func fort_wages() -> int:
	var men := 0
	for port in ports:
		if str(port.get("owner", "")) == "player":
			men += int(port.get("fort_garrison", 0))
	return Balance.timed((men * Balance.WAGE_BY_LEVEL[clampi(difficulty, 0, 4)] * 2) >> 1)


## FUN_000aa0d0's tests: world rule, every other nation out and a port held; or the ports;
## or the wealth.
func goal_reached(owner: String) -> bool:
	match goal:
		Balance.GOAL_PORTS:
			return ports_held(owner) >= goal_ports
		Balance.GOAL_WEALTH:
			# 1.3 0x8f065: worked out afresh, and kept for the month.
			return keep_wealth(owner) >= goal_wealth
	return owner == "player" and nations.is_empty() and ports_held() > 0


## FUN_000b9dd0: each nation has 200 names and takes the next, round and round. MAP.INI's
## Shipnames1..5 say which list; the northern map has its own.
func name_ship(ship: Dictionary, owner: String) -> void:
	if _ship_names.is_empty():
		var parsed = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/ship_names.json"))
		_ship_names = parsed if parsed is Dictionary else {}
	var nation := clampi(Balance.nation_index(owner), 0, 4)
	var names: Array = _ship_names.get(str(Balance.ship_lists[nation]), [])
	if names.is_empty():
		return
	var turn := int(ship_name_turn.get(nation, 0))
	ship["name"] = str(names[turn % names.size()])
	ship_name_turn[nation] = (turn + 1) % names.size()


## The human's win by the goal (FUN_000c7a90): NEWS.TXT [TextWinnerWorld], [TextWinnerHarbour] or
## [TextWinnerFortune].
func _win_key() -> String:
	match goal:
		Balance.GOAL_PORTS:
			return "TextWinnerHarbour"
		Balance.GOAL_WEALTH:
			return "TextWinnerFortune"
	return "TextWinnerWorld"


## FUN_000a8a50: every fleet of the human's at sea looks out (look_out_fleet). The step looks out
## for each fleet in its walk (_walk_step); this is the whole table at once, for the tests.
func look_out() -> void:
	stand_fleets("player")
	for fleet in fleets:
		look_out_fleet(fleet)


## 1.3 0x8d9d0(fleet, tell): a fleet that is not berthed checks every fleet that is not on its own
## table (0x15cf0). 0x9ac00 wants the two on the very same point. A meeting goes on the fleet's
## table and the nation's (0x15c90, 0x15f20), on both for two fleets of one nation, and is news
## (kind 2) unless tell is off, but not for a fleet of the same nation lying in port (0x8dae1).
## FUN_0010e210 takes it off the fleet's table once they part (_prune_met). The step calls it at
## the fleet's turn (0x8fc7a) and after each call that counts (0x8fd9e); the arrival with tell off
## for a fleet the harbor turned away for its fee (0x8dd1c). The other nations' fleets are those of
## stand_fleets.
func look_out_fleet(fleet: Dictionary, tell := true) -> void:
	if str(fleet.get("port_id", "")) != "" or (fleet.get("ships", []) as Array).is_empty():
		return
	var met: Dictionary = fleet.get("met", {})
	var seen: Array = []
	# 1.3 0x8d9d0 walks the nations 0..4 and their 20 fleets and posts code 2 once (0x8db22),
	# for the first it meets that is not one of the nation's own lying in port (0x8dae1): the
	# news's second object, its nation and slot (0x8db2d..0x8db3e). Which of them the player
	# is told of, by the options, is the dispatcher's (note_dropped, 0xc1caf..0xc1dbc).
	var first: Array = []
	var first_rank := 1 << 30
	for pair: Array in _stand.get(point_of(fleet), []):
		var other: Dictionary = pair[1]
		var id := str(other.get("id", ""))
		if met.has(id) or (other.get("ships", []) as Array).is_empty():
			continue
		met[id] = true
		sighted[id] = pair[0]
		if tell:
			notices.append(GameText.ui("%s sights the fleet %s.") % [str(fleet.get("name", "A fleet")), str(other.get("name", ""))])
		if str(pair[0]) not in seen:
			seen.append(str(pair[0]))
		var rank := _sight_rank(str(pair[0]), other)
		if rank < first_rank:
			first_rank = rank
			first = [str(pair[0]), id]
	for other in fleets:
		var other_id := str(other.get("id", ""))
		if other == fleet or met.has(other_id) or (other.get("ships", []) as Array).is_empty() or point_of(other) != point_of(fleet):
			continue
		# 0xa8b8c: both fleets take the other on their tables.
		met[other_id] = true
		var theirs: Dictionary = other.get("met", {})
		theirs[str(fleet.get("id", ""))] = true
		other["met"] = theirs
		# 0x8dae1: one of the nation's own lying in port is no news.
		if str(other.get("port_id", "")) != "":
			continue
		if tell:
			notices.append(GameText.ui("%s sights the fleet %s.") % [str(fleet.get("name", "A fleet")), str(other.get("name", ""))])
		if "player" not in seen:
			seen.append("player")
		var own_rank := _sight_rank("player", other)
		if own_rank < first_rank:
			first_rank = own_rank
			first = ["player", other_id]
	fleet["met"] = met
	# Code 2 (FUN_0009bf00): [FlotteInSicht] or [FlottenInSicht] with the flags on the board. The
	# words are counted again as the board opens (count_sighting).
	if tell and not first.is_empty():
		reports.append(said({"title": fleet_said(fleet), "body": _sight_body(fleet), "mood": "", "film": "escrd02", "at": fleet_position(fleet), "flags": seen,
			"fleet_id": str(fleet.get("id", "")), "nation": human_nation, "sighted": {"owner": first[0], "id": first[1]}}))


## The sight news's words: the board counts what the lookout steps through as it opens (1.3
## 0xd57fd: 0x9b020, less one for a harbor on the cell, 0x9a800), so the fleets in sight then.
func _sight_body(fleet: Dictionary) -> Array:
	var count := in_sight(fleet).filter(func(item: Dictionary) -> bool: return item.has("fleet")).size()
	return ["news", "FlotteInSicht"] if count <= 1 else ["news", "FlottenInSicht", count]


## 1.3 0xd57fd..0xd5880: the sight news's board counts the fleets in sight as it opens, not where
## the news was made (Game._present_report). A fleet gone keeps the words it had.
func count_sighting(report: Dictionary) -> void:
	if str(report.get("film", "")) != "escrd02":
		return
	var fleet := fleet_by_id(str(report.get("fleet_id", "")))
	if fleet.is_empty():
		return
	var made: Dictionary = report.get("said", {})
	made["body"] = _sight_body(fleet)
	report["said"] = made
	report["body"] = say(made["body"])


## Where 0x8d9d0 meets a fleet in its walk: by nation number (the player's own at theirs), then
## by slot (fleet_letter for the player's, the nation's list for a computer's).
func _sight_rank(owner: String, other: Dictionary) -> int:
	var slot := 99
	if owner == "player":
		slot = fleet_letter(other)
		if slot < 0:
			slot = 20 + fleets.find(other)
	else:
		var list: Array = FleetAI.nation_fleets(pirates if owner == Planner.PIRATES else nations.get(owner, {}))
		slot = maxi(0, list.find(other))
	return Balance.nation_index(owner) * 1000 + slot


## The small news's codes by their film (1.3 0xd5380's table at 0xd524c, code − 1 to the film):
## the code the dispatcher 0xc1af0 tests.
const NOTE_CODES := {
	"escrd01": 1, "escrd02": 2, "escrd03": 4, "escrd04": 5, "escrd05": 6, "escrd06": 7, "escrd07": 8,
	"escrd08": 9, "escrd09": 0xa, "escrd10": 0xb, "escrd11": 0xc, "escrd12": 0xd, "escrd13": 0xe,
	"escrd14": 0x10, "escrd15": 0x12, "escrd17": 0x14, "escrd19": 0x16, "escrd20": 0x18, "escrd21": 0x19,
}
## 0xc1c17..0xc1ca3: what a fleet under an order (+0x253 not 0) is not told: [Verpflegung],
## [ImHafen], [Hafenverlassen], [ZielBef], [ZielGes], [ZielGeb], [ZielSee]; and fleets in sight
## unless the order is the patrol (6).
const NOTE_CODES_ORDERED := [0x12, 0xa, 4, 5, 6, 7, 9]


## 1.3 0xc1af0 once it has taken the small news from its queue (0xd50f0, 0xc1b78): true when the
## news goes unshown. A news of another nation goes (0xc1bdd); for a fleet under an order the codes
## above go (0xc1bfc..0xc1ca3); fleets in sight go by the options board (0xc1caf..0xc1d0d): an own
## fleet by EigeneFlotten (bit 2), a peace partner's never, another's by GegnerFlotten (bit 4);
## [Hafenverlassen] by HafenVerlassen (bit 8, 0xc1d0f) and [ZielBef] by HafenErreicht (bit 0x10,
## 0xc1d2f). The bits are the options board's rows (screens.md, "The options board"). What the
## dispatcher keeps of an own fleet's sighting by the step (0xc1d4f..0xc1dbc) is Game's.
##
## A news whose object is no fleet goes first (0xc1b85..0xc1b9b: the ref's valid byte and its
## fleet byte). Every queued news the remake makes names its fleet (fleet_news, fleet_board,
## look_out), so only one from an older save has none. The ref stays valid when the fleet is gone
## ([Flottenverlust], and a fleet that lost its last ship on a large board's kind), so the news is
## still told.
func note_dropped(report: Dictionary) -> bool:
	if str(report.get("fleet_id", "")) == "":
		return true
	if report.has("nation") and int(report["nation"]) != human_nation:
		return true
	var code := int(report.get("news_code", NOTE_CODES.get(str(report.get("film", "")), 0)))
	var fleet := fleet_by_id(str(report.get("fleet_id", "")))
	var task := int(fleet.get("task", 0))
	if task != 0 and (code in NOTE_CODES_ORDERED or (code == 2 and task != FleetAI.ORDER_PATROL)):
		return true
	if code == 2:
		var owner := str((report.get("sighted", {}) as Dictionary).get("owner", ""))
		if owner == "player":
			return not bool(options["sight_own"])
		if owner != "" and not Diplomacy.has(self, "player", "peace", owner):
			return not bool(options["sight_foe"])
	elif code == 4:
		return not bool(options["port_left"])
	elif code == 5:
		return not bool(options["port_reached"])
	return false


## FUN_000a8a50 for a computer's fleet: only its own table, with no news. FUN_000a9170 reads it.
func note_meetings(fleet: Dictionary) -> void:
	if str(fleet.get("port_id", "")) != "":
		return
	var met: Dictionary = fleet.get("met", {})
	for pair: Array in fleets_at(point_of(fleet)):
		met[str(pair[1].get("id", ""))] = true
	if not met.is_empty():
		fleet["met"] = met


## FUN_0010e210, after each move: whoever no longer stands on the fleet's point leaves its table.
func _prune_met(fleet: Dictionary) -> void:
	var met: Dictionary = fleet.get("met", {})
	if met.is_empty():
		return
	if str(fleet.get("port_id", "")) != "":
		fleet.erase("met")
		return
	var point := point_of(fleet)
	var here := {}
	for pair: Array in fleets_at(point):
		here[str(pair[1].get("id", ""))] = true
	for id: String in met.keys():
		var own := fleet_by_id(id)
		if not here.has(id) and (own.is_empty() or point_of(own) != point):
			met.erase(id)


## 1.3 0x8fda3..0x8fe07, after the look-out of a human's call that counts: a fleet not waiting
## (+0x24e, stranded) that is held where it now stands (0x8e0e0, FleetAI.held_up) is told
## [Aufgehalten]. The push 0xd50a0 doubles nothing; the move's own hold (0x8e389) keeps the calls
## after it from asking again, and 1.0's once a step (0xabd2d) is gone.
func _hold_news(fleet: Dictionary) -> void:
	if bool(fleet.get("stranded", false)) or not FleetAI.held_up(self, fleet, "player"):
		return
	# 1.3 0x8e0e0 finds the holder in the lookout's walk; 0xd51d0 then takes the waiting sight news
	# of this fleet and that one out of the queue (kind 2, the holder's nation and slot), and the
	# push 0x8fe07 gives [Aufgehalten] the holder as parameters 1 and 2, its second object (0xc1ded).
	var holder := _holder_of(fleet)
	var id := str(fleet.get("id", ""))
	if not holder.is_empty():
		var holder_id := str(holder.get("id", ""))
		for index in range(reports.size() - 1, -1, -1):
			var report: Dictionary = reports[index]
			if str(report.get("film", "")) == "escrd02" and str(report.get("fleet_id", "")) == id \
					and str((report.get("sighted", {}) as Dictionary).get("id", "")) == holder_id:
				reports.remove_at(index)
	fleet_news(fleet, ["news", "Aufgehalten"], "escrd21")
	if not holder.is_empty() and not reports.is_empty() and str(reports.back().get("fleet_id", "")) == id:
		reports.back()["second"] = {"fleet": str(holder.get("id", ""))}


## The fleet holding this one up: the first in FleetAI.held_up's own walk that passes its tests
## (1.3 0x8e0e0: on the very point, may attack it, not having it on its own table, odds of 10 or
## more). held_up says only whether one does, so the walk is taken again here.
func _holder_of(fleet: Dictionary) -> Dictionary:
	var id := str(fleet.get("id", ""))
	for pair: Array in fleets_at(point_of(fleet)):
		var foe: Dictionary = pair[1]
		if (foe.get("met", {}) as Dictionary).has(id) or (foe.get("ships", []) as Array).is_empty():
			continue
		if FleetAI.may_attack_fleet(self, str(pair[0]), foe, "player", fleet) and FleetAI.odds(self, str(pair[0]), foe, fleet) >= 10:
			return foe
	return {}


## FUN_0010e2c0 at the human's round end (FUN_000aa910): the fleets' tables are pruned and the
## nation's is drawn again from them, with every foreign fleet lying at one of the nation's ports
## (FUN_000d2a60) and every one carrying its mission object (ship +0xa, +0xb: the nation's own).
func _close_sightings() -> void:
	stand_fleets("player")
	sighted.clear()
	for fleet in fleets:
		_prune_met(fleet)
		for id: String in fleet.get("met", {}):
			if fleet_by_id(id).is_empty():
				sighted[id] = true
	for pair in foreign_fleets():
		var other: Dictionary = pair[1]
		if (other.get("ships", []) as Array).is_empty():
			continue
		var id := str(other.get("id", ""))
		if sighted.has(id):
			sighted[id] = pair[0]
		var cell := _sea_cell(fleet_position(other))
		for port in ports:
			if str(port.get("owner", "")) == "player" and _sea_cell(Vector2(port.get("water", Vector2.ZERO))) == cell:
				sighted[id] = pair[0]
		for ship in other["ships"]:
			if str(ship.get("mission_object", "")) != "" and Missions.owner_of(ship) == "player":
				sighted[id] = pair[0]


## The point FUN_0010cd30 and FUN_0010d1b0 compare.
func point_of(fleet: Dictionary) -> Vector2i:
	return Vector2i(fleet_position(fleet).floor())


## The other nations' fleets by point. They lie still through a nation's steps (FUN_000ab095 walks
## the cursor's nation only), so one look serves its round.
func stand_fleets(owner: String) -> void:
	_stand.clear()
	for side in FleetAI._fleet_sides(self):
		if str(side[0]) == owner:
			continue
		for other in side[1]:
			if (other.get("ships", []) as Array).is_empty():
				continue
			var point := point_of(other)
			if not _stand.has(point):
				_stand[point] = []
			_stand[point].append([str(side[0]), other])


func fleets_at(point: Vector2i) -> Array:
	return _stand.get(point, [])


## [owner, fleet] for every fleet of the computers and the pirates.
func foreign_fleets() -> Array:
	var out: Array = []
	for owner in nations.keys():
		for other in FleetAI.nation_fleets(nations[owner]):
			out.append([owner, other])
	for other in FleetAI.nation_fleets(pirates):
		out.append([Planner.PIRATES, other])
	return out


## The sighted fleets still afloat, as [owner, fleet]. FUN_0010b8e0 shows no others.
func sighted_fleets() -> Array:
	return foreign_fleets().filter(func(pair: Array) -> bool: return sighted.has(str(pair[1].get("id", ""))) and not (pair[1].get("ships", []) as Array).is_empty())


func sighted_fleet(fleet_id: String) -> Array:
	for pair in sighted_fleets():
		if str(pair[1].get("id", "")) == fleet_id:
			return pair
	return []


## A round's first day as [day, month, year]: a whole month, or its share by the time factor.
func _round_start(round_number: int) -> Array:
	var months := calendar_start + roundi(round_number * Balance.time_fact)
	var first := 1
	if Balance.time_fact < 1.0:
		months = calendar_start + int(round_number * Balance.time_fact)
		var length := int(Balance.MONTH_DAYS[months % 12])
		first += int((round_number % maxi(1, roundi(1.0 / Balance.time_fact))) * length * Balance.time_fact)
	return [first, months % 12 + 1, months / 12]


## 0x27180: the round that just ended, "1. Feb - 14. Feb 1500"; the one before round_number.
func period_text(round_number := -1) -> String:
	var now := calendar_rounds if round_number < 0 else round_number
	var from := _round_start(now - 1)
	var next := _round_start(now)
	var last_day := int(next[0]) - 1
	var last_month := int(next[1])
	if last_day < 1:
		last_month = int(from[1]) if Balance.time_fact <= 1.0 else posmod(last_month - 2, 12) + 1
		last_day = int(Balance.MONTH_DAYS[last_month - 1])
	return "%s %s - %s %s %d" % [GameText.day(int(from[0])), Balance.month_name(int(from[1])), GameText.day(last_day), Balance.month_name(last_month), int(from[2])]


## 0x27450: the round that starts, with the month's long name, "15. Februar 1500".
func round_text(round_number := -1) -> String:
	var at := _round_start(calendar_rounds if round_number < 0 else round_number)
	return "%s %s %d" % [GameText.day(int(at[0])), GameText.text("MAIN", Balance.LONG_MONTHS[int(at[1]) - 1]), int(at[2])]


func _on_new_month() -> void:
	var human_month := human_month_at_turn
	human_month_at_turn = true
	_cool_resentment()
	if human_month:
		books["month_earn"] = 0
		books["month_spend"] = 0
		books["month_start"] = gold
	if outfitting:
		roll_wind()
	_age_sites()
	_people_step()
	_nation_nerve()
	# FUN_0012df10: every fleet's waiting byte +0x24e is cleared.
	for fleet in fleets:
		fleet.erase("stranded")
	for owner in nations.keys():
		for fleet in FleetAI.nation_fleets(nations[owner]):
			fleet.erase("stranded")
	_pirate_income()
	for _pass in Balance.YARD_PASSES_PER_MONTH:
		advance_yards()
		refill_pools()
		drift_port_bytes()
		step_town_levels()
		FortAI.repair_step(self)
		step_close_timers()
		production_step()
		_decay_sites()
		_steady_garrisons()
	advance_fort_construction()
	price_word += 1
	# The human's rank and the round end came as the human's round ended (_human_round_over), and
	# each computer banked its score as its own round ended (_nation_round_end, bank_score).
	if human_month:
		missions.tick_month(self)
		_settle()


## A human's month end that isn't the table's last: only what is theirs, and their own win.
func _seat_month() -> void:
	books["month_earn"] = 0
	books["month_spend"] = 0
	books["month_start"] = gold
	update_rank(price_word, false)
	missions.tick_month(self)
	_settle()


## FUN_00015bc0, the human's settlement: the king's money, the taxes, then the sites' costs.
func _settle() -> void:
	var booty := int((books["earn"] as Dictionary).get("pirate booty", 0))
	var capital := gold - (booty - int(statement.get("booty_seen", 0)))
	var taxes := 0
	var king := 0
	var warehouse := 0
	var fees := fees_due
	fees_due = 0
	if fees > 0:
		earn("fees", fees)
	if outfitting:
		# 1.3 0x18050 (1.0 FUN_000d9890): 500 x TimeFact, and the pending discovery bonus unscaled.
		king = Balance.timed(Balance.KING_PROTECTION) + discovery_bonus
		earn("protection", king)
		discovery_bonus = 0
		warehouse = kontor_due
		earn("goods_sale", kontor_due)
		kontor_due = 0
		taxes = port_taxes()
		earn("tax", taxes)
	var production_before := int((books["spend"] as Dictionary).get("production", 0))
	for port in ports:
		var plots: Array = port["plots"]
		var owners: Array = port.get("plot_owners", [])
		for index in plots.size():
			var good_id := str(plots[index])
			if good_id == "":
				continue
			var site_owner := "player"
			if index < owners.size() and str(owners[index]) != "":
				site_owner = str(owners[index])
			if site_owner == "player":
				pay("production", site_cost(good_id))
	var wages := 0
	if outfitting:
		wages = ship_wages() + fort_wages()
		pay("ship_wages", ship_wages())
		pay("fort_wages", fort_wages())
		if gold < 0:
			settle_debt()
	# FUN_00014f00's figures, kept for the statement on the human's next round start.
	# The round and the payers by number too, so the words follow the language (apply_names).
	var protection_by := {}
	var support := {}
	var month_support: Dictionary = books.get("month_support", {})
	for number in 4:
		if number != Balance.player_nation:
			protection_by[Balance.nation_names[number]] = int(month_support.get(Balance.NATION_IDS[number], 0))
			support[number] = int(month_support.get(Balance.NATION_IDS[number], 0))
	books["month_support"] = {}
	statement = {
		"round": calendar_rounds, "support": support,
		"capital": capital, "last_month": period_text(), "month": round_text(), "protection_by": protection_by, "fees": fees, "warehouse": warehouse,
		"pirates": booty - int(statement.get("booty_seen", 0)), "production": int((books["spend"] as Dictionary).get("production", 0)) - production_before,
		"wages": wages, "taxes": taxes, "king": king, "total": gold, "booty_seen": booty,
	}

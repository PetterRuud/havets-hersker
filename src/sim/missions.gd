class_name Missions
extends RefCounted

## One mission at a time, from DATA/MISSION.INI.
## FUN_000865b0 loads MISSION_### and, when the order can be given, sets the
## status byte to 1 and counts it. FUN_0009d4f0 will not roll another while
## that byte is 1. Refusing pays nothing. Gold in LOHNGELD and STRAFEGELD is
## applied, and the other rewards and penalties are carried out (_reward, _penalty).
##
## FUN_00088390 starts an order by type. Ware waits for the object at the start
## harbor's kontor (status 7) and carries it once loaded (8). Eskort builds a
## fluyt fleet at the start harbor that carries it (9). Hafen waits for the goal
## harbor to change hands (12). FUN_000889a0 completes a carried order when that
## fleet enters the goal harbor. Kapern (10) and flotte (11) hunt a rival fleet.

const CATALOG_PATH := "res://src/data/missions.json"
const ROLL_TRIES := 100
# FUN_00088390: d3e40 with 0x28 and d4020 with 0x320 on the new escort ship.
const ESCORT_HULL := "fluyt"
const ESCORT_CREW := 40
const ESCORT_PROVISIONS := 800

const MIN_SEA_DISTANCE := 0x50
const MAX_FLEETS := 20
const OBJECT_NAMES := {
	"schatz": 1, "nahrung": 2, "waffen": 3, "pelzmantel": 4, "krone": 5, "dokument": 6, "statue": 7, "frau": 8,
	"pirat": 9, "botschafter": 10, "buerger": 11, "soldaten": 12, "gefangene": 13, "steuern": 14,
	"eskorte": 15,
}
# The code in the table at 0x190a86, which is also the object's frame in GSGOODS. Schatz has 16.
const OBJECT_FRAMES := {
	"schatz": 16, "nahrung": 2, "waffen": 3, "pelzmantel": 4, "krone": 5, "dokument": 6, "statue": 7, "frau": 8,
	"pirat": 9, "botschafter": 10, "buerger": 11, "soldaten": 12, "gefangene": 13, "steuern": 14,
	"eskorte": 15,
}
## Kind 15, the escort's: 1.3's accept puts it on the fluyt (0xef729..0xef74a) and sets the order's
## +0x21 to it (0xef7a1). The transfer will not move it (0xaa94f, 0xaad53, 0xabcd4).
const ESCORT_OBJECT := "eskorte"
var catalog: Array = []
var phase := ""
## The harbors the last _fits drew.
var _fit_start := ""
var _fit_goal := ""
var mission_id := 0
## The gold before the reward: seen on the real game, the bar has the old sum until the board shuts.
var paid_from := -1
var months_left := 0
var deadline := 0
## "waiting" for the kontor pickup, "carrying" (a ware order's object aboard a ship or on the
## transfer's clipboard, or the escort under way), "harbor", or "open".
var stage := ""
## The escort's fleet as it was launched (the order's +0x26), kept for the record and an older save.
## The escort is borne as a ware order's object is: by the ship with kind 15 (ESCORT_OBJECT).
var carrier := ""
## Capture and fleet orders: the fleet aimed at (+0x1a nation, +0x1e fleet).
var target_fleet := ""
var target_owner := ""
var target_name := ""
var target_land := ""
var deadline_text := ""
## How target_name was made (World.fleet_said), and the round deadline_text names: kept beside the
## words so the letter follows the language (name_again). Saved when there; a save from before
## 2026-12-18 has the words alone (SaveGame.MISSION_KEPT).
var target_said: Variant = ""
var deadline_round := -1
## +0x1e after the order ends: the fleet the reward and penalty fall on.
var completed_by := ""
## The rank dword at 0x212910, Kaufmann 0 through Herrscher der Meere 7.
var rank := 0
## The offer's pay, +0x2f: 1.3 reads the order for the offer (0xee44e..0xee482) and stores LOHNGELD x
## (the cursor's rank + 1), held to 0..99999999, so a rank gained while it runs does not raise it.
## -1 for none (a save from before 2026-12-20, which pays at the rank now).
var offer_pay := -1
var start_port := ""
var goal_port := ""
var start_name := ""
var goal_name := ""
## +0xc9, @bshafen@: the goal port (0x88c97), or the port a yard, fort expansion, site or
## burning landed on (0x891ab, 0x8928a, 0x8988c, 0x89995). Reset to none (0x86514).
var reward_name := ""
## The port reward_name names, by id, so the name follows the language (name_again).
var reward_port := ""
## +0xcd: the standard letter when the end came down to gold (0x88cb7..): STDLOHN for a reward paid
## as money, STDSTRAFE for a fine, stdpleite for a fine with no gold to take. The board shows it in
## place of the mission's own letter, with the coins (FUN_00089c80, FUN_00089ca0, FUN_0009d8e0).
var gold_letter := ""
## The gold that changed hands, written into @lohngeld@ (+0x27) or @strafegeld@ (+0x2c).
var paid_gold := 0
var offered := 0
var refused := 0
var accepted := 0
var succeeded := 0
var failed := 0
var points := 0
var rng := RandomNumberGenerator.new()

var _by_id: Dictionary = {}


func load_catalog(path: String = CATALOG_PATH) -> void:
	catalog.clear()
	_by_id.clear()
	var text := FileAccess.get_file_as_string(path)
	if text == "":
		push_error("Mission file is missing: %s" % path)
		return
	var data = JSON.parse_string(text)
	if typeof(data) != TYPE_DICTIONARY:
		push_error("Mission file is not an object: %s" % path)
		return
	for entry in data.get("missions", []):
		if typeof(entry) != TYPE_DICTIONARY:
			continue
		catalog.append(entry)
		_by_id[int(entry.get("id", 0))] = entry


func reset() -> void:
	phase = ""
	mission_id = 0
	months_left = 0
	deadline_round = -1
	start_port = ""
	goal_port = ""
	start_name = ""
	goal_name = ""
	reward_name = ""
	reward_port = ""
	gold_letter = ""
	paid_gold = 0
	offer_pay = -1
	_clear_stage()
	offered = 0
	refused = 0
	accepted = 0
	succeeded = 0
	failed = 0
	points = 0


func seed(value: int) -> void:
	rng.seed = value


func current() -> Dictionary:
	return _by_id.get(mission_id, {})


func consider_offer(world: World) -> void:
	# FUN_0009d4f0 (1.3: 0x9c390). An offer already on the board, or a result the player has not
	# closed, blocks another roll. Both callers, the round's start at 0xaa5e0, pass mode 11: any
	# order, 1 + random(MAXMISSIONS), up to 100 tries. The function's rank tiers (mode 0) have no
	# caller in either build, so a new captain can draw any order that fits.
	if phase != "" or catalog.is_empty():
		return
	# FUN_0009cf90: no roll while an own ship carries object 1, the Schatz.
	for fleet: Dictionary in world.fleets:
		for ship: Dictionary in fleet.get("ships", []):
			if str(ship.get("mission_object", "")) == "schatz":
				return
	for _attempt in ROLL_TRIES:
		var index := rng.randi_range(1, catalog.size())
		var mission: Dictionary = _by_id.get(index, {})
		if mission.is_empty() or not _fits(world, mission):
			continue
		_begin_offer(world, mission)
		return


func offer(world: World, id: int) -> bool:
	if phase != "":
		return false
	var mission: Dictionary = _by_id.get(id, {})
	if mission.is_empty() or not _fits(world, mission):
		return false
	_begin_offer(world, mission)
	return true


func accept(world: World) -> void:
	if phase != "offered":
		return
	var mission := current()
	phase = "active"
	# The deadline was set with the offer (1.3's 0xef245); the order counts its months from it.
	months_left = maxi(0, deadline - world.price_word)
	accepted += 1
	carrier = ""
	match str(mission.get("type", "")):
		"ware":
			stage = "waiting"
		"eskort":
			carrier = _launch_escort(world)
			stage = "carrying" if carrier != "" else "open"
		"hafen":
			stage = "harbor"
		"kapern":
			# Status 10: the object goes on a ship of the target fleet.
			var prey := _target(world)
			stage = "capture"
			if not prey.is_empty() and not (prey.get("ships", []) as Array).is_empty():
				var ships: Array = prey["ships"]
				var bearer: Dictionary = ships[rng.randi_range(0, ships.size() - 1)]
				bearer["mission_object"] = str(mission.get("object", "none"))
				# +0xb, the object's nation: the chair's, renamed with the seat (Seats._rename).
				bearer["mission_owner"] = "player"
		"flotte":
			# Status 11: every ship of the target fleet is marked; its end is the success.
			stage = "hunt"
		_:
			stage = "open"
	world.notices.append("You accepted the mission.")


## FUN_00088720 and FUN_00088770: the object waits in the start harbor's kontor
## and moves to a fleet berthed there.
func can_pick_up(world: World, fleet_id: String) -> bool:
	if phase != "active" or stage != "waiting" or start_port == "":
		return false
	var fleet := world.fleet_by_id(fleet_id)
	return not fleet.is_empty() and str(fleet.get("port_id", "")) == start_port and not bool(fleet.get("at_gate", false))


## FUN_00088770: status 7 at the start harbor, the object waiting in that kontor.
func waiting_at(port_id: String) -> bool:
	return phase == "active" and stage == "waiting" and port_id != "" and port_id == start_port


func object_frame() -> int:
	return int(OBJECT_FRAMES.get(str(current().get("object", "none")), 0))


## 0xef9b0 at status 7, from the kontor's arrow: the object goes from Storage to the marked ship
## (ship_index), or to the fleet's first ship that takes it (0x11c0e0, put_object).
func pick_up(world: World, fleet_id: String, ship_index := -1) -> String:
	if not can_pick_up(world, fleet_id):
		return GameText.ui("There is nothing to load here.")
	var cell := {"kind": str(current().get("object", "none")), "count": 1, "owner": "player"}
	if not put_object(world.fleet_by_id(fleet_id), ship_index, cell):
		return GameText.ui("There is no room for that.")
	stage = "carrying"
	var thing := _object_name(str(current().get("object", "none")))
	world.notices.append(GameText.ui("%s%s is on board.") % [thing.left(1).to_upper(), thing.substr(1)])
	return ""


## The object goes back to the kontor it came from, on the visit that moved it.
func put_back(world: World, fleet_id: String) -> String:
	var fleet := world.fleet_by_id(fleet_id)
	if not bears(world, fleet_id) or str(fleet.get("port_id", "")) != start_port or _object_type() == "eskort":
		return GameText.ui("There is nothing to load here.")
	var kind := str(current().get("object", "none"))
	for ship: Dictionary in fleet.get("ships", []):
		if object_kind(ship) == kind and owner_of(ship) == "player":
			drop_object(ship)
			break
	stage = "waiting"
	return ""


## What the kontor shows in its special slot while the object waits.
func pickup_label() -> String:
	return GameText.ui("Load %s") % _object_name(str(current().get("object", "none")))


func carried_label() -> String:
	return _object_name(str(current().get("object", "none")))


## 0xefaa0 against the order's +0x21: a ship of the fleet bears the order's object, a ware order's
## kind or, under an escort, kind 15 (stage "carrying" is a ware order's or the escort's). So the
## fluyt moved into another fleet takes the escort with it (0xefcf4, issue #65).
func bears(world: World, fleet_id: String) -> bool:
	if phase != "active" or stage != "carrying" or fleet_id == "":
		return false
	var kind := _carried_kind()
	for ship: Dictionary in world.fleet_by_id(fleet_id).get("ships", []):
		if object_kind(ship) == kind and owner_of(ship) == "player":
			return true
	return false


## The fleet that bears the running order's object or is its escort, "" for none.
func bearer(world: World) -> String:
	for fleet: Dictionary in world.fleets:
		if bears(world, str(fleet.get("id", ""))):
			return str(fleet["id"])
	return ""


func _object_type() -> String:
	return str(current().get("type", ""))


## The order's +0x21 once it is under way: the catalog's object, or 15 for an escort (0xef7a1).
func _carried_kind() -> String:
	return ESCORT_OBJECT if _object_type() == "eskort" else str(current().get("object", "none"))


## 1.3 0x9c0a0 (1.0 FUN_0009d1f0): a fleet of exactly one ship in use, which holds kind 15 with a
## count, lying in a berth (+0x24c). The fleet card greys RouteSetzen for it (0xf6c59), the only way
## into the route input (0xf4f00 → 0xf1ac0), and the harbor's FlottenAuftrag arrows (0x23ca6,
## 0x23dbf). Any nation's kind 15; the order is not asked.
static func lone_escort(fleet: Dictionary) -> bool:
	var ships: Array = fleet.get("ships", [])
	if ships.size() != 1 or not World.is_berthed(fleet):
		return false
	var ship: Dictionary = ships[0]
	return object_kind(ship) == ESCORT_OBJECT and object_count(ship) > 0


## A save or packed seat from before 2026-12-20 kept a carried ware object as `carrier`, the fleet:
## it goes on that fleet's first ship that takes it (0x11c0e0), else its first ship. An escort from
## before issue #65 has a fluyt with no object: kind 15 goes on the escort fleet's first ship, and
## `carrier` stays.
func adopt_carrier(world: World) -> void:
	if phase != "active" or stage != "carrying" or carrier == "":
		return
	var escort := _object_type() == "eskort"
	if escort and bearer(world) != "":
		return
	var fleet := world.fleet_by_id(carrier)
	if not escort:
		carrier = ""
	var ships: Array = fleet.get("ships", [])
	if ships.is_empty() or bears(world, str(fleet.get("id", ""))):
		return
	var cell := {"kind": _carried_kind(), "count": 1, "owner": "player"}
	if not put_object(fleet, -1, cell):
		drop_object(ships[0])
		put_object(fleet, 0, cell)


## FUN_000889a0, events 1 and 2: a fleet enters a harbor. 1.3 runs it in the arrival's berth
## branch (0x9bed0 at 0x8ddce, the order's part 0xefc90), and an order it ends there meets 0xef280
## again in the same arrival (0x9bff0 at 0x8dfb7; _still_holds).
func on_arrival(world: World, fleet_id: String, port_id: String) -> void:
	if phase != "active":
		return
	if stage == "carrying" and port_id == goal_port and bears(world, fleet_id):
		completed_by = fleet_id
		complete(world)
		return
	if stage == "capture" and port_id == goal_port and _carries_prize(world.fleet_by_id(fleet_id)):
		completed_by = fleet_id
		complete(world)
		return
	_check_harbor(world)
	check_hunt(world)


func refuse(world: World) -> void:
	if phase != "offered":
		return
	phase = ""
	mission_id = 0
	start_port = ""
	goal_port = ""
	start_name = ""
	goal_name = ""
	reward_name = ""
	reward_port = ""
	gold_letter = ""
	paid_gold = 0
	refused += 1
	_clear_stage()
	world.notices.append("You refused the mission.")


## 1.3 0xef280 (1.0 FUN_00088050) on a standing offer (status 1): the order's type checks again,
## then the deadline word (+0x11) under two past the month word (0xef2c7..0xef2e4, reason 0x16).
## Either sets status 2, which is a refusal with nothing said and nothing counted: the reason
## (+0xcd) is read nowhere else. Run where 1.3 runs it on an offer: the board's opening (0x9c8c1)
## and the treasure gate 0x9bff0 (0x9c01e), which every human move asks. True when it lapsed.
func lapse_offer(world: World) -> bool:
	if phase != "offered":
		return false
	if _offer_holds(world) and deadline - world.price_word >= 2:
		return false
	_forget()
	return true


## 0xef280's checks by type (jump table 0xef264) on the offer as it stands. What cannot change
## after the offer (the harbors differ, are 0x50 apart, a ware order's object) was asked by _fits;
## asked again here are the escort's start harbor open to the nation (0x9aa10, 0xef57c, reason
## 0xf) and its twenty fleets (0x15e30, reason 0x10), a capture's or hunt's pirate prey with no
## fleets left (0x94930(4), reason 0x18), and the five ports not the nation's for a harbor order
## (0x11e810 against [0x174b24], reason 0x17). 1.3 keeps the prey's nation, fleet and ship as
## indices (0xef1f2..0xef21c) and does not ask whether that fleet still sails; nor does this.
func _offer_holds(world: World) -> bool:
	var mission := current()
	match str(mission.get("type", "")):
		"ware":
			return start_port != "" and goal_port != "" and start_port != goal_port and str(mission.get("object", "none")) != "none"
		"eskort":
			if start_port == "" or goal_port == "" or start_port == goal_port:
				return false
			if not world.may_enter(world.port_by_id(start_port)):
				return false
			return world.fleets.size() < MAX_FLEETS
		"kapern":
			if str(mission.get("object", "none")) == "none" or goal_port == "":
				return false
			return _prey_holds(world)
		"flotte":
			return _prey_holds(world)
		"hafen":
			return goal_port != "" and world.ports.size() - world.ports_held() >= 5
	return false


## 1.3 0x9bff0 on an ended order (status 3 or 5, before the chart loop's letter 0x9c180 settles
## it): 0xef280 checks the type again on any status under 6 (0xef294), and a failed check sets
## status 2, so the settlement 0xefe70 never runs: no reward or penalty, no letter, the counts kept.
## Every end the remake has meets it before its letter (read 2026-12-20, issues #51 and #63):
## - the berth: 0x9bed0 at 0x8ddce, then 0x9bff0 at 0x8dfb7 in the same arrival;
## - a battle from the fleet card: the chart down (0xf2130 → 0xc2570), the fight (0x46840), event 3
##   (0xf4bba) or 4 (0xf4cb9), then 0xf2170 → 0xc23e0, which builds the chart and its bar
##   (0xc07c0), whose order symbol asks 0x9bff0 (0xc0b4f);
## - the round start: the deadline (event 0, 0x8f42e), then 0xc23e0 at 0x8f433;
## - the stop: 0xefc30 (0x9c829), then the board's close 0x9c640, whose 0x9d18e refreshes the
##   symbol (0xc12f0 → 0x9bff0).
## Under an escort 0xefc30 has freed the ships that bore the cursor's objects first (0xefb60 with
## 1 → 0x145d0, hull 0xff; _clear_object), so the fluyt's fleet, emptied, is not counted among the
## twenty, and one that kept other ships is. It bites an escort whose start harbor the
## nation may no longer enter (0x9aa10, reason 0xf), a capture or hunt of the pirates with no fleet
## left (0x18), and a harbor order with fewer than five harbors not the nation's (0x17). Copied at
## the owner's word (issue #51, 2026-12-20).
func _still_holds(world: World) -> bool:
	return _offer_holds(world)


## The prey's nation and fleet set (reasons 5, 6, 8, 9), and pirates that still have a fleet.
func _prey_holds(world: World) -> bool:
	if target_owner == "" or target_fleet == "":
		return false
	if target_owner == Planner.PIRATES:
		return not FleetAI.nation_fleets(world.pirates).is_empty()
	return true


func stop(world: World) -> void:
	if phase != "active":
		return
	_fail(world)


func dismiss() -> void:
	if phase != "success" and phase != "failed":
		return
	_forget()


## Status 2 or the letter read: no order, nothing said.
func _forget() -> void:
	phase = ""
	mission_id = 0
	start_port = ""
	goal_port = ""
	start_name = ""
	goal_name = ""
	reward_name = ""
	reward_port = ""
	gold_letter = ""
	paid_gold = 0
	months_left = 0
	_clear_stage()


## FUN_000889a0 fails a running order once the deadline is below the month
## word, so the last month of ZEIT is still open. The time check comes first.
func tick_month(world: World) -> void:
	if phase != "active":
		return
	months_left = maxi(0, deadline - world.price_word)
	if deadline < world.price_word:
		_fail(world)
		return
	_check_harbor(world)
	check_hunt(world)


## FUN_000889a0 for events 3 and 4, after a battle: the goal harbor taken (12) or the prey
## gone (11).
func check_after_battle(world: World) -> void:
	if phase != "active":
		return
	_check_harbor(world)
	check_hunt(world)


## 1.3 0x9bc80, which the chart's every pass runs first (0x9d1a0 from the dispatcher at 0xc29fa):
## at status 8, a ware order's object carried, when no ship in use (+0x23) of the cursor's twenty
## fleets has an object kind (+0xa) set, the order fails (0xefc30 at 0x9bd6d, status 3), and the
## same pass's letter (0x9c180) settles it with its penalty. Only the kind is tested (0x9bd00..
## 0x9bd0d), so chests or another order's object on any own ship keep it alive. 1.3's pass runs only
## while the chart is up, never inside a battle or the transfer, so neither does this: a live
## battle, the prize's transfer or an object on the clipboard (the transfer open) puts it off.
## The ways to lose it: the ship that bears it sunk, taken or sold, or the object left on the
## transfer's clipboard (drop_clipboard). Run on every step (World.tick_step) and after every
## command (Session.submit). Issue #64. True when it failed the order.
func check_object(world: World) -> bool:
	if phase != "active" or stage != "carrying" or _object_type() != "ware":
		return false
	if world.live_battle != null or world.prize_fleet_id != "" or not world.clipboard_object.is_empty():
		return false
	for fleet: Dictionary in world.fleets:
		for ship: Dictionary in fleet.get("ships", []):
			if object_kind(ship) != "":
				return false
	# A ware order's type check (0xef280) always holds once offered, so _fail's second check passes.
	_fail(world)
	return true


## Status 11: the target fleet no longer exists (FUN_000d64e0).
func check_hunt(world: World) -> void:
	if phase != "active" or stage != "hunt":
		return
	var prey := _target(world)
	if prey.is_empty() or (prey.get("ships", []) as Array).is_empty():
		complete(world)


func _target(world: World) -> Dictionary:
	var side: Dictionary = world.pirates if target_owner == Planner.PIRATES else world.nations.get(target_owner, {})
	for fleet in FleetAI.nation_fleets(side):
		if str(fleet.get("id", "")) == target_fleet:
			return fleet
	return {}


## 1.3 0xefaa0 (1.0 FUN_00088790), the object a fleet carries: a ship in use whose object kind
## (+0xa) is set and whose object nation (+0xb) is the cursor's.
static func carries_own(fleet: Dictionary) -> bool:
	for ship in fleet.get("ships", []):
		if ship.has("mission_object") and owner_of(ship) == "player":
			return true
	return false


## A ship's object nation; an object from before the tag (2026-12-20) is the chair's.
static func owner_of(ship: Dictionary) -> String:
	return str(ship.get("mission_owner", "player"))


## 1.3's object cell on a ship: +0xa the kind ("mission_object", one of OBJECT_NAMES), +9 the count
## ("mission_count"; 1 when missing, as an object from before 2026-12-20 has none) and +0xb the
## nation ("mission_owner"). A cell off a ship is {"kind", "count", "owner"} (the transfer's
## clipboard, World.clipboard_object). Read 2026-12-20 in 1.3: notes/ghidra/rules.md, "Missions".
static func object_kind(ship: Dictionary) -> String:
	return str(ship.get("mission_object", ""))


static func object_count(ship: Dictionary) -> int:
	return int(ship.get("mission_count", 1)) if ship.has("mission_object") else 0


## 0x11bf00: a ship holds an object when its kind is set and its count is above 0.
static func holds_object(ship: Dictionary) -> bool:
	return object_kind(ship) != "" and object_count(ship) > 0


static func cell_of(ship: Dictionary) -> Dictionary:
	if not holds_object(ship):
		return {}
	return {"kind": object_kind(ship), "count": object_count(ship), "owner": owner_of(ship)}


static func drop_object(ship: Dictionary) -> void:
	ship.erase("mission_object")
	ship.erase("mission_count")
	ship.erase("mission_owner")


## 0x11beb0: a ship takes a cell when it holds no object and one of its two goods cells is free
## (0x11b2b0), so a ship with two kinds of goods aboard takes none (#53).
static func takes_object(ship: Dictionary) -> bool:
	return object_kind(ship) == "" and World.goods_cells_used(ship) < 2


## 0x11bfd0 through the ship's holder, or the fleet's 0x11c0e0 with no ship marked: the first ship
## by slot that takes it. The count is held to 0..255 (0x843d0). True when it went aboard.
static func put_object(fleet: Dictionary, ship_index: int, cell: Dictionary) -> bool:
	if cell.is_empty() or str(cell.get("kind", "")) == "":
		return false
	var ships: Array = fleet.get("ships", [])
	var order: Array = ships if ship_index < 0 else ([ships[ship_index]] if ship_index < ships.size() else [])
	for ship: Dictionary in order:
		if not takes_object(ship):
			continue
		ship["mission_object"] = str(cell["kind"])
		ship["mission_count"] = clampi(int(cell.get("count", 1)), 0, 255)
		ship["mission_owner"] = str(cell.get("owner", "player"))
		return true
	return false


## The fleet's take 0x11c150 (0x11c020), or the marked ship's: the first ship that holds an object
## gives up the whole cell. {} when none holds one.
static func take_object(fleet: Dictionary, ship_index: int) -> Dictionary:
	var ships: Array = fleet.get("ships", [])
	var order: Array = ships if ship_index < 0 else ([ships[ship_index]] if ship_index < ships.size() else [])
	for ship: Dictionary in order:
		var cell := cell_of(ship)
		if not cell.is_empty():
			drop_object(ship)
			return cell
	return {}


## 1.3 0x117050 for item 0x14: the kontor's Market takes chests (kind 1) of any nation, and an object
## of another kind only when its nation is not the kontor's, which is the chair's ("player").
static func market_takes(cell: Dictionary) -> bool:
	var kind := str(cell.get("kind", ""))
	if kind == "" or int(cell.get("count", 0)) <= 0:
		return false
	return kind == "schatz" or str(cell.get("owner", "player")) != "player"


## The cell a fleet's holder shows (0x11bf90, the first ship that holds one; not a sum), or the
## marked ship's. {} for none.
static func shown_object(fleet: Dictionary, ship_index := -1) -> Dictionary:
	var ships: Array = fleet.get("ships", [])
	var order: Array = ships if ship_index < 0 else ([ships[ship_index]] if ship_index < ships.size() else [])
	for ship: Dictionary in order:
		var cell := cell_of(ship)
		if not cell.is_empty():
			return cell
	return {}


## The picture and the name of a kind (GSGOODS by the table at 0x190a86, SOBJNAME).
static func kind_frame(kind: String) -> int:
	return int(OBJECT_FRAMES.get(kind, 0))


static func kind_name(kind: String) -> String:
	var number: int = OBJECT_NAMES.get(kind, 0)
	return GameText.text("SOBJNAME", "NAME%d" % number) if number > 0 else ""


func _carries_prize(fleet: Dictionary) -> bool:
	return carries_own(fleet)


## FUN_00087a30 and FUN_00087db0: the nation by LAND and one of its fleets by FLOTTE. "gegner" is any
## other nation with no peace, "aggressiv" the one the player resents most; "neutral" names the
## town, which has no fleets, so that order is refused.
func _pick_target(world: World, mission: Dictionary) -> Dictionary:
	var owners: Array = []
	match str(mission.get("land", "none")):
		"gegner":
			for owner in world.nations.keys():
				if not Diplomacy.has(world, "player", "peace", str(owner)):
					owners.append(owner)
		"aggressiv":
			var worst := world.worst_foe("player")
			if worst != "" and worst != "player":
				owners.append(worst)
		"pirat":
			owners.append(Planner.PIRATES)
	var order: int = {"handel": Planner.ORDER_TRADE, "krieg": Planner.ORDER_WAR, "piraterie": FleetAI.ORDER_PIRACY}.get(str(mission.get("fleet", "none")), -1)
	var picks: Array = []
	for owner in owners:
		var side: Dictionary = world.pirates if str(owner) == Planner.PIRATES else world.nations.get(owner, {})
		for fleet in FleetAI.nation_fleets(side):
			if int(fleet.get("role", 0)) == order and not (fleet.get("ships", []) as Array).is_empty():
				picks.append([str(owner), fleet])
	if picks.is_empty():
		return {}
	var pick: Array = picks[rng.randi_range(0, picks.size() - 1)]
	return {"owner": pick[0], "fleet": pick[1]}


## Status 12: the goal harbor's owner byte +0x13a is the player's nation.
func _check_harbor(world: World) -> void:
	if stage != "harbor" or goal_port == "":
		return
	if str(world.port_by_id(goal_port).get("owner", "")) == "player":
		complete(world)


func _launch_escort(world: World) -> String:
	var port := world.port_by_id(start_port)
	if port.is_empty() or not world.ships.has(ESCORT_HULL):
		return ""
	# 1.3 0xef74d..0xef760: the ship is named SOBJNAME's [NAME15] as its fleet is (0x146d0), and it
	# holds kind 15, count 1, the cursor's nation (0xef729..0xef74a).
	var name_said := ["text", "SOBJNAME", "NAME15"]
	var ship := {"type": ESCORT_HULL, "cargo": {}, "name": world.say(name_said), "name_said": name_said,
		"mission_object": ESCORT_OBJECT, "mission_count": 1, "mission_owner": "player"}
	world.prepare_ship(ship)
	ship["crew"] = ESCORT_CREW
	ship["provisions"] = ESCORT_PROVISIONS
	ship["guns"] = 0
	var fleet_id := world.next_fleet_id()
	var color := "red"
	if not world.fleets.is_empty():
		color = str(world.fleets[0].get("color", "red"))
	# 1.3 0xef610 (1.0 FUN_00088390): the escort takes the nation's first free slot of the twenty
	# (0x15a50, kept at the order's +0x26), so the chart's letter and arrows reach it, and its name
	# is SOBJNAME's [NAME15] (0x9bb10 on 0x352384 with 0xf, given by 0x151f0).
	world.fleets.append({
		"id": fleet_id,
		"name": world.say(name_said),
		"name_said": name_said,
		"letter": world.first_free_slot(),
		"color": color,
		"port_id": start_port,
		"dest_id": "",
		"lane": [],
		"wind": 1.0,
		"segment": 0,
		"segment_progress": 0.0,
		"order": {},
		"ships": [ship],
	})
	return fleet_id


func _clear_stage() -> void:
	stage = ""
	carrier = ""
	target_fleet = ""
	target_owner = ""
	target_name = ""
	target_said = ""


## FUN_00088850 (1.3 0xefc30 → 0xefb60): every object of the cursor's nation (+0xb) comes off every
## ship of the five nations, whatever its kind, so chests too; another nation's stay. Under an
## escort (status 9) 0xefb60 runs with 1 and frees each ship that bore one (0x145d0, hull 0xff):
## the fluyt, and a ship with the cursor's chests as well; the rest of its fleet stays.
func _clear_object(world: World) -> void:
	strip_objects(world, "player", _object_type() == "eskort" and stage == "carrying")


## 1.3 0xefb60(order, free) for the cursor `owner`. A fleet left with no ship in use is gone.
static func strip_objects(world: World, owner: String, free: bool) -> void:
	var sides: Array = [world.fleets, FleetAI.nation_fleets(world.pirates)]
	for nation in world.nations.keys():
		sides.append(FleetAI.nation_fleets(world.nations[nation]))
	for side: Array in sides:
		for fleet: Dictionary in side.duplicate():
			var ships: Array = fleet.get("ships", [])
			var freed := false
			for index in range(ships.size() - 1, -1, -1):
				var ship: Dictionary = ships[index]
				if not ship.has("mission_object") or owner_of(ship) != owner:
					continue
				drop_object(ship)
				if free:
					ships.remove_at(index)
					freed = true
			if freed and ships.is_empty():
				side.erase(fleet)


## The rewards (0x88f44 and the table at 0x88bfc). What cannot be given comes as money.
func _reward(world: World, mission: Dictionary) -> void:
	var fleet := world.fleet_by_id(completed_by)
	var port := world.port_by_id(goal_port)
	var owned := str(port.get("owner", "")) == "player"
	var money := 0
	match str(mission.get("reward", "")):
		"geld":
			money = reward_gold(mission)
		"ware":
			money = 50000
			var best := _dear_product(world, port)
			if not fleet.is_empty() and best != "":
				money = Balance.goods_price(int(world.goods[best].get("base_price", 0)), world.price_word) * (fleet["ships"] as Array).size() * 3
				if _fill_with(world, fleet, best) > 0:
					money = 0
		"schiff":
			money = 25000
			if not fleet.is_empty():
				# 0x88fd0: a zeroed record through FUN_000d3830 with hull 4, so nobody and nothing aboard.
				var ship := FleetAI.new_ship(world, "galleon", "player")
				money = Planner.ship_value(world, ship) * 2 / 3
				# 0x88f90: only into fleet slots 0..9. The remake has no fixed slots; the fleet's
				# place in the player's list stands in for its slot.
				if (fleet["ships"] as Array).size() < 10 and world.fleets.find(fleet) < 10:
					(fleet["ships"] as Array).append(ship)
					money = 0
		"ausruestung":
			if not fleet.is_empty():
				for ship in fleet["ships"]:
					_fill_up(ship)
		"werft":
			money = 25000
			if owned and not bool(port.get("has_shipyard", false)):
				port["has_shipyard"] = true
				money = 0
			else:
				if not port.is_empty():
					money = Planner.yard_price(world, port) / 2
				for other in world.ports:
					if str(other.get("owner", "")) == "player" and not bool(other.get("has_shipyard", false)):
						other["has_shipyard"] = true
						reward_name = str(other.get("name", ""))
						reward_port = str(other.get("id", ""))
						money = 0
						break
		"ausbau":
			money = 15000
			var cap := Balance.fort_cap(world.tech)
			var level_of := func(where: Dictionary) -> int: return int(where.get("fort_ordered", where.get("fort_level", 1)))
			if owned and level_of.call(port) < cap:
				port["fort_ordered"] = level_of.call(port) + 1
				money = 0
			else:
				if not port.is_empty():
					money = Balance.fort_expand_price(int(port.get("price_byte", 0)), world.price_word) / 2
				for other in world.ports:
					if str(other.get("owner", "")) == "player" and level_of.call(other) < cap:
						other["fort_ordered"] = level_of.call(other) + 1
						reward_name = str(other.get("name", ""))
						reward_port = str(other.get("id", ""))
						money = 0
						break
		"gebaeude":
			# 0x898e4: a site at the goal port when it is the player's and has a free lot
			# (FUN_000d1220, FUN_000d12b0); else at the first own port that has one (0x8994c),
			# which @bshafen@ then names; else the money.
			money = 10000
			var best := _dear_product(world, port)
			if best != "":
				money = world.site_price(port, best) / 2
			var places: Array = ([port] if owned else [])
			for other in world.ports:
				if str(other.get("owner", "")) == "player" and other != port:
					places.append(other)
			for place in places:
				var good := _dear_product(world, place)
				var plot := ProductionAI._free_plot(place, rng.randi_range(0, 9)) if good != "" else -1
				if plot >= 0:
					place["plots"][plot] = good
					place["plot_owners"][plot] = "player"
					place["plot_ruins"][plot] = ""
					reward_name = str(place.get("name", ""))
					reward_port = str(place.get("id", ""))
					money = 0
					break
	if money > 0:
		world.earn("mission", money)
		gold_letter = "STDLOHN"
		paid_gold = money


## The penalties (table at 0x88c18). What cannot be done is paid, up to the gold there is.
func _penalty(world: World, mission: Dictionary) -> void:
	var fleet := world.fleet_by_id(completed_by)
	var port := world.port_by_id(goal_port)
	var owned := str(port.get("owner", "")) == "player"
	var money := 0
	match str(mission.get("penalty", "")):
		"geld":
			money = int(mission.get("penalty_gold", 0))
		"ware":
			money = 50000
			if not fleet.is_empty():
				for ship in fleet["ships"]:
					if not (ship.get("cargo", {}) as Dictionary).is_empty():
						ship["cargo"] = {}
						money = 0
		"schiff":
			money = 20000
			var lying := fleet
			if str(lying.get("port_id", "")) != goal_port or goal_port == "":
				lying = {}
				for other in world.fleets:
					if goal_port != "" and str(other.get("port_id", "")) == goal_port:
						lying = other
						break
			if not lying.is_empty() and not (lying["ships"] as Array).is_empty():
				(lying["ships"] as Array).remove_at(0)
				money = 0
		"moral":
			if not fleet.is_empty():
				for ship in fleet["ships"]:
					ship["morale"] = mini(99, int(ship.get("morale", 0)) + 70)
		"brandwerft":
			money = 50000
			var mark: Dictionary = port if owned and bool(port.get("has_shipyard", false)) else {}
			if mark.is_empty():
				for other in world.ports:
					if str(other.get("owner", "")) == "player" and bool(other.get("has_shipyard", false)):
						mark = other
						break
			if not mark.is_empty():
				mark["has_shipyard"] = false
				reward_name = str(mark.get("name", ""))
				reward_port = str(mark.get("id", ""))
				money = 0
		"brandfestung":
			money = 120000
			var mark: Dictionary = port if owned and Planner.fort_counts(port) else {}
			if mark.is_empty():
				for other in world.ports:
					if str(other.get("owner", "")) == "player" and Planner.fort_counts(other):
						mark = other
						break
			if not mark.is_empty():
				mark["fort_damage"] = 99
				mark["fort_repairing"] = false
				mark["under_attack"] = 0
				mark["fort_ordered"] = int(mark.get("fort_level", 1))
				mark["fort_cannons"] = 0
				mark["fort_shot"] = 0
				mark["fort_garrison"] = 0
				money = 0
		"brandprod":
			var best := _dear_product(world, port)
			money = world.site_price(port, best) / 2 if best != "" else 10000
			for other in ([port] if owned else []) + world.ports:
				var plots: Array = other.get("plots", [])
				var owners: Array = other.get("plot_owners", [])
				var hit := false
				for index in mini(plots.size(), owners.size()):
					if str(plots[index]) != "" and str(owners[index]) == "player":
						other["plot_ruins"][index] = plots[index]
						plots[index] = ""
						owners[index] = ""
						reward_name = str(other.get("name", ""))
						reward_port = str(other.get("id", ""))
						money = 0
						hit = true
						break
				if hit:
					break
	if money > 0:
		# 0x88cd0: the fine is cut to the gold there is; with none it is the "stdpleite" letter.
		var taken := mini(money, maxi(0, world.gold))
		gold_letter = "STDSTRAFE" if taken > 0 else "stdpleite"
		paid_gold = taken
		if taken > 0:
			world.pay("penalty", taken)


func _dear_product(world: World, port: Dictionary) -> String:
	var best := ""
	var most := -1
	for good_id in (port.get("produces", []) as Array).slice(0, 2):
		var price := Balance.goods_price(int(world.goods.get(good_id, {}).get("base_price", 0)), world.price_word)
		if price > most:
			most = price
			best = str(good_id)
	return best


## The ware reward in 1.3 (0xf00cb..0xf015c, read 2026-12-20, #53): over the fleet's ten places,
## each ship in use takes the good in its first empty goods cell (kind 0, 0x14a30), set to the good
## (0x14a40) and loaded one at a time (0x14a80) until a cell's 99 loads or the hold refuse. It writes
## the cells straight, so the object is not counted, and a ship whose two cells hold goods takes
## none, even of the same good. Returns the loads put aboard.
func _fill_with(world: World, fleet: Dictionary, good_id: String) -> int:
	var put := 0
	for ship: Dictionary in (fleet.get("ships", []) as Array).slice(0, FleetAI.SHIPS_PER_FLEET):
		var cargo: Dictionary = ship.get("cargo", {})
		var kinds := 0
		var used := 0
		for amount in cargo.values():
			used += int(amount)
			if int(amount) > 0:
				kinds += 1
		if kinds >= 2:
			continue
		var loads := clampi(world.ship_goods_loads(ship) - used, 0, World.CELL_LOADS)
		if loads <= 0:
			continue
		cargo[good_id] = int(cargo.get(good_id, 0)) + loads
		ship["cargo"] = cargo
		put += loads
	return put


## 0x890d7: crew and provisions go up to what the ship will take.
func _fill_up(ship: Dictionary) -> void:
	# 0x890d7..0x890f8: a man at a time (FUN_000d3e40) while one more fits, else a ration
	# (FUN_000d4020, held to 0xffff and the hold), then men again, until neither fits. Seen in
	# DOSBox 2026-11-17: a brig of 40 men and 9 weeks came out with 60 men and 18 weeks.
	var hull := str(ship.get("type", ""))
	var sail := int(ship.get("sail", 0))
	var goods := 0
	for amount in (ship.get("cargo", {}) as Dictionary).values():
		goods += int(amount)
	var hold := Balance.hold_tons(hull, sail)
	var fits := func(crew: int, food: int) -> bool:
		return Balance.fitting_tons(crew, food, int(ship.get("guns", 0)), int(ship.get("gun_type", 1)), int(ship.get("shot", 0)), goods) <= hold
	var most := Balance.crew_limit(hull, sail)
	while true:
		var crew := int(ship.get("crew", 0))
		var food := int(ship.get("provisions", 0))
		if crew < most and fits.call(crew + 1, food):
			ship["crew"] = crew + 1
		elif food < 0xffff and fits.call(crew, food + 1):
			ship["provisions"] = food + 1
		else:
			break


## 1.3's success (0xefc90 at 0xefdc9..0xefde9) takes the objects off (0xefc30, and under an
## escort the ship that bears it), sets status 5 and counts the success (+0xad) and the points
## (+0xb5). The settlement and letter come later, from the chart loop (0x9c180 → 0xefe70), and the
## order meets 0x9bff0 first (_still_holds).
func complete(world: World) -> void:
	if phase != "active":
		return
	var mission := current()
	points += int(mission.get("points", 0))
	succeeded += 1
	if Achievements.ours(world, "player"):
		Achievements.earn("mission")
		if succeeded >= Achievements.MISSIONS:
			Achievements.earn("missions_10")
	_clear_object(world)
	if not _still_holds(world):
		_forget()
		return
	paid_from = world.gold
	_reward(world, mission)
	phase = "success"
	months_left = 0
	_clear_stage()


## The mission's own letter for the phase, MISSION.TXT, with FUN_00087330's marks filled.
func letter() -> String:
	var mission := current()
	if mission.is_empty() or phase == "":
		return ""
	var key := {"success": "success_key", "failed": "fail_key"}.get(phase, "offer_key") as String
	var text := GameText.text("MISSION", str(mission.get(key, "")))
	if gold_letter != "" and (phase == "success" or phase == "failed"):
		text = GameText.text("MISSION", gold_letter)
	if text == "":
		return _plain_letter(mission)
	text = fill_marks(text, mission)
	return text


## A mark misspelt in one of the four languages' letters: 1.3 knows none of these and prints the word itself,
## in capitals (0xeeaeb); here it is the mark that was meant.
const MISSPELT := {"strafgeld": "strafegeld", "ohngeld": "lohngeld", "bschafen": "bshafen", "starhafen": "starthafen", "shiff": "schiff", "fleet": "flotte"}


func fill_marks(text: String, mission: Dictionary) -> String:
	var thing := _object_name(str(mission.get("object", "none")))
	var values := {
		"starthafen": _place(start_name), "zielhafen": _place(goal_name),
		"bshafen": _place(reward_name if reward_name != "" else goal_name),
		"objekt": thing, "flotte": target_name, "schiff": target_name if target_name != "" else thing,
		"land": target_land, "zeit": deadline_text,
		"lohngeld": Balance.format_gold(paid_gold if gold_letter == "STDLOHN" else reward_gold(mission)),
		"strafegeld": Balance.format_gold(paid_gold if gold_letter == "STDSTRAFE" else int(mission.get("penalty_gold", 0))),
	}
	var marks := RegEx.create_from_string("@(\\w+)@")
	var out := ""
	var from := 0
	for found in marks.search_all(text):
		var mark := found.get_string(1).to_lower()
		out += text.substr(from, found.get_start() - from) + str(values.get(MISSPELT.get(mark, mark), ""))
		from = found.get_end()
	return out + text.substr(from)


func _plain_letter(mission: Dictionary) -> String:
	if phase == "success":
		return GameText.ui("The mission is done. %s %d points are added.") % [_reward_line(mission), int(mission.get("points", 0))]
	if phase == "failed":
		return GameText.ui("The mission has failed. %s") % _penalty_line(mission)
	var task := _task_line(mission, start_name, goal_name)
	var time_left := int(mission.get("time", 0))
	if phase == "active":
		time_left = months_left
		if stage == "waiting":
			task += GameText.ui(" It waits at the office in %s.") % _place(start_name)
		elif stage == "carrying":
			task += GameText.ui(" It is on board.")
	return GameText.ui("%s You have %d months left. %s %s This order is worth %d points.") % [
		task,
		time_left,
		_reward_line(mission),
		_penalty_line(mission),
		int(mission.get("points", 0)),
	]


## FUN_00086990 (1.3 0xee44e) multiplies LOHNGELD by the rank plus 1 when the order is offered.
func reward_gold(mission: Dictionary) -> int:
	if offer_pay >= 0 and int(mission.get("id", 0)) == mission_id:
		return offer_pay
	return clampi(int(mission.get("reward_gold", 0)) * (rank + 1), 0, World.GOLD_HELD)


func counts_line() -> String:
	var running := 1 if phase == "active" else 0
	return GameText.ui("Offered %d. Refused %d. Accepted %d. Successful %d. Running %d. Points %d.") % [
		offered, refused, accepted, succeeded, running, points,
	]


func _begin_offer(world: World, mission: Dictionary) -> void:
	mission_id = int(mission.get("id", 0))
	start_port = _fit_start
	goal_port = _fit_goal
	start_name = _lookup_name(world, start_port)
	goal_name = _lookup_name(world, goal_port)
	reward_name = goal_name
	reward_port = goal_port
	gold_letter = ""
	paid_gold = 0
	offer_pay = -1
	offer_pay = reward_gold(mission)
	# 1.3's offer (0xef1c0) stores the deadline at +0x11 as the month word plus ZEIT, with the
	# step at +0x15 set to the round's last (0xef248), so the letter's @zeit@ (0xee640 through
	# 0x27450) is the last day of round word + ZEIT. The order fails once the word passes it
	# (0xefcac), so that round is still open. round_end_text takes the round after.
	deadline = world.price_word + int(mission.get("time", 0))
	deadline_round = world.calendar_rounds + int(mission.get("time", 0)) + 1
	deadline_text = world.round_end_text(deadline_round)
	months_left = int(mission.get("time", 0))
	completed_by = ""
	if str(mission.get("type", "")) in ["kapern", "flotte"]:
		var pick := _pick_target(world, mission)
		target_owner = str(pick.get("owner", ""))
		target_fleet = str((pick.get("fleet", {}) as Dictionary).get("id", ""))
		target_said = World.fleet_said(pick.get("fleet", {}))
		target_name = world.say(target_said)
		target_land = _land(world)
	phase = "offered"
	offered += 1
	world.notices.append("A mission is offered.")


func _fail(world: World) -> void:
	var mission := current()
	failed += 1
	if completed_by == "":
		completed_by = bearer(world)
	_clear_object(world)
	if not _still_holds(world):
		_forget()
		return
	paid_from = world.gold
	_penalty(world, mission)
	phase = "failed"
	months_left = 0
	# FUN_00088940 and FUN_00088850 take the object off every ship.
	_clear_stage()
	world.notices.append("The mission has failed.")


func _fits(world: World, mission: Dictionary) -> bool:
	if str(mission.get("type", "")) == "deleted":
		return false
	var start_role := str(mission.get("start", "none"))
	var goal_role := str(mission.get("goal", "none"))
	var kind := str(mission.get("type", ""))
	# The harbors are drawn at random, as a real order's are, until a pair will do. FUN_00088050
	# also refuses a ware or escort order whose harbors are less than 0x50 apart by sea, an
	# escort when the nation has 20 fleets (FUN_000d68e0), and a harbor order when fewer than
	# five ports are not the nation's (FUN_00109110).
	var found := false
	for start: String in _candidates(world, start_role):
		for goal: String in _candidates(world, goal_role):
			if start != "" and start == goal:
				continue
			if (kind == "ware" or kind == "eskort") and start != "" and goal != "" and world.sea_distance(start, goal) < MIN_SEA_DISTANCE:
				continue
			_fit_start = start
			_fit_goal = goal
			found = true
			break
		if found:
			break
	if not found:
		return false
	if kind == "eskort" and world.fleets.size() >= MAX_FLEETS:
		return false
	# 0xef57c: the escort's start harbor must be one the nation may enter (0x9aa10).
	if kind == "eskort" and not world.may_enter(world.port_by_id(_fit_start)):
		return false
	if kind == "hafen" and world.ports.size() - world.ports_held() < 5:
		return false
	if (kind == "kapern" or kind == "flotte") and _pick_target(world, mission).is_empty():
		return false
	return true


## The ports that can play a role, in a random order. "" is the one answer to no role.
func _candidates(world: World, role: String) -> Array:
	if role == "none" or role == "":
		return [""]
	# Weak and strong are fort comparisons. The cutoff was not in the loader.
	if role == "schwach" or role == "stark":
		return []
	var found: Array = []
	for port in world.ports:
		var id := str(port.get("id", ""))
		var owner := str(port.get("owner", ""))
		var fits := false
		match role:
			"spieler":
				fits = owner == "player"
			"neutral":
				fits = owner == "neutral"
			"entdeckt":
				fits = world.port_known(id)
			"unbekannt":
				fits = not world.port_known(id)
			"gegner":
				fits = owner != "player" and owner != "neutral" and owner != ""
		if id != "" and fits:
			found.append(id)
	for index in range(found.size() - 1, 0, -1):
		var other := rng.randi_range(0, index)
		var held: String = found[index]
		found[index] = found[other]
		found[other] = held
	return found


## The names in the letter again, in the language now chosen (World.apply_names): the harbors by
## id, the target fleet and its land as they were made, the deadline by its round. What a save
## from before kept only as words stays as written.
func name_again(world: World) -> void:
	if start_port != "":
		start_name = _lookup_name(world, start_port)
	if goal_port != "":
		goal_name = _lookup_name(world, goal_port)
	if reward_port != "":
		reward_name = _lookup_name(world, reward_port)
	if target_said is Array:
		target_name = world.say(target_said)
	if target_owner != "" and target_land != "":
		target_land = _land(world)
	if deadline_round >= 0:
		deadline_text = world.round_end_text(deadline_round)


## @land@: the target's nation, or the pirates.
func _land(world: World) -> String:
	if world.nations.has(target_owner):
		return str(world.nations[target_owner].get("name", target_owner))
	return GameText.ui("the pirates")


func _lookup_name(world: World, port_id: String) -> String:
	if port_id == "":
		return ""
	var port := world.port_by_id(port_id)
	if port.is_empty():
		return port_id
	return str(port.get("name", port_id))


func _task_line(mission: Dictionary, from_name: String, to_name: String) -> String:
	var kind := str(mission.get("type", ""))
	var thing := _object_name(str(mission.get("object", "none")))
	match kind:
		"ware":
			return GameText.ui("Carry %s from %s to %s.") % [thing, _place(from_name), _place(to_name)]
		"hafen":
			return GameText.ui("Take the harbor at %s.") % _place(to_name)
		"flotte":
			return GameText.ui("Destroy the fleet %s.") % target_name
		"kapern":
			return GameText.ui("Capture %s from the fleet %s and bring it to %s.") % [thing, target_name, _place(to_name)]
		"eskort":
			return GameText.ui("Escort %s from %s to %s.") % [thing, _place(from_name), _place(to_name)]
		_:
			return GameText.ui("The order is withdrawn.")


func _place(name: String) -> String:
	if name == "":
		return GameText.ui("the named harbor")
	return name


func _reward_line(mission: Dictionary) -> String:
	var kind := str(mission.get("reward", "none"))
	if kind == "geld":
		return GameText.ui("The order pays %s gold.") % Balance.format_gold(reward_gold(mission))
	if kind == "none":
		return GameText.ui("The order pays nothing.")
	return GameText.ui("The reward is %s.") % _grant_name(kind)


func _penalty_line(mission: Dictionary) -> String:
	var kind := str(mission.get("penalty", "none"))
	if kind == "geld":
		return GameText.ui("Failing it costs %s gold.") % Balance.format_gold(int(mission.get("penalty_gold", 0)))
	if kind == "none":
		return GameText.ui("Failing it costs nothing.")
	return GameText.ui("The penalty for failing is %s.") % _grant_name(kind)


## `@objekt@`, byte +0x19: SOBJNAME.TXT's NAME1 to NAME14.
func _object_name(object_id: String) -> String:
	return kind_name(object_id)


func _grant_name(kind: String) -> String:
	match kind:
		"schiff":
			return GameText.ui("a ship")
		"ausruestung":
			return GameText.ui("equipment")
		"ausbau":
			return GameText.ui("a fort expansion")
		"gebaeude":
			return GameText.ui("a building")
		"werft":
			return GameText.ui("a shipyard")
		"moral":
			return GameText.ui("a loss of standing")
		"brandwerft":
			return GameText.ui("the shipyard burned")
		"brandprod":
			return GameText.ui("a works burned")
		"brandfestung":
			return GameText.ui("the fort burned")
		_:
			return kind

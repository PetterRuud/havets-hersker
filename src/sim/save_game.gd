class_name SaveGame
extends RefCounted

## Spiel laden and Spiel sichern (handbook 2, 2.2). The original writes its own .SAV memory
## image; the remake stores the changing part of World, with Godot's store_var, in
## user://saves. The fixed data comes back from the campaign and the chart, so a game
## saved under one version of those files takes up their later values.

static var FOLDER := UserFiles.at("saves")
const EXTENSION := ".sav"
const VERSION := 1
const NAME_MAX := 20
## The remake's own: the slot the game writes itself at each new month. The menu shows it under
## its translated name ("Autolagring"); the original has no autosave.
const AUTOSAVE := "Autosave"
## The remake's own: F5 writes this slot and F9 reads it back ("Hurtiglagring").
const QUICKSAVE := "Quicksave"
const WORLD_VARS: Array[String] = [
	"seed_value", "fees_due", "ship_name_turn", "calendar_rounds", "calendar_start", "human_nation", "seats", "seat", "seat_due", "seat_taken", "human_month_at_turn", "seat_leaving", "seat_arriving", "attack_marks", "held_news", "gold", "books", "rank", "rank_index", "rank_months", "score_bank", "nations", "treaties",
	"treaty_inbox", "treaty_offers", "wealth_kept", "wealth_asked", "trade_log", "book_rounds", "book_base", "wealth_log", "war_record", "resentment", "discovery_bonus", "kontor_due", "last_raid", "captain", "year", "month", "step_in_round", "rounds_open", "round_cursor", "round_left", "round_phase", "round_done", "step_walk", "run_speed", 
	"outfitting", "discovered", "goal", "goal_ports", "goal_wealth", "nations_beaten", "difficulty", "pirates",
	"game_over", "game_id", "winner", "options", "statement", "map_number", "tech", "sighted", "treasures", "wind_dir", "wind_strength", "storm_zone", "calm_zone", "shipyard", "yard_ready", "price_word",
	"ports", "lanes", "fleets",
]
const MISSION_VARS: Array[String] = [
	"phase", "mission_id", "months_left", "deadline", "stage", "carrier", "rank", "start_port", "goal_port",
	"start_name", "goal_name", "reward_name", "gold_letter", "paid_gold", "target_fleet", "target_owner", "target_name", "target_land", "deadline_text", "completed_by", "offered", "refused", "accepted", "succeeded", "failed", "points",
]
## Kept since 2026-12-18 so the letter's names follow the language (Missions.name_again); a save
## from before has none of them, and its letter keeps the words it was written with.
const MISSION_KEPT := {"reward_port": TYPE_STRING, "target_said": -1, "deadline_round": TYPE_INT, "offer_pay": TYPE_INT}
# Caches that the fleet code rebuilds.
const FLEET_CACHE: Array[String] = ["reach", "reach_cell"]


static func path_of(name: String) -> String:
	return "%s/%s%s" % [FOLDER, name, EXTENSION]


## The saved games, the newest first.
static func names() -> Array:
	var found: Array = []
	var dir := DirAccess.open(FOLDER)
	if dir == null:
		return found
	for file in dir.get_files():
		if file.ends_with(EXTENSION):
			found.append([FileAccess.get_modified_time(path_of(file.trim_suffix(EXTENSION))), file.trim_suffix(EXTENSION)])
	found.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0] or (a[0] == b[0] and str(a[1]) < str(b[1])))
	return found.map(func(entry: Array) -> String: return str(entry[1]))


static func valid_name(name: String) -> bool:
	return name.strip_edges() != "" and name.length() <= NAME_MAX and name.is_valid_filename()


## "" when it is saved, else what went wrong. A battle cannot be saved halfway.
static func save(world: World, name: String) -> String:
	if not valid_name(name):
		return GameText.ui("That name cannot be used.")
	if world.prize_fleet_id != "":
		return GameText.ui("Finish the fleet transfer first.")
	return write(state_of(world), name)


## Writes a state (state_of, or a world that came over the wire) under the name. "" or the problem.
## An online game's state carries its seats as "online" (online_of).
static func write(state: Dictionary, name: String) -> String:
	if not valid_name(name):
		return GameText.ui("That name cannot be used.")
	DirAccess.make_dir_recursive_absolute(FOLDER)
	var file := FileAccess.open(path_of(name), FileAccess.WRITE)
	if file == null:
		return GameText.ui("The game could not be saved.")
	file.store_var(state, false)
	return ""


## The online game a save was made from (notes/multiplayer.md, step 6): {"seats": nation -> the
## name of the player at another machine, "ids": nation -> the hash of that player's id where the save
## has one (OnlinePlayer), "password": its hash}, or {} for a game on one machine.
static func online_of(name: String) -> Dictionary:
	var file := FileAccess.open(path_of(name), FileAccess.READ)
	if file == null:
		return {}
	var state: Variant = file.get_var(false)
	if not state is Dictionary or not (state as Dictionary).get("online", null) is Dictionary:
		return {}
	var online: Dictionary = state["online"]
	var seats := {}
	if online.get("seats", null) is Dictionary:
		for nation in online["seats"].keys():
			if typeof(nation) == TYPE_INT and nation >= 0 and nation < 4 and online["seats"][nation] is String:
				seats[nation] = str(online["seats"][nation]).substr(0, 24)
	if seats.is_empty():
		return {}
	var ids := {}
	if online.get("ids", null) is Dictionary:
		for nation in seats.keys():
			if online["ids"].get(nation, null) is String:
				ids[nation] = str(online["ids"][nation]).substr(0, 64)
	return {"seats": seats, "ids": ids, "password": str(online.get("password", ""))}


## A world sent by to_bytes as the state it holds, or {} when it does not unpack to one.
static func state_from_bytes(bytes: PackedByteArray) -> Dictionary:
	if bytes.is_empty():
		return {}
	var raw := bytes.decompress_dynamic(WIRE_MAX, FileAccess.COMPRESSION_DEFLATE)
	var state: Variant = bytes_to_var(raw) if not raw.is_empty() else null
	return state if state is Dictionary and int((state as Dictionary).get("version", 0)) == VERSION else {}


## Writes the autosave slot. "" when written; nothing is written halfway through a battle or a
## prize transfer, or once the game is over.
static func autosave(world: World) -> String:
	if world.game_over or world.prize_fleet_id != "" or not world.pending_battles.is_empty():
		return GameText.ui("The game could not be saved.")
	return save(world, AUTOSAVE)


## The changing part of the world as plain data: what a save holds and what the host of an
## online game sends (notes/multiplayer.md).
static func state_of(world: World) -> Dictionary:
	var state := {"version": VERSION, "chart": world.chart_name, "rng": world.rng.state, "seed": world.rng.seed}
	for key in WORLD_VARS:
		state[key] = world.get(key)
	state = state.duplicate(true)
	for fleet in state["fleets"]:
		_clean_fleet(fleet)
	for owner in state["nations"].keys():
		for fleet in FleetAI.nation_fleets(state["nations"][owner]):
			_clean_fleet(fleet)
	for fleet in FleetAI.nation_fleets(state["pirates"]):
		_clean_fleet(fleet)
	# A report that asks about a battle holds the fleets themselves; it is not kept, and the
	# fleet asks again.
	state["reports"] = world.reports.filter(func(report: Dictionary) -> bool: return not report.has("battle") and not report.has("attack"))
	var mission := {"rng": world.missions.rng.state}
	for key in MISSION_VARS:
		mission[key] = world.missions.get(key)
	for key in MISSION_KEPT:
		mission[key] = world.missions.get(key)
	state["missions"] = mission
	return state


## The world as deflated bytes, for the network. A world is about 100 KB raw, 8 to 14 KB
## deflated, after six rounds on the historical map.
static func to_bytes(world: World) -> PackedByteArray:
	return var_to_bytes(state_of(world)).compress(FileAccess.COMPRESSION_DEFLATE)


## The largest world accepted from a peer, unpacked.
const WIRE_MAX := 16 * 1024 * 1024


## Puts a world sent by to_bytes into this one. What arrives from a peer is not trusted: bytes
## that do not unpack to a world of this version are refused and the world is left as it was.
static func apply_bytes(world: World, charts: Array, bytes: PackedByteArray) -> String:
	if bytes.is_empty():
		return GameText.ui("That is not a game this version can load.")
	var raw := bytes.decompress_dynamic(WIRE_MAX, FileAccess.COMPRESSION_DEFLATE)
	if raw.is_empty():
		return GameText.ui("That is not a game this version can load.")
	# bytes_to_var never decodes Objects.
	return apply_state(world, charts, bytes_to_var(raw))


static func _clean_fleet(fleet: Dictionary) -> void:
	for key in FLEET_CACHE:
		fleet.erase(key)


## "" when it is loaded. The chart is laid out first, then the saved state goes over it.
static func load_game(world: World, charts: Array, name: String) -> String:
	var file := FileAccess.open(path_of(name), FileAccess.READ)
	if file == null:
		return GameText.ui("The game could not be found.")
	var error := apply_state(world, charts, file.get_var(false), true)
	if error == "":
		Achievements.loaded()
	return error


## Puts a saved or sent state into the world. A loaded game (fresh) reads the fixed data, the
## campaign and the chart, again; a sent world does so only when the chart changes, so a client
## applying the host's world each step stays cheap.
static func apply_state(world: World, charts: Array, state: Variant, fresh := false) -> String:
	if typeof(state) != TYPE_DICTIONARY or int(state.get("version", 0)) != VERSION:
		return GameText.ui("That is not a game this version can load.")
	var chart := {}
	for candidate in charts:
		if str(candidate.get("name", "")) == str(state.get("chart", "")):
			chart = candidate
	if chart.is_empty():
		return GameText.ui("The map of that game is missing.")
	if not _well_formed(world, state):
		return GameText.ui("That is not a game this version can load.")
	Balance.player_nation = int(state.get("human_nation", 0))
	if fresh or world.chart_name != str(state["chart"]) or world.ports.is_empty():
		world.load_campaign()
		world.battle_screens = true
		world.apply_chart(chart)
	for key in WORLD_VARS:
		world.set(key, state.get(key, world.get(key)))
	world.reports = state.get("reports", [])
	# A save from before the offers were kept: the boxes still asking are the offers.
	if not state.has("treaty_offers"):
		world.treaty_offers = []
		for report: Dictionary in world.reports:
			if report.get("treaty", null) is Dictionary:
				world.treaty_offers.append({"from": str(report["treaty"].get("from", "")), "kind": str(report["treaty"].get("kind", ""))})
	# Kept since 2026-12-18; an older save starts them empty, not with the last game's.
	for key in ["held_news", "wealth_kept", "wealth_asked"]:
		if not state.has(key):
			world.set(key, {})
	# Kept since 2026-12-19 (issue #44); an older save was made between steps.
	if not state.has("step_walk"):
		world.step_walk = {}
	# The nation step's marks and standings (1.3 0x364db8, 0x11dfe0) are not in a save.
	world.pair_marks = {}
	world.standings = {}
	world.notices.clear()
	world.pending_battles.clear()
	world.live_battle = null
	world.prize_fleet_id = ""
	# The screens that hold these are closed in a loaded or arriving world.
	world.clipboard.clear()
	world.clipboard_object = {}
	world.clipboard_place = ""
	world.kontor_visit = {}
	world.rng.seed = int(state["seed"])
	world.rng.state = int(state["rng"])
	var mission: Dictionary = state["missions"]
	for key in MISSION_VARS:
		world.missions.set(key, mission[key])
	world.missions.reward_port = str(mission.get("reward_port", ""))
	world.missions.target_said = mission.get("target_said", "")
	world.missions.deadline_round = int(mission.get("deadline_round", -1))
	world.missions.offer_pay = int(mission.get("offer_pay", -1))
	world.missions.rng.state = int(mission["rng"])
	world.missions.adopt_carrier(world)
	# A nation shares its treaty lists with World.treaties (Diplomacy._mark).
	for owner in world.nations.keys():
		if world.treaties.has(owner):
			world.nations[owner]["treaties"] = world.treaties[owner]
	# The saved names and waiting texts in the language now chosen, not the one they were saved in.
	world.apply_names(chart)
	return ""


## Every field is checked before any is set, so a malformed state (a damaged file, or a peer's
## world) leaves this world as it was: each saved field must have the type the world gives it,
## and the nation numbers must be ones the game has.
static func _well_formed(world: World, state: Dictionary) -> bool:
	for key in ["seed", "rng"]:
		if typeof(state.get(key)) != TYPE_INT:
			return false
	if typeof(state.get("missions")) != TYPE_DICTIONARY:
		return false
	var mission: Dictionary = state["missions"]
	if typeof(mission.get("rng")) != TYPE_INT:
		return false
	for key in MISSION_VARS:
		if not mission.has(key) or not _same_type(mission[key], world.missions.get(key)):
			return false
	for key in MISSION_KEPT:
		if mission.has(key) and int(MISSION_KEPT[key]) >= 0 and typeof(mission[key]) != int(MISSION_KEPT[key]):
			return false
	if mission.has("target_said") and not (mission["target_said"] is String or mission["target_said"] is Array):
		return false
	for key in WORLD_VARS:
		if state.has(key) and not _same_type(state[key], world.get(key)):
			return false
	if state.has("reports") and typeof(state["reports"]) != TYPE_ARRAY:
		return false
	if state.has("step_walk") and not _walk_formed(state["step_walk"]):
		return false
	var nation = state.get("human_nation", 0)
	if typeof(nation) != TYPE_INT or nation < 0 or nation > 4:
		return false
	for seat in state.get("seats", []):
		if typeof(seat) != TYPE_INT or seat < 0 or seat > 4:
			return false
	if state.has("ports") and (state["ports"] as Array).is_empty():
		return false
	return true


## A walk of the step a news stopped (World.step_walk): empty, or every field of its type.
static func _walk_formed(walk: Variant) -> bool:
	if not walk is Dictionary:
		return false
	if (walk as Dictionary).is_empty():
		return true
	for key in ["index", "stage", "call", "due"]:
		if typeof(walk.get(key)) != TYPE_INT:
			return false
	return walk.get("ids") is Array and walk.get("lost") is Array and typeof(walk.get("ended")) == TYPE_BOOL


static func _same_type(value: Variant, like: Variant) -> bool:
	return typeof(like) == TYPE_NIL or typeof(value) == typeof(like)


static func delete(name: String) -> void:
	DirAccess.remove_absolute(path_of(name))

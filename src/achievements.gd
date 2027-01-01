class_name Achievements
extends Node

## The deeds RecompLauncher shows as Recomp Achievements (github.com/elripalda/RecompAchievements). They are the
## remake's own, not the original's: the game never shows one and plays the same with or without them. Only where the
## launcher has started the game, and given it a line to itself in RL_SESSION, is there one of these; anywhere else
## earn() does nothing and nothing is written.
## The launcher has its list, with a number, a title and points for each name below, from "achievements" in
## recomplauncher.json. What each is for: notes/achievements.md.

## A name is what the launcher's list and its players' profiles go by, so none is ever changed or used for another.
const DEEDS: Array[String] = [
	"rank_1", "rank_2", "rank_3", "rank_4", "rank_5", "rank_6", "rank_7",
	"win_world", "win_ports", "win_wealth", "win_hardest", "win_all_charts",
	"mission", "missions_10",
	"sink_ship", "take_ship", "beat_pirates", "take_fort", "nation_out", "truce",
	"treasure", "company",
]
## By the goal of the game (Balance.GOAL_*).
const WINS: Array[String] = ["win_world", "win_ports", "win_wealth"]
const CHARTS := 11
const MISSIONS := 10

static var path := UserFiles.at("achievements.json")
static var _here: Achievements

var line: LauncherLine
## What has been earned on this machine, and the charts won on: kept, so that a deed the launcher never heard of (the
## line was down when the game closed) is told the next time, and since eleven charts are not won in one sitting.
var earned: Array = []
var charts: Array = []


## Beside the game, where RecompLauncher has given it a line.
static func start(parent: Node) -> void:
	var session := OS.get_environment("RL_SESSION")
	if session == "" or _here != null:
		return
	var one := Achievements.new()
	one.line = LauncherLine.new(session)
	parent.add_child(one)


## A human at this machine has done the deed.
static func earn(deed: String) -> void:
	if _here != null:
		_here._earn(deed)


## Whose deeds count: a human's who sits at this machine, in the chair or away from it. The computers' do not, nor do
## those of a player whose turn or battle only runs here.
static func ours(world: World, owner: String) -> bool:
	if owner == "player":
		return world.human_nation not in Seats.remote
	return Seats.at_table(world, owner)


## A won game (World._human_wins).
static func won(world: World) -> void:
	if _here == null or not ours(world, "player"):
		return
	earn(WINS[world.goal])
	if world.difficulty == Balance.LEVEL_NAMES.size() - 1:
		earn("win_hardest")
	if world.map_number not in _here.charts:
		_here.charts.append(world.map_number)
		_here._keep()
	if _here.charts.size() == CHARTS:
		earn("win_all_charts")


## A battle is over, for those of its two sides that are ours, or for `side` alone.
static func fought(world: World, battle: BattleSim, side := "") -> void:
	if _here == null:
		return
	for owner: String in [battle.attacker, battle.defender]:
		if not (ours(world, owner) if side == "" else owner == side):
			continue
		if battle.result == BattleSim.TRUCE:
			earn("truce")
		for unit: Dictionary in battle.units:
			if not bool(unit["fort"]) and str(unit["owner"]) != owner and _went_down(world, unit["ship"]):
				earn("sink_ship")
		if battle.winner() != owner:
			continue
		if Planner.PIRATES in [battle.attacker, battle.defender]:
			earn("beat_pirates")
		if battle.port_battle and owner == battle.attacker and int(battle.port.get("fort_level", 0)) > 0:
			earn("take_fort")


## A game was read from a file: what follows at once is not trusted as much (the format's save_loaded).
static func loaded() -> void:
	if _here != null and _here.line != null:
		_here.line.say({"t": "save_loaded", "frame": Engine.get_process_frames()})


static func _went_down(world: World, ship: Dictionary) -> bool:
	return int(ship.get("leaks", 0)) >= int(world.ships.get(str(ship.get("type", "")), {}).get("leak_max", 1))


func _enter_tree() -> void:
	_here = self
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	var kept: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	if kept is Dictionary:
		earned = kept.get("earned", []) if kept.get("earned") is Array else []
		charts = (kept.get("charts", []) as Array).map(func(number: Variant) -> int: return int(number)) if kept.get("charts") is Array else []
	for deed: Variant in earned:
		_tell(str(deed), true)


func _process(_delta: float) -> void:
	if line != null:
		line.poll()


func _exit_tree() -> void:
	if line != null:
		line.close()
	if _here == self:
		_here = null


## Told every time, since one that was only reported as earlier counts for more when it is done again; the launcher
## keeps each once.
func _earn(deed: String) -> void:
	if deed not in earned:
		earned.append(deed)
		_keep()
	_tell(deed)


func _tell(deed: String, earlier := false) -> void:
	if line == null:
		return
	var event := {"t": "event", "name": deed, "frame": Engine.get_process_frames()}
	if earlier:
		event["earlier"] = true
	line.say(event)


func _keep() -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file != null:
		file.store_string(JSON.stringify({"earned": earned, "charts": charts}))

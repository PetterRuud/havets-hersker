class_name BattleHost
extends RefCounted

## Online, a battle with a side played at another machine is fought at the host (notes/multiplayer.md,
## step 5). The machine holding the world sends it here with the battle (as ids, World.battle_ids);
## this keeps its own copy of that world, begins the battle there, and steps it at the battle
## view's pace. Every machine that shows the battle (the holder and each human side's) gets its
## opening and then its states, and gives its orders as commands, which are checked here against
## the side of the player who sent them. At the end the outcome is applied (World.finish_battle) and
## the world goes back to the holder, who shows the results and the prize as after any battle.
## The hot seat's split-screen battle is the model: each human steers only their own side.

## How often the states go out, in seconds: the view draws between them from the last.
const SEND_EVERY := 0.1
## How many states each event (a shot, a hit, a captain's line) goes out in: a state lost on the line
## is stood in for by the next, which carries its events again, numbered so none is shown twice
## (BattleSim.follow). Five states are half a second.
const EVENT_WINDOW := 5
## The battle view, whose pace the host's battle keeps (speed_scale, start_speed).
const BattleView := preload("res://src/view/battle/sea_battle.gd")

var world := World.new()
var battle: BattleSim
var entry: Dictionary = {}
## The machine whose turn it is, which gets the world back.
var holder := 0
## Peer id -> the side its player steers (0 attacker, 1 defender).
var sides: Dictionary = {}
## Everyone shown the battle: the holder and the sides' machines.
var watchers: Array = []
## The battle view's speed level (SeaBattle.start_speed): one for the battle, set by any machine
## that shows it (`pace`), as either half of the hot seat's split screen sets it. `hurry` multiplies
## it, for the tests.
var speed := 8
var hurry := 1.0
## Peer -> true while that machine shows a first help: the battle stands, as the hot seat's does
## while the parrot speaks (FUN_00022c80 waits for its click).
var holds: Dictionary = {}
var _event_number := 0
var _sends := 0
## [the send's number, a numbered event] for the last EVENT_WINDOW sends.
var _recent: Array = []
var _pace := BattleSim.Pace.new()
var _send_left := 0.0
var _close_clock := 0
var _done := false

static var _charts: Array = []


static func charts() -> Array:
	if _charts.is_empty():
		var data: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))
		if data is Dictionary:
			_charts = data.get("maps", [])
	return _charts


func running() -> bool:
	return battle != null and not _done


## Begins the battle in the holder's world. `owner_of` gives the peer playing a nation (0 for one
## whose player is away). "" or why it cannot be fought here.
func start(bytes: PackedByteArray, ids: Dictionary, holder_peer: int, owner_of: Callable) -> String:
	var err := SaveGame.apply_bytes(world, charts(), bytes)
	if err != "":
		return err
	entry = world.battle_from_ids(ids)
	if entry.is_empty():
		return GameText.ui("That battle cannot be fought.")
	holder = holder_peer
	sides = {}
	watchers = [holder_peer]
	_done = false
	_pace = BattleSim.Pace.new()
	_send_left = 0.0
	_close_clock = 0
	holds = {}
	_event_number = 0
	_sends = 0
	_recent = []
	speed = BattleView.start_speed()
	world.pending_battles = [entry]
	battle = world.begin_battle(entry)
	battle.shown = true
	battle.auto_sides = [true, true]
	for side in 2:
		var nation := nation_of(battle.attacker if side == 0 else battle.defender)
		var peer := int(owner_of.call(nation)) if nation >= 0 else 0
		if peer > 0:
			sides[peer] = side
			battle.auto_sides[side] = false
			if peer not in watchers:
				watchers.append(peer)
	# FUN_0002dcb0: a human holding the port chooses its defender on the battle screen before the
	# clock starts (Commands.BattleGuard, from their own machine); the battle stands until then.
	# With no fleet lying there, or no player at the port's side, the choice is made at once, as for
	# a computer owner: the fleet with the most guns.
	if _choosing() and (sides.values().find(1) < 0 or FleetAI.port_guards(world, battle.port, battle.defender).is_empty()):
		choose_guard()
	world.live_battle = battle
	return ""


## The port's defender chosen for its owner, as for a computer (FUN_0002dcb0): the fleet with the
## most guns lying there, if any.
func choose_guard() -> void:
	if battle == null or not _choosing():
		return
	battle.guard_chosen = true
	var guard := FleetAI.best_defender(world, battle.port, battle.defender)
	if not guard.is_empty():
		world.defend_port(entry, battle, guard)


## The battle stands: a machine reads a first help, or the port's owner has not chosen its
## defender yet (BattleGuard wants the clock at 0).
func standing() -> bool:
	return battle != null and (not holds.is_empty() or _choosing())


## A port's defender not chosen yet. Not port_battle: a fleet looked at in the choice
## (BattleSim.set_defender) makes it a fleet battle before it is taken.
func _choosing() -> bool:
	return not battle.port.is_empty() and not battle.guard_chosen


## A watcher's pace (NetLink.battle_pace): the speed level for everyone (-1 leaves it), and its hold
## while it shows a first help.
func pace(peer: int, level: int, hold: bool) -> void:
	if not running() or peer not in watchers:
		return
	if level >= 0:
		speed = clampi(level, 0, BattleView.SPEED_LEVELS - 1)
	if hold:
		holds[peer] = true
	else:
		holds.erase(peer)


## The nation of a human owner in this world, or -1 for a computer's.
func nation_of(owner: String) -> int:
	if owner == "player":
		return world.human_nation
	if Seats.parked(world, owner):
		return Balance.NATION_IDS.find(owner)
	return -1


## What a watcher needs to show the battle: the world as it began, the battle by its ids, the side
## the watcher steers (-1 for none) and the battle's opening.
func opening_for(peer: int, bytes: PackedByteArray) -> Dictionary:
	return {"world": bytes, "ids": world.battle_ids(entry), "side": int(sides.get(peer, -1)), "battle": battle.opening()}


## A watcher's order, rebuilt from the wire. Only the battle's commands, and only for the sender's
## own side: whatever side the wire names is overwritten. "" or the refusal.
func order(peer: int, wire: Variant) -> String:
	if not running():
		return GameText.ui("No battle is being fought.")
	var command: Object = Commands.from_wire(wire)
	if command == null:
		return GameText.ui("That command is not known.")
	if not (command is Commands.BattleOrder or command is Commands.BattleAuto or command is Commands.BattleTruce or command is Commands.BattleGuard):
		return GameText.ui("That order cannot be given.")
	command.set("side", int(sides.get(peer, -1)))
	return str(command.call("on", battle, world))


## A watcher's machine left: its side goes to the computer. The holder's leaving ends the battle
## without an outcome; its turn starts again from the hand-over when it comes back.
func drop(peer: int) -> bool:
	watchers.erase(peer)
	holds.erase(peer)
	if sides.has(peer) and battle != null:
		var side := int(sides[peer])
		battle.auto_sides[side] = true
		sides.erase(peer)
		# The port's owner went before choosing its defender: chosen for it, as for a computer.
		if side == 1:
			choose_guard()
	if peer == holder:
		battle = null
		world.live_battle = null
		return true
	return false


## One frame of the battle at the view's pace (SeaBattle._process, _step_clock). Returns the
## state to send when it is due, else {}.
func step(delta: float) -> Dictionary:
	if not running():
		return {}
	var due := 0 if standing() else _pace.passes(delta * hurry, speed, battle.seen_passes)
	while due > 0 and not _done:
		due -= 1
		battle.seen_level = speed
		if battle.result == -1:
			battle.tick()
			if battle.result != -1:
				_close_clock = battle.clock + BattleSim.CLOSE_TIME
				# 0x38216: a result brings the speed back to the start level.
				speed = BattleView.start_speed()
		else:
			battle.close_tick()
			if battle.result != -1 and battle.clock >= _close_clock:
				_done = true
	_send_left -= delta
	if _send_left > 0.0 and not _done:
		return {}
	_send_left = SEND_EVERY
	return _numbered(battle.state())


## A state as it goes out: the new events numbered and the last EVENT_WINDOW sends' events with
## them, the speed and whether the battle stands.
func _numbered(now: Dictionary) -> Dictionary:
	battle.events.clear()
	_sends += 1
	for event: Variant in now.get("events", []):
		if event is Dictionary:
			_event_number += 1
			event["seq"] = _event_number
			_recent.append([_sends, event])
	_recent = _recent.filter(func(pair: Array) -> bool: return int(pair[0]) > _sends - EVENT_WINDOW)
	now["events"] = _recent.map(func(pair: Array) -> Dictionary: return pair[1])
	now["speed"] = speed
	now["held"] = standing()
	return now


func finished() -> bool:
	return battle != null and _done


## The battle's outcome on the world (FUN_00029450), as the view's end does. Every human winner is
## offered the prize's transfer (1.3 0xaeaa0 goes by the winner's human byte): the holder's player
## on its own machine, a winner at another machine on theirs, which the holder lends the world to
## (Game._on_results_closed); so no human is at another table here. Returns the world for the
## holder and what every watcher is told: the battle by its ids, the prize, the last state.
func finish() -> Array:
	var kept := Seats.remote
	Seats.remote = []
	world.finish_battle(entry, battle, false)
	Seats.remote = kept
	world.live_battle = null
	var told := {"ids": world.battle_ids(entry), "prize": world.prize_fleet_id, "final": _numbered(battle.state(true))}
	var bytes := SaveGame.to_bytes(world)
	battle = null
	entry = {}
	return [bytes, told]

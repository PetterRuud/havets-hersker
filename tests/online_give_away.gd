extends SceneTree

# Issue #4 (decided 2026-12-19, notes/multiplayer.md): the host gives the nation of a player who is
# away to the computer, by its row on the in-game menu, as a human at the table is given away (1.3
# 0xe0080, Commands.LeaveSeat). Three whole games in one process: the host (nation 0), Bjørn (1)
# and Carl (2). The rows of players who are there do not turn; Carl's, once he is away, does not
# turn while Bjørn holds the world, nor on a guest; with the turn waiting at Carl's seat it turns,
# and Continue gives it away: the host takes the world, Carl's round ends, and the next human
# plays, with no seat waiting for Carl. His hello is turned away. Then Bjørn leaves while the host holds the
# world, and his nation, parked there, goes to the computer at Save; the save has no seats left.

const PORT := 24764
const SAVE := "online give away"
const MENU := preload("res://src/view/ui/start_menu.gd")

var failed := []


func _branch(name: String) -> Array:
	var holder := Node.new()
	holder.name = name
	root.add_child(holder)
	set_multiplayer(SceneMultiplayer.new(), NodePath("/root/" + name))
	var link := NetLink.new()
	link.name = "Net"
	holder.add_child(link)
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	game.net_link = link
	holder.add_child(game)
	return [link, game]


func _wait(check: Callable, frames := 400) -> bool:
	for _i in frames:
		if check.call():
			return true
		await process_frame
	return check.call()


func _icon(row: int) -> Vector2:
	return Vector2(MENU.NATION_ICON_X + 6, float(MENU.NATION_Y[row]) + 6)


## The host's menu over its game, opened as Escape opens it, its message cleared.
func _open_menu(game: Node) -> Control:
	game._show_start_menu()
	var menu: Control = game._start_menu
	menu.message = ""
	return menu


func _initialize() -> void:
	await process_frame
	var host_side := _branch("HostSide")
	var bjorn_side := _branch("BjornSide")
	var carl_side := _branch("CarlSide")
	var host: NetLink = host_side[0]
	var bjorn: NetLink = bjorn_side[0]
	var carl: NetLink = carl_side[0]
	var a: Node = host_side[1]
	var b: Node = bjorn_side[1]
	var c: Node = carl_side[1]
	for _i in 4:
		await process_frame
	for pair in [[a, host], [b, bjorn], [c, carl]]:
		pair[0]._start_menu.net_link = pair[1]
		pair[0]._watch_net()
	var menu = a._start_menu
	menu.settings.merge({"map": 0, "year": 1540, "seed": 64}, true)
	menu._press("new")
	menu.click(menu.BOARD_AT + menu.ONLINE_AT.get_center())
	menu.online.port = PORT
	menu.online.password = "hav"
	menu.online.click(menu.online.row_rect(0).get_center())
	bjorn.join("Bjørn", "127.0.0.1", PORT, "hav")
	if not await _wait(func() -> bool: return bjorn.is_online() and not bjorn.lobby.is_empty()):
		failed.append("Bjørn did not join")
	carl.join("Carl", "127.0.0.1", PORT, "hav")
	if not await _wait(func() -> bool: return carl.is_online() and not carl.lobby.is_empty()):
		failed.append("Carl did not join")
	bjorn.take_nation(1)
	carl.take_nation(2)
	if not await _wait(func() -> bool: return host.peer_of(1) == bjorn.my_id() and host.peer_of(2) == carl.my_id()):
		failed.append("no nations for the guests")
		_end()
		return
	menu.online.click(menu.online.TICK.get_center())
	if not await _wait(func() -> bool: return b._game_running and b._waiting_online and c._game_running and c._waiting_online):
		failed.append("the guests are not waiting")
		_end()
		return
	if a.world.seats != [0, 1, 2] or host.seat_order != [0, 1, 2]:
		failed.append("the seats: %s, order %s" % [a.world.seats, host.seat_order])
	for game in [a, b, c]:
		game.world.first_tips.clear()
		game._first_help.active = false

	# The host's turn: the rows of players who are there do not turn, nor does the host's own.
	menu = _open_menu(a)
	for row in [1, 2]:
		menu.message = ""
		menu.click(_icon(row))
		if not menu.leaving.is_empty() or menu.message != "Players cannot be changed in an online game.":
			failed.append("the row of a player who is there turned: row %d, leaving %s, %s" % [row, menu.leaving, menu.message])
	menu._press("start")

	# Bjørn's turn; Carl leaves. His row does not turn while Bjørn holds the world.
	a.world.seat_due = true
	a._hand_over()
	if not await _wait(func() -> bool: return not b._waiting_online and b.world.human_nation == 1):
		failed.append("the turn did not reach Bjørn")
		_end()
		return
	var carl_id := carl.my_id()
	carl.leave()
	if not await _wait(func() -> bool: return not host.players.has(carl_id)):
		failed.append("the host did not see Carl go")
	if host.absent != {2: "Carl"} or host.holder != bjorn.my_id():
		failed.append("Carl's seat does not wait: absent %s, holder %d" % [host.absent, host.holder])
	menu = _open_menu(a)
	menu.click(_icon(2))
	if not menu.leaving.is_empty() or menu.message != "Wait until the other player's turn is over.":
		failed.append("Carl's row turned while Bjørn holds the world: %s, %s" % [menu.leaving, menu.message])
	if host.give_away(2, PackedByteArray()) or host.absent != {2: "Carl"}:
		failed.append("the link gave Carl's seat away while Bjørn holds the world")
	menu._press("start")

	# Bjørn hands over to Carl, who is away: every machine waits at Carl's flag.
	b.world.seat_due = true
	b._hand_over()
	if not await _wait(func() -> bool: return host.holder == 0 and host.turn_nation == 2 and a._waiting_online and b._waiting_online):
		failed.append("the turn does not wait for Carl (holder %d, turn %d)" % [host.holder, host.turn_nation])
		_end()
		return
	# Only the host gives a seat away.
	if bjorn.give_away_problem(2) != "Players cannot be changed in an online game." or bjorn.give_away(2, PackedByteArray()):
		failed.append("a guest may give Carl's seat away: %s" % bjorn.give_away_problem(2))
	# Now the host may turn Carl's row, and back, but still not Bjørn's.
	menu = _open_menu(a)
	menu.click(_icon(2))
	if menu.leaving != [2] or menu.message != "" or menu._world_kind(2) != MENU.KIND_COMPUTER:
		failed.append("Carl's row did not turn: %s, %s" % [menu.leaving, menu.message])
	menu.click(_icon(2))
	if not menu.leaving.is_empty():
		failed.append("Carl's row did not turn back: %s" % [menu.leaving])
	menu.click(_icon(2))
	menu.click(_icon(1))
	if menu.leaving != [2]:
		failed.append("Bjørn's row turned: %s" % [menu.leaving])
	# Continue gives it away: the host takes the world, Carl's round goes on as the computer's, the
	# seat waits no more. It does not reopen the month's Chronik (1.3 shows it at the round start).
	var month_seen: int = a._chronicle_month
	menu._press("start")
	if a._chronicle_month != month_seen:
		failed.append("Continue reopened the month's Chronik (%d to %d)" % [month_seen, a._chronicle_month])
	if not host.absent.is_empty() or host.knocked != [2] or host.holder != 1 or host.turn_nation != 2:
		failed.append("the link after the give-away: absent %s, knocked %s, holder %d, turn %d" % [host.absent, host.knocked, host.holder, host.turn_nation])
	# The rest of Carl's round is the computer's (World.leave_chair, issue #26), and the chair the host's.
	if a._waiting_online or a.world.human_nation != 0 or a.world.seat_leaving != -1 or a.world.seats.has(2) or not (a.world.rounds_open or a.world.seat_due):
		failed.append("the host does not play the rest of Carl's round as the computer's: waiting %s, chair %d, leaving %d, seats %s, open %s" % [a._waiting_online, a.world.human_nation, a.world.seat_leaving, a.world.seats, a.world.rounds_open])
	if host.online_seats() != {1: "Bjørn"}:
		failed.append("the seats a save gives out: %s" % host.online_seats())
	# The computers' rounds go by and the host's own seat sits down. A Chronik the month's turn
	# brings is clicked away.
	var carl_owner: String = Balance.NATION_IDS[2]
	if not await _wait(func() -> bool:
			if a._chronicle != null and a._chronicle.visible:
				a._chronicle.close()
			return a.world.human_nation == 0 and not a.world.seats.has(2) and not a.world.rounds_open and not a.world.seat_due, 6000):
		failed.append("the turn did not go on past Carl: chair %d, seats %s, step %d, rounds %s, due %s, reports %d" % [a.world.human_nation, a.world.seats, a.world.step_in_round, a.world.rounds_open, a.world.seat_due, a.world.reports.size()])
		_end()
		return
	# The waiting machine's flag screen shows the host's nation now, not Carl's (NetLink.show_turn).
	if not await _wait(func() -> bool: return bjorn.shown_nation == 0 and b._round_flags != null and b._round_flags._shown_owner == Balance.NATION_IDS[0]):
		failed.append("Bjørn's flag screen still shows Carl's turn: shown %d, flag %s" % [bjorn.shown_nation, b._round_flags._shown_owner if b._round_flags != null else "none"])
	if bjorn.turn_nation != 2 or host.turn_nation != 2:
		failed.append("the turn order's nation moved with the flag: %d, %d" % [bjorn.turn_nation, host.turn_nation])
	if a.world.seats != [0, 1] or Seats.parked(a.world, carl_owner) or not a.world.nations.has(carl_owner) or a._waiting_online:
		failed.append("Carl's nation is not the computer's: seats %s, parked %s, waiting %s" % [a.world.seats, Seats.parked(a.world, carl_owner), a._waiting_online])
	# Carl cannot take it back by name and password.
	var reasons: Array = []
	carl.join_failed.connect(func(reason: String) -> void: reasons.append(reason))
	carl.join("Carl", "127.0.0.1", PORT, "hav")
	if not await _wait(func() -> bool: return not reasons.is_empty()):
		failed.append("Carl's hello was not turned away")
	elif reasons[0] != "The game has already begun.":
		failed.append("Carl's hello: %s" % reasons[0])
	# The host's turn ends; Bjørn's world has Carl's nation as the computer's.
	a.world.seat_due = true
	a._hand_over()
	if not await _wait(func() -> bool: return not b._waiting_online and b.world.human_nation == 1):
		failed.append("the turn did not reach Bjørn after the give-away")
		_end()
		return
	if b.world.seats != [0, 1] or Seats.parked(b.world, carl_owner) or not b.world.nations.has(carl_owner):
		failed.append("Bjørn's world: seats %s, Carl parked %s" % [b.world.seats, Seats.parked(b.world, carl_owner)])
	# Bjørn hands back (past Carl's nation) and leaves while the host holds the world.
	b.world.seat_due = true
	b._hand_over()
	if not await _wait(func() -> bool: return not a._waiting_online and a.world.human_nation == 0 and host.holder == 1):
		failed.append("the world did not come back to the host past Carl's nation (holder %d)" % host.holder)
		_end()
		return
	var bjorn_id := bjorn.my_id()
	bjorn.leave()
	if not await _wait(func() -> bool: return not host.players.has(bjorn_id)):
		failed.append("the host did not see Bjørn go")
	if host.absent != {1: "Bjørn"} or host.holder != 1:
		failed.append("Bjørn's seat does not wait: absent %s, holder %d" % [host.absent, host.holder])
	# His row turns, and Save gives it away at once: his nation is parked in the host's world.
	menu = _open_menu(a)
	menu.click(_icon(1))
	if menu.leaving != [1]:
		failed.append("Bjørn's row did not turn: %s, %s" % [menu.leaving, menu.message])
	menu._press("save")
	var bjorn_owner: String = Balance.NATION_IDS[1]
	if a.world.seats != [0] or Seats.parked(a.world, bjorn_owner) or not a.world.nations.has(bjorn_owner):
		failed.append("Bjørn's nation is not the computer's: seats %s, parked %s" % [a.world.seats, Seats.parked(a.world, bjorn_owner)])
	if not host.absent.is_empty() or host.knocked != [2, 1] or not host.online_seats().is_empty():
		failed.append("the link after Bjørn's give-away: absent %s, knocked %s, seats %s" % [host.absent, host.knocked, host.online_seats()])
	# The save has no other machine's seat: it loads as a game on one machine.
	SaveGame.delete(SAVE)
	a._on_menu_save(SAVE)
	if not FileAccess.file_exists(SaveGame.path_of(SAVE)):
		failed.append("the host did not save: %s" % menu.message)
	elif not SaveGame.online_of(SAVE).is_empty():
		failed.append("the save gives out seats: %s" % SaveGame.online_of(SAVE))
	menu.disk_mode = ""
	reasons.clear()
	bjorn.join_failed.connect(func(reason: String) -> void: reasons.append(reason))
	bjorn.join("Bjørn", "127.0.0.1", PORT, "hav")
	if not await _wait(func() -> bool: return not reasons.is_empty()) or reasons[0] != "The game has already begun.":
		failed.append("Bjørn's hello: %s" % str(reasons))
	host.leave()
	SaveGame.delete(SAVE)
	_end()


func _end() -> void:
	print("ONLINE GIVE AWAY " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

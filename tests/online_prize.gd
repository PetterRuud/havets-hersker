extends SceneTree

# notes/multiplayer.md, step 5: a prize won by a player at another machine. Two whole games in one
# process. The host's player (England) holds the world and attacks the guest's fleet (France's);
# England's ships strike, and France takes them. As the hot seat lends the chair to a human who won
# from outside it (1.3 0xaeaa0), the holder lends the world to the winner's machine for the
# transfer: the guest reads its results, then takes its prize at its own transfer screen, and the
# world goes back to the host with what it took, the ships left under "Prise" back in England's own
# fleet. The host's clock stands meanwhile. A winner's machine that leaves before it is done has
# the prize shared out at the host, as for a fight fought unseen. The same the other way round, the
# guest holding the world and the host's player winning.

const PORT := 24763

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


func _wait(check: Callable, frames := 600) -> bool:
	for _i in frames:
		if check.call():
			return true
		await process_frame
	return check.call()


func _ship() -> Dictionary:
	return {"type": "frigate", "crew": 80, "guns": 10, "gun_type": 2, "shot": 100, "morale": 0, "provisions": 800, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}


func _ships(world: World, owner: String, id: String) -> int:
	return (world.owner_fleet(owner, id).get("ships", []) as Array).size()


## England attacks France's fleet at the host, and its ships strike: France's prize.
func _lost_battle(host: NetLink, a: Node, b: Node, tag: String) -> bool:
	var world: World = a.world
	world.reports.clear()
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"])) + Vector2(40, 0)
	var ours := {"id": "england-" + tag, "name": "Home Fleet", "port_id": "", "lane": [], "anchor": at, "ships": [_ship(), _ship()]}
	world.fleets.append(ours)
	var theirs := {"id": "france-" + tag, "name": "Flotte", "port_id": "", "lane": [], "anchor": at, "ships": [_ship(), _ship()], "owner": "france"}
	FleetAI.nation_fleets(world.nations["france"]).append(theirs)
	var entry := {"owner": "player", "fleet": ours, "target": theirs, "target_owner": "france"}
	world.pending_battles.append(entry)
	world.reports.push_front({"title": "Battle", "body": "We attack!", "battle": entry})
	a._present_report()
	a._on_battle_start()
	if not await _wait(func() -> bool: return a._sea_battle.visible and b._sea_battle.visible):
		failed.append("%s: the battle is not shown on both" % tag)
		return false
	var battle: BattleSim = host.battle_host.battle
	host.battle_host.hurry = 40.0
	for unit: Dictionary in battle.units:
		if int(unit["side"]) == 0:
			unit["state"] = BattleSim.STRUCK
	if not await _wait(func() -> bool: return not a._battle_away and a._battle_results.visible, 1500):
		failed.append("%s: the world did not come back to the host (result %d)" % [tag, battle.result])
		return false
	if a._battle_results.battle.result != BattleSim.DEFENDER_WON or BattleOutcome.prize_holder(a.world) != "france":
		failed.append("%s: result %d, prize holder '%s'" % [tag, a._battle_results.battle.result, BattleOutcome.prize_holder(a.world)])
		return false
	if not await _wait(func() -> bool: return b._battle_results.visible and b._results_elsewhere):
		failed.append("%s: the guest has no results screen" % tag)
		return false
	return true


func _initialize() -> void:
	await process_frame
	var host_side := _branch("HostSide")
	var guest_side := _branch("GuestSide")
	var host: NetLink = host_side[0]
	var guest: NetLink = guest_side[0]
	var a: Node = host_side[1]
	var b: Node = guest_side[1]
	for _i in 4:
		await process_frame
	a._start_menu.net_link = host
	b._start_menu.net_link = guest
	a._watch_net()
	b._watch_net()
	var menu = a._start_menu
	menu.settings.merge({"map": 0, "year": 1540, "seed": 33}, true)
	menu._press("new")
	menu.click(menu.BOARD_AT + menu.ONLINE_AT.get_center())
	menu.online.port = PORT
	menu.online.click(menu.online.row_rect(0).get_center())
	guest.join("Bjørn", "127.0.0.1", PORT)
	if not await _wait(func() -> bool: return guest.is_online() and not guest.lobby.is_empty()):
		failed.append("the guest did not join")
	guest.take_nation(1)
	if not await _wait(func() -> bool: return host.peer_of(1) == guest.my_id()):
		failed.append("no nation for the guest")
	menu.online.click(menu.online.TICK.get_center())
	if not await _wait(func() -> bool: return b._game_running and b._waiting_online):
		failed.append("the guest is not waiting")
		_end()
		return
	if not await _lost_battle(host, a, b, "war"):
		_end()
		return
	# The host reads its results; the world goes to France's machine for the prize.
	var step: int = a.world.step_in_round
	var month: int = a.world.month
	a._on_results_closed()
	if not a._prize_away or host.lent_to != guest.my_id():
		failed.append("the world was not lent for the prize (away %s, lent to %d)" % [a._prize_away, host.lent_to])
	# The guest still reads its own results: the transfer waits for them.
	if not await _wait(func() -> bool: return not b._prize_waiting.is_empty()):
		failed.append("the lent world did not reach the guest")
	if b._prize_here or b._market.visible:
		failed.append("the transfer opened over the guest's results")
	b._on_results_closed()
	if not b._prize_here or not b._market.visible or b.world.human_nation != 1 or b.world.prize_fleet_id != BattleOutcome.PRIZE_ID:
		failed.append("the guest has no transfer: here %s, market %s, chair %d, prize '%s'" % [b._prize_here, b._market.visible, b.world.human_nation, b.world.prize_fleet_id])
		_end()
		return
	if b._waiting_online or (b._round_flags != null and b._round_flags.visible):
		failed.append("the guest's flag screen is over its transfer")
	# France takes one ship and leaves the other.
	var prize: Dictionary = b.world.fleet_by_id(BattleOutcome.PRIZE_ID)
	var mine: Dictionary = b.world.fleet_by_id("france-war")
	if prize.is_empty() or mine.is_empty() or (prize["ships"] as Array).size() != 2:
		failed.append("the guest's prize: %s" % str(prize.get("ships", [])))
		_end()
		return
	(mine["ships"] as Array).append((prize["ships"] as Array).pop_front())
	for _i in 10:
		await process_frame
	if a.world.step_in_round != step or a.world.month != month:
		failed.append("the host's clock ran while the world was lent")
	b._on_back()
	if b._prize_here or not b._waiting_online or b._market.visible:
		failed.append("the guest did not give the world back")
	if not await _wait(func() -> bool: return not a._prize_away):
		failed.append("the world did not come back to the host")
		_end()
		return
	if a.world.prize_fleet_id != "" or a.world.human_nation != 0 or a._waiting_online:
		failed.append("the host's turn does not go on: prize '%s', chair %d" % [a.world.prize_fleet_id, a.world.human_nation])
	if _ships(a.world, "france", "france-war") != 3 or _ships(a.world, "player", "england-war") != 1:
		failed.append("after the transfer: France %d, England %d" % [_ships(a.world, "france", "france-war"), _ships(a.world, "player", "england-war")])
	if host.lent_to != 0:
		failed.append("the lend was not closed")
	if not await _the_other_way(host, a, b):
		_end()
		return

	# Again, and France's machine leaves with the world: the prize is shared out at the host.
	if not await _lost_battle(host, a, b, "again"):
		_end()
		return
	b._on_results_closed()
	a._on_results_closed()
	if not await _wait(func() -> bool: return b._prize_here):
		failed.append("the second prize did not reach the guest")
	guest.leave()
	if not await _wait(func() -> bool: return not a._prize_away):
		failed.append("the host still waits for a machine that left")
	elif a.world.prize_fleet_id != "" or _ships(a.world, "france", "france-again") != 4:
		failed.append("the left prize was not shared out: France %d" % _ships(a.world, "france", "france-again"))
	host.leave()
	_end()


# The other way round: the guest (France) holds the world and attacks England's fleet; France's
# ships strike, and the host's player wins. The guest lends the world to the host for the transfer
# (through the host's own link), and has it back after. Then the world goes back to the host.
func _the_other_way(host: NetLink, a: Node, b: Node) -> bool:
	a.world.seat_due = true
	a._hand_over()
	if not await _wait(func() -> bool: return b._game_running and not b._waiting_online and b.world.human_nation == 1):
		failed.append("the turn did not reach the guest")
		return false
	if b._round_flags != null and b._round_flags.visible:
		b._round_flags.close()
	var world: World = b.world
	world.reports.clear()
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"])) + Vector2(40, 0)
	var ours := {"id": "france-back", "name": "Flotte", "port_id": "", "lane": [], "anchor": at, "ships": [_ship(), _ship()]}
	world.fleets.append(ours)
	var theirs := {"id": "england-back", "name": "Home Fleet", "port_id": "", "lane": [], "anchor": at, "ships": [_ship(), _ship()], "owner": "england"}
	FleetAI.nation_fleets(world.nations["england"]).append(theirs)
	var entry := {"owner": "player", "fleet": ours, "target": theirs, "target_owner": "england"}
	world.pending_battles.append(entry)
	world.reports.push_front({"title": "Battle", "body": "We attack!", "battle": entry})
	b._present_report()
	b._on_battle_start()
	if not await _wait(func() -> bool: return a._sea_battle.visible and b._sea_battle.visible):
		failed.append("the other way: the battle is not shown on both")
		return false
	var battle: BattleSim = host.battle_host.battle
	host.battle_host.hurry = 40.0
	for unit: Dictionary in battle.units:
		if int(unit["side"]) == 0:
			unit["state"] = BattleSim.STRUCK
	if not await _wait(func() -> bool: return not b._battle_away and b._battle_results.visible, 1500):
		failed.append("the other way: the world did not come back to the guest")
		return false
	if BattleOutcome.prize_holder(b.world) != "england":
		failed.append("the other way: prize holder '%s'" % BattleOutcome.prize_holder(b.world))
		return false
	if not await _wait(func() -> bool: return a._battle_results.visible and a._results_elsewhere):
		failed.append("the other way: the host has no results screen")
	b._on_results_closed()
	if not b._prize_away:
		failed.append("the other way: the guest did not lend the world")
	if not await _wait(func() -> bool: return host.lent_to == 1 and not a._prize_waiting.is_empty()):
		failed.append("the other way: the lent world did not reach the host (lent to %d)" % host.lent_to)
	a._on_results_closed()
	if not a._prize_here or not a._market.visible or a.world.human_nation != 0:
		failed.append("the other way: the host has no transfer (chair %d)" % a.world.human_nation)
		return false
	var prize: Dictionary = a.world.fleet_by_id(BattleOutcome.PRIZE_ID)
	var mine: Dictionary = a.world.fleet_by_id("england-back")
	(mine["ships"] as Array).append((prize["ships"] as Array).pop_front())
	a._on_back()
	if not await _wait(func() -> bool: return not b._prize_away):
		failed.append("the other way: the world did not come back to the guest")
		return false
	if b.world.prize_fleet_id != "" or b.world.human_nation != 1 or not a._waiting_online or a._prize_here:
		failed.append("the other way: the guest's turn does not go on")
	if _ships(b.world, "england", "england-back") != 3 or _ships(b.world, "player", "france-back") != 1:
		failed.append("the other way, after the transfer: England %d, France %d" % [_ships(b.world, "england", "england-back"), _ships(b.world, "player", "france-back")])
	# The world goes back to the host.
	b.world.seat_due = true
	b._hand_over()
	if not await _wait(func() -> bool: return not a._waiting_online and a.world.human_nation == 0):
		failed.append("the turn did not come back to the host")
		return false
	if a._round_flags != null and a._round_flags.visible:
		a._round_flags.close()
	return true


func _end() -> void:
	print("ONLINE PRIZE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

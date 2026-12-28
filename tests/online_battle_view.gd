extends SceneTree

# notes/multiplayer.md, step 5, through the screens: two whole games in one process. The host's
# player (England) holds the world and attacks the guest's fleet (France's). The battle goes to the
# host's battle runner; both games show it in their battle view, each steering its own side: the
# view's orders are commands that go over the wire; the speed is one for both, and a first help on
# one machine holds the battle at the host. A truce from both ends it, the world comes back
# to the host's game with the results, and the guest reads its own side's results and goes back to
# waiting. Then the other way: the guest holds the world and attacks the host's fleet, and the host
# fights its side while it judges.

const PORT := 24742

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
	menu.settings.merge({"map": 0, "year": 1540, "seed": 31}, true)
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
	# England's turn on the host: its fleet meets France's.
	var world: World = a.world
	world.reports.clear()
	var france := Balance.NATION_IDS[1]
	var at := Vector2(world.ports[0].get("water", world.ports[0]["map"])) + Vector2(40, 0)
	var ours := {"id": "england-war", "name": "Home Fleet", "port_id": "", "lane": [], "anchor": at, "ships": [_ship(), _ship()]}
	world.fleets.append(ours)
	var theirs := {"id": "france-war", "name": "Flotte", "port_id": "", "lane": [], "anchor": at, "ships": [_ship(), _ship()], "owner": france}
	FleetAI.nation_fleets(world.nations[france]).append(theirs)
	var entry := {"owner": "player", "fleet": ours, "target": theirs, "target_owner": france}
	world.pending_battles.append(entry)
	world.reports.push_front({"title": "Battle", "body": "We attack!", "battle": entry})
	a._present_report()
	if not a._battle_intro.visible:
		failed.append("no pre-battle screen")
	a._on_battle_start()
	if not a._battle_away or not world.pending_battles.is_empty():
		failed.append("the battle was not sent to the host (away %s)" % a._battle_away)
	# Both games show it, each its own side.
	if not await _wait(func() -> bool: return a._sea_battle.visible and b._sea_battle.visible):
		failed.append("the battle is not shown on both: host %s, guest %s" % [a._sea_battle.visible, b._sea_battle.visible])
		_end()
		return
	var left = a._sea_battle
	var right = b._sea_battle
	if not left.mirror or not right.mirror or left.human_side != 0 or right.human_side != 1:
		failed.append("views: host mirror %s side %d, guest mirror %s side %d" % [left.mirror, left.human_side, right.mirror, right.human_side])
	if b._round_flags != null and b._round_flags.visible:
		failed.append("the guest's flag screen hides the battle")
	var battle: BattleSim = host.battle_host.battle
	var ours_unit := -1
	var theirs_unit := -1
	for index in battle.units.size():
		if int(battle.units[index]["side"]) == 0 and ours_unit < 0:
			ours_unit = index
		elif int(battle.units[index]["side"]) == 1 and theirs_unit < 0:
			theirs_unit = index
	# Each view gives an order to its own ship; they reach the host's battle.
	left.selected = [ours_unit]
	left._order_selected({"kind": "attack", "target": theirs_unit})
	right.selected = [theirs_unit]
	right._order_selected({"kind": "hold"})
	if not await _wait(func() -> bool: return str(battle.units[ours_unit]["order"].get("kind", "")) == "attack" and str(battle.units[theirs_unit]["order"].get("kind", "")) == "hold"):
		failed.append("the views' orders did not reach the battle: %s, %s" % [battle.units[ours_unit]["order"], battle.units[theirs_unit]["order"]])
	# The views follow the host: the guest's battle shows the host's order.
	if not await _wait(func() -> bool: return str(right.battle.units[ours_unit]["order"].get("kind", "")) == "attack" and right.battle.clock > 0):
		failed.append("the guest's view does not follow the host")
	# The guest's view cannot steer the host's ship: its menu takes only its own.
	right.selected = [ours_unit]
	right._order_selected({"kind": "flee"})
	for _i in 20:
		await process_frame
	if str(battle.units[ours_unit]["order"].get("kind", "")) != "attack":
		failed.append("the guest's view steered the host's ship")
	# One speed for both (BattleHost.pace): the guest's arrow sets it at the host, and the host's view
	# follows.
	var level: int = (right.speed + 3) % right.SPEED_LEVELS
	right._change_speed(level)
	if not await _wait(func() -> bool: return host.battle_host.speed == level and left.speed == level and right.speed == level):
		failed.append("the guest's speed did not reach both: host %d, views %d %d" % [host.battle_host.speed, left.speed, right.speed])
	# A first help up on the guest holds the host's battle until it closes.
	b._first_help.visible = true
	if not await _wait(func() -> bool: return host.battle_host.standing() and bool(b._pace_hold)):
		failed.append("the guest's first help did not hold the battle")
	var held_at := battle.clock
	for _i in 20:
		await process_frame
	if battle.clock != held_at:
		failed.append("the battle ran under the guest's first help")
	b._first_help.visible = false
	if not await _wait(func() -> bool: return not host.battle_host.standing() and battle.clock > held_at):
		failed.append("the battle did not go on after the first help")
	# Both raise the white flag.
	host.battle_host.hurry = 40.0
	left._toggle_truce()
	right._toggle_truce()
	if not await _wait(func() -> bool: return not a._battle_away and a._battle_results.visible, 1500):
		failed.append("the world did not come back to the host (away %s, result %d)" % [a._battle_away, battle.result])
		_end()
		return
	if a._battle_results.battle.result != BattleSim.TRUCE:
		failed.append("the host's results show %d" % a._battle_results.battle.result)
	# The guest's side has its own results screen, spoken for its side, and goes back to waiting.
	if not await _wait(func() -> bool: return b._battle_results.visible and b._results_elsewhere):
		failed.append("the guest has no results screen")
	elif b._battle_results.mine != b._sea_battle.battle.defender or b._battle_results.event != 3:
		failed.append("the guest's results speak for %s, box %d" % [b._battle_results.mine, b._battle_results.event])
	b._on_results_closed()
	if not await _wait(func() -> bool: return not b._sea_battle.visible and not b._battle_results.visible and b._waiting_online and b._round_flags.visible):
		failed.append("the guest did not go back to waiting")
	# The results close and the host's turn goes on, with the fleets as the battle left them.
	a._on_results_closed()
	if a._sea_battle.visible or a.world.live_battle != null or a._battle_away:
		failed.append("the battle is still up on the host")
	if a.world.human_nation != 0 or a.world.owner_fleet("player", "england-war").is_empty() or a.world.owner_fleet(france, "france-war").is_empty():
		failed.append("the host's world after the battle: seat %d" % a.world.human_nation)
	if a._waiting_online or not a._online:
		failed.append("the host is no longer playing its turn")
	await _the_other_way(host, a, b)
	host.leave()
	_end()


# The other way round: the guest holds the world and attacks the host's fleet. The host fights its
# own side from its own view while it runs the battle, and the world goes back to the guest.
func _the_other_way(host: NetLink, a: Node, b: Node) -> void:
	a.world.seat_due = true
	a._hand_over()
	if not await _wait(func() -> bool: return b._game_running and not b._waiting_online and b.world.human_nation == 1):
		failed.append("the turn did not reach the guest")
		return
	if b._round_flags != null and b._round_flags.visible:
		b._round_flags.close()
	var world: World = b.world
	world.reports.clear()
	var england := Balance.NATION_IDS[0]
	var ours: Dictionary = world.owner_fleet("player", "france-war")
	var theirs: Dictionary = world.owner_fleet(england, "england-war")
	if ours.is_empty() or theirs.is_empty():
		failed.append("the fleets are not in the guest's world")
		return
	var entry := {"owner": "player", "fleet": ours, "target": theirs, "target_owner": england}
	world.pending_battles.append(entry)
	world.reports.push_front({"title": "Battle", "body": "We attack!", "battle": entry})
	b._present_report()
	b._on_battle_start()
	if not b._battle_away:
		failed.append("the guest's battle was not sent to the host")
	if not await _wait(func() -> bool: return a._sea_battle.visible and b._sea_battle.visible):
		failed.append("the guest's battle is not shown on both: host %s, guest %s" % [a._sea_battle.visible, b._sea_battle.visible])
		return
	var host_view = a._sea_battle
	var guest_view = b._sea_battle
	if not host_view.mirror or not guest_view.mirror or host_view.human_side != 1 or guest_view.human_side != 0:
		failed.append("the other way: host side %d, guest side %d" % [host_view.human_side, guest_view.human_side])
	var battle: BattleSim = host.battle_host.battle
	var guest_unit := -1
	var host_unit := -1
	for index in battle.units.size():
		if int(battle.units[index]["side"]) == 0 and guest_unit < 0:
			guest_unit = index
		elif int(battle.units[index]["side"]) == 1 and host_unit < 0:
			host_unit = index
	# The host's view gives its order as the guest's does: checked against its own side.
	host_view.selected = [host_unit]
	host_view._order_selected({"kind": "attack", "target": guest_unit})
	guest_view.selected = [guest_unit]
	guest_view._order_selected({"kind": "hold"})
	if not await _wait(func() -> bool: return str(battle.units[host_unit]["order"].get("kind", "")) == "attack" and str(battle.units[guest_unit]["order"].get("kind", "")) == "hold"):
		failed.append("the other way's orders: %s, %s" % [battle.units[host_unit]["order"], battle.units[guest_unit]["order"]])
	# The host, judge and side at once, cannot steer the guest's ship either.
	host_view.selected = [guest_unit]
	host_view._order_selected({"kind": "flee"})
	for _i in 20:
		await process_frame
	if str(battle.units[guest_unit]["order"].get("kind", "")) != "hold":
		failed.append("the host's view steered the guest's ship")
	host.battle_host.hurry = 40.0
	host_view._toggle_truce()
	guest_view._toggle_truce()
	if not await _wait(func() -> bool: return not b._battle_away and b._battle_results.visible, 1500):
		failed.append("the world did not come back to the guest (away %s, result %d)" % [b._battle_away, battle.result])
		return
	if not await _wait(func() -> bool: return a._battle_results.visible and a._results_elsewhere):
		failed.append("the host has no results screen of its side")
	a._on_results_closed()
	if not await _wait(func() -> bool: return not a._sea_battle.visible and a._waiting_online):
		failed.append("the host did not go back to waiting")
	b._on_results_closed()
	if b._battle_away or b._waiting_online or b.world.human_nation != 1 or b.world.owner_fleet("player", "france-war").is_empty():
		failed.append("the guest's turn after its battle: seat %d" % b.world.human_nation)


func _end() -> void:
	print("ONLINE BATTLE VIEW " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

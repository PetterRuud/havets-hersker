extends SceneTree

# notes/multiplayer.md, step 3: the online board on the New game board. "Lag nettspill" hosts and
# shows the address to join; another machine types it, takes a free nation, and the host's tick
# starts the game with that nation as an online seat.

var failed := []


func _branch(name: String) -> Array:
	var holder := Node.new()
	holder.name = name
	root.add_child(holder)
	set_multiplayer(SceneMultiplayer.new(), NodePath("/root/" + name))
	var link := NetLink.new()
	link.name = "Net"
	holder.add_child(link)
	var menu = load("res://src/view/ui/start_menu.gd").new()
	menu.net_link = link
	holder.add_child(menu)
	return [link, menu]


func _wait(check: Callable, frames := 300) -> bool:
	for _i in frames:
		if check.call():
			return true
		await process_frame
	return check.call()


func _type(board, text: String, enter := true) -> void:
	for ch in text:
		var key := InputEventKey.new()
		key.unicode = ch.unicode_at(0)
		key.pressed = true
		board._unhandled_key_input(key)
	if enter:
		var key := InputEventKey.new()
		key.keycode = KEY_ENTER
		key.pressed = true
		board._unhandled_key_input(key)


func _initialize() -> void:
	await process_frame
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var host_side := _branch("HostSide")
	var guest_side := _branch("GuestSide")
	var host: NetLink = host_side[0]
	var guest: NetLink = guest_side[0]
	var host_menu = host_side[1]
	var guest_menu = guest_side[1]
	host_menu.open(charts, false)
	guest_menu.open(charts, false)
	var started: Array = []
	host_menu.online_start.connect(func(settings: Dictionary) -> void: started.append(settings))
	# The host: New game, the online symbol, "Lag nettspill".
	host_menu._press("new")
	host_menu.click(host_menu.BOARD_AT + host_menu.ONLINE_AT.get_center())
	var board = host_menu.online
	board.port = 24733
	if not board.visible or board.mode != "choose":
		failed.append("the online board did not open")
	board.click(board.row_rect(0).get_center())
	if not host.is_host() or board.mode != "host":
		failed.append("did not host")
	if not board.host_address().ends_with(":24733"):
		failed.append("address %s" % board.host_address())
	if board.kind(0) != "host" or board.kind(1) != "free" or board.who(1) != host_menu._nation_name(1):
		failed.append("rows %s / %s" % [board.kind(0), board.kind(1)])
	# The tick with nobody joined does not start.
	board.click(board.TICK.get_center())
	if not started.is_empty():
		failed.append("started alone")
	# The other machine: New game, the online symbol, "Bli med", the address, Enter.
	guest_menu._press("new")
	guest_menu.click(guest_menu.BOARD_AT + guest_menu.ONLINE_AT.get_center())
	var other = guest_menu.online
	other.click(other.row_rect(1).get_center())
	if other.mode != "join" or not other.typing:
		failed.append("Bli med did not ask the address")
	_type(other, "127.0.0.1:24733")
	if not await _wait(func() -> bool: return guest.is_online() and not guest.lobby.is_empty()):
		failed.append("the guest did not join")
	# The host's nation is not free; Sweden is.
	if other._free(0) or not other._free(1):
		failed.append("free nations %s %s" % [other._free(0), other._free(1)])
	other.click(other.row_rect(1).get_center())
	other.click(other.row_rect(2).get_center())
	if not await _wait(func() -> bool: return host.peer_of(1) == guest.my_id()):
		failed.append("the guest did not get Sweden: %s" % str(host.players))
	if host.peer_of(0) != 1:
		failed.append("the host lost England")
	# Unnamed, the guest goes by the nation it took, not the host's name made unique.
	if board.kind(1) != "remote" or board.who(1) != host_menu._nation_name(1):
		failed.append("the unnamed guest is called %s" % board.who(1))
	await _wait(func() -> bool: return guest.peer_of(1) == guest.my_id())
	# A click on its own row types a name; Enter sends it.
	other.click(other.row_rect(2).get_center())
	if not other.naming:
		failed.append("the guest's own row did not take a name")
	_type(other, "Bjørn")
	if not await _wait(func() -> bool: return board.who(1) == "Bjørn"):
		failed.append("the name did not reach the host: %s" % board.who(1))
	# Another's row takes no name.
	other.click(other.row_rect(1).get_center())
	if other.naming:
		failed.append("the guest named the host's row")
	# The host's own board shows the guest's name on Sweden's row, and the row is held.
	if host_menu._online() != [1] or host_menu._online_name(1) != board.who(1):
		failed.append("board rows %s" % str(host_menu._online()))
	# Hosting, the New game board under the online board is the game being joined: its arrows, its
	# map and the names change nothing, here or at the guest. Its online symbol opens the board again.
	var before := var_to_str(host_menu.settings)
	var lobby_before := var_to_str(guest.lobby)
	board.visible = false
	for at: Vector2 in [Vector2(host_menu.LEFT_ARROWS + 6, host_menu.ROW_LEVEL + 4), Vector2(host_menu.LEFT_ARROWS + 6, host_menu.ROW_LEVEL + 20),
			Vector2(host_menu.RIGHT_ARROWS + 6, host_menu.ROW_GOAL + 4), Vector2(host_menu.RIGHT_ARROWS + 6, host_menu.ROW_LEVEL + 4),
			host_menu.MAP_AT.get_center(), Vector2(host_menu.PLAYER_TEXT.x + 10, host_menu.PLAYER_NAME_Y[0] + 5),
			Vector2(host_menu.PLAYER_ARROWS + 6, host_menu.PLAYER_ARROW_Y[2] + 4)]:
		host_menu.click(host_menu.BOARD_AT + at)
	for _i in 10:
		await process_frame
	if var_to_str(host_menu.settings) != before or var_to_str(guest.lobby) != lobby_before or host_menu.naming or not host.is_online():
		failed.append("the board changed while hosting")
	host_menu.click(host_menu.BOARD_AT + host_menu.ONLINE_AT.get_center())
	if not board.visible or not host.is_online():
		failed.append("the online symbol did not open the board again")
	# The tick starts with Sweden as an online seat.
	board.click(board.TICK.get_center())
	if started.size() != 1 or (started[0]["online"] as Array) != [1] or board.visible:
		failed.append("the tick did not start: %s" % str(board.note))
	# The guest's cross leaves; Sweden is free again.
	other.click(other.CROSS.get_center())
	if not await _wait(func() -> bool: return host.peer_of(1) == 0):
		failed.append("Sweden was not freed")
	if other.mode != "choose":
		failed.append("the guest's board did not go back")
	host.leave()
	# A wrong address is reported, not hung on.
	print("ONLINE LOBBY " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

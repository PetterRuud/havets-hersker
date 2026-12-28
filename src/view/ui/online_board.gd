extends Control

## The remake's own online board (notes/multiplayer.md, step 3), opened from the New game board.
## On the Soundoptionen's panel (DPANEL chunk 2 at (196, 108)): the title, five planks from y 164,
## 36 apart, and the tick and the cross at the foot.
## - Choose: "Lag nettspill" hosts at once, "Bli med i nettspill" asks the host's address. The
##   third plank takes the game's password (notes/multiplayer.md): the host's is asked of everyone
##   who joins, and of a player taking their seat back in a game under way.
## - Host: the top plank gives the address the others on this network type, and the note under the
##   planks the address from outside it when the router opened the port (UPnP, NetLink.open_port);
##   the four planks below are the four nations and who plays them. The tick starts once someone
##   has joined and taken a nation; the cross stops hosting.
## - Join: the top plank takes the address (Enter or the tick connects), the one below the
##   password. Joined, the four planks are the nations: a click takes a free one. The cross leaves.
## - By code (notes/multiplayer.md, "A relay"): the fourth plank hosts with a join code from the code
##   server instead of an address (the top plank then shows the code), the fifth joins with one (the
##   top plank takes the code). For players whose router will not let the others in.
## - Resume: a saved online game waits to be hosted again (Game._on_menu_load, issue #38): the top
##   plank hosts it by address, the one below by a new code; the game goes on once it is hosted
##   (`resume_chosen`, then for a code `resume_hosted` when the code comes). The cross leaves it
##   loaded and not running, as an online game is not played on one machine.

signal closed
## The host's tick: start the game with the players as they sit.
signal start_requested
## Resume: the saved game is to be hosted by address (false) or by a code (true).
signal resume_chosen(by_code: bool)
## Resume by code: the code server opened the room.
signal resume_hosted

const SIZE := Vector2(640, 480)
const PANEL_AT := Vector2(196, 108)
const TITLE := Rect2(239, 129, 200, 24)
const ROW_Y := 164.0
const ROW_STEP := 36.0
## The planks on the panel run x 232..446 (centre 339); the flag sits in the short end past the divider at 414.
const ROW := Rect2(240, 0, 210, 24)
const TICK := Rect2(389, 346, 24, 24)
const CROSS := Rect2(417, 346, 24, 24)
## The note: two lines on the parchment left of the tick's plank.
const NOTE := Rect2(222, 336, 158, 40)
const ADDRESS_MAX := 64
const PASSWORD_MAX := 24
## A code is six letters; typed with dashes or spaces it is a few more.
const CODE_MAX := 12
const MINE := Color(1.0, 0.95, 0.6)
const DULL := Color(0.72, 0.66, 0.56)

var menu: Control
## The port to host on and to join at when the address names none.
var port := NetLink.DEFAULT_PORT
var mode := "choose"
var address := ""
## The join code typed in "join_code".
var room_code := ""
## Hosting by code: the code server has not answered yet (`on_hosted`).
var _awaiting_code := false
var typing := false
## The game's password, typed on its plank (shown as stars), for hosting and for joining.
var password := ""
var typing_password := false
## Typing this machine's player name on its own nation's row.
var naming := false
var name_text := ""
var note := ""
var _hover := Vector2(-1, -1)


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false
	add_to_group(Gamepad.TYPED)


## The plank being typed on, for a controller's letters (Gamepad.typed_rect).
func typed_rect() -> Rect2:
	if typing_password:
		return row_rect(2 if mode == "choose" else 1)
	if naming:
		return Rect2(ROW.position.x, ROW_Y, ROW.size.x, ROW_STEP * 5.0)
	return row_rect(0) if typing else Rect2()


func _net() -> NetLink:
	return menu._net() if menu != null else null


func open() -> void:
	var net := _net()
	note = ""
	typing = false
	typing_password = false
	if net != null and net.is_host():
		mode = "host"
	elif net != null and net.is_online():
		mode = "join"
	elif net != null and net.code_pending():
		mode = "host" if _awaiting_code else "join_code"
	else:
		mode = "choose"
	visible = true
	if is_inside_tree():
		grab_focus()
	queue_redraw()


## A saved online game is to be hosted again: the board asks how.
func open_resume() -> void:
	mode = "resume"
	note = "Host the saved game again."
	_awaiting_code = false
	typing = false
	typing_password = false
	visible = true
	if is_inside_tree():
		grab_focus()
	queue_redraw()


## Resume by code: the code is asked of the server (NetLink.host_code), and the board waits for it.
func await_code() -> void:
	_awaiting_code = true
	note = "Getting a code..."
	queue_redraw()


func close() -> void:
	visible = false
	typing = false
	typing_password = false
	closed.emit()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover = event.position
		queue_redraw()
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		click(event.position)
		accept_event()


func _unhandled_key_input(event: InputEvent) -> void:
	if not visible or not event.is_pressed():
		return
	var key := event as InputEventKey
	if typing_password:
		if key.keycode == KEY_BACKSPACE:
			password = password.left(password.length() - 1)
		elif key.keycode == KEY_ENTER or key.keycode == KEY_KP_ENTER:
			typing_password = false
			if mode == "join":
				_join()
			elif mode == "join_code":
				_join_code()
		elif key.keycode == KEY_ESCAPE:
			typing_password = false
		elif key.unicode > 32 and password.length() < PASSWORD_MAX:
			password += char(key.unicode)
	elif naming:
		if key.keycode == KEY_BACKSPACE:
			name_text = name_text.left(name_text.length() - 1)
		elif key.keycode == KEY_ENTER or key.keycode == KEY_KP_ENTER:
			_set_name()
		elif key.keycode == KEY_ESCAPE:
			naming = false
		elif key.unicode >= 32 and name_text.length() < NetLink.NAME_MAX:
			name_text += char(key.unicode)
	elif typing and mode == "join_code":
		if key.keycode == KEY_BACKSPACE:
			room_code = room_code.left(room_code.length() - 1)
		elif key.keycode == KEY_ENTER or key.keycode == KEY_KP_ENTER:
			_join_code()
		elif key.keycode == KEY_ESCAPE:
			_back()
		elif key.unicode >= 32 and room_code.length() < CODE_MAX:
			room_code += char(key.unicode).to_upper()
	elif typing:
		if key.keycode == KEY_BACKSPACE:
			address = address.left(address.length() - 1)
		elif key.keycode == KEY_ENTER or key.keycode == KEY_KP_ENTER:
			_join()
		elif key.keycode == KEY_ESCAPE:
			_back()
		elif key.unicode > 32 and address.length() < ADDRESS_MAX:
			address += char(key.unicode)
	elif key.keycode == KEY_ESCAPE:
		_back()
	queue_redraw()
	get_viewport().set_input_as_handled()


func row_rect(row: int) -> Rect2:
	return Rect2(Vector2(ROW.position.x, ROW_Y + ROW_STEP * row - 4.0), ROW.size)


func click(at: Vector2) -> void:
	var net := _net()
	if naming:
		# A click elsewhere keeps what was typed.
		_set_name()
	# Name_aendern on the online board: a click on one's own nation types a name.
	if net != null and net.is_online() and mode in ["host", "join"]:
		for nation in 4:
			if row_rect(nation + 1).has_point(at) and net.peer_of(nation) == net.my_id():
				naming = true
				name_text = str(net.players.get(net.my_id(), {}).get("name", ""))
				queue_redraw()
				return
	var was_typing_password := typing_password
	typing_password = false
	if CROSS.has_point(at):
		_back()
	elif TICK.has_point(at):
		if mode == "host":
			start_requested.emit()
		elif mode == "join" and (typing or was_typing_password):
			_join()
		elif mode == "join_code" and (typing or was_typing_password):
			_join_code()
	elif mode == "resume":
		if not _awaiting_code and row_rect(0).has_point(at):
			resume_chosen.emit(false)
		elif not _awaiting_code and row_rect(1).has_point(at):
			resume_chosen.emit(true)
	elif mode == "choose":
		if row_rect(0).has_point(at):
			_host()
		elif row_rect(1).has_point(at):
			mode = "join"
			typing = true
			note = ""
		elif row_rect(2).has_point(at):
			typing_password = true
		elif row_rect(3).has_point(at):
			_host_code()
		elif row_rect(4).has_point(at):
			mode = "join_code"
			typing = true
			note = ""
	elif mode == "join" and net != null and net.is_online():
		for nation in 4:
			if row_rect(nation + 1).has_point(at) and _free(nation):
				net.take_nation(nation)
	elif mode in ["join", "join_code"] and not (net != null and net.code_pending()):
		if row_rect(0).has_point(at):
			typing = true
		elif row_rect(1).has_point(at):
			typing = false
			typing_password = true
	queue_redraw()


## The cross: a host stops, a client leaves, otherwise back a step or shut.
func _back() -> void:
	var net := _net()
	if mode == "resume" and _awaiting_code:
		# The code not yet come: the saved game waits to be hosted again.
		_awaiting_code = false
		if net != null:
			net.leave()
		note = "Host the saved game again."
		queue_redraw()
		return
	_awaiting_code = false
	if net != null and (net.is_online() or net.code_pending()):
		net.leave()
		mode = "choose"
		note = ""
	elif mode in ["join", "join_code"]:
		mode = "choose"
		typing = false
		typing_password = false
		note = ""
	else:
		close()


## The name this player goes by online: the one on the New game board, else the one last played
## under (OnlinePlayer), which is kept for the next game.
func my_name() -> String:
	var net := _net()
	var typed := NetLink.clean_name(str(menu.settings.get("name", "")))
	if net == null:
		return typed
	if typed != "":
		net.me.remember(typed)
	return net.me.player_name


func _host() -> void:
	var net := _net()
	if net == null:
		return
	if net.host(my_name(), port, password) != OK:
		note = GameText.ui("Could not host on port %d.") % port
		return
	menu.settings["name"] = my_name()
	net.take_nation(menu._human())
	net.send_lobby(menu.settings)
	mode = "host"
	note = "Share the address above."


## Hosts with a join code (NetLink.host_code): the board shows the host's nations at once, and the
## code on the top plank when the server gives it (`on_hosted`).
func _host_code() -> void:
	var net := _net()
	if net == null:
		return
	var err := net.host_code(my_name(), password)
	if err == ERR_UNCONFIGURED:
		note = "Play by code is not set up yet."
		return
	_awaiting_code = true
	mode = "host"
	note = "Getting a code..."


## The code server opened the room: the host takes its nation and shows its settings, as `_host` does.
func on_hosted() -> void:
	var net := _net()
	if not _awaiting_code or net == null or not net.is_host():
		return
	_awaiting_code = false
	if mode == "resume":
		visible = false
		resume_hosted.emit()
		return
	menu.settings["name"] = my_name()
	net.take_nation(menu._human())
	net.send_lobby(menu.settings)
	note = "Share the code above."
	queue_redraw()


## Joins the host whose code was typed (NetLink.join_code).
func _join_code() -> void:
	var net := _net()
	var text := room_code.strip_edges()
	if net == null or text == "":
		return
	typing = false
	typing_password = false
	var err := net.join_code(my_name(), text, password)
	if err == ERR_UNCONFIGURED:
		note = "Play by code is not set up yet."
		typing = true
		return
	note = "Joining by code..."


## Hosting or joining failed (NetLink.join_failed): the reason, and the board where it was.
func failed(reason: String) -> void:
	note = reason
	if mode == "resume":
		_awaiting_code = false
	elif mode == "host" and _awaiting_code:
		_awaiting_code = false
		mode = "choose"
	else:
		typing = true
	queue_redraw()


## The host took our hello: the board shows the nations.
func on_joined() -> void:
	note = ""
	if mode == "join_code":
		mode = "join"
	queue_redraw()


## The name typed on one's own row goes to the table; the host's is also its captain's name on the
## New game board (settings "name").
func _set_name() -> void:
	naming = false
	var net := _net()
	if net == null:
		return
	net.rename(name_text)
	net.me.remember(name_text)
	menu.keep_own_name(NetLink.clean_name(name_text))
	if net.is_host():
		net.send_lobby(menu.settings)


## Joins the host at the address typed: "host" or "host:port".
func _join() -> void:
	var net := _net()
	var text := address.strip_edges()
	if net == null or text == "":
		return
	var to := port
	if text.count(":") == 1:
		to = int(text.get_slice(":", 1))
		text = text.get_slice(":", 0)
	typing = false
	typing_password = false
	if net.join(my_name(), text, to, password) != OK:
		note = "Could not reach the host."
		typing = true
		return
	note = GameText.ui("Joining %s...") % text


## The password's plank: its stars while it is typed or set, else that there is none.
func password_line() -> String:
	if password == "" and not typing_password:
		return GameText.ui("Password: none")
	return GameText.ui("Password: %s") % ("*".repeat(password.length()) + ("_" if typing_password else ""))


## The address the others type: this machine's on the local network, with the port.
func host_address() -> String:
	var net := _net()
	if net != null and net.code != "":
		return GameText.ui("Code: %s") % NetLink.pretty_code(net.code)
	if net != null and net.code_pending():
		return GameText.ui("Getting a code...")
	if net != null and net.code_lost:
		return GameText.ui("The code has run out.")
	var where: Array = NetLink.local_addresses()
	var at: String = str(where[0]) if not where.is_empty() else "127.0.0.1"
	return "%s:%d" % [at, port]


## The address from outside this network, when the router opened the port (NetLink.open_port), else
## "". Players at home use the top plank's: a router seldom lets its own network in by the outside one.
## The port only when it is not the default, which a join takes when none is named: the longest
## address then still fits the note's line.
func outside_line() -> String:
	var net := _net()
	if net == null or not net.is_host() or net.outside_address == "":
		return ""
	var at := net.outside_address if port == NetLink.DEFAULT_PORT else "%s:%d" % [net.outside_address, port]
	return GameText.ui("From outside: %s") % at


## Who plays a nation in the lobby: "remote" a joined player, "host" the host's own human,
## "free" a nation the computer plays unless someone takes it.
func kind(nation: int) -> String:
	var net := _net()
	var peer := net.peer_of(nation) if net != null else 0
	if peer > 1:
		return "remote"
	var lobby: Dictionary = net.lobby if net != null and not net.lobby.is_empty() else menu.settings
	if peer == 1 or nation in (lobby.get("seats", [lobby.get("human", 0)]) as Array):
		return "host"
	return "free"


## The row's name, as the New game board writes it: the player's name, else the country's.
func who(nation: int) -> String:
	var net := _net()
	var peer := net.peer_of(nation) if net != null else 0
	if naming and peer == net.my_id():
		return name_text + "_"
	if peer > 0 and net.players.has(peer) and str(net.players[peer]["name"]) != "":
		return str(net.players[peer]["name"])
	return menu._nation_name(nation)


## A nation a client may take: not the host's own and not taken by another.
func _free(nation: int) -> bool:
	var net := _net()
	if net == null:
		return false
	var lobby: Dictionary = net.lobby
	if nation in (lobby.get("seats", [lobby.get("human", 0)]) as Array):
		return false
	var peer := net.peer_of(nation)
	return peer == 0


## Players who have joined and taken a nation.
func seated_guests() -> int:
	var net := _net()
	var count := 0
	if net != null:
		for peer in net.players.keys():
			if int(peer) > 1 and int(net.players[peer]["nation"]) >= 0:
				count += 1
	return count


func _flags() -> Texture2D:
	var charts: Array = menu.charts
	var chart: Dictionary = {} if charts.is_empty() else charts[clampi(int(menu.settings.get("map", 0)), 0, charts.size() - 1)]
	return Style.art("res://assets/ui/flags%s.png" % str(chart.get("flag_set", "")))


func _draw() -> void:
	var face := GFont.numbered(0)
	var bright := GFont.numbered(1)
	var title := GFont.numbered(2)
	draw_texture(Style.art("res://assets/menu/sound.png"), PANEL_AT)
	draw_string(title.font, TITLE.position + Vector2(0, 17), GameText.ui("Online game"), HORIZONTAL_ALIGNMENT_CENTER, TITLE.size.x, title.px)
	var net := _net()
	var rows: Array = []
	match mode:
		"choose":
			rows = [[GameText.ui("Host an online game"), Color.WHITE], [GameText.ui("Join an online game"), Color.WHITE], [password_line(), MINE],
				[GameText.ui("Host with a code"), Color.WHITE], [GameText.ui("Join with a code"), Color.WHITE]]
		"host":
			rows = [[host_address(), MINE]]
			for nation in 4:
				rows.append([who(nation), Color.WHITE, nation])
		"join":
			if net != null and net.is_online():
				rows = [[GameText.ui("Connected. Take a free nation."), MINE]]
				for nation in 4:
					var mine: bool = net.peer_of(nation) == net.my_id()
					rows.append([who(nation), MINE if mine else (Color.WHITE if _free(nation) else DULL), nation])
			else:
				rows = [[address + ("_" if typing else ""), MINE], [password_line(), MINE]]
		"join_code":
			rows = [[room_code + ("_" if typing else ""), MINE], [password_line(), MINE]]
		"resume":
			var shade := DULL if _awaiting_code else Color.WHITE
			rows = [[GameText.ui("Host an online game"), shade], [GameText.ui("Host with a code"), shade]]
	for row in rows.size():
		var rect := row_rect(row)
		var shade: Color = rows[row][1]
		var used: GFont.Face = bright if rect.has_point(_hover) and mode != "host" else face
		var text_rect := rect
		if rows[row].size() > 2:
			# A nation's row as on the New game board: the player type's icon (GCOMMS 0x13 a human,
			# tinted for one at another machine, 0x12 the computer), the name, the country's flag.
			var nation: int = rows[row][2]
			var how := kind(nation)
			var icon := Style.gcomms_icon(0x12 if how == "free" else 0x13, false)
			draw_texture_rect_region(icon.atlas, Rect2(rect.position + Vector2(4, 0), Vector2(24, 24)), icon.region, menu.ONLINE_TINT if how == "remote" else Color.WHITE)
			draw_texture_rect_region(_flags(), Rect2(rect.position + Vector2(rect.size.x - 32, 3), Vector2(27, 18)), Rect2(nation * 48, 0, 48, 32))
			text_rect = Rect2(rect.position + Vector2(30, 0), rect.size - Vector2(64, 0))
		draw_string(used.font, text_rect.position + Vector2(0, 18), str(rows[row][0]), HORIZONTAL_ALIGNMENT_CENTER, text_rect.size.x, used.px, shade)
	var line := note
	if typing_password and note == "":
		line = "Type the game's password."
	elif mode == "join" and net == null or (mode == "join" and not net.is_online() and typing and note == ""):
		line = "Type the host's address."
	elif mode == "join_code" and typing and note == "":
		line = "Type the host's code."
	elif mode == "host" and net != null and net.code_pending():
		line = note
	elif mode == "host" and net != null and net.code != "" and seated_guests() == 0:
		line = "Share the code above."
	elif mode == "host" and seated_guests() == 0:
		line = "Waiting for players."
	elif mode == "join" and net != null and net.is_online():
		line = "Waiting for the host."
	var lines: Array = []
	if mode == "host" and outside_line() != "":
		lines.append(outside_line())
	if line != "":
		lines.append(GameText.ui(line))
	if not lines.is_empty():
		# The bitmap faces draw only at their own size.
		draw_multiline_string(face.font, NOTE.position + Vector2(0, 14), "\n".join(lines), HORIZONTAL_ALIGNMENT_LEFT, NOTE.size.x, face.px, 2, Color.WHITE)
	var can_tick: bool = (mode == "host" and seated_guests() > 0) or (mode in ["join", "join_code"] and (typing or typing_password))
	if can_tick:
		draw_texture_rect(Style.gcomms_icon(6, TICK.has_point(_hover)), TICK, false)
	draw_texture_rect(Style.gcomms_icon(7, CROSS.has_point(_hover)), CROSS, false)

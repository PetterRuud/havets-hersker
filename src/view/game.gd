extends Node

enum Screen { CHART, HARBOR, PLOTS }
# How near the port's water a fleet must lie to attack it (the remake's own, in chart pixels).

const ROUND_SECONDS := 31.4
const FASTEST_ROUND := 1.3
## How long a frame may spend on the computers' rounds, in microseconds: under half a frame at 60.
const ROUND_SLICE_USEC := 6000
## The remake's own: a click or key on the flags hurries the rounds, this much of each frame.
const HURRY_SLICE_USEC := 30000
const RoundFlagsScript := preload("res://src/view/map/round_flags.gd")
const PlotsView := preload("res://src/view/port/plots.gd")

var world := World.new():
	set(value):
		world = value
		# The session applies to the world shown (a test or a load may put in another).
		if session != null:
			session.world = value
## Every command the view gives goes through here (src/net/session.gd): applied at once on one
## machine, sent to the host in an online game.
var session := Session.new(world)
## The remake's optional line of what a click did (F2).
var status: StatusLine
## The month's autosave; off under a script, so the tests leave the player's saves alone.
var autosaves := not OS.get_cmdline_args().has("-s")
var screen := Screen.CHART
var selected_fleet_id := "fleet-1"
var current_port_id := "home"
var _charts: Array = []
var _step_bank := 0.0
## The seat to go back to when a parked human has the chair for a battle.
var _lent_seat := -1
## The human's win: its text and speech wait for EXTRO2.
var _win_caption: Dictionary = {}
const WIN_CUE_FRAME := 722
var _yard_open := false
var _office_open := false

@onready var chart: Control = $Chart
@onready var harbor: Node = $Harbor
@onready var plots: Node = $Plots
var _transfer_open := false
@onready var bar: Control = $Ui/Bar
@onready var ui: CanvasLayer = $Ui

var _market: PanelContainer
var _port_card: Control
var _treaty_board: Control
var _dimmer: ColorRect
var _warning: WarningBox
var _missions: TextureRect
var _report: PanelContainer
# FUN_000bc730: a treaty offer to the player is asked in the yes/no box.
var _treaty_question: QuestionBox
var _battle_intro: Control
var _sea_battle: Control
var _second_battle: Control
## The month's computer flags still to pass.
var _flags_left: Array = []
var _battle_results: Control
var _start_menu: Control
var _game_running := false
## An online game runs on this machine (notes/multiplayer.md): the world passes between the
## players' machines, and this one holds it only for its own players' turns.
var _online := false
## Another machine holds the world: the clock stands and the flag screen shows whose turn it is.
var _waiting_online := false
## This machine holds the world and its battle is fought at the host (notes/multiplayer.md, step 5):
## the clock stands until the world comes back with the outcome.
var _battle_away := false
## The other battles waiting this round while one is fought at the host: the world that comes back
## keeps no battle (SaveGame.state_of), so they are put back from their ids.
var _held_battles: Array = []
## The end of an online game has been sent to the others, or came from them.
var _end_told := false
## The holder lent the world to the machine of a player who won a prize in a battle fought at the
## host, for its transfer (1.3 0xaeaa0, as the hot seat lends the chair): the clock stands until it
## comes back (_on_prize_back).
var _prize_away := false
## The fleet whose card opens when the treasure's transfer closes (1.3 0xd5d70 after 0x78410).
var _card_after_transfer := ""
## This waiting machine has the world lent for its player's prize transfer; `_prize_seat` is the
## holder's seat to sit back in before it goes back.
var _prize_here := false
var _prize_seat := -1
## The world lent for the prize while this machine's results screen was still up: the transfer
## opens as it closes, as the hot seat's comes after its results (handbook 2, 5.3).
var _prize_waiting: Array = []
## This machine's side of a battle fought at the host is over and its results screen is up; it
## closes back to the flag screen (_on_results_closed).
var _results_elsewhere := false
## This machine holds the host's battle while its first help is up (NetLink.battle_pace).
var _pace_hold := false
## The world's human seats as last told to the host (NetLink.report_seats): a human knocked out
## while this machine holds the world leaves them, and the host frees the seat.
var _seats_told: Array = []
var _mission_told := false
## The bar holds the gold from before a mission letter's pay (_show_mission_result).
var _mission_gold := false
## The statement is owed at the human's round start (0xa98d4). It waits for a promotion posted at
## the round end before it (FUN_000a9e00 shows its box there), and the Chronik and the other news
## wait for it: one board at a time, in the original's order.
var _finance_due := false
var _battle_entry: Dictionary = {}
var _report_title: Label
var _report_body: Label
var _report_dim: ColorRect
var _news_box: NewsBox
## The harbor up was opened from a town box's button (1.3 0x729ed): the rest waits for the chart.
var _news_after_harbor := false
## The report the small news board shows while it is up (_present_report, _drop_note).
var _note_report: Dictionary = {}
var _ship_sheet: ShipSheet
var _warning_report := false
var _clip_box: QuestionBox
var _sink_box: QuestionBox
var _sinking: RefCounted
var _leaving_clipboard := false
var _sale: Array = ["", 0]
var voices: Voices
var jukebox: Jukebox
var _chronicle: Control
## The month the Chronik last looked at, and the rank last heard.
var _chronicle_month := -1
## The nations whose human has had that month's Chronik at this machine. 1.3 shows it at each
## human's round start (0xdf310), so in the hot seat each has their own. Empty: the month was
## marked whole (a loaded game, or a test), and nobody sees it again.
var _chronicle_humans: Array = []
var _history_voice := 0
var _info_music := false
var _ending := false
var _turn_ended := false
var _fleet_card: Control
var _fleet_hover: Control
var _round_flags: Control
var _hold: Control
var _help: HelpBoard
## The song the help took the place of, or -1.
var _help_song := -1
var _options: Control
var _finance: Control
var _options_paused := false
var _route_before := {}


## Before the children's _ready, which load the bar's and the chart's pictures: the pictures every
## screen shares decode side by side while the rest is built.
func _enter_tree() -> void:
	if _measure_startup:
		print("STARTUP scene entered at %d ms" % Time.get_ticks_msec())
	# The player's "Grafikk" first, so the pictures decoded are the ones that look draws.
	GraphicsOptions.load_file()
	_shared_look = int(GraphicsOptions.scenes)
	Style.prefetch_folders(PREFETCH_FOLDERS)


## The look the shared folders were queued for; _on_menu_start queues them again after a switch.
var _shared_look := -1


func _ready() -> void:
	# The Innstillinger board's rows (the language, the route's right click, the battle's route and
	# speed) before any text is asked or the chart names its goods and nations.
	RemakeOptions.load_file()
	GameText.start()
	_language_shown = GameText.language
	GraphicsOptions.load_file()
	HarborScene.warm()
	# The computers' rounds run a slice a frame behind their flags, not all in the frame the
	# human's round ends (see _play_rounds_slice).
	world.spread_rounds = true
	get_viewport().canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	get_viewport().oversampling = false
	get_viewport().oversampling_override = 1.0
	jukebox = Jukebox.new()
	add_child(jukebox)
	# The window's close goes through quit_game, so the song stops before the game goes.
	get_tree().auto_accept_quit = false
	voices = Voices.new()
	add_child(voices)
	WindowPlace.restore(get_window())
	world.load_campaign()
	world.battle_screens = true
	_load_charts()
	if not _charts.is_empty():
		world.apply_chart(_charts[0])
		if not world.ports.is_empty():
			current_port_id = str(world.ports[0]["id"])
		selected_fleet_id = str(world.fleets[0]["id"]) if not world.fleets.is_empty() else ""
	if Engine.is_embedded_in_editor():
		_draw_pointer()
	_make_cursor(Style.CURSOR_ARROW)
	_first_help = FirstHelp.new()
	_first_help.active = DisplayServer.get_name() != "headless" and not OS.get_cmdline_args().has("-s")
	ui.add_child(_first_help)
	get_tree().process_frame.connect(_while_stopped)
	_hint = Label.new()
	_hint.visible = false
	_hint.z_index = 100
	_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(_hint, 5)
	ui.add_child(_hint)
	StatusLine.load_choice()
	status = StatusLine.new()
	ui.add_child(status)
	_build_overlay()
	chart.port_clicked.connect(_queue_port_info)
	chart.port_double_clicked.connect(_on_port_double_clicked)
	chart.fleet_clicked.connect(_on_fleet_clicked)
	chart.sea_clicked.connect(_on_sea_clicked)
	chart.object_clicked.connect(func() -> void: voices.play("click"))
	chart.waypoint_clicked.connect(_on_waypoint_clicked)
	chart.route_hover.connect(_on_route_hover)
	harbor.building_clicked.connect(_on_building)
	harbor.building_touched.connect(func(kind: String) -> void:
		_tip({"market": "TouchKontor", "town": "TouchMakler", "shipyard": "TouchWerft", "fort": "Touchcastle"}.get(kind, "")))
	plots.building_touched.connect(func() -> void: _tip("Touchbuilding"))
	plots.good_chosen.connect(func(good_id: String) -> void:
		if good_id != "":
			_tip("Geb\u00f5udeBauen1"))
	harbor.ship_clicked.connect(_on_harbor_ship)
	harbor.fleet_chosen.connect(_on_harbor_fleet)
	harbor.stepped.connect(voices.harbor_shot.bind("state"))
	harbor.outfit_fleet.connect(_on_harbor_outfit)
	harbor.fit_fleet.connect(_on_harbor_fit)
	# 1.3 0xcd8a0: the fleet board's order arrows play the state sound (0xcd8cf); the fleet card's
	# own task arrows click instead (0xf52d9), in its task_stepped.
	harbor.fleet_task.connect(func(fleet_id: String, delta: int) -> void:
		if _on_harbor_task(fleet_id, delta):
			voices.play("state"))
	harbor.fit_ship.connect(_on_harbor_fit_ship)
	harbor.outfit_ship.connect(_on_harbor_outfit_ship)
	harbor.sell_ship.connect(_on_harbor_sell_ship)
	harbor.fort_action.connect(_on_fort_action)
	harbor.demolish_fort.connect(_on_demolish_fort)
	harbor.leave.connect(_on_back)
	harbor.spread_fleet.connect(_on_spread_fleet)
	harbor.board_renamed.connect(_on_harbor_renamed)
	harbor.transfer_fleet.connect(_show_transfer)
	plots.refused.connect(_refuse)
	plots.plot_clicked.connect(_on_plot)
	plots.leave.connect(_on_back)
	bar.wheel_pressed.connect(_on_wheel)
	# The bar's clock arrows click (FUN_0012efb0 at 0x98743, 0x98768).
	bar.speed_up_pressed.connect(func() -> void:
		voices.play("change")
		_on_speed_up())
	bar.speed_down_pressed.connect(func() -> void:
		voices.play("change")
		_on_speed_down())
	chart.list_clicked.connect(voices.play.bind("change"))
	bar.maps_pressed.connect(_on_maps_button)
	bar.mission_pressed.connect(_on_missions)
	bar.treaties_pressed.connect(_on_treaties)
	bar.options_pressed.connect(_on_options)
	bar.back_pressed.connect(_on_back)
	bar.captain_changed.connect(_on_captain)
	bar.captain_editing.connect(func() -> void:
		_close_boards()
		world.paused = true)
	_market.trade_requested.connect(_on_trade)
	_market.ship_requested.connect(_on_buy_ship)
	_market.order_requested.connect(_on_order_hull)
	_market.fleet_renamed.connect(_on_fleet_renamed)
	_market.ship_renamed.connect(_on_ship_renamed)
	_market.outfit_requested.connect(_on_outfit)
	_market.ship_info.connect(_on_ship_info)
	_market.closed.connect(_close_modal.bind(true))
	_market.transfer_requested.connect(_on_transfer)
	_market.wealth_read.connect(func(all_four: bool) -> void: _apply(Commands.KeepWealth.new(all_four)))
	_market.stepped.connect(voices.harbor_shot.bind("state"))
	_market.fleet_switched.connect(func(fleet_id: String) -> void:
		selected_fleet_id = fleet_id
		_market.show_market(world, current_port_id, fleet_id))
	_port_card.visibility_changed.connect(_boards_changed)
	_port_card.attack_requested.connect(_show_port_battle)
	_port_card.fee_step.connect(_on_fee_step)
	_port_card.company = _company_size
	_port_card.object_switched.connect(func(step: int) -> void: _on_object_switch("port", _port_card.port_id, step))
	_port_card.harbor_set.connect(_on_harbor_set)
	_port_card.enter_requested.connect(_on_port_double_clicked)
	_port_card.fort_requested.connect(func(port_id: String) -> void:
		if world.may_open_harbor(port_id):
			_enter_from_board(port_id, "", true))
	_show_chart()
	_show_start_menu()
	_introduce()
	Style.prefetch_folders(PREFETCH_LATER)


## Decoded on worker threads at start (Style.prefetch): the shared interface, the boards, the menu
## and the book.
const PREFETCH_FOLDERS := ["ui", "dialogs", "map", "treaty", "menu"]
## Queued once the start menu stands, behind what the start needs.
const PREFETCH_LATER := ["info", "kontor", "transfer", "chronicle"]


## Once a game is running, its chart and the harbor and town pictures the player meets first: the
## harbor's sprites and every own port's harbor and town.
func _prefetch_game() -> void:
	var paths: Array = []
	if world.chart_image != "":
		paths.append(world.chart_image)
	paths.append_array(["res://assets/ui/goods.png", "res://assets/ui/goods_x.png"])
	for port in world.ports:
		if str(port.get("owner", "")) == "player":
			paths.append_array(harbor.picture_paths(world, port))
			paths.append_array(plots.picture_paths(int(port.get("town", -1))))
	Style.prefetch(paths)
	Style.prefetch_folders(["ships/harbor"])
	var sprites := Style.hd_names("harbor").filter(func(name: String) -> bool: return not name.begins_with("hback"))
	Style.prefetch(sprites.map(func(name: String) -> String: return "res://assets/harbor/%s.png" % name))


## `-- --startup-ms` prints the time from the engine's start to the start menu's first drawn frame,
## then quits: for comparing the editor's run with an exported build (notes/order.md, item 4).
var _measure_startup := OS.get_cmdline_user_args().has("--startup-ms")


func _process(delta: float) -> void:
	Style.settle()
	_tell_chair()
	if _measure_startup and _start_menu != null and _start_menu.visible:
		_measure_startup = false
		await RenderingServer.frame_post_draw
		print("STARTUP menu drawn at %d ms" % Time.get_ticks_msec())
		get_tree().quit()
	# First, because a board or a battle ends this pass early and the cursor still changes.
	_make_cursor(_cursor_frame())
	_place_pointer()
	_fade_flash(delta)
	_sweep_tick(delta)
	# FUN_00022c80 waits for its click, so a tip holds the battle.
	_sea_battle.set_process(not _first_help.visible)
	_second_battle.set_process(not _first_help.visible)
	# Online, the battle is the host's: this machine's tip holds it there (BattleHost.holds).
	_hold_host_battle(_online and _sea_battle.visible and _sea_battle.mirror and _first_help.visible)
	# These end the pass early, so they still hush the weather (_weather_screen).
	if _start_menu != null and _start_menu.visible:
		_refresh()
		_ambience()
		return
	# The wrecks have gone down, or the wait was ended: the transfer closes now.
	if _wrecks_sinking and not _market.sinking():
		_close_modal(true)
	if _waiting_online or _battle_away or _prize_away:
		_ambience()
		return
	# The game is over here, on the machine holding the world: every other machine is told.
	if _online and world.game_over and not _end_told:
		_tell_end()
	if _online and world.seats != _seats_told:
		_tell_seats()
	if _online and not _net().plays_here(world.human_nation):
		_pass_on_seat()
		return
	if _chronicle != null and _chronicle.visible:
		_refresh()
		_ambience()
		return
	if world.spread_rounds and world.rounds_open and not _battle_queued() and not (_report.visible or _news_holds() or _treaty_question.visible or _battle_intro.visible or _sea_battle.visible or _battle_results.visible or world.prize_fleet_id != "" or _statement_up()):
		_play_rounds_slice()
		_refresh()
		_ambience()
		return
	if _report.visible or _news_holds() or _treaty_question.visible or _battle_intro.visible or _sea_battle.visible or _battle_results.visible or world.prize_fleet_id != "" or (_round_flags != null and _round_flags.visible) or _statement_up():
		_refresh()
		_ambience()
		return
	# A harbor opened from a town box holds the news, the rounds and the statement behind it until
	# the chart is back (_on_news_closed).
	if _news_after_harbor:
		if screen == Screen.CHART:
			_news_after_harbor = false
		else:
			_fit_overlays()
			_refresh()
			_ambience()
			_update_hint(delta)
			return
	_give_seat_back()
	# The battle is over and read, so the computer's round goes on.
	if world.rounds_open and not _battle_queued():
		world.stop_for_battles = true
		world.run_rounds()
		if not world.rounds_open and _flags_left.is_empty() and not world.seat_due:
			_finance_due = true
		_refresh()
		return
	if not _flags_left.is_empty() and not _reports_owed():
		_next_flags()
		_refresh()
		return
	# Reports read: now the next human can sit down. Goods on the transfer's clipboard belong to
	# this human, so the next one waits until the transfer is finished.
	if world.seat_due and world.reports.is_empty():
		if not (_transfer_open and not world.clipboard.is_empty()):
			_hand_over()
		_refresh()
		return
	if screen != Screen.CHART:
		if _fleet_card != null:
			_fleet_card.visible = false
		if chart.routing:
			_clear_course()
		# The small news board is the chart's (0xf4f7f and 0xf4786 close it before the card's way
		# into a harbor or the book).
		if _note_up():
			_drop_note()
	# The promotion's box first, as the round end shows it, then the statement, then the Chronik
	# (_check_month) and the rest of the news.
	var first := world.reports.find_custom(func(report: Dictionary) -> bool: return bool(report.get("first", false)))
	if first >= 0:
		world.reports.push_front(world.reports.pop_at(first))
		world.paused = true
		_step_bank = 0.0
		_present_report()
		_refresh()
		return
	if _finance_due:
		_finance_due = false
		_show_finance()
		if _finance != null and _finance.visible:
			_refresh()
			return
	_check_month()
	_show_mission_result()
	if _chronicle != null and _chronicle.visible:
		return
	_chart_music()
	_shed_notes()
	if _reports_due():
		world.paused = true
		_step_bank = 0.0
		_present_report()
		_refresh()
		_ambience()
		return
	# The route input holds the clock (FUN_0009f200 runs no round).
	if not world.paused and not world.game_over and not chart.routing:
		# FUN_000aa910: the month's time is up. The clock stops and the box asks [Zugende]; on a no
		# the player stays in the month, and the wheel asks again at once: there is no time left
		# to run, so the clock does not start first.
		if world.step_in_round >= Balance.ROUND_STEPS and not _turn_ended:
			_ask_end_of_turn()
			_refresh()
			return
		voices.keep_ticking(world.run_speed)
		# Timed on the real game: a round at speed 50 takes 31.4 s, 64 steps of 0.49 s.
		_step_bank += delta
		# A step a news stopped goes on from its fleet as soon as the clock runs (World.step_walk):
		# 1.3's step loop 0x8fb76 makes its next call on the next pass, not a step later.
		while _step_bank >= step_seconds() or not world.step_walk.is_empty():
			var resuming: bool = not world.step_walk.is_empty()
			if not resuming:
				_step_bank -= step_seconds()
				if world.step_in_round >= Balance.ROUND_STEPS and not _turn_ended:
					_ask_end_of_turn()
					break
			var step_before: int = world.step_in_round
			world.stop_for_battles = true
			world.stop_mid_step = true
			world.apply_orders()
			# 0xabbc5: [Hafenverlassen] comes on the step that clears the berth, with the fleet still
			# on the port's spot, so the port is in sight and the sword lit (seen in DOSBox
			# 2026-11-17). The clock stops before the fleet's first move.
			_shed_notes()
			if _reports_due():
				world.paused = true
				_step_bank = 0.0
				_present_report()
				break
			if not resuming:
				chart.before_step()
			var arrivals := world.tick_step()
			if _yard_open:
				_show_yard()
			# The kontor follows the clock, but not under a name being typed, and a fleet that
			# has sailed is no longer the one shown.
			if _office_open and not (get_viewport().gui_get_focus_owner() is LineEdit):
				_market.show_market(world, current_port_id, _office_fleet())
			# A round is the map's TimeFact of a month: on Østersjøen a half, so it goes by the round.
			var round_over: bool = world.step_in_round < step_before
			# Handbook 2, 1.2: when a month has passed the clock stops. The computers' rounds
			# stand behind their flags, so what they brought comes after them.
			if round_over:
				_turn_ended = false
				world.paused = true
				_step_bank = 0.0
				if world.spread_rounds:
					# The rounds now run a slice a frame behind the live flags (_play_rounds_slice).
					break
				_flags_left = round_owners()
				_next_flags()
				break
			_shed_notes()
			if _reports_due():
				world.paused = true
				_step_bank = 0.0
				_present_report()
				break
		chart.set_step_share(_step_bank / maxf(step_seconds(), 0.001))
	_fit_overlays()
	_place_port_card()
	_place_treaty_board()
	_refresh()
	_update_hint(delta)
	while not world.first_tips.is_empty():
		_tip(world.first_tips.pop_front())
	_ambience()


## The right mouse button opens the information book (handbook 7).
func _input(event: InputEvent) -> void:
	# The transfer's close waits for its wrecks to go down; a key or a click ends the wait (0x7b900).
	if _wrecks_sinking:
		if (event is InputEventMouseButton or event is InputEventKey) and event.is_pressed():
			_market.stop_sinking()
		if event is InputEventMouseButton or event is InputEventKey:
			get_viewport().set_input_as_handled()
			return
	# 0xcd240's loop reads no input while it marks the ships (it runs the screen and the sounds only).
	if not _sweep.is_empty() and (event is InputEventMouseButton or event is InputEventKey):
		get_viewport().set_input_as_handled()
		return
	# The drawn pointer waits for the mouse, so it never sits in the corner before the mouse comes in.
	if _pointer != null and event is InputEventMouseMotion:
		_pointer.visible = true
	# A click takes the hint away until the mouse is on something new.
	if event is InputEventMouseButton and event.pressed and _hint != null:
		_hint.visible = false
		_hint_wait = INF
	# 0xab0b5: + and - step the clock on the chart, and go on while held.
	if event is InputEventKey and event.pressed and screen == Screen.CHART and not _sea_battle.visible and not _start_menu.visible:
		if event.keycode in [KEY_PLUS, KEY_KP_ADD, KEY_EQUAL]:
			_on_speed_up()
		elif event.keycode in [KEY_MINUS, KEY_KP_SUBTRACT]:
			_on_speed_down()
	# 1.3 0xc27e3, 0xc28bf: the arrows step through the player's fleets and harbors on the chart.
	# Taken here, before a button with the focus would move the focus with them.
	if event is InputEventKey and event.pressed and event.keycode in [KEY_RIGHT, KEY_LEFT] and _chart_keys_open() \
			and not (get_viewport().gui_get_focus_owner() is LineEdit or get_viewport().gui_get_focus_owner() is TextEdit):
		_step_object(1 if event.keycode == KEY_RIGHT else -1)
		get_viewport().set_input_as_handled()
		return
	# FUN_00016de0 runs on every screen.
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_PAUSE:
			_hold_screen().pause_game()
			return
		if event.keycode == KEY_F1:
			open_help()
			get_viewport().set_input_as_handled()
			return
		if (event.ctrl_pressed or event.alt_pressed) and event.keycode in [KEY_Q, KEY_X]:
			_hold_screen().ask_quit()
			return
	# Widget event 7 is the right click on the real game (it opens the port's page in the harbor,
	# the fort's on the fort, seen 2026-11-06); event 6, the let-go, is the harbor picture's left click.
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
		if _market.visible or _sea_battle.visible or chart.routing or _box_up():
			return
		# Event 7 on the lit lookout is the lookout's: it steps back (0xf4d65, FleetCard).
		if _fleet_card != null and _fleet_card.lookout_takes(event.position):
			return
		# An object under the mouse opens its own page; otherwise the main page.
		if screen == Screen.CHART and str(chart._hovered_port_id) != "":
			_show_info("ports", str(chart._hovered_port_id))
		elif screen == Screen.CHART and str(chart._hovered_fleet_id) != "":
			_show_info("fleets", str(chart._hovered_fleet_id))
		elif screen == Screen.HARBOR and current_port_id != "":
			var target: Array = harbor.info_target(current_port_id)
			_show_info(str(target[0]), str(target[1]))
		else:
			_show_info("goal", "")
		get_viewport().set_input_as_handled()


## After a film: the winner goes on the list, and the list follows (0xaa2b1).
func _on_film_done() -> void:
	jukebox.request(Jukebox.START_MENU)
	if not _ending:
		return
	_ending = false
	if world.winner != "":
		var record := HallOfFame.entry(world, world.winner)
		if HallOfFame.add(record):
			_start_menu.hall.open(record)
			jukebox.request(Jukebox.HALL)


## 0xaa88a: a computer nation's round opens the flag screen, and 0xaa6d4 closes it for the human.
## The cursor runs on from the human through the nations in play and the pirates.
func round_owners() -> Array:
	var owners: Array = []
	for owner_key: String in world.round_order():
		if owner_key == Planner.PIRATES:
			# FUN_0001b7b0: from level 2 the pirates are set up as a nation in play (FUN_0010a6b0,
			# FUN_000d6e60 sets +0x3035), and FUN_000aa910 never takes them out, so they always have a flag.
			if FleetAI.pirates_active(world):
				owners.append(owner_key)
		elif Planner.in_play(world, owner_key):
			owners.append(owner_key)
	return owners


## Hot seat: the computers after this human have sailed behind their flags and the reports are
## read, so the next one sits down. Every board shuts, and that human's flag waits for a click
## (0xaa6e8), so nobody sees the other's chart.
func _hand_over() -> void:
	world.take_seat()
	# Online the next seat's player may sit at another machine: the world goes to them.
	if _online and not _net().plays_here(world.human_nation):
		_send_turn()
		return
	_begin_seat()


## The next human sits down at this machine.
func _begin_seat() -> void:
	_turn_ended = false
	_step_bank = 0.0
	world.paused = true
	_seat_view()
	_show_round_flags(["player"], true)


## The chart's choices are the chair's: a new human there starts with none of the last one's.
func _seat_view() -> void:
	voices.second_human = world.seat % 2 == 1
	selected_fleet_id = ""
	plots.selected_good = ""
	if _fleet_card != null:
		_fleet_card.visible = false
	_show_chart()
	for port in world.ports:
		if str(port["owner"]) == "player":
			current_port_id = str(port["id"])
			break


func _show_round_flags(owners: Array = round_owners(), wait := false, live := false) -> void:
	if owners.is_empty() and not live:
		if not world.seat_due and not world.rounds_open:
			_finance_due = true
		return
	if _round_flags == null:
		_round_flags = preload("res://src/view/map/round_flags.gd").new()
		ui.add_child(_round_flags)
		# FUN_0009e570 asks for song 20 as the screen opens; it stops as the screen closes.
		_round_flags.finished.connect(func() -> void:
			jukebox.stop()
			if _flags_left.is_empty() and not world.seat_due and not world.rounds_open:
				_finance_due = true)
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_round_flags.scale = Vector2(fit, fit)
	_round_flags.position = (room - Vector2(640, 480) * fit) * 0.5
	jukebox.request(Jukebox.ROUNDS)
	if live:
		_round_flags.open_live()
	else:
		_round_flags.open(owners, wait)


## Up to ROUND_SLICE_USEC of the computers' rounds a frame, behind the flag of whoever is playing
## (PLAYER_CHANGE_SCREEN stands for the nation's real round). A nation's flag stays at least
## FLAG_TIME of the flag screen, so a quick round still shows. A battle or the rounds' end closes the
## screen, whose finished signal brings the battle, the statement or the next human.
func _play_rounds_slice() -> void:
	world.stop_for_battles = true
	if _round_flags == null or not _round_flags.visible:
		_show_round_flags([], false, true)
	var hurry: bool = _round_flags.hurry
	if not hurry and world.round_left == 0 and world.round_playing != "" and _round_flags.shown_for() < RoundFlagsScript.FLAG_TIME:
		return
	world.run_rounds(HURRY_SLICE_USEC if hurry else ROUND_SLICE_USEC, not hurry)
	_round_flags.show_owner(world.round_playing)
	if not world.rounds_open or _battle_queued():
		_round_flags.close()


## Only a battle stops the computers' rounds. The human's other news, such as a hull finished at
## the month change, waits for their own round start, as FUN_000a9950 gives it (0xaa5e0).
func _battle_queued() -> bool:
	return world.reports.any(func(report: Dictionary) -> bool: return report.has("battle"))


## The month's flags up to the next computer that brought a battle: the flag stands around a
## battle in another's round (0x12d99, 0x3840d), and the rest pass after it.
func _next_flags() -> void:
	var stop := -1
	for report: Dictionary in world.reports:
		if report.has("battle"):
			stop = _flags_left.find(str(report["battle"].get("owner", "")))
			if stop >= 0:
				break
	var part: Array = _flags_left if stop < 0 else _flags_left.slice(0, stop + 1)
	_flags_left = _flags_left.slice(part.size())
	_show_round_flags(part)


## The battle a human was lent the chair for is over.
func _give_seat_back() -> void:
	if _lent_seat >= 0 and not _battle_intro.visible and not _sea_battle.visible and not _battle_results.visible and world.prize_fleet_id == "":
		Seats.sit(world, _lent_seat, true)
		_lent_seat = -1


## FUN_00015fc0 at the human's round start (0xa98d4), before the Chronik: the Finanzen option.
func _show_finance() -> void:
	if not bool(world.options["finance"]) or world.statement.is_empty() or world.game_over:
		return
	if _finance == null:
		_finance = preload("res://src/view/map/finance_board.gd").new()
		ui.add_child(_finance)
		_finance.book_wanted.connect(func(topic: String) -> void: _show_info(topic, ""))
		_finance.closed.connect(func() -> void:
			bar.gold_held = -1
			bar.refresh(world))
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_finance.scale = Vector2(fit, fit)
	_finance.position = (room - Vector2(640, 480) * fit) * 0.5
	bar.gold_held = int(world.statement.get("capital", world.gold))
	bar.refresh(world)
	_finance.open(world.statement)


## The month's statement is up, or waits under the book opened from it (FinanceBoard.under_book).
func _statement_up() -> bool:
	return _finance != null and _finance.is_up()


## Once a month for each human at this machine: the Chronik (0xaa736; 1.3 0xdf310 at each human's
## round start, issue #45). The autosave stays once a month.
func _check_month() -> void:
	var now: int = world.year * 12 + world.month
	if now == _chronicle_month:
		# Another human of the hot seat at their round start, the month's Chronik not yet theirs.
		if _chronicle_humans.is_empty() or world.human_nation in _chronicle_humans:
			return
		_chronicle_humans.append(world.human_nation)
		if not world.game_over and world.has_chronicle:
			_open_chronicle()
		return
	_chronicle_month = now
	_chronicle_humans = [world.human_nation]
	# The remake's own: the month's start is written to the autosave slot, on the machine
	# that runs the rules (an online client is sent the host's world).
	if autosaves and _game_running and session.runs_rules():
		_autosave()
	if world.game_over or not world.has_chronicle:
		return
	_open_chronicle()


func _open_chronicle() -> void:
	if _chronicle == null:
		_chronicle = preload("res://src/view/ui/chronicle_board.gd").new()
		ui.add_child(_chronicle)
		_chronicle.closed.connect(_on_chronicle_closed)
	var page: Dictionary = _chronicle.entry_for(world.year, world.month)
	if page.is_empty() or not bool(world.options["chronicle"]):
		return
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_chronicle.scale = Vector2(fit, fit)
	_chronicle.position = (room - Vector2(640, 480) * fit) * 0.5
	_chronicle.open(page)
	jukebox.request(Jukebox.CHRONICLE)
	if str(page["voice"]) != "":
		voices.say(str(page["voice"]))
	else:
		# 0xdebb1: with no speech\YYYY_MM.wav for the month (none in 1.3), the Chronik says
		# "en historisk hendelse", hiseven1..4 in turn from the counter at 0x36524c.
		voices.say("res://assets/speech/hiseven%d.mp3" % (_history_voice % 4 + 1))
		_history_voice += 1


func _on_chronicle_closed() -> void:
	voices.hush()
	jukebox.stop()


func _show_info(topic: String, pick: String) -> void:
	# A fresh opening starts from the topics (or the object's own list), not a branch left open.
	if not _market.visible:
		_market.leave_branch()
	_open_modal()
	_info_music = true
	jukebox.request(Jukebox.STATISTICS)
	_market.show_info(world, topic, pick)


## A box or full screen is in front of the chart and the harbor, so the book must not open under
## it (nor Space run the clock behind it).
func _box_up() -> bool:
	# The letter of an ended order holds the screen (MissionBoard.holds).
	return _box_in_front() or (_options != null and _options.is_visible_in_tree()) \
		or (_missions != null and _missions.visible and _missions.holds)


## A box or full screen other than the chart's own boards. While one is up, Escape is its own or
## nobody's, and the chart's boards under it stay.
func _box_in_front() -> bool:
	# The small news board is one of the chart's boards (_chart_board_open), not a box in front.
	if _news_holds():
		return true
	for node in [_start_menu, _report, _treaty_question, _battle_intro, _second_battle,
			_battle_results, _chronicle, _round_flags, _finance, _clip_box,
			_sink_box, _ship_sheet, harbor.get("question")]:
		if node != null and is_instance_valid(node) and (node as CanvasItem).is_visible_in_tree():
			return true
	return false


## One of the boards the chart's Escape closes is up (1.3 0xc1510, 1.0 FUN_00099e00): the small
## news board (0xd6220), the list, the fleet's and the port's cards, the treaty, options and mission
## boards.
func _chart_board_open() -> bool:
	return _note_up() or (_fleet_card != null and _fleet_card.visible) or _port_card.visible or chart.list_open() \
		or _treaty_board.visible or _missions.visible or (_options != null and _options.visible)


## The small news board is up (NewsBox.small, 1.3 0xd6220): one of the chart's boards.
func _note_up() -> bool:
	return _news_box.visible and _news_box.small


## A news board that holds the screen is up: the large ones, the treaty answers, the promotion and
## the ends.
func _news_holds() -> bool:
	return _news_box.visible and not _news_box.small


## 1.3 0xd5fb0: the small news board goes, and its report with it. The next report comes from
## _process, as the chart's loop asks the queue again (0xc1af0).
func _drop_note() -> void:
	_news_box.shut()
	_news_box.small = false
	chart.blink_port_id = ""
	for index in world.reports.size():
		if is_same(world.reports[index], _note_report):
			world.reports.remove_at(index)
			break
	# 0xd5fb0 gives the news's first help as the board goes (World.FIRST_HELP), and for [ZielBef]
	# and [ZielGes] by the harbor's owner (World.port_help).
	var film := str(_note_report.get("film", ""))
	if World.FIRST_HELP.has(film):
		world.first_tips.append(str(World.FIRST_HELP[film]))
	var port_help := world.port_help(_note_report)
	if port_help != "":
		world.first_tips.append(port_help)
	_note_report = {}


## The news board closed itself: a large one ends its wait and the next report comes; the small one
## only goes (_drop_note).
func _on_news_closed() -> void:
	if _news_box.small:
		_drop_note()
	else:
		var harbor_port := _news_box.harbor_taken
		# 0x72907..0x729ed: the box's harbor button opens that harbor on no fleet with flag 1, so on
		# the fort board where the fort stands (_enter_from_board). The box runs the harbor itself
		# and frees it (0x73177), sets the chart up (0x73193) and only then goes back to the news,
		# so the rest waits until the harbor is left (_news_after_harbor).
		if harbor_port != "" and world.may_open_harbor(harbor_port):
			_news_after_harbor = true
			_enter_from_board(harbor_port, "", true)
		_dismiss_report()


## A report is to be shown now. While the small news board is up its report stays in the queue, and
## the next small news waits for the board to go (1.3 0xc1b26), or for another chart board to go
## (0xc1b36, _notes_held); any other report comes at once, and the small board goes first
## (_present_report).
func _reports_due() -> bool:
	return _first_due_report() >= 0


## The first report that does not wait, or -1. The small news come in their order: the first of
## them waits behind the small news board or another chart board, and the rest behind it.
func _first_due_report() -> int:
	if _news_after_harbor and screen != Screen.CHART:
		return -1
	var notes_wait := _note_up() or _notes_held()
	for index in world.reports.size():
		var report: Dictionary = world.reports[index]
		if is_same(report, _note_report):
			continue
		if not NewsBox.is_queued(report) or not notes_wait:
			return index
	return -1


## 1.3 0xc1af0, the small news queue's dispatcher (0x364110), asks before it takes the next news
## (0xd50f0): with one of the chart's boards up (0xc1510) the news waits, unless a card is up
## (0xf7d90) and it is the card of the news's object (0x161f0 against the card's 0x383f2c). It
## returns before the clock's stop (0xc1e43..0xc1e5c), so the clock runs on while the news waits.
## The small news board up is the other wait (0xc1b26, _first_due_report).
func _notes_held() -> bool:
	var next := {}
	for report: Dictionary in world.reports:
		if NewsBox.is_queued(report) and not is_same(report, _note_report):
			next = report
			break
	if next.is_empty():
		return false
	var other_board: bool = (_fleet_card != null and _fleet_card.visible) or _port_card.visible or chart.list_open() \
		or _treaty_board.visible or _missions.visible or (_options != null and _options.visible)
	if not other_board:
		return false
	return not _card_of_news_up(next)


## The card up is that of the news's object: the fleet the report names (World.fleet_news).
func _card_of_news_up(report: Dictionary) -> bool:
	var fleet_id := str(report.get("fleet_id", ""))
	return fleet_id != "" and _fleet_card != null and _fleet_card.visible and _fleet_card.fleet_id == fleet_id


## 1.3 0xc1af0 takes the next small news from its queue (0xd50f0) only when it may show
## (_first_due_report), and then drops some unshown (World.note_dropped, _sighting_again), before
## the clock stops (0xc1e43) and the board opens (0xd5d70). So a news held behind the options board
## goes by the options as they are when the board closes. Returns whether any went.
func _shed_notes() -> bool:
	var shed := false
	while true:
		var due := _first_due_report()
		if due < 0:
			return shed
		var report: Dictionary = world.reports[due]
		if not NewsBox.is_queued(report) or not (world.note_dropped(report) or _sighting_again(report)):
			return shed
		world.reports.remove_at(due)
		shed = true
	return shed


## 0xc1d4f..0xc1dbc: an own fleet in sight is told again only 16 steps after the last time for that
## pair, by the table 0x363508 (sighting fleet's slot × 20 + the other's), which holds the round's
## step [0x1a6c0c] it was told at, and 0x40 for never. The chart's set-up 0xc23e0 sets it back
## (_show_chart), and so does the human's round start (0x8f350 calls it at 0x8f507): the table
## keeps the round it is for.
var _own_sightings := {}
var _own_sightings_round := -1


## The pair's key in the table, or "" for a news that is not an own fleet in sight.
func _sighting_key(report: Dictionary) -> String:
	if str(report.get("film", "")) != "escrd02":
		return ""
	var sighted: Dictionary = report.get("sighted", {})
	if str(sighted.get("owner", "")) != "player":
		return ""
	if world.calendar_rounds != _own_sightings_round:
		_own_sightings.clear()
		_own_sightings_round = world.calendar_rounds
	return "%s|%s" % [str(report.get("fleet_id", "")), str(sighted.get("id", ""))]


## The own fleet in sight was told less than 16 steps ago (only asks: the chart's loop asks more
## than once before the board opens, _shed_notes).
func _sighting_again(report: Dictionary) -> bool:
	var key := _sighting_key(report)
	if key == "":
		return false
	var last := int(_own_sightings.get(key, Balance.ROUND_STEPS))
	return last < Balance.ROUND_STEPS and world.step_in_round - last < 16


## 0xc1dbc: the step goes into the table as the news is told (_present_report).
func _note_sighting(report: Dictionary) -> void:
	var key := _sighting_key(report)
	if key != "":
		_own_sightings[key] = world.step_in_round


## Reports the chart still owes before the round's flags and an ended order's letter come: all but
## the small news held behind another chart board (_notes_held), which come when that board goes.
func _reports_owed() -> bool:
	var held := _notes_held()
	return world.reports.any(func(report: Dictionary) -> bool:
		return is_same(report, _note_report) or not NewsBox.is_queued(report) or not held)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_SPACE:
			if not _box_up():
				_on_wheel()
		elif event.keycode == KEY_ESCAPE:
			# 0xc1052 (1.3; 1.0 0x98530 + 0x62), the bar's keys: with one of the chart's boards up
			# Escape closes them all (0xc1560) and goes no further. The route input keeps its own
			# Escape (0x9f94b), and the boards that hold the screen take it themselves, before this
			# (the letter of an ended order too, 0x9d3c9).
			if not chart.routing and not _market.visible and not _box_in_front() and _chart_board_open():
				_close_boards()
				get_viewport().set_input_as_handled()
			# DAT_002314a0 == 0x1b (0x4efdb): Escape in the harbor lets go first, like the right click.
			elif screen == Screen.HARBOR and not _market.visible and harbor.let_go():
				get_viewport().set_input_as_handled()
			elif _market.visible or screen in [Screen.PLOTS, Screen.HARBOR]:
				_on_back()
				get_viewport().set_input_as_handled()
			elif chart.routing:
				# 0xf20a3: Escape ends the route input with the click (0x9d900).
				voices.play("click")
				_clear_course()
			elif screen == Screen.CHART and not _box_up() and not _chart_board_open():
				# 0xc106b: with no board up, Escape is the bar's menu symbol (0xc04c0 with 6 and 0,
				# 0xc04eb; 1.0 FUN_0001a110), and the main menu opens.
				_on_maps_button()
				get_viewport().set_input_as_handled()
		elif event.keycode == KEY_F11:
			_toggle_fullscreen()
		elif event.keycode == KEY_F2:
			toggle_status_line()
			get_viewport().set_input_as_handled()
		elif event.keycode == KEY_F5:
			_quick_save()
			get_viewport().set_input_as_handled()
		elif event.keycode == KEY_F9:
			_ask_quick_load()
			get_viewport().set_input_as_handled()
		elif event.unicode >= 0x61 and event.unicode < 0x75 and _chart_keys_open() \
				and not (event.ctrl_pressed or event.alt_pressed or event.meta_pressed):
			_open_fleet_by_letter(event.unicode - 0x61)
			get_viewport().set_input_as_handled()


# --- The chart's keys (1.3 0xc2680, 1.0 FUN_0009b1d0) ------------------------------------------

## The chart's own loop takes keys: not under a box or screen in front of it, the route input (its
## own loop, 0x9f200), the kontor, or an ended order's letter (its own loop, 0x9d280). The chart's
## boards do not stop it; a key that opens a card closes them first.
func _chart_keys_open() -> bool:
	return _game_running and screen == Screen.CHART and not chart.routing and not _market.visible \
		and not _sea_battle.visible and not _box_in_front() and not (_missions.visible and _missions.holds) \
		and not _first_help.visible and not _waiting_online and not _battle_away


## 0xc2703..0xc27e2: 'a'..'t' open the card of the fleet in that slot (World.fleet_letter), when
## it is in use (0x15a50). On the fleet whose card is up the key closes the boards with the click
## (0xc2782: 0x9d930, 0xc1560); on another it clicks (0xc27af, 0x9d900), closes the boards and
## opens its card alone (0xf7430, no list). Either way the clock stops (0xc1310, 0xc1320 with 0).
func _open_fleet_by_letter(slot: int) -> void:
	for fleet in world.own_fleets_by_slot():
		if World.fleet_letter(fleet) == slot and str(fleet.get("id", "")) != world.prize_fleet_id \
				and not (fleet.get("ships", []) as Array).is_empty():
			_open_object({"kind": "fleet", "owner": "player", "id": str(fleet["id"])})
			return


## The object whose card is up (1.3 0x383f2c), or {} with none (0xf7505, 0xf7629 clear it).
func _card_object() -> Dictionary:
	if _fleet_card != null and _fleet_card.visible:
		var owner := "player"
		if _fleet_card.foreign:
			owner = str(world.sighted.get(str(_fleet_card.fleet_id), ""))
		return {"kind": "fleet", "owner": owner, "id": str(_fleet_card.fleet_id)}
	if _port_card.visible and str(_port_card.port_id) != "":
		var port := world.port_by_id(str(_port_card.port_id))
		return {"kind": "port", "owner": str(port.get("owner", "")), "id": str(_port_card.port_id)}
	return {}


## 1.3 0x9ad20's round of every object: the nation's own fleets by slot, every other nation's by
## number, then the harbors by number, and round again.
func _object_round() -> Array:
	var round: Array = []
	for fleet in world.own_fleets_by_slot():
		if str(fleet.get("id", "")) != world.prize_fleet_id:
			round.append({"kind": "fleet", "owner": "player", "id": str(fleet["id"]), "fleet": fleet})
	for owner in world.other_nations_in_order():
		for fleet in FleetAI.nation_fleets(world.pirates if owner == Planner.PIRATES else world.nations[owner]):
			round.append({"kind": "fleet", "owner": owner, "id": str(fleet.get("id", ""))})
	for port in world.ports:
		round.append({"kind": "port", "owner": str(port.get("owner", "")), "id": str(port["id"])})
	return round


## 0x99c60's test: an object of the player's nation (byte 2), a fleet in use (0x15a50) or a known
## harbor (0x99c30, 0x13780: port +0x153 + nation).
func _steps_to(item: Dictionary) -> bool:
	if str(item["owner"]) != "player":
		return false
	if item["kind"] == "fleet":
		return not ((item["fleet"] as Dictionary).get("ships", []) as Array).is_empty()
	return world.port_known(str(item["id"]))


## 0xc27e3 (the right arrow, 0x4d00) and 0xc28bf (the left, 0x4b00): from the object whose card is
## up, the next (0x99c60) or the one before (0x99e00) in 0x9ad20's round that is the player's. With
## no card up the right arrow starts at the first object and the left at the last, each counting
## itself. Back at the object it started from it gives that one, and on the object whose card is up
## the key closes the boards with the click (0xc285c, 0xc2938), as a letter does.
func _step_object(step: int) -> void:
	var round := _object_round()
	if round.is_empty():
		return
	var shown := _card_object()
	var start := -1
	for index in round.size():
		if not shown.is_empty() and _same_object(round[index], shown):
			start = index
			break
	var found := -1
	if start < 0:
		for k in round.size():
			var index := k if step > 0 else round.size() - 1 - k
			if _steps_to(round[index]):
				found = index
				break
	else:
		found = start
		for k in range(1, round.size()):
			var index := posmod(start + step * k, round.size())
			if _steps_to(round[index]):
				found = index
				break
	if found < 0:
		return
	_open_object(round[found])


## 0x161f0: the same object (kind, nation, slot).
func _same_object(a: Dictionary, b: Dictionary) -> bool:
	return a["kind"] == b["kind"] and str(a["id"]) == str(b["id"]) \
		and (a["kind"] == "port" or str(a["owner"]) == str(b["owner"]))


## The key's last part, the same for a letter and an arrow (0xc2782..0xc27da, 0xc285c..0xc28b1,
## 0xc2938..0xc298d): the object whose card is up closes the boards with the click (0x9d930),
## another clicks (0x9d900), closes the boards and opens its card (0xf7430). The clock stops.
func _open_object(item: Dictionary) -> void:
	var shown := _card_object()
	voices.play("click")
	_close_boards()
	world.paused = true
	_step_bank = 0.0
	if not shown.is_empty() and _same_object(shown, item):
		return
	if item["kind"] == "fleet":
		selected_fleet_id = str(item["id"])
		_show_fleet_card()
	else:
		_show_port_info(str(item["id"]))


## F2: the status line on or off, kept for the next run; the line answers either way.
func toggle_status_line() -> void:
	StatusLine.enabled = not StatusLine.enabled
	StatusLine.keep_choice()
	voices.play("change")
	if StatusLine.enabled:
		status.say(GameText.ui("Status line on (F2)."), true)
	else:
		status.say(GameText.ui("Status line off (F2)."), true)


# --- Quick save and quick load, the remake's own (notes/remake.md) ------------------------------

var _quick_box: QuestionBox
var _quick_paused := false
var _flash: Label
var _flash_left := 0.0


## Saving and loading need a game on this machine's rules, with no battle or prize transfer open.
func quick_disk_ready() -> bool:
	return _game_running and not _online and session.runs_rules() and not world.game_over \
		and not (_start_menu != null and _start_menu.visible) and world.prize_fleet_id == "" \
		and world.pending_battles.is_empty() and not (_battle_intro.visible or _sea_battle.visible or _battle_results.visible)


func _quick_save() -> void:
	if not quick_disk_ready():
		voices.play("error")
		return
	# As the menu's save: the bar's menu symbol closes the chart's boards before the menu opens
	# (0xc04eb calls 0xc2570, which calls 0xc1560; _on_maps_button). The small news board's report
	# goes with it, and the treaty board's clicks that were not ticked go back, so neither is saved.
	_close_boards()
	# The original's F5 (0x3f00, 0xc1037) is the bar's fifth symbol (0xc0615): it clicks (0x9d900),
	# closes the boards (0xc1560) and stops the clock (0xc1320 with 0) before its save.
	world.paused = true
	var error := SaveGame.save(world, SaveGame.QUICKSAVE)
	if error != "":
		voices.play("error")
		_show_flash(error)
		return
	voices.play("click")
	_show_flash(GameText.ui("Game saved."))


func _ask_quick_load() -> void:
	if not quick_disk_ready() or SaveGame.QUICKSAVE not in SaveGame.names() or (_quick_box != null and _quick_box.visible):
		voices.play("error")
		return
	if _quick_box == null:
		_quick_box = QuestionBox.new()
		_quick_box.answered.connect(_on_quick_load_answer)
		ui.add_child(_quick_box)
	_quick_paused = world.paused
	world.paused = true
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_quick_box.scale = Vector2(fit, fit)
	_quick_box.position = (room - Vector2(640, 480) * fit) * 0.5
	# MAIN.TXT [DiskLaden], the load board's own question.
	_quick_box.ask(GameText.text("MAIN", "DiskLaden"))
	_quick_box.move_to_front()


func _on_quick_load_answer(yes: bool) -> void:
	if not yes:
		world.paused = _quick_paused
		return
	quick_load()


## Reads the quick save back in place of the running game. "" when it is loaded.
func quick_load() -> String:
	var error := SaveGame.load_game(world, _charts, SaveGame.QUICKSAVE)
	if error != "":
		voices.play("error")
		_show_flash(error)
		return error
	_after_load()
	_prefetch_game()
	_show_flash(GameText.ui("Game loaded."))
	return ""


## What the view held for the game before a load is dropped: a route being drawn (it would go to
## the loaded game's fleet), open boxes and their answers, the flags and the month's marks.
func _after_load() -> void:
	chart.routing = false
	_route_before = {}
	chart.close_stop_box()
	status.clear()
	harbor.set_active(false)
	# The treaty and mission boards too, without their closes: those would act on the game loaded.
	for box in [_news_box, _report, _treaty_question, _finance, _battle_intro, _treaty_board, _missions]:
		if box != null:
			box.visible = false
	if _finance != null:
		_finance.under_book = false
	_note_report = {}
	_close_modal()
	_close_boards()
	if _chronicle != null and _chronicle.visible:
		_chronicle.visible = false
		_on_chronicle_closed()
	_flags_left = []
	_turn_ended = false
	_step_bank = 0.0
	_finance_due = false
	_mission_told = false
	_mission_gold = false
	bar.gold_held = -1
	# The month the game was saved in has had its chronicle and its autosave.
	_chronicle_month = world.year * 12 + world.month
	_chronicle_humans = []
	current_port_id = str(world.ports[0]["id"]) if not world.ports.is_empty() else ""
	for port in world.ports:
		if str(port["owner"]) == "player":
			current_port_id = str(port["id"])
			break
	selected_fleet_id = str(world.fleets[0]["id"]) if not world.fleets.is_empty() else ""
	# One human's rows are this machine's, kept across games; a hot seat keeps each human's own as
	# saved, the chair's with the rest (issue #45).
	if not Seats.several(world):
		SoundOptions.load_options(world.options)
	_show_chart()


## A line at the top of the screen that fades by itself: what a quick save or load did.
func _show_flash(text: String) -> void:
	if _flash == null:
		_flash = Label.new()
		_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_flash.z_index = 100
		_flash.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		Style.label_font(_flash, 5)
		_flash.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
		_flash.add_theme_constant_override("outline_size", 4)
		ui.add_child(_flash)
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_flash.text = text
	_flash.scale = Vector2(fit, fit)
	_flash.size = Vector2(room.x / fit, 16)
	# Over the map just under the game bar, on the 640 x 480 picture's own scale.
	_flash.position = Vector2(0, (room.y - 480.0 * fit) * 0.5 + FLASH_Y * fit)
	_flash.modulate.a = 1.0
	_flash.visible = true
	_flash_left = FLASH_SECONDS
	ui.move_child(_flash, ui.get_child_count() - 1)


const FLASH_SECONDS := 1.6
const FLASH_Y := 72.0


func _fade_flash(delta: float) -> void:
	if _flash == null or not _flash.visible:
		return
	_flash_left -= delta
	_flash.modulate.a = clampf(_flash_left / 0.4, 0.0, 1.0)
	if _flash_left <= 0.0:
		_flash.visible = false


func _hold_screen() -> Control:
	if _hold == null:
		_hold = preload("res://src/view/ui/hold_screen.gd").new()
		ui.add_child(_hold)
		_hold.quit_confirmed.connect(quit_game)
	ui.move_child(_hold, ui.get_child_count() - 1)
	return _hold


## F1, the original's help (HelpBoard), on the page of where the player is.
func open_help() -> void:
	var place := help_place()
	if place == "" or not HelpBoard.ready_to_read():
		return
	if _help == null:
		_help = HelpBoard.new()
		_help.closed.connect(_on_help_closed)
		ui.add_child(_help)
	ui.move_child(_help, ui.get_child_count() - 1)
	_hint.visible = false
	_hint_wait = INF
	# An online battle goes on at the host, which holds it as for the first help. _process lets it go.
	_hold_host_battle(_online and _sea_battle.visible and _sea_battle.mirror)
	# 0xbd164..0xbd178 and 0xbd743: the song stops and the start menu's plays while the help is up.
	_help_song = jukebox.current if jukebox.is_playing() else -1
	jukebox.process_mode = Node.PROCESS_MODE_ALWAYS
	jukebox.request(Jukebox.START_MENU)
	_help.open(place)
	_first_help.help_opened()


## While the help, the pause or the quit box stops the game: the pointer still follows the mouse, and a
## symbol's hint comes up (0xbe470 gives the help's symbols theirs).
func _while_stopped() -> void:
	if not get_tree().paused:
		return
	_make_cursor(_cursor_frame())
	_place_pointer()
	_update_hint(get_process_delta_time())


## 0xbd334 (0x834e0): the song that was asked last begins again.
func _on_help_closed() -> void:
	_hint.visible = false
	jukebox.process_mode = Node.PROCESS_MODE_INHERIT
	if _help_song >= 0:
		jukebox.request(_help_song)
	else:
		jukebox.stop()


## The place in ONLINE.INI's names: a widget's while its hint shows (1.3 0x1c4f0), else the screen's, which
## each screen's loop hands over itself (0x70140's callers), or "" where F1 does nothing.
func help_place() -> String:
	var writing := get_viewport().gui_get_focus_owner()
	if (_hold != null and _hold.visible) or writing is LineEdit or writing is TextEdit or not _sweep.is_empty():
		return ""
	if _start_menu.visible and _start_menu.help_place() == "":
		return ""
	if _first_help.visible:
		return _first_help.help_place()
	if _hint.visible:
		var said := (GameText.table(GameText.language).get("MOUSE", {}) as Dictionary)
		for widget: String in said:
			if str(said[widget]) == _hint_line and HelpBoard.page_of(widget) != "":
				return widget
	if _start_menu.visible:
		return _start_menu.help_place()
	if _sea_battle.visible or (_battle_intro != null and _battle_intro.visible) or (_battle_results != null and _battle_results.visible):
		return "Gefecht"
	if _market.visible:
		return _market.help_place
	if screen == Screen.PLOTS:
		return "Makler"
	if screen == Screen.HARBOR:
		return harbor.help_place()
	# The chart, 0xc2b4c.
	if _fleet_card != null and _fleet_card.visible:
		return "Flottentafel"
	if _port_card.visible:
		return "Hafentafel"
	if _options != null and _options.visible:
		return "Optionstafel"
	if _treaty_board.visible:
		return "Vertraege"
	if _missions.visible:
		return "Mission"
	return "Titelleiste" if bar.get_global_rect().has_point(get_viewport().get_mouse_position()) else "Spieleroberflaeche"


func _toggle_fullscreen() -> void:
	var window := get_window()
	if window.mode == Window.MODE_FULLSCREEN or window.mode == Window.MODE_EXCLUSIVE_FULLSCREEN:
		window.mode = Window.MODE_WINDOWED
	else:
		window.mode = Window.MODE_FULLSCREEN
	WindowPlace.keep(window)


func _refresh() -> void:
	# The bar shows the gold before a mission's pay only while its letter is up, however the
	# letter was closed.
	if _mission_gold and not _missions.visible:
		_mission_gold = false
		bar.gold_held = -1
	bar.refresh(world)
	if screen == Screen.CHART:
		chart.refresh(world, selected_fleet_id)
	elif screen == Screen.HARBOR:
		harbor.refresh(world, current_port_id)
	elif screen == Screen.PLOTS:
		plots.refresh(world, current_port_id)


func _apply(command) -> bool:
	var err := session.submit(command)
	if err != "":
		_refuse(err)
		return false
	return true


## A refusal the original names gets its [Warnung] box (FUN_000bc370). The others pass silently,
## as they do on the real game; the remake's own wording stays in the commands for its tests.
func _refuse(err: String) -> void:
	if GameText.text("MESSAGE", err).is_empty():
		# The remake's own: a refusal with no text of MESSAGE.TXT goes to the status line with the
		# error sound. One with a text is the warning box, whose own sound is message.wav (0x6ff04).
		voices.play("error")
		status.say(GameText.ui(err))
	else:
		var board_open: bool = screen == Screen.HARBOR and not _market.visible and (harbor.fort_open or harbor.selected_fleet != "")
		# The board widget stands at y 0xa3, as the box was seen there on the real game.
		_show_warning(err, Rect2(Vector2(harbor.BOARD_ORIGIN.x, 0xa3), harbor.BOARD_SIZE) if board_open else Rect2())


func _show_warning(key: String, board := Rect2()) -> void:
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_warning.scale = Vector2(fit, fit)
	_warning.position = (room - Vector2(640, 480) * fit) * 0.5
	_warning.warn(key, board)


func _queue_port_info(port_id: String) -> void:
	if chart.routing:
		_plan_toward_port(port_id)
		_route_done()
		return
	# 0x9ae23: the board opens on the click; a second click of a double one goes on to the harbor.
	_show_port_info(port_id)


func _on_port_double_clicked(port_id: String) -> void:
	var port := world.port_by_id(port_id)
	if port.is_empty():
		return
	if not world.may_open_harbor(port_id):
		_show_port_info(port_id)
		return
	# A port's board holds no fleet (1.3 0xf28f4), so its town goes in on none.
	_enter_from_board(port_id, "", false)


func _show_port_info(port_id: String) -> void:
	if screen != Screen.CHART:
		return
	_close_modal()
	# 0xc231d, 0xc2379: the boards up close first (0xc1560), then 0x9ae04: opening a board stops the
	# clock; only one board shows.
	_close_side_boards()
	world.paused = true
	if _fleet_card != null:
		_fleet_card.visible = false
	_port_card.set_short(false)
	_port_card.show_port(world, port_id, selected_fleet_id)
	_port_card.visible = true
	_prefetch_port(port_id)


## A port's harbor and town pictures start decoding when its card opens, so going in finds them.
func _prefetch_port(port_id: String) -> void:
	var port := world.port_by_id(port_id)
	if port.is_empty():
		return
	Style.prefetch(harbor.picture_paths(world, port) + plots.picture_paths(int(port.get("town", -1))), Style.NEXT)
	# The 3D harbor's land is built on a worker meanwhile (notes/overhaul2.md, decision 9).
	if GraphicsOptions.scenes:
		HarborScene.prepare(world, port)


func _on_sea_clicked(at: Vector2) -> void:
	# 0xc21b7..0xc21f8 (1.3; 1.0 0x9ad82): a click on the bare sea off the open boards closes them
	# all (0xc1560) and does nothing else; the clock runs on as it was. Only the route input takes a
	# click on the sea (FUN_0009f200); a set course stays as it is.
	if not chart.routing:
		# 0xc21c0..0xc21ee: the click sounds (0x9d930) with the treaty board, the small news board,
		# the options board or a card up; not for the mission board or the list alone.
		if _treaty_board.visible or _note_up() or (_options != null and _options.visible) or _port_card.visible or (_fleet_card != null and _fleet_card.visible):
			voices.play("click")
		_close_boards()
		return
	_port_card.visible = false
	if _fleet_card != null:
		_fleet_card.visible = false
	var fleet := world.fleet_by_id(selected_fleet_id)
	if fleet.is_empty() or world.fleet_position(fleet).distance_to(at) < 4.0:
		return
	_fix_course(at, "", 1.0)
	_route_done()


## The selected fleet when it lies in this harbor, else the first fleet that does.
func _fleet_in_port(port_id: String) -> String:
	var chosen := world.fleet_by_id(selected_fleet_id)
	if not chosen.is_empty() and str(chosen.get("port_id", "")) == port_id:
		return selected_fleet_id
	for fleet in world.fleets:
		if str(fleet.get("port_id", "")) == port_id:
			return str(fleet["id"])
	return ""


func _on_harbor_fleet(fleet_id: String) -> void:
	if fleet_id != "":
		selected_fleet_id = fleet_id
	harbor.selected_fleet = fleet_id
	harbor.selected_ship = -1
	harbor.fort_open = false
	harbor._signature = ""
	harbor.refresh(world, current_port_id)


func _on_harbor_outfit(fleet_id: String) -> void:
	if _apply(Commands.AutoFit.new(fleet_id)):
		# 1.3 0xc7f90: the whole fleet fits each ship (0xe9ed0, no sound) and ends in the sweep
		# (0xc808c).
		status.say(GameText.ui("The fleet is fitted out."))
		harbor.update_hold(world, world.fleet_by_id(fleet_id))
		_start_sweep(fleet_id, harbor.sweep_light)


## 1.3 0xcd240, the sweep after a whole fleet's auto-equip and its shares (the harbor 0xc808c,
## 0xc9e4c, 0xc9e79, 0xc9ea6; the kontor 0x110f3c, 0x1102b3, 0x1102e3, 0x110313; the transfer
## 0xae2a7, 0xae2d7, 0xae309). The marks are put aside (0xcce50); each ship in use is marked in turn
## (0xccf30) with a click (0x9d900 at 0xcd340) and held until the timer has run 10 hundredths
## (0x848d0, 0x84a80), the loop running only the screen (0x44550) and the sounds (0x813b0), so it
## takes no input; then the marks come back (0xcd378..0xcd3ba). The loop walks the fleet's ten
## records (0xcd2f6..0xcd325), and a ship's record is its slot (FUN_000d5320, World.ship_slots),
## so the ships light in slot order. `light` lights one ship by its index in the list, or ends
## with -1.
const SWEEP_SECONDS := 0.1
var _sweep: Dictionary = {}


func _start_sweep(fleet_id: String, light: Callable) -> void:
	var slots := World.ship_slots(world.fleet_by_id(fleet_id))
	if slots.is_empty():
		return
	var order: Array = range(slots.size())
	order.sort_custom(func(a: int, b: int) -> bool: return slots[a] < slots[b] or (slots[a] == slots[b] and a < b))
	_sweep = {"order": order, "at": -1, "left": 0.0, "light": light}
	_sweep_tick(0.0)


func _sweep_tick(delta: float) -> void:
	if _sweep.is_empty():
		return
	_sweep["left"] = float(_sweep["left"]) - delta
	if float(_sweep["left"]) > 0.0:
		return
	var light: Callable = _sweep["light"]
	var at := int(_sweep["at"]) + 1
	var order: Array = _sweep["order"]
	if at >= order.size():
		_sweep = {}
		light.call(-1)
		return
	_sweep["at"] = at
	_sweep["left"] = SWEEP_SECONDS
	light.call(int(order[at]))
	voices.play("click")


## The hold arrows on the harbor's fleet board with no ship marked.
func _on_harbor_fit(fleet_id: String, field: String, delta: int) -> void:
	var fleet := world.fleet_by_id(fleet_id)
	if fleet.is_empty():
		return
	# 1.3 0xea930..0xeb340: the whole fleet buys and sells through the deals (FleetFit).
	var before := (fleet.get("ships", []) as Array).hash()
	if _apply(Commands.FleetFit.new(fleet_id, field, delta)):
		_hold_step_sound(before, (world.fleet_by_id(fleet_id).get("ships", []) as Array).hash())
		harbor.update_hold(world, fleet)


## 1.3's hold steps (0xc7740, 0xc7820, 0xc78b0, 0xc79e0, 0xc7a70, 0xc7bf0, 0xc7cd0, 0xc7dd0; ten
## change.wav sites) play the change sound only when the step's helper moved something (its
## return not 0): for a marked ship (+0x88), the fleet (0xcd450) or the fort board (+0x8a;
## 0xeb210, 0xeb560, 0xeb6a0). A step that moved nothing is silent.
func _hold_step_sound(before: int, after: int) -> void:
	if before != after:
		voices.play("change")


## The ship board's hold arrows and gun-size button change the marked ship only.
func _on_harbor_fit_ship(fleet_id: String, ship_index: int, field: String, delta: int) -> void:
	var fleet := world.fleet_by_id(fleet_id)
	if fleet.is_empty():
		return
	var before := (fleet.get("ships", []) as Array).hash()
	var err := session.submit(Commands.FitShip.new(fleet_id, ship_index, field, delta))
	if err != "":
		_refuse(err)
		return
	if field != "gun_type":
		_hold_step_sound(before, (world.fleet_by_id(fleet_id).get("ships", []) as Array).hash())
	if field == "gun_type":
		# 1.3 0xc7e60: the gun size plays the state sound when the type changes (0xc7f62).
		voices.play("state")
		harbor._signature = ""
		harbor.refresh(world, current_port_id)
	else:
		harbor.update_hold(world, fleet)


func _on_harbor_outfit_ship(fleet_id: String, ship_index: int) -> void:
	# 1.3 0xc7f90: a marked ship's auto-equip plays the state sound (0xc7fca).
	if _apply(Commands.AutoFit.new(fleet_id, ship_index)):
		voices.play("state")
		status.say(GameText.ui("The ship is fitted out."))
		harbor.update_hold(world, world.fleet_by_id(fleet_id))


## "Schiff verkaufen?" (0x4b5fe), with the price, in the yes/no box.
func _on_harbor_sell_ship(fleet_id: String, ship_index: int) -> void:
	var fleet := world.fleet_by_id(fleet_id)
	if fleet.is_empty() or ship_index >= (fleet["ships"] as Array).size():
		return
	# 1.3 0xc9f9a: the sale symbol clicks before the question (0xc80b0).
	voices.play("click")
	var price := world.ship_sale_price(fleet["ships"][ship_index], world.port_by_id(current_port_id))
	_sale = [fleet_id, ship_index]
	if not harbor.question.answered.is_connected(_on_sale_answer):
		harbor.question.answered.connect(_on_sale_answer)
	harbor.question.ask(GameText.text("INFO", "Schiff verkaufen?").replace("#", Balance.coin(price)), true)


func _on_sale_answer(yes: bool) -> void:
	harbor.question.answered.disconnect(_on_sale_answer)
	var fleet_id := str(_sale[0])
	if not yes or not _apply(Commands.SellShip.new(fleet_id, int(_sale[1]))):
		return
	# 0xc8141: the sold hull leaves with moveship.wav (0xcc730).
	voices.harbor_shot("moveship")
	harbor.selected_ship = -1
	if world.fleet_by_id(fleet_id).is_empty():
		harbor.selected_fleet = ""
	harbor._signature = ""
	harbor.refresh(world, current_port_id)


## The order plank (fleet byte +0x253). FleetAI.player_orders carries the order out once
## time runs; a new order starts afresh, without the old one's patrol post or target.
func _on_harbor_task(fleet_id: String, delta: int) -> bool:
	if _apply(Commands.SetFleetTask.new(fleet_id, delta, harbor.TASK_NAMES.size())):
		harbor.update_hold(world, world.fleet_by_id(fleet_id))
		return true
	return false


## A hull for sale at the yard (the harbor's own ships mark instead, harbor.gd).
func _on_harbor_ship(ship_type: String) -> void:
	# 1.3 0xcaaef: a hull for sale clicks before the buy box opens (0xc8c50).
	voices.play("click")
	_open_modal()
	_dimmer.visible = false
	_market.show_buy_ship(world, ship_type, current_port_id, harbor.selected_fleet != "")


func _on_outfit(fleet_id: String) -> void:
	if _apply(Commands.AutoFit.new(fleet_id)) and _office_open:
		# 1.3 0x110e40: the whole fleet fits each ship (0xe9ed0) with no sound and ends in the sweep
		# (0x110f3c).
		_reshow_office()
		_start_sweep(fleet_id, _market.sweep_light)


func _on_harbor_set(port_id: String, closed: bool) -> void:
	# 1.3 0x26583, 0x265cb (in 0x25d40, 1.0 FUN_000b6650): the card's harbor arrows click (0x9d900)
	# when the harbor opens or closes.
	if _apply(Commands.SetHarborClosed.new(port_id, closed)):
		voices.play("click")
		_port_card.show_port(world, port_id, selected_fleet_id)


func _on_fee_step(port_id: String, delta: int) -> void:
	# 1.3 0x2650f, 0x26547: the fee's arrows click (0x9d900) when the fee moves.
	if _apply(Commands.SetHarborFee.new(port_id, delta)):
		voices.play("click")
		_port_card.show_port(world, port_id, selected_fleet_id)


func _on_sail_requested(port_id: String) -> void:
	_close_modal()
	_plan_toward_port(port_id)


func _on_fleet_clicked(fleet_id: String) -> void:
	var sighted: Array = world.sighted_fleet(fleet_id)
	if chart.routing:
		var target: Dictionary = sighted[1] if not sighted.is_empty() else world.fleet_by_id(fleet_id)
		if fleet_id != selected_fleet_id and not target.is_empty():
			_fix_course(world.fleet_lead(target), "", 1.0)
			_route_done()
		return
	# 0x9ae55 (1.3 0xc22e6..0xc22f4): the fleet whose board is open closes it, with every board up
	# (0xc1560); another opens its own.
	if _fleet_card != null and _fleet_card.visible and str(_fleet_card.fleet_id) == fleet_id:
		_close_boards()
		return
	_port_card.visible = false
	if not sighted.is_empty():
		_show_fleet_card(sighted)
		return
	selected_fleet_id = fleet_id
	_show_fleet_card()


## FUN_000a55b0, the Flottentafel, on the side of the map away from the fleet.
func _show_fleet_card(sighted: Array = []) -> void:
	if _fleet_card == null:
		_fleet_card = preload("res://src/view/map/fleet_card.gd").new()
		ui.add_child(_fleet_card)
		_fleet_card.visibility_changed.connect(_boards_changed)
		_fleet_card.route_pressed.connect(_on_route_pressed)
		_fleet_card.anchor_pressed.connect(_on_anchor_pressed)
		_fleet_card.enter_pressed.connect(_on_enter_pressed)
		# 1.3 0xf4679: the card's view clicks as it opens the transfer (0xac220); 0xf2f75 and 0xf3aca
		# as it opens the harbor (0xc6850).
		_fleet_card.view_pressed.connect(func() -> void:
			voices.play("click")
			_fleet_card.visible = false
			_show_transfer(selected_fleet_id))
		_fleet_card.harbor_pressed.connect(func() -> void:
			var berth := str(world.fleet_by_id(selected_fleet_id).get("port_id", ""))
			if berth != "" and world.may_open_harbor(berth, selected_fleet_id):
				voices.play("click")
				_fleet_card.visible = false
				_show_harbor(berth))
		_fleet_card.kontor_pressed.connect(_open_kontor_at_berth)
		# Event 6 on the town widget (0xa0bda): the player's own harbor opens, from a fleet lying off
		# it as well as one in it; another's only for the fleet docked there.
		_fleet_card.town_pressed.connect(func(port_id: String) -> void:
			if world.may_open_harbor(port_id, selected_fleet_id):
				voices.play("click")
				_fleet_card.visible = false
				_enter_from_board(port_id, selected_fleet_id, false))
		# 1.3 0xf52d9, 0xf52fc: the task's widget (0xf52b0) clicks on either step (0xec970, 0xeca00).
		_fleet_card.task_stepped.connect(func(delta: int) -> void:
			voices.play("click")
			_on_harbor_task(selected_fleet_id, delta)
			_show_fleet_card())
		_fleet_card.company = _company_size
		_fleet_card.switch_pressed.connect(func(step: int) -> void: _on_object_switch("fleet", _fleet_card.fleet_id, step))
		_fleet_card.attack_pressed.connect(_on_sight_attack)
		_fleet_card.name_changed.connect(func(text: String) -> void:
			_on_fleet_renamed(_fleet_card.fleet_id, text)
			_fleet_card.name_shown(str(world.fleet_by_id(_fleet_card.fleet_id).get("name", ""))))
	# 0xc231d, 0xc2379: the boards up close first (0xc1560), then 0x9ae04: opening a board stops
	# the clock.
	_close_side_boards()
	world.paused = true
	var shown: Dictionary = world.fleet_by_id(selected_fleet_id)
	if sighted.is_empty():
		_fleet_card.show_fleet(world, selected_fleet_id)
	else:
		shown = sighted[1]
		_fleet_card.show_foreign(world, str(shown["id"]), str(sighted[0]), shown)
	_fleet_card.visible = true
	# The board may have been open already, on another fleet, so its visibility did not change.
	_boards_changed()
	var rect: Rect2 = chart._map_rect()
	var width := maxf(1.0, world.chart_size.x)
	var scale := rect.size.x / width
	var left := world.fleet_position(shown).x < width * 0.5
	var x: float = _fleet_card.PANEL_RIGHT if left else _fleet_card.PANEL_LEFT
	_fleet_card.position = chart.position + rect.position + Vector2(x, _fleet_card.PANEL_TOP) * scale
	_fleet_card.scale = Vector2(scale, scale)


## 0xa2bb0: the kontor straight from the chart, for the chosen fleet in port.
func _open_kontor_at_berth() -> void:
	var berth := str(world.fleet_by_id(selected_fleet_id).get("port_id", ""))
	if berth == "":
		return
	# 1.3 0xf49b7: the card's kontor clicks as it opens the kontor (0x10efe0); the click is
	# _on_building's, as the harbor's kontor building clicks too (0xcabca).
	current_port_id = berth
	_fleet_card.visible = false
	# 0xa2bb0 opens the kontor for this fleet. _on_building takes the harbor's choice, which
	# still held the fleet of the last harbor visited, so the pickup asked a fleet elsewhere.
	harbor.selected_fleet = selected_fleet_id
	harbor.selected_ship = -1
	harbor.fort_open = false
	_on_building("market")


## Objekt_wechseln (0xa2340, 0xa23c0): the next own fleet.
func _company_size(kind: String, id: String) -> int:
	return chart.company(kind, id).size()


## Objekt_wechseln (FUN_000a3770): the next object at this place by FUN_0010d1b0.
func _on_object_switch(kind: String, id: String, step: int) -> void:
	var here: Array = chart.company(kind, id)
	if here.size() < 2:
		return
	var at := here.find(here.filter(func(item: Dictionary) -> bool: return item["kind"] == kind and item["id"] == id)[0])
	var next: Dictionary = here[posmod(at + step, here.size())]
	# 1.3 0xf2c85, 0xf2d25: the card's arrows to the next and the last object at the place (0x9ae60,
	# 0x9af40) click when the object is another (0x161f0).
	voices.play("click")
	if next["kind"] == "fleet":
		_on_fleet_clicked(str(next["id"]))
	else:
		_fleet_card.visible = false
		chart.port_clicked.emit(str(next["id"]))


## Angriff: on what the lookout shows.
func _on_sight_attack() -> void:
	var seen: Dictionary = _fleet_card.sight()
	if seen.is_empty():
		return
	# 1.3 0xf4b51 (a fleet), 0xf4c58 (a harbor): the sword clicks as the card closes (0xf2130).
	voices.play("click")
	_fleet_card.visible = false
	# 0xf7523: the card's close takes the small news board with it.
	if _note_up():
		_drop_note()
	elif _news_box.visible:
		_news_box.shut()
	if seen.has("port"):
		_show_port_battle(str(seen["port"]["id"]))
		return
	if _apply(Commands.AttackFleet.new(selected_fleet_id, str(seen["fleet"].get("id", "")), str(seen["owner"]), str(seen["name"]))):
		_present_report()


## RouteSetzen (0xa3320): the old route is cleared and the input opens. A left click fixes the
## target, a right click adds a point, Escape puts the old route back.
func _on_route_pressed() -> void:
	var fleet := world.fleet_by_id(selected_fleet_id)
	if fleet.is_empty() or Missions.lone_escort(fleet):
		return
	# 1.3 0xf50ba: RouteSetzen (0xf4f00) clicks before the route input opens (0xf1ac0).
	voices.play("click")
	_route_before = (fleet.get("order", {}) as Dictionary).duplicate(true)
	_apply(Commands.SetRoute.new(selected_fleet_id, {}))
	chart.routing = true
	chart.close_list()
	_fleet_card.visible = false
	status.say(GameText.ui("Choose the destination. Hold the button to add a stop, Escape cancels."))


## FUN_0009ea70 from the route input: the harbor under the mouse shows its panel, to look at only.
func _on_route_hover(port_id: String, fleet_id := "") -> void:
	_show_fleet_hover(fleet_id)
	_port_card.mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_DISABLED if port_id != "" else Control.MOUSE_BEHAVIOR_INHERITED
	_port_card.visible = port_id != ""
	_port_card.set_short(port_id != "")
	if port_id != "":
		_port_card.show_port(world, port_id, selected_fleet_id)
		_place_port_card()


func _show_fleet_hover(fleet_id: String) -> void:
	if _fleet_hover == null:
		if fleet_id == "":
			return
		_fleet_hover = preload("res://src/view/map/fleet_hover.gd").new()
		ui.add_child(_fleet_hover)
	_fleet_hover.visible = fleet_id != ""
	if fleet_id == "":
		return
	var sighted: Array = world.sighted_fleet(fleet_id)
	var fleet: Dictionary = sighted[1] if not sighted.is_empty() else world.fleet_by_id(fleet_id)
	var owner_key := str(sighted[0]) if not sighted.is_empty() else "player"
	_fleet_hover.show_fleet(world, owner_key, fleet, sighted.is_empty())
	var rect: Rect2 = chart._map_rect()
	var width := maxf(1.0, world.chart_size.x)
	var scale := rect.size.x / width
	var x: float = _fleet_hover.PANEL_RIGHT if world.fleet_position(fleet).x < width * 0.5 else _fleet_hover.PANEL_LEFT
	_fleet_hover.position = chart.position + rect.position + Vector2(x, _fleet_hover.PANEL_TOP) * scale
	_fleet_hover.scale = Vector2(scale, scale)


## The list goes with the last board (0x9aef2).
func _boards_changed() -> void:
	# A foreign fleet's card shows no route: its course is not known, and the chosen own
	# fleet's would look like the foreign one's.
	chart.course_shown = _fleet_card != null and _fleet_card.visible and not _fleet_card.foreign
	chart.queue_redraw()
	_close_list_alone.call_deferred()


func _close_list_alone() -> void:
	if not _port_card.visible and (_fleet_card == null or not _fleet_card.visible):
		chart.close_list()


func _route_done() -> void:
	var fleet := world.fleet_by_id(selected_fleet_id)
	if bool((fleet.get("order", {}) as Dictionary).get("fixed", false)):
		chart.routing = false
		status.say("%s · %s" % [str(fleet.get("name", "")), Balance.week_span(world.order_days(selected_fleet_id))])
		chart.close_stop_box()
		_on_route_hover("")
		_reopen_after_route()
		chart.queue_redraw()


## The end of FUN_0009f200, after a click or Escape alike: the fleet stays chosen and its card's
## widgets come back (FUN_000b7230, FUN_000b21f0), so the new route shows on the chart.
## Seen in DOSBox 2026-11-17: the list of what stands at the fleet's place comes back with the
## card, so a fleet still in its port shows itself and that port (Flåte A, El Mina), and one at
## sea only its card; the destination's panel goes.
func _reopen_after_route() -> void:
	if not world.fleet_by_id(selected_fleet_id).is_empty():
		_show_fleet_card()
		chart.open_list("fleet", selected_fleet_id)


func _on_anchor_pressed() -> void:
	# 1.3 0xf4dfa: Ankern (0xf4de0) clicks.
	voices.play("click")
	if _apply(Commands.DropAnchor.new(selected_fleet_id)):
		_fleet_card.visible = false


## InHafen: the fleet leaves its route for the harbor beside it.
func _on_enter_pressed() -> void:
	# 0xf4de0: the symbol clicks (0xf4dfa) before it tells anchoring from entering.
	voices.play("click")
	var port_id: String = _fleet_card.near_port
	_fleet_card.visible = false
	var at_gate := world.fleet_by_id(selected_fleet_id)
	if bool(at_gate.get("at_gate", false)):
		_apply(Commands.DockFleet.new(selected_fleet_id))
		if not world.reports.is_empty():
			_present_report()
		return
	_apply(Commands.EnterHarbor.new(selected_fleet_id, port_id))


func _plan_toward_port(port_id: String) -> void:
	var fleet := world.fleet_by_id(selected_fleet_id)
	if fleet.is_empty():
		status.say(GameText.ui("Select a fleet first."))
		return
	if str(fleet.get("port_id", "")) == port_id:
		return
	var dest := world.port_by_id(port_id)
	if dest.is_empty():
		return
	# Beside the harbor there is no route to sail: it goes straight in.
	if world.port_near_fleet(fleet) == port_id and not _has_waypoints(fleet):
		_apply(Commands.EnterHarbor.new(selected_fleet_id, port_id))
		return
	if str(fleet.get("port_id", "")) != "" and not _has_waypoints(fleet):
		var lane := world.lane_between(str(fleet["port_id"]), port_id)
		if lane.is_empty():
			status.say(GameText.ui("No sea lane runs that way."))
			return
		_plan_course(lane.get("points", []), port_id, float(lane.get("wind", 1.0)), true)
		return
	_fix_course(dest["water"], port_id, 1.0)


func _on_waypoint_clicked(at: Vector2) -> void:
	if not chart.routing:
		return
	var fleet := world.fleet_by_id(selected_fleet_id)
	if fleet.is_empty():
		status.say(GameText.ui("Select a fleet first."))
		return
	var start := world.fleet_position(fleet)
	var order: Dictionary = fleet.get("order", {})
	var existing := _course_anchors(fleet)
	var points: Array = []
	var fixed := bool(order.get("fixed", false))
	if existing.size() >= 2 and fixed:
		points = existing
		points.insert(points.size() - 1, at)
	elif existing.size() >= 2:
		points = existing
		points.append(at)
	else:
		if start.distance_to(at) < 4.0:
			return
		points = [start, at]
		fixed = false
	var dest_id := str(order.get("dest_id", "")) if fixed else ""
	var wind := float(order.get("wind", 1.0)) if fixed else 1.0
	_plan_course(points, dest_id, wind, fixed)


func _fix_course(end: Vector2, dest_id: String, wind: float) -> void:
	var fleet := world.fleet_by_id(selected_fleet_id)
	if fleet.is_empty():
		return
	var order: Dictionary = fleet.get("order", {})
	var existing := _course_anchors(fleet)
	var points: Array = []
	if bool(order.get("fixed", false)) and existing.size() >= 2:
		points = existing
		points[points.size() - 1] = end
	elif existing.size() >= 2:
		points = existing
		points.append(end)
	else:
		var start := world.fleet_position(fleet)
		if start.distance_to(end) < 4.0:
			return
		points = [start, end]
	_plan_course(points, dest_id, wind, true)


func _course_anchors(fleet: Dictionary) -> Array:
	var order: Dictionary = fleet.get("order", {})
	var anchors: Array = order.get("anchors", [])
	if anchors.size() >= 2:
		return anchors.duplicate()
	return []


func _has_waypoints(fleet: Dictionary) -> bool:
	var order: Dictionary = fleet.get("order", {})
	var anchors := _course_anchors(fleet)
	if anchors.size() >= 2:
		if bool(order.get("fixed", false)):
			return anchors.size() > 2
		return true
	var points: Array = order.get("points", [])
	if points.size() < 2:
		return false
	if bool(order.get("fixed", false)):
		return points.size() > 2
	return true


func _plan_course(points: Array, dest_id: String, wind: float, fixed: bool) -> void:
	if not _apply(Commands.PlanCourse.new(selected_fleet_id, points, dest_id, wind, fixed)):
		return
	# 1.3 0xf1d0a (a point added, 0xf18b0) and 0xf20a3 (the input's end): the click, 0x9d900.
	voices.play("click")


## Escape ends the route input and leaves the route as it was (0x9f94b).
func _clear_course() -> void:
	if not chart.routing:
		return
	var fleet := world.fleet_by_id(selected_fleet_id)
	if not fleet.is_empty():
		_apply(Commands.SetRoute.new(selected_fleet_id, _route_before))
	chart.routing = false
	status.clear()
	chart.close_stop_box()
	_on_route_hover("")
	_reopen_after_route()
	chart.queue_redraw()


func _on_building(kind: String) -> void:
	match kind:
		"town":
			# 1.3 0xcab76: the Makler clicks as the town opens (0xc8f30).
			voices.play("click")
			_show_plots()
		"market":
			# 1.3 0xcabca: the kontor building clicks as the kontor opens (0xc9300).
			voices.play("click")
			_open_modal()
			_dimmer.visible = false
			_yard_open = false
			_office_open = true
			# Seen on the real game (DOSBox 2026-11-17): the kontor takes the fleet chosen in the
			# harbor, and its ship when one is marked; with none chosen it is the fort's.
			selected_fleet_id = harbor.selected_fleet
			# 1.3 0x1176b0: the opening fixes the visit's prices and starts its ledger.
			session.submit(Commands.OpenKontor.new(current_port_id, selected_fleet_id))
			_market.show_market(world, current_port_id, selected_fleet_id, true)
			# Seen on the real game: the kontor opens on what the harbor's board shows.
			if harbor.fort_open or harbor.selected_ship >= 0:
				_market.open_on(harbor.selected_ship, harbor.fort_open)
				_market.show_market(world, current_port_id, selected_fleet_id)
			# 0x71ac4: the first foreign kontor.
			if str(world.port_by_id(current_port_id).get("owner", "")) != "player":
				_tip("HafenAnlaufen3")
		"shipyard":
			# 1.3 0xcacef: the yard clicks as its board opens (0x1c6d0).
			voices.play("click")
			_open_modal()
			_dimmer.visible = false
			_show_yard()
		"buy_yard":
			_ask_yard()
		"fort":
			# 1.3 0xc6e70: the fort clicks as its board opens (0xc6f01) or shuts (0xc6f48).
			voices.play("click")
			harbor.toggle_fort()


func _on_plot(plot_index: int) -> void:
	var port := world.port_by_id(current_port_id)
	if port.is_empty():
		return
	var standing := str(port["plots"][plot_index])
	if standing == "":
		if plots.selected_good == "":
			status.say(GameText.ui("Choose a good on the parchment first."))
			return
		if _apply(Commands.BuildFactory.new(current_port_id, plot_index, plots.selected_good)):
			voices.play("build")
			plots.selected_good = ""
	else:
		if _apply(Commands.BurnFactory.new(current_port_id, plot_index)):
			voices.play("flames")
			plots.pending_fire = plot_index
	plots._signature = ""


func _on_trade(action: String, good_id: String, amount: int) -> void:
	var port := world.port_by_id(current_port_id)
	var fleet := world.fleet_by_id(selected_fleet_id)
	if port.is_empty() or (fleet.is_empty() and not action.begins_with("fort_")):
		return
	if action == "chests":
		if _apply(Commands.SellChests.new(selected_fleet_id, current_port_id, amount)):
			_reshow_office()
		return
	if action == "mission" or action == "mission_back":
		var mission_command: RefCounted
		if action == "mission":
			mission_command = Commands.PickUpMission.new(selected_fleet_id, amount)
		else:
			mission_command = Commands.PutBackMission.new(selected_fleet_id)
		if _apply(mission_command):
			_reshow_office()
		return
	if action == "share":
		# 1.3 0x1102aa..0x110313: the shares (0xcd900, 0xcd980, 0xcd940) play no sound of their own
		# and end in the sweep.
		if _apply(Commands.SpreadFleet.new(selected_fleet_id, good_id)):
			_reshow_office()
			_start_sweep(selected_fleet_id, _market.sweep_light)
		return
	if action == "ship_outfit" or action == "ship_gun":
		var ship_command: RefCounted
		if action == "ship_outfit":
			ship_command = Commands.AutoFit.new(selected_fleet_id, _market.kontor_ship)
		else:
			ship_command = Commands.FitShip.new(selected_fleet_id, _market.kontor_ship, "gun_type", 1)
		# 1.3 0x110e7a (auto-equip) and 0x110e12 (the gun size): the state sound.
		if _apply(ship_command):
			voices.play("state")
			_reshow_office()
		return
	if action == "fort_outfit" or action == "fort_gun":
		var fort_command: RefCounted
		if action == "fort_outfit":
			fort_command = Commands.FortAutoFit.new(current_port_id)
		else:
			fort_command = Commands.AdjustFort.new(current_port_id, "gun_type", 1)
		# 1.3 0x110ecf (auto-equip) and 0x110e12 (the gun size): the state sound.
		if _apply(fort_command):
			voices.play("state")
			_reshow_office()
		return
	if action.begins_with("fort_"):
		# The fort's Zeughaus cells step the garrison, shot and cannons one at a time.
		var field: String = {"crew": "garrison", "shot": "shot", "guns": "cannons"}.get(good_id, "")
		if field == "":
			return
		var steps := absi(amount)
		for _step in steps:
			var refused := session.submit(Commands.AdjustFort.new(current_port_id, field, signi(amount)))
			if refused != "":
				_refuse(refused)
				break
		_reshow_office()
		return
	if action.begins_with("armory_"):
		var armory := Commands.ArmoryTrade.new(selected_fleet_id, good_id, amount, _market.kontor_ship)
		if _apply(armory):
			_reshow_office()
		return
	match action:
		"buy":
			var seller: String = _market.kontor_seller
			var price := world.visit_price(current_port_id, selected_fleet_id, good_id, seller)
			amount = mini(mini(amount, world.stock(port, seller, good_id)), world.goods_room(world.ship_view(fleet, _market.kontor_ship), good_id))
			if price > 0:
				amount = mini(amount, int(world.gold / price))
		"sell":
			amount = mini(amount, world.cargo_amount(world.ship_view(fleet, _market.kontor_ship), good_id))
		"store":
			var room := Balance.STOCK_MAX - world.stock(port, "player", good_id)
			amount = mini(mini(amount, world.cargo_amount(world.ship_view(fleet, _market.kontor_ship), good_id)), room)
	if amount <= 0:
		return
	var command: RefCounted
	match action:
		"buy":
			command = Commands.BuyGood.new(selected_fleet_id, current_port_id, good_id, amount, _market.kontor_seller)
		"sell":
			command = Commands.SellGood.new(selected_fleet_id, current_port_id, good_id, amount)
		"return":
			command = Commands.ReturnGood.new(selected_fleet_id, current_port_id, good_id, amount, _market.kontor_seller)
		"store":
			command = Commands.ReturnGood.new(selected_fleet_id, current_port_id, good_id, amount, "player")
		"buyback":
			command = Commands.BuyBack.new(selected_fleet_id, current_port_id, good_id, amount)
		_:
			return
	if "ship" in command:
		command.ship = _market.kontor_ship
	if _apply(command):
		_reshow_office()


func _reshow_office() -> void:
	_office_open = true
	_market.show_market(world, current_port_id, selected_fleet_id)


func _show_yard() -> void:
	_office_open = false
	_yard_open = true
	_market.show_shipyard(world, current_port_id)


func _on_order_hull(ship_type: String) -> void:
	# 1.3 0xc8ed0: ordering a hull plays the state sound (0xc8f24).
	if _apply(Commands.OrderHull.new(current_port_id, ship_type)):
		voices.play("state")
		_show_yard()


func _on_fort_action(action: String, delta: int) -> void:
	# A held arrow asks for several at once; the board is drawn once for them.
	var before := world.port_by_id(current_port_id).hash()
	if action in ["garrison", "shot", "cannons"] and absi(delta) > 1:
		for _step in absi(delta):
			var refused := session.submit(Commands.AdjustFort.new(current_port_id, action, signi(delta)))
			if refused != "":
				_refuse(refused)
				break
		_hold_step_sound(before, world.port_by_id(current_port_id).hash())
		harbor.refresh(world, current_port_id)
		return
	var command: RefCounted
	if action == "autofit":
		command = Commands.FortAutoFit.new(current_port_id)
	else:
		command = Commands.AdjustFort.new(current_port_id, action, delta)
	if _apply(command):
		# 1.3 state sounds on the fort board: auto-equip 0xc801f, the gun size 0xc7f62, a place
		# ordered 0xc99aa or cancelled 0xc9a82, the repair started 0xc9b56 or stopped 0xc9bcb.
		if action in ["autofit", "gun_type", "expand", "repair"]:
			voices.play("state")
		elif action in ["garrison", "shot", "cannons"]:
			_hold_step_sound(before, world.port_by_id(current_port_id).hash())
		harbor.refresh(world, current_port_id)


## The fleet transfer screen. A null command only redraws after a selection.
func _show_transfer(fleet_id: String) -> void:
	_tip("Flottenverteiler1")
	_tip("Transferscreen1")
	# 0x961b5: a ship about to sink.
	for ship in world.fleet_by_id(fleet_id).get("ships", []):
		if int(ship.get("damage", 0)) >= 100:
			_tip("Transferscreen3")
	_open_modal()
	_transfer_open = true
	_market.show_transfer(world, str(world.fleet_by_id(fleet_id).get("port_id", "")), fleet_id)


func _on_transfer(command: RefCounted) -> void:
	if command == null:
		_market.refresh_transfer(world)
		return
	# [Schiff versenken?]: asked first.
	if command is Commands.SinkShip and _sinking != command:
		_sinking = command
		var room := get_viewport().get_visible_rect().size
		var fit := minf(room.x / 640.0, room.y / 480.0)
		_sink_box.scale = Vector2(fit, fit)
		_sink_box.position = (room - Vector2(640, 480) * fit) * 0.5
		_sink_box.ask(GameText.text("INFO", "Schiff versenken?"))
		return
	# 0xadc00: the scuttled ship's slot sinks while the board runs on (0xcc880 at 0xadca1).
	var going_down := {}
	if command is Commands.SinkShip:
		var sink: Commands.SinkShip = command
		going_down = _market.slot_picture(world, sink.fleet_id, sink.ship_index)
	if _apply(command):
		# The ships' own sounds: scuttled sink.wav (0xadc74), moved across or swapped
		# moveship.wav (0xadf96, 0xae12e), where a load's step clicks "change" (0xabea0).
		if command is Commands.SinkShip:
			voices.harbor_shot("sink")
		elif command is Commands.MoveShip or command is Commands.SwapShips:
			voices.harbor_shot("moveship")
		elif command is Commands.SpreadFleet:
			# 1.3 0xae29e..0xae309: a side's shares play no sound of their own and end in the sweep
			# on that side.
			var spread: Commands.SpreadFleet = command
			_market.transfer_done(world, command)
			_start_sweep(spread.fleet_id, _market.sweep_light.bind(maxi(0, _market.transfer_fleet_ids().find(spread.fleet_id))))
			return
		else:
			voices.play("change")
		_market.transfer_done(world, command)
		if not going_down.is_empty():
			_market.sink_slot(going_down)


## Whether a ship of the transfer's two sides is at damage 100 (0xaddb0).
func _transfer_wrecks() -> bool:
	for fleet_id in _market.transfer_fleet_ids():
		for ship: Dictionary in world.fleet_by_id(str(fleet_id)).get("ships", []):
			if int(ship.get("damage", 0)) >= 100:
				return true
	return false


func _on_spread_fleet(fleet_id: String, field: String) -> void:
	# 1.3 0xc9e40..0xc9ea6: the shares (0xcd900, 0xcd980, 0xcd940) play no sound of their own and
	# end in the sweep.
	if _apply(Commands.SpreadFleet.new(fleet_id, field)):
		harbor.update_hold(world, world.fleet_by_id(fleet_id))
		_start_sweep(fleet_id, harbor.sweep_light)


## "Werft kaufen?" (FUN_0004d270), with the price, in the yes/no box.
func _ask_yard() -> void:
	var port := world.port_by_id(current_port_id)
	var price := Planner.yard_price(world, port)
	if price > world.gold:
		_refuse("mess10")
		return
	if not harbor.question.answered.is_connected(_on_yard_answer):
		harbor.question.answered.connect(_on_yard_answer)
	harbor.question.ask(GameText.text("INFO", "Werft kaufen?").replace("#", Balance.coin(price)))


func _on_yard_answer(yes: bool) -> void:
	harbor.question.answered.disconnect(_on_yard_answer)
	# 1.3 0xc9810: buying the yard plays the state sound (0xc98c4) and no other.
	if yes and _apply(Commands.BuyYard.new(current_port_id)):
		voices.play("state")
		harbor._signature = ""
		harbor.refresh(world, current_port_id)


## FestungAbreissen asks first in the yes/no box (FUN_0004f790, FUN_000ba1d0).
func _on_demolish_fort() -> void:
	# 1.3 0xca08e: the fuse clicks before the question (0xc98f0); the demolition itself (0xea790)
	# plays no button sound.
	voices.play("click")
	if not harbor.question.answered.is_connected(_on_demolish_answer):
		harbor.question.answered.connect(_on_demolish_answer)
	harbor.question.ask(GameText.text("INFO", "Festung zerstoeren?"), true)


func _on_demolish_answer(yes: bool) -> void:
	harbor.question.answered.disconnect(_on_demolish_answer)
	# The harbor's fort widget plays the fall itself when it next shows the razed fort
	# (FUN_00045910 → FUN_00045c70).
	if yes and _apply(Commands.DemolishFort.new(current_port_id)):
		status.say(GameText.ui("The fort is torn down."))
		harbor.refresh(world, current_port_id)


## The ship's page over the whole screen.
func _on_ship_info(ship_type: String) -> void:
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_ship_sheet.scale = Vector2(fit, fit)
	_ship_sheet.position = (room - Vector2(640, 480) * fit) * 0.5
	_ship_sheet.open(world, ship_type)


func _on_buy_ship(ship_type: String, new_fleet: bool = false) -> void:
	_tip("SchiffGekauft1")
	var fleet := world.fleet_by_id(selected_fleet_id)
	var in_port := not fleet.is_empty() and str(fleet.get("port_id", "")) == current_port_id
	if not new_fleet and not in_port:
		for other in world.fleets:
			if str(other.get("port_id", "")) == current_port_id:
				selected_fleet_id = str(other["id"])
				in_port = true
				break
	var bought := false
	if new_fleet or not in_port:
		bought = _apply(Commands.FoundFleet.new(current_port_id, ship_type))
		if bought:
			selected_fleet_id = str(world.fleets[world.fleets.size() - 1]["id"])
			status.say(GameText.ui("%s is in port.") % str(world.fleet_by_id(selected_fleet_id).get("name", "")))
	else:
		bought = _apply(Commands.BuyShip.new(selected_fleet_id, current_port_id, ship_type))
	# A refused purchase leaves the boards as they were.
	if not bought:
		return
	# 0xc8dec: the bought hull comes in with moveship.wav (0xcc700).
	voices.harbor_shot("moveship")
	harbor.selected_fleet = _fleet_in_port(current_port_id)
	# Seen on the real game: the bought hull's own board follows.
	harbor.selected_ship = (world.fleet_by_id(harbor.selected_fleet).get("ships", []) as Array).size() - 1
	harbor._signature = ""
	if screen == Screen.HARBOR:
		harbor.refresh(world, current_port_id)
	# The yard board no longer offers the hull it sold.
	if _yard_open:
		_show_yard()


func _ask_end_of_turn() -> void:
	world.paused = true
	_step_bank = 0.0
	world.reports.push_front(world.said({"title": "End of turn", "body": ["text", "INFO", "Zugende"], "end_turn": true}))
	_present_report()


## 0x985c6: a press on the wheel runs FUN_00099e50 first, so the boards close (seen in DOSBox
## 2026-11-17: the fleet card goes as the clock starts).
func _on_wheel() -> void:
	# 1.3 0xc0775: the bar's wheel (widget 0x362724, callback 0xc0770) clicks, closes the boards and
	# starts or stops the clock.
	voices.play("click")
	if screen == Screen.CHART:
		_close_boards()
	_apply(Commands.SetTimeScale.new(not world.paused, world.run_speed))


func step_seconds() -> float:
	return maxf(float(world.run_speed) * ROUND_SECONDS / Balance.SLOWEST_SPEED, FASTEST_ROUND) / Balance.ROUND_STEPS


func _on_speed_up() -> void:
	_apply(Commands.SetTimeScale.new(world.paused, maxi(world.run_speed - Balance.SPEED_STEP, 0)))


func _on_speed_down() -> void:
	_apply(Commands.SetTimeScale.new(world.paused, mini(world.run_speed + Balance.SPEED_STEP, Balance.SLOWEST_SPEED)))


func _on_fleet_renamed(fleet_id: String, fleet_name: String) -> bool:
	var fleet := world.fleet_by_id(fleet_id)
	if fleet.is_empty() or fleet_name.strip_edges() == str(fleet.get("name", "")):
		return true
	return _apply(Commands.RenameFleet.new(fleet_id, fleet_name))


## 1.3 0x6f830 through the name box (Commands.RenameShip, so online play carries it).
func _on_ship_renamed(fleet_id: String, ship_index: int, ship_name: String) -> bool:
	var ships: Array = world.fleet_by_id(fleet_id).get("ships", [])
	if ship_index >= 0 and ship_index < ships.size() and ship_name.strip_edges() == str((ships[ship_index] as Dictionary).get("name", "")):
		return true
	return _apply(Commands.RenameShip.new(fleet_id, ship_index, ship_name))


## The harbor's board name (1.3 0xcd7f0, 0xcd840): the name taken, then the click after the box
## (0xcd81a, 0xcd882). Under two letters the [KurzerName] box comes first and its own close click
## stands for that one.
func _on_harbor_renamed(fleet_id: String, ship_index: int, new_name: String) -> void:
	var taken := _on_fleet_renamed(fleet_id, new_name) if ship_index < 0 else _on_ship_renamed(fleet_id, ship_index, new_name)
	if taken:
		voices.play("click")
	harbor._signature = ""
	harbor.refresh.call_deferred(world, current_port_id)


## The bar's Hauptmenue (PCOMMS frame 0). 1.3 0xc04eb: the chart's boards close first (0xc2570
## calls 0xc1560), then the menu opens (0xe0240).
func _on_maps_button() -> void:
	if _menu_barred():
		return
	# 0xc04ed: the clock stops (0xc1320 with 0) and stays stopped after the menu; 0xc04ff clicks
	# (0x9d900).
	world.paused = true
	voices.play("click")
	_close_boards()
	_show_start_menu()


## A battle under way cannot be left for the menu.
func _menu_barred() -> bool:
	return _battle_intro.visible or _sea_battle.visible or _battle_results.visible or world.prize_fleet_id != ""


## The language the screens were last named in.
var _language_shown := ""


## The language switched on the Innstillinger board (or put back by its cross): the chart's nations
## and goods named again (World.apply_names), and every screen drawn again. Labels and buttons
## translate themselves (GameText.set_language); what a screen wrote from the tables as it was
## built (GameText.keep) is written again here, and the rest when the screen next fills itself.
func _follow_language() -> void:
	if _language_shown == GameText.language:
		return
	_language_shown = GameText.language
	for chart: Dictionary in _charts:
		if str(chart.get("id", "")) == world.chart_id:
			world.apply_names(chart)
	GameText.say_again(self)
	_redraw_all(self)


func _redraw_all(node: Node) -> void:
	if node is CanvasItem:
		(node as CanvasItem).queue_redraw()
	for child in node.get_children():
		_redraw_all(child)


## FUN_0001a110.
func _show_start_menu() -> void:
	if _menu_barred():
		return
	if _start_menu == null:
		_start_menu = preload("res://src/view/ui/start_menu.gd").new()
		_start_menu.start_game.connect(_on_menu_start)
		_start_menu.new_game.connect(_on_menu_new_game)
		_start_menu.online_start.connect(_on_online_start)
		_watch_net()
		_start_menu.quit_game.connect(quit_game)
		_start_menu.save_game.connect(_on_menu_save)
		_start_menu.load_game.connect(_on_menu_load)
		_start_menu.online.resume_chosen.connect(_on_resume_chosen)
		_start_menu.online.resume_hosted.connect(_finish_resume)
		_start_menu.sound.changed.connect(func() -> void: voices.play("change"))
		_start_menu.options.changed.connect(func() -> void: voices.play("change"))
		_start_menu.options.changed.connect(_follow_language)
		_start_menu.options.closed.connect(_follow_language)
		_start_menu.board_changed.connect(func() -> void: voices.play("change"))
		_start_menu.hall.closed.connect(func() -> void: jukebox.request(Jukebox.START_MENU))
		_start_menu.hall_opened.connect(func() -> void: jukebox.request(Jukebox.HALL))
		_start_menu.credits_opened.connect(func() -> void: jukebox.request(Jukebox.CREDITS))
		_start_menu.credits_closed.connect(func() -> void: jukebox.request(Jukebox.START_MENU))
		_start_menu.film_done.connect(_on_film_done)
		_start_menu.first_tip.connect(_tip)
		# The in-game rows (1.3 0xe0080, 0xe0110).
		_start_menu.seat_left.connect(_on_seat_left)
		_start_menu.captain_named.connect(func(nation: int, text: String) -> void: _apply(Commands.NameCaptain.new(nation, text)))
		ui.add_child(_start_menu)
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_start_menu.scale = Vector2(fit, fit)
	_start_menu.position = (room - Vector2(640, 480) * fit) * 0.5
	ui.move_child(_start_menu, ui.get_child_count() - 1)
	_start_menu.game_world = world
	_start_menu.open(_charts, _game_running)
	jukebox.request(Jukebox.START_MENU)


func _on_menu_save(save_name: String) -> void:
	if _online:
		_start_menu.disk_result(_save_online(save_name))
		return
	_start_menu.disk_result(SaveGame.save(world, save_name))


func _on_menu_load(save_name: String) -> void:
	# An online game is left before another is loaded; a guest's world is not its own to replace.
	if _online:
		_start_menu.disk_result(GameText.ui("Leave the online game first."))
		return
	var error := SaveGame.load_game(world, _charts, save_name)
	var online := SaveGame.online_of(save_name) if error == "" else {}
	_start_menu.disk_result(error)
	if error != "":
		return
	if not online.is_empty():
		# An online game is not played on this machine alone: no game runs until it is hosted, by
		# address or by a new code as the player chooses on the online board (issue #38).
		_pending_online = online
		_game_running = false
		_start_menu.running = false
		_start_menu.fresh = false
		_start_menu.online.open_resume()
		return
	_start_menu.visible = false
	_on_menu_start()
	_after_load()


## The month's autosave (the remake's own). An online game is saved by its host only, with its seats.
func _autosave() -> void:
	if not _online:
		SaveGame.autosave(world)
	elif _net().is_host() and not world.game_over and world.pending_battles.is_empty():
		_save_online(SaveGame.AUTOSAVE)


## The host saves an online game (notes/multiplayer.md, step 6): its own world while it holds it,
## else the world as last handed over, which is the start of the turn being played elsewhere. The
## seats of the players at other machines go with it by name, and the password's hash.
func _save_online(save_name: String) -> String:
	var net := _net()
	if not net.is_host():
		return GameText.ui("Only the host can save an online game.")
	var state := {}
	if net.holder == 1 and not _waiting_online and not _battle_away and not _prize_away and not _prize_here:
		if world.prize_fleet_id != "" or _sea_battle.visible or _battle_results.visible:
			return GameText.ui("Finish the fleet transfer first.")
		state = SaveGame.state_of(world)
	else:
		state = SaveGame.state_from_bytes(net.kept)
	if state.is_empty():
		return GameText.ui("The game could not be saved.")
	state["online"] = {"seats": net.online_seats(), "ids": net.online_ids(), "password": net.password_hash}
	return SaveGame.write(state, save_name)


## A saved online game is hosted again on the online board's port. False when it cannot be.
func _host_again() -> bool:
	var net := _net()
	return net != null and net.host(_start_menu.online.my_name(), _start_menu.online.port) == OK


## A loaded online game waiting to be hosted again (_on_menu_load): its seats and password.
var _pending_online: Dictionary = {}


## The online board's choice for the loaded game: by address it is hosted and goes on at once; by
## code it goes on when the code comes (OnlineBoard.resume_hosted, _finish_resume).
func _on_resume_chosen(by_code: bool) -> void:
	var board: Control = _start_menu.online
	if _pending_online.is_empty():
		board.close()
		return
	if not by_code:
		if not _host_again():
			board.note = GameText.ui("Could not host on port %d.") % board.port
			board.queue_redraw()
			return
		board.visible = false
		_finish_resume()
		return
	if _net().host_code(_start_menu.online.my_name()) == ERR_UNCONFIGURED:
		board.note = "Play by code is not set up yet."
		board.queue_redraw()
		return
	board.await_code()


## The loaded online game is hosted: it runs, every other machine's seat waits for its player, and
## a code is given to the host to share, in a box (the code is new each time a game is hosted).
func _finish_resume() -> void:
	var online := _pending_online
	_pending_online = {}
	var net := _net()
	if online.is_empty() or net == null or not net.is_host():
		return
	_start_menu.visible = false
	_on_menu_start()
	_after_load()
	_resume_online(online)
	if net.code != "":
		world.reports.append(world.said({"title": ["ui", "Online game"], "body": ["ui", "Share the code: %s", NetLink.pretty_code(net.code)]}))
		_present_report()


## A saved online game goes on, hosted here (_host_again): every seat of another machine waits for
## its player (by id or name, and password, as a player who left does), and the turn is the saved world's:
## played here, or waited for.
func _resume_online(online: Dictionary) -> void:
	var net := _net()
	net.resume(SaveGame.to_bytes(world), online["seats"], world.human_nation, str(online.get("password", "")), world.seats, online.get("ids", {}))
	_online = true
	_end_told = false
	_mark_remote_seats()
	if not net.plays_here(world.human_nation):
		_waiting_online = true
		world.paused = true
		_step_bank = 0.0
		_show_waiting()


func _on_menu_new_game(settings: Dictionary) -> void:
	Seats.remote = []
	# Boards left up from the game before go without their closes, which would act on the new one.
	for board in [_treaty_board, _missions]:
		if board != null:
			board.visible = false
	world.new_game(_charts[int(settings["map"])], settings)
	# The new game's first month has its Chronik. Continue from the in-game menu does not reopen the
	# month's: 1.3 shows it at the human's round start (0xaa736, 0xaa84f), not on the way back to
	# the chart (issue #37).
	_chronicle_month = -1
	current_port_id = str(world.ports[0]["id"]) if not world.ports.is_empty() else ""
	for port in world.ports:
		if str(port["owner"]) == "player":
			current_port_id = str(port["id"])
			break
	selected_fleet_id = str(world.fleets[0]["id"]) if not world.fleets.is_empty() else ""
	SoundOptions.load_options(world.options)
	_prefetch_game()


# --- Online play (notes/multiplayer.md, step 4) ------------------------------------------------

## The link to use; the autoload Net unless a test gives its own.
var net_link: NetLink


func _net() -> NetLink:
	return net_link if net_link != null else get_node_or_null("/root/Net") as NetLink


func _watch_net() -> void:
	var net := _net()
	if net == null or net.turn_arrived.is_connected(_on_turn_arrived):
		return
	net.turn_arrived.connect(_on_turn_arrived)
	net.world_arrived.connect(_on_world_arrived)
	net.turn_moved.connect(func(_nation: int) -> void: _show_waiting())
	net.game_started.connect(_on_online_started)
	net.left.connect(_on_online_left)
	net.battle_opened.connect(_on_battle_opened)
	net.battle_state.connect(_on_battle_state)
	net.battle_back.connect(_on_battle_back)
	net.battle_over.connect(_on_battle_over)
	net.game_ended.connect(_on_game_ended)
	net.refused.connect(func(text: String) -> void:
		if _online:
			_show_flash(text))
	net.player_away.connect(func(player_name: String) -> void:
		if _online:
			_show_flash(GameText.ui("%s left the game. Their seat waits for them.") % _called(player_name)))
	net.player_back.connect(func(player_name: String) -> void:
		if _online:
			_show_flash(GameText.ui("%s is back.") % _called(player_name)))
	net.player_gone.connect(func(player_name: String) -> void:
		if _online:
			_show_flash(GameText.ui("%s left the game.") % _called(player_name)))
	net.knocked_out.connect(_on_knocked_out)
	net.prize_lent.connect(_on_prize_lent)
	net.prize_back.connect(_on_prize_back)


## Host: the lobby's tick with every online nation taken. The online rows become human seats,
## named by their players, the world is made here, and the first seat's player gets it.
func _on_online_start(settings: Dictionary) -> void:
	var net := _net()
	var seats: Array = (settings.get("seats", []) as Array) + (settings.get("online", []) as Array)
	seats.sort()
	settings["seats"] = seats
	settings["human"] = int(seats[0])
	var names: Dictionary = settings.get("names", {})
	for nation in settings.get("online", []):
		var peer := net.peer_of(int(nation))
		if net.players.has(peer) and str(net.players[peer]["name"]) != "":
			names[int(nation)] = str(net.players[peer]["name"])
	settings["names"] = names
	_start_menu.board_open = false
	_start_menu.online.visible = false
	_start_menu.fresh = true
	_start_menu.visible = false
	_on_menu_new_game(settings)
	_online = true
	_end_told = false
	_mark_remote_seats()
	net.start_game(world.seats)
	# Everyone gets the world at the start, so the waiting machines can show the flag screen.
	net.share_world(SaveGame.to_bytes(world))
	_on_menu_start()
	if not net.plays_here(world.human_nation):
		_send_turn()


## Client: the host started; the lobby closes and the board waits for the world.
func _on_online_started() -> void:
	_online = true
	_end_told = false
	_start_menu.board_open = false
	_start_menu.online.visible = false
	_start_menu.message = "Waiting for the other players."
	_start_menu.queue_redraw()


## The menu's row given to the computer (1.3 0xe0080, Commands.LeaveSeat). Online it is the host's
## row of a player who is away (issue #4): _give_away.
func _on_seat_left(nation: int) -> void:
	if _online:
		_give_away(nation)
	else:
		_apply(Commands.LeaveSeat.new(nation))


## Host (issue #4, notes/multiplayer.md "Decided (2026-12-19, issue #4)"): the nation of a player
## who is away goes to the computer, and its seat waits no more (NetLink.give_away). The link judges
## it again here, as the player may have come back while the menu was open. The world is the host's
## then (NetLink.give_away_problem): held here, its nation parked, which leaves at once; or waiting
## here (`kept`, newer than this machine's world), and when it waits for this very nation that nation
## is in the chair: it leaves as the chair's human leaves the hot seat (World.seat_leaving), the rest
## of its round the computer's as the menu closes (_on_menu_start, World.leave_chair), the computers'
## rounds after it, and the next human sits down or gets the world (_hand_over). What waited for its player to read goes unread.
func _give_away(nation: int) -> void:
	var net := _net()
	var problem := net.give_away_problem(nation)
	if problem != "":
		_refuse(problem)
		return
	var waiting := net.holder == 0
	var err := SaveGame.apply_bytes(world, _charts, net.kept) if waiting else ""
	if err == "":
		err = Commands.LeaveSeat.give(world, nation)
	if err != "":
		_refuse(err)
		return
	var in_chair := waiting and world.seat_leaving == nation
	if in_chair:
		world.reports.clear()
	net.give_away(nation, SaveGame.to_bytes(world))
	_mark_remote_seats()
	_seats_told = world.seats.duplicate()
	if in_chair:
		# The world is this machine's now: the flag screen's wait ends, and the round with the menu.
		_waiting_online = false
		if _round_flags != null:
			_round_flags.visible = false


## The nations played at other machines (Seats.remote), from the world's seats.
func _mark_remote_seats() -> void:
	var net := _net()
	Seats.remote = []
	for nation in world.seats:
		if not net.plays_here(int(nation)):
			Seats.remote.append(int(nation))


## This machine's player was knocked out in their own turn (World._round_end, Seats.drop_active), and
## the human seated in their place plays at another machine: the world goes on to them at once, with
## the rest of the news, which is theirs now as in the hot seat; the loss box stays here, over the
## flag screen, as for a knock-out seen elsewhere (_on_knocked_out).
func _pass_on_seat() -> void:
	var lost: Array = world.reports.filter(func(report: Dictionary) -> bool: return report.has("lost"))
	world.reports = world.reports.filter(func(report: Dictionary) -> bool: return not report.has("lost"))
	_report.visible = false
	_send_turn()
	world.reports = lost
	if not lost.is_empty():
		_present_report()
	else:
		_report_dim.visible = false


## The holder: the world's seats as they stand go to the host (NetLink.report_seats).
func _tell_seats() -> void:
	_seats_told = world.seats.duplicate()
	_net().report_seats(_seats_told)


## The human in the chair last told to the other machines (_tell_chair).
var _chair_told := -1


## Online, on the machine that holds the world: a seat of its own took the chair with no hand-over
## (a second human here, the host's own seat after a give-away, a loss in the chair), so the waiting
## machines' flag screens are told (NetLink.show_turn; issue #37). The link takes it only from the
## holder, for a seat it plays.
func _tell_chair() -> void:
	if _waiting_online:
		# The world is elsewhere: whoever sits down here next is told again.
		_chair_told = -1
		return
	if not _online or not _game_running or world.human_nation == _chair_told:
		return
	_chair_told = world.human_nation
	_net().show_turn(world.human_nation)


## The world leaves this machine for the next player; this one waits.
func _send_turn() -> void:
	var net := _net()
	_seats_told = world.seats.duplicate()
	_waiting_online = true
	world.paused = true
	_step_bank = 0.0
	net.pass_world(SaveGame.to_bytes(world), world.human_nation, world.seats)
	_show_waiting()


## The world comes back to this machine for its player's turn.
func _on_turn_arrived(bytes: PackedByteArray) -> void:
	var err := SaveGame.apply_bytes(world, _charts, bytes)
	if err != "":
		_net().leave(err)
		return
	if _results_elsewhere:
		# The results of the other side's battle were still up: the turn comes first.
		_results_elsewhere = false
		_battle_results.visible = false
		_sea_battle.visible = false
	_waiting_online = false
	_mark_remote_seats()
	if not _game_running:
		_start_menu.visible = false
		_start_menu.fresh = true
		_on_menu_start()
	_begin_seat()


## The world at the start of an online game, for a machine whose player is not first: the
## chart opens behind the flag screen, which waits for the turn.
func _on_world_arrived(bytes: PackedByteArray) -> void:
	if not _online or (_game_running and not _waiting_online):
		return
	if SaveGame.apply_bytes(world, _charts, bytes) != "":
		return
	_mark_remote_seats()
	if not _game_running:
		_game_running = true
		_start_menu.visible = false
		_start_menu.fresh = true
		_show_chart()
	_waiting_online = true
	world.paused = true
	_show_waiting()


## PLAYER_CHANGE_SCREEN while another machine plays: the flag of the nation whose turn it is,
## live, as it stands for a computer's round (the flag screen's own waiting).
func _show_waiting() -> void:
	if not _waiting_online:
		return
	var net := _net()
	var nation := net.shown_nation if net.shown_nation >= 0 else world.human_nation
	if _round_flags == null or not _round_flags.visible or not _round_flags.live:
		_show_round_flags([], false, true)
	_round_flags.show_owner(Balance.NATION_IDS[clampi(nation, 0, 3)])
	# A box being read (the knock-out's, the other side's results) stays over the flag screen.
	if not _report.visible and not _battle_results.visible:
		ui.move_child(_round_flags, ui.get_child_count() - 1)
	# The turn of a player who left waits for them (step 6).
	if net.absent.has(nation):
		_show_flash(GameText.ui("Waiting for %s to come back.") % _called(str(net.absent[nation]), nation))


## A player as the boards name them: their name, else their nation's.
func _called(player_name: String, nation := -1) -> String:
	if player_name != "":
		return player_name
	return Balance.nation_names[nation] if nation >= 0 and nation < Balance.nation_names.size() else GameText.ui("A player")


## The online game ended on this machine: the host left, or we did.
func _on_online_left(reason: String) -> void:
	if not _online:
		return
	_online = false
	_waiting_online = false
	_battle_away = false
	_held_battles = []
	_forget_online()
	Seats.remote = []
	if _sea_battle.visible and _sea_battle.mirror:
		_sea_battle.visible = false
	if _round_flags != null:
		_round_flags.visible = false
	_game_running = false
	_show_start_menu()
	if _start_menu != null:
		_start_menu.message = reason
		_start_menu.queue_redraw()


# --- Battles fought at the host (notes/multiplayer.md, step 5) ---------------------------------

## A side of the battle is a human at another machine: the battle is fought at the host, where
## each human steers their own side from their own machine.
func _fought_elsewhere(entry: Dictionary) -> bool:
	var owners: Array = [str(entry.get("owner", "")), str(entry.get("target_owner", ""))]
	if entry.has("port"):
		owners.append(str((entry["port"] as Dictionary).get("owner", "")))
	for owner: String in owners:
		if owner != "" and owner != "player" and Seats.parked(world, owner) and not _net().plays_here(Balance.NATION_IDS.find(owner)):
			return true
	return false


## The holder sends the battle to the host with the world it is fought in, and the clock stands
## until the world comes back. The other battles waiting are kept by their ids.
func _send_battle(entry: Dictionary) -> void:
	_battle_entry = entry
	_battle_away = true
	world.pending_battles.erase(entry)
	_keep_held_battles()
	_report_dim.visible = false
	_net().battle_to_host(SaveGame.to_bytes(world), world.battle_ids(entry))


## The battles still waiting this round, kept by their ids while the world is away (a world on the
## wire keeps no battle); _restore_held_battles puts them back in the world that comes back.
func _keep_held_battles() -> void:
	_held_battles = []
	for report: Dictionary in world.reports:
		if report.get("battle", null) is Dictionary:
			var waiting: Dictionary = report.duplicate()
			waiting["battle"] = world.battle_ids(report["battle"])
			_held_battles.append(waiting)


## The battle at the host is shown here: on the holder's machine, and on a side's that waits (which
## takes the world it is fought in, to show it). The view follows the host's states and sends its
## orders there.
func _on_battle_opened(data: Dictionary) -> void:
	if not _online:
		return
	if not _battle_away:
		if not _waiting_online or SaveGame.apply_bytes(world, _charts, data["world"]) != "":
			return
		_mark_remote_seats()
		if _round_flags != null:
			_round_flags.visible = false
	var ids: Variant = data.get("ids", {})
	var entry := world.battle_from_ids(ids)
	var mirror := BattleSim.mirror(world, data["battle"])
	var side := int(data.get("side", -1))
	_report_dim.visible = false
	_sea_battle.submit = func(command: Object) -> String:
		_net().battle_order(Commands.to_wire(command))
		return ""
	_sea_battle.pace = func(level: int) -> void: _net().battle_pace(level, _pace_hold)
	_pace_hold = false
	_sea_battle.open(world, mirror, entry, side if side == 0 or side == 1 else -1)
	_sea_battle.move_to_front()
	_place_sea_battle()
	jukebox.request(Jukebox.BATTLE)
	_tip("Festungsangriff1" if mirror.port_battle else "Seegefecht1")


func _on_battle_state(state: Dictionary) -> void:
	if _online and _sea_battle.visible and _sea_battle.mirror:
		_sea_battle.battle.follow(state)
		# One speed for every machine that shows the battle (BattleHost.pace).
		_sea_battle.speed = clampi(int(state.get("speed", _sea_battle.speed)), 0, _sea_battle.SPEED_LEVELS - 1)
		# The port's defender was chosen at the host (its owner's machine went): the choice closes.
		if _sea_battle.battle.guard_chosen and not _sea_battle.guards.is_empty():
			_sea_battle.guards.clear()


## Holds the host's battle while this machine's first help is up, or lets it go (BattleHost.holds).
func _hold_host_battle(hold: bool) -> void:
	if hold == _pace_hold:
		return
	_pace_hold = hold
	_net().battle_pace(-1, hold)


## The holder: the battle is over at the host and the world comes back with its outcome. The results
## and the prize follow as after any battle (_on_results_closed).
func _on_battle_back(bytes: PackedByteArray, data: Dictionary) -> void:
	if not _battle_away:
		return
	_battle_away = false
	var err := SaveGame.apply_bytes(world, _charts, bytes)
	if err != "":
		_net().leave(err)
		return
	_mark_remote_seats()
	_restore_held_battles()
	var ids: Variant = data.get("ids", {})
	var entry := world.battle_from_ids(ids)
	if entry.is_empty() and ids is Dictionary:
		entry = (ids as Dictionary).duplicate()
	_battle_entry = entry
	# A world on the wire keeps no open prize (SaveGame.apply_state); it is put back, the holder's or
	# a winner's at another machine (lent the world for it when the results close).
	BattleOutcome.reopen_prize(world, str(data.get("prize", "")))
	var battle: BattleSim = _sea_battle.battle
	if battle == null or not _sea_battle.visible:
		battle = BattleSim.mirror(world, {})
	if data.get("final", null) is Dictionary:
		battle.follow(data["final"])
	jukebox.request(Jukebox.RESULTS)
	_battle_results.open(world, battle, entry)
	_place_battle_results()


## The battles that waited behind the one fought at the host, back in the world that came back.
func _restore_held_battles() -> void:
	var waiting: Array = []
	for report: Dictionary in _held_battles:
		var entry := world.battle_from_ids(report["battle"])
		if entry.is_empty():
			continue
		report["battle"] = entry
		world.pending_battles.append(entry)
		waiting.append(report)
	world.reports = waiting + world.reports
	_held_battles = []


## A side's machine (or the holder's, when the battle could not be fought): the battle is over.
func _on_battle_over(data: Dictionary) -> void:
	if not _online:
		return
	var battle: BattleSim = _sea_battle.battle if _sea_battle.visible and _sea_battle.mirror else null
	if battle != null and data.get("final", null) is Dictionary:
		battle.follow(data["final"])
	var side: int = _sea_battle.human_side
	_pace_hold = false
	if battle != null and not bool(data.get("abandoned", false)) and not _battle_away and (side == 0 or side == 1):
		# The side's own results screen, as the holder's (FUN_0002bc40), spoken for this side; the
		# prize and the world stay with the holder. It closes back to the flag screen.
		_results_elsewhere = true
		jukebox.request(Jukebox.RESULTS)
		_battle_results.open(world, battle, _sea_battle.entry, battle.attacker if side == 0 else battle.defender)
		_place_battle_results()
		_battle_results.move_to_front()
		return
	_sea_battle.visible = false
	var said := "The battle was broken off."
	if battle != null and not bool(data.get("abandoned", false)):
		if battle.result == BattleSim.TRUCE:
			said = "The battle ended in a truce."
		elif (battle.result == BattleSim.ATTACKER_WON and side == 0) or (battle.result == BattleSim.DEFENDER_WON and side == 1):
			said = "The battle is won."
		elif (battle.result == BattleSim.ATTACKER_WON and side == 1) or (battle.result == BattleSim.DEFENDER_WON and side == 0):
			said = "The battle is lost."
		else:
			said = "The battle is over."
	_show_flash(GameText.ui(said))
	if _battle_away:
		# Not fought: the holder's turn goes on without it.
		_battle_away = false
		_held_battles = []
		_battle_entry = {}
		_after_battle()
	elif _waiting_online:
		_show_waiting()


# --- A prize won at another machine (1.3 0xaeaa0) -------------------------------------------------

## The holder: the prize of a battle fought at the host was won by a player at another machine. The
## world goes there for the transfer, as the hot seat lends the chair, and comes back after
## (_on_prize_back); the clock stands meanwhile. With nobody there to take it, the prize is shared out
## here as after a fight fought unseen (BattleOutcome.close_prize fills the winner's places).
func _lend_prize(owner: String) -> void:
	_keep_held_battles()
	if _net().lend_prize(SaveGame.to_bytes(world), Balance.NATION_IDS.find(owner), world.prize_fleet_id):
		_prize_away = true
		world.paused = true
		_step_bank = 0.0
		return
	_held_battles = []
	session.submit(Commands.ClosePrize.new())
	_battle_over()


## A waiting machine: the world is lent for this machine's player's prize. They take the chair for
## the transfer (Seats.sit, lent), as a hot-seat human not in the chair does.
func _on_prize_lent(bytes: PackedByteArray, prize_id: String) -> void:
	if _results_elsewhere and _online and _waiting_online:
		_prize_waiting = [bytes, prize_id]
		return
	if not _online or not _waiting_online or SaveGame.apply_bytes(world, _charts, bytes) != "" \
			or not BattleOutcome.reopen_prize(world, prize_id) or BattleOutcome.prize_holder(world) == "":
		# Not this machine's to take now: the holder shares it out itself.
		world.prize_fleet_id = ""
		_net().return_prize(PackedByteArray())
		return
	_mark_remote_seats()
	_prize_seat = world.seat
	Seats.sit(world, world.seats.find(Balance.NATION_IDS.find(BattleOutcome.prize_holder(world))), true)
	world.prize_fleet_id = prize_id
	_waiting_online = false
	_prize_here = true
	if _round_flags != null:
		_round_flags.visible = false
	var prize := world.fleet_by_id(prize_id)
	jukebox.request(Jukebox.RESULTS)
	_report_dim.visible = false
	_open_modal()
	_transfer_open = true
	_market.show_prize(world, str(prize["winner_id"]), prize_id)


## The lent transfer is done (ClosePrize): the chair goes back to the holder's seat and the world
## back to the holder; this machine waits again.
func _give_prize_back() -> void:
	_prize_here = false
	Seats.sit(world, _prize_seat, true)
	_prize_seat = -1
	_net().return_prize(SaveGame.to_bytes(world))
	_waiting_online = true
	world.paused = true
	_step_bank = 0.0
	_show_waiting()


## The holder: the world is back from the prize's transfer, or did not go (empty), and the turn goes
## on after the battle.
func _on_prize_back(bytes: PackedByteArray) -> void:
	if not _prize_away:
		return
	_prize_away = false
	if bytes.is_empty():
		_held_battles = []
		session.submit(Commands.ClosePrize.new())
		_battle_over()
		return
	var err := SaveGame.apply_bytes(world, _charts, bytes)
	if err != "":
		_net().leave(err)
		return
	_mark_remote_seats()
	_restore_held_battles()
	_battle_over()


## What one online game leaves on this machine's screens, cleared as it ends here.
func _forget_online() -> void:
	_prize_away = false
	_prize_waiting = []
	_pace_hold = false
	if _prize_here:
		_prize_here = false
		_prize_seat = -1
		_transfer_open = false
		_market.visible = false
		_dimmer.visible = false
	if _results_elsewhere:
		_results_elsewhere = false
		_battle_results.visible = false


# --- Knocked out (notes/multiplayer.md, step 6) ----------------------------------------------------

## This machine's player was knocked out during another machine's turn (NetLink.knock_out): the
## human's loss box (1.3's round end, 1.0 FUN_000c73b0: [TitleLooser], [TextLooser]) over the flag
## screen. They may watch on to the end, or leave; no seat waits for them.
func _on_knocked_out(nation: int) -> void:
	if not _online:
		return
	var net := _net()
	# The captain's name as the world keeps it (the player's name from the lobby), else the player's.
	var who := _called(str((net.players.get(net.my_id(), {}) as Dictionary).get("name", "")), nation)
	var captain := world.captain if nation == world.human_nation else ""
	if nation != world.human_nation and nation >= 0 and nation < 4:
		captain = str((world.nations.get(Balance.NATION_IDS[nation], {}) as Dictionary).get("captain", ""))
	if captain != "":
		who = captain
	world.reports = [world.said({"title": ["news", "TitleLooser", who], "body": ["news", "TextLooser"]})]
	_present_report()


# --- The end of an online game ------------------------------------------------------------------

## The holder: the game is over here, and every other machine is told, with the winner's nation.
func _tell_end() -> void:
	_end_told = true
	var winner := -1
	if world.winner == "player":
		winner = world.human_nation
	elif world.winner != "":
		winner = Balance.NATION_IDS.find(world.winner)
	var net := _net()
	# The link closes after the end; that is no leaving to tell of.
	_online = false
	net.end_game(SaveGame.to_bytes(world), winner)


## Another machine's game ended: the world as it ended, and the end in this machine's own words: its
## player's win, or another's (the remake's own line, as the original had no network play).
func _on_game_ended(bytes: PackedByteArray, winner: int) -> void:
	if not _online:
		return
	var won_here := winner >= 0 and _net().plays_here(winner)
	_online = false
	_end_told = true
	_waiting_online = false
	_battle_away = false
	_held_battles = []
	_forget_online()
	Seats.remote = []
	for board in [_round_flags, _sea_battle, _battle_results, _battle_intro]:
		if board != null:
			board.visible = false
	if SaveGame.apply_bytes(world, _charts, bytes) != "":
		_game_running = false
		_show_start_menu()
		return
	if not _game_running:
		_game_running = true
		_start_menu.visible = false
		_show_chart()
	world.rounds_open = false
	world.seat_due = false
	_flags_left = []
	world.paused = true
	world.game_over = true
	world.reports = [_end_report(winner, won_here)]
	world.winner = "player" if won_here else (Balance.NATION_IDS[winner] if winner >= 0 else "")
	_present_report()


## The box that ends an online game on a machine that did not hold the world.
func _end_report(winner: int, won_here: bool) -> Dictionary:
	if winner < 0 or winner > 3:
		return {"title": GameText.ui("The game is over."), "body": GameText.ui("Nobody has won."), "song": 25}
	var owner := "player" if winner == world.human_nation else Balance.NATION_IDS[winner]
	var who := world.captain if owner == "player" else str((world.nations.get(owner, {}) as Dictionary).get("captain", Balance.nation_names[winner]))
	if won_here:
		return world.said({"title": ["news", "TitleWinner", who], "body": ["news", world._win_key()], "song": 35, "win_film": ["winworld", "winharbr", "winfortu"][clampi(world.goal, 0, 2)]})
	return world.said({"title": ["news", "TitleWinner", who], "body": ["ui", "%s has reached the goal of the game. You have lost.", who], "song": 25})


func _on_menu_start() -> void:
	_game_running = true
	# The menu gave the chair's nation to the computer (Commands.LeaveSeat): the rest of its round is
	# the computer's, behind its flag as a round's end brings the computers' (World.leave_chair), and
	# the next human's round starts as the cursor reaches them.
	if world.seat_leaving == world.human_nation and not world.rounds_open and not world.seat_due:
		var leaving := world.human_nation
		world.leave_chair()
		if world.human_nation != leaving:
			_seat_view()
		if world.rounds_open:
			_turn_ended = false
			world.paused = true
			_step_bank = 0.0
			if not world.spread_rounds:
				_flags_left = round_owners()
				_next_flags()
	# "Grafikk" switched on the start menu: the boards' pictures in the look now on.
	if _shared_look != int(GraphicsOptions.scenes):
		_shared_look = int(GraphicsOptions.scenes)
		Style.prefetch_folders(PREFETCH_FOLDERS + PREFETCH_LATER)
	_prefetch_game()
	jukebox.stop()
	_show_chart()
	_tip("Spielbeginn1")


func _on_map_chosen(map_id: String) -> void:
	for each_chart in _charts:
		if str(each_chart["id"]) != map_id:
			continue
		world.apply_chart(each_chart)
		if not world.ports.is_empty():
			current_port_id = str(world.ports[0]["id"])
		_show_chart()
		return


func _load_charts() -> void:
	var text := FileAccess.get_file_as_string("res://src/data/worlds.json")
	var data = JSON.parse_string(text)
	if typeof(data) == TYPE_DICTIONARY:
		_charts = data.get("maps", [])


## The door widgets' key 0x1b, one step out: an open board, the town, then the harbor.
## The doors click as they are taken, by the edge or Escape: the harbor's 0xcaf01, the kontor's
## 0x11062e and the transfer's 0xae9c5 (the market's own door buttons click themselves,
## Market.door_clicks). The town's door (widget +1, 1.3 0x11393f) leaves without one; its
## 0x113514 and 0x11374f are the site panel's (Plots).
func _on_back() -> void:
	if (_market.visible and _market.door_clicks) or (not _market.visible and screen == Screen.HARBOR):
		voices.play("click")
	if _market.visible:
		_market.closed.emit()
	elif screen == Screen.PLOTS:
		_show_harbor(current_port_id)
	else:
		_show_chart()


func _on_captain(captain_name: String) -> void:
	if captain_name.strip_edges() != world.captain:
		_apply(Commands.SetCaptain.new(captain_name))
	# Refused or not, the bar shows the name the game keeps.
	bar.set_title(world.captain)


func _show_chart() -> void:
	var entering := screen != Screen.CHART
	# 0xa1636: back on the chart from a harbor.
	if screen == Screen.HARBOR:
		_tip("Worldmapagain")
	screen = Screen.CHART
	# Back from a port or a battle, whose pictures may have cost some boards theirs (Style.BOARD):
	# those decode again now, off the main thread, and the places left behind go for them.
	if _game_running:
		Style.prefetch_folders(PREFETCH_FOLDERS + PREFETCH_LATER)
	_close_modal()
	_port_card.visible = false
	chart.visible = true
	harbor.set_active(false)
	plots.set_active(false)
	bar.show_chart(world.captain)
	# 0xc23e0, the chart's set-up, sets every own fleet's sighting step to 0x40 (0xc2533..0xc254d).
	# It runs as the chart comes back from another screen, not for a board opened on it (the
	# options board's opener calls _show_chart too).
	if entering:
		_own_sightings.clear()


func _show_harbor(port_id: String) -> void:
	# Back from the town the harbor is as it was left, its chosen fleet (or none) with it.
	var back := screen == Screen.PLOTS and port_id == current_port_id
	var kept: bool = back and (harbor.selected_fleet == "" or str(world.fleet_by_id(harbor.selected_fleet).get("port_id", "")) == port_id)
	# Another harbor starts without the last one's fort board or marked ship.
	if port_id != current_port_id or screen == Screen.CHART:
		harbor.fort_open = false
		harbor.selected_ship = -1
	screen = Screen.HARBOR
	current_port_id = port_id
	_close_modal()
	_close_chart_boards()
	chart.visible = false
	harbor.set_active(true)
	plots.set_active(false)
	if not kept:
		harbor.selected_fleet = _fleet_in_port(port_id)
	# The harbor's fleet is the chosen one, so the kontor and the boards act on what is shown.
	if harbor.selected_fleet != "":
		selected_fleet_id = harbor.selected_fleet
	harbor._signature = ""
	var port := world.port_by_id(port_id)
	bar.show_place(str(port.get("name", "Port")), "Chart")
	voices.play("knock")
	# 0x4fd9a: the first harbor, and the first foreign one.
	_tip("Heimathafen1")
	if str(port.get("owner", "")) != "player":
		_tip("HafenAnlaufen4")
	elif not world.fleets.is_empty():
		_tip("Heimathafen1b")


## The fleet the open kontor shows as the clock runs: the one it opened on, or none for the fort's
## kontor; a fleet that has sailed gives way to one still in port.
func _office_fleet() -> String:
	if selected_fleet_id == "":
		return ""
	if str(world.fleet_by_id(selected_fleet_id).get("port_id", "")) != current_port_id:
		return _fleet_in_port(current_port_id)
	return selected_fleet_id


## A board's town (1.3 0xf38b0) or fort (0xf2d70) on its picture opens the harbor (0xcb430). The
## harbor's fleet is the board's when it is the player's and berthed here (0xf2fb4..0xf2fe7), else
## none: a port's board holds no fleet (0xf28f4), and one lying off the port gives a fleet with no
## ships (0xf2ff1). The fort's click on a port's board passes flag 1, the rest 0 (0xf307a..0xf30ac,
## 0xf3bfb), and the harbor's build (0xc7020, 0xc716a..0xc718e) then opens the fort board when that
## fleet has no ships, the port is the player's and its fort stands (0x128d0); with a fleet it
## chooses that fleet (0xc758b..0xc75c3). Seen on the real game 2026-12-20 at London: the fort goes
## in on the fort board, the town on the bare harbor.
func _enter_from_board(port_id: String, fleet_id: String, fort: bool) -> void:
	var fleet := world.fleet_by_id(fleet_id) if fleet_id != "" else {}
	var berthed := not fleet.is_empty() and World.is_berthed(fleet) and str(fleet.get("port_id", "")) == port_id
	# _show_harbor chooses a fleet in port and makes it the chart's; this entry chooses none, so
	# the chart's choice stays what it was.
	var chosen := selected_fleet_id
	_show_harbor(port_id)
	var port := world.port_by_id(port_id)
	harbor.selected_fleet = fleet_id if berthed else ""
	harbor.selected_ship = -1
	harbor.fort_open = fort and not berthed and str(port.get("owner", "")) == "player" and BattleSim.fort_stands(port)
	selected_fleet_id = fleet_id if berthed else chosen
	harbor._signature = ""


func _show_plots() -> void:
	screen = Screen.PLOTS
	_close_modal()
	_close_chart_boards()
	chart.visible = false
	harbor.set_active(false)
	plots.set_active(true)
	plots._signature = ""
	bar.show_place(GameText.text("MAIN", "Makler"), "Harbor")
	# 0x7f147: the first town, and the first foreign one.
	_tip("MaklerAufruf1")
	if str(world.port_by_id(current_port_id).get("owner", "")) != "player":
		_tip("HafenAnlaufen5")


## The player's attack on a port (FUN_00026390 from 0xa2fc3): the chosen fleet must lie at
## the port. The pre-battle screen and the visible battle follow.
func _show_port_battle(port_id: String) -> void:
	# The refusals here pass silently, as the attack was never offered (Commands.AttackPort); the
	# remake's status line still says why.
	var refused := session.submit(Commands.AttackPort.new(selected_fleet_id, port_id))
	if refused != "":
		status.say(GameText.ui(refused))
		return
	_port_card.visible = false
	_present_report()


## A full-screen board (kontor, yard, transfer, book, fleet and port lists) shuts the chart's boards
## first: the original keeps one board up (0x9ae04, FUN_00099e50), and a fleet card left over the
## kontor took its clicks.
func _open_modal() -> void:
	_close_chart_boards()
	_dimmer.visible = true
	_market.visible = true


## `sink_first`: the player's own close of the transfer, whose wrecks go down before it closes
## (Market.sink_wrecks); the closes the game makes (a load, a new turn, another screen) do not wait.
func _close_modal(sink_first := false) -> void:
	# [Transout]: seen on the real game, what is left on the clipboard is not lost unasked; 1.3
	# asks too when a wreck still holds something (0xaeedf..0xaef6f).
	if _transfer_open and (not world.clipboard.is_empty() or _market.wreck_holds_value(world)) and not _leaving_clipboard:
		var room := get_viewport().get_visible_rect().size
		var fit := minf(room.x / 640.0, room.y / 480.0)
		_clip_box.scale = Vector2(fit, fit)
		_clip_box.position = (room - Vector2(640, 480) * fit) * 0.5
		_clip_box.ask(GameText.text("INFO", "Transout"))
		return
	# The answer to [Transout] stands while the wrecks go down (_leaving_clipboard).
	if sink_first and _transfer_open and not _wrecks_sinking:
		var wrecks: int = _market.sink_wrecks(world)
		for _wreck in wrecks:
			voices.harbor_shot("sink")
		# The closing loop (0xaefe0) waits while any slot still sinks (0xade20), a ship just
		# scuttled too.
		if _market.sinking():
			_wrecks_sinking = true
			return
	_leaving_clipboard = false
	var sunk := _wrecks_sinking
	_wrecks_sinking = false
	_market.stop_sinking()
	if _info_music:
		_info_music = false
		jukebox.stop()
	var prize_closed := false
	if _transfer_open:
		_transfer_open = false
		# 0xadcf0 with 1 in the closing loop (0xaeffe): a ship of either side at damage 100 sinks
		# with sink.wav before 0xdb580 scraps the wrecks (CloseTransfer, ClosePrize).
		if _transfer_wrecks() and not sunk:
			voices.harbor_shot("sink")
		# Both lose what is left on the clipboard (World.drop_clipboard).
		if world.prize_fleet_id != "":
			session.submit(Commands.ClosePrize.new())
			prize_closed = true
		else:
			var sides: Array = _market.transfer_fleet_ids()
			session.submit(Commands.CloseTransfer.new(str(sides[0]), str(sides[1])))
		harbor._signature = ""
		if screen == Screen.HARBOR:
			harbor.selected_fleet = _fleet_in_port(current_port_id)
			harbor.refresh(world, current_port_id)
	_yard_open = false
	_office_open = false
	if _treaty_board != null and _treaty_board.visible:
		_treaty_board.close()
	_dimmer.visible = false
	_market.visible = false
	# The book opened from the month's statement was left: the statement is there again
	# (1.3 0xfb930 puts the screen back and returns into the statement's loop, 0xdcc50).
	if _finance != null and _finance.under_book:
		_finance.come_back()
	# What was traded behind the harbor's boards shows on them now.
	if screen == Screen.HARBOR:
		harbor._signature = ""
		harbor.refresh(world, current_port_id)
	if prize_closed and _prize_here:
		_give_prize_back()
		return
	if prize_closed:
		_battle_over()
		return
	# 1.3 0xd5d70: after the treasure's board (and its transfer, 0x78410) the fleet's card opens
	# if none is up (0xf7430).
	var card_fleet := _card_after_transfer
	_card_after_transfer = ""
	if card_fleet == "":
		return
	if screen == Screen.CHART and not world.fleet_by_id(card_fleet).is_empty() \
			and not ((_fleet_card != null and _fleet_card.visible) or _port_card.visible):
		selected_fleet_id = card_fleet
		_show_fleet_card()
		chart.close_list()
	# The dispatcher goes on with the news held behind the treasure's board.
	if not world.reports.is_empty() and not _report.visible:
		_present_report()


func _build_overlay() -> void:
	_port_card = preload("res://src/view/map/port_card.gd").new()
	_port_card.visible = false
	_port_card.set_anchors_preset(Control.PRESET_TOP_LEFT)
	ui.add_child(_port_card)
	_treaty_board = preload("res://src/view/map/treaty_board.gd").new()
	_treaty_board.submit = _apply
	_treaty_board.clicked.connect(voices.play.bind("change"))
	_treaty_board.set_anchors_preset(Control.PRESET_TOP_LEFT)
	ui.add_child(_treaty_board)

	_dimmer = ColorRect.new()
	_dimmer.set_anchors_preset(Control.PRESET_FULL_RECT)
	_dimmer.color = Color(0, 0, 0, 0.35)
	_dimmer.visible = false
	_dimmer.gui_input.connect(func(_event: InputEvent) -> void: pass)
	ui.add_child(_dimmer)

	_market = preload("res://src/view/port/market.gd").new()
	_market.visible = false
	_market.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_market.offset_left = -300
	_market.offset_right = 300
	_market.offset_top = 110
	_market.grow_horizontal = Control.GROW_DIRECTION_BOTH
	ui.add_child(_market)


	_missions = preload("res://src/view/map/mission_board.gd").new()
	ui.add_child(_missions)
	_missions.accepted.connect(_accept_mission)
	_missions.refused.connect(_refuse_mission)
	_missions.stopped.connect(_stop_mission)
	_missions.closed.connect(_close_or_dismiss_mission)

	_report_dim = ColorRect.new()
	_report_dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_report_dim.color = Color(0, 0, 0, 0.45)
	_report_dim.visible = false
	_report_dim.gui_input.connect(_on_report_dim)
	ui.add_child(_report_dim)

	_report = PanelContainer.new()
	_report.visible = false
	_report.set_anchors_preset(Control.PRESET_CENTER)
	_report.offset_left = -260
	_report.offset_right = 260
	_report.offset_top = -140
	_report.offset_bottom = 140
	Style.panel(_report)
	ui.add_child(_report)
	_treaty_question = QuestionBox.new()
	_treaty_question.answered.connect(_on_treaty_answer)
	ui.add_child(_treaty_question)
	# FUN_00026db0, the pre-battle screen, 640 x 480 in the middle of the window.
	_battle_intro = preload("res://src/view/map/battle_intro.gd").new()
	_battle_intro.start.connect(_on_battle_start)
	ui.add_child(_battle_intro)
	_sea_battle = preload("res://src/view/battle/sea_battle.gd").new()
	# The battle's orders are commands (notes/multiplayer.md, step 5), checked against the battle on
	# the screen (World.live_battle).
	_sea_battle.submit = func(command: Object) -> String: return session.submit(command)
	_sea_battle.finished.connect(_on_battle_finished)
	# The battle's clicks (1.3 0x52894, 0x52f12) are the button click, gated by the clicks option.
	_sea_battle.noise.connect(func(sound_name: String) -> void:
		if sound_name == "click":
			voices.play("click")
		else:
			voices.effect(sound_name))
	_sea_battle.first_tip.connect(_tip)
	_sea_battle.speak.connect(func(event: String, owner_key: String, mood: int) -> void: voices.battle_line(event, owner_key, mood))
	ui.add_child(_sea_battle)
	_second_battle = preload("res://src/view/battle/sea_battle.gd").new()
	_second_battle.speak.connect(func(event: String, owner_key: String, mood: int) -> void: voices.battle_line(event, owner_key, mood))
	ui.add_child(_second_battle)
	_battle_results = preload("res://src/view/battle/battle_results.gd").new()
	_battle_results.closed.connect(_on_results_closed)
	ui.add_child(_battle_results)
	_news_box = NewsBox.new()
	_news_box.closed.connect(_on_news_closed)
	ui.add_child(_news_box)
	_ship_sheet = ShipSheet.new()
	ui.add_child(_ship_sheet)
	_warning = WarningBox.new()
	_warning.closed.connect(func() -> void:
		if _warning_report:
			_warning_report = false
			_dismiss_report())
	_sink_box = QuestionBox.new()
	_sink_box.answered.connect(func(yes: bool) -> void:
		var pending := _sinking
		if yes:
			_on_transfer(pending)
		_sinking = null)
	_clip_box = QuestionBox.new()
	_clip_box.answered.connect(func(yes: bool) -> void:
		if yes:
			_leaving_clipboard = true
			_close_modal(true))
	ui.add_child(_clip_box)
	ui.add_child(_sink_box)
	ui.add_child(_warning)
	var report_box := VBoxContainer.new()
	report_box.add_theme_constant_override("separation", 12)
	_report.add_child(report_box)
	_report_title = Label.new()
	_report_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	# The boards' titles are face 2 and their text face 0 (0xbd9e0, FUN_000bc730).
	Style.label_font(_report_title, 2)
	report_box.add_child(_report_title)
	_report_body = Label.new()
	_report_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_report_body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_report_body.custom_minimum_size = Vector2(230, 40)
	Style.label_font(_report_body, 0)
	report_box.add_child(_report_body)
	var carry_on := Button.new()
	carry_on.text = "Continue"
	carry_on.pressed.connect(_dismiss_report)
	Style.wood_button(carry_on)
	report_box.add_child(carry_on)


func _present_report() -> void:
	# A report that does not wait behind the small news board takes it down and comes first
	# (_reports_due); called with only small news behind it, the next of those comes.
	if _note_up():
		var past := _first_due_report()
		var coming: Dictionary = world.reports[past] if past >= 0 else {}
		_drop_note()
		if not coming.is_empty():
			for index in world.reports.size():
				if is_same(world.reports[index], coming):
					world.reports.remove_at(index)
					break
			world.reports.push_front(coming)
	# The small news held behind another chart board stay in the queue (0xc1b36, _notes_held); the
	# first report that does not wait comes, past the small news dropped as they come (_shed_notes).
	_shed_notes()
	var due := _first_due_report()
	if due < 0:
		if not world.reports.is_empty():
			_report.visible = false
			_report_dim.visible = false
		return
	if due > 0:
		world.reports.push_front(world.reports.pop_at(due))
	_give_seat_back()
	var report: Dictionary = world.reports[0]
	# FUN_000c7a90: the human's win has no box of its own; its text and speech come over EXTRO2.
	if report.has("win_film"):
		_win_caption = report
		_dismiss_report()
		return
	if report.has("song"):
		jukebox.request(int(report["song"]))
	else:
		jukebox.news(str(report.get("mood", "")), str(report.get("film", "")), int(report.get("box_song", -1)), int(report.get("box_spread", 2)))
	if report.has("speech"):
		voices.say("res://assets/speech/%s.mp3" % str(report["speech"]))
	_report_dim.color = Color(0, 0, 0, 0.45)
	if report.has("warning"):
		_report.visible = false
		_report_dim.visible = false
		_warning_report = true
		_show_warning(str(report["warning"]))
		return
	if report.has("film") or report.has("board"):
		_report.visible = false
		_report_dim.color = Color(0, 0, 0, 0)
		# The small board is one of the chart's boards (1.3 0xd5380): nothing over the chart, whose
		# clicks and Escape go on (_chart_board_open). The large boards wait for a click anywhere.
		var note := NewsBox.is_note(report)
		_report_dim.visible = not note
		# 0xc1ec4: the fleet's card opens with the board (0xf7430), unless a card is up (0xf7d90),
		# which by the wait (0xc1b36) is the fleet's own. It comes first here, as the remake's card
		# closes the chart's boards when it opens (_close_side_boards). A fleet's large board
		# ("news_code") opens it only after its wait (_after_fleet_board).
		if report.has("fleet_id") and not report.has("news_code") and screen == Screen.CHART and not _market.visible and not world.fleet_by_id(str(report["fleet_id"])).is_empty():
			if not _card_of_news_up(report):
				selected_fleet_id = str(report["fleet_id"])
				# Seen in DOSBox 2026-11-17: the card comes alone, without the list of what stands
				# there, also for a fleet leaving port (Hafenverlassen) that still stands on the
				# port's spot.
				_show_fleet_card()
				chart.close_list()
			# 0xc210a: the card opens with the news's second object in its lookout (0xf7060), and
			# a card already up, the fleet's own, turns its lookout to it (0xf7de0). For fleets in
			# sight it is the fleet sighted (0xc1ded: code 2's nation and slot), for an attack
			# offer its target (codes 0xc and 0xd, World.offer_attack); for the rest the first
			# thing in sight (0xc1e38, 0x9b0d0).
			var sighted: Dictionary = report.get("sighted", {})
			var second: Dictionary = report.get("second", {})
			if sighted.has("id"):
				second = {"fleet": str(sighted["id"])}
			_fleet_card.look_at(second)
		# 0xd5d70: the small board's opening closes the list (0x10ed60).
		if note:
			chart.close_list()
			_note_sighting(report)
			# 0xd57fd: the sight news counts the fleets in sight as its board opens.
			world.count_sighting(report)
		_news_box.open(report, _news_harbor(report), not _news_button_box(report))
		_place_news_box()
		_note_report = report if note else {}
		# Town boxes that name a harbor (Newship and the rest of FUN_00085e40) keep that
		# harbor blinking on the chart while the board is up.
		chart.blink_port_id = _news_port_id(report)
		return
	if report.has("battle"):
		if _flags_left.has(str(report["battle"].get("owner", ""))):
			_next_flags()
			return
		if _lent_seat < 0:
			_lent_seat = Seats.lend_for(world, report["battle"])
		jukebox.request(Jukebox.PRE_BATTLE)
		_report.visible = false
		_report_dim.visible = true
		_battle_intro.open(world, report["battle"])
		_place_battle_intro()
		# The fight's pictures decode while the box is read.
		Style.prefetch(_sea_battle.picture_paths(world, report["battle"]), Style.NEXT)
		voices.play("message")
		return
	if report.has("treaty") or report.has("end_turn"):
		_report.visible = false
		# Seen on the real game: these boards stand on the map as it is.
		_report_dim.visible = false
		var room := get_viewport().get_visible_rect().size
		var fit := minf(room.x / 640.0, room.y / 480.0)
		_treaty_question.scale = Vector2(fit, fit)
		_treaty_question.position = (room - Vector2(640, 480) * fit) * 0.5
		if report.has("treaty"):
			_treaty_question.ask_treaty(str(report.get("title", "")), str(report.get("body", "")), str(report["treaty"].get("from", "")))
		else:
			_treaty_question.ask(str(report.get("body", "")))
		# Over every board on the chart, the fleet card too, which is made later and so lies above.
		_treaty_question.move_to_front()
		if _first_help.visible:
			_first_help.move_to_front()
		voices.play("message")
		return
	_report_title.text = str(report.get("title", "News"))
	_report_body.text = str(report.get("body", ""))
	_report_dim.visible = true
	# The panel for the look now on ("Grafikk" may have been switched since it was made).
	Style.panel(_report)
	_report.visible = true
	voices.play("message")


## The boards keep the 640 x 480 places of the original, over the window's height.
func _place_news_box() -> void:
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_news_box.scale = Vector2(fit, fit)
	_news_box.position = (room - Vector2(640, 480) * fit) * 0.5


## The click on the pre-battle screen: the battle is fought by the unseen engine (the
## visible battle FUN_00032510 is not built) and its result follows as a report.
## The original fills the 640 x 480 screen; the remake scales it to the window's height.
func _place_battle_intro() -> void:
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_battle_intro.scale = Vector2(fit, fit)
	_battle_intro.position = (room - Vector2(640, 480) * fit) * 0.5


## Two humans at one battle: the handbook's split screen.
func _split_battle() -> void:
	var battle: BattleSim = _sea_battle.battle
	var other: String = battle.defender if battle.attacker == "player" else battle.attacker
	if _sea_battle.human_side >= 0 and Seats.at_table(world, other):
		_sea_battle.split_screen()
		_second_battle.open_second(_sea_battle)
		# 0x33209: the mouse starts in the middle of its half.
		_place_sea_battle()
		Gamepad.place_pointer(get_viewport(), _sea_battle.get_global_transform_with_canvas() * Vector2(160, 240))


## After the pre-battle screen, the visible battle (FUN_00032510).
func _on_battle_start() -> void:
	if not world.reports.is_empty():
		var entry: Dictionary = world.reports.pop_front().get("battle", {})
		if not entry.is_empty() and world.pending_battles.has(entry):
			if _online and _fought_elsewhere(entry):
				_send_battle(entry)
				return
			_battle_entry = entry
			var battle := world.begin_battle(entry)
			world.live_battle = battle
			_report_dim.visible = false
			_sea_battle.submit = func(command: Object) -> String: return session.submit(command)
			_sea_battle.pace = Callable()
			_sea_battle.open(world, battle, entry)
			_sea_battle.move_to_front()
			_split_battle()
			_tip("Festungsangriff1" if not (battle.port as Dictionary).is_empty() else "Seegefecht1")
			if not (battle.port as Dictionary).is_empty():
				_tip("Festungsangriff2")
			_place_sea_battle()
			# Intro clicks often land on the lower right; leave the pointer off the Computerkampf switch.
			# Split already parks the mouse in its half (`_split_battle`).
			if not _sea_battle.split:
				Gamepad.place_pointer(get_viewport(), _sea_battle.get_global_transform_with_canvas() * (_sea_battle.view * 0.5))
			jukebox.request(Jukebox.BATTLE)
			if bool(entry.get("defended", false)):
				_sea_battle.held = true
				_battle_results.open_notice(world, battle, entry, 4)
				_place_battle_results()
			return
	_after_battle()


func _place_sea_battle() -> void:
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_sea_battle.scale = Vector2(fit, fit)
	_sea_battle.widen(room / fit)
	var shown: Vector2 = _sea_battle.SIZE if _sea_battle.split else _sea_battle.view
	_sea_battle.position = (room - shown * fit) * 0.5


## The results in the middle of the battle's view, over it: the battle was raised as it opened.
func _place_battle_results() -> void:
	_battle_results.scale = _sea_battle.scale
	var shown: Vector2 = _sea_battle.SIZE if _sea_battle.split else _sea_battle.view
	_battle_results.position = _sea_battle.position + (shown - Vector2(640, 480)) * 0.5 * _sea_battle.scale
	_battle_results.move_to_front()


## The battle's end: the outcome, then the box and the AUSWERTUNG (handbook 2, 5.3).
func _on_battle_finished(battle: BattleSim) -> void:
	world.finish_battle(_battle_entry, battle, false)
	jukebox.request(Jukebox.RESULTS)
	_battle_results.open(world, battle, _battle_entry)
	_place_battle_results()


func _on_results_closed() -> void:
	if _battle_results.notice:
		_battle_results.notice = false
		_sea_battle.held = false
		return
	if _results_elsewhere:
		# The other side's results, at a machine waiting for its turn: back to the flag screen.
		_results_elsewhere = false
		_sea_battle.visible = false
		_battle_results.visible = false
		if not _prize_waiting.is_empty():
			var lent := _prize_waiting
			_prize_waiting = []
			_on_prize_lent(lent[0], lent[1])
		elif _waiting_online:
			_show_waiting()
		return
	_sea_battle.visible = false
	_battle_entry = {}
	world.live_battle = null
	# The chart is set up again after a battle fought from it (1.3 0xc23e0: at 0xe3cb4 for a
	# computer's attack in a human's round, at 0xf2189 for the card's), which sets the own fleets'
	# sighting table back (0xc2533..0xc254d). The remake's battle lies over the chart, so
	# _show_chart's return from another screen does not see it.
	_own_sightings.clear()
	# Handbook 2, 5.3: after a win the fleet transfer, with the beaten fleet as "Prise". A
	# hot-seat human who won from outside the chair takes it for the transfer (1.3 0xaeaa0) and
	# gives it back afterwards, as for a lent battle (_give_seat_back). Online, a winner at another
	# machine has the world lent there for it (_lend_prize).
	var holder := BattleOutcome.prize_holder(world)
	if holder != "" and _online and not _net().plays_here(Balance.NATION_IDS.find(holder)):
		_lend_prize(holder)
		return
	if holder != "":
		if _lent_seat < 0:
			_lent_seat = world.seat
		Seats.sit(world, world.seats.find(Balance.NATION_IDS.find(holder)), true)
	var prize := world.fleet_by_id(world.prize_fleet_id)
	if not prize.is_empty():
		_report_dim.visible = false
		_open_modal()
		_transfer_open = true
		_market.show_prize(world, str(prize["winner_id"]), world.prize_fleet_id)
		return
	_battle_over()


func _battle_over() -> void:
	if world.fleet_by_id(selected_fleet_id).is_empty():
		selected_fleet_id = ""
	_after_battle()


func _after_battle() -> void:
	_refresh()
	if world.reports.is_empty():
		_report_dim.visible = false
		return
	_present_report()


func _on_treaty_answer(yes: bool) -> void:
	if not world.reports.is_empty():
		var asked: Dictionary = world.reports.pop_front()
		var offer: Dictionary = asked.get("treaty", {})
		if not offer.is_empty():
			_apply(Commands.AnswerTreaty.new(str(offer["from"]), str(offer["kind"]), yes))
		if asked.has("end_turn") and yes:
			_turn_ended = true
			world.paused = false
			_close_for_new_turn()
	if world.reports.is_empty():
		_report_dim.visible = false
		return
	_present_report()


func _dismiss_report() -> void:
	var leaving: Dictionary = world.reports[0] if not world.reports.is_empty() else {}
	_news_box.shut()
	chart.blink_port_id = ""
	if not world.reports.is_empty():
		world.reports.pop_front()
	if not world.game_over:
		_after_fleet_board(leaving)
		_after_town_board(leaving)
		# The treasure's transfer is open: the rest of the news waits for its close (_close_modal).
		if _transfer_open and _card_after_transfer != "":
			_report.visible = false
			_report_dim.visible = false
			return
	# Song 28 (and the other fixed box songs) loops on itself; stop it as the Chronik and the
	# statistics do, so the chart's main loop can take over (0x9b3b1).
	if leaving.has("song") and not world.game_over:
		jukebox.stop()
	if world.reports.is_empty():
		_report.visible = false
		_report_dim.visible = false
		# The game is over: back to the start menu.
		if world.game_over:
			_game_running = false
			_show_start_menu()
			# 0xc7b42: the human's win has EXTRO2. A loss had EXTRO1 under its box (0xc740d).
			_ending = true
			if world.winner == "player":
				jukebox.stop()
				_start_menu.film.play("extro2")
				# 0xc7a1f: past frame 722 the text goes over the film (FUN_000c7970) and the
				# speech starts (FUN_00133d40).
				var won := _win_caption
				_start_menu.film.cue(WIN_CUE_FRAME, func() -> void:
					_start_menu.film.caption(str(won.get("body", "")), "player")
					if won.has("win_film"):
						voices.say("res://assets/speech/%s.mp3" % str(won["win_film"])))
			else:
				_on_film_done()
		return
	# The statement owed at the round start comes before the rest of the news (_process).
	if _finance_due:
		_report.visible = false
		_report_dim.visible = false
		return
	_present_report()


## 1.3 0xc1af0 after 0xd5d70's large board for a fleet's news (World.fleet_board): the first help
## of the kind comes after the board (0xd5ee1, [Verhungern1] for 0x13), and then the fleet's card
## opens if no card is up (0xf7430), with no turn of its lookout.
func _after_fleet_board(leaving: Dictionary) -> void:
	if not leaving.has("news_code"):
		return
	var help := str(World.BOARD_HELP.get(int(leaving["news_code"]), ""))
	if help != "":
		world.first_tips.append(help)
	var fleet_id := str(leaving.get("fleet_id", ""))
	# 1.3 0x78410: the treasure's board opens the transfer with the chests on its clipboard, and the
	# dispatcher waits in it (_dismiss_report holds the queue until _close_modal).
	var find := str(leaving.get("treasure", ""))
	if find != "" and not _market.visible and (world.fleet_by_id(fleet_id).get("chests_found", {}) as Dictionary).has(find) \
			and _apply(Commands.OpenTreasure.new(fleet_id, find)):
		selected_fleet_id = fleet_id
		_card_after_transfer = fleet_id
		_open_modal()
		_transfer_open = true
		_market.show_treasure(world, fleet_id)
		return
	if fleet_id == "" or world.fleet_by_id(fleet_id).is_empty() or screen != Screen.CHART or _market.visible:
		return
	if (_fleet_card != null and _fleet_card.visible) or _port_card.visible:
		return
	selected_fleet_id = fleet_id
	_show_fleet_card()
	chart.close_list()


## The town boards that leave the chart and set it up again as they close (1.3 0x72390 [Prodkill],
## 0x73280 [ProdOld], 0x740b0 [ProdCost], 0x74ee0 [Dessert], 0x75d20 [Newship], each calling
## 0xc23e0): the own fleets' sighting table goes back to "never" (0xc2533..0xc254d).
const SIGHTING_RESET_NEWS := ["Prodkill", "ProdOld", "ProdCost", "Dessert", "Newship"]


func _after_town_board(leaving: Dictionary) -> void:
	var body: Variant = World.kept(leaving, "body")
	if body is Array and (body as Array).size() > 1 and str(body[0]) == "news" and str(body[1]) in SIGHTING_RESET_NEWS:
		_own_sightings.clear()


## The five town boxes with the harbor button are the five that set the chart up again
## (SIGHTING_RESET_NEWS: 1.3 0x72390, 0x73280, 0x740b0, 0x74ee0, 0x75d20).
func _news_button_box(report: Dictionary) -> bool:
	var kept: Variant = World.kept(report, "body")
	return kept is Array and (kept as Array).size() > 1 and str(kept[0]) == "news" and str(kept[1]) in SIGHTING_RESET_NEWS


## The harbor the town boxes' button opens (NewsBox.HARBOR_BUTTON_AT): those five boxes, for the
## player's own port (1.3 0x726d0..0x726f3), else "".
func _news_harbor(report: Dictionary) -> String:
	if not _news_button_box(report):
		return ""
	# The five boxes name their port in the title; only Newship carries the port's water too.
	var title: Variant = World.kept(report, "title")
	var port_id := str(title[1]) if title is Array and (title as Array).size() > 1 and str(title[0]) == "port" else _news_port_id(report)
	if port_id == "" or str(world.port_by_id(port_id).get("owner", "")) != "player":
		return ""
	return port_id


## The harbor a town news box is about: report "at" is that port's water (Newship and the rest).
func _news_port_id(report: Dictionary) -> String:
	var film := str(report.get("film", ""))
	if not film.begins_with("escra"):
		return ""
	var at: Variant = report.get("at", null)
	if typeof(at) != TYPE_VECTOR2 or at == World.NO_SPOT:
		return ""
	var spot: Vector2 = at
	for port in world.ports:
		if Vector2(port.get("water", World.NO_SPOT)) == spot:
			return str(port["id"])
	return ""


func _on_report_dim(event: InputEvent) -> void:
	if _battle_intro.visible or _sea_battle.visible:
		return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		_dismiss_report()


var _weather := WeatherSounds.new()
var _weather_key := ""
var _weather_wind := 0
var _weather_place := {}
## The screen whose weather was heard last frame.
var _weather_last := ""
## The screen whose song was asked last, and whether a board with its own song is over it now
## (_screen_music).
var _music_key := ""
var _music_own := false
## The weather screen's key last frame, without its weather (_ambience).
var _weather_last_key := ""
## The transfer's close waits while its wrecks go down (Market.sink_wrecks).
var _wrecks_sinking := false
## A screen's close waits for silence before the next screen's sounds start (_screen_sounds_change).
var _weather_hush := false
## The screen in front last (_sound_screen), a board over it left out.
var _sound_last := ""


## The weather's sounds of the screen in front (WeatherSounds, "Weather sounds" in
## notes/ghidra/menus-sound.md). A screen takes the local wind at its spot when it opens, as the
## original loads its sounds then, and keeps it until another screen or object comes. The chart has
## none: its storm, wind and coast are the lookout's, on a fleet's or a port's board.
func _ambience() -> void:
	_screen_music()
	var here := _weather_screen()
	var screen_name := str(here.get("screen", ""))
	var place: Dictionary = here.get("place", {})
	# The screen's pictures follow the wind as it changes (Harbor.picture_path, FleetView.show_view),
	# so its sounds are taken again when the weather turns or a lookout's fleet reaches a harbor.
	var key := "%s|%s|%s" % [here.get("key", ""), WeatherSounds.weather_class(int(here.get("wind", 0)), world.difficulty), place.get("harbor", false)]
	if key != _weather_key:
		_weather_key = key
		_weather_wind = int(here.get("wind", 0))
		_weather_place = place.duplicate()
	# The lookout's pair is pitched by the object's x when the board opens (0xf5db0), not as it sails.
	if screen_name == "lookout":
		place = _weather_place.duplicate()
	place["church"] = _weather.ringing and screen_name in ["harbor", "kontor"]
	# The lookout's close cuts its voices (0xf5d00 → 0xb1c70, 0x82b60), and so does its showing for
	# another object (0xf5db0 closes first); the other screens' beds fade as they close (0x82b90) or
	# as their bells or fire stop them (0xcc180, 0xcc210).
	var cut := _weather_last == "lookout" and str(here.get("key", "")) != _weather_last_key
	var real := _sound_screen(screen_name)
	if real != "" and real != _sound_last:
		_screen_sounds_change(_sound_last, real)
		_sound_last = real
	_weather_last = screen_name
	_weather_last_key = str(here.get("key", ""))
	harbor.set_storm_running(screen_name == "harbor")
	# 0x82be0: the next screen's sounds wait until every voice has died away.
	if _weather_hush:
		if not voices.weather_faded():
			return
		_weather_hush = false
	voices.weather_beds(WeatherSounds.beds(screen_name, _weather_wind, world.difficulty, place), cut)
	var cells := Callable()
	if screen_name == "town":
		var town := world.port_by_id(current_port_id)
		cells = func(cell: int) -> int: return world.town_cell_kind(town, cell)
	_weather.run(get_process_delta_time(), voices, screen_name, _weather_wind, world.difficulty, place, cells)


## 1.3's harbor, kontor and transfer fade every voice as they close, one-shots too (0xcb90d,
## 0x10f53f, 0xaf039 → 0xcbf00, 0x82b90), and so do the harbor's ways into the town, the kontor,
## the transfer and the book (0xc909a, 0xc9382, 0xc9535, 0xc96f9). The closes then wait for silence
## (0xcb93e, 0x10f570, 0xaf074 → 0xcbf10, 0x82be0), and so does the harbor coming back from those
## screens before its set is loaded again (0xc90ed, 0xc93d8, 0xc9588, 0xc9749); the screen the
## harbor opens takes its own sounds at once, while the harbor's fade (issue #25).
func _screen_sounds_change(from: String, to: String) -> void:
	_weather_hush = from in ["kontor", "transfer"] or (from == "harbor" and to not in ["kontor", "transfer", "town", "book"]) \
			or (to == "harbor" and from in ["town", "book"])
	# The wait fades what the screen left too, as 0x82be0 clears every voice's target itself
	# before it waits, so the town's beds die away and the harbor's wait ends.
	if from in ["harbor", "kontor", "transfer"] or _weather_hush:
		voices.weather_fade_all()


## The screen in front for _screen_sounds_change: a board over a screen (a news box, the flags, the
## statement) is "" and changes nothing; the book is its own, as the harbor's way into it.
func _sound_screen(screen_name: String) -> String:
	if _info_music and _market.visible:
		return "book"
	if screen_name != "":
		return screen_name
	if screen == Screen.CHART and not _market.visible and _weather_screen_free():
		return "chart"
	return ""


## 1.3's screens ask their song as they open and stop it as they close: the harbor (0xcb82f,
## 0xcb914) and the kontor (0x10f449, 0x10f546) 5 or 6 (Jukebox.harbor_song), the transfer 12
## unless in a storm at its spot (0xaed58, 0xaee0f; 0xaf040), the town 21 (0x11242c, 0x1124d1).
## The chart's ways into them stop the song first (0xf2130), and the harbor's ways into the town,
## the kontor, the transfer and the book stop it and ask the harbor's again on the way back
## (0xc8f30, 0xc9300, 0xc94f0, 0xc96b0), so every change of screen stops the song. A board that
## asks its own ("own": the book, a news box, the battle) leaves the screen's key as it is; back on
## the same screen its song is asked again only if that board stopped the music, as the book does.
func _screen_music() -> void:
	var here := _music_screen()
	var key := str(here.get("key", ""))
	if key == "own":
		_music_own = true
		return
	var song := int(here.get("song", -1))
	if key == _music_key:
		if _music_own and song >= 0 and not jukebox.is_playing():
			jukebox.request(song)
		_music_own = false
		return
	_music_own = false
	_music_key = key
	jukebox.stop()
	if song >= 0:
		jukebox.request(song)


## FUN_0009b380 (0x9b3b1) asks on every pass of the chart's loop: nothing playing, a main song. A
## transfer or kontor opened from the chart runs its own loop, so a stormy transfer stays silent.
func _chart_music() -> void:
	if screen == Screen.CHART and str(_music_screen().get("key", "")) in ["", "own"]:
		jukebox.main_loop()


## The screen whose song is heard: {key, song}, song -1 asking none (the chart's goes on).
func _music_screen() -> Dictionary:
	if _info_music or (_start_menu != null and _start_menu.visible) or (_chronicle != null and _chronicle.visible) \
			or _report.visible or _news_holds() or _battle_intro.visible or _battle_results.visible \
			or (_round_flags != null and _round_flags.visible) or (_finance != null and _finance.visible) \
			or (_sea_battle.visible and _sea_battle.battle != null) or (_second_battle.visible and _second_battle.battle != null):
		return {"key": "own"}
	if _transfer_open or world.prize_fleet_id != "":
		# Its sides' fleets may change under it; the song is the screen's.
		var stormy := WeatherSounds.storm(world.local_wind(_market._tr_at).y, world.difficulty)
		return {"key": "transfer", "song": -1 if stormy else Jukebox.TRANSFER}
	var port := world.port_by_id(current_port_id)
	if _office_open:
		return {"key": "kontor:" + current_port_id, "song": Jukebox.harbor_song(world, port)}
	if screen == Screen.HARBOR or _yard_open:
		return {"key": "harbor:" + current_port_id, "song": Jukebox.harbor_song(world, port)}
	if screen == Screen.PLOTS:
		return {"key": "town:" + current_port_id, "song": Jukebox.TOWN}
	return {}


## The screen whose weather is heard: {screen, key, wind, place} (WeatherSounds.beds), or no
## screen under a news box, a report and the boards whose sounds are not read.
func _weather_screen() -> Dictionary:
	if not _weather_screen_free():
		return {}
	# The harbor's way into the book (0xc96b0) fades its sounds (0xc96f9) and runs the book's loop
	# (0x115fd0), which takes none; the kontor's way into it is not read, so it keeps its sounds.
	if _info_music and _market.visible and screen == Screen.HARBOR and not _office_open and not _transfer_open:
		return {}
	for view: Control in [_sea_battle, _second_battle]:
		if view.visible and view.battle != null:
			# 0xb3030: the first fleet's spot (+0x13e's +0x1ce); a port's battle is the coast whatever the wind.
			var fight: BattleSim = view.battle
			var fleet_at := world.fleet_position(view.entry.get("fleet", {}))
			return {"screen": "battle", "key": "battle:%d" % fight.get_instance_id(), "wind": world.local_wind(fleet_at).y,
				"place": {"port": fight.port_battle, "fire": fight.port_battle and int(fight.port.get("fort_damage", 0)) >= 80}}
	if _transfer_open or world.prize_fleet_id != "":
		# 0xaed23: 0xcbb30's sea set, at the transfer picture's own spot (Market._tr_at: the port's,
		# or the prize fleet's).
		var sides: Array = _market.transfer_fleet_ids()
		var shown: String = world.prize_fleet_id
		if shown == "" and not sides.is_empty():
			shown = str(sides[0])
		return {"screen": "transfer", "key": "transfer:" + shown, "wind": world.local_wind(_market._tr_at).y}
	# 0x138d0: the harbor's, the kontor's and the town's sounds go by the port's cell (+0x15e,
	# +0x15f), which the remake keeps as "map" (World._map_gap), as the harbor's picture reads it.
	var port := world.port_by_id(current_port_id)
	var port_at := Vector2(port.get("map", Vector2.ZERO))
	if _office_open:
		# 0x10f310 loads the harbor's set (0x10f440). Its fort widget (+0x1cd0, sprite +0x1de4) is set
		# up only for a standing fort (0x10f881, 0x128d0) and never refreshed, so its fire never sounds.
		return {"screen": "kontor", "key": "kontor:" + current_port_id, "wind": world.local_wind(port_at).y}
	if screen == Screen.HARBOR or _yard_open:
		# 0xcb1e0: fire.wav while the fallen fort's HFANIM smokes (Harbor._add_fort).
		var burning := not Balance.fort_standing(int(port.get("fort_damage", 0))) and int(port.get("fort_level", 0)) > 0
		return {"screen": "harbor", "key": "harbor:" + current_port_id, "wind": world.local_wind(port_at).y,
			"place": {"fire": burning, "building": World.yard_busy(port)}}
	if screen == Screen.PLOTS:
		return {"screen": "town", "key": "town:" + current_port_id, "wind": world.local_wind(port_at).y,
			"place": {"kind": world.town_kind(port), "stream": world.town_has_stream(port)}}
	for view: Control in _lookouts():
		return {"screen": "lookout", "key": "lookout:" + str(view.sound_place.get("key", "")), "wind": int(view.sound_place.get("wind", 0)), "place": view.sound_place.duplicate()}
	return {}


## No box or board with sounds of its own over the screen (a menu, a news box, the flags, the
## statement, the Chronik, the battle's screens before and after).
func _weather_screen_free() -> bool:
	return not (_start_menu != null and _start_menu.visible or _waiting_online or (_chronicle != null and _chronicle.visible) \
			or _report.visible or _news_holds() or _treaty_question.visible or _battle_intro.visible or _battle_results.visible \
			or (_round_flags != null and _round_flags.visible) or (_finance != null and _finance.visible))


## The lookouts in view: the fleet's board, the port's full board (the short one has no view).
func _lookouts() -> Array:
	var shown := []
	if _fleet_card != null and _fleet_card.visible and _fleet_card.view.visible and not _fleet_card.view.sound_place.is_empty():
		shown.append(_fleet_card.view)
	if _port_card.visible and not _port_card._short and _port_card._view.visible and not _port_card._view.sound_place.is_empty():
		shown.append(_port_card._view)
	return shown


func _on_missions() -> void:
	# FUN_0009d4f0's only callers are the round's start, so a press rolls nothing: one order a
	# round, and with none the press opens nothing (seen on the real game, save 2). The press asks
	# 0x9bff0 first (0xc05c6), so an offer that no longer holds lapses and opens nothing (#50).
	session.submit(Commands.CheckOffer.new())
	if not _missions.visible and world.missions.phase == "":
		return
	# 0xc05d3: past 0x9bff0's check the symbol clicks (0x9d900), opening or closing.
	voices.play("click")
	if not _missions.visible:
		_close_boards()
		_refresh_missions()
	else:
		# 0xc05d8: the symbol closes the open board (0x9c640), as its cross does.
		_close_or_dismiss_mission()


## FUN_00099e50: every board's opener closes the others first, so one is up at a time.
## The chart's boards and hover panels, as a screen or a full-screen board opens over the chart.
func _close_chart_boards() -> void:
	# A route being chosen is dropped first: its end opens the fleet card again.
	if chart.routing:
		_clear_course()
	_close_boards()
	if _fleet_hover != null:
		_fleet_hover.visible = false


## FUN_00099e50 (1.3 0xc1560): the cards, the list and the three boards of the bar, each closed
## its own way (_close_side_boards).
func _close_boards() -> void:
	if _fleet_card != null:
		_fleet_card.visible = false
	_port_card.visible = false
	chart.close_list()
	_close_side_boards()
	chart.course_shown = false
	chart.queue_redraw()


## The treaty, mission and options boards as FUN_00099e50 closes them: the treaty board takes back
## its clicks (TreatyBoard.close), and an ended order's letter is put away as its tick does. An
## object's board opening on the chart closes these too (0xc231d, 0xc2379 call 0xc1560 first); the
## cards and the list are its own business there, as Chart opens the list before it tells.
func _close_side_boards() -> void:
	if _treaty_board.visible:
		_treaty_board.close()
	if _note_up():
		_drop_note()
	if _missions.visible:
		_close_or_dismiss_mission()
	if _options != null and _options.visible:
		_options.close()


## The remake's own: on a yes to [Zugende] every board, card and list shuts, so the next turn
## opens on the chart as it is with only what that turn brings (the statement, the Chronik, news).
## A transfer with goods on the clipboard stays open, as closing it would lose them ([Transout]).
func _close_for_new_turn() -> void:
	if not (_transfer_open and not world.clipboard.is_empty()):
		_close_modal()
	_close_boards()
	if _fleet_hover != null:
		_fleet_hover.visible = false
	if _ship_sheet != null and _ship_sheet.visible:
		_ship_sheet.shut()
	if _finance != null:
		_finance.close()
	if _chronicle != null and _chronicle.visible:
		_chronicle.close()
	chart.close_stop_box()


## FUN_0009d2d0, from the chart's loop (0x9b94f..): an order that has succeeded (5), failed or been
## stopped (3, 4) closes the boards (FUN_00099e50), settles (0x88c50) and opens the letter
## (0x9d3d9 to FUN_0009d8e0), so the letter comes by itself either way. The loop gets there once
## the news is read: the arrival's news opens the fleet card, which would shut a letter opened
## before it, so the letter waits for the reports.
func _show_mission_result() -> void:
	# The remake's own: an offer that lapsed under the open board (the treasure gate on a move,
	# issue #50) takes its buttons with it, so no answer goes to an offer that is gone.
	if _missions.visible and _missions._yes.visible and world.missions.phase != "offered":
		_close_missions()
	if world.missions.phase not in ["success", "failed"]:
		_mission_told = false
	elif not _mission_told and screen in [Screen.CHART, Screen.HARBOR] and not _reports_owed():
		_mission_told = true
		world.paused = true
		# A board of the order left open must not be put away as an ended letter (dismissed).
		_missions.visible = false
		_close_boards()
		bar.gold_held = world.missions.paid_from
		_mission_gold = true
		_refresh_missions()
		_missions.holds = true


func _refresh_missions() -> void:
	var rect: Rect2 = chart._map_rect()
	var scale := rect.size.x / maxf(1.0, world.chart_size.x)
	_missions.position = chart.position + rect.position + _missions.AT * scale
	_missions.scale = Vector2(scale, scale)
	_missions.show_mission(world.missions)


func _close_or_dismiss_mission() -> void:
	# The bar's gold was held for the letter's sum; a statement up at once keeps its own.
	if _mission_gold:
		bar.gold_held = -1
	_mission_gold = false
	if world.missions.phase in ["", "offered", "active"]:
		_close_missions()
	else:
		_dismiss_mission()


func _accept_mission() -> void:
	session.submit(Commands.AcceptMission.new())
	_missions.visible = false


func _refuse_mission() -> void:
	session.submit(Commands.RefuseMission.new())
	_refresh_missions()


func _stop_mission() -> void:
	session.submit(Commands.StopMission.new())
	_refresh_missions()


func _dismiss_mission() -> void:
	session.submit(Commands.DismissMission.new())
	_missions.visible = false


func _close_missions() -> void:
	_missions.visible = false


# Overlays are laid out in the original's 640 x 480 pixels and scaled with the
# picture, so their art and text match the screens they sit on. Each is
# [anchor, base size, margin]: the corner or edge it keeps and the gap to it.
const OVERLAY_BOXES := {
	"report": ["center", Vector2(260, 140), Vector2.ZERO],
}
const BAR_HEIGHT := 78.0
var _overlay_size := Vector2.ZERO
const HINT_DELAY := 0.5
## Measured on the real game (2026-11-09, four hints, .shots/dosbox/shots): the letters start
## 25.5 right of and 24.7 below the mouse's point whatever the cursor, which is the corner of the
## cursor's 32 x 32 picture (FUN_00125e80 grows that picture by the text). The label's letters
## stand (1, 5) inside its corner. Before, (10, 16) from a video.
const HINT_GAP := Vector2(24.5, 19.5)
var _hint: Label
var _first_help: FirstHelp
var _hint_line := ""
var _hint_control: Control
var _hint_wait := 0.0
var _shown_cursor := -1
var _cursor_scale := 0.0
## The look ("Grafikk") the shown cursor was made in: a switch mid-game makes it again.
var _cursor_ny := false
var _pointer: TextureRect
var _pointer_hotspot := Vector2.ZERO


## FUN_0009ea70: the harbor panel sits on the map at x 368 when the harbor is on
## the left half, else at 48, and at y 74, scaled with the map.
func _place_port_card() -> void:
	if not _port_card.visible:
		return
	var port := world.port_by_id(_port_card.port_id)
	var rect: Rect2 = chart._map_rect()
	var width := maxf(1.0, world.chart_size.x)
	var scale := rect.size.x / width
	var at: Vector2 = port.get("map", Vector2.ZERO)
	var left := at.x < width * 0.5
	var x: float = _port_card.PANEL_RIGHT if left else _port_card.PANEL_LEFT
	_port_card.position = chart.position + rect.position + Vector2(x, _port_card.PANEL_TOP) * scale
	_port_card.size = _port_card.PANEL_SIZE
	_port_card.scale = Vector2(scale, scale)


## FUN_000aca70: the treaty board at screen (8, 104), scaled with the map.
## The Optionstafel from the bar (0x97929). The clock stops behind it.
func _on_options() -> void:
	if _options == null:
		_options = preload("res://src/view/map/options_board.gd").new()
		_options.submit = _apply
		ui.add_child(_options)
		# The clock runs on only if it ran before and no other board was opened meanwhile.
		_options.closed.connect(func() -> void:
			var other_board := _port_card.visible or _treaty_board.visible or _missions.visible \
				or (_fleet_card != null and _fleet_card.visible) or _market.visible or _box_up()
			world.paused = _options_paused or other_board)
	# 0xc0542: the symbol clicks (0x9d900), opening or closing.
	voices.play("click")
	if _options.visible:
		_options.close()
		return
	_show_chart()
	_close_boards()
	_options_paused = world.paused
	world.paused = true
	var rect: Rect2 = chart._map_rect()
	var scale := rect.size.x / maxf(1.0, world.chart_size.x)
	_options.position = chart.position + rect.position + _options.AT * scale
	_options.scale = Vector2(scale, scale)
	_options.open(world)


func _on_treaties() -> void:
	# 0xc0584: the symbol clicks (0x9d900), opening or closing.
	voices.play("click")
	if _treaty_board.visible:
		_treaty_board.close()
		return
	_show_chart()
	_close_boards()
	_treaty_board.open(world)
	_place_treaty_board()


func _place_treaty_board() -> void:
	if not _treaty_board.visible:
		return
	var rect: Rect2 = chart._map_rect()
	var scale := rect.size.x / maxf(1.0, world.chart_size.x)
	_treaty_board.position = chart.position + rect.position + _treaty_board.BOARD_AT * scale
	_treaty_board.scale = Vector2(scale, scale)


func _fit_overlays() -> void:
	var size := get_viewport().get_visible_rect().size
	if size == _overlay_size:
		return
	_overlay_size = size
	var scale := minf(size.x / 640.0, maxf(1.0, size.y - BAR_HEIGHT) / 480.0)
	var nodes := {
		"report": _report,
	}
	for key in OVERLAY_BOXES.keys():
		var node: Control = nodes[key]
		if node == null:
			continue
		var box: Array = OVERLAY_BOXES[key]
		var base: Vector2 = box[1]
		var gap: Vector2 = box[2] * scale
		var drawn := base * scale
		var at := Vector2.ZERO
		match str(box[0]):
			"top_left":
				at = Vector2(gap.x, BAR_HEIGHT + gap.y)
			"top_right":
				at = Vector2(size.x - drawn.x - gap.x, BAR_HEIGHT + gap.y)
			"bottom":
				at = Vector2((size.x - drawn.x) * 0.5, size.y - drawn.y - gap.y)
			_:
				at = (size - drawn) * 0.5
		node.set_anchors_preset(Control.PRESET_TOP_LEFT)
		node.position = at
		node.size = base
		node.scale = Vector2(scale, scale)


## The widget's hint by the mouse (FUN_000dd840): bare white letters after half a second
## (dd0e0's 0x32), scaled with the picture. Godot's own tooltips can't scale, so project.godot
## holds them back. The place beside the mouse is from a video of 1.3.
func _update_hint(delta: float) -> void:
	var hovered := get_viewport().gui_get_hovered_control()
	var line := "" if hovered == null else hovered.tooltip_text
	# Tiptexte shows it at once, TiptextVerzoegert after the wait, neither not at all.
	var at_once := bool(world.options["tips"])
	if not at_once and not bool(world.options["tips_delayed"]):
		line = ""
	# A control with several widgets' areas (the port picture's fort and town, FUN_000a48e0) changes
	# its text under the mouse: that is a new widget, so the hint starts again.
	if hovered != _hint_control or line != _hint_line:
		_hint_control = hovered
		_hint_line = line
		_hint_wait = 0.0 if at_once else HINT_DELAY
		_hint.visible = false
	if line == "":
		_hint.visible = false
		return
	_hint_wait -= delta
	if _hint_wait <= 0.0 and not _hint.visible:
		show_hint(line, get_viewport().get_mouse_position())


## The first help, scaled to the picture.
func _tip(key: String) -> void:
	# The player's wish: the help option silences the first help as well (the original has no
	# such test in FUN_00022c80). A tip held back here can still come once help is on again.
	if not bool(world.options["tips"]):
		return
	_place_first_help()
	_first_help.show_tip(key)


func _introduce() -> void:
	if bool(world.options["tips"]):
		_place_first_help()
		_first_help.introduce()


func _place_first_help() -> void:
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_first_help.scale = Vector2(fit, fit)
	_first_help.position = (room - Vector2(640, 480) * fit) * 0.5
	# The menu and the battle are made later, and the parrot speaks over them.
	_first_help.move_to_front()


func show_hint(line: String, mouse: Vector2) -> void:
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	_hint.text = tr(line)
	_hint.reset_size()
	_hint.scale = Vector2(fit, fit)
	var at := mouse + HINT_GAP * fit
	_hint.position = at.min(room - _hint.size * fit).max(Vector2.ZERO)
	_hint.visible = true


func _cursor_frame() -> int:
	if get_tree().paused or _report.visible or _news_holds():
		return Style.CURSOR_ARROW
	# 0x807a3: while a build button is armed, the town's cursor is the lot outline. It goes
	# before the widgets' cursors, or the door behind the whole town would always win.
	if screen == Screen.PLOTS and plots.selected_good != "":
		var port := world.port_by_id(current_port_id)
		var choice := clampi((port.get("produces", []) as Array).find(plots.selected_good), 0, 1)
		return Style.CURSOR_LOT + choice
	var hovered := get_viewport().gui_get_hovered_control()
	# A screen just left keeps its widget as the hovered one until the mouse moves.
	if hovered != null and not hovered.is_visible_in_tree():
		return Style.CURSOR_ARROW
	var node: Node = hovered
	while node != null:
		if node.has_meta("cursor"):
			return int(node.get_meta("cursor"))
		node = node.get_parent()
	# The chart and a running round keep the arrow: HDM.EXE sets the hourglass only
	# around loading, and never picks the sword, anchor, shield or mark.
	return Style.CURSOR_ARROW


## In the editor's Game tab Godot only stores a new cursor image and shows it when the mouse next
## enters the tab (LayerHost::cursor_set_custom_image), so there the game draws its own.
func _draw_pointer() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 128
	add_child(layer)
	_pointer = TextureRect.new()
	_pointer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pointer.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR if Style.use_hd else CanvasItem.TEXTURE_FILTER_NEAREST
	_pointer.visible = false
	layer.add_child(_pointer)
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN


func _place_pointer() -> void:
	if _pointer != null:
		_pointer.position = get_viewport().get_mouse_position() - _pointer_hotspot


## The time between stopping the sounds and quitting. The audio server lets go of a stopped playback
## only on a later mix; a player still playing as the game quits, or stopped just before, leaves its
## playback and stream held at exit (issue #34; tried 2026-12-19: 0 to 2 frames leaked, 100 ms and
## more did not).
const QUIT_GAP := 0.2
var _quitting := false


## Quits once the song and every other sound have stopped (QUIT_GAP): the weather's beds, the
## battle's noises and the films' sound leak the same way.
func quit_game() -> void:
	if _quitting:
		return
	_quitting = true
	jukebox.let_go()
	for kind in ["AudioStreamPlayer", "AudioStreamPlayer2D", "AudioStreamPlayer3D"]:
		for player in get_tree().root.find_children("*", kind, true, false):
			player.stop()
			player.stream = null
	await get_tree().create_timer(QUIT_GAP, true, false, true).timeout
	get_tree().quit()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		quit_game()
	if what in [NOTIFICATION_WM_CLOSE_REQUEST, NOTIFICATION_EXIT_TREE]:
		WindowPlace.keep(get_window())
	# Every decode is waited for before the game goes.
	if what == NOTIFICATION_EXIT_TREE:
		Style.settle(-1)
		# Input keeps the cursor's texture until after the renderer has gone; let go of it here.
		Input.set_custom_mouse_cursor(null)
	if _pointer != null and what in [NOTIFICATION_WM_MOUSE_ENTER, NOTIFICATION_WM_MOUSE_EXIT]:
		_pointer.visible = what == NOTIFICATION_WM_MOUSE_ENTER


## The window's size is in physical pixels, but macOS shows a cursor image in points, so on a
## Retina screen the image must be divided by the screen's scale or it comes out twice too big.
static func cursor_scale(picture: float, stretch: float, screen_scale: float) -> float:
	return maxf(1.0, round(picture * stretch / maxf(1.0, screen_scale) * 4.0) / 4.0)


## The original draws its cursors 1:1 on a 640 x 480 screen, so the remake scales
## them with the picture.
func _make_cursor(frame: int) -> void:
	# The picture's scale on the canvas, times the canvas-to-window stretch: a cursor
	# image is shown in window pixels and is not stretched with the canvas.
	var size := get_viewport().get_visible_rect().size
	var picture := minf(size.x / 640.0, size.y / 480.0)
	var window := Vector2(DisplayServer.window_get_size())
	var stretch := window.x / maxf(1.0, size.x)
	var scale := cursor_scale(picture, stretch, DisplayServer.screen_get_scale(DisplayServer.window_get_current_screen()))
	var to_canvas := picture / scale
	if frame >= Style.CURSOR_LOT:
		# In steps of 5 percent, so the image is not remade on every pixel of movement.
		var mouse_y := (get_viewport().get_mouse_position().y - (size.y - 480.0 * picture) * 0.5) / picture
		scale *= maxf(0.05, snappedf(Style.lot_depth(int(mouse_y)) / 100.0, 0.05))
	if frame == _shown_cursor and is_equal_approx(scale, _cursor_scale) and _cursor_ny == GraphicsOptions.scenes:
		return
	var image := Style.cursor_image(frame)
	if image == null:
		return
	var hotspot := Style.cursor_hotspot(frame)
	var cell := Style.cursor_size(frame)
	var width := clampi(roundi(cell.x * scale), 1, 256)
	var height := clampi(roundi(cell.y * scale), 1, 256)
	var plain := image.get_width() == cell.x
	if image.get_width() != width or image.get_height() != height:
		image.resize(width, height, Image.INTERPOLATE_NEAREST if plain else Image.INTERPOLATE_LANCZOS)
	if not is_equal_approx(scale, 1.0):
		hotspot = (hotspot * scale).floor()
	var texture := ImageTexture.create_from_image(image)
	if _pointer != null:
		_pointer.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if plain else CanvasItem.TEXTURE_FILTER_LINEAR
		_pointer.texture = texture
		_pointer.scale = Vector2(to_canvas, to_canvas)
		_pointer.size = image.get_size()
		_pointer_hotspot = hotspot * to_canvas
	else:
		Input.set_custom_mouse_cursor(texture, Input.CURSOR_ARROW, hotspot)
	_shown_cursor = frame
	_cursor_scale = scale
	_cursor_ny = GraphicsOptions.scenes

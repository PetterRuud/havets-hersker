extends SceneTree

## The screens and boards shown in the help's pages, taken from the game in "Grafikk: ny" (issue #96): the
## original's are of its own boards, in the language of the edition. A game on Østersjøen is set up and played
## on, each screen is opened in it and written to assets/help/shots/ny/x4/<name>.webp at four times the size it
## has in the page, the ones in another language as <name>_<language>.webp. A board stands alone, clear around
## it. Needs a window, once for each language:
##
##   Godot --path . -s tools/help_shots.gd [-- en|sv|da|fi] [only=fleet,win]
##
## Swedish, Danish and Finnish need the texts of the Nordic disc in the checkout (tools/original_languages.gd).
## The pictures are made again when a board they show has changed. The icons of the pages are not here: they are
## the game's own (HelpPage.SHEETS).

const OUT := "res://assets/help/shots/ny/x4/"
const FULL := 4
const STAGE := Vector2(640, 480)
const QUALITY := 0.82
## Østersjøen, the board's default chart (the last of the list).
const CHART := 10
const SAVES := {
	"no": ["Østersjøen", "London 1540", "Pirater"], "sv": ["Östersjön", "London 1540", "Pirater"],
	"da": ["Østersøen", "London 1540", "Sørøvere"], "fi": ["Itämeri", "Lontoo 1540", "Merirosvot"],
	"en": ["Baltic", "London 1540", "Pirates"],
}
const SEED := 1540
## Half months the computers play before the pictures, so there is something in the book, and after the yard has
## its orders.
const ROUNDS := 44
const YARD_ROUNDS := 3
## The page's width of a screen that is there whole, and of the start menu's.
const SCREEN := Vector2i(400, 300)
const MENU := Vector2i(480, 360)
## Open sea in the middle of the North Sea.
const AT_SEA := Vector2(330, 300)
const SEA_ROUNDS := 60000

## The parts the page counts through, on the kontor's and the transfer's 640 x 480: the number, the part, and
## where on its frame the number stands (0..1).
const KONTOR_PARTS := [
	[1, Rect2(17, 38, 56, 184), Vector2(1, 0)], [2, Rect2(12, 246, 128, 47), Vector2(1, 0)], [3, Rect2(12, 297, 128, 166), Vector2(1, 0.1)],
	[4, Rect2(252, 228, 136, 235), Vector2(0, 0)], [5, Rect2(492, 228, 136, 235), Vector2(0, 0)],
	[6, Rect2(148, 346, 96, 32), Vector2(0.5, 1)], [6, Rect2(388, 346, 96, 32), Vector2(0.5, 1)], [7, Rect2(252, 186, 146, 36), Vector2(1, 0.5)],
	[8, Rect2(240, 60, 134, 122), Vector2(0, 0.5)], [9, Rect2(148, 252, 96, 91), Vector2(0.5, 0)], [10, Rect2(516, 48, 116, 36), Vector2(0, 0.5)],
]
const TRANSFER_PARTS := [
	[1, Rect2(10, 46, 104, 36), Vector2(1, 0.5)], [2, Rect2(136, 78, 180, 148), Vector2(1, 0)], [3, Rect2(160, 50, 112, 24), Vector2(1, 0.5)],
	[4, Rect2(148, 384, 96, 88), Vector2(1, 0)], [5, Rect2(522, 194, 110, 34), Vector2(0, 0.5)],
	[6, Rect2(8, 230, 136, 236), Vector2(1, 0)], [6, Rect2(496, 230, 136, 236), Vector2(0, 0)], [7, Rect2(252, 230, 136, 236), Vector2(0, 0)],
	[8, Rect2(8, 86, 114, 112), Vector2(1, 0.5)],
]

var game: Node
var world: World
var view: SubViewport
var language := "no"
var only := PackedStringArray()
var _undo: Array[Callable] = []


func _initialize() -> void:
	for word in OS.get_cmdline_user_args():
		if word in GameText.there():
			language = word
		elif word.begins_with("only="):
			only = word.trim_prefix("only=").split(",")
	GraphicsOptions.scenes = true
	GameText.language = language
	GameText.start()
	FirstHelp.file_path = "user://help_shots.txt"
	view = SubViewport.new()
	view.size = Vector2i(STAGE) * FULL
	view.transparent_bg = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	game = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	view.add_child(game)
	await _settle(30)
	game._start_menu.settings.merge({"map": CHART, "year": 1540, "seed": SEED}, true)
	await _menus()
	await _begin()
	await _boards()
	await _harbor()
	await _battle()
	await _book()
	await _small()
	quit(0)


func _begin() -> void:
	var menu: Control = game._start_menu
	menu.fresh = true
	menu.new_game.emit(menu.settings.duplicate(true))
	menu.visible = false
	game._on_menu_start()
	await _settle(4)
	world = game.world
	world.has_chronicle = false
	_clear_boxes()
	# The player trades and builds a little, so the book has figures.
	var home := str(game.current_port_id)
	game._show_harbor(home)
	game._on_buy_ship("fluyt", true)
	var trader := str(game.selected_fleet_id)
	Commands.AutoFit.new(trader).apply(world)
	var makes: Array = world.port_by_id(home)["produces"]
	Commands.BuyGood.new(trader, home, str(makes[0]), 4).apply(world)
	Commands.BuildFactory.new(home, 0, str(makes[1])).apply(world)
	_play(ROUNDS)
	world.gold = maxi(world.gold, 84000)
	Commands.OrderHull.new(home, "corvette").apply(world)
	Commands.OrderHull.new(home, "brig").apply(world)
	_play(YARD_ROUNDS)
	_clear_boxes()


# --- The start menu's boards -----------------------------------------------------------------------

func _menus() -> void:
	var menu: Control = game._start_menu
	menu.shows_version = false
	game.world.has_chronicle = false
	_clear_boxes()
	await _settle(20)
	await _screen("startscr", MENU)
	menu.click(Vector2(100, 122))
	assert(menu.board_open)
	await _settle(30)
	await _screen("startopt", MENU)
	menu.board_open = false
	menu.sound.open()
	await _settle(4)
	await _board("soundm", menu.sound)
	menu.sound.visible = false
	var disk := DiskBoard.new()
	menu.add_sibling(disk)
	disk.scale = menu.scale
	disk.position = menu.position
	disk.visible = true
	disk.disk_mode = "save"
	disk.saves = SAVES[language]
	disk.disk_name = disk.saves[0]
	await _settle(4)
	await _board("savegame", disk)
	disk.queue_free()


## The start menu's list of games without the menu behind it.
class DiskBoard extends "res://src/view/ui/start_menu.gd":
	func _draw() -> void:
		_draw_disk()


# --- The chart's boards ----------------------------------------------------------------------------

func _boards() -> void:
	var home := str(game.current_port_id)
	game._show_chart()
	await _settle(4)
	while game.chart._lowpoly_waiting:
		await process_frame
	await _screen("titelbar", Vector2i(480, 0), game.bar)
	game._on_options()
	await _settle(6)
	await _board("message", game._options)
	game._options.close()
	game._show_port_info(home)
	await _settle(10)
	await _board("harbour2", game._port_card)
	game._port_card.visible = false


# --- The harbor, its boards, the kontor and the town -----------------------------------------------

func _harbor() -> void:
	var home := str(game.current_port_id)
	var port := world.port_by_id(home)
	game._show_harbor(home)
	world.gold += 500000
	var fleets: Array[String] = []
	# The yard sells one of a kind at a time: here it has the next ready at once.
	var ready := func(hull: String) -> void: (port["yard_work"] as Dictionary)[hull] = 1
	for hulls: Array in [["galleon", "frigate", "corvette", "fluyt", "brig", "galleon", "frigate", "corvette"], ["frigate", "brig", "fluyt"]]:
		ready.call(hulls[0])
		var refused: String = Commands.FoundFleet.new(home, hulls[0]).apply(world)
		assert(refused == "", refused)
		fleets.append(str(world.fleets.back()["id"]))
		for hull: String in hulls.slice(1):
			ready.call(hull)
			Commands.BuyShip.new(fleets.back(), home, hull).apply(world)
		Commands.AutoFit.new(fleets.back()).apply(world)
	port["yard_work"] = {}
	ready.call("frigate")
	ready.call("fluyt")
	for hull: String in ["galleon", "brig"]:
		Commands.OrderHull.new(home, hull).apply(world)
		port["yard_work"][hull] = ceili(port["yard_work"][hull] * (0.8 if hull == "galleon" else 0.3))
	world.gold = 84250
	for index in 2:
		Commands.BuyGood.new(fleets[index], home, str(port["produces"][index]), 6 - 2 * index).apply(world)
	_clear_boxes()
	game._show_harbor(home)
	game.harbor.selected_fleet = fleets[0]
	game.selected_fleet_id = fleets[0]
	await _settle(40)
	_hide(_of_size(game.harbor._fit, Vector2(234, 280)))
	await _screen("hafen4", SCREEN)
	game._on_building("fort")
	await _settle(6)
	await _board("festung", _of_size(game.harbor._fit, Vector2(234, 280)))
	game.harbor.fort_open = false
	_leave_ship()
	game._show_harbor(home)
	game._on_building("shipyard")
	await _settle(6)
	await _board("werft", game._market._fit, true)
	game._show_harbor(home)
	game.harbor.selected_fleet = fleets[0]
	game._on_building("market")
	_clear_boxes()
	game._market._kt_pick = [0, str(port["produces"][1])]
	game._market.show_market(world, home, fleets[0])
	game._market._kontor_move(0, 1, 2)
	await _settle(30)
	await _screen("kontor10", SCREEN, null, KONTOR_PARTS)
	game._show_harbor(home)
	game._show_transfer(fleets[0])
	game._market._tr_fleets = fleets.duplicate()
	game._market.refresh_transfer(world)
	await _settle(8)
	await _screen("transfer", SCREEN, null, TRANSFER_PARTS)
	game._show_harbor(home)
	await _town(port)
	game._show_chart()
	game.selected_fleet_id = fleets[0]
	game._show_fleet_card()
	await _settle(10)
	await _board("fleet", game._fleet_card)
	game._fleet_card.visible = false


func _town(port: Dictionary) -> void:
	var plots: Array = port["plots"]
	var owners: Array = []
	var ruins: Array = []
	for index in plots.size():
		plots[index] = str(port["produces"][index % 2]) if index % 3 != 2 else ""
		owners.append(("player" if index % 2 == 0 else "neutral") if plots[index] != "" else "")
		ruins.append("")
	port["plot_owners"] = owners
	port["plot_ruins"] = ruins
	game._show_plots()
	game.plots._signature = ""
	game.plots.refresh(world, str(port["id"]))
	_clear_boxes()
	await _settle(40)
	await _screen("makler", SCREEN)
	game.plots._on_slot(1, true)
	await _settle(6)
	await _board("prod1", game.plots._prod)
	game.plots._close_factory()


# --- A sea battle ----------------------------------------------------------------------------------

func _battle() -> void:
	game._show_chart()
	game._close_chart_boards()
	world.pending_battles.clear()
	world.reports.clear()
	var rival := str(Balance.owner_for(1))
	var mine := {"id": "fleet-9", "name": "Santa Clara", "port_id": "", "lane": [], "task": 2, "anchor": AT_SEA,
		"ships": [_ship("galleon"), _ship("frigate"), _ship("frigate"), _ship("corvette"), _ship("corvette"), _ship("brig")]}
	world.fleets.append(mine)
	var raider := {"id": rival + "-r", "owner": rival, "name": "Armada", "role": Planner.ORDER_WAR, "port_id": "", "lane": [],
		"anchor": AT_SEA, "ships": [_ship("frigate"), _ship("brig"), _ship("corvette"), _ship("galleon"), _ship("brig")]}
	(world.nations[rival]["fleets"] as Array).append(raider)
	FleetAI.engage(world, rival, raider, {"owner": "player", "fleet": mine})
	await _settle(10)
	while game._battle_intro._lowpoly_path != "":
		await process_frame
	await _settle(30)
	await _screen("ginfo", SCREEN)
	game._battle_intro.start.emit()
	await _settle(6)
	var sea: Control = game._sea_battle
	var panel := RosePanel.new()
	view.add_child(panel)
	panel.battle = sea.battle
	panel.human_side = sea.human_side
	panel.visible = true
	panel.speed = 9
	panel.scale = Vector2(FULL, FULL)
	await _settle(4)
	await _board("windrose", panel)
	panel.queue_free()
	sea.cpu = true
	sea.battle.auto_sides[sea.human_side] = true
	sea.speed = sea.SPEED_LEVELS - 1
	for _frame in SEA_ROUNDS:
		await process_frame
		if game._battle_results.visible:
			break
	print("the battle's result: ", sea.battle.result)
	var results: Control = game._battle_results
	results.phase = 1
	results.queue_redraw()
	await _settle(20)
	await _screen("gbilanz", SCREEN)
	results.visible = false
	sea.visible = false
	game._battle_intro.visible = false
	_clear_boxes()
	game._report_dim.visible = false


## The battle's corner with the wind rose, without the sea.
class RosePanel extends "res://src/view/battle/sea_battle.gd":
	func _process(_delta: float) -> void:
		pass

	func _draw() -> void:
		_draw_panel()


# --- The book --------------------------------------------------------------------------------------

func _book() -> void:
	for page: Array in [["info3", "goal", 0], ["waren", "ships", 1], ["lander", "countries", 0], ["gefecht", "war", 0], ["win", "war", 1],
			["verm", "assets", 0], ["ausgaben", "spending", 0]]:
		game._market.leave_branch()
		game._show_info(page[1], "")
		game._market.show_info(world, page[1], "", page[2])
		await _settle(10)
		await _screen(page[0], SCREEN)
		if page[0] == "info3":
			# The ink and the quill stand between the two parts of the page.
			for child in game._market._fit.get_children():
				if child is TextureRect and (child as TextureRect).position == Vector2(65, 320):
					child.visible = false
			await _screen("thema", Vector2i(201, 351), null, [], Rect2(0, 0, 201, 351))
			await _screen("info2", Vector2i(300, 328), null, [], Rect2(215, 5, 425, 464.67))


# --- What is drawn for the page ---------------------------------------------------------------------

func _small() -> void:
	if language != "no":
		return
	# The four columns of the hold (hdm033).
	for column: Array in [["canon", "guns", "0000", 0], ["mann", "crew", "00", 9], ["munition", "shot", "0000", 0], ["proviant", "provisions", "00", 9]]:
		var hold := Control.new()
		hold.scale = Vector2(FULL, FULL)
		view.add_child(hold)
		for arrow in 2:
			HoldBoard.picture(hold, Style.sheet_region("res://assets/ui/arrows.png", 2 + arrow, Vector2i(17, 11), 4), Vector2(8, 2 + 51 * arrow))
		HoldBoard.text(hold, column[2], Rect2(-10, 11, 53, 18), HORIZONTAL_ALIGNMENT_CENTER, column[3])
		HoldBoard.picture(hold, Style.armory_icon(int(HoldBoard.Harbor.HOLD_ICONS[column[1]])), Vector2(5, 27))
		await _settle(3)
		await _screen(column[0], Vector2i(33, 66), hold, [], Rect2(0, 0, 33, 66))
		hold.queue_free()
	var trade := TradeRing.new()
	trade.chart = HelpChart.picture("world01", view)
	while trade.chart == null:
		await process_frame
		trade.chart = HelpChart.picture("world01", view)
	trade.size = STAGE
	trade.scale = Vector2(FULL, FULL)
	view.add_child(trade)
	await _settle(3)
	await _screen("worldmap", Vector2i(300, 225), trade)
	trade.queue_free()


## The triangle of trade between Europe, Africa and America on the historical chart (hdm021).
class TradeRing extends Control:
	const PORTS := ["Portsmouth", "El Mina", "Jamestown"]
	const STEP := 11.0
	var chart: Texture2D

	func _draw() -> void:
		draw_texture_rect(chart, Rect2(Vector2.ZERO, size), false)
		var spots: Array[Vector2] = []
		for port in HelpChart.ports("world01", func(_name: String) -> float: return 0.0, 0.0):
			if port["name"] in PORTS:
				spots.append(Vector2(port["spot"]) / HelpChart.SIZE * size)
		assert(spots.size() == 3)
		for index in 3:
			var from := spots[index]
			var to := spots[(index + 1) % 3]
			var count := int(from.distance_to(to) / STEP)
			for dot in range(1, count):
				var at := from.lerp(to, float(dot) / count)
				draw_circle(at, 3.4, Color("3a2412"), true, -1.0, true)
				draw_circle(at, 2.4, Color("ffe27a"), true, -1.0, true)
		for spot in spots:
			draw_circle(spot, 8.0, Color("3a2412"), true, -1.0, true)
			draw_circle(spot, 6.4, Color("d8342a"), true, -1.0, true)


## The numbers the page counts through, each at the corner of what it stands for.
class Parts extends Control:
	const EDGE := Color("2a1a0c")
	const PAPER := Color("f6e6bd")
	const DISC := 12.0
	# Kept here: a font nothing holds is gone before it is drawn, and boxes stand for the letters.
	var font: Font = load("res://assets/fonts/EBGaramond.ttf")
	var parts: Array = []

	func _draw() -> void:
		var frame := StyleBoxFlat.new()
		frame.draw_center = false
		frame.set_corner_radius_all(7)
		frame.anti_aliasing = true
		for wide: Array in [[5, EDGE], [2, PAPER]]:
			frame.set_border_width_all(wide[0])
			frame.border_color = wide[1]
			for part: Array in parts:
				draw_style_box(frame, (part[1] as Rect2).grow(wide[0] * 0.5))
		for part: Array in parts:
			var place: Rect2 = part[1]
			var at := place.position + place.size * (part[2] as Vector2)
			draw_circle(at, DISC + 1.5, EDGE, true, -1.0, true)
			draw_circle(at, DISC, PAPER, true, -1.0, true)
			# Drawn large and brought down: the letters are not drawn anew at the viewport's scale.
			draw_set_transform(at, 0.0, Vector2(0.2, 0.2))
			draw_string(font, Vector2(-100, 33), str(part[0]), HORIZONTAL_ALIGNMENT_CENTER, 200, 100, EDGE)
			draw_set_transform(Vector2.ZERO)


# --- The shots --------------------------------------------------------------------------------------

func _wanted(name: String) -> bool:
	return only.is_empty() or only.has(name)


## The whole stage, or `cut` of it, at `size` in the page; of one node alone when `alone` is given. A height of
## none follows what there is of the node.
func _screen(name: String, size: Vector2i, alone: CanvasItem = null, parts: Array = [], cut := Rect2(Vector2.ZERO, STAGE)) -> void:
	if not _wanted(name):
		_show_again()
		return
	var marks: Parts
	if not parts.is_empty():
		marks = Parts.new()
		marks.parts = parts
		marks.scale = Vector2(FULL, FULL)
		var layer := CanvasLayer.new()
		layer.layer = 100
		view.add_child(layer)
		layer.add_child(marks)
	var image := await _shot(alone)
	if marks != null:
		marks.get_parent().queue_free()
	var part := Rect2i(cut.position * FULL, cut.size * FULL)
	if size.y == 0:
		var used := image.get_used_rect()
		part = Rect2i(0, used.position.y, image.get_width(), used.size.y)
		size.y = roundi(float(size.x) * part.size.y / part.size.x)
	image = image.get_region(part)
	if image.get_size() != size * FULL:
		image.resize(size.x * FULL, size.y * FULL, Image.INTERPOLATE_LANCZOS)
	_write(name, image)


## A board alone, as large in the page as in the game. `keep` holds the pictures behind it out.
func _board(name: String, alone: CanvasItem, keep := false) -> void:
	if not _wanted(name):
		_show_again()
		return
	if keep:
		# The yard's board lies on the kontor's stage: the big picture and the door are not of it.
		for child in alone.get_children():
			if child is Control and child.visible and (child as Control).size.x >= STAGE.x:
				_hide(child)
	var image := await _shot(alone)
	var used := image.get_used_rect()
	var from := Vector2i((Vector2(used.position) / FULL).floor())
	var to := Vector2i((Vector2(used.end) / FULL).ceil())
	_write(name, image.get_region(Rect2i(from * FULL, (to - from) * FULL)))


func _shot(alone: CanvasItem) -> Image:
	if alone != null:
		_isolate(view, alone)
	Style.settle(-1)
	await _settle(4)
	await RenderingServer.frame_post_draw
	var image := view.get_texture().get_image()
	_show_again()
	image.convert(Image.FORMAT_RGBA8)
	return image


func _write(name: String, image: Image) -> void:
	var clear := image.detect_alpha() != Image.ALPHA_NONE
	if clear:
		_even(image)
	else:
		image.convert(Image.FORMAT_RGB8)
	var plain := name in ["canon", "mann", "munition", "proviant", "windrose", "worldmap"]
	image.save_webp(ProjectSettings.globalize_path(OUT + name + ("" if plain or language == "no" else "_" + language) + ".webp"), true, QUALITY)
	print("SHOT ", name, " ", image.get_size() / FULL, " clear" if clear else "")


## The viewport's colours are laid on nothing, so where a pixel is half clear its colour is half dark: here it is
## brought back.
func _even(image: Image) -> void:
	var size := image.get_size()
	var bytes := image.get_data()
	for at in range(3, bytes.size(), 4):
		var alpha := bytes[at]
		if alpha > 0 and alpha < 255:
			for colour in range(at - 3, at):
				bytes[colour] = mini(255, roundi(bytes[colour] * 255.0 / alpha))
	image.set_data(size.x, size.y, false, Image.FORMAT_RGBA8, bytes)


func _isolate(node: Node, alone: CanvasItem) -> void:
	for child in node.get_children():
		if child == alone:
			continue
		if child.is_ancestor_of(alone):
			if child is CanvasItem:
				var was: Color = child.self_modulate
				child.self_modulate.a = 0.0
				_undo.append(func() -> void: child.self_modulate = was)
			_isolate(child, alone)
		elif not (child is CanvasItem or child is CanvasLayer):
			_isolate(child, alone)
		elif child.visible:
			_hide(child)


func _of_size(parent: Node, size: Vector2) -> Control:
	for child in parent.get_children():
		if child is Control and (child as Control).size == size and child.visible:
			return child
	return null


func _show_again() -> void:
	for undo in _undo:
		undo.call()
	_undo.clear()


func _hide(node: Node) -> void:
	node.visible = false
	_undo.append(func() -> void: node.visible = true)


# --- The game ---------------------------------------------------------------------------------------

func _play(rounds: int) -> void:
	var stops := world.stop_for_battles
	world.stop_for_battles = false
	world.stop_mid_step = false
	for _step in rounds * Balance.ROUND_STEPS:
		world.apply_orders()
		world.tick_step()
		var guard := 0
		while world.rounds_open and guard < 50:
			guard += 1
			world.run_rounds()
			world.reports.clear()
		world.seat_due = false
		world.reports.clear()
	world.stop_for_battles = stops


## No fleet or ship is chosen, so no board of one lies on the harbor.
func _leave_ship() -> void:
	game.harbor.selected_fleet = ""
	game.harbor.selected_ship = -1
	game.selected_fleet_id = ""


func _clear_boxes() -> void:
	game._first_help.visible = false
	game._report.visible = false
	game._news_box.visible = false
	if game._chronicle != null and game._chronicle.visible:
		game._chronicle.close()


func _ship(kind: String) -> Dictionary:
	var guns: int = {"galleon": 30, "frigate": 24, "corvette": 16}.get(kind, 8)
	return {"type": kind, "name": kind.capitalize(), "crew": 60 + guns * 9, "guns": guns, "gun_type": 2, "shot": 300, "morale": 0,
		"provisions": 8000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}


func _settle(frames: int) -> void:
	for _i in frames:
		await process_frame

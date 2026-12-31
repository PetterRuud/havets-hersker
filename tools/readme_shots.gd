extends SceneTree

## The README's pictures: a game on Østersjøen played ROUNDS on by the computers, then the chart
## with a fleet's card, a harbor, its kontor, its town and a sea battle, in the classic look or in
## "Grafikk: ny", in the language the game comes up in. Writes docs/screenshots/<scene>-<look>.jpg (docs/ has a .gdignore). Needs a
## window, once for each look:
##
##   Godot --path . --resolution 1280x960 -s tools/readme_shots.gd [-- ny]
##
## With "page" the same for the web page: wide and without loss to .shots/page/. With "top" as well only the
## harbor without its boards, for the top of the page, which wants its own width from the start. None of them
## needs a window in front (tools/godot_quiet.py). tools/page_pictures.py makes the page's files of them:
##
##   python3 tools/godot_quiet.py --path . --resolution 1920x1080 -s tools/readme_shots.gd -- page [ny]
##   python3 tools/godot_quiet.py --path . --resolution 2560x1080 -s tools/readme_shots.gd -- page top ny
##
## With "table" only the charts, all eleven, on the captain's table, as wide:
##
##   python3 tools/godot_quiet.py --path . --resolution 2560x1080 -s tools/readme_shots.gd -- page table ny
##
## With "film" too, the harbor or the battle is played instead, every frame of it to .shots/page/film/ (tools/page_films.py
## makes the page's films of them):
##
##   python3 tools/godot_quiet.py -t 1200 --path . --fixed-fps 30 --resolution 2560x1080 -s tools/readme_shots.gd -- page top film ny
##   python3 tools/godot_quiet.py -t 1200 --path . --fixed-fps 30 --resolution 1920x1080 -s tools/readme_shots.gd -- page battle film ny

const OUT := "res://docs/screenshots/"
const PAGE_OUT := "res://.shots/page/"
## The harbor's fleet card begins here on the 640 x 480 screen.
const CARD_LEFT := 400.0
const QUALITY := 0.88
## Østersjøen, the board's default chart (the last of the list).
const CHART := 10
## The charts on the table have been played this long, so the nations have ports of their own.
const TABLE_ROUNDS := 72
## Open sea off the home port on Østersjøen, where the chart's fleet lies.
const AT_SEA := Vector2(203, 202)
## Rounds the computers play before the pictures, so the ports have stock and the sea has fleets.
const ROUNDS := 18
## The battle's picture is taken this long, by the battle's clock, after the fleets are within
## BATTLE_GAP of each other in the field's own pixels: both sides hit, balls in the air.
const BATTLE_GAP := 130.0
const BATTLE_CLOCK := 148
## The frames of a film for the page, at --fixed-fps 30.
const TOP_FRAMES := 390
const BATTLE_FRAMES := 540

var game: Node
var look := "classic"
var page := false
var only_top := false
var only_table := false
var only_battle := false
var film := false


func _initialize() -> void:
	look = "ny" if OS.get_cmdline_user_args().has("ny") else "classic"
	page = OS.get_cmdline_user_args().has("page")
	only_top = OS.get_cmdline_user_args().has("top")
	only_table = OS.get_cmdline_user_args().has("table")
	only_battle = OS.get_cmdline_user_args().has("battle")
	film = OS.get_cmdline_user_args().has("film")
	GameText.set_language(GameText.FIRST)
	GraphicsOptions.scenes = look == "ny"
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(PAGE_OUT if page else OUT))
	game = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await _settle(30)

	if only_table:
		await _save_tables()
		quit()
		return

	var menu: Control = game._start_menu
	menu.settings.merge({"map": CHART, "year": 1500, "seed": 1540}, true)
	menu.fresh = true
	menu.new_game.emit(menu.settings.duplicate(true))
	menu.visible = false
	game._on_menu_start()
	await _settle(4)
	_clear_boxes()
	var world: World = game.world
	_play(world, ROUNDS)
	world.gold = maxi(world.gold, 250000)
	var home := str(game.current_port_id)
	# The harbor with a fleet of every hull, then its kontor.
	game._show_harbor(home)
	await _settle(4)
	game._on_buy_ship("galleon", true)
	var fleet_id := str(game.selected_fleet_id)
	for hull in ["frigate", "corvette", "brig", "fluyt"]:
		game._on_buy_ship(hull, false)
	Commands.AutoFit.new(fleet_id).apply(world)
	_clear_boxes()
	game._show_harbor(home)
	await _settle(40)
	if only_top:
		await _save_top()
		quit()
		return
	await _save("harbor")
	game.harbor.selected_fleet = fleet_id
	_load_goods(world, home, fleet_id)
	game._on_building("market")
	game._market.kontor_ship = -1  # the whole fleet, not the ship marked in the harbor
	game._market.show_market(world, home, fleet_id)
	_clear_boxes()
	await _settle(30)
	await _save("kontor")
	if OS.get_cmdline_user_args().has("kontor"):
		quit()
		return

	# The town, most of its lots built, by the player and two rivals.
	var port := world.port_by_id(home)
	var produces: Array = port.get("produces", [])
	var plots: Array = port["plots"]
	var owners: Array = []
	var ruins: Array = []
	for i in plots.size():
		var built := i % 4 != 3 and not produces.is_empty()
		plots[i] = str(produces[i % produces.size()]) if built else ""
		owners.append((Balance.owner_for(i % 3) if i % 5 == 4 else "player") if built else "")
		ruins.append("")
	port["plot_owners"] = owners
	port["plot_ruins"] = ruins
	game._show_harbor(home)
	game._show_plots()
	game.plots._signature = ""
	game.plots.refresh(world, home)
	_clear_boxes()
	await _settle(40)
	await _save("town")

	# The chart, the fleet at sea with its card open.
	var fleet: Dictionary = world.fleet_by_id(fleet_id)
	fleet["port_id"] = ""
	fleet["anchor"] = AT_SEA
	fleet["lane"] = []
	game.selected_fleet_id = fleet_id
	game._show_chart()
	game._refresh()
	game._show_fleet_card()
	_clear_boxes()
	await _settle(40)
	await _save("chart")

	# A sea battle: a rival's war fleet meets an armed fleet of the player's, both sides sailed
	# by the computer, the view kept on the ships.
	game._close_modal()
	fleet["port_id"] = home
	world.pending_battles.clear()
	world.reports.clear()
	var rival := ""
	for owner: String in world.nations:
		if owner != "player" and owner != "pirates":
			rival = owner
			break
	var mine := {"id": "fleet-9", "name": "Santa Clara", "port_id": "", "lane": [], "task": 2, "anchor": AT_SEA,
		"ships": [_ship("galleon"), _ship("frigate"), _ship("frigate"), _ship("corvette")]}
	world.fleets.append(mine)
	var raider := {"id": rival + "-r", "owner": rival, "name": "Armada", "role": Planner.ORDER_WAR, "port_id": "", "lane": [],
		"anchor": AT_SEA, "ships": [_ship("frigate"), _ship("brig"), _ship("corvette"), _ship("galleon")]}
	(world.nations[rival]["fleets"] as Array).append(raider)
	FleetAI.engage(world, rival, raider, {"owner": "player", "fleet": mine})
	await _settle(40)
	game._battle_intro.start.emit()
	await _settle(6)
	var sea: Control = game._sea_battle
	sea.cpu = true
	sea.battle.auto_sides[sea.human_side] = true
	# The approach at the top speed, then the fight at the speed a battle starts with.
	sea.speed = sea.SPEED_LEVELS - 1
	for _frame in 20000:
		_follow(sea)
		await process_frame
		if _gap(sea) < BATTLE_GAP or sea.battle.result >= 0:
			break
	sea.speed = sea.start_speed()
	var shot_at: int = sea.battle.clock + BATTLE_CLOCK
	for _frame in 20000:
		_follow(sea)
		await process_frame
		if sea.battle.clock >= shot_at or sea.battle.result >= 0:
			break
	if film:
		await _record("battle", BATTLE_FRAMES, func() -> void: _follow(sea))
	else:
		await _save("battle")
	quit(0)


## The world played on by the computers alone, as tools/profile_months.gd does it.
func _play(world: World, rounds: int) -> void:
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


## Goods in the town's storage and in the fleet's holds, for the kontor.
func _load_goods(world: World, port_id: String, fleet_id: String) -> void:
	var port := world.port_by_id(port_id)
	var made: Array = port.get("produces", [])
	for i in made.size():
		world.set_stock(port, "player", str(made[i]), [18, 7, 12, 25][i % 4])
	var ids: Array = world.goods.keys().filter(func(id: String) -> bool: return id not in made)
	var ships: Array = world.fleet_by_id(fleet_id)["ships"]
	for at in ships.size():
		var ship: Dictionary = ships[at]
		for i in 4:
			var good := str(ids[(at + i * 2) % ids.size()])
			var count := mini(2 if str(ship["type"]) != "galleon" else 5 - i, world.ship_good_room(ship, good))
			if count > 0:
				(ship["cargo"] as Dictionary)[good] = count


## The least distance between a ship of the player's and a foe's, both still fighting.
func _gap(sea: Control) -> float:
	var least := INF
	for mine: Dictionary in sea.battle.units:
		if str(mine.get("owner", "")) != "player" or int(mine["state"]) != BattleSim.FIGHTING:
			continue
		for foe: Dictionary in sea.battle.units:
			if str(foe.get("owner", "")) != "player" and int(foe["state"]) == BattleSim.FIGHTING:
				least = minf(least, Vector2(mine["pos"]).distance_to(Vector2(foe["pos"])))
	return least


## The battle's view on the middle of the ships still fighting.
func _follow(sea: Control) -> void:
	var sum := Vector2.ZERO
	var count := 0
	for unit: Dictionary in sea.battle.units:
		if int(unit["state"]) == BattleSim.FIGHTING:
			sum += Vector2(unit["pos"])
			count += 1
	if count > 0:
		sea.center_on(sea.picture_at(sum / count))


## The boxes a new game and a first visit put up, which the pictures leave out.
func _clear_boxes() -> void:
	game._first_help.visible = false
	game._report.visible = false
	game._news_box.visible = false
	if game._chronicle != null and game._chronicle.visible:
		game._chronicle.close()


func _ship(kind: String) -> Dictionary:
	return {"type": kind, "name": kind.capitalize(), "crew": 100, "guns": 20, "gun_type": 2, "shot": 300, "morale": 0,
		"provisions": 2000, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}


## The harbor with nothing over it: no title, and no fleet's card.
func _save_top() -> void:
	var over: Array = [game.get_node("Ui"), game.harbor._overlay]
	for node: Node in game.harbor._fit.get_children():
		if (node is TextureRect or node is BoardPicture) and (node as Control).position.x >= CARD_LEFT:
			over.append(node)
	for node in over:
		node.visible = false
	if film:
		await _record("top", TOP_FRAMES, func() -> void: pass)
	else:
		await _save("top")


## Each chart on the table: table1 ... table11, in the order of worlds.json.
func _save_tables() -> void:
	var menu: Control = game._start_menu
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	for index in charts.size():
		menu.settings.merge({"map": index, "year": 1500, "seed": 1540}, true)
		menu.fresh = true
		menu.new_game.emit(menu.settings.duplicate(true))
		menu.visible = false
		game._on_menu_start()
		await _settle(4)
		_clear_boxes()
		_play(game.world, TABLE_ROUNDS)
		game._show_chart()
		_clear_boxes()
		await _settle(40)
		await _save("table%d" % (index + 1))


func _record(scene: String, frames: int, each: Callable) -> void:
	var folder := ProjectSettings.globalize_path(PAGE_OUT + "film/%s/" % scene)
	DirAccess.make_dir_recursive_absolute(folder)
	Style.settle(-1)
	for index in frames:
		each.call()
		await process_frame
		await RenderingServer.frame_post_draw
		root.get_viewport().get_texture().get_image().save_jpg(folder + "%04d.jpg" % index, 0.96)
	print("FILM ", scene, " ", frames)


func _save(scene: String) -> void:
	if only_battle and scene != "battle":
		return
	Style.settle(-1)
	await _settle(2)
	await RenderingServer.frame_post_draw
	var picture := root.get_viewport().get_texture().get_image()
	if page:
		picture.save_png(ProjectSettings.globalize_path(PAGE_OUT + "%s-%s.png" % [scene, look]))
	else:
		picture.save_jpg(ProjectSettings.globalize_path(OUT + "%s-%s.jpg" % [scene, look]), QUALITY)
	print("SHOT ", scene, "-", look)


func _settle(frames: int) -> void:
	for _i in frames:
		await process_frame

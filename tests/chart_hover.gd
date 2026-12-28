extends SceneTree

# FUN_000dd750's font pairs, the route of the fleet under the mouse (0x9a4af) and the wheel's
# ring (FUN_000837a0).
func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	var world: World = game.world
	var failed := []
	# The font under the mouse: orange 0 to yellow 1, and back.
	var line := Button.new()
	Style.label_font(line, 0)
	root.add_child(line)
	line.mouse_entered.emit()
	if line.get_theme_font("font") != GFont.numbered(1).font:
		failed.append("no yellow under the mouse")
	line.mouse_exited.emit()
	if line.get_theme_font("font") != GFont.numbered(0).font:
		failed.append("the orange did not come back")
	line.disabled = true
	line.mouse_entered.emit()
	if line.get_theme_font("font") != GFont.numbered(0).font:
		failed.append("a disabled line lit")
	var large := Button.new()
	Style.label_font(large, 2)
	root.add_child(large)
	large.mouse_entered.emit()
	if large.get_theme_font("font") != GFont.numbered(3).font:
		failed.append("the large font did not light")
	# The ring runs over the round's 64 steps and the album's 71 frames.
	var Bar := load("res://src/view/map/bar.gd")
	if Bar.ring_frame(0) != 0 or Bar.ring_frame(32) != 35 or Bar.ring_frame(64) != 70:
		failed.append("ring frames %d %d" % [Bar.ring_frame(32), Bar.ring_frame(64)])
	world.step_in_round = 1
	if world.round_step() != 0:
		failed.append("round step on day 1: %d" % world.round_step())
	world.step_in_round = Balance.ROUND_STEPS
	if world.round_step() != Balance.ROUND_STEPS:
		failed.append("round step on the last day: %d" % world.round_step())
	world.step_in_round = 1
	# FUN_0010f020 passes between land corners, so the North Sea joins the Baltic, and fast.
	var london: Dictionary = world.port_by_id("london")
	var far: Dictionary = world.port_by_id("stockholm")
	if not london.is_empty() and not far.is_empty():
		var started := Time.get_ticks_msec()
		if world.sea_leg(Vector2(london["water"]), Vector2(far["water"])).is_empty():
			failed.append("no route into the Baltic")
		if Time.get_ticks_msec() - started > 200:
			failed.append("the route took %d ms" % (Time.get_ticks_msec() - started))
	# The marker walks a day's way a map cell at a time, on any map.
	var walker := {"id": "walker", "ships": [], "port_id": "", "lane": [Vector2(100, 100), Vector2(164, 100)], "segment": 0, "segment_progress": 0.0}
	world.fleets.append(walker)
	var board = game.chart
	board.before_step()
	walker["segment_progress"] = 40
	var cell := float(world.sea_cell)
	var last := Vector2(-1, -1)
	var biggest := 0.0
	for tenth in 21:
		board.step_share = tenth / 20.0
		var at: Vector2 = board._sailing_at(walker)
		if last.x >= 0.0:
			biggest = maxf(biggest, at.distance_to(last))
		last = at
	if biggest > cell:
		failed.append("the marker hopped %.1f" % biggest)
	if absf(last.x - 164.0) > cell:
		failed.append("the marker ended at %s" % str(last))
	world.fleets.erase(walker)
	board.step_share = 1.0
	# The chart's list lights the row under the mouse.
	var list := ObjectList.new()
	root.add_child(list)
	list.open([{"kind": "fleet", "id": "a", "name": "Flåte A", "owner": "player"}, {"kind": "port", "id": "b", "name": "London", "owner": "player"}], "a")
	var over := InputEventMouseMotion.new()
	over.position = list.ROW_AT + Vector2(10, list.ROW_SIZE.y + 5)
	list._gui_input(over)
	if list._rows[1].get_theme_font("font") != GFont.numbered(1).font or list._rows[0].get_theme_font("font") != GFont.numbered(0).font:
		failed.append("the list did not light the row")
	list._light_row(-1)
	if list._rows[1].get_theme_font("font") != GFont.numbered(0).font:
		failed.append("the row stayed lit")
	list.free()
	# Only the viewer's own fleet under the mouse has a route to show.
	var chart = game.chart
	game._show_harbor(game.current_port_id)
	game._on_buy_ship("fluyt", true)
	if world.fleets.is_empty():
		failed.append("no fleet to hover")
	else:
		chart._hovered_fleet_id = str(world.fleets[0]["id"])
		if chart._hover_course().is_empty():
			failed.append("the hovered fleet has no course")
		chart.routing = true
		if not chart._hover_course().is_empty():
			failed.append("hover course while routing")
		chart.routing = false
		chart._hovered_fleet_id = "nobody"
		if not chart._hover_course().is_empty():
			failed.append("a stranger's course")
	# FUN_00088770: the object shows for a fleet in the harbor where it waits, and not after loading.
	var job = world.missions
	job.phase = "active"
	job.stage = "waiting"
	job.start_port = str(world.fleets[0].get("port_id", ""))
	job._by_id[9999] = {"object": "krone"}
	job.mission_id = 9999
	if not job.waiting_at(job.start_port) or job.object_frame() != 5:
		failed.append("the object does not wait: %d" % job.object_frame())
	if not job.can_pick_up(world, str(world.fleets[0]["id"])):
		failed.append("the fleet in the harbor cannot load it")
	if job.waiting_at("nowhere"):
		failed.append("the object waits everywhere")
	# Seen in DOSBox at Shannon: off the harbor's mouth the object shows greyed and cannot be loaded;
	# docked it is lit.
	world.fleets[0]["at_gate"] = true
	if job.can_pick_up(world, str(world.fleets[0]["id"])):
		failed.append("the object loads at the harbor's mouth")
	game.selected_fleet_id = str(world.fleets[0]["id"])
	game._show_fleet_card()
	if not game._fleet_card._mission.visible or game._fleet_card._mission_lit:
		failed.append("the object is not shown greyed at the mouth")
	world.fleets[0].erase("at_gate")
	game._show_fleet_card()
	if not game._fleet_card._mission_lit:
		failed.append("the object is not lit in port")
	game._fleet_card.visible = false
	# The kontor: a click only chooses the object, the arrow moves it, and it can go back on that visit.
	var carrier_id := str(world.fleets[0]["id"])
	var kontor = game._market
	game.selected_fleet_id = carrier_id
	game.current_port_id = job.start_port
	kontor.visible = true
	kontor.show_market(world, job.start_port, carrier_id)
	var object_cell: Button = null
	for child in kontor._fit.get_children():
		if child.has_meta("mission_cell") and int(child.get_meta("mission_cell")) == 0:
			object_cell = child
	if object_cell == null:
		failed.append("the object is not in the kontor")
	else:
		object_cell.pressed.emit()
		if job.bears(world, carrier_id):
			failed.append("a click loaded the object")
		kontor._kontor_move(0, 1, 1)
		if not job.bears(world, carrier_id):
			failed.append("the arrow did not load the object")
		if job.waiting_at(job.start_port):
			failed.append("the object still waits after loading")
		var aboard := false
		for child in kontor._fit.get_children():
			if child.has_meta("mission_cell") and int(child.get_meta("mission_cell")) == 1:
				aboard = true
		if not aboard:
			failed.append("the object is not in the fleet's column")
		kontor._kontor_move(0, -1, 1)
		if job.bears(world, carrier_id) or not job.waiting_at(job.start_port):
			failed.append("the object did not go back")
		kontor._kontor_move(0, 1, 1)
		kontor._kt_object_moved = false
		kontor._kontor_move(0, -1, 1)
		if not job.bears(world, carrier_id):
			failed.append("the object went back on a later visit")
	kontor.visible = false
	# 0xa2bb0: the fleet card's kontor opens for that fleet, not the last harbor's fleet.
	game.harbor.selected_fleet = "fleet-stale"
	game.selected_fleet_id = carrier_id
	game._show_fleet_card()
	game._open_kontor_at_berth()
	if kontor._kt_fleet != carrier_id or game.selected_fleet_id != carrier_id:
		failed.append("the card's kontor took fleet %s" % kontor._kt_fleet)
	game._close_modal()
	kontor.visible = false
	# On success the letter opens by itself, once, and the clock stops.
	game._market.visible = false
	game.screen = game.Screen.CHART
	world.paused = false
	game._missions.visible = false
	job.phase = "success"
	# The arrival's news is read first; the letter waits for it.
	world.reports.append({"title": "News", "body": "Destination reached"})
	game._show_mission_result()
	if game._missions.visible:
		failed.append("the letter opened under the news")
	world.reports.clear()
	game._show_mission_result()
	if not game._missions.visible or not world.paused:
		failed.append("the success letter did not open")
	game._missions.visible = false
	game._show_mission_result()
	if game._missions.visible:
		failed.append("the letter opened twice")
	# A failed order's letter opens by itself too.
	job.phase = ""
	game._show_mission_result()
	world.paused = false
	job.phase = "failed"
	game._show_mission_result()
	if not game._missions.visible or not world.paused:
		failed.append("the failure letter did not open")
	game._missions.visible = false
	job.phase = ""
	job.stage = ""
	job.mission_id = 0
	# One board at a time: the harbor and the kontor shut the chart's boards, and news does not
	# put a fleet card over the kontor (it had taken the kontor's clicks).
	var berth_id := str(world.fleets[0].get("port_id", ""))
	game.screen = game.Screen.CHART
	game.selected_fleet_id = carrier_id
	game._show_fleet_card()
	game.chart.open_list("fleet", carrier_id)
	game._show_harbor(berth_id)
	if game._fleet_card.visible or game._port_card.visible or game._missions.visible:
		failed.append("a chart board stayed over the harbor")
	game._show_chart()
	game.selected_fleet_id = carrier_id
	game._show_fleet_card()
	game._open_kontor_at_berth()
	if game._fleet_card.visible or not game._market.visible:
		failed.append("the fleet card stayed over the kontor")
	world.reports.clear()
	world.reports.append({"title": "News", "body": "In.", "film": "escrd09", "fleet_id": carrier_id})
	game._present_report()
	if game._fleet_card.visible:
		failed.append("news opened the fleet card over the kontor")
	game._dismiss_report()
	world.reports.clear()
	game._close_modal()
	# An own fleet's marker is the country's colour, also when its colour is not a name (the
	# tests' Color.WHITE, kept in saves made from them): Spain's is the yellow 2, not England's red.
	var was_nation := Balance.player_nation
	Balance.player_nation = 2
	for color in ["red", Color.WHITE]:
		if game.chart._fleet_icon({"id": "own", "color": color}) != 2:
			failed.append("Spain's fleet with colour %s is icon %d" % [color, game.chart._fleet_icon({"id": "own", "color": color})])
	if game.chart._fleet_icon({"id": "theirs", "owner": "england"}) != 0:
		failed.append("England's fleet is not red")
	Balance.player_nation = was_nation
	print("CHART HOVER OK" if failed.is_empty() else "CHART HOVER FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

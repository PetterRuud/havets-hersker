extends SceneTree

## The port card's town box (FUN_0009fea0, seen on the real game 2026-11-09): the book's harbor
## picture behind it, the taxes as the book counts them with the coin and no thousands point, and
## the people's mood by the unrest (FUN_000adf00).
func _initialize() -> void:
	var failed := []
	var game: Node = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	for _i in 3:
		await process_frame
	game._on_menu_new_game({"map": 10, "year": 1500, "level": 0, "seed": 1540})
	game._start_menu.visible = false
	game._on_menu_start()
	var card = game._port_card
	game._show_port_info("hamburg")
	var port: Dictionary = game.world.port_by_id("hamburg")
	port["population"] = 15091
	card._show_town_figures()
	var texts: Array = card._info_box.get_children().filter(func(c: Node) -> bool: return c is Label).map(func(c: Label) -> String: return c.text)
	var tax := "%d$" % Balance.timed(15091 >> 2)
	if not tax in texts:
		failed.append("taxes %s not in %s" % [tax, texts])
	if Balance.time_fact == 0.5 and tax != "1886$":
		failed.append("Østersjøen's taxes %s, the real game showed 1886" % tax)
	var unrest: int = game.world.port_unrest(port)
	var expected := "aufstaendisch"
	for step in [[6, "sehr gluecklich"], [12, "gluecklich"], [18, "zufrieden"], [24, "unzufrieden"], [28, "sehr unzufrieden"]]:
		if unrest < int(step[0]):
			expected = str(step[1])
			break
	if not GameText.text("MAIN", expected) in texts:
		failed.append("mood for unrest %d" % unrest)
	if card._info_box.get_children().filter(func(c: Node) -> bool: return c.has_meta("backing")).size() != 1:
		failed.append("the picture behind the box")
	card._show_story()
	if card._info_box.get_children().filter(func(c: Node) -> bool: return c.has_meta("backing")).size() != 1:
		failed.append("the picture went with the story")
	# 0xa48b6..0xa490e: the picture's hints. A foreign port's fort still says Festning, though its
	# town cannot be entered; the player's own town says Havn.
	var foreign: Dictionary = {}
	var home: Dictionary = {}
	for one: Dictionary in game.world.ports:
		if foreign.is_empty() and str(one["owner"]) != "player" and BattleSim.fort_stands(one):
			foreign = one
		if home.is_empty() and str(one["owner"]) == "player":
			home = one
	var view: Control = card._view
	var motion := InputEventMouseMotion.new()
	if not foreign.is_empty():
		game.world.fleets = game.world.fleets.filter(func(f: Dictionary) -> bool: return str(f.get("port_id", "")) != str(foreign["id"]))
		game._show_port_info(str(foreign["id"]))
		motion.position = view.FORT_AT - Vector2(float(view.PANS[view.scene]), 0) + view.FORT * 0.5
		view._gui_input(motion)
		if view.mouse_filter != Control.MOUSE_FILTER_STOP or view.enterable or view.tooltip_text != GameText.text("MOUSE", "Festung"):
			failed.append("a foreign port's fort has no hint (%s)" % view.tooltip_text)
	game._show_port_info(str(home["id"]))
	motion.position = view.HARBOR_AT - Vector2(float(view.PANS[view.scene]), 0) + Vector2(view.HARBOR.x * 0.5, 4)
	if view.at_fort(motion.position):
		motion.position.x += view.HARBOR.x * 0.3
	view._gui_input(motion)
	if view.tooltip_text != GameText.text("MOUSE", "Hafenoberflaeche1") or view.tooltip_text != "Havn":
		failed.append("the own town has no Havn hint (%s)" % view.tooltip_text)
	# 1.3 0xf62e4: the town widget is 115 x 34 from picture x 406, so the strip left of it is water.
	var pan := Vector2(float(view.PANS[view.scene]), 0)
	if view.at_town(Vector2(398, 10) - pan) or not view.at_town(Vector2(410, 10) - pan) or view.at_town(Vector2(450, 41) - pan):
		failed.append("the town's area is not 115 x 34 at (406, 5)")
	# 0xb69f1..0xb6a83: every shipyard shows a finished hull on its slip (FUN_000d1f90), but the
	# number of hulls is written only on the player's own port (+0x13a). Seen on the real game
	# 2026-11-17: Stockholm, Swedish, a hull on the slip and no number.
	for one: Dictionary in [foreign_yard(game.world, false), foreign_yard(game.world, true)]:
		if one.is_empty():
			failed.append("no shipyard to try")
			continue
		one["yard_work"] = {"brig": 1}
		game._show_port_info(str(one["id"]))
		var own := str(one["owner"]) == "player"
		if not card._yard.visible or card._yard_count.text != ("1" if own else ""):
			failed.append("the yard number on %s port reads '%s'" % ["an own" if own else "a foreign", card._yard_count.text])
	print("PORT CARD INFO " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func foreign_yard(world: World, own: bool) -> Dictionary:
	for one: Dictionary in world.ports:
		if bool(one.get("has_shipyard", false)) and (str(one["owner"]) == "player") == own:
			return one
	return {}

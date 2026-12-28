extends SceneTree

# FUN_00045910 → FUN_00045c70: a fort at 99 damage or more with places left shows HFANIM, the
# smoking ruin, looping for as long as it lies in ruins (seen on the real game, 2026-11-09), with
# the fort widget hidden; one film, not one more each time the harbor is drawn, and none once the
# fort stands again. Demolishing is one way to get there.
func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	var failed := []
	var world: World = game.world
	var port: Dictionary = world.port_by_id(game.current_port_id)
	game._show_harbor(game.current_port_id)
	for _i in 3:
		await process_frame
	if _films(game.harbor) != 0:
		failed.append("a fall played for a standing fort")
	port["fort_level"] = maxi(2, int(port.get("fort_level", 0)))
	if Commands.DemolishFort.new(game.current_port_id).apply(world) != "":
		failed.append("the demolition was refused")
	game.harbor.refresh(world, game.current_port_id)
	for _i in 2:
		await process_frame
	if _films(game.harbor) != 1:
		failed.append("no ruin film for the razed fort (%d films)" % _films(game.harbor))
	# Drawn again (another fleet chosen), the ruin keeps one film.
	game.harbor._signature = ""
	game.harbor.refresh(world, game.current_port_id)
	for _i in 2:
		await process_frame
	if _films(game.harbor) != 1:
		failed.append("%d ruin films after drawing again" % _films(game.harbor))
	# Built back to a standing fort the film goes; razed once more, it is back.
	port["fort_damage"] = 0
	game.harbor._signature = ""
	game.harbor.refresh(world, game.current_port_id)
	for _i in 2:
		await process_frame
	if _films(game.harbor) != 0:
		failed.append("the ruin film stayed on a standing fort")
	port["fort_damage"] = Balance.FORT_RUIN_DAMAGE
	game.harbor._signature = ""
	game.harbor.refresh(world, game.current_port_id)
	for _i in 2:
		await process_frame
	if _films(game.harbor) < 1:
		failed.append("no ruin film after the fort stood again")
	# Seen and heard on 1.3 (DOSBox, 2026-12-19): the fuse clicks, the box asks, its tick clicks,
	# and then fire.wav sounds as the ruin smokes (0xcb1e0 → 0xcc1c0), on the harbor screen at once.
	port["fort_damage"] = 0
	# Past the start menu and the opening news, as a game in play.
	if game._start_menu != null:
		game._start_menu.visible = false
	game._report.visible = false
	game._news_box.visible = false
	if game._chronicle != null:
		game._chronicle.visible = false
	game.harbor._signature = ""
	game.harbor.refresh(world, game.current_port_id)
	game._on_demolish_fort()
	game.harbor.question.answered.emit(true)
	for _i in 4:
		await process_frame
	if Balance.fort_standing(int(port.get("fort_damage", 0))):
		failed.append("the tick in the box did not raze the fort")
	if not bool((game._weather_screen().get("place", {}) as Dictionary).get("fire", false)):
		failed.append("the harbor has no fire after the demolition: %s" % str(game._weather_screen()))
	game._ambience()
	if not game.voices.weather_playing("fire", 0x3c):
		failed.append("fire.wav does not play after the demolition")
	print("FORT FALL " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _films(harbor: Node) -> int:
	return harbor.find_children("*", "FilmLoop", true, false).filter(func(film: Node) -> bool: return not film.is_queued_for_deletion() and str(film.get("_strip")) != "<null>" and film.position == harbor.FORT_ORIGIN).size()

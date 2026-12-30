extends SceneTree

# FUN_000aca70, the treaty board: the symbols' states and the clicks that queue offers
# and cancellations for the round end.
func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 3:
		await process_frame
	# The game opens on the start menu; Start game goes on.
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	var world: World = game.world
	var failed := []
	var board_script := load("res://src/view/map/treaty_board.gd")
	# The rows are the countries other than the player, in nation order.
	if board_script.partners() != ["france", "spain", "portugal"]:
		failed.append("rows %s" % str(board_script.partners()))
	Diplomacy.clear_treaties(world)
	# Nothing yet: struck out. A click offers (frame 1); a second takes it back.
	if board_script.state(world, "spain", "peace") != 0:
		failed.append("start state")
	board_script.toggle(world, "spain", "peace")
	if board_script.state(world, "spain", "peace") != 1 or world.treaty_inbox.size() != 1:
		failed.append("offer %d" % board_script.state(world, "spain", "peace"))
	board_script.toggle(world, "spain", "peace")
	if board_script.state(world, "spain", "peace") != 0 or not world.treaty_inbox.is_empty():
		failed.append("take back")
	# In force: frame 2; a click queues the cancellation, which shows struck out.
	Diplomacy.sign_treaty(world, "player", "france", "trade")
	if board_script.state(world, "france", "trade") != 2:
		failed.append("in force")
	board_script.toggle(world, "france", "trade")
	if board_script.state(world, "france", "trade") != 0 or not bool(world.treaty_inbox[0]["cancel"]):
		failed.append("cancel queued")
	# At the round end the cancellation ends it on both sides, and an offer is answered.
	board_script.toggle(world, "portugal", "trade")
	Diplomacy.deliver(world)
	if Diplomacy.has(world, "france", "trade", "player"):
		failed.append("not cancelled")
	if not Diplomacy.has(world, "portugal", "trade", "player"):
		failed.append("early trade offer refused")
	# The bar's treaty symbol opens the board on the chart; the tick closes it.
	game._on_treaties()
	if not game._treaty_board.visible:
		failed.append("board not open")
	# The symbols' hints are MOUSE.TXT's, the same on every row, and turn with the language.
	var words := {"no": ["Fredstraktat", "Handelsavtale", "Samarbeidsavtale"], "en": ["Peace Treaty", "Trade Agreement", "Cooperation Agreement"]}
	for language: String in ["en", "no"]:
		GameText.set_language(language)
		game._treaty_board.refresh()
		var hints := []
		for child in game._treaty_board._rows.get_children():
			if child is TextureButton and not child.is_queued_for_deletion() and child.size == Vector2(board_script.SYMBOL_SIZE):
				hints.append(child.tooltip_text)
		if hints != words[language] + words[language] + words[language]:
			failed.append("the hints in %s are %s" % [language, hints])
	game._treaty_board.close()
	if game._treaty_board.visible:
		failed.append("board not closed")
	# Protections: 10000 a click, held to the gold not promised elsewhere, not below 0;
	# past five repeats the step grows; the tick pays.
	var amounts := {}
	world.gold = 25000
	if board_script.protection_step(world, amounts, "spain", true, 1) != 10000:
		failed.append("step")
	board_script.protection_step(world, amounts, "france", true, 1)
	if board_script.protection_step(world, amounts, "spain", true, 1) != 15000:
		failed.append("cap %d" % amounts["spain"])
	if board_script.protection_step(world, amounts, "france", false, 1) != 0 or board_script.protection_step(world, amounts, "france", false, 1) != 0:
		failed.append("floor")
	world.gold = 1000000
	var held := {}
	if board_script.protection_step(world, held, "portugal", true, 7) != 80000:
		failed.append("held step %d" % held["portugal"])
	var spain_gold := int(world.nations["spain"]["gold"])
	Diplomacy.pay_protections(world, {"spain": 15000})
	if world.gold != 1000000 - 15000 or int(world.nations["spain"]["gold"]) != spain_gold + 15000 or int(world.books["spend"].get("protection", 0)) != 15000:
		failed.append("pay")
	# The cross takes back the treaty clicks made since the board opened.
	game._on_treaties()
	var before := world.treaty_inbox.size()
	game._treaty_board._on_symbol("spain", "coop")
	if world.treaty_inbox.size() != before + 1:
		failed.append("click")
	game._treaty_board.cancel()
	if world.treaty_inbox.size() != before:
		failed.append("cross kept %d" % world.treaty_inbox.size())
	print("TREATY BOARD " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

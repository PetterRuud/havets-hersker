extends SceneTree

# The song table, the requests, the speech lines and the Chronik.
func _initialize() -> void:
	var failed := []
	var box := Jukebox.new()
	root.add_child(box)
	await process_frame

	# FUN_00132540 and 0x132eb0: three successors share the 16 slots 5, 5 and 6.
	var slots: Array = box.songs[1]["next"]
	if slots.count(2.0) != 5 or slots.count(3.0) != 5 or slots.count(4.0) != 6:
		failed.append("succ %s" % str(slots))
	box.counter = 0
	if box.next_song(1) != 2 or box.counter != 1:
		failed.append("next")
	if box.songs[30] != null or box.songs[31] != null or box.songs[35] == null or box.songs[35]["next"][0] != 35.0:
		failed.append("winner %s" % str(box.songs[35]))
	for index in box.songs.size():
		var entry: Variant = box.songs[index]
		if entry != null and load(str(entry["file"])) == null:
			failed.append("no file %d" % index)

	# The requests: a song, the same one is not restarted, the news alternate, and main picks 1..3.
	box.request(Jukebox.START_MENU)
	if not box.is_playing() or box.current != 0:
		failed.append("request")
	box.stop()
	box.news_turn = 0
	box.news("good")
	if box.current != 13:
		failed.append("good %d" % box.current)
	box.news("good")
	if box.current != 14:
		failed.append("good2 %d" % box.current)
	box.news("bad")
	if box.current != 15 + 2 % 2:
		failed.append("bad %d" % box.current)
	box.news("")
	if box.current != 15:
		failed.append("plain news")
	# The read boxes: ESCRA08 and ESCRA09 ask 18 + i % 2 whatever the mood; a refused treaty 16.
	box.news("good", "escra08")
	if box.current != 18 and box.current != 19:
		failed.append("new pirate %d" % box.current)
	box.news("", "escra09")
	if box.current != 18 and box.current != 19:
		failed.append("pirate fight %d" % box.current)
	box.news("bad", "", 16)
	if box.current != 16 and box.current != 17:
		failed.append("refused treaty %d" % box.current)
	# The sites' ruin and the unpaid crew ask 15 + i % 3, a new ship 13 + i % 2.
	var seen := {}
	for i in 3:
		box.news("bad", "escra05")
		seen[box.current] = true
	if seen.keys().any(func(song: int) -> bool: return song < 15 or song > 17) or seen.size() != 3:
		failed.append("ruin songs %s" % str(seen.keys()))
	box.news("good", "escra06c")
	if box.current != 13 and box.current != 14:
		failed.append("new ship %d" % box.current)
	box.stop()
	box.main_loop()
	if box.current < 1 or box.current > 3:
		failed.append("main %d" % box.current)
	var before := box.current
	box.main_loop()
	if box.current != before:
		failed.append("main moved")
	box.stop()

	# Battle lines: the motivation block by morale, a one-second gap, and the computers' Norwegian voice.
	var voices := Voices.new()
	root.add_child(voices)
	await process_frame
	var low := voices.battle_line("att", "player", 0)
	if not low.ends_with(".wav") or low.find("/player1/") < 0 or low.find("pmcatt") < 0:
		failed.append("low morale %s" % low)
	if voices.battle_line("att", "player", 0) != "":
		failed.append("no gap")
	voices._last_battle_speech = -1000.0
	var high := voices.battle_line("att", "player", 99)
	# The Norwegian voices have one row for every morale.
	if high.find("pmcatt") < 0:
		failed.append("high morale %s" % high)
	voices._last_battle_speech = -1000.0
	# 1.3's Norwegian SPEECH.DAT gives every computer side player2.dat, so they speak Norwegian.
	if voices.battle_line("att", "england", 50).find("/player2/") < 0:
		failed.append("nation attack line")
	voices._last_battle_speech = -1000.0
	if voices.battle_line("sink", "pirates", 50).find("/player2/") < 0:
		failed.append("pirate line")

	# The Chronik: a month with a page, without one, and the first month.
	var board: Control = preload("res://src/view/ui/chronicle_board.gd").new()
	root.add_child(board)
	await process_frame
	var page: Dictionary = board.entry_for(1540, 9)
	if str(page.get("title", "")).find("1540") < 0 or str(page.get("voice", "x")) != "" or str(page.get("text", "")).find("|") >= 0:
		failed.append("page %s" % str(page))
	if not board.entry_for(1540, 2).is_empty():
		failed.append("empty month")
	var first: Dictionary = board.entry_for(1540, 1)
	if str(first.get("voice", "x")) != "" or str(first.get("text", "")).find("1419") != 0:
		failed.append("first month")
	board.open(page)
	if board.lines.size() < 2 or not board.visible:
		failed.append("lines")
	board._time = 100.0
	board.lines = PackedStringArray(["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k"])
	board._process(0.0)
	if board.scroll != board.lines.size() * board.LINE - board.TEXT.size.y:
		failed.append("scroll %f" % board.scroll)
	board.close()
	if board.visible:
		failed.append("close")

	# The game: the menu song, the report's song and speech, a Chronik month pausing the round.
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	await process_frame
	if game.jukebox.current != Jukebox.START_MENU:
		failed.append("menu song %d" % game.jukebox.current)
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	await process_frame
	# January 1540 opens with the discoveries and 1.3's "en historisk hendelse" (0xdebb1), as the
	# month has no speech of its own.
	if game._chronicle == null or not game._chronicle.visible or game._chronicle.title.find("1540") < 0 or not game.voices._voice.playing or game.voices._voice.stream.resource_path.find("hiseven1") < 0:
		failed.append("first page")
	game._chronicle.close()
	game.world.year = 1540
	game.world.month = 9
	game._chronicle_month = -1
	game._process(0.0)
	if not game._chronicle.visible or game.jukebox.current != Jukebox.CHRONICLE or not game.voices._voice.playing or game.voices._voice.stream.resource_path.find("hiseven2") < 0:
		failed.append("chronicle %d" % game.jukebox.current)
	game._chronicle.close()
	game._process(0.0)
	if game.voices._voice.playing or game.jukebox.current < 1 or game.jukebox.current > 3:
		failed.append("after chronicle %d" % game.jukebox.current)
	game.world.reports = [{"title": "Won", "body": "Won.", "song": 35, "speech": "winworld"}]
	game._present_report()
	if game.jukebox.current != Jukebox.WINNER or not game.voices._voice.playing:
		failed.append("win %d" % game.jukebox.current)
	game.voices._voice.stop()
	# Song 28 loops on itself: leaving the promotion must stop it (as the Chronik does).
	game.world.game_over = false
	game.world.reports = [{"title": "Promoted", "body": "Up.", "song": 28, "film": "rank1", "first": true}]
	game._present_report()
	if game.jukebox.current != Jukebox.RANK:
		failed.append("promotion song %d" % game.jukebox.current)
	game._dismiss_report()
	if game.jukebox.is_playing() or game.jukebox.current != -1:
		failed.append("promotion song stayed %d" % game.jukebox.current)
	game._process(0.0)
	if game.jukebox.current < 1 or game.jukebox.current > 3:
		failed.append("after promotion %d" % game.jukebox.current)
	# The human's win: no box, EXTRO2 first, and past frame 722 the text and the speech.
	game.world.game_over = true
	game.world.winner = "player"
	game.world.reports = [{"title": "Won", "body": "Won the world.", "song": 35, "win_film": "winworld"}]
	game._present_report()
	var film = game._start_menu.film
	if film.name_playing != "extro2" or game.voices._voice.playing or film._caption != "":
		failed.append("the win came before its film: %s" % film.name_playing)
	film._time = 723.5 / film._strip.fps
	film._process(0.0)
	if film._caption != "Won the world." or not game.voices._voice.playing:
		failed.append("no text or speech past frame 722")
	film.stop()

	print("MUSIC SPEECH OK" if failed.is_empty() else "MUSIC SPEECH FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

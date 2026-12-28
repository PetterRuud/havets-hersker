extends SceneTree

# The remake's own board on a newer version (src/view/ui/update_board.gd): what it offers, that all it says fits in
# every language, that a download can be stopped and what comes after a failed one.


func _initialize() -> void:
	var failed := []
	var board := UpdateBoard.new()
	root.add_child(board)
	await process_frame
	NewerVersion.version = "0.88.88"
	NewerVersion.file = {"name": "x.zip", "url": "", "size": 388888888, "digest": ""}
	var closed := [0]
	board.closed.connect(func() -> void: closed[0] += 1)
	# From the source nothing can be put in, so it asks to open the page.
	board.open()
	if not board.visible or not board._to_page or not GameText.ui(GameUpdate.FROM_SOURCE) in board._text.text:
		failed.append("from the source: \"%s\"" % board._text.text)
	board.click(UpdateBoard.NO.get_center())
	if board.visible or closed[0] != 1:
		failed.append("the cross does not close it")

	var spoken := GameText.language
	for language in GameText.there():
		GameText.set_language(language)
		board.open()
		board.in_game = true
		board._offer()
		var said := [board._text.text]
		if not "389" in said[0] or not NewerVersion.current() in said[0]:
			failed.append("%s offers \"%s\"" % [language, said[0]])
		for why: String in [GameUpdate.FROM_SOURCE, GameUpdate.NO_FILE, GameUpdate.NO_PLACE, GameUpdate.TRANSLOCATED, GameUpdate.LOCKED, GameUpdate.NO_ROOM,
				GameUpdate.NO_DOWNLOAD, GameUpdate.DAMAGED, GameUpdate.NOT_UNPACKED, GameUpdate.NOT_MOVED]:
			board._say_problem(why)
			said.append(board._text.text)
		for text: String in said:
			board._text.text = text
			await process_frame
			var foot := board._text.position.y + board._text.get_minimum_size().y
			if foot > UpdateBoard.NEWS_AT.position.y:
				failed.append("%s: \"%s\" goes down to %d" % [language, text, foot])
		# Under way the text is one line, over the gauge.
		for share: float in [0.0, 0.99, 1.0]:
			board._show_share(share)
			await process_frame
			if board._text.get_line_count() != 1:
				failed.append("%s: \"%s\" is more than one line" % [language, board._text.text])
		var news := board._face.font.get_string_size(GameText.ui(UpdateBoard.NEWS), HORIZONTAL_ALIGNMENT_LEFT, -1, board._face.px).x
		var title := board._title.font.get_string_size(GameText.ui(UpdateBoard.TITLE) % "0.88.88", HORIZONTAL_ALIGNMENT_LEFT, -1, board._title.px).x
		if news > UpdateBoard.NEWS_AT.size.x or title > QuestionBox.OFFER_TEXT.size.x:
			failed.append("%s: a line is too wide" % language)
	GameText.set_language(spoken)

	# Under way the tick is gone and the cross stops it; opened again it begins anew.
	board._offer()
	board._show_share(0.4)
	board.click(UpdateBoard.YES.get_center())
	if board._share != 0.4:
		failed.append("the tick does something under way")
	board.click(UpdateBoard.NO.get_center())
	board.open()
	if board._is_under_way():
		failed.append("a stopped download goes on")
	# One that fails says why and offers the page.
	board._offer()
	board._go_on()
	if not board._to_page or board._is_under_way():
		failed.append("a failed update says nothing")
	NewerVersion.version = ""
	NewerVersion.file = {}
	print("UPDATE BOARD " + ("OK" if failed.is_empty() else "FAIL\n  " + "\n  ".join(failed)))
	quit(0 if failed.is_empty() else 1)

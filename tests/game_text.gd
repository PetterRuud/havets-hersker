extends SceneTree

# The game's own texts: every mission letter fills, the Chronik takes what the language has.
var failed := 0


func _expect(ok: bool, what: String) -> void:
	if not ok:
		failed += 1
		print("FAIL ", what)


func _initialize() -> void:
	var board := Missions.new()
	board.load_catalog()
	board.start_name = "Lissabon"
	board.goal_name = "Cadiz"
	board.target_name = "Blackbeard"
	board.target_land = "France"
	board.deadline_text = "Mar 1542"
	GameText.language = "en"
	var longest := 0
	var count := 0
	for mission in board.catalog:
		for key in ["offer_key", "success_key", "fail_key"]:
			var text := GameText.text("MISSION", str(mission.get(key, "")))
			if str(mission.get(key, "")) == "":
				continue
			_expect(text != "", "no text for " + str(mission[key]))
			var filled := board.fill_marks(text, mission)
			_expect(not filled.contains("@"), "a mark left in " + str(mission[key]))
			longest = maxi(longest, filled.length())
			count += 1
	_expect(count > 100, "the letters were read: %d" % count)
	print("game_text: longest letter ", longest)
	_expect(board.fill_marks("By @Zielhafen@ before @zeit@", {}) == "By Cadiz before Mar 1542", "marks in any case")
	# The font's code page 850 glyphs answer to their letters.
	for letter in "æøåÆØÅ":
		_expect(GFont.HIGH_CODES.contains(letter), "the font maps " + letter)
	# The Norwegian table has every letter and the whole Chronik.
	GameText.language = "no"
	for mission in board.catalog:
		var norsk := GameText.text("MISSION", str(mission.get("offer_key", "")))
		_expect(norsk != "" and not board.fill_marks(norsk, mission).contains("@"), "a Norwegian letter: " + str(mission.get("offer_key", "")))
	_expect(GameText.text("HISTORY", "05.1652") != "", "the last Chronik entries are in Norwegian")
	GameText.language = "en"
	var chronicle = (load("res://src/view/ui/chronicle_board.gd") as GDScript).new()
	GameText.language = "en"
	var first: Dictionary = chronicle.entry_for(1540, 1)
	_expect(str(first["text"]).contains("discovered"), "the discoveries are in English")
	var early: Dictionary = chronicle.entry_for(1540, 9)
	_expect(str(early["title"]).contains("1540"), "an early entry in English")
	GameText.language = "no"
	var late: Dictionary = chronicle.entry_for(1652, 5)
	_expect(str(late["text"]) != "" and not str(late["text"]).contains(" und "), "the last entry is in Norwegian")
	chronicle.free()
	print("game_text: ", "OK" if failed == 0 else "%d failed" % failed)
	quit(1 if failed else 0)

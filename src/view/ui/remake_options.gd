class_name RemakeOptions
extends RefCounted

## The remake's own ways where the original does otherwise, each a row of the Innstillinger board
## (`settings_board.gd`) beside "Grafikk" and the status line. Every default is what the remake
## did before the board, so nothing changes unasked. They touch only the view and the input, never
## the world, as setup.ini is the machine's and a hot seat or online game shares one world. Kept in
## user://setup.ini, section REMAKE, beside the status line. The battle's speed is the exception:
## its default became the original's on 2026-12-19. The language (GameText.language) is
## kept here too: English until another is chosen.

static var path := UserFiles.at("setup.ini")
## In the route input a right click opens the stop box, the remake's own. The original's right
## click does nothing there (seen in DOSBox 2026-12-18); its box comes only on a held left button,
## which works either way (notes/ghidra/screens.md, route input).
static var route_right_click := true
## A battle ship's route as the remake's dashed line (2026-12-03, at the user's word); false draws
## the original's BBIBX chunk 10 dot every 8 pixels (`SeaBattle._draw_route`).
static var battle_dashes := true
## A battle starts at speed level 8, one below the original's 9 (`SeaBattle.start_speed`). The
## default was this calm start from 2026-12-03, when level 8 ran 69 units a second; on 1.3's clock
## (2026-12-18) it runs 36.4, so since 2026-12-19, at the owner's word (issue #3), the original's 9
## is the default and the calm start a choice.
static var battle_calm := false
## The battle's ships drawn between two moves of its clock (issue #33, the owner's choice): 1.3's
## clock moves only on the BIOS tick, about 18 times a second, so its ships move in jumps; this
## draws them on their way from where they stood at the last move to where they stand. The fight
## itself is the same.
static var battle_smooth := true
## Whether the game asks if a newer version is out (NewerVersion). The board has no room for an eighth row,
## so it is only in the file: look_for_new=false.
static var look_for_new := true


## Not under a script (the tests and checks), so the player's choices never change what they test.
static func load_file() -> void:
	if OS.get_cmdline_args().has("-s"):
		return
	read()
	# The first screen has all the languages, but the copy pointed at there may not.
	if GameText.language not in GameText.there():
		GameText.set_language(GameText.FIRST)


## The choices kept at path, whoever asks (load_file, and the tests with a path of their own).
static func read() -> void:
	var file := ConfigFile.new()
	# Without the file each stays as it is, and the language is the first.
	file.load(path)
	route_right_click = bool(file.get_value("REMAKE", "route_right_click", route_right_click))
	battle_dashes = bool(file.get_value("REMAKE", "battle_dashes", battle_dashes))
	battle_calm = bool(file.get_value("REMAKE", "battle_calm", battle_calm))
	battle_smooth = bool(file.get_value("REMAKE", "battle_smooth", battle_smooth))
	look_for_new = bool(file.get_value("REMAKE", "look_for_new", look_for_new))
	GameText.set_language(str(file.get_value("REMAKE", "language", GameText.FIRST)))


## Reads the choices, and writes them all down with this language, or with the one chosen before.
static func keep_language(language := "") -> void:
	read()
	if language == "":
		language = GameText.language
	GameText.set_language(language)
	save()


static func save() -> void:
	var file := ConfigFile.new()
	file.load(path)
	file.set_value("REMAKE", "route_right_click", route_right_click)
	file.set_value("REMAKE", "battle_dashes", battle_dashes)
	file.set_value("REMAKE", "battle_calm", battle_calm)
	file.set_value("REMAKE", "battle_smooth", battle_smooth)
	file.set_value("REMAKE", "look_for_new", look_for_new)
	file.set_value("REMAKE", "language", GameText.language)
	file.save(path)

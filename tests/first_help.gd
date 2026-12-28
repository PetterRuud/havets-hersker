extends SceneTree

## FUN_00022c80: each tip of FIRST.TXT shows once, and a click takes it down.

func _initialize() -> void:
	var failed: Array[String] = []
	# The seen list must not touch the player's own.
	FirstHelp.file_path = UserFiles.at("first_help_test.txt")
	DirAccess.remove_absolute(FirstHelp.file_path)
	var help := FirstHelp.new()
	root.add_child(help)
	help.show_tip("Heimathafen1")
	if help.visible:
		failed.append("a tip showed while off")
	help.active = true
	help.show_tip("Heimathafen1")
	help.show_tip("MaklerAufruf1")
	if not help.visible or not help._text.text.begins_with("Havn:"):
		failed.append("the first tip reads %s" % help._text.text)
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	help._gui_input(click)
	if not help.visible or help._text.text.begins_with("Havn:"):
		failed.append("the second tip did not follow")
	help._gui_input(click)
	if help.visible:
		failed.append("the board stayed")
	help.show_tip("Heimathafen1")
	if help.visible:
		failed.append("a tip showed twice")
	var again := FirstHelp.new()
	root.add_child(again)
	if again.unseen("Heimathafen1"):
		failed.append("what was seen was not kept")
	# The remake's own word comes before all others, once, and F1 on it opens the introduction.
	again.active = true
	again.introduce()
	if again.visible:
		failed.append("the introduction is offered to one who has played")
	again._seen.clear()
	again.introduce()
	if not again.visible or again.help_place() != "Introduction" or HelpBoard.page_of(again.help_place()) != HelpBoard.FOLLOWED:
		failed.append("the introduction is not offered: %s" % again.help_place())
	again.help_opened()
	if again.visible:
		failed.append("the word waits behind the help")
	again._seen.clear()
	again.show_tip("Heimathafen1")
	if again.help_place() != "Einstiegshilfe":
		failed.append("a tip's place is %s" % again.help_place())
	again.help_opened()
	if not again.visible:
		failed.append("1.3's own tip went with the help")
	again.free()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(FirstHelp.file_path))
	# Over the menu and the battle, which are made after it; and the battle waits.
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	game._first_help.active = true
	game._tip("Seegefecht1")
	var parent: Node = game._first_help.get_parent()
	if game._first_help.get_index() != parent.get_child_count() - 1:
		failed.append("the tip is behind %s" % parent.get_child(parent.get_child_count() - 1).name)
	await process_frame
	await process_frame
	if game._sea_battle.is_processing():
		failed.append("the battle ran under the tip")
	game._first_help.visible = false
	await process_frame
	await process_frame
	if not game._sea_battle.is_processing():
		failed.append("the battle stayed stopped")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(FirstHelp.file_path))
	print("FAILED: %s" % ", ".join(failed) if not failed.is_empty() else "first_help ok")
	quit(1 if not failed.is_empty() else 0)

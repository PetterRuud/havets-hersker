extends SceneTree

## The boards "Grafikk: ny" draws wider at the left than the original's (BoardPicture): the picture
## keeps the original's size and place, reaches out to the left by its room, takes the mouse there,
## and follows a switch of the look.

const PANEL := "res://assets/map/fleet_panel.png"

var _failed := false


func _initialize() -> void:
	GraphicsOptions.scenes = true
	var board := BoardPicture.at(PANEL, Vector2(48, 74))
	root.add_child(board)
	_check(board.size == Vector2(234, 398) and board.position == Vector2(48, 74), "the board has the original's size and place")
	_check(board.room() == 12.0, "the redrawn board reaches 12 out, not %s" % board.room())
	_check(board._has_point(Vector2(-11, 200)) and not board._has_point(Vector2(-13, 200)), "the room is the board's")
	_check(not board._has_point(Vector2(235, 200)), "the board ends at the right where the original's does")
	GraphicsOptions.scenes = false
	Style.redress(root)
	_check(board.size == Vector2(234, 398) and board.room() == 0.0, "the original's picture has no room beside it")
	_check(not board._has_point(Vector2(-1, 200)), "nothing beside the original's board is the board's")
	GraphicsOptions.scenes = true
	_check(Style.room(Style.art("res://assets/dialogs/question.png")) == 0.0, "a board of the original's width has none")
	print("board_picture FAIL" if _failed else "board_picture OK")
	quit(1 if _failed else 0)


func _check(passed: bool, what: String) -> void:
	if not passed:
		_failed = true
		print("  FAIL ", what)

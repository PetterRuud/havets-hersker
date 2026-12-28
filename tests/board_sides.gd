extends SceneTree

## Issue #92: the kontor and the transfer go on into pictures of their own beside the boards in
## "Grafikk: ny", each wing SideWings.SHARE of the board wide and as tall, its inner edge the board's
## own water. The book has none, nor has the classic look, whichever board was open before.

const NAMES := {"kontor": "res://assets/dialogs/", "tback01": "res://assets/transfer/", "tback02": "res://assets/transfer/", "tback03": "res://assets/transfer/"}

var failed: Array = []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _initialize() -> void:
	var was := GraphicsOptions.scenes
	var market: Control = load("res://src/view/port/market.gd").new()
	root.add_child(market)
	await process_frame
	for name: String in NAMES:
		var path: String = NAMES[name] + name + ".png"
		GraphicsOptions.scenes = true
		market._use_picture(path)
		var wings: Array = market._wings
		_check(wings.size() == 2 and wings.all(func(wing: TextureRect) -> bool: return wing.visible), "%s has no sides in ny" % name)
		if wings.size() < 2:
			continue
		var width: float = 640.0 * SideWings.SHARE
		_check(wings[0].get_rect().is_equal_approx(Rect2(-width, 0, width + SideWings.TUCK, 480)), "%s: the left side is at %s" % [name, wings[0].get_rect()])
		_check(wings[1].get_rect().is_equal_approx(Rect2(640.0 - SideWings.TUCK, 0, width + SideWings.TUCK, 480)), "%s: the right side is at %s" % [name, wings[1].get_rect()])
		_joins(name)
		GraphicsOptions.scenes = false
		market._use_picture(path)
		_check(wings.all(func(wing: TextureRect) -> bool: return not wing.visible), "%s keeps its sides in the classic look" % name)
	GraphicsOptions.scenes = true
	market._use_picture("res://assets/dialogs/kontor.png")
	market._use_picture("res://assets/info/infoview.png")
	_check(market._wings.all(func(wing: TextureRect) -> bool: return not wing.visible), "the book keeps the kontor's sides")
	GraphicsOptions.scenes = was
	market.queue_free()
	await process_frame
	if failed.is_empty():
		print("PASS board_sides")
		quit(0)
	else:
		for line in failed:
			print("FAIL ", line)
		quit(1)


## The board's first and last columns and the wings' under them are the same picture.
func _joins(name: String) -> void:
	var board := _pixels("%sny/x4/%s.jpg" % [NAMES[name], name])
	var tuck := roundi(SideWings.TUCK * board.get_width() / 640.0)
	for side in ["left", "right"]:
		var wing := _pixels("%sny/wide/%s_%s.jpg" % [NAMES[name], name, side])
		_check(wing.get_height() == board.get_height(), "%s's %s side is %d high" % [name, side, wing.get_height()])
		var apart := 0.0
		for y in range(0, board.get_height(), 4):
			var on_board := board.get_pixel(0 if side == "left" else board.get_width() - 1, y)
			var on_wing := wing.get_pixel(wing.get_width() - tuck if side == "left" else tuck - 1, y)
			apart += absf(on_board.get_luminance() - on_wing.get_luminance())
		apart /= board.get_height() / 4.0
		_check(apart < 0.02, "%s's %s side does not meet the board: %.3f apart" % [name, side, apart])


func _pixels(path: String) -> Image:
	var image := (load(path) as Texture2D).get_image()
	image.decompress()
	image.convert(Image.FORMAT_RGB8)
	return image

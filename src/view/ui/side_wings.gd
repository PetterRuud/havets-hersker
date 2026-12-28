class_name SideWings
extends RefCounted
## A full-screen picture carried on to both sides for a wide window, by two pictures of its own made
## with it: the harbor's, a town's view, and the coast and the sea behind the kontor and the transfer.
## The screen keeps the two rects and places them with its picture. Where a picture has no such pair,
## SideStrips can fill the sides from the picture itself.

## Each wing is as tall as the picture and this share of its width, so the whole spans 32:9.
const SHARE := 853.0 / 1024.0
## How far each wing reaches in under the picture, in its units, so no hairline of what lies behind
## shows at the join when the window's scale is not whole.
const TUCK := 2.0


## Shows the pair at paths, left and right, or hides it with an empty list. The two rects are made the
## first time, under the picture, and only if the pictures are there.
static func show(picture: TextureRect, wings: Array[TextureRect], paths: Array) -> void:
	var on := paths.size() == 2 and ResourceLoader.exists(paths[0])
	if on and wings.is_empty():
		for index in 2:
			var wing := TextureRect.new()
			wing.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
			wing.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			wing.stretch_mode = TextureRect.STRETCH_SCALE
			wing.mouse_filter = Control.MOUSE_FILTER_IGNORE
			wing.show_behind_parent = true
			picture.add_child(wing)
			wings.append(wing)
	for index in wings.size():
		wings[index].visible = on
		if on:
			wings[index].texture = Style.art(paths[index])
	place(picture, wings)


## Beside the picture, which the screen has just laid out.
static func place(picture: TextureRect, wings: Array[TextureRect]) -> void:
	if wings.size() < 2 or picture == null:
		return
	var width := picture.size.x * SHARE
	wings[0].position = Vector2(-width, 0)
	wings[1].position = Vector2(picture.size.x - TUCK, 0)
	for wing in wings:
		wing.size = Vector2(width + TUCK, picture.size.y)

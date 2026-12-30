class_name BoardPicture
extends Control

## A board's picture, drawn where the original has it. The one "Grafikk: ny" draws for the port and
## fleet cards, the fort's board, the arsenal, the battle's panels, the chart's list and its options
## reaches further out to the left than the original's, whose words and planks stand at the paper's very
## edge ("room" in tools/comfyui/ui/dialogs_ny.json): what it has more is drawn to the left of this
## node, so all that lies on the board keeps the original's place.

var path := ""
## The first of the picture's rows to be drawn.
var from := 0.0:
	set(value):
		from = value
		queue_redraw()
var _picture: Texture2D


static func at(picture_path: String, place := Vector2.ZERO) -> BoardPicture:
	var board := BoardPicture.new()
	board.position = place
	board.mouse_filter = MOUSE_FILTER_IGNORE
	board.show_picture(picture_path)
	return board


func show_picture(picture_path: String) -> void:
	path = picture_path
	texture_filter = TEXTURE_FILTER_NEAREST
	dress()


## The picture for the look now on (Style.redress calls it).
func dress() -> void:
	_picture = Style.art(path)
	size = _picture.get_size()
	queue_redraw()


## How far the picture reaches out to the left of the original's.
func room() -> float:
	return Style.room(_picture)


func _draw() -> void:
	var beside := room()
	var part := Rect2(0, from, size.x, size.y - from)
	draw_texture_rect_region(_picture, Rect2(-beside, from, size.x + beside, part.size.y), part)


## The room beside the board is the board's for the mouse too.
func _has_point(point: Vector2) -> bool:
	return Rect2(Vector2.ZERO, size).grow_side(SIDE_LEFT, room()).has_point(point)

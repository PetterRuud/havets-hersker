class_name SideStrips
extends TextureRect

## Fills what a wide window leaves beside a 640 x 480 picture with the picture itself, carried on
## past its edges. It follows the picture, so a screen only has to call SideStrips.under once.

const SHADER := preload("res://src/view/ui/side_strips.gdshader")
const EDGE := 0.015
## The shader's fills (side_strips.gdshader).
enum Fill { MIRROR, AMBIENT, WRAP, WRAP_FULL }

var _source: TextureRect


## With boards, for a screen of panels that would look wrong mirrored: only the edge goes on.
static func under(picture: TextureRect, boards := false, with_fill := Fill.MIRROR) -> void:
	if not Style.use_hd:
		return
	var strips := _made(boards)
	strips.fill = with_fill
	strips._source = picture
	var parent := picture.get_parent()
	parent.add_child(strips)
	parent.move_child(strips, picture.get_index())


## For a screen that draws its own picture: under what it draws, and told where by show.
static func behind(screen: Control, boards := false, with_fill := Fill.MIRROR) -> SideStrips:
	if not Style.use_hd:
		return null
	var strips := _made(boards)
	strips.fill = with_fill
	strips.show_behind_parent = true
	screen.add_child(strips)
	return strips


static func _made(boards: bool) -> SideStrips:
	var strips := SideStrips.new()
	strips.mouse_filter = Control.MOUSE_FILTER_IGNORE
	strips.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	strips.stretch_mode = TextureRect.STRETCH_SCALE
	strips.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	strips.material = ShaderMaterial.new()
	strips.material.shader = SHADER
	(strips.material as ShaderMaterial).set_shader_parameter("edge", EDGE if boards else 0.0)
	return strips


## This screen's own fill.
var fill := Fill.MIRROR


func show_picture(picture: Texture2D, at: Rect2) -> void:
	show_part(picture, at, at)


## The picture at place, of a texture that lies at source and shows only part of it.
func show_part(picture: Texture2D, place: Rect2, source: Rect2) -> void:
	texture = picture
	_fit(place, source)


## Whatever the parent's scale, the strips reach the window's edges.
func _fit(place: Rect2, source: Rect2) -> void:
	var to_local := (get_parent() as CanvasItem).get_global_transform().affine_inverse()
	var window := get_viewport_rect()
	position = to_local * window.position
	size = to_local.basis_xform(window.size)
	var shader := material as ShaderMaterial
	shader.set_shader_parameter("area", size)
	shader.set_shader_parameter("origin", place.position - position)
	shader.set_shader_parameter("picture", place.size)
	shader.set_shader_parameter("source_origin", source.position - position)
	shader.set_shader_parameter("source_size", source.size)
	shader.set_shader_parameter("mode", int(fill))
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED if fill in [Fill.WRAP, Fill.WRAP_FULL] else CanvasItem.TEXTURE_REPEAT_PARENT_NODE


func _process(_delta: float) -> void:
	if _source == null:
		return
	visible = _source.visible and _source.texture != null
	if not visible:
		return
	if texture != _source.texture:
		texture = _source.texture
	var place := Rect2(_source.position, _source.size)
	_fit(place, place)

class_name FilmLoop
extends Control

## A small film in a scene, FUN_000e5560 (Smacker open flags 0x200): the harbor's water and yard,
## the fort falling, a site on fire, the globe, the round screen's flag, all going round (their
## widget flags carry bit 1; notes/ghidra/screens.md "Which films go round"). It takes no clicks.

signal finished

var loops := true
var _strip: FilmStrip
var _texture: ImageTexture
var _time := 0.0
var _shown := -1


func _init() -> void:
	# A film without an upscaled one is small, and would show its pixels in a large window.
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS if Style.use_hd else CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func play(film: String, at: Vector2, loop := true) -> bool:
	position = at
	loops = loop
	_strip = FilmStrip.new()
	if not _strip.open(film):
		_strip = null
		return false
	size = Vector2(_strip.width, _strip.height)
	_time = 0.0
	_shown = -1
	# Played again, the film may be the other look's, with frames of another size.
	_texture = null
	return true


func _process(delta: float) -> void:
	if _strip == null or not is_visible_in_tree():
		return
	_time += delta
	var frame := int(_time * _strip.fps)
	if not loops and frame > _strip.last_frame():
		_strip = null
		finished.emit()
		queue_free()
		return
	# Going round, a film with a ring frame goes on from frame 1 after it (FilmStrip.looped).
	frame = _strip.looped(frame)
	if frame == _shown:
		return
	_shown = frame
	var picture := _strip.image(frame)
	if picture == null:
		return
	if _texture == null:
		_texture = ImageTexture.create_from_image(picture)
	else:
		_texture.update(picture)
	queue_redraw()


func _draw() -> void:
	if _texture != null:
		draw_texture_rect(_texture, Rect2(Vector2.ZERO, size), false)

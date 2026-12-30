extends Control

## The Smacker films as frame packs (tools/convert_video.py): the win film EXTRO2 (0xc7b42) and
## the short EXTRO1 under a loss (0xc740d). 640 x 184 films have tall pixels and fill 368 lines. Any key or click ends one, as the handbook says.

signal finished

var name_playing := ""
var _strip: FilmStrip
var _shown := -1
var _time := 0.0
var _rect := Rect2()
var _texture: ImageTexture
var _sound: AudioStreamPlayer
## A frame to wait for, and what to do past it.
var _cue_frame := -1
var _cue: Callable
## FUN_000c7970: the text over the film in font 4 at (70, 15), 500 wide, lines 24 apart, and the
## winner's flag at (20, 12) and (572, 12) (0xc79a5, 0xc79b8; 1.3 0x7b095, 0x7b0a8).
var _caption := ""
var _caption_owner := ""
const CAPTION := Rect2(70, 15, 500, 24)
const CAPTION_FLAGS := [Vector2(20, 12), Vector2(572, 12)]


func _init() -> void:
	# A film without an upscaled one is small, and would show its pixels in a large window.
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS if Style.use_hd else CanvasItem.TEXTURE_FILTER_NEAREST
	size = Vector2(640, 480)
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false


func _ready() -> void:
	_sound = AudioStreamPlayer.new()
	_sound.bus = "Speech"
	add_child(_sound)


func play(film: String) -> bool:
	_strip = FilmStrip.new()
	if not _strip.open(film):
		_strip = null
		finished.emit()
		return false
	name_playing = film
	var width := _strip.width
	var height := _strip.height
	var tall := height * (2 if height <= 240 else 1)
	_rect = Rect2(0, (480 - tall) / 2.0, width, tall)
	_shown = -1
	_time = 0.0
	_texture = null
	_cue_frame = -1
	_caption = ""
	visible = true
	if is_inside_tree():
		grab_focus()
	var path := FilmStrip.sound_for(film)
	if ResourceLoader.exists(path):
		_sound.stream = load(path)
		_sound.play()
	return true


func cue(frame: int, then: Callable) -> void:
	_cue_frame = frame
	_cue = then


func caption(text: String, owner_key: String) -> void:
	_caption = text
	_caption_owner = owner_key
	queue_redraw()


func stop() -> void:
	if not visible:
		return
	visible = false
	name_playing = ""
	_strip = null
	_sound.stop()
	finished.emit()


func _process(delta: float) -> void:
	if not visible:
		return
	_time += delta
	var frame := int(_time * _strip.fps)
	# Played once, a film ends before any ring frame (FilmStrip.last_frame).
	if frame > _strip.last_frame():
		stop()
		return
	if _cue_frame >= 0 and frame > _cue_frame:
		_cue_frame = -1
		_cue.call()
	if frame == _shown:
		return
	_shown = frame
	var image := _strip.image(frame)
	if image != null:
		if _texture == null:
			_texture = ImageTexture.create_from_image(image)
		else:
			_texture.update(image)
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if (event is InputEventMouseButton and event.pressed) or (event is InputEventKey and event.is_pressed()):
		stop()
		accept_event()


## FUN_0012faa0 (1.3 0x8ba30, asked by the film loop at 0x28b17 and the win's at 0xc7a90): a key,
## Escape among them, or a mouse button ends the film. A key comes to _gui_input only while the
## board holds the focus.
func _unhandled_key_input(event: InputEvent) -> void:
	if is_visible_in_tree() and event.is_pressed() and not event.is_echo():
		stop()
		get_viewport().set_input_as_handled()


## The remake's own: in a window wider than 4:3 a click in the black beside the film ends it too.
func _has_point(_point: Vector2) -> bool:
	return true


func _draw() -> void:
	draw_rect(Rect2(-2000, -2000, 4640, 4480), Color.BLACK)
	if _texture != null:
		draw_texture_rect(_texture, _rect, false)
	if _caption != "":
		var face := GFont.numbered(4)
		var y := CAPTION.position.y + face.px
		var line := ""
		for word in _caption.split(" "):
			var longer := word if line == "" else line + " " + word
			if face.font.get_string_size(longer, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x > CAPTION.size.x and line != "":
				draw_string(face.font, Vector2(CAPTION.position.x, y), line, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px)
				y += CAPTION.size.y
				line = word
			else:
				line = longer
		draw_string(face.font, Vector2(CAPTION.position.x, y), line, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px)
		var flag := Style.sheet_region(Balance.flag_sheet(), Balance.flag_frame(_caption_owner), Vector2i(48, 32), 19)
		for at: Vector2 in CAPTION_FLAGS:
			draw_texture(flag, at)

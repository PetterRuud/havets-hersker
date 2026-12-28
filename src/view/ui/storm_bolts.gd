class_name StormBolts
extends Control

## A storm's lightning: three GANIM sprites (0x28390) that 0xcdf50 flashes, each with its thunder.
## The lookout's are chunk 1, 16 x 24, four frames (1.3 0xf5b81..0xf5c83); the harbor's chunk 0,
## 31 x 73, eleven frames of which the last seven are empty (0xc7020). Both run at 20 frames a
## second and are drawn only while they flash.
##
## 0xcdf50, each bolt on its own: while it flashes it steps on; otherwise, once more than a second
## has passed and two of the mixer's voices are free (0x82a90), the clock starts again and at
## random(100) < 5 the bolt flashes with thunder at note 0x3c - random(15), volume
## 0x7f - random(0x30) (0x829c0 one-shot, taking a voice if none is free).

const TRIAL := 1.0
const CHANCE := 5
const FPS := 20.0

## The bolt's frames on one row, frame_size each; frames past them are empty.
var art: Texture2D
var frame_size := Vector2.ZERO
## The frames of a flash (the sprite's +0x3a).
var frames := 4
## Each bolt's top left.
var places: Array[Vector2] = []
## The storm's sprites exist (set when the screen opens in a storm).
var running := false
## Drawn (both looks draw them; off, a screen would hear the thunder alone).
var shown := true
var voices: Voices
var _wait: Array[float] = []
var _flash: Array[float] = []


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func setup(texture: Texture2D, size_of: Vector2, frame_count: int, at: Array[Vector2]) -> void:
	art = texture
	frame_size = size_of
	frames = frame_count
	places = at
	_wait.resize(places.size())
	_wait.fill(0.0)
	_flash.resize(places.size())
	_flash.fill(-1.0)


func set_running(on: bool) -> void:
	if on == running:
		return
	running = on
	_wait.fill(0.0)
	_flash.fill(-1.0)
	queue_redraw()


func _process(delta: float) -> void:
	if not running or not is_visible_in_tree():
		return
	if voices == null:
		voices = get_tree().get_first_node_in_group("voices") as Voices
	for index in places.size():
		_wait[index] += delta
		if _flash[index] >= 0.0:
			_flash[index] += delta
			if int(_flash[index] * FPS) >= frames:
				_flash[index] = -1.0
			queue_redraw()
			continue
		if _wait[index] <= TRIAL or (voices != null and voices.free_voices() < 2):
			continue
		_wait[index] = 0.0
		if randi() % 100 >= CHANCE:
			continue
		_flash[index] = 0.0
		queue_redraw()
		if voices != null:
			voices.weather_shot("thunder", WeatherSounds.NOTE - randi() % 15, 0x7f - randi() % 0x30, WeatherSounds.CENTRE, true)


## Whether a bolt flashes now (for the test).
func flashing() -> bool:
	return _flash.any(func(time: float) -> bool: return time >= 0.0)


func _draw() -> void:
	if not shown or art == null:
		return
	var across := int(art.get_width() / maxf(frame_size.x, 1.0))
	for index in places.size():
		if _flash[index] < 0.0:
			continue
		var frame := int(_flash[index] * FPS)
		if frame >= across:
			continue
		draw_texture_rect_region(art, Rect2(places[index], frame_size), Rect2(Vector2(frame * frame_size.x, 0), frame_size))

class_name PixelBirds
extends Control

## 1.3's birds: single pixels in palette colour 0x16 (PALETTE.PAL and PPANSA..C.PAL: 10, 11, 11 in
## the VGA's six bits, so (40, 44, 44)), each flying in its own box. 0xcda00 makes one, 0xcddf0
## steps it, 0xcdb10 draws it and 0xcdac0 frees it. The lookout has three (0xf5c97..0xf5cec), at
## the view's x 8..0x32, 0x39..0x64 and 0x6b..0x96, y 2..0xa (FleetView.LOOKOUT_BIRDS).
##
## "Grafikk: ny" draws a gull on the same bird (GULL), where it is and as wide as its pixels are,
## from nothing to seven and back: it glides from pixel to pixel over the step, its wings beat
## from the one form to the other, and it grows and shrinks over the second that a wing state lasts.
##
## The record: +0 x, +4 y, +8 dx, +0xc dy, +0x10..+0x1c the box (x0, y0, x1, y1), +0x20 made,
## +0x21 its clock, +0x50 the flip, +0x54 the wings, +0x58 the colour, +0x5c the counter.

## 0xcddf0 steps a bird once more than 0x19 hundredths have passed on its clock.
const STEP := 0.25
const COLOUR := Color8(40, 44, 44)
## 0xcdb10's pixels by wing state (1 and 7, 2 and 6, 3 and 5, 4; 0 draws nothing), each from the
## bird's (x, y), in its two forms by the flip (+0x50): [flip 0, flip 1].
const WINGS := {
	1: [[Vector2i(3, 1)], [Vector2i(3, 1)]],
	2: [[Vector2i(2, 0), Vector2i(3, 1), Vector2i(4, 0)], [Vector2i(2, 1), Vector2i(3, 0), Vector2i(4, 1)]],
	3: [[Vector2i(1, 0), Vector2i(2, 0), Vector2i(3, 1), Vector2i(4, 0), Vector2i(5, 0)],
		[Vector2i(1, 1), Vector2i(2, 0), Vector2i(3, 1), Vector2i(4, 0), Vector2i(5, 1)]],
	4: [[Vector2i(0, 0), Vector2i(1, 0), Vector2i(2, 0), Vector2i(3, 1), Vector2i(4, 0), Vector2i(5, 0), Vector2i(6, 0)],
		[Vector2i(0, 1), Vector2i(1, 0), Vector2i(2, 0), Vector2i(3, 1), Vector2i(4, 0), Vector2i(5, 0), Vector2i(6, 1)]],
}

## tools/comfyui/birds_ny/make_gull.py: a wing beat in GULL_FRAMES from the form of flip 0 to the
## form of flip 1, each frame GULL_CELL of the original's pixels, the bird's middle in its middle.
const GULL := "res://assets/ui/ny/gull.png"
const GULL_FRAMES := 8
const GULL_CELL := Vector2(8, 4)
const GULL_WIDEST := 7.0
## The middle of the patterns from the bird's (x, y).
const MIDDLE := Vector2(3.5, 1.5)
## How wide the patterns are, by wing state.
const SPANS: Array[float] = [0.0, 1.0, 3.0, 5.0, 7.0, 5.0, 3.0, 1.0]

## Each bird's box as (x0, y0, x1, y1), inclusive.
var boxes: Array[Rect2i] = []
var running := false
## The birds, as made by 0xcda00 and stepped by 0xcddf0.
var birds: Array[Dictionary] = []
var _gull: Texture2D
## The birds' own draws, apart from the world's stream so that a board's look changes no game.
var rng := RandomNumberGenerator.new()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	rng.randomize()


## The boxes as 0xcda00's (x0, y0, x1, y1): Rect2i's position is (x0, y0), its end (x1, y1).
func setup(box_list: Array[Rect2i]) -> void:
	boxes = box_list


## The board's set-up makes them (0xcda00) and its close frees them (0xcdac0).
func set_running(on: bool) -> void:
	if on == running:
		return
	running = on
	birds.clear()
	if on:
		for box in boxes:
			birds.append(make(box))
	queue_redraw()


## 0xcda00: x = x0 + random(x1 − x0), y = y0 + random(y1 − y0), still, the flip random(2), the
## wings folded (0) and the counter 0.
func make(box: Rect2i) -> Dictionary:
	return {
		"x": box.position.x + _random(box.end.x - box.position.x),
		"y": box.position.y + _random(box.end.y - box.position.y),
		"dx": 0, "dy": 0, "box": box, "clock": 0.0,
		"flip": _random(2), "wings": 0, "counter": 0,
		"seen": Vector2.INF, "span": 0.0,
	}


## The game's random(n) (0x843d0 with 0 and n − 1): 0..n − 1, 0 for none.
func _random(n: int) -> int:
	return rng.randi_range(0, n - 1) if n > 0 else 0


func _process(delta: float) -> void:
	if not running or not is_visible_in_tree():
		return
	var moved := false
	for bird in birds:
		bird["clock"] = float(bird["clock"]) + delta
		if float(bird["clock"]) > STEP:
			bird["clock"] = 0.0
			step(bird)
			moved = true
	if GraphicsOptions.scenes:
		for bird in birds:
			glide(bird, delta)
		moved = true
	if moved:
		queue_redraw()


## The gull's way after its bird: at most a pixel a step along each axis, as the bird moves, and
## two pixels of span a second, as its wing states are four steps each. One left behind (the look was
## the classic one meanwhile) is put where its bird is.
static func glide(bird: Dictionary, delta: float) -> void:
	var to := Vector2(int(bird["x"]), int(bird["y"]))
	var seen: Vector2 = bird["seen"]
	if not seen.is_finite() or seen.distance_to(to) > 3.0:
		seen = to
	bird["seen"] = Vector2(move_toward(seen.x, to.x, delta / STEP), move_toward(seen.y, to.y, delta / STEP))
	bird["span"] = move_toward(float(bird["span"]), SPANS[int(bird["wings"])], 2.0 * delta / (STEP * 4.0))


## The frame of the wing beat: from the form the last step had to the one it has now.
static func beat(bird: Dictionary) -> int:
	var part := smoothstep(0.0, 1.0, clampf(float(bird["clock"]) / STEP, 0.0, 1.0))
	return roundi((part if int(bird["flip"]) == 1 else 1.0 - part) * (GULL_FRAMES - 1))


## 0xcddf0, one step: the counter on and the flip over; every 8 steps or at the box's edge a new
## dx (and dy) of random(3) − 1; every 4 steps the wings (0 opens at random(256) & 7 == 0, 4 goes on
## at random(256) & 0xf == 0, 1, 2, 3, 5 and 6 go on, 7 folds to 0); then the move, held in the box.
func step(bird: Dictionary) -> void:
	var box: Rect2i = bird["box"]
	var counter := int(bird["counter"]) + 1
	bird["counter"] = counter
	bird["flip"] = int(bird["flip"]) ^ 1
	var x := int(bird["x"])
	var y := int(bird["y"])
	if (counter & 7) == 0 or x == box.position.x or x == box.end.x:
		bird["dx"] = _random(3) - 1
	if (counter & 7) == 0 or y == box.position.y or y == box.end.y:
		bird["dy"] = _random(3) - 1
	if (counter & 3) == 0:
		var wings := int(bird["wings"])
		match wings:
			0:
				if (_random(256) & 7) == 0:
					wings = 1
			4:
				if (_random(256) & 0xf) == 0:
					wings = 5
			7:
				wings = 0
			_:
				wings += 1
		bird["wings"] = wings
	bird["x"] = clampi(x + int(bird["dx"]), box.position.x, box.end.x)
	bird["y"] = clampi(y + int(bird["dy"]), box.position.y, box.end.y)


## 0xcdb10's pattern for a wing state: 1 and 7, 2 and 6, 3 and 5 share theirs.
static func pixels(wings: int, flip: int) -> Array:
	if wings <= 0 or wings > 7:
		return []
	var shape: int = wings if wings <= 4 else 8 - wings
	return WINGS[shape][1 if flip != 0 else 0]


func _draw() -> void:
	if not running:
		return
	if GraphicsOptions.scenes:
		_draw_gulls()
		return
	for bird in birds:
		var at := Vector2(int(bird["x"]), int(bird["y"]))
		for pixel: Vector2i in pixels(int(bird["wings"]), int(bird["flip"])):
			draw_rect(Rect2(at + Vector2(pixel), Vector2.ONE), COLOUR)


func _draw_gulls() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	# Kept: a picture nothing holds is gone before it is drawn.
	if _gull == null:
		_gull = load(GULL)
	var cell := Vector2(_gull.get_width() / float(GULL_FRAMES), _gull.get_height())
	for bird in birds:
		var span := float(bird["span"])
		var seen: Vector2 = bird["seen"]
		if span <= 0.0 or not seen.is_finite():
			continue
		var wide := GULL_CELL * span / GULL_WIDEST
		draw_texture_rect_region(_gull, Rect2(seen + MIDDLE - wide / 2.0, wide), Rect2(Vector2(cell.x * beat(bird), 0), cell))

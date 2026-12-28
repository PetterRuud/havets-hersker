class_name SpeedGraph
extends Control

## [ShipSpeed], ScreenRect 270/130/320/160, 0x701ba: a ship's speed against the wind's strength,
## one curve for each of the five angles to the wind, on a grid of 16 knots by 16 strengths.
## A cross marks the wind and speed now.

const GRID := Color8(182, 133, 72)
## Col0..Col4, palette 67, 6, 2, 14, 18: wind from astern round to dead ahead.
const CURVES: Array[Color] = [Color8(24, 24, 153), Color8(12, 170, 0), Color8(255, 194, 40), Color8(218, 40, 40), Color8(12, 12, 12)]
## 0x19345c, palette 19.
const CROSS := Color8(16, 20, 16)
const STEPS := 16
const CROSS_REACH := 5.0

## Five rows of 17 speeds in tenths of a knot.
var curves: Array = []
var strength := 0
var speed_now := 0


func _init() -> void:
	position = Vector2(270, 130)
	size = Vector2(320, 160)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _spot(wind: float, tenths: float) -> Vector2:
	return Vector2(wind * size.x / STEPS, size.y - tenths / 10.0 * size.y / STEPS)


func _draw() -> void:
	for step in STEPS + 1:
		draw_line(_spot(step, 0), _spot(step, STEPS * 10), GRID, 1.0)
		draw_line(_spot(0, step * 10), _spot(STEPS, step * 10), GRID, 1.0)
	for index in curves.size():
		var line := PackedVector2Array()
		for wind in (curves[index] as Array).size():
			line.append(_spot(wind, float(curves[index][wind])))
		if line.size() > 1:
			draw_polyline(line, CURVES[index], 1.0)
	var now := _spot(strength, speed_now)
	draw_line(now + Vector2(-CROSS_REACH, -CROSS_REACH), now + Vector2(CROSS_REACH, CROSS_REACH), CROSS, 1.0)
	draw_line(now + Vector2(CROSS_REACH, -CROSS_REACH), now + Vector2(-CROSS_REACH, CROSS_REACH), CROSS, 1.0)

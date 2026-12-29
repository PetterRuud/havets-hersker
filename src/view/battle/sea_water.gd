class_name SeaWater
extends Control

## The battle's sea in "Grafikk: ny": the level's rendered picture, waves moving over its open water
## with the battle's wind (sea_water.gdshader). SeaBattle keeps one behind its own drawing and lets it
## draw the field's picture; on the classic look, and for a picture that does not say where its water
## lies, SeaBattle draws the picture itself and the sea stands still, as 1.3's does
## (notes/ghidra/battle.md, "The sea").

## tools/comfyui/battle/seas/water.py: where the water lies open and how deep, and the waves on it.
const WATER := "res://assets/battle/back/ny/water/%s.webp"
const WAVES := "res://assets/battle/back/ny/waves.png"
## The local wind's strength (World.local_wind) from which the sea is at its wildest.
const STORM := 14.0

var picture: Texture2D
var scroll := Vector2.ZERO


func _init() -> void:
	show_behind_parent = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	material = ShaderMaterial.new()
	(material as ShaderMaterial).shader = preload("res://src/view/battle/sea_water.gdshader")


## The sea of a level's album (bback09) under a wind, or none when it stands still.
func show_sea(album: String, back: Texture2D, wind: int, strength: int) -> void:
	var map := WATER % album
	visible = back != null and Style.redrawn("res://assets/battle/back/%s.png" % album) and ResourceLoader.exists(map)
	picture = back if visible else null
	if not visible:
		return
	var water := material as ShaderMaterial
	water.set_shader_parameter("water", load(map))
	water.set_shader_parameter("waves", load(WAVES))
	water.set_shader_parameter("field", back.get_size())
	water.set_shader_parameter("wind", direction(wind))
	water.set_shader_parameter("force", 0.0 if wind == 0 else clampf(strength / STORM, 0.15, 1.0))
	queue_redraw()


## The way the waves go under a battle wind (BattleSim.wind), which is where it blows from: 1
## north-east, then clockwise. A calm keeps a slow swell from the west.
static func direction(wind: int) -> Vector2:
	if wind == 0:
		return Vector2.RIGHT
	return Vector2.DOWN.rotated(wind * PI / 4.0)


func follow(view: Vector2, at: Vector2, time: float) -> void:
	(material as ShaderMaterial).set_shader_parameter("time", time)
	if size != view or scroll != at:
		size = view
		scroll = at
		queue_redraw()


func _draw() -> void:
	if picture != null:
		draw_texture_rect_region(picture, Rect2(Vector2.ZERO, size), Rect2(scroll, size))

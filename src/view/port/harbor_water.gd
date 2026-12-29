class_name HarborWater
extends RefCounted

## The moving water of the harbor in "Grafikk: ny", in the place of the original's film (HWATERA to HWATERC over
## its picture): the picture and its wings under harbor_water.gdshader.

## Where the wide picture (32:9) is water (tools/comfyui/harbor_ny/make_harbor.py).
const MASK := "res://assets/harbor/ny/water.png"
## The part of the wide picture that the left wing, the picture and the right wing show.
const LEFT := Vector2(0.0, 0.3125)
const MIDDLE := Vector2(0.3125, 0.375)
const RIGHT := Vector2(0.6875, 0.3125)
## The local wind's strength from which the harbor has its stormy picture (Harbor._weather_letter).
const STORM := 14.0

static var _noise: NoiseTexture2D


## Sets the picture's and its wings' water going at that wind, or with none lays them still.
static func set_going(picture: TextureRect, wings: Array[TextureRect], on: bool, strength := 0) -> void:
	var parts: Array = [[picture, MIDDLE]]
	if wings.size() == 2:
		parts.append_array([[wings[0], LEFT], [wings[1], RIGHT]])
	for part: Array in parts:
		var rect: TextureRect = part[0]
		if not on or not ResourceLoader.exists(MASK):
			rect.material = null
			continue
		if rect.material == null:
			rect.material = _material(part[1])
		(rect.material as ShaderMaterial).set_shader_parameter("force", clampf(strength / STORM, 0.0, 1.0))


static func _material(share: Vector2) -> ShaderMaterial:
	if _noise == null:
		var waves := FastNoiseLite.new()
		waves.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		waves.frequency = 0.022
		waves.fractal_octaves = 4
		_noise = NoiseTexture2D.new()
		_noise.width = 256
		_noise.height = 256
		_noise.seamless = true
		_noise.noise = waves
	var made := ShaderMaterial.new()
	made.shader = preload("res://src/view/port/harbor_water.gdshader")
	made.set_shader_parameter("water", load(MASK))
	made.set_shader_parameter("noise", _noise)
	made.set_shader_parameter("from", share.x)
	made.set_shader_parameter("span", share.y)
	return made

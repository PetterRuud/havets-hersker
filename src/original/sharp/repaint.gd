class_name Repaint
extends RefCounted

## Redraws a picture at four times its size with a small neural network on the graphics card: 18 layers of
## 3x3 convolutions (realesr-animevideov3 of Real-ESRGAN, BSD licence), as in the owner's Sea Legends, where
## tools/repaint_weights.py makes repaint.bin from the published file. Needs Vulkan, Metal or Direct3D.

const SHADER := "res://src/original/sharp/repaint.glsl"
const WEIGHTS := "res://src/original/sharp/repaint.bin"
const SCALE := 4
const LAYERS := 18
const BAND := 100  # rows of blocks done at once, so that the pictures for the steps between stay small
const VERSIONS := ["begin", "begin_next", "multiply_first", "multiply", "multiply_last", "finish", "finish_last"]

var size := Vector2i.ZERO
## What is redrawn, for a shader to write, and what came of it, for one to read.
var picture: RID
var result: RID
var _band := BAND
var _rd: RenderingDevice
var _shaders: Array[RID] = []  # in the order of VERSIONS
var _pipelines: Array[RID] = []
var _weights: Array[RID] = []  # for each layer: 16 places, then the offsets and slopes
var _features: Array[RID] = []  # what the last layer made and what this one makes, then two for the steps between
var _sets: Array[RID] = []  # like the weights


## Null when this computer cannot do it.
static func create(rd: RenderingDevice) -> Repaint:
	var file: RDShaderFile = load(SHADER)
	var weights := FileAccess.get_file_as_bytes(WEIGHTS)
	if rd == null or file == null or weights.is_empty():
		return null
	var made := Repaint.new()
	made._rd = rd
	# Half floats are faster, but Godot cannot say which graphics cards have them.
	var half := "_half" if RenderingServer.get_current_rendering_driver_name() == "metal" else ""
	for version: String in VERSIONS:
		var shader := rd.shader_create_from_spirv(file.get_spirv(version + half))
		if not shader.is_valid():
			made.free_all()
			return null
		made._shaders.append(shader)
		made._pipelines.append(rd.compute_pipeline_create(shader))
	var base := 0
	for layer in LAYERS:
		var length := (1 if layer == 0 else 16) * (12 if layer == LAYERS - 1 else 16) * 32
		for place in 17:
			if place == 16:
				length = 256
			made._weights.append(rd.uniform_buffer_create(length, weights.slice(base, base + length)))
			base += length
	return made


## Makes room for pictures of this size: the pictures of one size after another need no more.
func resize(new_size: Vector2i) -> void:
	if new_size == size:
		return
	_drop_pictures()
	size = new_size
	_band = mini(BAND, ceili(size.y / 2.0))
	picture = _make(size, RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM, 1)
	result = _make(size * SCALE, RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM, 1)
	for i in 4:
		_features.append(_make(size if i < 2 else Vector2i(ceili(size.x / 2.0) * 4, _band * 4), RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT, 16))
	for layer in LAYERS:
		var before := _features[(layer + 1) % 2]
		var after := result if layer == LAYERS - 1 else _features[layer % 2]
		var ends := _weights[layer * 17 + 16]
		_add_set(before, _features[2], ends, _version(layer, 0))
		for place in 16:
			_add_set(_features[2], _features[3], _weights[layer * 17 + place], _version(layer, 1))
		_add_set(_features[3], after, ends, _version(layer, 2))


## `picture` into `result`, in a list of the caller's.
func draw(list: int) -> void:
	for layer in LAYERS:
		for y in range(0, size.y, _band * 2):
			_layer(list, layer, Rect2i(0, y, size.x, mini(size.y - y, _band * 2)))


func _layer(list: int, layer: int, area: Rect2i) -> void:
	var last := layer == LAYERS - 1
	# Blocks of 2x2 are calculated together.
	var blocks := Vector2i(ceili(area.size.x / 2.0), ceili(area.size.y / 2.0))
	var groups := Vector2i(ceili(blocks.x / 8.0), ceili(blocks.y / 8.0))
	var numbers := PackedInt32Array([area.position.x, area.position.y, blocks.x, blocks.y, size.x, size.y, ceili(size.x / 2.0), _band, 0, 0, 0, 0])
	var step := func(set_index: int, pipeline: int, depth: int, place: int) -> void:
		numbers[8] = place
		_rd.compute_list_bind_compute_pipeline(list, _pipelines[pipeline])
		_rd.compute_list_bind_uniform_set(list, _sets[layer * 18 + set_index], 0)
		_rd.compute_list_set_push_constant(list, numbers.to_byte_array(), 48)
		_rd.compute_list_dispatch(list, groups.x, groups.y, depth)
	step.call(0, _version(layer, 0), 1 if layer == 0 else 16, 0)
	_rd.compute_list_add_barrier(list)
	for place in 16:
		step.call(1 + place, _version(layer, 1), 1, place)
	_rd.compute_list_add_barrier(list)
	step.call(17, _version(layer, 2), 4 if last else 16, 0)
	_rd.compute_list_add_barrier(list)


## Which of VERSIONS does a step of a layer.
static func _version(layer: int, step: int) -> int:
	match step:
		0: return 0 if layer == 0 else 1
		1: return 2 if layer == 0 else 4 if layer == LAYERS - 1 else 3
	return 6 if layer == LAYERS - 1 else 5


func free_all() -> void:
	_drop_pictures()
	for rid: RID in _pipelines + _shaders + _weights:
		if rid.is_valid():
			_rd.free_rid(rid)
	_pipelines.clear()
	_shaders.clear()
	_weights.clear()


func _drop_pictures() -> void:
	for rid: RID in _sets + _features + [picture, result]:
		if rid.is_valid():
			_rd.free_rid(rid)
	_sets.clear()
	_features.clear()
	picture = RID()
	result = RID()
	size = Vector2i.ZERO


func _add_set(from: RID, to: RID, weights: RID, version: int) -> void:
	var uniforms: Array[RDUniform] = []
	for binding in 4:
		var u := RDUniform.new()
		u.uniform_type = RenderingDevice.UNIFORM_TYPE_UNIFORM_BUFFER if binding == 3 else RenderingDevice.UNIFORM_TYPE_IMAGE
		u.binding = binding
		u.add_id([picture, from, to, weights][binding])
		uniforms.append(u)
	_sets.append(_rd.uniform_set_create(uniforms, _shaders[version], 0))


func _make(of: Vector2i, format: RenderingDevice.DataFormat, layers: int) -> RID:
	var f := RDTextureFormat.new()
	f.width = of.x
	f.height = of.y
	f.format = format
	f.usage_bits = RenderingDevice.TEXTURE_USAGE_STORAGE_BIT
	if layers > 1:
		f.texture_type = RenderingDevice.TEXTURE_TYPE_2D_ARRAY
		f.array_layers = layers
	return _rd.texture_create(f, RDTextureView.new())

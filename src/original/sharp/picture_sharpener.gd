class_name PictureSharpener
extends RefCounted

## Makes a picture of the original's four times as large on the graphics card, by the rules
## tools/upscale_art.py has for the pictures: the network's shapes (Repaint) with the original's colour,
## its texture and a little grain (finish.glsl). It has a device of its own, so it can work on a thread:
## make it and use it on the same one.

const SHADER := "res://src/original/sharp/finish.glsl"
const STEPS := ["fill", "blur", "finish"]
const SCALE := Repaint.SCALE
## Of each kind of picture: how much of the original's light and dark, of its texture, and of fine and
## coarse grain. The network keeps more of the texture than the larger ones the shares of
## tools/upscale_art.py were chosen for, so there is less of it to give back.
const RECIPES := {
	"board": [0.0, 0.25, 0.03, 0.015],
	"picture": [0.0, 0.2, 0.02, 0.0],
	"chart": [0.4, 0.2, 0.02, 0.01],
	"sprite": [0.25, 0.2, 0.0, 0.0],
	"icon": [0.25, 0.2, 0.0, 0.0],
}
## These are cut out, so what lies under their transparent parts must not show at the edge.
const CUT_OUT := ["sprite", "icon"]

var _rd: RenderingDevice
var _network: Repaint
var _shaders: Array[RID] = []
var _pipelines: Array[RID] = []
var _sets: Array[RID] = []
var _source: RID
var _soft: RID
var _to: RID


## Null when this computer cannot do it: without Vulkan, Metal or Direct3D, or without a window.
static func create() -> PictureSharpener:
	var rd := RenderingServer.create_local_rendering_device()
	if rd == null:
		return null
	var made := PictureSharpener.new()
	made._rd = rd
	made._network = Repaint.create(rd)
	var file: RDShaderFile = load(SHADER)
	if made._network == null or file == null:
		made.free_all()
		return null
	for step: String in STEPS:
		var shader := rd.shader_create_from_spirv(file.get_spirv(step))
		if not shader.is_valid():
			made.free_all()
			return null
		made._shaders.append(shader)
		made._pipelines.append(rd.compute_pipeline_create(shader))
	return made


## The picture at four times its size, or null when the card gave nothing. fade: how many of its pixels it
## fades in from its edges, for a film that lies in a picture.
func sharpen(picture: Image, kind: String, fade := 0.0) -> Image:
	if picture.get_format() != Image.FORMAT_RGBA8:
		picture = picture.duplicate()
		picture.convert(Image.FORMAT_RGBA8)
	_resize(picture.get_size())
	_rd.texture_update(_source, 0, picture.get_data())
	var recipe: Array = RECIPES[kind]
	var numbers := PackedByteArray()
	numbers.resize(32)
	numbers.encode_s32(0, picture.get_width())
	numbers.encode_s32(4, picture.get_height())
	numbers.encode_s32(8, int(kind in CUT_OUT))
	numbers.encode_float(12, fade)
	for i in 4:
		numbers.encode_float(16 + i * 4, recipe[i])
	var list := _rd.compute_list_begin()
	_step(list, 0, numbers, picture.get_size())
	_step(list, 1, numbers, picture.get_size())
	_network.draw(list)
	_step(list, 2, numbers, picture.get_size() * SCALE)
	_rd.compute_list_end()
	_rd.submit()
	_rd.sync()
	var pixels := _rd.texture_get_data(_to, 0)
	var size := picture.get_size() * SCALE
	return Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBA8, pixels) if pixels.size() == size.x * size.y * 4 else null


func _step(list: int, step: int, numbers: PackedByteArray, area: Vector2i) -> void:
	_rd.compute_list_bind_compute_pipeline(list, _pipelines[step])
	_rd.compute_list_bind_uniform_set(list, _sets[step], 0)
	_rd.compute_list_set_push_constant(list, numbers, numbers.size())
	_rd.compute_list_dispatch(list, ceili(area.x / 8.0), ceili(area.y / 8.0), 1)
	_rd.compute_list_add_barrier(list)


func _resize(size: Vector2i) -> void:
	if size == _network.size:
		return
	_drop_pictures()
	_network.resize(size)
	_source = _make(size, RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM, RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT)
	_soft = _make(size, RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT, 0)
	_to = _make(size * SCALE, RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM, RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT)
	for shader in _shaders:
		var uniforms: Array[RDUniform] = []
		for binding in 5:
			var uniform := RDUniform.new()
			uniform.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE
			uniform.binding = binding
			uniform.add_id([_source, _network.picture, _soft, _network.result, _to][binding])
			uniforms.append(uniform)
		_sets.append(_rd.uniform_set_create(uniforms, shader, 0))


func _make(size: Vector2i, format: RenderingDevice.DataFormat, usage: int) -> RID:
	var wanted := RDTextureFormat.new()
	wanted.width = size.x
	wanted.height = size.y
	wanted.format = format
	wanted.usage_bits = RenderingDevice.TEXTURE_USAGE_STORAGE_BIT | usage
	return _rd.texture_create(wanted, RDTextureView.new())


func _drop_pictures() -> void:
	for rid: RID in _sets + [_source, _soft, _to]:
		if rid.is_valid():
			_rd.free_rid(rid)
	_sets.clear()
	_source = RID()
	_soft = RID()
	_to = RID()


func free_all() -> void:
	_drop_pictures()
	for rid: RID in _pipelines + _shaders:
		if rid.is_valid():
			_rd.free_rid(rid)
	if _network != null:
		_network.free_all()
	_rd.free()

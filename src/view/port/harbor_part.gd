class_name HarborPart
extends TextureRect

## One thing that "Grafikk: ny" draws over the harbor's picture: a fort in one of its states, the kontor, the
## piers, the yard, a hull for sale, a ship of the chosen fleet, a fleet far out (tools/blender/harbor_view.py,
## cut out by tools/comfyui/harbor_ny/make_harbor.py with its shadow and its mirror image). It lies where it was
## rendered, under the button that the classic look draws the original's picture with.

## What there is: name -> {"at": its corner on the 640 x 480 picture, "flag": where on it a flag flies}. A
## "fleet/..." ship's corner is from its place's (Harbor.SHIP_SLOTS).
const PLACES := "res://src/data/harbor_ny.json"
const PICTURE := "res://assets/harbor/ny/parts/%s.png"
const SCALE := 4.0
## The colour change that turns the fair picture's land into the storm's, for the weather letter "b".
const STORM := "res://src/data/harbor_storm.json"

static var _places := {}
static var _storm := {}

## Lit, under the mouse or marked: brighter, with a warm rim.
var lit := false:
	set(on):
		lit = on
		(material as ShaderMaterial).set_shader_parameter("lit", 1.0 if on else 0.0)
		if _flag != null:
			(_flag.material as ShaderMaterial).set_shader_parameter("lit", 1.0 if on else 0.0)
var _flag: TextureRect


static func _read(path: String) -> Dictionary:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	return data if data is Dictionary else {}


## The part of that name with its place's corner there, or null when there is no such picture.
static func make(part: String, corner := Vector2.ZERO, letter := "a") -> HarborPart:
	if _places.is_empty():
		_places = _read(PLACES)
	var file := picture_file(part)
	if not _places.has(part) or not ResourceLoader.exists(file):
		return null
	var made := HarborPart.new()
	made.name = part.replace("/", "_")
	made.set_meta("part", part)
	made.texture = Style.art(file)
	made.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	made.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	made.stretch_mode = TextureRect.STRETCH_SCALE
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	made.size = made.texture.get_size() / SCALE
	made.position = corner + _at(part, "at")
	made.material = ShaderMaterial.new()
	(made.material as ShaderMaterial).shader = preload("res://src/view/port/harbor_part.gdshader")
	if letter == "b":
		made._weather(storm())
	return made


static func picture_file(part: String) -> String:
	return PICTURE % part.replace("/", "_")


static func _at(part: String, key: String) -> Vector2:
	var pair: Array = _places[part][key]
	return Vector2(float(pair[0]), float(pair[1]))


## STORM as the shader's parameters.
static func storm() -> Dictionary:
	if _storm.is_empty():
		var data := _read(STORM)
		var rows: Array = data.get("rows", [])
		for index in rows.size():
			_storm[["row_r", "row_g", "row_b"][index]] = Vector3(float(rows[index][0]), float(rows[index][1]), float(rows[index][2]))
		var add: Array = data.get("offset", [0.0, 0.0, 0.0])
		_storm["offset"] = Vector3(float(add[0]), float(add[1]), float(add[2]))
	return _storm


func _weather(change: Dictionary) -> void:
	for key: String in change:
		(material as ShaderMaterial).set_shader_parameter(key, change[key])


## Lights up while the mouse is over the button.
func follow(button: Control) -> void:
	button.mouse_entered.connect(set.bind("lit", true))
	button.mouse_exited.connect(set.bind("lit", false))


# --- Afloat --------------------------------------------------------------------------------------------

## How far a ship rolls, in radians, and how long a roll takes.
const ROLL := 0.009
const ROLL_SECONDS := 2.6


## A ship at anchor rolls a little about her waterline, in the storm more.
func swim(waterline: float, phase: int, letter := "a") -> void:
	pivot_offset = Vector2(size.x / 2.0, waterline)
	var far := ROLL * (2.2 if letter == "b" else 1.0)
	rotation = -far
	var roll := create_tween().set_loops().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	roll.tween_property(self, "rotation", far, ROLL_SECONDS)
	roll.tween_property(self, "rotation", -far, ROLL_SECONDS)
	# By the clock, so that a ship drawn anew (each choice draws them all) goes on where she was.
	roll.custom_step(fmod(Time.get_ticks_msec() / 1000.0 + phase * 1.7, ROLL_SECONDS * 2.0))


## The flag's box on the picture, a fifth of it room for its waves at the top and at the foot, and one flag
## on the boards' sheet (Balance.flag_sheet) without its edge.
const FLAG_SIZE := Vector2(9.6, 11.0)
const FLAG_ROOM := 0.2
const FLAG_CELL := Vector2i(20, 15)
const FLAG_COLUMNS := 12
const FLAG_CLOTH := Rect2(0.25, 0.25, 18.75, 13.75)

## The flags' pictures by the sheet and the frame on it.
static var _flags := {}


## The owner's flag at the masthead, the one the boards show (the user's wish of 2026-12-28; the original's
## ships fly none). It streams to the left, the way the bows of the hulls for sale lie.
func fly(owner_name: String) -> void:
	var part := str(get_meta("part"))
	if not (_places[part] as Dictionary).has("flag"):
		return
	_flag = TextureRect.new()
	_flag.name = "Flag"
	_flag.texture = flag_picture(Balance.flag_sheet("_small"), Balance.flag_frame(owner_name))
	_flag.set_meta("flag", [Balance.flag_sheet("_small"), Balance.flag_frame(owner_name)])
	_flag.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_flag.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_flag.stretch_mode = TextureRect.STRETCH_SCALE
	_flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_flag.size = FLAG_SIZE
	_flag.position = _at(part, "flag") - Vector2(0.0, FLAG_SIZE.y * FLAG_ROOM)
	# Turned over about the pole.
	_flag.scale.x = -1.0
	_flag.material = ShaderMaterial.new()
	(_flag.material as ShaderMaterial).shader = preload("res://src/view/port/ship_flag.gdshader")
	(_flag.material as ShaderMaterial).set_shader_parameter("room", FLAG_ROOM)
	add_child(_flag)


## One flag of the sheet without its edge, with mipmaps, as it is seen small.
static func flag_picture(sheet: String, frame: int) -> Texture2D:
	var key := "%s|%d|%s" % [sheet, frame, GraphicsOptions.scenes]
	if not _flags.has(key):
		var image := Style.art(sheet).get_image()
		if image.is_compressed():
			image.decompress()
		var times := float(image.get_width()) / (FLAG_CELL.x * FLAG_COLUMNS)
		var at := Vector2(Vector2i(frame % FLAG_COLUMNS, frame / FLAG_COLUMNS) * FLAG_CELL) + FLAG_CLOTH.position
		var cloth := image.get_region(Rect2i(at * times, FLAG_CLOTH.size * times))
		cloth.convert(Image.FORMAT_RGB8)
		cloth.generate_mipmaps()
		_flags[key] = ImageTexture.create_from_image(cloth)
	return _flags[key]


# --- Ashore --------------------------------------------------------------------------------------------

const MEN_FRAMES := 6
const MEN_SECONDS := 0.24


## HYARDA's men at the yard's work, their film's pictures one after another.
static func men(letter: String) -> Control:
	var film := Control.new()
	film.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for index in MEN_FRAMES:
		var picture := make("men/%d" % index, Vector2.ZERO, letter)
		if picture != null:
			picture.visible = film.get_child_count() == 0
			film.add_child(picture)
	var timer := Timer.new()
	timer.wait_time = MEN_SECONDS
	timer.autostart = true
	timer.timeout.connect(func() -> void:
		var frames := film.get_children().filter(func(node: Node) -> bool: return node is HarborPart)
		for index in frames.size():
			if frames[index].visible:
				frames[index].visible = false
				frames[(index + 1) % frames.size()].visible = true
				break)
	film.add_child(timer)
	return film


## HFANIM's three fires in a fallen fort: the box they lie in on the harbor's picture, each fire's foot in it, how
## wide and how high it burns at the most. Measured on the seven films, which have them at the same places.
const FIRE_BOX := Rect2(207, 156, 70, 62)
const FIRES: Array[Vector4] = [Vector4(15.0, 56.0, 7.0, 13.0), Vector4(35.0, 60.0, 15.0, 25.0), Vector4(49.0, 56.5, 7.0, 12.0)]
## How high they burn through a film's 77 frames at 10 a second, each seventh frame of HFANIM5.
const FIRE_COURSE: Array[float] = [0.84, 1.0, 0.26, 0.08, 0.25, 0.52, 0.62, 0.58, 0.35, 0.23, 0.53]
const FIRE_STEP := 0.7
static var _fire_noise: NoiseTexture2D


## The fire in a fallen fort, going round as the original's film does.
static func fire() -> ColorRect:
	if _fire_noise == null:
		var tongues := FastNoiseLite.new()
		tongues.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		tongues.frequency = 0.02
		tongues.fractal_octaves = 3
		_fire_noise = NoiseTexture2D.new()
		_fire_noise.width = 256
		_fire_noise.height = 256
		_fire_noise.seamless = true
		_fire_noise.noise = tongues
	var made := ColorRect.new()
	made.name = "Fire"
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	made.position = FIRE_BOX.position
	made.size = FIRE_BOX.size
	var burning := ShaderMaterial.new()
	burning.shader = preload("res://src/view/port/fort_fire.gdshader")
	burning.set_shader_parameter("noise", _fire_noise)
	burning.set_shader_parameter("box", FIRE_BOX.size)
	burning.set_shader_parameter("flames", FIRES)
	burning.set_shader_parameter("height", FIRE_COURSE[0])
	made.material = burning
	var course := made.create_tween().set_loops()
	for index in FIRE_COURSE.size():
		course.tween_property(burning, "shader_parameter/height", FIRE_COURSE[(index + 1) % FIRE_COURSE.size()], FIRE_STEP).from(FIRE_COURSE[index])
	return made

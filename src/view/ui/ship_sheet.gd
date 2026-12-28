class_name ShipSheet
extends Control

## FUN_00057ae0, the ship's page, opened by a right click on a hull in the harbor (0x4eb56,
## 0x4bf7d) or the buy box's "i": the film over the whole screen with its sound. A click in the
## middle (FUN_000570a0, 512 x 352 at (64, 64)) lays the text over it or takes it off
## (FUN_00057180, FUN_000575d0): DESCRIBE.TXT's name in font 4 and text in font 2, and the
## five rows of [Erklaerung Schiffsdaten] with their values 190 to the right (FUN_00057320).
## Anywhere else, or Escape, leaves. FUN_00057ae0 starts the film with flags 0x409 (1.3 at 0x1160b6),
## and bit 1 takes it on past its last frame, so it goes round through its ring frame (FilmStrip.looped;
## notes/ghidra/screens.md), its sound with it.

signal closed

const TEXT_AREA := Rect2(0x40, 0x40, 0x200, 0x160)
const VALUES_X := 0xbe
const ROWS_DOWN := 0x26
const LINE := 23
# The page's font colours (0x193ad4 through FUN_00128bf0) turn the orange faces yellow.
const YELLOW := Color(1.0, 1.5, 1.0)
const NAMES := {"brig": "Die Brigg", "corvette": "Die Korvette", "frigate": "Die Fregatte", "fluyt": "Die Fleute", "galleon": "Die Galeone"}
const FILMS := {"brig": "brigg", "corvette": "korvette", "frigate": "fregatte", "fluyt": "fleute", "galleon": "galeone"}
const KEYS := {"brig": "Erklaerung Brigg", "corvette": "Erklaerung Korvette", "frigate": "Erklaerung Fregatte", "fluyt": "Erklaerung Fleute", "galleon": "Erklaerung Galeone"}
# DESCRIBE.TXT in English.
const TEXTS := {
	"brig": "Brigantines, snows and brigs are two-masted square-rigged ships. They serve above all as fast sailers for privateering and escort duty, and for scouting over shorter distances. They are valued for their agility and speed.",
	"corvette": "Corvettes are more or less smaller frigates. Despite their somewhat lesser size they are fully fit for war. They can be used for scouting, courier, guard and escort duties, and they often serve the powers in extending their colonial conquests.",
	"frigate": "Frigates are preferred for escorting merchantmen and for pursuing and taking enemy ships. With their good sailing qualities and considerable fighting value they are used to overawe subject peoples and to fight pirates.",
	"fluyt": "Developed by Dutch shipwrights, the fluyt, unlike the galleon, is purely a merchant ship. Its extraordinary performance plays a decisive part in the rise of Dutch seafaring, and it is the model for merchant ships in all the yards of Europe.",
	"galleon": "Galleons count as well-armed merchant ships and warships. The Spanish use them to carry silver and gold from the American colonies. The English and Dutch rely on them too: well armed and gathered in small fleets, they need fear no opponent.",
}

var _strip: FilmStrip
var _texture: ImageTexture
var _time := 0.0
var _shown := -1
var _title: Label
var _body: Label
var _labels: Label
var _figures: Label
var _sound: AudioStreamPlayer


func _init() -> void:
	# A film without an upscaled one is small, and would show its pixels in a large window.
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS if Style.use_hd else CanvasItem.TEXTURE_FILTER_NEAREST
	size = Vector2(640, 480)
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false
	set_meta("cursor", Style.CURSOR_DOOR)
	var middle := Control.new()
	middle.position = TEXT_AREA.position
	middle.size = TEXT_AREA.size
	middle.mouse_filter = Control.MOUSE_FILTER_PASS
	GameText.keep(middle, "MOUSE", "Info", "tooltip_text")
	middle.set_meta("cursor", Style.CURSOR_ARROW)
	add_child(middle)
	_title = _text(TEXT_AREA.position, int(TEXT_AREA.size.x), 4)
	_body = _text(TEXT_AREA.position + Vector2(0, 32), int(TEXT_AREA.size.x), 2)
	_body.horizontal_alignment = HORIZONTAL_ALIGNMENT_FILL
	_labels = _text(Vector2.ZERO, VALUES_X, 2)
	_figures = _text(Vector2.ZERO, int(TEXT_AREA.size.x) - VALUES_X, 2)


func _ready() -> void:
	_sound = AudioStreamPlayer.new()
	_sound.bus = "Speech"
	add_child(_sound)


func _text(at: Vector2, wide: int, font: int) -> Label:
	var label := Label.new()
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(label, font)
	label.self_modulate = YELLOW
	label.add_theme_constant_override("line_spacing", 0)
	label.position = at
	label.custom_minimum_size = Vector2(wide, 0)
	label.size = Vector2(wide, 0)
	label.visible = false
	add_child(label)
	return label


## Each row's value, as FUN_00057320 prints it of a new hull at the technology.
static func figures(world: World, hull: String) -> String:
	var spec: Dictionary = world.ships.get(hull, {})
	var word := func(key: String) -> String: return GameText.text("DESCRIBE", key)
	var lines := [
		"%d-%d %s" % [int(spec.get("crew_min", 0)), Balance.crew_limit(hull, world.tech), word.call("Mann")],
		"2x%d %s" % [Balance.gun_ports(hull, world.tech) / 2, word.call("Kanonen")],
		"%d %s" % [Balance.hold_tons(hull, world.tech), word.call("Tonnen")],
		"%d %s" % [Balance.top_speed(int(spec.get("speed", 0)), world.tech), word.call("sm/h")],
		"%d %s" % [int(spec.get("leak_max", 0)), word.call("Lecks")],
	]
	return "\n".join(lines)


func open(world: World, hull: String) -> void:
	_title.text = GameText.text("DESCRIBE", str(NAMES.get(hull, "")))
	var own := GameText.text("DESCRIBE", str(KEYS.get(hull, "")))
	_body.text = own if own != "" else str(TEXTS.get(hull, ""))
	_figures.text = figures(world, hull)
	_labels.text = GameText.text("DESCRIBE", "Erklaerung Schiffsdaten").replace(": ", ":\n")
	var rows := _body.position.y + (_body.get_line_count() - 1) * LINE + ROWS_DOWN
	_labels.position = Vector2(TEXT_AREA.position.x, rows)
	_figures.position = Vector2(TEXT_AREA.position.x + VALUES_X, rows)
	_show_text(false)
	var film := str(FILMS.get(hull, ""))
	_strip = FilmStrip.new()
	if not _strip.open(film):
		_strip = null
	_texture = null
	_time = 0.0
	_shown = -1
	visible = true
	grab_focus()
	var path := "res://assets/video/%s.mp3" % film
	if _sound != null and ResourceLoader.exists(path):
		# The film's own sound track (the sea), which goes round with the film (sound_end).
		_sound.stream = load(path)
		_sound.play()
	queue_redraw()


## The original opens the ship's film with its sound tracks (1.0 0x57bc5: Smacker flags 0x20e040),
## so the sound rides in the frames and plays on as the film goes round. Frame 0 carries Smacker's
## second of lead (every ship track is 1.0 s longer than its film's frames), so the first pass plays
## the whole track and every pass after it the track from the second frame's sound to its end, a pass
## of sound to a pass of film. The MP3s' own end is padded (Godot reads the brig's 9.10 s as 9.25),
## so the page goes back itself.
const SOUND_LEAD := 1.0


## Where the film's sound track ends, and where it starts again, in seconds.
func sound_end() -> float:
	return SOUND_LEAD + _strip.frames / _strip.fps


func sound_again() -> float:
	return SOUND_LEAD + 1.0 / _strip.fps


func shut() -> void:
	visible = false
	_strip = null
	if _sound != null:
		_sound.stop()
	closed.emit()


func _process(delta: float) -> void:
	if not visible or _strip == null:
		return
	_time += delta
	var frame := _strip.looped(int(_time * _strip.fps))
	if _sound.playing and _sound.get_playback_position() >= sound_end():
		_sound.play(sound_again())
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
	draw_rect(Rect2(-2000, -2000, 4640, 4480), Color.BLACK)
	if _texture != null:
		draw_texture_rect(_texture, Rect2(Vector2.ZERO, size), false)


func _show_text(on: bool) -> void:
	for label in [_title, _body, _labels, _figures]:
		label.visible = on


## 1.3 0x1156d0: the text laid on or off plays the state sound (0x1156ed); leaving, by a click or
## Escape, clicks (0x1157a1).
func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		accept_event()
		if TEXT_AREA.has_point(event.position):
			Voices.ui("state")
			_show_text(not _title.visible)
		else:
			Voices.ui()
			shut()
	elif event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		accept_event()
		Voices.ui()
		shut()

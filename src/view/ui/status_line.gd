class_name StatusLine
extends Label

## The remake's own: a line at the foot of the picture saying what a click did or why it was
## refused, where the original has no [Warnung] text for it. Off at first, as the original has no
## such line; F2 turns it on and off, and the choice is kept in user://setup.ini, section REMAKE.

const SECONDS := 4.0
const FADE := 0.5
## On the 640 x 480 picture: the line's top.
const AT_Y := 458.0

static var path := UserFiles.at("setup.ini")
static var enabled := false

var _left := 0.0


static func load_choice() -> void:
	var file := ConfigFile.new()
	if file.load(path) == OK:
		enabled = bool(file.get_value("REMAKE", "status_line", false))


static func keep_choice() -> void:
	var file := ConfigFile.new()
	file.load(path)
	file.set_value("REMAKE", "status_line", enabled)
	file.save(path)


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	z_index = 100
	visible = false
	horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	clip_text = true
	Style.label_font(self, 5)
	add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	add_theme_constant_override("outline_size", 4)


## Shows the text when the line is on; `always` shows it either way (the switch's own answer).
func say(text: String, always := false) -> void:
	if text == "" or not (enabled or always):
		return
	var room := get_viewport_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	self.text = text
	scale = Vector2(fit, fit)
	size = Vector2(640, 18)
	position = Vector2((room.x - 640.0 * fit) * 0.5, (room.y - 480.0 * fit) * 0.5 + AT_Y * fit)
	modulate.a = 1.0
	visible = true
	_left = SECONDS
	get_parent().move_child(self, get_parent().get_child_count() - 1)


func clear() -> void:
	visible = false
	_left = 0.0


func _process(delta: float) -> void:
	if not visible:
		return
	_left -= delta
	modulate.a = clampf(_left / FADE, 0.0, 1.0)
	if _left <= 0.0:
		visible = false

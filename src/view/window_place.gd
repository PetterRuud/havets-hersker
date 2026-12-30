class_name WindowPlace
extends RefCounted

## The remake's own: the window comes back as it was left, fullscreen or its size and place on
## its screen. Kept in user://setup.ini beside the sound, section WINDOW. Not used in the editor's
## Game tab, where the editor owns the window, nor headless or under a script (the tests).

## The least the window is made, on a screen that has room for it.
const LEAST := Vector2i(1280, 720)

static var path := UserFiles.at("setup.ini")
## Started from RecompLauncher's view for controllers: fullscreen, whatever the player has chosen for the
## desktop, which stays as it is until they leave fullscreen in the game.
static var big_picture := OS.get_environment("RECOMPLAUNCHER_MODE") == "bigpicture"


static func applies(window: Window) -> bool:
	return not Engine.is_embedded_in_editor() and DisplayServer.get_name() != "headless" \
		and not OS.get_cmdline_args().has("-s") and window != null


static func restore(window: Window) -> void:
	window.min_size = LEAST
	if not applies(window):
		return
	var file := ConfigFile.new()
	file.load(path)
	_put(window, file)
	if starts_full(file):
		window.mode = Window.MODE_FULLSCREEN


static func _put(window: Window, file: ConfigFile) -> void:
	var screen := int(file.get_value("WINDOW", "screen", window.current_screen))
	if screen < 0 or screen >= DisplayServer.get_screen_count():
		screen = DisplayServer.get_primary_screen()
	# The size and the place are the inside's, so the title bar and the edges take their part of the screen first.
	var before := window.position - window.get_position_with_decorations()
	var after := window.get_size_with_decorations() - window.size - before
	var room := DisplayServer.screen_get_usable_rect(screen).grow_individual(-before.x, -before.y, -after.x, -after.y)
	# Asked for with null as its default, Godot takes a place that was never kept for an error.
	var kept: Variant = file.get_value("WINDOW", "position") if file.has_section_key("WINDOW", "position") else null
	var place := inside(file.get_value("WINDOW", "size", window.size), kept, room)
	window.min_size = LEAST.min(room.size)
	window.current_screen = screen
	window.size = place.size
	window.position = place.position


static func keep(window: Window) -> void:
	if not applies(window):
		return
	var file := ConfigFile.new()
	file.load(path)
	var full := is_full(window)
	keep_full(file, full)
	file.set_value("WINDOW", "screen", window.current_screen)
	# A fullscreen window keeps the windowed size and place it had before.
	if not full and window.mode == Window.MODE_WINDOWED:
		file.set_value("WINDOW", "size", window.size)
		file.set_value("WINDOW", "position", window.position)
	file.save(path)


static func is_full(window: Window) -> bool:
	return window.mode in [Window.MODE_FULLSCREEN, Window.MODE_EXCLUSIVE_FULLSCREEN]


## F11, and the settings board's row.
static func set_full(window: Window, full: bool) -> void:
	window.mode = Window.MODE_FULLSCREEN if full else Window.MODE_WINDOWED
	keep(window)


static func starts_full(file: ConfigFile) -> bool:
	return big_picture or bool(file.get_value("WINDOW", "fullscreen", false))


static func keep_full(file: ConfigFile, full: bool) -> void:
	big_picture = big_picture and full
	if not big_picture:
		file.set_value("WINDOW", "fullscreen", full)


## The window in the room its screen has: no larger than that, and no smaller than LEAST where there is room for it.
## Without a place, as on the first start, it is put in the middle.
static func inside(size: Vector2i, place: Variant, room: Rect2i) -> Rect2i:
	size = size.clamp(LEAST.min(room.size), room.size)
	var middle := room.position + (room.size - size) / 2
	return Rect2i(fit(Rect2i(middle if place == null else place, size), room), size)


## A place moved onto the screen's usable rectangle, so a window saved on a screen since unplugged
## or made smaller does not come back out of sight.
static func fit(window: Rect2i, room: Rect2i) -> Vector2i:
	var place := window.position
	place.x = clampi(place.x, room.position.x, maxi(room.position.x, room.end.x - window.size.x))
	place.y = clampi(place.y, room.position.y, maxi(room.position.y, room.end.y - window.size.y))
	return place

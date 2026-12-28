extends SceneTree

## The remake's own window memory (src/view/window_place.gd): a saved place is brought back onto
## the screen, and nothing is kept or restored under a script.
## It needs nothing of the original's.
func _initialize() -> void:
	var failed := []
	var room := Rect2i(0, 25, 1920, 1055)
	if WindowPlace.fit(Rect2i(Vector2i(100, 100), Vector2i(1280, 720)), room) != Vector2i(100, 100):
		failed.append("moved a window that fits")
	if WindowPlace.fit(Rect2i(Vector2i(3000, -50), Vector2i(1280, 720)), room) != Vector2i(640, 25):
		failed.append("off-screen window not brought back: %s" % WindowPlace.fit(Rect2i(Vector2i(3000, -50), Vector2i(1280, 720)), room))
	if WindowPlace.fit(Rect2i(Vector2i(50, 50), Vector2i(2560, 1440)), room) != Vector2i(0, 25):
		failed.append("too large a window not put in the corner")
	# The first start: as large as the project says, in the middle, but never larger than the screen. A trial on GitHub's
	# Windows machine, with a screen of 1024 x 768, had the board of the first screen cut off at the right.
	for case: Array in [
		[Rect2i(0, 25, 1920, 1055), Rect2i(160, 102, 1600, 900)],
		[Rect2i(0, 31, 1366, 697), Rect2i(0, 31, 1366, 697)],
		[Rect2i(0, 31, 1024, 689), Rect2i(0, 31, 1024, 689)],
	]:
		var first := WindowPlace.inside(Vector2i(1600, 900), null, case[0])
		if first != case[1]:
			failed.append("the first start's window in %s is %s" % [case[0], first])
	if WindowPlace.inside(Vector2i(300, 200), Vector2i(50, 60), room) != Rect2i(50, 60, 1280, 720):
		failed.append("a window smaller than the least")
	if WindowPlace.applies(root.get_window()):
		failed.append("applies under a script")
	# From RecompLauncher's Big Picture mode: fullscreen, with the player's own choice left as it is until
	# they leave it.
	var file := ConfigFile.new()
	file.set_value("WINDOW", "fullscreen", false)
	WindowPlace.big_picture = true
	if not WindowPlace.starts_full(file):
		failed.append("Big Picture does not start in fullscreen")
	WindowPlace.keep_full(file, true)
	if file.get_value("WINDOW", "fullscreen"):
		failed.append("Big Picture's fullscreen kept as the player's choice")
	WindowPlace.keep_full(file, false)
	WindowPlace.keep_full(file, true)
	if not file.get_value("WINDOW", "fullscreen"):
		failed.append("the player's own turn to fullscreen not kept")
	WindowPlace.big_picture = false
	file.set_value("WINDOW", "fullscreen", false)
	if WindowPlace.starts_full(file):
		failed.append("fullscreen unasked")
	print("WINDOW PLACE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

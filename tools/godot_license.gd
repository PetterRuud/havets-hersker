extends SceneTree

## Writes the license of the Godot this runs in, and those of everything in it, to the file named after the
## "--": every download has to carry them (tools/make_release.sh).


func _initialize() -> void:
	var file := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	file.store_string("This game is made with the Godot Engine, https://godotengine.org\n\n%s\n" % Engine.get_license_text())
	file.store_string("\nGodot is made with these:\n")
	for component: Dictionary in Engine.get_copyright_info():
		file.store_string("\n%s\n" % component["name"])
		for part: Dictionary in component["parts"]:
			for owner: String in part["copyright"]:
				file.store_string("  (c) %s\n" % owner)
			file.store_string("  License: %s\n" % part["license"])
	var licenses := Engine.get_license_info()
	for title: String in licenses:
		file.store_string("\n\n%s\n\n%s\n" % [title, licenses[title]])
	file.close()
	quit()

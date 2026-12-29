class_name GraphicsOptions
extends RefCounted

## The remake's own graphics switch, "Grafikk: klassisk / ny" on the Optionstafel: every screen in the
## original's pictures (klassisk) or in the redrawn ones (ny, tools/comfyui/README.md). Classic is the
## default. Kept in setup.ini beside the sound, section GRAPHICS.

## True is the redrawn look. (Its first screens were the harbor and the town, as 3D scenes.)
static var scenes := false


## Not under a script (the tests and checks), so the player's choice never changes what they see.
static func load_file() -> void:
	if OS.get_cmdline_args().has("-s"):
		return
	var file := ConfigFile.new()
	if file.load(SoundOptions.path) == OK:
		scenes = bool(file.get_value("GRAPHICS", "scenes", scenes))


static func save() -> void:
	var file := ConfigFile.new()
	file.load(SoundOptions.path)
	file.set_value("GRAPHICS", "scenes", scenes)
	file.save(SoundOptions.path)

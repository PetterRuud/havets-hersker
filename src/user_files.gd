class_name UserFiles
extends RefCounted

## Where the player's own files live: settings, saves, the hall of fame and the first-help marks, and
## what is made from their copy of the original. RecompLauncher names a folder of its own for all of a
## game's files (RECOMPLAUNCHER_DATA), which it moves, keeps copies of and takes away with the game.
## What can be made again goes under cache/ there, which it leaves out of its copies.

static var home := _home()
## The same, but a script run with -s (every test, and the tools) gets tests/ in it instead, so a test
## can never overwrite or fill the player's real files.
static var root := _root()


static func at(name: String) -> String:
	return root + name


static func _home() -> String:
	var given := OS.get_environment("RECOMPLAUNCHER_DATA")
	return given.simplify_path().trim_suffix("/") + "/" if given != "" else "user://"


static func _root() -> String:
	var args := OS.get_cmdline_args()
	if args.has("-s") or args.has("--script"):
		DirAccess.make_dir_recursive_absolute(home + "tests")
		return home + "tests/"
	return home

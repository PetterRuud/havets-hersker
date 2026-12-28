extends Node

## The first scene. It goes on to the game at once when all of the original's is there (OriginalPack),
## and has the player show their copy first when it is not (FirstScreen, which also makes the sharp
## pictures, OriginalSharp). After the "--" of the command line:
##   --game=<path>  the copy, a folder or a disc image
##   --prepare      only make from it what the game needs, without a window (OriginalPrepare), and quit
##   --play         never ask for the copy, as RecompLauncher has done that (recomplauncher.json): without
##                  what is made of it, quit with NOT_MADE, which the launcher has words for

const GAME := "res://src/view/game.tscn"
const COPY := "--game="
const NOT_MADE := 20


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var copy := ""
	for arg in args:
		if arg.begins_with(COPY):
			copy = arg.trim_prefix(COPY)
	if args.has("--prepare"):
		# RecompLauncher's page then shows the language the game comes up in.
		RemakeOptions.keep_language(RemakeOptions.first_language())
		get_tree().quit(OriginalPrepare.run(copy))
		return
	var ready := OriginalPack.is_ready()
	if args.has("--play") and not ready:
		printerr(OriginalPrepare.ASK)
		get_tree().quit(NOT_MADE)
	elif ready and not OriginalSharp.is_due():
		_play()
	else:
		WindowPlace.restore(get_window())
		var screen := FirstScreen.new()
		screen.done.connect(func() -> void:
			WindowPlace.keep(get_window())
			_play())
		add_child(screen)
		if ready:
			screen.open_sharp()
		else:
			screen.open(copy)


func _play() -> void:
	get_tree().change_scene_to_file.call_deferred(GAME)

class_name Start
extends Node

## The first scene. It goes on to the game at once when all of the original's is there (OriginalPack),
## and has the player show their copy first when it is not (FirstScreen, which also makes the sharp
## pictures, OriginalSharp). After the "--" of the command line:
##   --game=<path>  the copy, a folder or a disc image
##   --prepare      only make from it what the game needs, without a window (OriginalPrepare), and quit
##   --play         never ask for the copy, as RecompLauncher has done that (recomplauncher.json): without
##                  what is made of it, quit with NOT_MADE, which the launcher has words for
##   --setup        ask for another copy, though all is there: the Settings board's way back (again())
##   --update-test=<address>   try an update (GameUpdate)

const GAME := "res://src/view/game.tscn"
const COPY := "--game="
const PLAY := "--play"
const SETUP := "--setup"
const NOT_MADE := 20
## Seconds after which the program before an update has ended.
const AFTER_UPDATE := 5.0


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var copy := ""
	for arg in args:
		if arg.begins_with(COPY):
			copy = arg.trim_prefix(COPY)
	if args.has("--prepare"):
		# RecompLauncher's page then shows the language the game comes up in.
		RemakeOptions.keep_language()
		get_tree().quit(OriginalPrepare.run(copy))
		return
	get_tree().create_timer(AFTER_UPDATE).timeout.connect(GameUpdate.clean_up)
	if GameUpdate.test_address() != "":
		await GameUpdate.try_out(GameUpdate.test_address(), get_tree())
	var ready := OriginalPack.is_ready()
	if args.has(SETUP):
		_ask().open_again()
	elif args.has(PLAY) and not ready:
		printerr(OriginalPrepare.ASK)
		get_tree().quit(NOT_MADE)
	elif ready and not OriginalSharp.is_due():
		_play()
	else:
		var screen := _ask()
		if ready:
			screen.open_sharp()
		else:
			screen.open(copy)


func _ask() -> FirstScreen:
	WindowPlace.restore(get_window())
	var screen := FirstScreen.new()
	screen.done.connect(func() -> void:
		WindowPlace.keep(get_window())
		_play())
	add_child(screen)
	return screen


## Has the game, once it ends, start again where it asks for a copy. What is made from the old one is not
## loaded there (original_files.gd), so nothing of it is left when another takes its place.
static func again() -> void:
	OS.set_restart_on_exit(true, ["--", SETUP])


func _play() -> void:
	get_tree().change_scene_to_file.call_deferred(GAME)

extends SceneTree

# The game quits with the song stopped first (issue #34): a player still playing as the game goes,
# or stopped just before, leaves its playback and stream held at exit. Game.quit_game stops the song,
# drops its stream and quits after Game.QUIT_GAP; the window's close goes the same way.
var frames := 0
var game: Node


func _initialize() -> void:
	game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)


func _process(_delta: float) -> bool:
	frames += 1
	if frames != 120:
		return false
	var failed := []
	if not game.jukebox.is_playing():
		failed.append("no song at the start menu")
	if auto_accept_quit:
		failed.append("the window's close quits at once")
	game.voices.weather_shot("coast", 0x3c, 100)
	if not game.voices.weather_playing("coast"):
		failed.append("no weather bed to stop")
	game.quit_game()
	if game.jukebox.is_playing() or game.jukebox._player.stream != null:
		failed.append("the song still held as the quit began")
	if game.voices.weather_playing("coast") or game.voices._weather.any(func(one: AudioStreamPlayer) -> bool: return one.stream != null):
		failed.append("the weather's voices still held as the quit began")
	if not failed.is_empty():
		print("QUIT SONG FAIL " + ", ".join(failed))
		quit(1)
		return true
	# The game's own timer quits the tree after the gap.
	print("QUIT SONG OK")
	return false

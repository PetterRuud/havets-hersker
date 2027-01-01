extends SceneTree

## Ny's Theora films (FilmStrip.texture, tools/comfyui/films_ny/pack.py), played as a board plays them: each film's table
## in src/data/films_ny.json fits the film, a frame shows its own picture, a ring frame and a held end the one they are
## to, a film that goes on by itself keeps step with its board, also where the board has stood still or the film is at its
## own pace (EXTRO2's 10 frames a second of 12), it goes round, and the sailor's pictures come in another language's order. Without
## a window there is no picture to look at, so what is held is the player's place. It needs nothing of the original's.

var failed: Array = []


func _initialize() -> void:
	await process_frame
	GraphicsOptions.scenes = true
	var facts: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FilmStrip.NY_FILMS))
	var host := Control.new()
	root.add_child(host)
	for film: String in facts:
		if FileAccess.file_exists(FilmStrip.NY_FILM % film):
			failed.append("%s is there as a pack too" % film)
		var strip := FilmStrip.new()
		if not strip.open(film) or strip._stream == null:
			failed.append("%s does not open as Theora" % film)
			continue
		var first := strip.texture(0, host)
		if first == null or first.get_width() < strip.width * 2:
			failed.append("%s has no picture" % film)
			continue
		if roundi(strip._player.get_stream_length() * strip._own_fps) != strip._pictures:
			failed.append("%s has %.2f pictures, not %d" % [film, strip._player.get_stream_length() * strip._own_fps, strip._pictures])
		for frame: int in [strip.frames / 2, strip.frames - 1, 1]:
			strip.image(frame)
			var own := 0 if strip.ring and frame == strip.frames - 1 else mini(frame, strip._pictures - 1)
			if _shown(strip) != own:
				failed.append("%s's frame %d shows picture %d, not %d" % [film, frame, _shown(strip), own])
	if facts.size() < 50:
		failed.append("only %d films" % facts.size())

	# A film of 81 frames, its ring frame its first picture, begun near its end: round, and on.
	await _play("brigg", 72, 2.0, host)
	# One whose board shows it slower than its own rate.
	await _play("extro2", 0, 1.5, host)
	# The board stands still for half a second, as while a window is moved.
	await _play("escra09", 0, 1.5, host, 0.5)

	# Another order of the same pictures.
	var language := GameText.language
	GameText.language = "sv"
	var words := FilmStrip.words_for("escrd01")
	var sailor := FilmStrip.new()
	sailor.open("escrd01")
	for frame in sailor.frames:
		sailor.texture(frame, host)
		if sailor.frames != words.size() or _shown(sailor) != int(words[frame]) or not sailor._player.paused:
			failed.append("the Swedish sailor's frame %d shows %d, not %s" % [frame, _shown(sailor), words[frame]])
			break
	GameText.language = language

	# The film's player goes with the film.
	var player := sailor._player
	sailor = null
	await process_frame
	await process_frame
	if is_instance_valid(player):
		failed.append("a film that is done leaves its player")
	print("FILM THEORA OK" if failed.is_empty() else "FILM THEORA FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)


## The film as a board plays it, from a frame on and for some seconds of its own clock: each new frame is asked for, and when the
## next one is due the film shows one beside it, or as far off as the machine's last step took.
func _play(film: String, from: int, seconds: float, host: Control, still := 0.0) -> void:
	var strip := FilmStrip.new()
	strip.open(film)
	var time := from / strip.fps
	var last := Time.get_ticks_usec()
	var asked := -1
	var seen := 0
	var settled := 0
	while time < from / strip.fps + seconds:
		await process_frame
		var now := Time.get_ticks_usec()
		var step := (now - last) / 1000000.0
		time += step
		last = now
		var frame := strip.looped(int(time * strip.fps))
		if frame == asked:
			continue
		var off := absi(_shown(strip) - strip._picture(asked)) if asked >= 0 else 0
		if settled > 4 and off > 1 + ceili(step * strip.fps) and strip._picture(frame) > strip._picture(asked):
			failed.append("%s shows picture %d at the end of frame %d" % [film, _shown(strip), asked])
		asked = frame
		strip.texture(frame, host)
		seen += 1
		settled += 1
		if still > 0.0 and seen == 5:
			OS.delay_msec(int(still * 1000))
			settled = 0
	if seen < 6:
		failed.append("%s showed %d frames in %.1f s" % [film, seen, seconds])


func _shown(strip: FilmStrip) -> int:
	return int(strip._player.stream_position * strip._own_fps) if strip._player.is_playing() else strip._pictures - 1

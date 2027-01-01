extends SceneTree

const Plots := preload("res://src/view/port/plots.gd")

# Grafikk: ny plays its own films (tools/comfyui/films_ny/): the ship sheet's scenes, the
# Chronik's globe, the round screen's flags and the town's fire, each as long, as fast and as large
# as the original's; and the news boards' films (tools/comfyui/news_ny/: the large board's ESCRA01..10
# with ESCRA06A..E, ESCRB01..04 and 06, ESCRC01..07, the small board's sailor, ESCRD01..15, 17 and
# 19..21), also as long, as fast and as large, with no ring frame, so a board ends on their last
# frame; and the intro, the seven promotions and the two ends, whose last picture is the first again
# where the original's is (the intro and EXTRO2 are played once). The harbor's water, and the classic
# look, keep the original's. The Chronik's
# globe follows a switch of "Grafikk" on its next page, and ny's fire stands on the burnt factory's
# ground point over a rendered town view.
func _initialize() -> void:
	var failed := []
	# A Theora film's player wants a tree.
	await process_frame
	var was := GraphicsOptions.scenes
	var own: Array[String] = ["brigg", "korvette", "fregatte", "fleute", "galeone", "globe", "manim1"]
	for n in range(1, 13):
		own.append("sanim%d" % n)
	var news: Array[String] = []
	for n in range(1, 11):
		if n == 6:
			for letter in "abcde":
				news.append("escra06" + letter)
		else:
			news.append("escra%02d" % n)
	for n in [1, 2, 3, 4, 6]:
		news.append("escrb%02d" % n)
	for n in range(1, 8):
		news.append("escrc%02d" % n)
	for n in range(1, 22):
		if n != 16 and n != 18:
			news.append("escrd%02d" % n)
	own.append_array(news)
	var story: Array[String] = ["intro", "extro1", "extro2"]
	for n in range(1, 8):
		story.append("rank%d" % n)
	own.append_array(story)
	var kept: Array[String] = ["hwatera"]
	GraphicsOptions.scenes = false
	for film in own + kept:
		if FilmStrip.path_for(film).contains("/ny/"):
			failed.append("classic plays ny's %s" % film)
	GraphicsOptions.scenes = true
	for film in kept:
		if FilmStrip.path_for(film).contains("/ny/"):
			failed.append("ny replaced %s" % film)
	for film in own:
		if not FilmStrip.path_for(film).contains("/ny/"):
			failed.append("no ny film %s" % film)
			continue
		var ny := FilmStrip.new()
		GraphicsOptions.scenes = true
		var opened := ny.open(film)
		var old := FilmStrip.new()
		GraphicsOptions.scenes = false
		old.open(film)
		GraphicsOptions.scenes = true
		var picture := ny.image(0) if opened else null
		if picture == null or picture.get_width() < ny.width * 2:
			failed.append("%s frame" % film)
		# The flags loop ten frames; SANIM1..5 add the ring frame and SANIM6..12 are 12 lines
		# shorter, but every ny flag fills the 204 x 252 place.
		var flag := film.begins_with("sanim")
		var frames_ok := ny.frames == (10 if flag else old.frames)
		var size_ok := Vector2i(ny.width, ny.height) == (Vector2i(204, 252) if flag else Vector2i(old.width, old.height))
		if not frames_ok or not size_ok or not is_equal_approx(ny.fps, old.fps):
			failed.append("%s %d %s %.2f against %d %s %.2f" % [film, ny.frames, Vector2i(ny.width, ny.height), ny.fps, old.frames, Vector2i(old.width, old.height), old.fps])
		# A news board plays its film once and holds the last frame: ny's are real to the end, where
		# the classic ring films (ESCRA03, ESCRA06B, ESCRC01..07) end on the frame before the ring.
		if film in news:
			var classic_end := old.frames - 2 if film in FilmStrip.RING_FILMS else old.frames - 1
			if ny.ring or ny.last_frame() != ny.frames - 1 or old.last_frame() != classic_end:
				failed.append("%s ends on %d (classic %d)" % [film, ny.last_frame(), old.last_frame()])
			elif ny.image(ny.last_frame()) == null:
				failed.append("%s last frame" % film)
		if film in story and (ny.ring != old.ring or ny.loop_seconds() != old.loop_seconds() or ny.image(ny.frames - 1) == null):
			failed.append("%s goes round otherwise" % film)
		if film in story and ny.ring and ny.image(ny.frames - 1).get_data() != ny.image(0).get_data():
			failed.append("%s does not end on its first picture" % film)

	# A news board holds its film's last frame: in ny ESCRC01's 51st, its own (720 wide), where the
	# classic board holds the 50th, the one before the ring frame.
	var box := NewsBox.new()
	root.add_child(box)
	await process_frame
	for look in [false, true]:
		GraphicsOptions.scenes = look
		box.open({"film": "escrc01", "title": "", "body": "", "at": Vector2(100, 100)})
		box._time = 30.0
		box._process(0.0)
		var wide := box._texture.get_width() if box._texture != null else 0
		if box._shown != (50 if look else 49) or (look and wide != 720):
			failed.append("%s board holds frame %d (%d wide)" % ["ny" if look else "classic", box._shown, wide])
	box.shut()
	box.free()

	# The globe's film is the look's at each page, also after a switch.
	var board: Control = preload("res://src/view/ui/chronicle_board.gd").new()
	root.add_child(board)
	await process_frame
	var page: Dictionary = board.entry_for(1540, 9)
	var sizes := []
	for look in [false, true, false]:
		GraphicsOptions.scenes = look
		board.open(page)
		board._globe._process(0.05)
		sizes.append(board._globe._texture.get_width() if board._globe._texture != null else 0)
	if sizes[1] <= sizes[0] or sizes[2] != sizes[0]:
		failed.append("globe after a switch %s" % str(sizes))
	# 1.3 0xdf186: no globe over a month's picture, and the globe again on the next page without one.
	board.open(board.entry_for(1572, 4))
	var over: bool = board._globe.visible
	board.open(page)
	if over or board.picture >= 0 or not board._globe.visible:
		failed.append("globe over a picture %s, on a page without one %s" % [over, board._globe.visible])

	# Ny's fire over a rendered view: its foot on the ground point the burnt factory's sprite stands
	# on, half again as wide as the building (two units; its sprite is wider, with its shadow).
	GraphicsOptions.scenes = true
	for case in [[Vector2(320, 300), "a", 2], [Vector2(150, 420), "b", 3], [Vector2(500, 210), "a", 1]]:
		var fire := Plots.view_fire(case[0], case[1], case[2])
		var placed := Plots.view_factory(case[0], case[1], case[2])
		if fire.is_empty() or placed.is_empty():
			failed.append("no fire at %s" % str(case[0]))
			continue
		var ground := Plots.view_picture(Plots.view_ground(case[0]) + Vector3(0, Plots.VIEW_LOT_DEPTH, 0))
		var foot: Vector2 = fire[0] + Plots.FIRE_FOOT * float(fire[1])
		var unit := (placed[1] as Rect2).size.x / float(Plots.view_table()["sprites"][placed[0]]["size"][0]) * float(Plots.view_table()["px_per_unit"])
		var across := 68.0 * float(fire[1]) / (2.0 * unit)
		if foot.distance_to(ground) > 0.5 or across < 1.2 or across > 1.7 or fire[2] != placed[2]:
			failed.append("fire at %s: foot %s ground %s across %.2f" % [str(case[0]), str(foot), str(ground), across])
	GraphicsOptions.scenes = was
	print("FILMS NY OK" if failed.is_empty() else "FILMS NY FAIL " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)

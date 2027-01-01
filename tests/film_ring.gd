extends SceneTree

# Smacker's ring frame (notes/ghidra/screens.md): the packs keep it as one more last frame, which puts
# back the first picture. A film going round goes on from frame 1 after it, so it shows its first
# picture once a pass (the ship's page, flags 0x409, the globe, the harbor's water and yard, the round
# flags SANIM1..5); a film played once ends on the frame before it. Ny's ship films end on their first
# picture as a ring does; its globe and flags have none.
func _initialize() -> void:
	# A Theora film's player wants a tree.
	await process_frame
	var failed := []
	var strip := FilmStrip.new()
	strip.frames = 81
	strip.ring = true
	for c in [[0, 0], [79, 79], [80, 80], [81, 1], [82, 2], [160, 80], [161, 1]]:
		if strip.looped(c[0]) != c[1]:
			failed.append("ring film: count %d shows %d, not %d" % [c[0], strip.looped(c[0]), c[1]])
	if strip.last_frame() != 79:
		failed.append("ring film ends on %d" % strip.last_frame())
	strip.ring = false
	strip.frames = 77
	if strip.looped(77) != 0 or strip.looped(80) != 3 or strip.last_frame() != 76:
		failed.append("a film without a ring goes round wrong")
	# The original's frame counts without the ring frame (SMK2 headers).
	var own := {"brigg": 80, "fregatte": 60, "galeone": 100, "globe": 32, "hwatera": 100, "hyarda": 360,
		"sanim1": 10, "escrc01": 50, "rank7": 21, "extro1": 27}
	var plain := ["sanim6", "sanim12", "manim1", "hfanim1", "escra01"]
	GraphicsOptions.scenes = false
	for film in own:
		var s := FilmStrip.new()
		if not s.open(film):
			failed.append("%s does not open" % film)
			continue
		if not s.ring or s.frames != int(own[film]) + 1 or s.last_frame() != int(own[film]) - 1:
			failed.append("classic %s: ring %s, %d frames" % [film, s.ring, s.frames])
	for film in plain:
		var s := FilmStrip.new()
		if s.open(film) and s.ring:
			failed.append("classic %s has no ring frame" % film)
	GraphicsOptions.scenes = true
	for film in ["brigg", "korvette", "fregatte", "fleute", "galeone"]:
		var s := FilmStrip.new()
		if not s.open(film) or not s.ring or s.looped(s.frames) != 1:
			failed.append("ny %s does not go round through its ring frame" % film)
	for film in ["globe", "sanim1", "sanim6", "manim1"]:
		var s := FilmStrip.new()
		if s.open(film) and s.ring:
			failed.append("ny %s has no ring frame" % film)
	GraphicsOptions.scenes = false
	# The ship's page takes its sound round with the film, a pass of sound to a pass of film.
	var sheet := ShipSheet.new()
	root.add_child(sheet)
	await process_frame
	sheet.open(World.new(), "brig")
	# The track is 9.1 s, the lead and the 81 frames; each pass after the first plays it from 1.1 s, a pass of 8.
	if not is_equal_approx(sheet.sound_end(), 9.1) or not is_equal_approx(sheet.sound_again(), 1.1):
		failed.append("the brig's sound goes round from %.2f to %.2f s" % [sheet.sound_end(), sheet.sound_again()])
	if not is_equal_approx(sheet.sound_end() - sheet.sound_again(), sheet._strip.loop_seconds()):
		failed.append("a pass of the brig's sound is not a pass of its film")
	sheet.shut()
	sheet.free()
	# The promotion's RANK film and the ends' EXTRO1 go round (flags 0x409); a news film plays once and
	# holds its last frame before the ring frame (flags 8). RANK1: 30 frames in at 10 a second is frame
	# 10 of its second pass; EXTRO1 (10 a second, 28 frames): 36 in is frame 9; ESCRC01 holds 49.
	var box := NewsBox.new()
	root.add_child(box)
	await process_frame
	for c in [["rank1", 3.0, 10], ["extro1", 3.65, 9], ["escrc01", 30.0, 49]]:
		box.open({"film": c[0], "title": "", "body": "", "at": Vector2(100, 100)})
		box._time = c[1]
		box._process(0.0)
		if box._shown != c[2]:
			failed.append("%s at %.1f s shows frame %d, not %d" % [c[0], c[1], box._shown, c[2]])
	box.free()
	if failed.is_empty():
		print("PASS film_ring")
	else:
		for f in failed:
			print("FAIL ", f)
	quit(0 if failed.is_empty() else 1)

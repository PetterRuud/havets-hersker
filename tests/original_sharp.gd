extends SceneTree

## The original's pictures made larger on the player's machine (OriginalSharp): every picture of the import
## has its recipe and whole frames, Style and FilmStrip find what is made, and what is not is drawn plain.
## The drawing itself needs a graphics card, so it is held against the original only with a window:
##   Godot --path . -s tests/original_sharp.gd

## Letters are drawn anew (tools/make_fonts.py); lines a pixel wide stay as they are.
const PLAIN := ["harbor/bolts", "map/route_ring", "map/view_bolts"]
const UNUSED := "res://assets/harbor/bolts.png"
const DRIFT := preload("res://tests/sharp_drawing.gd").DRIFT

var failed: Array[String] = []


func _initialize() -> void:
	OriginalSharp._remove(OriginalSharp.folder())
	Style.use_hd = true
	_recipes()
	_found()
	var card := RenderingServer.get_rendering_device() != null
	if card:
		_drawn()
	elif OriginalSharp.is_due():
		failed.append("due without a graphics card")
	Style.use_hd = false
	OriginalSharp._remove(OriginalSharp.folder())
	if failed.is_empty():
		print("ORIGINAL SHARP OK" + ("" if card else " (the drawing SKIPPED: no graphics card without a window)"))
	else:
		print("ORIGINAL SHARP FAIL\n  " + "\n  ".join(failed))
	quit(0 if failed.is_empty() else 1)


func _expect(right: bool, wrong: String) -> void:
	if not right:
		failed.append(wrong)


func _recipes() -> void:
	var known: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tests/original_import.json"))["pictures"]
	for name: String in known:
		var path := "res://assets/%s.png" % name
		var kind: Variant = OriginalSharp._of(OriginalSharp.KINDS, path)
		if name.begins_with("ui/font/") or name in PLAIN:
			_expect(kind == null, "%s should stay plain" % name)
			continue
		_expect(PictureSharpener.RECIPES.has(kind), "%s has no recipe" % name)
		var size := Style.imported_size(path)
		var frame: Vector2i = OriginalSharp._of(OriginalSharp.FRAMES, path) if OriginalSharp._of(OriginalSharp.FRAMES, path) != null else size
		_expect(size % frame == Vector2i.ZERO, "%s: frames of %s in %s" % [name, frame, size])
		_expect(maxi(size.x, size.y) * PictureSharpener.SCALE <= OriginalSharp.LONGEST, "%s is too long" % name)


func _found() -> void:
	var size := Style.imported_size(UNUSED)
	_expect(not Style.art(UNUSED) is CanvasTexture, "a picture not made is not drawn plain")
	Style._art.clear()
	Style._keys[Style._look()].clear()
	var file := OriginalSharp.file(UNUSED)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var big := Image.create_empty(size.x * 4, size.y * 4, false, Image.FORMAT_RGBA8)
	FileAccess.open(file, FileAccess.WRITE).store_buffer(big.save_webp_to_buffer(true, 0.9))
	var drawn := Style.art(UNUSED)
	_expect(drawn is CanvasTexture and drawn.get_size() == Vector2(size), "a made picture is not found")
	_expect("bolts" in Style.hd_names("harbor"), "a made picture is not listed")
	# A film's pack, read as it was written.
	var pictures: Array[PackedByteArray] = []
	for shade in [0.0, 0.5, 1.0]:
		var picture := Image.create_empty(8, 8, false, Image.FORMAT_RGB8)
		picture.fill(Color(shade, shade, shade))
		pictures.append(picture.save_webp_to_buffer(true, 0.9))
	DirAccess.make_dir_recursive_absolute(OriginalSharp.film_file("made").get_base_dir())
	FileAccess.open(OriginalSharp.film_file("made"), FileAccess.WRITE).store_buffer(FilmStrip.pack(pictures, 12.0, 2, 2))
	var strip := FilmStrip.new()
	_expect(strip.open("made") and strip.frames == 3 and strip.fps == 12.0 and strip.width == 2 and strip.height == 2, "a made film does not open")
	var last := strip.image(2) if strip.frames == 3 else null
	_expect(last != null and last.get_width() == 8 and last.get_pixel(4, 4).r > 0.9, "a made film's last frame is wrong")


func _drawn() -> void:
	var drawing := preload("res://tests/sharp_drawing.gd")
	var sharpener := PictureSharpener.create()
	if sharpener == null:
		failed.append("no sharpener with a graphics card")
		return
	for path: String in ["res://assets/harbor/hback4a.png", "res://assets/dialogs/warning.png", "res://assets/ui/goods.png", "res://assets/ships/portraits.png", "res://assets/maps/world01.png"]:
		var plain := Style.imported_image(path)
		plain.convert(Image.FORMAT_RGBA8)
		var big := OriginalSharp.sharp(sharpener, path)
		if big == null or big.get_size() != plain.get_size() * 4:
			failed.append("%s is not made" % path)
			continue
		var drift := drawing.drift(plain, big)
		_expect(absf(drift) < DRIFT, "%s drifts by %.3f" % [path, drift])
	sharpener.free_all()

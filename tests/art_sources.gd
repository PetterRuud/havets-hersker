extends SceneTree

## Style.art's three kinds of picture (the redrawn sheet of "Grafikk: ny", the upscaled picture, the
## plain one) and what keeps them cheap: an imported picture decodes from its own file to the pixels
## load() gives; the large pictures are imported lossy and those that are numbers lossless; a ship album of
## the second five draws its colour's one sheet; a picture wider than the GPU takes is halved without
## the layout noticing; and the redrawn sheets and the large plain pictures count towards the budget.

const RING := "res://assets/ui/wheel_ring.png"
const VIEW := "res://assets/town/ny/views/view00.jpg"
## The pictures of "Grafikk: ny" that are numbers for a shader: how far, how deep, which way a wave leans.
const NUMBERS := ["_depth.png", "/back/ny/water/", "/back/ny/waves.png", "/harbor/ny/water.png"]
## A .png of "Grafikk: ny" that takes more than this in the import is to be lossy, but for the one whose thin yellow
## lines on blue go dull (notes/remake.md).
const LOSSLESS_MOST := 400000
const LOSSLESS_LARGE := ["res://assets/battle/ny/x4/result_ships.png"]


func _initialize() -> void:
	var failed: Array = []
	var was := GraphicsOptions.scenes
	var hd := Style.use_hd

	# The importer's file, read without the GPU: a lossy .jpg, and a lossy and a lossless .png with alpha.
	for file: String in [VIEW, "res://assets/battle/ny/x4/ram.png", "res://assets/ui/ny/x4/flags.png"]:
		var texture := load(file) as Texture2D
		var image := Style.imported_image(file)
		if image == null:
			failed.append("%s does not read from its imported file (the engine's layout changed?)" % file)
		elif image.get_format() != texture.get_image().get_format() or image.get_data() != texture.get_image().get_data():
			failed.append("%s reads other pixels than load() gives" % file)
		if Style.imported_size(file) != Vector2i(texture.get_size()):
			failed.append("%s size %s, not %s" % [file, Style.imported_size(file), texture.get_size()])
	if Style.imported_image("res://assets/none.png") != null or Style.imported_size("res://assets/none.png") != Vector2i.ZERO:
		failed.append("a missing picture read as something")

	# A rendered picture kept lossless is three times its JPEG in the game's files, and a board four times what it is as
	# lossy; the numbers must not be touched.
	var jpgs := 0
	var numbers := 0
	for file: String in _files("res://assets", ".import"):
		var picture := file.trim_suffix(".import")
		var number := NUMBERS.any(func(part: String) -> bool: return picture.contains(part))
		var jpg := picture.ends_with(".jpg")
		if not number and not jpg and not picture.contains("/ny/"):
			continue
		var settings := ConfigFile.new()
		settings.load(file)
		if str(settings.get_value("remap", "importer", "")) != "texture":
			continue
		var mode := int(settings.get_value("params", "compress/mode", -1))
		if number:
			numbers += 1
			if mode != 0:
				failed.append("%s is numbers, not a picture, and must stay Lossless" % picture)
		elif jpg:
			jpgs += 1
			if mode != 1 or float(settings.get_value("params", "compress/lossy_quality", 0.0)) < 0.9:
				failed.append("%s is not imported Lossy at 0.9 (compress/mode=1, compress/lossy_quality=0.9)" % picture)
		elif mode == 0 and picture not in LOSSLESS_LARGE:
			var made := FileAccess.open(str(settings.get_value("remap", "path", "")), FileAccess.READ)
			if made != null and made.get_length() > LOSSLESS_MOST:
				failed.append("%s is %d KB without loss: import it Lossy at 0.92 (compress/mode=1, compress/lossy_quality=0.92)" % [picture, made.get_length() / 1000])
	if numbers != 92:
		failed.append("%d pictures of numbers found, not 92" % numbers)
	if jpgs < 200:
		failed.append("only %d .jpg found" % jpgs)

	# The ship albums: five sheets for ten albums in ny, the original's ten in the classic look.
	Style.use_hd = false
	GraphicsOptions.scenes = true
	for album in 10:
		var sheet := Style.art("res://assets/battle/ships_%d.png" % album)
		var twin := Style.art("res://assets/battle/ships_%d.png" % (album % 5))
		if not sheet is CanvasTexture or sheet.get_size() != Vector2(1896, 395):
			failed.append("ny album %d is %s %s" % [album, sheet.get_class() if sheet != null else "null", sheet.get_size() if sheet != null else Vector2.ZERO])
		elif ((sheet as CanvasTexture).diffuse_texture as Texture2D).get_image().get_size() != Vector2i(5688, 1185):
			failed.append("ny album %d does not hold the redrawn sheet" % album)
		elif sheet != twin:
			failed.append("ny album %d has a texture of its own" % album)
	GraphicsOptions.scenes = false
	if Style.art("res://assets/battle/ships_5.png") == Style.art("res://assets/battle/ships_0.png") or Style.art("res://assets/battle/ships_5.png") is CanvasTexture:
		failed.append("the classic albums 0 and 5 are one picture")

	# Wider than the GPU takes: halved until it fits, reporting the original's size all the same.
	var limit := Style._texture_limit
	Style._texture_limit = 4096
	var looks := ["ny", "upscaled"]
	if not FileAccess.file_exists(Style.hd_file(RING)):
		print("no upscaled pictures here: the ring is looked at in ny alone")
		looks.pop_back()
	for look: String in looks:
		GraphicsOptions.scenes = look == "ny"
		Style.use_hd = look == "upscaled"
		Style._art.erase(Style._key(RING))
		var ring := Style.art(RING)
		var held := ((ring as CanvasTexture).diffuse_texture as Texture2D).get_image() if ring is CanvasTexture else null
		if held == null or ring.get_size() != Vector2(3834, 108):
			failed.append("%s ring is %s" % [look, ring.get_size() if ring != null else Vector2.ZERO])
		elif held.get_size() != Vector2i(3834, 108) or not held.has_mipmaps():
			failed.append("%s ring holds %s under a limit of 4096" % [look, held.get_size()])
		Style._art_bytes -= int(Style._art_sizes.get(Style._key(RING), 0))
		Style._art_sizes.erase(Style._key(RING))
		Style._art.erase(Style._key(RING))
	Style._texture_limit = limit
	GraphicsOptions.scenes = true
	Style.use_hd = false
	var whole := Style.art(RING)
	if ((whole as CanvasTexture).diffuse_texture as Texture2D).get_image().get_size() != Vector2i(15336, 432):
		failed.append("the ring is not whole without a limit")

	# The budget: a redrawn sheet and a town's view are counted, and let go of once nothing shows them.
	var sheet_key := Style._key("res://assets/battle/back/bback05.png")
	Style.art("res://assets/battle/back/bback05.png")
	var view := Style.art(VIEW)
	if not sheet_key.begins_with(Style.NY_KEY) or int(Style._art_sizes.get(sheet_key, 0)) < 2048 * 1536 * 3:
		failed.append("the redrawn sea is not counted: %s" % Style._art_sizes.get(sheet_key))
	if not view is CompressedTexture2D or int(Style._art_sizes.get(VIEW, 0)) != 1536 * 1152 * 4:
		failed.append("the town's view is not counted: %s" % Style._art_sizes.get(VIEW))
	if Style._art_sizes.has("res://assets/ui/goods.png") or Style.art("res://assets/ui/cursors.png") == null or Style._art_sizes.has("res://assets/ui/cursors.png"):
		failed.append("a small plain picture is counted")
	# Of the pictures nothing shows, the one longest unasked goes first: everything unused away, then
	# two seas, the first asked for again.
	var left := -1
	while left != Style._art_sizes.size():
		left = Style._art_sizes.size()
		Style._drop_art("")
	if Style._art.has(sheet_key) or not Style._art.has(VIEW):
		failed.append("letting go kept an unused picture or dropped one in use")
	var other_key := Style._key("res://assets/battle/back/bback11.png")
	var first := Style.art("res://assets/battle/back/bback05.png")
	var second := Style.art("res://assets/battle/back/bback11.png")
	first = Style.art("res://assets/battle/back/bback05.png")
	first = null
	second = null
	var before := Style._art_bytes
	# One goes at a call while the budget is not full; an expression above may still hold another.
	for _call in 8:
		if Style._art.has(other_key) and Style._art.has(sheet_key):
			Style._drop_art("")
	if Style._art.has(other_key) or not Style._art.has(sheet_key) or Style._art_bytes >= before:
		failed.append("of two unused seas the one asked for last went first")

	# What goes first is the place left behind, then the board, then what was queued for the screen
	# about to open, whichever was asked for last.
	Style.use_hd = true
	var place := "res://assets/battle/back/bback11.png"
	var board := "res://assets/dialogs/ships.png"
	var coming := "res://assets/battle/back/bback07.png"
	Style.prefetch([board], Style.BOARD)
	Style.prefetch([coming], Style.NEXT)
	Style.settle(-1)
	first = Style.art(place)
	first = null
	var keys := [Style._key(place), Style._key(board), Style._key(coming)]
	var gone: Array = []
	for _call in 24:
		Style._drop_art("")
		for key: String in keys:
			if not Style._art.has(key) and key not in gone:
				gone.append(key)
	if gone != keys:
		failed.append("unused pictures went in the order %s, not the place, the board, then the one queued for the next screen" % [gone])
	# Once shown, a picture queued for the next screen is a place's picture like any other.
	Style.prefetch([board], Style.BOARD)
	Style.prefetch([coming], Style.NEXT)
	Style.settle(-1)
	first = Style.art(coming)
	first = null
	for _call in 24:
		if Style._art.has(keys[1]) and Style._art.has(keys[2]):
			Style._drop_art("")
	if Style._art.has(keys[2]) or not Style._art.has(keys[1]):
		failed.append("a picture shown and left did not go before a board")

	GraphicsOptions.scenes = was
	Style.use_hd = hd
	print("ART SOURCES " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _files(folder: String, ending: String) -> Array:
	var found: Array = []
	var dir := DirAccess.open(folder)
	if dir == null:
		return found
	for file in dir.get_files():
		if file.ends_with(ending):
			found.append(folder + "/" + file)
	for sub in dir.get_directories():
		found.append_array(_files(folder + "/" + sub, ending))
	return found

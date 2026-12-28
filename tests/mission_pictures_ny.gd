extends SceneTree

## The mission letter's pictures follow "Grafikk": in ny Style.art takes the redrawn sheet
## (assets/map/ny/x4/mission_pictures.jpg, tools/comfyui/missions_ny/: four times the pixels, 21
## pictures seven to a row) and draws it at the original's 1680 x 432, so the board's 240 x 144
## regions land on the same pictures; every picture is drawn, none is the original's; the classic look
## keeps the original sheet.

const PATH := "res://assets/map/mission_pictures.png"
const NY := "res://assets/map/ny/x4/mission_pictures.jpg"


func _initialize() -> void:
	var failed: Array = []
	var was := GraphicsOptions.scenes
	# The classic look's upscaled twin (assets_hd/) is drawn only with a window; here the plain sheet.
	var hd := Style.use_hd
	Style.use_hd = false
	var board: TextureRect = preload("res://src/view/map/mission_board.gd").new()
	root.add_child(board)

	GraphicsOptions.scenes = false
	board._show_picture(21)
	var classic: AtlasTexture = board._picture.texture
	if classic.atlas is CanvasTexture or classic.atlas.get_size() != Vector2(1680, 432):
		failed.append("classic sheet %s %s" % [classic.atlas.get_class(), classic.atlas.get_size()])
	if classic.region != Rect2(6 * 240, 2 * 144, 240, 144):
		failed.append("classic region %s" % classic.region)

	GraphicsOptions.scenes = true
	if not ResourceLoader.exists(NY):
		failed.append("no ny sheet")
	board._show_picture(21)
	var ny: AtlasTexture = board._picture.texture
	if not ny.atlas is CanvasTexture or ny.atlas.get_size() != Vector2(1680, 432):
		failed.append("ny sheet %s %s" % [ny.atlas.get_class(), ny.atlas.get_size()])
	elif ny.region != classic.region:
		failed.append("ny region %s" % ny.region)
	else:
		var big := ((ny.atlas as CanvasTexture).diffuse_texture as Texture2D).get_image()
		if big.get_size() != Vector2i(1680, 432) * Style.NY_SHEET_SCALE:
			failed.append("ny pixels %s" % big.get_size())
		else:
			# Every picture drawn (not empty, not flat) and none the original's.
			var old: Image = (load(PATH) as Texture2D).get_image()
			old.convert(Image.FORMAT_RGB8)
			big.convert(Image.FORMAT_RGB8)
			for frame in 21:
				var cell := Rect2i((frame % 7) * 240, int(frame / 7) * 144, 240, 144)
				var picture := big.get_region(Rect2i(cell.position * 4, cell.size * 4))
				picture.resize(240, 144, Image.INTERPOLATE_BILINEAR)
				var stats := _spread(picture)
				if stats.y < 0.03:
					failed.append("picture %d flat (%.3f)" % [frame + 1, stats.y])
				if _difference(picture, old.get_region(cell)) < 0.04:
					failed.append("picture %d is the original's" % (frame + 1))

	# Switching back: the board's picture is the original sheet again.
	GraphicsOptions.scenes = false
	board._show_picture(3)
	Style.redress(board)
	if (board._picture.texture as AtlasTexture).atlas is CanvasTexture:
		failed.append("classic not back")
	GraphicsOptions.scenes = was
	Style.use_hd = hd
	print("MISSION PICTURES NY " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


## The mean brightness and its spread over the picture.
func _spread(image: Image) -> Vector2:
	var total := 0.0
	var squares := 0.0
	var n := 0
	for y in range(0, image.get_height(), 4):
		for x in range(0, image.get_width(), 4):
			var v := image.get_pixel(x, y).get_luminance()
			total += v
			squares += v * v
			n += 1
	var mean := total / n
	return Vector2(mean, sqrt(maxf(0.0, squares / n - mean * mean)))


func _difference(a: Image, b: Image) -> float:
	var total := 0.0
	var n := 0
	for y in range(0, a.get_height(), 4):
		for x in range(0, a.get_width(), 4):
			var p := a.get_pixel(x, y)
			var q := b.get_pixel(x, y)
			total += (absf(p.r - q.r) + absf(p.g - q.g) + absf(p.b - q.b)) / 3.0
			n += 1
	return total / n

class_name GFont
extends RefCounted

## GFONT.FNT. Glyph 0 is the space, so a character's frame is its code minus 32.
## The advance widths are the 135 words at the start of that face's metric block.
## The pictures are already colored, so a label that draws them stays white.

# The faces hold code page 850 from 0x80 on, up to the last of the 135 glyphs.
const HIGH_CODES := "ÇüéâäàåçêëèïîìÄÅÉæÆôöòûùÿÖÜø£Ø×ƒáíóúñÑª"

class Face:
	var font: Font
	var px: int


static var _faces: Dictionary = {}
static var _metrics: Dictionary = {}
static var _hd: Dictionary = {}


static func face_for(size: int) -> Face:
	# The 16×18 face is the one the screens were built around. The taller faces
	# are clipped by the bar and the dialog rows.
	if size >= 28:
		return face("title")
	return face("body")


## The face by the original's font number (FUN_00128bc0), the chunk of GFONT.FNT.
static func numbered(number: int) -> Face:
	var names := {0: "body", 1: "bright", 2: "medium", 4: "title"}
	return face(str(names.get(number, "f%d" % number)))


static func face(id: String) -> Face:
	_keep_pixels()
	if _faces.has(id):
		return _faces[id]
	_ensure_metrics()
	var built := _build_hd(id)
	if built == null:
		built = _build(_metrics[id])
	_faces[id] = built
	return built


static func _keep_pixels() -> void:
	var loop := Engine.get_main_loop()
	if loop is SceneTree:
		var view := (loop as SceneTree).root
		view.oversampling = false
		view.oversampling_override = 1.0
	TextServerManager.get_primary_interface().font_set_global_oversampling(1.0)


static func _ensure_metrics() -> void:
	if not _metrics.is_empty():
		return
	var text := FileAccess.get_file_as_string("res://assets/ui/font/metrics.json")
	var parsed: Variant = JSON.parse_string(text)
	for spec in parsed["faces"]:
		_metrics[str(spec["id"])] = spec


## The face drawn again at four times the size (tools/make_fonts.py), or null with none. A glyph is
## [advance, slot on the sheet, how far left of its advance it stands].
static func _build_hd(id: String) -> Face:
	if not Style.use_hd:
		return null
	if _hd.is_empty():
		var table: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://assets_hd/font/glyphs.json"))
		if table is Dictionary:
			_hd = table
	var spec: Dictionary = _hd.get(id, {})
	if spec.is_empty():
		return null
	var image := Image.new()
	if image.load_webp_from_buffer(FileAccess.get_file_as_bytes("res://assets_hd/font/%s.hdimg" % id)) != OK:
		return null
	image.generate_mipmaps()
	var px := int(spec["px"])
	var ascent := int(spec["ascent"])
	var size := Vector2i(px, 0)
	var cell := Vector2(spec["cell"][0], spec["cell"][1])
	var columns := int(spec["columns"])
	var font := FontFile.new()
	font.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	# Letters land between the logical pixels, or the spacing comes out uneven at this size.
	font.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_ONE_QUARTER
	font.hinting = TextServer.HINTING_NONE
	font.set_texture_image(0, size, 0, image)
	font.set_cache_ascent(0, px, float(ascent))
	font.set_cache_descent(0, px, 4.0)
	font.set_cache_underline_position(0, px, 2.0)
	font.set_cache_underline_thickness(0, px, 1.0)
	var logical := cell / Style.HD_SCALE
	var glyphs: Dictionary = spec["glyphs"]
	for key: String in glyphs:
		var glyph: Array = glyphs[key]
		var code := int(key)
		var slot := int(glyph[1])
		font.set_glyph_advance(0, px, code, Vector2(float(glyph[0]), 0))
		if slot < 0:
			continue
		font.set_glyph_offset(0, size, code, Vector2(-float(spec["pad"]) - float(glyph[2]), -ascent - float(spec["top"])))
		font.set_glyph_size(0, size, code, logical)
		font.set_glyph_uv_rect(0, size, code, Rect2(slot % columns * cell.x, slot / columns * cell.y, cell.x, cell.y))
		font.set_glyph_texture_idx(0, size, code, 0)
	var built := Face.new()
	built.font = font
	built.px = px
	return built


static func _build(spec: Dictionary) -> Face:
	var texture: Texture2D = load("res://assets/ui/font/%s" % str(spec["file"]))
	if texture == null:
		push_error("Could not read font face %s" % str(spec["file"]))
		return Face.new()
	var image := texture.get_image()
	var px := int(spec["height"])
	var cell_w := int(spec["width"])
	var size := Vector2i(px, 0)
	var font := FontFile.new()
	font.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	font.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	font.set_texture_image(0, size, 0, image)
	var ascent := px - 4
	font.set_cache_ascent(0, px, float(ascent))
	font.set_cache_descent(0, px, 4.0)
	font.set_cache_underline_position(0, px, 2.0)
	font.set_cache_underline_thickness(0, px, 1.0)
	var advances: Array = spec["advances"]
	var first := int(spec["first"])
	for i in advances.size():
		var code := first + i
		if code >= 0x80 and code - 0x80 < HIGH_CODES.length():
			code = HIGH_CODES.unicode_at(code - 0x80)
		var advance := int(advances[i])
		if advance <= 0:
			advance = cell_w
		font.set_glyph_advance(0, px, code, Vector2(advance, 0))
		# Each glyph is drawn centered in its cell, so center the cell on its advance.
		font.set_glyph_offset(0, size, code, Vector2(-floorf((cell_w - advance) / 2.0), -ascent))
		font.set_glyph_size(0, size, code, Vector2(cell_w, px))
		font.set_glyph_uv_rect(0, size, code, Rect2(i * cell_w, 0, cell_w, px))
		font.set_glyph_texture_idx(0, size, code, 0)
	var built := Face.new()
	built.font = font
	built.px = px
	return built

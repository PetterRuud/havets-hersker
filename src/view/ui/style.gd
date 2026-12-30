class_name Style
extends RefCounted

const HD_SCALE := 4
# What the upscaled pictures may hold in video memory before the unused ones go.
const ART_BUDGET := 768 * 1024 * 1024
## The tests run headless on the plain pictures.
static var use_hd := DisplayServer.get_name() != "headless"
static var _art: Dictionary = {}
static var _art_sizes: Dictionary = {}
static var _art_bytes := 0
## Key -> when it was last asked for, by _art_clock: the budget lets the longest unasked go first.
static var _art_used: Dictionary = {}
static var _art_clock := 0
## How long a picture stays once nothing shows it, by what prefetch() was told of it:
##   LEFT   a place's picture (a town, a harbor, a sea): the first to go;
##   BOARD  a picture of the shared folders (the boards and icons any screen may open): after every
##          LEFT one, so a walk through towns and battles does not cost the boards;
##   NEXT   queued for the screen about to open (a port's card, a battle's intro box): kept ahead of
##          the boards for NEXT_MS or until it is asked for, and a place's picture from then on.
const LEFT := 0
const BOARD := 1
const NEXT := 2
const NEXT_MS := 60000
## Key -> true for the BOARD pictures; key -> when it was queued for the NEXT ones.
static var _art_boards: Dictionary = {}
static var _art_next: Dictionary = {}

const INK := Color("3a2a14")
const PARCHMENT := Color("e4cc96")
const PARCHMENT_EDGE := Color("6b4e2e")
const WOOD := Color("6b4423")
const WOOD_DARK := Color("3a2412")
const CREAM := Color("f3e6c4")
const GOLD := Color("8a6230")


static var _engraved: ShaderMaterial

static func panel(control: Control) -> void:
	control.add_theme_stylebox_override("panel", parchment_box())
	# Its wooden buttons (wood_button) for the look now on.
	for button in control.find_children("*", "Button", true, false):
		if button.has_meta("wood"):
			_wood_boxes(button)


## The overhaul's parchment banner ("Grafikk: ny"; assets/ui/ny/banner.png, made by
## tools/comfyui/ui/vellum.py as the redrawn boards' scrolls are), as a nine-slice: the rolled ends and
## the torn top and bottom edges keep their shape, the middle stretches. It is drawn at BANNER_SCALE, as
## tall as the original's title scroll (GTITLE, 74), so the rolls are one size on every banner. Margins
## are in the file's pixels.
const BANNER := "res://assets/ui/ny/banner.png"
const BANNER_SCALE := 0.25
const BANNER_MARGINS := [136, 80, 108, 80]
## The banner's soft drop shadow: its silhouette moved down and right and blurred, in a picture
## BANNER_SHADOW_PAD of the banner file's pixels larger all round.
const BANNER_SHADOW := "res://assets/ui/ny/banner_shadow.png"
const BANNER_SHADOW_PAD := 28


## A banner covering size (in the 640 x 480 screen's units), not taking the mouse, with its shadow
## drawn behind it and following its size (the banner itself stays where it is put).
static func banner(size: Vector2) -> NinePatchRect:
	var patch := NinePatchRect.new()
	patch.texture = load(BANNER)
	patch.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	patch.patch_margin_left = BANNER_MARGINS[0]
	patch.patch_margin_top = BANNER_MARGINS[1]
	patch.patch_margin_right = BANNER_MARGINS[2]
	patch.patch_margin_bottom = BANNER_MARGINS[3]
	patch.axis_stretch_horizontal = NinePatchRect.AXIS_STRETCH_MODE_STRETCH
	patch.axis_stretch_vertical = NinePatchRect.AXIS_STRETCH_MODE_STRETCH
	patch.scale = Vector2.ONE * BANNER_SCALE
	patch.size = size / BANNER_SCALE
	patch.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var shadow := NinePatchRect.new()
	shadow.texture = load(BANNER_SHADOW)
	shadow.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	shadow.patch_margin_left = BANNER_MARGINS[0] + BANNER_SHADOW_PAD
	shadow.patch_margin_top = BANNER_MARGINS[1] + BANNER_SHADOW_PAD
	shadow.patch_margin_right = BANNER_MARGINS[2] + BANNER_SHADOW_PAD
	shadow.patch_margin_bottom = BANNER_MARGINS[3] + BANNER_SHADOW_PAD
	shadow.position = -Vector2.ONE * BANNER_SHADOW_PAD
	shadow.show_behind_parent = true
	shadow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	patch.add_child(shadow)
	var follow := func() -> void: shadow.size = patch.size + Vector2.ONE * BANNER_SHADOW_PAD * 2
	follow.call()
	patch.resized.connect(follow)
	return patch


## The overhaul's wooden plank ("Grafikk: ny"; assets/ui/ny/plank.png: three boards with their shadow by
## tools/comfyui/ui/vellum.py, which makes the dialogs' planks too), as a nine-slice: the split ends keep
## their size, the grain stretches, so a plank can be any length and height. Each board is a band
## PLANK_BAND high, its wood PLANK_PAD units in from the band's sides (the room its shadow takes).
## The picture is at four pixels a unit; margins are in its pixels.
const PLANK := "res://assets/ui/ny/plank.png"
const PLANK_SEAM := "res://assets/ui/ny/plank_seam.png"
const PLANK_BOARDS := 3
const PLANK_PAD := 6.0
const PLANK_PIXELS := 4.0
const PLANK_MARGINS := [48, 36, 48, 36]


## A plank whose wood covers size (in the 640 x 480 screen's units), with a seam (two boards butted,
## as the original splits a plank between its buttons) at each x of seams from its left, not taking
## the mouse. board picks one of the PLANK_BOARDS.
static func plank(size: Vector2, seams: Array = [], board := 0) -> Control:
	var holder := Control.new()
	holder.size = size
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var texture: Texture2D = load(PLANK)
	var band := float(texture.get_height()) / PLANK_BOARDS
	var patch := NinePatchRect.new()
	patch.texture = texture
	patch.region_rect = Rect2(0, posmod(board, PLANK_BOARDS) * band, texture.get_width(), band)
	patch.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	patch.patch_margin_left = PLANK_MARGINS[0]
	patch.patch_margin_top = PLANK_MARGINS[1]
	patch.patch_margin_right = PLANK_MARGINS[2]
	patch.patch_margin_bottom = PLANK_MARGINS[3]
	patch.scale = Vector2.ONE / PLANK_PIXELS
	patch.position = -Vector2.ONE * PLANK_PAD
	patch.size = (size + Vector2.ONE * PLANK_PAD * 2) * PLANK_PIXELS
	patch.mouse_filter = Control.MOUSE_FILTER_IGNORE
	holder.add_child(patch)
	for x: float in seams:
		var seam := TextureRect.new()
		seam.texture = load(PLANK_SEAM)
		seam.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		seam.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		seam.stretch_mode = TextureRect.STRETCH_SCALE
		var across := seam.texture.get_width() / PLANK_PIXELS
		seam.position = Vector2(x - across * 0.5, 0)
		seam.size = Vector2(across, size.y)
		seam.mouse_filter = Control.MOUSE_FILTER_IGNORE
		holder.add_child(seam)
	return holder


## The remake's own panels (the report) on GPANEL's wide scroll; in "Grafikk: ny" on the same scroll
## drawn again (the warning box's, assets/dialogs/ny/x4/warning.png, of the same size).
static func parchment_box() -> StyleBoxTexture:
	var box := StyleBoxTexture.new()
	box.texture = art("res://assets/dialogs/warning.png" if GraphicsOptions.scenes else "res://assets/ui/banner.png")
	box.texture_margin_left = 32
	box.texture_margin_right = 32
	box.texture_margin_top = 12
	box.texture_margin_bottom = 16
	# Clear of the redrawn scroll's rolls, with room beside them.
	box.content_margin_left = 30 if GraphicsOptions.scenes else 16
	box.content_margin_right = box.content_margin_left
	box.content_margin_top = 8
	box.content_margin_bottom = 10
	box.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_STRETCH
	box.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_STRETCH
	return box


# BSHIPSA0–A4. Each sheet is one nation color: red, blue, yellow, green, pirates.
# 24 angles per hull, hulls in handbook order, so a frame is hull * 24 + angle.
# Angle 20 is the broadside, the widest view in the turn.
const SHIP_ANGLES := 24
const SHIP_SIDE := 20
const SHIP_FRAME_SIZE := Vector2i(79, 79)


static func ship_sheet(color: String) -> String:
	match color:
		"blue":
			return "res://assets/ships/blue.png"
		"yellow":
			return "res://assets/ships/yellow.png"
		"green":
			return "res://assets/ships/green.png"
		"pirates":
			return "res://assets/ships/pirates.png"
		_:
			return "res://assets/ships/red.png"


static func ship_frame(ship_type: String, angle: int = SHIP_SIDE) -> int:
	var hull := 0
	match ship_type:
		"corvette":
			hull = 1
		"frigate":
			hull = 2
		"fluyt":
			hull = 3
		"galleon":
			hull = 4
	var turn := angle % SHIP_ANGLES
	if turn < 0:
		turn += SHIP_ANGLES
	return hull * SHIP_ANGLES + turn


# HSHIPS.ALB. Harbor and yard ships are these ten pictures, not a frame of the turning sheets.
# Frames 0–4 are brig, corvette, frigate, fluyt, galleon. Frames 5–9 are the same hulls outlined.
## FUN_000b89b0, the ship widget, frame by hull byte. Bought and read off the real game too.
## GSHIPS chunks 2 and 3: the chosen fleet in the harbor. The album runs from the largest hull.
const FLEET_SHIP_FRAMES := [2, 1, 3, 4, 0]
## TSHIPS: the transfer's left side (table 2), and its right side and the kontor (table 6).
const TSHIPS_LEFT := [2, 1, 3, 0, 4]
const TSHIPS_RIGHT := [7, 6, 8, 5, 9]
## At 99 damage (+0x21) the widget shows wreckage: TSHIPS 11 on the left, 10 on the right, and
## GSHIPS chunk 0 frame 11 in the harbor.
const TSHIPS_WRECK_LEFT := 11
const TSHIPS_WRECK_RIGHT := 10
const WRECK_DAMAGE := 99
const GSHIPS_WRECK := 11
const GSHIPS_FRAME := Vector2i(70, 48)
const GSHIPS_FRAMES := 23


static func fleet_ship(ship_type: String, lit: bool, damage := 0) -> AtlasTexture:
	if damage >= WRECK_DAMAGE:
		return sheet_region("res://assets/battle/result_ships.png", GSHIPS_WRECK + (GSHIPS_FRAMES if lit else 0), GSHIPS_FRAME, GSHIPS_FRAMES)
	var hull := clampi(Balance.YARD_HULLS.find(ship_type), 0, 4)
	return sheet_region("res://assets/harbor/fleet_ships_lit.png" if lit else "res://assets/harbor/fleet_ships.png", FLEET_SHIP_FRAMES[hull], Vector2i(44, 77), 5)


static func tships_frame(ship: Dictionary, right: bool) -> int:
	if int(ship.get("damage", 0)) >= WRECK_DAMAGE:
		return TSHIPS_WRECK_RIGHT if right else TSHIPS_WRECK_LEFT
	var hull := clampi(Balance.YARD_HULLS.find(str(ship.get("type", ""))), 0, 4)
	return int((TSHIPS_RIGHT if right else TSHIPS_LEFT)[hull])


static func harbor_ship(ship_type: String, marked: bool = false) -> Texture2D:
	var hull := int(ship_frame(ship_type, 0) / SHIP_ANGLES)
	if marked:
		hull += 5
	return art("res://assets/ships/harbor/%02d.png" % hull)


# GSHIPS portraits, the five hulls as the ledger draws them. The turning sheets stay on the sea.
const PORTRAIT_SIZE := Vector2i(44, 77)


static func ship_portrait(ship_type: String) -> AtlasTexture:
	return sheet_region("res://assets/ships/portraits.png", FLEET_SHIP_FRAMES[ship_frame(ship_type, 0) / SHIP_ANGLES], PORTRAIT_SIZE, 5)


# GCOMMS chunks 0 and 1, the dull and bright command symbols, 22 frames of 24 x 24,
# twelve to a row. 0 crew, 1 provisions, 2 shot, 3 auto-equip, 4 fleet transfer.
const GCOMMS_FRAME := Vector2i(24, 24)


## GICONS chunk 0: sailors, food, four cannons, four shot piles, a barrel, cannons.
static func armory_icon(frame: int) -> AtlasTexture:
	return sheet_region("res://assets/ui/gicons.png", frame, GCOMMS_FRAME, 12)


static func gcomms_icon(frame: int, lit: bool = false) -> AtlasTexture:
	var path := "res://assets/ui/gcomms_lit.png" if lit else "res://assets/ui/gcomms.png"
	return sheet_region(path, frame, GCOMMS_FRAME, 12)


# PCOMMS chunks 0 and 1, the game bar's symbols (FUN_00097cf0), 24 x 24, twelve to
# a row. 0 main menu, 1 treaties, 5 options, 19 the mission letter.
static func pcomms_icon(frame: int, lit: bool = false) -> AtlasTexture:
	var path := "res://assets/ui/pcomms_lit.png" if lit else "res://assets/ui/pcomms.png"
	return sheet_region(path, frame, GCOMMS_FRAME, 12)


# OCONTRL chunks 1 and 2, the help's symbols, plain and under the mouse.
static func control_icon(frame: int, lit := false) -> AtlasTexture:
	return sheet_region("res://assets/ui/controls_lit.png" if lit else "res://assets/ui/controls.png", frame, Vector2i(34, 39), 11)


# GANIM, ten frames of the ship's wheel. Frame 0 is the still wheel; the rest turn.
const WHEEL_FRAME := Vector2i(54, 54)


static func wheel_icon(frame: int) -> AtlasTexture:
	return sheet_region("res://assets/ui/wheel.png", posmod(frame, 10), WHEEL_FRAME, 10)


# GSGOODS, 17 frames of 24 x 24: the mission objects by their code, plain and under the mouse.
static func object_icon(frame: int, lit := false) -> AtlasTexture:
	var atlas := AtlasTexture.new()
	atlas.atlas = art("res://assets/ui/objects.png")
	atlas.region = Rect2(clampi(frame, 0, 16) * GOOD_FRAME.x, GOOD_FRAME.y if lit else 0, GOOD_FRAME.x, GOOD_FRAME.y)
	return atlas


# GANIM chunks 4 and 5: the 71 pictures of the ring on the wheel, plain and under the mouse.
const RING_FRAMES := 71


static func wheel_ring(frame: int, lit: bool) -> AtlasTexture:
	var atlas := AtlasTexture.new()
	atlas.atlas = art("res://assets/ui/wheel_ring.png")
	atlas.region = Rect2(clampi(frame, 0, RING_FRAMES - 1) * WHEEL_FRAME.x, WHEEL_FRAME.y if lit else 0, WHEEL_FRAME.x, WHEEL_FRAME.y)
	return atlas


# GGOODS. Frame 0 is empty. Frames 1–15 are the wares in MAIN.TXT order.
const GOOD_FRAME := Vector2i(24, 24)


## FUN_000e3cc0 draws a widget in its lit frame and sets its blink byte +0x1f, so every
## lit widget swaps frames in FUN_000e15f0 once more than 0x13 ticks of 1/100 s have
## passed, until FUN_000e4080 puts it back to plain. `show(lit)` draws one frame.
const BLINK_SECONDS := 0.2
static func blink(node: Node, show: Callable) -> void:
	var lit := [true]
	show.call(true)
	var timer := Timer.new()
	timer.wait_time = BLINK_SECONDS
	timer.autostart = true
	timer.timeout.connect(func() -> void:
		lit[0] = not lit[0]
		show.call(lit[0]))
	node.add_child(timer)


## A switched-off widget (FUN_000e4ae0) shows as a shape in the wood.
static func engrave(node: CanvasItem) -> void:
	if _engraved == null:
		_engraved = ShaderMaterial.new()
		_engraved.shader = load("res://src/view/ui/engraved.gdshader")
	node.material = _engraved


## "Grafikk: ny" draws the fifteen wares, and the Baltic chart's own set (goods_x), as low-poly models
## (tools/comfyui/goods/, README "The goods icons through the Tripo Studio MCP") through art()'s
## redrawn sheets (NY_SHEETS).
static func good_icon(frame: int) -> AtlasTexture:
	return sheet_region("res://assets/ui/goods%s.png" % Balance.goods_set, clampi(frame, 0, 30), GOOD_FRAME, 10)


# GCURSORS chunk 0, one row of 32 x 32. The hotspots are the (x, y) pairs at
# 0x193a34 for frames 0..8; the colored arrows 9..12 keep the arrow's. HDM.EXE never
# makes sword, anchor, shield or mark the mouse, and draws the colored arrows only
# as battle markers (FUN_0002c420, frame 9 + nation).
const CURSOR_ARROW := 0
const CURSOR_WAIT := 1
const CURSOR_SWORD := 2
const CURSOR_ANCHOR := 3
const CURSOR_SHIELD := 4
const CURSOR_MARK := 5
const CURSOR_DOOR := 6
const CURSOR_UP := 7
const CURSOR_DOWN := 8
const CURSOR_RED := 9
const CURSOR_BLUE := 10
const CURSOR_GREEN := 11
const CURSOR_YELLOW := 12
const CURSOR_HOTSPOTS: Array[Vector2] = [
	Vector2(1, 1), Vector2(16, 16), Vector2(5, 5), Vector2(5, 5), Vector2(5, 5), Vector2(5, 5),
	Vector2(16, 18), Vector2(15, 2), Vector2(16, 30), Vector2(1, 1), Vector2(1, 1), Vector2(1, 1), Vector2(1, 1),
]
# GCURSORS chunk 1, two 63 x 54 lot outlines. The town shows frame (armed button - 1)
# while a build button is armed (0x807a3). Its hotspot comes from the album at
# runtime and is not read; the remake centers it.
const CURSOR_LOT := 100
const LOT_DEPTH_BASE := 10
const CURSOR_LOT_SIZE := Vector2i(63, 54)
const CURSOR_LOT_HOTSPOT := Vector2(31, 27)


## 0x80734: the outline's size in percent by the mouse's y: 1 down to y 100, full from y 350,
## and between them from the scene's first figure after "start" (+0xe0a, 10 in every town).
static func lot_depth(y: int, base: int = LOT_DEPTH_BASE) -> int:
	if y >= 350:
		return 100
	if y <= 100:
		return 1
	var share := (y - 100) * 100 / 250
	return maxi(1, share * (101 - base) / 100 + base)


static var _cursor_sheets := {}


static func cursor_region(frame: int) -> AtlasTexture:
	if frame >= CURSOR_LOT:
		return sheet_region("res://assets/ui/cursor_lots.png", clampi(frame - CURSOR_LOT, 0, 1), CURSOR_LOT_SIZE, 2)
	return sheet_region("res://assets/ui/cursors.png", clampi(frame, 0, 12), Vector2i(32, 32), 13)


## A cursor's size on the 640 x 480 screen, whatever its picture holds.
static func cursor_size(frame: int) -> Vector2i:
	return CURSOR_LOT_SIZE if frame >= CURSOR_LOT else Vector2i(32, 32)


## A cursor's pixels, for the window's cursor. Upscaled sheets are read from their file, as a
## texture on the GPU gives nothing back. "Grafikk: ny" draws its own pointers and lot outlines
## (assets/ui/ny/x4/, tools/comfyui/icons/small/), four times the pixels in the original's frames,
## kept apart from the classic ones so a switch of the look mid-game finds both.
static func cursor_image(frame: int) -> Image:
	var lot := frame >= CURSOR_LOT
	var path := "res://assets/ui/cursor_lots.png" if lot else "res://assets/ui/cursors.png"
	var ny := path.get_base_dir().path_join(NY_SHEETS + path.get_file())
	var key := ny if GraphicsOptions.scenes and ResourceLoader.exists(ny) else path
	if not _cursor_sheets.has(key):
		var sheet := Image.new()
		var file := hd_file(path)
		if key == ny:
			sheet = (load(ny) as Texture2D).get_image()
			if sheet.is_compressed():
				sheet.decompress()
		elif not use_hd or not FileAccess.file_exists(file) or sheet.load_webp_from_buffer(FileAccess.get_file_as_bytes(file)) != OK:
			sheet = (load(path) as Texture2D).get_image()
		_cursor_sheets[key] = sheet
	var picture: Image = _cursor_sheets[key]
	var cell := cursor_size(frame)
	var plain := CURSOR_LOT_SIZE.x * 2 if lot else 32 * 13
	var times := picture.get_width() / plain
	var index := clampi(frame - CURSOR_LOT, 0, 1) if lot else clampi(frame, 0, 12)
	return picture.get_region(Rect2i(index * cell.x * times, 0, cell.x * times, cell.y * times))


## MOUSE.TXT's hint for a hold arrow: each item has its own for up and down.
static func stock_hint(field: String, up: bool) -> String:
	var key: String = {"crew": "Mannschaft", "guns": "Kanonenanzahl", "shot": "Kanonenkugeln", "provisions": "Proviant"}.get(field, "")
	if field == "gun_type":
		return GameText.text("MOUSE", "Kanonengroesse1")
	return "" if key == "" else GameText.text("MOUSE", key + ("Inc" if up else "Dec"))


## The original's door widget is the whole screen, but a wide window leaves margins beside
## the 4:3 picture. The door widgets go out over those, so the window's edge is still the door.
static func spread_exits(fit: Control, stage: Vector2) -> void:
	for child in fit.get_children():
		if child is Control and int(child.get_meta("cursor", -1)) == CURSOR_DOOR:
			child.position = -fit.position / fit.scale
			child.size = stage / fit.scale


static func cursor_hotspot(frame: int) -> Vector2:
	if frame >= CURSOR_LOT:
		return CURSOR_LOT_HOTSPOT
	return CURSOR_HOTSPOTS[clampi(frame, 0, CURSOR_HOTSPOTS.size() - 1)]


# PROSE. Frame 1 is north, then clockwise. Our compass has east at 0.
const WIND_ROSE: Array[int] = [3, 4, 5, 6, 7, 8, 1, 2]


static func wind_rose_frame(wind_dir: int) -> int:
	return WIND_ROSE[posmod(wind_dir, 8)]


# PFORTS is seven forts, and each one is stored as six pictures from whole to ruined.
const FORT_FRAMES: Array[int] = [0, 6, 12, 18, 24, 30, 36]


static func fort_frame(level: int) -> int:
	return FORT_FRAMES[clampi(level, 1, FORT_FRAMES.size()) - 1]


## A picture by its assets/ path, as the look now on draws it (see "Which picture is drawn" below).
## A redrawn or upscaled picture holds more pixels but reports the original's size, so the
## 640 x 480 layout stands, and draws smooth whatever filter its node asks for. The texture keeps
## its path (ART_PATH), for redress().
static func art(path: String) -> Texture2D:
	var key := _key(path)
	if not _art_next.is_empty():
		_art_next.erase(key)
	var texture := _picture(key, path)
	while texture == null and key != path:
		# Its file does not read: the next picture down, from now on.
		key = _key_below(path, key)
		_keys[_look()][path] = key
		texture = _picture(key, path)
	if texture != null and not texture.has_meta(ART_PATH):
		texture.set_meta(ART_PATH, path)
	return texture


const ART_PATH := &"art_path"


## Every picture of art() under node (a board's own picture, its icons, regions of sheets) fetched
## again, so a board built before "Grafikk" was switched draws in the look now on. A board calls it
## as it opens; with the look unchanged each picture is the one it holds.
static func redress(node: Node) -> void:
	if node is TextureRect:
		node.texture = _again(node.texture)
	elif node is TextureButton:
		node.texture_normal = _again(node.texture_normal)
		node.texture_hover = _again(node.texture_hover)
		node.texture_pressed = _again(node.texture_pressed)
		node.texture_disabled = _again(node.texture_disabled)
	elif node is NinePatchRect:
		node.texture = _again(node.texture)
	elif node is BoardPicture:
		node.dress()
	for child in node.get_children():
		redress(child)


static func _again(texture: Texture2D) -> Texture2D:
	if texture is AtlasTexture:
		var atlas := (texture as AtlasTexture).atlas
		if atlas != null and atlas.has_meta(ART_PATH):
			var fresh := art(str(atlas.get_meta(ART_PATH)))
			if fresh != atlas:
				(texture as AtlasTexture).atlas = fresh
		return texture
	if texture != null and texture.has_meta(ART_PATH):
		return art(str(texture.get_meta(ART_PATH)))
	return texture


# --- Which picture is drawn ---------------------------------------------------------------------
# A picture asked for by its assets/ path is one of three, the first there is:
#   - the redrawn sheet of "Grafikk: ny" (ny_file), held under NY_KEY and its file;
#   - the upscaled picture (hd_file), held under that file;
#   - the plain picture, held under its own path.
# The first two are decoded from their files without the GPU, so prefetch() can do it on worker
# threads; they report the original's size and count towards ART_BUDGET with their mipmaps. A plain
# picture is loaded as the engine loads it, and counts from PLAIN_COUNTED up.

const ASSETS_DIR := "res://assets/"
const HD_DIR := "res://assets_hd/"
## "Grafikk: ny"'s redrawn sheets: a picture of assets/<folder>/ with one of the same name in that
## folder's NY_SHEETS (assets/ui/ny/x4/ for the icons, assets/dialogs/ny/x4/ and the others for the
## boards drawn again by tools/comfyui/ui/dialogs_ny.py), the same layout and NY_SHEET_SCALE times the
## pixels (or a .jpg at half that, for a full-screen board that is a picture throughout, or a .webp), drawn in
## the original's place at its size and smooth (the way assets_hd's pictures are), so every board,
## button and region stays as it is.
const NY_SHEETS := "ny/x4/"
const NY_SHEET_SCALE := 4
const NY_KEY := "ny:"
## Pictures "Grafikk: ny" draws with another's redrawn sheet. The battle's ship albums are the
## original's five colours twice (BSHIPSA0..4, then B0..4, which differ from A in a few pixels), and
## the redrawn sheets are one a colour (tools/comfyui/battle/ships/sheets.py). An album of the second
## five is its colour's sheet, the same texture, which keeps the ART_PATH of whichever was asked for
## first (nothing hands a ship sheet to redress()).
const NY_SAME := {
	"res://assets/battle/ships_5.png": "res://assets/battle/ships_0.png",
	"res://assets/battle/ships_6.png": "res://assets/battle/ships_1.png",
	"res://assets/battle/ships_7.png": "res://assets/battle/ships_2.png",
	"res://assets/battle/ships_8.png": "res://assets/battle/ships_3.png",
	"res://assets/battle/ships_9.png": "res://assets/battle/ships_4.png",
}
## A plain picture counts towards ART_BUDGET, and is loaded ahead, from this many bytes of pixels
## (512 x 512): a town's rendered view and its wings, not the thousands of small sprites, which
## cost more to load again than they hold.
const PLAIN_COUNTED := 1024 * 1024
## What a decoded picture was before _fitted() halved it, as its image's and its texture's metadata.
const FULL_SIZE := &"full_size"
## Path -> the key of the picture drawn for it, one table a look (_look).
static var _keys: Array[Dictionary] = [{}, {}, {}, {}]


static func _look() -> int:
	return (2 if GraphicsOptions.scenes else 0) + (1 if use_hd else 0)


static func _key(path: String) -> String:
	var keys := _keys[_look()]
	if not keys.has(path):
		keys[path] = _key_below(path, "")
	return keys[path]


## The best picture there is for path below the one of key `above` ("" for the best of all).
static func _key_below(path: String, above: String) -> String:
	if above == "" and GraphicsOptions.scenes and path.begins_with(ASSETS_DIR):
		var sheet := ny_file(path)
		if sheet != "":
			return NY_KEY + sheet
	if use_hd:
		var big := hd_file(path)
		if big != above and FileAccess.file_exists(big):
			return big
	return path


## Whether art(path) is the redrawn sheet of "Grafikk: ny" now, not the original's picture.
static func redrawn(path: String) -> bool:
	return _key(path).begins_with(NY_KEY)


## The upscaled picture's file: a checkout's own, else the one made on the player's machine, which may
## not be there (yet).
static func hd_file(path: String) -> String:
	var kept := path.replace(ASSETS_DIR, HD_DIR).get_basename() + OriginalSharp.PICTURE
	return kept if FileAccess.file_exists(kept) else OriginalSharp.file(path)


## The redrawn sheet of "Grafikk: ny" for a picture, or "".
static func ny_file(path: String) -> String:
	var own: String = NY_SAME.get(path, path)
	var file := own.get_base_dir().path_join(NY_SHEETS + own.get_file())
	if ResourceLoader.exists(file):
		return file
	# A full-screen board that is a picture throughout is kept as a JPEG at half that scale.
	var photo := file.get_basename() + ".jpg"
	if ResourceLoader.exists(photo):
		return photo
	# The help's pictures of the game's own boards (tools/help_shots.gd).
	var shot := file.get_basename() + ".webp"
	return shot if ResourceLoader.exists(shot) else ""


## The texture held under key, made if it is not: null when its file does not read.
static func _picture(key: String, path: String) -> Texture2D:
	_art_clock += 1
	_art_used[key] = _art_clock
	if _art.has(key):
		return _art[key]
	var texture := _make(key, path)
	_art[key] = texture
	if _art_bytes > ART_BUDGET:
		_drop_art(key)
	return texture


## A picture queued by prefetch() is collected here, and waited for if it is still under way.
static func _make(key: String, path: String) -> Texture2D:
	if key == path:
		var plain: Texture2D
		if _pending.has(key):
			_pending.erase(key)
			plain = ResourceLoader.load_threaded_get(path) as Texture2D
		else:
			plain = load(path) as Texture2D
		if plain != null and plain.get_width() * plain.get_height() * 4 >= PLAIN_COUNTED:
			_count(key, plain.get_width() * plain.get_height() * 4)
		return plain
	texture_limit()
	var redrawn := key.begins_with(NY_KEY)
	var image: Image = _take_decoded(key) if _pending.has(key) else _decode(key)
	if image == null and redrawn:
		image = _read_back(key.trim_prefix(NY_KEY))
	if image == null:
		return null
	var full: Vector2i = image.get_meta(FULL_SIZE, image.get_size())
	var size := full / HD_SCALE
	if redrawn:
		# Drawn at the original's size, whatever the redrawn picture's scale.
		var plain_size := imported_size(path)
		if plain_size == Vector2i.ZERO and ResourceLoader.exists(path):
			plain_size = Vector2i((load(path) as Texture2D).get_size())
		size = plain_size if plain_size != Vector2i.ZERO else full / NY_SHEET_SCALE
	var big := ImageTexture.create_from_image(image)
	big.set_size_override(size)
	var canvas := CanvasTexture.new()
	canvas.diffuse_texture = big
	canvas.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	canvas.set_meta(FULL_SIZE, full)
	# By the picture's own bytes, as the budget was set for the upscaled pictures (a GPU holds one
	# without alpha in four bytes a pixel all the same, so those take a third more than is counted).
	_count(key, image.get_data_size())
	return canvas


static func _count(key: String, bytes: int) -> void:
	_art_bytes += bytes
	_art_sizes[key] = bytes


## The counted pictures nothing shows now: the places left behind first, then the boards, then what
## was queued for the screen about to open (LEFT, BOARD, NEXT), and of each the longest unasked
## first. A long game walks through dozens of backgrounds of 16 to 64 MB each, and any of them loads
## again in a moment.
static func _drop_art(keep: String) -> void:
	var now := Time.get_ticks_msec()
	var order: Array = []
	for key: String in _art_sizes:
		var rank := LEFT
		if _art_boards.has(key):
			rank = BOARD
		elif _art_next.has(key):
			if now - int(_art_next[key]) <= NEXT_MS:
				rank = NEXT
			else:
				_art_next.erase(key)
		order.append([rank, int(_art_used.get(key, 0)), key])
	order.sort()
	for entry: Array in order:
		var key: String = entry[2]
		var held: RefCounted = _art[key]
		if key != keep and held.get_reference_count() <= 2:
			_art_bytes -= int(_art_sizes[key])
			_art_sizes.erase(key)
			_art.erase(key)
			if _art_bytes <= ART_BUDGET:
				return


# --- Decoding without the GPU -------------------------------------------------------------------

## How far, in the original's pixels, a redrawn picture reaches out beside the original's: what it is
## wider than the original's size at its own height (BoardPicture).
static func room(texture: Texture2D) -> float:
	if texture == null or not texture.has_meta(FULL_SIZE):
		return 0.0
	var full: Vector2i = texture.get_meta(FULL_SIZE)
	return roundf(full.x * texture.get_height() / float(full.y)) - texture.get_width()


## The largest side of a texture the GPU takes. A picture past it is halved until it fits
## (_fitted), which the size it reports hides from the layout: the wheel ring's 71 frames are
## 15336 across at four times, and the battle's eleven event pictures 10560. Without a
## RenderingDevice the limit cannot be asked for: headless uploads nothing, and for OpenGL it is
## taken as 8192, what its older hardware holds.
static var _texture_limit := 0


static func texture_limit() -> int:
	if _texture_limit == 0:
		var device := RenderingServer.get_rendering_device()
		if device != null:
			_texture_limit = int(device.limit_get(RenderingDevice.LIMIT_MAX_TEXTURE_SIZE_2D))
		else:
			_texture_limit = Image.MAX_WIDTH if DisplayServer.get_name() == "headless" else 8192
	return _texture_limit


## A redrawn or upscaled picture's pixels from its file: safe on a worker thread, once
## texture_limit() has been asked on the main one.
static func _decode(key: String) -> Image:
	if key.begins_with(NY_KEY):
		return _fitted(imported_image(key.trim_prefix(NY_KEY)))
	var image := Image.new()
	return _fitted(image if image.load_webp_from_buffer(FileAccess.get_file_as_bytes(key)) == OK else null)


## With its mipmaps, and halved until the GPU takes it; FULL_SIZE keeps the size it had.
static func _fitted(image: Image) -> Image:
	if image == null:
		return null
	if image.is_compressed():
		image.decompress()
	image.set_meta(FULL_SIZE, image.get_size())
	image.generate_mipmaps()
	while _texture_limit > 0 and maxi(image.get_width(), image.get_height()) > _texture_limit:
		image.shrink_x2()
	return image


## As the engine loads it, through the GPU and on the main thread only: for an imported picture
## whose file imported_image() does not read.
static func _read_back(file: String) -> Image:
	var texture := load(file) as Texture2D
	return _fitted(texture.get_image() if texture != null else null)


# The importer keeps a picture as "GST2", version 1, the texture's width and height, flags and a
# mipmap limit, three spare words; then the kind of data (2 is WebP, lossless or lossy), its width
# and height in 16 bits each, the count of mipmaps that follow and the pixel format; then each
# picture's length and bytes. load() gives it only as a texture on the GPU, and reading that back
# costs as much again on the main thread, so the picture is decoded from the file itself.
# tests/art_sources.gd checks that this still reads what load() gives; a file of another layout
# reads as nothing here and goes through _read_back().
const IMPORTED_MAGIC := 0x32545347
const IMPORTED_WEBP := 2


## The file the importer made of a picture, by the .import beside it (an exported game has both).
static func _imported_path(path: String) -> String:
	var remap := ConfigFile.new()
	return str(remap.get_value("remap", "path", "")) if remap.load(path + ".import") == OK else ""


## An imported picture's pixels without the GPU, or null.
static func imported_image(path: String) -> Image:
	var file := _imported_path(path)
	if file == "" or not FileAccess.file_exists(file):
		return null
	var bytes := FileAccess.get_file_as_bytes(file)
	if bytes.size() < 56 or bytes.decode_u32(0) != IMPORTED_MAGIC or bytes.decode_u32(4) != 1 or bytes.decode_u32(36) != IMPORTED_WEBP:
		return null
	var length := bytes.decode_u32(52)
	var image := Image.new()
	if 56 + length > bytes.size() or image.load_webp_from_buffer(bytes.slice(56, 56 + length)) != OK:
		return null
	return image if image.get_width() == bytes.decode_u32(8) and image.get_height() == bytes.decode_u32(12) else null


## An imported picture's size without loading it, or zero.
static func imported_size(path: String) -> Vector2i:
	var file := _imported_path(path)
	var reader := FileAccess.open(file, FileAccess.READ) if file != "" and FileAccess.file_exists(file) else null
	if reader == null or reader.get_length() < 16 or reader.get_32() != IMPORTED_MAGIC or reader.get_32() != 1:
		return Vector2i.ZERO
	var width := reader.get_32()
	return Vector2i(width, reader.get_32())


# --- Decoding ahead (notes/remake.md) ----------------------------------------------------------
# A large picture costs 5 to 130 ms to decode, which stalled each screen's first opening. The
# pictures a screen will want are decoded on worker threads beforehand; art() waits for one that
# is still under way, and settle() turns finished ones into textures a few a frame. Each is queued
# under its key, so what is decoded is the picture the look draws, and settle() collects it
# whichever look is on by then.

## Key -> [WorkerThreadPool task, or LOADING for a plain picture the engine loads; the path asked
## for], until art() or settle() collects it.
static var _pending: Dictionary = {}
static var _decoded: Dictionary = {}
static var _decode_lock := Mutex.new()
## Textures made from finished decodes in one settle(), so a frame takes only a few uploads.
const SETTLE_PER_FRAME := 2
const LOADING := -1


static func _decode_task(key: String) -> void:
	var image := _decode(key)
	_decode_lock.lock()
	_decoded[key] = image
	_decode_lock.unlock()


static func _take_decoded(key: String) -> Image:
	WorkerThreadPool.wait_for_task_completion(int((_pending[key] as Array)[0]))
	_pending.erase(key)
	_decode_lock.lock()
	var image: Image = _decoded.get(key)
	_decoded.erase(key)
	_decode_lock.unlock()
	return image


## Starts on these assets/ pictures off the main thread, skipping any already held or under way.
## `keep` says how long the budget holds them unused (LEFT, BOARD, NEXT), held already or not.
static func prefetch(paths: Array, keep := LEFT) -> void:
	if not use_hd:
		return
	texture_limit()
	for path: String in paths:
		var key := _key(path)
		if keep == BOARD:
			_art_boards[key] = true
		elif keep == NEXT and not _art_boards.has(key):
			_art_next[key] = Time.get_ticks_msec()
		if _art.has(key) or _pending.has(key):
			continue
		if key != path:
			_pending[key] = [WorkerThreadPool.add_task(_decode_task.bind(key), false, "Decode picture"), path]
			continue
		# A plain picture worth it: the engine loads it on a thread of its own.
		var size := imported_size(path)
		if size.x * size.y * 4 >= PLAIN_COUNTED and not ResourceLoader.has_cached(path) and ResourceLoader.load_threaded_request(path) == OK:
			_pending[key] = [LOADING, path]


## Every picture of these folders that has an upscaled file or, in "Grafikk: ny", a
## redrawn sheet, by its assets/ path: the shared folders' boards and icons, kept as BOARD. Asked
## again later (Game._show_chart) it brings back the ones the budget let go; a folder is listed once
## a look, so that costs a lookup a picture.
static func prefetch_folders(folders: Array) -> void:
	var listed := _folder_paths[int(GraphicsOptions.scenes)]
	for folder: String in folders:
		if not listed.has(folder):
			var paths := {}
			var names := hd_names(folder)
			if GraphicsOptions.scenes:
				names.append_array(_names(ASSETS_DIR + folder + "/" + NY_SHEETS, ["png", "jpg"]))
			for name: String in names:
				paths["res://assets/%s/%s.png" % [folder, name]] = true
			listed[folder] = paths.keys()
		prefetch(listed[folder], BOARD)


## The names of a folder's pictures of assets/ that have an upscaled one.
static func hd_names(folder: String) -> Array:
	var names := _names(HD_DIR + folder, ["hdimg"])
	for name: String in _names(OriginalSharp.folder() + folder, ["hdimg"]):
		if name not in names:
			names.append(name)
	return names.filter(func(name: String) -> bool: return ResourceLoader.exists("%s%s/%s.png" % [ASSETS_DIR, folder, name]))


## Folder -> its pictures' paths, one table a look.
static var _folder_paths: Array[Dictionary] = [{}, {}]


## The pictures of a folder, without their endings. An exported game lists an imported picture by
## its .import alone.
static func _names(folder: String, endings: Array) -> Array:
	var names: Array = []
	var dir := DirAccess.open(folder) if DirAccess.dir_exists_absolute(folder) else null
	if dir == null:
		return names
	for file in dir.get_files():
		var picture := file.trim_suffix(".import")
		var name := picture.get_basename()
		if picture.get_extension() in endings and name not in names:
			names.append(name)
	return names


## Collects up to `limit` finished pictures into textures; all of them, waiting, with limit -1.
static func settle(limit := SETTLE_PER_FRAME) -> void:
	var made := 0
	for key: String in _pending.keys():
		if limit >= 0 and made >= limit:
			return
		var entry: Array = _pending[key]
		var path := str(entry[1])
		if limit >= 0:
			var task := int(entry[0])
			if task == LOADING and ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				continue
			if task != LOADING and not WorkerThreadPool.is_task_completed(task):
				continue
		_picture(key, path)
		made += 1


static func decoding() -> int:
	return _pending.size()


static func sheet_region(path: String, frame: int, frame_size: Vector2i, columns: int) -> AtlasTexture:
	var atlas := AtlasTexture.new()
	atlas.atlas = art(path)
	var column := frame % columns
	var row := int(frame / columns)
	atlas.region = Rect2(column * frame_size.x, row * frame_size.y, frame_size.x, frame_size.y)
	return atlas


## The remake's own wooden button (the report's "Fortsett"): a flat brown box, and in "Grafikk: ny"
## the overhaul's plank. Style.panel makes it again for the look now on.
static func wood_button(button: Button) -> void:
	button.set_meta("wood", true)
	_wood_boxes(button)
	text(button, 16)


static func _wood_boxes(button: Button) -> void:
	var ny := GraphicsOptions.scenes and ResourceLoader.exists(PLANK)
	var normal: StyleBox = _plank_box(1.0) if ny else _box(WOOD, WOOD_DARK, 2, 8)
	var hover: StyleBox = _plank_box(1.2) if ny else _box(Color("8a5a2b"), WOOD_DARK, 2, 8)
	var pressed: StyleBox = _plank_box(0.8) if ny else _box(Color("4e3018"), WOOD_DARK, 2, 8)
	button.add_theme_stylebox_override("normal", normal)
	button.add_theme_stylebox_override("hover", hover)
	button.add_theme_stylebox_override("pressed", pressed)
	button.add_theme_stylebox_override("focus", normal)


static var _plank_texture: Texture2D


## The plank's first board as a box: the picture reports a quarter of its pixels (the screen's
## units), so its margins are the nine-slice's, and the board's room for its shadow lies outside.
static func _plank_box(light: float) -> StyleBoxTexture:
	if _plank_texture == null:
		var image := (load(PLANK) as Texture2D).get_image()
		if image.is_compressed():
			image.decompress()
		image.generate_mipmaps()
		var big := ImageTexture.create_from_image(image)
		big.set_size_override(Vector2(image.get_size()) / PLANK_PIXELS)
		var canvas := CanvasTexture.new()
		canvas.diffuse_texture = big
		canvas.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		_plank_texture = canvas
	var box := StyleBoxTexture.new()
	box.texture = _plank_texture
	box.region_rect = Rect2(0, 0, _plank_texture.get_width(), _plank_texture.get_height() / float(PLANK_BOARDS))
	box.texture_margin_left = PLANK_MARGINS[0] / PLANK_PIXELS
	box.texture_margin_top = PLANK_MARGINS[1] / PLANK_PIXELS
	box.texture_margin_right = PLANK_MARGINS[2] / PLANK_PIXELS
	box.texture_margin_bottom = PLANK_MARGINS[3] / PLANK_PIXELS
	box.set_expand_margin_all(PLANK_PAD)
	box.content_margin_left = 8
	box.content_margin_right = 8
	box.content_margin_top = 5
	box.content_margin_bottom = 5
	box.modulate_color = Color(light, light, light)
	return box


static func line_edit(edit: LineEdit) -> void:
	var box := _box(Color("f6e7c2"), PARCHMENT_EDGE, 2, 6)
	edit.add_theme_stylebox_override("normal", box)
	edit.add_theme_stylebox_override("focus", box)
	text(edit, 16)
	edit.add_theme_color_override("font_placeholder_color", Color(1, 1, 1, 0.55))


static func label(node: Label, size: int = 16) -> void:
	text(node, size)


## A label or button in the original's numbered font.
static func label_font(node: Control, number: int) -> void:
	text(node)
	var face := GFont.numbered(number)
	node.add_theme_font_override("font", face.font)
	node.add_theme_font_size_override("font_size", face.px)


# The glyph pictures carry their own orange and shadow. White leaves those pixels alone.
static func text(node: Control, size: int = 16) -> void:
	var face := GFont.face_for(size)
	node.add_theme_font_override("font", face.font)
	node.add_theme_font_size_override("font_size", face.px)
	node.add_theme_color_override("font_color", Color.WHITE)
	# The new faces are drawn four times larger with mipmaps (GFont._build_hd), so they scale down
	# smoothly; the old sprite faces stay on whole pixels.
	if use_hd:
		node.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	else:
		node.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if node is Label:
		node.clip_text = false
		# Wrapped text starts at the top of its box.
		if (node as Label).autowrap_mode == TextServer.AUTOWRAP_OFF:
			node.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		if node.custom_minimum_size.y < face.px:
			node.custom_minimum_size.y = face.px
	if node is Button:
		_light_on_hover(node)
		node.add_theme_color_override("font_hover_color", Color.WHITE)
		node.add_theme_color_override("font_pressed_color", Color.WHITE)
		node.add_theme_color_override("font_disabled_color", Color(1, 1, 1, 0.45))


## FUN_000dd750: a text widget has a font and one for under the mouse. The widgets pair them
## 0 with 1 and 2 with 3, orange with yellow, in both orders.
const HOVER_FONTS := {0: 1, 1: 0, 2: 3, 3: 2}


static func _light_on_hover(button: Button) -> void:
	if button.has_meta("lights"):
		return
	button.set_meta("lights", true)
	button.mouse_entered.connect(func() -> void:
		if button.disabled or button.has_meta("plain_font"):
			return
		var now: Font = button.get_theme_font("font")
		for number: int in HOVER_FONTS:
			if GFont.numbered(number).font == now:
				button.set_meta("plain_font", number)
				var lit := GFont.numbered(int(HOVER_FONTS[number]))
				button.add_theme_font_override("font", lit.font)
				button.add_theme_font_size_override("font_size", lit.px)
				return)
	button.mouse_exited.connect(func() -> void:
		if not button.has_meta("plain_font"):
			return
		var plain := GFont.numbered(int(button.get_meta("plain_font")))
		button.remove_meta("plain_font")
		button.add_theme_font_override("font", plain.font)
		button.add_theme_font_size_override("font_size", plain.px))


static func _box(fill: Color, edge: Color, border: int, margin: int) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = fill
	box.border_color = edge
	box.set_border_width_all(border)
	box.set_corner_radius_all(6)
	box.content_margin_left = margin
	box.content_margin_right = margin
	box.content_margin_top = margin * 0.6
	box.content_margin_bottom = margin * 0.6
	return box

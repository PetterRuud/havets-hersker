class_name NewsBox
extends Control

## The news boards, each with its own film and sound.
## - The large board (FUN_000bd810 to FUN_000c6670): PPANEL chunk 0, 310 x 302, at y 130, on the
##   far side from the fleet. The name at +26, +32, the flag at +254, +36, the 240 x 144 ESCR
##   A, B or C film at +31, +67, and the text at +26, +222, 258 wide.
## - The small board (FUN_0009bf00): PPANEL chunk 8, 213 x 183, at x 48 or 402 and y 70 or 278.
##   The 120 x 80 ESCR D film at +47, +27, and the text at +38, +116, 140 wide.
## - The promotion (FUN_000c6cb0): the full-screen RANK film, the title at 70, 25, 500 wide,
##   and the text at 20, 70, 600 wide.
## - The end of a player (FUN_000c73b0, FUN_000c7690, FUN_000c7ce0): the same, on EXTRO1.
## - The treaty answers (FUN_000bd090, FUN_000bd450): PPANEL chunk 2, 388 x 160, at (135, 173), no
##   film. The title at (173, 191), the text at (173, 221), 318 wide, the flag at (465, 195).
## The news films play once and hold their last frame (FUN_000e5560's widget flags 8); the
## promotion's RANK film and the ends' EXTRO1 go round as long as the board is up (flags 0x409, bit 1:
## 1.0 0xc6d4c.. and 0xc7402.., read 2026-12-12). A click or a key closes the large boards.
## The small board (1.3 0xd5380, opened by 0xd5d70) is one of the chart's boards, not a wait: only a
## click on it closes it (0xd5240), and the chart's Escape and clicks beside it go to the chart
## (Game._chart_board_open). It goes by itself when its film has played (0xd61c0: the film widget
## stops after its last frame, 0x3b793, and the poll then closes the board).

signal closed

## The town boxes' harbor button (1.3 0x72683..0x726f3 in [Prodkill] 0x72390, and the same in
## [ProdOld], [ProdCost], [Dessert] and [Newship]): PCOMMS frame 12, chunk 1 under the mouse, at the
## board + (0xfb, 0x21), switched on when the port is the seat's. Seen on the real game (2026-12-20,
## Newship at London): it stands where the flag would and the flag is not drawn.
const HARBOR_BUTTON_AT := Vector2(0xfb, 0x21)
const HARBOR_BUTTON_SIZE := Vector2(24, 24)

## The small board's picture, PPANEL chunk 8.
const SMALL_SIZE := Vector2(213, 183)

const LARGE := "res://assets/map/news_board.png"
const SMALL := "res://assets/map/news_note.png"
const TREATY := "res://assets/map/treaty_note.png"
const FLAG_SIZE := Vector2i(48, 32)

var _strip: FilmStrip
var _board: Texture2D
var _texture: ImageTexture
var _flags: Array = []
var _film_at := Vector2.ZERO
var _board_at := Vector2.ZERO
var _full := false
## The film goes round (the promotion and the ends) rather than holding its last frame.
var _loops := false
var _time := 0.0
var _shown := -1
var _title: Label
var _body: Label
var _sound: AudioStreamPlayer
## The small board is up: a chart board, not a wait (note above).
var small := false
## The harbor the board's button opens, or "" when the board has none.
var harbor_port := ""
## Set when the board closed on its harbor button (Game._on_news_closed goes in).
var harbor_taken := ""
var _harbor_lit := false


func _init() -> void:
	# A film without an upscaled one is small, and would show its pixels in a large window.
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS if Style.use_hd else CanvasItem.TEXTURE_FILTER_NEAREST
	size = Vector2(640, 480)
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	visible = false
	_title = _label()
	_body = _label()


func _ready() -> void:
	_sound = AudioStreamPlayer.new()
	_sound.bus = "Speech"
	add_child(_sound)


func _label() -> Label:
	var label := Label.new()
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label(label, 16)
	# The boards' lines stand 16 apart (0x10 to FUN_0012a050).
	label.add_theme_constant_override("line_spacing", -2)
	add_child(label)
	return label


## A report the small board shows (Game._present_report): an ESCR D film on no treaty board.
static func is_note(report: Dictionary) -> bool:
	return str(report.get("film", "")).begins_with("escrd") and str(report.get("board", "")) != "treaty" \
		and not report.has("warning") and not report.has("win_film")


## A news of the small news's queue (1.3 0x364110, its dispatcher 0xc1af0): the small board's, and
## the fleet's news that 0xd5d70 puts on a large board (World.fleet_board, "news_code"). They wait
## and drop alike; only the board differs.
static func is_queued(report: Dictionary) -> bool:
	return is_note(report) or report.has("news_code")


## Where each kind of board goes for a place on the 640 x 480 chart; (-1, -1) is no place. The promotions
## and the ends fill the screen (1.0 0xc7400, 1.3 0x7ac38: EXTRO1 at 0, 0).
static func board_spot(film: String, at: Vector2) -> Vector2:
	if film.begins_with("rank") or film.begins_with("extro"):
		return Vector2.ZERO
	if film.begins_with("escrd"):
		return Vector2(48 if at.x < 320 else 402, 278 if at.y < 256 else 70)
	return Vector2(326 if at.x < 320 else 4, 130)


func open(report: Dictionary, own_harbor := "", flag := true) -> void:
	var film := str(report.get("film", ""))
	harbor_taken = ""
	_harbor_lit = false
	var treaty := str(report.get("board", "")) == "treaty"
	_full = film.begins_with("rank") or film.begins_with("extro")
	_loops = _full
	small = film.begins_with("escrd") and not treaty
	_board_at = Vector2(135, 173) if treaty else board_spot(film, report.get("at", Vector2(-1, -1)))
	_board = null if _full else Style.art(TREATY if treaty else SMALL if small else LARGE)
	_film_at = _board_at + (Vector2.ZERO if _full else Vector2(47, 27) if small else Vector2(31, 67))
	_title.text = str(report.get("title", ""))
	_title.visible = not small
	_body.text = str(report.get("body", ""))
	# 0xbd9e0..0xbda15: the board writes its title at +26, +32 in face 2 and the text in face 0
	# (the treaty boxes the same, FUN_000bc730).
	Style.label_font(_title, 2)
	Style.label_font(_body, 0)
	_flags = []
	if treaty:
		# FUN_000bd090, FUN_000bd450: the title in face 2 (0xbd134), the text in face 0.
		_face(_title, 2)
		_place(_title, Vector2(173, 191), 280)
		_place(_body, Vector2(173, 221), 318)
		_flags.append([str(report.get("flag_owner", "player")), Vector2(465, 195), Vector2(FLAG_SIZE)])
	elif _full:
		# The ends (FUN_000c73b0, FUN_000c7690, FUN_000c7ce0): the title in face 4 (0xc74b2), the
		# text in face 2. The promotion (FUN_000c6cb0) sets no face for its title, so it is the
		# face every board leaves behind, 0; its text is face 2 (0xc6f27).
		_face(_title, 0 if film.begins_with("rank") else 4)
		_face(_body, 2)
		_place(_title, Vector2(70, 25), 500)
		_place(_body, Vector2(20, 70), 600)
		# All of them have the nation's flag twice (1.0 0xc6e64, 0xc7457, 0xc7737, 0xc7d87; 1.3 0x7a74d,
		# 0x7ac86, 0x7aec6). A loser's is not grey: the box comes before it is taken out (0xaa9af).
		for x in [20, 572]:
			_flags.append([str(report.get("flag_owner", "player")), Vector2(x, 22), Vector2(FLAG_SIZE)])
	elif small:
		_place(_body, _board_at + Vector2(38, 116), 140)
		var at := _board_at + Vector2(38, 134)
		for owner_key in report.get("flags", []):
			_flags.append([str(owner_key), at, Vector2(FLAG_SIZE) / 2.0])
			at.x += 28
	else:
		_place(_title, _board_at + Vector2(26, 32), 220)
		_place(_body, _board_at + Vector2(26, 222), 258)
		# The five boxes with the harbor button (1.0 FUN_000be860, FUN_000bf7a0, FUN_000c0620,
		# FUN_000c14a0, FUN_000c2330) draw no flag (neither FUN_000b84a0 nor FUN_000b85e0); the
		# rest draw one. Seen on the real game: the Newship box has the button and no flag.
		if flag:
			_flags.append([str(report.get("flag_owner", "player")), _board_at + Vector2(254, 36), Vector2(FLAG_SIZE)])
	harbor_port = own_harbor if not (treaty or _full or small) else ""
	_strip = FilmStrip.new()
	if film == "" or not _strip.open(film):
		_strip = null
	_texture = null
	_time = 0.0
	_shown = -1
	visible = true
	# The small board takes no keys: they stay the chart's (Space, the bar's Escape).
	if not small:
		grab_focus()
	var path := FilmStrip.sound_for(film)
	if _sound != null and ResourceLoader.exists(path):
		_sound.stream = load(path)
		_sound.play()
	queue_redraw()


## A numbered face of GFONT.FNT (FUN_00128bc0).
func _face(label: Label, number: int) -> void:
	var face := GFont.numbered(number)
	label.add_theme_font_override("font", face.font)
	label.add_theme_font_size_override("font_size", face.px)


func _place(label: Label, at: Vector2, wide: int) -> void:
	label.position = at
	label.custom_minimum_size = Vector2(wide, 0)
	label.size = Vector2(wide, 0)


func shut() -> void:
	visible = false
	_strip = null
	if _sound != null:
		_sound.stop()


func _process(delta: float) -> void:
	if not visible or _strip == null:
		return
	_time += delta
	# Played once, it holds its last frame before any ring frame (FilmStrip.last_frame); going round,
	# it goes on through its ring frame (FilmStrip.looped).
	var count := int(_time * _strip.fps)
	# 0xd61c0: the small board goes when its film has stopped after the last frame (0x3b793).
	if small and count > _strip.last_frame():
		closed.emit()
		return
	var frame := _strip.looped(count) if _loops else mini(count, _strip.last_frame())
	if frame == _shown:
		return
	_shown = frame
	var picture := _strip.image(frame)
	if picture == null:
		return
	if _texture == null:
		_texture = ImageTexture.create_from_image(picture)
	else:
		_texture.update(picture)
	queue_redraw()


func _draw() -> void:
	if _board != null:
		draw_texture(_board, _board_at)
	if _texture != null:
		draw_texture_rect(_texture, Rect2(_film_at, Vector2(_strip.width, _strip.height)) if _strip != null else Rect2(), false)
	for flag in _flags:
		var frame := Balance.flag_frame(str(flag[0]))
		draw_texture_rect_region(Style.art(Balance.flag_sheet()), Rect2(flag[1], flag[2]), Rect2(Vector2(frame * FLAG_SIZE.x, 0), Vector2(FLAG_SIZE)))
	if harbor_port != "":
		draw_texture(Style.pcomms_icon(12, _harbor_lit), _board_at + HARBOR_BUTTON_AT)


func _harbor_button() -> Rect2:
	return Rect2(_board_at + HARBOR_BUTTON_AT, HARBOR_BUTTON_SIZE)


func _gui_input(event: InputEvent) -> void:
	if small:
		# 0xd5240: event 6, the left click, on the small board closes it. Other buttons are taken.
		if event is InputEventMouseButton and event.pressed:
			accept_event()
			if event.button_index == MOUSE_BUTTON_LEFT:
				closed.emit()
		return
	if event is InputEventMouseMotion and harbor_port != "":
		var lit := _harbor_button().has_point(event.position)
		if lit != _harbor_lit:
			_harbor_lit = lit
			queue_redraw()
	# 0x7284a..0x72866: event 6 on the button clicks and takes the box to the harbor.
	if harbor_port != "" and event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and _harbor_button().has_point(event.position):
		accept_event()
		Voices.ui()
		harbor_taken = harbor_port
		closed.emit()
		return
	if (event is InputEventMouseButton and event.pressed) or (event is InputEventKey and event.pressed):
		accept_event()
		# The wait ends with the click (0x9d900): 1.3 0x6e151 for the news (0x6e0a0), 0x6e085 for the
		# promotion, the treaty answers, the cancellation and the ends (0x6dff0), and the town and
		# fleet boxes with a widget of their own (0x7285f..0x7632c). The small board does not click.
		Voices.ui()
		closed.emit()


## FUN_000ba0e0 (1.3 0x6e11c, 0x6e125), the boards' wait: any key, Escape among them, or a left
## click. The treaty answers, the promotion and the ends wait the same way (FUN_000bd090,
## FUN_000c6cb0, FUN_000c73b0). A key comes to _gui_input only while the board holds the focus.
func _unhandled_key_input(event: InputEvent) -> void:
	if is_visible_in_tree() and not small and event.is_pressed() and not event.is_echo():
		get_viewport().set_input_as_handled()
		Voices.ui()
		closed.emit()


## The large boards' wait takes a click anywhere. The remake's own: in a window wider than 4:3 a
## click in the margins closes the board too, and nothing under them acts. The small board is its
## picture only, so a click beside it is the chart's (1.3 0xc2170).
func _has_point(point: Vector2) -> bool:
	if small:
		return Rect2(_board_at, SMALL_SIZE).has_point(point)
	return true

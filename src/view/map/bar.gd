extends Control

signal wheel_pressed
signal speed_up_pressed
signal speed_down_pressed
signal maps_pressed
signal mission_pressed
signal treaties_pressed
signal options_pressed
signal back_pressed
signal captain_changed(captain_name: String)
## The name field opens: 0xc0720 closes the chart's boards (0xc1560) and stops the clock (0xc1320
## with 0) before the name box.
signal captain_editing

# FUN_00097cf0 lays the game bar out on a 640-wide screen from (0, 8). The remake
# draws it at those positions and scales it to fit the strip.
const BAR_SIZE := Vector2(640, 64)
# PHEAD, 640 x 58: the parchment, the two planks and the speed gauge's frame and arrows.
const HEAD_AT := Vector2(0, 8)
const FLAG_AT := Vector2(14, 17)
const RANK_AT := Rect2(75, 14, 130, 20)
const GOLD_AT := Rect2(75, 34, 130, 18)
# Hauptmenue frame 0, Optionstafel frame 5, Vertraege frame 1, Mission frame 0x13,
# at 226, 258, 360, 390 across and 24 down.
const BAR_BUTTONS: Array = [
	[226, 0, "Main menu"], [258, 5, "Options"], [360, 1, "Treaties and support"], [390, 19, "Missions"],
]
const BUTTON_Y := 24.0
const PLACE_AT := Rect2(445, 14, 144, 20)
const DATE_AT := Rect2(445, 34, 144, 20)
const WHEEL_Y := 8.0
const FASTER_AT := Vector2(605, 12)
const SLOWER_AT := Vector2(605, 47)
const SPEED_AT := Rect2(608, 25, 10, 20)
# GTITLE, the scroll of the harbor, town and kontor, at (9, 4): the gold, the title, the date.
const SCROLL_AT := Vector2(9, 4)
const SCROLL_SIZE := Vector2(621, 74)
# The gold and the date: the original has the dark face, font 12 (20 x 23). The remake uses the
# orange of the same height, font 2, to match the title, at the user's wish (2026-11-07).
const SCROLL_FONT := 2
const SCROLL_GOLD := Rect2(42, 18, 150, 24)
const SCROLL_TITLE := Rect2(170, 14, 280, 34)
const SCROLL_DATE := Rect2(430, 18, 148, 24)
## Over the overhaul's banner (Style.banner) the three fields stand this much lower, so their ink is
## centred on the parchment: its band runs from 9.5 to 64 of the 74 at all three fields (its middle
## 36.8), and the ink in the rects above was measured at 29.4 (the gold's and title's, which have no
## descenders), 2026-12-08.
const BANNER_TEXT_DROP := 7.4
## Over the banner, the overhaul's planks (Style.plank) where PHEAD has its two, each holding two of
## BAR_BUTTONS with a seam between them: the wood's rect and the seam's x from its left, measured on
## PHEAD (its planks at x 224..287 and 355..418, rows 14..38, split at 254 and 388) and put where the
## bar draws PHEAD (HEAD_AT).
const HEAD_PLANKS: Array = [[Rect2(223, 21, 65, 26), 31.0], [Rect2(354, 21, 65, 26), 34.0]]
## PHEAD's speed gauge frame, round SPEED_AT, drawn over the banner.
const GAUGE_FRAME := Rect2(606, 23, 14, 24)
## Over the banner the bar's contents stand this much lower, nearer the parchment's middle (as the
## scroll's fields, BANNER_TEXT_DROP), the flag with the rank and gold this much further right, off the
## banner's left roll and the shaded fold beside it (to x 41), and the speed gauge with its arrows and
## the name with the date further left, off the right roll (from x 604).
const BANNER_HEAD_DROP := 5.0
const BANNER_FLAG_SHIFT := 29.0
const BANNER_RANK_SHIFT := 24.0
const BANNER_GAUGE_SHIFT := -22.0
const BANNER_NAME_SHIFT := -12.0

var _canvas: Control
var _mission_button: TextureButton
var _mission_lit := true
var _flag_badge: Control
var _rank: Label
## While the statement is open the bar keeps the capital before it.
var gold_held := -1
var _gold: Label
var _date: Label
var _title: Button
## The open name field (edit_name), or null.
var _name_field: LineEdit
var _wheel_button: TextureButton
var _speed_mark: SpeedMark
var _wheel_atlas: AtlasTexture
var _wheel_frame := 0
var _wheel_tick := 0.0
var _wheel_ring: TextureRect
var _ring_frame := -1
var _ring_lit := false
var _can_go_back := false
## PHEAD, and in "Grafikk: ny" the overhaul's banner in its place with the overhaul's planks and the
## speed gauge's frame on it (_set_head_look).
var _head_art: TextureRect
var _head_banner: NinePatchRect
var _head_planks: Control
var _gauge_frame: Panel
var _scroll: Control
var _scroll_art: TextureRect
var _scroll_banner: NinePatchRect
var _scroll_gold: Label
var _scroll_title: Label
var _scroll_date: Label
var _scroll_mode := false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_TOP_LEFT)
	get_viewport().size_changed.connect(_fit_window)
	_canvas = Control.new()
	_canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.size = BAR_SIZE
	add_child(_canvas)
	resized.connect(_layout)

	# "Grafikk: ny": the banner where the harbor's and town's scroll lies, so the bar does not jump
	# between the chart and a port, the overhaul's planks where PHEAD has its two (HEAD_PLANKS), and a
	# frame for the speed gauge drawn here.
	_head_banner = Style.banner(SCROLL_SIZE)
	_head_banner.position = SCROLL_AT
	_canvas.add_child(_head_banner)
	_head_planks = Control.new()
	_head_planks.size = BAR_SIZE
	_head_planks.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for index in HEAD_PLANKS.size():
		var place: Rect2 = HEAD_PLANKS[index][0]
		var plank := Style.plank(place.size, [HEAD_PLANKS[index][1]], index)
		plank.position = place.position
		_head_planks.add_child(plank)
	_canvas.add_child(_head_planks)
	_gauge_frame = Panel.new()
	var inset := StyleBoxFlat.new()
	inset.bg_color = Color(0.36, 0.25, 0.14, 0.55)
	inset.border_color = Color(0.93, 0.82, 0.55)
	inset.set_border_width_all(1)
	inset.border_width_top = 2
	inset.border_color = Color(0.3, 0.2, 0.1)
	_gauge_frame.add_theme_stylebox_override("panel", inset)
	_gauge_frame.position = GAUGE_FRAME.position
	_gauge_frame.size = GAUGE_FRAME.size
	_gauge_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.add_child(_gauge_frame)
	var art := TextureRect.new()
	art.texture = Style.art("res://assets/ui/phead.png")
	art.texture_filter = TEXTURE_FILTER_NEAREST
	art.position = HEAD_AT
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.add_child(art)
	_head_art = art

	var flag := FlagBadge.new()
	_flag_badge = flag
	flag.position = FLAG_AT
	flag.size = Vector2(48, 32)
	_canvas.add_child(flag)
	_rank = _field(RANK_AT)
	_gold = _field(GOLD_AT)

	for entry in BAR_BUTTONS:
		var button := TextureButton.new()
		button.texture_normal = Style.pcomms_icon(int(entry[1]), false)
		button.texture_hover = Style.pcomms_icon(int(entry[1]), true)
		button.texture_filter = TEXTURE_FILTER_NEAREST
		button.tooltip_text = str(entry[2])
		button.focus_mode = Control.FOCUS_NONE
		button.position = Vector2(float(entry[0]), BUTTON_Y)
		button.size = Vector2(Style.GCOMMS_FRAME)
		button.set_meta("frame", int(entry[1]))
		_bar_buttons.append(button)
		_canvas.add_child(button)
		match int(entry[1]):
			0:
				button.pressed.connect(func() -> void: maps_pressed.emit())
			19:
				_mission_button = button
				button.pressed.connect(func() -> void: mission_pressed.emit())
			1:
				button.pressed.connect(func() -> void: treaties_pressed.emit())
			5:
				button.pressed.connect(func() -> void: options_pressed.emit())

	# "Steuerrad", centered: it starts the turn, and while the turn runs it pauses and plays.
	_wheel_button = TextureButton.new()
	_wheel_atlas = Style.wheel_icon(0)
	_wheel_button.texture_normal = _wheel_atlas
	_wheel_button.texture_filter = TEXTURE_FILTER_NEAREST
	_wheel_button.focus_mode = Control.FOCUS_NONE
	_wheel_button.size = Vector2(Style.WHEEL_FRAME)
	_wheel_button.position = Vector2((BAR_SIZE.x - Style.WHEEL_FRAME.x) * 0.5, WHEEL_Y)
	_wheel_button.pressed.connect(_on_wheel)
	_canvas.add_child(_wheel_button)
	# 0x981a8, FUN_000836a0: the ring at the wheel's place shows how far the round has gone.
	_wheel_ring = TextureRect.new()
	_wheel_ring.texture = Style.wheel_ring(0, false)
	_wheel_ring.texture_filter = TEXTURE_FILTER_NEAREST
	_wheel_ring.size = Vector2(Style.WHEEL_FRAME)
	_wheel_ring.position = _wheel_button.position
	_wheel_ring.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.add_child(_wheel_ring)
	_wheel_button.mouse_entered.connect(func() -> void: _set_ring(_ring_frame, true))
	_wheel_button.mouse_exited.connect(func() -> void: _set_ring(_ring_frame, false))

	# "BezLand", the place. The remake goes back to the chart from it.
	_title = Button.new()
	_title.flat = true
	_title.focus_mode = Control.FOCUS_NONE
	_title.position = PLACE_AT.position
	_title.size = PLACE_AT.size
	_title.clip_text = true
	_title.alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var empty := StyleBoxEmpty.new()
	for state in ["normal", "hover", "pressed", "focus", "disabled"]:
		_title.add_theme_stylebox_override(state, empty)
	Style.text(_title, 16)
	_title.pressed.connect(func() -> void:
		if not _can_go_back:
			edit_name()
			return
		if _can_go_back:
			back_pressed.emit())
	_canvas.add_child(_title)
	_date = _field(DATE_AT)
	_date.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT

	# "v_erhoehen" and "v_verringern", the 17 x 11 GCOMMS pair, and the speed gauge.
	_speed_arrows = [_arrow(true, FASTER_AT, "Faster", func() -> void: speed_up_pressed.emit()), _arrow(false, SLOWER_AT, "Slower", func() -> void: speed_down_pressed.emit())]
	for arrow in _speed_arrows:
		_canvas.add_child(arrow)
	_speed_mark = SpeedMark.new()
	_speed_mark.position = SPEED_AT.position
	_speed_mark.size = SPEED_AT.size
	_canvas.add_child(_speed_mark)
	_textures_ny = GraphicsOptions.scenes
	_set_head_look()
	_layout()
	_fit_window()


func _layout() -> void:
	if _canvas == null:
		return
	var factor := minf(size.x / BAR_SIZE.x, size.y / BAR_SIZE.y)
	_canvas.scale = Vector2(factor, factor)
	_canvas.position = Vector2((size.x - BAR_SIZE.x * factor) * 0.5, 0)
	if _scroll != null:
		_scroll.scale = _canvas.scale
		_scroll.position = _canvas.position


## The bar lies over the top of the 640 x 480 picture, as in the original.
func _fit_window() -> void:
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / 640.0, room.y / 480.0)
	# The size first: bar.tscn grows both ways, so a size set after the place moved the bar right by
	# half of what it shrank (on wide windows the bar stood off the picture's middle).
	grow_horizontal = Control.GROW_DIRECTION_END
	size = BAR_SIZE * fit
	position = (room - Vector2(640, 480) * fit) * 0.5


func _build_scroll() -> void:
	_scroll = Control.new()
	_scroll.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_scroll.size = BAR_SIZE
	_scroll.visible = false
	add_child(_scroll)
	var art := TextureRect.new()
	art.texture = Style.art("res://assets/ui/gtitle.png")
	art.texture_filter = TEXTURE_FILTER_NEAREST
	art.position = SCROLL_AT
	art.size = SCROLL_SIZE
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_scroll.add_child(art)
	_scroll_art = art
	# "Grafikk: ny" draws the overhaul's banner over the same place instead (Style.banner).
	_scroll_banner = Style.banner(SCROLL_SIZE)
	_scroll_banner.position = SCROLL_AT
	_scroll.add_child(_scroll_banner)
	_scroll_gold = _scroll_field(SCROLL_GOLD, HORIZONTAL_ALIGNMENT_LEFT, SCROLL_FONT)
	_scroll_title = _scroll_field(SCROLL_TITLE, HORIZONTAL_ALIGNMENT_CENTER, 4)
	_scroll_date = _scroll_field(SCROLL_DATE, HORIZONTAL_ALIGNMENT_RIGHT, SCROLL_FONT)


func _scroll_field(rect: Rect2, align: HorizontalAlignment, font: int) -> Label:
	var label := Label.new()
	label.position = SCROLL_AT + rect.position
	label.size = rect.size
	label.horizontal_alignment = align
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(label, font)
	_scroll.add_child(label)
	return label


func _set_scroll(on: bool) -> void:
	_scroll_mode = on
	if _scroll == null:
		_build_scroll()
		_layout()
	_scroll.visible = on
	_canvas.visible = not on
	_scroll_banner.visible = GraphicsOptions.scenes
	_scroll_art.visible = not GraphicsOptions.scenes
	var drop := BANNER_TEXT_DROP if GraphicsOptions.scenes else 0.0
	for pair in [[_scroll_gold, SCROLL_GOLD], [_scroll_title, SCROLL_TITLE], [_scroll_date, SCROLL_DATE]]:
		(pair[0] as Label).position.y = SCROLL_AT.y + (pair[1] as Rect2).position.y + drop


func _unhandled_key_input(event: InputEvent) -> void:
	if _can_go_back and event.is_action_pressed("ui_cancel"):
		back_pressed.emit()
		get_viewport().set_input_as_handled()


func _on_wheel() -> void:
	wheel_pressed.emit()


## FUN_000837a0: the step of the round's 64 over the album's frames.
static func ring_frame(step: int) -> int:
	return step * (Style.RING_FRAMES - 1) / Balance.ROUND_STEPS


func _set_ring(frame: int, lit: bool) -> void:
	if frame == _ring_frame and lit == _ring_lit:
		return
	_ring_frame = frame
	_ring_lit = lit
	_wheel_ring.texture = Style.wheel_ring(frame, lit)


func _field(rect: Rect2) -> Label:
	var label := Label.new()
	label.position = rect.position
	label.size = rect.size
	label.clip_text = true
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label(label, 16)
	_canvas.add_child(label)
	return label


func _arrow(up: bool, at: Vector2, tip: String, action: Callable) -> TextureButton:
	var button := TextureButton.new()
	button.set_meta("up", up)
	_arrow_textures(button)
	button.texture_filter = TEXTURE_FILTER_NEAREST
	button.tooltip_text = tip
	button.focus_mode = Control.FOCUS_NONE
	button.position = at
	button.size = Vector2(17, 11)
	button.pressed.connect(action)
	# 0xab0e4: while held the speed moves a step each 0.2 s.
	var repeat := Timer.new()
	repeat.wait_time = 0.2
	repeat.timeout.connect(action)
	button.add_child(repeat)
	button.button_down.connect(repeat.start)
	button.button_up.connect(repeat.stop)
	return button


func _arrow_textures(button: TextureButton) -> void:
	var index := 0 if bool(button.get_meta("up")) else 1
	button.texture_normal = Style.sheet_region("res://assets/ui/arrows.png", index + 2, Vector2i(17, 11), 4)
	button.texture_hover = Style.sheet_region("res://assets/ui/arrows.png", index, Vector2i(17, 11), 4)


## The bar's buttons, speed arrows, wheel and ring made again for the look now on.
func _remake_textures() -> void:
	_textures_ny = GraphicsOptions.scenes
	for button in _bar_buttons:
		button.texture_normal = Style.pcomms_icon(int(button.get_meta("frame")), false)
		button.texture_hover = Style.pcomms_icon(int(button.get_meta("frame")), true)
	for arrow in _speed_arrows:
		_arrow_textures(arrow)
	_wheel_atlas.atlas = Style.wheel_icon(0).atlas
	var ring := _ring_frame
	_ring_frame = -1
	if ring >= 0:
		_set_ring(ring, _ring_lit)


## A click outside the open name field closes it: Godot keeps a LineEdit's focus when the click
## lands on something that takes none, such as the chart.
func _input(event: InputEvent) -> void:
	if _name_field == null or not (event is InputEventMouseButton and event.pressed):
		return
	if not _name_field.get_global_rect().has_point(_name_field.get_global_mouse_position()):
		_name_field.release_focus()


## Writes the title without changing what a click on it does.
func set_title(text: String) -> void:
	_title.text = text


## 0x983fb: on the chart the country's name is a field. Seen on the real game: a click keeps the
## name, what is typed goes on after it, and Return takes it.
## The widget clicks as the field opens (0xc0726, then 0x6f8f0) and the name box 0x6f570 again
## as it closes: a click (0x6f617), Return (0x6f633) or Escape (0x6f649).
func edit_name() -> LineEdit:
	Voices.ui()
	captain_editing.emit()
	var field := LineEdit.new()
	field.text = _title.text
	field.position = _title.position
	field.size = PLACE_AT.size
	field.alignment = HORIZONTAL_ALIGNMENT_RIGHT
	field.max_length = 15
	Style.text(field, 16)
	var flat := StyleBoxEmpty.new()
	field.add_theme_stylebox_override("normal", flat)
	field.add_theme_stylebox_override("focus", flat)
	_title.visible = false
	_name_field = field
	# Return or a click elsewhere takes the name, Escape keeps the old one. The name is handed on
	# as the field closes; the game writes the stored name back into the title.
	field.text_submitted.connect(func(_text: String) -> void:
		field.release_focus())
	field.gui_input.connect(func(event: InputEvent) -> void:
		if event.is_action_pressed("ui_cancel"):
			field.set_meta("cancelled", true)
			field.accept_event()
			field.release_focus())
	field.focus_exited.connect(func() -> void:
		Voices.ui()
		_name_field = null
		_title.visible = true
		if not field.get_meta("cancelled", false):
			captain_changed.emit(field.text)
		field.queue_free())
	_title.get_parent().add_child(field)
	field.grab_focus()
	field.caret_column = field.text.length()
	return field


## PHEAD in the classic look, the banner with the planks in "Grafikk: ny" (the contents a little
## lower and the flag group further right there).
var _head_places: Dictionary = {}
## The look the bar's own textures were last made for (they are made once, in _ready; a switch of
## "Grafikk" mid-game makes them again, as Style.art then draws the other sheets).
var _textures_ny := false
var _bar_buttons: Array[TextureButton] = []
var _speed_arrows: Array[TextureButton] = []


func _set_head_look() -> void:
	if _textures_ny != GraphicsOptions.scenes:
		_remake_textures()
	var ny := GraphicsOptions.scenes
	_head_art.visible = not ny
	_head_banner.visible = ny
	_head_planks.visible = ny
	_gauge_frame.visible = ny
	if _head_places.is_empty():
		for child in _canvas.get_children():
			if child != _head_banner and child is Control:
				_head_places[child] = (child as Control).position
	for child in _head_places:
		var across := 0.0
		if child == _flag_badge:
			across = BANNER_FLAG_SHIFT
		elif child in [_rank, _gold]:
			across = BANNER_RANK_SHIFT
		elif child in [_title, _date]:
			across = BANNER_NAME_SHIFT
		elif (_head_places[child] as Vector2).x >= FASTER_AT.x - 2:
			across = BANNER_GAUGE_SHIFT
		var shift := Vector2(across, BANNER_HEAD_DROP) if ny else Vector2.ZERO
		(child as Control).position = _head_places[child] + shift


func show_chart(chart_name := "") -> void:
	_set_head_look()
	_set_scroll(false)
	_title.text = chart_name
	GameText.keep(_title, "MOUSE", "BezLand", "tooltip_text")
	_can_go_back = false


func show_place(title: String, back_label: String) -> void:
	_set_head_look()
	_set_scroll(true)
	_scroll_title.text = title
	_title.text = title
	_title.tooltip_text = back_label
	_can_go_back = true


func refresh(world: World) -> void:
	_flag_badge.queue_redraw()
	# Grey on the real game until an order waits; then the seal is red. A new game rolls its first
	# order at once, and the real game's first day shows the seal red (DOSBox, 1 Jan 1540 and 1500).
	var waiting := world.missions.phase != ""
	if waiting != _mission_lit:
		_mission_lit = waiting
		_mission_button.material = null
		if not waiting:
			Style.engrave(_mission_button)
	_rank.text = GameText.text("MAIN", "Titel%d" % maxi(Balance.RANK_NAMES.find(world.rank), 0))
	_gold.text = Balance.coin(world.gold if gold_held < 0 else gold_held)
	_date.text = world.date_text()
	if _scroll != null:
		_scroll_gold.text = _gold.text
		_scroll_date.text = world.date_text()
	# FUN_000a8960: (50 - speed) / 5, ten notches, empty at the start.
	_speed_mark.set_steps((Balance.SLOWEST_SPEED - world.run_speed) / Balance.SPEED_STEP)
	var factor := world.time_scale()
	var spinning := factor > 0
	var frame := _wheel_frame
	if spinning:
		_wheel_tick += 1.0
		if _wheel_tick >= 3.0:
			_wheel_tick = 0.0
			frame = (frame + 1) % 10
	else:
		_wheel_tick = 0.0
		frame = 0
	if frame != _wheel_frame:
		_wheel_frame = frame
		_wheel_atlas.region = Rect2(frame * Style.WHEEL_FRAME.x, 0, Style.WHEEL_FRAME.x, Style.WHEEL_FRAME.y)
	_set_ring(ring_frame(world.round_step()), _ring_lit)
	if factor == 0:
		_wheel_button.tooltip_text = GameText.text("MOUSE", "Steuerrad")
	else:
		_wheel_button.tooltip_text = GameText.text("MOUSE", "Steuerrad")


class FlagBadge:
	extends Control

	# Kept on the node. A texture loaded only inside _draw is freed before the
	# canvas paints it, and Godot then fills the rect with white.
	var _flags: Texture2D

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = TEXTURE_FILTER_NEAREST

	func _draw() -> void:
		_flags = Style.art(Balance.flag_sheet())
		if _flags == null:
			return
		draw_texture_rect_region(_flags, Rect2(Vector2.ZERO, size), Rect2(Balance.player_nation * 48, 0, 48, 32))


class SpeedMark:
	extends Control

	var steps := 0

	func _ready() -> void:
		custom_minimum_size = Vector2(10, 20)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func set_steps(next: int) -> void:
		next = clampi(next, 0, 10)
		if next == steps:
			return
		steps = next
		queue_redraw()

	func _draw() -> void:
		# FUN_000dc2a0: one green bar that rises in PHEAD's frame.
		var high := size.y * steps / 10.0
		draw_rect(Rect2(1, size.y - high, size.x - 2, high), Color("00a800"))


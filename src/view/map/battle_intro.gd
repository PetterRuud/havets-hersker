extends Control

## FUN_00026db0, the pre-battle screen (handbook 2, 5.1): BINTRO.PIC, the chart scaled
## into the frame at (190, 24) 260 x 192 (FUN_00083970) with the blinking BANIMX chunk 4
## at the battle's place, and two BPANELX chunk 1 boards at (50, 218) for the attacker
## and (370, 218) for the defender. Each board has the nation's flag at +184, +35
## (FUN_000b84a0), the fleet's name at +17, +29 (FUN_000b7670) and GSECT frame 1 at +0,
## +52 (FUN_000b17c0); a port shows its fort (FUN_000b7940, GSECT frame 2 by
## FUN_000b48f0) or "keine Festung vorhanden" at +15, +87. Both holds show in full (GSECT frame 0
## on both boards, seen on the real game; notes "The pre-battle screen against the real one").
## A click goes on to the battle.

signal start

const SIZE := Vector2(640, 480)
const MAP_RECT := Rect2(190, 24, 260, 192)
const BOARD_LEFT := Vector2(50, 218)
const BOARD_RIGHT := Vector2(370, 218)
const BOARD_FLAG := Vector2(184, 35)
const BOARD_NAME := Rect2(17, 29, 150, 18)
const HOLD_AT := Vector2(0, 52)
const NO_FORT := Vector2(15, 87)
const MARK_SIZE := Vector2i(15, 15)
const MARK_FRAMES := 10
const MARK_STEP := 0.1
const FLAG_SMALL := Vector2i(20, 15)

var _mark: TextureRect
var _mark_frame := 0
var _mark_time := 0.0
## "Grafikk: ny": the chart in the frame is the low-poly one (LowpolyChart), swapped in as soon as it
## is made; the chart screen has made it before a battle, so mostly at once.
var _chart: TextureRect
var _lowpoly_path := ""


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	# MOUSE [weiter]: the real screen says so under the mouse.
	GameText.keep(self, "MOUSE", "weiter", "tooltip_text")
	visible = false


func open(world: World, entry: Dictionary) -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	var back := TextureRect.new()
	back.texture = Style.art("res://assets/battle/intro.png")
	back.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(back)
	SideStrips.under(back, true)
	var chart := TextureRect.new()
	if world.chart_image != "" and ResourceLoader.exists(world.chart_image):
		chart.texture = Style.art(world.chart_image)
	chart.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	chart.stretch_mode = TextureRect.STRETCH_SCALE
	chart.position = MAP_RECT.position
	chart.size = MAP_RECT.size
	chart.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(chart)
	_chart = chart
	_lowpoly_path = ""
	if GraphicsOptions.scenes and chart.texture != null:
		# The low-poly picture is four times the map's pixels: smooth it down into the frame.
		chart.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		_lowpoly_path = str(world.chart_image)
		_poll_lowpoly()
	var fleet: Dictionary = entry["fleet"]
	var at := world.fleet_position(fleet)
	if entry.has("port"):
		at = Vector2(entry["port"].get("map", at))
	var chart_size: Vector2 = world.chart_size if world.chart_size.x > 0.0 else SIZE
	_mark = TextureRect.new()
	_mark.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_mark.position = MAP_RECT.position + Vector2(at.x * MAP_RECT.size.x / chart_size.x, at.y * MAP_RECT.size.y / chart_size.y) - Vector2(MARK_SIZE) / 2.0
	_mark.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_mark)
	_mark_frame = 0
	_show_mark()
	var owner_key := str(entry["owner"])
	_board(world, BOARD_LEFT, owner_key, fleet)
	if entry.has("port"):
		_fort_board(world, BOARD_RIGHT, entry["port"])
	else:
		var target_owner := str(entry["target_owner"])
		_board(world, BOARD_RIGHT, target_owner, entry["target"])
	visible = true


func _process(delta: float) -> void:
	if not visible or _mark == null:
		return
	_poll_lowpoly()
	_mark_time += delta
	while _mark_time >= MARK_STEP:
		_mark_time -= MARK_STEP
		_mark_frame = (_mark_frame + 1) % MARK_FRAMES
		_show_mark()


func _poll_lowpoly() -> void:
	if _lowpoly_path == "" or _chart == null:
		return
	var made := LowpolyChart.texture_for(_lowpoly_path, self)
	if made != null:
		_chart.texture = made
		_lowpoly_path = ""


func _show_mark() -> void:
	_mark.texture = Style.sheet_region("res://assets/battle/mark.png", _mark_frame, MARK_SIZE, MARK_FRAMES)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		visible = false
		start.emit()


func _panel(origin: Vector2, owner_key: String, title: String) -> Control:
	var panel := TextureRect.new()
	panel.texture = Style.art("res://assets/battle/panel.png")
	panel.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	panel.position = origin
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(panel)
	var flag := TextureRect.new()
	flag.texture = Style.sheet_region(Balance.flag_sheet("_small"), Balance.flag_frame(owner_key), FLAG_SMALL, 12)
	flag.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	flag.position = BOARD_FLAG
	flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_child(flag)
	# Seen on the real game: the big face.
	HoldBoard.text(panel, title, BOARD_NAME, HORIZONTAL_ALIGNMENT_LEFT, 2)
	return panel


## The fleet board's hold without arrows (FUN_000b17c0 with 1).
func _board(world: World, origin: Vector2, owner_key: String, fleet: Dictionary) -> void:
	var panel := _panel(origin, owner_key, str(fleet.get("name", "Fleet")))
	var hold := TextureRect.new()
	# Seen on the real game: GSECT frame 0, the shelves, as on the fleet card.
	hold.texture = Style.art("res://assets/map/fleet_hold_own.png")
	hold.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	hold.position = HOLD_AT
	hold.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_child(hold)
	HoldBoard.fill(panel, world, fleet, HOLD_AT, true)


## A port: its fort board (GSECT frame 2) when it has a fort (FUN_000d1220), else the
## line "keine Festung vorhanden".
func _fort_board(world: World, origin: Vector2, port: Dictionary) -> void:
	var owner_key := str(port.get("owner", "neutral"))
	var panel := _panel(origin, owner_key, str(port.get("name", "")))
	if int(port.get("fort_level", 0)) <= 0:
		HoldBoard.text(panel, GameText.text("GEFECHT", "keine Festung vorhanden"), Rect2(NO_FORT, Vector2(200, 18)), HORIZONTAL_ALIGNMENT_LEFT)
		return
	HoldBoard.fort(panel, world, port, HOLD_AT)

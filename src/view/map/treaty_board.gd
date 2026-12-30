extends Control

## The treaty board (Vertragstafel), FUN_000aca70, opened from the game bar's Vertraege
## symbol. Laid out in the original's 640 x 480 pixels relative to the board; the chart
## scales it with the map.
## - PPANEL chunk 4 (421 x 220) at screen (8, 104).
## - "Vertraege" over the treaties at (115, 120), "Protektionen" at (258, 120).
## - The player's flag at (43, 118); a row for each other country at y 158, 194, 230
##   (FUN_000b84a0 at x 43), greyed when it is not in play (FUN_00109c20).
## - The peace, trade and cooperation symbols at x 94, 140, 186, PICONS chunk 2 (chunk 3
##   under the mouse): frames 0/1/2, 3/4/5, 6/7/8 for none, offered and in force
##   (FUN_000ac4a0, FUN_000ac5c0, FUN_000ac6e0). A click (FUN_000ac9b0 / 9f0 / a30)
##   queues an offer, or a cancellation of a treaty in force, or takes the queued one back
##   (FUN_000ac890 / 800 / 920); nothing goes out before the round end.
## - A protection field (87 x 17) at x 264, row + 8, with its arrows (GCOMMS chunks 5/6
##   frames 12/13) at x 364, row + 7 and row + 18 (FUN_000ad580). Each click moves the
##   amount by 10000, more while an arrow is held past five repeats (0x190f18); the
##   amount stays within the gold not promised to the other rows, and not below 0. The
##   fields start at 0 each time the board opens (0x1da034).
## - The tick, GCOMMS frame 6, at (328, 276) pays each country its protection and
##   closes; the cross, frame 7, at (358, 276) closes and takes back the treaty clicks
##   made since the board opened (0x1da237, 0x1da238).

signal closed
## Each support step clicks (FUN_0012efb0 at 0xad67b and 0xad74b).
signal clicked

const BOARD_AT := Vector2(8, 104)
const BOARD_SIZE := Vector2(421, 220)
const TITLE_AT := Rect2(Vector2(115, 120) - BOARD_AT, Vector2(176, 18))
const PROTECTION_TITLE_AT := Rect2(Vector2(258, 120) - BOARD_AT, Vector2(118, 18))
const OWN_FLAG_AT := Vector2(43, 118) - BOARD_AT
const ROW_FIRST := 158.0
const ROW_STEP := 36.0
const FLAG_X := 43.0
const SYMBOL_X: Array[float] = [94.0, 140.0, 186.0]
const SYMBOL_SIZE := Vector2i(48, 32)
const KINDS: Array[String] = ["peace", "trade", "coop"]
## The symbols' hints in MOUSE.TXT, the same on every row (1.3 0x10bdfa, 0x10be65, 0x10bed0).
const KIND_HINTS := {"peace": "VertFrieden", "trade": "VertHandel", "coop": "VertKooperation"}
const TICK_AT := Vector2(328, 276) - BOARD_AT
const CROSS_AT := Vector2(358, 276) - BOARD_AT
const FIELD_X := 264.0
const FIELD_DY := 8.0
const FIELD_SIZE := Vector2(87, 17)
## The figure's glyphs stand this much higher in the field than the label puts them: measured
## against the real game's board (2026-11-09), 4 pixels.
const FIELD_TEXT_DY := -4.0
const ARROW_X := 364.0
const UP_DY := 7.0
const DOWN_DY := 18.0
const ARROW_FRAME := Vector2i(17, 11)
const PROTECTION_STEP := 10000
const STEADY_REPEATS := 5
const HOLD_REPEAT := 0.12
const FLAG_SIZE := Vector2i(48, 32)
# assets/ui/flags.png is GFLAGS in one row of 19.
const FLAG_COLUMNS := 19

var world: World
## Where the board's changes go: the game's session (Game._apply), or straight to the world.
var submit: Callable = func(command: Object) -> bool: return str(command.apply(world)) == ""
var _rows: Control
## The protections set on this visit, by partner.
var amounts: Dictionary = {}
var _toggled: Array = []
var _hold := Timer.new()
var _hold_partner := ""
var _hold_up := true
var _hold_count := 1


func _init() -> void:
	size = BOARD_SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var board := TextureRect.new()
	board.texture = Style.art("res://assets/treaty/board.png")
	board.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	board.size = BOARD_SIZE
	board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(board)
	add_child(_caption("Treaties", TITLE_AT))
	add_child(_caption("Protections", PROTECTION_TITLE_AT))
	var tick := TextureButton.new()
	tick.texture_normal = Style.gcomms_icon(6, false)
	tick.texture_hover = Style.gcomms_icon(6, true)
	tick.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	tick.position = TICK_AT
	tick.size = Vector2(Style.GCOMMS_FRAME)
	tick.tooltip_text = "Pay the protections and close"
	tick.focus_mode = Control.FOCUS_NONE
	# 0x10c7ce: the tick clicks (0x9d900) before it pays; the cross at 0x10c8ae.
	tick.pressed.connect(func() -> void:
		Voices.ui()
		confirm())
	add_child(tick)
	var cross := TextureButton.new()
	cross.texture_normal = Style.gcomms_icon(7, false)
	cross.texture_hover = Style.gcomms_icon(7, true)
	cross.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	cross.position = CROSS_AT
	cross.size = Vector2(Style.GCOMMS_FRAME)
	cross.tooltip_text = "Close without changes"
	cross.focus_mode = Control.FOCUS_NONE
	cross.pressed.connect(func() -> void:
		Voices.ui()
		cancel())
	add_child(cross)
	_hold.wait_time = HOLD_REPEAT
	_hold.timeout.connect(_on_hold)
	add_child(_hold)
	_rows = Control.new()
	_rows.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rows.size = BOARD_SIZE
	add_child(_rows)


func open(p_world: World) -> void:
	# A switch of "Grafikk" mid-game shows: the board's pictures for the look now on (Style.redress).
	Style.redress(self)
	world = p_world
	amounts = {}
	_toggled = []
	refresh()
	visible = true


## Every way off the board but the tick takes back the treaty clicks made on it: the close
## (1.3 0x10c380, 1.0 FUN_000ad390) clicks them back while the flag 0x38c97f is set (0x10c4e2),
## which the opening sets (0x10c2ce) and only the tick clears (0x10c882). So the cross (0x10c8b5),
## Escape and a click beside it on the chart (0xc1560), the bar's symbol (0xc0592) and another
## board opening (FUN_00099e50) all take them back, and the protections set are not paid.
func close() -> void:
	if not visible:
		return
	# Through submit like the clicks, so a host that took the clicks takes these back too.
	for entry in _toggled:
		submit.call(Commands.ToggleTreaty.new(str(entry[0]), str(entry[1])))
	_toggled = []
	amounts = {}
	_shut()


func _shut() -> void:
	_hold.stop()
	visible = false
	closed.emit()


## The tick: the protections are paid (0xad844) and the treaty clicks stand.
func confirm() -> void:
	submit.call(Commands.PayProtections.new(amounts))
	amounts = {}
	_toggled = []
	_shut()


## The cross: every treaty clicked on this visit is clicked back (close).
func cancel() -> void:
	close()


## 0xad665 / 0xad736: one arrow step. A held arrow's count runs on; up to five repeats
## the step is 10000, then 10000 times the count.
static func protection_step(p_world: World, p_amounts: Dictionary, partner: String, up: bool, count: int) -> int:
	var step := PROTECTION_STEP * (1 if count <= STEADY_REPEATS else count + 1)
	var amount := int(p_amounts.get(partner, 0))
	if up:
		var room := p_world.gold
		for other in p_amounts.keys():
			if other != partner:
				room -= int(p_amounts[other])
		amount = mini(amount + step, room)
	else:
		amount = maxi(0, amount - step)
	p_amounts[partner] = amount
	return amount


## The countries other than the player, in nation order (a row index at or past the
## player's own number shows the next nation).
static func partners() -> Array[String]:
	var out: Array[String] = []
	for index in 4:
		var owner_key := Balance.owner_for(index)
		if owner_key != "player":
			out.append(owner_key)
	return out


func refresh() -> void:
	for child in _rows.get_children():
		child.queue_free()
	_rows.add_child(_flag("player", OWN_FLAG_AT, true))
	var row := 0
	for partner in partners():
		var y := ROW_FIRST + ROW_STEP * row - BOARD_AT.y
		var playing := Planner.in_play(world, partner)
		_rows.add_child(_flag(partner, Vector2(FLAG_X - BOARD_AT.x, y), playing))
		for slot in KINDS.size():
			var kind := KINDS[slot]
			var frame := slot * 3 + state(world, partner, kind)
			var button := TextureButton.new()
			button.texture_normal = Style.sheet_region("res://assets/treaty/icons.png", frame, SYMBOL_SIZE, 9)
			button.texture_hover = Style.sheet_region("res://assets/treaty/icons_lit.png", frame, SYMBOL_SIZE, 9)
			button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
			button.position = Vector2(SYMBOL_X[slot] - BOARD_AT.x, y)
			button.size = Vector2(SYMBOL_SIZE)
			button.focus_mode = Control.FOCUS_NONE
			button.tooltip_text = GameText.text("MOUSE", KIND_HINTS[kind])
			button.disabled = not playing
			if not playing:
				button.modulate = Color(1, 1, 1, 0.45)
			button.pressed.connect(_on_symbol.bind(partner, kind))
			_rows.add_child(button)
		var field := Label.new()
		field.text = Balance.format_gold(int(amounts.get(partner, 0)))
		field.position = Vector2(FIELD_X - BOARD_AT.x, y + FIELD_DY + FIELD_TEXT_DY)
		field.size = FIELD_SIZE
		field.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		field.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label(field, 14)
		_rows.add_child(field)
		for up in [true, false]:
			var arrow := TextureButton.new()
			var index := 0 if up else 1
			arrow.texture_normal = Style.sheet_region("res://assets/ui/arrows.png", index + 2, ARROW_FRAME, 4)
			arrow.texture_hover = Style.sheet_region("res://assets/ui/arrows.png", index, ARROW_FRAME, 4)
			arrow.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
			arrow.position = Vector2(ARROW_X - BOARD_AT.x, y + (UP_DY if up else DOWN_DY))
			arrow.size = Vector2(ARROW_FRAME)
			arrow.focus_mode = Control.FOCUS_NONE
			arrow.tooltip_text = "Raise the protection" if up else "Lower the protection"
			arrow.disabled = not playing
			arrow.button_down.connect(_on_arrow_down.bind(partner, up))
			arrow.button_up.connect(_on_arrow_up)
			_rows.add_child(arrow)
		row += 1


## FUN_000ac4a0 and its two siblings: 2 while the treaty is in force and no cancellation
## of ours waits, 1 while our offer waits, else 0.
static func state(p_world: World, partner: String, kind: String) -> int:
	if Diplomacy.has(p_world, "player", kind, partner) and not queued(p_world, partner, kind, true):
		return 2
	if queued(p_world, partner, kind, false):
		return 1
	return 0


static func queued(p_world: World, partner: String, kind: String, cancelled: bool) -> bool:
	for item in p_world.treaty_inbox:
		if item["from"] == "player" and item["to"] == partner and item["kind"] == kind and bool(item["cancel"]) == cancelled:
			return true
	return false


## FUN_000ac890 / FUN_000ac800 / FUN_000ac920: with the treaty in force the click
## queues its cancellation (or takes it back); without, it queues the offer (or takes it
## back).
static func toggle(p_world: World, partner: String, kind: String) -> void:
	Commands.ToggleTreaty.new(partner, kind).apply(p_world)


func _on_symbol(partner: String, kind: String) -> void:
	if submit.call(Commands.ToggleTreaty.new(partner, kind)):
		_toggled.append([partner, kind])
	# 0x10b850/0x10b8e0/0x10b970 end in 0x9d8a0, sound 0 (state.wav), whether or not the
	# treaty turned (0x94870, the count of seats, gates both).
	Voices.ui("state")
	refresh()


func _on_arrow_down(partner: String, up: bool) -> void:
	_hold_partner = partner
	_hold_up = up
	_hold_count = 1
	protection_step(world, amounts, partner, up, _hold_count)
	clicked.emit()
	_hold.start()
	refresh()


func _on_hold() -> void:
	# refresh() frees the pressed arrow, so its button_up may never come: the count runs only
	# while the button is still held.
	if not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		_on_arrow_up()
		return
	_hold_count += 1
	protection_step(world, amounts, _hold_partner, _hold_up, _hold_count)
	clicked.emit()
	refresh()


func _on_arrow_up() -> void:
	_hold.stop()
	_hold_count = 1


func _flag(owner_key: String, at: Vector2, playing: bool) -> TextureRect:
	var flag := TextureRect.new()
	flag.texture = Style.sheet_region(Balance.flag_sheet(), Balance.flag_frame(owner_key, playing), FLAG_SIZE, FLAG_COLUMNS)
	flag.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	flag.position = at
	flag.size = Vector2(FLAG_SIZE)
	flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if not playing:
		flag.modulate = Color(1, 1, 1, 0.45)
	return flag


func _caption(text: String, rect: Rect2) -> Label:
	var label := Label.new()
	label.text = text
	label.position = rect.position
	label.size = rect.size
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	# 0xacc76: [Vertraege] and [Protektionen] in face 2, the orange 20 x 23, and 3 under the mouse
	# (FUN_000dd750's EDX and EBX); the 3 passed to FUN_000dd3f0 before it only measures. Seen
	# orange on the real game (2026-11-09). From their left edge by the video.
	Style.label_font(label, 2)
	return label

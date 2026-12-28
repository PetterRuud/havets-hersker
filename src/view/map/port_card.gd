extends Control

## The chart's harbor panel, laid out as FUN_0009ea70 and FUN_000b6650 draw it, in
## the original's pixels. The chart scales it with the map.

signal object_switched(step: int)
signal attack_requested(port_id: String)
signal fee_step(port_id: String, delta: int)
signal enter_requested(port_id: String)
## The fort on the card's picture was clicked (FleetView.fort_pressed).
signal fort_requested(port_id: String)
signal harbor_set(port_id: String, closed: bool)

## PPANEL frame 7. FUN_0009ea70 puts it at map x 368 when the harbor is on the
## left half of the map, else at 48, and at y 74.
const PANEL_SIZE := Vector2(234, 398)
const PANEL_LEFT := 48.0
const PANEL_RIGHT := 368.0
const PANEL_TOP := 74.0
const FleetCardScript := preload("res://src/view/map/fleet_card.gd")
# FUN_000a3770 draws a port's and a fleet's name with the one widget 0x1cdc80 at the card + (0xe,
# 0x1f) (0xa37b5), so they share FleetCard.NAME_AT, lowered by eye like it (notes/remake.md).
const NAME_AT := FleetCardScript.NAME_AT
# Objekt_wechseln (FUN_000a3770): the pair beside the flag, at +0x98 from the name (0xa38e8), 11 apart.
const SWITCH_UP := FleetCardScript.SWITCH_AT
const SHORT_NAME_AT := Vector2(20, 30)
const SWITCH_DOWN := FleetCardScript.SWITCH_AT + Vector2(0, 11)
const FLAG_AT := Vector2(187, 35)
const FLAG_SMALL := Vector2i(20, 15)
## FUN_000b6650 draws from the panel + 0, +44. PSECT chunk 0 (208 x 166) at +6, +5.
# On the tall board a click opens; the original screens put the card here, under the row.
const CARD := Vector2(0, 196)
const FORT_BOARD_AT := Vector2(0, 207)
const SIGHT := Rect2(25, 58, 175, 105)
const STOCK_AT := Vector2(25, 6)
const KONTOR_COUNT_AT := Rect2(184, 42, 23, 18)
const BODY_AT := Vector2(6, 5)
const STATUS_AT := Rect2(16, 13, 140, 18)
const STATUS_UP := Vector2(180, 10)
const STATUS_DOWN := Vector2(180, 22)
const SUPPLY_AT := Rect2(16, 53, 66, 18)
const DEMAND_AT := Rect2(84, 53, 66, 18)
const SUPPLY_ICONS: Array[Vector2] = [Vector2(25, 73), Vector2(25, 103)]
const DEMAND_ICONS: Array[Vector2] = [Vector2(88, 73), Vector2(88, 103)]
## PSECT chunk 1, the kontor, at +154, +38; chunk 2, the yard, at +154, +92.
const KONTOR_AT := Vector2(154, 38)
const KONTOR_SIZE := Vector2(57, 54)
const YARD_AT := Vector2(154, 92)
const YARD_SIZE := Vector2i(54, 38)
const YARD_COUNT_AT := Rect2(184, 96, 23, 18)
const FEE_LABEL_AT := Rect2(16, 145, 105, 18)
const FEE_AT := Rect2(125, 145, 40, 18)
const FEE_UP := Vector2(180, 141)
const FEE_DOWN := Vector2(180, 153)
const ARROW_FRAME := Vector2i(17, 11)
# FUN_000a4a50, on the harbor panel: two symbols on the row at +0xae. The mouse over the first
# shows the town's figures (FUN_0009fea0), over the second its story (FUN_000a0100), in a box
# at +10, +0xce, 0xe0 x 0xa5. Both carry the tooltip Hafentafel.
const TOWN_SYMBOL := 12
const STORY_SYMBOL := 6
const SYMBOL_ROW := Vector2(0x12, 0xae)
const SYMBOL_STEP := 0x27
const INFO_BOX := Rect2(10, 0xce, 0xe0, 0xa5)
## FUN_0009fea0 (0x9ff5b..0x9ff83, 0x9ffcc..0xa00ad): the figures stand at +0x82, 64 wide, in face 2,
## each row 0x12 below the last from the box's top; the [Daten] heads at +8 (0x9ff29).
const INFO_VALUE_X := 130.0
const INFO_VALUE_W := 64.0
const INFO_LINE := 18.0
## The book's harbor picture in topics.png, its scale and its place in the box (measured).
const INFO_PICTURE := Rect2(1200, 0, 400, 370)
## The mood line's distance under the last figure (measured).
const INFO_MOOD_GAP := 22.0
const INFO_PICTURE_SCALE := 0.55
const INFO_PICTURE_AT := Vector2(-6, -30)
const GOOD_FRAME := Vector2(24, 24)
## A harbor takes at most five fleets (FUN_0010c830).
const BERTHS := 5
const SHORT_PANEL := "res://assets/map/harbor_panel.png"
const SHORT_CARD_Y := 44.0

var port_id := ""
## How many objects stand at (kind, id), the object itself included.
var company := Callable()

var _name: Label
var _switch_up: TextureButton
var _switch_down: TextureButton
var _flag: TextureRect
var _status: Label
var _open_up: TextureButton
var _open_down: TextureButton
var _fee: Label
var _fee_up: TextureButton
var _fee_down: TextureButton
var _goods: Control
var _kontor: TextureButton
var _attack: TextureButton
var _yard: TextureRect
var _yard_count: Label
var _kontor_count: Label
var _view: Control
var _fort_board: Control
var _fort_port: Dictionary = {}
var _fort_world: World


var _info_box: Control
var _town_symbol: TextureButton
var _story_symbol: TextureButton
var _info_world: World
var _info_port := {}

var _short := false
var _short_panel: TextureRect
var _full_panel: Control


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	custom_minimum_size = PANEL_SIZE
	size = PANEL_SIZE
	_picture("res://assets/map/fleet_panel.png", Vector2.ZERO, PANEL_SIZE)
	_full_panel = get_child(get_child_count() - 1)
	_view = preload("res://src/view/map/fleet_view.gd").new()
	_view.position = SIGHT.position
	_view.size = SIGHT.size
	_view.picture_pressed.connect(func() -> void: enter_requested.emit(port_id))
	_view.fort_pressed.connect(func() -> void: fort_requested.emit(port_id))
	_view.fort_touched.connect(_show_fort)
	_view.mouse_exited.connect(_view._touch_fort.bind(false))
	_view.areas = true
	add_child(_view)
	_name = _field(NAME_AT)
	Style.label_font(_name, 2)
	_switch_up = _arrow(true, SWITCH_UP, "Change object", func() -> void: object_switched.emit(1))
	_switch_down = _arrow(false, SWITCH_DOWN, "Change object", func() -> void: object_switched.emit(-1))
	_flag = TextureRect.new()
	_flag.texture_filter = TEXTURE_FILTER_NEAREST
	_flag.position = FLAG_AT
	_flag.size = Vector2(FLAG_SMALL)
	_flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_flag)

	_picture("res://assets/map/harbor_card.png", CARD + BODY_AT, Vector2(208, 166))
	_status = _field(_on_card(STATUS_AT))
	_open_up = _arrow(true, CARD + STATUS_UP, "Open the harbor", func() -> void: harbor_set.emit(port_id, false))
	_open_down = _arrow(false, CARD + STATUS_DOWN, "Close the harbor", func() -> void: harbor_set.emit(port_id, true))
	var supply := _field(_on_card(SUPPLY_AT))
	GameText.keep(supply, "MAIN", "Angebot")
	supply.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var demand := _field(_on_card(DEMAND_AT))
	GameText.keep(demand, "MAIN", "Bedarf")
	demand.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_goods = Control.new()
	_goods.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_goods)

	# The kontor opens your harbor. On a harbor you do not own, the remake puts the
	# GCOMMS attack symbol (frame 11) in its place.
	_kontor = TextureButton.new()
	_kontor.texture_normal = Style.art("res://assets/map/card_kontor.png")
	_kontor.texture_filter = TEXTURE_FILTER_NEAREST
	_kontor.position = CARD + KONTOR_AT
	_kontor.size = KONTOR_SIZE
	_kontor.tooltip_text = "Enter the port"
	_kontor.focus_mode = Control.FOCUS_NONE
	_kontor.pressed.connect(func() -> void: enter_requested.emit(port_id))
	add_child(_kontor)
	_attack = TextureButton.new()
	_attack.texture_normal = Style.gcomms_icon(11, false)
	_attack.texture_hover = Style.gcomms_icon(11, true)
	_attack.texture_filter = TEXTURE_FILTER_NEAREST
	_attack.position = CARD + KONTOR_AT + (KONTOR_SIZE - Vector2(Style.GCOMMS_FRAME)) * 0.5
	_attack.size = Vector2(Style.GCOMMS_FRAME)
	_attack.tooltip_text = "Attack the fort"
	_attack.focus_mode = Control.FOCUS_NONE
	_attack.pressed.connect(func() -> void: attack_requested.emit(port_id))
	add_child(_attack)
	_yard = TextureRect.new()
	_yard.texture_filter = TEXTURE_FILTER_NEAREST
	_yard.position = CARD + YARD_AT
	_yard.size = Vector2(YARD_SIZE)
	_yard.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_yard)
	_yard_count = _field(_on_card(YARD_COUNT_AT))
	_yard_count.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_kontor_count = _field(_on_card(KONTOR_COUNT_AT))
	_kontor_count.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT

	var fee_label := _field(_on_card(FEE_LABEL_AT))
	fee_label.text = "Harbor fee"
	_fee = _field(_on_card(FEE_AT))
	_fee.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_fee_up = _arrow(true, CARD + FEE_UP, "Raise the harbor fee", func() -> void: fee_step.emit(port_id, Balance.HARBOR_FEE_STEP))
	_fee_down = _arrow(false, CARD + FEE_DOWN, "Lower the harbor fee", func() -> void: fee_step.emit(port_id, -Balance.HARBOR_FEE_STEP))
	_add_info_symbols()


## FUN_0009ea70 with a course in hand: PPANEL frame 7, the name and the card straight under it at
## +44, to look at only. The sight, the symbols and the kontor stay out; the mouse does nothing here.
func set_short(on: bool) -> void:
	if on == _short:
		return
	_short = on
	if _short_panel == null:
		_short_panel = TextureRect.new()
		_short_panel.texture = Style.art(SHORT_PANEL)
		_short_panel.texture_filter = TEXTURE_FILTER_NEAREST
		_short_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(_short_panel)
		move_child(_short_panel, 0)
	_short_panel.visible = on
	_full_panel.visible = not on
	# Seen on the real game: no pair of object arrows, and the rest are dead.
	_switch_up.visible = not on
	_switch_down.visible = not on
	_town_symbol.visible = not on
	_story_symbol.visible = not on
	var lift := Vector2(0, CARD.y - SHORT_CARD_Y) if on else Vector2.ZERO
	for child: Node in get_children():
		if child == _short_panel or child == _full_panel or not child is Control:
			continue
		var control := child as Control
		if child == _goods:
			control.position = -lift
			continue
		if not control.has_meta("home"):
			control.set_meta("home", control.position)
		var home: Vector2 = control.get_meta("home")
		if home.y >= CARD.y:
			control.position = home - lift
		elif child == _view:
			control.visible = not on
	# FUN_0009ea70's own panel has the name at +20, +29; the card's is the fleet card's place.
	_name.position = SHORT_NAME_AT if on else NAME_AT.position


func _note_info_port(world: World, for_port: String) -> void:
	_info_world = world
	_info_port = world.port_by_id(for_port)
	_info_box.visible = false
	var known := world.port_texts != "" and GameText.text(world.port_texts, str(_info_port.get("info_key", ""))) != ""
	_story_symbol.visible = not _short and (known)


func show_port(world: World, next_port_id: String, _fleet_id: String) -> void:
	_note_info_port(world, next_port_id)
	var port := world.port_by_id(next_port_id)
	if port.is_empty():
		return
	# A switch of "Grafikk" mid-game shows: the board's pictures for the look now on (Style.redress).
	Style.redress(self)
	port_id = next_port_id
	var owned := str(port.get("owner", "")) == "player"
	_name.text = str(port["name"])
	# FUN_000a3770: the pair works only when FUN_0010d1b0 finds another object at this place.
	var alone: bool = not company.is_valid() or int(company.call("port", port_id)) < 2
	_switch_up.disabled = alone
	_switch_down.disabled = alone
	for arrow: TextureButton in [_switch_up, _switch_down]:
		arrow.material = null
		if arrow.disabled:
			Style.engrave(arrow)
	# FUN_000b83c0: a country in play shows its own flag, one out of play the grey one,
	# 9 for the pirates (8 out of play), 10 for a harbor of its own people.
	var flag_frame := Balance.flag_frame(str(port.get("owner", "")))
	_flag.texture = Style.sheet_region(Balance.flag_sheet("_small"), flag_frame, FLAG_SMALL, 12)
	var berthed := 0
	for fleet in world.fleets:
		if str(fleet.get("port_id", "")) == next_port_id:
			berthed += 1
	# "PHVoll", "PHSperre", "PHOffen".
	if berthed >= BERTHS:
		_status.text = GameText.text("MAIN", "PHVoll")
	elif bool(port.get("closed", false)):
		_status.text = GameText.text("MAIN", "PHSperre")
	else:
		_status.text = GameText.text("MAIN", "PHOffen")
	for button in [_open_up, _open_down, _fee_up, _fee_down]:
		# 0xb6eee: the arrows only answer on a harbor of the player's nation.
		button.disabled = not owned or _short
		button.material = null
		if button.disabled:
			Style.engrave(button)
	_fee.text = Balance.coin(int(port.get("harbor_fee", 0)))
	_view.show_port(world, port)
	_fort_port = port if owned else {}
	_fort_world = world
	_show_fort(false)
	for child in _goods.get_children():
		_goods.remove_child(child)
		child.queue_free()
	_good_icons(world, port.get("produces", []), SUPPLY_ICONS)
	# 0xb67e0: in a port of one's own, what the town and the nation hold of each product.
	if owned:
		for index in mini((port.get("produces", []) as Array).size(), SUPPLY_ICONS.size()):
			var good_id := str(port["produces"][index])
			var held := Label.new()
			held.text = str(world.stock(port, "neutral", good_id) + world.stock(port, "player", good_id)).pad_zeros(3)
			held.position = CARD + SUPPLY_ICONS[index] + STOCK_AT
			held.mouse_filter = Control.MOUSE_FILTER_IGNORE
			Style.label(held, 14)
			_goods.add_child(held)
	_good_icons(world, port.get("demands", []), DEMAND_ICONS)
	# The building stands on every harbor's card, with the sites the player has there (FUN_000d19f0).
	var may_enter := world.may_open_harbor(port_id)
	_kontor.disabled = not may_enter
	# The picture keeps the mouse for its hints on every port; only the town's click needs entry.
	_view.enterable = may_enter
	_attack.visible = false
	var sites := 0
	var site_owners: Array = port.get("plot_owners", [])
	for index in (port.get("plots", []) as Array).size():
		if str(port["plots"][index]) != "" and index < site_owners.size() and str(site_owners[index]) == "player":
			sites += 1
	_kontor_count.text = str(sites)
	var has_yard := bool(port.get("has_shipyard", false))
	_yard.visible = has_yard
	_yard_count.visible = has_yard
	if has_yard:
		var is_ready := 0
		var work: Dictionary = port.get("yard_work", {})
		for hull in Balance.YARD_HULLS:
			if int(work.get(hull, 0)) == 1:
				is_ready += 1
		# PSECT chunk 2: frame 1 with a finished hull on the slip, frame 0 without, on every port
		# (FUN_000d1f90). The number is written only on the player's own (+0x13a, 0xb6a1c).
		_yard.texture = Style.sheet_region("res://assets/map/card_yard.png", 1 if is_ready > 0 else 0, YARD_SIZE, 2)
		_yard_count.text = str(is_ready) if is_ready > 0 and owned else ""


func _good_icons(world: World, good_ids: Array, spots: Array[Vector2]) -> void:
	for index in mini(good_ids.size(), spots.size()):
		var good_id := str(good_ids[index])
		var good: Dictionary = world.goods.get(good_id, {})
		var icon := TextureRect.new()
		icon.texture = Style.good_icon(int(good.get("frame", 0)))
		icon.texture_filter = TEXTURE_FILTER_NEAREST
		icon.position = CARD + spots[index]
		icon.size = GOOD_FRAME
		icon.tooltip_text = str(good.get("name", good_id))
		_goods.add_child(icon)


func _on_card(rect: Rect2) -> Rect2:
	return Rect2(CARD + rect.position, rect.size)


## Seen on the real game: with the mouse on the fort of an own port, the board's lower half is
## the fort board, GSECT frame 2.
func _show_fort(over: bool) -> void:
	if _fort_board == null:
		_fort_board = Control.new()
		_fort_board.position = FORT_BOARD_AT
		_fort_board.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(_fort_board)
	_fort_board.visible = over and not _fort_port.is_empty()
	if not _fort_board.visible:
		return
	for child in _fort_board.get_children():
		_fort_board.remove_child(child)
		child.queue_free()
	HoldBoard.fort(_fort_board, _fort_world, _fort_port, Vector2.ZERO)


func _picture(path: String, at: Vector2, picture_size: Vector2) -> void:
	var picture := TextureRect.new()
	picture.texture = Style.art(path)
	picture.texture_filter = TEXTURE_FILTER_NEAREST
	picture.position = at
	picture.size = picture_size
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(picture)


func _field(rect: Rect2) -> Label:
	var label := Label.new()
	label.position = rect.position
	label.size = rect.size
	label.clip_text = true
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label(label, 16)
	add_child(label)
	return label


# FUN_000b6650 gives each arrow the dull GCOMMS chunk 5 frame as its plain picture
# and the bright chunk 6 frame as its mouse-over picture. arrows.png is bright up,
# bright down, dull up, dull down.
func _arrow(up: bool, at: Vector2, tip: String, action: Callable) -> TextureButton:
	var index := 0 if up else 1
	var button := TextureButton.new()
	button.texture_normal = Style.sheet_region("res://assets/ui/arrows.png", index + 2, ARROW_FRAME, 4)
	button.texture_hover = Style.sheet_region("res://assets/ui/arrows.png", index, ARROW_FRAME, 4)
	button.texture_disabled = button.texture_normal
	button.texture_filter = TEXTURE_FILTER_NEAREST
	button.position = at
	button.size = Vector2(ARROW_FRAME)
	button.tooltip_text = tip
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(action)
	add_child(button)
	return button


func _add_info_symbols() -> void:
	# FUN_000dc6b0 restores the picture at 0x1d5f30 under the figures. Seen on the real game
	# (2026-11-09, Hamburg's card): the book's harbor picture (INFOVIEW chunk 0, the fourth, on
	# parchment) at 0.55 of its size, its corner 6 left of and 30 above the box's, clipped to it.
	_info_box = Control.new()
	_info_box.clip_contents = true
	_info_box.position = INFO_BOX.position
	_info_box.size = INFO_BOX.size
	_info_box.visible = false
	_info_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var backing := TextureRect.new()
	var region := AtlasTexture.new()
	region.atlas = Style.art("res://assets/info/topics.png")
	region.region = INFO_PICTURE
	backing.texture = region
	backing.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	backing.stretch_mode = TextureRect.STRETCH_SCALE
	backing.position = INFO_PICTURE_AT
	backing.size = INFO_PICTURE.size * INFO_PICTURE_SCALE
	backing.mouse_filter = Control.MOUSE_FILTER_IGNORE
	backing.set_meta("backing", true)
	_info_box.add_child(backing)
	add_child(_info_box)
	_town_symbol = _info_symbol(TOWN_SYMBOL, SYMBOL_ROW, _show_town_figures)
	_story_symbol = _info_symbol(STORY_SYMBOL, SYMBOL_ROW + Vector2(SYMBOL_STEP, 0), _show_story)


func _info_symbol(frame: int, at: Vector2, on_enter: Callable) -> TextureButton:
	var symbol := TextureButton.new()
	symbol.texture_normal = Style.pcomms_icon(frame, false)
	symbol.texture_hover = Style.pcomms_icon(frame, true)
	symbol.position = at
	symbol.mouse_entered.connect(on_enter)
	symbol.mouse_exited.connect(func() -> void: _info_box.visible = false)
	add_child(symbol)
	return symbol


func _clear_info_box() -> void:
	for child in _info_box.get_children():
		if child.has_meta("backing"):
			continue
		_info_box.remove_child(child)
		child.queue_free()
	_info_box.visible = true


func _info_text(text: String, at: Vector2, width: float) -> Label:
	var line := Label.new()
	line.text = text
	line.position = at
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label(line, 14)
	line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	line.custom_minimum_size = Vector2(width, INFO_LINE)
	line.size = Vector2(width, INFO_LINE)
	_info_box.add_child(line)
	return line


func _show_town_figures() -> void:
	_clear_info_box()
	var heads := GameText.text("WELTINFO", "Daten").replace("\n", " ").split(":", false)
	var values := [
		"%d" % int(_info_port.get("population", 0)),
		"%d %%" % _info_world.spare_workforce(_info_port),
		"%d %%" % _info_world.town_productivity(_info_port),
		# FUN_000d9ab0, as the book's page: a quarter of the people by TimeFact, with the coin (seen on
		# the real game, 2026-11-09: Hamburg's 15091 people, 1886 on Østersjøen).
		# "%ld" and the coin, no thousands point (the book's page has one).
		"%d$" % Balance.timed(int(_info_port.get("population", 0)) >> 2),
	]
	for row in values.size():
		var head := str(heads[row]).strip_edges() + ":" if row < heads.size() else ""
		_info_text(head, Vector2(8, row * INFO_LINE), INFO_VALUE_X - 8)
		# Seen on the real game: the figures stand right in their fields.
		var figure := _info_text(values[row], Vector2(INFO_VALUE_X, row * INFO_LINE), INFO_VALUE_W)
		Style.label_font(figure, 2)
		figure.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	# FUN_000adf00 (from 0xa00cf): a line on the people's mood by the unrest FUN_0012c790, under 6
	# [sehr gluecklich], 12 [gluecklich], 18 [zufrieden], 24 [unzufrieden], 28 [sehr unzufrieden],
	# else [aufstaendisch]; seen 22 pixels under the last row.
	var unrest := _info_world.port_unrest(_info_port)
	var mood := "aufstaendisch"
	for step in [[6, "sehr gluecklich"], [12, "gluecklich"], [18, "zufrieden"], [24, "unzufrieden"], [28, "sehr unzufrieden"]]:
		if unrest < int(step[0]):
			mood = str(step[1])
			break
	_info_text(GameText.text("MAIN", mood), Vector2(8, 3 * INFO_LINE + INFO_MOOD_GAP), INFO_BOX.size.x - 16)


func _show_story() -> void:
	_clear_info_box()
	_info_text(GameText.text(_info_world.port_texts, str(_info_port.get("info_key", ""))), Vector2(8, 8), INFO_BOX.size.x - 16)

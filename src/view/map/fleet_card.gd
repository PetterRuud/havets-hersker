extends Control

## The Flottentafel, FUN_000a55b0: PPANEL frame 5 (234 x 398) at map x 368 for a fleet on the
## left half of the map, else 48, and y 74. The sight window (175 x 105) is at +25, +58, and a
## click in it opens the transfer. The symbols sit on the row at y 174 from x 18: RouteSetzen
## (PCOMMS 11), Ankern (10) or InHafen (16) 40 on, Ausguck (9), Angriff (8). See notes/ghidra/screens.md
## "The chart".

signal route_pressed
signal anchor_pressed
signal enter_pressed
signal view_pressed
signal harbor_pressed
## The town of the player's harbor in the view (FleetView.town_pressed).
signal town_pressed(port_id: String)
signal kontor_pressed
signal task_stepped(delta: int)
signal switch_pressed(step: int)
signal attack_pressed
signal name_changed(fleet_name: String)

var _mission: TextureRect
## 0xa4fbc (FUN_0009d400): the object is lit and takes a click only with the fleet berthed. Seen
## in DOSBox 2026-11-17 at Shannon: greyed while the fleet lay off the harbor, lit once it docked.
var _mission_lit := false

const PANEL_SIZE := Vector2(234, 398)
const PANEL_LEFT := 48.0
const PANEL_RIGHT := 368.0
const PANEL_TOP := 74.0
## FUN_000a3770: the name at +0xe, +0x1f, and the fleet arrows, GCOMMS chunk 5 frames 12 and 13,
## at +0xa6, +0x1f and 11 lower.
## The remake's own: the name stands 3 lower than the original's +0x1f, by eye (2026-11-09).
const NAME_AT := Rect2(14, 34, 148, 24)
const SWITCH_AT := Vector2(166, 31)
const SWITCH_SIZE := Vector2(17, 11)
const FRAME_LOOKOUT := 9
const FRAME_ATTACK := 8
const FLAG_AT := Vector2(187, 35)
const SIGHT := Rect2(25, 58, 175, 105)
const ROW := Vector2(18, 174)
const ROW_STEP := 40.0
# 0xa59b2: FUN_000b17c0, the order plank, the hold and the gauges, at +0xca; full for an own fleet.
const HOLD_AT := Vector2(0, 0xca)
const ARROW_FRAME := Vector2i(17, 11)
const FRAME_ROUTE := 11
const FRAME_ANCHOR := 10
const FRAME_ENTER := 16

var fleet_id := ""
var near_port := ""
var _name: Label
## The board's own name, which the hovered harbor's stands in for.
var _board_name := ""
var _flag: TextureRect
var _route: TextureButton
var _stop: TextureButton
var _hold: Control
var _lookout: TextureButton
var _attack: TextureButton
## What the lookout sees (FUN_0010de50) and which one is shown.
var sighted: Array = []
var sight_index := 0
## The board's own fleet and world, for the view the lookout draws again.
var _world: World
var _own_fleet: Dictionary = {}
var foreign := false
var view: Control
var _arrows: Array[TextureButton] = []
## How many objects stand at (kind, id), the object itself included.
var company := Callable()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	size = PANEL_SIZE
	var panel := TextureRect.new()
	panel.texture = Style.art("res://assets/map/fleet_panel.png")
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(panel)
	view = preload("res://src/view/map/fleet_view.gd").new()
	view.position = SIGHT.position
	add_child(view)
	view.size = SIGHT.size
	view.ship_pressed.connect(func() -> void: view_pressed.emit())
	view.picture_pressed.connect(func() -> void: harbor_pressed.emit())
	view.town_pressed.connect(func(port_id: String) -> void: town_pressed.emit(port_id))
	# Seen in DOSBox 2026-11-17: the name shows the harbor's while the mouse is on its fort or town.
	view.harbor_hovered.connect(func(port_id: String) -> void:
		var port: Dictionary = _world.port_by_id(port_id) if _world != null and port_id != "" else {}
		_name.text = str(port.get("name", "")) if not port.is_empty() else _board_name)
	_name = Label.new()
	_name.position = NAME_AT.position
	_name.size = NAME_AT.size
	_name.clip_text = true
	_name.mouse_filter = Control.MOUSE_FILTER_STOP
	GameText.keep(_name, "MOUSE", "Flottenname", "tooltip_text")
	_name.gui_input.connect(_on_name_input)
	Style.label_font(_name, 2)
	add_child(_name)
	for step in [-1, 1]:
		var arrow := TextureButton.new()
		var art := AtlasTexture.new()
		art.atlas = Style.art("res://assets/menu/sound_arrows.png")
		art.region = Rect2(Vector2(0.0 if step < 0 else SWITCH_SIZE.x, 0), SWITCH_SIZE)
		arrow.texture_normal = art
		arrow.texture_hover = Style.sheet_region("res://assets/ui/arrows.png", 0 if step < 0 else 1, Vector2i(SWITCH_SIZE), 4)
		arrow.position = SWITCH_AT + Vector2(0, 0 if step < 0 else 11)
		arrow.tooltip_text = "Change object"
		arrow.pressed.connect(func() -> void: switch_pressed.emit(step))
		add_child(arrow)
		_arrows.append(arrow)
	_flag = TextureRect.new()
	_flag.position = FLAG_AT
	_flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_flag)
	_route = _symbol(FRAME_ROUTE, ROW, "Set the route", func() -> void: route_pressed.emit())
	_stop = _symbol(FRAME_ANCHOR, ROW + Vector2(ROW_STEP, 0), "Drop anchor", _on_stop)
	_lookout = _symbol(FRAME_LOOKOUT, ROW + Vector2(ROW_STEP * 2, 0), "Lookout", _on_lookout)
	# 0xf4cf0: event 7, the right click, steps back (0xf4d65, 0x9b220). Game._input leaves a right
	# click on the lit lookout to it (lookout_takes) rather than opening the book.
	_lookout.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
			_on_lookout_back()
			_lookout.accept_event())
	_attack = _symbol(FRAME_ATTACK, ROW + Vector2(ROW_STEP * 3, 0), "Attack", func() -> void: attack_pressed.emit())
	# 0xa4a92: the mission's object (GGOODS) at +0x9e on the row, for a fleet lying in the harbor
	# where it waits (FUN_00088770).
	_mission = TextureRect.new()
	_mission.texture = Style.object_icon(0)
	_mission.position = ROW + Vector2(0x9e, 0)
	_mission.mouse_filter = Control.MOUSE_FILTER_STOP
	_mission.visible = false
	# 0xa64cb: a click on the symbol opens the kontor for a fleet in port (0xa2bb0).
	_mission.gui_input.connect(func(event: InputEvent) -> void:
		if _mission_lit and event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			kontor_pressed.emit())
	add_child(_mission)
	_hold = Control.new()
	_hold.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_hold)


func _symbol(frame: int, at: Vector2, tip: String, action: Callable) -> TextureButton:
	var button := TextureButton.new()
	button.texture_normal = Style.pcomms_icon(frame, false)
	button.texture_hover = Style.pcomms_icon(frame, true)
	button.position = at
	button.tooltip_text = tip
	button.pressed.connect(action)
	add_child(button)
	return button


## 0xa3010: the lookout steps through what is in sight (FUN_0010de50, FUN_0010e030), the fleet
## itself left out. FUN_0010d710 counts the same objects with no owner test, so the player's own
## harbor counts; the symbol is lit only above one (0xa508b). Seen in DOSBox 2026-11-17: a brig
## leaving London with only London in sight has the lookout grey.
## 0xf4cf0: the symbol clicks (0xf4cfd) as it steps.
func _on_lookout() -> void:
	if sighted.size() < 2:
		return
	Voices.ui()
	sight_index = (sight_index + 1) % sighted.size()
	_show_sight()


## 0xf4d60..0xf4dc6: the right click clicks (0xf4d65) and steps back through what is in sight
## (0x9b220: the object before in 0x9adc0's round that 0x9ac00 puts on the fleet's point), the
## same objects the left click steps through forward (0x9b180).
func _on_lookout_back() -> void:
	if sighted.size() < 2 or _lookout.disabled:
		return
	Voices.ui()
	sight_index = posmod(sight_index - 1, sighted.size())
	_show_sight()


## A right click at `at` (the viewport's own, as Game._input has it) falls on the lit lookout,
## which takes it.
func lookout_takes(at: Vector2) -> bool:
	return is_visible_in_tree() and not foreign and _lookout.visible and not _lookout.disabled \
		and _lookout.get_global_rect().has_point(at)


## 1.3 0xf7de0: the card up turns its lookout to the object given (the news's second object), when
## that is in sight and not shown already; the view is drawn again (0xf28e0, 0xf5db0, 0xf69c0).
## `seen` is {} for the first thing in sight (0x9b0d0), or {"fleet": id} or {"port": id}.
func look_at(seen: Dictionary) -> void:
	if foreign or sighted.is_empty():
		return
	var index := 0
	if not seen.is_empty():
		index = -1
		for at in sighted.size():
			var item: Dictionary = sighted[at]
			if seen.has("fleet") and item.has("fleet") and str(item["fleet"].get("id", "")) == str(seen["fleet"]):
				index = at
			elif seen.has("port") and item.has("port") and str(item["port"].get("id", "")) == str(seen["port"]):
				index = at
			if index >= 0:
				break
	if index < 0 or index == sight_index:
		return
	sight_index = index
	_show_sight()


## What the lookout shows now, or {} with nothing in sight.
func sight() -> Dictionary:
	return sighted[sight_index] if sight_index < sighted.size() else {}


func _show_sight() -> void:
	# 0xa3010 and FUN_000a0370: what the lookout shows is the view's second object, and a fleet
	# there stands small in the distance beside the board's own (0xa458a); a harbor gives the
	# scene 2 pan. Far ships only when both fleets are at sea (0xa458a): in a berth or at the
	# gate the other fleet in the harbor pan sat almost behind this one.
	view.far_ships = []
	var seen := sight()
	if _world != null and not _own_fleet.is_empty() and not sighted.is_empty():
		view.show_view(_world, _own_fleet, seen.get("port", {}) as Dictionary)
	if _world != null and seen.has("fleet"):
		var other: Dictionary = seen["fleet"]
		if str(_own_fleet.get("port_id", "")) == "" and str(other.get("port_id", "")) == "":
			view.show_far(_world, other)
	view.queue_redraw()
	_switch(_lookout, sighted.size() > 1)
	_switch(_attack, bool(seen.get("hostile", false)))


## The row keeps its symbols; one with nothing to do is cut into the wood.
## FUN_000a3770: the pair works only when FUN_0010d1b0 finds another object at this place.
func _light_arrows() -> void:
	var alone: bool = not company.is_valid() or int(company.call("fleet", fleet_id)) < 2
	for arrow in _arrows:
		arrow.disabled = alone
		arrow.material = null
		if alone:
			Style.engrave(arrow)


func _switch(symbol: TextureButton, on: bool) -> void:
	symbol.visible = true
	symbol.disabled = not on
	symbol.texture_disabled = symbol.texture_normal
	if on:
		symbol.material = null
	else:
		Style.engrave(symbol)


func _fill_hold(world: World, fleet: Dictionary, own: bool) -> void:
	for child in _hold.get_children():
		_hold.remove_child(child)
		child.queue_free()
	var art := TextureRect.new()
	# GSECT frame 0 for an own fleet, on the real game too; frame 1 is a foreign fleet's bare hull.
	art.texture = Style.art("res://assets/map/fleet_hold_own.png" if own else "res://assets/map/fleet_hold.png")
	art.texture_filter = TEXTURE_FILTER_NEAREST
	art.position = HOLD_AT
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hold.add_child(art)
	HoldBoard.fill(_hold, world, fleet, HOLD_AT, own)
	if own:
		_hold.add_child(_task_arrow(true))
		_hold.add_child(_task_arrow(false))


func _task_arrow(up: bool) -> TextureButton:
	var index := 0 if up else 1
	var button := TextureButton.new()
	button.texture_normal = Style.sheet_region("res://assets/ui/arrows.png", index + 2, ARROW_FRAME, 4)
	button.texture_hover = Style.sheet_region("res://assets/ui/arrows.png", index, ARROW_FRAME, 4)
	button.texture_filter = TEXTURE_FILTER_NEAREST
	button.position = HOLD_AT + (HoldBoard.Harbor.TASK_UP if up else HoldBoard.Harbor.TASK_DOWN)
	button.size = Vector2(ARROW_FRAME)
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(task_stepped.emit.bind(1 if up else -1))
	return button


## A left click on the name edits it: the callback 0xf2be0 takes event 6, the single left click
## (0xf2be4). Handbook 2, 3.7 says a double click; the binary wins (owner's choice, #3).
func _on_name_input(event: InputEvent) -> void:
	if not (event is InputEventMouseButton) or not event.pressed or event.button_index != MOUSE_BUTTON_LEFT:
		return
	# 0xf2bf1: only the player's own fleet (the card's object's owner 0x383f2e against 0x1a6c08).
	if foreign:
		return
	# 0xf2bf9: the own fleet's name clicks as the rename opens (0x6f760), and the name box 0x6f570
	# (NameField) again as it closes: a click (0x6f617) or Return (0x6f633) takes the name, Escape
	# (0x6f649) keeps it. Escape is taken by the field and does not go on to close the card (the
	# remake's own, as the bar's name field is).
	# The prize fleet clicks too, and 0x6f760 opens nothing for it (0x6f799).
	Voices.ui()
	if _world != null and fleet_id == _world.prize_fleet_id:
		return
	NameField.open(self, Rect2(NAME_AT.position, NAME_AT.size + Vector2(0, 8)),
		NameField.start_text(_board_name, _own_fleet.has("name_said")), Style.line_edit, _name,
		func(text: Variant) -> void:
			if text != null:
				name_changed.emit(str(text)))


## The name as the world now has it, after a rename (taken or refused).
func name_shown(shown_name: String) -> void:
	_name.text = shown_name
	_board_name = shown_name


func _on_stop() -> void:
	if near_port != "":
		enter_pressed.emit()
	else:
		anchor_pressed.emit()


## FUN_000a4a50 with no own fleet (0xa4a98): the board of a foreign fleet has the name, the
## flag and the view, and no symbols.
func show_foreign(world: World, id: String, owner_key: String, fleet: Dictionary) -> void:
	# A switch of "Grafikk" mid-game shows: the board's pictures for the look now on (Style.redress).
	Style.redress(self)
	_mission.visible = false
	fleet_id = id
	foreign = true
	view.show_view(world, fleet)
	_name.text = str(fleet.get("name", "Fleet"))
	_board_name = _name.text
	_flag.texture = Style.sheet_region(Balance.flag_sheet("_small"), Balance.fleet_flag_frame(owner_key, fleet), Vector2i(20, 15), 12)
	for control in [_route, _stop, _lookout, _attack]:
		control.visible = false
	# FUN_000a3770 keeps the pair on a foreign board as well.
	for arrow in _arrows:
		arrow.visible = true
	_light_arrows()
	view.clickable = false
	sighted = []
	_fill_hold(world, fleet, false)


## FUN_000a55b0's refresh: the symbol beside the route is InHafen near a port the fleet is
## not in, else Ankern.
func show_fleet(world: World, id: String) -> void:
	# FUN_000a55b0 (1.3 0xf7060) picks the lookout's choice only as the board opens; while it stays
	# open on this fleet the choice holds, as FUN_000a0370 (1.3 0xf28e0) never resets it.
	var kept: Dictionary = sight() if visible and not foreign and fleet_id == id else {}
	# A switch of "Grafikk" mid-game shows: the board's pictures for the look now on (Style.redress).
	Style.redress(self)
	fleet_id = id
	foreign = false
	_route.visible = true
	view.clickable = true
	for arrow in _arrows:
		arrow.visible = true
	_light_arrows()
	var fleet := world.fleet_by_id(id)
	_world = world
	_own_fleet = fleet
	view.show_view(world, fleet)
	_name.text = str(fleet.get("name", "Fleet"))
	_board_name = _name.text
	_flag.texture = Style.sheet_region(Balance.flag_sheet("_small"), Balance.flag_frame("player"), Vector2i(20, 15), 12)
	# 1.3 0xf6c59: RouteSetzen is greyed for a lone escort ship in port (Missions.lone_escort).
	_route.disabled = Missions.lone_escort(fleet)
	if _route.disabled:
		Style.engrave(_route)
	else:
		_route.material = null
	near_port = world.port_near_fleet(fleet)
	if bool(fleet.get("at_gate", false)):
		near_port = str(fleet.get("port_id", ""))
	# 0xa4a92: the object shows for a fleet on the start harbor's point, docked or not.
	_mission.visible = world.missions.waiting_at(str(fleet.get("port_id", ""))) and world.missions.object_frame() > 0
	_mission_lit = _mission.visible and not bool(fleet.get("at_gate", false))
	if _mission.visible:
		_mission.texture = Style.object_icon(world.missions.object_frame())
		_mission.tooltip_text = world.missions.pickup_label() if _mission_lit else ""
		_mission.material = null
		if not _mission_lit:
			Style.engrave(_mission)
	var frame := FRAME_ENTER if near_port != "" else FRAME_ANCHOR
	_stop.texture_normal = Style.pcomms_icon(frame, false)
	_stop.texture_hover = Style.pcomms_icon(frame, true)
	_stop.tooltip_text = "Enter the harbor" if near_port != "" else "Drop anchor"
	# In port the anchor stays, greyed, as on the real board; at sea too while the fleet has no
	# course to drop (seen on the real game, 2026-11-09: greyed on a fleet that had reached its
	# point, lit again once it had a route).
	var in_port := str(fleet.get("port_id", "")) != ""
	var course := (fleet.get("lane", []) as Array).size() >= 2 or not ((fleet.get("order", {}) as Dictionary).get("points", []) as Array).is_empty() or str(fleet.get("dest_id", "")) != ""
	var lying := near_port == "" and (in_port or not course)
	_stop.visible = true
	_stop.disabled = lying
	if lying:
		Style.engrave(_stop)
	else:
		_stop.material = null
	_fill_hold(world, fleet, true)
	sighted = world.in_sight(fleet)
	sight_index = 0
	if not kept.is_empty():
		for index in sighted.size():
			if is_same(sighted[index].get("fleet"), kept.get("fleet")) and is_same(sighted[index].get("port"), kept.get("port")):
				sight_index = index
	_show_sight()

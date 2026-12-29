extends Control

## FUN_000a3a90, the view on the Flottentafel, 175 x 105. PPANS (526 wide) by the weather, panned
## by the scene (FUN_000a0370): 0 open sea, 200 by the coast, 265 with a harbor in sight, 351 in
## port. On it PHARBS at pan x 394, y 5 and PFORTS at 368, 15. FUN_000a4210 sets PSHIPS chunk 2
## in two rows; the rose (PROSE) at +151, +80 shows the wind at sea.

signal ship_pressed
## A click on the picture and not on a ship.
signal picture_pressed
## The mouse went onto or off the fort (widget 0x1ce194).
signal fort_touched(over: bool)
## On a port's board, a click on its fort (1.3 widget 0x37bcc4, handler 0xf2d70, event 6). It goes
## into the harbor as the town does, but with the harbor build's flag 1 (Game._enter_from_board).
signal fort_pressed
## On a fleet's board, a click on the town of the harbor in view (0x1ce290's handler 0xa1660,
## event 6); Game lets it in when World.may_open_harbor allows it.
signal town_pressed(port_id: String)
## The harbor whose fort or town widget is under the mouse on a fleet's board, or "" (seen in
## DOSBox 2026-11-17: the board's name shows the harbor's while the mouse is on either).
signal harbor_hovered(port_id: String)

const SIZE := Vector2(175, 105)
## True on a port's board, where the picture has its town and fort areas.
var areas := false
## On a port's board: whether a click on the town goes in (World.may_open_harbor), and whether
## the port is the player's own, which gives the town its hint.
var enterable := true
var own_port := false
## On a fleet's board, the harbor in view (0x1d63cc, scene 2 or 3), or "".
var shown_port := ""
var _hovered_harbor := ""
var _on_fort := false
const PANS := [0, 200, 265, 351]
const HARBOR_AT := Vector2(394, 5)
const HARBOR := Vector2(125, 53)
## The towns and forts of "Grafikk: ny" (tools/comfyui/map_markers/make_view.py) bring the woods and the
## shadows that change with them, so their cells are larger than PHARBS' and PFORTS': the town's is the
## window's whole land at the harbor's pan. The widgets below stay the original's.
const HARBOR_NY := Rect2(351, 0, 175, 72)
const FORT_NY := Rect2(360, 9, 64, 46)
## How light the land lies in the storm there (make_view.py's STORM, in its picture already); the
## original's is as light as on a fair day.
const STORM_NY := Color(0.70, 0.71, 0.76)
# 1.3 0xf62e4..0xf631d (1.0 0xa4807): the town widget 0x1ce290, 115 x 34 at the view + (0x37, 5),
# which is picture (406, 5) at the harbor's pan.
const TOWN_AT := Vector2(406, 5)
const TOWN := Vector2(115, 34)
const FORT_AT := Vector2(368, 15)
const FORT := Vector2(46, 30)
const SHIP := Vector2(34, 22)
## Where the new look's ships ("Grafikk: ny", make_view_sheets.py) are drawn about an original's cell: with
## room for their reflection, their wake and a lit one's glow. The ship widgets stay the original's.
const SHIP_NY := Rect2(-5, -3, 44, 28)
const FAR_SHIP_NY := Rect2(-3, -2, 27, 17)
const ROSE_AT := Vector2(151, 80)
const ROSE := Vector2(24, 24)

var scene := 0
var weather := 0
var harbor_frame := -1
var fort_frame := Vector2i(-1, -1)
var rose_frame := -1
var sight_frame := -1
var ships: Array[int] = []
## The slot of each ship (FUN_000d5320), which is its place on the water.
var slots: Array[int] = []
## Each ship is a Flottentransfer widget (0xa2440), lit under the mouse. Only an own fleet's.
var clickable := true
var _lit := -1
var _pans: Texture2D = Style.art("res://assets/map/pans.png")
var _harbors: Texture2D = Style.art("res://assets/map/harbors.png")
var _sights: Texture2D = Style.art("res://assets/map/sights.png")
var _forts: Texture2D = Style.art("res://assets/map/forts.png")
var _ship_art: Texture2D = Style.art("res://assets/map/view_ships.png")
var _ship_lit: Texture2D = Style.art("res://assets/map/view_ships_lit.png")
var _far_art: Texture2D = Style.art("res://assets/map/view_far_ships.png")
## Where on the panorama the towns of the sheet now in use are drawn.
var harbor_place := Rect2(HARBOR_AT, HARBOR)
## The same for the forts, and the colour the storm gives both.
var fort_place := Rect2(FORT_AT, FORT)
var storm_light := Color.WHITE
## The second object's ships, when it is a fleet (0x1d63d4): hull by slot, or -1.
var far_ships: Array = []
## The cells of the ship sheets now in use, about the original's.
var ship_cell := Rect2(Vector2.ZERO, SHIP)
var far_ship_cell := Rect2(Vector2.ZERO, FAR_SHIP)
const FAR_SHIP := Vector2(21, 13)
var _rose: Texture2D = Style.art("res://assets/map/view_rose.png")
## 0xf5b81..0xf5c83: in a storm (the storm option and a local wind of 14 or more) at a fleet with no
## harbor on its cell (0x9a800), three GANIM chunk 1 bolts at the view's (10, 0), (60, 0) and
## (110, 0), with the chart's thunder (slot 10).
const BOLT := Vector2(16, 24)
const BOLTS_AT: Array[Vector2] = [Vector2(10, 0), Vector2(60, 0), Vector2(110, 0)]
var bolts: StormBolts
## 0xf5c97..0xf5cec: with no storm at a fleet (or on a port's board), when the board has a harbor
## ([0x383f34]: the port, a berthed fleet's harbor, or a second object that is a port), three birds
## (0xcda00, colour 0x16) in boxes at the view's x 8..0x32, 0x39..0x64 and 0x6b..0x96, y 2..0xa.
const LOOKOUT_BIRDS: Array[Rect2i] = [Rect2i(8, 2, 0x32 - 8, 0xa - 2), Rect2i(0x39, 2, 0x64 - 0x39, 0xa - 2), Rect2i(0x6b, 2, 0x96 - 0x6b, 0xa - 2)]
var birds: PixelBirds
## What the lookout's sounds go by (Game._ambience, WeatherSounds "lookout"), taken when the view
## is shown as 0xf5db0 takes it when the board opens: the object, port or fleet, its pixel x on
## the map (0x99a10: a port's cell centre, a fleet's point), the local wind there, and for a fleet
## whether a harbor is on its cell.
var sound_place: Dictionary = {}


## The pictures fetched again for the look now on, as each show_ call opens the view ("Grafikk" may
## have been switched since the board was made; art() keeps them, so this costs nothing).
func _fetch_art() -> void:
	_pans = Style.art("res://assets/map/pans.png")
	_harbors = Style.art("res://assets/map/harbors.png")
	harbor_place = HARBOR_NY if Style.redrawn("res://assets/map/harbors.png") else Rect2(HARBOR_AT, HARBOR)
	fort_place = FORT_NY if Style.redrawn("res://assets/map/forts.png") else Rect2(FORT_AT, FORT)
	storm_light = STORM_NY if Style.redrawn("res://assets/map/pans.png") else Color.WHITE
	_sights = Style.art("res://assets/map/sights.png")
	_forts = Style.art("res://assets/map/forts.png")
	_ship_art = Style.art("res://assets/map/view_ships.png")
	_ship_lit = Style.art("res://assets/map/view_ships_lit.png")
	_far_art = Style.art("res://assets/map/view_far_ships.png")
	ship_cell = SHIP_NY if Style.redrawn("res://assets/map/view_ships.png") else Rect2(Vector2.ZERO, SHIP)
	far_ship_cell = FAR_SHIP_NY if Style.redrawn("res://assets/map/view_far_ships.png") else Rect2(Vector2.ZERO, FAR_SHIP)
	_rose = Style.art("res://assets/map/view_rose.png")
	bolts.art = Style.art("res://assets/map/view_bolts.png")


func _init() -> void:
	size = SIZE
	clip_contents = true
	mouse_filter = Control.MOUSE_FILTER_STOP
	bolts = StormBolts.new()
	bolts.size = SIZE
	bolts.setup(Style.art("res://assets/map/view_bolts.png"), BOLT, 4, BOLTS_AT)
	add_child(bolts)
	birds = PixelBirds.new()
	birds.size = SIZE
	birds.setup(LOOKOUT_BIRDS)
	add_child(birds)


## The harbor's own picture on its board: the bay with the town and fort, or for a foreign
## harbor no own fleet stands at, PSIGHT by town kind through the spyglass (0xa3b98).
## 0xa3cc5 (1.3 0xf5845..0xf58c6): the pan's storm row above 13 and its calm row below 2, both only
## with the storm option (from level 2, 0x1a74ad); without it the sea is always the breeze's
## (read 2026-12-18; the remake had shown the storm and the calm at every level).
static func sea_weather(world: World, wind: Vector2i) -> int:
	if world.difficulty < Balance.STORM_LEVEL:
		return 0
	return 1 if wind.y > 13 else (2 if wind.y < 2 else 0)


func show_port(world: World, port: Dictionary) -> void:
	_fetch_art()
	# 0x999a0, 0x138a0: a port's point is its cell (+0x15e, +0x15f) x 8 + 4 (0x996a0), the
	# remake's "map". Its "water" pixel lies in the same cell on every map.
	var at := Vector2(port.get("map", Vector2.ZERO))
	weather = sea_weather(world, world.local_wind(at))
	scene = 3
	sound_place = {"key": "port:%s" % str(port.get("id", "")), "port": true, "x": floori(at.x / world.sea_cell) * world.sea_cell + world.sea_cell / 2, "wind": world.local_wind(at).y}
	bolts.set_running(false)
	# A port's board always has its harbor, and the storm test is for a fleet (0xf5bbb..0xf5bd5).
	birds.set_running(true)
	rose_frame = -1
	ships.clear()
	clickable = false
	sight_frame = -1
	var ours := str(port.get("owner", "")) == "player"
	own_port = ours
	for fleet in world.fleets:
		ours = ours or str(fleet.get("port_id", "")) == str(port["id"])
	if not ours:
		sight_frame = clampi(int(port.get("town", 0)) / 10, 0, 6)
	harbor_frame = Balance.harbor_stage(int(port.get("town_level", 0))) - 1
	fort_frame = Vector2i(-1, -1)
	if BattleSim.fort_stands(port):
		var damage := int(port.get("fort_damage", 0))
		var step := 5
		for index in 5:
			if damage < [20, 35, 50, 65, 80][index]:
				step = index
				break
		fort_frame = Vector2i(clampi((int(port.get("fort_level", 0)) + 1) >> 1, 1, 7) - 1, step)
	queue_redraw()


## `seen_port` is the harbor the lookout shows.
func show_view(world: World, fleet: Dictionary, seen_port: Dictionary = {}) -> void:
	_fetch_art()
	sight_frame = -1
	shown_port = ""
	far_ships = []
	var at := world.fleet_position(fleet)
	var wind := world.local_wind(at)
	weather = sea_weather(world, wind)
	var berth := str(fleet.get("port_id", ""))
	var port: Dictionary = {}
	if berth != "":
		scene = 3
		port = world.port_by_id(berth)
	else:
		var near := str(seen_port["id"]) if not seen_port.is_empty() else world.port_near_fleet(fleet)
		if near != "":
			scene = 2
			port = world.port_by_id(near)
		else:
			scene = 1 if world.at_treasure(at) else 0
	harbor_frame = -1
	fort_frame = Vector2i(-1, -1)
	if not port.is_empty():
		# 0xa4919..0xa497d: with a harbor in view the board has the fort widget, and the town's
		# when the harbor is the player's.
		shown_port = str(port["id"])
		own_port = str(port.get("owner", "")) == "player"
		harbor_frame = Balance.harbor_stage(int(port.get("town_level", 0))) - 1
		if BattleSim.fort_stands(port):
			var damage := int(port.get("fort_damage", 0))
			var step := 5
			for index in 5:
				if damage < [20, 35, 50, 65, 80][index]:
					step = index
					break
			fort_frame = Vector2i(clampi((int(port.get("fort_level", 0)) + 1) >> 1, 1, 7) - 1, step)
	sound_place = {"key": "fleet:%s" % str(fleet.get("id", "")), "port": false, "x": world.point_of(fleet).x, "wind": wind.y, "harbor": world.harbor_on_cell(fleet)}
	bolts.set_running(WeatherSounds.thunder("lookout", wind.y, world.difficulty, sound_place))
	# In a storm a fleet's board has the bolts, or nothing with a harbor on its cell (0xf5bef).
	birds.set_running(shown_port != "" and not WeatherSounds.storm(wind.y, world.difficulty))
	# 0xf5a98..0xf5b25: the rose's frame 0, no wind, in a calm with the storm option; else by direction.
	var calm := world.difficulty >= Balance.STORM_LEVEL and wind.y < 2
	rose_frame = (0 if calm else clampi(wind.x, 0, 7) + 1) if berth == "" or bool(fleet.get("at_gate", false)) else -1
	ships.clear()
	slots = World.ship_slots(fleet)
	for ship in fleet.get("ships", []):
		ships.append(maxi(0, Balance.YARD_HULLS.find(str(ship.get("type", "")))))
	queue_redraw()


## 0xa458a: the second fleet in the distance, PSHIPS chunk 0 frame 4 - hull, five to a row 24 apart
## from (0x2e, 0x17), the second row from 0x3a; every other place 2 lower.
func show_far(_world: World, other: Dictionary) -> void:
	_fetch_art()
	far_ships = []
	var slots_of := World.ship_slots(other)
	for slot in 10:
		far_ships.append(-1)
	for index in (other.get("ships", []) as Array).size():
		var slot: int = slots_of[index]
		if slot >= 0 and slot < 10:
			far_ships[slot] = maxi(0, Balance.YARD_HULLS.find(str(other["ships"][index].get("type", ""))))
	queue_redraw()


static func far_place(slot: int) -> Vector2:
	var low := slot / 5 != 0
	# Each record the loop passes adds 2 to the base 0x17 (0xa4670), as the near ships' rows slope.
	return Vector2((0x3a if low else 0x2e) + 24.0 * (slot % 5), 0x17 + 2.0 * slot + 2.0 * ((slot + 1) % 2 if low else slot % 2))


## 0xa4445: five to a row, 26 apart, the second row 12 further in; odd places sit a little lower.
## The rows slope down to the right: each record the loop passes adds 3 to the first row's 56 and 1
## to the second row's 70 (0xa4513, 0xa4516), so place 2 stands at 62 (seen on the real game).
static func ship_place(slot: int) -> Vector2:
	var low := slot / 5 != 0
	var x := (16.0 if low else 4.0) + 26.0 * (slot % 5)
	var y := (70.0 + slot + 2.0 * (slot % 2)) if low else (56.0 + 3.0 * slot + 3.0 * (slot % 2))
	return Vector2(x, y)


func ship_at(point: Vector2) -> int:
	if not clickable:
		return -1
	for slot in range(9, -1, -1):
		var index := slots.find(slot)
		if index >= 0 and Rect2(ship_place(slot), SHIP).has_point(point):
			return index
	return -1


## FUN_000a48e0: on a port's own board the picture has two widgets, the town (Hafenoberflaeche)
## and the fort (Festung), the size of what is drawn. Both enter the harbor (1.3 0xf38b0 and
## 0xf2d70, seen on the real game 2026-12-20); the water does nothing.
func at_fort(point: Vector2) -> bool:
	return fort_frame.x >= 0 and Rect2(FORT_AT - Vector2(float(PANS[scene]), 0), FORT).has_point(point)


func at_town(point: Vector2) -> bool:
	if harbor_frame < 0:
		return false
	return Rect2(TOWN_AT - Vector2(float(PANS[scene]), 0), TOWN).has_point(point)


func _touch_fort(over: bool) -> void:
	if over != _on_fort:
		_on_fort = over
		fort_touched.emit(over)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		if areas:
			_touch_fort(at_fort(event.position))
			# 0xa48b6..0xa490e: the fort widget's hint is MOUSE [Festung], and the picture's
			# [Hafenoberflaeche1] on the player's own port in the harbor scene.
			if _on_fort:
				tooltip_text = GameText.text("MOUSE", "Festung")
			elif own_port and scene == 3 and at_town(event.position):
				tooltip_text = GameText.text("MOUSE", "Hafenoberflaeche1")
			else:
				tooltip_text = ""
			return
		var over := ship_at(event.position)
		if over != _lit:
			_lit = over
			queue_redraw()
		var on_widget := shown_port != "" and over < 0 and ((own_port and at_fort(event.position)) or at_town(event.position))
		_hover_harbor(shown_port if on_widget else "")
		# A fleet's board with a harbor in view has the port board's fort and town widgets too.
		if over >= 0:
			tooltip_text = "Fleet transfer"
		# 0xa492c: the fort widget (0x1ce194, [Festung]) is on for the player's own harbor with its
		# fort standing; the town's hint (0x1ce290, [Hafenoberflaeche1]) only in port, scene 3
		# (0xa48ad). Off the harbor (scene 2) the town has no hint, but a click on it goes in.
		elif shown_port != "" and own_port and at_fort(event.position):
			tooltip_text = GameText.text("MOUSE", "Festung")
		elif shown_port != "" and own_port and scene == 3 and at_town(event.position):
			tooltip_text = GameText.text("MOUSE", "Hafenoberflaeche1")
		else:
			tooltip_text = ""
	elif areas:
		# 0xf2eab: the fort goes in on the player's own harbor; its widget is on only there.
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and own_port and at_fort(event.position):
			fort_pressed.emit()
		elif enterable and event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and at_town(event.position):
			picture_pressed.emit()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and ship_at(event.position) >= 0:
		ship_pressed.emit()
	# On a fleet's board the fort (0xf2d70) goes in as the town (0xf38b0) does: the board's object is
	# a fleet, so its flag is 0 when the fleet is not berthed there, and the fleet's own ships keep
	# the fort board shut when it is.
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and shown_port != "" and (at_town(event.position) or (own_port and at_fort(event.position))):
		town_pressed.emit(shown_port)
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		picture_pressed.emit()


func _hover_harbor(port_id: String) -> void:
	if port_id != _hovered_harbor:
		_hovered_harbor = port_id
		harbor_hovered.emit(port_id)


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		_hover_harbor("")
	if what == NOTIFICATION_MOUSE_EXIT and _lit >= 0:
		_lit = -1
		queue_redraw()


func _draw() -> void:
	if sight_frame >= 0:
		draw_texture_rect_region(_sights, Rect2(Vector2.ZERO, SIZE), Rect2(Vector2(sight_frame * SIZE.x, 0), SIZE))
		return
	var pan := float(PANS[scene])
	draw_texture_rect_region(_pans, Rect2(Vector2.ZERO, SIZE), Rect2(Vector2(pan, weather * SIZE.y), SIZE))
	var land_light := storm_light if weather == 1 else Color.WHITE
	if harbor_frame >= 0:
		# Either sheet reports PHARBS' own size, so its cells are HARBOR's.
		var place := Rect2(harbor_place.position - Vector2(pan, 0), harbor_place.size)
		draw_texture_rect_region(_harbors, place, Rect2(Vector2(harbor_frame * HARBOR.x, 0), HARBOR), land_light)
	if fort_frame.x >= 0:
		# PFORTS runs six damage steps to a size, and the sheet holds seven frames a row.
		var frame := fort_frame.x * 6 + fort_frame.y
		var stands := Rect2(fort_place.position - Vector2(pan, 0), fort_place.size)
		draw_texture_rect_region(_forts, stands, Rect2(Vector2(frame % 7 * FORT.x, frame / 7 * FORT.y), FORT), land_light)
	# Either look's ship sheets report the original's size too, so their cells are SHIP's and FAR_SHIP's.
	for slot in far_ships.size():
		if int(far_ships[slot]) >= 0:
			draw_texture_rect_region(_far_art, Rect2(far_place(slot) + far_ship_cell.position, far_ship_cell.size), Rect2(Vector2((4 - int(far_ships[slot])) * FAR_SHIP.x, 0), FAR_SHIP))
	for slot in 10:
		var index := slots.find(slot)
		if index >= 0:
			draw_texture_rect_region(_ship_lit if index == _lit else _ship_art, Rect2(ship_place(slot) + ship_cell.position, ship_cell.size), Rect2(Vector2(ships[index] * SHIP.x, 0), SHIP))
	if rose_frame >= 0:
		draw_texture_rect_region(_rose, Rect2(ROSE_AT, ROSE), Rect2(Vector2(rose_frame * ROSE.x, 0), ROSE))

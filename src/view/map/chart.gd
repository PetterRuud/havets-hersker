extends Control

## The object list's arrows click.
signal list_clicked
signal port_clicked(port_id: String)
signal port_double_clicked(port_id: String)
signal fleet_clicked(fleet_id: String)
signal sea_clicked(at: Vector2)
## A left click on a port or fleet on the chart, outside the route input: 1.3 0xc2206, 0xc22ef,
## 0xc231d and 0xc2379 click (0x9d900) as they close the boards and open its card; so does a row of
## the object list on another object (0x10eeaa).
signal object_clicked
signal route_hover(port_id: String, fleet_id: String)

var _last_pick := 0
var _list: ObjectList
var _stop_box: Control
## The left press in the route input, held for the stop box (FUN_0009efe0).
var _route_press: Dictionary = {}
const STOP_HOLD_MSEC := 250
var _stop_point := Vector2.ZERO
var _preview: Array = []
var _preview_cell := Vector2i(-1, -1)
var _preview_from := Vector2(-1, -1)
var _last_pick_at := Vector2(-999, -999)
signal waypoint_clicked(at: Vector2)

## The route input is open (FUN_0009f200): the chosen fleet's line follows the mouse.
var routing := false:
	set(value):
		routing = value
		_route_kept = {}
## The route input's target, {"port", "at"}: the last place under the mouse that was water on the
## sailing rows or a harbor (0x9f62d, 0x9f645). Over land or the Arctic it stays (0x9f923), so a
## click on the coast beside a harbor the mouse just passed takes that harbor.
var _route_kept: Dictionary = {}

var world: World
var selected_fleet_id := ""
## Port whose chart icon blinks while a news board for that harbor is up (Newship and the
## other town boxes that carry a port). Cleared when the board closes.
var blink_port_id := ""
var _loaded_chart := ""
var _map_texture: Texture2D
var _icons: Texture2D
var _icons_selected: Texture2D
var _icon_outline: Texture2D
var _rose: Texture2D
var _icons_ready := false
## The look the icons were fetched in: "Grafikk" switched mid-game fetches them again.
var _icons_look := false
var _hovered_port_id := ""
var course_shown := false
## The step's progress, 0 to 1, and where each fleet's marker set out from that step.
var step_share := 1.0
var _fleet_from := {}
var _marker_cells := 0.0
var _ring_pulse := 0
var _blink_lit := true
var _route_dots: Texture2D
var _route_ring: Texture2D
var _strips: SideStrips
var _hovered_fleet_id := ""

const OUTLINE_COLOR := Color("ffe14a")
const OUTLINE_STEPS := 12

const ICON_SIZE := 16
const ROUTE_STEP := 4.0
## The ring at the route's end (FUN_000846e0 → FUN_000e5440 at 0x84a57): ANIM\PANIM.ALB, one chunk
## of three 8 × 8 frames, rings of radius about 1.5, 2.5 and 3.5 in yellows, drawn at the end less
## 4 on each axis and played round. The arguments (3, 10, 3, 5, 100) are taken as three frames of
## 10 hundredths of a second; their exact roles are not read.
const ROUTE_RING_FRAMES := 3
const ROUTE_RING_MS := 100
const FLEET_ICONS := {
	"red": 0,
	"player": 0,
	"blue": 1,
	"yellow": 2,
	"green": 3,
	"pirates": 4,
	"white": 5,
}
## The computers' fleets by flag colour, like their harbors.
const FOREIGN_ICONS := {"england": 0, "france": 1, "spain": 2, "portugal": 3, "pirates": 4}
const PORT_ICONS := {
	"red": 6,
	"player": 6,
	"blue": 7,
	"yellow": 8,
	"green": 9,
	"pirates": 10,
	"neutral": 11,
	# The nations by their flag's colour; which icon the original gives each is not read.
	"england": 6,
	"france": 7,
	"spain": 8,
	"portugal": 9,
}

var _west := PackedVector2Array([
	Vector2(150, 280), Vector2(520, 250), Vector2(590, 390),
	Vector2(520, 500), Vector2(340, 545), Vector2(190, 490), Vector2(130, 370),
])
var _east := PackedVector2Array([
	Vector2(1120, 160), Vector2(1500, 190), Vector2(1540, 520),
	Vector2(1380, 640), Vector2(1140, 560), Vector2(1088, 340),
])
var _south := PackedVector2Array([
	Vector2(700, 700), Vector2(1020, 690), Vector2(1060, 800),
	Vector2(760, 830), Vector2(660, 760),
])


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	texture_filter = TEXTURE_FILTER_NEAREST
	_rose = Style.art("res://assets/ui/compass.png")
	mouse_exited.connect(_clear_hover)


func refresh(next_world: World, selected: String) -> void:
	world = next_world
	selected_fleet_id = selected
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if world == null:
		return
	if event is InputEventMouseMotion:
		_set_hover(event.position)
		if routing:
			queue_redraw()
		return
	# Outside route input Game._input takes the right click for the book.
	# In it the right click opens the stop box, the remake's own ("Høyreklikk: stopp" on the
	# Innstillinger board); the original's does nothing there (seen in DOSBox 2026-12-18), so with
	# "ingen" it is taken and dropped, and the line goes on following the mouse.
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT and routing:
		var target := route_target(event.position) if RemakeOptions.route_right_click else {}
		if not target.is_empty():
			open_stop_box(event.position, target["at"])
		accept_event()
		return
	# FUN_0009efe0: in the route input the box comes while the left button is held (0x221a5b),
	# and the release picks from it; a release before then is the click that fixes the route.
	if routing and event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			if _stop_box != null:
				close_stop_box()
			else:
				_route_press = {"at": event.position, "time": Time.get_ticks_msec()}
			accept_event()
			return
		if not _route_press.is_empty():
			var pressed_at: Vector2 = _route_press["at"]
			_route_press = {}
			if _stop_box != null:
				release_stop_box(event.position)
			else:
				_left_click(pressed_at, false)
			accept_event()
			return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if _stop_box != null:
			close_stop_box()
			accept_event()
			return
		_left_click(event.position, event.double_click)
		accept_event()


## FUN_0009f200's target for the mouse at `at` (see _route_kept). {} until the mouse has been
## over water once.
func route_target(at: Vector2) -> Dictionary:
	var near := _route_port(at)
	var aim := _port_water(near) if near != "" else _unproject(at)
	if world._sea_open(Vector2i(aim / maxf(1.0, float(world.sea_cell)))):
		_route_kept = {"port": near, "at": aim}
	return _route_kept


func _left_click(at: Vector2, double_click: bool) -> void:
	if routing:
		_route_click(at)
		return
	# In the route input a harbor comes first: a fleet may lie in it now.
	var fleet_id := "" if routing and _route_port(at) != "" else _fleet_at(at, true)
	if fleet_id != "":
		if not routing:
			object_clicked.emit()
			open_list("fleet", fleet_id)
		fleet_clicked.emit(fleet_id)
		return
	var port_id := _route_port(at) if routing else _port_at(at)
	if port_id != "":
		if not routing and not double_click:
			object_clicked.emit()
		if not routing:
			# Seen on the real game: a fleet lying there comes first in the list.
			var lying := world.fleets.filter(func(fleet: Dictionary) -> bool: return str(fleet.get("port_id", "")) == port_id)
			if lying.is_empty():
				open_list("port", port_id)
			else:
				open_list("fleet", str(lying[0]["id"]))
		if double_click:
			port_double_clicked.emit(port_id)
		else:
			port_clicked.emit(port_id)
		return
	close_list()
	sea_clicked.emit(_unproject(at))


## A click in the route input: a fleet under the mouse is the target, unless a harbor is; else the
## kept target, a harbor or a sea point. Over land with none kept, nothing happens.
func _route_click(at: Vector2) -> void:
	if _route_port(at) == "":
		var fleet_id := _fleet_at(at, true)
		if fleet_id != "":
			fleet_clicked.emit(fleet_id)
			return
	var target := route_target(at)
	if target.is_empty():
		return
	if str(target["port"]) != "":
		port_clicked.emit(str(target["port"]))
	else:
		sea_clicked.emit(target["at"])


## The chart is a 640 x 480 picture. Its icons, labels, and lines keep their
## original size against it, so they scale with the drawn map.
func _view_scale() -> float:
	if not _using_chart():
		return 1.0
	var map_size: Vector2 = world.chart_size
	if map_size.x <= 1.0:
		return 1.0
	return _map_rect().size.x / map_size.x


## FUN_0010d1b0: several objects at one place take turns. A second click on the same spot picks
## the next fleet there.
func _fleet_at(at: Vector2, advance := false) -> String:
	_ensure_map()
	var reach := 12.0 * _view_scale()
	var here: Array = []
	for fleet in world.fleets:
		if at.distance_to(_fleet_point(fleet)) <= reach:
			here.append(str(fleet["id"]))
	for pair in world.sighted_fleets():
		if at.distance_to(_fleet_point(pair[1])) <= reach:
			here.append(str(pair[1]["id"]))
	if here.is_empty():
		return ""
	if not advance:
		return str(here[0])
	if here.size() > 1 and at.distance_to(_last_pick_at) < 4.0:
		_last_pick = (_last_pick + 1) % here.size()
	else:
		_last_pick = 0
	_last_pick_at = at
	return str(here[_last_pick])


## FUN_0009f200: in the route input a harbor under the mouse (FUN_0010be60) takes the line to its
## water cell, and so does the mouse on that cell, so the end shows which it is.
func _route_port(at: Vector2) -> String:
	var flag := _port_at(at)
	if flag != "":
		return flag
	var cell := Vector2i(_unproject(at) / maxf(1.0, float(world.sea_cell)))
	for port: Dictionary in world.ports:
		if world.port_known(str(port["id"])) and Vector2i(Vector2(port["water"]) / maxf(1.0, float(world.sea_cell))) == cell:
			return str(port["id"])
	return ""


func _port_at(at: Vector2) -> String:
	_ensure_map()
	# Measured on the real game: a box 6 either way around the port's point.
	var box := 6.0 * _view_scale() if _using_chart() else 28.0
	var reach := INF
	var found := ""
	for port in world.ports:
		if not world.port_known(str(port["id"])):
			continue
		var offset := at - _project(port["map"])
		if absf(offset.x) <= box and absf(offset.y) <= box and offset.length() < reach:
			reach = offset.length()
			found = str(port["id"])
	return found


func _ensure_map() -> void:
	var path := ""
	if world != null:
		path = str(world.chart_image)
	# "Grafikk: ny" draws the low-poly chart (LowpolyChart) in the picture's place.
	var key := path + ("|lowpoly" if GraphicsOptions.scenes else "")
	if key == _loaded_chart:
		return
	_loaded_chart = key
	_map_texture = null
	_lowpoly_waiting = false
	if path == "":
		return
	var loaded := Style.art(path)
	if loaded is Texture2D:
		_map_texture = loaded
	if GraphicsOptions.scenes:
		_lowpoly_waiting = true


## While the low-poly chart is being made the original picture stands; _process asks for it each
## frame and swaps it in when it is ready.
var _lowpoly_waiting := false


func _poll_lowpoly() -> void:
	if not _lowpoly_waiting or world == null:
		return
	if not GraphicsOptions.scenes:
		_lowpoly_waiting = false
		return
	var made := LowpolyChart.texture_for(str(world.chart_image), self)
	if made != null:
		_map_texture = made
		_lowpoly_waiting = false
		queue_redraw()


func _map_rect() -> Rect2:
	# The map fills the 640 x 480 screen, and the bar lies over its top rows.
	var bounds := Rect2(Vector2.ZERO, Vector2(maxf(size.x, 1.0), maxf(size.y, 1.0)))
	if world == null:
		return bounds
	var map_size: Vector2 = world.chart_size
	if map_size.x <= 1.0 or map_size.y <= 1.0:
		return bounds
	var fitted := minf(bounds.size.x / map_size.x, bounds.size.y / map_size.y)
	var drawn := map_size * fitted
	return Rect2(bounds.position + (bounds.size - drawn) * 0.5, drawn)


## Wide windows: the ten whole-globe charts meet themselves at their east and west edges (measured:
## the seam is no larger than the step between two columns), so the sides show the far side of the
## world. The North Sea chart (world11) does not wrap and keeps the blurred fill.
func _side_fill() -> SideStrips.Fill:
	if str(world.chart_image).get_file().get_basename() == "world11":
		return SideStrips.Fill.AMBIENT
	# The low-poly chart's sides: its open sea, fading to black (the user, 2026-11-10).
	if GraphicsOptions.scenes and _map_texture is ImageTexture and LowpolyChart.sea_for(str(world.chart_image)) != null:
		return SideStrips.Fill.WRAP_FULL
	return SideStrips.Fill.WRAP


## "Grafikk: ny" on a wide window: the chart is a scroll on the captain's table, its rolls right at
## the chart's edges and the table with its compass, dividers, hourglass, spyglass and the rest beyond,
## the same for every chart; past the table's ends it is dark (the user's pick of the mock-ups,
## 2026-12-11, without the far side of the world, which looked wrong repeated). The two pictures are
## cut from one render (tools/comfyui/chart_sides/table.py mode=rolls, wings.py), 1080 high against
## the chart's 1080.
const TABLE_LEFT := "res://assets/map/ny/table_left.jpg"
const TABLE_RIGHT := "res://assets/map/ny/table_right.jpg"
const TABLE_HEIGHT := 1080.0
const TABLE_DARK := Color(0.071, 0.043, 0.027)
## The left roll's shadow on the chart (the table's lamp is to the upper left), as wide as this share
## of the chart's height and this dark at the roll.
const TABLE_SHADOW_WIDTH := 0.016
const TABLE_SHADOW := 0.32
static var _table: Array = []


static func _table_sides() -> Array:
	if _table.is_empty() and ResourceLoader.exists(TABLE_LEFT) and ResourceLoader.exists(TABLE_RIGHT):
		for path in [TABLE_LEFT, TABLE_RIGHT]:
			var image := (load(path) as Texture2D).get_image()
			if image.is_compressed():
				image.decompress()
			# Mipmaps, so the table stays smooth in small windows.
			image.generate_mipmaps()
			_table.append(ImageTexture.create_from_image(image))
	return _table


func _table_on() -> bool:
	return GraphicsOptions.scenes and _map_texture is ImageTexture and _table_sides().size() == 2


func _draw_table() -> void:
	if _strips != null:
		_strips.visible = false
	draw_rect(Rect2(Vector2.ZERO, size), TABLE_DARK)
	var rect := _map_rect()
	var sides := _table_sides()
	var k := rect.size.y / TABLE_HEIGHT
	var left: Texture2D = sides[0]
	var right: Texture2D = sides[1]
	var lw := left.get_width() * k
	draw_texture_rect(left, Rect2(rect.position.x - lw, rect.position.y, lw, rect.size.y), false)
	draw_texture_rect(right, Rect2(rect.end.x, rect.position.y, right.get_width() * k, rect.size.y), false)
	draw_texture_rect(_map_texture, rect, false)
	var w := rect.size.y * TABLE_SHADOW_WIDTH
	var x := rect.position.x
	draw_polygon(PackedVector2Array([Vector2(x, rect.position.y), Vector2(x + w, rect.position.y), Vector2(x + w, rect.end.y), Vector2(x, rect.end.y)]),
		PackedColorArray([Color(0, 0, 0, TABLE_SHADOW), Color(0, 0, 0, 0), Color(0, 0, 0, 0), Color(0, 0, 0, TABLE_SHADOW)]))


func _using_chart() -> bool:
	return world != null and str(world.chart_image) != ""


func _unproject(point: Vector2) -> Vector2:
	if not _using_chart():
		return point
	var rect := _map_rect()
	var map_size: Vector2 = world.chart_size
	if rect.size.x <= 1.0 or rect.size.y <= 1.0:
		return point
	return (point - rect.position) * Vector2(map_size.x / rect.size.x, map_size.y / rect.size.y)


func _project(point: Vector2) -> Vector2:
	if not _using_chart():
		return point
	var rect := _map_rect()
	var map_size: Vector2 = world.chart_size
	return rect.position + Vector2(point.x / map_size.x, point.y / map_size.y) * rect.size


func _draw() -> void:
	_ensure_map()
	if _using_chart():
		if _strips == null:
			# The scene's own colours, blurred, behind the picture (the user's pick of the fills, 2026-11-08).
			_strips = SideStrips.behind(self, false, SideStrips.Fill.AMBIENT)
		if _strips == null or _map_texture == null:
			draw_rect(Rect2(Vector2.ZERO, size), Color("16324a"))
		if _map_texture != null and _table_on():
			_draw_table()
		elif _map_texture != null:
			draw_texture_rect(_map_texture, _map_rect(), false)
			if _strips != null:
				_strips.visible = true
				_strips.fill = _side_fill()
				# The low-poly chart's sides are open sea, not more map (the user, 2026-11-10).
				var sides: Texture2D = LowpolyChart.sea_for(str(world.chart_image)) if _strips.fill == SideStrips.Fill.WRAP_FULL else null
				_strips.show_picture(sides if sides != null else _map_texture, _map_rect())
	else:
		draw_rect(Rect2(Vector2.ZERO, size), Color("1d4e89"))
		_draw_grid()
		_draw_island(_west)
		_draw_island(_east)
		_draw_island(_south)
	if world == null:
		return
	for port in world.ports:
		if world.port_known(str(port["id"])):
			_draw_port(port)
	for pair in world.sighted_fleets():
		_draw_fleet(pair[1])
	# On the real game only the chosen fleet's route shows, and it goes with the fleet card.
	var chosen := world.fleet_by_id(selected_fleet_id)
	if not chosen.is_empty() and (course_shown or routing):
		_draw_course(chosen)
	# 0x9a4af: FUN_000854f0 draws the object under the mouse, and for the viewer's fleet its route.
	var under := _hover_course()
	if not under.is_empty() and not (is_same(under, chosen) and (course_shown or routing)):
		_draw_course(under)
	for fleet in world.fleets:
		_draw_fleet(fleet)


func _draw_grid() -> void:
	var tint := Color(1, 1, 1, 0.05)
	var x := 80.0
	while x < size.x:
		draw_line(Vector2(x, 0), Vector2(x, size.y), tint, 1.0)
		x += 80.0
	var y := 80.0
	while y < size.y:
		draw_line(Vector2(0, y), Vector2(size.x, y), tint, 1.0)
		y += 80.0


func _draw_island(poly: PackedVector2Array) -> void:
	var sand := PackedVector2Array()
	var center := _centroid(poly)
	for point in poly:
		sand.append(center + (point - center) * 1.08)
	draw_colored_polygon(sand, Color("c2b280"))
	draw_colored_polygon(poly, Color("3f7a45"))
	for i in poly.size():
		var a := poly[i]
		var b := poly[(i + 1) % poly.size()]
		var mid := (a + b) * 0.5
		var inward := (center - mid).normalized() * 18.0
		draw_line(a + inward * 0.15, b + inward * 0.15, Color("6ea35a"), 10.0)


func _centroid(poly: PackedVector2Array) -> Vector2:
	var total := Vector2.ZERO
	for point in poly:
		total += point
	return total / float(poly.size())


func _draw_port(port: Dictionary) -> void:
	var at := _project(port["map"])
	_ensure_icons()
	var id := str(port["id"])
	# The news subject's harbor swaps plain and lit PICONS every 0.2 s, as lit widgets do
	# (FUN_000e15f0). The lit sheet is the selected fleet's.
	var lit := id == blink_port_id and _blink_lit
	var icons := _icons_selected if lit and _icons_selected != null else _icons
	if icons != null:
		_draw_icon(icons, _port_icon(port), at, lit or id == _hovered_port_id)
	if id == _hovered_port_id:
		_draw_label(str(port["name"]), at)


func _draw_fleet(fleet: Dictionary) -> void:
	var at := _fleet_point(fleet)
	var selected := str(fleet["id"]) == selected_fleet_id
	_ensure_icons()
	var icons := _icons_selected if selected and _icons_selected != null else _icons
	if icons != null:
		var hovered := str(fleet["id"]) == _hovered_fleet_id
		_draw_icon(icons, _fleet_icon(fleet), at, hovered or selected)
		if hovered:
			var label := str(fleet.get("name", "Fleet"))
			_draw_label(label, at)
		return
	var heading := world.fleet_heading(fleet)
	var side := Vector2(-heading.y, heading.x)
	var hull := PackedVector2Array([
		at + heading * 16.0,
		at - heading * 12.0 + side * 6.0,
		at - heading * 8.0,
		at - heading * 12.0 - side * 6.0,
	])
	if selected:
		draw_arc(at, 20.0, 0, TAU, 24, Color("f3e6c4"), 1.5)
	draw_colored_polygon(hull, Color("6a3b24"))
	var sail := PackedVector2Array([
		at + Vector2(0, -3),
		at + Vector2(0, -15),
		at + side * 8.0 + Vector2(0, -7),
	])
	draw_colored_polygon(sail, Color("f7f3ea"))
	draw_line(at, at + Vector2(0, -15), Color("4a3424"), 1.5)


func _ensure_icons() -> void:
	if _icons_ready and _icons_look == GraphicsOptions.scenes:
		return
	_icons_ready = true
	_icons_look = GraphicsOptions.scenes
	# _draw_route fetches the route's dots and ring again too.
	_route_dots = null
	_route_ring = null
	_icons = _load_texture("res://assets/map/picons.png")
	_icons_selected = _load_texture("res://assets/map/picons_selected.png")
	if _icons != null:
		_icon_outline = _make_outline(_icons)


func _load_texture(path: String) -> Texture2D:
	var loaded := Style.art(path)
	if loaded is Texture2D:
		return loaded
	return null


func _set_hover(at: Vector2) -> void:
	var fleet_id := _fleet_at(at)
	var port_id := "" if fleet_id != "" else _port_at(at)
	if routing and _route_port(at) != "":
		fleet_id = ""
		port_id = _route_port(at)
	if fleet_id == _hovered_fleet_id and port_id == _hovered_port_id:
		return
	_hovered_fleet_id = fleet_id
	_hovered_port_id = port_id
	if routing:
		route_hover.emit(port_id, fleet_id)
	queue_redraw()


func _clear_hover() -> void:
	if _hovered_port_id == "" and _hovered_fleet_id == "":
		return
	_hovered_port_id = ""
	_hovered_fleet_id = ""
	if routing:
		route_hover.emit("", "")
	queue_redraw()


## FUN_00099360: the clicked object, then every fleet in sight and every town less than four
## chart pixels from it on either axis (FUN_0010add0), up to 100.
func objects_near(kind: String, id: String) -> Array:
	var all: Array = []
	for port in world.ports:
		all.append({"kind": "port", "id": str(port["id"]), "name": str(port.get("name", "")), "owner": str(port.get("owner", "")), "at": Vector2(port.get("water", port.get("map", Vector2.ZERO)))})
	for fleet in world.fleets:
		all.append({"kind": "fleet", "id": str(fleet["id"]), "name": str(fleet.get("name", "")), "owner": "player", "at": world.fleet_position(fleet)})
	for pair in world.sighted_fleets():
		all.append({"kind": "fleet", "id": str(pair[1]["id"]), "name": str(pair[1].get("name", "")), "owner": str(pair[0]), "at": world.fleet_position(pair[1])})
	var picked: Array = all.filter(func(item: Dictionary) -> bool: return item["kind"] == kind and item["id"] == id)
	if picked.is_empty():
		return []
	var spot: Vector2 = picked[0]["at"]
	var out: Array = [picked[0]]
	for item in all:
		var gap: Vector2 = (item["at"] - spot).abs()
		if item != picked[0] and (maxf(gap.x, gap.y) < 4.0 or _same_point(item["at"], spot)) and out.size() < 100:
			out.append(item)
	return out


## FUN_0010d1b0's round of the objects at one place: the same objects from any of them, so
## Objekt_wechseln walks them in turn. A lone object has only itself.
func company(kind: String, id: String) -> Array:
	var items := objects_near(kind, id)
	if items.is_empty():
		return []
	var spot: Vector2 = items[0]["at"]
	var here: Array = items.filter(func(item: Dictionary) -> bool: return _same_point(item["at"], spot))
	here.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return str(a["kind"]) + str(a["id"]) < str(b["kind"]) + str(b["id"]))
	return here


func _same_point(a: Vector2, b: Vector2) -> bool:
	return Vector2i(a.floor()) == Vector2i(b.floor())


## FUN_000995d0: at x 48 or 402 and y 326 or 70, away from the object. FUN_0010d1b0 must find
## another object on the very same point.
func open_list(kind: String, id: String) -> void:
	close_list()
	var items := objects_near(kind, id)
	if items.size() < 2 or not items.slice(1).any(func(item: Dictionary) -> bool: return _same_point(item["at"], items[0]["at"])):
		return
	if _list == null:
		_list = ObjectList.new()
		_list.clicked.connect(list_clicked.emit)
		_list.picked.connect(func(row_kind: String, row_id: String) -> void:
			# 1.3 0x10eeaa: a row on another object clicks (0x9d900) before its card opens.
			object_clicked.emit()
			if row_kind == "fleet":
				fleet_clicked.emit(row_id)
			else:
				port_clicked.emit(row_id))
		add_child(_list)
	var spot: Vector2 = items[0]["at"]
	var s := _view_scale()
	_list.scale = Vector2(s, s)
	_list.position = _map_rect().position + Vector2(48.0 if spot.x < 320.0 else 402.0, 326.0 if spot.y < 256.0 else 70.0) * s
	_list.open(items, id)


## FUN_0009efe0: the left button held in the route input (a right click too, the remake's own).
## PCOMMS 20 at the mouse less 12, and 21 (the sextant with the plus) at the mouse plus 12, or less
## 36 past x 600. The release, or any left click, closes it; only 21 adds the stop.
func open_stop_box(at: Vector2, point: Vector2) -> void:
	close_stop_box()
	_stop_point = point
	var s := _view_scale()
	_stop_box = Control.new()
	_stop_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_stop_box)
	var second := Vector2(-36, -12) if _unproject(at).x > 600.0 else Vector2(12, -12)
	for pair in [[20, Vector2(-12, -12)], [21, second]]:
		var button := TextureButton.new()
		button.texture_normal = Style.pcomms_icon(pair[0], false)
		button.texture_hover = Style.pcomms_icon(pair[0], true)
		button.position = at + pair[1] * s
		button.scale = Vector2(s, s)
		_stop_box.add_child(button)
		var adds: bool = pair[0] == 21
		button.set_meta("adds", adds)
		button.pressed.connect(func() -> void: stop_box_pressed(adds))


## The release over the box: only the sextant with the plus (21, 0x9f179) keeps the stop.
func release_stop_box(at: Vector2) -> void:
	var adds := false
	if _stop_box != null:
		for button: TextureButton in _stop_box.get_children():
			if button.get_meta("adds", false) and Rect2(button.position, button.size * button.scale).has_point(at):
				adds = true
	stop_box_pressed(adds)


func stop_box_pressed(adds: bool) -> void:
	close_stop_box()
	if adds:
		waypoint_clicked.emit(_stop_point)


func close_stop_box() -> void:
	if _stop_box != null:
		_stop_box.queue_free()
		_stop_box = null


## FUN_00099910.
func close_list() -> void:
	if _list != null:
		_list.visible = false


## FUN_00099cf0 (1.3 0x10ef50): the list is up.
func list_open() -> bool:
	return _list != null and _list.visible


func _fleet_point(fleet: Dictionary) -> Vector2:
	# On the real game a fleet in port stands on the port's own place, over its flag.
	var port := world.port_by_id(str(fleet.get("port_id", "")))
	return _project(_sailing_at(fleet) if port.is_empty() else port["map"])


## 0x8fc98: the original moves a fleet a map cell at a time through the round's 64 steps, however far
## RangeFact takes it. The remake's fleet can make several moves a step, so the marker walks the step's
## way cell by cell as the step goes.
func _sailing_at(fleet: Dictionary) -> Vector2:
	var now := world.fleet_position(fleet)
	var from: Vector2 = _fleet_from.get(str(fleet["id"]), now)
	var cell := float(maxi(1, world.sea_cell))
	return (from.lerp(now, step_share) / cell).floor() * cell + Vector2(cell, cell) * 0.5


## The clock is about to take a step: where each fleet stands now is where its marker sets out from.
func before_step() -> void:
	_fleet_from.clear()
	step_share = 0.0
	for fleet in world.fleets:
		_fleet_from[str(fleet["id"])] = world.fleet_position(fleet)
	for pair in world.sighted_fleets():
		_fleet_from[str(pair[1]["id"])] = world.fleet_position(pair[1])


## How far through the step the clock is. A marker redraws only when it reaches a new cell.
func set_step_share(share: float) -> void:
	step_share = maxf(step_share, clampf(share, 0.0, 1.0))
	var cells := 0.0
	for fleet in world.fleets:
		var at := _sailing_at(fleet)
		cells += at.x + at.y * 1000.0
	for pair in world.sighted_fleets():
		var at := _sailing_at(pair[1])
		cells += at.x + at.y * 1000.0
	if cells != _marker_cells:
		_marker_cells = cells
		queue_redraw()


## The icons' silhouette in the outline colour, from the texture the chart draws: with the
## upscaled icons it is built at their resolution and drawn smooth like them, so the ring follows
## the icon's soft edge instead of the 16-pixel original's steps.
func _make_outline(texture: Texture2D) -> Texture2D:
	var hd := texture is CanvasTexture
	var source: Texture2D = (texture as CanvasTexture).diffuse_texture if hd else texture
	var image := source.get_image() if source != null else null
	if image == null:
		return null
	image.decompress()
	var outline := Image.create(image.get_width(), image.get_height(), false, Image.FORMAT_RGBA8)
	for y in image.get_height():
		for x in image.get_width():
			var alpha := image.get_pixel(x, y).a
			if alpha > 0.0:
				outline.set_pixel(x, y, Color(OUTLINE_COLOR, alpha))
	var flat := ImageTexture.create_from_image(outline)
	if not hd:
		return flat
	flat.set_size_override(texture.get_size())
	var canvas := CanvasTexture.new()
	canvas.diffuse_texture = flat
	canvas.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	return canvas


func _draw_label(text: String, at: Vector2) -> void:
	var face := GFont.face_for(16)
	draw_set_transform(at, 0.0, Vector2.ONE * _view_scale())
	var origin := Vector2(ICON_SIZE * 0.5 + 6, 5)
	draw_string(face.font, origin + Vector2(1, 1), tr(text), HORIZONTAL_ALIGNMENT_LEFT, -1, face.px, Color(0.15, 0.08, 0.02, 0.9))
	draw_string(face.font, origin, tr(text), HORIZONTAL_ALIGNMENT_LEFT, -1, face.px, Color.WHITE)
	draw_set_transform(Vector2.ZERO)


func _draw_icon(texture: Texture2D, frame: int, at: Vector2, outlined := false) -> void:
	var source := Rect2(frame * ICON_SIZE, 0, ICON_SIZE, ICON_SIZE)
	draw_set_transform(at, 0.0, Vector2.ONE * _view_scale())
	var origin := -Vector2(ICON_SIZE, ICON_SIZE) * 0.5
	if outlined and _icon_outline != null:
		# One original pixel out, all round: twelve steps on a circle keep the ring's corners round.
		for i in OUTLINE_STEPS:
			var step := Vector2.from_angle(TAU * i / OUTLINE_STEPS)
			draw_texture_rect_region(_icon_outline, Rect2(origin + step, Vector2(ICON_SIZE, ICON_SIZE)), source)
	draw_texture_rect_region(texture, Rect2(origin, Vector2(ICON_SIZE, ICON_SIZE)), source)
	draw_set_transform(Vector2.ZERO)


func _fleet_icon(fleet: Dictionary) -> int:
	if FOREIGN_ICONS.has(str(fleet.get("owner", ""))):
		return int(FOREIGN_ICONS[str(fleet["owner"])])
	var color := str(fleet.get("color", "red"))
	# Own fleets carry the country's colour: icons 0..3 by nation. A colour that is not a name
	# (the tests' Color.WHITE, kept in saves made from them) is an own fleet too, not England.
	if color in ["red", "player"] or not FLEET_ICONS.has(color):
		return Balance.player_nation
	return int(FLEET_ICONS[color])


func _port_icon(port: Dictionary) -> int:
	var owner_key := Balance.country_id(str(port.get("owner", "neutral")))
	return int(PORT_ICONS.get(owner_key, PORT_ICONS["neutral"]))


func _process(_delta: float) -> void:
	if not _route_press.is_empty() and _stop_box == null:
		if not routing:
			_route_press = {}
		elif Time.get_ticks_msec() - int(_route_press["time"]) >= STOP_HOLD_MSEC:
			var at: Vector2 = _route_press["at"]
			var over := _route_port(at)
			open_stop_box(at, _port_water(over) if over != "" else _unproject(at))
	_poll_lowpoly()
	# The switch can change on the options board while the chart shows.
	if world != null and (str(world.chart_image) + ("|lowpoly" if GraphicsOptions.scenes else "")) != _loaded_chart:
		queue_redraw()
	var pulse := int(Time.get_ticks_msec() / ROUTE_RING_MS)
	if pulse != _ring_pulse and (course_shown or routing or not _hover_course().is_empty()):
		_ring_pulse = pulse
		queue_redraw()
	if blink_port_id != "":
		var lit := int(Time.get_ticks_msec() / int(Style.BLINK_SECONDS * 1000.0)) % 2 == 0
		if lit != _blink_lit:
			_blink_lit = lit
			queue_redraw()


func _hover_course() -> Dictionary:
	if routing or _hovered_fleet_id == "" or world == null:
		return {}
	return world.fleet_by_id(_hovered_fleet_id)


func _draw_course(fleet: Dictionary) -> void:
	var path := course_path(fleet)
	if path.size() >= 2:
		_draw_route(path)


## The course line in chart pixels: the planned route or the lane still sailed, and while the
## route is being set, on to the mouse (the chart's own unless one is given).
func course_path(fleet: Dictionary, mouse := Vector2.INF) -> PackedVector2Array:
	var points: Array = []
	var segment := 0
	var order: Dictionary = fleet.get("order", {})
	var planned: Array = order.get("points", [])
	if planned.size() >= 2:
		points = planned
	elif not routing:
		# The lane the fleet still sails is not the new route: while choosing, the line starts at
		# the fleet (or the last stop set) and not at the old lane's end.
		points = fleet.get("lane", [])
		segment = int(fleet.get("segment", 0))
	var path := PackedVector2Array()
	if points.size() >= 2:
		segment = clampi(segment, 0, points.size() - 2)
		path.append(_fleet_point(fleet))
		for index in range(segment + 1, points.size()):
			path.append(_project(points[index]))
	# FUN_0009f200: while the route is being set, the line runs on to the mouse.
	if routing:
		var from: Vector2 = points[points.size() - 1] if points.size() >= 2 else world.fleet_position(fleet)
		# FUN_0010f5a0: the line goes over the water, worked out when the mouse changes cell.
		if mouse == Vector2.INF:
			mouse = get_local_mouse_position()
		var target := route_target(mouse)
		var aim: Vector2 = target.get("at", from)
		var cell := Vector2i(aim / maxf(1.0, float(world.sea_cell)))
		if cell != _preview_cell or from != _preview_from:
			_preview_cell = cell
			_preview_from = from
			_preview = world.sea_leg(from, aim)
		if path.is_empty():
			path.append(_project(from))
		for point in _preview:
			path.append(_project(point))
	return path


## FUN_000846e0: PICONS chunk 4 twice a map cell, 4 pixels apart, the frame by the step's heading
## clockwise from north, and a ring at the end (FUN_000e5440; its motion is not read).
func _draw_route(path: PackedVector2Array) -> void:
	if _route_dots == null:
		_route_dots = Style.art("res://assets/map/route_dots.png")
	if _route_ring == null:
		_route_ring = Style.art("res://assets/map/route_ring.png")
	var s := _view_scale()
	var step := ROUTE_STEP * s
	var carry := 0.0
	for index in path.size() - 1:
		var a := path[index]
		var way := path[index + 1] - a
		var length := way.length()
		if length <= 0.0:
			continue
		var heading := way / length
		var frame := posmod(roundi(atan2(heading.x, -heading.y) / (PI / 4.0)), 8)
		while carry < length:
			draw_set_transform(a + heading * carry, 0.0, Vector2.ONE * s)
			draw_texture_rect_region(_route_dots, Rect2(-4, -4, 8, 8), Rect2(frame * 8, 0, 8, 8))
			carry += step
		carry -= length
	draw_set_transform(Vector2.ZERO)
	# The ring grows from the route's end and goes: PANIM's three frames.
	var pulse := int(Time.get_ticks_msec() / ROUTE_RING_MS) % ROUTE_RING_FRAMES
	if _route_ring != null:
		draw_set_transform(path[path.size() - 1], 0.0, Vector2.ONE * s)
		draw_texture_rect_region(_route_ring, Rect2(-4, -4, 8, 8), Rect2(pulse * 8, 0, 8, 8))
		draw_set_transform(Vector2.ZERO)


func _port_water(port_id: String) -> Vector2:
	for port in world.ports:
		if str(port["id"]) == port_id:
			return port["water"]
	return _unproject(get_local_mouse_position())

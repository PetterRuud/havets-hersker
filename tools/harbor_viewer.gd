extends Node3D

## A viewer for the low-poly harbor (HarborScene) outside the game: a real game's port, with the
## town's stage, the climate and the weather to step through. Why it looks as it does is in
## notes/remake.md ("The low-poly harbor and town") and notes/overhaul2.md.
##
##   $GODOT --path . res://tools/harbor_viewer.tscn [-- port=N stage=N climate=NAME weather=fair|storm|calm]
##
## ← → the port, G the town's stage, K the climate, W the weather, B the fleet board on or off.

const WEATHERS := ["a", "b", "c"]
const WEATHER_NAMES := {"a": "fair", "b": "storm", "c": "calm"}

var world := World.new()
var port: Dictionary = {}
var port_index := 0
## 0 takes the port's own (HarborScene.stage_for); G steps it.
var town_stage := 0
## Empty takes the port's own (HarborScene.climate_for); K steps it.
var climate := ""
var weather := "a"
var scene: HarborScene
var _bar: Label
var _board: TextureRect
var _layer: CanvasLayer


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("weather="):
			weather = {"clear": "a", "fair": "a", "storm": "b", "calm": "c"}.get(arg.get_slice("=", 1), "a")
		elif arg.begins_with("stage="):
			town_stage = clampi(int(arg.get_slice("=", 1)), 0, 7)
		elif arg.begins_with("climate="):
			climate = arg.get_slice("=", 1)
		elif arg.begins_with("port="):
			port_index = int(arg.get_slice("=", 1))
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"map": 0, "year": 1540, "seed": 1540, "level": 2})
	_build()
	_build_overlay()
	get_viewport().size_changed.connect(_place_overlay)
	_place_overlay()


func _build() -> void:
	if scene != null:
		remove_child(scene)
		scene.queue_free()
	port = world.ports[posmod(port_index, world.ports.size())]
	scene = HarborScene.new()
	add_child(scene)
	scene.build(world, port, climate, town_stage)
	scene.fit(get_viewport().get_visible_rect().size)
	scene.set_weather(weather)
	scene.show_fort(int(port.get("fort_level", 4)), "standing" if Balance.fort_standing(int(port.get("fort_damage", 0))) else "ruin")
	scene.show_yard("work" if bool(port.get("has_shipyard", false)) else "none")
	var moored := []
	if bool(port.get("has_shipyard", false)):
		for index in Balance.YARD_HULLS.size():
			var hull: String = Balance.YARD_HULLS[index]
			var sprite := Style.harbor_ship(hull)
			moored.append(["moor:" + hull, hull, Rect2(Harbor.MOORING_ORIGIN + Harbor.STOCK_OFFSETS[index], sprite.get_size())])
	scene.show_moored(moored)
	var fleet := []
	var hulls := ["galleon", "frigate", "corvette", "fluyt", "brig"]
	for i in hulls.size():
		fleet.append(["fleet:%d" % i, hulls[i], Rect2(Harbor.SHIP_ORIGIN + Harbor.SHIP_SLOTS[i], Vector2(44, 77))])
	scene.show_fleet(fleet)


const Harbor := preload("res://src/view/port/harbor.gd")


## The game's own fleet board over the scene at its place, so its fit beside the scene can be judged.
func _build_overlay() -> void:
	_layer = CanvasLayer.new()
	add_child(_layer)
	_board = TextureRect.new()
	_board.texture = Style.art("res://assets/harbor/fleet_board.png")
	_board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_layer.add_child(_board)
	_bar = Label.new()
	_bar.add_theme_color_override("font_color", Color.WHITE)
	_bar.add_theme_font_size_override("font_size", 16)
	var box := StyleBoxFlat.new()
	box.bg_color = Color(0.85, 0.1, 0.35, 0.92)
	box.set_corner_radius_all(14)
	box.content_margin_left = 16
	box.content_margin_right = 16
	box.content_margin_top = 6
	box.content_margin_bottom = 6
	_bar.add_theme_stylebox_override("normal", box)
	_layer.add_child(_bar)


func _place_overlay() -> void:
	var room := get_viewport().get_visible_rect().size
	scene.fit(room)
	var fit := minf(room.y / 480.0, room.x / 640.0)
	var origin := (room - Vector2(640, 480) * fit) / 2.0
	_board.scale = Vector2(fit, fit)
	_board.size = Vector2(234, 280)
	_board.position = origin + Harbor.BOARD_ORIGIN * fit
	_bar.text = "VIEWER   ←  %s  →     G  town %d     K  %s     W  %s     B  board" % [port.get("name", ""), scene.stage, scene.climate, WEATHER_NAMES[weather]]
	_bar.reset_size()
	_bar.position = Vector2((room.x - _bar.size.x) / 2.0, room.y - _bar.size.y - 12.0)


func _unhandled_key_input(event: InputEvent) -> void:
	if not event.is_pressed():
		return
	match (event as InputEventKey).keycode:
		KEY_RIGHT:
			port_index += 1
		KEY_LEFT:
			port_index -= 1
		KEY_G:
			town_stage = scene.stage % 7 + 1
		KEY_K:
			climate = LowpolyBuilder.CLIMATES[(LowpolyBuilder.CLIMATES.find(scene.climate) + 1) % LowpolyBuilder.CLIMATES.size()]
		KEY_W:
			weather = WEATHERS[(WEATHERS.find(weather) + 1) % WEATHERS.size()]
			scene.set_weather(weather)
			_place_overlay()
			return
		KEY_B:
			_board.visible = not _board.visible
			return
		_:
			return
	_build()
	_place_overlay()

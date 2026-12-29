extends Node

## The town screen ("Makler"), FUN_0007f5c0. Everything is laid out on the 640 x 480
## picture and scaled with it, like the harbor.

signal plot_clicked(plot_index: int)
signal good_chosen(good_id: String)
signal refused(key: String)
## 0x80443: the first help under the mouse.
signal building_touched
## A click on the screen's edge leaves the town (the door cursor).
signal leave

const EXIT_EDGE := 32.0
const PICTURE_SIZE := Vector2(640, 480)
const SLOT_SIZE := Vector2(63, 54)
const LOT_LEAST := 10
const BAR_HEIGHT := 0.0
const FLAG_FRAME := 60
## "Grafikk: ny"'s pennant (tools/comfyui/town/pennant.py), the lot cell at four times its size, the
## pole where the sheet's frame has it; Style.art finds it under town/ny/x4/ and draws it at 63 x 54.
## The classic look keeps FLAG_FRAME of the lot sheet.
const PENNANT := "res://assets/town/pennant.png"
const PENNANT_NY := "res://assets/town/ny/x4/pennant.png"
# Nation byte +0x3036 is the country number. FUN_0010a6b0 stores each nation's own
# index there, and nation 0 is the human player in a new game, the red ships.
# FUN_0007f5c0: MPANEL chunk 1, the plain 453 x 105 scroll, at (100, 371), with the
# two 64 x 64 build buttons at (142, 392) and (324, 392). FUN_00080ae0 and
# FUN_00080c30 fill them: the lot picture (MPRODS frame nation + 5 or + 20) on the
# button, the good's name 72 to the right at y 388, "Baukosten" at y 409, and the
# good's icon at y 425 with the cost 30 further right.
const BUILD_PANEL := Vector2(100, 371)
const BUILD_BUTTONS: Array[Vector2] = [Vector2(142, 392), Vector2(324, 392)]
const BUILD_BUTTON_SIZE := Vector2(64, 64)
const BUILD_TEXT := 72.0
# FUN_00081730: MPANEL chunk 0, 293 x 160, at y 145 and x 13, or 333 when the lot is
# left of x 288. Name at +0x28, +0x0e, the flag at +0xcc, +0x0e, the GebaeudeAbreissen
# button (MICONS) at +0xa1, +0x10, "Produktion" at +0x99, +0x34 over a 90-wide bar,
# "Prodkosten" at +0x99, +0x5b with the cost per month below, and the good's icon at
# +0x4c, +0x5e in the house.
const PROD_SIZE := Vector2(293, 160)
const PROD_Y := 145.0
const PROD_LEFT := 13.0
const PROD_RIGHT := 333.0
const PROD_SPLIT := 288.0
const PROD_BAR := Vector2(153, 72)
const PROD_BAR_WIDTH := 90.0
## FUN_0011f9a0(width, top and left, bottom and right, fill, then the same three for the empty
## part): every caller passes 4, 6, 5 and 0x52, 0x55, 0x4f, so a bar four lines high is light,
## mid, mid, dark (0x11faf6..0x11fb40 draw the bottom, left, top and right edges).
const GAUGE_GREEN: Array[Color] = [Color("69fa5d"), Color("3cd230"), Color("3cd230"), Color("0caa00")]
const GAUGE_EMPTY: Array[Color] = [Color("eac675"), Color("c2a161"), Color("c2a161"), Color("ae9159")]

var _stage: Control
var _picture: TextureRect
var _fit: Control
var _slots: Control
## The fires burning in the town shown, over the lots (FUN_00080090's ten slots at +0x69fc): each
## [lot index, film]. They go round until the town is left (FUN_0007f090 closes them, set_active) or
## a newer fire takes the oldest slot, and outlive refresh(), which builds the lots again.
var _fire_layer: Control
var _fires: Array = []
## The port and look the fires were placed for: another look places them again.
var _fires_key := ""
const FIRE_SLOTS := 10
var _build: Control
var _build_art: TextureRect
var _build_banner: NinePatchRect
var _catcher: Button
var _prod: Control
var _confirm: QuestionBox
var _build_cells: Array = []
## The lot sheets of the town now shown (_sheets_town), by suffix. A sheet is 17 MB upscaled and its
## lit twin 8, so the ones of towns left behind go back to Style, whose budget lets go of them.
var _sheets: Dictionary = {}
var _sheets_town := -1
var _signature := ""
## A plot just set alight; its fire starts once the town is drawn again.
var pending_fire := -1
var _town_scenes: Array = []
var _open_plot := -1
var _world: World
var _port_id := ""
var selected_good := ""
## The 3D town behind the lots while "Grafikk: ny" is on (GraphicsOptions, notes/overhaul2.md), as
## the harbor's: drawn at the window's own pixels, built once for a town and kept.


func _ready() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 1
	add_child(layer)
	_stage = Control.new()
	_stage.set_anchors_preset(Control.PRESET_FULL_RECT)
	_stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(_stage)
	_stage.resized.connect(_layout)

	var backing := ColorRect.new()
	backing.set_anchors_preset(Control.PRESET_FULL_RECT)
	backing.color = Color("071018")
	backing.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stage.add_child(backing)

	_picture = TextureRect.new()
	_picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.stretch_mode = TextureRect.STRETCH_SCALE
	_picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stage.add_child(_picture)
	SideStrips.under(_picture, false, SideStrips.Fill.AMBIENT)

	_fit = Control.new()
	_fit.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.size = PICTURE_SIZE
	_stage.add_child(_fit)
	# The full-screen exit area with the door cursor (0x7f600). Lots and panels sit on it. The
	# original has no inner block here, so all bare ground leaves; by the player's wish only the
	# harbor's 32-pixel edge does.
	var exit := _flat_button(Rect2(Vector2.ZERO, PICTURE_SIZE), "")
	exit.set_meta("cursor", Style.CURSOR_DOOR)
	exit.pressed.connect(func() -> void:
		if selected_good == "":
			leave.emit())
	_fit.add_child(exit)
	var inside := Control.new()
	inside.position = Vector2(EXIT_EDGE, EXIT_EDGE)
	inside.size = PICTURE_SIZE - Vector2(EXIT_EDGE, EXIT_EDGE) * 2.0
	inside.mouse_filter = Control.MOUSE_FILTER_STOP
	inside.set_meta("cursor", Style.CURSOR_ARROW)
	_fit.add_child(inside)
	_slots = Control.new()
	_slots.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(_slots)
	_fire_layer = Control.new()
	_fire_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(_fire_layer)
	_build = Control.new()
	_build.mouse_filter = Control.MOUSE_FILTER_STOP
	_build.position = BUILD_PANEL
	_build.size = Vector2(453, 105)
	_build.set_meta("cursor", Style.CURSOR_ARROW)
	_fit.add_child(_build)
	_add_art(_build, "res://assets/dialogs/confirm.png", Vector2(453, 105))
	_build_art = _build.get_child(-1)
	# "Grafikk: ny" draws the overhaul's banner there instead (Style.banner).
	_build_banner = Style.banner(Vector2(453, 105))
	_build.add_child(_build_banner)
	# An open panel closes when the click lands outside it.
	_catcher = _flat_button(Rect2(Vector2.ZERO, PICTURE_SIZE), "")
	_catcher.set_meta("cursor", Style.CURSOR_ARROW)
	_catcher.visible = false
	_catcher.pressed.connect(_shut_factory)
	_fit.add_child(_catcher)
	_prod = Control.new()
	_prod.visible = false
	_prod.mouse_filter = Control.MOUSE_FILTER_STOP
	_prod.size = PROD_SIZE
	_prod.set_meta("cursor", Style.CURSOR_ARROW)
	_fit.add_child(_prod)
	_confirm = QuestionBox.new()
	_confirm.set_meta("cursor", Style.CURSOR_ARROW)
	_confirm.answered.connect(func(yes: bool) -> void:
		if yes:
			_confirm_burn()
		else:
			_cancel_burn())
	_fit.add_child(_confirm)
	_load_scenes()


func set_active(on: bool) -> void:
	if _stage != null:
		_stage.visible = on
	process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED
	if not on:
		_close_factory()
		_clear_fires()
		_fires_key = ""


func refresh(world: World, port_id: String) -> void:
	var port := world.port_by_id(port_id)
	if port.is_empty():
		return
	_world = world
	_port_id = port_id
	if selected_good != "" and selected_good not in port["produces"]:
		selected_good = ""
	var town_index := int(port.get("town", -1))
	var ruins: Array = port.get("plot_ruins", [])
	var signature := "%s|%s|%s|%s|%s|%d|%s" % [
		port_id, town_index, selected_good, "|".join(port["plots"]), "|".join(ruins), world.gold, GraphicsOptions.scenes
	]
	if signature == _signature:
		return
	_signature = signature
	_show_town(town_index)
	_build_banner.visible = GraphicsOptions.scenes
	_build_art.visible = not GraphicsOptions.scenes
	# The board's picture for the look now on ("Grafikk" may have been switched since it was made).
	Style.redress(_build_art)
	_fill_build(world, port, town_index)
	for child in _slots.get_children():
		_discard(child)
	var scene: Array = _scene_slots(town_index)
	var fires_key := "%s|%s" % [port_id, GraphicsOptions.scenes]
	if fires_key != _fires_key:
		# Another look draws the lots elsewhere: the same fires again, placed for it.
		var burning: Array = []
		if _fires_key.get_slice("|", 0) == port_id:
			for fire in _fires:
				burning.append(fire[0])
		_clear_fires()
		_fires_key = fires_key
		for index in burning:
			play_fire.call_deferred(index, scene)
	if pending_fire >= 0:
		play_fire.call_deferred(pending_fire, scene)
		pending_fire = -1
	for i in port["plots"].size():
		_add_plot(port, i, scene, town_index)
	if _open_plot >= 0:
		var standing := ""
		if _open_plot < port["plots"].size():
			standing = str(port["plots"][_open_plot])
		if standing == "":
			_close_factory()
		else:
			_fill_factory(world, port)
	_layout()


func _load_scenes() -> void:
	var parsed = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/towns.json"))
	if parsed is Dictionary:
		_town_scenes = parsed.get("scenes", [])


func _scene_slots(town_index: int) -> Array:
	if town_index < 0 or town_index >= _town_scenes.size():
		return []
	var scene = _town_scenes[town_index]
	return scene if scene is Array else []


## The town's pictures for Style.prefetch: both lot sheets and its background, or in "Grafikk: ny"
## its rendered view with the wings and the depth of its objects in the background's place.
static func picture_paths(town_index: int) -> Array:
	if town_index < 0:
		return []
	var paths := ["res://assets/town/lots/m%02d.png" % town_index, "res://assets/town/lots/m%02dh.png" % town_index]
	var view := town_view(town_index)
	if view != "":
		paths.append_array([view, view.replace(".jpg", "_left.jpg"), view.replace(".jpg", "_right.jpg"), view.replace(".jpg", "_depth.png")])
	else:
		paths.append("res://assets/town/mback%02d.png" % town_index)
	return paths


## The two factory kinds of "Grafikk: ny" at the user's town picture's slant (tools/comfyui/town/
## make_factories.py), now on the town's build buttons; over a rendered view the lots draw the view's
## own slants (VIEW_FACTORY).
const TOWN_FACTORY := "res://assets/town/ny/factory/%s.png"


## Town views built in 3D and rendered (2026-12-08, tools/blender/town_view.py from the layouts in
## tools/comfyui/town/views/, cut by slice_view.py): the original's own view, so its lots stand where
## the original has them (towns.json, unspread), with wings cut from the same render for wide windows.
## Town t's picture is MBACK t: set t / 10, ground t % 10. views/viewGG.jpg is ground GG in set 0's look;
## another set's look views/sS/viewGG.jpg. Set 4 is set 0 with small changes (its pictures
## differ by 5 to 9 of 255 on the mean, its lots stand on the same fields), so it draws set 0's, and
## set 5 is set 3 the same way (2 to 6 of 255), drawing set 3's (SET_LOOK). The looks are
## tools/comfyui/town/looks/sS.json. They replace the user's single town picture of 2026-11-20 and the
## live 3D town of 2026-11-10 (TownScene), both gone; a town without a view draws the classic picture.
const TOWN_VIEW_DIR := "res://assets/town/ny/views/"
const SET_LOOK := {4: 0, 5: 3}
static var _town_views: Dictionary = {}


static func town_view(town_index: int) -> String:
	if not GraphicsOptions.scenes or town_index < 0:
		return ""
	if not _town_views.has(town_index):
		var look := int(SET_LOOK.get(int(town_index / 10.0), int(town_index / 10.0)))
		var name := "view%02d.jpg" % (town_index % 10)
		var path := TOWN_VIEW_DIR + (name if look == 0 else "s%d/%s" % [look, name])
		_town_views[town_index] = path if ResourceLoader.exists(path) else ""
	return _town_views[town_index]


## The rendered views' camera (tools/blender/town_view.py: 10 up, looking 14 degrees down, 45
## degrees high, the picture's 640 x 480 its frame), so a factory stands on its lot in the view's own
## perspective: rendered at the slant nearest the camera's line to it (11 to 26 degrees,
## tools/comfyui/town/make_factories.py view), as large as the world's 2 units across at that depth,
## its base middle VIEW_LOT_DEPTH behind the lot's point (the original's lot's front edge).
const VIEW_EYE := 10.0
const VIEW_PITCH := 14.0
const VIEW_FOV := 45.0
const VIEW_FACTORY := "res://assets/town/ny/factory/view/%s.png"
const VIEW_FACTORY_TABLE := "res://assets/town/ny/factory/view/view.json"
## By the lot's class (1 to 3: the original's small, middle and large shapes on MPRODS).
const VIEW_FACTORY_SCALE := [0.72, 0.83, 0.95]
const VIEW_LOT_DEPTH := 0.8
## The original sizes a lot by its height on the picture (lot_percent), not by its distance, so its
## far lots are larger than true perspective and its near ones (all full size from 350 down) smaller.
## A factory meets that rule this share of the way (0 true perspective, 1 the original's sizes), the
## two agreeing at the picture's y VIEW_LOT_EVEN.
const VIEW_LOT_RULE := 0.5
const VIEW_LOT_EVEN := 250.0
static var _view_table: Dictionary = {}
## A view's objects' depth (VIEWNN_depth.png, town_view.py and slice_view.py: the distance along the
## camera's line to the nearest tree, house, fence or animal, over VIEW_DEPTH_MAX, as red and green
## bytes). A factory's pixel is not drawn where something in the picture stands nearer than the
## factory's front, so the picture's own trees and houses show in front of it.
const VIEW_DEPTH_MAX := 400.0
const VIEW_DEPTH_SHADER := """
shader_type canvas_item;
uniform sampler2D depth_map : filter_nearest, repeat_disable;
uniform vec2 rect_pos;
uniform vec2 rect_size;
uniform float near_edge;
void fragment() {
	// COLOR comes in already multiplied by the texture.
	vec4 c = COLOR;
	vec3 d = texture(depth_map, rect_pos + UV * rect_size).rgb;
	if ((d.r * 65280.0 + d.g * 255.0) / 65535.0 < near_edge) {
		c.a = 0.0;
	}
	COLOR = c;
}
"""
static var _view_depth_shader: Shader


static func view_depth_shader() -> Shader:
	if _view_depth_shader == null:
		_view_depth_shader = Shader.new()
		_view_depth_shader.code = VIEW_DEPTH_SHADER
	return _view_depth_shader


static func view_table() -> Dictionary:
	if _view_table.is_empty() and FileAccess.file_exists(VIEW_FACTORY_TABLE):
		var parsed = JSON.parse_string(FileAccess.get_file_as_string(VIEW_FACTORY_TABLE))
		if parsed is Dictionary:
			_view_table = parsed
	return _view_table


static func _view_axes() -> Array:
	var pitch := deg_to_rad(VIEW_PITCH)
	return [Vector3.RIGHT, Vector3(0, cos(pitch), -sin(pitch)), Vector3(0, sin(pitch), cos(pitch)), 240.0 / tan(deg_to_rad(VIEW_FOV / 2.0))]


## A point of a rendered view's picture on its ground (x right, y away, z up).
static func view_ground(point: Vector2) -> Vector3:
	var axes := _view_axes()
	var ray: Vector3 = axes[0] * ((point.x - 320.0) / axes[3]) + axes[1] + axes[2] * ((240.0 - point.y) / axes[3])
	return Vector3(0, 0, VIEW_EYE) + ray * (-VIEW_EYE / ray.z)


static func view_picture(at: Vector3) -> Vector2:
	var axes := _view_axes()
	var v := at - Vector3(0, 0, VIEW_EYE)
	var depth := v.dot(axes[1])
	return Vector2(320.0 + v.dot(axes[0]) / depth * axes[3], 240.0 - v.dot(axes[2]) / depth * axes[3])


## The factory sprite for a lot of a rendered view, where it goes and the depth of its front:
## [name stem, Rect2, depth] or [].
static func view_factory(point: Vector2, shape: String, size_class: int) -> Array:
	var table := view_table()
	if table.is_empty():
		return []
	var base := view_ground(point) + Vector3(0, VIEW_LOT_DEPTH, 0)
	var v := base - Vector3(0, 0, VIEW_EYE)
	var slant := rad_to_deg(atan2(-v.z, Vector2(v.x, v.y).length()))
	var best := int(table["slants"][0])
	for each in table["slants"]:
		if absf(float(each) - slant) < absf(float(best) - slant):
			best = int(each)
	var stem := "%s_%d" % [shape, best]
	var sprite: Dictionary = table["sprites"].get(stem, {})
	if sprite.is_empty():
		return []
	var axes := _view_axes()
	var world_scale := float(VIEW_FACTORY_SCALE[clampi(size_class, 1, 3) - 1]) * view_lot_rule(point.y)
	var scale := (float(axes[3]) / v.dot(axes[1])) / float(table["px_per_unit"]) * world_scale
	var anchor := Vector2(sprite["anchor"][0], sprite["anchor"][1])
	var size := Vector2(sprite["size"][0], sprite["size"][1])
	# Its front: the model is 2 units across, so its nearest corner is about one unit nearer.
	return [stem, Rect2(view_picture(base) - anchor * scale, size * scale), v.dot(axes[1]) - world_scale]


## Where a view's factory sprite can be clicked: on the building. Its shadow, long in the views' low
## sun (never darker than half: make_factories.py's VIEW_SHADOW), lies over the lot beside it.
static var _view_bodies: Dictionary = {}


static func _view_body(stem: String) -> BitMap:
	if not _view_bodies.has(stem):
		var picture := Style.art(VIEW_FACTORY % (stem + "_0"))
		var image := picture.get_image() if picture != null else null
		var body: BitMap = null
		if image != null and not image.is_empty():
			if image.is_compressed():
				image.decompress()
			body = BitMap.new()
			body.create_from_image_alpha(image, 0.75)
		_view_bodies[stem] = body
	return _view_bodies[stem]


## How much larger (or smaller) than true perspective a factory is drawn at the picture's y
## (VIEW_LOT_RULE): the original's lot size against the view's perspective, both taken against y
## VIEW_LOT_EVEN, to that share. A ground point's depth along the camera's line depends on its y only.
static func view_lot_rule(y: float) -> float:
	var axes := _view_axes()
	var depth := func(at_y: float) -> float: return (view_ground(Vector2(320, at_y)) - Vector3(0, 0, VIEW_EYE)).dot(axes[1])
	var original := float(lot_percent(int(y))) / float(lot_percent(int(VIEW_LOT_EVEN)))
	var perspective: float = depth.call(VIEW_LOT_EVEN) / depth.call(y)
	return pow(original / perspective, VIEW_LOT_RULE)


## A rendered view's wings for wide windows, cut from the same render (viewGG_left.jpg, _right.jpg).
var _wings: Array[TextureRect] = []


func _show_town(town_index: int) -> void:
	var view := town_view(town_index)
	SideWings.show(_picture, _wings, [view.replace(".jpg", "_left.jpg"), view.replace(".jpg", "_right.jpg")] if view != "" else [])
	if town_index < 0:
		_picture.texture = null
		return
	if view != "":
		_picture.texture = Style.art(view)
		return
	var path := "res://assets/town/mback%02d.png" % town_index
	var texture = Style.art(path)
	if texture is Texture2D:
		_picture.texture = texture


# FUN_0007f510 picks MPRODS0–6 by port byte +0x15d, which is map byte 298, the tens
# digit of the town picture. tools/bake_lots.py bakes m<town> from MPRODS(town / 10).
# The "h" sheet is chunk 1, drawn while the mouse is over the lot.
func _sheet(town_index: int, suffix := "") -> Texture2D:
	if town_index != _sheets_town:
		_sheets.clear()
		_sheets_town = town_index
	var key := "%d%s" % [town_index, suffix]
	if _sheets.has(key):
		return _sheets[key]
	var path := "res://assets/town/lots/m%02d%s.png" % [town_index, suffix]
	var texture = Style.art(path)
	if texture is Texture2D:
		_sheets[key] = texture
		return texture
	return null


func _cell(sheet: Texture2D, frame: int) -> AtlasTexture:
	var atlas := AtlasTexture.new()
	atlas.atlas = sheet
	atlas.region = Rect2(frame * SLOT_SIZE.x, 0, SLOT_SIZE.x, SLOT_SIZE.y)
	return atlas


## The pennant on a free lot and over a ruin: the look's own (PENNANT), else the sheet's frame.
func _pennant(sheet: Texture2D) -> Texture2D:
	if GraphicsOptions.scenes and ResourceLoader.exists(PENNANT_NY):
		var drawn := Style.art(PENNANT)
		if drawn != null:
			return drawn
	return _cell(sheet, FLAG_FRAME)


## Off the screen at once, freed later: a click can rebuild the very button it came from, and a
## node can't be freed while it is sending its signal.
func _discard(child: Node) -> void:
	child.get_parent().remove_child(child)
	child.queue_free()


## The two build buttons on the scroll. The armed one keeps its lit lot picture.
func _fill_build(world: World, port: Dictionary, town_index: int) -> void:
	for child in _build_cells:
		_discard(child)
	_build_cells.clear()
	var produces: Array = port["produces"]
	var sheet := _sheet(town_index)
	var lit := _sheet(town_index, "h")
	for slot in mini(produces.size(), BUILD_BUTTONS.size()):
		var good_id := str(produces[slot])
		var good: Dictionary = world.goods.get(good_id, {})
		var at := BUILD_BUTTONS[slot] - BUILD_PANEL
		var frame := (slot * 3 + 1) * 5 + Balance.player_nation
		var button := TextureButton.new()
		button.focus_mode = Control.FOCUS_NONE
		button.ignore_texture_size = true
		button.stretch_mode = TextureButton.STRETCH_KEEP_CENTERED
		button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		if sheet != null:
			button.texture_normal = _cell(lit if good_id == selected_good and lit != null else sheet, frame)
		if lit != null:
			button.texture_hover = _cell(lit, frame)
		if GraphicsOptions.scenes:
			# "Grafikk: ny": the button shows the new factory of its kind (a for the first good, b for
			# the second, as on the lots) in the player's colour, lit while armed or under the mouse.
			var shape := "a" if slot == 0 else "b"
			var nation := clampi(Balance.player_nation, 0, 4)
			var plain: Texture2D = Style.art(TOWN_FACTORY % ("%s_%d" % [shape, nation]))
			var bright: Texture2D = Style.art(TOWN_FACTORY % ("%s_%d_lit" % [shape, nation]))
			button.texture_normal = bright if good_id == selected_good else plain
			button.texture_hover = bright
			button.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_CENTERED
			button.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		button.position = at
		button.size = BUILD_BUTTON_SIZE
		button.tooltip_text = GameText.text("MOUSE", "Prod")
		button.pressed.connect(_choose.bind(good_id))
		_add_build_cell(button)
		var text_x := at.x + BUILD_TEXT
		var name_label := _build_text(str(good.get("name", good_id)), Rect2(text_x, 387 - BUILD_PANEL.y, 112, 24), "body")
		Style.label_font(name_label, 3 if good_id == selected_good else 2)
		_add_build_cell(name_label)
		_add_build_cell(_build_text(GameText.text("DESCRIBE", "Baukosten"), Rect2(text_x, 409 - BUILD_PANEL.y, 110, 18), "body"))
		var icon := TextureRect.new()
		icon.texture = Style.good_icon(int(good.get("frame", 0)))
		icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		icon.position = Vector2(text_x, 425 - BUILD_PANEL.y)
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_add_build_cell(icon)
		var cost := Balance.coin(world.build_cost(_port_id, good_id))
		_add_build_cell(_build_text(cost, Rect2(text_x + 30, 428 - BUILD_PANEL.y, 80, 18), "body"))


func _add_build_cell(node: Control) -> void:
	_build.add_child(node)
	_build_cells.append(node)


func _build_text(text: String, rect: Rect2, face: String) -> Label:
	var label := Label.new()
	label.text = text
	label.position = rect.position
	label.size = rect.size
	label.clip_text = true
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label(label, 16)
	var letters := GFont.face(face)
	label.add_theme_font_override("font", letters.font)
	# A face holds one size only; at another Godot draws its own white font instead.
	label.add_theme_font_size_override("font_size", letters.px)
	return label


## Plot n stands on the town's scene cell lot_cells[n].
func _lot_cell(port: Dictionary, index: int) -> int:
	var cells: Array = port.get("lot_cells", [])
	return int(cells[index]) if index < cells.size() else index


## FUN_0007f920 (1.3: 0x115030): a lot shrinks with distance. Its scene y of 350 or more is full
## size, 100 or less is 1 %, and between runs from the scene's first figure, 10 in every town.
static func lot_percent(y: int, least := LOT_LEAST) -> int:
	if y >= 350:
		return 100
	if y <= 100:
		return 1
	return clampi((y - 100) * 100 / 250 * (100 - least + 1) / 100 + least, 1, 100)


## The lot's point on the picture: the scene's own, in both looks (a rendered view is the original's
## own picture).
static func lot_point(entry: Array) -> Vector2:
	return Vector2(int(entry[1]), int(entry[2]))


func _lot_size(port: Dictionary, index: int, scene: Array) -> Vector2:
	var cell := _lot_cell(port, index)
	if cell < scene.size() and scene[cell] is Array and (scene[cell] as Array).size() >= 3:
		return (SLOT_SIZE * lot_percent(int(scene[cell][2])) / 100.0).floor().max(Vector2.ONE)
	return SLOT_SIZE


## The scene's point is the lot's bottom centre.
func _lot_spot(port: Dictionary, index: int, scene: Array) -> Vector2:
	var cell := _lot_cell(port, index)
	if cell < scene.size() and scene[cell] is Array and (scene[cell] as Array).size() >= 3:
		var size := _lot_size(port, index, scene)
		var point := lot_point(scene[cell])
		return Vector2(point.x - size.x / 2.0, point.y - size.y)
	return Vector2(48 + (index % 4) * 140, 80 + int(index / 4.0) * 90)


## What stands nearer than near (a depth along the view's camera line) in a rendered view's picture
## hidden from a node drawn over rect, so the picture's trees and houses show in front of it; null
## when the view has no depth map.
func _view_hide(town: int, rect: Rect2, near: float) -> ShaderMaterial:
	var depth_path := town_view(town).replace(".jpg", "_depth.png")
	if not ResourceLoader.exists(depth_path):
		return null
	var hide := ShaderMaterial.new()
	hide.shader = view_depth_shader()
	hide.set_shader_parameter("depth_map", load(depth_path))
	hide.set_shader_parameter("rect_pos", rect.position / PICTURE_SIZE)
	hide.set_shader_parameter("rect_size", rect.size / PICTURE_SIZE)
	hide.set_shader_parameter("near_edge", near / VIEW_DEPTH_MAX)
	return hide


## FUN_00081dd0 through FUN_00080090: MANIM1 over a burning site, going round as long as the town
## is shown (widget flags 0x835, bit 1; 1.3 pushes them at 0x1132d8; read 2026-12-12). Over a
## rendered view the film is ny's low-poly fire and stands on the burnt factory as the view draws it
## (view_fire).
func play_fire(index: int, scene: Array) -> void:
	var port := _world.port_by_id(_port_id)
	var fire := FilmLoop.new()
	if not fire.play("manim1", Vector2.ZERO, true):
		fire.free()
		return
	# FUN_00080090: ten slots; when all burn, the next fire takes the oldest one's.
	if _fires.size() >= FIRE_SLOTS:
		var oldest: Array = _fires.pop_front()
		if is_instance_valid(oldest[1]):
			_discard(oldest[1])
	var town := int(port.get("town", -1))
	var cell := _lot_cell(port, index)
	var on_view: Array = []
	if town_view(town) != "" and cell < scene.size() and scene[cell] is Array and (scene[cell] as Array).size() >= 3:
		var ruins: Array = port.get("plot_ruins", [])
		var good_id := str(port["plots"][index]) if index < port["plots"].size() else ""
		var ruin := str(ruins[index]) if index < ruins.size() else ""
		var produces: Array = port.get("produces", [])
		var shape := "a" if produces.find(good_id if good_id != "" else ruin) <= 0 else "b"
		on_view = view_fire(Vector2(int(scene[cell][1]), int(scene[cell][2])), shape, int(scene[cell][0]))
	if not on_view.is_empty():
		var shrink: float = on_view[1]
		fire.position = on_view[0]
		fire.scale = Vector2(shrink, shrink)
		fire.material = _view_hide(town, Rect2(fire.position, fire.size * shrink), on_view[2])
	else:
		# FUN_00081dd0 hands FUN_00080090 the lot's scale (+0x111), so the fire shrinks with the lot.
		var spot := _lot_spot(port, index, scene)
		var lot := _lot_size(port, index, scene)
		var shrink := lot.x / SLOT_SIZE.x
		fire.position = spot + (lot - Vector2(68, 56) * shrink) / 2.0
		fire.scale = Vector2(shrink, shrink)
	_fire_layer.add_child(fire)
	_fires.append([index, fire])


func _clear_fires() -> void:
	for fire in _fires:
		if is_instance_valid(fire[1]):
			_discard(fire[1])
	_fires.clear()


## Ny's fire film (tools/comfyui/films_ny/fire.py): its 68 x 56 frame is FIRE_UNITS of the view's
## units across, and its footprint's middle (the flames' foot) stands at FIRE_FOOT in it.
const FIRE_UNITS := 2.9
const FIRE_FOOT := Vector2(34, 50)


## Where ny's fire stands over a lot of a rendered view: its foot on the ground point the factory's
## sprite stands on (view_factory's anchor), at the sprite's scale, so it burns on the charred
## factory: [top left, scale, the factory front's depth], or [] when the lot has no sprite.
static func view_fire(point: Vector2, shape: String, size_class: int) -> Array:
	var placed := view_factory(point, shape, size_class)
	if placed.is_empty():
		return []
	var sprite: Dictionary = view_table()["sprites"][placed[0]]
	var rect: Rect2 = placed[1]
	var k := rect.size.x / float(sprite["size"][0])
	var ground := rect.position + Vector2(sprite["anchor"][0], sprite["anchor"][1]) * k
	var shrink := k * float(view_table()["px_per_unit"]) * FIRE_UNITS / 68.0
	return [ground - FIRE_FOOT * shrink, shrink, placed[2]]


func _add_plot(port: Dictionary, index: int, scene: Array, town_index: int) -> void:
	var button := TextureButton.new()
	button.focus_mode = Control.FOCUS_NONE
	button.ignore_texture_size = true
	button.stretch_mode = TextureButton.STRETCH_SCALE
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.set_meta("plot_index", index)
	var spot := _lot_spot(port, index, scene)
	button.position = spot
	button.size = _lot_size(port, index, scene)
	var good_id := str(port["plots"][index])
	var ruins: Array = port.get("plot_ruins", [])
	var ruin := str(ruins[index]) if index < ruins.size() else ""
	var size_class := 1
	var cell := _lot_cell(port, index)
	if cell < scene.size() and scene[cell] is Array and (scene[cell] as Array).size() >= 1:
		size_class = int((scene[cell] as Array)[0])
	var owners: Array = port.get("plot_owners", [])
	var builder := str(owners[index]) if index < owners.size() else "player"
	var frame := FLAG_FRAME
	if good_id != "":
		frame = _factory_frame(port, good_id, size_class, false, builder)
	elif ruin != "":
		# A ruin (plot kind 0x10) belongs to no one, so it takes the town's slot, nation 4.
		frame = _factory_frame(port, ruin, size_class, true, "neutral")
	# FUN_00082390 puts the pennants up on the free lots only once a build button is pressed:
	# on kind 0 and on a ruin, kind 0x10, where it holds the lot's fire and sets the pennant over
	# the ruin (0x8262a..0x8268e).
	button.visible = frame != FLAG_FRAME or selected_good != ""
	var sheet := _sheet(town_index)
	var pennant: TextureRect = null
	if sheet != null:
		button.texture_normal = _pennant(sheet) if frame == FLAG_FRAME else _cell(sheet, frame)
		if good_id == "" and ruin != "" and selected_good != "":
			pennant = TextureRect.new()
			pennant.texture = _pennant(sheet)
			pennant.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
			pennant.stretch_mode = TextureRect.STRETCH_SCALE
			pennant.size = button.size
			pennant.mouse_filter = Control.MOUSE_FILTER_IGNORE
			button.add_child(pennant)
	var lit := _sheet(town_index, "h")
	if lit != null and frame < 30:
		button.texture_hover = _cell(lit, frame)
	var town := int(port.get("town", -1))
	if (good_id != "" or ruin != "") and town_view(town) != "" and cell < scene.size():
		# Over a rendered view: the new factory of its kind (a for the town's first good, b for its
		# second, as on the build buttons) in the builder's colour (a ruin charred), at the view's slant,
		# stood on the lot in its perspective and hidden behind what stands nearer in the picture.
		var produces: Array = port.get("produces", [])
		var shape := "a" if produces.find(good_id if good_id != "" else ruin) <= 0 else "b"
		var placed := view_factory(Vector2(int(scene[cell][1]), int(scene[cell][2])), shape, size_class)
		if not placed.is_empty():
			var stem: String = placed[0]
			button.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
			if good_id != "":
				var nation := clampi(Balance.nation_index(builder), 0, 4)
				button.texture_normal = Style.art(VIEW_FACTORY % ("%s_%d" % [stem, nation]))
				button.texture_hover = Style.art(VIEW_FACTORY % ("%s_%d_lit" % [stem, nation]))
			else:
				button.texture_normal = Style.art(VIEW_FACTORY % (stem + "_burnt"))
				button.texture_hover = null
			button.position = (placed[1] as Rect2).position
			button.size = (placed[1] as Rect2).size
			button.texture_click_mask = _view_body(stem)
			button.material = _view_hide(town, placed[1], placed[2])
			if pennant != null:
				# The pennant stays on the lot, where a free lot's stands, as the sheet's frames
				# share one cell; the burnt factory stands larger at the view's slant.
				pennant.position = spot - button.position
	button.pressed.connect(_on_slot.bind(index, good_id != ""))
	if good_id != "":
		button.tooltip_text = GameText.text("MOUSE", "Produktionsstaetten")
		button.mouse_entered.connect(building_touched.emit)
	_slots.add_child(button)


# FUN_00081560. The chunk is
# (clamp(choice - 1, 0, 1) * 3 + clamp(size - 1, 0, 2)) * 5 + clamp(nation, 0, 4).
# Choice 1 or 2 is which of the two build buttons was armed (object +0x1092).
# Size is the scene slot's class, 1..3. Nation is the builder's byte +0x3036, and the town
# (5) is held to 4.
# The ruins are not in that function. The sheet's second half is laid out by nation: frames 30..59
# hold six ruins for each of the five colours in turn (red, blue, yellow, green, the town's grey),
# each block in the same building order, so a ruin is 30 + nation x 6 + building. A ruin belongs
# to no one and takes the grey block.
func _factory_frame(port: Dictionary, good_id: String, size_class: int, burnt: bool, builder := "player") -> int:
	var produces: Array = port.get("produces", [])
	var choice := produces.find(good_id)
	if choice < 0:
		choice = 0
	var pose := clampi(choice, 0, 1)
	var size := clampi(size_class - 1, 0, 2)
	var nation := clampi(Balance.nation_index(builder), 0, 4)
	if burnt:
		return 30 + nation * 6 + pose * 3 + size
	return (pose * 3 + size) * 5 + nation


## 1.3 0x113340: a built lot clicks (0x11366b) and opens its panel, or shuts it when it is open.
func _on_slot(index: int, occupied: bool) -> void:
	if occupied:
		Voices.ui()
		if index == _open_plot and _prod != null and _prod.visible:
			_close_factory()
			return
		_open_plot = index
		_confirm.visible = false
		if _world != null:
			_fill_factory(_world, _world.port_by_id(_port_id))
		return
	plot_clicked.emit(index)


## FUN_00081730, the production site.
func _fill_factory(world: World, port: Dictionary) -> void:
	if port.is_empty() or _open_plot < 0 or _open_plot >= port["plots"].size():
		return
	for child in _prod.get_children():
		_discard(child)
	_add_art(_prod, "res://assets/dialogs/factory.png", PROD_SIZE)
	var good_id := str(port["plots"][_open_plot])
	var good: Dictionary = world.goods.get(good_id, {})
	var lot: Control = _slots.get_child(_open_plot) if _open_plot < _slots.get_child_count() else null
	var lot_x := lot.position.x if lot != null else 0.0
	_prod.position = Vector2(PROD_RIGHT if lot_x < PROD_SPLIT else PROD_LEFT, PROD_Y)
	# 0x81922..0x81938: the good's name at +0x28, +0xe in face 2.
	_prod.add_child(_build_text(str(good.get("name", good_id)), Rect2(0x28, 0x0e, 140, 24), "medium"))
	var flag := TextureRect.new()
	var site_owners: Array = port.get("plot_owners", [])
	var site_owner := str(site_owners[_open_plot]) if _open_plot < site_owners.size() else "player"
	flag.texture = Style.sheet_region(Balance.flag_sheet(), Balance.flag_frame(site_owner), Vector2i(48, 32), 19)
	flag.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	flag.position = Vector2(0xcc, 0x0e)
	flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_prod.add_child(flag)
	# 0x81956: one icon, or the same one twice on a lot with plot bit 0x40 or 0x80.
	var lot_flags: Array = port.get("lot_flags", [])
	var good_land := _open_plot < lot_flags.size() and int(lot_flags[_open_plot]) != 0
	for icon_x in ([0x3d, 0x5b] if good_land else [0x4c]):
		var icon := TextureRect.new()
		icon.texture = Style.good_icon(int(good.get("frame", 0)))
		icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		icon.position = Vector2(icon_x, 0x5e)
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_prod.add_child(icon)
	_prod.add_child(_build_text(GameText.text("DESCRIBE", "Produktion"), Rect2(0x99, 0x34, 120, 18), "body"))
	_gauge(_prod, PROD_BAR, world.site_productivity(port, _open_plot) * int(PROD_BAR_WIDTH) / 100)
	_prod.add_child(_build_text(GameText.text("DESCRIBE", "Prodkosten"), Rect2(0x99, 0x5b, 120, 18), "body"))
	# FUN_000d1180: the price for a whole month, whatever the map's round; a round pays TimeFact of it.
	var month_cost := int(world.site_cost(str(good.get("id", ""))) / Balance.time_fact)
	_prod.add_child(_build_text(Balance.coin(month_cost) + GameText.text("DESCRIBE", "pro Monat"), Rect2(0x99, 0x6d, 130, 18), "body"))
	if world.may_burn(port, _open_plot):
		var demolish := TextureButton.new()
		demolish.texture_normal = Style.art("res://assets/town/demolish.png")
		demolish.texture_hover = Style.art("res://assets/town/demolish_lit.png")
		demolish.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		demolish.position = Vector2(0xa1, 0x10)
		demolish.size = Vector2(24, 24)
		demolish.tooltip_text = "Demolish the building"
		demolish.focus_mode = Control.FOCUS_NONE
		demolish.pressed.connect(_ask_burn)
		_prod.add_child(demolish)
	_prod.visible = true
	_catcher.visible = true


func _gauge(parent: Control, at: Vector2, fill: float) -> void:
	for line in 4:
		var empty := ColorRect.new()
		empty.color = GAUGE_EMPTY[line]
		empty.position = at + Vector2(0, line)
		empty.size = Vector2(PROD_BAR_WIDTH, 1)
		empty.mouse_filter = Control.MOUSE_FILTER_IGNORE
		parent.add_child(empty)
		var full := ColorRect.new()
		full.color = GAUGE_GREEN[line]
		full.position = at + Vector2(0, line)
		full.size = Vector2(fill, 1)
		full.mouse_filter = Control.MOUSE_FILTER_IGNORE
		parent.add_child(full)


func _add_art(parent: Control, path: String, size: Vector2) -> void:
	var art := TextureRect.new()
	var texture = Style.art(path)
	if texture is Texture2D:
		art.texture = texture
	art.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.stretch_mode = TextureRect.STRETCH_SCALE
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	art.position = Vector2.ZERO
	art.size = size
	parent.add_child(art)


func _flat_button(rect: Rect2, tip: String) -> Button:
	var button := Button.new()
	button.flat = true
	button.focus_mode = Control.FOCUS_NONE
	button.position = rect.position
	button.size = rect.size
	button.tooltip_text = tip
	var empty := StyleBoxEmpty.new()
	for state in ["normal", "hover", "pressed", "focus"]:
		button.add_theme_stylebox_override(state, empty)
	return button


## "Haus zerstoeren?" in the yes/no box. The panel's demolish icon clicks first (1.3 0x113514).
func _ask_burn() -> void:
	Voices.ui()
	_prod.visible = false
	_confirm.ask(GameText.text("INFO", "Haus zerstoeren?"))


func _cancel_burn() -> void:
	_confirm.visible = false
	_prod.visible = _open_plot >= 0


func _confirm_burn() -> void:
	var index := _open_plot
	_close_factory()
	if index >= 0:
		plot_clicked.emit(index)


## 1.3 0x11374f: with a panel open, a click off it or Escape clicks and shuts it.
func _shut_factory() -> void:
	Voices.ui()
	_close_factory()


func factory_open() -> bool:
	return _open_plot >= 0 and _prod != null and _prod.visible


func _close_factory() -> void:
	_open_plot = -1
	if _prod != null:
		_prod.visible = false
	if _confirm != null:
		_confirm.visible = false
	if _catcher != null:
		_catcher.visible = false


## FUN_00081030: with a building in hand a click off the lots does nothing, and the right
## button or Escape puts it down (FUN_000826a0 takes the pennants in).
func _input(event: InputEvent) -> void:
	if _stage == null or not _stage.visible:
		return
	var right: bool = event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT
	var escape: bool = event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE
	if escape and selected_good == "" and factory_open():
		_shut_factory()
		get_viewport().set_input_as_handled()
		return
	if selected_good == "":
		return
	if right or escape:
		_choose("")
		get_viewport().set_input_as_handled()


func _choose(good_id: String) -> void:
	if good_id != "" and good_id != selected_good and _world != null:
		var refusal := _world.build_refusal(_port_id, good_id)
		if refusal != "":
			refused.emit(refusal)
			return
	# 1.3 0x113db0: a build button that can build enters build mode and clicks (0x113e1c, through
	# the thunk 0x137d30); short of gold or of a lot it shows mess17 or mess18 instead.
	if good_id != "":
		Voices.ui()
	selected_good = good_id
	_signature = ""
	good_chosen.emit(selected_good)
	if _world != null:
		refresh(_world, _port_id)


func _layout() -> void:
	if _picture == null or _stage == null or _fit == null:
		return
	var area := Rect2(0, BAR_HEIGHT, _stage.size.x, maxf(1.0, _stage.size.y - BAR_HEIGHT))
	var factor := minf(area.size.x / PICTURE_SIZE.x, area.size.y / PICTURE_SIZE.y)
	var size := PICTURE_SIZE * factor
	var origin := area.position + (area.size - size) * 0.5
	_picture.position = origin
	_picture.size = size
	SideWings.place(_picture, _wings)
	_fit.position = origin
	_fit.scale = Vector2(factor, factor)
	Style.spread_exits(_fit, _stage.size)


const Harbor := preload("res://src/view/port/harbor.gd")

class_name HarborScene
extends Node3D

## The harbor as a low-poly 3D scene (look E: faceted, no ink lines, sails set), drawn
## behind the 2D harbor's buttons and boards when the "Grafikk: ny" option is on (notes/overhaul2.md).
## It is built once for a port visit from the World and the port (build), and the parts that change
## while you stay are set from the harbor screen (show_fort, show_yard, show_moored, show_fleet,
## set_weather, light).
##
## Everything stands under the 2D harbor's button for it: the camera sees the original's 640 x 480
## picture as the 4:3 middle of the window (fit), and each building is seated so that its box seen
## through the camera has its middle on the middle of its button (_seat). picture_box gives that box
## for the check (.shots/check_overhaul2.gd).

const Harbor := preload("res://src/view/port/harbor.gd")

const PICTURE := Vector2(640, 480)
## The camera, pulled out to take in the whole bay as the original's picture does. Low and nearly
## level, so the horizon lies about a quarter down the picture with sky above it, as the original's
## and the user's reference pictures have it (2026-11-13); the shore still crosses the middle and the
## picture's foot still meets the ground where the steeper camera of M1-M9 had it.
const EYE := Vector3(2.0, 8.06, 28.06)
const AT := Vector3(2.0, 0.0, -8.0)
const FOV := 50.0
## About the size of the original's 50 x 40 ship sprites.
const SHIP_SCALE := 0.3
## Which way the 3D piers and the boats at them lie, and a ship until it is placed: bow to the right
## and turned away from the viewer, as the user's pictures have it (2026-11-13).
const HEADING := 0.75
## The chosen fleet's ships are turned further, seen from astern as the original's sprites are, which
## are 44 wide and 77 high: at HEADING a galleon was 74 wide, and those at the ten places
## (Harbor.SHIP_SLOTS) ran into each other (the owner, 2026-12-28; tests/harbor_ships_apart.gd).
const FLEET_HEADING := 1.4
## The hulls for sale at the user's picture's piers lie as its ships did: bow to the left, a little
## towards the viewer.
const PIER_HEADING := PI + 0.3
## A Tripo model of a hull type (tools/comfyui, made flat by tools/blender/tripo_to_flat.py) takes the
## place of the built one when it is there: bow along +x, keel at the builder's, vertex colours.
const TRIPO_SHIP := "res://assets/models/ships/tripo/%s.glb"
## The fort over the bare picture (Harbor.BACKDROP_BARE, which has no castle): a Tripo model made from
## the user's picture's castle, standing on y 0 with its front towards +z.
const TRIPO_FORT := "res://assets/models/buildings/tripo/fort.glb"
## How much of the Tripo fort's height each damage stage leaves, as HFORT's frames take it down (tower
## tops first, then the hall's roof and the parapets, breaches, the walls down to stumps); a ruin and
## the footings of a new fort keep less.
const FORT_STAGE_LEFT: Array[float] = [1.0, 0.86, 0.72, 0.6, 0.45, 0.3]
const FORT_RUIN_LEFT := 0.2
const FORT_FOOTINGS_LEFT := 0.12
## Turned so its left side shows, as the picture's castle stands.
const FORT_TURN := 3.14
## The yard over the bare picture (which has its yard taken out, its sand square kept): a Tripo model
## made from the picture's yard, the timber frame with a hull in it, the crib and the logs, its
## made-up sand block dropped (tools/comfyui/make_assets.py).
const TRIPO_YARD := "res://assets/models/buildings/tripo/shipyard.glb"
## Its width as converted, with the dropped block: what the picture's yard box spans.
const TRIPO_YARD_WIDTH := 9.0
## The kontor over the bare picture (which has it taken out, the market stalls kept): a Tripo model
## made from the picture's kontor, standing where the picture drew the house.
const TRIPO_KONTOR := "res://assets/models/buildings/tripo/kontor.glb"
## The house alone on the picture (the market button, Harbor.PICTURE_PARTS "market", spans the stalls too).
const KONTOR_BOX := Rect2(307, 146, 62, 62)
## Turned so its long front with the door faces the viewer and its gable the left, as the picture's.
const KONTOR_TURN := 3.14
## Where on the picture's yard box (its share across and down) the model's middle stands.
const YARD_SPOT := Vector2(0.36, 0.72)
## Its share of the picture's castle's width: turned, and with a fifth tower, the model reads larger
## than the castle at full width.
const FORT_SIZE := 0.85
## The yard is built at the ships' scale and drawn this much larger.
const YARD_SCALE := 1.7
## A ship sprite's waterline, as a share of its height down from its top (the side-on hulls for sale
## and GSHIPS' fleet ships both float about there).
const WATERLINE_SHARE := 0.8
## The original's two piers (HMOORING, drawn at MOORING_ORIGIN + (32, 30)): the upper deck from
## (1, 11) to (168, 5), the lower from (24, 58) to (175, 58).
const PIERS: Array = [[Vector2(1, 11), Vector2(168, 5)], [Vector2(24, 58), Vector2(175, 58)]]
const PIER_PICTURE := Vector2(232, 240)
const QUAY_LEVEL := 0.6
## Past this far everything is the horizon's colour (depth fog).
const FOG_END := 210.0
## The fort's places the building is seated for; a fort of more or fewer stands round the same middle.
const FORT_SEAT_PLACES := 8

const WATER_SHADER := """
shader_type spatial;
render_mode cull_disabled, depth_draw_always;
uniform vec4 shallow : source_color = vec4(0.35, 0.78, 0.74, 1.0);
uniform vec4 deep : source_color = vec4(0.1, 0.34, 0.52, 1.0);
uniform float wave = 0.18;
uniform float bands = 2.0;
uniform sampler2D depth_texture : hint_depth_texture, filter_nearest;
varying vec3 world;
void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h = sin(world.x * 0.55 + TIME * 1.1) * 0.5 + sin(world.z * 0.8 + TIME * 0.7) * 0.5
		+ sin((world.x + world.z) * 0.33 + TIME * 0.5) * 0.6;
	VERTEX.y += h * wave;
}
void fragment() {
	vec3 n = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	if (dot(n, VIEW) < 0.0) { n = -n; }
	NORMAL = n;
	// How far the ground lies under the surface: shallows in bands, a foam line at the shore.
	float scene = texture(depth_texture, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, scene, 1.0);
	v.xyz /= v.w;
	float below = clamp((VERTEX.z - v.z) / 2.2, 0.0, 1.0);
	float stepped = floor(below * bands) / bands;
	vec3 color = mix(shallow.rgb, deep.rgb, stepped);
	// A thin soft edge where the water meets the beach, not a white foam band.
	if (below < 0.035) { color = mix(color, vec3(0.86, 0.9, 0.86), 0.6); }
	ALBEDO = color;
	ALPHA = mix(0.75, 0.97, stepped);
	ROUGHNESS = 0.25;
	SPECULAR = 0.4;
}
"""

## Flat facets; flags (alpha 0.98, LowpolyBuilder.FLAG) wave by their distance from the pole (UV.x).
## `lit` brightens a lot under the mouse as the 2D sheet's lit frame does; `rim` lights a marked or
## touched ship: a little brighter, with warm light on the edges turned from the viewer (the user's
## pick of eight looks, 2026-11-20, over the outline shell that burst into shards on the Tripo hulls).
const FLAT_SHADER := """
shader_type spatial;
uniform float lit = 0.0;
uniform float rim = 0.0;
uniform float charred = 0.0;
void vertex() {
	if (COLOR.a > 0.975 && COLOR.a < 0.985) {
		VERTEX.z += sin(TIME * 6.0 - UV.x * 5.0) * 0.16 * UV.x;
		VERTEX.y += sin(TIME * 4.0 - UV.x * 4.0) * 0.04 * UV.x;
	}
}
void fragment() {
	// A burnt factory (charred) goes dark, with a little of its colour left.
	vec3 base = pow(COLOR.rgb, vec3(2.2));
	base = mix(base, vec3(dot(base, vec3(0.3, 0.5, 0.2))) * vec3(0.32, 0.27, 0.24), charred);
	ALBEDO = base * (1.0 + 0.9 * lit + 0.35 * rim);
	float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.5);
	EMISSION = vec3(0.3, 0.24, 0.14) * base * (lit * 4.0 + rim) + vec3(1.0, 0.86, 0.5) * edge * 1.6 * rim;
	ROUGHNESS = 0.95;
	SPECULAR = 0.2;
}
"""

const SKY_SHADER := """
shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled;
void fragment() { ALBEDO = pow(COLOR.rgb, vec3(2.2)); }
"""

## Drawn over the user's harbor picture (Harbor.backdrop, 2026-11-13: "nearly pixel perfect"): the
## picture is the land, the buildings and the sea; this scene draws only the ships (the fleet and the
## hulls for sale) and the fort's smoke, on a transparent background. Set before build().
var picture_mode := false
## Over the bare picture: its pier ships and its castle are taken out, so the fort is drawn in 3D.
var bare_mode := false
## The fort's and the yard's states are painted over the picture (Harbor.painted_buildings): the 3D
## fort, kontor and yard stay out; the fort's smoke still rises over its patch.
var painted := false
## The climate (LowpolyBuilder.CLIMATES) and the town's stage (1-7, the original's hback1..7).
var climate := "temperate"
var stage := 4
## The original's wind letter: a fair, b storm, c calm.
var weather := "a"
var holder := "player"
var has_yard := false
## Where things were seated: fort_at, kontor_at, yard_at, yard_turn, docks.
var places: Dictionary = {}

var _flat: ShaderMaterial
var _env: Environment
var _sun: DirectionalLight3D
var _camera: Camera3D
var _sky: ProceduralSkyMaterial
var _water_material: ShaderMaterial
var _dome: MeshInstance3D
var _clock := 0.0
var _people: Array = []
var _gulls: Array = []
## [node, rest position, rest rotation, phase] for everything that rides the swell.
var _afloat: Array = []
## The parts picture_box can name: "town", "fort", "market", "shipyard", and each ship's key.
var _parts: Dictionary = {}
var _fort: Node3D
var _yard: Node3D
var _moored: Dictionary = {}
var _fleet: Dictionary = {}
## Built meshes kept for every harbor: ships by hull, the yard by its state.
static var _ship_meshes: Dictionary = {}
static var _yard_meshes: Dictionary = {}
var _land: HarborLand
var _view_size := Vector2(1280, 960)


## The climate of a port, the remake's own (the original's seven pictures share one landscape). On
## world01, the real globe, by latitude and region: north above the Baltic's latitude, south round
## the Mediterranean, tropical between the tropics, temperate otherwise. On the made-up worlds by the
## port's y alone; world11, the Baltic, is north in its upper half and temperate below.
static func climate_for(chart_id: String, port: Dictionary) -> String:
	var at: Vector2 = port.get("map", Vector2.ZERO)
	if chart_id == "world11":
		return "north" if at.y < 240.0 else "temperate"
	if chart_id == "world01":
		# world01's chart: the equator at y 288, 0.31 degrees a pixel (Portsmouth 50.8 N at 124,
		# Batavia 6 S at 308, Kapstadt 34 S at 388).
		var latitude := (288.0 - at.y) * 0.31
		if absf(latitude) < 23.5:
			return "tropical"
		if latitude > 54.0:
			return "north"
		if latitude > 30.0 and latitude < 46.0 and at.x > 255.0 and at.x < 400.0:
			return "south"
		return "temperate"
	if at.y < 110.0:
		return "north"
	if at.y < 170.0 or at.y >= 370.0:
		return "temperate"
	if at.y < 215.0:
		return "south"
	return "tropical"


## The town's stage, as the 2D harbor picks hback1..7.
static func stage_for(port: Dictionary) -> int:
	return Balance.harbor_stage(int(port.get("town_level", 0)))


func _init() -> void:
	_flat = ShaderMaterial.new()
	_flat.shader = Shader.new()
	_flat.shader.code = FLAT_SHADER


## Builds the harbor of a port: the land, the town by its stage, the kontor, the quay and piers, the
## sky and the sea. The fort, the yard and the ships come with show_fort, show_yard and the rest.
func build(world: World, port: Dictionary, picked_climate := "", picked_stage := 0) -> void:
	climate = picked_climate if picked_climate != "" else climate_for(world.chart_id, port)
	stage = picked_stage if picked_stage > 0 else stage_for(port)
	holder = str(port.get("owner", "player"))
	has_yard = bool(port.get("has_shipyard", false))
	_land = land(climate, stage, has_yard, holder)
	places = _land.places
	LowpolyBuilder.set_climate(climate)
	_build_light()
	if picture_mode:
		# Over the user's harbor picture (Harbor.backdrop): only the ships, on a clear background.
		_env.background_mode = Environment.BG_CLEAR_COLOR
		_env.fog_enabled = false
		# Matte and a little dull, as the picture's ships: less sun, more fill, less saturation.
		_env.adjustment_saturation = 0.85
		_env.tonemap_exposure = 0.82
		_dome.visible = false
		if bare_mode and not painted and ResourceLoader.exists(TRIPO_KONTOR):
			_picture_kontor()
		return
	_instance(_land.terrain)
	_instance(_land.terrain_east)
	_instance(_land.far)
	_instance(_land.town)
	for part in _land.towns:
		_instance(part)
	_instance(_land.country)
	_instance(_land.sides)
	# The user's kontor model when there is one (LowpolyModels), else the built one.
	var kontor_model := LowpolyModels.node("kontor", 5.2)
	if kontor_model != null:
		add_child(kontor_model)
		kontor_model.rotation.y = 0.15
		_parts["market"] = kontor_model
	else:
		_parts["market"] = _instance(_land.kontor)
	_parts["market"].position = places["kontor_at"]
	_parts["market"].scale = Vector3.ONE * HarborLand.BUILDING_SCALE
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	_build_life(rng, _land.chimneys)
	_build_sea()


## The lands built or being built, by land_key; the oldest go past LAND_CACHE.
static var _lands: Dictionary = {}
static var _tasks: Dictionary = {}
const LAND_CACHE := 6


static func land_key(picked_climate: String, picked_stage: int, yard: bool, owner_name: String) -> String:
	return "%s|%d|%s|%s" % [picked_climate, picked_stage, yard, owner_name]


## Starts building a port's land on a worker thread, so entering the harbor finds it ready.
static func prepare(world: World, port: Dictionary) -> void:
	var key := land_key(climate_for(world.chart_id, port), stage_for(port), bool(port.get("has_shipyard", false)), str(port.get("owner", "player")))
	if _lands.has(key) or _tasks.has(key):
		return
	var made := HarborLand.new(climate_for(world.chart_id, port), stage_for(port), bool(port.get("has_shipyard", false)), str(port.get("owner", "player")))
	_tasks[key] = [WorkerThreadPool.add_task(made.build, false, "harbor land"), made]


## The land for these, from the cache, from its task (waiting for it), or built now.
static func land(picked_climate: String, picked_stage: int, yard: bool, owner_name: String) -> HarborLand:
	var key := land_key(picked_climate, picked_stage, yard, owner_name)
	var made: HarborLand = _lands.get(key)
	if made == null and _tasks.has(key):
		WorkerThreadPool.wait_for_task_completion(int(_tasks[key][0]))
		made = _tasks[key][1]
		_tasks.erase(key)
	if made == null:
		made = HarborLand.new(picked_climate, picked_stage, yard, owner_name)
		made.build(true)
	_lands.erase(key)
	_lands[key] = made
	while _lands.size() > LAND_CACHE:
		_lands.erase(_lands.keys()[0])
	return made


func _build_light() -> void:
	_env = Environment.new()
	_env.background_mode = Environment.BG_SKY
	_sky = ProceduralSkyMaterial.new()
	var sky := Sky.new()
	sky.sky_material = _sky
	_env.sky = sky
	_env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	# Look E: little fill, so the facets and shadows read; warm and neutral, not the lavender wash
	# the first harbor had (the user, 2026-11-10).
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.ambient_light_color = Color(0.88, 0.91, 0.94)
	_env.ambient_light_energy = 0.62
	# Haze by distance only: the harbor clear, the far hills fading into the horizon.
	_env.fog_enabled = true
	_env.fog_mode = Environment.FOG_MODE_DEPTH
	_env.fog_depth_begin = 70.0
	_env.fog_depth_end = FOG_END
	_env.fog_depth_curve = 2.2
	_env.fog_sky_affect = 0.0
	_env.adjustment_enabled = true
	# Soft daylight, as the user's reference pictures of 2026-11-13: muted, not saturated.
	_env.adjustment_saturation = 1.0
	_env.tonemap_exposure = 0.82
	_env.adjustment_contrast = 1.0
	var holder := WorldEnvironment.new()
	holder.environment = _env
	add_child(holder)
	_sun = DirectionalLight3D.new()
	_sun.shadow_enabled = true
	_sun.directional_shadow_max_distance = 80.0
	# A warm, low sun from the left, long shadows across the quay.
	_sun.rotation_degrees = Vector3(-32.0, 60.0, 0.0)
	add_child(_sun)
	_camera = Camera3D.new()
	_camera.fov = FOV
	_camera.position = EYE
	add_child(_camera)
	_camera.look_at_from_position(EYE, AT)
	_dome = MeshInstance3D.new()
	var sky_material := ShaderMaterial.new()
	sky_material.shader = Shader.new()
	sky_material.shader.code = SKY_SHADER
	_dome.material_override = sky_material
	_dome.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_dome)


## The camera for a window of this size: the original's picture is the 4:3 middle at the window's
## full height, or at its full width when the window is narrower than 4:3, as Harbor._layout fits it.
func fit(view_size: Vector2) -> void:
	_view_size = view_size
	if view_size.x / maxf(1.0, view_size.y) >= PICTURE.x / PICTURE.y:
		_camera.keep_aspect = Camera3D.KEEP_HEIGHT
		_camera.fov = FOV
	else:
		_camera.keep_aspect = Camera3D.KEEP_WIDTH
		_camera.fov = rad_to_deg(2.0 * atan(tan(deg_to_rad(FOV / 2.0)) * PICTURE.x / PICTURE.y))


## What a window of this size sees at its left and right edges that it should not: for each edge
## pixel below the horizon, its view ray must land on the land or the sea, or so far off that the
## fog has made it the horizon's colour. Returns the rows that fail, as text; empty when all is well.
func edge_gaps(view_pixels: Vector2i) -> Array[String]:
	var gaps: Array[String] = []
	var aspect := float(view_pixels.x) / view_pixels.y
	var t := tan(deg_to_rad(FOV / 2.0))
	var forward := (AT - EYE).normalized()
	var right := forward.cross(Vector3.UP).normalized()
	var up := right.cross(forward)
	var land := Rect2(-HarborLand.FAR_SIZE.x / 2.0, HarborLand.FAR_FRONT - HarborLand.FAR_SIZE.y, HarborLand.FAR_SIZE.x, HarborLand.FAR_SIZE.y)
	var sea := Rect2(-260.0, 40.0 - 170.0, 520.0, 340.0)
	for side in [-1.0, 1.0]:
		for row in range(0, view_pixels.y, 4):
			var dy := (1.0 - 2.0 * (row + 0.5) / view_pixels.y) * t
			var dx: float = side * aspect * t
			var ray := (forward + right * dx + up * dy).normalized()
			if ray.y >= -0.002:
				continue
			var hit := EYE + ray * (-EYE.y / ray.y)
			var spot := Vector2(hit.x, hit.z)
			if EYE.distance_to(hit) > FOG_END or land.has_point(spot):
				continue
			# On the sea, unless the land should be there: then the land's built edge shows (a cut).
			if sea.has_point(spot) and LowpolyBuilder._raw_height(hit.x, hit.z) < 0.0:
				continue
			gaps.append("%s edge, row %d: the ground ends at (%.0f, %.0f)" % ["left" if side < 0 else "right", row, hit.x, hit.z])
	return gaps


## The box a part of the scene covers on the original's 640 x 480 picture: "town", "fort",
## "market", "shipyard", or a ship's key (show_moored, show_fleet). Empty when the part is not shown.
func picture_box(part: String) -> Rect2:
	if part == "town":
		return HarborLand.box_on_picture(_land.town_box, Transform3D.IDENTITY)
	var node: Node3D = _parts.get(part)
	if node == null or not is_instance_valid(node) or not node.visible:
		return Rect2()
	var box := AABB()
	var first := true
	for mesh_node in [node] + node.find_children("*", "MeshInstance3D", true, false):
		if not mesh_node is MeshInstance3D or (mesh_node as MeshInstance3D).mesh == null:
			continue
		if (mesh_node as MeshInstance3D).has_meta("glow"):
			continue
		var part_box: AABB = (mesh_node as MeshInstance3D).global_transform * (mesh_node as MeshInstance3D).get_aabb()
		box = part_box if first else box.merge(part_box)
		first = false
	if first:
		return Rect2()
	return HarborLand.box_on_picture(box, Transform3D.IDENTITY)


func _instance(mesh: ArrayMesh, parent: Node = self) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = _flat
	parent.add_child(node)
	return node


## Rowboats at the piers and on the beach, people on the quay, gulls, chimney smoke.
func _build_life(rng: RandomNumberGenerator, chimneys: Array) -> void:
	var boat_st := LowpolyBuilder.begin()
	LowpolyBuilder.rowboat(boat_st)
	var boat_mesh := LowpolyBuilder.mesh_of(boat_st)
	var spots: Array = [[Vector3(1.4, 0, LowpolyBuilder.shore_z(1.4) + 1.0), 0.15]]
	if has_yard:
		var docks: Dictionary = places["docks"]
		var along: Vector3 = docks["along"]
		var toward: Vector3 = docks["toward"]
		for pier in docks["piers"]:
			spots.append([(pier[0] as Vector3) - along * 0.7 - toward * 0.1, HEADING + PI / 2.0])
	for spot in spots:
		var boat := _instance(boat_mesh)
		boat.position = spot[0]
		boat.rotation.y = spot[1]
		boat.scale = Vector3.ONE * 0.45
		_afloat.append([boat, boat.position, boat.rotation, rng.randf() * TAU])
	var fort_at: Vector3 = places["fort_at"]
	for dx in [2.6, 3.4]:
		var x: float = fort_at.x + float(places["fort_size"]) * 0.5 + dx
		var z := LowpolyBuilder.shore_z(x) - 0.5
		var boat := _instance(boat_mesh)
		boat.position = Vector3(x, _land.height(x, z) + 0.06, z)
		boat.rotation = Vector3(0.12, 1.3 + x * 0.3, 0.18)
		boat.scale = Vector3.ONE * 0.45
	var quay: Array = places["quay"]
	for i in 14:
		var fst := LowpolyBuilder.begin()
		LowpolyBuilder.figure(fst, LowpolyBuilder.CLOTHES[i % LowpolyBuilder.CLOTHES.size()])
		var person := _instance(LowpolyBuilder.mesh_of(fst))
		_people.append([person, rng.randf_range(float(quay[0]), float(quay[1])), rng.randf_range(0.6, 2.8), rng.randf_range(0.25, 0.6) * (1 if rng.randf() < 0.5 else -1), rng.randf() * TAU])
	var gull_st := LowpolyBuilder.begin()
	LowpolyBuilder.two_sided(gull_st, Vector3(0, 0, 0), Vector3(-0.35, 0.12, -0.5), Vector3(0.05, 0, -0.05), Color(0.95, 0.95, 0.95))
	LowpolyBuilder.two_sided(gull_st, Vector3(0, 0, 0), Vector3(-0.35, 0.12, 0.5), Vector3(0.05, 0, 0.05), Color(0.95, 0.95, 0.95))
	var gull_mesh := LowpolyBuilder.mesh_of(gull_st)
	for i in 7:
		var gull := _instance(gull_mesh)
		gull.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_gulls.append([gull, Vector3(rng.randf_range(-6, 10), rng.randf_range(5, 8), rng.randf_range(-6, 2)), rng.randf_range(2.0, 5.0), rng.randf() * TAU, rng.randf_range(0.25, 0.5)])
	for top in chimneys:
		add_child(smoke(top, 5, 0.16, Color(0.85, 0.85, 0.85, 0.7)))


## Smoke rising from a point: grey cubes that grow as they drift up and away.
static func smoke(top: Vector3, amount: int, puff_size: float, color: Color) -> CPUParticles3D:
	var particles := CPUParticles3D.new()
	var puff := BoxMesh.new()
	puff.size = Vector3.ONE * puff_size
	var grey := StandardMaterial3D.new()
	grey.albedo_color = color
	grey.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	puff.material = grey
	particles.mesh = puff
	particles.amount = amount
	particles.lifetime = 3.5
	particles.direction = Vector3(0.3, 1, 0)
	particles.spread = 12.0
	particles.gravity = Vector3(0.25, 0.35, 0)
	particles.initial_velocity_min = 0.3
	particles.initial_velocity_max = 0.5
	particles.scale_amount_min = 0.6
	particles.scale_amount_max = 1.6
	particles.position = top
	particles.preprocess = 3.0
	particles.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return particles


func _build_sea() -> void:
	var plane := PlaneMesh.new()
	# Wide and deep enough that a 32:9 window sees no edge of it.
	plane.size = Vector2(520, 340)
	plane.subdivide_width = 120
	plane.subdivide_depth = 86
	var water := MeshInstance3D.new()
	water.mesh = plane
	water.position = Vector3(0, 0, 40)
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_water_material = ShaderMaterial.new()
	_water_material.shader = Shader.new()
	_water_material.shader.code = WATER_SHADER
	water.material_override = _water_material
	add_child(water)
	set_weather(weather)


## The original's wind letter for the harbor (Harbor._weather_letter): a fair, b storm, c calm. Always
## day: the game has no time of day.
func set_weather(letter: String) -> void:
	weather = letter
	var grey := 0.8 if letter == "b" else 0.0
	var climate_sea := _sea_colors()
	var shallow: Color = climate_sea[0]
	var deep: Color = climate_sea[1]
	# Over the user's picture (picture_mode) there is no sea of its own.
	if _water_material != null:
		_water_material.set_shader_parameter("wave", {"a": 0.12, "b": 0.45, "c": 0.04}.get(letter, 0.12))
		_water_material.set_shader_parameter("shallow", shallow.lerp(Color(0.3, 0.42, 0.44), grey))
		_water_material.set_shader_parameter("deep", deep.lerp(Color(0.12, 0.18, 0.22), grey))
	# A warm low sun from the left.
	_sun.light_color = Color(1.0, 0.96, 0.9)
	_sun.light_energy = 1.15 * (1.0 - 0.5 * grey)
	_env.fog_density = 1.0 if letter == "b" else 0.7
	if letter == "b":
		_env.fog_depth_begin = 25.0
	# A pale clear sky, as the user's reference pictures (2026-11-13).
	var top := Color(0.5, 0.72, 0.86).lerp(Color(0.32, 0.34, 0.38), grey)
	var horizon := Color(0.8, 0.9, 0.92).lerp(Color(0.5, 0.52, 0.54), grey)
	var glow := Color(1.0, 0.95, 0.85).lerp(horizon, grey)
	# The sky blue up to the frame's top even at 32:9, a thin pale band at the horizon only.
	_dome.mesh = LowpolyBuilder.sky_dome(top, horizon, glow, -_sun.global_transform.basis.z if _sun.is_inside_tree() else Basis.from_euler(_sun.rotation) * Vector3.BACK, 11, 0.16)
	_env.fog_light_color = horizon
	_sky.sky_top_color = top
	_sky.sky_horizon_color = horizon
	_sky.ground_horizon_color = horizon
	_sky.ground_bottom_color = horizon


## The climate's sea: muted teal; grey-green in the north, clear blue-green in the south, turquoise
## in the tropics.
func _sea_colors() -> Array:
	# A muted blue-green with a pale band over the shallows (the user's reference, 2026-11-13).
	var shallow := Color(0.42, 0.62, 0.6)
	var deep := Color(0.16, 0.4, 0.48)
	match climate:
		"north":
			shallow = shallow.lerp(Color(0.32, 0.45, 0.46), 0.6)
			deep = deep.lerp(Color(0.12, 0.22, 0.28), 0.6)
		"south":
			shallow = shallow.lerp(Color(0.3, 0.64, 0.66), 0.6)
			deep = deep.lerp(Color(0.1, 0.3, 0.48), 0.5)
		"tropical":
			shallow = Color(0.32, 0.76, 0.72)
			deep = Color(0.08, 0.4, 0.52)
	return [shallow, deep]


# --- What changes while you stay -------------------------------------------------------------------

## The fort by its places and state: "standing" with a damage stage 0-5 (Harbor.FORT_DAMAGE_STEPS),
## "building" under scaffolding (an order or a repair; with no places, a new fort's footings), "ruin"
## with its smoke rising for as long as it lies in ruins (as the 2D ruin film loops), or "none".
## fall_seconds > 0 plays the fall when a fort seen standing turns to a ruin: the old fort sinks
## into the ruin in a cloud of dust over the 2D fall film's length (HFANIM, decision 6).
func show_fort(fort_places: int, state: String, damage_stage := 0, fall_seconds := 0.0) -> void:
	var look := "%d|%s|%d" % [fort_places, state, damage_stage]
	if _fort_look == look:
		return
	var was_up := _fort_look != "" and not _fort_look.contains("|ruin|") and not _fort_look.contains("|none|")
	_fort_look = look
	if _fort != null:
		if state == "ruin" and was_up and fall_seconds > 0.0:
			_collapse(_fort, fall_seconds)
		else:
			_fort.queue_free()
		_fort = null
		_parts.erase("fort")
	if state == "none":
		return
	if picture_mode and bare_mode and not painted and ResourceLoader.exists(TRIPO_FORT):
		_fort = _picture_fort(fort_places, state, damage_stage)
		_parts["fort"] = _fort
		return
	if picture_mode:
		# The picture draws the castle; a fort in ruins smokes over it, a damaged one a little.
		var plumes := 3 if state == "ruin" else mini(damage_stage, 3)
		if plumes == 0:
			return
		_fort = Node3D.new()
		add_child(_fort)
		_fort.position = HarborLand.on_ground(Harbor.picture_rect("fort").get_center(), 1.0)
		for k in plumes:
			var plume := smoke(Vector3(k * 1.2 - 1.2, 0.5, 0), 14, 0.4, Color(0.3, 0.29, 0.28, 0.75))
			plume.lifetime = 5.0
			_fort.add_child(plume)
		return
	var key := look + "|" + holder
	# The user's castle model for a standing, undamaged fort when there is one (LowpolyModels); the
	# damage stages, the scaffolding and the ruin stay built.
	var castle: Node3D = null
	if state == "standing" and damage_stage == 0:
		castle = LowpolyModels.node("castle", 3.0 + 0.35 * clampf(maxi(1, fort_places), 1, 14) + 1.5)
	if castle != null:
		add_child(castle)
		_fort = castle
	elif not _fort_meshes.has(key):
		var st := LowpolyBuilder.begin()
		var places_now := maxi(1, fort_places)
		var footings := state == "building" and fort_places <= 0
		LowpolyBuilder.fort(st, Vector3.DOWN * 0.1, places_now, state == "ruin" or footings, holder, damage_stage)
		if state == "building":
			LowpolyBuilder.scaffold(st, Vector3.DOWN * 0.1, places_now, 1.6 if footings else 3.2)
		_fort_meshes[key] = LowpolyBuilder.mesh_of(st)
	if castle == null:
		_fort = _instance(_fort_meshes[key])
	_fort.position = places["fort_at"]
	_fort.scale = Vector3.ONE * HarborLand.BUILDING_SCALE
	_parts["fort"] = _fort
	if state == "ruin":
		var size := 3.0 + 0.35 * clampf(fort_places, 1, 14)
		for spot in [Vector3(-0.25, 0.6, 0.1), Vector3(0.2, 0.5, -0.2), Vector3(0.05, 0.7, 0.3)]:
			var plume := smoke(spot * size, 14, 0.4, Color(0.3, 0.29, 0.28, 0.75))
			plume.lifetime = 5.0
			plume.initial_velocity_min = 0.5
			plume.initial_velocity_max = 0.9
			_fort.add_child(plume)


## The Tripo fort where the bare picture's castle stood and as wide, cut down to its damage stage,
## in scaffolding while it is built, a charred stump that smokes when in ruins.
func _picture_fort(fort_places: int, state: String, damage_stage: int) -> Node3D:
	var footings := state == "building" and fort_places <= 0
	var left: float = FORT_RUIN_LEFT if state == "ruin" else (FORT_FOOTINGS_LEFT if footings else FORT_STAGE_LEFT[clampi(damage_stage, 0, 5)])
	var key := "fort|%.2f" % left
	if not _fort_meshes.has(key):
		_fort_meshes[key] = _cut_below(_tripo_mesh(TRIPO_FORT), left)
	var node := _instance(_fort_meshes[key])
	if left < 1.0:
		# Cut open at the top: both sides of every face drawn, so the walls' insides show and not
		# the ground through them.
		var open := ShaderMaterial.new()
		open.shader = Shader.new()
		open.shader.code = FLAT_SHADER.replace("shader_type spatial;", "shader_type spatial;\nrender_mode cull_disabled;")
		open.set_shader_parameter("charred", 0.6 if state == "ruin" else 0.0)
		node.material_override = open
	var rect := Harbor.picture_rect("fort")
	var foot_y := rect.end.y - rect.size.y * 0.2
	node.position = HarborLand.on_ground(Vector2(rect.get_center().x, foot_y), 0.0)
	var across := HarborLand.on_ground(Vector2(rect.end.x, foot_y), 0.0).distance_to(HarborLand.on_ground(Vector2(rect.position.x, foot_y), 0.0))
	var width := (_fort_meshes[key] as ArrayMesh).get_aabb().size.x if left >= 1.0 else _tripo_mesh(TRIPO_FORT).get_aabb().size.x
	node.scale = Vector3.ONE * across / width * FORT_SIZE
	node.rotation.y = FORT_TURN
	if state == "building":
		var st := LowpolyBuilder.begin()
		var places_now := maxi(1, fort_places)
		LowpolyBuilder.scaffold(st, Vector3.DOWN * 0.1, places_now, 1.6 if footings else 3.2)
		var poles := _instance(LowpolyBuilder.mesh_of(st), node)
		# The builder's scaffolding stands round a fort of its own size, reaching 1.05 past its walls.
		poles.scale = Vector3.ONE * width / (3.0 + 0.35 * clampf(places_now, 1, 14) + 2.1)
	var plumes := 3 if state == "ruin" else mini(damage_stage, 3)
	for k in plumes:
		var plume := smoke(Vector3((k - 1) * width * 0.25, width * 0.15, 0), 14, 0.4 / node.scale.x, Color(0.3, 0.29, 0.28, 0.75))
		plume.lifetime = 5.0
		node.add_child(plume)
	return node


## The bare picture and the Tripo models loaded on worker threads from the game's start, so the first
## harbor entered does not decode them (about 26 ms on this Mac, the overhaul check's first cold entry
## over its limit); load() later takes the finished resource from the cache.
## Not without a display: the headless tests draw nothing and quit at once, and quitting while a
## threaded load runs crashed Godot on its way out (tests/fort_board.gd, 2026-11-20).
static func warm() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var paths: Array[String] = [Harbor.BACKDROP_BARE, TRIPO_FORT, TRIPO_YARD, TRIPO_KONTOR]
	paths.append_array(Harbor.WINGS)
	paths.append_array(["res://assets/town/ny/town.png", "res://assets/town/ny/wide/left.png", "res://assets/town/ny/wide/right.png"])
	for hull in Balance.YARD_HULLS:
		paths.append(TRIPO_SHIP % hull)
	for path in paths:
		if ResourceLoader.exists(path):
			ResourceLoader.load_threaded_request(path)


## A Tripo model's mesh, loaded once: its first surface copied without the import's compression.
static var _tripo_meshes: Dictionary = {}


static func _tripo_mesh(path: String) -> ArrayMesh:
	if not _tripo_meshes.has(path):
		var model := (load(path) as PackedScene).instantiate()
		var found := model.find_children("*", "MeshInstance3D", true, false)
		var mesh := ArrayMesh.new()
		if not found.is_empty():
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, (found[0] as MeshInstance3D).mesh.surface_get_arrays(0))
		model.free()
		_tripo_meshes[path] = mesh
	return _tripo_meshes[path]


## The mesh with every triangle that reaches above this share of its height left out.
static func _cut_below(mesh: ArrayMesh, share: float) -> ArrayMesh:
	if share >= 1.0 or mesh.get_surface_count() == 0:
		return mesh
	var arrays := mesh.surface_get_arrays(0)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var box := mesh.get_aabb()
	var top := box.position.y + box.size.y * share
	var kept := PackedInt32Array()
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(verts.size()))
	for i in range(0, index.size(), 3):
		if verts[index[i]].y <= top and verts[index[i + 1]].y <= top and verts[index[i + 2]].y <= top:
			kept.append_array([index[i], index[i + 1], index[i + 2]])
	arrays[Mesh.ARRAY_INDEX] = kept
	var cut := ArrayMesh.new()
	cut.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return cut


var _fort_look := ""
## The fall now playing: [node, seconds gone, its length, where it stood, is dust].
var _falling: Array = []


func _collapse(node: Node3D, seconds: float) -> void:
	var size := 3.0 + 0.35 * 8.0
	for spot in [Vector3(-0.3, 0.2, 0.3), Vector3(0.3, 0.2, 0.2), Vector3(0.0, 0.3, -0.2), Vector3(-0.1, 0.2, 0.45)]:
		var dust := smoke(node.position + spot * size, 26, 0.55, Color(0.62, 0.56, 0.47, 0.8))
		dust.lifetime = seconds * 0.6
		dust.preprocess = 0.0
		dust.spread = 70.0
		dust.initial_velocity_min = 0.6
		dust.initial_velocity_max = 1.6
		dust.scale_amount_max = 2.6
		add_child(dust)
		_falling.append([dust, 0.0, seconds, Vector3.ZERO, true])
	_falling.append([node, 0.0, seconds, node.position, false])


## True while a fall plays.
func falling() -> bool:
	return not _falling.is_empty()
var _yard_look := ""
## The shipwrights at work: [node, rest place, index]; they go round on the yard film's loop.
var _yard_workers: Array = []
## The 2D yard film's loop (HYARD, its frames over its rate), set by the harbor.
var work_seconds := 4.0


## The shipwrights: the two on the walk go along the hull and back, the two up the beach carry and
## stoop, once round in the 2D crane film's loop (decision 7).
func _work() -> void:
	var phase := fposmod(_clock / maxf(0.5, work_seconds), 1.0) * TAU
	for entry in _yard_workers:
		var worker: Node3D = entry[0]
		if not is_instance_valid(worker):
			continue
		var rest: Vector3 = entry[1]
		var k: int = entry[2]
		if k < 2:
			worker.position = rest + Vector3(sin(phase + k * PI) * 0.7, absf(sin(phase * 6.0)) * 0.04, 0)
			worker.rotation.y = PI / 2.0 + (0.0 if cos(phase + k * PI) > 0.0 else PI)
		else:
			worker.position = rest + Vector3(0, 0, sin(phase + k) * 0.5)
			worker.rotation.x = maxf(0.0, sin(phase * 2.0 + k)) * 0.5
static var _fort_meshes: Dictionary = {}


## The yard: "work" (a hull on the stocks), "idle" (empty ways) or "none" (the bare beach), as the
## three HYARD frames.
func show_yard(state: String) -> void:
	if _yard_look == state:
		return
	if picture_mode and bare_mode and not painted and ResourceLoader.exists(TRIPO_YARD):
		_picture_yard(state)
		return
	if picture_mode:
		return
	_yard_look = state
	if _yard != null:
		_yard.queue_free()
		_yard = null
		_parts.erase("shipyard")
	if state == "none":
		return
	if not _yard_meshes.has(state):
		var yard_st := LowpolyBuilder.begin()
		LowpolyBuilder.yard(yard_st, Vector3.ZERO, 0.0, state == "work")
		_yard_meshes[state] = LowpolyBuilder.mesh_of(yard_st)
	var node := _instance(_yard_meshes[state])
	node.position = places["yard_at"]
	node.rotation.y = places["yard_turn"]
	node.scale = Vector3.ONE * YARD_SCALE
	_yard = node
	_parts["shipyard"] = node
	_yard_workers.clear()
	if state != "work":
		return
	for spot in [Vector3(-0.8, 0.0, 0.75), Vector3(0.2, 0.0, -0.75), Vector3(-3.6, 0.0, -0.9), Vector3(-3.0, 0.0, 1.0)]:
		var wst := LowpolyBuilder.begin()
		LowpolyBuilder.figure(wst, LowpolyBuilder.CLOTHES[int(spot.x * 7) % LowpolyBuilder.CLOTHES.size()])
		var worker := _instance(LowpolyBuilder.mesh_of(wst), node)
		var on_walk: bool = absf(spot.z) < 0.8 and spot.x > -2.5
		worker.position = spot + Vector3.UP * (lerpf(0.3, -0.45, (spot.x + 2.8) / 5.6) + 0.45 if on_walk else 0.3)
		worker.rotation.y = PI / 2.0
		worker.scale = Vector3.ONE * 0.7 / YARD_SCALE
		_yard_workers.append([worker, worker.position, _yard_workers.size()])


## The Tripo kontor where the bare picture's kontor stood and as wide, shrunk to the house's height on
## the picture if the game's lower camera makes it taller. Its clicks are the market button's.
func _picture_kontor() -> void:
	var mesh := _tripo_mesh(TRIPO_KONTOR)
	var node := _instance(mesh)
	var foot_y := KONTOR_BOX.end.y - 6.0
	node.position = HarborLand.on_ground(Vector2(KONTOR_BOX.get_center().x, foot_y), 0.0)
	var across := HarborLand.on_ground(Vector2(KONTOR_BOX.end.x, foot_y), 0.0).distance_to(HarborLand.on_ground(Vector2(KONTOR_BOX.position.x, foot_y), 0.0))
	node.scale = Vector3.ONE * across / mesh.get_aabb().size.x
	node.rotation.y = KONTOR_TURN
	_parts["kontor"] = node
	# As wide as the picture's house once turned, and no taller.
	var seen := picture_box("kontor")
	if seen.size.x > 0.0:
		node.scale *= minf(KONTOR_BOX.size.x / seen.size.x, KONTOR_BOX.size.y / seen.size.y)


## The Tripo yard where the bare picture's yard stood and as wide: at work with its shipwrights going
## round (as the built yard's), idle without them, none the bare beach.
func _picture_yard(state: String) -> void:
	_yard_look = state
	if _yard != null:
		_yard.queue_free()
		_yard = null
		_parts.erase("shipyard")
	_yard_workers.clear()
	if state == "none":
		return
	var mesh := _tripo_mesh(TRIPO_YARD)
	var node := _instance(mesh)
	var rect := Harbor.picture_rect("shipyard")
	var foot_y := rect.end.y - rect.size.y * 0.35
	var across := HarborLand.on_ground(Vector2(rect.end.x, foot_y), 0.0).distance_to(HarborLand.on_ground(Vector2(rect.position.x, foot_y), 0.0))
	node.scale = Vector3.ONE * across / TRIPO_YARD_WIDTH
	# The frame, crib and logs stand in the left two thirds of the box, nearer the water; the box's
	# right holds the picture's own sand square.
	node.position = HarborLand.on_ground(rect.position + rect.size * YARD_SPOT, 0.0)
	_yard = node
	_parts["shipyard"] = node
	# The game's camera is lower than the picture's, so the tall frame grows on the screen: the yard
	# is shrunk until its drawn box fits the picture's yard box in height too.
	var seen := picture_box("shipyard")
	if seen.size.y > rect.size.y and seen.size.y > 0.0:
		node.scale *= rect.size.y / seen.size.y
	if state != "work":
		return
	# The shipwrights round the frame, its tallest posts.
	var frame := Vector3(0, -INF, 0)
	for v: Vector3 in mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		if v.y > frame.y:
			frame = v
	for spot in [Vector3(-0.8, 0.0, 1.2), Vector3(0.8, 0.0, 1.2), Vector3(1.6, 0.0, -0.4), Vector3(-1.4, 0.0, 0.2)]:
		var wst := LowpolyBuilder.begin()
		LowpolyBuilder.figure(wst, LowpolyBuilder.CLOTHES[int(spot.x * 7 + 7) % LowpolyBuilder.CLOTHES.size()])
		var worker := _instance(LowpolyBuilder.mesh_of(wst), node)
		worker.position = Vector3(frame.x, 0.0, frame.z) + spot
		worker.rotation.y = PI / 2.0
		worker.scale = Vector3.ONE * 0.7 / node.scale.x
		_yard_workers.append([worker, worker.position, _yard_workers.size()])


## The hulls for sale at the pier: [key, hull type, the 2D sprite's box on the picture]. Each lies
## where the original draws it, its waterline under the sprite's (WATERLINE_SHARE of its height).
func show_moored(ships: Array) -> void:
	for node in _moored.values():
		(node as Node).queue_free()
	for key in _moored.keys():
		_parts.erase(key)
	_moored.clear()
	for entry in ships:
		var ship := _ship(str(entry[1]), holder)
		ship.position = _afloat_at(entry[2])
		ship.scale = Vector3.ONE * SHIP_SCALE * HarborLand.keep_size(ship.position) * (PICTURE_SHIP_SIZE if picture_mode else 1.0)
		_moored[str(entry[0])] = ship
		_parts[str(entry[0])] = ship
		if picture_mode:
			# At the user's picture's piers (Harbor.BACKDROP_BARE): broadside along the pier, bow to the
			# left, and as wide as the picture drew its own ship there.
			ship.rotation.y = PIER_HEADING
			var seen := picture_box(str(entry[0])).size.x
			if seen > 0.0:
				ship.scale *= (entry[2] as Rect2).size.x / seen
	_refloat()


## The chosen fleet's ships: [key, hull type, the 2D sprite's box on the picture].
func show_fleet(ships: Array) -> void:
	for node in _fleet.values():
		(node as Node).queue_free()
	for key in _fleet.keys():
		_parts.erase(key)
	_fleet.clear()
	for entry in ships:
		var ship := _ship(str(entry[1]), "player")
		ship.position = _afloat_at(entry[2])
		ship.scale = Vector3.ONE * SHIP_SCALE * HarborLand.keep_size(ship.position) * (PICTURE_SHIP_SIZE if picture_mode else 1.0)
		ship.rotation.y = FLEET_HEADING
		var flag := ship.get_node_or_null("Flag") as Node3D
		if flag != null:
			flag.rotation.y = FLEET_FLAG - FLEET_HEADING
		_fleet[str(entry[0])] = ship
		_parts[str(entry[0])] = ship
	_refloat()


## Where a ship drawn in this sprite box floats: its waterline's middle on the water.
func _afloat_at(sprite: Rect2) -> Vector3:
	return HarborLand.on_ground(sprite.position + sprite.size * Vector2(0.5, WATERLINE_SHARE), 0.0)


## A ship of this owner ("player", a country, "pirates" or "neutral"), under the owner's flag.
func _ship(hull: String, owner: String) -> MeshInstance3D:
	var made := ResourceLoader.exists(TRIPO_SHIP % hull)
	var key := hull if made else "%s|%s" % [hull, Balance.country_id(owner) + Balance.flag_set]
	if not _ship_meshes.has(key):
		# Sails set, as the original's sprites and the user's reference pictures (2026-11-13) show them.
		_ship_meshes[key] = _tripo_ship(hull) if made else LowpolyBuilder.ship(hull, owner, false)
	var node := _instance(_ship_meshes[key])
	node.rotation.y = HEADING
	node.scale = Vector3.ONE * SHIP_SCALE
	if made:
		_hoist(node, owner)
	if picture_mode:
		# Foam where the hull meets the water. The dark line the ships had round them (2026-11-14) went
		# out at the owner's word on 2026-12-28.
		var foam := MeshInstance3D.new()
		foam.name = "Foam"
		foam.mesh = _foam_ring(key)
		foam.set_meta("glow", true)
		foam.material_override = _foam_material()
		foam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(foam)
		# Its shadow on the water, a soft dark patch as under the picture's own ships.
		var spec: Dictionary = LowpolyBuilder.HULLS.get(hull, {})
		var patch := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(float(spec.get("length", 8.0)) * 1.15, float(spec.get("beam", 2.0)) * 2.2)
		quad.orientation = PlaneMesh.FACE_Y
		patch.mesh = quad
		patch.position = Vector3(0.6, -0.05, 0.9)
		patch.set_meta("glow", true)
		patch.material_override = _shadow_material()
		patch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(patch)
	return node


## A Tripo hull, with the place of its highest masthead (MASTHEAD) for the owner's flag.
static func _tripo_ship(hull: String) -> ArrayMesh:
	var mesh := _tripo_mesh(TRIPO_SHIP % hull)
	var head := Vector3(0, -INF, 0)
	for v: Vector3 in mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		if v.y > head.y:
			head = v
	mesh.set_meta(MASTHEAD, head)
	return mesh


const MASTHEAD := &"masthead"
## A ship's flag, as long and as high as this in the ship's own measure. The original's ships fly
## none; the owner asked for the right one, 2026-12-28.
const FLAG_SIZE := Vector2(1.4, 1.0)
## Which way the flags of the chosen fleet's ships blow: across the picture to the left, clear of the
## sails, as along the hull they are seen edge on (FLEET_HEADING).
const FLEET_FLAG := -0.2
## The small flags of the boards (Balance.flag_sheet) are cells of 20 x 15, 12 in a row; FLAG_CLOTH is
## the cloth in one, without its soft edge and the shadow under it.
const FLAG_CELL := Vector2i(20, 15)
const FLAG_COLUMNS := 12
const FLAG_CLOTH := Rect2(0.25, 0.25, 18.75, 13.75)
const FLAG_SHADER := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D flag : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float rim = 0.0;
void vertex() {
	// It waves by the distance from the pole, as FLAT_SHADER's flags do.
	VERTEX.z += sin(TIME * 6.0 - UV.x * 5.0) * 0.16 * UV.x;
	VERTEX.y += sin(TIME * 4.0 - UV.x * 4.0) * 0.04 * UV.x;
}
void fragment() {
	vec3 n = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	NORMAL = dot(n, VIEW) < 0.0 ? -n : n;
	// A sharper mipmap than the size asks for, and the colours deepened, so that a thin cross still
	// shows on a flag this small.
	vec3 base = pow(texture(flag, UV, -1.0).rgb, vec3(1.18));
	ALBEDO = base * (1.0 + 0.35 * rim);
	EMISSION = base * (0.2 + 0.2 * rim);
	ROUGHNESS = 0.95;
	SPECULAR = 0.2;
}
"""
static var _flag_mesh: ArrayMesh
static var _flag_shader: Shader
## The flags' materials, plain and lit, by the sheet and the frame on it.
static var _flag_materials: Dictionary = {}


## The owner's flag at the masthead, the one the boards show.
func _hoist(ship: MeshInstance3D, owner: String) -> void:
	var flag := MeshInstance3D.new()
	flag.name = "Flag"
	if _flag_mesh == null:
		_flag_mesh = _flag_grid()
	flag.mesh = _flag_mesh
	flag.set_meta("glow", true)
	flag.position = ship.mesh.get_meta(MASTHEAD)
	flag.set_meta("owner", owner)
	flag.material_override = flag_material(owner, false)
	flag.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ship.add_child(flag)


## The cloth from the pole at the origin astern, in cells that the wave bends.
static func _flag_grid() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cells := Vector2i(8, 2)
	for x in cells.x:
		for y in cells.y:
			for corner: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 0), Vector2i(1, 1), Vector2i(0, 1)]:
				var uv := Vector2(Vector2i(x, y) + corner) / Vector2(cells)
				st.set_uv(uv)
				st.add_vertex(Vector3(-uv.x * FLAG_SIZE.x, -uv.y * FLAG_SIZE.y, 0))
	return st.commit()


## The material of the flag this owner has on the chart now played (Balance.flag_set).
static func flag_material(owner: String, lit: bool) -> ShaderMaterial:
	var sheet := Balance.flag_sheet("_small")
	var frame := Balance.flag_frame(owner)
	var key := "%s|%d" % [sheet, frame]
	if not _flag_materials.has(key):
		if _flag_shader == null:
			_flag_shader = Shader.new()
			_flag_shader.code = FLAG_SHADER
		var picture := flag_picture(sheet, frame)
		var pair := []
		for rim in 2:
			var material := ShaderMaterial.new()
			material.shader = _flag_shader
			material.set_shader_parameter("flag", picture)
			material.set_shader_parameter("rim", float(rim))
			pair.append(material)
		_flag_materials[key] = pair
	return _flag_materials[key][1 if lit else 0]


## One flag of the sheet without its edge, with mipmaps, as it is seen small.
static func flag_picture(sheet: String, frame: int) -> Texture2D:
	var image := Style.art(sheet).get_image()
	if image.is_compressed():
		image.decompress()
	var times := float(image.get_width()) / (FLAG_CELL.x * FLAG_COLUMNS)
	var at := Vector2(Vector2i(frame % FLAG_COLUMNS, frame / FLAG_COLUMNS) * FLAG_CELL) + FLAG_CLOTH.position
	var cloth := image.get_region(Rect2i(at * times, FLAG_CLOTH.size * times))
	cloth.convert(Image.FORMAT_RGB8)
	cloth.generate_mipmaps()
	return ImageTexture.create_from_image(cloth)


## Over the user's picture the ships are drawn this much larger, the size of the picture's own.
const PICTURE_SHIP_SIZE := 1.15
const SHADOW_SHADER := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled;
void fragment() {
	vec2 d = (UV - 0.5) * 2.0;
	float fall = 1.0 - smoothstep(0.35, 1.0, length(d));
	ALBEDO = vec3(0.06, 0.16, 0.22);
	ALPHA = 0.45 * fall;
}
"""
static var _shadow: ShaderMaterial


static func _shadow_material() -> ShaderMaterial:
	if _shadow == null:
		_shadow = ShaderMaterial.new()
		_shadow.shader = Shader.new()
		_shadow.shader.code = SHADOW_SHADER
	return _shadow


## The foam round a ship's waterline, UV.x along it and UV.y from the hull (0) outward: solid at the
## hull and torn at its outer edge.
const FOAM_SHADER := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled;
float hash(float n) { return fract(sin(n * 127.1) * 43758.5); }
float noise(float x) {
	float i = floor(x);
	float f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(hash(i), hash(i + 1.0), f);
}
void fragment() {
	float reach = 0.45 + 0.55 * noise(UV.x * 3.1);
	ALBEDO = vec3(0.90, 0.96, 0.97);
	ALPHA = 0.8 * (1.0 - smoothstep(reach * 0.55, reach, UV.y));
}
"""
## The hull below this height counts as the waterline's outline; the ring lies from FOAM_IN inside it
## to FOAM_OUT outside, a little over the water.
const FOAM_HULL := 0.35
const FOAM_IN := 0.12
const FOAM_OUT := 0.32
const FOAM_LEVEL := 0.02
static var _foam: ShaderMaterial
static var _foam_rings: Dictionary = {}


static func _foam_material() -> ShaderMaterial:
	if _foam == null:
		_foam = ShaderMaterial.new()
		_foam.shader = Shader.new()
		_foam.shader.code = FOAM_SHADER
	return _foam


## The ring of a ship of _ship_meshes, round the outline of what it has at the water.
static func _foam_ring(key: String) -> ArrayMesh:
	if _foam_rings.has(key):
		return _foam_rings[key]
	var low: PackedVector2Array = []
	for v: Vector3 in (_ship_meshes[key] as Mesh).surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		if v.y < FOAM_HULL:
			low.append(Vector2(v.x, v.z))
	var outline := Geometry2D.convex_hull(low)
	var mesh: ArrayMesh = null
	if outline.size() > 3:
		# The last point is the first again.
		outline.remove_at(outline.size() - 1)
		mesh = _ring_mesh(outline)
	_foam_rings[key] = mesh
	return mesh


static func _ring_mesh(outline: PackedVector2Array) -> ArrayMesh:
	var middle := Vector2.ZERO
	for p in outline:
		middle += p / outline.size()
	var ring: Array = []
	var length := 0.0
	for i in outline.size() + 1:
		var p := outline[i % outline.size()]
		var before := outline[posmod(i - 1, outline.size())]
		var after := outline[(i + 1) % outline.size()]
		var out := ((p - before).normalized() + (after - p).normalized()).normalized().orthogonal()
		if out.dot(p - middle) < 0.0:
			out = -out
		if i > 0:
			length += p.distance_to(before)
		ring.append([p - out * FOAM_IN, p + out * FOAM_OUT, length])
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in ring.size() - 1:
		for corner: Array in [[i, 0], [i, 1], [i + 1, 1], [i, 0], [i + 1, 1], [i + 1, 0]]:
			var side: int = corner[1]
			var at: Vector2 = ring[corner[0]][side]
			st.set_uv(Vector2(ring[corner[0]][2], side))
			st.add_vertex(Vector3(at.x, FOAM_LEVEL, at.y))
	return st.commit()


func _refloat() -> void:
	_afloat = _afloat.filter(func(entry: Array) -> bool: return is_instance_valid(entry[0]) and not (entry[0] as Node).is_queued_for_deletion())
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	for node in _moored.values() + _fleet.values():
		_afloat.append([node, node.position, node.rotation, rng.randf() * TAU])


## A ship lit as the 2D sprite's lit frame: brighter, with warm light on its edges (FLAT_SHADER's
## rim). Marked ships blink by the harbor calling this on and off.
func light(key: String, on: bool) -> void:
	var node: MeshInstance3D = _parts.get(key)
	if node == null or not is_instance_valid(node):
		return
	if on and node.material_override == _flat:
		var lit := _flat.duplicate() as ShaderMaterial
		lit.set_shader_parameter("rim", 1.0)
		node.material_override = lit
	elif not on:
		node.material_override = _flat
	var flag := node.get_node_or_null("Flag") as MeshInstance3D
	if flag != null:
		flag.material_override = flag_material(str(flag.get_meta("owner")), on)


func _process(delta: float) -> void:
	_clock += delta
	for entry in _falling.duplicate():
		entry[1] = float(entry[1]) + delta
		var t := clampf(float(entry[1]) / float(entry[2]), 0.0, 1.0)
		if not is_instance_valid(entry[0]):
			_falling.erase(entry)
			continue
		if bool(entry[4]):
			# The dust stops at the end of the film and clears.
			(entry[0] as CPUParticles3D).emitting = t < 0.8
			if float(entry[1]) > float(entry[2]) * 1.6:
				(entry[0] as Node).queue_free()
				_falling.erase(entry)
			continue
		var fort: Node3D = entry[0]
		# Down with a shudder, faster as it goes, until it is under the ruin's stumps.
		fort.position = (entry[3] as Vector3) + Vector3(sin(float(entry[1]) * 40.0) * 0.05 * (1.0 - t), -3.2 * t * t, 0)
		fort.scale = Vector3(1.0, maxf(0.05, 1.0 - 0.8 * t), 1.0)
		if t >= 1.0:
			fort.queue_free()
			_falling.erase(entry)
	if not _yard_workers.is_empty():
		_work()
	var quay: Array = places.get("quay", [0.0, 1.0])
	var span: float = maxf(1.0, float(quay[1]) - float(quay[0]))
	for entry in _people:
		var person: MeshInstance3D = entry[0]
		var speed: float = entry[3]
		var x := float(quay[0]) + fposmod(float(entry[1]) - float(quay[0]) + _clock * speed, span)
		var z := LowpolyBuilder.shore_z(x) + 0.6 - float(entry[2])
		person.position = Vector3(x, QUAY_LEVEL + absf(sin(_clock * 8.0 + entry[4])) * 0.04, z)
		person.rotation.y = 0.0 if speed > 0 else PI
	for entry in _gulls:
		var gull: MeshInstance3D = entry[0]
		var center: Vector3 = entry[1]
		var radius: float = entry[2]
		var angle: float = entry[3] + _clock * float(entry[4])
		gull.position = center + Vector3(cos(angle) * radius, sin(_clock * 1.7 + entry[3]) * 0.3, sin(angle) * radius)
		gull.rotation = Vector3(0, -angle, sin(_clock * 9.0 + entry[3]) * 0.35)
	var wave: float = {"a": 1.0, "b": 3.0, "c": 0.4}.get(weather, 1.0)
	for entry in _afloat:
		var node: Node3D = entry[0]
		if not is_instance_valid(node):
			continue
		var phase: float = entry[3]
		node.position = entry[1] + Vector3.UP * sin(_clock * 1.3 + phase) * 0.06 * wave
		node.rotation = entry[2] + Vector3(sin(_clock * 1.1 + phase) * 0.025 * wave, 0, sin(_clock * 0.9 + phase * 2.0) * 0.02 * wave)

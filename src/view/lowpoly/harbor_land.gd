class_name HarborLand
extends RefCounted

## The harbor's land for HarborScene, built as meshes with no nodes, so it can be built on a worker
## thread while the port's card is open (HarborScene.prepare) and kept for the next visit: the
## terrain, the town by its stage and climate, the kontor, the quay and the piers, and where the
## fort, the kontor and the yard stand (places).
##
## LowpolyBuilder keeps the climate and the levelled pads in static variables, so one land is built
## at a time (LOCK).

const Harbor := preload("res://src/view/port/harbor.gd")
const EYE := HarborScene.EYE
const AT := HarborScene.AT
const FOV := HarborScene.FOV
const SHIP_SCALE := HarborScene.SHIP_SCALE
const HEADING := HarborScene.HEADING
const YARD_SCALE := HarborScene.YARD_SCALE
const PIERS := HarborScene.PIERS
const PIER_PICTURE := HarborScene.PIER_PICTURE
const QUAY_LEVEL := HarborScene.QUAY_LEVEL
const FORT_SEAT_PLACES := HarborScene.FORT_SEAT_PLACES

static var LOCK := Mutex.new()
const FORT_LEFT := 40.0
## The kontor seated this much right of its button's middle, for the same room.
const KONTOR_RIGHT := 8.0

var climate := "temperate"
var stage := 4
var has_yard := false
var holder := "player"
var places: Dictionary = {}
var terrain: ArrayMesh
var town: ArrayMesh
var kontor: ArrayMesh
var town_box := AABB()
var chimneys: Array = []
var _fields: Array = []


func _init(picked_climate: String, picked_stage: int, yard: bool, owner_name: String) -> void:
	climate = picked_climate
	stage = picked_stage
	has_yard = yard
	holder = owner_name


## Builds it all. Safe on a worker thread.
func build(parallel := false) -> void:
	LOCK.lock()
	LowpolyBuilder.set_climate(climate)
	LowpolyBuilder.use_heights(PackedFloat32Array(), Vector2.ZERO, Vector2.ONE, Vector2i.ZERO)
	_seat_places()
	heights = LowpolyBuilder.bake_heights(TERRAIN_SIZE.x, TERRAIN_SIZE.y, TERRAIN_CELLS.x, TERRAIN_CELLS.y, TERRAIN_FRONT)
	pads = LowpolyBuilder.pads.duplicate()
	_build_land(parallel)
	LowpolyBuilder.use_heights(PackedFloat32Array(), Vector2.ZERO, Vector2.ONE, Vector2i.ZERO)
	LOCK.unlock()


## The fine terrain, in facets of about 1.45 across: wide and deep enough to take in the land a
## 32:9 window sees near the camera at its sides (the user, 2026-11-10: the near side land was big
## bare triangles), the coarse ring (FAR_*) only beyond.
## The fort and the kontor drawn smaller than first built, so they sit in the picture at the size
## the user's reference pictures and the original's give them (2026-11-13); their boxes still cover
## their buttons.
const BUILDING_SCALE := 0.72
const TERRAIN_SIZE := Vector2(250.0, 100.0)
const TERRAIN_FRONT := 40.0
## Out to beyond what a 32:9 window sees before the depth fog has made it all horizon colour
## (HarborScene.FOG_END), checked by .shots/check_overhaul2.gd.
const FAR_SIZE := Vector2(460.0, 330.0)
const FAR_CELLS := Vector2i(70, 48)
const FAR_FRONT := 90.0
var far: ArrayMesh
const TERRAIN_CELLS := Vector2i(150, 60)
## This land's baked heights and pads, for what the scene sets on the ground after the build.
var heights := PackedFloat32Array()
var pads: Array = []


## The ground's height here, on this land (the builder's statics may hold another's by now).
func height(x: float, z: float) -> float:
	LOCK.lock()
	LowpolyBuilder.use_heights(heights, Vector2(-TERRAIN_SIZE.x / 2.0, TERRAIN_FRONT), Vector2(TERRAIN_SIZE.x / TERRAIN_CELLS.x, -TERRAIN_SIZE.y / TERRAIN_CELLS.y), TERRAIN_CELLS)
	var y := LowpolyBuilder.land_height(x, z)
	LowpolyBuilder.use_heights(PackedFloat32Array(), Vector2.ZERO, Vector2.ONE, Vector2i.ZERO)
	LOCK.unlock()
	return y


## Where the buildings stand. Each is seated under its 2D button: its box seen through the camera
## centred on the button's middle. The ground is levelled for each (LowpolyBuilder.pads) before the
## land is built round them.
func _seat_places() -> void:
	LowpolyBuilder.pads = []
	var fort_size := 3.0 + 0.35 * FORT_SEAT_PLACES
	var fort_box := _fort_box(FORT_SEAT_PLACES)
	# Seated FORT_LEFT to the left of the 2D fort's middle, so it stands clear of the kontor (the
	# user, 2026-11-10); its box still covers most of the 2D button (.shots/check_overhaul2.gd).
	var fort_at := _seat(fort_box, Rect2(Harbor.FORT_ORIGIN - Vector2(FORT_LEFT, 0), Vector2(Harbor.FORT_SIZE)), 0.9)
	# Back from the water by its size, so its front wall stands on the shore.
	fort_at.z = minf(fort_at.z, LowpolyBuilder.shore_z(fort_at.x) - (fort_size * 0.5 + 0.6) * BUILDING_SCALE)
	fort_at.y = maxf(0.7, LowpolyBuilder._raw_height(fort_at.x, fort_at.z))
	var kontor_box := AABB(Vector3(-2.6, 0, -1.6) * BUILDING_SCALE, Vector3(5.2, 4.9, 4.2) * BUILDING_SCALE)
	var kontor_at := _seat(kontor_box, Rect2(Harbor.KONTOR_ORIGIN + Vector2(KONTOR_RIGHT, 0), Vector2(49, 40)), QUAY_LEVEL)
	kontor_at.z = minf(kontor_at.z, LowpolyBuilder.shore_z(kontor_at.x) - 2.6 * BUILDING_SCALE)
	kontor_at.y = maxf(QUAY_LEVEL, LowpolyBuilder._raw_height(kontor_at.x, kontor_at.z))
	# The yard at the water's edge, its ways running down to the sea towards the left and a little
	# towards the viewer, so the hull on the stocks shows its side, as the original's yard does.
	var yard_turn := atan2(-0.45, -0.9)
	var yard_basis := Basis(Vector3.UP, yard_turn)
	var yard_box := Transform3D(yard_basis, Vector3.ZERO).scaled(Vector3.ONE * YARD_SCALE) * AABB(Vector3(-3.6, -0.5, -1.4), Vector3(7.2, 3.2, 2.8))
	var yard_at := _seat(yard_box, Rect2(Harbor.YARD_ORIGIN_NY, Vector2(232, 98)), 0.0)
	# Up the beach and raised, so the hull on the stocks stands clear of the water and only the
	# foot of the ways runs into it.
	# Where its button puts it lower than the beach (Harbor.YARD_ORIGIN_NY, the user's pictures), it
	# stands on a spit of sand built out into the water for it.
	var spit := yard_at.z > LowpolyBuilder.shore_z(yard_at.x) - 1.1
	if not spit:
		yard_at.z = LowpolyBuilder.shore_z(yard_at.x) - 1.1
	yard_at.y = 0.35
	LowpolyBuilder.pads = [[fort_at.x, fort_at.z, fort_size * 0.8 + 0.6, fort_at.y], [kontor_at.x, kontor_at.z, 3.0, kontor_at.y]]
	if spit:
		LowpolyBuilder.pads.append([yard_at.x + 1.5, yard_at.z - 0.8, 2.4 * YARD_SCALE, 0.3])
	# A terrace for the yard's shed, crane and timber at the top of the ways.
	var terrace := yard_at + yard_basis * Vector3(-3.0 * YARD_SCALE, 0, 0)
	LowpolyBuilder.pads.append([terrace.x, terrace.z, 2.8, 0.3 * YARD_SCALE])
	# The quay: a paved strip along the shore from the fort to the yard, the land behind it level.
	var quay_from := fort_at.x + fort_size * 0.5 + 1.2
	var quay_to := yard_at.x - 2.5
	var qx := quay_from
	while qx < quay_to:
		LowpolyBuilder.pads.append([qx, LowpolyBuilder.shore_z(qx) - 2.0, 1.6, QUAY_LEVEL])
		qx += 1.2
	places = {
		"fort_at": fort_at, "fort_size": fort_size, "kontor_at": kontor_at, "yard_at": yard_at,
		"yard_turn": yard_turn, "quay": [quay_from, quay_to],
	}
	places["docks"] = _docks()


## The box of a fort of these places, at its foot's middle.
func _fort_box(fort_places: int) -> AABB:
	var size := 3.0 + 0.35 * clampf(fort_places, 1, 14)
	var half := size / 2.0 + 0.75
	return AABB(Vector3(-half, 0, -half) * BUILDING_SCALE, Vector3(half * 2.0, 2.0 * 2.3 + 0.3, half * 2.0) * BUILDING_SCALE)


## The ground point where a thing of this box, standing on ground of this height, looks centred on
## the button: start under the button's middle and move it until the box's middle seen through the
## camera lies on the button's.
func _seat(box: AABB, button: Rect2, height: float) -> Vector3:
	var target := button.get_center()
	var at := on_ground(target, height)
	for _i in 8:
		var seen := box_on_picture(box, Transform3D(Basis.IDENTITY, at)).get_center()
		var miss := target - seen
		if miss.length() < 0.5:
			break
		at += on_ground(seen + miss, height) - on_ground(seen, height)
	return at


## Where a point of the original's 640 x 480 picture meets level ground of this height.
static func on_ground(point: Vector2, height: float) -> Vector3:
	var forward := (AT - EYE).normalized()
	var right := forward.cross(Vector3.UP).normalized()
	var up := right.cross(forward)
	var t := tan(deg_to_rad(FOV / 2.0))
	var ray := forward + right * (point.x - 320.0) / 240.0 * t + up * (240.0 - point.y) / 240.0 * t
	return EYE + ray * ((height - EYE.y) / ray.y)


## The steeper camera of M1-M9, which the drawn shore (LowpolyBuilder._shore_drawn) and the ships'
## size were set for.
const EYE_DRAWN := Vector3(2.0, 19.0, 34.0)


## Where a point lay on the picture through the camera of M1-M9.
static func to_picture_drawn(point: Vector3) -> Vector2:
	var forward := (AT - EYE_DRAWN).normalized()
	var right := forward.cross(Vector3.UP).normalized()
	var up := right.cross(forward)
	var t := tan(deg_to_rad(FOV / 2.0))
	var d := point - EYE_DRAWN
	var depth := d.dot(forward)
	return Vector2(320.0 + d.dot(right) / depth / t * 240.0, 240.0 - d.dot(up) / depth / t * 240.0)


## How much larger a thing standing here must be to fill on the picture what it filled through the
## camera of M1-M9: the ships keep their sprites' size, near or far.
static func keep_size(at: Vector3) -> float:
	var seen := to_picture(at)
	var forward := (AT - EYE_DRAWN).normalized()
	var t := tan(deg_to_rad(FOV / 2.0))
	var ray := forward + forward.cross(Vector3.UP).normalized() * (seen.x - 320.0) / 240.0 * t + forward.cross(Vector3.UP).normalized().cross(forward) * (240.0 - seen.y) / 240.0 * t
	var drawn := EYE_DRAWN + ray * ((at.y - EYE_DRAWN.y) / ray.y)
	return (at - EYE).dot((AT - EYE).normalized()) / (drawn - EYE_DRAWN).dot(forward)


## Where a point of the world lies on the original's picture, through the camera as it stands for a
## 4:3 window.
static func to_picture(point: Vector3) -> Vector2:
	var forward := (AT - EYE).normalized()
	var right := forward.cross(Vector3.UP).normalized()
	var up := right.cross(forward)
	var t := tan(deg_to_rad(FOV / 2.0))
	var d := point - EYE
	var depth := d.dot(forward)
	return Vector2(320.0 + d.dot(right) / depth / t * 240.0, 240.0 - d.dot(up) / depth / t * 240.0)


static func box_on_picture(box: AABB, where: Transform3D) -> Rect2:
	var rect := Rect2()
	for i in 8:
		var seen := to_picture(where * box.get_endpoint(i))
		rect = Rect2(seen, Vector2.ZERO) if i == 0 else rect.expand(seen)
	return rect


## The land's four meshes. Built in parallel when someone is waiting for it (the harbor entered
## before its card's worker was done), one after another on a worker.
func _build_land(parallel: bool) -> void:
	_parallel = parallel
	var kontor_at: Vector3 = places["kontor_at"]
	var kontor_st := LowpolyBuilder.begin()
	# Built at its own origin; the scene sets it at kontor_at, at BUILDING_SCALE.
	LowpolyBuilder.kontor(kontor_st, Vector3.ZERO, holder)
	kontor = LowpolyBuilder.mesh_of(kontor_st)
	# Where the town stands: under the town's button, as far along as the stage reaches.
	town_left = on_ground(Harbor.TOWN_ORIGIN_NY + Vector2(0, Harbor.TOWN_SIZE.y), 1.5).x
	var town_right := on_ground(Harbor.TOWN_ORIGIN_NY + Harbor.TOWN_SIZE, 1.5).x
	town_reach = lerpf(town_left + 6.0, town_right - 2.0, (stage - 1) / 6.0)
	town_front = minf(kontor_at.z - 2.4, LowpolyBuilder.shore_z(town_left) - 4.0)
	if not parallel:
		_build_terrain()
		_build_country()
		_build_sides()
		_build_town()
		return
	var tasks := [WorkerThreadPool.add_task(_build_terrain_half.bind(0)), WorkerThreadPool.add_task(_build_terrain_half.bind(1)), WorkerThreadPool.add_task(_build_far), WorkerThreadPool.add_task(_build_country), WorkerThreadPool.add_task(_build_sides)]
	_build_town()
	for task in tasks:
		WorkerThreadPool.wait_for_task_completion(task)


## The houses, in parts built side by side; town holds the church and the wall.
var towns: Array = []
const TOWN_PARTS := 4
var _parallel := false
var town_left := 0.0
var town_reach := 0.0
var town_front := 0.0
## The fields, the woods, the rocks and the tufts of grass; the quay and the piers.
var country: ArrayMesh
## What a wide window sees beside the middle (_build_sides).
var sides: ArrayMesh


func _build_terrain() -> void:
	_build_terrain_half(0)
	_build_terrain_half(1)
	_build_far()


## The fine terrain in two halves (0 west of x 0, 1 east), so two workers can build it at once.
var terrain_east: ArrayMesh


func _build_terrain_half(half: int) -> void:
	var other := Rect2(0.0 if half == 0 else -1000.0, -1000.0, 1000.0, 2000.0)
	var mesh := LowpolyBuilder.terrain(TERRAIN_SIZE.x, TERRAIN_SIZE.y, TERRAIN_CELLS.x, TERRAIN_CELLS.y, TERRAIN_FRONT, other)
	if half == 0:
		terrain = mesh
	else:
		terrain_east = mesh


func _build_far() -> void:
	# A coarse ring round it out to the sides of a 32:9 window and far back into the hills, a little
	# lower where it meets the fine terrain (whose cells it leaves out).
	var inner := Rect2(-TERRAIN_SIZE.x / 2.0 + 3.0, TERRAIN_FRONT - TERRAIN_SIZE.y + 3.0, TERRAIN_SIZE.x - 6.0, TERRAIN_SIZE.y - 6.0)
	far = LowpolyBuilder.terrain(FAR_SIZE.x, FAR_SIZE.y, FAR_CELLS.x, FAR_CELLS.y, FAR_FRONT, inner, 0.12)


func _build_country() -> void:
	var st := LowpolyBuilder.begin()
	var rng := RandomNumberGenerator.new()
	rng.seed = 8
	_build_farmland(st, rng, town_left, town_reach)
	_build_trees(st, rng, town_left, town_reach, town_front)
	LowpolyBuilder.quay(st, float(places["quay"][0]), float(places["quay"][1]), QUAY_LEVEL, 3.6)
	_build_docks(st)
	# Rocks and tufts: the clutter that makes a harbor read as used.
	for i in 34:
		var x := rng.randf_range(-24.0, 24.0)
		var z := LowpolyBuilder.shore_z(x) + rng.randf_range(-1.2, 0.8)
		var ground := LowpolyBuilder.land_height(x, z)
		if ground < -0.4:
			continue
		LowpolyBuilder.rock(st, Vector3(x, ground - 0.15, z), rng.randf_range(0.3, 0.9), rng)
	for i in 90:
		var x := rng.randf_range(-26.0, 30.0)
		var z := rng.randf_range(-22.5, -8.5)
		var y := LowpolyBuilder.land_height(x, z)
		if y > 0.5:
			LowpolyBuilder.prism(st, Vector3(x, y - 0.05, z), 0.18, 0.35, 4, LowpolyBuilder.grass.lightened(0.15), 0.0)
	country = LowpolyBuilder.mesh_of(st)


## The town in rows along the hill under the town's button, as many and as far along as the
## original's picture for the stage shows: a few cottages at 1, a packed town of tall houses at 7.
func _build_town() -> void:
	var fort_at: Vector3 = places["fort_at"]
	var fort_size: float = places["fort_size"]
	var kontor_at: Vector3 = places["kontor_at"]
	var st := LowpolyBuilder.begin()
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var rows: int = [2, 3, 4, 5, 6, 7, 8][stage - 1]
	var gaps: float = [0.5, 0.42, 0.32, 0.25, 0.2, 0.15, 0.1][stage - 1]
	var house_count := 0
	var first_house := true
	# The houses are planned in order (one random stream), then built in parts on several threads.
	var plan: Array = []
	for row in rows:
		var z := town_front - row * 1.9
		var x := town_left + row * 0.4
		while x < town_reach:
			var width := rng.randf_range(1.1, 1.9) * (0.8 if stage <= 2 else 1.0)
			var spot := Vector3(x + width / 2.0, 0, z + rng.randf_range(-0.35, 0.35))
			spot.y = LowpolyBuilder.land_height(spot.x, spot.z)
			x += width + rng.randf_range(0.15, 0.6)
			# Gaps between the houses for yards and alleys; clear of the kontor and the fort.
			if spot.y < 0.6 or rng.randf() < gaps or Vector2(spot.x - kontor_at.x, spot.z - kontor_at.z).length() < 4.2 \
					or Vector2(spot.x - fort_at.x, spot.z - fort_at.z).length() < fort_size * 0.9 + 0.8:
				continue
			var floors := 1
			if stage >= 6:
				floors = rng.randi_range(1, 3)
			elif stage >= 3 and rng.randf() < 0.45:
				floors = 2
			var size := Vector3(width, 0.95 * floors + rng.randf_range(0.0, 0.3), rng.randf_range(1.0, 1.4))
			var turn := rng.randf_range(-0.12, 0.12)
			# The climate's walls and roofs; the smallest places thatch or turf their cottages.
			var wall_color: Color = LowpolyBuilder.walls[rng.randi() % LowpolyBuilder.walls.size()]
			var roof_color: Color = LowpolyBuilder.roofs[house_count % LowpolyBuilder.roofs.size()]
			if stage <= 2 and climate in ["temperate", "north"]:
				roof_color = Color(0.62, 0.54, 0.34) if climate == "temperate" else Color(0.34, 0.42, 0.26)
			house_count += 1
			plan.append([spot + Vector3.DOWN * 0.15, size, turn, wall_color.darkened(rng.randf_range(0.0, 0.14)), roof_color.lightened(rng.randf_range(-0.12, 0.12))])
			var house_box := AABB(spot - Vector3(width / 2.0, 0.15, 0.7), Vector3(width, size.y + 1.0, 1.4))
			town_box = house_box if first_house else town_box.merge(house_box)
			first_house = false
			if rng.randf() < 0.07:
				chimneys.append(spot + Basis(Vector3.UP, turn) * Vector3(width * 0.25, size.y + 1.2, -0.2))
	# A church from the third stage; a town wall with towers from the fifth, as the original's
	# pictures 5 to 7 draw one along the town's foot.
	if stage >= 3:
		var church_at := Vector3(minf(town_left + 10.0, town_reach - 2.0), 0, town_front - 6.0)
		church_at.y = LowpolyBuilder.land_height(church_at.x, church_at.z) - 0.2
		LowpolyBuilder.church(st, church_at, 0.1)
	if stage >= 5:
		_ring_wall(st, kontor_at, rows)
	town = LowpolyBuilder.mesh_of(st)
	var parts := TOWN_PARTS if _parallel else 1
	towns.resize(parts)
	var per_part := ceili(plan.size() / float(parts))
	var build_part := func(part: int) -> void:
		var part_st := LowpolyBuilder.begin()
		for house in plan.slice(part * per_part, (part + 1) * per_part):
			LowpolyBuilder.house(part_st, house[0], house[1], house[2], house[3], house[4])
		towns[part] = LowpolyBuilder.mesh_of(part_st)
	if parts == 1:
		build_part.call(0)
		return
	var group := WorkerThreadPool.add_group_task(build_part, parts)
	WorkerThreadPool.wait_for_group_task_completion(group)


## The biggest towns (stage 5 and up, as the original's pictures 5-7 have a wall) walled all round
## (the user, 2026-11-10): back along the hill, down both sides, and along the town's foot, where it
## steps back behind the kontor. Towers at the corners and along the way, as the wall's points.
func _ring_wall(st: SurfaceTool, kontor_at: Vector3, rows: int) -> void:
	var left := town_left - 0.7
	var right := town_reach + 0.9
	var back := town_front - rows * 1.9 - 0.8
	var front := town_front + 1.15
	var jog := kontor_at.x + 2.9 * BUILDING_SCALE
	var behind_kontor := kontor_at.z - 1.75 * BUILDING_SCALE
	var corners: Array = [Vector2(left, back), Vector2(left, behind_kontor), Vector2(jog, behind_kontor), Vector2(jog, front), Vector2(right, front), Vector2(right, back), Vector2(left, back)]
	var points := []
	for k in corners.size() - 1:
		var a: Vector2 = corners[k]
		var b: Vector2 = corners[k + 1]
		var steps := maxi(1, ceili(a.distance_to(b) / 3.4))
		for i in steps:
			var p := a.lerp(b, float(i) / steps)
			points.append(Vector3(p.x, LowpolyBuilder.land_height(p.x, p.y) - 0.1, p.y))
	points.append(points[0])
	LowpolyBuilder.town_wall(st, points, 1.7 + 0.2 * (stage - 5))


## Farmland on the open ground to the left, behind the fort: fields in a loose grid on the gentle
## slopes, with a farm and a windmill (none in the north or the tropics).
func _build_farmland(st: SurfaceTool, rng: RandomNumberGenerator, town_left: float, _town_reach: float) -> void:
	var fort_at: Vector3 = places["fort_at"]
	var fort_size: float = places["fort_size"]
	var fields := []
	var fz := -9.5
	while fz > -30.0:
		var fx := -60.0
		while fx < minf(town_left - 3.0, fort_at.x - 2.0):
			var w := rng.randf_range(2.4, 3.6)
			var d := rng.randf_range(1.8, 2.8)
			var rect := Rect2(fx + rng.randf_range(0.0, 0.4), fz - d, w, d)
			fx += w + rng.randf_range(0.3, 0.8)
			var heights := []
			for corner in [rect.position, Vector2(rect.end.x, rect.position.y), rect.end, Vector2(rect.position.x, rect.end.y)]:
				heights.append(LowpolyBuilder.land_height(corner.x, corner.y))
			var low: float = heights.min()
			var high: float = heights.max()
			if low < 0.3 or LowpolyBuilder.shore_z(rect.get_center().x) - rect.end.y < 2.4 or high - low > 0.9 or high > 3.4 \
					or Vector2(rect.get_center().x - fort_at.x, rect.get_center().y - fort_at.z).length() < fort_size + 1.5 or rng.randf() < 0.12:
				continue
			fields.append(rect)
		fz -= rng.randf_range(2.4, 3.2)
	_fields = fields
	LowpolyBuilder.farmland(st, fields, rng)
	if fields.is_empty():
		return
	var farm: Rect2 = fields[fields.size() / 2]
	var farm_at := Vector3(farm.position.x - 0.6, 0, farm.position.y + 0.2)
	farm_at.y = LowpolyBuilder.land_height(farm_at.x, farm_at.z) - 0.1
	LowpolyBuilder.house(st, farm_at, Vector3(1.6, 0.95, 1.1), 0.2, LowpolyBuilder.walls[0], LowpolyBuilder.roofs[0])
	LowpolyBuilder.house(st, farm_at + Vector3(1.9, 0, -0.3), Vector3(1.8, 0.8, 1.2), 0.2, LowpolyBuilder.WOOD.darkened(0.1), LowpolyBuilder.roofs[0].darkened(0.1))
	if climate in ["temperate", "south"]:
		var mill: Rect2 = fields[0]
		for candidate in fields:
			if (candidate as Rect2).position.y < mill.position.y:
				mill = candidate
		var mill_at := Vector3(mill.position.x + 0.4, 0, mill.position.y - 0.4)
		mill_at.y = LowpolyBuilder.land_height(mill_at.x, mill_at.z) - 0.1
		LowpolyBuilder.windmill(st, mill_at, 0.3, climate == "south")




## Woods round the farmland and over the hills, of the climate's kinds, clear of the fields and the
## town; palms along the beach in the tropics.
func _build_trees(st: SurfaceTool, rng: RandomNumberGenerator, town_left: float, town_reach: float, town_front: float) -> void:
	for i in 170:
		var x := rng.randf_range(-60.0, 45.0)
		var z := rng.randf_range(-34.0, -10.0)
		var y := LowpolyBuilder.land_height(x, z)
		var on_field := false
		for field in _fields:
			if (field as Rect2).grow(0.3).has_point(Vector2(x, z)):
				on_field = true
				break
		if y > 1.0 and not on_field and not (x > town_left - 1.0 and x < town_reach + 1.0 and z > town_front - 17.0):
			LowpolyBuilder.tree(st, Vector3(x, y - 0.1, z), rng.randf_range(1.6, 2.8), LowpolyBuilder.forest.lightened(rng.randf_range(0.1, 0.35)), rng.randi())
	# A dark belt of woods along the far shore of the bay on the left, as the original's picture and the
	# user's reference (2026-11-13) have it: conifers wherever the climate has them.
	var belt_to: float = float(places["fort_at"].x) - float(places["fort_size"]) * 0.8 - 2.0
	for i in 320:
		var x := rng.randf_range(-115.0, belt_to)
		var z := LowpolyBuilder.shore_z(x) - rng.randf_range(2.2, 18.0)
		var y := LowpolyBuilder.land_height(x, z)
		var on_field := false
		for field in _fields:
			if (field as Rect2).grow(0.3).has_point(Vector2(x, z)):
				on_field = true
				break
		if y > 0.4 and y < 10.0 and not on_field:
			LowpolyBuilder.tree(st, Vector3(x, y - 0.1, z), rng.randf_range(2.4, 3.6), LowpolyBuilder.forest.lightened(rng.randf_range(0.0, 0.15)), 0)
	# Woods on the slope to the right of the town and above the yard, as the reference has them.
	var yard_spot: Vector3 = places["yard_at"]
	for i in 220:
		var x := rng.randf_range(town_reach + 2.0, 75.0)
		var z := LowpolyBuilder.shore_z(x) - rng.randf_range(3.0, 30.0)
		if Vector2(x - yard_spot.x, z - yard_spot.z).length() < 7.0:
			continue
		var y := LowpolyBuilder.land_height(x, z)
		if y > 0.6 and y < 10.0:
			LowpolyBuilder.tree(st, Vector3(x, y - 0.1, z), rng.randf_range(2.2, 3.4), LowpolyBuilder.forest.lightened(rng.randf_range(0.0, 0.15)), 0)
	if climate == "tropical":
		var fort_at: Vector3 = places["fort_at"]
		for i in 18:
			var x := rng.randf_range(-34.0, 4.0)
			if absf(x - fort_at.x) < float(places["fort_size"]) * 0.7 + 1.0:
				continue
			var z := LowpolyBuilder.shore_z(x) - rng.randf_range(0.8, 2.5)
			LowpolyBuilder.tree(st, Vector3(x, LowpolyBuilder.land_height(x, z) - 0.05, z), rng.randf_range(2.0, 2.8), LowpolyBuilder.forest.lightened(0.25), 0)


## The land a wide window sees beside the 4:3 middle carries the scene's own things, thinning out
## the further from the middle (the user, 2026-11-10): woods of the climate's trees in patches,
## a few farms with their fields, and along the coast a beach with rocks.
func _build_sides() -> void:
	var st := LowpolyBuilder.begin()
	var rng := RandomNumberGenerator.new()
	rng.seed = 9
	var yard_at: Vector3 = places["yard_at"]
	var thin := func(x: float) -> float: return 1.0 - 0.75 * smoothstep(40.0, 120.0, absf(x - 2.0))
	# Fields and farms on the gentle ground on both sides.
	var fields := []
	var farms := []
	for i in 160:
		var x := rng.randf_range(-120.0, 120.0)
		if absf(x) < 42.0:
			continue
		var z := rng.randf_range(-44.0, 30.0)
		var w := rng.randf_range(2.6, 4.0)
		var d := rng.randf_range(2.0, 3.0)
		var rect := Rect2(x, z - d, w, d)
		var heights := []
		for corner in [rect.position, Vector2(rect.end.x, rect.position.y), rect.end, Vector2(rect.position.x, rect.end.y)]:
			heights.append(LowpolyBuilder.land_height(corner.x, corner.y))
		var low: float = heights.min()
		var high: float = heights.max()
		if low < 0.4 or high - low > 0.8 or LowpolyBuilder.shore_z(rect.get_center().x) - rect.end.y < 2.5 or rng.randf() > float(thin.call(x)) * 0.8:
			continue
		var clash := false
		for other in fields:
			if (other as Rect2).grow(0.5).intersects(rect):
				clash = true
				break
		if clash or Vector2(rect.get_center().x - yard_at.x, rect.get_center().y - yard_at.z).length() < 9.0:
			continue
		fields.append(rect)
		if fields.size() % 6 == 1:
			farms.append(rect)
	LowpolyBuilder.farmland(st, fields, rng)
	for farm in farms:
		var at := Vector3((farm as Rect2).position.x - 0.7, 0, (farm as Rect2).position.y + 0.3)
		at.y = LowpolyBuilder.land_height(at.x, at.z) - 0.1
		LowpolyBuilder.house(st, at, Vector3(1.6, 0.95, 1.1), rng.randf_range(-0.3, 0.3), LowpolyBuilder.walls[0], LowpolyBuilder.roofs[0])
		LowpolyBuilder.house(st, at + Vector3(1.9, 0, -0.3), Vector3(1.8, 0.8, 1.2), rng.randf_range(-0.3, 0.3), LowpolyBuilder.WOOD.darkened(0.1), LowpolyBuilder.roofs[0].darkened(0.1))
	# Woods in patches, the climate's own trees.
	for i in 460:
		var x := rng.randf_range(-125.0, 125.0)
		if absf(x) < 40.0:
			continue
		var z := rng.randf_range(-48.0, 38.0)
		var y := LowpolyBuilder.land_height(x, z)
		if y < 0.8 or LowpolyBuilder.shore_z(x) - z < 2.0 or Vector2(x - yard_at.x, z - yard_at.z).length() < 9.0:
			continue
		if sin(x * 0.11 + 1.3) * cos(z * 0.13) + 0.4 * sin((x + z) * 0.07) < -0.1 or rng.randf() > float(thin.call(x)):
			continue
		var on_field := false
		for field in fields:
			if (field as Rect2).grow(0.4).has_point(Vector2(x, z)):
				on_field = true
				break
		if not on_field:
			LowpolyBuilder.tree(st, Vector3(x, y - 0.1, z), rng.randf_range(1.6, 2.8), LowpolyBuilder.forest.lightened(rng.randf_range(0.1, 0.35)), rng.randi())
	# The coast: rocks along the beach and in its shallows, fewer further out.
	for i in 160:
		var x := rng.randf_range(-125.0, 125.0)
		if absf(x) < 24.0 or rng.randf() > float(thin.call(x)):
			continue
		var z := LowpolyBuilder.shore_z(x) + rng.randf_range(-1.5, 1.0)
		var ground := LowpolyBuilder.land_height(x, z)
		if ground < -0.5:
			continue
		LowpolyBuilder.rock(st, Vector3(x, ground - 0.15, z), rng.randf_range(0.4, 1.1), rng)
	sides = LowpolyBuilder.mesh_of(st)


## The docks: the original's two piers, low and narrow to the ships' harbor scale, each laid at the
## ships' heading through the middle of the original's pier at its length; a walkway from each
## landward end to the shore; a bollard at each berth. Only a port with a yard has them, as only it
## draws HMOORING.
func _build_docks(st: SurfaceTool) -> void:
	if not has_yard:
		return
	var docks: Dictionary = places["docks"]
	var toward: Vector3 = docks["toward"]
	for ends in docks["piers"]:
		LowpolyBuilder.pier(st, ends[1], ends[0], 0.7, 0.22)
		var land_end: Vector3 = ends[1] - toward * 0.3
		var reach := (land_end.z - (LowpolyBuilder.shore_z(land_end.x) + 0.3)) / toward.z
		if reach > 0.3:
			LowpolyBuilder.pier(st, land_end - toward * reach, land_end, 0.6, 0.22)
		LowpolyBuilder.lantern_post(st, ends[0] - toward * 0.25 + Vector3(0, 0.22, 0))
	for hull in Balance.YARD_HULLS:
		var berth: Vector3 = docks["berths"][hull]
		LowpolyBuilder.prism(st, berth - toward * 0.55 + Vector3.UP * 0.26, 0.05, 0.12, 6, LowpolyBuilder.WOOD_DARK, 0.04)


func _docks() -> Dictionary:
	var along := Vector3(cos(HEADING), 0, -sin(HEADING))
	var toward := Vector3(-along.z, 0, along.x)
	var piers := []
	for ends in PIERS:
		var a := on_ground(PIER_PICTURE + ends[0], 0.0)
		var b := on_ground(PIER_PICTURE + ends[1], 0.0)
		var middle := (a + b) / 2.0
		var half := a.distance_to(b) / 2.0
		# Clear of the quay: a pier that comes within 0.7 of the quay's edge (the shore + 0.6) is
		# moved out towards the viewer.
		var nearest := INF
		for k in 9:
			var point := middle + along * lerpf(-half, half, k / 8.0)
			nearest = minf(nearest, point.z - (LowpolyBuilder.shore_z(point.x) + 0.6))
		if nearest < 0.7:
			middle += toward * (0.7 - nearest) / toward.z
		piers.append([middle - along * half, middle + along * half])
	var berths := {}
	for index in Balance.YARD_HULLS.size():
		var hull: String = Balance.YARD_HULLS[index]
		var spot := on_ground(Harbor.MOORING_ORIGIN + Harbor.STOCK_OFFSETS[index] + Vector2(25, 32), 0.0)
		var pier: Array = piers[0] if Harbor.STOCK_OFFSETS[index].y < 50 else piers[1]
		var on_line: Vector3 = pier[0] + along * along.dot(spot - pier[0])
		var beam := float(LowpolyBuilder.HULLS[hull]["beam"]) * SHIP_SCALE
		berths[hull] = on_line + toward * (0.4 + beam / 2.0)
	return {"along": along, "toward": toward, "piers": piers, "berths": berths}



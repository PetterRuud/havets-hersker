class_name LowpolyBuilder
extends RefCounted

## Low-poly meshes built in code, with flat faces and vertex colours, for the harbor's 3D scene
## (HarborScene, HarborLand; notes/overhaul2.md).
##
## Godot's front faces wind clockwise seen from outside, so each triangle is ordered to face away
## from a point inside its shape, and gets that outward flat normal.

const WOOD := Color(0.55, 0.35, 0.19)
const WOOD_LIGHT := Color(0.66, 0.45, 0.25)
const WOOD_DARK := Color(0.3, 0.19, 0.11)
const DECK := Color(0.74, 0.58, 0.38)
const SAIL := Color(0.96, 0.95, 0.91)
const ROPE := Color(0.72, 0.62, 0.42)
const IRON := Color(0.22, 0.22, 0.24)
const WINDOW := Color(0.18, 0.2, 0.24)
const LAMP := Color(1.0, 0.85, 0.45)
const BEAM := Color(0.33, 0.22, 0.14)
# Soft daylight as the user's reference pictures (2026-11-13), true to the original's harbor: grey
# stone, red and brown roofs, pale plaster between dark beams.
const STONE := Color(0.52, 0.51, 0.49)
const STONE_DARK := Color(0.4, 0.39, 0.38)
const ROOF := Color(0.6, 0.28, 0.22)
const ROOF_BROWN := Color(0.46, 0.33, 0.26)
const WALL := Color(0.86, 0.82, 0.72)
const PAVING := Color(0.74, 0.7, 0.62)
const CLOTHES := [Color(0.45, 0.3, 0.2), Color(0.25, 0.4, 0.3), Color(0.6, 0.25, 0.2), Color(0.3, 0.32, 0.45), Color(0.7, 0.6, 0.4)]
const SKIN := Color(0.85, 0.66, 0.5)
const SAND := Color(0.9, 0.82, 0.58)
const GRASS := Color(0.47, 0.57, 0.3)
const FOREST := Color(0.2, 0.36, 0.21)
const ROCK := Color(0.6, 0.58, 0.55)

## The climate the land and the town are dressed for (set_climate). The original has one landscape
## for every port, its seven pictures differing only by the town's size; climates are the remake's
## own. The land's colours, the trees, the houses' walls and roofs, and the crops follow it.
const CLIMATES := ["temperate", "north", "south", "tropical"]
static var climate := "temperate"
static var sand := SAND
static var grass := GRASS
static var forest := FOREST
static var rock_tone := ROCK
## Above this height the ground is snow; very high means none.
static var snow_line := 99.0
static var tree_kinds: Array = ["conifer"]
## The houses: wall colours to pick from, roof colours, the roof's pitch, and whether the walls are
## timber-framed.
static var walls: Array = [WALL]
static var roofs: Array = [ROOF, ROOF_BROWN]
static var pitch := 1.0
static var timber := true
static var crops: Array = []


static func set_climate(name: String) -> void:
	climate = name if name in CLIMATES else "temperate"
	match climate:
		"north":
			sand = Color(0.66, 0.63, 0.55)
			grass = Color(0.36, 0.45, 0.3)
			forest = Color(0.13, 0.25, 0.18)
			rock_tone = Color(0.48, 0.48, 0.47)
			snow_line = 11.0
			tree_kinds = ["conifer", "conifer", "birch"]
			walls = [Color(0.6, 0.24, 0.18), Color(0.72, 0.55, 0.3), Color(0.86, 0.84, 0.78), Color(0.6, 0.24, 0.18)]
			roofs = [Color(0.3, 0.33, 0.28), Color(0.26, 0.27, 0.3)]
			pitch = 1.15
			timber = false
			crops = [Color(0.5, 0.58, 0.3), Color(0.62, 0.6, 0.36), Color(0.42, 0.52, 0.28)]
		"south":
			sand = Color(0.88, 0.78, 0.58)
			grass = Color(0.66, 0.6, 0.36)
			forest = Color(0.3, 0.38, 0.22)
			rock_tone = Color(0.66, 0.6, 0.5)
			snow_line = 99.0
			tree_kinds = ["cypress", "olive", "olive", "pine"]
			walls = [Color(0.95, 0.93, 0.86), Color(0.92, 0.84, 0.68), Color(0.95, 0.93, 0.86)]
			roofs = [Color(0.72, 0.38, 0.24), Color(0.66, 0.34, 0.22)]
			pitch = 0.55
			timber = false
			crops = [Color(0.8, 0.66, 0.36), Color(0.42, 0.46, 0.24), Color(0.62, 0.48, 0.3)]
		"tropical":
			sand = Color(0.93, 0.86, 0.68)
			grass = Color(0.36, 0.6, 0.25)
			forest = Color(0.12, 0.38, 0.16)
			rock_tone = Color(0.5, 0.48, 0.42)
			snow_line = 99.0
			tree_kinds = ["palm", "palm", "broadleaf"]
			walls = [Color(0.95, 0.9, 0.72), Color(0.95, 0.95, 0.9), Color(0.86, 0.72, 0.5)]
			roofs = [Color(0.62, 0.5, 0.3), Color(0.55, 0.43, 0.26)]
			pitch = 1.3
			timber = false
			crops = [Color(0.45, 0.66, 0.26), Color(0.56, 0.7, 0.3), Color(0.36, 0.56, 0.22)]
		_:
			sand = SAND
			grass = GRASS
			forest = FOREST
			rock_tone = ROCK
			snow_line = 99.0
			tree_kinds = ["conifer", "broadleaf", "conifer"]
			walls = [WALL]
			roofs = [ROOF, ROOF_BROWN, Color(0.62, 0.52, 0.4), ROOF.darkened(0.12), ROOF_BROWN.lightened(0.1)]
			pitch = 1.0
			timber = true
			crops = [Color(0.72, 0.7, 0.4), Color(0.48, 0.6, 0.3), Color(0.58, 0.66, 0.34), Color(0.66, 0.68, 0.38)]

## Hull types as the game counts them (Balance.YARD_HULLS): length, beam, masts, castle.
## Each type told apart at a glance (the user, 2026-11-10): its size and masts, its shape (a fine
## bow on the frigate and the corvette, the fluyt's pear-shaped hull narrowing to its deck, the
## galleon's high castle) and its paint: "upper" the topside strake, "band" the gun deck's strake.
## Since 2026-11-13 all in brown wood as the user's reference pictures have them, the band keeping
## only a hint of each type's old paint (green brig, blue-grey corvette, ochre frigate and galleon).
##   galleon  the largest, four masts, dark wood with an ochre band, a high stern castle
##   fluyt    a round-bellied merchant, unpainted, narrow at the deck, a tall narrow stern
##   frigate  long and low, dark wood with an ochre gun stripe
##   corvette smaller, light wood with a grey-blue band
##   brig     the smallest, two masts, a green-grey band
const HULLS := {
	"brig": {"length": 5.4, "beam": 1.35, "masts": 2, "castle": 0.0, "tall": 5.0, "upper": Color(0.5, 0.33, 0.2), "band": Color(0.37, 0.4, 0.27), "fine": true},
	"corvette": {"length": 7.0, "beam": 1.55, "masts": 3, "castle": 0.0, "tall": 6.0, "upper": Color(0.55, 0.37, 0.22), "band": Color(0.34, 0.33, 0.36), "fine": true},
	"frigate": {"length": 9.6, "beam": 1.8, "masts": 3, "castle": 0.3, "tall": 7.8, "upper": Color(0.36, 0.24, 0.15), "band": Color(0.6, 0.48, 0.28), "fine": true},
	"fluyt": {"length": 8.2, "beam": 2.5, "masts": 3, "castle": 0.9, "tall": 6.2, "upper": Color(0.5, 0.33, 0.2), "band": Color(0.44, 0.29, 0.17), "tumble": 0.66},
	"galleon": {"length": 10.6, "beam": 2.5, "masts": 4, "castle": 1.45, "tall": 8.4, "upper": Color(0.46, 0.27, 0.17), "band": Color(0.58, 0.42, 0.22)},
}
## A flag's colours: field, cross (none when equal).
const FLAGS := {
	"england": [Color(0.95, 0.95, 0.95), Color(0.8, 0.1, 0.12)],
	"france": [Color(0.15, 0.25, 0.65), Color(0.95, 0.85, 0.3)],
	"spain": [Color(0.9, 0.75, 0.15), Color(0.75, 0.1, 0.1)],
	"portugal": [Color(0.15, 0.45, 0.2), Color(0.8, 0.1, 0.1)],
	"pirates": [Color(0.08, 0.08, 0.08), Color(0.9, 0.9, 0.9)],
}


# --- Triangles ------------------------------------------------------------------------------------

## One flat triangle facing away from inside.
## UV.x carries a flag's distance from its pole (0 at the pole), for the shader's wave; 0 elsewhere.
static func tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, color: Color, inside: Vector3, uvs: Array = []) -> void:
	var n := (b - a).cross(c - a)
	if n.length_squared() < 0.0000001:
		return
	var outward := n if n.dot((a + b + c) / 3.0 - inside) >= 0.0 else -n
	var ua: Vector2 = uvs[0] if uvs.size() == 3 else Vector2.ZERO
	var ub: Vector2 = uvs[1] if uvs.size() == 3 else Vector2.ZERO
	var uc: Vector2 = uvs[2] if uvs.size() == 3 else Vector2.ZERO
	# Clockwise from outside: the cross product points inwards.
	if n.dot(outward) > 0.0:
		var t := b
		b = c
		c = t
		var tu := ub
		ub = uc
		uc = tu
	st.set_color(color)
	st.set_normal(outward.normalized())
	# UV is set only where it means something (a flag's wave). Elsewhere a vertex keeps the last UV
	# set, which nothing reads: the shaders wave only a flag's colour (FLAG).
	if uvs.size() == 3:
		st.set_uv(ua)
		st.add_vertex(a)
		st.set_uv(ub)
		st.add_vertex(b)
		st.set_uv(uc)
		st.add_vertex(c)
	else:
		st.add_vertex(a)
		st.add_vertex(b)
		st.add_vertex(c)


static func quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, color: Color, inside: Vector3) -> void:
	tri(st, a, b, c, color, inside)
	tri(st, a, c, d, color, inside)


## A thin surface seen from both sides (sails, flags). Its colour's alpha is THIN, so an outline
## shell can leave it out: a shell around a sheet would cover it.
const THIN := 0.99
## A flag's alpha, so the toon shader waves it.
const FLAG := 0.98
static func two_sided(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, color: Color, uvs: Array = []) -> void:
	if color.a > FLAG:
		color.a = THIN
	var n := (b - a).cross(c - a).normalized()
	tri(st, a, b, c, color, (a + b + c) / 3.0 - n, uvs)
	tri(st, a, b, c, color, (a + b + c) / 3.0 + n, uvs)


static func box(st: SurfaceTool, center: Vector3, size: Vector3, color: Color, turn := 0.0) -> void:
	var h := size / 2.0
	# The eight corners straight, without a lambda: boxes are most of a town's triangles.
	var bx := Vector3(cos(turn), 0, -sin(turn)) * h.x
	var by := Vector3(0, h.y, 0)
	var bz := Vector3(sin(turn), 0, cos(turn)) * h.z
	var c0 := center - bx - by - bz
	var c1 := center + bx - by - bz
	var c2 := center + bx - by + bz
	var c3 := center - bx - by + bz
	var c4 := center - bx + by - bz
	var c5 := center + bx + by - bz
	var c6 := center + bx + by + bz
	var c7 := center - bx + by + bz
	quad(st, c0, c1, c2, c3, color, center)
	quad(st, c4, c5, c6, c7, color, center)
	quad(st, c0, c1, c5, c4, color, center)
	quad(st, c1, c2, c6, c5, color, center)
	quad(st, c2, c3, c7, c6, color, center)
	quad(st, c3, c0, c4, c7, color, center)


## A prism of n sides standing on the ground (towers, masts, trunks).
static func prism(st: SurfaceTool, base: Vector3, radius: float, height: float, sides: int, color: Color, top_radius := -1.0) -> void:
	var r2 := radius if top_radius < 0.0 else top_radius
	var inside := base + Vector3.UP * height * 0.5
	for i in sides:
		var a0 := TAU * i / sides
		var a1 := TAU * (i + 1) / sides
		var b0 := base + Vector3(cos(a0), 0, sin(a0)) * radius
		var b1 := base + Vector3(cos(a1), 0, sin(a1)) * radius
		var t0 := base + Vector3(cos(a0) * r2, height, sin(a0) * r2)
		var t1 := base + Vector3(cos(a1) * r2, height, sin(a1) * r2)
		quad(st, b0, b1, t1, t0, color, inside)
		if r2 > 0.0:
			tri(st, base + Vector3.UP * height, t0, t1, color, inside)


## A square rod from a to b (rigging, braces, rails at an angle).
static func beam(st: SurfaceTool, a: Vector3, b: Vector3, thick: float, color: Color) -> void:
	var dir := b - a
	if dir.length_squared() < 0.000001:
		return
	var y := dir.normalized()
	var x := (y.cross(Vector3.FORWARD) if absf(y.z) < 0.9 else y.cross(Vector3.RIGHT)).normalized()
	var z := x.cross(y)
	var h := thick / 2.0
	var c: Array = []
	for end in [a, b]:
		for corner in [[-1, -1], [1, -1], [1, 1], [-1, 1]]:
			c.append(end + x * h * corner[0] + z * h * corner[1])
	var inside := (a + b) / 2.0
	for face in [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [0, 1, 2, 3], [4, 5, 6, 7]]:
		quad(st, c[face[0]], c[face[1]], c[face[2]], c[face[3]], color, inside)


## A chunky rock: a prism with uneven corners.
static func rock(st: SurfaceTool, at: Vector3, size: float, rng: RandomNumberGenerator) -> void:
	var sides := 6
	var low: Array = []
	var high: Array = []
	for i in sides:
		var a := TAU * i / sides + rng.randf_range(-0.3, 0.3)
		var r := size * rng.randf_range(0.7, 1.1)
		low.append(at + Vector3(cos(a) * r, -size * 0.3, sin(a) * r))
		high.append(at + Vector3(cos(a) * r * 0.6, size * rng.randf_range(0.5, 0.9), sin(a) * r * 0.6))
	var top := at + Vector3(rng.randf_range(-0.2, 0.2) * size, size * 1.1, rng.randf_range(-0.2, 0.2) * size)
	var inside := at + Vector3.UP * size * 0.3
	for i in sides:
		var j := (i + 1) % sides
		var shade := ROCK.darkened(rng.randf_range(0.0, 0.25))
		quad(st, low[i], low[j], high[j], high[i], shade, inside)
		tri(st, high[i], high[j], top, shade.lightened(0.1), inside)


static func barrel(st: SurfaceTool, at: Vector3) -> void:
	prism(st, at, 0.28, 0.75, 8, WOOD_LIGHT, 0.28)
	prism(st, at + Vector3.UP * 0.12, 0.3, 0.08, 8, IRON, 0.3)
	prism(st, at + Vector3.UP * 0.55, 0.3, 0.08, 8, IRON, 0.3)
	prism(st, at + Vector3.UP * 0.75, 0.27, 0.02, 8, WOOD_DARK, 0.0)


static func crate(st: SurfaceTool, at: Vector3, size: float, turn: float) -> void:
	box(st, at + Vector3.UP * size / 2.0, Vector3.ONE * size, WOOD_LIGHT, turn)
	box(st, at + Vector3.UP * size / 2.0, Vector3(size * 1.02, size * 0.18, size * 1.02), WOOD_DARK, turn)
	box(st, at + Vector3.UP * size / 2.0, Vector3(size * 0.18, size * 1.02, size * 1.02), WOOD_DARK, turn)


static func lantern_post(st: SurfaceTool, at: Vector3) -> void:
	box(st, at + Vector3.UP * 0.9, Vector3(0.12, 1.8, 0.12), WOOD_DARK)
	box(st, at + Vector3(0.2, 1.75, 0), Vector3(0.45, 0.07, 0.07), WOOD_DARK)
	box(st, at + Vector3(0.38, 1.5, 0), Vector3(0.18, 0.24, 0.18), LAMP)
	prism(st, at + Vector3(0.38, 1.62, 0), 0.14, 0.12, 4, IRON, 0.0)


static func mesh_of(st: SurfaceTool) -> ArrayMesh:
	return st.commit()


static func begin() -> SurfaceTool:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_uv(Vector2.ZERO)
	return st


# --- Ships ----------------------------------------------------------------------------------------

## A ship of a hull type under a nation's flag, bow towards +x, the waterline at y 0: a planked hull
## with a rail, gun ports by hull, a stern castle with windows, masts with braced yards, sails and
## shrouds, a bowsprit with a jib, a lantern astern.
static func ship(hull_type: String, owner: String, furled := false) -> ArrayMesh:
	var spec: Dictionary = HULLS.get(hull_type, HULLS["brig"])
	var length: float = spec["length"]
	var beam_w: float = spec["beam"]
	var castle := float(spec["castle"])
	var st := begin()
	var rings := _hull(st, length, beam_w, castle, spec)
	_rail(st, rings, spec.get("band", WOOD_LIGHT))
	_gun_ports(st, rings, {"brig": 3, "corvette": 4, "frigate": 6, "fluyt": 2, "galleon": 6}.get(hull_type, 3))
	var stern := -length / 2.0
	var deck := 0.7
	# The type's paint on what shows from above too: the castles and the rail (HULLS).
	var upper: Color = spec.get("upper", WOOD)
	var band: Color = spec.get("band", WOOD_LIGHT)
	if castle > 0.0:
		var cx := stern + length * 0.1
		box(st, Vector3(cx, deck + castle * 0.5, 0), Vector3(length * 0.2, castle, beam_w * 0.86 * float(spec.get("tumble", 1.0))), upper)
		box(st, Vector3(cx, deck + castle * 0.8, 0), Vector3(length * 0.205, castle * 0.12, beam_w * 0.87 * float(spec.get("tumble", 1.0))), band)
		box(st, Vector3(cx, deck + castle + 0.04, 0), Vector3(length * 0.21, 0.08, beam_w * 0.9), WOOD_DARK)
		for side in [-1, 1]:
			for k in 2:
				box(st, Vector3(cx - length * 0.05 + k * length * 0.08, deck + castle * 0.55, side * beam_w * 0.44), Vector3(0.22, castle * 0.35, 0.03), WINDOW)
		# The stern windows across the transom, framed, and a gallery rail along the castle's top.
		for k in 3:
			box(st, Vector3(stern - 0.01, deck + castle * 0.5, -0.5 + k * 0.5), Vector3(0.03, castle * 0.45, 0.34), WOOD_LIGHT)
			box(st, Vector3(stern - 0.03, deck + castle * 0.5, -0.5 + k * 0.5), Vector3(0.03, castle * 0.35, 0.26), WINDOW)
		box(st, Vector3(stern - 0.02, deck + castle * 0.2, 0), Vector3(0.04, 0.07, beam_w * 0.9), WOOD_DARK)
		var gx0 := cx - length * 0.1
		var gx1 := cx + length * 0.1
		var gy := deck + castle + 0.08
		for side in [-1, 1]:
			var gz: float = side * beam_w * 0.43
			for k in 5:
				box(st, Vector3(lerpf(gx0, gx1, k / 4.0), gy + 0.12, gz), Vector3(0.04, 0.24, 0.04), WOOD_DARK)
			beam(st, Vector3(gx0, gy + 0.24, gz), Vector3(gx1, gy + 0.24, gz), 0.05, WOOD_LIGHT)
		# The quarter galleries: a box with a window on each side of the stern.
		for side in [-1, 1]:
			box(st, Vector3(stern + 0.35, deck + castle * 0.45, side * beam_w * 0.5), Vector3(0.5, castle * 0.6, 0.18), WOOD_LIGHT)
			box(st, Vector3(stern + 0.35, deck + castle * 0.45, side * (beam_w * 0.5 + 0.1)), Vector3(0.3, castle * 0.3, 0.02), WINDOW)
	# A forecastle at the bow.
	box(st, Vector3(length * 0.32, deck + 0.35, 0), Vector3(length * 0.14, 0.4, beam_w * 0.75 * float(spec.get("tumble", 1.0))), upper)
	box(st, Vector3(length * 0.32, deck + 0.57, 0), Vector3(length * 0.15, 0.06, beam_w * 0.8), WOOD_DARK)
	for side in [-1, 1]:
		beam(st, Vector3(length * 0.25, deck + 0.78, side * beam_w * 0.37), Vector3(length * 0.39, deck + 0.78, side * beam_w * 0.3), 0.05, WOOD_LIGHT)
		for k in 3:
			box(st, Vector3(length * (0.25 + 0.07 * k), deck + 0.68, side * beam_w * (0.37 - 0.035 * k)), Vector3(0.04, 0.2, 0.04), WOOD_DARK)
	# On deck: a hatch grating, the capstan, barrels by the mainmast.
	box(st, Vector3(length * 0.08, deck + 0.06, 0), Vector3(length * 0.1, 0.12, beam_w * 0.35), WOOD_DARK)
	for k in 3:
		box(st, Vector3(length * 0.08, deck + 0.125, -beam_w * 0.12 + k * beam_w * 0.12), Vector3(length * 0.1, 0.02, 0.04), WOOD_LIGHT)
	prism(st, Vector3(-length * 0.08, deck, 0), 0.14, 0.3, 6, WOOD_LIGHT, 0.1)
	box(st, Vector3(-length * 0.08, deck + 0.3, 0), Vector3(0.6, 0.04, 0.04), WOOD_DARK)
	for k in 2:
		prism(st, Vector3(length * 0.16, deck, (k - 0.5) * beam_w * 0.4), 0.12, 0.28, 6, WOOD, 0.1)
	# The beakhead under the bowsprit, and an anchor catted at the bow.
	beam(st, Vector3(length * 0.46, 0.75, 0), Vector3(length * 0.58, 0.85, 0), 0.16, WOOD_DARK)
	box(st, Vector3(length * 0.59, 0.9, 0), Vector3(0.14, 0.2, 0.1), LAMP.darkened(0.2))
	var anchor := Vector3(length * 0.38, 0.6, beam_w * 0.42)
	beam(st, anchor + Vector3(0, 0.35, 0), anchor + Vector3(0, -0.35, 0.04), 0.05, IRON.darkened(0.3))
	beam(st, anchor + Vector3(-0.18, -0.25, 0.05), anchor + Vector3(0.18, -0.25, 0.05), 0.05, IRON.darkened(0.3))
	beam(st, anchor + Vector3(-0.2, 0.3, 0), anchor + Vector3(0.2, 0.3, 0), 0.04, WOOD_DARK)
	# The rudder and the lantern astern.
	box(st, Vector3(stern - 0.1, 0.1, 0), Vector3(0.15, 1.0, 0.08), WOOD_DARK)
	var top := deck + castle
	box(st, Vector3(stern + 0.1, top + 0.5, 0), Vector3(0.05, 0.9, 0.05), WOOD_DARK)
	box(st, Vector3(stern + 0.1, top + 1.0, 0), Vector3(0.22, 0.28, 0.22), LAMP)
	var masts := int(spec["masts"])
	var tops: Array = []
	for i in masts:
		var x := lerpf(-length * 0.28, length * 0.28, float(i) / maxf(1.0, masts - 1))
		var tall: float = float(spec["tall"]) * (1.0 if i == masts / 2 else 0.85)
		# The aftermost mast of a three- or four-master carries a lateen sail, as a carrack's mizzen.
		if i == 0 and masts >= 3 and not furled:
			tops.append(_lateen(st, x, tall * 0.8, beam_w))
		else:
			tops.append(_mast(st, x, tall, beam_w, i == masts / 2, owner, furled))
	# The bowsprit and its jib to the foremast.
	var bow := Vector3(length * 0.5, 1.0, 0)
	var tip := bow + Vector3(length * 0.28, 0.6, 0)
	beam(st, bow, tip, 0.09, WOOD_DARK)
	var fore: Vector3 = tops[masts - 1]
	if not furled:
		two_sided(st, tip, fore + Vector3(0, -0.4, 0), Vector3(fore.x, deck + 1.2, 0), SAIL)
	# Stays between the mastheads and to the bowsprit.
	for i in range(1, tops.size()):
		beam(st, tops[i - 1], tops[i], 0.025, ROPE)
	beam(st, fore, tip, 0.025, ROPE)
	return mesh_of(st)


## The hull lofted from cross-sections, in strakes of planking: light above the wale, dark below.
## Returns the rings for the rail and the gun ports.
static func _hull(st: SurfaceTool, length: float, beam_w: float, castle: float, spec: Dictionary = {}) -> Array:
	# A fine bow narrows from further aft and to a sharper point.
	var waist := 0.58 if bool(spec.get("fine", false)) else 0.72
	var point := 0.9 if bool(spec.get("fine", false)) else 0.55
	# Tumblehome: the deck narrower than the belly (the fluyt).
	var tumble := float(spec.get("tumble", 1.0))
	var sections := 12
	var rings: Array = []
	for i in sections + 1:
		var t := float(i) / sections
		var x := lerpf(-length / 2.0, length / 2.0, t)
		# Full aft, fine forward to a point at the bow.
		# Round and full like a cog or carrack: wide almost to the bow, a high sheer at both ends.
		var half := beam_w / 2.0 * 1.15 * (0.85 + 0.15 * sin(PI * t)) * (1.0 if t < waist else pow(clampf((1.0 - t) / (1.0 - waist), 0.0, 1.0), point))
		var deck := 0.7 + 0.35 * pow(absf(t - 0.45) * 2.0, 2.0)
		var keel := -0.55 * clampf(sin(PI * clampf(t, 0.04, 0.96)) * 1.5, 0.3, 1.0)
		rings.append([Vector3(x, deck, -half * tumble), Vector3(x, 0.45, -half * 1.02), Vector3(x, 0.05, -half * 0.96), Vector3(x, keel * 0.6, -half * 0.62),
			Vector3(x, keel, 0), Vector3(x, keel * 0.6, half * 0.62), Vector3(x, 0.05, half * 0.96), Vector3(x, 0.45, half * 1.02), Vector3(x, deck, half * tumble)])
	var upper: Color = spec.get("upper", WOOD_LIGHT)
	var band: Color = spec.get("band", WOOD)
	var strakes := [upper, band, WOOD_DARK, WOOD_DARK, WOOD_DARK, WOOD_DARK, band, upper]
	for i in sections:
		var a: Array = rings[i]
		var b: Array = rings[i + 1]
		var inside := Vector3((a[0].x + b[0].x) / 2.0, 0.2, 0)
		for k in 8:
			quad(st, a[k], a[k + 1], b[k + 1], b[k], strakes[k], inside)
		# Deck planks in two shades.
		quad(st, a[0], a[8], b[8], b[0], DECK if i % 2 == 0 else DECK.darkened(0.08), Vector3(inside.x, -1.0, 0))
	# The wale: a dark band along each side at the waterline's top.
	for i in sections:
		var a: Array = rings[i]
		var b: Array = rings[i + 1]
		for side in [[1, 2], [7, 6]]:
			var lift := Vector3(0, 0.02, 0)
			quad(st, a[side[0]] + lift, b[side[0]] + lift, b[side[0]] + lift + Vector3(0, -0.09, 0), a[side[0]] + lift + Vector3(0, -0.09, 0), WOOD_DARK.darkened(0.2), Vector3(a[0].x, 0.4, 0))
	# The upper wale between the gun deck and the rail, and seams between the strakes below it.
	for i in sections:
		var a: Array = rings[i]
		var b: Array = rings[i + 1]
		for side in [[0, 1], [8, 7]]:
			beam(st, a[side[0]].lerp(a[side[1]], 0.5), b[side[0]].lerp(b[side[1]], 0.5), 0.06, WOOD_DARK.darkened(0.15))
			beam(st, a[side[1]].lerp(a[2 if side[0] == 0 else 6], 0.5), b[side[1]].lerp(b[2 if side[0] == 0 else 6], 0.5), 0.025, WOOD_DARK)
	var stern: Array = rings[0]
	for k in range(1, 8):
		tri(st, stern[0], stern[k], stern[k + 1], WOOD, Vector3(1, 0.2, 0))
	return rings


## Posts along the gunwale and a rail on top.
static func _rail(st: SurfaceTool, rings: Array, top := WOOD_LIGHT) -> void:
	for side in [0, 8]:
		for i in range(1, rings.size() - 1):
			var p: Vector3 = rings[i][side]
			box(st, p + Vector3.UP * 0.18, Vector3(0.06, 0.36, 0.06), WOOD_DARK)
		for i in rings.size() - 2:
			beam(st, rings[i][side] + Vector3.UP * 0.36, rings[i + 1][side] + Vector3.UP * 0.36, 0.09, top)


static func _gun_ports(st: SurfaceTool, rings: Array, count: int) -> void:
	var first := 2
	var last := rings.size() - 4
	for k in count:
		var i := int(lerpf(first, last, (k + 0.5) / count))
		for side in [1, 7]:
			var p: Vector3 = (rings[i][side] + rings[i + 1][side]) / 2.0
			var out := Vector3(0, 0, signf(p.z) * 0.02)
			box(st, p + out + Vector3.UP * 0.13, Vector3(0.22, 0.17, 0.02), IRON)
			# The gun's muzzle out of the port, and the lid hinged up above it.
			var mouth := p + out + Vector3.UP * 0.12
			beam(st, mouth, mouth + Vector3(0, 0.01, signf(p.z) * 0.2), 0.07, IRON.darkened(0.4))
			box(st, p + out * 2.0 + Vector3.UP * 0.3, Vector3(0.22, 0.03, 0.12), WOOD_DARK)


## A mast with a lateen sail: a long yard slanting fore and aft, a triangle of canvas under it.
static func _lateen(st: SurfaceTool, x: float, tall: float, beam_w: float) -> Vector3:
	prism(st, Vector3(x, 0.6, 0), 0.08, tall, 6, WOOD_DARK, 0.05)
	var low := Vector3(x + 1.2, 1.4, 0.05)
	var high := Vector3(x - 1.6, 0.6 + tall + 0.6, 0.05)
	beam(st, low, high, 0.08, WOOD_DARK)
	two_sided(st, low, high, Vector3(x - 0.3, 1.3, 0.15), SAIL)
	return Vector3(x, 0.6 + tall, 0)


## A mast with its top, braced yards, sails and shrouds. Returns the masthead.
static func _mast(st: SurfaceTool, x: float, tall: float, beam_w: float, main: bool, owner: String, furled := false) -> Vector3:
	prism(st, Vector3(x, 0.6, 0), 0.09, tall, 6, WOOD_DARK, 0.05)
	var spread := beam_w * 1.5
	var yards := 3 if tall > 6.0 else 2
	# The yards braced round so the square sails turn their faces three-quarters towards the viewer,
	# as the user's reference pictures show them (2026-11-13), and not edge-on along the hull.
	var brace := -0.9
	var turn := Basis(Vector3.UP, brace)
	var r := func(v: Vector3) -> Vector3: return Vector3(x, v.y, 0) + turn * (v - Vector3(x, v.y, 0))
	for k in yards:
		var low := 1.6 + (tall - 1.8) * float(k) / yards
		var high := 1.6 + (tall - 1.8) * float(k + 1) / yards - 0.15
		var w := spread * (1.0 - 0.18 * k)
		box(st, Vector3(x, high, 0), Vector3(0.08, 0.08, w * 1.1), WOOD_DARK, brace)
		# The top (platform) under the upper yards.
		if k == 0:
			# A round fighting top with a rim.
			prism(st, Vector3(x, high + 0.04, 0), 0.32, 0.18, 8, WOOD, 0.36)
			prism(st, Vector3(x, high + 0.2, 0), 0.37, 0.05, 8, WOOD_DARK, 0.37)
		if furled:
			# At anchor the sail is furled: a bundle of canvas along the yard.
			beam(st, r.call(Vector3(x + 0.05, high - 0.1, -w * 0.48)), r.call(Vector3(x + 0.05, high - 0.1, w * 0.48)), 0.16, SAIL.darkened(0.05))
			continue
		var bulge := Vector3(0.35, 0, 0)
		var tl: Vector3 = r.call(Vector3(x + 0.04, high, -w / 2.0))
		var tr: Vector3 = r.call(Vector3(x + 0.04, high, w / 2.0))
		var bl: Vector3 = r.call(Vector3(x + 0.04, low, -w / 2.0 * 0.95))
		var br: Vector3 = r.call(Vector3(x + 0.04, low, w / 2.0 * 0.95))
		var ml: Vector3 = r.call((Vector3(x + 0.04, high, -w / 2.0) + Vector3(x + 0.04, low, -w / 2.0 * 0.95)) / 2.0 + bulge)
		var mr: Vector3 = r.call((Vector3(x + 0.04, high, w / 2.0) + Vector3(x + 0.04, low, w / 2.0 * 0.95)) / 2.0 + bulge)
		two_sided(st, tl, tr, mr, SAIL)
		two_sided(st, tl, mr, ml, SAIL)
		two_sided(st, ml, mr, br, SAIL.darkened(0.07))
		two_sided(st, ml, br, bl, SAIL.darkened(0.07))
	var head := Vector3(x, 0.6 + tall, 0)
	# Shrouds from the masthead down to the rail on each side.
	# The truck, a red cap on the masthead.
	prism(st, head, 0.07, 0.14, 6, Color(0.62, 0.2, 0.14), 0.05)
	var from := head + Vector3(0, -0.3, 0)
	for side in [-1, 1]:
		var feet: Array = []
		for k in 3:
			feet.append(Vector3(x - 0.5 + k * 0.4, 1.05, side * beam_w * 0.48))
			beam(st, from, feet[k], 0.025, ROPE)
		# Ratlines across the shrouds, a ladder for the topmen.
		for k in 6:
			var t := 0.35 + 0.1 * k
			beam(st, from.lerp(feet[0], t), from.lerp(feet[2], t), 0.015, ROPE)
	if main:
		_flag(st, head, owner)
	return head


static func _flag(st: SurfaceTool, top: Vector3, owner: String) -> void:
	var colors: Array = FLAGS.get(Balance.country_id(owner), FLAGS["england"])
	var field: Color = colors[0]
	var cross: Color = colors[1]
	field.a = FLAG
	cross.a = FLAG
	var w := 1.0
	var h := 0.6
	# The flag in a grid of cells, so the wave bends it; UV.x is the distance from the pole.
	var cols := 4
	for i in cols:
		var x0 := -w * i / cols
		var x1 := -w * (i + 1) / cols
		var u0 := Vector2(float(i) / cols, 0)
		var u1 := Vector2(float(i + 1) / cols, 0)
		var p00 := top + Vector3(x0, 0, 0)
		var p10 := top + Vector3(x1, 0, 0)
		var p01 := top + Vector3(x0, -h, 0)
		var p11 := top + Vector3(x1, -h, 0)
		two_sided(st, p00, p10, p11, field, [u0, u1, u1])
		two_sided(st, p00, p11, p01, field, [u0, u1, u0])
	if cross != field:
		var cx := -w * 0.4
		var bar := 0.09
		# The upright of the cross, then the bar across, a hair in front on both sides.
		for side in [-1, 1]:
			var off := Vector3(0, 0, side * 0.012)
			var u := Vector2(0.4, 0)
			two_sided(st, top + Vector3(cx + bar, 0, 0) + off, top + Vector3(cx - bar, 0, 0) + off, top + Vector3(cx - bar, -h, 0) + off, cross, [u, u, u])
			two_sided(st, top + Vector3(cx + bar, 0, 0) + off, top + Vector3(cx - bar, -h, 0) + off, top + Vector3(cx + bar, -h, 0) + off, cross, [u, u, u])
			for k in cols:
				var x0 := -w * k / cols
				var x1 := -w * (k + 1) / cols
				var u0 := Vector2(float(k) / cols, 0)
				var u1 := Vector2(float(k + 1) / cols, 0)
				two_sided(st, top + Vector3(x0, -h / 2.0 + bar, 0) + off, top + Vector3(x1, -h / 2.0 + bar, 0) + off, top + Vector3(x1, -h / 2.0 - bar, 0) + off, cross, [u0, u1, u1])
				two_sided(st, top + Vector3(x0, -h / 2.0 + bar, 0) + off, top + Vector3(x1, -h / 2.0 - bar, 0) + off, top + Vector3(x0, -h / 2.0 - bar, 0) + off, cross, [u0, u1, u0])


# --- Buildings ------------------------------------------------------------------------------------

const DOOR := Color(0.62, 0.34, 0.2)


## A timber-framed town house, after the Tripo test house: a stone plinth, a storey of frame and
## plaster per 0.95 of height with each upper storey jutting out over the one below, framed windows
## with a cross and a sill, a door with a step, studs and braces, a thick roof with bargeboards, a
## framed gable and a capped chimney.
## plain: plastered walls even where the climate's houses are timber-framed.
static func house(st: SurfaceTool, at: Vector3, size: Vector3, turn: float, wall := WALL, roof := ROOF, plain := false) -> void:
	var basis := Basis(Vector3.UP, turn)
	var p := func(x: float, y: float, z: float) -> Vector3: return at + basis * Vector3(x, y, z)
	var floors := maxi(1, roundi(size.y / 0.95)) if size.y > 0.05 else 0
	var storey := size.y / maxi(floors, 1)
	var jut := 0.0 if plain else 0.07
	if floors > 0:
		box(st, p.call(0, 0.07, 0), Vector3(size.x + 0.06, 0.14, size.z + 0.06), STONE_DARK, turn)
	for f in floors:
		var y0 := f * storey
		var sx := size.x + jut * 2.0 * f
		var sz := size.z + jut * 2.0 * f
		var hx := sx / 2.0
		var hz := sz / 2.0
		box(st, p.call(0, y0 + storey / 2.0, 0), Vector3(sx, storey, sz), wall, turn)
		if plain or not timber:
			# Plastered or boarded walls: windows and the door, no frame.
			var plain_bays := maxi(1, int(sx / 0.55))
			for cz in [-1, 1]:
				for i in plain_bays:
					var wx := -hx + (i + 0.5) * sx / plain_bays
					if f == 0 and cz == 1 and i == plain_bays / 2:
						box(st, p.call(wx, 0.28, cz * (hz + 0.02)), Vector3(0.24, 0.52, 0.035), DOOR, turn)
					else:
						_window(st, p.call(wx, y0 + storey * 0.56, cz * (hz + 0.02)), Vector3(0, 0, cz), turn)
			box(st, p.call(0, y0 + 0.04, 0), Vector3(sx + 0.03, 0.08, sz + 0.03), wall.darkened(0.15), turn)
			continue
		for cx in [-1, 1]:
			for cz in [-1, 1]:
				box(st, p.call(cx * hx, y0 + storey / 2.0, cz * hz), Vector3(0.08, storey, 0.08), BEAM, turn)
		# The sill beam all round; on the upper storeys it shows as the jetty's edge.
		for cz in [-1, 1]:
			box(st, p.call(0, y0 + 0.04, cz * (hz + 0.015)), Vector3(sx + 0.05, 0.08, 0.05), BEAM, turn)
		for cx in [-1, 1]:
			box(st, p.call(cx * (hx + 0.015), y0 + 0.04, 0), Vector3(0.05, 0.08, sz + 0.05), BEAM, turn)
		var bays := maxi(1, int(sx / 0.55))
		var bay := sx / bays
		for cz in [-1, 1]:
			var face: float = cz * (hz + 0.02)
			for i in bays:
				var wx := -hx + (i + 0.5) * bay
				if f == 0 and cz == 1 and i == bays / 2:
					box(st, p.call(wx, 0.3, face), Vector3(0.34, 0.6, 0.035), BEAM, turn)
					box(st, p.call(wx, 0.28, face + cz * 0.008), Vector3(0.24, 0.52, 0.035), DOOR, turn)
					box(st, p.call(wx, 0.03, face + cz * 0.1), Vector3(0.4, 0.06, 0.18), STONE_DARK, turn)
				else:
					_window(st, p.call(wx, y0 + storey * 0.56, face), Vector3(0, 0, cz), turn)
				if i > 0:
					box(st, p.call(-hx + i * bay, y0 + storey / 2.0, cz * (hz + 0.012)), Vector3(0.05, storey, 0.04), BEAM, turn)
			# Braces in the end bays.
			for side in [-1, 1]:
				beam(st, p.call(side * (hx - 0.04), y0 + 0.08, cz * (hz + 0.025)),
					p.call(side * (hx - bay * 0.45), y0 + storey - 0.05, cz * (hz + 0.025)), 0.045, BEAM)
		for cx in [-1, 1]:
			_window(st, p.call(cx * (hx + 0.02), y0 + storey * 0.56, 0), Vector3(cx, 0, 0), turn)
	# The roof sits on the top storey.
	var top_grow := jut * maxi(floors - 1, 0)
	var h := Vector3(size.x / 2.0 + top_grow, 0, size.z / 2.0 + top_grow)
	var top := at.y + size.y
	var ridge := maxf(size.y, 0.8) * 0.7 * pitch
	var c := func(x: float, z: float, y: float) -> Vector3: return Vector3(at.x, 0, at.z) + basis * Vector3(x, 0, z) + Vector3.UP * y
	var e := 0.2
	var a: Vector3 = c.call(-h.x - e, -h.z - e, top - 0.08)
	var b: Vector3 = c.call(h.x + e, -h.z - e, top - 0.08)
	var d: Vector3 = c.call(h.x + e, h.z + e, top - 0.08)
	var f2: Vector3 = c.call(-h.x - e, h.z + e, top - 0.08)
	var r0: Vector3 = c.call(-h.x - e, 0, top + ridge)
	var r1: Vector3 = c.call(h.x + e, 0, top + ridge)
	var inside := Vector3(at.x, top + ridge * 0.3, at.z)
	# Shingles: four courses down each side, a shade apart, each course's lower edge a lip.
	for k in 4:
		var t0 := k / 4.0
		var t1 := (k + 1) / 4.0
		var shade := 0.05 * k
		quad(st, r0.lerp(a, t0), r1.lerp(b, t0), r1.lerp(b, t1), r0.lerp(a, t1), roof.darkened(shade), inside)
		quad(st, r0.lerp(f2, t0), r1.lerp(d, t0), r1.lerp(d, t1), r0.lerp(f2, t1), roof.darkened(0.12 + shade), inside)
		if k > 0:
			beam(st, r0.lerp(a, t0), r1.lerp(b, t0), 0.035, roof.darkened(0.25))
			beam(st, r0.lerp(f2, t0), r1.lerp(d, t0), 0.035, roof.darkened(0.3))
	# The roof's thickness: a dark board under each eave and up each gable.
	beam(st, a, b, 0.07, roof.darkened(0.35))
	beam(st, f2, d, 0.07, roof.darkened(0.35))
	for pair in [[a, r0], [f2, r0], [b, r1], [d, r1]]:
		beam(st, pair[0], pair[1], 0.08, BEAM)
	tri(st, a, f2, r0, wall, inside)
	tri(st, b, d, r1, wall, inside)
	# The gable's frame: a king post and a collar on each end.
	if floors > 0 and timber and not plain:
		for cx in [-1, 1]:
			var gx: float = cx * (h.x + 0.02)
			beam(st, c.call(gx, 0, top - 0.06), c.call(gx, 0, top + ridge - 0.05), 0.05, BEAM)
			beam(st, c.call(gx, -h.z * 0.5, top + ridge * 0.45), c.call(gx, h.z * 0.5, top + ridge * 0.45), 0.05, BEAM)
	beam(st, r0, r1, 0.09, BEAM)
	if floors > 0:
		var chimney: Vector3 = c.call(h.x * 0.5, -h.z * 0.3, top)
		box(st, chimney + Vector3.UP * ridge * 0.7, Vector3(0.22, ridge * 1.4, 0.22), STONE_DARK, turn)
		box(st, chimney + Vector3.UP * (ridge * 1.4 + 0.03), Vector3(0.3, 0.06, 0.3), STONE_DARK.darkened(0.2), turn)


## A framed window facing `out` (in the house's own axes): a frame, the glass, a cross and a sill.
static func _window(st: SurfaceTool, center: Vector3, out: Vector3, turn: float) -> void:
	var basis := Basis(Vector3.UP, turn)
	var across := absf(out.z) > 0.5
	var size := func(w: float, h: float, d: float) -> Vector3: return Vector3(w, h, d) if across else Vector3(d, h, w)
	var n := basis * out
	box(st, center, size.call(0.27, 0.31, 0.03), BEAM, turn)
	box(st, center + n * 0.006, size.call(0.19, 0.23, 0.03), WINDOW, turn)
	box(st, center + n * 0.012, size.call(0.025, 0.23, 0.03), BEAM, turn)
	box(st, center + n * 0.012, size.call(0.19, 0.025, 0.03), BEAM, turn)
	box(st, center + n * 0.02 + Vector3.DOWN * 0.17, size.call(0.33, 0.04, 0.07), BEAM, turn)


## The fort as a castle by its places (fort_level): high curtain walls on a battered plinth, a
## corbelled parapet with merlons, string courses and arrow slits, square towers at the corners, a
## gatehouse with an arch and a portcullis towards the sea, a keep with a door and the nation's flag,
## and a hall and a well in the yard. A ruin keeps broken stumps.
##
## damage is the 2D fort's damage stage (HFORT chunk 0, frames 0-5, by Harbor.FORT_DAMAGE_STEPS):
## as on the original's frames the tower tops go first, then the hall's roof and the parapets, the
## walls are breached and come down, until at 5 low broken walls are left round the yard.
static func fort(st: SurfaceTool, at: Vector3, places: int, ruin: bool, owner := "player", damage := 0) -> void:
	var size := 3.0 + 0.35 * clampf(places, 1, 14)
	var tall := 0.7 if ruin else 2.0
	var rng := RandomNumberGenerator.new()
	rng.seed = places * 31 + 5
	for side in 4:
		var turn := PI / 2.0 * side
		var basis := Basis(Vector3.UP, turn)
		var offset := basis * Vector3(0, 0, size / 2.0)
		if ruin and side == 1:
			continue
		# The front (side 0) and the sides fall first, then the back.
		var broken: bool = not ruin and damage >= int([3, 4, 5, 4][side])
		var wall_tall := tall * (0.55 - 0.08 * (damage - 3)) if broken else tall
		box(st, at + offset + Vector3.UP * wall_tall / 2.0, Vector3(size, wall_tall, 0.5), STONE, turn)
		# The batter: a sloping skirt of darker stone at the foot.
		box(st, at + offset + Vector3.UP * 0.15, Vector3(size, 0.3, 0.7), STONE_DARK, turn)
		if ruin:
			continue
		var out_dir := basis * Vector3(0, 0, 1)
		if damage >= 2 and side == 0 or damage >= 3 and side == 2:
			# A breach: a dark hole in the wall and the fallen stones before it.
			var along := size * (0.22 if side == 0 else -0.25)
			box(st, at + offset + basis * Vector3(along, 0, 0) + out_dir * 0.27 + Vector3.UP * wall_tall * 0.55, Vector3(0.7, wall_tall * 0.5, 0.04), WINDOW.lightened(0.05), turn)
			for k in 4:
				box(st, at + offset + basis * Vector3(along + rng.randf_range(-0.5, 0.5), 0, 0) + out_dir * rng.randf_range(0.45, 0.9) + Vector3.UP * 0.1, Vector3.ONE * rng.randf_range(0.15, 0.3), STONE_DARK, rng.randf() * PI)
		if broken:
			# The top of a fallen wall: jagged stumps, no parapet.
			for k in 5:
				var along := lerpf(-size / 2.0 + 0.5, size / 2.0 - 0.5, k / 4.0)
				box(st, at + offset + basis * Vector3(along, 0, 0) + Vector3.UP * (wall_tall + 0.12), Vector3(rng.randf_range(0.3, 0.7), rng.randf_range(0.1, 0.35), 0.45), STONE, turn)
			continue
		var out := basis * Vector3(0, 0, 1)
		# String courses, and stones standing proud here and there.
		for y in [tall * 0.38, tall * 0.72]:
			box(st, at + offset + out * 0.27 + Vector3.UP * y, Vector3(size - 1.3, 0.06, 0.06), STONE_DARK.lightened(0.05), turn)
		for k in 7:
			var along := rng.randf_range(-size / 2.0 + 0.9, size / 2.0 - 0.9)
			var y := rng.randf_range(0.4, tall - 0.3)
			box(st, at + offset + basis * Vector3(along, 0, 0) + out * 0.26 + Vector3.UP * y, Vector3(rng.randf_range(0.2, 0.4), 0.14, 0.05), STONE.lightened(rng.randf_range(-0.08, 0.08)), turn)
		# Arrow slits along the wall, clear of the gate.
		for k in [-0.3, 0.3]:
			box(st, at + offset + basis * Vector3(k * size, 0, 0) + out * 0.26 + Vector3.UP * tall * 0.56, Vector3(0.06, 0.32, 0.03), WINDOW, turn)
		# The corbelled parapet: a band standing out under the merlons.
		box(st, at + offset + out * 0.06 + Vector3.UP * (tall - 0.06), Vector3(size - 1.2, 0.12, 0.62), STONE_DARK.lightened(0.04), turn)
		# From stage 2 the parapets have gaps where merlons fell.
		if damage < 2:
			_merlons(st, at + offset + out * 0.06 + Vector3.UP * tall, size - 1.2, turn, 0.6)
		else:
			_merlons(st, at + offset + out * 0.06 + Vector3.UP * tall + basis * Vector3(-size * 0.25, 0, 0), size * 0.3, turn, 0.6)
	if not ruin and damage < 4:
		# The gatehouse over the gate in the sea-facing wall (+z): taller than the wall, an arch of
		# voussoirs round the opening, the portcullis half raised.
		var gate := at + Vector3(0, 0, size / 2.0)
		var gh := tall * 1.3
		box(st, gate + Vector3.UP * gh / 2.0, Vector3(1.7, gh, 0.9), STONE.lightened(0.03))
		box(st, gate + Vector3.UP * 0.15, Vector3(1.8, 0.3, 1.05), STONE_DARK)
		box(st, gate + Vector3(0, 0.55, 0.46), Vector3(0.8, 1.1, 0.03), WOOD_DARK.darkened(0.3))
		for k in 7:
			var angle := PI * k / 6.0
			box(st, gate + Vector3(cos(angle) * 0.47, 1.1 + sin(angle) * 0.42, 0.47), Vector3(0.2, 0.2, 0.05), STONE_DARK.lightened(0.12), -angle)
		for k in 4:
			box(st, gate + Vector3(-0.3 + k * 0.2, 0.85, 0.49), Vector3(0.035, 0.5, 0.03), IRON)
		for k in 3:
			box(st, gate + Vector3(0, 0.65 + k * 0.17, 0.49), Vector3(0.7, 0.035, 0.03), IRON)
		box(st, gate + Vector3(0, gh * 0.78, 0.46), Vector3(0.07, 0.3, 0.03), WINDOW)
		box(st, gate + Vector3(0, gh - 0.06, 0.05), Vector3(1.85, 0.12, 1.05), STONE_DARK.lightened(0.04))
		for k in 4:
			_merlons(st, gate + Vector3.UP * gh + Basis(Vector3.UP, PI / 2.0 * k) * Vector3(0, 0, 0.45), 1.8, PI / 2.0 * k, 0.18)
	for corner in 4:
		var p := at + Vector3((1 if corner % 2 == 0 else -1) * size / 2.0, 0, (1 if corner < 2 else -1) * size / 2.0)
		var high := tall * (1.0 if ruin else 1.45)
		# The towers lose their tops one by one, the front ones first (the original's frames 1-5).
		var topless: bool = not ruin and damage > int([1, 2, 3, 4][corner])
		if topless:
			high *= 0.62
		# Round towers, as the original's castle and the user's reference (2026-11-13) have them.
		prism(st, p, 0.74, high, 10, STONE_DARK.lightened(0.08))
		prism(st, p, 0.84, 0.36, 10, STONE_DARK)
		if topless:
			for k in 3:
				box(st, p + Vector3(rng.randf_range(-0.45, 0.45), high + 0.15, rng.randf_range(-0.45, 0.45)), Vector3(0.35, rng.randf_range(0.15, 0.4), 0.35), STONE_DARK.lightened(0.08), rng.randf())
		elif not ruin:
			# A corbelled top wider than the tower, a string course, merlons round it, slits.
			prism(st, p + Vector3.UP * (high - 0.2), 0.74, 0.2, 10, STONE_DARK.lightened(0.02), 0.86)
			prism(st, p + Vector3.UP * high * 0.36, 0.77, 0.06, 10, STONE_DARK)
			for k in 8:
				var turn := TAU * k / 8.0
				box(st, p + Vector3(sin(turn) * 0.78, high + 0.12, cos(turn) * 0.78), Vector3(0.24, 0.24, 0.14), STONE_DARK.lightened(0.06), turn)
			for k in 4:
				var face := Basis(Vector3.UP, PI / 2.0 * k)
				box(st, p + face * Vector3(0, 0, 0.73) + Vector3.UP * high * 0.62, Vector3(0.07, 0.34, 0.03), WINDOW, PI / 2.0 * k)
	if not ruin:
		# The keep, tall in the middle, with string courses, framed windows, a door up a stair, its
		# own corbelled parapet and the flag.
		var keep := Vector3(size * 0.32, size * 0.3, size * 0.32)
		# Low, as the original's castle and the user's pictures: a square block, not a tall tower.
		var keep_tall := tall * 1.55 * (1.0 if damage < 3 else 0.7 - 0.12 * (damage - 3))
		var kc := at + Vector3(0, 0, -size * 0.05)
		box(st, kc + Vector3.UP * keep_tall / 2.0, Vector3(keep.x, keep_tall, keep.z), STONE.lightened(0.04))
		box(st, kc + Vector3.UP * 0.2, Vector3(keep.x + 0.2, 0.4, keep.z + 0.2), STONE_DARK)
		for y in [keep_tall * 0.33, keep_tall * 0.66]:
			box(st, kc + Vector3.UP * y, Vector3(keep.x + 0.06, 0.06, keep.z + 0.06), STONE_DARK)
		box(st, kc + Vector3.UP * (keep_tall - 0.07), Vector3(keep.x + 0.2, 0.14, keep.z + 0.2), STONE_DARK.lightened(0.04))
		for k in 4:
			if damage < 2 or k % 2 == 1:
				_merlons(st, kc + Vector3.UP * keep_tall + Basis(Vector3.UP, PI / 2.0 * k) * Vector3(0, 0, keep.z / 2.0 + 0.08), keep.x + 0.2, PI / 2.0 * k, 0.2)
		for side in [-1, 1]:
			for y in [0.5, 0.82]:
				var w := kc + Vector3(side * keep.x * 0.25, keep_tall * y, keep.z / 2.0 + 0.02)
				box(st, w, Vector3(0.28, 0.48, 0.03), STONE_DARK.lightened(0.15))
				box(st, w + Vector3(0, 0, 0.01), Vector3(0.2, 0.4, 0.03), WINDOW)
		var door := kc + Vector3(0, 0, keep.z / 2.0)
		box(st, door + Vector3(0, 0.95, 0.02), Vector3(0.4, 0.6, 0.03), WOOD_DARK)
		for k in 4:
			box(st, door + Vector3(0, 0.1 + k * 0.17, 0.2 + (3 - k) * 0.18), Vector3(0.5, 0.2 + k * 0.17, 0.2), STONE_DARK, 0.0)
		box(st, kc + Vector3(0, keep_tall + 1.1, 0), Vector3(0.08, 2.0, 0.08), WOOD_DARK)
		_flag(st, kc + Vector3(0, keep_tall + 2.1, 0), owner)
		# The yard: a hall against the back wall and a well. Its roof is gone from stage 2, as the
		# original's red roof is.
		if damage < 2:
			house(st, at + Vector3(-size * 0.25, 0, -size / 2.0 + 0.85), Vector3(size * 0.32, 0.95, 0.9), 0.0, WALL.darkened(0.1), ROOF)
		else:
			box(st, at + Vector3(-size * 0.25, 0.35, -size / 2.0 + 0.85), Vector3(size * 0.32, 0.7, 0.9), WALL.darkened(0.25))
		prism(st, at + Vector3(size * 0.24, 0, size * 0.18), 0.22, 0.3, 8, STONE_DARK, 0.22)
		box(st, at + Vector3(size * 0.24, 0.55, size * 0.18), Vector3(0.5, 0.05, 0.08), WOOD_DARK)
	elif not ruin:
		# Stage 4 and 5: the keep a broken stump in the yard, the flag still flying on a pole.
		var kc := at + Vector3(0, 0, -size * 0.05)
		box(st, kc + Vector3.UP * tall * 0.6, Vector3(size * 0.32, tall * 1.2, size * 0.32), STONE.lightened(0.04))
		for k in 4:
			box(st, kc + Vector3(rng.randf_range(-0.5, 0.5), tall * 1.25, rng.randf_range(-0.5, 0.5)), Vector3(0.4, 0.3, 0.4), STONE, rng.randf())
		box(st, kc + Vector3(0, tall * 1.2 + 1.0, 0), Vector3(0.08, 2.0, 0.08), WOOD_DARK)
		_flag(st, kc + Vector3(0, tall * 1.2 + 2.0, 0), owner)
	else:
		for k in 5:
			box(st, at + Vector3(-size * 0.3 + k * 0.6, 0.2, 0.3 * (k % 2)), Vector3(0.5, 0.4, 0.5), STONE_DARK, k * 0.5)


## Scaffolding round a fort while places are ordered or it is under repair (HFORT chunk 1): a
## lattice of poles and ledgers along its front and sides, braced, with planks at each lift, as
## the original's frame cages the fort in timber. high is the height it reaches.
static func scaffold(st: SurfaceTool, at: Vector3, places: int, high: float) -> void:
	var size := 3.0 + 0.35 * clampf(places, 1, 14)
	var reach := size / 2.0 + 1.05
	var lifts := maxi(2, int(high / 0.8))
	var pole := WOOD_LIGHT.lightened(0.12)
	for side in [0, 1, 3]:
		var turn: float = PI / 2.0 * side
		var basis := Basis(Vector3.UP, turn)
		var count := int(size / 0.9) + 2
		for k in count:
			var along := lerpf(-reach, reach, float(k) / (count - 1))
			box(st, at + basis * Vector3(along, high / 2.0, reach), Vector3(0.06, high, 0.06), pole, turn)
		for lift in lifts:
			var y := (lift + 1) * high / lifts
			box(st, at + basis * Vector3(0, y, reach), Vector3(reach * 2.0, 0.05, 0.05), pole, turn)
			box(st, at + basis * Vector3(0, y - 0.03, reach - 0.18), Vector3(reach * 2.0, 0.03, 0.3), DECK, turn)
		for k in count - 1:
			var a0 := lerpf(-reach, reach, float(k) / (count - 1))
			var a1 := lerpf(-reach, reach, float(k + 1) / (count - 1))
			var low := (k % lifts) * high / lifts
			beam(st, at + basis * Vector3(a0, low, reach), at + basis * Vector3(a1, low + high / lifts, reach), 0.03, pole.darkened(0.1))


static func _merlons(st: SurfaceTool, base: Vector3, length: float, turn: float, depth: float) -> void:
	var count := maxi(2, int(length / 0.5))
	for k in count:
		if k % 2 == 1:
			continue
		var along := Basis(Vector3.UP, turn) * Vector3(-length / 2.0 + (k + 0.5) * length / count, 0, 0)
		box(st, base + along + Vector3.UP * 0.14, Vector3(length / count, 0.28, depth), STONE_DARK, turn)


## A stone quay along the shore from x0 to x1: a wall standing out of the water and a paved top,
## at the height of level (the land behind is levelled to it, LowpolyBuilder.pads).
static func quay(st: SurfaceTool, x0: float, x1: float, level: float, depth: float) -> void:
	var step := 0.9
	var x := x0
	while x < x1:
		var z := shore_z(x + step / 2.0) + 0.6
		box(st, Vector3(x + step / 2.0, (level - 1.4) / 2.0, z - depth / 2.0), Vector3(step + 0.02, level + 1.4, depth), STONE)
		box(st, Vector3(x + step / 2.0, level + 0.03, z - depth / 2.0), Vector3(step - 0.04, 0.06, depth - 0.1), PAVING.darkened(0.04 * float(int(x / step) % 3)))
		# A low parapet at the edge, with a gap now and then for steps.
		if int(x / step) % 4 != 0:
			box(st, Vector3(x + step / 2.0, level + 0.18, z - 0.12), Vector3(step - 0.06, 0.3, 0.22), STONE_DARK)
		x += step


## A walking figure, about 0.55 tall: legs, a coat, a head, by its colour.
static func figure(st: SurfaceTool, coat: Color) -> void:
	box(st, Vector3(-0.06, 0.12, 0), Vector3(0.09, 0.24, 0.09), WOOD_DARK)
	box(st, Vector3(0.06, 0.12, 0), Vector3(0.09, 0.24, 0.09), WOOD_DARK)
	box(st, Vector3(0, 0.36, 0), Vector3(0.24, 0.26, 0.15), coat)
	box(st, Vector3(0, 0.56, 0), Vector3(0.15, 0.14, 0.14), SKIN)
	box(st, Vector3(0, 0.65, 0), Vector3(0.17, 0.05, 0.16), WOOD_DARK)


## A faceted sky: a dome of triangles, each coloured by its height and how near the sun it lies, a
## little jitter so the facets show, as the reference picture's sky.
## band: how fast the horizon's colour gives way to the top's going up (smaller, a thinner band).
static func sky_dome(top: Color, horizon: Color, glow: Color, sun_dir: Vector3, seed_value: int, band := 0.55) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var st := begin()
	var rings := 11
	var segments := 30
	var radius := 400.0
	var points: Array = []
	for r in rings + 1:
		var row: Array = []
		# Rings closer near the horizon, so its colour stays a thin band (the facets are smaller there).
		var elevation := lerpf(-0.12, PI / 2.0, pow(float(r) / rings, 1.7))
		for k in segments:
			var azimuth := TAU * (k + (0.5 if r % 2 == 1 else 0.0)) / segments + rng.randf_range(-0.08, 0.08)
			# Jitter within a third of the gap to the next ring, so no facet pokes across a ring.
			var gap := lerpf(-0.12, PI / 2.0, pow(float(mini(r + 1, rings)) / rings, 1.7)) - elevation
			var e := elevation + (rng.randf_range(-0.3, 0.3) * gap if r > 0 and r < rings else 0.0)
			row.append(Vector3(cos(e) * cos(azimuth), sin(e), cos(e) * sin(azimuth)) * radius)
		points.append(row)
	var color_of := func(dir: Vector3) -> Color:
		var up := clampf(dir.y, 0.0, 1.0)
		var near_sun := clampf(dir.normalized().dot(sun_dir.normalized()), 0.0, 1.0)
		var c := horizon.lerp(top, pow(up, band))
		c = c.lerp(glow, pow(near_sun, 3.0) * pow(1.0 - up, 4.0) * 0.6)
		return c.lightened(rng.randf_range(-0.025, 0.03))
	for r in rings:
		for k in segments:
			var a: Vector3 = points[r][k]
			var b: Vector3 = points[r][(k + 1) % segments]
			var c: Vector3 = points[r + 1][k]
			var d: Vector3 = points[r + 1][(k + 1) % segments]
			# Seen from inside: the "inside" point lies outside the dome.
			# Each facet coloured halfway between its middle and its highest corner, so a tall facet
			# rising out of the horizon's band takes the sky's colour and does not show as a spike.
			var upper := func(p: Vector3, q: Vector3, r: Vector3) -> Vector3:
				var top_corner := p if p.y >= q.y and p.y >= r.y else (q if q.y >= r.y else r)
				return ((p + q + r) / 3.0 + top_corner) / 2.0
			tri(st, a, b, c, color_of.call(upper.call(a, b, c)), (a + b + c) / 3.0 * 2.0)
			tri(st, b, d, c, color_of.call(upper.call(b, d, c)), (b + d + c) / 3.0 * 2.0)
	return mesh_of(st)


## The kontor: a large warehouse on a stone base, two floors, plain grey plaster under a red roof as
## the original's harbor picture has it, a loading door with a crane arm above it, the nation's flag on a pole, cargo at its door.
const KONTOR_WALL := Color(0.68, 0.69, 0.65)
const KONTOR_ROOF := Color(0.62, 0.27, 0.21)
static func kontor(st: SurfaceTool, at: Vector3, owner: String, turn := 0.15) -> void:
	var basis := Basis(Vector3.UP, turn)
	var p := func(x: float, y: float, z: float) -> Vector3: return at + basis * Vector3(x, y, z)
	box(st, p.call(0, 0.2, 0), Vector3(4.8, 0.4, 3.2), STONE_DARK, turn)
	# Plain plaster, never timber-framed, whatever the climate's houses are.
	house(st, at + Vector3.UP * 0.4, Vector3(4.4, 2.6, 2.8), turn, KONTOR_WALL, KONTOR_ROOF, true)
	# The loading door and the hoist beam over it.
	box(st, p.call(0, 1.2, 1.42), Vector3(0.9, 1.4, 0.05), WOOD_DARK, turn)
	box(st, p.call(0, 2.5, 1.42), Vector3(0.6, 0.5, 0.05), WOOD_DARK, turn)
	beam(st, p.call(0, 3.3, 1.2), p.call(0, 3.3, 2.3), 0.12, WOOD_DARK)
	beam(st, p.call(0, 3.3, 2.3), p.call(0, 1.6, 2.3), 0.025, ROPE)
	crate(st, p.call(0, 1.3, 2.3) - Vector3.UP * 0.25, 0.4, turn)
	# The flagpole at the corner, the flag of whoever holds the port.
	box(st, p.call(-2.6, 2.2, 1.6), Vector3(0.1, 4.4, 0.1), WOOD_DARK, turn)
	_flag(st, p.call(-2.6, 4.4, 1.6), owner)
	for k in 3:
		barrel(st, p.call(1.4 + k * 0.6, 0.4, 2.0))
	crate(st, p.call(-1.4, 0.4, 2.0), 0.55, turn + 0.3)
	crate(st, p.call(-1.0, 0.95, 2.05), 0.45, turn - 0.2)
	# A market on the quay beside it, stalls under coloured awnings (the user's reference, 2026-11-13).
	var awnings := [Color(0.72, 0.26, 0.2), Color(0.3, 0.42, 0.62), Color(0.9, 0.86, 0.74), Color(0.72, 0.26, 0.2), Color(0.38, 0.55, 0.32)]
	# A square full of stalls in rows, as the user's harbor pictures.
	var spots: Array = []
	for row in 3:
		for col in 5:
			spots.append(Vector2(3.2 + col * 1.45 + 0.4 * (row % 2), 1.2 + row * 1.6))
	for k in spots.size():
		stall(st, p.call(spots[k].x, 0.4, spots[k].y), turn + 0.1 * (k % 2), awnings[k % awnings.size()])
	# People among the stalls, goods in crates and sacks on the ground, as the reference's busy square.
	var rng := RandomNumberGenerator.new()
	rng.seed = 21
	for k in 16:
		var spot: Vector3 = p.call(rng.randf_range(2.6, 8.8), 0.4, rng.randf_range(0.6, 4.8))
		var coat: Color = CLOTHES[k % CLOTHES.size()]
		box(st, spot + Vector3(-0.06, 0.12, 0), Vector3(0.09, 0.24, 0.09), WOOD_DARK)
		box(st, spot + Vector3(0.06, 0.12, 0), Vector3(0.09, 0.24, 0.09), WOOD_DARK)
		box(st, spot + Vector3(0, 0.36, 0), Vector3(0.24, 0.26, 0.15), coat)
		box(st, spot + Vector3(0, 0.56, 0), Vector3(0.15, 0.14, 0.14), SKIN)
	for k in 8:
		var spot: Vector3 = p.call(rng.randf_range(2.8, 8.6), 0.4, rng.randf_range(0.8, 4.6))
		if k % 2 == 0:
			crate(st, spot + Vector3.UP * 0.12, 0.28, rng.randf() * PI)
		else:
			box(st, spot + Vector3.UP * 0.11, Vector3(0.26, 0.22, 0.2), GOODS[k % GOODS.size()].darkened(0.1), rng.randf() * PI)


## A market stall: four posts, a counter with goods on it, a sloping cloth awning.
const GOODS := [Color(0.88, 0.52, 0.16), Color(0.55, 0.65, 0.25), Color(0.7, 0.3, 0.2), Color(0.85, 0.75, 0.4)]
static func stall(st: SurfaceTool, at: Vector3, turn: float, cloth: Color) -> void:
	var basis := Basis(Vector3.UP, turn)
	var p := func(x: float, y: float, z: float) -> Vector3: return at + basis * Vector3(x, y, z)
	for cx in [-0.5, 0.5]:
		box(st, p.call(cx, 0.45, -0.3), Vector3(0.06, 0.9, 0.06), WOOD_DARK, turn)
		box(st, p.call(cx, 0.35, 0.3), Vector3(0.06, 0.7, 0.06), WOOD_DARK, turn)
	box(st, p.call(0, 0.3, 0.2), Vector3(1.0, 0.08, 0.4), WOOD, turn)
	box(st, p.call(0, 0.15, 0.2), Vector3(0.96, 0.3, 0.36), WOOD_DARK, turn)
	for g in 3:
		box(st, p.call(-0.3 + g * 0.3, 0.4, 0.2), Vector3(0.22, 0.12, 0.22), GOODS[(g + int(at.x * 3.0)) % GOODS.size()], turn)
	var a: Vector3 = p.call(-0.58, 0.92, -0.38)
	var b: Vector3 = p.call(0.58, 0.92, -0.38)
	var c: Vector3 = p.call(0.58, 0.72, 0.5)
	var d: Vector3 = p.call(-0.58, 0.72, 0.5)
	two_sided(st, a, b, c, cloth)
	two_sided(st, a, c, d, cloth.darkened(0.06))


## The shipyard: a hull on the stocks at the top of the ways, its keel, stem and sternpost up, its
## ribs standing and its lower strakes planked, scaffolding along both sides with a walk and a
## ladder, a sheerlegs crane lifting a timber, an open shed with a sawhorse, timber stacked on the
## beach. Sized to the ships at their harbor scale (0.3).
## with_hull false is the idle yard (HYARD frame 1): the ways, the crane, the shed and the timber,
## a few cradle posts left standing, and no hull.
static func yard(st: SurfaceTool, at: Vector3, turn: float, with_hull := true) -> void:
	var basis := Basis(Vector3.UP, turn)
	var p := func(x: float, y: float, z: float) -> Vector3: return at + basis * Vector3(x, y, z)
	# The ways slope from the beach (local -x) down into the sea (+x).
	var slope := func(x: float) -> float: return lerpf(0.3, -0.45, (x + 2.8) / 5.6)
	for z in [-0.35, 0.35]:
		beam(st, p.call(-2.8, 0.3, z), p.call(2.8, -0.45, z), 0.14, WOOD_DARK)
	for i in 7:
		var x := -2.5 + i * 0.8
		box(st, p.call(x, slope.call(x) + 0.04, 0), Vector3(0.12, 0.08, 0.95), WOOD, turn)
	var x0 := -2.0
	var x1 := 1.2
	if not with_hull:
		for i in 3:
			var x := lerpf(x0 + 0.3, x1 - 0.3, i / 2.0)
			for side in [-1, 1]:
				beam(st, p.call(x, slope.call(x) + 0.05, side * 0.35), p.call(x, slope.call(x) + 0.55, side * 0.32), 0.05, WOOD_DARK)
		_yard_rest(st, at, turn, basis, p, slope)
		return
	# The hull on the stocks, bow up the beach.
	var base := func(x: float) -> float: return slope.call(x) + 0.24
	var half := func(t: float) -> float: return 0.5 * pow(sin(PI * clampf(t * 0.92 + 0.04, 0.0, 1.0)), 0.6)
	beam(st, p.call(x0, base.call(x0), 0), p.call(x1, base.call(x1), 0), 0.08, WOOD_DARK)
	beam(st, p.call(x0, base.call(x0), 0), p.call(x0 - 0.25, base.call(x0) + 0.75, 0), 0.07, WOOD_DARK)
	beam(st, p.call(x1, base.call(x1), 0), p.call(x1 + 0.08, base.call(x1) + 0.7, 0), 0.07, WOOD_DARK)
	var ribs := 9
	var bilge: Array = []
	var sheer: Array = []
	for i in ribs:
		var t := float(i + 1) / (ribs + 1)
		var x := lerpf(x0, x1, t)
		var y: float = base.call(x)
		var w: float = half.call(t)
		var b := []
		var s2 := []
		for side in [-1, 1]:
			var keel: Vector3 = p.call(x, y, 0)
			var turn_of_bilge: Vector3 = p.call(x, y + 0.22, side * w * 0.92)
			var top: Vector3 = p.call(x, y + 0.85 + 0.25 * pow(absf(t - 0.45) * 2.0, 2.0), side * w)
			beam(st, keel, turn_of_bilge, 0.06, WOOD_LIGHT.lightened(0.1))
			beam(st, turn_of_bilge, top, 0.06, WOOD_LIGHT.lightened(0.1))
			b.append(turn_of_bilge)
			s2.append(top)
		bilge.append(b)
		sheer.append(s2)
	# The lower strakes planked from the bow back over two thirds; the ribs show above them.
	for i in ribs - 1:
		for k in 2:
			var keel_a: Vector3 = p.call(lerpf(x0, x1, float(i + 1) / (ribs + 1)), base.call(lerpf(x0, x1, float(i + 1) / (ribs + 1))), 0)
			var keel_b: Vector3 = p.call(lerpf(x0, x1, float(i + 2) / (ribs + 1)), base.call(lerpf(x0, x1, float(i + 2) / (ribs + 1))), 0)
			two_sided(st, keel_a, bilge[i][k], bilge[i + 1][k], WOOD)
			two_sided(st, keel_a, bilge[i + 1][k], keel_b, WOOD)
			if i < ribs * 2 / 3:
				var mid_a: Vector3 = (bilge[i][k] as Vector3).lerp(sheer[i][k], 0.7)
				var mid_b: Vector3 = (bilge[i + 1][k] as Vector3).lerp(sheer[i + 1][k], 0.7)
				two_sided(st, bilge[i][k], mid_a, mid_b, WOOD.darkened(0.08))
				two_sided(st, bilge[i][k], mid_b, bilge[i + 1][k], WOOD.darkened(0.08))
		# The ribband along the tops of the ribs.
		for k in 2:
			beam(st, sheer[i][k], sheer[i + 1][k], 0.035, WOOD_DARK)
	# Cradle posts under the hull on the ways.
	for i in 4:
		var x := lerpf(x0 + 0.3, x1 - 0.3, i / 3.0)
		for side in [-1, 1]:
			beam(st, p.call(x, slope.call(x) + 0.05, side * 0.35), p.call(x, base.call(x) + 0.15, side * 0.3), 0.05, WOOD_DARK)
	# Scaffolding on the far side only (local +z, away from the harbor's camera), so the hull shows:
	# poles, a walk of planks halfway up, a ladder at the bow.
	for side in [1]:
		var z: float = side * 0.8
		for i in 4:
			var x := lerpf(x0 + 0.1, x1 - 0.1, i / 3.0)
			var ground: float = slope.call(x)
			box(st, p.call(x, ground + 0.55, z), Vector3(0.04, 1.1, 0.04), WOOD_LIGHT.darkened(0.1), turn)
		beam(st, p.call(x0 + 0.1, slope.call(x0) + 0.45, z), p.call(x1 - 0.1, slope.call(x1) + 0.45, z), 0.035, WOOD_LIGHT.darkened(0.1))
		box(st, p.call((x0 + x1) / 2.0, slope.call((x0 + x1) / 2.0) + 0.42, z - side * 0.1), Vector3(x1 - x0, 0.03, 0.2), DECK, turn)
	beam(st, p.call(x0 - 0.5, 0.35, 0.95), p.call(x0, 0.95, 0.85), 0.03, WOOD_LIGHT)
	beam(st, p.call(x0 - 0.5, 0.35, 0.75), p.call(x0, 0.95, 0.65), 0.03, WOOD_LIGHT)
	_yard_rest(st, at, turn, basis, p, slope)


## The yard's crane, shed and timber, at work or idle.
static func _yard_rest(st: SurfaceTool, at: Vector3, turn: float, basis: Basis, p: Callable, _slope: Callable) -> void:
	# The sheerlegs crane at the bow, a timber hanging from it.
	var foot_a: Vector3 = p.call(-2.6, 0.3, -0.7)
	var foot_b: Vector3 = p.call(-2.6, 0.3, 0.7)
	var head: Vector3 = p.call(-1.7, 2.0, 0)
	beam(st, foot_a, head, 0.06, WOOD_DARK)
	beam(st, foot_b, head, 0.06, WOOD_DARK)
	beam(st, head, p.call(-3.4, 0.3, 0), 0.02, ROPE)
	beam(st, head, head + Vector3.DOWN * 0.8, 0.02, ROPE)
	beam(st, head + Vector3.DOWN * 0.8 + basis * Vector3(0, 0, -0.35), head + Vector3.DOWN * 0.8 + basis * Vector3(0, 0, 0.35), 0.08, WOOD_LIGHT)
	# An open shed up the beach: four posts and a roof, a sawhorse with a log under it.
	var shed := Vector3(-3.6, 0.3, -1.3)
	for cx in [-1, 1]:
		for cz in [-1, 1]:
			box(st, p.call(shed.x + cx * 0.55, shed.y + 0.4, shed.z + cz * 0.4), Vector3(0.06, 0.8, 0.06), WOOD_DARK, turn)
	var r0: Vector3 = p.call(shed.x - 0.7, shed.y + 1.05, shed.z)
	var r1: Vector3 = p.call(shed.x + 0.7, shed.y + 1.05, shed.z)
	var e0: Vector3 = p.call(shed.x - 0.7, shed.y + 0.75, shed.z - 0.6)
	var e1: Vector3 = p.call(shed.x + 0.7, shed.y + 0.75, shed.z - 0.6)
	var f0: Vector3 = p.call(shed.x - 0.7, shed.y + 0.75, shed.z + 0.6)
	var f1: Vector3 = p.call(shed.x + 0.7, shed.y + 0.75, shed.z + 0.6)
	two_sided(st, r0, r1, e1, ROOF)
	two_sided(st, r0, e1, e0, ROOF)
	two_sided(st, r0, r1, f1, ROOF.darkened(0.12))
	two_sided(st, r0, f1, f0, ROOF.darkened(0.12))
	for cx in [-0.25, 0.25]:
		beam(st, p.call(shed.x + cx, shed.y, shed.z - 0.15), p.call(shed.x + cx, shed.y + 0.3, shed.z), 0.04, WOOD)
		beam(st, p.call(shed.x + cx, shed.y, shed.z + 0.15), p.call(shed.x + cx, shed.y + 0.3, shed.z), 0.04, WOOD)
	beam(st, p.call(shed.x - 0.45, shed.y + 0.34, shed.z), p.call(shed.x + 0.45, shed.y + 0.34, shed.z), 0.1, WOOD_LIGHT)
	# Timber stacked on the beach.
	for k in 3:
		for j in 3 - k:
			var z := 1.0 + (j + k * 0.5) * 0.13
			beam(st, p.call(-3.9, 0.36 + k * 0.11, z), p.call(-2.6, 0.32 + k * 0.11, z), 0.11, WOOD_LIGHT.darkened(0.05 * j))


## A pier: planks across on beams, posts down into the water, a rope railing on one side, a
## mooring post at the end.
static func pier(st: SurfaceTool, from: Vector3, to: Vector3, width := 1.3, deck := 0.5) -> void:
	var k := deck / 0.5
	var length := from.distance_to(to)
	var turn := atan2(-(to - from).z, (to - from).x)
	var basis := Basis(Vector3.UP, turn)
	var planks := int(length / (0.32 * k))
	for i in planks:
		var p := from.lerp(to, (i + 0.5) / planks)
		var shade := DECK.darkened(0.08 + 0.12 * float(i % 3) / 2.0)
		box(st, p + Vector3.UP * deck, Vector3(0.29 * k, 0.1 * k, width * 1.04), shade, turn)
	# A plain plank jetty on pilings, no railings, as the user's harbor pictures (2026-11-13): a dark
	# stringer along each side and stout posts down into the water, a bollard now and then.
	for side in [-1, 1]:
		var off := basis * Vector3(0, 0, side * width * 0.5)
		box(st, (from + to) / 2.0 + off + Vector3.UP * (deck - 0.04 * k), Vector3(length, 0.16 * k, 0.1 * k), WOOD_DARK, turn)
	var steps := int(length / (1.1 * k))
	for i in steps + 1:
		var p := from.lerp(to, float(i) / maxf(1, steps))
		for side in [-1, 1]:
			var off := basis * Vector3(0, 0, side * width * 0.5)
			box(st, p + off + Vector3.UP * (deck - 0.7 * k) / 2.0 + Vector3.DOWN * 0.3 * k, Vector3(0.18 * k, deck + 0.7 * k, 0.18 * k), WOOD_DARK.darkened(0.15))
			if i % 2 == 1:
				prism(st, p + off + Vector3.UP * deck, 0.07 * k, 0.22 * k, 6, WOOD_DARK, 0.06 * k)
	prism(st, to + Vector3.UP * deck, 0.14 * k, 0.4 * k, 6, WOOD_DARK, 0.12 * k)


## A rowboat with its oars shipped out.
static func rowboat(st: SurfaceTool) -> void:
	var l := 1.6
	var w := 0.55
	var rings: Array = []
	for i in 5:
		var t := float(i) / 4.0
		var half := w / 2.0 * sin(PI * clampf(t * 0.9 + 0.08, 0.0, 1.0))
		var x := lerpf(-l / 2.0, l / 2.0, t)
		rings.append([Vector3(x, 0.3, -half), Vector3(x, -0.05, -half * 0.7), Vector3(x, -0.12, 0), Vector3(x, -0.05, half * 0.7), Vector3(x, 0.3, half)])
	for i in 4:
		for k in 4:
			quad(st, rings[i][k], rings[i][k + 1], rings[i + 1][k + 1], rings[i + 1][k], WOOD if k in [0, 3] else WOOD_DARK, Vector3(rings[i][0].x, 0.1, 0))
		quad(st, rings[i][0], rings[i][4], rings[i + 1][4], rings[i + 1][0], DECK.darkened(0.2), Vector3(rings[i][0].x, -1, 0))
	for side in [-1, 1]:
		beam(st, Vector3(0.05, 0.3, side * 0.2), Vector3(-0.35, -0.05, side * 1.0), 0.04, WOOD_LIGHT)


## A church: the nave, a tower at its west end with a spire.
static func church(st: SurfaceTool, at: Vector3, turn: float) -> void:
	house(st, at, Vector3(3.2, 1.8, 1.8), turn, STONE.lightened(0.15), ROOF.darkened(0.2))
	var tower := at + Basis(Vector3.UP, turn) * Vector3(-2.1, 0, 0)
	box(st, tower + Vector3.UP * 2.0, Vector3(1.1, 4.0, 1.1), STONE.lightened(0.1), turn)
	for side in [-1, 1]:
		box(st, tower + Basis(Vector3.UP, turn) * Vector3(0, 3.3, side * 0.56), Vector3(0.3, 0.5, 0.03), WINDOW, turn)
	prism(st, tower + Vector3.UP * 4.0, 0.85, 2.2, 4, Color(0.3, 0.4, 0.42), 0.0)


## A tree of the climate's kinds (tree_kinds), picked by `kind` (any number; it wraps), sized by
## `tall`: a conifer, a round broadleaf, a white-stemmed birch, a dark cypress, a low grey olive, an
## umbrella pine, or a palm with a leaning trunk.
static func tree(st: SurfaceTool, at: Vector3, tall: float, color := FOREST, kind := 0) -> void:
	var name: String = tree_kinds[posmod(kind, tree_kinds.size())]
	match name:
		"broadleaf":
			prism(st, at, 0.09, tall * 0.4, 5, WOOD_DARK, 0.07)
			prism(st, at + Vector3.UP * tall * 0.3, tall * 0.3, tall * 0.35, 6, color.lightened(0.08), tall * 0.38)
			prism(st, at + Vector3.UP * tall * 0.65, tall * 0.38, tall * 0.35, 6, color, tall * 0.12)
		"birch":
			prism(st, at, 0.06, tall * 0.55, 5, Color(0.88, 0.86, 0.8), 0.04)
			prism(st, at + Vector3.UP * tall * 0.35, tall * 0.2, tall * 0.65, 5, color.lightened(0.2), 0.02)
		"cypress":
			prism(st, at, 0.06, tall * 0.15, 4, WOOD_DARK, 0.05)
			prism(st, at + Vector3.UP * tall * 0.1, tall * 0.12, tall * 1.1, 6, color.darkened(0.25), 0.0)
		"olive":
			prism(st, at, 0.08, tall * 0.3, 4, Color(0.4, 0.36, 0.3), 0.06)
			prism(st, at + Vector3.UP * tall * 0.22, tall * 0.28, tall * 0.25, 6, Color(0.5, 0.56, 0.42), tall * 0.3)
			prism(st, at + Vector3.UP * tall * 0.47, tall * 0.3, tall * 0.18, 6, Color(0.46, 0.52, 0.4), tall * 0.1)
		"pine":
			prism(st, at, 0.07, tall * 0.7, 5, WOOD_DARK, 0.05)
			prism(st, at + Vector3.UP * tall * 0.65, tall * 0.35, tall * 0.2, 6, color, tall * 0.1)
		"palm":
			var lean := Vector3(tall * 0.12, 0, tall * 0.05)
			var top := at + Vector3.UP * tall * 0.9 + lean
			beam(st, at, at + Vector3.UP * tall * 0.45 + lean * 0.3, 0.09, Color(0.5, 0.4, 0.28))
			beam(st, at + Vector3.UP * tall * 0.45 + lean * 0.3, top, 0.07, Color(0.55, 0.44, 0.3))
			for k in 7:
				var angle := TAU * k / 7.0
				var out := Vector3(cos(angle), 0, sin(angle))
				var side := Vector3(-out.z, 0, out.x) * tall * 0.07
				var tip := top + out * tall * 0.42 + Vector3.DOWN * tall * 0.18
				var mid := top + out * tall * 0.22 + Vector3.UP * tall * 0.04
				two_sided(st, top, mid + side, tip, color.lightened(0.1))
				two_sided(st, top, tip, mid - side, color)
		_:
			prism(st, at, 0.08, tall * 0.3, 4, WOOD_DARK, 0.06)
			prism(st, at + Vector3.UP * tall * 0.25, tall * 0.28, tall * 0.8, 5, color, 0.0)


## Farmland over a patch of ground: fields of the climate's crops in strips, as ploughed or sown
## land is, laid on the ground's height; a hedge (or a fence in the north) along each field's edge.
## `fields` are Rect2s in x, z.
static func farmland(st: SurfaceTool, fields: Array, rng: RandomNumberGenerator) -> void:
	for field in fields:
		var r: Rect2 = field
		var crop: Color = crops[rng.randi() % crops.size()]
		var strips := rng.randi_range(4, 7)
		var lengthwise := rng.randf() < 0.5
		for k in strips:
			var t0 := float(k) / strips
			var t1 := float(k + 1) / strips
			var x0 := r.position.x + (r.size.x * t0 if lengthwise else 0.0)
			var x1 := r.position.x + (r.size.x * t1 if lengthwise else r.size.x)
			var z0 := r.position.y + (0.0 if lengthwise else r.size.y * t0)
			var z1 := r.position.y + (r.size.y if lengthwise else r.size.y * t1)
			var shade := crop.darkened(0.08) if k % 2 == 0 else crop.lightened(0.04)
			# Each strip in a few pieces, so it follows the ground.
			var pieces := 3
			for i in pieces:
				for j in pieces:
					var ax := lerpf(x0, x1, float(i) / pieces)
					var bx := lerpf(x0, x1, float(i + 1) / pieces)
					var az := lerpf(z0, z1, float(j) / pieces)
					var bz := lerpf(z0, z1, float(j + 1) / pieces)
					var q := func(x: float, z: float) -> Vector3: return Vector3(x, land_height(x, z) + 0.05, z)
					quad(st, q.call(ax, az), q.call(bx, az), q.call(bx, bz), q.call(ax, bz), shade, Vector3((ax + bx) / 2.0, -50.0, (az + bz) / 2.0))
		# The edge: a hedge of low green lumps, or a rail fence in the north.
		var corners := [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]
		for side in 4:
			var a2: Vector2 = corners[side]
			var b2: Vector2 = corners[(side + 1) % 4]
			var steps := int(a2.distance_to(b2) / 0.45)
			for k in steps:
				var m := a2.lerp(b2, (k + 0.5) / steps)
				var y := land_height(m.x, m.y)
				if climate == "north":
					if k % 2 == 0:
						box(st, Vector3(m.x, y + 0.15, m.y), Vector3(0.05, 0.3, 0.05), WOOD_DARK)
				else:
					prism(st, Vector3(m.x, y, m.y), 0.2, 0.28, 5, forest.lightened(0.12), 0.14)
			if climate == "north":
				var ya := land_height(a2.x, a2.y)
				var yb := land_height(b2.x, b2.y)
				beam(st, Vector3(a2.x, ya + 0.22, a2.y), Vector3(b2.x, yb + 0.22, b2.y), 0.03, WOOD)


## A windmill: a tapering tower, a cap, four sails facing `face` (radians about y).
static func windmill(st: SurfaceTool, at: Vector3, face: float, white := false) -> void:
	var body := Color(0.92, 0.9, 0.84) if white else STONE.lightened(0.05)
	prism(st, at, 0.55, 2.0, 8, body, 0.38)
	prism(st, at + Vector3.UP * 2.0, 0.45, 0.55, 8, ROOF.darkened(0.1), 0.0)
	box(st, at + Basis(Vector3.UP, face) * Vector3(0, 0.3, 0.5), Vector3(0.24, 0.5, 0.05), WOOD_DARK, face)
	var hub := at + Vector3.UP * 1.9 + Basis(Vector3.UP, face) * Vector3(0, 0, 0.5)
	for k in 4:
		var angle := PI / 4.0 + PI / 2.0 * k
		var dir := Basis(Vector3.UP, face) * Vector3(cos(angle), sin(angle), 0)
		var side := Basis(Vector3.UP, face) * Vector3(-sin(angle), cos(angle), 0) * 0.16
		beam(st, hub, hub + dir * 1.5, 0.05, WOOD_DARK)
		two_sided(st, hub + dir * 0.35, hub + dir * 1.45, hub + dir * 1.45 + side, SAIL.darkened(0.05))
		two_sided(st, hub + dir * 0.35, hub + dir * 1.45 + side, hub + dir * 0.35 + side, SAIL.darkened(0.05))


## A town wall along a line of points on the ground: a curtain with merlons, a tower at each point.
static func town_wall(st: SurfaceTool, points: Array, tall := 1.0) -> void:
	for k in points.size():
		var a: Vector3 = points[k]
		box(st, a + Vector3.UP * (tall * 0.75), Vector3(0.75, tall * 1.5, 0.75), STONE_DARK.lightened(0.06))
		_merlons(st, a + Vector3.UP * tall * 1.5 + Vector3(0, 0, 0.36), 0.75, 0.0, 0.12)
		if k == points.size() - 1:
			break
		var b: Vector3 = points[k + 1]
		var mid := (a + b) / 2.0
		var turn := atan2(-(b - a).z, (b - a).x)
		var length := Vector2(b.x - a.x, b.z - a.z).length()
		box(st, mid + Vector3.UP * tall / 2.0 + Vector3.DOWN * 0.2, Vector3(length, tall + 0.4, 0.5), STONE.lightened(0.08), turn)
		_merlons(st, mid + Vector3.UP * tall + Basis(Vector3.UP, turn) * Vector3(0, 0, 0.17), length, turn, 0.1)


# --- Land -----------------------------------------------------------------------------------------

## The harbor's land as the original's picture lays it out: a beach along a bay in front, a low
## headland on the left for the fort, the town's hill rising to the right and back.
## The shore where the original's picture has it, under the harbor's camera: the beach drawn for
## the steeper camera of M1-M9 (_shore_drawn), seen through that camera onto the picture and laid
## back onto the ground through today's. Baked once into a table along x.
const _SHORE_FROM := -260.0
const _SHORE_STEP := 0.5
const SHORE_NEAREST := 4.0
static var _shore := PackedFloat32Array()
static var _shore_lock := Mutex.new()


static func shore_z(x: float) -> float:
	if _shore.is_empty():
		_bake_shore()
	var f := (x - _SHORE_FROM) / _SHORE_STEP
	var i := clampi(int(floor(f)), 0, _shore.size() - 2)
	return lerpf(_shore[i], _shore[i + 1], clampf(f - i, 0.0, 1.0)) if f >= 0.0 and f < _shore.size() - 1 else (_shore[0] if f < 0.0 else _shore[_shore.size() - 1])


static func _bake_shore() -> void:
	_shore_lock.lock()
	if _shore.is_empty():
		# The drawn shore as points on today's ground, in x order.
		var xs := PackedFloat32Array()
		var zs := PackedFloat32Array()
		var x0 := -200.0
		while x0 <= 200.0:
			var seen := HarborLand.to_picture_drawn(Vector3(x0, 0.0, _shore_drawn(x0)))
			var now := HarborLand.on_ground(seen, 0.0)
			if xs.is_empty() or now.x > xs[xs.size() - 1]:
				xs.append(now.x)
				zs.append(now.z)
			x0 += 0.25
		var table := PackedFloat32Array()
		var count := int((-2.0 * _SHORE_FROM) / _SHORE_STEP) + 1
		table.resize(count)
		var k := 0
		for n in count:
			var x := _SHORE_FROM + n * _SHORE_STEP
			while k < xs.size() - 2 and xs[k + 1] < x:
				k += 1
			var t := (x - xs[k]) / maxf(xs[k + 1] - xs[k], 0.0001)
			# Past the ends the last stretch carries on as it goes, but the shore never comes nearer
			# than SHORE_NEAREST: past the picture's right edge it would run up to the low camera and
			# fill a wide window's side with a few huge facets.
			table[n] = minf(zs[k] + (zs[k + 1] - zs[k]) * t, SHORE_NEAREST)
		_shore = table
	_shore_lock.unlock()


static func _shore_drawn(x: float) -> float:
	# As the game's harbor picture: the beach runs from the fort's headland and curves towards the
	# viewer on the right.
	# Set back so the original's two piers and their moorings (HMOORING) lie on the water in look E.
	# Left of the fort the water reaches far back, a wide bay with the land beyond it, as the
	# original's picture has it: its fleets in port lie out there (HFLEETS at 0x1906e4, x 14..115,
	# y 203..253).
	return -8.0 + 2.0 * sin(x * 0.12 + 0.4) + maxf(0.0, x - 7.0) * 0.9 - 13.0 * smoothstep(-11.0, -19.0, x)


## Level ground for the buildings: [x, z, radius, height]; the land blends to each pad's height.
static var pads: Array = []


## The land's heights baked on a grid (bake_heights), so the thousands of look-ups a harbor's
## fields, hedges and trees make are a lookup and not a walk over every pad. Empty: none baked.
static var _grid := PackedFloat32Array()
static var _grid_from := Vector2.ZERO
static var _grid_step := Vector2.ONE
static var _grid_cells := Vector2i.ZERO


## Bakes the heights over the terrain's grid, from its left edge and its front (z), cell by cell.
## The terrain is drawn through these same points, so a thing set on a baked height stands on it.
static func bake_heights(width: float, depth: float, cells_x: int, cells_z: int, front := 4.0) -> PackedFloat32Array:
	_grid = PackedFloat32Array()
	var grid := PackedFloat32Array()
	grid.resize((cells_x + 1) * (cells_z + 1))
	# The pads all lie in the middle: outside the box round them the raw height is the height.
	var reach := Rect2()
	for k in pads.size():
		var pad: Array = pads[k]
		var r := float(pad[2]) * 1.6
		var box := Rect2(float(pad[0]) - r, float(pad[1]) - r, r * 2.0, r * 2.0)
		reach = box if k == 0 else reach.merge(box)
	for i in cells_x + 1:
		for j in cells_z + 1:
			var x := -width / 2.0 + width * i / cells_x
			var z := front - depth * j / cells_z
			grid[i * (cells_z + 1) + j] = land_height(x, z) if reach.has_point(Vector2(x, z)) else _raw_height(x, z)
	use_heights(grid, Vector2(-width / 2.0, front), Vector2(width / cells_x, -depth / cells_z), Vector2i(cells_x, cells_z))
	return grid


static func use_heights(grid: PackedFloat32Array, from: Vector2, step: Vector2, cells: Vector2i) -> void:
	_grid = grid
	_grid_from = from
	_grid_step = step
	_grid_cells = cells


static func land_height(x: float, z: float) -> float:
	if not _grid.is_empty():
		var fx := (x - _grid_from.x) / _grid_step.x
		var fz := (z - _grid_from.y) / _grid_step.y
		if fx >= 0.0 and fz >= 0.0 and fx < _grid_cells.x and fz < _grid_cells.y:
			var i := int(fx)
			var j := int(fz)
			var u := fx - i
			var v := fz - j
			var row := _grid_cells.y + 1
			var a := _grid[i * row + j]
			var b := _grid[(i + 1) * row + j]
			var c := _grid[i * row + j + 1]
			var d := _grid[(i + 1) * row + j + 1]
			return lerpf(lerpf(a, b, u), lerpf(c, d, u), v)
	var raw := _raw_height(x, z)
	for pad in pads:
		var d := Vector2(x - float(pad[0]), z - float(pad[1])).length()
		var r: float = pad[2]
		if d < r * 1.6:
			raw = lerpf(float(pad[3]), raw, smoothstep(r, r * 1.6, d))
	return raw


static func _raw_height(x: float, z: float) -> float:
	var inland := shore_z(x) - z
	if inland <= 0.0:
		return -0.6 + inland * 0.15
	# The land rises steadily inland to a hill behind the quay, so the town climbs it above the fort
	# and the kontor and the land fills the picture up to the hills, as the user's reference (2026-11-13).
	var rise := 4.5 * smoothstep(5.0, 34.0, inland)
	# The hill rises over its first stretch inland and then levels off.
	inland = minf(inland, 13.0)
	var hill := clampf((x + 2.0) / 14.0, 0.0, 1.0)
	var height := minf(inland * 0.25, 0.9) + inland * 0.13 * hill * hill + 1.2 * hill * smoothstep(4.0, 14.0, inland)
	height += rise
	# Gentle swells in broad patches, not ripples that stripe the ground's colours.
	height += 0.35 * sin(x * 0.18 + 1.0) * cos(z * 0.21) * smoothstep(0.0, 3.0, inland)
	# The fort's headland on the left.
	height += 1.2 * exp(-((x + 9.0) * (x + 9.0) + (z + 6.5) * (z + 6.5)) / 10.0)
	# Hills far behind, rising out of the haze into ranges, so a wide window never sees the land end.
	height += smoothstep(-48.0, -140.0, z) * (3.2 + 1.8 * sin(x * 0.045 + 0.6) + 1.0 * sin(x * 0.13 + z * 0.05))
	# The rocky mountain at the back on the left, where the original's picture has it (picture x 0-90,
	# its foot at y 150), with a second, lower top beside it.
	var mx := (x + 72.0) / 22.0
	var mz := (z + 105.0) / 16.0
	height += 13.0 * exp(-(mx * mx + mz * mz)) + 7.0 * exp(-(pow((x + 104.0) / 18.0, 2.0) + pow((z + 112.0) / 14.0, 2.0)))
	return height


## hole: cells whose middle lies in it (x, z) are left out, for a coarse ring round a finer terrain;
## drop lowers the ring, so the finer terrain wins where they meet.
static func terrain(width: float, depth: float, cells_x: int, cells_z: int, front := 4.0, hole := Rect2(), drop := 0.0) -> ArrayMesh:
	# Each corner's height once, not once for each of the four cells round it.
	var grid := PackedVector3Array()
	grid.resize((cells_x + 1) * (cells_z + 1))
	for i in cells_x + 1:
		for j in cells_z + 1:
			var x := -width / 2.0 + width * i / cells_x
			var z := front - depth * j / cells_z
			grid[i * (cells_z + 1) + j] = Vector3(x, land_height(x, z) - drop, z)
	# Straight into local arrays, not through a SurfaceTool: the terrain is the most triangles a
	# harbor has, and a call on the SurfaceTool for every vertex was most of its time (and slowed
	# the other workers building beside it).
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var count := cells_x * cells_z * 6
	vertices.resize(count)
	normals.resize(count)
	colors.resize(count)
	var at := 0
	for i in cells_x:
		for j in cells_z:
			var a: Vector3 = grid[i * (cells_z + 1) + j]
			var b: Vector3 = grid[(i + 1) * (cells_z + 1) + j]
			var c: Vector3 = grid[(i + 1) * (cells_z + 1) + j + 1]
			var d: Vector3 = grid[i * (cells_z + 1) + j + 1]
			if hole.has_point(Vector2((a.x + c.x) / 2.0, (a.z + c.z) / 2.0)):
				continue
			for k in 2:
				var p0 := a
				var p1 := b if k == 0 else c
				var p2 := c if k == 0 else d
				var n := (p1 - p0).cross(p2 - p0)
				# Clockwise seen from above, as Godot's front faces are.
				if n.y > 0.0:
					var swap := p1
					p1 = p2
					p2 = swap
					n = -n
				var normal := -n.normalized()
				var mid := (p0 + p1 + p2) / 3.0
				var slope := absf(normal.y)
				# Sand along the beach only, by the distance from the shore, so low ground inland is
				# grass and not stripes of sand where it crosses a height.
				var inland := shore_z(mid.x) - mid.z
				var color := sand
				if inland > 2.2 or mid.y > 1.4:
					# Steep grass stays grass, a little darker; only cliffs are rock.
					color = grass if slope > 0.8 else (grass.darkened(0.12) if slope > 0.32 else rock_tone)
				if mid.y > 5.0:
					# The forest floor, darker than the trees standing on it.
					# Blended in over the height, not a hard line across the hillside.
					color = grass.lerp(forest.darkened(0.15), smoothstep(5.0, 8.0, mid.y)) if slope > 0.32 else rock_tone
				if mid.y > 10.0:
					# Bare rock above the trees, as the mountain on the left.
					color = rock_tone.darkened(0.05 * (1.0 - slope))
				if mid.y > snow_line and slope > 0.6:
					color = Color(0.93, 0.94, 0.96)
				if mid.y < 0.15:
					color = sand.darkened(0.2)
				vertices[at] = p0
				vertices[at + 1] = p1
				vertices[at + 2] = p2
				normals[at] = normal
				normals[at + 1] = normal
				normals[at + 2] = normal
				colors[at] = color
				colors[at + 1] = color
				colors[at + 2] = color
				at += 3
	vertices.resize(at)
	normals.resize(at)
	colors.resize(at)
	var mesh := ArrayMesh.new()
	if at == 0:
		return mesh
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


# --- Town -----------------------------------------------------------------------------------------

const BRICK := Color(0.62, 0.36, 0.26)

## A factory (Produktionsstaette) for a good, at the origin, its front towards +z, sized by the town
## scene's lot class (1 small, 2 middling, 3 large; a large one is about 3 wide). A walled yard, a
## hall whose kind follows the good, the good's own work outside it, and the owner's flag (a plain
## pennant for the town's own). Returns the chimney's top for smoke, or Vector3.INF for none.
## The town's factories as the original draws them (MPRODS, plots.gd `_factory_frame`): the shape is
## not the good's but the build button's (pose 0 the town's first good, 1 its second) and the lot's
## size (1-3), and every one has red roofs and walls in its builder's colour, so whose it is reads
## from afar (the user, 2026-11-10: "like the original, colours that make them stand out").
##   pose 0: 1 a tall house with a low wing; 2 a tall middle with a wing each side; 3 a long
##           two-storey hall with a lower hall in front.
##   pose 1: 1 a workshop with a sawtooth roof against a tower; 2 the same, larger; 3 a tower with a
##           walled yard and a shed.
## Faces +z, towards the viewer; about 3 wide at size 3. Returns a chimney's top.
const FACTORY_ROOF := Color(0.5, 0.2, 0.15)
## The builders' colours by nation index (Balance.nation_index): red, blue, yellow, green; the
## town's and any other grey, as the sheet's fifth column.
const FACTORY_WALLS: Array = [Color(0.78, 0.3, 0.22), Color(0.3, 0.44, 0.78), Color(0.9, 0.74, 0.28), Color(0.3, 0.6, 0.3), Color(0.5, 0.47, 0.42)]


static func factory_wall(owner: String) -> Color:
	var nation := Balance.nation_index(owner)
	var colour: Color = FACTORY_WALLS[nation] if nation >= 0 and nation < 4 else FACTORY_WALLS[4]
	# Warm plaster tinted by the builder's colour: the user's reference pictures show the factories as
	# beige and brown timber-framed workshops (2026-11-13); the tint keeps the owner readable, as the
	# original's wall colours do.
	return Color(0.82, 0.72, 0.56).lerp(colour, 0.38)


static func mill(st: SurfaceTool, pose: int, size_class: int, owner: String) -> Vector3:
	var wall := factory_wall(owner)
	var k: float = [0.8, 0.9, 1.0][clampi(size_class, 1, 3) - 1]
	# The lot's beaten ground.
	box(st, Vector3(0, 0.02, 0.1), Vector3(3.1 * k, 0.04, 2.4 * k), PAVING.darkened(0.15))
	var chimney := Vector3.INF
	if pose == 0:
		match clampi(size_class, 1, 3):
			1:
				_block(st, Vector3(0.35, 0, -0.1) * k, Vector3(1.2, 2.5, 1.1) * k, wall, 3)
				_block(st, Vector3(-0.75, 0, 0.25) * k, Vector3(1.3, 0.95, 1.2) * k, wall.darkened(0.06), 1)
			2:
				_block(st, Vector3(0, 0, -0.15) * k, Vector3(1.2, 2.7, 1.2) * k, wall, 3)
				_block(st, Vector3(-1.1, 0, 0.2) * k, Vector3(1.0, 1.2, 1.2) * k, wall.darkened(0.06), 1)
				_block(st, Vector3(1.1, 0, 0.2) * k, Vector3(1.0, 1.2, 1.2) * k, wall.darkened(0.06), 1)
			3:
				_block(st, Vector3(0, 0, -0.35) * k, Vector3(2.8, 1.8, 1.1) * k, wall, 2)
				_block(st, Vector3(0.55, 0, 0.55) * k, Vector3(1.7, 1.0, 1.0) * k, wall.darkened(0.06), 1)
		chimney = Vector3(0.3, 2.9, -0.3) * k
		box(st, chimney + Vector3.DOWN * 0.3 * k, Vector3(0.18, 0.6, 0.18) * k, BRICK.darkened(0.1))
	else:
		var tall: float = [2.6, 3.0, 2.8][clampi(size_class, 1, 3) - 1]
		var tower := Vector3(0.8, 0, -0.1) * k
		_block(st, tower, Vector3(1.0, tall, 1.0) * k, wall, 4)
		if size_class < 3:
			var shed: float = 1.6 if size_class == 1 else 1.9
			_sawtooth(st, Vector3(-0.55, 0, 0.1) * k, Vector3(shed, 0.95, 1.2) * k, wall.darkened(0.06), 2 if size_class == 1 else 3)
		else:
			# A walled yard in front of the tower, a shed along its back.
			_block(st, Vector3(-0.6, 0, -0.35) * k, Vector3(1.4, 0.9, 0.8) * k, wall.darkened(0.06), 1)
			for side in [-1, 1]:
				box(st, Vector3(-0.6 + side * 0.75, 0.25, 0.35) * k, Vector3(0.1, 0.5, 1.2) * k, wall.darkened(0.15))
			box(st, Vector3(-0.6, 0.25, 0.95) * k, Vector3(1.6, 0.5, 0.1) * k, wall.darkened(0.15))
		chimney = tower + Vector3(0.25, tall + 0.4, -0.2) * k
		box(st, chimney + Vector3.DOWN * 0.35 * k, Vector3(0.2, 0.7, 0.2) * k, BRICK.darkened(0.1))
	return chimney


## A painted block with a red gabled roof (ridge along x) and floors of windows on its front and
## its end; `floors` rows of windows.
static func _block(st: SurfaceTool, at: Vector3, size: Vector3, wall: Color, floors: int) -> void:
	box(st, at + Vector3.UP * size.y / 2.0, size, wall)
	var ridge := size.z * 0.42
	var eave := at.y + size.y
	var h := size / 2.0
	var inside := at + Vector3.UP * eave
	for side in [-1, 1]:
		quad(st, at + Vector3(-h.x - 0.06, eave - at.y, side * (h.z + 0.08)), at + Vector3(h.x + 0.06, eave - at.y, side * (h.z + 0.08)), at + Vector3(h.x + 0.06, eave - at.y + ridge, 0), at + Vector3(-h.x - 0.06, eave - at.y + ridge, 0), FACTORY_ROOF.darkened(0.0 if side > 0 else 0.15), inside)
		tri(st, at + Vector3(side * h.x, size.y, -h.z), at + Vector3(side * h.x, size.y, h.z), at + Vector3(side * h.x, size.y + ridge, 0), wall.darkened(0.08), inside)
	# Windows: rows on the front, a column on the right end.
	var rows: int = maxi(1, floors)
	var per_row := maxi(2, int(size.x / 0.38))
	for r in rows:
		var y := size.y * (r + 0.55) / (rows + 0.2)
		for c in per_row:
			var x := -h.x + size.x * (c + 0.5) / per_row
			box(st, at + Vector3(x, y, h.z + 0.01), Vector3(0.14, 0.2, 0.03), WINDOW)
		box(st, at + Vector3(h.x + 0.01, y, 0), Vector3(0.03, 0.2, 0.14), WINDOW)
	# A door on the front.
	box(st, at + Vector3(0, 0.22, h.z + 0.015), Vector3(0.28, 0.44, 0.03), WOOD_DARK)
	# The timber frame on the front: corner posts and a rail at each floor.
	for x in [-h.x, h.x]:
		box(st, at + Vector3(x, size.y / 2.0, h.z + 0.012), Vector3(0.07, size.y, 0.02), BEAM)
	for r in rows + 1:
		box(st, at + Vector3(0, size.y * r / (rows + 0.2), h.z + 0.012), Vector3(size.x, 0.06, 0.02), BEAM)


## A workshop with a sawtooth roof of `teeth` red ridges, glazed on their steep sides.
static func _sawtooth(st: SurfaceTool, at: Vector3, size: Vector3, wall: Color, teeth: int) -> void:
	box(st, at + Vector3.UP * size.y / 2.0, size, wall)
	var h := size / 2.0
	var step := size.x / teeth
	for t in teeth:
		var x0 := -h.x + t * step
		var x1 := x0 + step
		var low := at + Vector3(x0, size.y, 0)
		var high := at + Vector3(x1, size.y + 0.45 * size.y, 0)
		var inside := at + Vector3((x0 + x1) / 2.0, size.y, 0)
		quad(st, low + Vector3(0, 0, -h.z), Vector3(high.x, high.y, at.z - h.z), Vector3(high.x, high.y, at.z + h.z), low + Vector3(0, 0, h.z), FACTORY_ROOF, inside + Vector3.DOWN)
		# The steep glazed face.
		quad(st, Vector3(high.x, at.y + size.y, at.z - h.z), Vector3(high.x, high.y, at.z - h.z), Vector3(high.x, high.y, at.z + h.z), Vector3(high.x, at.y + size.y, at.z + h.z), WINDOW.lightened(0.15), inside)
		for side in [-1, 1]:
			tri(st, low + Vector3(0, 0, side * h.z), Vector3(high.x, at.y + size.y, at.z + side * h.z), Vector3(high.x, high.y, at.z + side * h.z), wall.darkened(0.08), inside)
	var per_row := maxi(2, int(size.x / 0.38))
	for c in per_row:
		box(st, at + Vector3(-h.x + size.x * (c + 0.5) / per_row, size.y * 0.5, h.z + 0.01), Vector3(0.14, 0.22, 0.03), WINDOW)


static func factory(st: SurfaceTool, good: String, size_class: int, owner: String) -> Vector3:
	var k: float = [0.62, 0.8, 1.0][clampi(size_class, 1, 3) - 1]
	var w: float = 2.6 * k
	var d: float = 1.7 * k
	var smoke := Vector3.INF
	# The yard: a beaten-earth floor and a low wall round it with a gap at the front.
	box(st, Vector3(0, 0.02, 0.2), Vector3(w + 0.6, 0.04, d + 1.1), PAVING.darkened(0.12))
	for side in [-1, 1]:
		box(st, Vector3(side * (w / 2.0 + 0.3), 0.15, 0.2), Vector3(0.08, 0.3, d + 1.1), STONE_DARK)
		box(st, Vector3(side * (w / 4.0 + 0.3), 0.15, 0.2 + (d + 1.1) / 2.0), Vector3(w / 2.0 - 0.3, 0.3, 0.08), STONE_DARK)
	box(st, Vector3(0, 0.15, 0.2 - (d + 1.1) / 2.0), Vector3(w + 0.6, 0.3, 0.08), STONE_DARK)
	var hall_wall := BRICK
	var hall_roof := Color(0.36, 0.3, 0.28)
	match good:
		"textiles", "cloth", "carpets":
			# A long weaving hall with rows of windows, and cloth drying on frames in the yard.
			hall_wall = walls[0] if timber else walls[0].darkened(0.05)
			house(st, Vector3(0, 0, -0.15), Vector3(w, 1.9 * k, d), 0.0, hall_wall, roofs[0])
			var dye: Array = [Color(0.25, 0.32, 0.6), Color(0.62, 0.2, 0.18), Color(0.82, 0.7, 0.3), Color(0.3, 0.5, 0.32)]
			for i in 3:
				var x := -w / 2.0 + 0.4 + i * (w - 0.8) / 2.0
				box(st, Vector3(x - 0.25, 0.35, d / 2.0 + 0.45), Vector3(0.04, 0.7, 0.04), WOOD_DARK)
				box(st, Vector3(x + 0.25, 0.35, d / 2.0 + 0.45), Vector3(0.04, 0.7, 0.04), WOOD_DARK)
				two_sided(st, Vector3(x - 0.25, 0.68, d / 2.0 + 0.45), Vector3(x + 0.25, 0.68, d / 2.0 + 0.45), Vector3(x + 0.25, 0.2, d / 2.0 + 0.47), dye[(i + good.length()) % dye.size()])
				two_sided(st, Vector3(x - 0.25, 0.68, d / 2.0 + 0.45), Vector3(x + 0.25, 0.2, d / 2.0 + 0.47), Vector3(x - 0.25, 0.2, d / 2.0 + 0.47), dye[(i + good.length()) % dye.size()])
			if good == "carpets":
				for i in 2:
					box(st, Vector3(-w / 2.0 + 0.3, 0.1 + i * 0.09, d / 2.0 + 0.2), Vector3(0.7, 0.08, 0.5), dye[i + 1])
		"weapons", "metal":
			# A smithy: a dark brick forge with a tall chimney, an open front with the fire, an anvil,
			# bars or ore stacked by the wall.
			house(st, Vector3(0, 0, -0.15), Vector3(w, 1.5 * k, d), 0.0, BRICK.darkened(0.1), hall_roof)
			var chimney := Vector3(w / 2.0 - 0.35, 0, -0.35)
			box(st, chimney + Vector3.UP * 1.6 * k, Vector3(0.38, 3.2 * k, 0.38), BRICK.darkened(0.2))
			box(st, chimney + Vector3.UP * 3.25 * k, Vector3(0.46, 0.1, 0.46), STONE_DARK.darkened(0.3))
			smoke = chimney + Vector3.UP * 3.35 * k
			box(st, Vector3(-w * 0.2, 0.3, d / 2.0 - 0.1), Vector3(0.6, 0.55, 0.06), Color(1.0, 0.45, 0.12))
			box(st, Vector3(w * 0.1, 0.18, d / 2.0 + 0.45), Vector3(0.3, 0.12, 0.14), IRON)
			box(st, Vector3(w * 0.1, 0.08, d / 2.0 + 0.45), Vector3(0.12, 0.16, 0.1), IRON)
			for i in 4:
				beam(st, Vector3(-w / 2.0 + 0.2, 0.06 + (i % 2) * 0.06, d / 2.0 + 0.1 + i * 0.08), Vector3(-w / 2.0 + 0.9, 0.06 + (i % 2) * 0.06, d / 2.0 + 0.1 + i * 0.08), 0.06, IRON.lightened(0.15) if good == "weapons" else Color(0.46, 0.34, 0.3))
			if good == "weapons":
				for i in 3:
					beam(st, Vector3(w / 2.0 - 0.15, 0.0, d / 2.0 + 0.1 + i * 0.12), Vector3(w / 2.0 - 0.05, 0.6, d / 2.0 + 0.1 + i * 0.12), 0.03, WOOD)
		"spirits":
			# A distillery: a brick still-house, a copper still in the yard under a roof, barrels.
			house(st, Vector3(-w * 0.15, 0, -0.15), Vector3(w * 0.7, 1.6 * k, d), 0.0, BRICK, hall_roof)
			var still := Vector3(w * 0.32, 0, d / 2.0 + 0.1)
			prism(st, still, 0.32, 0.5, 8, Color(0.75, 0.45, 0.25), 0.22)
			prism(st, still + Vector3.UP * 0.5, 0.22, 0.25, 8, Color(0.8, 0.5, 0.28), 0.05)
			beam(st, still + Vector3.UP * 0.7, still + Vector3(-0.35, 0.45, -0.3), 0.04, Color(0.75, 0.45, 0.25))
			var chimney2 := Vector3(-w * 0.15 - 0.4, 0, -0.5)
			box(st, chimney2 + Vector3.UP * 1.3 * k, Vector3(0.3, 2.6 * k, 0.3), BRICK.darkened(0.2))
			smoke = chimney2 + Vector3.UP * 2.65 * k
			for i in 4:
				barrel(st, Vector3(-w / 2.0 + 0.25 + i * 0.32, 0.0, d / 2.0 + 0.45))
		"food", "sugar":
			# A mill and granary: a tall barn with a hoist door, sacks on the ground, a cart.
			house(st, Vector3(0, 0, -0.15), Vector3(w, 1.8 * k, d), 0.0, WOOD.lightened(0.05), roofs[0])
			box(st, Vector3(0, 1.3 * k, d / 2.0 - 0.13), Vector3(0.4, 0.45, 0.04), WOOD_DARK)
			beam(st, Vector3(0, 1.8 * k + 0.1, d / 2.0 - 0.15), Vector3(0, 1.8 * k + 0.1, d / 2.0 + 0.25), 0.06, WOOD_DARK)
			for i in 6:
				var sack := Vector3(-w / 2.0 + 0.3 + (i % 3) * 0.28, 0.0 + (i / 3) * 0.16, d / 2.0 + 0.35)
				prism(st, sack, 0.13, 0.18, 6, Color(0.82, 0.74, 0.55) if good == "food" else Color(0.92, 0.9, 0.84), 0.09)
			if good == "sugar":
				for i in 5:
					beam(st, Vector3(w / 2.0 - 0.6, 0.05 + i * 0.05, d / 2.0 + 0.3 + i * 0.04), Vector3(w / 2.0 - 0.05, 0.05 + i * 0.05, d / 2.0 + 0.3 + i * 0.04), 0.05, Color(0.55, 0.62, 0.3))
		"tobacco", "coffee", "spices", "cotton":
			# A drying shed: an open-sided roof on posts with the crop hanging or spread under it, and
			# bales by the store.
			var crop: Color = {"tobacco": Color(0.55, 0.4, 0.22), "coffee": Color(0.42, 0.26, 0.18), "spices": Color(0.72, 0.42, 0.18), "cotton": Color(0.94, 0.93, 0.9)}[good]
			house(st, Vector3(-w * 0.25, 0, -0.15), Vector3(w * 0.5, 1.3 * k, d), 0.0, walls[0], roofs[0])
			var shed := Vector3(w * 0.25, 0, 0.0)
			for cx in [-1, 1]:
				for cz in [-1, 1]:
					box(st, shed + Vector3(cx * w * 0.2, 0.45 * k, cz * d * 0.4), Vector3(0.06, 0.9 * k, 0.06), WOOD_DARK)
			box(st, shed + Vector3(0, 0.95 * k, 0), Vector3(w * 0.5, 0.06, d * 0.95), roofs[0].darkened(0.1))
			for i in 4:
				box(st, shed + Vector3(-w * 0.15 + i * w * 0.1, 0.6 * k, 0), Vector3(0.06, 0.3 * k, d * 0.7), crop)
			for i in 3:
				box(st, Vector3(-w / 2.0 + 0.3 + i * 0.35, 0.14, d / 2.0 + 0.4), Vector3(0.3, 0.28, 0.24), crop.lerp(Color(0.8, 0.72, 0.5), 0.4))
		"hides":
			# A tannery: a low workshop, round vats of lye and dye in the yard, hides on a rack.
			house(st, Vector3(0, 0, -0.25), Vector3(w, 1.3 * k, d * 0.8), 0.0, walls[0].darkened(0.1), hall_roof)
			for i in 3:
				var vat := Vector3(-w / 2.0 + 0.45 + i * 0.5, 0, d / 2.0 + 0.3)
				prism(st, vat, 0.2, 0.22, 8, WOOD_DARK, 0.2)
				prism(st, vat + Vector3.UP * 0.2, 0.17, 0.02, 8, [Color(0.5, 0.35, 0.2), Color(0.4, 0.5, 0.3), Color(0.55, 0.25, 0.2)][i], 0.17)
			beam(st, Vector3(w / 2.0 - 0.8, 0.6, d / 2.0 + 0.5), Vector3(w / 2.0 - 0.1, 0.6, d / 2.0 + 0.5), 0.04, WOOD_DARK)
			for i in 2:
				two_sided(st, Vector3(w / 2.0 - 0.75 + i * 0.35, 0.6, d / 2.0 + 0.5), Vector3(w / 2.0 - 0.45 + i * 0.35, 0.6, d / 2.0 + 0.5), Vector3(w / 2.0 - 0.6 + i * 0.35, 0.15, d / 2.0 + 0.52), Color(0.6, 0.45, 0.32))
		_:
			# Anything else: a stone warehouse with a hoist and crates.
			house(st, Vector3(0, 0, -0.15), Vector3(w, 1.7 * k, d), 0.0, STONE.lightened(0.05), roofs[0])
			for i in 3:
				crate(st, Vector3(-w / 2.0 + 0.35 + i * 0.4, 0.0, d / 2.0 + 0.4), 0.3, i * 0.3)
	# The owner's flag on a pole at the yard's front corner; the town's own fly a plain pennant.
	var pole := Vector3(-w / 2.0 - 0.15, 0, 0.2 + (d + 1.1) / 2.0)
	box(st, pole + Vector3.UP * 1.1, Vector3(0.05, 2.2, 0.05), WOOD_DARK)
	if owner == "" or owner == "neutral":
		var cloth := Color(0.86, 0.8, 0.62)
		cloth.a = FLAG
		two_sided(st, pole + Vector3.UP * 2.2, pole + Vector3(0.7, 2.05, 0), pole + Vector3.UP * 1.9, cloth, [Vector2.ZERO, Vector2(1, 0), Vector2.ZERO])
	else:
		_flag(st, pole + Vector3.UP * 2.2, owner)
	return smoke


## A free lot: a patch of turned earth with a stake at each corner, a rope between them, and the
## pennant the original puts up on a free lot once a build button is pressed (`pennant`).
static func free_lot(st: SurfaceTool, size_class: int, pennant: bool) -> void:
	var k: float = [0.62, 0.8, 1.0][clampi(size_class, 1, 3) - 1]
	var w: float = 3.2 * k
	var d: float = 2.6 * k
	box(st, Vector3(0, 0.02, 0), Vector3(w, 0.04, d), sand.darkened(0.12))
	# A dark line round the lot on the ground, as the original's lots and the user's reference
	# (2026-11-13) are drawn.
	var line := Color(0.36, 0.27, 0.18)
	for cz in [-1, 1]:
		box(st, Vector3(0, 0.05, cz * d / 2.0), Vector3(w + 0.1, 0.04, 0.1), line)
	for cx in [-1, 1]:
		box(st, Vector3(cx * w / 2.0, 0.05, 0), Vector3(0.1, 0.04, d + 0.1), line)
	# Only the outline on the sand, as the user's reference: no posts or rope.
	if pennant:
		box(st, Vector3(0, 0.9, 0), Vector3(0.05, 1.8, 0.05), WOOD)
		var grey := Color(0.75, 0.76, 0.78)
		grey.a = FLAG
		two_sided(st, Vector3(0, 1.8, 0), Vector3(0.75, 1.62, 0), Vector3(0, 1.42, 0), grey, [Vector2.ZERO, Vector2(1, 0), Vector2.ZERO])

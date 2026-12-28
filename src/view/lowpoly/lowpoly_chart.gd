class_name LowpolyChart
extends RefCounted

## The chart in the harbor's low-poly look ("Grafikk: ny"): the map's own land and relief read from
## its picture, built as a faceted terrain under a flat sea, and rendered once from straight above
## with an orthographic camera into a picture of the map's shape. The chart draws that picture in
## place of the original's, so every port, fleet, route, click and the wide window's wrap stay on
## the same pixels.
##
## The land is the picture's own, read at its full size: every pixel that is not the charts' flat
## blue, less the thin blue strokes inside the land (rivers, blue shadows on the mountains). Its
## coast is traced and cut to straight sides a few pixels long, every island kept (the smallest as
## small diamonds), and those polygons are drawn into a mask at the render's own size. The
## terrain's facets are large, a grid of CELL pixels, and its shader keeps them only inside that
## mask, so the coast runs where the picture's does, with every island, strait and inland sea, in
## straight facet edges, while the facets stay large.
##
## Read from the picture per corner of the grid: how much land is around it, and the colour of that
## land, which gives the relief (snow and bare rock high, desert and green low). Each triangle takes
## a muted colour of the look's palette by the land under it. Under the land lies the sea: a floor
## deeper away from the coast and a coarse faceted sheet. The grid wraps east to west, so the
## whole-globe charts still meet.

const CELL := 9
## The rendered picture is this many times the map's pixels.
const SCALE := 4
const RELIEF := 15.0
## The land's lowest height: over every part of the sea (its sheet reaches 1.4, its floor
## FLOOR_TOP), so wherever the picture has land the land is what the camera sees.
const SHORE := 2.0
const FLOOR_TOP := 1.0

# The user's reference chart (2026-11-13): a deep blue sea in large facets, green lowlands, brown
# uplands, grey rock and pale peaks, all a little muted.
const SEA_DEEP := Color(0.25, 0.38, 0.54)
const SEA_MID := Color(0.27, 0.4, 0.55)
const SEA_SHALLOW := Color(0.3, 0.43, 0.56)
const GRASS := Color(0.42, 0.5, 0.26)
const FOREST := Color(0.31, 0.41, 0.2)
const DESERT := Color(0.74, 0.64, 0.42)
const STEPPE := Color(0.6, 0.5, 0.34)
const ROCK := Color(0.6, 0.58, 0.55)
const SNOW := Color(0.9, 0.9, 0.88)
## The sea's facets: a grid this coarse, its corners lifted a little, so the light breaks on it.
const SEA_CELL := 40

const FLAT_SHADER := """
shader_type spatial;
render_mode cull_disabled;
void fragment() {
	ALBEDO = pow(COLOR.rgb, vec3(2.2));
	ROUGHNESS = 0.95;
	SPECULAR = 0.15;
}
"""

## The land's facets, kept only inside the coast's polygons: their mask, drawn at the render's own
## size, so the coast runs in straight lines across the facets.
const LAND_SHADER := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D land_mask : filter_nearest, repeat_disable;
uniform vec2 map_size;
varying vec2 map_uv;
void vertex() {
	map_uv = VERTEX.xz / map_size;
}
void fragment() {
	if (texture(land_mask, map_uv).r < 0.5) {
		discard;
	}
	ALBEDO = pow(COLOR.rgb, vec3(2.2));
	ROUGHNESS = 0.95;
	SPECULAR = 0.15;
}
"""

## The coast as polygons: the land's outline traced between the pixels' centres, then cut to
## straight sides that stray at most COAST_TOLERANCE pixels from it and are at most COAST_SIDE long,
## so curves read as facets and long coasts as straight runs.
const COAST_TOLERANCE := 1.4
const COAST_SIDE := 7.0
## An island this small (the traced outline's area, in pixels) is a diamond at least ISLAND_MIN
## pixels across, so even a 1-pixel island shows.
const ISLAND_SPECK := 3.6
const ISLAND_MIN := 2.0

## Rendered charts by picture path, and the ones being built.
static var _done: Dictionary = {}
static var _building: Dictionary = {}


## The low-poly picture of this chart, or null while it is being made (ask again next frame; the
## host node renders it). host is a node in the tree that can carry the render's viewport.
static func texture_for(path: String, host: Node) -> Texture2D:
	if _done.has(path):
		return _done[path]
	# Made once and kept on disk: a chart is the same picture every game.
	var kept := _kept_file(path)
	if not _building.has(path) and FileAccess.file_exists(kept):
		var picture := Image.load_from_file(kept)
		var open_sea := Image.load_from_file(_kept_file(path, "sea")) if FileAccess.file_exists(_kept_file(path, "sea")) else null
		if picture != null and open_sea != null:
			_done[path] = _texture(picture)
			_seas[path] = _texture(open_sea)
			return _done[path]
	if _building.has(path):
		var job: Dictionary = _building[path]
		if job.get("stage", "") == "mesh" and WorkerThreadPool.is_task_completed(int(job["task"])):
			WorkerThreadPool.wait_for_task_completion(int(job["task"]))
			job["stage"] = "render"
			_render(path, job, host)
		return null
	var source := load(path) as Texture2D
	if source == null:
		return null
	var image := source.get_image()
	if image == null:
		return null
	if image.is_compressed():
		image.decompress()
	image.convert(Image.FORMAT_RGB8)
	var job := {"stage": "mesh", "image": image}
	job["task"] = WorkerThreadPool.add_task(_build.bind(job), false, "low-poly chart")
	_building[path] = job
	return null


static func _is_sea(c: Color) -> bool:
	return c.b > c.r + 0.12 and c.b > c.g + 0.04


## Raise when the look changes, so the charts kept on disk are made again.
const VERSION := 14


static func _kept_file(path: String, part := "map") -> String:
	return UserFiles.at("cache/lowpoly/chart-%s-%s-v%d.png" % [path.get_file().get_basename(), part, VERSION])


static func _texture(image: Image) -> ImageTexture:
	image.generate_mipmaps()
	var texture := ImageTexture.create_from_image(image)
	texture.set_size_override(Vector2(image.get_size() / SCALE))
	return texture


## The open sea of this chart's shape, for a wide window's sides: the same faceted sea, all of it
## deep, with no land, meeting the chart's own sea at its edges. Null until the chart is made.
static func sea_for(path: String) -> Texture2D:
	return _seas.get(path)


static var _seas: Dictionary = {}


## The picture's colour carried into the look's palette, with a height for the relief.
static func _ground(c: Color) -> Array:
	var bright := (c.r + c.g + c.b) / 3.0
	var spread := maxf(c.r, maxf(c.g, c.b)) - minf(c.r, minf(c.g, c.b))
	if bright > 0.6 and spread < 0.2:
		return [SNOW, 0.85]
	if c.r > c.g and c.g > c.b and bright > 0.52:
		return [DESERT, 0.12]
	if c.g > c.r + 0.05 and c.g > c.b:
		return [FOREST if bright < 0.3 else GRASS, 0.08 + (0.1 if bright < 0.3 else 0.0)]
	if spread < 0.1 and bright > 0.42:
		return [ROCK, 0.6]
	return [STEPPE, 0.3 if c.r > c.g + 0.06 else 0.2]


## The picture's land, one byte a pixel (1 land): every pixel that is not the sea's blue
## (_is_sea), and the water that is only a thin stroke inside the land: a body of water (pixels
## joined side by side) with no pixel whose 3 x 3 square is all water. The open sea, the inland
## seas, the lakes and the narrow straits between coasts stay water; the rivers and the blue
## shadows on the mountains become land.
static func _land(image: Image) -> PackedByteArray:
	var w := image.get_width()
	var h := image.get_height()
	var n := w * h
	var data := image.get_data()
	var water := PackedByteArray()
	water.resize(n)
	for p in n:
		var r := data[p * 3]
		var b := data[p * 3 + 2]
		water[p] = 1 if b - r > 30 and b - data[p * 3 + 1] > 10 else 0
	# Water three pixels wide across; then three of those rows on top of each other is a 3 x 3
	# square (the picture's edges repeat their outer pixels).
	var across := PackedByteArray()
	across.resize(n)
	for y in h:
		for x in w:
			var p := y * w + x
			across[p] = water[p] & water[p - 1 if x > 0 else p] & water[p + 1 if x < w - 1 else p]
	var land := PackedByteArray()
	land.resize(n)
	for p in n:
		land[p] = 1 - water[p]
	var seen := PackedByteArray()
	seen.resize(n)
	var body := PackedInt32Array()
	for start in n:
		if water[start] == 0 or seen[start] == 1:
			continue
		seen[start] = 1
		body.clear()
		body.append(start)
		var read := 0
		var open := false
		while read < body.size():
			var p := body[read]
			read += 1
			var x := p % w
			var y := p / w
			if not open and across[p] == 1 and across[p - w if y > 0 else p] == 1 and across[p + w if y < h - 1 else p] == 1:
				open = true
			for q in [p - 1 if x > 0 else -1, p + 1 if x < w - 1 else -1, p - w if y > 0 else -1, p + w if y < h - 1 else -1]:
				if q >= 0 and water[q] == 1 and seen[q] == 0:
					seen[q] = 1
					body.append(q)
		if not open:
			for p in body:
				land[p] = 1
	return land


## The coast as polygons, from the land (one byte a pixel, 1 land): every outline of land and water,
## islands and lakes and the islands in the lakes, traced between the pixels' centres (marching
## squares; land that touches only at a corner is joined), then cut to straight sides. Each outline
## runs with the land on its right as seen on the chart (land clockwise, lakes the other way), the
## winding _raster reads. Land at the picture's edge goes on a pixel past it, square, so the
## coast meets itself across the east-west wrap.
static func _coast(land: PackedByteArray, w: int, h: int) -> Array:
	# The land with a ring of copied edge pixels and a ring of water round it, so every outline
	# closes outside the picture.
	var pw := w + 4
	var ph := h + 4
	var cell := PackedByteArray()
	cell.resize(pw * ph)
	for py in range(1, ph - 1):
		var row := clampi(py - 2, 0, h - 1) * w
		for px in range(1, pw - 1):
			cell[py * pw + px] = land[row + clampi(px - 2, 0, w - 1)]
	var cases := _cases()
	# Each crossing of the coast over a line between two pixel centres has an id (twice the pixel's
	# index, plus one for the line downward) and leads to the next crossing along the coast.
	var next := PackedInt32Array()
	next.resize(2 * pw * ph)
	next.fill(-1)
	var starts := PackedInt32Array()
	for cy in ph - 1:
		for cx in pw - 1:
			var p := cy * pw + cx
			var c := cell[p] | (cell[p + 1] << 1) | (cell[p + pw + 1] << 2) | (cell[p + pw] << 3)
			if c == 0 or c == 15:
				continue
			var ids := [2 * p, 2 * (p + 1) + 1, 2 * (p + pw), 2 * p + 1]
			for seg: Vector2i in cases[c]:
				next[ids[seg.x]] = ids[seg.y]
				starts.append(ids[seg.x])
	var out := []
	for start in starts:
		if next[start] == -1:
			continue
		var outline := PackedVector2Array()
		var id := start
		while next[id] != -1:
			outline.append(_crossing(id, pw))
			var then := next[id]
			next[id] = -1
			id = then
		var shape := _shape(outline, w, h)
		if shape.size() >= 3:
			out.append(shape)
	return out


## Marching squares: per arrangement of a square's four corners (bit k for corner k: top left, top
## right, bottom right, bottom left), the coast's pieces across it, each from one side to another
## (0 top, 1 right, 2 bottom, 3 left; side k runs from corner k to corner k + 1), with the land on
## the right. Two land corners facing across the square are joined.
static func _cases() -> Array:
	var corners := [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]
	var mids := [Vector2(0.5, 0), Vector2(1, 0.5), Vector2(0.5, 1), Vector2(0, 0.5)]
	var out := []
	for c in 16:
		var crossed := []
		for e in 4:
			if ((c >> e) & 1) != ((c >> ((e + 1) % 4)) & 1):
				crossed.append(e)
		# Each piece: the two sides it joins and the way from its water to its land.
		var pieces := []
		if crossed.size() == 2:
			var land_mid := Vector2.ZERO
			var water_mid := Vector2.ZERO
			var count := 0
			for k in 4:
				if (c >> k) & 1 == 1:
					land_mid += corners[k]
					count += 1
				else:
					water_mid += corners[k]
			pieces.append([crossed[0], crossed[1], land_mid / count - water_mid / (4 - count)])
		elif crossed.size() == 4:
			# Each water corner cut off by the sides beside it.
			for k in 4:
				if (c >> k) & 1 == 0:
					pieces.append([(k + 3) % 4, k, Vector2(0.5, 0.5) - corners[k]])
		var segs := []
		for piece: Array in pieces:
			var a: int = piece[0]
			var b: int = piece[1]
			if (mids[b] - mids[a]).cross(piece[2]) > 0.0:
				segs.append(Vector2i(a, b))
			else:
				segs.append(Vector2i(b, a))
		out.append(segs)
	return out


## Where the coast crosses the line of this id, in the map's pixels (0 to w at its edges): halfway
## between the two pixel centres.
static func _crossing(id: int, pw: int) -> Vector2:
	var p := id >> 1
	if id & 1 == 0:
		return Vector2(p % pw - 1.0, p / pw - 1.5)
	return Vector2(p % pw - 1.5, p / pw - 1.0)


## One traced outline cut to straight sides; the smallest islands as diamonds. Empty for an outline
## that comes to nothing.
static func _shape(outline: PackedVector2Array, w: int, h: int) -> PackedVector2Array:
	var area := _area(outline)
	var low := Vector2(INF, INF)
	var high := -low
	for p in outline:
		low = low.min(p)
		high = high.max(p)
	var size := high - low
	if area > 0.0 and area <= ISLAND_SPECK:
		var mid := (low + high) / 2.0
		var half := (size / 2.0 + Vector2(0.25, 0.25)).max(Vector2(ISLAND_MIN, ISLAND_MIN) / 2.0)
		return PackedVector2Array([mid + Vector2(half.x, 0), mid + Vector2(0, half.y), mid - Vector2(half.x, 0), mid - Vector2(0, half.y)])
	var out := _simplify(outline, w, h)
	if out.size() < 3 or absf(_area(out)) < absf(area) * 0.5:
		out = outline
	if area > 0.0 and (size.x < ISLAND_MIN or size.y < ISLAND_MIN):
		# A thin island, widened about its middle to ISLAND_MIN.
		var mid := (low + high) / 2.0
		var stretch := Vector2(maxf(1.0, ISLAND_MIN / maxf(size.x, 0.01)), maxf(1.0, ISLAND_MIN / maxf(size.y, 0.01)))
		for k in out.size():
			out[k] = mid + (out[k] - mid) * stretch
	return out


## The outline's area, positive for land (clockwise on the chart), negative for a lake.
static func _area(outline: PackedVector2Array) -> float:
	var sum := 0.0
	var n := outline.size()
	for k in n:
		sum += outline[k].cross(outline[(k + 1) % n])
	return sum / 2.0


## The outline cut to straight sides (Douglas-Peucker): a corner is kept where the outline strays
## more than COAST_TOLERANCE from the side, or the side would be longer than COAST_SIDE. The
## corners at and past the picture's edges are all kept, so the coast meets itself across the wrap.
static func _simplify(outline: PackedVector2Array, w: int, h: int) -> PackedVector2Array:
	var n := outline.size()
	var keep := PackedByteArray()
	keep.resize(n)
	var kept := PackedInt32Array()
	for k in n:
		var p := outline[k]
		if p.x < 1.0 or p.x > w - 1.0 or p.y < 1.0 or p.y > h - 1.0:
			keep[k] = 1
			kept.append(k)
	if kept.size() < 2:
		# The first corner and the one farthest from it.
		var far := 0
		var best := -1.0
		for k in n:
			var d := outline[k].distance_squared_to(outline[0])
			if d > best:
				best = d
				far = k
		for k in [0, far]:
			if keep[k] == 0:
				keep[k] = 1
				kept.append(k)
		kept.sort()
	# Runs between kept corners, the last one round past the end (indices past n wrap).
	var stack := PackedInt32Array()
	for k in kept.size():
		stack.append(kept[k])
		stack.append(kept[k + 1] if k + 1 < kept.size() else kept[0] + n)
	while not stack.is_empty():
		var b := stack[stack.size() - 1]
		var a := stack[stack.size() - 2]
		stack.resize(stack.size() - 2)
		if b - a < 2:
			continue
		var pa := outline[a % n]
		var pb := outline[b % n]
		var worst := -1.0
		var at := -1
		for k in range(a + 1, b):
			var d := _off_side(outline[k % n], pa, pb)
			if d > worst:
				worst = d
				at = k
		if worst <= COAST_TOLERANCE:
			if pa.distance_to(pb) <= COAST_SIDE:
				continue
			at = (a + b) / 2
		keep[at % n] = 1
		stack.append_array([a, at, at, b])
	var out := PackedVector2Array()
	for k in n:
		if keep[k] == 1:
			out.append(outline[k])
	return out


## How far p lies from the side a to b.
static func _off_side(p: Vector2, a: Vector2, b: Vector2) -> float:
	var ab := b - a
	var length := ab.length_squared()
	if length == 0.0:
		return p.distance_to(a)
	return p.distance_to(a + ab * clampf((p - a).dot(ab) / length, 0.0, 1.0))


## The coast's polygons filled, scale times the map's pixels (one byte a pixel, 255 land): a pixel
## is land where the outlines round its centre wind clockwise, so an island in a lake is land and
## where two cut outlines overlap the land stays land.
static func _raster(outlines: Array, w: int, h: int, scale: int) -> Image:
	var wide := w * scale
	var high := h * scale
	# Per crossing of a pixel row's centre line: (row, the first pixel right of it) and its way, up
	# or down, in one sortable number.
	var keys := PackedInt32Array()
	for outline: PackedVector2Array in outlines:
		var n := outline.size()
		for k in n:
			var a := outline[k] * scale
			var b := outline[(k + 1) % n] * scale
			if a.y == b.y:
				continue
			var down := 1 if b.y > a.y else 0
			var top := a if a.y < b.y else b
			var bottom := b if a.y < b.y else a
			for r in range(maxi(ceili(top.y - 0.5), 0), mini(ceili(bottom.y - 0.5), high)):
				var x := top.x + (bottom.x - top.x) * (r + 0.5 - top.y) / (bottom.y - top.y)
				keys.append((r * (wide + 1) + clampi(ceili(x - 0.5), 0, wide)) * 2 + down)
	keys.sort()
	var image := Image.create_empty(wide, high, false, Image.FORMAT_L8)
	var winding := 0
	var row := -1
	var from := 0
	for key in keys:
		var at := key >> 1
		var r := at / (wide + 1)
		var x := at % (wide + 1)
		if r != row:
			row = r
			winding = 0
		var was := winding < 0
		# Going up across a row's line is going into the land (it lies right of the way).
		winding += 1 if key & 1 == 1 else -1
		var now := winding < 0
		if now and not was:
			from = x
		elif was and not now and x > from:
			image.fill_rect(Rect2i(from, r, x - from, 1), Color.WHITE)
	return image


## Sums over boxes of the picture: how much of a box is land, and the colour of its land alone.
## A box past the east edge goes on at the west, so the whole-globe charts meet.
class Sums:
	var w: int
	var h: int
	var land := PackedInt32Array()
	var red := PackedInt32Array()
	var green := PackedInt32Array()
	var blue := PackedInt32Array()

	func _init(image: Image, mask: PackedByteArray) -> void:
		w = image.get_width()
		h = image.get_height()
		var data := image.get_data()
		var size := (w + 1) * (h + 1)
		land.resize(size)
		red.resize(size)
		green.resize(size)
		blue.resize(size)
		for y in h:
			var row_land := 0
			var row_red := 0
			var row_green := 0
			var row_blue := 0
			for x in w:
				var p := y * w + x
				if mask[p] == 1:
					row_land += 1
					row_red += data[p * 3]
					row_green += data[p * 3 + 1]
					row_blue += data[p * 3 + 2]
				var k := (y + 1) * (w + 1) + x + 1
				land[k] = land[k - w - 1] + row_land
				red[k] = red[k - w - 1] + row_red
				green[k] = green[k - w - 1] + row_green
				blue[k] = blue[k - w - 1] + row_blue

	## The sum over pixels x0 <= x < x1, y0 <= y < y1; x may run up to a width past either edge.
	func _sum(table: PackedInt32Array, x0: int, y0: int, x1: int, y1: int) -> int:
		y0 = clampi(y0, 0, h)
		y1 = clampi(y1, 0, h)
		if y1 <= y0 or x1 <= x0:
			return 0
		if x0 < 0:
			return _sum(table, x0 + w, y0, w, y1) + _sum(table, 0, y0, x1, y1)
		if x1 > w:
			return _sum(table, x0, y0, w, y1) + _sum(table, 0, y0, x1 - w, y1)
		var s := w + 1
		return table[y1 * s + x1] - table[y0 * s + x1] - table[y1 * s + x0] + table[y0 * s + x0]

	## How much of the square of this half side around at is land, 0 to 1.
	func share(at: Vector2, half: float) -> float:
		var x0 := roundi(at.x - half)
		var x1 := roundi(at.x + half)
		var y0 := roundi(at.y - half)
		var y1 := roundi(at.y + half)
		var area := (x1 - x0) * (clampi(y1, 0, h) - clampi(y0, 0, h))
		return float(_sum(land, x0, y0, x1, y1)) / area if area > 0 else 0.0

	## The mean colour of the land in that square; alpha 0 when there is none.
	func land_colour(at: Vector2, half: float) -> Color:
		var x0 := roundi(at.x - half)
		var x1 := roundi(at.x + half)
		var y0 := roundi(at.y - half)
		var y1 := roundi(at.y + half)
		var count := _sum(land, x0, y0, x1, y1)
		if count == 0:
			return Color(0, 0, 0, 0)
		var scale := 1.0 / (255.0 * count)
		return Color(_sum(red, x0, y0, x1, y1) * scale, _sum(green, x0, y0, x1, y1) * scale, _sum(blue, x0, y0, x1, y1) * scale)

	## The land pixels in the box around these points, a pixel wider on each side, and its size.
	func land_around(points: Array) -> Vector2i:
		var low := Vector2(INF, INF)
		var high := -low
		for p: Vector3 in points:
			low = low.min(Vector2(p.x, p.z))
			high = high.max(Vector2(p.x, p.z))
		var x0 := floori(low.x) - 1
		var x1 := ceili(high.x) + 1
		var y0 := floori(low.y) - 1
		var y1 := ceili(high.y) + 1
		return Vector2i(_sum(land, x0, y0, x1, y1), (x1 - x0) * (clampi(y1, 0, h) - clampi(y0, 0, h)))


static func _build(job: Dictionary) -> void:
	var image: Image = job["image"]
	var w := image.get_width()
	var h := image.get_height()
	var land := _land(image)
	job["mask"] = _raster(_coast(land, w, h), w, h, SCALE)
	var sums := Sums.new(image, land)
	var cols := w / CELL
	var rows := h / CELL
	# The grid spans the map exactly, so its east edge is its west and no seam shows in the wrap.
	var step := Vector2(float(w) / cols, float(h) / rows)
	var rng := RandomNumberGenerator.new()
	# Per corner: its place, the land's height there, and the sea floor's.
	var points := PackedVector3Array()
	points.resize((cols + 1) * (rows + 1))
	var floors := PackedFloat32Array()
	floors.resize(points.size())
	for j in rows + 1:
		for i in cols + 1:
			# A little jitter inside the map, the same at both wrapped edges, so the facets are uneven.
			rng.seed = hash(Vector2i(posmod(i, cols), j))
			var jitter := Vector2(rng.randf_range(-0.3, 0.3), rng.randf_range(-0.3, 0.3)) * CELL if j > 0 and j < rows and i > 0 and i < cols else Vector2.ZERO
			var at := Vector2(i * step.x, j * step.y) + jitter
			var share := sums.share(at, CELL * 0.75)
			var near := sums.share(at, CELL * 1.5)
			# The relief by the land right at the corner (a few pixels, as the peaks are), or the
			# nearest land around it.
			var seen := sums.land_colour(at, 2.0)
			if seen.a == 0.0:
				seen = sums.land_colour(at, CELL)
			var lift := float(_ground(seen)[1]) if seen.a > 0.0 else 0.0
			# Low by the coast, rising inland by what the picture shows there; never under SHORE, so
			# a corner out at sea still holds up the coast and the small islands near it.
			var k := j * (cols + 1) + i
			points[k] = Vector3(at.x, SHORE + share * 1.5 + lift * RELIEF * smoothstep(0.2, 0.8, share), at.y)
			floors[k] = minf((share - 0.5) * 3.0 - (1.0 - near) * 4.0, FLOOR_TOP)
	var land_mesh := Surface.new()
	var floor_mesh := Surface.new()
	for j in rows:
		for i in cols:
			var a := j * (cols + 1) + i
			var b := a + 1
			var d := a + cols + 1
			var c := d + 1
			var tris: Array = [[a, c, b], [a, d, c]] if (i + j) % 2 == 0 else [[a, d, b], [b, d, c]]
			for tri: Array in tris:
				var corners := [points[tri[0]], points[tri[1]], points[tri[2]]]
				var around := sums.land_around(corners)
				# The land's facet, where any land is near it (the shader keeps it over the land alone).
				if around.x > 0:
					var mid: Vector3 = (corners[0] + corners[1] + corners[2]) / 3.0
					land_mesh.add(corners, _land_colour(sums, mid, i, j, rng))
				# The sea floor's, where any sea is.
				if around.x < around.y:
					var low := []
					for k: int in tri:
						low.append(Vector3(points[k].x, floors[k], points[k].z))
					var depth: float = (low[0].y + low[1].y + low[2].y) / 3.0
					floor_mesh.add(low, SEA_SHALLOW.lerp(SEA_DEEP, clampf(-depth / 3.0, 0.0, 1.0)))
	job["arrays"] = land_mesh.arrays()
	job["floor"] = floor_mesh.arrays()
	job["sea"] = _sea(sums, w, h)
	# The open sea beyond the chart: the same facets, every one deep.
	var open: Array = (job["sea"] as Array).duplicate()
	var deep := PackedColorArray()
	deep.resize((open[Mesh.ARRAY_COLOR] as PackedColorArray).size())
	deep.fill(SEA_DEEP)
	open[Mesh.ARRAY_COLOR] = deep
	job["open_sea"] = open
	job["map_size"] = Vector2(w, h)


## A land facet's colour, by the colour of the land under it and its height, as the reference: green
## low, brown on the uplands, then rock and snow; desert stays desert and white land stays white
## however low, so the small snowy islands keep their snow.
static func _land_colour(sums: Sums, mid: Vector3, i: int, j: int, rng: RandomNumberGenerator) -> Color:
	var seen := sums.land_colour(Vector2(mid.x, mid.z), CELL)
	if seen.a == 0.0:
		seen = sums.land_colour(Vector2(mid.x, mid.z), CELL * 2)
	var ground: Color = _ground(seen)[0] if seen.a > 0.0 else GRASS
	var high := (mid.y - SHORE) / RELIEF
	var color := ground
	if ground != DESERT:
		color = FOREST if ground == FOREST else GRASS
		color = color.lerp(STEPPE, smoothstep(0.19, 0.42, high))
		color = color.lerp(ROCK, smoothstep(0.45, 0.62, high))
		color = color.lerp(SNOW, smoothstep(0.66, 0.8, high))
		if ground == SNOW:
			color = color.lerp(SNOW, 0.8)
	# Patches: some facets lean brown or green, so the land is not one even tone.
	rng.seed = hash(Vector2i(i / 3, j / 3))
	color = color.lerp(STEPPE if rng.randf() < 0.3 else FOREST, rng.randf_range(0.0, 0.35) if high < 0.42 and ground != SNOW else 0.0)
	return color.darkened(rng.randf_range(0.0, 0.05))


## Flat-shaded triangles gathered into a mesh's arrays.
class Surface:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()

	func add(corners: Array, color: Color) -> void:
		var p0: Vector3 = corners[0]
		var p1: Vector3 = corners[1]
		var p2: Vector3 = corners[2]
		# Godot's front faces wind clockwise seen from their front, the cross product pointing in:
		# a face turned the other way is lit from below, as a back face, and reads flat.
		if (p1 - p0).cross(p2 - p0).y > 0.0:
			var swap := p1
			p1 = p2
			p2 = swap
		var normal := -(p1 - p0).cross(p2 - p0).normalized()
		for p in [p0, p1, p2]:
			vertices.append(p)
			normals.append(normal)
			colors.append(color)

	func arrays() -> Array:
		var out := []
		out.resize(Mesh.ARRAY_MAX)
		out[Mesh.ARRAY_VERTEX] = vertices
		out[Mesh.ARRAY_NORMAL] = normals
		out[Mesh.ARRAY_COLOR] = colors
		return out


## The sea as its own faceted sheet: a coarse grid whose corners rise and fall a little (the same
## at both wrapped edges), coloured in three bands by how near the land is, so the open sea reads
## as polygons and not as a flat fill. It lies over the sea floor and under the land.
static func _sea(sums: Sums, w: int, h: int) -> Array:
	var sx := w / SEA_CELL
	var sy := h / SEA_CELL
	var step := Vector2(float(w) / sx, float(h) / sy)
	var rng := RandomNumberGenerator.new()
	var points := PackedVector3Array()
	points.resize((sx + 1) * (sy + 1))
	for j in sy + 1:
		for i in sx + 1:
			rng.seed = hash(Vector3i(posmod(i, sx), j, 7))
			var jitter := Vector2(rng.randf_range(-0.35, 0.35), rng.randf_range(-0.35, 0.35)) * SEA_CELL if j > 0 and j < sy and i > 0 and i < sx else Vector2.ZERO
			# High enough that the low sun lights the facets unevenly, low enough to stay under the land.
			points[j * (sx + 1) + i] = Vector3(i * step.x + jitter.x, rng.randf_range(-3.0, 3.0) - 1.6, j * step.y + jitter.y)
	var sheet := Surface.new()
	for j in sy:
		for i in sx:
			var a := points[j * (sx + 1) + i]
			var b := points[j * (sx + 1) + i + 1]
			var c := points[(j + 1) * (sx + 1) + i + 1]
			var d := points[(j + 1) * (sx + 1) + i]
			var tris: Array = [[a, c, b], [a, d, c]] if (i + j) % 2 == 0 else [[a, d, b], [b, d, c]]
			for tri: Array in tris:
				var mid: Vector3 = (tri[0] + tri[1] + tri[2]) / 3.0
				var land := sums.share(Vector2(mid.x, mid.z), CELL * 1.5)
				sheet.add(tri, SEA_DEEP if land < 0.08 else (SEA_MID if land < 0.35 else SEA_SHALLOW))
	return sheet.arrays()


## Renders the built terrain once from above into a picture of the map's shape.
static func _render(path: String, job: Dictionary, host: Node) -> void:
	var map_size: Vector2 = job["map_size"]
	var viewport := SubViewport.new()
	viewport.own_world_3d = true
	viewport.size = Vector2i(map_size * SCALE)
	viewport.msaa_3d = Viewport.MSAA_4X
	viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	viewport.transparent_bg = false
	var flat := ShaderMaterial.new()
	flat.shader = Shader.new()
	flat.shader.code = FLAT_SHADER
	# The land, kept over the picture's land alone.
	var land_material := ShaderMaterial.new()
	land_material.shader = Shader.new()
	land_material.shader.code = LAND_SHADER
	land_material.set_shader_parameter("land_mask", ImageTexture.create_from_image(job["mask"]))
	land_material.set_shader_parameter("map_size", map_size)
	var terrain := _instance(job["arrays"], land_material)
	viewport.add_child(terrain)
	var sea_floor := _instance(job["floor"], flat)
	viewport.add_child(sea_floor)
	# The sea's faceted sheet over the sea floor.
	var water := _instance(job["sea"], flat)
	viewport.add_child(water)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = SEA_DEEP
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.8, 0.82, 0.86)
	# Enough sun that the large facets read, as the reference's do.
	env.ambient_light_energy = 0.5
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var holder := WorldEnvironment.new()
	holder.environment = env
	viewport.add_child(holder)
	# A low sun from the upper left, as maps are lit, so the facets and mountains read.
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-30.0, -135.0, 0.0)
	sun.light_color = Color(1.0, 0.94, 0.84)
	sun.light_energy = 1.15
	viewport.add_child(sun)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	camera.size = map_size.y
	camera.near = 1.0
	camera.far = 200.0
	viewport.add_child(camera)
	camera.look_at_from_position(Vector3(map_size.x / 2.0, 100.0, map_size.y / 2.0), Vector3(map_size.x / 2.0, 0.0, map_size.y / 2.0), Vector3.FORWARD)
	host.add_child(viewport)
	# Two frames: the chart, then the open sea alone.
	RenderingServer.frame_post_draw.connect(func() -> void:
		var image := viewport.get_texture().get_image()
		DirAccess.make_dir_recursive_absolute(_kept_file(path).get_base_dir())
		image.save_png(_kept_file(path))
		job["map_image"] = image
		terrain.visible = false
		sea_floor.visible = false
		var open_mesh := ArrayMesh.new()
		open_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, job["open_sea"])
		water.mesh = open_mesh
		viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
		RenderingServer.frame_post_draw.connect(func() -> void:
			var sea_image := viewport.get_texture().get_image()
			sea_image.save_png(_kept_file(path, "sea"))
			_seas[path] = _texture(sea_image)
			_done[path] = _texture(job["map_image"])
			_building.erase(path)
			viewport.queue_free(), CONNECT_ONE_SHOT), CONNECT_ONE_SHOT)


static func _instance(arrays: Array, material: Material) -> MeshInstance3D:
	var mesh := ArrayMesh.new()
	if not (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).is_empty():
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	return node

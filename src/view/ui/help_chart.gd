class_name HelpChart
extends RefCounted

## The charts of the ports in the help, and the goods' figures under them (issue #88): what the back of the
## handbook's card had in print for the two charts a new player meets, Østersjøen and the historical one. The
## picture is the game's own chart in the look that is on, with the flag of who holds each port at the start.

const CHARTS := "res://src/data/worlds.json"
const GOODS := "res://src/data/trade_goods.json"
const SIZE := Vector2(584, 438)
## The ports' names in the page's own letters, this much smaller.
const SHARE := 0.72
const ICON := 16.0
## PICONS: the flags of the four nations and the white one of a free port (Chart.PORT_ICONS).
const FIRST_FLAG := 6
const FREE_FLAG := 11
## What the handbook gives is ten years' work of a business. The two tables count otherwise.
const YEARS_OWN_GOODS := 5

static var _charts := {}


## A chart of worlds.json by its id, "world11", or an empty one.
static func of(id: String) -> Dictionary:
	if _charts.is_empty():
		var read: Variant = JSON.parse_string(FileAccess.get_file_as_string(CHARTS))
		for chart: Dictionary in (read as Dictionary).get("maps", []) if read is Dictionary else []:
			_charts[str(chart["id"])] = chart
	return _charts.get(id, {})


## The chart's picture, or null while the low-poly one is being made (LowpolyChart); host carries its render.
static func picture(id: String, host: Node) -> Texture2D:
	var path := str(of(id).get("image", ""))
	return LowpolyChart.texture_for(path, host) if GraphicsOptions.scenes else Style.art(path)


## The ports with their places on a chart of SIZE: {name, spot, icon, at}, at being the name's own place. wide
## gives a name's width.
static func ports(id: String, wide: Callable, line: float) -> Array[Dictionary]:
	var chart := of(id)
	var share := SIZE / Vector2(float(chart["width"]), float(chart["height"]))
	var all: Array[Dictionary] = []
	for entry: Dictionary in chart["ports"]:
		var nation := int(entry["nation"])
		var name := World.port_title(chart, entry)
		var spot := Vector2(float(entry["x"]), float(entry["y"])) * share
		all.append({"name": name, "spot": spot, "icon": FIRST_FLAG + nation if nation < 4 else FREE_FLAG, "at": Rect2(spot, Vector2(float(wide.call(name)), line))})
	# Each name where it covers least of the others and of the flags, and again when all have a place.
	for round in 3:
		for port in all:
			var best := INF
			var size: Vector2 = (port["at"] as Rect2).size
			var chosen: Rect2 = port["at"]
			for place in _places(port["spot"], size):
				var cost := _cover(place, port, all, round > 0) + place.get_area() - place.intersection(Rect2(Vector2.ZERO, SIZE)).get_area()
				if cost < best - 0.01:
					best = cost
					chosen = place
			port["at"] = chosen
	return all


## Around the flag: right, left, over, under, and then the corners.
static func _places(spot: Vector2, size: Vector2) -> Array[Rect2]:
	var out := ICON * 0.5 + 1.0
	var middle := -size * 0.5
	var found: Array[Rect2] = []
	for way: Vector2 in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, -1), Vector2(0, 1), Vector2(1, -0.7), Vector2(1, 0.7), Vector2(-1, -0.7), Vector2(-1, 0.7)]:
		var by := Vector2(way.x * (size.x * 0.5 + out), way.y * (size.y * 0.5 + (out - 2.0 if way.x == 0.0 else 0.0)))
		found.append(Rect2(spot + middle + by, size))
	return found


## What the flag fills of its frame.
static func flag(spot: Vector2) -> Rect2:
	return Rect2(spot - Vector2(5, 7), Vector2(10, 14))


static func _cover(place: Rect2, port: Dictionary, all: Array[Dictionary], named: bool) -> float:
	var covered := 0.0
	for other in all:
		var spot: Vector2 = other["spot"]
		covered += place.intersection(flag(spot)).get_area() * 6.0
		if named and other != port:
			covered += place.grow(1.0).intersection(other["at"]).get_area() * 2.0
	return covered


## A page with its <goods world11> and <trade world11> written out as tables.
static func with_tables(page: String) -> String:
	for mark: Variant in HelpPage.marks(page):
		if mark is Array and mark[0] in ["goods", "trade"]:
			page = page.replace("<%s %s>" % mark, goods(mark[1]) if mark[0] == "goods" else trade(mark[1]))
	return page


## What each port of a chart makes and what it wants, by name, in two halves beside each other.
static func trade(id: String) -> String:
	var chart := of(id)
	var sheet := "goods_x" if chart.has("goods") else "goods"
	var rows: Array = []
	for entry: Dictionary in chart["ports"]:
		var row := "<td>%s" % World.port_title(chart, entry)
		for pair in 2:
			row += "<td><img %s/%d><img %s/%d>" % [sheet, int(entry["goods"][pair * 2]), sheet, int(entry["goods"][pair * 2 + 1])]
		rows.append(row)
	rows.sort_custom(func(a: String, b: String) -> bool: return a.naturalnocasecmp_to(b) < 0)
	var half := ceili(rows.size() / 2.0)
	var head := "<td><td>%s<td>%s" % [GameText.text("MAIN", "Angebot"), GameText.text("MAIN", "Bedarf")]
	var table := "<table>%s<td>%s" % [head, head]
	for row in half:
		table += "<tr>" + rows[row] + ("<td>" + rows[row + half] if row + half < rows.size() else "")
	return table + "</table>"


## The goods of a chart as a table of the help's: what one sells for on the average, what a business makes in
## ten years and what one costs, the cheapest first.
static func goods(id: String) -> String:
	var chart := of(id)
	var own := chart.has("goods")
	var rows: Array = []
	for good: Dictionary in chart["goods"] if own else JSON.parse_string(FileAccess.get_file_as_string(GOODS)):
		var frame := int(good["frame"])
		var name := GameText.name_of("XGOODS1" if own else "GGOODS", "%02d.Ware" % frame, str(good["name"]))
		if own:
			rows.append([int(good["price"]), int(good["output"]) * YEARS_OWN_GOODS, int(good["factory"]), "goods_x/%d" % frame, name])
		else:
			rows.append([int(good["base_price"]), int(good["production_rate"]), int(good["base_build_cost"]), "goods/%d" % frame, name])
	rows.sort()
	var table := "<table><td><td>%s<tdr>%s<tdr>%s<tdr>%s" % ["Goods", "Price", "Made in ten years", "A business costs"].map(GameText.ui)
	for row: Array in rows:
		table += "<tr><td><img %s><td>%s<tdr>%s<tdr>%s<tdr>%s" % [row[3], str(row[4]).left(1).to_upper() + str(row[4]).substr(1), Balance.format_gold(row[0]), row[1], Balance.format_gold(row[2])]
	return table + "</table>"

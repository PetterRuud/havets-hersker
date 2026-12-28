class_name HelpPage
extends RefCounted

## A page of the help laid out as 1.3 lays it (0x10651c, its tables 0x1056cc, a line's end 0x10440c): the
## words in face 5 on lines of 18, the links in face 7, a picture with its top at the line's, which grows to
## hold it, a list 16 in with a small square before each line, a table as wide as what its cells hold. The
## places are from the page's own corner. The marks are OriginalTables.help_page's, and the remake's own three
## for its pages: <img goods/3> a frame of a sheet of symbols, <tdr> a cell written to the right, and
## <chart world11> a chart with its ports (HelpChart).

enum { WORDS, PICTURE, SQUARE, CHART }

const FACE := 5
const LINK_FACE := 7
const LINE := 18.0
const MARGIN := 4.0
const INDENT := 16.0
## Between a table's cells, and what each may be wide less than its share.
const GAP := 8.0
const CELL_LESS := 16.0
const TABLE_IN := 4.0
const SQUARE_AT := 6.0
const SQUARE_SIDE := 7.0
const PICTURES := "res://assets/help/%s.png"
## In "Grafikk: ny" a screen or a board on a page is a shot of the remake's own (tools/help_shots.gd), as large
## as it is in the game and with its words in the player's language (<name>, <name>_en, <name>_sv ...).
const SHOTS := "res://assets/help/shots/%s.png"
## There an icon is the game's own: its sheet, its place there, and how much clear is above and below it in the
## original's picture of it.
const SHEETS := {
	"angriff": ["ui/pcomms", Rect2(192, 0, 24, 24)], "ausguck": ["ui/pcomms", Rect2(216, 0, 24, 24)],
	"iharb1": ["ui/pcomms", Rect2(0, 24, 24, 24)], "iharb2": ["ui/pcomms", Rect2(144, 0, 24, 24)],
	"mission": ["ui/pcomms", Rect2(168, 28, 24, 16)], "spielein": ["ui/pcomms", Rect2(120, 0, 24, 24)],
	"startm": ["ui/pcomms", Rect2(0, 0, 24, 24)], "vp": ["ui/pcomms", Rect2(24, 0, 24, 24)],
	"bv": ["ui/gcomms", Rect2(0, 0, 24, 24)], "pv": ["ui/gcomms", Rect2(24, 0, 24, 24)],
	"mv": ["ui/gcomms", Rect2(48, 0, 24, 24)], "hafen3": ["ui/gcomms", Rect2(120, 0, 24, 24)],
	"exit": ["ui/controls", Rect2(238, 0, 34, 29)], "pagedown": ["ui/controls", Rect2(136, 0, 34, 27)],
	"pageup": ["ui/controls", Rect2(102, 0, 34, 28)], "w_suchen": ["ui/controls", Rect2(272, 0, 34, 27)],
	"pf_links": ["ui/controls", Rect2(312, 3, 24, 24)], "pf_recht": ["ui/controls", Rect2(346, 3, 24, 24)],
	"pf_oben": ["ui/controls", Rect2(175, 4, 24, 24)], "pf_unten": ["ui/controls", Rect2(210, 4, 24, 24)],
	"root": ["ui/controls", Rect2(6, 2, 24, 24)], "vo_seite": ["ui/controls", Rect2(39, 3, 24, 24)],
	"suchen": ["ui/controls", Rect2(74, 2, 24, 24)],
	"auswahl": ["battle/menu", Rect2(0, 0, 24, 24)], "ankern": ["battle/menu", Rect2(24, 0, 24, 24)],
	"bewach": ["battle/menu", Rect2(48, 0, 24, 24)], "route": ["battle/menu", Rect2(72, 0, 24, 24)],
	"routepl": ["battle/menu", Rect2(96, 0, 24, 24)], "entern": ["battle/menu", Rect2(144, 0, 24, 24)],
	"ramm": ["battle/menu", Rect2(168, 0, 24, 24)], "info": ["battle/menu", Rect2(192, 0, 24, 24)],
	"flucht": ["battle/menu", Rect2(216, 0, 24, 24)],
	"change": ["kontor/tcomms", Rect2(0, 0, 24, 24)], "sink": ["kontor/tcomms", Rect2(24, 0, 24, 24)],
	"ueber1": ["kontor/tcomms", Rect2(48, 0, 24, 24)],
	"flag_eng": ["ui/flags", Rect2(0, 0, 48, 32)], "flag_fra": ["ui/flags", Rect2(48, 0, 48, 32)],
	"flag_spa": ["ui/flags", Rect2(96, 0, 48, 32)], "flag_por": ["ui/flags", Rect2(144, 0, 48, 32)],
	"peace": ["treaty/icons", Rect2(96, 0, 48, 32), 8], "handel": ["treaty/icons", Rect2(240, 0, 48, 32), 8],
	"koop": ["treaty/icons", Rect2(384, 0, 48, 32), 8],
}

## What stands on the page, in the order it is read: {kind, at: Rect2, link: its place in links or -1},
## words with their text and what they end with before the next ones (" ", or "\n" where a line was broken
## off), and how small they are where they are not of the page's size (share), a picture with its name, a chart
## with its name and its ports' flags (spots: [where, which]).
var items: Array[Dictionary] = []
## "hdm005" or "hdm010#Spielziel", in lower case.
var links := PackedStringArray()
## An anchor's name -> how far down it is.
var names := {}
var height := 0.0

var _font: Font
var _px := 0
var _space := 0.0


## How far along and down the writing is; the line's height, what it began with, and whether it is centred.
class Pen:
	var x := 0.0
	var y := 0.0
	var right := 0.0
	var margin := 0.0
	var line := LINE
	var first := 0
	var centred := false
	var items: Array[Dictionary] = []
	var names := {}


func _init(page: String, width: float) -> void:
	var face := GFont.numbered(FACE)
	_font = face.font
	_px = face.px
	_space = _wide(" ")
	var pen := Pen.new()
	pen.margin = MARGIN
	pen.right = width - 2 * MARGIN
	_write(marks(page), pen)
	items = pen.items
	names = pen.names
	for item in items:
		height = maxf(height, (item["at"] as Rect2).end.y)


## A page's words and marks one by one: "text", or ["a", "hdm005"] for <a hdm005>. A line's end is <br>.
static func marks(page: String) -> Array:
	var found: Array = []
	page = page.replace("\n", "<br>")
	var at := 0
	while at < page.length():
		var open := page.find("<", at)
		if open < 0:
			found.append(page.substr(at))
			break
		if open > at:
			found.append(page.substr(at, open - at))
		var close := page.find(">", open)
		found.append(Array(page.substr(open + 1, close - open - 1).split(" ")))
		at = close + 1
	return found


## A picture of the pages by its name.
static func picture(name: String) -> Texture2D:
	if "/" in name:
		var frame := int(name.get_slice("/", 1))
		var sheet := name.get_slice("/", 0)
		match sheet:
			"gcomms":
				return Style.gcomms_icon(frame)
			"pcomms":
				return Style.pcomms_icon(frame)
			"goods", "goods_x":
				return Style.sheet_region("res://assets/ui/%s.png" % sheet, frame, Style.GOOD_FRAME, 10)
	if GraphicsOptions.scenes:
		if SHEETS.has(name):
			return _of_sheet(SHEETS[name])
		# The original has the same rope twice.
		if name == "rulertop":
			name = "ruler"
		var said := SHOTS % ("%s_%s" % [name, GameText.language])
		if GameText.language != GameText.LOCALE and Style.redrawn(said):
			return Style.art(said)
		if Style.redrawn(SHOTS % name):
			return Style.art(SHOTS % name)
	return Style.art(GameText.own(PICTURES % name))


static func _of_sheet(row: Array) -> Texture2D:
	var icon := AtlasTexture.new()
	icon.atlas = Style.art("res://assets/%s.png" % row[0])
	icon.region = row[1]
	if row.size() > 2:
		icon.margin = Rect2(0, row[2], 0, 2 * row[2])
	return icon


func link_at(point: Vector2) -> int:
	for item in items:
		if int(item["link"]) >= 0 and (item["at"] as Rect2).has_point(point):
			return item["link"]
	return -1


## Where a link's first word is.
func link_place(link: int) -> Rect2:
	for item in items:
		if int(item["link"]) == link:
			return item["at"]
	return Rect2()


## Each place the words stand on the page, whatever their capitals, as the pieces to light, one for each
## line they run over: {item, from, length}. The original looks in the file and lights the word the hit is
## in (0xbfa80, 0xbeef0).
func find(words: String) -> Array:
	var text := ""
	var starts := PackedInt32Array()
	var held := PackedInt32Array()
	for index in items.size():
		if int(items[index]["kind"]) == WORDS:
			starts.append(text.length())
			held.append(index)
			text += str(items[index]["text"]) + str(items[index]["end"])
	var hits: Array = []
	var at := text.findn(words)
	while words != "" and at >= 0:
		var pieces: Array = []
		for place in starts.size():
			var from := maxi(at - starts[place], 0)
			var to := mini(at + words.length() - starts[place], str(items[held[place]]["text"]).length())
			if from < to:
				pieces.append({"item": held[place], "from": from, "length": to - from})
		hits.append(pieces)
		at = text.findn(words, at + words.length())
	return hits


func _wide(text: String) -> float:
	return _font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, _px).x


func _write(page: Array, pen: Pen) -> void:
	var link := -1
	var lists: Array[int] = []
	var number := 0
	var at := 0
	while at < page.size():
		var mark: Variant = page[at]
		at += 1
		if mark is String:
			_words(mark, link, pen)
			continue
		match mark[0]:
			"br":
				_line(pen)
			"c":
				pen.centred = true
			"/c":
				if pen.centred:
					_end_line(pen)
				pen.centred = false
			"ul", "ol":
				_end_line(pen)
				_line(pen)
				lists.append(number)
				number = 1 if mark[0] == "ol" else 0
				pen.margin += INDENT
				pen.right -= INDENT
			"/ul", "/ol":
				_end_line(pen)
				_line(pen)
				if not lists.is_empty():
					number = lists.pop_back()
					pen.margin -= INDENT
					pen.right += INDENT
			"li":
				_end_line(pen)
				number = _item(number, pen)
			"a":
				links.append(mark[1])
				link = links.size() - 1
			"/a":
				link = -1
			"at":
				pen.names[mark[1]] = pen.y
			"img":
				_picture(mark[1], link, pen)
			"chart":
				_end_line(pen)
				_chart(mark[1], pen)
			"table":
				var end := at
				while end < page.size() and not (page[end] is Array and page[end][0] == "/table"):
					end += 1
				_line(pen)
				_table(page.slice(at, end), pen)
				at = end + 1
	_line(pen)


func _words(text: String, link: int, pen: Pen) -> void:
	var at := 0
	while at < text.length():
		var from := at
		while at < text.length() and text[at] == " ":
			at += 1
		if at > from and pen.x > 0.0:
			pen.x += _space
		from = at
		while at < text.length() and text[at] != " ":
			at += 1
		if at > from:
			_word(text.substr(from, at - from), link, pen)


## A word goes on with the ones before it on its line, so a line is drawn at one go. The pen goes by the
## whole of them: Godot rounds each measure up, and word by word that is a space too much in a line.
func _word(word: String, link: int, pen: Pen) -> void:
	var last: Dictionary = pen.items.back() if pen.items.size() > pen.first else {}
	if not last.is_empty() and last["kind"] == WORDS and last["link"] == link:
		var end := (last["at"] as Rect2).end.x
		var said := str(last["text"]) + (" " if pen.x > end else "") + word
		var from := (last["at"] as Rect2).position.x
		if from + _wide(said) <= pen.right:
			last["text"] = said
			last["at"] = Rect2(from, pen.y, _wide(said), LINE)
			pen.x = (last["at"] as Rect2).end.x
			return
	var wide := _wide(word)
	if pen.x > 0.0 and pen.x + wide > pen.right:
		_line(pen, " ")
	elif not last.is_empty() and last["kind"] == WORDS:
		last["end"] = " " if pen.x > (last["at"] as Rect2).end.x else ""
	pen.items.append({"kind": WORDS, "at": Rect2(pen.x, pen.y, wide, LINE), "link": link, "text": word, "end": "\n"})
	pen.x += wide


func _picture(name: String, link: int, pen: Pen) -> void:
	var shown := picture(name)
	if shown == null:
		return
	var size := shown.get_size()
	if pen.x > 0.0 and pen.x + size.x > pen.right:
		_line(pen)
	pen.items.append({"kind": PICTURE, "at": Rect2(Vector2(pen.x, pen.y), size), "link": link, "name": name})
	if pen.line < size.y:
		pen.line = size.y + 1.0
	pen.x += size.x + _space


## The names are words of the page, so that the search finds a port on its chart.
func _chart(name: String, pen: Pen) -> void:
	if HelpChart.of(name).is_empty():
		return
	var spots: Array = []
	pen.items.append({"kind": CHART, "at": Rect2(Vector2(0, pen.y), HelpChart.SIZE), "link": -1, "name": name, "spots": spots})
	for port in HelpChart.ports(name, func(said: String) -> float: return _wide(said) * HelpChart.SHARE, LINE * HelpChart.SHARE):
		var at: Rect2 = port["at"]
		spots.append([port["spot"], port["icon"]])
		pen.items.append({"kind": WORDS, "at": Rect2(at.position + Vector2(0, pen.y), at.size), "link": -1, "text": port["name"], "end": "\n", "share": HelpChart.SHARE})
	pen.line = HelpChart.SIZE.y + 1.0
	_line(pen)


## 0x10768c: the square, or the number, stands in the room the list is moved in by.
func _item(number: int, pen: Pen) -> int:
	if number == 0:
		pen.items.append({"kind": SQUARE, "at": Rect2(SQUARE_AT - INDENT, pen.y + (pen.line - 6.0) * 0.5, SQUARE_SIDE, SQUARE_SIDE), "link": -1})
		return 0
	var text := "%d." % number
	var wide := _wide(text)
	pen.items.append({"kind": WORDS, "at": Rect2(12.0 - INDENT - minf(wide, 12.0), pen.y, wide, LINE), "link": -1, "text": text, "end": " "})
	return number + 1


## The columns are as wide as the widest thing in each, not as their share of the page. The remake's own: one
## that a wide picture beside it would push over the page's edge is narrower, where the original's window cuts
## its last letters off.
func _table(page: Array, pen: Pen) -> void:
	var rows: Array = []
	var columns := 1
	var to_right: Array[Vector2i] = []
	for mark: Variant in page:
		if mark is Array and mark[0] == "tr":
			rows.append([])
		elif mark is Array and mark[0] in ["td", "tdr"]:
			if rows.is_empty():
				rows.append([])
			if mark[0] == "tdr":
				to_right.append(Vector2i((rows.back() as Array).size(), rows.size() - 1))
			(rows.back() as Array).append([])
			columns = maxi(columns, (rows.back() as Array).size())
		elif not rows.is_empty() and not (rows.back() as Array).is_empty():
			(rows.back().back() as Array).append(mark)
	var share := (pen.right + MARGIN * 2) / columns - CELL_LESS
	var heights := PackedFloat32Array()
	heights.resize(rows.size())
	# The cells column by column: [where it begins, a pen for each row].
	var laid: Array = []
	var x := GAP
	for column in columns:
		var wide := 0.0
		var pens: Array[Pen] = []
		for row in rows.size():
			var cell := Pen.new()
			cell.right = minf(share, pen.right - MARGIN - TABLE_IN - x)
			if column < (rows[row] as Array).size():
				_write(rows[row][column], cell)
			for item in cell.items:
				wide = maxf(wide, (item["at"] as Rect2).end.x)
				heights[row] = maxf(heights[row], (item["at"] as Rect2).end.y)
			pens.append(cell)
		for row in rows.size():
			if Vector2i(column, row) in to_right:
				_to_right(pens[row], wide)
		laid.append([x, pens])
		x += wide + GAP
	var y := GAP
	var bottom := 0.0
	for row in rows.size():
		for column in columns:
			var cell: Pen = laid[column][1][row]
			for item in cell.items:
				var at: Rect2 = item["at"]
				at.position += Vector2(pen.x + float(laid[column][0]) + TABLE_IN, pen.y + y)
				item["at"] = at
				bottom = maxf(bottom, at.end.y - pen.y)
				pen.items.append(item)
			for name: String in cell.names:
				pen.names[name] = pen.y + y + float(cell.names[name])
		y += heights[row] + GAP
	pen.y += bottom
	_line(pen)


## Each line of a cell to the cell's right side.
func _to_right(cell: Pen, wide: float) -> void:
	var ends := {}
	for item in cell.items:
		var at: Rect2 = item["at"]
		ends[at.position.y] = maxf(float(ends.get(at.position.y, 0.0)), at.end.x)
	for item in cell.items:
		var at: Rect2 = item["at"]
		item["at"] = Rect2(at.position + Vector2(wide - float(ends[at.position.y]), 0), at.size)


func _end_line(pen: Pen) -> void:
	if pen.x > 0.0:
		_line(pen)


## 0x10440c: what stands on the line goes to its place, and the pen to the next.
func _line(pen: Pen, end := "\n") -> void:
	var shift := pen.margin
	if pen.centred and pen.items.size() > pen.first:
		var from := INF
		var to := 0.0
		for index in range(pen.first, pen.items.size()):
			from = minf(from, (pen.items[index]["at"] as Rect2).position.x)
			to = maxf(to, (pen.items[index]["at"] as Rect2).end.x)
		if to - from < pen.right:
			shift += floorf((pen.right - (to - from)) * 0.5) - from
	for index in range(pen.first, pen.items.size()):
		var at: Rect2 = pen.items[index]["at"]
		pen.items[index]["at"] = Rect2(at.position + Vector2(shift, 0), at.size)
	if pen.items.size() > pen.first and pen.items.back()["kind"] == WORDS:
		pen.items.back()["end"] = end
	pen.first = pen.items.size()
	pen.x = 0.0
	pen.y += pen.line
	pen.line = LINE

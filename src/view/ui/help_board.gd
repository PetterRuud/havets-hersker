class_name HelpBoard
extends Control

## The original's own help on F1 (1.3's reader 0xbd500, opened by 0xbd080 with a place's name): OBACK with a
## window of 600 x 410 on the page, and OCONTRL's symbols on the plank under it. The pages are the player's
## own copy's (OriginalTables.HELP), the places too: each screen and each widget with a hint has its page
## (ONLINE.INI). It stops the game, as the original's loop does, and lies over whatever screen it was
## opened on. Only the search box clicks (0x9d900's four calls are all in 0xbfd80).
##
## After the original's pages come the remake's own (OWN, issue #88): a quick introduction, some advice, and
## the ports of the two charts the handbook's card had in print.

signal closed

const SIZE := Vector2(640, 480)
const WINDOW := Rect2(20, 30, 600, 410)
const BAR_AT := Vector2(0, 440)
## The page the help begins with, and what a place without one opens (0xbf100).
const FIRST := "hdm000"
const DEFAULT := "Default"
## The pages by language: the copy's, and the remake's English.
const ENGLISH := "res://src/data/text/help_en.json"
## The remake's own pages: their order after the copy's, and by language the pages, and what is said about them
## under the heading of some of the copy's ("lead").
const OWN := "res://src/data/text/help_own.json"
## The page that is followed step by step: the help opens where it was left as long as it was left here.
const FOLLOWED := "quickstart"
## The place whose page that is: the first help's word about it on the start menu.
const OWN_PLACES := {"Introduction": FOLLOWED}
## 0xbd500's steps: the arrows', a page's, and the room over an anchor and under the last line.
const STEP := 10.0
const LEAF := 370.0
const OVER := 10.0
const UNDER := 40.0
const WHEEL := 54.0
## How long an arrow is held before it goes on, and then how often.
const HOLD := 0.4
const AGAIN := 0.03
## 0xbeb70: as many pages as Backspace goes back over.
const HISTORY := 32

## The symbols (0xbe470) by OCONTRL's frame, with their x; y is 441.
enum { TO_FIRST, BACK, SEARCH, LEAF_UP, LEAF_DOWN, UP, DOWN, EXIT, GO_ON, BEFORE, AFTER }
const SYMBOLS_X := [142, 168, 215, 467, 441, 540, 514, 65, 241, 366, 389]
## Their hints' names in MAIN.TXT's [MOUSE] (0xbe470).
const HINTS := ["OnlineFirst", "OnlineLastPage", "OnlineSearch", "OnlinePageUp", "OnlinePageDown", "OnlineUp", "OnlineDown", "OnlineExit", "OnlineGoOn",
	"OnlineReward", "OnlineForward"]
const SYMBOL := Vector2(34, 39)
const SYMBOL_Y := 441.0
## The pictures of a frame overlap their neighbours'; the mouse has the middle of it.
const TOUCH := Rect2(4, 2, 26, 34)

## The search box (0xbf2b0): the question's parchment in the middle, the words, the field, the tick.
const BOX := Rect2(184, 171, 271, 137)
const ASK := Rect2(37, 18, 200, 54)
const FIELD := Rect2(37, 60, 196, 20)
const TICK_AT := Vector2(202, 87)
const WORDS_MAX := 30
## 0xc0080: a line in face 2 in the middle of the same parchment.
const SAID := Rect2(10, 56, 251, 24)

static var _books := {}

var page_name := ""
var page: HelpPage
var scroll := 0.0
## The link under the mouse, or the one Tab came to.
var link := -1
var words := ""
## The hit lit on the page, HelpPage.find's pieces, and which of the page's it is.
var hit: Array = []

var _hit_at := -1
var _hits := 0
var _searched_from := ""
var _back: Array[Dictionary] = []
var _over := -1
var _held := 0.0
var _window: Control
var _box: TextureRect
var _ask: Label
var _field: LineEdit
var _tick: TextureButton
var _said: Label
var _strips: SideStrips
## Where the followed page was left, or -1.
var _left_at := -1.0
var _chart_waits := false


func _init() -> void:
	size = SIZE
	process_mode = Node.PROCESS_MODE_ALWAYS
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	_window = Control.new()
	_window.position = WINDOW.position
	_window.size = WINDOW.size
	_window.clip_contents = true
	_window.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_window.draw.connect(_draw_page)
	add_child(_window)
	_box = TextureRect.new()
	_box.position = BOX.position
	_box.size = BOX.size
	_box.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_box.mouse_filter = Control.MOUSE_FILTER_STOP
	_box.visible = false
	add_child(_box)
	_ask = _line(ASK, 0)
	_ask.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_said = _line(SAID, 2)
	_said.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_field = LineEdit.new()
	_field.position = FIELD.position
	_field.size = FIELD.size
	_field.max_length = WORDS_MAX
	_field.add_theme_stylebox_override("normal", StyleBoxEmpty.new())
	_field.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	var face := GFont.numbered(1)
	_field.add_theme_font_override("font", face.font)
	_field.add_theme_font_size_override("font_size", face.px)
	_field.add_theme_color_override("font_color", Color.WHITE)
	_field.add_theme_color_override("caret_color", Style.INK)
	_field.context_menu_enabled = false
	_field.text_submitted.connect(func(_text: String) -> void: _take_words())
	_box.add_child(_field)
	_tick = TextureButton.new()
	_tick.position = TICK_AT
	_tick.size = Vector2(24, 24)
	_tick.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_tick.focus_mode = Control.FOCUS_NONE
	_tick.pressed.connect(_take_words)
	_box.add_child(_tick)


func _line(place: Rect2, face: int) -> Label:
	var label := Label.new()
	label.position = place.position
	label.size = place.size
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(label, face)
	_box.add_child(label)
	return label


## The pages in the language of the game, and in the copy's own those it lacks.
static func book() -> Dictionary:
	if not _books.has(GameText.language):
		var read := func(path: String) -> Dictionary:
			var table: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
			return table if table is Dictionary else {}
		var made: Dictionary = read.call(OriginalTables.HELP_IN % GameText.language)
		if made.is_empty():
			made = read.call(OriginalTables.HELP)
		if GameText.language == "en" and not made.is_empty():
			(made["pages"] as Dictionary).merge(read.call(ENGLISH)["pages"], true)
		if not made.is_empty():
			_add_own(made, read.call(OWN))
		_books[GameText.language] = made
	return _books[GameText.language]


static func _add_own(made: Dictionary, own: Dictionary) -> void:
	var said: Dictionary = own[GameText.language]
	var pages: Dictionary = made["pages"]
	for name: String in own["order"]:
		pages[name] = HelpChart.with_tables(str(said["pages"][name]))
	(made["order"] as Array).append_array(own["order"])
	(made["places"] as Dictionary).merge(OWN_PLACES)
	for name: String in said["lead"]:
		# The heading ends at the first empty line.
		var page := str(pages.get(name, ""))
		var at := page.find("\n\n")
		if at >= 0:
			pages[name] = page.insert(at + 2, str(said["lead"][name]) + "\n\n")


## Whether there is a page to open. A pack made before the help was read has none.
static func ready_to_read() -> bool:
	return (book().get("pages", {}) as Dictionary).has(FIRST)


## A place's page, "hdm038#festungstafel", or "" when the original gives it none.
static func page_of(place: String) -> String:
	return str((book().get("places", {}) as Dictionary).get(place, ""))


func open(place: String) -> void:
	if visible or not ready_to_read():
		return
	_back.clear()
	words = ""
	hit = []
	_over = -1
	tooltip_text = ""
	_box.visible = false
	page_name = ""
	var to := page_of(place)
	_place_in_window()
	visible = true
	get_tree().paused = true
	if _left_at >= 0.0:
		go(FOLLOWED)
		_move(_left_at)
		return
	go(to if to != "" else page_of(DEFAULT))


func close() -> void:
	if not visible:
		return
	_left_at = scroll if page_name == FOLLOWED else -1.0
	visible = false
	page = null
	get_tree().paused = false
	closed.emit()


func _place_in_window() -> void:
	var room := get_viewport().get_visible_rect().size
	var fit := minf(room.x / SIZE.x, room.y / SIZE.y)
	scale = Vector2(fit, fit)
	position = (room - SIZE * fit) * 0.5


## Opens a page at its top or at an anchor (0xbe2c0). The one it comes from is remembered.
func go(to: String, remember := true) -> void:
	var name := to.get_slice("#", 0)
	if name == "":
		name = page_name
	if not (book()["pages"] as Dictionary).has(name):
		return
	if remember and page_name != "":
		_back.append({"page": page_name, "scroll": scroll})
		if _back.size() > HISTORY:
			_back.pop_front()
	if name != page_name:
		page = HelpPage.new(str(book()["pages"][name]), WINDOW.size.x)
		page_name = name
	hit = []
	link = -1
	scroll = 0.0
	if "#" in to:
		scroll = clampf(float(page.names.get(to.get_slice("#", 1), 0.0)) - OVER, 0.0, _lowest())
	_redraw()


func _lowest() -> float:
	return maxf(0.0, page.height - WINDOW.size.y + UNDER)


func _go_back() -> void:
	if _back.is_empty():
		return
	var last: Dictionary = _back.pop_back()
	go(str(last["page"]), false)
	scroll = float(last["scroll"])
	_redraw()


## The page before or after in the book's order, or "" where there is none. The order begins after the
## chapters with the lists, which only links lead to (0xc0300).
func _beside(way: int) -> String:
	var order: Array = book()["order"]
	var at := order.find(page_name) + way
	var apart: Array = book()["apart"]
	if order.find(page_name) < 0 or at < 0 or at >= order.size() or (at >= int(apart[0]) and at <= int(apart[1])):
		return ""
	return order[at]


func _move(by: float) -> void:
	scroll = clampf(scroll + by, 0.0, _lowest())
	_redraw()


## 0xbe690.
func _live(symbol: int) -> bool:
	match symbol:
		BACK:
			return not _back.is_empty()
		GO_ON:
			return words != ""
		LEAF_UP, UP:
			return scroll > 0.0
		LEAF_DOWN, DOWN:
			return scroll < _lowest()
		BEFORE:
			return _beside(-1) != ""
		AFTER:
			return _beside(1) != ""
	return true


func _press(symbol: int) -> void:
	if not _live(symbol):
		return
	match symbol:
		TO_FIRST:
			_to_first()
		BACK:
			_go_back()
		SEARCH:
			_ask_words()
		LEAF_UP:
			_move(-LEAF)
		LEAF_DOWN:
			_move(LEAF)
		UP:
			_move(-STEP)
		DOWN:
			_move(STEP)
		EXIT:
			close()
		GO_ON:
			_search()
		BEFORE:
			go(_beside(-1))
		AFTER:
			go(_beside(1))


## The first page forgets the way there (0xbd9b2, 0xbe8a5).
func _to_first() -> void:
	_back.clear()
	page_name = ""
	go(page_of(DEFAULT))


# --- The search (0xbf2b0, 0xbf740, 0xbfa80) -------------------------------------------------------

func _ask_words() -> void:
	_show_box(true)
	_ask.text = GameText.text("ONLINE", "enter search word")
	_field.text = words
	_field.caret_column = words.length()
	_field.grab_focus()


func _take_words() -> void:
	Voices.ui()
	_box.visible = false
	_field.release_focus()
	if _field.text.strip_edges() == "":
		return
	words = _field.text.strip_edges()
	hit = []
	_hits = 0
	_searched_from = page_name
	_search()


## The next place the words stand, from the hit lit on, page after page in the book's order and around to
## the page the search began on.
func _search() -> void:
	var order: Array = book()["order"]
	var from := maxi(order.find(page_name), 0)
	if hit.is_empty():
		_hit_at = -1
	var found := page.find(words)
	if _hit_at + 1 < found.size():
		_light(found, _hit_at + 1)
		return
	for step in range(1, order.size() + 1):
		var name: String = order[(from + step) % order.size()]
		if name == _searched_from:
			break
		if str(book()["pages"][name]).findn(words.get_slice(" ", 0)) < 0:
			continue
		var there := HelpPage.new(str(book()["pages"][name]), WINDOW.size.x).find(words)
		if not there.is_empty():
			go(name)
			_light(there, 0)
			return
	_say(GameText.text("ONLINE", "nothing found" if _hits == 0 else "End of all files"))
	_hits = 0
	hit = []
	if page_name != _searched_from:
		go(_searched_from)
	_redraw()


func _light(found: Array, which: int) -> void:
	hit = found[which]
	_hit_at = which
	_hits += 1
	var at: Rect2 = page.items[int(hit[0]["item"])]["at"]
	if at.position.y < scroll or at.end.y > scroll + WINDOW.size.y - UNDER:
		scroll = clampf(at.position.y - WINDOW.size.y * 0.3, 0.0, _lowest())
	_redraw()


func _say(line: String) -> void:
	_show_box(false)
	_said.text = line


func _show_box(asking: bool) -> void:
	_box.texture = Style.art("res://assets/dialogs/question.png")
	_tick.texture_normal = Style.gcomms_icon(6, false)
	_tick.texture_hover = Style.gcomms_icon(6, true)
	_ask.visible = asking
	_field.visible = asking
	_tick.visible = asking
	_said.visible = not asking
	_box.visible = true


# --- Keys and the mouse ---------------------------------------------------------------------------

## The whole window is the help's while it is up.
func _has_point(_point: Vector2) -> bool:
	return true


func _input(event: InputEvent) -> void:
	if not visible or not (event is InputEventKey) or not event.is_pressed():
		return
	if _box.visible:
		_box_key(event)
		return
	get_viewport().set_input_as_handled()
	match (event as InputEventKey).keycode:
		KEY_ESCAPE:
			_press(EXIT)
		KEY_F1:
			_press(TO_FIRST)
		KEY_F3:
			_press(SEARCH)
		KEY_F4:
			_press(GO_ON)
		KEY_BACKSPACE:
			_press(BACK)
		KEY_LEFT:
			_press(BEFORE)
		KEY_RIGHT:
			_press(AFTER)
		KEY_UP:
			_move(-STEP)
		KEY_DOWN:
			_move(STEP)
		KEY_PAGEUP:
			_move(-LEAF)
		KEY_PAGEDOWN:
			_move(LEAF)
		KEY_TAB:
			_next_link(-1 if (event as InputEventKey).shift_pressed else 1)
		KEY_ENTER, KEY_KP_ENTER:
			_follow(link)


func _box_key(event: InputEventKey) -> void:
	if event.keycode == KEY_ESCAPE or (_said.visible and event.keycode in [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]):
		if not _said.visible:
			Voices.ui()
		_box.visible = false
		_field.release_focus()
		get_viewport().set_input_as_handled()
	elif _said.visible:
		get_viewport().set_input_as_handled()


## Tab goes from link to link, those on the screen first, and the page follows.
func _next_link(way: int) -> void:
	if page.links.is_empty():
		return
	var to := link + way
	if link < 0:
		for index in page.links.size():
			if page.link_place(index).position.y >= scroll:
				to = index
				break
	link = posmod(to, page.links.size())
	var at := page.link_place(link)
	if at.position.y < scroll or at.end.y > scroll + WINDOW.size.y - UNDER:
		scroll = clampf(at.position.y - OVER, 0.0, _lowest())
	_redraw()


func _follow(which: int) -> void:
	if which >= 0:
		go(page.links[which])


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var over := _symbol_at(event.position)
		var at := page.link_at(event.position - WINDOW.position + Vector2(0, scroll)) if WINDOW.has_point(event.position) and not _box.visible else -1
		if over != _over or (at != link and (at >= 0 or event.relative != Vector2.ZERO)):
			_over = over
			link = at
			tooltip_text = GameText.text("MOUSE", HINTS[over]) if over >= 0 else ""
			_redraw()
		return
	if not (event is InputEventMouseButton) or not event.pressed:
		return
	accept_event()
	if _box.visible:
		# A click beside the words takes them, as Return does (0xbfe14).
		if _said.visible:
			_box.visible = false
		elif event.button_index == MOUSE_BUTTON_LEFT:
			_take_words()
		return
	match (event as InputEventMouseButton).button_index:
		MOUSE_BUTTON_RIGHT:
			_press(BACK)
		MOUSE_BUTTON_WHEEL_UP:
			_move(-WHEEL)
		MOUSE_BUTTON_WHEEL_DOWN:
			_move(WHEEL)
		MOUSE_BUTTON_LEFT:
			var symbol := _symbol_at(event.position)
			if symbol >= 0:
				_held = HOLD
				_press(symbol)
			elif WINDOW.has_point(event.position):
				_follow(page.link_at(event.position - WINDOW.position + Vector2(0, scroll)))


## The arrows go on while the button is held on them.
func _process(delta: float) -> void:
	if _chart_waits and visible:
		_window.queue_redraw()
	if not visible or _box.visible or not (_over in [UP, DOWN]) or not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		return
	_held -= delta
	while _held <= 0.0:
		_held += AGAIN
		_move(-STEP if _over == UP else STEP)


static func _symbol_place(symbol: int) -> Vector2:
	return Vector2(SYMBOLS_X[symbol] + 1, SYMBOL_Y)


func _symbol_at(point: Vector2) -> int:
	for symbol in SYMBOLS_X.size():
		if _live(symbol) and Rect2(_symbol_place(symbol) + TOUCH.position, TOUCH.size).has_point(point):
			return symbol
	return -1


# --- Drawing --------------------------------------------------------------------------------------

func _redraw() -> void:
	queue_redraw()
	_window.queue_redraw()


func _draw() -> void:
	if page == null:
		return
	var back := Style.art("res://assets/help/back.png")
	if back == null:
		return
	if _strips == null:
		_strips = SideStrips.behind(self, true)
	if _strips != null:
		_strips.show_picture(back, Rect2(Vector2.ZERO, SIZE))
	draw_texture_rect(back, Rect2(Vector2.ZERO, SIZE), false)
	var bar := Style.art("res://assets/help/bar.png")
	draw_texture_rect(bar, Rect2(BAR_AT, bar.get_size()), false)
	for symbol in SYMBOLS_X.size():
		if _live(symbol):
			draw_texture(Style.control_icon(symbol, symbol == _over), _symbol_place(symbol))


func _draw_page() -> void:
	if page == null:
		return
	for index in page.items.size():
		var item := page.items[index]
		var at: Rect2 = item["at"]
		at.position.y -= scroll
		if at.end.y < 0.0 or at.position.y > WINDOW.size.y:
			continue
		match int(item["kind"]):
			HelpPage.PICTURE:
				_window.draw_texture_rect(HelpPage.picture(item["name"]), at, false)
			HelpPage.CHART:
				_draw_chart(item, at)
			HelpPage.SQUARE:
				_draw_square(at)
			HelpPage.WORDS:
				_draw_words(index, item, at)


func _draw_words(index: int, item: Dictionary, at: Rect2) -> void:
	var face := GFont.numbered(HelpPage.LINK_FACE if int(item["link"]) >= 0 else HelpPage.FACE)
	var text := str(item["text"])
	var share := float(item.get("share", 1.0))
	if share != 1.0:
		_window.draw_set_transform(at.position, 0.0, Vector2(share, share))
		at.position = Vector2.ZERO
	var base := at.position + Vector2(0, face.font.get_ascent(face.px))
	_window.draw_string(face.font, base, text, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px)
	# The remake's own: the link the mouse or Tab is on is underlined, where the original has it in the
	# colour of the others (0x173e24, red, which 0xbee40 gives the links' face too).
	if int(item["link"]) >= 0 and int(item["link"]) == link:
		_window.draw_rect(Rect2(at.position + Vector2(0, HelpPage.LINE - 2.0), Vector2(at.size.x, 1.0)), Color(LINK_LINE))
	for piece: Dictionary in hit:
		if int(piece["item"]) == index:
			var lit := GFont.numbered(LIT_FACE)
			var before := face.font.get_string_size(text.left(int(piece["from"])), HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x
			_window.draw_string(lit.font, base + Vector2(before, 0), text.substr(int(piece["from"]), int(piece["length"])), HORIZONTAL_ALIGNMENT_LEFT, -1, lit.px)
	if share != 1.0:
		_window.draw_set_transform(Vector2.ZERO)


## The chart, and the flag of each port's nation on it. The low-poly one may still be in the making
## (LowpolyChart), and is asked for again until it is there.
func _draw_chart(item: Dictionary, at: Rect2) -> void:
	var chart := HelpChart.picture(item["name"], self)
	_chart_waits = chart == null
	_window.draw_rect(at, Color(CHART_SEA))
	if chart != null:
		_window.draw_texture_rect(chart, at, false)
	_window.draw_rect(at, Color(CHART_EDGE), false, 1.0)
	var icons := Style.art("res://assets/map/picons.png")
	var side := HelpChart.ICON
	for spot: Array in item["spots"]:
		_window.draw_texture_rect_region(icons, Rect2(at.position + (spot[0] as Vector2) - Vector2(side, side) * 0.5, Vector2(side, side)), Rect2(int(spot[1]) * side, 0, side, side))


const LINK_LINE := "5a2a10"
const CHART_SEA := "3f5f86"
const CHART_EDGE := "2a1a0c"
const LIT_FACE := 1


## Two light sides and two dark ones (0x1648a0, 0x1648a4).
func _draw_square(at: Rect2) -> void:
	var light := Color8(0xe0, 0xe0, 0xe0)
	var dark := Color8(0x40, 0x40, 0x40)
	var end := at.position + at.size - Vector2.ONE
	_window.draw_rect(Rect2(at.position, Vector2(at.size.x, 1)), light)
	_window.draw_rect(Rect2(at.position, Vector2(1, at.size.y)), light)
	_window.draw_rect(Rect2(Vector2(end.x, at.position.y), Vector2(1, at.size.y)), dark)
	_window.draw_rect(Rect2(Vector2(at.position.x, end.y), Vector2(at.size.x, 1)), dark)

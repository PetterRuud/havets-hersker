extends PanelContainer

signal trade_requested(action: String, good_id: String, amount: int)
signal ship_requested(ship_type: String, new_fleet: bool)
signal order_requested(ship_type: String)
signal fleet_renamed(fleet_id: String, fleet_name: String)
signal ship_renamed(fleet_id: String, ship_index: int, ship_name: String)
signal outfit_requested(fleet_id: String)
signal ship_info(ship_type: String)
signal closed
signal fleet_switched(fleet_id: String)
## A transfer command for the game to apply; transfer_done comes back with it.
signal transfer_requested(command: RefCounted)
## A book page that works the wealth out afresh (wealth_page): every country's, or the viewer's.
signal wealth_read(all_four: bool)
## A step that 1.3 sounds with the harbor set's "next", state.wav (Voices.harbor_shot): the
## transfer's fleet arrows (0xae460, 0xae495), the kontor's (0x110403, 0x110434) and a seller
## chosen by its flag (0x1104ff, 0x110549).
signal stepped

## The wreck's sinking on the transfer's close (sink_wrecks): 0x24 steps, one each tenth of a second.
const SINK_ROWS := 0x24
const SINK_STEP := 0.1
var _tr_ship_buttons: Array = [{}, {}]
var _sinkers: Array = []
var _sink_timer: Timer

const Harbor := preload("res://src/view/port/harbor.gd")
const PICTURE_SIZE := Vector2(640, 480)
const BAR_HEIGHT := 0.0

# KONTOR.PIC. Three columns, five planks. Each plank has four cells.
# The grooves are at x 48, 78 and 108 on the left plank. The first three
# cells are the goods, three to a row. The fourth cell is the arrow slot.
# The same good keeps the same cell in Storage, the fleet, and the Market.
const GOOD_COLUMNS := [16, 256, 496]
const GOOD_ROWS := [264, 308, 348, 392, 432]
const GOOD_CELLS := [1, 32, 62]
const GOOD_CELL := Vector2(30, 24)
# FUN_00071db0: the door widget over the whole screen and a 630 x 470 widget at (5, 5),
# so the kontor is left through a 5-pixel edge. "Kontor" is centred in the top scroll
# at (200, 12), 250 wide; "Lager" at (25, 230) and "Markt" at (504, 230), 110 wide.
const KONTOR_EDGE := 5.0
const KONTOR_TITLE := Rect2(200, 11, 250, 34)
const KONTOR_STORAGE := Rect2(25, 230, 110, 22)
const KONTOR_MARKET := Rect2(504, 230, 110, 22)
# FUN_0008a090 mode 1 at (535, 56), the fleet selector on the top-right plank:
# vorherige_Flotte (GCOMMS chunk 3 frame 8, chunk 4 lit) at +5, +4, naechste_Flotte
# (frame 9) at +38, +4, the "Flotte" button (TCOMMS frame 4) at +60, +0, and the
# fleet's name in a field ending at the selector.
const KONTOR_SELECTOR := Vector2(535, 56)
# A plank holds four cells (KONTOR.PIC), so a column is twenty: the Zeughaus row first
# (Proviant, Mannschaft, Munition, Kanonen, the order of the names at 0x19e93c), then the
# fifteen goods (01.Ware..15.Ware) and the last cell for a mission object (handbook 6.4).
# A cell's GGOODS frame is its item number (FUN_000c88c0).
const KONTOR_CELLS := [1, 32, 62, 93]
const KONTOR_FLAGS := Vector2(21, 40)
const KONTOR_FLAG_STEP := 36.0
const KONTOR_FLAG := Vector2i(48, 32)
# Seen on the real game, from the pair's top: the head, the good, the price and the mean.
const KONTOR_TRADE_HEAD := -92.0
const KONTOR_TRADE_NAME := -70.0
const KONTOR_TRADE_PRICE := -50.0
const KONTOR_TRADE_MEAN := -29.0
const KONTOR_ARMORY: Array[String] = ["provisions", "crew", "shot", "guns"]
# By eye, GGOODS 16 is a food basket, 17 a cannon with its rammers, 18 marines, 19 two
# sailors and 20 grey soldiers. Which frame the kontor gives shot is not read, so shot
# shares the cannon.
# FUN_00075910: GICONS frames 1, 0, 7 and 11 for items 1..4.
const KONTOR_ARMORY_FRAMES := {"provisions": 1, "crew": 0, "shot": 7, "guns": 11}
const KONTOR_ARMORY_NAMES := {"provisions": "Provisions", "crew": "Crew", "shot": "Shot", "guns": "Cannons"}
# The transfer arrows sit on the short planks between the columns (152..244 and
# 391..483, y 349). FUN_0007a0a0 moves 1 on a click and one more on every repeat
# while the arrow is held (DAT_001bcb4c).
# FUN_00079f00 (0x7ac33, 0x7ac5b) builds a pair from (158, 350) and (396, 350), 60 apart, centred
# in a GICONS cell, so the arrows stand in the plank's outer cells. Measured on the real game.
const KONTOR_ARROWS: Array[Vector2] = [Vector2(165, 353), Vector2(403, 353)]
const KONTOR_ARROW_GAP := 60
# Where the words over a pair hang from.
const KONTOR_TRADE_AT: Array[Vector2] = [Vector2(170, 352), Vector2(409, 352)]
# The middle plank is the Symbolleiste, four buttons 30 apart from (262, 192): for a
# fleet Ausruesten2 (GCOMMS 3), Matrosen2 (0), Proviant2 (1) and Kanonenkugeln (2).
const KONTOR_TOOLBAR := Vector2(262, 192)
const HOLD_REPEAT := 0.12
# FUN_00045880 at (90, 75): the fort's harbor picture (104 x 68), shown in your own port
# while the fort stands. A click puts the kontor in fort mode: the middle column lists the
# fort's garrison, shot and cannons, and the toolbar has Ausruesten and Kanonengroesse.
const KONTOR_FORT := Vector2(90, 75)
const KONTOR_SHIPS := Vector2(420, 66)
# GFONT's 0x9e is the code page's times sign in the remake's font map.
const KONTOR_NO_END := "×"
# The numbered faces sit lower in their cells than the original draws them.
const KONTOR_LIFT := 3.0
const KONTOR_GOLD := Rect2(12, 10, 170, 24)
const KONTOR_DATE := Rect2(470, 10, 155, 24)
# FUN_0008a9c0: a text field 91 wide, the number's field 30 wide at +98, +12, the gauge under the text.
const KONTOR_STATUS := Vector2(255, 67)
const KONTOR_STATUS_STEP := 29.0
const KONTOR_GAUGE := Vector2(1, 19)
const KONTOR_GAUGE_WIDTH := 89
# The fleet transfer screen (FUN_00095ce0, FUN_00093110). TBACK01, or TBACK02 at local
# wind 14 and above, TBACK03 below 2. "Trans" is centred in the top scroll at (200, 10).
# Each side's ships stand at the side's origin, (140, 72) or (319, 72), plus the pairs at
# 0x190e14; TSHIPS frames 0..4 face right (the left side), 5..9 face left, chunk 1 lit.
# The fleet selectors are the kontor's, at (12, 56) and (535, 56). The lower planks hold
# the buttons: the share buttons for a whole fleet (FUN_00093760), or for a marked ship
# Schiffstausch (TCOMMS 0), Schiffversenken (TCOMMS 1) and Flottenwechsel (TCOMMS 3 to
# the right, 2 to the left) (FUN_00094510). The columns are the kontor's planks: the
# left fleet, the clipboard in the middle, the right fleet, with the arrow planks between.
const TRANSFER_SHIPS: Array[Vector2] = [Vector2(140, 72), Vector2(319, 72)]
const TRANSFER_SLOTS: Array[Vector2] = [
	Vector2(0, 20), Vector2(10, 60), Vector2(20, 100), Vector2(50, 0), Vector2(60, 40),
	Vector2(70, 80), Vector2(80, 120), Vector2(110, 20), Vector2(120, 60), Vector2(130, 100),
]
const TRANSFER_SELECTORS: Array[Vector2] = [Vector2(17, 54), Vector2(541, 54)]
const TRANSFER_BUTTONS: Array[Vector2] = [Vector2(16, 202), Vector2(542, 202)]
const TRANSFER_ARROWS: Array[Vector2] = [Vector2(160, 350), Vector2(398, 350)]
# The arrows step like the kontor's (FUN_0007a0a0): 1 a click, one more each repeat.
const TRANSFER_STEP := 1
# The Laderaumanzeige prints the free space, "%d" and Tonne (FUN_000d5fb0, 0x93b9c), and
# the Zustandsanzeige uses TSHADOWS: chunks 0..2 are 94 x 8 red-to-yellow bars, chunk 3
# is black. The remake shows load, damage and leaks on the three bars.
# Where the original puts them is not read; the remake sets them under each selector.
const TRANSFER_INFO: Array[Vector2] = [Vector2(12, 84), Vector2(536, 84)]
# From the video of 1.3: the fleets' names over the ships, and the notes under the arrow planks.
const TRANSFER_NAMES: Array[Vector2] = [Vector2(141, 54), Vector2(347, 54)]
const TRANSFER_NOTES: Array[Vector2] = [Vector2(143, 387), Vector2(383, 387)]
const TRANSFER_NOTE_STEP := 21.0
const TRANSFER_STORES: Array[String] = ["provisions", "crew", "shot"]
# The kontor's frames for the stores (KONTOR_ARMORY_FRAMES).
const STORE_FRAMES := {"provisions": 1, "crew": 0, "shot": 7}
# The information book (handbook 7). INFOVIEW.PIC with the values of data\INFOVIEW.INI:
# the exit edge XBorder/YBorder 10, the minimap at 30/370/120/90, the status bar at
# 210/15/420/30 with the flag at +15/+0, the country at +75/+7 and the date at +400/+7,
# and the tab stops 240..600. The topics are listed on the left panel and the pages
# shown over a 400 x 370 INFOVIEW picture on the right; the tab names sit on the plank.
const INFO_EDGE := 10.0
const INFO_BACK_AT := Vector2(52, 14)
const INFO_MINIMAP := Rect2(30, 370, 120, 90)
const INFO_STATUS := Vector2(210, 15)
const INFO_TREE := Rect2(20, 50, 176, 270)
const INFO_TREE_LINE := 18.0
const INFO_TABS := Vector2(228, 55)
const INFO_PAGE := Vector2(220, 86)
const INFO_STOPS: Array[int] = [240, 270, 320, 360, 400, 440, 480, 520, 560, 600]
const INFO_LINE := 20.0
const INFO_ROWS := 19
## FUN_000566b0 hands FUN_00055b60 the list's right edge + 13, its top + 24 and 270. Every list's
## columns add up to 340 ([VSchiffsliste] and the rest). The list's own corner is not traced; on the
## real game's trade list (2026-11-09) the bar stands at 582, 114, so the corner is 229, 90.
const INFO_SCROLLBAR := Vector2(229 + 340 + 13, 90 + 24)
const INFO_SCROLL_HEIGHT := 270.0
## The war bars' INFOVIEW palette: fill 5 (won) or 14 (lost), on 30.
const WAR_WON := Color8(60, 210, 48)
const WAR_LOST := Color8(218, 40, 40)
const WAR_BAR_BACK := Color8(182, 133, 72)
## The empty rows of the war's gains and losses (_info_war).
const WAR_GAPS := [1, 3, 9, 11, 15]
const INFO_EARN_ROWS := [
	["Verkauf Waren", ["goods_sale"]], ["Zoll", ["duty"]], ["Verkauf Schiffe", ["ships_sale"]], ["Verkauf Ausruestung", ["equipment_sale"]],
	["Einnahmen Ausbau", ["expansion"]], ["Einnahmen Reparatur", ["repair_refund"]], ["Gebuehr Hafen", ["fees"]], ["Einnahmen Mission", ["mission"]],
	["Piratenbeute", ["pirate booty"]], ["Einnahmen Schatz", ["treasure"]], ["Steuereinnahmen", ["tax"]], ["Protektion Koenig", ["protection"]],
]
const INFO_SPEND_ROWS := [
	["Kauf Waren", ["goods"]], ["Zoll", ["duty"]], ["Kauf Schiffe", ["ships"]], ["Kauf Ausruestung", ["equipment", "first_wages"]],
	["Kauf Festung", ["fort"]], ["Reparatur Festung", ["fort_repair"]], ["Hafengebuehr", ["harbor_fee"]], ["Ausgaben Mission", ["penalty"]],
	["Kauf Produktion", ["production_buy"]], ["Kauf Werft", ["yard"]], ["Gebuehr Protektion", ["protection"]], ["Sold Schiff", ["ship_wages"]],
	["Sold Festung", ["fort_wages"]], ["Produktion", ["production"]],
]
const INFO_SPEND_KINDS := [
	["goods", "Goods bought"], ["ships", "Ships bought"], ["production_buy", "Production bought"],
	["fort", "Fort expansion"], ["yard", "Shipyards"], ["fort_repair", "Fort repairs"], ["harbor_fee", "Harbor fees"], ["equipment", "Equipment"],
	["first_wages", "First wages"], ["ship_wages", "Ship wages"], ["fort_wages", "Fort wages"], ["production", "Production costs"],
	["penalty", "Mission penalties"], ["protection", "Protection"],
]
const INFO_EARN_KINDS := [
	["goods_sale", "Goods sold"], ["ships_sale", "Ships sold"], ["equipment_sale", "Sale of equipment"], ["tax", "Taxes"], ["protection", "Protection by the king"], ["pirate booty", "Pirate booty"], ["mission", "Missions and honours"], ["treasure", "Treasure"],
	["expansion", "Expansion refunds"], ["repair_refund", "Repair refunds"],
]
# Which INFOVIEW picture belongs to which topic is not read; the remake pairs them by eye.
## FUN_00053420's eight topics in their INFOVIEW.TXT words, and the remake's two wealth pages,
## which hang under the finances.
const INFO_TOPICS := [
	{"id": "goal", "key": "Spielziel", "frame": 0, "tabs": ["Goal", "Missions", "Career"]},
	{"id": "fleets", "key": "Flotten", "frame": 2, "tabs": ["Summary", "Goods"]},
	{"id": "ships", "key": "Schiffe", "frame": 1, "tabs": ["Summary", "Goods"]},
	{"id": "ports", "key": "Haefen", "frame": 3, "tabs": ["Summary", "Production"]},
	{"id": "trade", "key": "Handel", "frame": 3, "tabs": ["Ports"]},
	{"id": "countries", "key": "Laenderbilanz", "frame": 4, "tabs": ["Countries", "Profit", "Property"]},
	{"id": "war", "key": "Kriegsbilanz", "frame": 4, "tabs": ["Ships", "Gains", "Losses"]},
	{"id": "finances", "key": "Finanzen", "frame": 4, "tabs": ["Finances"]},
	{"id": "assets", "key": "Vermoegen", "frame": 4, "tabs": ["Wealth"], "under": "finances"},
	{"id": "income", "key": "Einnahmen", "frame": 4, "tabs": ["Income", "Income goods", "Income ships"], "under": "finances"},
	{"id": "spending", "key": "Ausgaben", "frame": 4, "tabs": ["Spending", "Bought goods", "Bought ships", "Built"], "under": "finances"},
	{"id": "ship_list", "key": "Schiffsliste", "frame": 1, "tabs": ["Ship list"], "under": "assets"},
	{"id": "goods_list", "key": "Warenliste", "frame": 4, "tabs": ["Goods list"], "under": "assets"},
	{"id": "fort_list", "key": "Festungsliste", "frame": 5, "tabs": ["Forts"], "under": "assets"},
	{"id": "site_list", "key": "Produktionsliste", "frame": 4, "tabs": ["Production sites"], "under": "assets"},
	{"id": "yard_list", "key": "Werftenliste", "frame": 6, "tabs": ["Yards"], "under": "assets"},
]
# Seen on the real game: the plus of these steps into a list of their own, and the back arrow out.
# Seen again 2026-11-09: the plus of [Schiffe] lists the ships by their own names under a red head,
# with the tree's own scrollbar once they pass the 15 lines.
const INFO_DIVES := ["fleets", "ships", "ports", "finances", "assets", "income", "spending"]
## 0x53213: the tree's scrollbar at the tree's x + 150 and its y, 270 high; measured on the real
## game at 172, 49.
const INFO_TREE_SCROLLBAR := Vector2(172, 49)
const INFO_TAB_KEYS := {
	"Income": "Einnahmen R1", "Income goods": "Einnahmen R2", "Income ships": "Einnahmen R3",
	"Spending": "Ausgaben R1", "Bought goods": "Ausgaben R2", "Bought ships": "Ausgaben R3", "Built": "Ausgaben R4",
	"Wealth": "Vermoegen", "Ship list": "SListeRider1", "Goods list": "WListeRider1", "Forts": "FListeRider1", "Production sites": "PListe R1", "Yards": "WerftListe R1",
	"Status": "Schiff R01", "Load": "Schiff R02", "Speed": "Schiff R03",
	"Goal": "Spielziel R1 Weltherrschaft", "Missions": "Spielziel R2", "Career": "Spielziel R3", "Finances": "Finanzen R1",
	"Summary": "FlottenL R01", "Goods": "FlottenL R02", "Production": "HafenL R02", "Ports": "HListe R1",
	"Harbor": "Hafen R01", "Trade": "Hafen R02", "Works": "Hafen R03", "Yard": "Werft R01", "Fort": "Festung R01",
	"Countries": "LBVermoegen R01", "Profit": "LBVermoegen R02", "Property": "LBVermoegen R03", "Ships": "Kriegsbilanz R1", "Gains": "Kriegsbilanz R2", "Losses": "Kriegsbilanz R3",
}

const PROPERTY_COLUMNS := [270, 360, 440, 520]
## The page's palette 14, 11, 8 and 5 (1.3 0x152468); a box has the colour before as its lit edge and the one
## after as its dark one (0x135d50, 0x6afb0). The grids are drawn in 30.
const PROPERTY_COLORS := [Color("da2828"), Color("4830d2"), Color("e6e600"), Color("3cd230")]
const PROPERTY_LIT := [Color("fa5050"), Color("7561fa"), Color("ffff00"), Color("69fa5d")]
const PROPERTY_DARK := [Color("b60404"), Color("1800a5"), Color("d6d600"), Color("0caa00")]
const BOOK_GRID := Color("b68548")

var _kontor_name: Label
var _root: Control
var _tr_port := ""
var _info_scroll := 0
var _info_dive := ""
var _info_footer := ""
var _info_trail: Array = []
var _tree_scroll := 0
## The tree's wheel, which its entries pass on; empty while the tree fits.
var _tree_wheel := Callable()
var _info_going_back := false
var _info_drag: Array = []
var _info_row_count := 0
var _tr_at := Vector2.ZERO
## The place the transfer was opened at, as World.same_place reads a fleet: the left fleet's port,
## gate and point.
var _tr_home: Dictionary = {}
## The two fleets of the transfer after a battle; empty for the harbor's.
var _tr_prize: Array = []
var _tr_fleets: Array = ["", ""]
var _tr_ship: Array = [-1, -1]
var _tr_item: Array = ["", ""]
var _tr_loads: Array = [{}, {}]
## The object cell each side shows (Missions.shown_object), {} for none.
var _tr_cells: Array = [{}, {}]
## The world the transfer screen shows; its clipboard is World.clipboard.
var _tr_world: World
var _info_topic := "goal"
## The kontor and the transfer: their door clicks as it is taken, by a click or Escape
## (0x11062e, 0xae9c5). The book's (0xface0) and the yard's do not.
var door_clicks := false
## The screen's name in the help's places (HelpBoard).
var help_place := ""
## Whether the picture is the transfer's (refresh_transfer) rather than the kontor's (show_market).
var _transfer_shown := false
var _hold_timer: Timer
var _hold_action: Callable
var _hold_step := 1
var _kt_world: World
var _kt_port := ""
var _kt_fleet := ""
var _kt_pick: Array = [-1, ""]
var _kt_object_moved := false
var _kt_fort := false
## Whose kontor the Storage column shows: "player", a trade partner, or the town.
var kontor_seller := "player"
## The marked ship in the kontor, or -1 for the whole fleet.
var kontor_ship := -1
var _info_tab := 0
var _info_pick := ""
var _fit: Control
var _picture: TextureRect
var _wings: Array[TextureRect] = []


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	offset_left = 0
	offset_top = 0
	offset_right = 0
	offset_bottom = 0
	mouse_filter = Control.MOUSE_FILTER_STOP
	add_theme_stylebox_override("panel", StyleBoxEmpty.new())

	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_root.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)
	_root.resized.connect(_layout)

	_fit = Control.new()
	_fit.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_fit)

	_picture = TextureRect.new()
	_picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.stretch_mode = TextureRect.STRETCH_SCALE
	_picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_picture.position = Vector2.ZERO
	_picture.size = PICTURE_SIZE
	_fit.add_child(_picture)
	SideStrips.under(_picture, true)

	_layout()


## 0x72104..: the flags down the left at x 21 from y 40, 36 apart, nations 0..3, and the
## neutral production at the bottom (handbook 6.4). A nation with no trade treaty is grey and
## cannot be chosen; the chosen flag is lit (+0x2504).
func _kontor_flags(world: World) -> void:
	var rows: Array = []
	for nation in 4:
		rows.append(Balance.owner_for(nation))
	rows.append("neutral")
	for row in rows.size():
		var who := str(rows[row])
		var sheet := Balance.flag_sheet("_lit") if who == kontor_seller else Balance.flag_sheet()
		var flag := TextureRect.new()
		# FUN_000d0a80: the flag is grey only for a nation out of play, not for one without a treaty.
		var in_play := who in ["player", "neutral"] or world.nations.has(who)
		flag.texture = Style.sheet_region(sheet, Balance.flag_frame(who, in_play), KONTOR_FLAG, 19)
		flag.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		flag.position = KONTOR_FLAGS + Vector2(0, KONTOR_FLAG_STEP * row)
		flag.size = Vector2(KONTOR_FLAG)
		flag.mouse_filter = Control.MOUSE_FILTER_STOP
		flag.gui_input.connect(func(event: InputEvent) -> void:
			if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
				kontor_choose(who))
		# FUN_00074690 lights the chosen flag through FUN_000e3cc0, so it blinks.
		if who == kontor_seller:
			var lit_flag := flag.texture
			var plain_flag := Style.sheet_region(Balance.flag_sheet(), Balance.flag_frame(who, in_play), KONTOR_FLAG, 19)
			Style.blink(flag, func(on: bool) -> void: flag.texture = lit_flag if on else plain_flag)
		_fit.add_child(flag)


func kontor_may_choose(world: World, who: String) -> bool:
	return who in ["player", "neutral"] or (world.nations.has(who) and Diplomacy.has(world, "player", "trade", who))


## The visit's ledger is per seller (World.kontor_visit, 0x396858 by seller and slot), so each
## kontor undoes only what was bought from it.
func kontor_choose(who: String) -> void:
	if not kontor_may_choose(_kt_world, who) or who == kontor_seller:
		return
	kontor_seller = who
	stepped.emit()
	_kt_object_moved = false
	_kt_pick = [-1, ""]
	show_market(_kt_world, _kt_port, _kt_fleet)


## 0x73d53 (1.3 0x11047e): a click on the selector's name field (+0x3a3), with a fleet chosen, edits
## it where it stands through the fleet rename 0x6f760 (NameField): seen on the real game, a fleet
## the game named starts blank, what is typed shows in yellow, and Return takes it.
func kontor_rename() -> LineEdit:
	if _kt_fleet == "" or _kt_world == null:
		return null
	var fleet := _kt_world.fleet_by_id(_kt_fleet)
	# 0x6f799: not the prize fleet.
	if fleet.is_empty() or _kt_fleet == _kt_world.prize_fleet_id:
		return null
	var fleet_id := _kt_fleet
	return NameField.open(_fit, Rect2(KONTOR_SELECTOR + Vector2(-171, 0), Vector2(104, 20)),
		NameField.start_text(str(fleet.get("name", "")), fleet.has("name_said")),
		func(field: LineEdit) -> void:
			field.alignment = HORIZONTAL_ALIGNMENT_CENTER
			Style.label_font(field, 1),
		_kontor_name,
		func(text: Variant) -> void:
			if text != null:
				fleet_renamed.emit(fleet_id, str(text))
			# Not at once: a click on another widget takes the focus while that widget redraws the
			# kontor (_clear_fit), and a redraw inside it would double the board.
			_redraw_kontor.call_deferred())


## 1.3 0x11af40: the column head (+0x1d), the fleet's name or the marked ship's, renames the marked
## ship (0x6f830, 0x11afb6) or the fleet (0x6f760, 0x11afcb); the fort's head does nothing.
func _kontor_head_rename(head: Label, fleet: Dictionary) -> void:
	if _kt_fort:
		return
	var index := kontor_ship if kontor_ship >= 0 and kontor_ship < (fleet.get("ships", []) as Array).size() else -1
	_renames(head, _kt_world, fleet, index, 0, _redraw_kontor)


## A name on the kontor or the transfer that opens the name box (NameField) on a click: the ship's
## (0x6f830, a ship in use) with `index` 0 or more, else the fleet's (0x6f760: not the prize fleet,
## 0x6f799). The box's own click is the only one. `redraw` follows, deferred.
func _renames(label: Label, world: World, fleet: Dictionary, index: int, face: int, redraw: Callable) -> void:
	if world == null or fleet.is_empty():
		return
	if index < 0 and str(fleet.get("id", "")) == world.prize_fleet_id:
		return
	var fleet_id := str(fleet["id"])
	var game_named := index < 0 and fleet.has("name_said")
	var ships: Array = fleet.get("ships", [])
	var current := str(fleet.get("name", "")) if index < 0 else (str((ships[index] as Dictionary).get("name", label.text)) if index < ships.size() else label.text)
	label.mouse_filter = Control.MOUSE_FILTER_STOP
	label.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			label.accept_event()
			NameField.open(_fit, Rect2(label.position, label.size), NameField.start_text(current, game_named),
				func(field: LineEdit) -> void:
					field.alignment = label.horizontal_alignment
					Style.label_font(field, face),
				label,
				func(text: Variant) -> void:
					if text != null:
						if index >= 0:
							ship_renamed.emit(fleet_id, index, str(text))
						else:
							fleet_renamed.emit(fleet_id, str(text))
					redraw.call_deferred()))


func _redraw_transfer() -> void:
	if is_visible_in_tree() and _transfer_shown and _tr_world != null:
		refresh_transfer(_tr_world)


func _redraw_kontor() -> void:
	if is_visible_in_tree() and not _transfer_shown and _kt_world != null:
		show_market(_kt_world, _kt_port, _kt_fleet)


func open_on(ship: int, fort: bool) -> void:
	kontor_ship = -1 if fort else ship
	_kt_fort = fort


func show_market(world: World, port_id: String, fleet_id: String, fresh := false) -> void:
	if fresh or port_id != _kt_port or fleet_id != _kt_fleet:
		_kt_object_moved = false
		_kt_pick = [-1, ""]
		_kt_fort = false
		# 0x71f6e: it opens on the human's own nation, in any port.
		kontor_seller = "player"
		kontor_ship = -1
	_kt_world = world
	_kt_port = port_id
	_kt_fleet = fleet_id
	_transfer_shown = false
	help_place = "Kontor"
	var port := world.port_by_id(port_id)
	var fleet := world.fleet_by_id(fleet_id)
	_use_picture("res://assets/dialogs/kontor.png")
	_kontor_frame(GameText.text("MAIN", "Kontor"))
	_kontor_purse(world)
	var own_fort := str(port.get("owner", "")) == "player" and Balance.fort_standing(int(port.get("fort_damage", 0)))
	# With no fleet in port the real game's kontor is the fort's: the town's column, the stores.
	var no_fleet := fleet.is_empty()
	if port.is_empty() or (no_fleet and not own_fort):
		_caption("Buy a ship at the yard before trading.", Rect2(150, 220, 340, 40))
		return
	if not own_fort:
		_kt_fort = false
	if no_fleet:
		_kt_fort = true
		fleet = {"id": "", "name": "", "ships": [], "cargo": {}}
	else:
		_kontor_selector(world, port_id, fleet)
	_kontor_flags(world)
	if own_fort:
		var fort_picture := clampi(int(port.get("fort_level", 1)) >> 1, 1, 7)
		var fort := TextureButton.new()
		fort.texture_normal = Style.sheet_region("res://assets/harbor/fort%d_damage.png" % fort_picture, 0, Vector2i(101, 67), 6)
		fort.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		fort.position = KONTOR_FORT
		fort.size = Vector2(101, 67)
		fort.tooltip_text = "The fort"
		fort.focus_mode = Control.FOCUS_NONE
		# FUN_00073f80 lights the fort (+0x8a) through FUN_000e3cc0, but its lit frame is its plain
		# one: on the real game the chosen fort stays still while the seller's flag blinks beside it
		# (2026-11-09, eight shots over two seconds). The remake's tint is gone.
		# 1.3 0x110640: the chosen fort does nothing; another choice lets the Flotte and the marked
		# ship go (0x1106ad, 0x1106c2) and chooses the fort with a click (0x1106d0).
		fort.pressed.connect(func() -> void:
			if _kt_fort:
				return
			Voices.ui()
			_kt_fort = true
			kontor_ship = -1
			_kt_pick = [-1, ""]
			show_market(_kt_world, _kt_port, _kt_fleet))
		_fit.add_child(fort)
	var head := str(fleet.get("name", "Fleet"))
	if kontor_ship >= 0 and kontor_ship < (fleet.get("ships", []) as Array).size():
		# Seen on the real game: the column is headed by the marked ship.
		head = str(fleet["ships"][kontor_ship].get("name", head))
	var head_label := _heading(str(port.get("name", "Fort")) if _kt_fort else head, Rect2(GOOD_COLUMNS[1], KONTOR_STORAGE.position.y - KONTOR_LIFT, 128, 22), 0)
	if not no_fleet:
		_kontor_head_rename(head_label, fleet)
	_heading("Storage" if kontor_seller in ["neutral", "player"] else GameText.ui("Storage: %s") % world.owner_name(kontor_seller), Rect2(KONTOR_STORAGE.position - Vector2(0, KONTOR_LIFT), KONTOR_STORAGE.size), 0)
	_heading("Market", Rect2(KONTOR_MARKET.position - Vector2(0, KONTOR_LIFT), KONTOR_MARKET.size), 0)
	var items: Array = KONTOR_ARMORY.duplicate()
	items.append_array(world.goods.keys())
	for column in 3:
		for index in mini(items.size(), 19):
			var item := str(items[index])
			_kontor_cell(world, port, world.ship_view(fleet, kontor_ship), column, index, item)
	# The last cell holds an object (item 0x14): in Storage the order's, waiting at the start harbor
	# (0x117870 fills it from 0x396888), and in the fleet's column the cell its ships show (0x11bf90),
	# the order's object or chests. It is chosen and moved like any other item.
	if world.missions.waiting_at(str(port.get("id", ""))) and world.missions.object_frame() > 0:
		_kontor_mission_cell(world, 0, {"kind": str(world.missions.current().get("object", "")), "count": 1})
	if not no_fleet and not _kt_fort:
		var aboard := Missions.shown_object(fleet, kontor_ship)
		if not aboard.is_empty() and Missions.kind_frame(str(aboard["kind"])) > 0:
			_kontor_mission_cell(world, 1, aboard)
		# The Market's slot +0x64 keeps the chests it took on this visit (Commands.SellChests).
		var sold: Dictionary = world.visit_here(_kt_port, _kt_fleet).get("object_sold", {})
		if not sold.is_empty():
			_kontor_mission_cell(world, 2, sold)
	if not no_fleet:
		_kontor_ships(world, fleet)
	_kontor_arrows(world, port, fleet)
	_kontor_toolbar(fleet)
	if _kt_fort:
		_kontor_fort_status(port)
	else:
		_kontor_status(world, world.ship_view(fleet, kontor_ship))


## How many of an item a column holds. Storage is the port's stock and pools; the
## market column counts what was sold this visit.
func _kontor_count(world: World, port: Dictionary, fleet: Dictionary, column: int, item: String) -> int:
	if column == 2:
		return _visit_count(world, "sold", item) if item not in KONTOR_ARMORY else 0
	if _kt_fort and column == 1:
		match item:
			"crew":
				return int(port.get("fort_garrison", 0))
			"shot":
				return int(port.get("fort_shot", 0))
			"guns":
				return int(port.get("fort_cannons", 0))
			_:
				return 0
	if item in KONTOR_ARMORY:
		if column == 1:
			var total := 0
			for ship in fleet["ships"]:
				total += int(ship.get(item, 0))
			return total
		match item:
			"crew":
				return int(port.get("sailors", 0))
			"provisions":
				return int(port.get("provision_pool", 0))
			"guns":
				return -1
			_:
				return -1
	if column == 1:
		return world.cargo_amount(fleet, item)
	return world.stock(port, kontor_seller, item) if item in port.get("produces", []) else 0


## The fleet's class answers the gun type with -1 (`0x76620`), and FUN_0007b2d0 then switches
## the cannons off: they are bought for one ship or for the fort, never for the whole fleet.
func kontor_guns_off() -> bool:
	return not _kt_fort and kontor_ship < 0


func _kontor_mission_cell(_world: World, column: int, cell: Dictionary) -> void:
	var button := _plank("", Rect2(Vector2(GOOD_COLUMNS[column] + KONTOR_CELLS[3], GOOD_ROWS[4]), GOOD_CELL))
	button.icon = Style.object_icon(Missions.kind_frame(str(cell["kind"])))
	button.expand_icon = false
	button.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.tooltip_text = Missions.kind_name(str(cell["kind"]))
	button.set_meta("mission_cell", column)
	if int(_kt_pick[0]) == column and str(_kt_pick[1]) == "mission":
		button.modulate = Color(1.3, 1.25, 1.0)
	button.pressed.connect(func() -> void:
		# The twentieth cell of 0x116ac0's loop: it clicks as the others do (0x11682d).
		Voices.ui()
		_kt_pick = [column, "mission"]
		show_market(_kt_world, _kt_port, _kt_fleet))
	_fit.add_child(button)
	# Seen on the real game: the one object is counted over its cell like the goods.
	var number := Label.new()
	number.text = str(int(cell.get("count", 1)))
	number.position = Vector2(GOOD_COLUMNS[column] + KONTOR_CELLS[3], GOOD_ROWS[4]) + Vector2(-4, -20)
	number.size = Vector2(GOOD_CELL.x + 8, 16)
	number.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	number.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(number, 0)
	_fit.add_child(number)


func _kontor_cell(world: World, port: Dictionary, fleet: Dictionary, column: int, index: int, item: String) -> void:
	var row := int(index / 4.0)
	var cell := index % 4
	var origin := Vector2(GOOD_COLUMNS[column] + KONTOR_CELLS[cell], GOOD_ROWS[row])
	if column == 2 and item in KONTOR_ARMORY:
		return
	# The fort holds men, shot and cannons, and the rest of its column stays bare.
	if _kt_fort and column == 1 and item not in ["crew", "shot", "guns"]:
		return
	var count := _kontor_count(world, port, fleet, column, item)
	var armory := KONTOR_ARMORY_FRAMES.has(item)
	# Storage draws only what the seller can hold; an empty cell there stays bare wood.
	if column == 0 and count == 0 and not armory and item not in port.get("produces", []):
		return
	var frame := int(KONTOR_ARMORY_FRAMES.get(item, int(world.goods.get(item, {}).get("frame", 0))))
	# Seen on the real game: the fort's own column shows its gun type, as its board does.
	if column == 1 and _kt_fort and item in ["shot", "guns"]:
		frame = (6 if item == "shot" else 2) + clampi(int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE)), 0, 3)
	# Seen on the real game: so does a marked ship's; the whole fleet keeps the plain pictures.
	elif column == 1 and item in ["shot", "guns"] and kontor_ship >= 0 and kontor_ship < (fleet.get("ships", []) as Array).size():
		frame = (6 if item == "shot" else 2) + clampi(int(fleet["ships"][kontor_ship].get("gun_type", 1)) - 1, 0, 3)
	var title := str(KONTOR_ARMORY_NAMES.get(item, world.goods.get(item, {}).get("name", item)))
	var button := _plank("", Rect2(origin, GOOD_CELL))
	button.icon = Style.armory_icon(frame) if armory else Style.good_icon(frame)
	button.expand_icon = false
	button.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.tooltip_text = title
	# Goods that are not there or cannot be moved are drawn dark (handbook 6.4).
	# Seen on the real game: with the whole fleet chosen the cannons stay dark under their sign.
	var guns_off := column == 0 and item == "guns" and kontor_guns_off()
	if count == 0 or guns_off:
		Style.engrave(button)
	# FUN_0007bb00 draws the chosen kind of each column lit (FUN_000e3cc0), so it blinks.
	if int(_kt_pick[0]) == column and str(_kt_pick[1]) == item:
		Style.blink(button, func(on: bool) -> void: button.modulate = Color(1.3, 1.25, 1.0) if on else Color.WHITE)
	button.pressed.connect(func() -> void:
		# Seen on the real game: a good that no arrow could move cannot be chosen.
		if not armory and not (_kontor_can(world, port, fleet, item, 0, 1) or _kontor_can(world, port, fleet, item, 0, -1) or _kontor_can(world, port, fleet, item, 1, 1) or _kontor_can(world, port, fleet, item, 1, -1)):
			return
		# 1.3 0x116820: a cell of a column clicks (0x11682d), the chosen one too.
		Voices.ui()
		_kt_pick = [column, item]
		show_market(_kt_world, _kt_port, _kt_fleet))
	_fit.add_child(button)
	if count != 0:
		var number := Label.new()
		# FUN_00075b60: an unlimited store (0x7fffffff) draws GFONT 0x9e, the sign for no end.
		number.text = KONTOR_NO_END if count < 0 else str(count)
		# FUN_00076630: the shown count of cell 1, provisions, is the real one over 100.
		if column == 0 and item == "provisions":
			@warning_ignore("integer_division")
			number.text = str(count / 100)
		# The fleet's stores read in weeks, as on the hold.
		if column == 1 and item == "provisions" and not _kt_fort:
			var men := 0
			for ship in fleet.get("ships", []):
				men += int(ship.get("crew", 0))
			number.text = str(Balance.store_weeks(count, men))
		number.position = origin + Vector2(-4, -20)
		number.size = Vector2(GOOD_CELL.x + 8, 16)
		number.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		number.mouse_filter = Control.MOUSE_FILTER_IGNORE
		# Red when the fleet is short of men, on the real board.
		var short := column == 1 and item == "crew" and not _kt_fort and not (fleet.get("ships", []) as Array).all(func(ship: Dictionary) -> bool: return world.ship_well_manned(ship))
		# And the shot, when there are fewer than cannons (FUN_000d4650).
		if column == 1 and item == "shot" and not _kt_fort:
			var view: Dictionary = world.ship_view(fleet, kontor_ship)
			var guns_held := 0
			var shot_held := 0
			for ship: Dictionary in view.get("ships", []):
				guns_held += int(ship.get("guns", 0))
				shot_held += int(ship.get("shot", 0))
			short = shot_held < guns_held
		Style.label_font(number, 7 if short else 0)
		_fit.add_child(number)


## The two arrow pairs and the price of the chosen item above them.
func _kontor_arrows(world: World, port: Dictionary, fleet: Dictionary) -> void:
	var item := str(_kt_pick[1])
	for pair in 2:
		var at := KONTOR_ARROWS[pair]
		var right := _kontor_arrow(9, at + Vector2(KONTOR_ARROW_GAP, 0), "Move right", pair, 1)
		var left := _kontor_arrow(8, at, "Move back", pair, -1)
		_fit.add_child(right)
		_fit.add_child(left)
		# Seen on the real game: only an arrow that can act is lit.
		if not _kontor_can(world, port, fleet, item, pair, 1):
			Style.engrave(right)
		if not _kontor_can(world, port, fleet, item, pair, -1):
			Style.engrave(left)
		if item == "" or _kt_fort or (item == "mission" and pair == 1 and not _kontor_market_object(fleet)):
			continue
		if item == "mission":
			# Seen on 1.3 2026-12-20: "Selger", "Skatter" and the price over the Market's pair, and
			# nothing over Storage's, which does not take chests.
			if _kontor_can(world, port, fleet, item, pair, 1) or _kontor_can(world, port, fleet, item, pair, -1):
				_kontor_trade_text(world, port, fleet, item, pair)
			continue
		if pair == 1 and (item in KONTOR_ARMORY or world.unit_sell_price(port, item) <= 0):
			continue
		# Seen on the real game: the words stand only over a pair that can move the item.
		if item not in KONTOR_ARMORY and not (_kontor_can(world, port, fleet, item, pair, 1) or _kontor_can(world, port, fleet, item, pair, -1)):
			continue
		_kontor_trade_text(world, port, fleet, item, pair)


## The object chosen in the fleet's column is one the Market takes (Missions.market_takes): chests,
## which it buys (0x1171c0, kind 1), or another seat's object, which it keeps nothing of.
func _kontor_market_object(fleet: Dictionary) -> bool:
	return int(_kt_pick[0]) == 1 and str(_kt_pick[1]) == "mission" and not _kt_fort \
		and Missions.market_takes(Missions.shown_object(fleet, kontor_ship))


func _kt_fleet_dict() -> Dictionary:
	return _kt_world.fleet_by_id(_kt_fleet) if _kt_world != null else {}


## Whether an arrow of a pair can move the chosen item. direction 1 is rightward.
func _kontor_can(world: World, port: Dictionary, fleet: Dictionary, item: String, pair: int, direction: int) -> bool:
	if item == "" or fleet.is_empty() and not _kt_fort:
		return false
	if item == "mission" and pair == 1:
		return direction > 0 and _kontor_market_object(fleet)
	# As _kontor_move: the waiting object goes aboard, and back on the visit that moved it. Seen on
	# 1.3 2026-12-20: with chests chosen in the fleet's column both Storage arrows are dull.
	if item == "mission":
		if direction > 0:
			return int(_kt_pick[0]) == 0
		return int(_kt_pick[0]) == 1 and _kt_object_moved
	if item in KONTOR_ARMORY:
		return pair == 0 and not (item == "guns" and kontor_guns_off())
	if _kt_fort:
		return false
	var view: Dictionary = world.ship_view(fleet, kontor_ship)
	if pair == 0:
		if direction > 0:
			return world.stock(port, kontor_seller, item) > 0 and world.goods_room(view, item) > 0 and world.visit_price(_kt_port, _kt_fleet, item, kontor_seller) <= world.gold
		return _visit_count(world, "bought", item) > 0 or (kontor_seller == "player" and world.cargo_amount(view, item) > 0)
	if direction > 0:
		return world.cargo_amount(view, item) > 0 and world.unit_sell_price(port, item) > 0
	return _visit_count(world, "sold", item) > 0


## FUN_0007a2b0: over a pair [Einkauf] or [Verkauf], the good, its price, and in font 9 the mean
## price (FUN_000d10d0) after the sign; a store has only the head and its price.
func _kontor_trade_text(world: World, port: Dictionary, fleet: Dictionary, item: String, pair: int) -> void:
	var at: Vector2 = KONTOR_TRADE_AT[pair]
	var lines: Array = [[GameText.text("MAIN", "Einkauf" if pair == 0 else "Verkauf"), KONTOR_TRADE_HEAD, 0, HORIZONTAL_ALIGNMENT_CENTER]]
	var price := 0
	if item == "mission":
		# Seen on the real game: the object's name under [Einkauf], at 0 (0x27710 prints the number and
		# the coin sign, 0x1674a1).
		var kind := str(world.missions.current().get("object", "")) if int(_kt_pick[0]) == 0 else str(Missions.shown_object(fleet, kontor_ship).get("kind", ""))
		lines.append([Missions.kind_name(kind), KONTOR_TRADE_NAME, 0, HORIZONTAL_ALIGNMENT_CENTER])
		# 1.3 0x119d10 (read 2026-12-20, issue #56): the price is 0 but for chests, count x 10000
		# (0x119d40..0x119d7b), under the object's name (0x9bb10, SOBJNAME) and with no mean price
		# (+0x309 hidden). So another seat's object over the Market's pair reads its name at 0.
		var cell := Missions.shown_object(fleet, kontor_ship)
		if pair == 1 and str(cell.get("kind", "")) == "schatz":
			price = int(cell.get("count", 0)) * Balance.CHEST_WORTH
	elif item in KONTOR_ARMORY:
		match item:
			"provisions":
				# As ArmoryTrade charges it: a week for each manned ship's crew, or the first
				# ship's one ration when none is manned.
				var shown_ships: Array = world.ship_view(fleet, kontor_ship).get("ships", [])
				for ship in shown_ships:
					price += int(ship.get("crew", 0)) * Balance.PROVISION_PRICE
				if price == 0 and not shown_ships.is_empty():
					price = Balance.PROVISION_PRICE
			"crew":
				price = Balance.SAILOR_PRICE
			"shot":
				price = Balance.SHOT_PRICE
			"guns":
				var ships: Array = fleet.get("ships", [])
				price = Balance.gun_price(int(ships[kontor_ship].get("gun_type", 1))) if kontor_ship >= 0 and kontor_ship < ships.size() else 0
	else:
		price = world.visit_price(_kt_port, _kt_fleet, item, kontor_seller) if pair == 0 else world.unit_sell_price(port, item)
		lines.append([str(world.goods.get(item, {}).get("name", item)), KONTOR_TRADE_NAME, 0, HORIZONTAL_ALIGNMENT_CENTER])
		lines.append(["ø " + Balance.coin(Balance.goods_price(int(world.goods[item]["base_price"]), world.price_word)), KONTOR_TRADE_MEAN, 9, HORIZONTAL_ALIGNMENT_RIGHT])
	lines.append([Balance.coin(price), KONTOR_TRADE_PRICE, 0, HORIZONTAL_ALIGNMENT_RIGHT])
	for line in lines:
		var label := Label.new()
		label.text = str(line[0])
		label.position = at + Vector2(-34, float(line[1]))
		label.size = Vector2(112, 18)
		label.horizontal_alignment = int(line[3]) as HorizontalAlignment
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label_font(label, int(line[2]))
		_fit.add_child(label)


## FUN_0007a0a0 (1.3 0x119780): one on the click, then one more each repeat while held, each with
## the change sound (0x119814).
func _kontor_arrow(frame: int, at: Vector2, tip: String, pair: int, direction: int) -> TextureButton:
	return _held_arrow(frame, at, tip, func(amount: int) -> void:
		Voices.ui("change")
		_kontor_move(pair, direction, amount))


## Pair 0 is Storage to the ship (buy, or undo a purchase); pair 1 is the ship to the
## market (sell, or undo a sale). The chosen item must sit in a column of that pair.
func _kontor_move(pair: int, direction: int, amount: int) -> void:
	var item := str(_kt_pick[1])
	if item == "mission":
		# 0x7aa37: the object stands in the cell until the kontor closes, so it can go back on the
		# visit that moved it; after that it stays aboard (FUN_00088720 has no way back).
		if pair == 0 and direction > 0 and int(_kt_pick[0]) == 0:
			_kt_object_moved = true
			_kt_pick = [1, "mission"]
			# To the marked ship, or the fleet's first that takes it (0x11c0e0).
			trade_requested.emit("mission", "", kontor_ship)
		elif pair == 0 and direction < 0 and int(_kt_pick[0]) == 1 and _kt_object_moved:
			_kt_object_moved = false
			_kt_pick = [0, "mission"]
			trade_requested.emit("mission_back", "", 0)
		elif pair == 1 and direction > 0 and _kontor_market_object(_kt_fleet_dict()):
			# Into the Market: the whole cell at once, chests sold, another seat's object gone (Commands.SellChests).
			_kt_pick = [2, "mission"]
			trade_requested.emit("chests", "", kontor_ship)
		return
	if item == "" or (pair == 1 and item in KONTOR_ARMORY):
		return
	if item == "guns" and kontor_guns_off():
		return
	if item in KONTOR_ARMORY:
		trade_requested.emit(("fort_" if _kt_fort else "armory_") + item, item, amount * direction)
		return
	if _kt_fort:
		return
	if pair == 0:
		if direction > 0:
			trade_requested.emit("buy", item, amount)
		elif kontor_seller == "player":
			# FUN_00077800: into the own kontor there is no limit but the hold, and no price.
			trade_requested.emit("store", item, amount)
		else:
			trade_requested.emit("return", item, mini(amount, _visit_count(_kt_world, "bought", item)))
	else:
		if direction > 0:
			trade_requested.emit("sell", item, amount)
		else:
			trade_requested.emit("buyback", item, mini(amount, _visit_count(_kt_world, "sold", item)))


## What this visit has bought from the shown seller ("bought") or sold to the market ("sold") of
## an item, which the back arrow can undo (World.kontor_visit).
func _visit_count(world: World, book: String, item: String) -> int:
	var key := "%s|%s" % [kontor_seller, item] if book == "bought" else item
	var held: Array = (world.visit_here(_kt_port, _kt_fleet).get(book, {}) as Dictionary).get(key, [0, 0])
	return int(held[0])


## FUN_0008a890: four rows at (255, 67), 29 apart, Tempo, Ladung, Schaeden, Lecks, with a text 91
## wide and a bar 30 wide at +98, +12.
## The fort's two rows, seen on the real game: the expansion in red and the damage.
func _kontor_fort_status(port: Dictionary) -> void:
	var level := int(port.get("fort_level", 0))
	var rows := [
		[GameText.text("MAIN", "Ausbaustufe"), level, clampf(float(level) / 10.0, 0.0, 1.0), Harbor.GAUGE_RED],
		[GameText.text("MAIN", "Schaeden"), int(port.get("fort_damage", 0)), clampf(float(port.get("fort_damage", 0)) / 100.0, 0.0, 1.0), Harbor.GAUGE_RED],
	]
	for index in rows.size():
		var row: Array = rows[index]
		var at := KONTOR_STATUS + Vector2(0, KONTOR_STATUS_STEP * index)
		var text := Label.new()
		text.text = str(row[0])
		text.position = at - Vector2(0, KONTOR_LIFT)
		text.size = Vector2(91, 18)
		text.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label_font(text, 0)
		_fit.add_child(text)
		var number := Label.new()
		number.text = str(row[1])
		number.position = at + Vector2(98, 12 - KONTOR_LIFT)
		number.size = Vector2(30, 18)
		number.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label_font(number, 0)
		_fit.add_child(number)
		_kontor_gauge(at + KONTOR_GAUGE, float(row[2]), row[3])


func _kontor_status(world: World, fleet: Dictionary, at_start := KONTOR_STATUS, number_left := false) -> void:
	if fleet.is_empty():
		return
	var damage := 0
	var leaks := 0
	var tons := 0
	var ships: Array = fleet.get("ships", [])
	for ship in ships:
		damage += int(ship.get("damage", 0))
		leaks += int(ship.get("leaks", 0))
		tons += world.ship_hold_tons(ship)
	# FUN_0008ac10, 0x8aed0, 0x8b1c0, 0x8b450: the speed, the load (FUN_000d5db0: the share of the
	# holds in use, each hold ((sail × base) >> 3 + base) / 10 × 10 from the bases at 0x19327c, as
	# Balance.hold_tons), and the damage and leaks. FUN_0008aed0 draws the load red once nothing is
	# free (FUN_000d6180).
	var numbers := [
		int(world.calm_pace(fleet)), tons, roundi(float(damage) / maxi(1, ships.size())), leaks,
	]
	var rows := HoldBoard.rows(world, fleet)
	# The real board's load is a share: 60 beside a gauge at 60 percent.
	numbers[1] = roundi(float(rows[1][1]) * 100.0)
	for index in numbers.size():
		var at := at_start + Vector2(0, KONTOR_STATUS_STEP * index)
		var row: Array = rows[index]
		var text := Label.new()
		text.text = str(row[0])
		text.position = at - Vector2(0, KONTOR_LIFT)
		text.size = Vector2(91, 18)
		text.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label_font(text, 0)
		_fit.add_child(text)
		var number := Label.new()
		number.text = str(numbers[index])
		# FUN_0008a9c0: the number at +98, +12, or -36, +12 by the mode at +8.
		number.position = at + Vector2(-36 if number_left else 98, 12 - KONTOR_LIFT)
		number.size = Vector2(30, 18)
		if number_left:
			number.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		number.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label_font(number, 0)
		_fit.add_child(number)
		var colors: Array = row[2]
		if index == 1 and world.free_cargo(fleet) < 1:
			colors = Harbor.GAUGE_RED
		_kontor_gauge(at + KONTOR_GAUGE, clampf(float(row[1]), 0.0, 1.0), colors)


func _kontor_gauge(at: Vector2, done: float, colors: Array) -> void:
	var fill := roundi(done * KONTOR_GAUGE_WIDTH)
	for line in 4:
		var back := ColorRect.new()
		back.color = Harbor.GAUGE_EMPTY[line]
		back.position = at + Vector2(0, line)
		back.size = Vector2(KONTOR_GAUGE_WIDTH, 1)
		back.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_fit.add_child(back)
		if fill <= 0:
			continue
		var bar := ColorRect.new()
		bar.color = colors[line]
		bar.position = at + Vector2(0, line)
		bar.size = Vector2(fill, 1)
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_fit.add_child(bar)


func _kontor_toolbar(fleet: Dictionary) -> void:
	var fleet_id := str(fleet["id"])
	var buttons := [[3, "Fit the fleet out", "outfit"]]
	if _kt_fort:
		buttons = [[3, "Fit the fort out", "fort_outfit"], [-4, "Gun size", "fort_gun"]]
	elif kontor_ship >= 0:
		buttons = [[3, "Fit the ship out", "ship_outfit"], [-4, "Gun size", "ship_gun"]]
	else:
		buttons.append_array([[0, "Share the crew", "crew"], [1, "Share the provisions", "provisions"], [2, "Share the shot", "shot"]])
	for index in buttons.size():
		var spec: Array = buttons[index]
		var button := TextureButton.new()
		if int(spec[0]) < 0:
			# Kanonengroesse1 is HCOMMS frame 4 (0x728ec).
			button.texture_normal = Style.sheet_region("res://assets/harbor/hcomms.png", -int(spec[0]), Vector2i(24, 24), 5)
			button.texture_hover = Style.sheet_region("res://assets/harbor/hcomms_lit.png", -int(spec[0]), Vector2i(24, 24), 5)
		else:
			button.texture_normal = Style.gcomms_icon(int(spec[0]), false)
			button.texture_hover = Style.gcomms_icon(int(spec[0]), true)
		button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		# Sharing needs a second ship.
		if str(spec[2]) in ["crew", "provisions", "shot"] and (fleet["ships"] as Array).size() < 2:
			button.disabled = true
			Style.engrave(button)
		button.position = KONTOR_TOOLBAR + Vector2(30 * index, 0)
		button.size = Vector2(24, 24)
		button.tooltip_text = str(spec[1])
		button.focus_mode = Control.FOCUS_NONE
		var what := str(spec[2])
		if what == "outfit":
			button.pressed.connect(outfit_requested.emit.bind(fleet_id))
		elif what.begins_with("fort_") or what.begins_with("ship_"):
			button.pressed.connect(trade_requested.emit.bind(what, "", 1))
		else:
			button.pressed.connect(trade_requested.emit.bind("share", what, 0))
		_fit.add_child(button)


## The door edge and the title. Everything else is laid over the inner block.
func _kontor_frame(title_text := "Kontor") -> void:
	door_clicks = true
	var exit := Button.new()
	exit.flat = true
	exit.focus_mode = Control.FOCUS_NONE
	exit.size = Vector2(640, 480)
	exit.set_meta("cursor", Style.CURSOR_DOOR)
	var bare := StyleBoxEmpty.new()
	for state in ["normal", "hover", "pressed", "focus"]:
		exit.add_theme_stylebox_override(state, bare)
	# The door clicks as it is taken: the kontor's 0x11062e, the transfer's 0xae9c5.
	exit.pressed.connect(func() -> void:
		Voices.ui()
		closed.emit())
	_fit.add_child(exit)
	Style.spread_exits(_fit, _root.size)
	var inside := Control.new()
	inside.position = Vector2(KONTOR_EDGE, KONTOR_EDGE)
	inside.size = Vector2(640, 480) - Vector2(KONTOR_EDGE, KONTOR_EDGE) * 2.0
	inside.mouse_filter = Control.MOUSE_FILTER_STOP
	inside.set_meta("cursor", Style.CURSOR_ARROW)
	inside.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			scene_click(inside.position + event.position))
	_fit.add_child(inside)
	var title := Label.new()
	title.text = title_text
	title.position = KONTOR_TITLE.position
	title.size = KONTOR_TITLE.size
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(title, 4)
	_fit.add_child(title)


## A click on the bare picture, at a point of the 640 x 480 screen. The kontor's (1.3 0x110230,
## the scene 0x230c) lets the marked ship go (0x1105de) and chooses the whole fleet (0x110602);
## the transfer's (0xae240, the picture 0x23f8) lets go of the marked ship on the side the click
## is on (x over 320 the right, 0xae99e). Each clicks; with no ship marked nothing happens.
func scene_click(at: Vector2) -> void:
	if _transfer_shown:
		var side := 1 if at.x > 320.0 else 0
		if int(_tr_ship[side]) < 0:
			return
		Voices.ui()
		_tr_ship[side] = -1
		_tr_item[side] = ""
		transfer_requested.emit(null)
		return
	if kontor_ship < 0 or _kt_world == null:
		return
	Voices.ui()
	kontor_ship = -1
	_kt_pick = [-1, ""]
	show_market(_kt_world, _kt_port, _kt_fleet)


## FUN_00073940: the fleet's ships on the water, TSHIPS at (420, 66) plus the transfer screen's
## slots. A click marks a ship (+0x88), and the kontor then works on that ship alone.
func _kontor_ships(world: World, fleet: Dictionary) -> void:
	var ships: Array = fleet.get("ships", [])
	var slots := World.ship_slots(fleet)
	for slot in TRANSFER_SLOTS.size():
		var index := slots.find(slot)
		if index < 0:
			continue
		var type := str(ships[index].get("type", ""))
		var frame := Style.tships_frame(ships[index], true)
		var ship := TextureButton.new()
		var lit := _lit_ship(0, kontor_ship) == index
		var sheet := "res://assets/transfer/tships_lit.png" if lit else "res://assets/transfer/tships.png"
		ship.texture_normal = Style.sheet_region(sheet, frame, Vector2i(50, 40), 12)
		ship.texture_hover = Style.sheet_region("res://assets/transfer/tships_lit.png", frame, Vector2i(50, 40), 12)
		ship.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		ship.position = KONTOR_SHIPS + TRANSFER_SLOTS[slot]
		ship.size = Vector2(50, 40)
		ship.tooltip_text = str(world.ships.get(type, {}).get("name", type))
		ship.focus_mode = Control.FOCUS_NONE
		# 1.3 0x1107d0: marking a ship clicks (0x1108c0), and so does letting the marked one go (0x11085f).
		ship.pressed.connect(func() -> void:
			Voices.ui()
			kontor_mark(index))
		# The marked ship (+0x88) is lit through FUN_000e3cc0, so it blinks.
		if lit:
			var lit_ship := ship.texture_normal
			var plain_ship := Style.sheet_region("res://assets/transfer/tships.png", frame, Vector2i(50, 40), 12)
			Style.blink(ship, func(on: bool) -> void: ship.texture_normal = lit_ship if on else plain_ship)
		_fit.add_child(ship)


## 1.3 0xcd240 (Game._start_sweep) on the kontor's ships or a side of the transfer: while it runs
## only the ship it has come to is lit there (0xccf30), and the rest of the screen stays; -1 ends
## it and the marked ship is lit again.
var _swept: Array = []


func sweep_light(index: int, side := 0) -> void:
	_swept = [] if index < 0 else [side, index]
	if not is_visible_in_tree():
		return
	if _transfer_shown:
		if _tr_world != null:
			refresh_transfer(_tr_world)
	elif _kt_world != null:
		show_market(_kt_world, _kt_port, _kt_fleet)


func _lit_ship(side: int, marked: int) -> int:
	if _swept.is_empty():
		return marked
	return int(_swept[1]) if int(_swept[0]) == side else marked


## The marked ship again goes back to the fleet. Marking a ship leaves the fort.
func kontor_mark(index: int) -> void:
	kontor_ship = -1 if kontor_ship == index else index
	_kt_fort = false
	_kt_pick = [-1, ""]
	show_market(_kt_world, _kt_port, _kt_fleet)


## FUN_000b7cc0 and FUN_000b8210: the gold and the date in the top corners, over the picture.
func _kontor_purse(world: World) -> void:
	for side in 2:
		var label := Label.new()
		label.text = Balance.coin(world.gold) if side == 0 else world.date_text()
		var rect := KONTOR_GOLD if side == 0 else KONTOR_DATE
		label.position = rect.position
		label.size = rect.size
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT if side == 0 else HORIZONTAL_ALIGNMENT_RIGHT
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label_font(label, 3)
		_fit.add_child(label)


func _kontor_selector(world: World, port_id: String, fleet: Dictionary) -> void:
	var in_port: Array = []
	for other in world.fleets:
		if str(other.get("port_id", "")) == port_id:
			in_port.append(str(other["id"]))
	var at := in_port.find(str(fleet["id"]))
	# A fleet not (or no longer) in the port has no neighbours to step to.
	if at < 0:
		in_port = [str(fleet["id"])]
		at = 0
	var name_label := Label.new()
	name_label.text = str(fleet.get("name", "Fleet"))
	name_label.position = KONTOR_SELECTOR + Vector2(-171, 0)
	name_label.size = Vector2(104, 20)
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	name_label.clip_text = true
	name_label.mouse_filter = Control.MOUSE_FILTER_STOP
	name_label.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			kontor_rename())
	Style.label(name_label, 16)
	_kontor_name = name_label
	name_label.tooltip_text = GameText.text("MOUSE", "Flottenname")
	_fit.add_child(name_label)
	# FUN_0008a4b0: the pair stays on the plank, switched off while there is one fleet.
	for side in 2:
		var step := -1 if side == 0 else 1
		var to := str(in_port[posmod(at + step, in_port.size())])
		var arrow := _side_arrow(8 + side, KONTOR_SELECTOR + Vector2(5 + 33 * side, 4), "Previous fleet" if side == 0 else "Next fleet",
			func() -> void:
				# 1.3 plays "next" twice: the arrow (0x110403, 0x110434), then the step to the
				# other fleet (0x1109d0, at 0x110a14), each on a voice of its own (issue #25): 0xcc760 plays slot 8 unlooped with take (0x829c0 → 0x7fc10), which takes a free voice.
				stepped.emit()
				stepped.emit()
				fleet_switched.emit(to))
		arrow.disabled = in_port.size() < 2
		if arrow.disabled:
			Style.engrave(arrow)
		_fit.add_child(arrow)
	# Flotte: back to the whole fleet (0x73f1b clears the marked ship +0x88).
	var flotte := TextureRect.new()
	flotte.texture = Style.sheet_region("res://assets/kontor/tcomms.png", 4, Vector2i(24, 24), 5)
	# FUN_00074070 and FUN_00074150 light it (+0x2502) while the whole fleet is chosen, so it
	# blinks; marking a ship or the fort puts it back to plain.
	if kontor_ship < 0 and not _kt_fort:
		var plain_flotte := flotte.texture
		var lit_flotte := Style.sheet_region("res://assets/kontor/tcomms_lit.png", 4, Vector2i(24, 24), 5)
		Style.blink(flotte, func(on: bool) -> void: flotte.texture = lit_flotte if on else plain_flotte)
	flotte.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	flotte.position = KONTOR_SELECTOR + Vector2(60, 0)
	flotte.tooltip_text = "Fleet"
	flotte.mouse_filter = Control.MOUSE_FILTER_STOP
	# 1.3 0x110700: with the whole fleet not chosen, the marked ship (0x110779) and the fort
	# (0x110790) are let go and the whole fleet chosen with a click (0x1107a7); else nothing.
	flotte.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			if kontor_ship < 0 and not _kt_fort:
				return
			Voices.ui()
			if _kt_fort:
				_kt_pick = [-1, ""]
			kontor_ship = -1
			_kt_fort = false
			show_market(world, port_id, str(fleet["id"])))
	_fit.add_child(flotte)


## Opens the transfer screen with left on the left and the next fleet at its place (or a new one)
## on the right, in a harbor or at sea. The clipboard starts empty.
func show_transfer(world: World, port_id: String, left: String) -> void:
	# A transfer opens with no slot going down: one scuttled on another went with it.
	stop_sinking()
	_tr_port = port_id
	_tr_prize = []
	var opener := world.fleet_by_id(left)
	_tr_home = _place_of(world, opener)
	# The background goes by the local wind where the fleet lies, at sea too (FUN_000d7540).
	_tr_at = Vector2(world.port_by_id(port_id).get("map", Vector2.ZERO)) if port_id != "" else world.fleet_position(opener)
	var in_port := _fleets_here(world)
	var right := ""
	for fleet_id in in_port:
		if fleet_id != left:
			right = fleet_id
			break
	_tr_fleets = [left, right]
	_tr_ship = [-1, -1]
	_tr_item = ["", ""]
	refresh_transfer(world)


## 1.3 0x78410 → 0xae9e0: the transfer after the treasure's board, the fleet on the left and the
## prize's empty record on the right (here an empty side), the chests on the clipboard.
func show_treasure(world: World, left: String) -> void:
	stop_sinking()
	var opener := world.fleet_by_id(left)
	_tr_port = str(opener.get("port_id", ""))
	_tr_prize = []
	_tr_home = _place_of(world, opener)
	_tr_at = world.fleet_position(opener)
	_tr_fleets = [left, ""]
	_tr_ship = [-1, -1]
	# 1.3 0xad4a8..0xad4c3: the setup chooses the clipboard's object when it holds one (0xaa700),
	# so the chests' name stands over both pairs as the transfer opens.
	var chests := "mission" if not world.clipboard_object.is_empty() else ""
	_tr_item = [chests, chests]
	refresh_transfer(world)


## The transfer after a won sea battle (FUN_00095ce0 from FUN_00029450): the winner on the
## left and the "Prise" fleet on the right, wherever the battle was.
func show_prize(world: World, winner: String, prize: String) -> void:
	stop_sinking()
	_tr_port = ""
	_tr_at = world.fleet_position(world.fleet_by_id(prize))
	_tr_home = _place_of(world, world.fleet_by_id(winner))
	_tr_prize = [winner, prize]
	_tr_fleets = [winner, prize]
	_tr_ship = [-1, -1]
	_tr_item = ["", ""]
	refresh_transfer(world)


## The two fleets on the transfer screen, "" for an empty side.
func transfer_fleet_ids() -> Array:
	return _tr_fleets.duplicate()


## 1.3 0xaeedf..0xaef6f: a ship at damage 100 in either fleet that still holds men, stores, shot,
## guns or goods (0x14c60) would be lost with them at the close.
func wreck_holds_value(world: World) -> bool:
	for fleet_id in _tr_fleets:
		for ship in world.fleet_by_id(str(fleet_id)).get("ships", []):
			if int(ship.get("damage", 0)) < 100:
				continue
			var loads := 0
			for amount in (ship.get("cargo", {}) as Dictionary).values():
				loads += int(amount)
			if Balance.load_tons(int(ship.get("crew", 0)), int(ship.get("provisions", 0)), int(ship.get("guns", 0)), int(ship.get("gun_type", 1)), int(ship.get("shot", 0)), loads) > 0:
				return true
	return false


func transfer_done(world: World, command: RefCounted) -> void:
	if command is Commands.MoveShip or command is Commands.SinkShip or command is Commands.SwapShips:
		_tr_ship = [-1, -1]
	for side in 2:
		if world.fleet_by_id(str(_tr_fleets[side])).is_empty():
			_tr_fleets[side] = ""
	# A ship moved to "new fleet" founds one; show it on that side.
	if command is Commands.MoveShip:
		var move: Commands.MoveShip = command
		if not _tr_prize.is_empty() and move.to_fleet not in _tr_prize:
			_tr_prize.append(move.to_fleet)
		for side in 2:
			if str(_tr_fleets[side]) == "" and move.to_fleet != str(_tr_fleets[1 - side]):
				_tr_fleets[side] = move.to_fleet
	refresh_transfer(world)


## 1.3 0xaeb5b..0xaec8a: the transfer's sea is TBACK03, the breeze; with the storm option
## (from level 2, 0x1a74ad) TBACK02 at a local wind of 14 or more and TBACK01, the flat calm,
## under 2. The remake had the calm and the breeze the other way round (read 2026-12-18).
static func transfer_sea(world: World, at: Vector2) -> String:
	if world.difficulty < Balance.STORM_LEVEL:
		return "03"
	var wind := world.local_wind_strength(at)
	if wind >= 14:
		return "02"
	return "01" if wind < 2 else "03"


func refresh_transfer(world: World) -> void:
	_tr_world = world
	_tr_ship_buttons = [{}, {}]
	_transfer_shown = true
	help_place = "Transfer"
	_use_picture("res://assets/transfer/tback%s.png" % transfer_sea(world, _tr_at))
	_kontor_frame(GameText.text("MAIN", "Transfer"))
	_kontor_purse(world)
	for side in 2:
		_transfer_side(world, side)
	_transfer_column(world, 1, world.clipboard, "clip")
	for side in 2:
		var at := TRANSFER_ARROWS[side]
		var into_clip := 9 if side == 0 else 8
		var out_clip := 8 if side == 0 else 9
		var mark := TextureRect.new()
		mark.texture = Style.gcomms_icon(21, false)
		mark.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		mark.position = at + Vector2(26, -4)
		mark.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_fit.add_child(mark)
		var to_clip := _held_arrow(into_clip, at + Vector2(66 if side == 0 else 6, 0), "To the clipboard", func(step: int) -> void: _transfer_load(side, -step))
		var from_clip := _held_arrow(out_clip, at + Vector2(6 if side == 0 else 66, 0), "From the clipboard", func(step: int) -> void: _transfer_load(side, step))
		for arrow: TextureButton in [to_clip, from_clip]:
			_fit.add_child(arrow)
		# Seen on the real game: an arrow is lit only while there is something for it to move, and
		# the chosen item's name stands over both pairs.
		var picked := str(_tr_item[side])
		if picked == "" or int((_tr_loads[side] as Dictionary).get(picked, 0)) <= 0:
			_dull(to_clip)
		# Seen on 1.3 2026-12-20: toward the treasure's empty side, with no ship to take them, both
		# arrows are dull; the object needs a ship whose cell is free (0x11bf30).
		var ships: Array = world.fleet_by_id(str(_tr_fleets[side])).get("ships", [])
		var takes := ships.any(func(ship: Dictionary) -> bool: return Missions.takes_object(ship)) if picked == "mission" else not ships.is_empty()
		if picked == "" or int(world.clipboard.get(picked, 0)) <= 0 or not takes:
			_dull(from_clip)
		if picked != "":
			for arrows_at in TRANSFER_ARROWS:
				var name_label := Label.new()
				var store: String = {"provisions": "Proviant", "crew": "Mannschaft", "shot": "Munition"}.get(picked, "")
				if picked == "mission":
					var named: Dictionary = _tr_cells[side] if not (_tr_cells[side] as Dictionary).is_empty() else world.clipboard_object
					name_label.text = Missions.kind_name(str(named.get("kind", "")))
				elif store != "":
					name_label.text = GameText.text("MAIN", store)
				else:
					name_label.text = str(world.goods.get(picked, {}).get("name", picked))
				name_label.position = arrows_at + Vector2(-23, -86)
				name_label.size = Vector2(120, 18)
				name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
				name_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
				Style.label_font(name_label, 0)
				_fit.add_child(name_label)
	_restore_sinkers()


## 1.3 0xacf40: the list has "ny flåte" for a free record of the twenty, at sea as in a harbor, and
## in a berth only while fewer than five of the nation's fleets lie there (World.room_for_fleet).
func _new_fleet_offered(world: World) -> bool:
	var beside := world.fleet_by_id(str(_tr_fleets[0]))
	if beside.is_empty():
		beside = world.fleet_by_id(str(_tr_fleets[1]))
	if beside.is_empty():
		return true
	return world.room_for_fleet(beside) == ""


## The place of a fleet as World.same_place reads it, kept while the screen is open.
static func _place_of(world: World, fleet: Dictionary) -> Dictionary:
	return {"port_id": str(fleet.get("port_id", "")), "at_gate": bool(fleet.get("at_gate", false)), "anchor": world.fleet_position(fleet)}


## 1.3 0xacf40: the nation's fleets at the place the screen was opened at (0x9b600: one point, and
## both berthed or both not), in a harbor or at sea; after a battle the prize and the winner too.
func _fleets_here(world: World) -> Array:
	var found: Array = []
	for fleet in world.fleets:
		if str(fleet["id"]) in _tr_prize or (not _tr_home.is_empty() and world.same_place(fleet, _tr_home)):
			found.append(str(fleet["id"]))
	return found


func _transfer_side(world: World, side: int) -> void:
	var fleet := world.fleet_by_id(str(_tr_fleets[side]))
	var choices: Array = _fleets_here(world)
	choices.erase(str(_tr_fleets[1 - side]))
	var new_offered := _new_fleet_offered(world)
	if new_offered:
		choices.append("")
	var at := choices.find(str(_tr_fleets[side]))
	var origin := TRANSFER_SELECTORS[side]
	var name_label := Label.new()
	name_label.text = str(fleet.get("name", "")) if not fleet.is_empty() else (GameText.text("MAIN", "neue Flotte") if new_offered else "")
	# The names stand over the ships (the video of 1.3).
	name_label.position = TRANSFER_NAMES[side]
	name_label.size = Vector2(150, 20)
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	name_label.clip_text = true
	name_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(name_label, 0)
	_fit.add_child(name_label)
	# 1.3 0xae4ef: the selector's name (+0x20f0's +0x3a3), with a fleet on the side (0xcd400),
	# renames the fleet (0x6f760).
	_renames(name_label, world, fleet, -1, 0, _redraw_transfer)
	var first := origin + Vector2(38 if side == 0 else 5, 4)
	var second := origin + Vector2(68 if side == 0 else 38, 4)
	var step_to := func(step: int) -> String: return str(_tr_fleets[side]) if choices.is_empty() else str(choices[posmod(at + step, choices.size())])
	var previous := _side_arrow(8, first, "Previous fleet", _transfer_step.bind(side, step_to.call(-1)))
	var next := _side_arrow(9, second, "Next fleet", _transfer_step.bind(side, step_to.call(1)))
	# Greyed on the real game with no other fleet to take: a lone fleet can't step to "ny flåte".
	var lone := choices.size() < 2 or (choices.size() == 2 and str(_tr_fleets[side]) != "" and str(_tr_fleets[1 - side]) == "")
	for arrow: TextureButton in [previous, next]:
		_fit.add_child(arrow)
		if lone:
			_dull(arrow)
	var whole := TextureButton.new()
	whole.texture_normal = Style.sheet_region("res://assets/kontor/tcomms.png", 4, Vector2i(24, 24), 5)
	whole.texture_hover = Style.sheet_region("res://assets/kontor/tcomms_lit.png", 4, Vector2i(24, 24), 5)
	whole.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	whole.position = origin + Vector2(0 if side == 0 else 60, 0)
	whole.size = Vector2(24, 24)
	whole.tooltip_text = "The whole fleet"
	whole.focus_mode = Control.FOCUS_NONE
	# 1.3 0xae180: with a fleet on the side the Flotte symbol lets the marked ship go (0xae20d) and
	# chooses the whole fleet with a click (0xae222).
	whole.pressed.connect(func() -> void:
		if not fleet.is_empty():
			Voices.ui()
		_transfer_mark(side, -1))
	# FUN_00093760 lights the Flotte symbol (+0x272) while the whole fleet is chosen, so it blinks.
	if not fleet.is_empty() and int(_tr_ship[side]) < 0:
		var lit_whole := whole.texture_hover
		var plain_whole := whole.texture_normal
		Style.blink(whole, func(on: bool) -> void: whole.texture_normal = lit_whole if on else plain_whole)
	_fit.add_child(whole)
	if fleet.is_empty():
		_transfer_notes(world, side, {})
		_transfer_empty_side(world, side)
		_tr_loads[side] = {}
		_tr_cells[side] = {}
		_transfer_column(world, 0 if side == 0 else 2, {}, str(side))
		return
	var ships: Array = fleet["ships"]
	if int(_tr_ship[side]) >= ships.size():
		_tr_ship[side] = -1
	var slots := World.ship_slots(fleet)
	for slot in TRANSFER_SLOTS.size():
		var index := slots.find(slot)
		if index < 0:
			continue
		var frame := Style.tships_frame(ships[index], side == 1)
		var marked := _lit_ship(side, int(_tr_ship[side])) == index
		var ship := TextureButton.new()
		ship.texture_normal = Style.sheet_region("res://assets/transfer/tships_lit.png" if marked else "res://assets/transfer/tships.png", frame, Vector2i(50, 40), 12)
		ship.texture_hover = Style.sheet_region("res://assets/transfer/tships_lit.png", frame, Vector2i(50, 40), 12)
		ship.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		ship.position = TRANSFER_SHIPS[side] + TRANSFER_SLOTS[slot]
		ship.size = Vector2(50, 40)
		ship.tooltip_text = str(world.ships.get(str(ships[index].get("type", "")), {}).get("name", ships[index].get("type", "")))
		ship.focus_mode = Control.FOCUS_NONE
		# 1.3 0xcd090 (from 0xae90d): marking a ship clicks, and so does letting the marked one go.
		ship.pressed.connect(func() -> void:
			Voices.ui()
			_transfer_mark(side, index))
		# The marked ship is lit through FUN_000e3cc0, so it blinks.
		if marked:
			var lit_ship := ship.texture_normal
			var plain_ship := Style.sheet_region("res://assets/transfer/tships.png", frame, Vector2i(50, 40), 12)
			Style.blink(ship, func(on: bool) -> void: ship.texture_normal = lit_ship if on else plain_ship)
		_fit.add_child(ship)
		_tr_ship_buttons[side][index] = ship
	# The button plank: the share buttons for the fleet, the ship buttons for a marked ship.
	var buttons := TRANSFER_BUTTONS[side]
	var fleet_id := str(fleet["id"])
	var marked_ship := int(_tr_ship[side])
	if marked_ship < 0:
		if ships.size() < 2:
			_transfer_dull_shares(buttons)
		else:
			var shares := [[0, "crew", "Share the crew"], [1, "provisions", "Share the provisions"], [2, "shot", "Share the shot"]]
			for index in shares.size():
				var share: Array = shares[index]
				_fit.add_child(_transfer_button("res://assets/ui/gcomms", int(share[0]), 12, buttons + Vector2(30 * index, 0), str(share[2]), Commands.SpreadFleet.new(fleet_id, str(share[1]))))
	else:
		var other := str(_tr_fleets[1 - side])
		var other_ship := int(_tr_ship[1 - side])
		if other_ship >= 0:
			_fit.add_child(_transfer_button("res://assets/kontor/tcomms", 0, 5, buttons, "Swap the two ships", Commands.SwapShips.new(fleet_id, marked_ship, other, other_ship)))
		_fit.add_child(_transfer_button("res://assets/kontor/tcomms", 1, 5, buttons + Vector2(30, 0), "Sink the ship", Commands.SinkShip.new(fleet_id, marked_ship)))
		if other != "" or new_offered:
			_fit.add_child(_transfer_button("res://assets/kontor/tcomms", 3 if side == 0 else 2, 5, buttons + Vector2(60, 0), "Move the ship to the other fleet", Commands.MoveShip.new(fleet_id, marked_ship, other)))
	# The load shown: the marked ship's, or the whole fleet's.
	var cargo_load := {}
	var shown: Array = ships if marked_ship < 0 else [ships[marked_ship]]
	var view := fleet.duplicate()
	view["ships"] = shown
	_kontor_status(world, view, TRANSFER_INFO[side], side == 1)
	_transfer_notes(world, side, view, marked_ship)
	for ship in shown:
		for good_id in (ship["cargo"] as Dictionary).keys():
			cargo_load[good_id] = int(cargo_load.get(good_id, 0)) + int(ship["cargo"][good_id])
		for store in KONTOR_ARMORY:
			cargo_load[store] = int(cargo_load.get(store, 0)) + int(ship.get(store, 0))
	# Item 0x14: the marked ship's object cell, or the fleet's first ship's that holds one (0x11bf90).
	var cell := Missions.shown_object(fleet, marked_ship)
	_tr_cells[side] = cell
	if not cell.is_empty() and Missions.kind_frame(str(cell["kind"])) > 0:
		cargo_load["mission"] = int(cell["count"])
	_tr_loads[side] = cargo_load
	_transfer_column(world, 0 if side == 0 else 2, cargo_load, str(side))


## 1.3's transfer close (0xadcf0 with 1, from the closing loop 0xaeffe): each ship of either side
## at damage 100 (+0x21) sinks with sink.wav (0xcc6a0), its slot's picture going down out of sight
## (0xcc880 starts it at 0x24, 0xcca00 takes a row off every tenth of a second, 0xcca2c), and the
## close waits until none sinks (0xade20, 0xccb70) or a key or click ends the wait (0x7b900). The
## ships sunk here are their slots' pictures only: the world scraps the wrecks as the transfer
## closes (CloseTransfer). Returns how many began to sink (issue #25).
func sink_wrecks(world: World) -> int:
	if not _transfer_shown:
		return 0
	_sinkers = _sinkers.filter(func(sinker: Dictionary) -> bool: return bool(sinker["keep"]))
	var started := 0
	for side in 2:
		var fleet := world.fleet_by_id(str(_tr_fleets[side]))
		var ships: Array = fleet.get("ships", [])
		for index in ships.size():
			if int((ships[index] as Dictionary).get("damage", 0)) < 100 or not (_tr_ship_buttons[side] as Dictionary).has(index):
				continue
			var button: TextureButton = _tr_ship_buttons[side][index]
			button.visible = false
			_start_sinker({"texture": button.texture_normal, "at": button.position, "width": button.size.x}, false)
			started += 1
	return started


## 1.3's scuttle (0xadc00, after the yes): the mark comes off (0xcce50) and the slot's ship goes
## down (0xcc880 at 0xadca1) while the board runs on, as the ship is freed at once (0x145d0 with
## 0xff, then the redraw +0x7c = 100). slot_picture takes the slot's plain picture before
## Commands.SinkShip empties it; sink_slot starts it going down once it has, kept across the
## board's redraws until it is gone (_restore_sinkers).
func slot_picture(world: World, fleet_id: String, index: int) -> Dictionary:
	var side := _tr_fleets.find(fleet_id)
	if not _transfer_shown or side < 0 or not (_tr_ship_buttons[side] as Dictionary).has(index):
		return {}
	var ships: Array = world.fleet_by_id(fleet_id).get("ships", [])
	if index >= ships.size():
		return {}
	var button: TextureButton = _tr_ship_buttons[side][index]
	return {"texture": Style.sheet_region("res://assets/transfer/tships.png", Style.tships_frame(ships[index], side == 1), Vector2i(50, 40), 12),
		"at": button.position, "width": button.size.x}


func sink_slot(picture: Dictionary) -> void:
	_start_sinker(picture, true)


## Whether a wreck is still going down.
func sinking() -> bool:
	return not _sinkers.is_empty()


## A key or click ends the close's wait (0x7b900): the wrecks are gone at once.
func stop_sinking() -> void:
	for sinker: Dictionary in _sinkers:
		if is_instance_valid(sinker["node"]):
			(sinker["node"] as Control).visible = false
	_sinkers = []
	if _sink_timer != null:
		_sink_timer.stop()


## A slot's picture ({texture, at, width}) going down; kept, a redraw of the transfer draws it again.
func _start_sinker(slot: Dictionary, keep: bool) -> void:
	var picture := slot["texture"] as AtlasTexture
	var sinker := {"node": null, "rows": SINK_ROWS, "keep": keep, "texture": picture, "at": slot["at"], "width": slot["width"],
		"height": picture.region.size.y, "region_top": picture.region.position.y}
	_add_sinker(sinker)
	_sinkers.append(sinker)
	if _sink_timer == null:
		_sink_timer = Timer.new()
		_sink_timer.wait_time = SINK_STEP
		_sink_timer.timeout.connect(_sink_step)
		add_child(_sink_timer)
	if _sink_timer.is_stopped():
		_sink_timer.start()


## The sinker's picture on the board, cut to the rows it has left.
func _add_sinker(sinker: Dictionary) -> void:
	var node := TextureRect.new()
	node.texture = (sinker["texture"] as AtlasTexture).duplicate()
	node.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(node)
	sinker["node"] = node
	_draw_sinker(sinker)


func _draw_sinker(sinker: Dictionary) -> void:
	var node: TextureRect = sinker["node"]
	var picture := node.texture as AtlasTexture
	# The picture's top part stands above the slot's foot, a row less each step.
	var shown := roundi(float(sinker["height"]) * int(sinker["rows"]) / SINK_ROWS)
	node.visible = shown > 0
	if shown > 0:
		picture.region = Rect2(picture.region.position.x, float(sinker["region_top"]), picture.region.size.x, shown)
		node.size = Vector2(float(sinker["width"]), shown)
		node.position = Vector2(sinker["at"]) + Vector2(0, float(sinker["height"]) - shown)


## A redraw of the transfer draws the scuttled ships still going down again, over the slots they
## left; the close's wrecks go with the redraw.
func _restore_sinkers() -> void:
	_sinkers = _sinkers.filter(func(sinker: Dictionary) -> bool: return _on_board(sinker) or bool(sinker["keep"]))
	for sinker: Dictionary in _sinkers:
		if not _on_board(sinker):
			_add_sinker(sinker)
		else:
			_fit.move_child(sinker["node"] as Node, -1)


## The sinker's picture is still on the board: a redraw takes its children off (_clear_fit).
func _on_board(sinker: Dictionary) -> bool:
	return is_instance_valid(sinker["node"]) and (sinker["node"] as Node).get_parent() == _fit


func _sink_step() -> void:
	if _transfer_shown:
		_restore_sinkers()
	else:
		_sinkers = _sinkers.filter(_on_board)
	for sinker: Dictionary in _sinkers:
		sinker["rows"] = int(sinker["rows"]) - 1
		_draw_sinker(sinker)
	_sinkers = _sinkers.filter(func(sinker: Dictionary) -> bool: return int(sinker["rows"]) > 0)
	if _sinkers.is_empty():
		_sink_timer.stop()


## A side with no fleet yet: the rows at nothing and the share buttons cut in the wood.
func _transfer_empty_side(world: World, side: int) -> void:
	_kontor_status(world, {"ships": [], "port_id": _tr_port, "wind": 1.0}, TRANSFER_INFO[side], side == 1)
	_transfer_dull_shares(TRANSFER_BUTTONS[side])


func _transfer_dull_shares(at: Vector2) -> void:
	for index in 3:
		var dull := TextureRect.new()
		dull.texture = Style.gcomms_icon(index, false)
		dull.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		dull.position = at + Vector2(30 * index, 0)
		dull.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.engrave(dull)
		_fit.add_child(dull)


## Under the arrows: the fleet's name, its order and the free tons ([Freiraum], [Tonne]).
## The side's panel (+0x2108): 0xa8120 for the fleet, its name and its order; 0xa8220 for a marked
## ship, its name cut to 14 (0x26cd0) and its hull ([1.Schiffstyp] .. [5.Schiffstyp], 0x16d223..).
## Then the free room of what is shown. Its name (+0x39b) renames the fleet (0x6f760, 0xae870) or
## the marked ship (0x6f830, 0xae8d0), with the name box's click only.
func _transfer_notes(world: World, side: int, fleet: Dictionary, marked_ship := -1) -> void:
	var empty := fleet.is_empty()
	var task_index := 0 if empty else clampi(int(fleet.get("task", 0)), 0, HoldBoard.Harbor.TASK_KEYS.size() - 1)
	var head := GameText.text("MAIN", "neue Flotte") if empty else str(fleet.get("name", ""))
	var kind := GameText.text("MAIN", HoldBoard.Harbor.TASK_KEYS[task_index])
	var whole := world.fleet_by_id(str(fleet.get("id", "")))
	var ship_shown := not empty and marked_ship >= 0 and marked_ship < (whole.get("ships", []) as Array).size()
	if ship_shown:
		var ship: Dictionary = whole["ships"][marked_ship]
		var hull := str(ship.get("type", ""))
		head = str(ship.get("name", world.ships.get(hull, {}).get("name", hull))).left(14)
		kind = GameText.text("MAIN", "%d.Schiffstyp" % (Balance.YARD_HULLS.find(hull) + 1)) if Balance.YARD_HULLS.has(hull) else str(world.ships.get(hull, {}).get("name", hull))
	var lines := [
		head,
		kind,
		GameText.text("MAIN", "Freiraum"),
		"%d%s" % [0 if empty else world.free_tons(fleet), GameText.text("MAIN", "Tonne")],
	]
	for index in lines.size():
		var note := Label.new()
		note.text = str(lines[index])
		note.position = TRANSFER_NOTES[side] + Vector2(0, TRANSFER_NOTE_STEP * index)
		note.size = Vector2(110, 18)
		note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		note.clip_text = true
		note.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label_font(note, 0)
		_fit.add_child(note)
		if index == 0 and not empty:
			_renames(note, world, whole, marked_ship if ship_shown else -1, 0, _redraw_transfer)


## An arrow that steps 1 on the click and one more on each repeat while held.
## Each step redraws the board and so frees the button it came from, so the timer lives on the board
## and looks at the mouse button itself, as the harbor's column arrows do.
func _held_arrow(frame: int, at: Vector2, tip: String, action: Callable) -> TextureButton:
	var button := _side_arrow(frame, at, tip, func() -> void: pass)
	for connection in button.pressed.get_connections():
		button.pressed.disconnect(connection["callable"])
	button.button_down.connect(func() -> void: _hold_start(action))
	button.button_up.connect(func() -> void:
		if _hold_timer != null:
			_hold_timer.stop())
	return button


func _hold_start(action: Callable) -> void:
	if _hold_timer == null:
		_hold_timer = Timer.new()
		_hold_timer.wait_time = HOLD_REPEAT
		add_child(_hold_timer)
		_hold_timer.timeout.connect(_hold_again)
	_hold_action = action
	_hold_step = 1
	_hold_timer.start()
	action.call(1)


func _hold_again() -> void:
	if not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or not is_visible_in_tree() or not _hold_action.is_valid():
		_hold_timer.stop()
		return
	_hold_step += 1
	_hold_action.call(_hold_step)


func _transfer_column(world: World, column: int, cargo_load: Dictionary, who: String) -> void:
	var items: Array = KONTOR_ARMORY.duplicate()
	items.append_array(world.goods.keys())
	for index in mini(items.size(), 19):
		var item := str(items[index])
		var count := int(cargo_load.get(item, 0))
		var origin := Vector2(GOOD_COLUMNS[column] + KONTOR_CELLS[index % 4], GOOD_ROWS[int(index / 4.0)])
		var armory := KONTOR_ARMORY_FRAMES.has(item)
		var chosen := item in _tr_item if who == "clip" else str(_tr_item[int(who)]) == item
		var button := _plank("", Rect2(origin, GOOD_CELL))
		button.icon = Style.armory_icon(int(KONTOR_ARMORY_FRAMES[item])) if armory else Style.good_icon(int(world.goods.get(item, {}).get("frame", 0)))
		button.expand_icon = false
		button.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		button.tooltip_text = str(KONTOR_ARMORY_NAMES.get(item, world.goods.get(item, {}).get("name", item)))
		# FUN_0008fa10 and FUN_000900b0 draw the chosen item lit (FUN_000e3cc0), so it blinks.
		if chosen:
			Style.blink(button, func(on: bool) -> void: button.modulate = Color(1.25, 1.25, 1.0) if on else Color.WHITE)
		if count == 0:
			Style.engrave(button)
		elif item in TRANSFER_STORES or not armory:
			if who == "clip":
				button.pressed.connect(_transfer_choose_clip.bind(item))
			else:
				button.pressed.connect(_transfer_choose.bind(int(who), item))
		_fit.add_child(button)
		if count == 0:
			continue
		var number := Label.new()
		number.text = str(count)
		# Seen on the real game: food reads in weeks on a fleet, and in hundreds on the clipboard.
		if item == "provisions":
			var men := int(cargo_load.get("crew", 0))
			@warning_ignore("integer_division")
			number.text = str((count + 50) / 100 if who == "clip" else Balance.store_weeks(count, men))
		number.position = origin + Vector2(-4, -20)
		number.size = Vector2(GOOD_CELL.x + 8, 16)
		number.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		number.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label_font(number, 0)
		_fit.add_child(number)
	# The twentieth cell, item 0x14: the object cell with its count.
	var cell: Dictionary = world.clipboard_object if who == "clip" else _tr_cells[int(who)]
	if int(cargo_load.get("mission", 0)) > 0 and not cell.is_empty() and Missions.kind_frame(str(cell["kind"])) > 0:
		_transfer_mission_cell(column, who, cell)


## The last plank cell of a transfer column, as the kontor's object slot.
func _transfer_mission_cell(column: int, who: String, cell: Dictionary) -> void:
	var origin := Vector2(GOOD_COLUMNS[column] + KONTOR_CELLS[3], GOOD_ROWS[4])
	var chosen := "mission" in _tr_item if who == "clip" else str(_tr_item[int(who)]) == "mission"
	var button := _plank("", Rect2(origin, GOOD_CELL))
	button.icon = Style.object_icon(Missions.kind_frame(str(cell["kind"])))
	button.expand_icon = false
	button.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.tooltip_text = Missions.kind_name(str(cell["kind"]))
	if chosen:
		Style.blink(button, func(on: bool) -> void: button.modulate = Color(1.25, 1.25, 1.0) if on else Color.WHITE)
	if str(cell["kind"]) == Missions.ESCORT_OBJECT:
		# 1.3 0xaa94f and 0xaad53: the cell of kind 15, the escort's, takes no choice.
		button.disabled = true
	elif who == "clip":
		button.pressed.connect(_transfer_choose_clip.bind("mission"))
	else:
		button.pressed.connect(_transfer_choose.bind(int(who), "mission"))
	_fit.add_child(button)
	var number := Label.new()
	# Seen on 1.3 2026-12-20: the count bare, "4" over four chests, like the goods.
	number.text = str(int(cell.get("count", 1)))
	number.position = origin + Vector2(-4, -20)
	number.size = Vector2(GOOD_CELL.x + 8, 16)
	number.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	number.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(number, 0)
	_fit.add_child(number)


func _transfer_button(sheet: String, frame: int, columns: int, at: Vector2, tip: String, command: RefCounted) -> TextureButton:
	var button := TextureButton.new()
	button.texture_normal = Style.sheet_region(sheet + ".png", frame, Vector2i(24, 24), columns)
	button.texture_hover = Style.sheet_region(sheet + "_lit.png", frame, Vector2i(24, 24), columns)
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.position = at
	button.size = Vector2(24, 24)
	button.tooltip_text = tip
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(transfer_requested.emit.bind(command))
	return button


## 0xae455, 0xae48a: an arrow sounds "next" and then steps the side (0xacd20).
func _transfer_step(side: int, fleet_id: String) -> void:
	stepped.emit()
	_transfer_pick(side, fleet_id)


func _transfer_pick(side: int, fleet_id: String) -> void:
	_tr_fleets[side] = fleet_id
	_tr_ship[side] = -1
	_tr_item[side] = ""
	transfer_requested.emit(null)


func _transfer_mark(side: int, index: int) -> void:
	_tr_ship[side] = -1 if int(_tr_ship[side]) == index else index
	_tr_item[side] = ""
	transfer_requested.emit(null)


## 1.3 0xaa700: choosing another item kind than the chosen one clicks (0xaaafe).
func _transfer_choose(side: int, item: String) -> void:
	if str(_tr_item[side]) != item:
		Voices.ui()
	_tr_item[side] = item
	transfer_requested.emit(null)


func _transfer_choose_clip(item: String) -> void:
	if str(_tr_item[0]) != item or str(_tr_item[1]) != item:
		Voices.ui()
	for side in 2:
		_tr_item[side] = item
	transfer_requested.emit(null)


## The arrows between a side's load and the clipboard move the chosen item.
func _transfer_load(side: int, amount: int) -> void:
	var chosen := str(_tr_item[side])
	if chosen == "":
		return
	var fleet_id := str(_tr_fleets[side])
	# Seen on the real game: the food moves a week of the side's crew at a time.
	if chosen == "provisions":
		amount *= maxi(1, int((_tr_loads[side] as Dictionary).get("crew", 0)))
	if amount > 0:
		amount = mini(amount, int(_tr_world.clipboard.get(chosen, 0)))
		if amount <= 0:
			return
	# Item 0x14 moves whole (MoveLoad), every chest at once.
	if chosen == "mission":
		amount = -1 if amount < 0 else 1
	transfer_requested.emit(Commands.MoveLoad.new(fleet_id, int(_tr_ship[side]), chosen, amount))


## Closes any branch of the book's tree, so the next page lists the topics.
func leave_branch() -> void:
	_info_dive = ""
	_tree_scroll = 0


## The information book. topic is one of INFO_TOPICS; pick is a fleet or port id shown
## under its topic.
## Whether a book page works the wealth out afresh as it is built (Commands.KeepWealth): 1 for
## every country in play, 0 for the viewer's own, -1 for none. 1.3's pages count their tabs from 1.
static func wealth_page(world: World, topic: String, pick: String, tab: int) -> int:
	if pick != "":
		return -1
	# 0x132210's first tab (0x132336), under the wealth goal ([0x1a6bf8] 2, 0x132c7a).
	if topic == "goal" and tab == 0 and world.goal == Balance.GOAL_WEALTH:
		return 1
	# 0x134bd0's first two tabs share 0x134c51.
	if topic == "countries" and tab < 2:
		return 1
	# 0x133710, its one tab.
	if topic == "finances" and tab == 0:
		return 0
	return -1


func show_info(world: World, topic := "goal", pick := "", tab := 0) -> void:
	if topic != _info_topic or pick != _info_pick or tab != _info_tab:
		_info_scroll = 0
		if _info_going_back:
			_info_going_back = false
		elif _info_topic != "":
			_info_trail.append([_info_topic, _info_pick, _info_tab])
	_info_topic = topic
	_info_pick = pick
	_info_tab = tab
	help_place = "Infoscreen"
	var wealth_reads := wealth_page(world, topic, pick, tab)
	if wealth_reads >= 0:
		wealth_read.emit(wealth_reads == 1)
	# An object's page opened from elsewhere (the chart, the harbor) lists its branch.
	if pick != "" and topic in ["fleets", "ships", "ports"]:
		var object_dive := ("port:" if topic == "ports" else "fleet:") + pick.get_slice(":", 0)
		if _info_dive not in [topic, object_dive]:
			_info_dive = object_dive
			_tree_scroll = 0
	_use_picture("res://assets/info/infoview.png")
	var exit := Button.new()
	exit.flat = true
	exit.focus_mode = Control.FOCUS_NONE
	exit.size = Vector2(640, 480)
	exit.set_meta("cursor", Style.CURSOR_DOOR)
	var bare := StyleBoxEmpty.new()
	for state in ["normal", "hover", "pressed", "focus"]:
		exit.add_theme_stylebox_override(state, bare)
	exit.pressed.connect(func() -> void: closed.emit())
	_fit.add_child(exit)
	Style.spread_exits(_fit, _root.size)
	var inside := Control.new()
	inside.position = Vector2(INFO_EDGE, INFO_EDGE)
	inside.size = Vector2(640, 480) - Vector2(INFO_EDGE, INFO_EDGE) * 2.0
	inside.mouse_filter = Control.MOUSE_FILTER_STOP
	inside.set_meta("cursor", Style.CURSOR_ARROW)
	_fit.add_child(inside)
	_info_status(world)
	_info_minimap(world)
	# The two arrows over the tree, on the real game: to the first page, and one page back.
	for pair in [[INFO_BACK_AT - Vector2(30, 0), true], [INFO_BACK_AT, false]]:
		var back := TextureButton.new()
		# GCOMMS 15 is the real |<, 14 the plain back arrow.
		back.texture_normal = Style.gcomms_icon(15 if pair[1] else 14, false)
		back.texture_hover = Style.gcomms_icon(15 if pair[1] else 14, true)
		back.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		back.position = pair[0]
		back.focus_mode = Control.FOCUS_NONE
		var to_start: bool = pair[1]
		back.pressed.connect(func() -> void:
			# Seen on the real game: out of a branch one level at a time.
			if _info_dive != "":
				var was := _info_dive
				var above := "" if to_start else ("fleets" if was.begins_with("fleet:") else ("ports" if was.begins_with("port:") else str(_info_spec(_info_dive).get("under", ""))))
				_info_dive = above
				_tree_scroll = 0
				if above != "":
					show_info(world, above, "", 0)
				else:
					# Seen on the real game: back out of the ships' list shows the goal page.
					show_info(world, "finances" if was == "finances" and not to_start else "goal", "", 0)
				return
			if _info_trail.is_empty():
				return
			var mark: Array = _info_trail[0] if to_start else _info_trail.pop_back()
			if to_start:
				_info_trail.clear()
			_info_going_back = true
			show_info(world, str(mark[0]), str(mark[1]), int(mark[2])))
		_fit.add_child(back)
	_info_tree(world)
	var spec: Dictionary = _info_spec(topic)
	var tabs: Array = spec.get("tabs", [])
	if pick != "":
		match topic:
			"ports":
				tabs = ["Harbor", "Trade", "Works"]
				# FUN_0006a870: the third tab is only for the viewer's own port.
				if str(world.port_by_id(pick.get_slice(":", 0)).get("owner", "")) != "player":
					tabs = ["Harbor", "Trade"]
					tab = mini(tab, 1)
				if pick.ends_with(":yard"):
					tabs = ["Yard"]
				elif pick.ends_with(":fort"):
					tabs = ["Fort"]
			"ships":
				tabs = ["Status", "Load", "Speed"]
			"income", "spending":
				pass
			_:
				tabs = ["Fleet"]
	var picture := TextureRect.new()
	# Each page sets its own frame: the production and goods lists 4 under their topics.
	var page_frame := 4 if tab == 1 and topic in ["fleets", "ports"] and pick == "" else int(spec.get("frame", 0))
	# Seen on the real game: the fort's page has the castle, the yard's the hull on the slip.
	if pick.ends_with(":fort"):
		page_frame = 5
	elif pick.ends_with(":yard"):
		page_frame = 6
	picture.texture = Style.sheet_region("res://assets/info/topics.png", page_frame, Vector2i(400, 370), 7)
	picture.position = INFO_PAGE
	picture.size = Vector2(400, 370)
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(picture)
	var tab_x := INFO_TABS.x
	for index in tabs.size():
		var word: String = GameText.text("INFOVIEW", str(INFO_TAB_KEYS[tabs[index]])) if INFO_TAB_KEYS.has(tabs[index]) else GameText.ui(str(tabs[index])).to_lower()
		var face := GFont.numbered(3 if index == tab else 2)
		var width: float = face.font.get_string_size(word, HORIZONTAL_ALIGNMENT_LEFT, -1, face.px).x + 14.0
		var tab_button := _plank("", Rect2(Vector2(tab_x, INFO_TABS.y - 2), Vector2(width, 24)))
		tab_button.text = word
		tab_button.add_theme_font_override("font", face.font)
		tab_button.add_theme_font_size_override("font_size", face.px)
		tab_button.pressed.connect(func() -> void: show_info(world, topic, pick, index))
		_fit.add_child(tab_button)
		tab_x += width + 8.0
		# Each tab is a plank of its own: the paper shows between them.
		if index < tabs.size() - 1:
			var gap := TextureRect.new()
			var paper := AtlasTexture.new()
			paper.atlas = Style.art("res://assets/info/infoview.png")
			paper.region = Rect2(tab_x - 7.0, 86, 6, 28)
			gap.texture = paper
			gap.position = Vector2(tab_x - 7.0, INFO_TABS.y - 4)
			gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
			_fit.add_child(gap)
	_info_footer = ""
	var rows: Array = _info_rows(world, topic, pick, str(tabs[clampi(tab, 0, tabs.size() - 1)]) if not tabs.is_empty() else "")
	if _info_footer != "":
		_book_note(_info_footer, Vector2(240, 410), 300.0)
	_info_row_count = rows.size()
	var rows_shown := _info_rows_shown(topic)
	_info_scroll = clampi(_info_scroll, 0, maxi(0, rows.size() - rows_shown))
	_info_scrollbar(inside, world, topic, pick, tab)
	# FassPos 65/320, chunk 1: the ink and quill.
	var quill := TextureRect.new()
	quill.texture = Style.art("res://assets/info/quill.png")
	quill.position = Vector2(65, 320)
	quill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(quill)
	if pick == "" and topic == "war" and tab == 0:
		_book_war(world)
	if pick == "" and topic == "countries" and tab < 2:
		_book_wealth(world, tab == 1)
	if pick != "" and topic == "ports":
		_book_port(world, pick, tab)
	if pick == "" and topic == "countries" and tab == 2:
		_book_property(world)
	# Seen on the real game: 20 apart on the goal page, 28 on the finances, else 18.
	var line_step := 20.0 if topic == "goal" and pick == "" else (28.0 if topic == "finances" and tab == 0 and pick == "" else 18.0)
	# Seen on the real game: the trade list stands a little under its heads, and holds fewer rows.
	var list_drop := 6.0 if topic == "trade" else 0.0
	for index in mini(rows.size() - _info_scroll, rows_shown):
		var row: Array = rows[index + _info_scroll]
		for column in row.size():
			if str(row[column][0]) == "flag":
				var flag := TextureRect.new()
				var frame := Balance.flag_frame(str(row[column][1]))
				flag.texture = Style.sheet_region(Balance.flag_sheet("_small"), frame, Vector2i(20, 15), 12)
				flag.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
				flag.position = Vector2(INFO_STOPS[0], INFO_PAGE.y + 2 + line_step * index)
				flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
				_fit.add_child(flag)
				continue
			var mark := int(row[column][0])
			var stop: int = mark if mark >= 100 else INFO_STOPS[clampi(mark, 0, INFO_STOPS.size() - 1)]
			var cell := Label.new()
			cell.text = str(row[column][1])
			cell.position = Vector2(stop, INFO_PAGE.y + 2 + line_step * index + (list_drop if index > 0 else 0.0) + _info_ledger_lift(topic, tab, index))
			cell.size = Vector2(620 - stop, 18)
			# Right-aligned figures end at their stop.
			if row[column].size() > 2 and str(row[column][2]) == "right":
				cell.position.x = stop - 300.0
				cell.size.x = 300.0
				cell.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			# Seen on the real game (2026-11-09): a long label runs on under the figure beside it
			# and stops at the page's right edge, as the income page's reward line does.
			cell.mouse_filter = Control.MOUSE_FILTER_IGNORE
			Style.label(cell, 15)
			if row[column].size() > 3:
				Style.label_font(cell, int(row[column][3]))
			cell.clip_text = true
			_fit.add_child(cell)


## Seen on the real game: the ledger's head stands closer to what is under it. The totals
## move up as a block, the goods list's first rows less, and the ships keep their rows.
func _info_ledger_lift(topic: String, tab: int, index: int) -> float:
	if topic == "war":
		# Each gap is 10 where a row is 18 (0x134299, 0x1342fd).
		return -8.0 * WAR_GAPS.filter(func(gap: int) -> bool: return gap < index).size()
	if topic not in ["income", "spending"] or index < 2:
		return 0.0
	if tab == 0 or index == 2:
		return -9.0
	return -4.0 if tab == 1 else 0.0


## FUN_00055b60: the slider runs from 24 under the scrollbar's top to 48 over its foot, and
## follows the mouse while the button is held. _info_drag is [origin, spare, setter].
func _drag_scroll(at_y: float) -> void:
	var spare := int(_info_drag[1])
	var run := INFO_SCROLL_HEIGHT - 72.0
	(_info_drag[2] as Callable).call(clampi(roundi((at_y - 24.0 - 12.0) / run * spare), 0, spare))


func _input(event: InputEvent) -> void:
	if _info_drag.is_empty():
		return
	if event is InputEventMouseButton and not event.pressed:
		_info_drag = []
	elif event is InputEventMouseMotion:
		var inverse: Transform2D = _fit.get_global_transform().affine_inverse()
		_drag_scroll((inverse * event.position).y - (_info_drag[0] as Vector2).y)


func _info_rows_shown(topic: String) -> int:
	# Seen on the real game: the trade list shows its head and 15 ports' rows.
	return 16 if topic == "trade" else (20 if topic == "spending" else INFO_ROWS)


func _info_scrollbar(inside: Control, world: World, topic: String, pick: String, tab: int) -> void:
	var spare := _info_row_count - _info_rows_shown(topic)
	var set_to := func(value: int) -> void:
		if value != _info_scroll:
			_info_scroll = value
			show_info(world, topic, pick, tab)
	inside.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed and spare > 0:
			if event.button_index == MOUSE_BUTTON_WHEEL_DOWN or event.button_index == MOUSE_BUTTON_WHEEL_UP:
				set_to.call(clampi(_info_scroll + (1 if event.button_index == MOUSE_BUTTON_WHEEL_DOWN else -1), 0, spare)))
	_scrollbar(INFO_SCROLLBAR, spare, _info_scroll, set_to)


## The tree's own bar (0x53213) and its wheel, over the tree's rectangle.
func _tree_scrollbar(world: World, spare: int) -> void:
	if spare <= 0:
		return
	var set_to := func(value: int) -> void:
		if value != _tree_scroll:
			_tree_scroll = value
			show_info(world, _info_topic, _info_pick, _info_tab)
	_tree_wheel = func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed:
			if event.button_index == MOUSE_BUTTON_WHEEL_DOWN or event.button_index == MOUSE_BUTTON_WHEEL_UP:
				set_to.call(clampi(_tree_scroll + (1 if event.button_index == MOUSE_BUTTON_WHEEL_DOWN else -1), 0, spare))
	var wheel := Control.new()
	wheel.position = INFO_TREE.position
	wheel.size = INFO_TREE.size
	wheel.mouse_filter = Control.MOUSE_FILTER_PASS
	wheel.gui_input.connect(_tree_wheel)
	_fit.add_child(wheel)
	_scrollbar(INFO_TREE_SCROLLBAR, spare, _tree_scroll, set_to)


## FUN_00055b60: GCOMMS 16 and 17 (24 x 24) at the top and the foot of a 270-high bar, INFOVIEW
## chunk 2 (8 x 204) centred between them at x + 8, and the GCOMMS chunk 2 slider at x - 13.
func _scrollbar(origin: Vector2, spare: int, value: int, set_to: Callable) -> void:
	if spare <= 0:
		return
	for end in 2:
		var arrow := TextureButton.new()
		arrow.texture_normal = Style.gcomms_icon(16 + end)
		arrow.texture_hover = Style.gcomms_icon(16 + end, true)
		arrow.texture_pressed = arrow.texture_hover
		arrow.position = origin + Vector2(0, (INFO_SCROLL_HEIGHT - 24.0) * end)
		arrow.size = Vector2(24, 24)
		arrow.ignore_texture_size = true
		arrow.stretch_mode = TextureButton.STRETCH_SCALE
		var by := -1 if end == 0 else 1
		arrow.pressed.connect(func() -> void: set_to.call(clampi(value + by, 0, spare)))
		_fit.add_child(arrow)
	var bar := TextureRect.new()
	bar.texture = Style.art("res://assets/info/scrollbar.png")
	bar.position = origin + Vector2(8, (INFO_SCROLL_HEIGHT - 204.0) / 2.0)
	bar.size = Vector2(8, 204)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(bar)
	var slider := TextureRect.new()
	var sheet := Style.art("res://assets/info/list_slider.png")
	var plain := AtlasTexture.new()
	plain.atlas = sheet
	plain.region = Rect2(0, 0, 48, 24)
	var lit := AtlasTexture.new()
	lit.atlas = sheet
	lit.region = Rect2(48, 0, 48, 24)
	slider.texture = plain
	slider.position = origin + Vector2(-13.0, 24.0 + (INFO_SCROLL_HEIGHT - 72.0) * value / spare)
	slider.size = Vector2(48, 24)
	slider.mouse_entered.connect(func() -> void: slider.texture = lit)
	slider.mouse_exited.connect(func() -> void: slider.texture = plain)
	slider.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
			_info_drag = [origin, spare, set_to])
	_fit.add_child(slider)


## Kriegsbilanz: three tabs, [Kriegsbilanz R1..R3]. Ships lists each opponent; Gains and
## Losses list the hulls with [Anzahl] and [Wert], then the goods and the sum.
## 1.3 0x1340e4 and 0x134510, read 2026-12-28 and as the help's own picture of it has it: every hull's row
## whether any was won, no span of the record, and the value of businesses won, which nothing books.
func _info_war(world: World, tab: String) -> Array:
	var rows: Array = []
	# 0x608c0: the Ships tab is the bars of _book_war and no list.
	if tab == "Ships":
		return rows
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var record: Dictionary = world.war_record.get("player", {})
	var gains := tab == "Gains"
	var sum := "KG Summe" if gains else "KV Summe"
	rows.append([[0, word.call("KG Start" if gains else "KV Start")]])
	rows.append([])
	rows.append([[0, word.call("Schiffstyp")], [5, word.call("Anzahl"), "right"], [9, word.call("Wert"), "right"]])
	rows.append([])
	var hulls: Dictionary = record.get("won_hulls" if gains else "lost_hulls", {})
	var ships_worth := 0
	for number in Balance.YARD_HULLS.size():
		var entry: Array = hulls.get(Balance.YARD_HULLS[number], [0, 0])
		ships_worth += int(entry[1])
		rows.append([[1, GameText.text("MAIN", "%d.Schiffstyp" % (number + 1))], [5, str(int(entry[0])), "right"], [9, Balance.coin(int(entry[1])), "right"]])
	rows.append([])
	rows.append([[0, word.call(sum + " Schiffe")], [9, Balance.coin(ships_worth), "right"]])
	rows.append([])
	var goods := int((record.get("booty" if gains else "plundered", [0, 0]) as Array)[1])
	var forts := int(record.get("forts_won" if gains else "forts_lost", 0))
	var sites := 0 if gains else int((record.get("sites_lost", [0, 0]) as Array)[1])
	for pair: Array in [["Waren", goods], ["KB Festungen", forts], ["Produktionsstaetten", sites]]:
		rows.append([[1, word.call(pair[0])], [9, Balance.coin(int(pair[1])), "right"]])
	rows.append([])
	rows.append([[0, word.call(sum)], [9, Balance.coin(ships_worth + goods + forts + sites), "right"]])
	return rows


func _info_spec(topic: String) -> Dictionary:
	for spec in INFO_TOPICS:
		if str(spec["id"]) == topic:
			return spec
	return INFO_TOPICS[0]


func _info_status(world: World) -> void:
	var flag := TextureRect.new()
	flag.texture = Style.sheet_region(Balance.flag_sheet(), Balance.flag_frame("player"), Vector2i(48, 32), 19)
	flag.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	flag.position = INFO_STATUS + Vector2(15, 0)
	flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(flag)
	for item in [[Vector2(75, 7), world.captain, HORIZONTAL_ALIGNMENT_LEFT], [Vector2(250, 7), world.date_text(true), HORIZONTAL_ALIGNMENT_RIGHT]]:
		var label := Label.new()
		label.text = str(item[1])
		label.position = INFO_STATUS + item[0]
		label.size = Vector2(160, 20)
		label.horizontal_alignment = item[2]
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		# INFOVIEW.INI [StatusBar] Font = 3.
		Style.label_font(label, 3)
		_fit.add_child(label)


func _info_minimap(world: World) -> void:
	if world.chart_image == "":
		return
	var texture = Style.art(world.chart_image)
	if not texture is Texture2D:
		return
	var map := TextureRect.new()
	map.texture = texture
	map.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	map.stretch_mode = TextureRect.STRETCH_SCALE
	map.position = INFO_MINIMAP.position
	map.size = INFO_MINIMAP.size
	map.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(map)
	# Grafikk: ny draws the low-poly chart here, as the chart and the pre-battle screen do; while it
	# is being made the original's chart stands in.
	_minimap_path = ""
	if GraphicsOptions.scenes:
		# The low-poly picture is four times the map's pixels: smooth it down into the frame.
		map.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		_minimap = map
		_minimap_path = str(world.chart_image)
		_poll_minimap()
	# Seen on the real game (2026-11-09, London's page): a yellow ring of radius 5, drawn pixel by
	# pixel so it looks eight-sided, around the port's point on the minimap. Whether a fleet's page
	# rings the fleet is not seen.
	var port := world.port_by_id(_info_pick.get_slice(":", 0)) if _info_topic == "ports" else {}
	if not port.is_empty() and world.chart_size.x > 0.0 and world.chart_size.y > 0.0:
		var spot := Vector2(port.get("map", Vector2.ZERO))
		var center := INFO_MINIMAP.position + (spot / world.chart_size * INFO_MINIMAP.size).round()
		for point in MINIMAP_RING:
			var dot := ColorRect.new()
			dot.color = MINIMAP_RING_COLOR
			dot.position = center + point
			dot.size = Vector2.ONE
			dot.mouse_filter = Control.MOUSE_FILTER_IGNORE
			_fit.add_child(dot)


## Grafikk: ny: the minimap waiting for the low-poly chart, polled each frame until
## LowpolyChart.texture_for has made it (as BattleIntro._poll_lowpoly), then left alone.
var _minimap: TextureRect
var _minimap_path := ""


func _process(_delta: float) -> void:
	_poll_minimap()


func _poll_minimap() -> void:
	if _minimap_path == "" or not is_instance_valid(_minimap):
		_minimap_path = ""
		set_process(false)
		return
	var made := LowpolyChart.texture_for(_minimap_path, self)
	if made != null:
		_minimap.texture = made
		_minimap_path = ""
	set_process(_minimap_path != "")


## A midpoint circle of radius 5 around (0, 0), and its yellow (palette, by the shot).
const MINIMAP_RING_COLOR := Color8(240, 232, 16)
static var MINIMAP_RING: Array[Vector2] = _ring_points(5)


static func _ring_points(radius: int) -> Array[Vector2]:
	var points: Array[Vector2] = []
	var x := radius
	var y := 0
	var err := 1 - radius
	while x >= y:
		for p in [Vector2(x, y), Vector2(y, x), Vector2(-y, x), Vector2(-x, y), Vector2(-x, -y), Vector2(-y, -x), Vector2(y, -x), Vector2(x, -y)]:
			if not points.has(p):
				points.append(p)
		y += 1
		if err < 0:
			err += 2 * y + 1
		else:
			x -= 1
			err += 2 * (y - x) + 1
	return points


## The topic list: each topic, and under the open one its fleets or ports, marked with
## the INFOVIEW 15 x 15 frames (an open ring for a closed topic, a full one for the open).
func _info_tree(world: World) -> void:
	var lines: Array = []
	# Seen on the real game: an object's page lists the object and its parts, not the topics.
	var object_port := world.port_by_id(_info_dive.get_slice(":", 1)) if _info_dive.begins_with("port:") else {}
	if not object_port.is_empty():
		var id := str(object_port["id"])
		lines.append(["ports", id, str(object_port.get("name", "")), 0, 0, "", true])
		# Seen on the real game: another's port lists only itself (London and Dublin as Sweden).
		var own_port := str(object_port.get("owner", "")) == "player"
		if own_port and bool(object_port.get("has_shipyard", false)):
			lines.append(["ports", id + ":yard", GameText.text("INFOVIEW", "Werft"), 1])
		# A ruined fort is no fort here: seen on the real game (2026-11-09), no [Festung] in the list.
		if own_port and Planner.fort_counts(object_port):
			lines.append(["ports", id + ":fort", GameText.text("INFOVIEW", "Festung"), 1])
		# Seen on the real game (2026-11-09, Portsmouth): the own fleets lying there follow, each
		# with its plus.
		if own_port:
			for fleet in world.fleets:
				if str(fleet.get("port_id", "")) == id and not (fleet.get("ships", []) as Array).is_empty():
					lines.append(["fleets", str(fleet["id"]), str(fleet.get("name", "Fleet")), 1, 0, "fleet:" + str(fleet["id"])])
	# A line is [topic, pick, name, depth, tab, the branch its plus opens, the branch's head].
	var ship_line := func(fleet: Dictionary, number: int) -> Array:
		var ship: Dictionary = fleet["ships"][number]
		var named := str(ship.get("name", ""))
		if named == "":
			named = str(world.ships.get(str(ship.get("type", "")), {}).get("name", "Ship"))
		return ["ships", "%s:%d" % [fleet["id"], number], named, 1]
	if _info_dive.begins_with("fleet:") and object_port.is_empty():
		# Seen on the real game: a fleet's plus lists the fleet under its name and its ships.
		var fleet := world.fleet_by_id(_info_dive.get_slice(":", 1))
		if not fleet.is_empty():
			lines.append(["fleets", str(fleet["id"]), str(fleet.get("name", "Fleet")), 0, 0, "", true])
			for number in (fleet["ships"] as Array).size():
				lines.append(ship_line.call(fleet, number))
	elif _info_dive != "" and object_port.is_empty():
		lines.append([_info_dive, "", _topic_name(_info_spec(_info_dive)), 0, 0, "", true])
		if _info_dive == "fleets":
			# Seen on the real game: each fleet has a plus of its own.
			for fleet in world.fleets:
				lines.append(["fleets", str(fleet["id"]), str(fleet.get("name", "Fleet")), 1, 0, "fleet:" + str(fleet["id"])])
		elif _info_dive == "ships":
			for fleet in world.fleets:
				for number in (fleet["ships"] as Array).size():
					lines.append(ship_line.call(fleet, number))
		elif _info_dive == "ports":
			for port in world.ports:
				var mine := str(port.get("owner", "")) == "player"
				if world.port_known(str(port["id"])) or mine:
					# Seen on the real game: the own ports with a yard or a fort have a plus, which
					# lists the port and those parts.
					var parts := mine and (bool(port.get("has_shipyard", false)) or Planner.fort_counts(port))
					lines.append(["ports", str(port["id"]), str(port.get("name", "")), 1, 0, "port:" + str(port["id"]) if parts else ""])
		for under in INFO_TOPICS:
			if str(under.get("under", "")) == _info_dive:
				var under_id := str(under["id"])
				lines.append([under_id, "", _topic_name(under), 0, 0, under_id if under_id in INFO_DIVES else ""])
		if _info_dive in ["income", "spending"]:
			var spans: Array = world.book_round_spans()
			for index in spans.size():
				lines.append([_info_dive, str(index), str(spans[index]), 1])
	for spec in INFO_TOPICS:
		if spec.has("under") or not object_port.is_empty() or _info_dive != "":
			continue
		var spec_id := str(spec["id"])
		lines.append([spec_id, "", _topic_name(spec), 0, 0, spec_id if spec_id in INFO_DIVES else ""])
	var shown := int(INFO_TREE.size.y / INFO_TREE_LINE)
	var spare := lines.size() - shown
	_tree_scroll = clampi(_tree_scroll, 0, maxi(0, spare))
	_tree_wheel = Callable()
	_tree_scrollbar(world, spare)
	for index in mini(lines.size() - _tree_scroll, shown):
		var line: Array = lines[index + _tree_scroll]
		var depth := int(line[3])
		var line_tab: int = int(line[4]) if line.size() > 4 else 0
		var dive_to: String = str(line[5]) if line.size() > 5 else ""
		var head: bool = bool(line[6]) if line.size() > 6 else false
		var open := str(line[0]) == _info_topic and str(line[1]) == _info_pick
		# Seen on the real game: a branch's items, and an object's parts, stand where a plain
		# topic does, not further in.
		var at := INFO_TREE.position + Vector2(0, index * INFO_TREE_LINE)
		# Seen on the real game: the open topic stands to the left in red, and a topic that
		# opens has a plus before it.
		var plus := dive_to != ""
		if plus:
			var sign_button := _plank("", Rect2(at + Vector2(0, 0), Vector2(13, INFO_TREE_LINE)))
			sign_button.text = "+"
			var sign_face := GFont.numbered(7)
			sign_button.add_theme_font_override("font", sign_face.font)
			sign_button.add_theme_font_size_override("font_size", sign_face.px)
			var branch_topic := str(line[0])
			var branch_pick := str(line[1])
			sign_button.pressed.connect(func() -> void:
				_info_dive = dive_to
				_tree_scroll = 0
				show_info(world, branch_topic, branch_pick, 0))
			if _tree_wheel.is_valid():
				sign_button.gui_input.connect(_tree_wheel)
			_fit.add_child(sign_button)
		# Seen on the real game: a branch's head stays at the plus's place whether open or not.
		var indent := 2.0 if (open or head) and not plus and depth == 0 else 13.0
		var entry := _plank("", Rect2(at + Vector2(indent, 0), Vector2(INFO_TREE.size.x - indent, INFO_TREE_LINE)))
		entry.text = str(line[2])
		entry.alignment = HORIZONTAL_ALIGNMENT_LEFT
		var face := GFont.numbered(7 if open else 0)
		entry.add_theme_font_override("font", face.font)
		entry.add_theme_font_size_override("font_size", face.px)
		var topic := str(line[0])
		var pick := str(line[1])
		entry.pressed.connect(func() -> void: show_info(world, topic, pick, line_tab))
		if _tree_wheel.is_valid():
			entry.gui_input.connect(_tree_wheel)
		_fit.add_child(entry)


func _topic_name(spec: Dictionary) -> String:
	return GameText.text("INFOVIEW", str(spec["key"])) if spec.has("key") else GameText.ui(str(spec["name"])).to_lower()


## The summary pages as the real game has them. A row is stops and texts; "right" ends at its stop.
func _book_page(world: World, topic: String) -> Array:
	var rows: Array = []
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var line := func(stop: int, label: String, value: String) -> Array: return [[stop, label], [9, value, "right"]]
	var hulls: Array = [0, 0, 0, 0, 0]
	var tasks := {}
	var ships := 0
	for fleet in world.fleets:
		var task := int(fleet.get("task", 0))
		tasks[task] = int(tasks.get(task, 0)) + 1
		for ship in fleet.get("ships", []):
			hulls[clampi(Balance.YARD_HULLS.find(str(ship.get("type", ""))), 0, 4)] += 1
			ships += 1
	match topic:
		"fleets":
			rows.append(line.call(0, word.call("Anzahl Flotten"), str(world.fleets.size())))
			for pair in [["Manuelleflotte", 0], ["Handelsflotte", 2], ["Kriegsflotte", 3], ["Kaperflotte", 4], ["Piraterie", 5], ["Patrouille", 6]]:
				rows.append(line.call(1, GameText.text("MAIN", str(pair[0])), str(int(tasks.get(pair[1], 0)))))
			rows.append(line.call(1, word.call("Unterstuetzte Piraten"), "0"))
			rows.append([])
			rows.append_array(_book_hulls(world, hulls, ships, 0))
		"ships":
			rows.append_array(_book_hulls(world, hulls, ships, 0))
		"ports":
			var owned: Array = world.ports.filter(func(port: Dictionary) -> bool: return str(port.get("owner", "")) == "player")
			var sums := {"people": 0, "closed": 0, "forts": 0, "men": 0, "guns": 0, "manned": 0, "yards": 0, "sale": 0, "sailors": 0, "food": 0}
			var sale: Array = [0, 0, 0, 0, 0]
			for port: Dictionary in owned:
				sums["people"] += int(port.get("population", 0))
				sums["closed"] += 1 if bool(port.get("closed", false)) else 0
				sums["forts"] += 1 if Planner.fort_counts(port) else 0
				sums["men"] += int(port.get("fort_garrison", 0))
				sums["guns"] += int(port.get("fort_cannons", 0))
				sums["manned"] += mini(int(port.get("fort_cannons", 0)), int(port.get("fort_garrison", 0)))
				sums["yards"] += 1 if bool(port.get("has_shipyard", false)) else 0
				sums["sailors"] += int(port.get("sailors", 0))
				sums["food"] += int(port.get("provision_pool", 0))
				var work: Dictionary = port.get("yard_work", {})
				for index in 5:
					if int(work.get(Balance.YARD_HULLS[index], 0)) == 1:
						sale[index] += 1
						sums["sale"] += 1
			var men: String = word.call("Mann")
			var gun: String = word.call("Kanonen")
			rows.append(line.call(0, word.call("Anzahl Haefen"), str(owned.size())))
			rows.append(line.call(1, word.call("Gesamtbevoelkerung"), str(sums["people"])))
			rows.append(line.call(1, word.call("Gesperrt"), str(sums["closed"])))
			rows.append(line.call(0, word.call("Anzahl Festungen"), str(sums["forts"])))
			rows.append(line.call(1, word.call("Besatzung"), "%d %s" % [sums["men"], men]))
			rows.append(line.call(1, gun, "%d %s" % [sums["guns"], gun]))
			rows.append(line.call(1, word.call("Kanonen besetzt"), "%d %s" % [sums["manned"], gun]))
			rows.append(line.call(0, word.call("Anzahl Werften"), str(sums["yards"])))
			rows.append(line.call(1, word.call("Schiffe zu kaufen"), "%d %s" % [sums["sale"], word.call("Schiff")]))
			for index in 5:
				rows.append(line.call(2, word.call("%d.Schiffstypen" % (index + 1)), str(sale[index])))
			rows.append(line.call(0, word.call("Zeughaeuser"), ""))
			rows.append(line.call(1, word.call("Matrosen"), "%d %s" % [sums["sailors"], men]))
			rows.append(line.call(1, word.call("Proviant"), "%d %s" % [sums["food"], word.call("Rationen")]))
		"trade":
			rows.append([[230, word.call("HListeName")], [350, word.call("HListeWare")], [470, word.call("HListeArt")]])
			for port: Dictionary in world.ports:
				if not world.port_known(str(port["id"])):
					continue
				for pair in [["produces", "Einkaufsware"], ["demands", "Verkaufsware"]]:
					for good in port.get(pair[0], []):
						var good_name := str(world.goods.get(str(good), {}).get("name", good))
						# Lower case on the real page, but for the one word the text capitalises.
						if not "/" in good_name:
							good_name = good_name.to_lower()
						rows.append([[230, str(port.get("name", ""))], [350, good_name], [470, word.call(str(pair[1]))]])
		"finances":
			var books: Dictionary = world.books
			var month_in := int(books.get("month_earn", 0))
			var month_out := int(books.get("month_spend", 0))
			rows.append(line.call(0, word.call("Finanzen Anfang"), Balance.coin(world.total_wealth())))
			rows.append(line.call(0, word.call("Finanzen Einnahmen"), Balance.coin(month_in)))
			rows.append(line.call(0, word.call("Finanzen Ausgaben"), Balance.coin(month_out)))
			rows.append(line.call(0, word.call("Finanzen Aktuell"), Balance.coin(world.gold)))
	return rows


func _book_note(line: String, at: Vector2, width := 200.0, right := false, face := -1) -> void:
	var cell := Label.new()
	cell.text = line
	cell.position = at
	cell.size = Vector2(width, 18)
	if right:
		cell.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	cell.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label(cell, 15)
	if face >= 0:
		Style.label_font(cell, face)
	_fit.add_child(cell)


func _book_flag(who: String, at: Vector2) -> void:
	var flag := TextureRect.new()
	flag.texture = Style.sheet_region(Balance.flag_sheet("_small"), Balance.flag_frame(who), Vector2i(20, 15), 12)
	flag.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	flag.position = at
	flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(flag)


## Stridsbalanse, as on the real game: the opponents across, the hulls down, and for each a green
## bar of what was won and a red one of what was lost, the bars filling towards 100.
func _book_war(world: World) -> void:
	_book_flag("player", Vector2(240, 91))
	_book_note(world.captain, Vector2(264, 90))
	_book_note(GameText.text("INFOVIEW", "Von"), Vector2(440, 90), 70.0)
	_book_note(GameText.text("INFOVIEW", "Bis"), Vector2(440, 108), 70.0)
	@warning_ignore("integer_division")
	_book_note("1. Jan %d" % (int(world.calendar_start) / 12), Vector2(495, 90), 105.0, true)
	_book_note(world.date_text(), Vector2(495, 108), 105.0, true)
	var versus: Dictionary = (world.war_record.get("player", {}) as Dictionary).get("versus", {})
	var opponents: Array = []
	for number in 4:
		var who := Balance.owner_for(number)
		if who != "player":
			opponents.append(who)
	opponents.append(Planner.PIRATES)
	# Seen on the real game: the last column stands for the pirates and the free towns.
	_book_flag("neutral", Vector2(344.0 + 80.0 * (opponents.size() - 1), 144))
	# 0x5fc0f: the bars are measured against the most won or lost of one hull by one opponent,
	# the pirates' and the towns' column counted together.
	var most := 1
	for column in opponents.size():
		var counts: Dictionary = versus.get(opponents[column], {})
		for hull in 5:
			var entry: Array = counts.get(Balance.YARD_HULLS[hull], [0, 0])
			most = maxi(most, maxi(int(entry[0]), int(entry[1])))
	for column in opponents.size():
		var x := 320.0 + 80.0 * column
		_book_flag(str(opponents[column]), Vector2(x, 144))
		var row: Dictionary = versus.get(opponents[column], {})
		for hull in 5:
			var entry: Array = row.get(Balance.YARD_HULLS[hull], [0, 0])
			# Seen on the real game (2026-11-09): the won bar's top at 184, the lost one's 20 under.
			var y := 184.0 + 54.0 * hull
			_book_bar(int(entry[0]), most, Vector2(x, y), WAR_WON, "")
			_book_bar(int(entry[1]), most, Vector2(x, y + 20), WAR_LOST, "-")
	for hull in 5:
		var icon := TextureRect.new()
		icon.texture = Style.sheet_region("res://assets/battle/result_ships.png", [2, 1, 3, 0, 4][hull] * 2, Vector2i(70, 48), 23)
		icon.texture_filter = TEXTURE_FILTER_NEAREST
		# Seen on the real game: each hull stands 21 above its won bar.
		icon.position = Vector2(240, 163 + 54.0 * hull)
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_fit.add_child(icon)


## 0x609a5 and 0x60a46, FUN_0011f9a0: 50 wide and 13 high on palette 30, filled to count x 100 /
## the most, cut, x 50 / 100, held to 3..50.
func _book_bar(count: int, most: int, at: Vector2, color: Color, sign_text: String) -> void:
	var back := ColorRect.new()
	back.color = WAR_BAR_BACK
	back.position = at
	back.size = Vector2(50, 13)
	back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(back)
	var fill := ColorRect.new()
	fill.color = color
	fill.position = at
	@warning_ignore("integer_division")
	fill.size = Vector2(clampi(int(count * 100.0 / maxi(1, most)) * 50 / 100, 3, 50), 13)
	fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(fill)
	# Seen on the real game: the figure's top a pixel under the bar's, 3 in from its left.
	_book_note("%s%d" % [sign_text, count], at + Vector2(1, -6), 48.0)


## Nasjonalbalanse's graphs, FUN_00060b00: verdier, each nation's wealth by month, and seire/tap,
## its monthly change. The history is the months played modulo 118, so the page starts over.
func _book_wealth(world: World, profit: bool) -> void:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var entries: Array = world.wealth_log.slice(maxi(0, world.wealth_log.size() - world.calendar_rounds % World.WEALTH_MONTHS))
	_book_note(word.call("LBVermoegen 2" if profit else "LBVermoegen 1"), Vector2(270, 88), 330.0)
	var first := str(entries[0].get("at", "")) if not entries.is_empty() else world.date_text()
	_book_note("%s - %s (%d %s)" % [first, world.date_text(), entries.size(), word.call("Monate")], Vector2(270, 106), 330.0)
	var graph := WealthGraph.new()
	graph.set_log(entries, profit)
	graph.position = Vector2(270, 161)
	graph.size = Vector2(300, 180)
	graph.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(graph)
	_book_note(Balance.coin(graph.top), Vector2(270, 142), 160.0)
	_book_note(Balance.coin(graph.bottom), Vector2(270, 342), 120.0)
	if profit:
		_book_note(Balance.coin(0), Vector2(238, graph.position.y + graph.y_of(0.0) - 9.0), 30.0, true)
	for number in 4:
		var who := Balance.owner_for(number)
		var y := 378.0 + 18.0 * number
		var swatch := WealthSwatch.new()
		swatch.color = WealthGraph.COLORS[number]
		swatch.position = Vector2(270, y)
		swatch.size = Vector2(26, 19)
		swatch.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_fit.add_child(swatch)
		_book_flag(who, Vector2(304, y))
		# 0x6145a: the viewer's own row in face 1, the yellow.
		var face := 1 if who == "player" else -1
		_book_note(str(Balance.nation_names[number]), Vector2(330, y - 1), 150.0, false, face)
		_book_note(Balance.coin(world.total_wealth(who)), Vector2(450, y - 1), 105.0, true, face)


## Nasjonalbalanse's third tab, 0x61500: the flags over their colours, then four grids of bars.
## Capital runs to 99,999,999 and ships to 200; ports and production sites to the map's own count.
func _book_property(world: World) -> void:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var values: Array = [[], [], [], []]
	for number in 4:
		var who := Balance.owner_for(number)
		_book_flag(who, Vector2(PROPERTY_COLUMNS[number], 90))
		_fit.add_child(PropertyBox.new(number, Rect2(PROPERTY_COLUMNS[number], 116, 40, 11)))
		var nation: Dictionary = world.nations.get(who, {})
		var fleets: Array = world.fleets if nation.is_empty() else FleetAI.nation_fleets(nation)
		var ships := 0
		for fleet: Dictionary in fleets:
			ships += (fleet["ships"] as Array).size()
		values[0].append(world.gold if nation.is_empty() else int(nation.get("gold", 0)))
		values[1].append(world.ports_held(who))
		values[2].append(_nation_sites(world, who))
		values[3].append(ships)
	var sites := 0
	for port: Dictionary in world.ports:
		sites += (port.get("plots", []) as Array).size()
	var maximum := "%s" % GameText.text("INFOVIEW", "Max")
	var titles := [
		"%s (%s. 99 %s)" % [word.call("Wert Geld"), maximum, GameText.text("MAIN", "Million")],
		"%s (%s. %d)" % [word.call("Haefen"), maximum, world.ports.size()],
		"%s (%s. %d)" % [word.call("Produktionsstaetten"), maximum, sites],
		"%s (%s. 200)" % [word.call("Schiffe"), maximum],
	]
	var tops := [99999999, world.ports.size(), sites, 200]
	for group in 4:
		var y := 150.0 + 84.0 * group
		_book_note(titles[group], Vector2(270, y - 18), 300.0)
		var grid := PropertyGrid.new()
		grid.position = Vector2(270, y)
		grid.size = Vector2(300, 56)
		grid.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_fit.add_child(grid)
		for number in 4:
			var value: int = values[group][number]
			var length := 300.0 * float(value) / maxf(1.0, float(tops[group]))
			# 1.3 0x1359b0: 11 high, never less than 3 wide.
			var bar := PropertyBox.new(number, Rect2(270, y + 2 + 14 * number, clampf(floorf(length), 3.0, 300.0), 11))
			_fit.add_child(bar)
			_book_note(Balance.coin(value) if group == 0 else str(value), Vector2(270 + bar.size.x + 3, y - 3 + 14 * number), 120.0)


## FUN_000d3390: the nation's built sites in every port, whoever holds the port.
func _nation_sites(world: World, who: String) -> int:
	var count := 0
	for port: Dictionary in world.ports:
		var plots: Array = port.get("plots", [])
		var owners: Array = port.get("plot_owners", [])
		for index in plots.size():
			if str(plots[index]) == "":
				continue
			var holder := str(owners[index]) if index < owners.size() and str(owners[index]) != "" else str(port.get("owner", ""))
			if holder == who:
				count += 1
	return count


## A port's own pages, seen on the real game; the code from 0x6aa44 for the harbor, 0x6c380 for the
## production, with [Hafen R01..R03], [Werft R01] and [Festung R01] as the tabs.
func _book_port(world: World, pick: String, tab: int) -> void:
	var port := world.port_by_id(pick.get_slice(":", 0))
	if port.is_empty():
		return
	if pick.ends_with(":yard"):
		_book_port_yard(world, port)
	elif pick.ends_with(":fort"):
		_book_port_fort(world, port)
	elif tab == 1:
		_book_port_head(port)
		_book_port_trade(world, port)
	elif tab == 2:
		_book_port_head(port)
		_book_port_works(world, port)
	else:
		_book_port_head(port)
		_book_port_harbor(world, port)


func _book_port_head(port: Dictionary) -> void:
	_book_flag(str(port.get("owner", "neutral")), Vector2(240, 91))
	@warning_ignore("integer_division")
	var kind := GameText.text("INFOVIEW", "%d.Handelsgruppe" % clampi(int(port.get("town", 0)) / 10, 0, 6))
	_book_note("%s %s, %s" % [GameText.text("INFOVIEW", "Hafen"), port.get("name", ""), kind], Vector2(264, 88), 330.0)


func _page_row(y: float, label: String, value: String, x := 270.0, face := -1) -> void:
	_book_note(label, Vector2(x, y - 2), 300.0, false, face)
	_book_note(value, Vector2(440, y - 2), 160.0, true, face)


func _book_port_harbor(world: World, port: Dictionary) -> void:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var people := int(port.get("population", 0))
	var jobs := world.workforce_needed(port)
	var yes := func(on: bool) -> String: return word.call("Ja" if on else "Nein")
	var y := 124
	# 0x6ab0d: the town's figures are for the viewer's own port and a free one.
	if str(port.get("owner", "")) in ["player", "neutral"]:
		_book_note(word.call("Stadt"), Vector2(240, 124), 200.0)
		_page_row(144, word.call("Einwohner"), str(people))
		@warning_ignore("integer_division")
		_page_row(162, word.call("Arbeiter"), str(people / 5))
		@warning_ignore("integer_division")
		_page_row(180, word.call("Arbeitsplaetze"), str(jobs / 5))
		_page_row(198, word.call("Arbeitslose"), "%d %%" % world.spare_workforce(port))
		@warning_ignore("integer_division")
		_page_row(216, word.call("Zufriedenheit"), "%d %%" % ((75 - world.port_unrest(port)) * 4 / 3))
		_page_row(234, word.call("Steuereinnahmen"), Balance.coin(Balance.timed(people >> 2)))
		y = 250
	_book_note(word.call("Hafen"), Vector2(240, y), 200.0)
	_page_row(y + 20, word.call("Werft"), yes.call(bool(port.get("has_shipyard", false))))
	# Seen on the real game (2026-11-09): "Nei" for a ruined fort.
	_page_row(y + 38, word.call("Festung"), yes.call(Planner.fort_counts(port)))
	_page_row(y + 56, word.call("Hafengebuehr"), Balance.coin(int(port.get("harbor_fee", 0))))
	_page_row(y + 74, word.call("Gesperrt"), yes.call(bool(port.get("closed", false))))


func _book_port_trade(world: World, port: Dictionary) -> void:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var own := str(port.get("owner", "")) == "player"
	_book_note(word.call("Verkaufsware"), Vector2(240, 124), 200.0)
	var y := 142.0
	for good_id in port.get("demands", []):
		_book_note(str(world.goods.get(good_id, {}).get("name", good_id)), Vector2(440, y), 120.0)
		# 1.3 0xfeaa0: what the port pays shows only at the viewer's own port.
		if own:
			_book_note(Balance.coin(world.unit_sell_price(port, str(good_id))), Vector2(500, y), 100.0, true)
		y += 18.0
	if not own:
		_book_port_own_sites(world, port, y)
		return
	y = 190.0
	_book_note(word.call("Einkaufsware"), Vector2(240, y), 120.0)
	_book_note(word.call("Menge"), Vector2(340, y), 92.0, true)
	_book_note(word.call("EinzelPreis"), Vector2(440, y), 160.0, true)
	y += 26.0
	var owners := _page_owners()
	for who: String in owners:
		_book_flag(who, Vector2(270, y + 1))
		_book_note(_page_owner_name(who), Vector2(293, y), 140.0)
		for good_id in (port.get("produces", []) as Array).slice(0, 2):
			_book_note(str(world.stock(port, who, str(good_id))), Vector2(392, y), 40.0, true)
			_book_note(str(world.goods.get(good_id, {}).get("name", good_id)), Vector2(440, y), 120.0)
			_book_note(Balance.coin(world.unit_buy_price(port, str(good_id), "player", who)), Vector2(500, y), 100.0, true)
			y += 18.0
	_book_note(word.call("Zeughaus"), Vector2(240, y), 200.0)
	y += 18.0
	_book_note(word.call("Matrosen"), Vector2(270, y), 120.0)
	_book_note(str(int(port.get("sailors", 0))), Vector2(392, y), 40.0, true)
	_book_note(word.call("Mann"), Vector2(440, y), 80.0)
	_book_note(Balance.coin(25), Vector2(500, y), 100.0, true)
	y += 18.0
	_book_note(word.call("Proviant"), Vector2(270, y), 120.0)
	_book_note(str(int(port.get("provision_pool", 0))), Vector2(392, y), 40.0, true)
	_book_note(word.call("Rationen"), Vector2(440, y), 80.0)
	_book_note(Balance.coin(1), Vector2(500, y), 100.0, true)


## 0x6c168: in another's port the page's lower half is the viewer's own sites there, counted for
## the port's two goods (FUN_000652d0).
func _book_port_own_sites(world: World, port: Dictionary, top: float) -> void:
	_book_note(GameText.text("INFOVIEW", "Produktionsstaetten"), Vector2(240, top), 300.0)
	var y := top + 18.0
	_book_flag("player", Vector2(270, y + 1))
	_book_note(_page_owner_name("player"), Vector2(293, y), 140.0)
	var plots: Array = port.get("plots", [])
	var owners_of: Array = port.get("plot_owners", [])
	for good_id in (port.get("produces", []) as Array).slice(0, 2):
		var count := 0
		for index in plots.size():
			if str(plots[index]) == str(good_id) and index < owners_of.size() and str(owners_of[index]) == "player":
				count += 1
		_book_note(str(count), Vector2(392, y), 40.0, true)
		_book_note(str(world.goods.get(good_id, {}).get("name", good_id)), Vector2(440, y), 120.0)
		y += 18.0


## The lists run the nations in their order, the neutral town last.
func _page_owners() -> Array:
	var owners: Array = []
	for number in 4:
		owners.append(Balance.owner_for(number))
	owners.append("neutral")
	return owners


func _page_owner_name(who: String) -> String:
	if who == "neutral":
		return GameText.ui("Neutral")
	return str(Balance.nation_names[_page_owners().find(who)])


func _book_port_works(world: World, port: Dictionary) -> void:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var plots: Array = port.get("plots", [])
	var flags: Array = port.get("lot_flags", [])
	var yes := func(on: bool) -> String: return word.call("Ja" if on else "Nein")
	_book_note(word.call("Produktionsstaetten"), Vector2(240, 124), 300.0)
	_page_row(144, word.call("Produktivitaet"), "%d %%" % (int(world.town_rate(port)) * 10))
	_page_row(162, word.call("Anzahl Grundstuecke"), str(plots.size()))
	_page_row(180, word.call("Freie Grundstuecke"), str(plots.count("")))
	_page_row(198, word.call("Strassen"), yes.call(flags.any(func(flag): return int(flag) & 2 != 0)))
	_page_row(216, word.call("Fluss"), yes.call(flags.any(func(flag): return int(flag) & 1 != 0)))
	var y := 250.0
	var owners_of: Array = port.get("plot_owners", [])
	for who: String in _page_owners():
		_book_flag(who, Vector2(270, y + 1))
		_book_note(_page_owner_name(who), Vector2(293, y), 140.0)
		for good_id in (port.get("produces", []) as Array).slice(0, 2):
			var count := 0
			for index in plots.size():
				var holder := str(owners_of[index]) if index < owners_of.size() and str(owners_of[index]) != "" else str(port.get("owner", ""))
				if str(plots[index]) == str(good_id) and holder == who:
					count += 1
			_book_note(str(count), Vector2(392, y), 40.0, true)
			_book_note(str(world.goods.get(good_id, {}).get("name", good_id)), Vector2(440, y), 120.0)
			_book_note(Balance.coin(count * world.build_cost(str(port["id"]), str(good_id))), Vector2(500, y), 100.0, true)
			y += 18.0


func _book_port_yard(world: World, port: Dictionary) -> void:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	_book_note("%s %s %d" % [word.call("Werft"), word.call("Technologiestufe"), 1 + world.tech], Vector2(240, 88), 330.0)
	_book_note(word.call("Schiffstyp"), Vector2(240, 124), 100.0)
	_book_note(word.call("Status"), Vector2(356, 124), 100.0)
	_book_note(word.call("Preis"), Vector2(500, 124), 100.0, true)
	var work: Dictionary = port.get("yard_work", {})
	var shares := _yard_shares(port)
	var y := 170.0 - 54.0
	for index in Balance.YARD_HULLS.size():
		var hull: String = Balance.YARD_HULLS[index]
		var left := int(work.get(hull, 0))
		var total := maxi(1, Balance.yard_work_for(hull))
		var ordered := World.hull_ordered(port, hull)
		# 1.3 0xfd4a4..0xfd4de: a hull has a row when it is ordered (0x13580), finished (0x13450) or
		# has work done (0x135b0 above 0), so an empty slot has none and the rows close up, three
		# lines apart (0xfd487).
		@warning_ignore("integer_division")
		var done := 100 if left == 1 else (0 if left == 0 else clampi((total - left) * 100 / total, 1, 100))
		if not ordered and done <= 0:
			continue
		y += 54.0
		var picture := TextureRect.new()
		picture.texture = Style.sheet_region("res://assets/battle/result_ships.png", int(YARD_PICTURES[hull][2]), YARD_PICTURE, 23)
		picture.position = Vector2(240, y - 22)
		picture.size = Vector2(YARD_PICTURE)
		_yard_picture(picture)
		_book_note(GameText.text("MAIN", "%d.Schiffstyp" % (index + 1)), Vector2(315, y + 8), 120.0)
		# 0xfd323..0xfd3ea: the gauge 0x6afb0, 200 wide and 15 high, filled clamp(percent, 3, 100) x 2
		# pixels, in palette 7, 9, 8 (top, bottom, middle) for a hull ordered or finished and 0xd, 0xf,
		# 0xe for any other (a hull whose order was cancelled), the rest in 0x1e.
		_book_gauge(Vector2(314, y - 10), clampi(done, 3, 100) * 2, ordered or done == 100)
		_book_note("%d %%" % done, Vector2(318, y - 13), 60.0)
		# 0xf9f30 with 0x971d0: the months of an ordered hull's share of the pass, else 0.
		var months := yard_months(total, left, int(shares.get(hull, 0))) if ordered else 0
		_book_note("%d %s" % [months, word.call("Monate")], Vector2(500, y - 13), 100.0, true)
		_book_note(Balance.coin(world.hull_price(hull, str(port["id"]))), Vector2(500, y + 5), 100.0, true)


## The book's gauge (0x6afb0 from 0xfd3ea): 200 x 15, `fill` pixels from the left in yellow
## (palette 7, 9, 8: the top line, the bottom line, between) or red (0xd, 0xf, 0xe), the rest in 0x1e.
func _book_gauge(at: Vector2, fill: int, yellow: bool) -> void:
	var lines: Array = [Color("ffff00"), Color("e6e600"), Color("d6d600")] if yellow else [Color("fa5050"), Color("da2828"), Color("b60404")]
	var parts: Array = [[Vector2(0, 0), Vector2(fill, 1), lines[0]], [Vector2(0, 1), Vector2(fill, 13), lines[1]], [Vector2(0, 14), Vector2(fill, 1), lines[2]],
			[Vector2(fill, 0), Vector2(200 - fill, 15), Color("b68548")]]
	for part in parts:
		if (part[1] as Vector2).x <= 0:
			continue
		var block := ColorRect.new()
		block.color = part[2]
		block.position = at + (part[0] as Vector2)
		block.size = part[1]
		block.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_fit.add_child(block)


func _book_port_fort(_world: World, port: Dictionary) -> void:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var type := clampi(int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE)), 0, 3)
	var cannons := int(port.get("fort_cannons", 0))
	var garrison := int(port.get("fort_garrison", 0))
	var level := int(port.get("fort_level", 0))
	var yes := func(on: bool) -> String: return word.call("Ja" if on else "Nein")
	_book_note(word.call("Kanonen"), Vector2(240, 88), 200.0)
	_page_row(108, "%s (0..%d)" % [word.call("Anzahl"), level], str(cannons))
	@warning_ignore("integer_division")
	_page_row(126, word.call("Besetzt"), str(mini(cannons, garrison / maxi(1, Balance.GUN_CREW[type + 1]))))
	_page_row(144, word.call("Kanonentyp"), "%d %s" % [[6, 12, 18, 24][type], word.call("Pfund")])
	_page_row(162, word.call("Reichweite"), "%d %s" % [BattleSim.RANGE[type], word.call("Meter")])
	_page_row(180, word.call("Bedienung"), "%d %s" % [cannons * Balance.GUN_CREW[type + 1], word.call("Mann")])
	_page_row(198, "%s (0..999)" % word.call("Munition"), "%d %s" % [int(port.get("fort_shot", 0)), word.call("Kugeln")])
	_page_row(216, word.call("Munitionsgewicht"), "%d %s" % [Balance.SHOT_KG[type], word.call("kg")])
	_book_note(word.call("Besatzung"), Vector2(240, 232), 200.0)
	# FUN_00064820 (from 0x68671): red while the garrison is at or under 15.
	_page_row(252, "%s (15..800)" % word.call("Staerke"), "%d %s" % [garrison, word.call("Mann")], 270.0, 8 if garrison <= 15 else -1)
	_page_row(270, "%s (0..100)" % word.call("Moral"), "100 %")
	_page_row(288, word.call("Monatssold"), Balance.coin(garrison * 2))
	_book_note(word.call("Ausbau"), Vector2(240, 304), 200.0)
	_page_row(324, "%s (0..10)" % word.call("Ausbaustufe"), str(level))
	_page_row(342, word.call("Ausbaustufe Auftrag"), str(int(port.get("fort_ordered", level))))
	_page_row(360, word.call("Beschaedigung"), "%d %%" % int(port.get("fort_damage", 0)))
	_page_row(378, word.call("Reparaturauftrag"), yes.call(bool(port.get("fort_repairing", false))))
	_page_row(396, word.call("Reparaturanstrengung"), "0")


func _book_hulls(_world: World, hulls: Array, ships: int, stop: int) -> Array:
	var rows: Array = [[[stop, GameText.text("INFOVIEW", "Anzahl Schiffe")], [9, str(ships), "right"]]]
	for index in 5:
		rows.append([[stop + 1, GameText.text("INFOVIEW", "%d.Schiffstypen" % (index + 1))], [9, str(hulls[index]), "right"]])
	return rows


## Rows of [stop index, text] pairs for a page.
## Seen on the real game: the fleets' and the ships' goods page, every good with what is aboard.
func _info_fleet_goods(world: World) -> Array:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var rows: Array = [[[0, word.call("Ausgaben R2")], [393, word.call("Menge"), "right"], [525, word.call("Wert"), "right"]], []]
	var total := 0
	var worth := 0
	for good_id in world.goods.keys():
		var held := 0
		for fleet in world.fleets:
			held += world.cargo_amount(fleet, str(good_id))
		var value: int = held * world.good_value(str(good_id))
		total += held
		worth += value
		rows.append([[0, str(world.goods[good_id].get("name", good_id))], [393, str(held), "right"], [525, Balance.coin(value), "right"]])
	rows.append([])
	rows.append([[0, word.call("Ausgaben Summe")], [393, str(total), "right"], [525, Balance.coin(worth), "right"]])
	return rows


## A ship's pages, row by row as on the real game: [Schiff R01..R03].
## 0x701ba, [ShipSpeed]: the graph, its scales in knots (FUN_0010ead0, a strength is three), the
## wind rose (chunk 4) and the wind and speed now. Places by the real page.
func _info_speed(world: World, fleet: Dictionary, ship: Dictionary) -> void:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var graph := SpeedGraph.new()
	graph.curves = world.speed_curves(fleet, ship)
	graph.strength = world.speed_page_wind(fleet)
	graph.speed_now = world.speed_page_now(fleet, ship)
	_fit.add_child(graph)
	var knots: String = word.call("sm/h")
	var text := func(said: String, at: Vector2, right := false) -> void:
		var cell := Label.new()
		cell.text = said
		cell.position = at - Vector2(300.0 if right else 0.0, 0.0)
		cell.size = Vector2(300, 18)
		if right:
			cell.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		cell.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label(cell, 15)
		_fit.add_child(cell)
	text.call("%s %s" % [word.call("Schiffsgeschwindigkeit"), knots], Vector2(260, 111))
	for step in [0, 5, 10, 15]:
		text.call(str(step), Vector2(260, 281 - step * 10), true)
		text.call(str(step * 3), Vector2(270 + step * 20, 299))
	text.call("%s %s" % [word.call("Windstaerke"), knots], Vector2(590, 316), true)
	text.call(word.call("Windrichtung"), Vector2(263, 326))
	var rose := TextureRect.new()
	rose.texture = Style.art("res://assets/info/rose.png")
	rose.position = Vector2(270, 354)
	rose.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(rose)
	var now := graph.speed_now
	text.call("%s: %d %s" % [word.call("Windstaerke"), graph.strength * 3, knots], Vector2(380, 379))
	@warning_ignore("integer_division")
	text.call("%s: %d%s%d %s" % [word.call("Geschwindigkeit"), now / 10, word.call("DezimalPunkt"), now % 10, knots], Vector2(380, 396))
	var any := false
	for curve: Array in graph.curves:
		any = any or curve.max() > 0
	if not any:
		text.call(word.call("Man Unfaehig"), Vector2(380, 413))


func _info_ship(world: World, fleet: Dictionary, ship: Dictionary, spec: Dictionary, view: Dictionary, tab: String) -> Array:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var hull := str(ship.get("type", ""))
	var kind := clampi(int(ship.get("gun_type", 1)) - 1, 0, 3)
	var guns := int(ship.get("guns", 0))
	var crew := int(ship.get("crew", 0))
	var shot := int(ship.get("shot", 0))
	var food := int(ship.get("provisions", 0))
	var rows: Array = [[[0, "%s %s, %s %d" % [str(spec.get("name", hull)), str(ship.get("name", "")), word.call("Technologiestufe"), 1 + int(ship.get("sail", 0))]]], []]
	var pair := func(label: String, value: String) -> void: rows.append([[1, label], [9, value, "right"]])
	# The book's red, face 8, for a figure that is bad (0x6e943, 0x6ed48, FUN_00064820).
	var red_pair := func(label: String, value: String, bad: bool) -> void:
		if bad:
			rows.append([[1, label, "", 8], [9, value, "right", 8]])
		else:
			rows.append([[1, label], [9, value, "right"]])
	if tab == "Speed":
		_info_speed(world, view, ship)
		return rows
	if tab == "Load":
		rows.append([[0, word.call("Ladung")]])
		rows.append([[1, word.call("Waren")], [5, word.call("Menge"), "right"], [9, word.call("Wert"), "right"]])
		var loaded: Array = (ship.get("cargo", {}) as Dictionary).keys()
		for slot in 2:
			if slot < loaded.size():
				var good := str(loaded[slot])
				var held := int(ship["cargo"][good])
				rows.append([[1, str(world.goods.get(good, {}).get("name", good))], [5, str(held), "right"], [9, Balance.coin(held * world.good_value(good)), "right"]])
			else:
				rows.append([[1, "----"], [5, "0", "right"], [9, Balance.coin(0), "right"]])
		rows.append([[0, word.call("Laderaum")]])
		var hold := world.ship_hold_tons(ship)
		var loads := 0
		for amount in (ship.get("cargo", {}) as Dictionary).values():
			loads += int(amount)
		var used := Balance.fitting_tons(crew, food, guns, int(ship.get("gun_type", 1)), shot, loads)
		pair.call(word.call("Frachtraum gesamt"), "%d t" % hold)
		pair.call(word.call("Frachtraum frei"), "%d t" % maxi(0, hold - used))
		pair.call(word.call("Frachtraum belegt"), "%d t" % used)
		var part := func(label: String, tons: int) -> void: rows.append([[2, label], [9, "%d t" % tons, "right"]])
		@warning_ignore("integer_division")
		part.call(word.call("Kanonen"), guns * (int(Balance.GUN_BODY[kind]) + 200) / 1000 + guns * Balance.GUN_TONS)
		@warning_ignore("integer_division")
		part.call(word.call("Munition"), shot * int(Balance.SHOT_KG[kind]) / 1000)
		@warning_ignore("integer_division")
		part.call(GameText.text("MAIN", "Mannschaft").to_lower(), crew * 100 / 1000 + crew / 2)
		@warning_ignore("integer_division")
		part.call(word.call("Proviant"), food * 40 / 1000)
		part.call(word.call("Waren"), loads * Balance.LOAD_TONS)
		return rows
	var least := int(spec.get("crew_min", 0))
	var gun_men := Balance.gun_crew(int(ship.get("gun_type", 1)))
	@warning_ignore("integer_division")
	var manned := mini(guns, maxi(0, crew - least) / maxi(1, gun_men))
	var none := "----"
	rows.append([[0, word.call("Zustand")]])
	# 0x6e93b: red over 50 damage.
	red_pair.call(word.call("Beschaedigung"), "%d %%" % int(ship.get("damage", 0)), int(ship.get("damage", 0)) > 50)
	pair.call("%s (0..%d)" % [word.call("Lecks"), int(spec.get("leak_max", 0))], str(int(ship.get("leaks", 0))))
	var speed := roundi(world.fleet_speed(view) * 10.0) if str(fleet.get("port_id", "")) == "" else 0
	@warning_ignore("integer_division")
	pair.call("%s (0..%d)" % [word.call("Geschwindigkeit im Schnitt"), Balance.top_speed(int(spec.get("speed", 0)), int(ship.get("sail", 0)))], "%d%s%d %s" % [speed / 10, word.call("DezimalPunkt"), speed % 10, word.call("sm/h")])
	@warning_ignore("integer_division")
	var weeks := Balance.store_weeks(food, crew)
	# 0x6ed2a..0x6ed4a: red while the ship's weeks of stores (FUN_000d3fe0) are fewer than the
	# fleet's route needs (FUN_0010bfa0: its moves over the slowest speed, 99 with none).
	red_pair.call(word.call("Proviantvorrat"), GameText.ui("%d weeks") % weeks, weeks < _route_weeks(world, fleet))
	rows.append([[0, word.call("Kanonen")]])
	pair.call("%s (0..%d)" % [word.call("Anzahl"), Balance.gun_ports(hull, int(ship.get("sail", 0)))], str(guns))
	pair.call(word.call("Besetzt"), str(manned))
	pair.call(word.call("Kanonentyp"), "%d %s" % [int([6, 10, 18, 32][kind]), word.call("Pfund")] if guns > 0 else none)
	pair.call(word.call("Reichweite"), "%d %s" % [int(BattleSim.RANGE[kind]), word.call("Meter")] if guns > 0 else none)
	pair.call(word.call("Bedienung"), "%d %s" % [guns * gun_men, word.call("Mann")] if guns > 0 else none)
	pair.call("%s (0..999)" % word.call("Munition"), "%d %s" % [shot, word.call("Kugeln")])
	pair.call(word.call("Munitionsgewicht"), "%d %s" % [int(Balance.SHOT_KG[kind]), word.call("kg")] if guns > 0 else none)
	rows.append([[0, GameText.text("MAIN", "Mannschaft").to_lower()]])
	# FUN_00064820 writes "%s (%ld..%ld)" in red while the figure is at or under the low end.
	red_pair.call("%s (%d..%d)" % [word.call("Staerke"), least, Balance.crew_limit(hull, int(ship.get("sail", 0)))], "%d %s" % [crew, word.call("Mann")], crew <= least)
	pair.call("%s (0..100)" % word.call("Moral"), "%d %%" % (100 - mini(int(ship.get("morale", 0)), 100)))
	pair.call(word.call("Monatssold"), Balance.coin(int(world.ship_month_pay(ship))))
	return rows


## FUN_0006d2b3, a fleet's page: "Flotte" with its name and order (0x190814), then its ships,
## intact (damage 50 or less and leaks under half the limit, 0x6d501..0x6d529) and damaged, the
## port it makes for (FUN_0010c640, unknown when the nation does not know it), where it is
## (FUN_0010c5c0, at sea or off a port), the arrival in weeks (FUN_0010bfa0), the stores in weeks
## (FUN_000d5a00, red while fewer than the route needs), the speed (FUN_0010c550), the guns and
## those manned (FUN_000d5ce0, FUN_000d5b80), the crew (FUN_000d5840), the shot (FUN_000d5c60),
## the goods aboard and still to load (FUN_000d6120, FUN_000d6180), the free hold
## (FUN_000d5fb0) and the goods' value (FUN_00109560).
func _info_fleet(world: World, fleet: Dictionary) -> Array:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var rows: Array = []
	if fleet.is_empty():
		return rows
	var ships: Array = fleet.get("ships", [])
	var task := clampi(int(fleet.get("task", 0)), 0, Harbor.TASK_KEYS.size() - 1)
	rows.append([[0, "%s %s, %s" % [word.call("Flotte"), str(fleet.get("name", "")), GameText.text("MAIN", Harbor.TASK_KEYS[task])]]])
	rows.append([])
	var pair := func(label: String, value: String, face := -1) -> void:
		if face >= 0:
			rows.append([[1, label, "", face], [9, value, "right", face]])
		else:
			rows.append([[1, label], [9, value, "right"]])
	var intact := 0
	for ship: Dictionary in ships:
		var limit := int(world.ships.get(str(ship.get("type", "")), {}).get("leak_max", 0))
		if int(ship.get("damage", 0)) <= 50 and limit / 2 > int(ship.get("leaks", 0)):
			intact += 1
	pair.call(word.call("Schiffe gesamt"), str(ships.size()))
	pair.call(word.call("Schiffe intakt"), str(intact))
	pair.call(word.call("Schiffe beschaedigt"), str(ships.size() - intact))
	var dest := world.port_by_id(str(fleet.get("dest_id", "")))
	pair.call(word.call("Zielhafen"), str(dest.get("name", "")) if not dest.is_empty() and world.port_known(str(dest["id"])) else word.call("unbekannt"))
	var here := world.port_by_id(str(fleet.get("port_id", "")))
	var place: String = str(here.get("name", "")) if not here.is_empty() else word.call("vor Hafen" if bool(fleet.get("at_gate", false)) else "auf See")
	pair.call(word.call("Standort"), place)
	var weeks := func(count: int) -> String: return "%d %s" % [count, word.call("Woche" if count == 1 else "Wochen")]
	var route := _route_weeks(world, fleet)
	pair.call(word.call("geschaetzte Ankunft"), weeks.call(route))
	var food := 0
	var men := 0
	var guns := 0
	var manned := 0
	var shot := 0
	for ship: Dictionary in ships:
		food += int(ship.get("provisions", 0))
		men += int(ship.get("crew", 0))
		guns += int(ship.get("guns", 0))
		shot += int(ship.get("shot", 0))
		var least := int(world.ships.get(str(ship.get("type", "")), {}).get("crew_min", 0))
		@warning_ignore("integer_division")
		manned += mini(int(ship.get("guns", 0)), maxi(0, int(ship.get("crew", 0)) - least) / maxi(1, Balance.gun_crew(int(ship.get("gun_type", 1)))))
	@warning_ignore("integer_division")
	var stores := 0 if food <= 0 else (99 if men < 1 else mini(food / men, 99))
	# 0x6db0b..0x6db25: red while the stores last fewer weeks than the route needs.
	pair.call(word.call("Proviantvorrat"), weeks.call(stores), 8 if stores < route else -1)
	var speed := roundi(world.fleet_speed(fleet) * 10.0) if not ships.is_empty() else 0
	@warning_ignore("integer_division")
	pair.call(word.call("Geschwindigkeit"), "%d%s%d %s" % [speed / 10, word.call("DezimalPunkt"), speed % 10, word.call("sm/h")])
	pair.call(word.call("Kanonen gesamt"), str(guns))
	pair.call(word.call("Kanonen besetzt"), str(manned))
	pair.call(word.call("Besatzung gesamt"), "%d %s" % [men, word.call("Mann")])
	pair.call(word.call("Munition gesamt"), "%d %s" % [shot, word.call("Kugeln")])
	pair.call(word.call("Waren geladen"), str(world.cargo_used(fleet)))
	pair.call(word.call("Waren zuladbar"), str(world.free_cargo(fleet)))
	pair.call(word.call("freier Frachtraum"), "%d t" % world.free_tons(fleet))
	pair.call(word.call("Warenwert"), Balance.coin(Planner.cargo_value(world, fleet)))
	return rows


## FUN_0010bfa0: the weeks a fleet's route takes, its moves left over the slowest ship's speed;
## 99 when it cannot sail, 0 with no route.
static func _route_weeks(world: World, fleet: Dictionary) -> int:
	var moves := world.route_ticks(fleet)
	if moves <= 0:
		return 0
	var speed := int(world.fleet_speed(fleet)) if not (fleet.get("ships", []) as Array).is_empty() else 0
	@warning_ignore("integer_division")
	return 99 if speed < 1 else moves / speed


func _info_rows(world: World, topic: String, pick: String, tab: String) -> Array:
	if pick == "" and tab == "Goods" and topic in ["fleets", "ships"]:
		return _info_fleet_goods(world)
	if pick == "" and tab in ["Summary", "Ports", "Finances"]:
		return _book_page(world, topic)
	if pick == "" and ((topic == "war" and tab == "Ships") or tab == "Countries" or tab == "Profit" or tab == "Property"):
		return []
	var rows: Array = []
	match topic:
		"goal":
			var missions := world.missions
			if tab == "Career":
				# Karriere (0x2130f0). Seen on the real game: the ranks reached, in the large face.
				rows.append([])
				for index in Balance.RANK_NAMES.size():
					if world.rank_months.has(index):
						var word := GameText.text("MAIN", "Titel%d" % index)
						rows.append([[0, word, "", 2], [9, world.rank_date_text(index), "right", 2]])
			elif tab == "Missions":
				var said := func(key: String) -> String: return GameText.text("INFOVIEW", key)
				rows.append([[0, said.call("MPunkte")], [9, str(missions.points), "right"]])
				rows.append([[0, said.call("MAnzahl")], [9, str(missions.offered), "right"]])
				rows.append([])
				rows.append([[1, said.call("MAbgelehnt")], [9, str(missions.refused), "right"]])
				rows.append([[1, said.call("MAngenommen")], [9, str(missions.accepted), "right"]])
				rows.append([])
				rows.append([[2, said.call("MErfolg")], [9, str(missions.succeeded), "right"]])
				rows.append([[2, said.call("MAktiv")], [9, GameText.text("MAIN", "ja" if missions.phase == "active" else "nein"), "right"]])
			else:
				var aims := [GameText.text("MAIN", "Ziel0"), GameText.ui("Conquer %d ports") % world.goal_ports, GameText.ui("Wealth of %s") % Balance.format_gold(world.goal_wealth)]
				var rank_key := "Titel%d" % maxi(Balance.RANK_NAMES.find(world.rank), 0)
				rows.append([[0, GameText.text("INFOVIEW", "Rang")], [9, "%s%s %s" % [GameText.text("MAIN", rank_key), GameText.text("INFOVIEW", "Rang seit"), world.rank_since_text()], "right"]])
				rows.append([[0, GameText.text("INFOVIEW", "WertungGesamt")], [9, str(world.score()), "right"]])
				rows.append([[0, GameText.text("INFOVIEW", "MErfolg")], [9, str(missions.succeeded), "right"]])
				rows.append([[0, GameText.text("INFOVIEW", "Spielziel")], [9, str(aims[world.goal]), "right"]])
				rows.append([])
				rows.append([[3, GameText.text("INFOVIEW", "Schiffe"), "right"], [5, GameText.text("INFOVIEW", "Haefen"), "right"], [9, str(aims[world.goal]), "right"]])
				for share: Array in world.goal_shares():
					rows.append([[3, "%d%%" % int(share[1]), "right"], [5, "%d%%" % int(share[2]), "right"], [9, "%d%%" % int(share[3]), "right"], ["flag", str(share[0])]])
				rows.append([])
				rows.append([[0, GameText.text("INFOVIEW", "SzielGewichtung")]])

		"fleets":
			if pick != "":
				return _info_fleet(world, world.fleet_by_id(pick))
			elif tab == "Goods":
				for good_id in world.goods.keys():
					var total := 0
					for fleet in world.fleets:
						total += world.cargo_amount(fleet, str(good_id))
					if total > 0:
						rows.append([[0, str(world.goods[good_id].get("name", good_id))], [5, total]])
			else:
				rows.append([[0, "Fleets:"], [5, world.fleets.size()]])
				for fleet in world.fleets:
					var where := str(world.port_by_id(str(fleet.get("port_id", ""))).get("name", "at sea")) if str(fleet.get("port_id", "")) != "" else "at sea"
					# [Man Unfaehig]
					if str(fleet.get("port_id", "")) == "" and world.fleet_speed(fleet) <= 0.0:
						where = "Unable to manoeuvre!"
					rows.append([[0, str(fleet.get("name", ""))], [4, GameText.ui("%d ships") % (fleet["ships"] as Array).size()], [7, where]])
		"ships":
			if pick != "":
				# Status: the ship type, the fleet and the ship's figures (handbook 7, Schiffe).
				var parts := pick.split(":")
				var fleet := world.fleet_by_id(parts[0])
				var index := int(parts[1]) if parts.size() > 1 else 0
				if fleet.is_empty() or index >= (fleet["ships"] as Array).size():
					return rows
				var ship: Dictionary = fleet["ships"][index]
				var spec: Dictionary = world.ships.get(str(ship.get("type", "")), {})
				var view := fleet.duplicate()
				view["ships"] = [ship]
				return _info_ship(world, fleet, ship, spec, view, tab)
			var count := 0
			var worth := 0
			for fleet in world.fleets:
				for ship in fleet["ships"]:
					var spec: Dictionary = world.ships.get(str(ship.get("type", "")), {})
					count += 1
					worth += world.hull_price(str(ship.get("type", "")))
					rows.append([[0, str(spec.get("name", ship.get("type", "")))], [4, str(fleet.get("name", ""))], [7, Balance.format_gold(world.hull_price(str(ship.get("type", ""))))]])
			rows.append([[0, "Total"], [4, GameText.ui("%d ships") % count], [7, Balance.format_gold(worth)]])
		"ports":
			if pick != "":
				return []
			elif tab == "Production":
				# PListe: Ort, Ware, Jahr, Wert. The remake keeps no building year.
				var worth := 0
				for port in world.ports:
					var owners: Array = port.get("plot_owners", [])
					var plots: Array = port.get("plots", [])
					for index in plots.size():
						if str(plots[index]) == "" or (index < owners.size() and str(owners[index]) != "player"):
							continue
						var value := world.build_cost(str(port["id"]), str(plots[index]))
						worth += value
						rows.append([[0, str(port.get("name", ""))], [4, str(world.goods.get(plots[index], {}).get("name", plots[index]))], [7, Balance.format_gold(value)]])
				rows.append([[0, "Total"], [7, Balance.format_gold(worth)]])
			else:
				var people := 0
				var sailors := 0
				var food := 0
				for port in world.ports:
					if str(port.get("owner", "")) != "player":
						continue
					people += int(port.get("population", 0))
					sailors += int(port.get("sailors", 0))
					food += int(port.get("provision_pool", 0))
					rows.append([[0, str(port.get("name", ""))], [4, int(port.get("population", 0))], [6, GameText.ui("fort %d") % int(port.get("fort_level", 0))], [8, GameText.ui("yard") if bool(port.get("has_shipyard", false)) else ""]])
				rows.append([[0, "Inhabitants"], [4, people]])
				# The summary's foot: provisions and sailors in your ports (handbook 7).
				rows.append([[0, "Provisions"], [4, food]])
				rows.append([[0, "Sailors"], [4, sailors]])
		"trade":
			# Topic 0x1b: [HListeName], [HListeWare], [HListeArt] over the ports found so far.
			rows.append([[0, "Name"], [4, "Good"], [7, "Availability"]])
			for port in world.ports:
				if str(port["id"]) not in world.discovered:
					continue
				var first := true
				for pair in [["produces", "Supply"], ["demands", "Demand"]]:
					for good_id in (port.get(pair[0], []) as Array).slice(0, 2):
						rows.append([[0, str(port.get("name", "")) if first else ""], [4, str(world.goods.get(good_id, {}).get("name", good_id))], [7, pair[1]]])
						first = false
		"war":
			rows = _info_war(world, tab)
		"assets", "ship_list", "goods_list", "fort_list", "site_list", "yard_list":
			return _info_assets(world, tab)
		"income", "spending":
			return _info_ledger(world, topic, pick, tab)
	return rows


## 0x12e260 on: the book's lists of what the player owns, each with its total, at
## FUN_000da930's values, and the sum of them.
func _info_assets(world: World, tab: String) -> Array:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var gold := func(value: int) -> String: return Balance.format_gold(value)
	var lists := {"ships": [], "goods": [], "forts": [], "sites": [], "yards": []}
	var sums := {"ships": 0, "goods": 0, "forts": 0, "sites": 0, "yards": 0}
	var goods_held := 0
	var fort_guns := 0
	var fort_gear := 0
	var orders_due := 0
	var repairs_due := 0
	var add := func(list: String, row: Array, value: int) -> void:
		(lists[list] as Array).append(row)
		sums[list] = int(sums[list]) + value
	for fleet in world.fleets:
		for ship in fleet["ships"]:
			var hull := GameText.text("MAIN", "%d.Schiffstyp" % (Balance.YARD_HULLS.find(str(ship.get("type", ""))) + 1))
			var value := world.ship_value(ship)
			add.call("ships", [[0, str(ship.get("name", fleet.get("name", "")))], [3, hull], [9, Balance.coin(value), "right"]], value)
			for good_id in (ship.get("cargo", {}) as Dictionary).keys():
				var amount := int(ship["cargo"][good_id])
				var worth := amount * world.good_value(str(good_id))
				goods_held += amount
				add.call("goods", [[0, str(world.goods.get(good_id, {}).get("name", good_id))], [2, str(fleet.get("name", ""))], [6, str(amount), "right"], [9, Balance.coin(worth), "right"]], worth)
	for port in world.ports:
		if str(port.get("owner", "")) != "player":
			continue
		var place := str(port.get("name", ""))
		# Seen on the real game: the list has the places; the wealth adds the cannons, and the
		# garrison and shot stand as [Wert Verbrauch].
		var gear := int(port.get("fort_shot", 0)) * Balance.FORT_SHOT_PRICE + int(port.get("fort_garrison", 0)) * Balance.FORT_GARRISON_PRICE
		var guns_worth := int(port.get("fort_cannons", 0)) * Balance.fort_gun_price(int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE)))
		var fort := world.fort_value(port) - gear - guns_worth
		if fort > 0 or int(port.get("fort_level", 0)) > 0:
			fort_guns += guns_worth
			fort_gear += gear
			add.call("forts", [[0, place], [5, str(int(port.get("fort_level", 1))), "right"], [9, Balance.coin(fort), "right"]], fort)
			orders_due += maxi(0, int(port.get("fort_ordered", 0)) - int(port.get("fort_level", 0))) * Balance.fort_expand_price(int(port.get("price_byte", 0)), world.price_word)
			if bool(port.get("fort_repairing", false)):
				repairs_due += Planner.repair_price(world, port, 100)
		var yard := world.yard_value(port)
		if yard > 0:
			add.call("yards", [[0, place], [5, str(world.tech + 1), "right"], [9, Balance.coin(yard), "right"]], yard)
		for good_id in (port.get("produces", []) as Array).slice(0, 2):
			var held: int = world.stock(port, "player", str(good_id))
			if held > 0:
				var worth := held * world.good_value(str(good_id))
				goods_held += held
				add.call("goods", [[0, str(world.goods.get(good_id, {}).get("name", good_id))], [2, place], [6, str(held), "right"], [9, Balance.coin(worth), "right"]], worth)
		var plots: Array = port.get("plots", [])
		var owners: Array = port.get("plot_owners", [])
		for index in plots.size():
			if str(plots[index]) != "" and (index >= owners.size() or str(owners[index]) == "player"):
				var site: int = world.site_price(port, str(plots[index]))
				add.call("sites", [[0, place], [3, str(world.goods.get(str(plots[index]), {}).get("name", plots[index]))], [9, Balance.coin(site), "right"]], site)
	var rows: Array = []
	var blank := func(list: String, width: Array) -> void:
		if (lists[list] as Array).is_empty():
			var empty: Array = []
			for stop in width:
				empty.append([stop[0], stop[1]] + ([stop[2]] if stop.size() > 2 else []))
			rows.append(empty)
	var coin_of := func(list: String) -> String: return Balance.coin(int(sums[list]))
	match tab:
		"Ship list":
			rows.append([[0, word.call("SListeName")], [3, word.call("SListeTyp")], [9, word.call("SListeWert"), "right"]])
			rows.append_array(lists["ships"])
			blank.call("ships", [[0, "----"], [3, "----"], [9, Balance.coin(0), "right"]])
			_info_footer = "%s %s" % [word.call("SListeSumme"), coin_of.call("ships")]
		"Goods list":
			rows.append([[0, word.call("WListeWare")], [2, word.call("WListeOrt")], [6, word.call("WListeMenge"), "right"], [9, word.call("WListeWert"), "right"]])
			rows.append_array(lists["goods"])
			blank.call("goods", [[0, "----"], [2, "----"], [6, "0", "right"], [9, Balance.coin(0), "right"]])
			_info_footer = "%s %s" % [word.call("WListeSumme"), coin_of.call("goods")]
		"Forts":
			rows.append([[0, word.call("FListeName")], [5, word.call("FListeStufe"), "right"], [9, word.call("FListeWert"), "right"]])
			rows.append_array(lists["forts"])
			_info_footer = "%s %s" % [word.call("FListeSumme"), coin_of.call("forts")]
		"Production sites":
			rows.append([[0, word.call("PListeOrt")], [3, word.call("PListeWare")], [9, word.call("PListeWert"), "right"]])
			rows.append_array(lists["sites"])
			blank.call("sites", [[0, "----"], [3, "----"], [9, Balance.coin(0), "right"]])
			_info_footer = "%s %s" % [word.call("FListeSumme"), coin_of.call("sites")]
		"Yards":
			rows.append([[0, word.call("WerftListeOrt")], [5, word.call("WerftListeStufe"), "right"], [9, word.call("WerftListeWert"), "right"]])
			rows.append_array(lists["yards"])
			_info_footer = "%s %s" % [word.call("FListeSumme"), coin_of.call("yards")]
		_:
			rows.append([[0, word.call("Vermoegen")]])
			rows.append([])
			rows.append([[0, word.call("Wert Typ")], [6, word.call("Menge"), "right"], [9, word.call("Wert"), "right"]])
			rows.append([])
			var line := func(key: String, count: Variant, value: int) -> void:
				rows.append([[0, word.call(key)], [6, "" if count == null else str(count), "right"], [9, Balance.coin(value), "right"]])
			line.call("Wert Geld", null, world.gold)
			line.call("Wert Schiffe", (lists["ships"] as Array).size(), int(sums["ships"]))
			line.call("Wert Waren", goods_held, int(sums["goods"]))
			line.call("Wert Werften", (lists["yards"] as Array).size(), int(sums["yards"]))
			line.call("Wert Produktion", (lists["sites"] as Array).size(), int(sums["sites"]))
			line.call("Wert Festungen", (lists["forts"] as Array).size(), int(sums["forts"]) + fort_guns)
			line.call("Wert BezReparatur", null, repairs_due)
			line.call("Wert BezAusbau", null, orders_due)
			line.call("Wert Verbrauch", null, fort_gear)
			rows.append([])
			rows.append([[0, word.call("VermoegenGesamt")], [9, Balance.coin(world.total_wealth()), "right"]])
	return rows


## The income and spending pages: the totals, then the goods and hulls of the ledger, kept by
## World.log_trade and shown as the real game's tabs are.
## Seen on the real game: a line of the branch narrows every tab to that round, under
## [Einnahmen Topic11] and the like with its days.
func _info_ledger(world: World, topic: String, pick: String, tab: String) -> Array:
	var word := func(key: String) -> String: return GameText.text("INFOVIEW", key)
	var rows: Array = []
	var spending := topic == "spending"
	var period: Dictionary = world.book_round(int(pick)) if pick != "" else {}
	var earned: Dictionary = period.get("earn", world.books["earn"])
	var book: Dictionary = period.get("spend", world.books["spend"]) if spending else earned
	var trades: Dictionary = period.get("trade", world.trade_log)
	var head := func(key: String) -> String:
		return word.call(key) if period.is_empty() else "%s %s" % [word.call(key + "1"), str(period["span"])]
	var money := func(kinds: Array) -> int:
		var sum := 0
		for kind in kinds:
			sum += int(book.get(kind, 0))
		return sum
	match tab:
		"Income", "Spending":
			rows.append([[0, head.call("Ausgaben Topic1" if spending else "Einnahmen Topic1")]])
			rows.append([])
			var table: Array = INFO_SPEND_ROWS if spending else INFO_EARN_ROWS
			var total := 0
			for entry in table:
				var value: int = money.call(entry[1])
				total += value
				rows.append([[1, word.call(str(entry[0]))], [9, Balance.coin(value), "right"]])
			if not spending:
				for number in 4:
					var who := Balance.owner_for(number)
					if who == "player":
						continue
					var label := "%s %s" % [word.call("Gebuehr Protektion"), world.owner_name(who)]
					var support := int(earned.get("support_" + Balance.NATION_IDS[number], 0))
					total += support
					rows.insert(rows.size() - 1, [[1, label], [9, Balance.coin(support), "right"]])
			rows.append([])
			rows.append([[1, word.call("SumAusgaben" if spending else "Einnahmen Summe")], [9, Balance.coin(total), "right"]])
		"Income goods", "Bought goods":
			var sold: Dictionary = trades.get("bought" if spending else "sold", {})
			rows.append([[0, head.call("Ausgaben Topic2" if spending else "Einnahmen Topic2")]])
			rows.append([])
			rows.append([[0, word.call("Ausgaben R2")], [395, word.call("Menge"), "right"], [480, word.call("Preis"), "right"], [490, word.call("Nation")]])
			var sum := 0
			for key in sold.keys():
				var entry: Array = sold[key]
				sum += int(entry[1])
				rows.append([[0, str(world.goods.get(str(key).get_slice("|", 0), {}).get("name", key))], [395, str(entry[0]), "right"], [480, Balance.coin(int(entry[1])), "right"], [490, word.call("Markt") if str(key).get_slice("|", 1) == "neutral" else world.owner_name(str(key).get_slice("|", 1))]])
			if sold.is_empty():
				rows.append([[0, "----"], [395, "0", "right"], [480, Balance.coin(0), "right"], [490, "----"]])
			_info_footer = "%s %s" % [word.call("Ausgaben Summe"), Balance.coin(sum)]
		"Income ships", "Bought ships":
			var hulls: Dictionary = trades.get("ships_bought" if spending else "ships_sold", {})
			rows.append([[0, head.call("Ausgaben Topic3" if spending else "Einnahmen Topic3")]])
			rows.append([])
			rows.append([[1, word.call("Schiffstyp")], [6, word.call("Anzahl"), "right"], [9, word.call("Preis"), "right"]])
			var sum := 0
			for number in Balance.YARD_HULLS.size():
				var entry: Array = hulls.get(Balance.YARD_HULLS[number], [0, 0])
				sum += int(entry[1])
				rows.append([[1, GameText.text("MAIN", "%d.Schiffstyp" % (number + 1))], [6, str(entry[0]), "right"], [9, Balance.coin(int(entry[1])), "right"]])
			rows.append([])
			rows.append([[1, word.call("Ausgaben Summe")], [9, Balance.coin(sum), "right"]])
		"Built":
			var built: Dictionary = trades.get("built", {})
			rows.append([[0, head.call("Ausgaben Topic4")]])
			rows.append([])
			rows.append([[1, word.call("Ausgaben R2")], [6, word.call("Anzahl"), "right"], [9, word.call("Preis"), "right"]])
			var sum := 0
			for good_id in world.goods.keys():
				var entry: Array = built.get(good_id, [0, 0])
				sum += int(entry[1])
				rows.append([[1, str(world.goods[good_id].get("name", good_id))], [6, str(entry[0]), "right"], [9, Balance.coin(int(entry[1])), "right"]])
			rows.append([])
			rows.append([[1, word.call("Ausgaben Summe")], [9, Balance.coin(sum), "right"]])
	return rows


func _dull(arrow: TextureButton) -> void:
	arrow.disabled = true
	arrow.texture_disabled = arrow.texture_normal
	Style.engrave(arrow)


func _side_arrow(frame: int, at: Vector2, tip: String, action: Callable) -> TextureButton:
	var button := TextureButton.new()
	button.texture_normal = Style.sheet_region("res://assets/ui/gcomms_side.png", frame, Vector2i(11, 17), 10)
	button.texture_hover = Style.sheet_region("res://assets/ui/gcomms_side_lit.png", frame, Vector2i(11, 17), 10)
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.position = at
	button.size = Vector2(11, 17)
	button.tooltip_text = tip
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(action)
	return button


# FUN_000488c0 draws the yard board, HPANEL chunk 2, at (121, 170). FUN_00046da0
# puts "Technologie:" under the title and the five hull rows (FUN_00047160) at
# board + 101 across and +73, 38 apart, galleon first: hulls 4, 2, 1, 3, 0.
const YARD_ORIGIN := Vector2(121, 170)
const YARD_ROW_X := 101.0
const YARD_ROW_Y := 73.0
const YARD_ROW_STEP := 38.0
const YARD_ORDER: Array[int] = [4, 2, 1, 3, 0]
# In a row: the name at +14, +4 (109 wide), the price at +183 (64 wide), the
# 173 x 4 bar at +0, +27 (on the art's green line), "fertig" or the months at +183, +16, and the HICONS
# workers from +152 leftward.
const YARD_BAR_WIDTH := 173.0
const WORKER_SIZE := Vector2(11, 22)
const YARD_FLAG := Vector2(45, 17)
const BUY_MIDDLE := Vector2(0xa3, 0xad)
const BUY_LEFT := Vector2(8, 0xa0)
const BUY_RIGHT := Vector2(0x13d, 0x6e)
const BUY_ROWS := 64
const BUY_STEP := 19
const YARD_PICTURE := Vector2i(70, 48)
# FUN_00046da0: x, y and the GSHIPS frame of each hull.
const YARD_PICTURES := {
	"galleon": [28, 57, 8], "frigate": [28, 99, 6], "corvette": [32, 136, 2],
	"fluyt": [32, 174, 0], "brig": [37, 212, 4],
}


func show_shipyard(world: World, port_id: String) -> void:
	help_place = "Werftpanel"
	_use_picture("")
	var origin := YARD_ORIGIN
	_fit.add_child(_yard_exit(true))
	_mount_panel(origin)
	var port := world.port_by_id(port_id)
	_heading(GameText.text("MAIN", "Werft"), Rect2(origin.x + YARD_ROW_X, origin.y + 13, 175, 24), 2)
	_heading(GameText.ui("Technology: %d") % (world.tech + 1), Rect2(origin.x + YARD_ROW_X, origin.y + 37, 165, 18), 0)
	_yard_pictures(port, origin)
	var work: Dictionary = port.get("yard_work", {})
	var shares := _yard_shares(port)
	var own := str(port.get("owner", "")) == "player"
	for slot in YARD_ORDER.size():
		var hull := Balance.YARD_HULLS[YARD_ORDER[slot]]
		var spec: Dictionary = world.ships[hull]
		var row := origin + Vector2(YARD_ROW_X, YARD_ROW_Y + YARD_ROW_STEP * slot)
		var total := maxi(1, int(Balance.YARD_WORK[YARD_ORDER[slot]]))
		var left := int(work.get(hull, 0))
		# "AuftragWerft". 1.3 0xc8ed0: in the nation's own port the row of an unfinished hull orders
		# it or cancels its order (Commands.OrderHull); a finished hull's row does nothing (0x13450),
		# as does any row in another nation's port. A finished hull is bought from the harbor.
		var area := _plank("", Rect2(row + Vector2(0, 2), Vector2(YARD_BAR_WIDTH + 70, 30)))
		area.tooltip_text = GameText.text("MOUSE", "AuftragWerft")
		if own and left != 1:
			area.pressed.connect(order_requested.emit.bind(hull))
		_fit.add_child(area)
		# FUN_00047160: the ship type's widget is face 1 (0x471d7..0x4720f), the price face 0.
		_caption(str(spec["name"]), Rect2(row + Vector2(14, 4), Vector2(109, 18)), 1)
		_caption(Balance.coin(world.hull_price(hull, port_id)), Rect2(row + Vector2(183, -2), Vector2(64, 17)))
		if left == 1:
			_yard_bar(row + Vector2(0, 27), YARD_BAR_WIDTH, true)
			_caption(GameText.text("MAIN", "fertig"), Rect2(row + Vector2(183, 14), Vector2(64, 17)))
			continue
		# 1.3 0xc4680: the bar is filled by the work done (0x135b0: clamp((total - left) x 100 /
		# total, 1, 100), 0 for an empty slot), clamp(percent x 173 / 100, 2, 171) wide (0xc4884);
		# green with the workers and the months for an ordered hull (0x13580), red for any other
		# (0xc4a0a: palette 0xd, 0xf, 0xe), a cancelled hull or an empty slot.
		@warning_ignore("integer_division")
		var percent := 0 if left <= 1 else clampi((total - left) * 100 / total, 1, 100)
		@warning_ignore("integer_division")
		var fill := clampi(percent * int(YARD_BAR_WIDTH) / 100, 2, int(YARD_BAR_WIDTH) - 2)
		var ordered := World.hull_ordered(port, hull)
		_yard_bar(row + Vector2(0, 27), fill, ordered)
		if ordered:
			var share := int(shares.get(hull, 0))
			_workers(row + Vector2(152, 27), share)
			if share > 0:
				var months := yard_months(total, left, share)
				_caption("%d %s" % [months, GameText.ui("month") if months < 2 else GameText.ui("months")], Rect2(row + Vector2(183, 14), Vector2(64, 17)))


## FUN_0012c0e0 (read 2026-11-17): the work done in percent, clamp((total - work) x 100 / total,
## 1, 100) (FUN_000d21d0), gives what is left, total - total x percent / 100, and the months are
## clamp(left / share >> 2, 1, left) with FUN_00117730, the clamp.
static func yard_months(total: int, work: int, share: int) -> int:
	if share <= 0 or total <= 0:
		return 0
	var percent := clampi((total - work) * 100 / total, 1, 100)
	var rest := total - total * percent / 100
	return clampi((rest / share) >> 2, 1, maxi(1, rest))


## FUN_00046da0: the owner's flag at +45, +17, and each hull's GSHIPS picture over its
## shape on the board (FUN_00047000).
func _yard_pictures(port: Dictionary, origin: Vector2) -> void:
	var flag := TextureRect.new()
	flag.texture = Style.sheet_region(Balance.flag_sheet(), Balance.flag_frame(str(port.get("owner", "player"))), KONTOR_FLAG, 19)
	flag.position = origin + YARD_FLAG
	_yard_picture(flag)
	for hull in YARD_PICTURES:
		var picture := TextureRect.new()
		picture.texture = Style.sheet_region("res://assets/battle/result_ships.png", int(YARD_PICTURES[hull][2]), YARD_PICTURE, 23)
		picture.position = origin + Vector2(YARD_PICTURES[hull][0], YARD_PICTURES[hull][1])
		_yard_picture(picture)
		# 1.3 0xc9c30: a hull's picture (0x599e + i x 0xfb) clicks (0xca9ea) and opens its page
		# (0xc96b0, the ship's page).
		picture.mouse_filter = Control.MOUSE_FILTER_STOP
		picture.set_meta("hull", str(hull))
		picture.gui_input.connect(func(event: InputEvent) -> void:
			if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
				picture.accept_event()
				Voices.ui()
				ship_info.emit(str(hull)))


func _yard_picture(picture: TextureRect) -> void:
	picture.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(picture)


## The board has no close button: a click on the yard shuts it (0x4ee9f). The remake's
## modal covers the harbor, so a click anywhere off the board does. The yard board's close clicks
## (1.3 0xcaccb on the yard, 0xcae0a as the harbor lets go, both 0x9d930), and so does the buy box's
## (0xc8bd4).
func _yard_exit(clicks := false) -> Button:
	var exit := Button.new()
	exit.flat = true
	exit.focus_mode = Control.FOCUS_NONE
	exit.size = PICTURE_SIZE
	var bare := StyleBoxEmpty.new()
	for state in ["normal", "hover", "pressed", "focus"]:
		exit.add_theme_stylebox_override(state, bare)
	exit.pressed.connect(func() -> void:
		if clicks:
			Voices.ui()
		closed.emit())
	return exit


## FUN_0012c070: the points one yard pass gives each hull, handed out one at a
## time from the galleon down, as World.advance_yards does, over the ordered hulls only
## (1.3 0x97170 asks 0x13580 at 0x9719d).
func _yard_shares(port: Dictionary) -> Dictionary:
	var shares := {}
	var points := Balance.yard_pass_work(int(port.get("population", 0)))
	var left := (port.get("yard_work", {}) as Dictionary).duplicate()
	while points > 0:
		var applied := false
		for index in range(Balance.YARD_HULLS.size() - 1, -1, -1):
			var hull := Balance.YARD_HULLS[index]
			if int(left.get(hull, 0)) <= 1 or not World.hull_ordered(port, hull):
				continue
			left[hull] = int(left[hull]) - 1
			shares[hull] = int(shares.get(hull, 0)) + 1
			points -= 1
			applied = true
			if points == 0:
				break
		if not applied:
			break
	return shares


## The gauge 0x6afb0: 173 wide and 4 high, filled `fill` pixels from the left, the whole bar
## at 173.
func _yard_bar(at: Vector2, fill_width: float, green: bool) -> void:
	var fill_colors := [Color("69fa5d"), Color("3cd230"), Color("3cd230"), Color("0caa00")]
	if not green:
		fill_colors = [Color("fa5050"), Color("da2828"), Color("da2828"), Color("b60404")]
	var empty := [Color("eac675"), Color("c2a161"), Color("c2a161"), Color("ae9159")]
	var fill := clampi(roundi(fill_width), 0, int(YARD_BAR_WIDTH - 2))
	for line in 4:
		var back := ColorRect.new()
		back.color = empty[line]
		back.position = at + Vector2(1, line)
		back.size = Vector2(YARD_BAR_WIDTH - 2, 1)
		back.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_fit.add_child(back)
		if fill <= 0:
			continue
		var bar := ColorRect.new()
		bar.color = fill_colors[line]
		bar.position = at + Vector2(1, line)
		bar.size = Vector2(fill, 1)
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_fit.add_child(bar)


# HICONS frame 0 is one worker, frame 1 two; FUN_00047160 draws pairs while seven
# or more remain, standing on the bar and going left.
func _workers(feet: Vector2, count: int) -> void:
	var x := feet.x
	var remaining := count
	while remaining > 0:
		var frame := 1 if remaining >= 7 else 0
		var figure := TextureRect.new()
		figure.texture = Style.sheet_region("res://assets/harbor/workers.png", frame, Vector2i(WORKER_SIZE), 2)
		figure.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		x -= WORKER_SIZE.x
		figure.position = Vector2(x, feet.y - WORKER_SIZE.y)
		figure.size = WORKER_SIZE
		figure.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_fit.add_child(figure)
		remaining -= 2 if frame == 1 else 1


# SchiffKaufen. HPANEL chunk 1, the wide parchment. The hull question, the price,
# and the three choices come from FUN_0004b6c0.
func show_buy_ship(world: World, ship_type: String, port_id: String, board_open := false) -> void:
	help_place = "SchiffKaufen"
	_use_picture("")
	# 0x4b768: centred, or beside the open board, on the other half from the mouse.
	var origin := BUY_MIDDLE
	if board_open:
		origin = BUY_LEFT if _fit.get_local_mouse_position().x > 320.0 else BUY_RIGHT
	# 1.3 0xc81d0: every way out of the buy box clicks (0xc8bd4), Escape too (door_clicks).
	var exit := _yard_exit(true)
	_fit.add_child(exit)
	door_clicks = true
	var panel := TextureRect.new()
	panel.texture = Style.art("res://assets/dialogs/buy_ship.png")
	panel.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	panel.position = origin
	_fit.add_child(panel)
	var question := Label.new()
	var ask_key: String = {"brig": "Brigg kaufen?", "corvette": "Korvette kaufen?", "frigate": "Fregatte kaufen?", "fluyt": "Fleute kaufen?", "galleon": "Galeone kaufen?"}.get(ship_type, "")
	question.text = GameText.text("INFO", ask_key).replace("#", Balance.coin(world.hull_price(ship_type, port_id)))
	question.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	question.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(question, 0)
	question.custom_minimum_size = Vector2(0xd2, 36)
	question.position = origin + Vector2(0x28, 0x11)
	question.size = Vector2(0xd2, 36)
	_fit.add_child(question)
	# 0x4b94a: GCOMMS 10, the ship's sheet, at +0x11b, +0x14.
	var info := TextureButton.new()
	info.texture_normal = Style.gcomms_icon(10, false)
	info.texture_hover = Style.gcomms_icon(10, true)
	info.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	info.position = origin + Vector2(0x11b, 0x14)
	info.size = Vector2(24, 24)
	info.focus_mode = Control.FOCUS_NONE
	# 1.3 0xc898d: the "i" clicks before the ship's page (0xc96b0).
	info.pressed.connect(func() -> void:
		Voices.ui()
		ship_info.emit(ship_type))
	_fit.add_child(info)
	var home := ""
	for fleet in world.fleets:
		if str(fleet.get("port_id", "")) == port_id:
			home = str(fleet["id"])
			break
	var choices := [
		["nicht kaufen", func() -> void:
			Voices.ui()
			closed.emit()],
		["neue Flotte bilden", func() -> void:
			Voices.ui()
			ship_requested.emit(ship_type, true)
			closed.emit()],
		["zur Flotte hinzufuegen", func() -> void:
			Voices.ui()
			ship_requested.emit(ship_type, false)
			closed.emit()],
	]
	for row in choices.size():
		var y := float(BUY_ROWS + BUY_STEP * row)
		var bullet := TextureRect.new()
		bullet.texture = Style.sheet_region("res://assets/ui/bullets.png", 0, Vector2i(16, 16), 2)
		bullet.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		bullet.position = origin + Vector2(0x28, y)
		bullet.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_fit.add_child(bullet)
		var line := _plank(GameText.text("MAIN", str(choices[row][0])), Rect2(origin + Vector2(0x3c, y - 2), Vector2(240, 18)))
		Style.label_font(line, 0)
		if row == 2 and home == "":
			line.disabled = true
			line.tooltip_text = "No fleet in this port."
		else:
			line.pressed.connect(choices[row][1])
		_fit.add_child(line)


func _use_picture(path: String) -> void:
	door_clicks = false
	_fit.visible = true
	_clear_fit()
	SideWings.show(_picture, _wings, _wing_paths(path))
	if path == "":
		_picture.texture = null
		return
	var texture = Style.art(path)
	if texture is Texture2D:
		_picture.texture = texture
	_layout()


## The coast and the sea behind the kontor's and the transfer's boards go on beside them in
## "Grafikk: ny" (tools/comfyui/kontor_ny/). The other boards have no such pair, nor has the classic look.
static func _wing_paths(path: String) -> Array:
	if path == "" or not GraphicsOptions.scenes:
		return []
	var stem := path.get_base_dir().path_join("ny/wide").path_join(path.get_file().get_basename())
	return [stem + "_left.jpg", stem + "_right.jpg"]


func _mount_panel(origin: Vector2) -> void:
	var panel := TextureRect.new()
	var texture = Style.art("res://assets/dialogs/ships.png")
	if texture is Texture2D:
		panel.texture = texture
	panel.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	panel.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	panel.stretch_mode = TextureRect.STRETCH_SCALE
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.position = origin
	panel.size = Vector2(398, 282)
	_fit.add_child(panel)


## Centred in the rect, in a numbered font.
func _heading(text: String, rect: Rect2, font: int) -> Label:
	var label := Label.new()
	label.text = text
	label.position = rect.position
	label.size = rect.size
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(label, font)
	_fit.add_child(label)
	return label


func _caption(text: String, rect: Rect2, font := -1) -> void:
	var label := Label.new()
	label.text = text
	label.position = rect.position
	label.size = rect.size
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if font >= 0:
		Style.label_font(label, font)
	else:
		Style.label(label, 15)
	_fit.add_child(label)


func _plank(text: String, rect: Rect2) -> Button:
	var button := Button.new()
	button.text = text
	button.flat = true
	button.focus_mode = Control.FOCUS_NONE
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.clip_text = true
	button.position = rect.position
	button.size = rect.size
	Style.text(button, 16)
	var empty := StyleBoxEmpty.new()
	for state in ["normal", "hover", "pressed", "focus", "disabled"]:
		button.add_theme_stylebox_override(state, empty)
	return button


func _clear_fit() -> void:
	# Keep the background picture and what fills beside it.
	for child in _fit.get_children():
		if child != _picture and not child is SideStrips:
			_fit.remove_child(child)
			child.queue_free()


func _layout() -> void:
	if _root == null:
		return
	var area := Rect2(0, BAR_HEIGHT, _root.size.x, maxf(1.0, _root.size.y - BAR_HEIGHT))
	var fit_scale := minf(area.size.x / PICTURE_SIZE.x, area.size.y / PICTURE_SIZE.y)
	var drawn := PICTURE_SIZE * fit_scale
	var origin := area.position + (area.size - drawn) * 0.5
	if _fit != null:
		_fit.position = origin
		_fit.scale = Vector2(fit_scale, fit_scale)
		Style.spread_exits(_fit, _root.size)


## A nation's line beside its name, 1.3 0x12a0b0: five steps of 5, flat, up, down, up and flat again.
class WealthSwatch:
	extends Control

	const HEIGHTS := [0, 0, -1, 1, 0, 0]
	var color := Color.WHITE

	func _draw() -> void:
		var line := PackedVector2Array()
		for index in HEIGHTS.size():
			line.append(Vector2(index * 5 + 0.5, 9.5 + 9 * HEIGHTS[index]))
		draw_polyline(line, color, 1.0)


## Lines as thick as the original's pixel, at every `cell` of the control.
class BookGrid:
	extends Control

	func draw_grid(cell: Vector2) -> void:
		for column in int(size.x / cell.x) + 1:
			draw_rect(Rect2(column * cell.x, 0, 1, size.y + 1), BOOK_GRID)
		for row in int(size.y / cell.y) + 1:
			draw_rect(Rect2(0, row * cell.y, size.x + 1, 1), BOOK_GRID)


class PropertyGrid:
	extends BookGrid

	func _draw() -> void:
		draw_grid(Vector2(20, 14))


## A nation's colour with a lit edge above and to the left and a dark one below and to the right (1.3 0x6afb0).
class PropertyBox:
	extends Control

	var number := 0

	func _init(p_number: int, place: Rect2) -> void:
		number = p_number
		position = place.position
		size = place.size
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), PROPERTY_DARK[number])
		draw_rect(Rect2(Vector2.ZERO, size - Vector2.ONE), PROPERTY_LIT[number])
		draw_rect(Rect2(Vector2.ONE, size - Vector2(2, 2)), PROPERTY_COLORS[number])


class WealthGraph:
	extends BookGrid

	const COLORS := PROPERTY_COLORS
	## 0x19074c: the first of these past the range sets the axis, in ten steps (FUN_00057de0).
	const AXIS_RANGES := [1000, 5000, 10000, 25000, 50000, 100000, 250000, 500000, 1000000, 2500000, 5000000, 10000000, 25000000, 50000000, 100000000]
	## 0x60d76..0x60dae: 300 pixels over an x range of 120 months (FUN_00058850 maps linearly), so
	## the 118 months before the history starts over fill the grid. Seen on the real game
	## (2026-11-09, 62 months on the historical map): 155 pixels.
	const MONTH_STEP := 2.5
	const AVERAGE := 12
	var lines: Array = []
	var top := 0
	var bottom := 0

	## The lines run oldest first. Seire/tap is each month's change, averaged with the 11 before.
	func set_log(entries: Array, profit: bool) -> void:
		lines.clear()
		var least := 0
		var most := 0
		for number in 4:
			var who := Balance.owner_for(number)
			var line: Array = []
			for entry: Dictionary in entries:
				line.append(int(entry.get(who, 0)))
			if profit:
				line = changes(line)
			lines.append(line)
			for value: int in line:
				least = mini(least, value) if profit else 0
				most = maxi(most, value)
		var axis := axis_for(least, most)
		bottom = axis[0]
		top = axis[1]

	static func changes(wealth: Array) -> Array:
		var result: Array = []
		for index in range(1, wealth.size()):
			var total := 0
			var first := maxi(1, index - AVERAGE + 1)
			for month in range(first, index + 1):
				total += int(wealth[month]) - int(wealth[month - 1])
			@warning_ignore("integer_division")
			result.append(total / (index - first + 1))
		return result

	static func axis_for(least: int, most: int) -> Array:
		var span := most - least
		for value: int in AXIS_RANGES:
			if span < value:
				span = value
				break
		@warning_ignore("integer_division")
		var step := maxi(1, span / 10)
		var low := least
		if low != 0:
			@warning_ignore("integer_division")
			low = (low / step - 1) * step
		return [low, low + step * 10]

	func y_of(value: float) -> float:
		return size.y * (1.0 - (value - bottom) / maxf(1.0, float(top - bottom)))

	func _draw() -> void:
		# 1.3 0x134f14 and 0x12a7c0: ten steps of 12 months across, ten of the axis up.
		draw_grid(Vector2(30, 18))
		for number in lines.size():
			var line := PackedVector2Array()
			for value: int in lines[number]:
				line.append(Vector2(line.size() * MONTH_STEP + 0.5, y_of(value) + 0.5))
			if line.size() > 1:
				draw_polyline(line, COLORS[number], 1.0)

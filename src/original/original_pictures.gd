class_name OriginalPictures
extends RefCounted

## Where every picture of assets/ comes from in the original, and how its sheet is laid. The game asks
## for them by these paths (Style.art), and tests/original_import.gd holds each against the picture the
## screens were built on. Most were settled in tools/decode_menu_art.py and decode_battle_art.py, whose
## comments say what each is in HDM.EXE; the rest were found again by their pixels (2026-12-27).
##
## A row is a .PIC's name, or [album, chunk or chunks, palette, how]:
##   the palette is a .PAL, or a .PIC for the one it ends with; an array gives each cell its own
##   how: columns  cells across; all of them in one row without it
##        rows     each chunk starts a new row
##        frames   [first, count] of each chunk; all of them without it
##        solid    colour 0 is drawn, not empty

## The chart's palette, a battle's sprites' (entries 0 to 176 are the same in all 41), the harbor's.
const CHART := "PALETTE.PAL"
const BATTLE := "BPAL08.PAL"
const HARBOR := "HBACK1A.PIC"
const EVENT := "BPAL.PAL"
const BATTLES := 41
const TOWNS := 70
const CHARTS := 11
const FORTS := 7
const HARBORS := 7
const WEATHERS := ["A", "B", "C"]
const MISSIONS := 21
const FACES := {"body": 0, "bright": 1, "medium": 2, "title": 4, "f3": 3, "f5": 5, "f6": 6, "f7": 7, "f8": 8, "f9": 9, "f10": 10, "f11": 11, "f12": 12}

const ROWS := {
	"battle/ball": ["BBIBX", 7, BATTLE],
	"battle/blast": ["ANIM/BANIMX", 2, BATTLE],
	"battle/cpu": ["BBIBX", 15, BATTLE],
	"battle/defend_board": ["BPANELX", 3, EVENT],
	"battle/event_board": ["BPANELX", 2, EVENT],
	"battle/events": ["BEREIGX", 0, EVENT, {"solid": true}],
	"battle/fort": ["BFORTX", [0, 1, 2, 3, 4, 5, 6, 7], BATTLE, {"rows": true, "columns": 6}],
	"battle/fort_hold": ["GSECT", 0, "BINTRO.PIC", {"frames": [2, 1]}],
	"battle/frame": ["BBIBX", 16, BATTLE],
	"battle/hold": ["GSECT", 0, "BINTRO.PIC", {"frames": [1, 1]}],
	"battle/intro": "BINTRO",
	"battle/mark": ["INFOVIEW", 5, "BINTRO.PIC"],
	"battle/menu": ["BMENUX", [0, 1], BATTLE, {"rows": true}],
	"battle/panel": ["BPANELX", 1, "BINTRO.PIC"],
	"battle/puff": ["ANIM/BANIMX", 0, BATTLE],
	"battle/ram": ["ANIM/BANIM2X", 1, BATTLE],
	"battle/result_ships": ["GSHIPS", [0, 1], "BAUSW.PIC", {"rows": true}],
	"battle/results": "BAUSW",
	"battle/results_fort_left": ["BAUSW", 0, "BAUSW.PIC", {"solid": true}],
	"battle/results_fort_right": ["BAUSW", 1, "BAUSW.PIC", {"solid": true}],
	"battle/rose": ["BBIBX", 2, BATTLE],
	"battle/route_dot": ["BBIBX", 10, BATTLE],
	"battle/speed": ["BBIBX", 13, BATTLE],
	"battle/splash": ["ANIM/BANIMX", 1, BATTLE],
	"battle/swords": ["ANIM/BANIM2X", 3, BATTLE],
	"battle/truce": ["BBIBX", 3, BATTLE],
	"battle/white_flag": ["ANIM/BANIMX", 3, BATTLE],
	"battle/sink_0": ["ANIM/BANIMX", 8, BATTLE],
	"battle/sink_1": ["ANIM/BANIMX", 9, BATTLE],
	"battle/sink_2": ["ANIM/BANIMX", 11, BATTLE],
	"battle/sink_3": ["ANIM/BANIMX", 12, BATTLE],
	"chronicle/panel": ["CPANEL", 0, "OBACK.PIC"],
	"chronicle/pics": ["CPIC", 0, "OBACK.PIC", {"solid": true}],
	"dialogs/buy_ship": ["HPANEL", 1, CHART],
	"dialogs/confirm": ["MPANEL", 1, CHART],
	"dialogs/factory": ["MPANEL", 0, CHART],
	"dialogs/fort_board": ["GSECT", 0, CHART, {"frames": [2, 1]}],
	"dialogs/kontor": "KONTOR",
	"dialogs/question": ["GPANEL", 0, CHART],
	"dialogs/ships": ["HPANEL", 2, CHART],
	"dialogs/warning": ["GPANEL", 1, HARBOR],
	"harbor/arsenal": ["HKONTOR", 1, HARBOR],
	"harbor/bolts": ["ANIM/GANIM", 0, "HBACK1B.PIC", {"frames": [0, 4]}],
	"harbor/fleet_board": ["HPANEL", 0, HARBOR],
	"harbor/fleet_hold": ["GSECT", 0, HARBOR, {"frames": [0, 1]}],
	"harbor/fleet_ships": ["GSHIPS", 2, HARBOR],
	"harbor/fleet_ships_lit": ["GSHIPS", 3, HARBOR],
	"harbor/fleets": ["HFLEETS", 0, HARBOR],
	"harbor/fleets_lit": ["HFLEETS", 1, HARBOR],
	"harbor/fort0_build": ["HFORT0", 1, CHART],
	"harbor/hcomms": ["HCOMMS", 0, HARBOR],
	"harbor/hcomms_lit": ["HCOMMS", 1, HARBOR],
	"harbor/kontor": ["HKONTOR", 0, HARBOR],
	"harbor/mooring": ["HMOORING", 0, HARBOR],
	"harbor/workers": ["HICONS", 0, HARBOR],
	"help/back": "OBACK",
	"help/bar": ["OCONTRL", 0, "OBACK.PIC", {"solid": true}],
	"info/infoview": "INFOVIEW",
	"info/list_slider": ["GCOMMS", 2, "INFOVIEW.PIC"],
	"info/marks": ["INFOVIEW", 5, "INFOVIEW.PIC"],
	"info/quill": ["INFOVIEW", 1, "INFOVIEW.PIC"],
	"info/rose": ["INFOVIEW", 4, "INFOVIEW.PIC"],
	"info/scrollbar": ["INFOVIEW", 2, "INFOVIEW.PIC"],
	"info/slider": ["INFOVIEW", 3, "INFOVIEW.PIC"],
	"info/topics": ["INFOVIEW", 0, "INFOVIEW.PIC"],
	"kontor/tcomms": ["TCOMMS", 0, "KONTOR.PIC"],
	"kontor/tcomms_lit": ["TCOMMS", 1, "KONTOR.PIC"],
	"map/card_kontor": ["PSECT", 1, CHART],
	"map/card_yard": ["PSECT", 2, CHART],
	"map/finance_panel": ["FPANEL", 0, CHART],
	"map/fleet_hold": ["GSECT", 0, CHART, {"frames": [1, 1]}],
	"map/fleet_hold_own": ["GSECT", 0, CHART, {"frames": [0, 1]}],
	"map/fleet_panel": ["PPANEL", 5, CHART],
	"map/forts": ["PFORTS", 0, CHART, {"columns": 7}],
	"map/harbor_card": ["PSECT", 0, CHART],
	"map/harbor_panel": ["PPANEL", 7, CHART],
	"map/harbors": ["PHARBS", 0, CHART],
	"map/mission_panel": ["GMPANEL", 1, CHART],
	"map/mission_panel_split": ["GMPANEL", 0, CHART],
	"map/news_board": ["PPANEL", 0, CHART],
	"map/news_note": ["PPANEL", 8, CHART],
	"map/object_panel": ["PPANEL", 10, CHART],
	"map/options_panel": ["PPANEL", 9, CHART],
	"map/pans": ["PPANS", [0, 1, 2], ["PPANSA.PAL", "PPANSB.PAL", "PPANSC.PAL"], {"rows": true, "solid": true}],
	"map/picons": ["PICONS", 0, CHART],
	"map/picons_selected": ["PICONS", 1, CHART],
	"map/round_back": "SBACK",
	"map/route_dots": ["PICONS", 4, CHART],
	"map/route_ring": ["ANIM/PANIM", 0, CHART],
	"map/sights": ["PSIGHT", [0, 1, 2, 3, 4, 5, 6], ["PSIGHT1.PAL", "PSIGHT2.PAL", "PSIGHT3.PAL", "PSIGHT4.PAL", "PSIGHT5.PAL", "PSIGHT6.PAL", "PSIGHT7.PAL"], {"solid": true}],
	"map/treaty_note": ["PPANEL", 2, CHART],
	"map/treaty_offer": ["PPANEL", 1, CHART],
	"map/view_bolts": ["ANIM/GANIM", 1, CHART, {"frames": [0, 4]}],
	"map/view_far_ships": ["PSHIPS", 0, CHART],
	"map/view_rose": ["PROSE", 0, CHART],
	"map/view_ships": ["PSHIPS", 2, CHART],
	"map/view_ships_lit": ["PSHIPS", 3, CHART],
	"menu/back": "DBACK1",
	"menu/back2": "DBACK2",
	"menu/board": ["DPANEL", 0, "DBACK1.PIC"],
	"menu/credits": "CR_BACK",
	"menu/disk": ["DPANEL", 1, "DBACK1.PIC"],
	"menu/hall": "LBACK1",
	"menu/settings_game": ["DPANEL", 2, "DBACK1.PIC", {"tab": 0, "planks": 5}],
	"menu/settings_screen": ["DPANEL", 2, "DBACK1.PIC", {"tab": 1, "planks": 4}],
	"menu/settings_sound": ["DPANEL", 2, "DBACK1.PIC", {"tab": 2, "planks": 5}],
	"menu/sound": ["DPANEL", 2, "DBACK1.PIC"],
	"menu/sound_arrows": ["GCOMMS", 5, "DBACK1.PIC", {"frames": [12, 2]}],
	"ships/red": ["BSHIPSA0", 0, EVENT, {"columns": 24}],
	"ships/blue": ["BSHIPSA1", 0, EVENT, {"columns": 24}],
	"ships/yellow": ["BSHIPSA2", 0, EVENT, {"columns": 24}],
	"ships/green": ["BSHIPSA3", 0, EVENT, {"columns": 24}],
	"ships/pirates": ["BSHIPSA4", 0, EVENT, {"columns": 24}],
	"ships/portraits": ["GSHIPS", 2, CHART],
	"town/demolish": ["MICONS", 0, CHART],
	"town/demolish_lit": ["MICONS", 1, CHART],
	"transfer/gauge0": ["TSHADOWS", 0, CHART, {"solid": true}],
	"transfer/gauge1": ["TSHADOWS", 1, CHART, {"solid": true}],
	"transfer/gauge2": ["TSHADOWS", 2, CHART, {"solid": true}],
	"transfer/gauge3": ["TSHADOWS", 3, CHART, {"solid": true}],
	"transfer/tback01": "TBACK01",
	"transfer/tback02": "TBACK02",
	"transfer/tback03": "TBACK03",
	"transfer/tships": ["TSHIPS", 0, CHART],
	"transfer/tships_lit": ["TSHIPS", 1, CHART],
	"treaty/board": ["PPANEL", 4, CHART],
	"treaty/icons": ["PICONS", 2, CHART],
	"treaty/icons_lit": ["PICONS", 3, CHART],
	"ui/arrows": ["GCOMMS", [6, 5], CHART, {"frames": [12, 2]}],
	"ui/banner": ["GPANEL", 1, CHART],
	"ui/bullets": ["GICONS", [5, 6], CHART, {"rows": true}],
	"ui/compass": ["PROSE", 0, CHART],
	"ui/controls": ["OCONTRL", 1, CHART],
	"ui/controls_lit": ["OCONTRL", 2, CHART],
	"ui/cursor_lots": ["GCURSORS", 1, CHART],
	"ui/cursors": ["GCURSORS", 0, CHART],
	"ui/first_help": ["GPANELFH", 0, CHART],
	"ui/flags": ["GFLAGS", 0, CHART],
	"ui/flags_lit": ["GFLAGS", 3, "KONTOR.PIC"],
	"ui/flags_small": ["GFLAGS", 1, CHART, {"columns": 12}],
	"ui/flags_small_lit": ["GFLAGS", 2, CHART, {"columns": 12}],
	"ui/flags_n": ["XFLAGS1", 0, CHART],
	"ui/flags_small_n": ["XFLAGS1", 1, CHART, {"columns": 12}],
	"ui/flags_lit_n": ["XFLAGS1", 3, "KONTOR.PIC"],
	"ui/flags_x": ["XFLAGS2", 0, CHART],
	"ui/flags_small_x": ["XFLAGS2", 1, CHART, {"columns": 12}],
	"ui/flags_lit_x": ["XFLAGS2", 3, "KONTOR.PIC"],
	"ui/gcomms": ["GCOMMS", 0, CHART, {"columns": 12}],
	"ui/gcomms_lit": ["GCOMMS", 1, CHART, {"columns": 12}],
	"ui/gcomms_side": ["GCOMMS", 3, CHART],
	"ui/gcomms_side_lit": ["GCOMMS", 4, CHART],
	"ui/gicons": ["GICONS", 0, CHART],
	"ui/goods": ["GGOODS", [0, 1], CHART, {"columns": 10}],
	"ui/goods_x": ["XGOODS1", [0, 1], CHART, {"columns": 10}],
	"ui/gtitle": ["GTITLE", 0, CHART],
	"ui/objects": ["GSGOODS", [0, 1], EVENT, {"rows": true}],
	"ui/pcomms": ["PCOMMS", 0, CHART, {"columns": 12}],
	"ui/pcomms_lit": ["PCOMMS", 1, CHART, {"columns": 12}],
	"ui/phead": ["PHEAD", 0, CHART],
	"ui/wheel": ["ANIM/GANIM", 2, CHART],
	"ui/wheel_ring": ["ANIM/GANIM", [4, 5], EVENT, {"rows": true}],
}

## The remake's settings board is the sound options' panel with a row of tabs over its planks: the picture
## a plank's step taller, three short planks for the tabs, the shut ones dark, and plain paper where a tab
## has fewer rows than the panel has planks. The strips are the panel's, from between one plank and the next.
const PLANK_STEP := 36
const PLANKS_FROM := 50
const PANEL_PLANKS := 5
## A plank with its shadow in its strip, and the plain paper under the title that covers it.
const PLANK_PLACE := Rect2i(33, -3, 227, 38)
const PLAIN_PAPER := Vector2i(33, 14)
## The rows and columns at its edge over which the paper runs into the picture's own.
const PAPER_BLEND := 4
## A tab is a plank's two ends: where they are in the panel, and where the first tab stands.
const TAB_ENDS: Array[Rect2i] = [Rect2i(35, 1, 35, 29), Rect2i(220, 1, 36, 29)]
const TAB_X := 35
const TAB_STEP := 73
const TABS := 3
## A shut tab's wood, of its own shade; what is lighter than wood is paper.
const TAB_SHUT := 0.62
const LIGHTEST_WOOD := 0.6

## The pictures in the help's pages, by their chunk of ODAT.ALB (DATA/ODAT.DAT's names); those no page shows
## are left out.
const HELP_PICTURES := {
	"angriff": 1, "ankern": 2, "ausgaben": 3, "ausguck": 4, "auswahl": 5, "transfer": 6, "bewach": 7, "bv": 9, "canon": 11, "change": 12, "entern": 16,
	"exit": 17, "festung": 19, "flag_eng": 20, "flag_fra": 21, "flag_por": 22, "flag_spa": 23, "fleet": 24, "flucht": 26, "gbilanz": 30, "gefecht": 31,
	"ginfo": 33, "hafen3": 34, "hafen4": 35, "handel": 36, "harbour2": 37, "iharb1": 40, "iharb2": 41, "info": 42, "info2": 43, "info3": 44,
	"kontor10": 46, "koop": 47, "lander": 50, "makler": 52, "mann": 53, "message": 54, "mission": 55, "munition": 56, "mv": 57, "pagedown": 58,
	"pageup": 59, "peace": 60, "pf_links": 61, "pf_oben": 62, "pf_recht": 63, "pf_unten": 64, "prod1": 65, "proviant": 66, "pv": 67, "ramm": 68,
	"root": 69, "route": 70, "routepl": 71, "ruler": 72, "rulertop": 74, "savegame": 75, "sink": 77, "soundm": 79, "spielein": 80, "startm": 81,
	"startopt": 82, "startscr": 83, "suchen": 84, "thema": 88, "titelbar": 89, "ueber1": 90, "verm": 91, "vo_seite": 92, "vp": 93, "waren": 95,
	"werft": 96, "win": 97, "windrose": 98, "worldmap": 99, "w_suchen": 100,
}

static var _rows := {}


## Every row by its path under assets/, without the ending.
static func rows() -> Dictionary:
	if _rows.is_empty():
		var all := ROWS.duplicate()
		for number in range(1, BATTLES + 1):
			all["battle/back/bback%02d" % number] = ["BBACK%02d" % number, 0, "BPAL%02d.PAL" % number, {"solid": true}]
		for number in 5:
			all["battle/ships_%d" % number] = ["BSHIPSA%d" % number, 0, BATTLE, {"columns": 24}]
			all["battle/ships_%d" % (number + 5)] = ["BSHIPSB%d" % number, 0, BATTLE, {"columns": 24}]
		for number in 11:
			all["battle/fun_%d" % number] = ["ANIM/BFUN", number, BATTLE]
		for number in 6:
			all["battle/smoke_%d" % number] = ["ANIM/BSMOKE", number, BATTLE]
		for number in 3:
			all["battle/wreck_%d" % number] = ["BWRACK", number, BATTLE]
		for number in range(1, FORTS + 1):
			all["harbor/fort%d_build" % number] = ["HFORT%d" % number, 1, CHART]
			all["harbor/fort%d_damage" % number] = ["HFORT%d" % number, 0, CHART]
			all["harbor/fort%d_ruin" % number] = ["HFORT%d" % number, 0, CHART, {"frames": [5, 1]}]
		for weather: String in WEATHERS:
			for number in range(1, HARBORS + 1):
				all["harbor/hback%d%s" % [number, weather.to_lower()]] = "HBACK%d%s" % [number, weather]
			# At work, idle, and the bare beach of a port with no yard.
			for frame in 3:
				all["harbor/yard_%s%s" % [weather.to_lower(), ["", "_idle", "_bare"][frame]]] = ["HYARD" + weather, 0, "HBACK1%s.PIC" % weather, {"frames": [frame, 1]}]
		var letters: Array = []
		for number in MISSIONS:
			letters.append("GMPIC%d.PAL" % number)
		all["map/mission_pictures"] = ["GMPICS", 0, letters, {"columns": 7, "solid": true}]
		for number in 10:
			all["ships/harbor/%02d" % number] = ["HSHIPS", number, HARBOR]
		# FUN_0007f510: a town's tens digit is the set its factories are drawn in.
		for number in TOWNS:
			all["town/mback%02d" % number] = "MBACK%02d" % number
			all["town/lots/m%02d" % number] = ["MPRODS%d" % (number / 10), 0, "MBACK%02d.PIC" % number]
			all["town/lots/m%02dh" % number] = ["MPRODS%d" % (number / 10), 1, "MBACK%02d.PIC" % number]
		for number in range(1, CHARTS + 1):
			all["maps/world%02d" % number] = "WORLD%02d" % number
		for picture: String in HELP_PICTURES:
			all["help/" + picture] = ["ODAT", HELP_PICTURES[picture], "OBACK.PIC"]
		for face: String in FACES:
			all["ui/font/" + face] = ["GFONT.FNT", FACES[face], CHART]
		_rows = all
	return _rows


## The picture a row describes, or null when the copy does not have it whole.
## A picture as another language of the copy has it, or null when it is the first's: the help's 76 are in
## one album, and most of them have no words.
static func in_language(copy: OriginalCopy, path: String, first: OriginalCopy) -> Image:
	if copy.is_same(source(path), first):
		return null
	var image := make(copy, path)
	var other := make(first, path)
	return image if image != null and (other == null or image.get_data() != other.get_data()) else null


## The file on the disc a picture is made from.
static func source(path: String) -> String:
	var row: Variant = rows()[path]
	if row is String:
		return ("DATA/%s.MAP" if str(row).begins_with("WORLD") else "PICTURES/%s.PIC") % row
	return _album(row[0])


static func _album(name: String) -> String:
	return (name if "/" in name else "PICTURES/" + name) + ("" if "." in name else ".ALB")


static func make(copy: OriginalCopy, path: String) -> Image:
	var row: Variant = rows()[path]
	if row is String:
		return _chart(copy, row) if str(row).begins_with("WORLD") else _picture(copy, row)
	var sheet := _sheet(copy, row)
	var how: Dictionary = row[3] if row.size() > 3 else {}
	return _with_tabs(sheet, how["tab"], how["planks"]) if sheet != null and how.has("tab") else sheet


static func _picture(copy: OriginalCopy, name: String) -> Image:
	var bytes := copy.read("PICTURES/%s.PIC" % name)
	var picture := OriginalArt.picture(bytes)
	if picture.is_empty():
		return null
	return OriginalArt.image(picture["pixels"], picture["width"], picture["height"], OriginalArt.palette(bytes), false)


## A chart: 640 x 480 pixels and their palette lead WORLDnn.MAP (FUN_0013bfb0).
static func _chart(copy: OriginalCopy, name: String) -> Image:
	var bytes := copy.read("DATA/%s.MAP" % name)
	var size := 640 * 480
	if bytes.size() < size + OriginalArt.PALETTE_BYTES:
		return null
	return OriginalArt.image(bytes.slice(0, size), 640, 480, OriginalArt.palette(bytes.slice(size, size + OriginalArt.PALETTE_BYTES)), false)


static func _sheet(copy: OriginalCopy, row: Array) -> Image:
	var name: String = row[0]
	var bytes := copy.read(_album(name))
	var album := OriginalArt.album(bytes)
	var how: Dictionary = row[3] if row.size() > 3 else {}
	var clear := not bool(how.get("solid", false))
	var numbers: Array = row[1] if row[1] is Array else [row[1]]
	var palettes: Array = row[2] if row[2] is Array else [row[2]]
	# Each cell's frame, and where it goes.
	var cells: Array[Dictionary] = []
	var line := 0
	var column := 0
	var across := 0
	for number: int in numbers:
		if number >= album.size():
			return null
		var chunk := album[number]
		var frames: Array = how.get("frames", [0, chunk["count"]])
		if frames[0] + frames[1] > chunk["count"]:
			return null
		if bool(how.get("rows", false)) and column > 0:
			line += 1
			column = 0
		for step: int in frames[1]:
			if column >= int(how.get("columns", 0xffff)):
				line += 1
				column = 0
			cells.append({"chunk": chunk, "frame": frames[0] + step, "at": Vector2i(column, line)})
			column += 1
			across = maxi(across, column)
	if cells.is_empty():
		return null
	var size := Vector2i(cells[0]["chunk"]["width"], cells[0]["chunk"]["height"])
	var sheet := Image.create_empty(maxi(across, int(how.get("columns", 0))) * size.x, (line + 1) * size.y, false, Image.FORMAT_RGBA8 if clear else Image.FORMAT_RGB8)
	var colors: Array[PackedByteArray] = []
	for palette: String in palettes:
		var file := copy.read("PICTURES/" + palette)
		if file.size() < OriginalArt.PALETTE_BYTES:
			return null
		colors.append(OriginalArt.palette(file, clear))
	# The frames one after another under one palette are one tall picture to decode.
	var first := 0
	while first < cells.size():
		var end := first + 1
		while colors.size() == 1 and end < cells.size() and cells[end]["chunk"] == cells[first]["chunk"]:
			end += 1
		var from: int = cells[first]["chunk"]["at"] + int(cells[first]["frame"]) * size.x * size.y
		var tall := OriginalArt.image(bytes.slice(from, from + (end - first) * size.x * size.y), size.x, size.y * (end - first), colors[first % colors.size()], clear)
		if tall == null:
			return null
		for index in range(first, end):
			sheet.blit_rect(tall, Rect2i(0, (index - first) * size.y, size.x, size.y), Vector2i(cells[index]["at"]) * size)
		first = end
	return sheet


## The panel with its tabs, one of them open, and as many planks as that tab has rows.
static func _with_tabs(panel: Image, open: int, planks: int) -> Image:
	var wide := panel.get_width()
	var board := Image.create_empty(wide, panel.get_height() + PLANK_STEP, false, panel.get_format())
	board.blit_rect(panel, Rect2i(0, 0, wide, PLANKS_FROM), Vector2i.ZERO)
	for line in PANEL_PLANKS + 1:
		var from := PLANKS_FROM + PLANK_STEP * maxi(0, line - 1)
		var to := PLANKS_FROM + PLANK_STEP * line
		board.blit_rect(panel, Rect2i(0, from, wide, PLANK_STEP), Vector2i(0, to))
		if line == 0 or line > planks:
			_cover(board, Rect2i(PLANK_PLACE.position + Vector2i(0, to), PLANK_PLACE.size), panel)
	for tab in TABS:
		var at := Vector2i(TAB_X + TAB_STEP * tab, PLANKS_FROM + TAB_ENDS[0].position.y)
		for end in TAB_ENDS:
			var piece := panel.get_region(Rect2i(end.position + Vector2i(0, PLANKS_FROM + PLANK_STEP * tab), end.size))
			if tab != open:
				_darken(piece)
			board.blit_rect(piece, Rect2i(Vector2i.ZERO, end.size), at)
			at.x += end.size.x
	var foot := PLANKS_FROM + PLANK_STEP * PANEL_PLANKS
	board.blit_rect(panel, Rect2i(0, foot, wide, panel.get_height() - foot), Vector2i(0, foot + PLANK_STEP))
	return board


static func _cover(board: Image, place: Rect2i, panel: Image) -> void:
	var paper := panel.get_region(Rect2i(PLAIN_PAPER, place.size))
	for y in place.size.y:
		for x in place.size.x:
			var edge := mini(mini(x, place.size.x - 1 - x), mini(y, place.size.y - 1 - y))
			var at := place.position + Vector2i(x, y)
			board.set_pixelv(at, board.get_pixelv(at).lerp(paper.get_pixel(x, y), minf(1.0, (edge + 1.0) / (PAPER_BLEND + 1.0))))


static func _darken(piece: Image) -> void:
	for y in piece.get_height():
		for x in piece.get_width():
			var color := piece.get_pixel(x, y)
			if color.v < LIGHTEST_WOOD:
				piece.set_pixel(x, y, Color(color.r * TAB_SHUT, color.g * TAB_SHUT, color.b * TAB_SHUT, color.a))

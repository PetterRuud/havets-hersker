extends Node

signal building_clicked(kind: String)
## The first help under the mouse (0x4ed29, 0x4edba, 0x4ee49, 0x49dc2).
signal building_touched(kind: String)
signal ship_clicked(ship_type: String)
signal fleet_chosen(fleet_id: String)
## 1.3 0xc6f70, behind the fleet board's and the fort board's arrows (0xc9dee, 0xc9e11, 0xca031,
## 0xca054): a step through the fleets in port sounds the harbor set's "next", state.wav
## (Voices.harbor_shot).
signal stepped
signal outfit_fleet(fleet_id: String)
signal fit_fleet(fleet_id: String, field: String, delta: int)
signal fleet_task(fleet_id: String, delta: int)
signal fit_ship(fleet_id: String, ship_index: int, field: String, delta: int)
signal outfit_ship(fleet_id: String, ship_index: int)
signal sell_ship(fleet_id: String, ship_index: int)
## 1.3 0xcd7f0, 0xcd840: the board's name taken from the name box; `ship_index` -1 for the fleet.
signal board_renamed(fleet_id: String, ship_index: int, new_name: String)
signal spread_fleet(fleet_id: String, field: String)
signal transfer_fleet(fleet_id: String)
signal fort_action(action: String, delta: int)
signal demolish_fort
## A click in the harbor's 32-pixel edge leaves for the chart (the door cursor).
signal leave

const PICTURE_SIZE := Vector2(640, 480)
# FUN_00049f90: a full-screen widget with the door cursor (frame 6) and Escape (0x1b),
# then a 576 x 416 widget at (32, 32) with the arrow over it. What is left is the edge.
const EXIT_EDGE := 32.0
const BAR_HEIGHT := 0.0

# FUN_00049f90 builds the harbor. "Makler" is the town slope at (285, 120),
# 323 x 80. The kontor building is HKONTOR chunk 0 at (289, 193). "Festung" is
# (191, 173). "Werft" is (408, 228). FUN_00049020 draws HMOORING at (200, 210).
const TOWN_ORIGIN := Vector2(285, 120)
const TOWN_SIZE := Vector2(323, 80)
const KONTOR_ORIGIN := Vector2(289, 193)
const FORT_ORIGIN := Vector2(191, 173)
const MOORING_ORIGIN := Vector2(200, 210)
const YARD_ORIGIN := Vector2(408, 228)
## In the low-poly look ("Grafikk: ny") the town starts further left, as the user's reference
## pictures place it (2026-11-13, the user's choice over the original's layout); the classic screen
## keeps the original's places. The yard lies 30 lower, on a spit of sand where that is out in the
## water (HarborLand._seat_places).
const TOWN_ORIGIN_NY := Vector2(225, 120)
const YARD_ORIGIN_NY := YARD_ORIGIN + Vector2(0, 30)


## The user's harbor picture for the low-poly look (2026-11-13: "nearly pixel perfect"), 640 x 480 in
## the original picture's space. When it is there the harbor shows it and draws only the ships in 3D
## over it (HarborScene.picture_mode), and the buildings' click areas sit where the picture draws them
## (PICTURE_PARTS). Without it the low-poly harbor is built in 3D as before.
const BACKDROP := "res://assets/harbor/ny/harbor.png"
## The same picture with its five ships at the piers taken out (the sea and the piers redrawn by
## Tripo's image editing, 2026-11-20, set into the picture so all else keeps its pixels). With it the
## hulls for sale are the Tripo models in 3D, each where the picture drew its ship.
const BACKDROP_BARE := "res://assets/harbor/ny/harbor_bare.png"
## Where the picture draws each building, measured on it.
const PICTURE_PARTS := {
	"fort": Rect2(206, 126, 88, 67),
	"market": Rect2(307, 146, 187, 69),
	"town": Rect2(297, 49, 343, 97),
	"shipyard": Rect2(431, 240, 194, 94),
	"buy_yard": Rect2(431, 240, 194, 94),
}
## The picture's own five ships at its piers stand for the hulls for sale (Balance.YARD_HULLS:
## brig, corvette, frigate, fluyt, galleon): each hull for sale takes the first free one in its
## PICTURE_FALLBACK order (its look-alike first, as the Blender harbor reads the picture and as the
## Tripo hulls in assets/models/ships/tripo were made from it, 2026-11-20: the ship at the upper
## pier's end for the brig, the upper pier's middle one for the corvette, its long one with gun ports
## for the frigate, the small golden two-master for the fluyt, the big one for the galleon), its click
## area lies on it, unseen, and nothing is drawn. With five ships for five hull types none is drawn
## in 3D; were one left over (an older picture), it would be drawn at its own place in the original's
## mooring row (the user, 2026-11-14: not in the open water).
const PICTURE_SHIPS: Array[Rect2] = [Rect2(353, 279, 53, 52), Rect2(269, 206, 62, 57), Rect2(194, 209, 72, 62), Rect2(262, 270, 94, 76), Rect2(332, 208, 52, 48)]
const PICTURE_FALLBACK: Array = [[4, 0, 1, 2, 3], [1, 4, 2, 0, 3], [2, 1, 3, 4, 0], [0, 4, 1, 2, 3], [3, 2, 1, 4, 0]]
var _hull_slot := {}
## The fleets in port over the user's picture: its own three ships at anchor far off on the left, cut
## out of it (2026-11-20, `assets/harbor/ny/fleet/ship.png`, the picture now has them taken out), one
## such group per fleet, the first where the picture painted it, the others spread over the bay. Under
## the mouse, and blinking while chosen, the group's lit twin (a warm line round it, as the buildings').
const PICTURE_FLEETS: Array[Vector2] = [
	Vector2(15.6, 160.6), Vector2(55, 168), Vector2(6, 200), Vector2(48, 208), Vector2(92, 186),
]
const FLEET_GROUP := "res://assets/harbor/ny/fleet/ship.png"
const FLEET_GROUP_LIT := "res://assets/harbor/ny/fleet/ship_lit.png"
## The group's size on the 640 x 480 picture (53 x 63 file pixels at 1.6).
const FLEET_GROUP_SIZE := Vector2(33.1, 39.4)


static func picture_mode() -> bool:
	return GraphicsOptions.scenes and ResourceLoader.exists(BACKDROP)


## The picture without its pier ships: the hulls for sale are drawn in 3D in their places.
static func bare_picture() -> bool:
	return picture_mode() and ResourceLoader.exists(BACKDROP_BARE)


## The user's picture painted out to both sides for wide windows (tools/comfyui/extend_picture.py,
## 2026-11-20), as SideWings lays them.
const WINGS := ["res://assets/harbor/ny/wide/left.png", "res://assets/harbor/ny/wide/right.png"]
## Issue #24, the owner's choice (2026-12-19): a storm version of the user's picture and its wings,
## shown when the original shows its stormy picture (the weather letter "b", _weather_letter, only
## from Balance.STORM_LEVEL), the bolts kept. Made by Tripo's image-to-image and composed
## (tools/comfyui/storm_picture.py): the repaint's sky and sea over the picture's land under one
## colour change, which is written to STORM_GRADE and laid over everything drawn on the picture (the
## fort's and yard's patches, their lit twins, the kontor's lit patch and the fleet groups,
## storm_material). Until both are there the storm keeps the fair picture.
static var storm_root := "res://assets/harbor/ny/storm/"
static var storm_grade_path := "res://src/data/harbor_storm.json"
## The storm's colour change while the storm look is on, else null (set by refresh).
var _storm_material: ShaderMaterial
var _wings: Array[TextureRect] = []


func _show_wings(on: bool) -> void:
	var paths: Array = storm_paths().slice(1) if _storm_material != null else WINGS
	SideWings.show(_picture, _wings, paths if on else [])


## The fort's and the yard's states painted over the user's picture (tools/comfyui/paint_patch.py,
## 2026-11-20: the 3D fort and kontor did not look like the picture's; the fort in the original's seven
## sizes by fort_sizes.py, 2026-12-25): each a full-size picture, transparent but where it differs, laid
## over the bare picture. The intact fort of size 5, the kontor and the yard at work are its own paint.
const PAINTED := "res://assets/harbor/ny/%s/%s.png"


## The storm's picture and wings, in the fair ones' layout under storm_root.
static func storm_paths() -> Array:
	return [storm_root + "harbor_bare.png", storm_root + "wide/left.png", storm_root + "wide/right.png"]


## The storm look can be shown: the bare picture is the look's, and the storm's three pictures and its
## colour change are there.
static func storm_picture() -> bool:
	if not bare_picture() or not FileAccess.file_exists(storm_grade_path):
		return false
	for path: String in storm_paths():
		if not ResourceLoader.exists(path):
			return false
	return true


## The storm look for the weather letter: the stormy picture's "b" (_weather_letter).
static func storm_look(letter: String) -> bool:
	return letter == "b" and storm_picture()


## The colour change of STORM_GRADE as a material ({"rows": [[r], [g], [b]], "offset": [r, g, b]}),
## null when the file does not read.
static func storm_material() -> ShaderMaterial:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(storm_grade_path))
	if not data is Dictionary or not (data as Dictionary).has("rows"):
		return null
	var rows: Array = data["rows"]
	var offset: Array = data.get("offset", [0.0, 0.0, 0.0])
	var material := ShaderMaterial.new()
	material.shader = preload("res://src/view/ui/storm_grade.gdshader")
	for index in 3:
		var row: Array = rows[index]
		material.set_shader_parameter(["row_r", "row_g", "row_b"][index], Vector3(float(row[0]), float(row[1]), float(row[2])))
	material.set_shader_parameter("offset", Vector3(float(offset[0]), float(offset[1]), float(offset[2])))
	return material


## The picture and the material of a painted building's state ([texture path, material]). In a storm a
## patch goes under the storm's colour change; the yard's, whose cove shows the sea, have twins of
## their own there (storm_root/yard/, storm_compose.py), already in the storm's colours.
func patch_look(building: String, state: String) -> Array:
	var path: String = PAINTED % [building, state]
	if _storm_material == null:
		return [path, null]
	var stormy := storm_root + "%s/%s.png" % [building, state]
	if building == "yard" and stormy != path and ResourceLoader.exists(stormy):
		return [stormy, null]
	return [path, _storm_material]


static func painted_buildings() -> bool:
	return bare_picture() and ResourceLoader.exists(PAINTED % ["fort", "1/stage1"])


## FUN_00045910's number for the fort's picture, HFORT1..7: half its places. The painted harbor's own
## castle is HFORT5.
static func fort_picture_of(port: Dictionary) -> int:
	return clampi(int(port.get("fort_level", 1)) >> 1, 1, 7)


## The fort's patch for its look (fort_look), by its size as the original's pictures (issue #66,
## tools/comfyui/fort_sizes.py): "3/stage2" is HFORT3's second damage frame. A fort ordered where none
## stands is "0/building", HFORT0's building site; one ordered up or under repair stands in scaffolding.
static func fort_patch(look: Array, port: Dictionary) -> String:
	var size := fort_picture_of(port)
	match str(look[1]):
		"none":
			return "none"
		"ruin":
			return "%d/ruin" % size
		"building":
			return "0/building" if int(port.get("fort_level", 1)) <= 0 else "%d/building" % size
	return "%d/intact" % size if int(look[2]) == 0 else "%d/stage%d" % [size, int(look[2])]


## Where the picture draws a building (PICTURE_PARTS), or an empty Rect2 when it has no place for it.
static func picture_rect(kind: String) -> Rect2:
	return PICTURE_PARTS.get(kind, Rect2())


static func town_origin() -> Vector2:
	return TOWN_ORIGIN_NY if GraphicsOptions.scenes else TOWN_ORIGIN


static func yard_origin() -> Vector2:
	return YARD_ORIGIN_NY if GraphicsOptions.scenes else YARD_ORIGIN
# A finished hull lies at the mooring plus the pair at 0x1906bc, in hull order.
const STOCK_OFFSETS: Array[Vector2] = [
	Vector2(118, 27), Vector2(60, 28), Vector2(0, 28), Vector2(132, 78), Vector2(60, 74),
]
# Each fleet in port is HFLEETS frame i at the pair at 0x1906e4 (FUN_000460f0),
# chunk 1 under the mouse. The handbook: ships anchored in the distance, on the left.
const FLEET_ICONS: Array[Vector2] = [
	Vector2(14, 203), Vector2(49, 203), Vector2(83, 203), Vector2(32, 229), Vector2(67, 229),
]
const FLEET_ICON_SIZE := Vector2(24, 24)
# The fleet board, HPANEL chunk 0 (234 x 280), at (400, 159) (FUN_00047cc0).
# The name is at +10, +30; "Objekt_wechseln" is the GCOMMS arrow pair at +164,
# +32 and +43; FUN_000466d0 starts the toolbar at +0, +51, and in the harbor only
# "Ausruesten1", GCOMMS frame 3, is left at +18 from there, 6 down.
const BOARD_ORIGIN := Vector2(400, 159)
const BOARD_SIZE := Vector2(234, 280)
# The remake's own: the name stands 1 lower than the original's +30, by eye (2026-11-09).
const BOARD_NAME := Rect2(10, 31, 150, 24)
const BOARD_UP := Vector2(164, 32)
const BOARD_DOWN := Vector2(164, 43)
const BOARD_EQUIP := Vector2(18, 57)
# FUN_00046340, the ship board's toolbar from +0, +51, 6 down: Ausruesten2 GCOMMS
# frame 3 at +18, Kanonengroesse1 HCOMMS frame 4 at +58, SchiffVerkaufen HCOMMS frame 0
# at +98, Flottentransfer GCOMMS frame 4 at +178. Chunk 0 plain, chunk 1 under the mouse.
# FUN_000466d0, the fleet toolbar: Ausruesten1 GCOMMS 3 at +18, Matrosen2 0 at +58,
# Proviant2 1 at +98, Kanonenkugeln 2 at +138, Flottentransfer 4 at +178.
const SPREAD_BUTTONS := [
	[0, Vector2(58, 57), "crew", "Share the crew"],
	[1, Vector2(98, 57), "provisions", "Share the provisions"],
	[2, Vector2(138, 57), "shot", "Share the shot"],
]
const BOARD_TRANSFER := Vector2(178, 57)
const BOARD_GUN_SIZE := Vector2(58, 57)
const BOARD_SELL := Vector2(98, 57)
const HCOMMS_GUN_SIZE := 4
const HCOMMS_SELL := 0
# FUN_00046b70, the fort board's toolbar: Ausruesten3 GCOMMS 3 at +18, Kanonengroesse2
# HCOMMS 4 at +58, FestungAbreissen HCOMMS 1 (the fuse) at +98, only while the fort stands.
const HCOMMS_DEMOLISH := 1
# HFORT chunk 0 is six damage stages, 101 x 67. FUN_00045910 picks frame 0 below damage
# 20, then 1 below 35, 2 below 50, 3 below 65, 4 below 80, else 5; chunk 1, the
# scaffolding, while a place is ordered or the fort is being repaired.
const FORT_SIZE := Vector2i(101, 67)
const FORT_DAMAGE_STEPS: Array[int] = [20, 35, 50, 65, 80]
# FUN_000b83c0 puts the nation's flag in the dark square at +184, +35: GFLAGS chunk 1
# (20 x 15), chunk 2 under the mouse. The frame is the nation while it is in play, the
# nation + 4 (grey) when not, 9 or 8 for the pirates, else 10 (Balance.flag_frame).
const BOARD_FLAG := Vector2(184, 35)
const FLAG_SMALL := Vector2i(20, 15)
# The player is nation 0 and human.
const PLAYER_FLAG := 0
# FUN_000b17c0 draws GSECT frame 0 (234 x 165) at the board +0, +83 and five rows
# at +145: a label, then a 67 x 4 bar (FUN_0011f9a0) whose inside, one pixel in,
# covers the green line the art already has at the row + 19, x 146..210. The handbook names
# them speed, load, damage, leaks, and repair.
const HOLD_ORIGIN := Vector2(0, 83)
const ARSENAL_AT := Vector2(400, 91)
const ARSENAL_VALUES: Array[int] = [0x19f, 0x1bf, 0x1e5, 0x200]
# 0x190fe0: the eight arrows on the panel.
const ARSENAL_ARROWS: Array[Vector2] = [
	Vector2(20, 59), Vector2(53, 59), Vector2(83, 59), Vector2(110, 59),
	Vector2(20, 107), Vector2(53, 107), Vector2(83, 107), Vector2(110, 107),
]
const ARSENAL_LINGER := 0.6
const NO_END := "\u00d7"
const HOLD_SIZE := Vector2(234, 165)
const GAUGE_X := 145.0
const GAUGE_ROWS: Array[float] = [34.0, 59.0, 84.0, 109.0, 134.0]
const GAUGE_WIDTH := 65.0
# The hold's four columns (FUN_000b2780, FUN_000b2370, FUN_000b2c20, FUN_000b3020)
# are centered at the hold + x, +64. Each puts its value in a 28-wide field ending
# at that line, 2 left of x, with the up arrow at x + nudge, -23 and the down arrow
# at x + nudge, +26; each helper has its own nudge (3, 5, 1, 2).
# Provisions, crew, shot, cannons.
const HOLD_COLUMNS: Array = [[17, "provisions", 3], [45, "crew", 5], [79, "shot", 1], [108, "guns", 2]]
# FUN_000b2370 and its three siblings: each column's value has its digit count (FUN_000dd630),
# and a GICONS picture stands at the column's x on the hold line (0xb2670).
const HOLD_DIGITS := {"provisions": 2, "crew": 4, "shot": 4, "guns": 3}
const HOLD_DIGITS_SHIP := {"provisions": 2, "crew": 3, "shot": 3, "guns": 2}
const HOLD_ICONS := {"provisions": 1, "crew": 0, "shot": 7, "guns": 11}
const HOLD_VALUE_FONT := 0
# Matched to the original's screen: four digits run wider than the field here.
const HOLD_VALUE_SHIFT := {"provisions": 0, "crew": -5, "shot": -4, "guns": 0}
const HOLD_LINE := 64.0
# FUN_0004e200: one step a click; held down, the counter at 0x1906b8 rises and
# after six repeats each repeat steps by the counter.
const HOLD_REPEAT := 0.12
# FUN_000b40d0: the order plank, a 133-wide field at the hold +0, +6, named by fleet
# byte +0x253, with the "FlottenAuftrag" pair (chunk 5/6 frame 12 and 13) at +180,
# +5 and +16. A fleet of another nation reads "fremde Flotte".
const TASK_FIELD := Rect2(0, 6, 133, 16)
const TASK_UP := Vector2(180, 5)
const TASK_DOWN := Vector2(180, 16)
const TASK_KEYS: Array[String] = ["Manuelleflotte", "Entdeckungsflotte", "Handelsflotte", "Kriegsflotte", "Kaperflotte", "Piraterie", "Patrouille"]
const TASK_NAMES: Array[String] = [
	"Manual fleet", "Exploration fleet", "Trade fleet", "War fleet",
	"Privateer fleet", "Piracy", "Patrol",
]
# FUN_000b3630: the goods selector at the hold +43, +113. Two goods at a time, 36
# apart: the amount in a 24-wide field above, the good's icon below. GCOMMS chunk 3
# frame 8 at -11, +4 scrolls back ("FlottenWareDec"), frame 9 at +61, +4 forward;
# chunk 4 under the mouse.
const GOODS_ORIGIN := Vector2(43, 113)
const GOODS_STEP := 36.0
const GOODS_DEC := Vector2(-11, 4)
const GOODS_INC := Vector2(61, 4)
const GAUGE_GREEN: Array[Color] = [Color("69fa5d"), Color("3cd230"), Color("3cd230"), Color("0caa00")]
const GAUGE_RED: Array[Color] = [Color("fa5050"), Color("da2828"), Color("da2828"), Color("b60404")]
const GAUGE_EMPTY: Array[Color] = [Color("eac675"), Color("c2a161"), Color("c2a161"), Color("ae9159")]
const GAUGE_HURT: Array[Color] = [Color8(206, 88, 78), Color8(185, 67, 56), Color8(174, 59, 47), Color8(151, 46, 34)]
# FUN_000ceda0 lays the chosen fleet's ships at (16, 270) plus the pair at 0x191108.
const SHIP_ORIGIN := Vector2(16, 270)
const SHIP_SLOTS: Array[Vector2] = [
	Vector2(102, 27), Vector2(151, 91), Vector2(58, 77), Vector2(146, 14), Vector2(47, 0),
	Vector2(7, 103), Vector2(107, 107), Vector2(197, 27), Vector2(0, 17), Vector2(206, 104),
]

var _stage: Control
var _picture: TextureRect
var _fit: Control
var _ships: HBoxContainer
var _signature := ""
var _picture_key := ""
## Whether "Grafikk: ny" put its own picture on _picture (_dress_scene), so a switch back to the
## classic look sets the weather's picture again (its key alone would not change).
var _ny_picture := false
var _fleet_sheet: Texture2D
var _fleet_lit: Texture2D
## The fleet whose ships and board are shown. Empty shows the yard instead.
var selected_fleet := ""
## The marked ship of that fleet, or -1. FUN_000cf4e0 marks a clicked ship in its lit
## frame and FUN_0004f340 then shows the ship board (FUN_000476b0) instead of the fleet's.
var selected_ship := -1
## FUN_00049d90: a click on your own fort shows the fort board (FUN_000482c0, harbor
## byte +0x8a) in the board's place, and a second click closes it.
var fort_open := false
var _fort_repeat: Timer
var _fort_held := {}
## The yes/no box, kept apart from the scene so a rebuild does not drop it.
var question: QuestionBox
var _overlay: Control
var _world: World
var _port_id := ""
## The ruin's film while it plays (FUN_00045c70's HFANIM, looped).
var _ruin_film: FilmLoop
## The storm's bolts (0xc7020), running while the harbor is the screen in front (Game._ambience).
const HARBOR_BOLT := Vector2(31, 73)
const HARBOR_BOLTS: Array[Vector2] = [Vector2(0x22, 0x4b), Vector2(0x7a, 0x53), Vector2(0xcd, 0x4b)]
var _bolts: StormBolts
var _storm := false
## 0xc72e1..0xc73b7: with no storm the set-up makes seven birds instead (0xcda00, palette colour
## 0x16), stepped from the harbor's loop (0xcb2d9) and freed as it closes (0xc766e). Their boxes as
## (x0, y0, x1, y1) on the 640 x 480 picture.
const HARBOR_BIRDS: Array[Rect2i] = [
	Rect2i(0xa, 0x4b, 0x50 - 0xa, 0x6e - 0x4b), Rect2i(0xa, 0x73, 0x50 - 0xa, 0x96 - 0x73),
	Rect2i(0x5a, 0x4b, 0xa0 - 0x5a, 0x73 - 0x4b), Rect2i(0x5a, 0x78, 0xa0 - 0x5a, 0x9b - 0x78),
	Rect2i(0xaa, 0x4b, 0xf0 - 0xaa, 0x73 - 0x4b), Rect2i(0xaa, 0x78, 0xf0 - 0xaa, 0x9b - 0x78),
	Rect2i(0xfa, 0x4b, 0x140 - 0xfa, 0x78 - 0x4b),
]
var _birds: PixelBirds
## The harbor whose visit made the birds: they stay through the board's rebuilds, as 1.3 makes them
## once as the harbor opens (0xc7020) and frees them as it closes (0xc766e).
var _birds_port := ""
var _ambience_on := false
var _hold_live: Control
var _goods_first := 0
var _arsenal: Control
var _arsenal_wait := 0.0
## The 3D harbor behind the buttons while "Grafikk: ny" is on (GraphicsOptions, notes/overhaul2.md):
## drawn at the window's own pixels in a viewport scaled to the stage, built once for a port and
## kept while the player stays.
var _view: SubViewportContainer
var _viewport: SubViewport
var scene: HarborScene
var _scene_key := ""
## The ships the 2D layer laid out this refresh, for the 3D one: [part, hull, box, marked].
var _scene_ships: Array = []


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
	_overlay = Control.new()
	_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	question = QuestionBox.new()
	_overlay.add_child(question)
	_stage.add_child(_fit)

	_fleet_sheet = Style.art("res://assets/harbor/fleets.png")
	_fleet_lit = Style.art("res://assets/harbor/fleets_lit.png")

	_ships = HBoxContainer.new()
	_ships.add_theme_constant_override("separation", 8)
	_ships.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stage.add_child(_ships)
	_stage.add_child(_overlay)
	_layout()


func set_active(on: bool) -> void:
	# A question asked here belongs to this port: leaving answers it no, so a yes can never
	# reach another harbor (the exits reach past the box on a wide window).
	if not on and question != null and question.visible:
		question._close(false)
	if _stage != null:
		_stage.visible = on
	if _viewport != null:
		_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
	process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED


## The bolts flash and thunder only on the harbor itself: the kontor and the transfer over it
## have their own sounds. The birds fly then too, when there is no storm.
func set_storm_running(on: bool) -> void:
	_ambience_on = on
	# Off the harbor its visit is over: the next one makes new birds.
	if not on:
		_birds_port = ""
	if _bolts != null and is_instance_valid(_bolts):
		_bolts.set_running(on and _storm)
	if _birds != null and is_instance_valid(_birds):
		_birds.set_running(on and not _storm)


## The harbor's pictures for Style.prefetch: the weather's picture, or in "Grafikk: ny" the look's
## one picture and its wings (none for the 3D harbor, which draws no picture).
func picture_paths(world: World, port: Dictionary) -> Array:
	if not GraphicsOptions.scenes:
		return [picture_path(world, port)]
	if not picture_mode():
		return []
	if not bare_picture():
		return [BACKDROP]
	return storm_paths() if storm_look(picture_path(world, port).get_basename().right(1)) else [BACKDROP_BARE] + WINGS


## The harbor's picture now, by its town's level and the local wind.
func picture_path(world: World, port: Dictionary) -> String:
	# FUN_0004f890 reads the local wind at the harbor (FUN_000d7540).
	var at: Vector2 = port.get("map", Vector2.ZERO)
	# 0x493d7: without storms (level under 2) the harbor always has its fair picture.
	var letter := _weather_letter(world.local_wind_strength(at)) if world.difficulty >= Balance.STORM_LEVEL else "a"
	return "res://assets/harbor/hback%d%s.png" % [Balance.harbor_stage(int(port.get("town_level", 0))), letter]


func refresh(world: World, port_id: String) -> void:
	var port := world.port_by_id(port_id)
	var key := picture_path(world, port)
	var letter := key.get_basename().right(1)
	if key != _picture_key:
		_picture_key = key
		if GraphicsOptions.scenes:
			# "Grafikk: ny" draws its own picture or the 3D bay (_dress_scene), so the weather's 25 MB
			# are not decoded for it; _ny_picture has the classic look fetch it when switched back.
			_ny_picture = true
			_layout()
		else:
			var texture = Style.art(key)
			if texture is Texture2D:
				_picture.texture = texture
				_layout()
	var fort_picture := fort_picture_of(port)
	var has_yard := bool(port.get("has_shipyard", false))
	_world = world
	_port_id = port_id
	if fort_open and not _own_fort(port):
		fort_open = false
	var signature := "%s|%d|%s|%s|%d|%s|%s|%s|" % [key, fort_picture, has_yard, selected_fleet, selected_ship, fort_open, _fort_state(port), GraphicsOptions.scenes]
	# The ships' flags: whose chart and whose turn it is, and who holds the port.
	signature += "%s,%d,%s|" % [Balance.flag_set, Balance.player_nation, port.get("owner", "")]
	if has_yard:
		var yard_port := world.port_by_id(port_id)
		var yard_work: Dictionary = yard_port.get("yard_work", {})
		# The yard's film runs only with a hull in work.
		signature += "work" if World.yard_busy(yard_port) else "idle"
		for ship_type in world.shipyard:
			if int(yard_work.get(ship_type, 0)) == 1:
				signature += str(ship_type) + ","
	for fleet in world.fleets:
		if str(fleet.get("port_id", "")) != port_id:
			continue
		signature += "#" + str(fleet.get("id", "")) + ":"
		for ship in fleet["ships"]:
			signature += str(ship["type"]) + ","
	if signature == _signature:
		return
	_signature = signature
	# The yard and its moored hulls stay in view with a fleet chosen; the board covers part of it.
	_scene_ships = []
	_storm_material = storm_material() if GraphicsOptions.scenes and storm_look(letter) else null
	_build_harbor(fort_picture, has_yard, letter, port)
	_show_moored(world, port_id, has_yard)
	_dress_scene(world, port, letter)


func _weather_letter(strength: int) -> String:
	if strength >= 14:
		return "b"
	if strength < 2:
		return "c"
	return "a"


func _build_harbor(fort_picture: int, has_yard: bool, letter: String, port: Dictionary) -> void:
	for child in _fit.get_children():
		_fit.remove_child(child)
		if child != _birds:
			child.queue_free()
	var exit := Button.new()
	exit.flat = true
	exit.focus_mode = Control.FOCUS_NONE
	exit.size = PICTURE_SIZE
	exit.set_meta("cursor", Style.CURSOR_DOOR)
	var bare := StyleBoxEmpty.new()
	for state in ["normal", "hover", "pressed", "focus"]:
		exit.add_theme_stylebox_override(state, bare)
	exit.pressed.connect(leave.emit)
	_fit.add_child(exit)
	Style.spread_exits(_fit, _stage.size)
	var inside := Control.new()
	inside.position = Vector2(EXIT_EDGE, EXIT_EDGE)
	inside.size = PICTURE_SIZE - Vector2(EXIT_EDGE, EXIT_EDGE) * 2.0
	inside.mouse_filter = Control.MOUSE_FILTER_STOP
	inside.set_meta("cursor", Style.CURSOR_ARROW)
	# 0x4efcb: a click on the picture itself, off every building and ship, lets go (seen on the
	# real game 2026-11-08: a click on open water closes the fleet's board).
	inside.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			let_go())
	_fit.add_child(inside)
	# 0x4a19f: the water runs at (267, 335) over the background, by the weather.
	var water := FilmLoop.new()
	if GraphicsOptions.scenes:
		water.free()
	elif water.play("hwater%s" % letter, Vector2(267, 335)):
		_fit.add_child(water)
	else:
		water.free()
	_add_area("town", town_origin(), TOWN_SIZE)
	_add_fort(fort_picture, port)
	_add_sprite("market", "res://assets/harbor/kontor.png", KONTOR_ORIGIN)
	if has_yard:
		# FUN_00049020: HMOORING 32 right and 30 down of the point the hulls count from.
		_add_sprite("", "res://assets/harbor/mooring.png", MOORING_ORIGIN + Vector2(32, 30))
		# 0x4953c: with an ordered hull in work the yard's film runs over it, one pixel up and left.
		var building := World.yard_busy(port)
		# HYARD's frames: 0 at work, 1 idle, 2 the bare beach. Seen on the real game's idle yard.
		if not building:
			_add_sprite("shipyard", "res://assets/harbor/yard_%s_idle.png" % letter, yard_origin())
		else:
			_add_sprite("shipyard", "res://assets/harbor/yard_%s.png" % letter, yard_origin())
			var crane := FilmLoop.new()
			if GraphicsOptions.scenes:
				crane.free()
			elif crane.play("hyard%s" % letter, YARD_ORIGIN - Vector2.ONE):
				_fit.add_child(crane)
			else:
				crane.free()
	else:
		_add_sprite("", "res://assets/harbor/yard_%s_bare.png" % letter, yard_origin())
	# Werft (408, 228), 200 x 98: in an own port with no yard the click offers one (0x4eeec).
	if not bool(port.get("has_shipyard", false)) and str(port.get("owner", "")) == "player":
		_add_area("buy_yard", yard_origin(), Vector2(200, 98))
	# 0xc7020: in a storm (the stormy picture, "b") three GANIM chunk 0 bolts flash over the bay, each
	# with its thunder (slot 12, StormBolts). "Grafikk: ny" has no sheet of its own for them, so its
	# 3D harbor gets the same flashes in the original's art at the same places of the picture, as
	# its lookout keeps GANIM's bolts.
	_storm = letter == "b"
	_bolts = StormBolts.new()
	_bolts.size = PICTURE_SIZE
	_bolts.setup(Style.art("res://assets/harbor/bolts.png"), HARBOR_BOLT, 11, HARBOR_BOLTS)
	_fit.add_child(_bolts)
	# 0xc72e1..0xc73b7: no storm, seven birds. Both looks draw the same pixels, as the lookout's.
	var visit := str(port.get("id", ""))
	if _birds == null or not is_instance_valid(_birds) or _birds_port != visit:
		if _birds != null and is_instance_valid(_birds):
			_birds.queue_free()
		_birds = PixelBirds.new()
		_birds.size = PICTURE_SIZE
		_birds.setup(HARBOR_BIRDS)
		_birds_port = visit
	_fit.add_child(_birds)
	_birds.set_running(_ambience_on and not _storm)


## MOUSE.TXT's hint for what the mouse is over, by the widget's name.
static func building_hint(kind: String) -> String:
	var key: String = {"town": "Makler", "market": "Kontorgebaeude", "shipyard": "Werft", "buy_yard": "Werft"}.get(kind, "")
	return "" if key == "" else GameText.text("MOUSE", key)


func _add_area(kind: String, origin: Vector2, area_size: Vector2) -> void:
	var button := Button.new()
	button.tooltip_text = building_hint(kind)
	button.flat = true
	button.focus_mode = Control.FOCUS_NONE
	button.position = origin
	button.size = area_size
	if picture_mode() and PICTURE_PARTS.has(kind):
		button.position = PICTURE_PARTS[kind].position
		button.size = PICTURE_PARTS[kind].size
	var empty := StyleBoxEmpty.new()
	for state in ["normal", "hover", "pressed", "focus"]:
		button.add_theme_stylebox_override(state, empty)
	button.pressed.connect(building_clicked.emit.bind(kind))
	button.mouse_entered.connect(building_touched.emit.bind(kind))
	button.mouse_entered.connect(_light_patch.bind(kind, true))
	button.mouse_exited.connect(_light_patch.bind(kind, false))
	button.set_meta("part", kind)
	_fit.add_child(button)


## FUN_00045c70: the fallen fort, HFANIM by the fort's picture. The film is the smoking ruin from
## its first frame (77 frames for picture 5), and on the real game it goes on for as long as the
## fort lies in ruins, coming back with the harbor (seen 2026-11-09 after a demolition: still
## smoking at 14 s and after leaving and coming back).
func play_fort_fall(fort_picture: int, loop := true) -> FilmLoop:
	var fall := FilmLoop.new()
	if fall.play("hfanim%d" % clampi(fort_picture, 1, 7), FORT_ORIGIN, loop):
		_fit.add_child(fall)
		return fall
	fall.free()
	return null


func _add_fort(fort_picture: int, port: Dictionary) -> void:
	var damage := int(port.get("fort_damage", 0))
	var level := int(port.get("fort_level", 1))
	var texture: Texture2D
	if Balance.fort_standing(damage) and level <= 0:
		# FUN_00045910: with no places an order shows HFORT0 chunk 1, the new fort's scaffolding;
		# with none the widget is hidden (FUN_000e0c90) and the switch arrows reach the board.
		if int(port.get("fort_ordered", 0)) <= 0:
			return
		texture = Style.art("res://assets/harbor/fort0_build.png")
	elif not Balance.fort_standing(damage):
		# FUN_00045c70: a fort at 99 damage or more with places left shows HFANIM at the widget's
		# corner with the widget hidden, looping while it lies in ruins. The widget stays under it,
		# unseen, so the fort board still opens.
		texture = Style.art("res://assets/harbor/fort%d_ruin.png" % fort_picture)
	elif int(port.get("fort_ordered", level)) > level or bool(port.get("fort_repairing", false)):
		texture = Style.art("res://assets/harbor/fort%d_build.png" % fort_picture)
	else:
		var stage := FORT_DAMAGE_STEPS.size()
		for index in FORT_DAMAGE_STEPS.size():
			if damage < FORT_DAMAGE_STEPS[index]:
				stage = index
				break
		texture = Style.sheet_region("res://assets/harbor/fort%d_damage.png" % fort_picture, stage, FORT_SIZE, 6)
	if texture == null:
		return
	var button := TextureButton.new()
	button.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	button.texture_normal = texture
	button.ignore_texture_size = true
	button.stretch_mode = TextureButton.STRETCH_SCALE
	button.focus_mode = Control.FOCUS_NONE
	button.position = FORT_ORIGIN
	button.size = Vector2(FORT_SIZE)
	if picture_mode():
		button.position = PICTURE_PARTS["fort"].position
		button.size = PICTURE_PARTS["fort"].size
	button.tooltip_text = GameText.text("MOUSE", "Festung")
	button.set_meta("part", "fort")
	# The fort widget is switched on only in your own harbor.
	if _own_fort(port):
		button.pressed.connect(building_clicked.emit.bind("fort"))
		button.mouse_entered.connect(building_touched.emit.bind("fort"))
		button.mouse_entered.connect(_light_patch.bind("fort", true))
		button.mouse_exited.connect(_light_patch.bind("fort", false))
	else:
		button.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fit.add_child(button)
	if GraphicsOptions.scenes:
		# The 3D harbor draws the fort, its ruin and its smoke; the button stays, unseen.
		button.self_modulate.a = 0.0
		return
	if not Balance.fort_standing(damage) and level > 0:
		_ruin_film = play_fort_fall(fort_picture)
		if _ruin_film != null:
			_ruin_film.mouse_filter = Control.MOUSE_FILTER_IGNORE
			button.self_modulate.a = 0.0


func _own_fort(port: Dictionary) -> bool:
	return str(port.get("owner", "")) == "player"


func _fort_state(port: Dictionary) -> String:
	var keys := ["fort_level", "fort_ordered", "fort_garrison", "fort_cannons", "fort_shot", "fort_damage", "fort_gun_type", "fort_repairing"]
	var parts: Array = []
	for field in keys:
		parts.append(str(port.get(field, 0)))
	return ",".join(parts)


## 0x4efcb..0x4f0cc: event 6 on the picture (widget +0x211e), the left click, like Escape, lets go
## of one thing: the chosen fleet with its marked ship, else the marked ship, else the fort board,
## else the yard board. False when there was nothing to let go.
func let_go() -> bool:
	if selected_fleet != "":
		selected_fleet = ""
		selected_ship = -1
	elif selected_ship >= 0:
		selected_ship = -1
	elif fort_open:
		fort_open = false
	else:
		return false
	# Each let-go clicks (0x9d930): 0xcada2 the fleet, 0xcadbf the ship, 0xcaddd the fort.
	Voices.ui()
	_signature = ""
	if _world != null:
		refresh(_world, _port_id)
	return true


## The harbor's name in the help's places, by the board that is open (1.3 0xcae32). The yard's own
## (Werftpanel) is Market.help_place, as the yard opens there.
func help_place() -> String:
	if selected_ship >= 0:
		return "Schiffspanel"
	if selected_fleet != "":
		return "Flottenpanel"
	return "Festungsbesatzung" if fort_open else "Hafenoberflaeche"


## Opens or closes the fort board. Opening it lets go of the chosen fleet and ship.
func toggle_fort() -> void:
	fort_open = not fort_open
	if fort_open:
		selected_fleet = ""
		selected_ship = -1
	_signature = ""
	if _world != null:
		refresh(_world, _port_id)


func _add_sprite(kind: String, path: String, origin: Vector2) -> void:
	var texture = Style.art(path)
	if not texture is Texture2D:
		return
	var button := TextureButton.new()
	button.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	button.texture_normal = texture
	button.ignore_texture_size = true
	button.stretch_mode = TextureButton.STRETCH_SCALE
	button.focus_mode = Control.FOCUS_NONE
	button.position = origin
	button.size = texture.get_size()
	if picture_mode() and PICTURE_PARTS.has(kind):
		button.position = PICTURE_PARTS[kind].position
		button.size = PICTURE_PARTS[kind].size
	if GraphicsOptions.scenes:
		button.self_modulate.a = 0.0
	if kind.is_empty():
		button.mouse_filter = Control.MOUSE_FILTER_IGNORE
	else:
		button.tooltip_text = building_hint(kind)
		button.pressed.connect(building_clicked.emit.bind(kind))
		button.mouse_entered.connect(building_touched.emit.bind(kind))
		button.mouse_entered.connect(_light_patch.bind(kind, true))
		button.mouse_exited.connect(_light_patch.bind(kind, false))
		button.set_meta("part", kind)
	_fit.add_child(button)


func _show_moored(world: World, port_id: String, show_yard: bool) -> void:
	for child in _ships.get_children():
		_ships.remove_child(child)
		child.queue_free()
	if show_yard:
		var yard_port := world.port_by_id(port_id)
		var yard_work: Dictionary = yard_port.get("yard_work", {})
		# Over the user's picture: the hulls for sale take the picture's four ships, each the one most
		# like it while it is free (PICTURE_FALLBACK); a fifth is drawn.
		_hull_slot.clear()
		if picture_mode():
			var taken := {}
			# The biggest first, so a hull left over is the smallest and covers the least.
			for index in range(Balance.YARD_HULLS.size() - 1, -1, -1):
				if int(yard_work.get(Balance.YARD_HULLS[index], 0)) != 1:
					continue
				for slot in PICTURE_FALLBACK[index]:
					if not taken.has(slot):
						taken[slot] = true
						_hull_slot[index] = slot
						break
		for index in Balance.YARD_HULLS.size():
			var ship_type := Balance.YARD_HULLS[index]
			if int(yard_work.get(ship_type, 0)) != 1:
				continue
			var spec: Dictionary = world.ships.get(ship_type, {})
			var price := Balance.format_gold(world.hull_price(ship_type, port_id))
			_moor(ship_type, MOORING_ORIGIN + STOCK_OFFSETS[index], GameText.ui("%s for sale, %s") % [spec.get("name", ship_type), price], "", index)
	if fort_open:
		_fort_board(world, world.port_by_id(port_id))
	var icon := 0
	for fleet in world.fleets:
		if str(fleet.get("port_id", "")) != port_id or icon >= FLEET_ICONS.size():
			continue
		var fleet_id := str(fleet.get("id", ""))
		_fleet_icon(icon, fleet_id, str(fleet.get("name", "Fleet")))
		icon += 1
		if fleet_id != selected_fleet:
			continue
		_fleet_board(world, port_id, fleet)
		var slots := World.ship_slots(fleet)
		for slot in SHIP_SLOTS.size():
			var ship_index := slots.find(slot)
			if ship_index < 0:
				continue
			var ship: Dictionary = fleet["ships"][ship_index]
			var hull := str(ship.get("type", ""))
			var spec: Dictionary = world.ships.get(hull, {})
			_moor(hull, SHIP_ORIGIN + SHIP_SLOTS[slot], "%s, %s" % [spec.get("name", hull), fleet.get("name", "your fleet")], fleet_id, ship_index, ship_index == (swept_ship if swept_ship >= 0 else selected_ship), int(ship.get("damage", 0)))


func _fleet_board(world: World, port_id: String, fleet: Dictionary) -> void:
	var board := TextureRect.new()
	board.texture = Style.art("res://assets/harbor/fleet_board.png")
	board.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	board.position = BOARD_ORIGIN
	board.size = BOARD_SIZE
	board.mouse_filter = Control.MOUSE_FILTER_STOP
	_fit.add_child(board)
	var ships: Array = fleet.get("ships", [])
	if selected_ship >= ships.size():
		selected_ship = -1
	var ship: Dictionary = ships[selected_ship] if selected_ship >= 0 else {}
	var name_label := Label.new()
	# FUN_000b7b20 names the ship, FUN_000b7a70 the fleet.
	name_label.text = str(fleet.get("name", "Fleet")) if ship.is_empty() else _ship_name(world, ship)
	name_label.position = BOARD_NAME.position
	name_label.size = BOARD_NAME.size
	name_label.clip_text = true
	name_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(name_label, 2)
	board.add_child(name_label)
	_board_rename(world, board, name_label, fleet, selected_ship if not ship.is_empty() else -1)
	var in_port: Array = []
	for other in world.fleets:
		if str(other.get("port_id", "")) == port_id:
			in_port.append(str(other["id"]))
	var at := in_port.find(str(fleet["id"]))
	# FUN_000cfb50 steps through the fleets in port; past either end of the list in your own
	# harbor it lands on the fort (byte +0x8b). The ship board has the same arrows: 1.3's board
	# arrows (0xc9dee, 0xc9e11 to 0xc6f70) take the mark off the ship (0xcd5d0 clears +0x88) and
	# step to the next fleet with "next" (0xc6fd8); no widget steps through a fleet's ships (the
	# ship rows, 0xcd090, mark and unmark one).
	var with_fort := _own_fort(world.port_by_id(port_id))
	if in_port.size() > 1 or with_fort:
		var previous: Callable = toggle_fort if with_fort and at == 0 else fleet_chosen.emit.bind(in_port[posmod(at - 1, in_port.size())])
		var next: Callable = toggle_fort if with_fort and at == in_port.size() - 1 else fleet_chosen.emit.bind(in_port[posmod(at + 1, in_port.size())])
		board.add_child(_board_button(12, BOARD_UP, "Previous", _step(previous), Vector2(17, 11)))
		board.add_child(_board_button(13, BOARD_DOWN, "Next", _step(next), Vector2(17, 11)))
	var flag := TextureButton.new()
	flag.texture_normal = Style.sheet_region(Balance.flag_sheet("_small"), PLAYER_FLAG, FLAG_SMALL, 12)
	flag.texture_hover = Style.sheet_region("res://assets/ui/flags_small_lit.png", 0, FLAG_SMALL, 12)
	flag.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	flag.position = BOARD_FLAG
	flag.size = Vector2(FLAG_SMALL)
	flag.focus_mode = Control.FOCUS_NONE
	flag.mouse_filter = Control.MOUSE_FILTER_PASS
	board.add_child(flag)
	_fleet_hold(world, board, fleet)
	if not world.outfitting:
		return
	var fleet_id := str(fleet["id"])
	if ship.is_empty():
		board.add_child(_board_button(3, BOARD_EQUIP, "Fit the fleet out", outfit_fleet.emit.bind(fleet_id), Vector2(24, 24)))
		# FUN_000469e0 shows the three spread buttons only for a fleet of two or more ships.
		if ships.size() > 1:
			for spread in SPREAD_BUTTONS:
				board.add_child(_board_button(int(spread[0]), spread[1], str(spread[3]), spread_fleet.emit.bind(fleet_id, str(spread[2])), Vector2(24, 24)))
		board.add_child(_board_button(4, BOARD_TRANSFER, "Fleet transfer", transfer_fleet.emit.bind(fleet_id), Vector2(24, 24)))
		return
	var index := selected_ship
	board.add_child(_board_button(3, BOARD_EQUIP, "Fit the ship out", outfit_ship.emit.bind(fleet_id, index), Vector2(24, 24)))
	# Kanonengroesse1 (FUN_0004b330): the next of the four gun types, wrapping; the ship's
	# guns are sold and bought back at the new type's price.
	board.add_child(_hcomms_button(HCOMMS_GUN_SIZE, BOARD_GUN_SIZE, "Gun size", fit_ship.emit.bind(fleet_id, index, "gun_type", 1)))
	board.add_child(_hcomms_button(HCOMMS_SELL, BOARD_SELL, "Sell the ship", sell_ship.emit.bind(fleet_id, index)))


## FUN_000482c0: the fort board. The frame, the port's name, the flag, the switch arrows
## to the fleets, the toolbar, and GSECT frame 2 at +0, +83 (FUN_000b48f0).
func _fort_board(world: World, port: Dictionary) -> void:
	var board := TextureRect.new()
	board.texture = Style.art("res://assets/harbor/fleet_board.png")
	board.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	board.position = BOARD_ORIGIN
	board.size = BOARD_SIZE
	board.mouse_filter = Control.MOUSE_FILTER_STOP
	_fit.add_child(board)
	var name_label := Label.new()
	name_label.text = str(port.get("name", "Fort"))
	name_label.position = BOARD_NAME.position
	name_label.size = BOARD_NAME.size
	name_label.clip_text = true
	name_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(name_label, 2)
	board.add_child(name_label)
	var in_port: Array = []
	for other in world.fleets:
		if str(other.get("port_id", "")) == str(port.get("id", "")):
			in_port.append(str(other["id"]))
	if not in_port.is_empty():
		board.add_child(_board_button(12, BOARD_UP, "Previous", _step(fleet_chosen.emit.bind(in_port[in_port.size() - 1])), Vector2(17, 11)))
		board.add_child(_board_button(13, BOARD_DOWN, "Next", _step(fleet_chosen.emit.bind(in_port[0])), Vector2(17, 11)))
	else:
		for pair in [[2, BOARD_UP], [3, BOARD_DOWN]]:
			Style.engrave(HoldBoard.picture(board, Style.sheet_region("res://assets/ui/arrows.png", int(pair[0]), Vector2i(17, 11), 4), pair[1]))
	var flag := TextureRect.new()
	flag.texture = Style.sheet_region(Balance.flag_sheet("_small"), PLAYER_FLAG, FLAG_SMALL, 12)
	flag.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	flag.position = BOARD_FLAG
	flag.size = Vector2(FLAG_SMALL)
	flag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	board.add_child(flag)
	# FUN_00046b70: the toolbar's three need a standing fort (FUN_000d1220); the hold below is
	# drawn for a ruin and an empty site too (FUN_000b48f0 with 1, `0x46b7f`), so its expansion
	# plank orders a new fort.
	var standing := int(port.get("fort_level", 1)) > 0 and Balance.fort_standing(int(port.get("fort_damage", 0)))
	if world.outfitting and standing:
		board.add_child(_board_button(3, BOARD_EQUIP, "Fit the fort out", fort_action.emit.bind("autofit", 1), Vector2(24, 24)))
		board.add_child(_hcomms_button(HCOMMS_GUN_SIZE, BOARD_GUN_SIZE, "Gun size", fort_action.emit.bind("gun_type", 1)))
		board.add_child(_hcomms_button(HCOMMS_DEMOLISH, BOARD_SELL, "Demolish the fort", demolish_fort.emit))
	_fort_hold(world, board, port)


## GSECT frame 2: the expansion plank, the garrison, shot and cannon panels, and the
## repair plank, laid out as on the remake's earlier fort screen.
func _fort_hold(world: World, board: Control, port: Dictionary) -> void:
	var hold := TextureRect.new()
	hold.texture = Style.art("res://assets/dialogs/fort_board.png")
	hold.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	hold.position = HOLD_ORIGIN
	hold.size = HOLD_SIZE
	hold.mouse_filter = Control.MOUSE_FILTER_IGNORE
	board.add_child(hold)
	var level := int(port.get("fort_level", 1))
	var ordered := int(port.get("fort_ordered", level))
	var garrison := int(port.get("fort_garrison", 0))
	var cannons := int(port.get("fort_cannons", level))
	var shot := int(port.get("fort_shot", 0))
	var gun_type := int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE))
	var price := Balance.fort_expand_price(int(port.get("price_byte", 0)), world.price_word)
	# FUN_0004d450 (`0x4d46d`) counts a ruin's places as 0, and the real game's ruin shows
	# [Tillegg] 0 (seen 2026-11-08).
	if not Balance.fort_standing(int(port.get("fort_damage", 0))):
		level = 0
	# Measured on GSECT frame 2: the expansion plank and its arrows at the top right,
	# the column arrows centred on x 38, 68 and 99 above and below panels at y 83..118,
	# and the repair arrows at the right.
	# Seen on the real game: [Tillegg] and the places on the plank, the ordered ones beside them
	# as +n, and the price of the next place under them.
	var at := HOLD_ORIGIN + Vector2(0, 2)
	HoldBoard.text(board, GameText.text("MAIN", "Ausbaustufe"), Rect2(at + Vector2(15, 3), Vector2(90, 18)), HORIZONTAL_ALIGNMENT_LEFT)
	HoldBoard.text(board, str(level), Rect2(at + Vector2(90, 3), Vector2(36, 18)), HORIZONTAL_ALIGNMENT_RIGHT)
	HoldBoard.text(board, "+%d" % (ordered - level), Rect2(at + Vector2(138, 3), Vector2(40, 18)))
	HoldBoard.text(board, Balance.coin(price), Rect2(at + Vector2(120, 29), Vector2(70, 18)), HORIZONTAL_ALIGNMENT_RIGHT)
	var live := world.outfitting
	# Seen on the real game (2026-11-09): on a ruin the expansion arrows still work, the hold's are
	# greyed and no repair price stands.
	var stands := Balance.fort_standing(int(port.get("fort_damage", 0))) and int(port.get("fort_level", 0)) > 0
	_fort_arrow(board, "expand", 1, GameText.text("MOUSE", "FestungAusbauen"), Rect2(186, 5, 17, 9), live)
	_fort_arrow(board, "expand", -1, GameText.text("MOUSE", "FestungAusbauen"), Rect2(186, 16, 17, 8), live)
	var figures := [
		[38, "garrison", GameText.ui("Garrison, %d gold") % Balance.FORT_GARRISON_PRICE, garrison, garrison < Balance.FORT_GARRISON_MAX, 0, garrison < Balance.fort_garrison_limit(cannons, gun_type)],
		[68, "shot", GameText.ui("Cannon shot, %d gold") % Balance.FORT_SHOT_PRICE, shot, shot < Balance.FORT_SHOT_MAX, 6 + gun_type, shot < cannons],
		[99, "cannons", GameText.ui("Cannons, %d gold") % Balance.fort_gun_price(gun_type), cannons, cannons < level, 2 + gun_type, cannons < level],
	]
	for column in figures:
		var x := int(column[0])
		var hint := str({"garrison": "Festungsbesatzung", "shot": "Kanonenkugeln", "cannons": "Kanonenanzahl"}[column[1]])
		# On a standing fort an arrow at its limit keeps its look (seen on the real game); a ruin's
		# are greyed.
		_fort_arrow(board, str(column[1]), 1, GameText.text("MOUSE", hint + "Inc"), Rect2(x - 8, 70, 17, 11), live and stands and bool(column[4]), not stands)
		_fort_arrow(board, str(column[1]), -1, GameText.text("MOUSE", hint + "Dec"), Rect2(x - 8, 121, 17, 9), live and stands and int(column[3]) > 0, not stands)
		# FUN_000b4dc0, FUN_000b51d0, FUN_000b5650: the figure over its GICONS picture, sailors 0,
		# shot 6 + the gun type, cannons 2 + the gun type.
		# FUN_000b4dc0, FUN_000b51d0: font 9, the red, while the fort is short of men or shot.
		# Seen on the real game: men and shot in three figures, cannons in two ("150 400 10",
		# "000 000 00" on a ruin).
		_fort_text(board, str(column[3]).pad_zeros(2 if column[1] == "cannons" else 3), Rect2(x - 15, 80, 30, 18), 9 if bool(column[6]) and stands else 0)
		HoldBoard.picture(board, Style.armory_icon(int(column[5])), HOLD_ORIGIN + Vector2(x - 12, 96))
	# FestungReparieren is switched off while the damage byte is 0 or above 98.
	var damage := int(port.get("fort_damage", 0))
	var mendable := live and damage > 0 and damage < 99
	var repairing := bool(port.get("fort_repairing", false))
	var repair_tip := GameText.text("MOUSE", "FestungReparieren")
	_fort_arrow(board, "repair", 1, repair_tip, Rect2(186, 100, 17, 9), mendable and not repairing)
	_fort_arrow(board, "repair", -1, repair_tip, Rect2(186, 111, 17, 8), mendable and repairing)
	# FUN_000b5e30: under the price a month for each place ordered, or [Ausbaustop] while a damaged
	# fort is not being repaired, since nothing is built then.
	var waiting := int(port.get("fort_ordered", level)) - level
	if waiting > 0:
		var stopped := int(port.get("fort_damage", 0)) > 0 and Planner.fort_counts(port) and not bool(port.get("fort_repairing", false))
		var line := GameText.text("MAIN", "Ausbaustop") if stopped else "%d %s" % [waiting, GameText.text("MAIN", "Monat" if waiting == 1 else "Monate")]
		HoldBoard.text(board, line, Rect2(at + Vector2(136, 46), Vector2(90, 18)), HORIZONTAL_ALIGNMENT_LEFT)
	HoldBoard.text(board, GameText.text("MAIN", "Reparatur"), Rect2(at + Vector2(136, 74), Vector2(90, 18)), HORIZONTAL_ALIGNMENT_LEFT)
	HoldBoard.text(board, GameText.text("MAIN", "ja" if repairing else "nein"), Rect2(at + Vector2(142, 98), Vector2(40, 18)))
	# FUN_000b6480: the price of the whole repair, and while it runs the months left.
	# Seen on the real game: nothing stands there on an undamaged fort.
	if damage > 0 and stands:
		var repair_cost := Planner.repair_price(world, port, 100)
		var price_label := HoldBoard.text(board, Balance.coin(repair_cost), Rect2(at + Vector2(136, 124), Vector2(90, 18)), HORIZONTAL_ALIGNMENT_LEFT)
		# 0xb64fb..0xb651b: while a standing fort is damaged, not under repair and the price is
		# above 0, the price widget (+0x6be, faces 0 and 1 from 0xb61b5) is lit, so it blinks.
		if not repairing and Planner.fort_counts(port) and repair_cost > 0:
			Style.blink(price_label, func(on: bool) -> void: Style.label_font(price_label, 1 if on else 0))
	if repairing:
		var months := Planner.repair_months(port)
		HoldBoard.text(board, "%d %s" % [months, GameText.text("MAIN", "Monat" if months == 1 else "Monate")], Rect2(at + Vector2(136, 141), Vector2(90, 18)), HORIZONTAL_ALIGNMENT_LEFT)
	HoldBoard.text(board, GameText.text("MAIN", "Schaeden"), Rect2(at + Vector2(16, 132), Vector2(70, 18)), HORIZONTAL_ALIGNMENT_LEFT)
	HoldBoard.text(board, "%d%%" % damage, Rect2(at + Vector2(90, 132), Vector2(36, 18)), HORIZONTAL_ALIGNMENT_RIGHT)
	# The bar in the art is full and green: the real board fills it by the damage.
	var hurt := roundi(108.0 * clampf(damage / 100.0, 0.0, 1.0))
	# FUN_000b60c0: the damage done runs red from the left.
	for line in 4:
		var done := ColorRect.new()
		done.color = GAUGE_HURT[line]
		done.position = HOLD_ORIGIN + Vector2(16, 155 + line)
		done.size = Vector2(hurt, 1)
		done.mouse_filter = Control.MOUSE_FILTER_IGNORE
		board.add_child(done)
	for line in 4:
		var empty := ColorRect.new()
		empty.color = GAUGE_EMPTY[line]
		empty.position = HOLD_ORIGIN + Vector2(16 + hurt, 155 + line)
		empty.size = Vector2(110 - hurt, 1)
		empty.mouse_filter = Control.MOUSE_FILTER_IGNORE
		board.add_child(empty)


func _fort_text(board: Control, text: String, rect: Rect2, font := 0) -> void:
	var label := Label.new()
	label.text = text
	label.position = HOLD_ORIGIN + rect.position
	label.size = rect.size
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.clip_text = true
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(label, font)
	board.add_child(label)


## The arrows are painted on GSECT; this is the click area over them.
func _fort_arrow(board: Control, action: String, delta: int, tip: String, rect: Rect2, enabled: bool, greyed := false) -> void:
	var button := Button.new()
	button.flat = true
	button.focus_mode = Control.FOCUS_NONE
	button.position = HOLD_ORIGIN + rect.position
	button.size = rect.size
	button.tooltip_text = tip
	button.disabled = not enabled
	var empty := StyleBoxEmpty.new()
	for state in ["normal", "hover", "pressed", "focus", "disabled"]:
		button.add_theme_stylebox_override(state, empty)
	if (not enabled and action == "repair") or greyed:
		# The arrows are painted on the board: a dead one is covered with its greyed picture.
		Style.engrave(HoldBoard.picture(board, Style.sheet_region("res://assets/ui/arrows.png", 2 if delta > 0 else 3, Vector2i(17, 11), 4), HOLD_ORIGIN + rect.position))
	button.set_meta("fort_arrow", "%s%+d" % [action, delta])
	if action in ["garrison", "shot", "cannons"]:
		button.button_down.connect(_fort_press.bind(action, delta))
	else:
		button.pressed.connect(fort_action.emit.bind(action, delta))
	board.add_child(button)


## A held column arrow repeats as the hold's do. Each step redraws the board, so the timer lives on
## the harbor and looks at the mouse button itself.
func _fort_press(action: String, delta: int) -> void:
	fort_action.emit(action, delta)
	if _fort_repeat == null:
		_fort_repeat = Timer.new()
		_fort_repeat.wait_time = HOLD_REPEAT
		add_child(_fort_repeat)
		_fort_repeat.timeout.connect(_fort_again)
	_fort_held = {"action": action, "delta": delta, "count": 0}
	_fort_repeat.start()


func _fort_again() -> void:
	if not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or not fort_open:
		_fort_repeat.stop()
		return
	_fort_held["count"] = int(_fort_held["count"]) + 1
	var step: int = 1 if int(_fort_held["count"]) <= 6 else int(_fort_held["count"])
	fort_action.emit(str(_fort_held["action"]), int(_fort_held["delta"]) * step)


## 1.3 0xcd7f0 (the fleet board) and 0xcd840 (the ship board), from the name widget (+0x6b04)'s
## click: a click (0xcd801, 0xcd84f), the name box (NameField) for the fleet (0x6f760, 0xcd815: the
## fleet in use and not the fort, 0xcd450, nor the prize fleet) or the marked ship (0x6f830,
## 0xcd87d), and a click after it (0xcd81a, 0xcd882): here on Escape, and from Game for a name taken.
func _board_rename(world: World, board: Control, name_label: Label, fleet: Dictionary, index: int) -> void:
	var fleet_id := str(fleet.get("id", ""))
	if fleet_id == "" or (index < 0 and fleet_id == world.prize_fleet_id):
		return
	var ships: Array = fleet.get("ships", [])
	var current := str(fleet.get("name", "")) if index < 0 else str((ships[index] as Dictionary).get("name", name_label.text))
	var game_named := index < 0 and fleet.has("name_said")
	name_label.mouse_filter = Control.MOUSE_FILTER_STOP
	name_label.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			name_label.accept_event()
			Voices.ui()
			NameField.open(board, BOARD_NAME, NameField.start_text(current, game_named),
				func(field: LineEdit) -> void: Style.label_font(field, 2),
				name_label,
				func(text: Variant) -> void:
					if text == null:
						Voices.ui()
					else:
						board_renamed.emit(fleet_id, index, str(text))))


func _ship_name(world: World, ship: Dictionary) -> String:
	var spec: Dictionary = world.ships.get(str(ship.get("type", "")), {})
	return str(ship.get("name", spec.get("name", ship.get("type", "Ship"))))


func _hcomms_button(frame: int, at: Vector2, tip: String, action: Callable) -> TextureButton:
	var button := TextureButton.new()
	button.texture_normal = Style.sheet_region("res://assets/harbor/hcomms.png", frame, Vector2i(24, 24), 5)
	button.texture_hover = Style.sheet_region("res://assets/harbor/hcomms_lit.png", frame, Vector2i(24, 24), 5)
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.ignore_texture_size = true
	button.stretch_mode = TextureButton.STRETCH_SCALE
	button.position = at
	button.size = Vector2(24, 24)
	button.tooltip_text = tip
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(action)
	return button


func _fleet_hold(world: World, board: Control, fleet: Dictionary) -> void:
	var hold := TextureRect.new()
	hold.texture = Style.art("res://assets/harbor/fleet_hold.png")
	hold.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	hold.position = HOLD_ORIGIN
	hold.size = HOLD_SIZE
	hold.mouse_filter = Control.MOUSE_FILTER_IGNORE
	board.add_child(hold)
	_hold_live = Control.new()
	_hold_live.mouse_filter = Control.MOUSE_FILTER_IGNORE
	board.add_child(_hold_live)
	var fleet_id := str(fleet["id"])
	var up := _small_arrow("res://assets/ui/arrows.png", 2, 0, HOLD_ORIGIN + TASK_UP, Vector2(17, 11), fleet_task.emit.bind(fleet_id, 1), 4)
	var down := _small_arrow("res://assets/ui/arrows.png", 3, 1, HOLD_ORIGIN + TASK_DOWN, Vector2(17, 11), fleet_task.emit.bind(fleet_id, -1), 4)
	up.tooltip_text = GameText.text("MOUSE", "FlottenAuftrag")
	down.tooltip_text = up.tooltip_text
	# FUN_000b1410: the ship's plank names the hull, and its arrows are switched off; 1.3's fleet
	# plank (0x23ca6, 0x23dbf) switches them off for a lone escort ship in port (0x9c0a0).
	if selected_ship >= 0 or Missions.lone_escort(fleet):
		for arrow in [up, down]:
			arrow.disabled = true
			arrow.texture_disabled = arrow.texture_normal
	board.add_child(up)
	board.add_child(down)
	# FUN_000aeba0: only the fleet's board scrolls its goods; the ship's (FUN_000ae260) has no arrows.
	if selected_ship < 0:
		var goods_back := _small_arrow("res://assets/ui/gcomms_side.png", 8, -1, HOLD_ORIGIN + GOODS_ORIGIN + GOODS_DEC, Vector2(11, 17), _scroll_goods.bind(world, fleet, -1), 10)
		goods_back.tooltip_text = GameText.text("MOUSE", "FlottenWareDec")
		board.add_child(goods_back)
		var goods_on := _small_arrow("res://assets/ui/gcomms_side.png", 9, -1, HOLD_ORIGIN + GOODS_ORIGIN + GOODS_INC, Vector2(11, 17), _scroll_goods.bind(world, fleet, 1), 10)
		goods_on.tooltip_text = GameText.text("MOUSE", "FlottenWareInc")
		board.add_child(goods_on)
	if world.outfitting:
		for column in HOLD_COLUMNS:
			var x := float(column[0]) + float(column[2])
			var field := str(column[1])
			board.add_child(_hold_arrow(12, HOLD_ORIGIN + Vector2(x, HOLD_LINE - 23), fleet_id, field, 1))
			board.add_child(_hold_arrow(13, HOLD_ORIGIN + Vector2(x, HOLD_LINE + 26), fleet_id, field, -1))
	update_hold(world, fleet)


## Redraws the hold's values and gauges without touching the arrows, so a held
## arrow keeps repeating.
func update_hold(world: World, fleet: Dictionary) -> void:
	if _hold_live == null or not is_instance_valid(_hold_live):
		return
	for child in _hold_live.get_children():
		_hold_live.remove_child(child)
		child.queue_free()
	var marked := selected_ship >= 0 and selected_ship < (fleet.get("ships", []) as Array).size()
	if marked:
		# The ship board's hold (FUN_000ae260) is the fleet's with one ship's values.
		var one := fleet.duplicate()
		one["ships"] = [fleet["ships"][selected_ship]]
		fleet = one
	var ships: Array = fleet.get("ships", [])
	var totals := {"provisions": 0, "crew": 0, "shot": 0, "guns": 0}
	for ship in ships:
		for key in totals.keys():
			totals[key] = int(totals[key]) + int(ship.get(key, 0))
	var task := Label.new()
	var task_index := clampi(int(fleet.get("task", 0)), 0, TASK_NAMES.size() - 1)
	var own_name := GameText.text("MAIN", TASK_KEYS[task_index])
	task.text = own_name if own_name != "" else TASK_NAMES[task_index]
	if marked:
		task.text = str(_world.ships.get(str(ships[0].get("type", "")), {}).get("name", ships[0].get("type", ""))) if _world != null else str(ships[0].get("type", ""))
	task.position = HOLD_ORIGIN + TASK_FIELD.position
	task.size = TASK_FIELD.size
	task.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	task.clip_text = true
	task.mouse_filter = Control.MOUSE_FILTER_IGNORE
	# The original's screen has the order in orange, font 0.
	Style.label_font(task, 0)
	_hold_live.add_child(task)
	var loaded: Array = []
	for good_id in world.goods.keys():
		var amount := world.cargo_amount(fleet, str(good_id))
		if amount > 0:
			loaded.append([str(good_id), amount])
	# Seen on the real game: the mission's object lies after the goods with its count of 1. The
	# cell is the first ship's that holds one (0x11bf90), chests with their count.
	var aboard := Missions.shown_object(fleet)
	if not aboard.is_empty() and Missions.kind_frame(str(aboard["kind"])) > 0:
		loaded.append(["", int(aboard["count"])])
	_goods_first = clampi(_goods_first, 0, maxi(0, loaded.size() - 2))
	for slot in 2:
		var index := _goods_first + slot
		var at := HOLD_ORIGIN + GOODS_ORIGIN + Vector2(GOODS_STEP * slot, 0)
		var amount_label := Label.new()
		# Both amounts always show, as 00 when the slot has no good.
		amount_label.text = str(loaded[index][1] if index < loaded.size() else 0).pad_zeros(2)
		amount_label.position = at - Vector2(0, 16)
		amount_label.size = Vector2(24, 16)
		amount_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		amount_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label_font(amount_label, HOLD_VALUE_FONT)
		_hold_live.add_child(amount_label)
		if index >= loaded.size():
			continue
		var good: Dictionary = world.goods.get(loaded[index][0], {})
		var icon := TextureRect.new()
		icon.texture = Style.object_icon(Missions.kind_frame(str(aboard.get("kind", "")))) if good.is_empty() else Style.good_icon(int(good.get("frame", 0)))
		icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		icon.position = at
		icon.tooltip_text = str(good.get("name", ""))
		_hold_live.add_child(icon)
	var hands := int(totals["crew"])
	# Seen on the real game: a ship's own hold has fewer digits than the fleet's.
	var digits: Dictionary = HOLD_DIGITS_SHIP if marked else HOLD_DIGITS
	for column in HOLD_COLUMNS:
		var x := float(column[0])
		var field := str(column[1])
		var shown := int(totals[field])
		if field == "provisions":
			# The handbook: the provision column shows how many weeks the crew is fed.
			# FUN_000d3fe0: none aboard is 0, food with no crew is 99, and at most 99.
			shown = Balance.store_weeks(int(totals[field]), hands)
		var value := Label.new()
		value.text = str(shown).pad_zeros(int(digits[field]))
		value.position = HOLD_ORIGIN + Vector2(x - 2 + (0.0 if marked else float(HOLD_VALUE_SHIFT[field])), HOLD_LINE - 16)
		value.size = Vector2(28, 16)
		value.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		value.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label_font(value, HoldBoard.hold_font(world, fleet, field, totals))
		var picture := TextureRect.new()
		var frame := int(HOLD_ICONS[field])
		if marked and field in ["shot", "guns"]:
			# FUN_000afd10, FUN_000b0160: a ship's own hold shows its gun type, shot 6 + type and
			# cannons 2 + type; the whole fleet's keeps frames 7 and 11.
			var type := clampi(int(ships[0].get("gun_type", 1)) - 1, 0, 3)
			frame = (6 if field == "shot" else 2) + type
		picture.texture = Style.armory_icon(frame)
		picture.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		picture.position = HOLD_ORIGIN + Vector2(x, HOLD_LINE)
		picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_hold_live.add_child(picture)
		_hold_live.add_child(value)
	var rows := HoldBoard.rows(world, fleet)
	for index in rows.size():
		var row: Array = rows[index]
		var y := GAUGE_ROWS[index]
		var label := Label.new()
		label.text = str(row[0])
		label.position = HOLD_ORIGIN + Vector2(GAUGE_X, y - 2)
		label.size = Vector2(GAUGE_WIDTH + 20, 18)
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		Style.label(label, 16)
		_hold_live.add_child(label)
		var fill := clampi(roundi(float(row[1]) * GAUGE_WIDTH), 0, int(GAUGE_WIDTH))
		_gauge(_hold_live, HOLD_ORIGIN + Vector2(GAUGE_X + 1, y + 19), fill, row[2])


## FUN_000b8f30: the mouse on a column arrow raises the Zeughaus over the board, what the port
## holds of the four stores, with the matching arrow lit. Leaving it starts a countdown
## (0x1da958, FUN_000b9410, FUN_000b9420); the wait is the remake's.
func show_arsenal(index: int) -> void:
	_arsenal_wait = 0.0
	if _arsenal != null and is_instance_valid(_arsenal):
		_arsenal.queue_free()
	var port := _world.port_by_id(_port_id) if _world != null else {}
	_arsenal = Control.new()
	_arsenal.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_arsenal.position = ARSENAL_AT
	_fit.add_child(_arsenal)
	var art := TextureRect.new()
	art.texture = Style.art("res://assets/harbor/arsenal.png")
	art.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_arsenal.add_child(art)
	# FUN_000b8f30: [Zeughaus] in face 2, the orange 20 x 23 (FUN_000dd750 at 0xb90d8; the 3
	# passed to FUN_000dd3f0 only measures).
	HoldBoard.text(_arsenal, GameText.text("MAIN", "Zeughaus"), Rect2(Vector2(0x198, 0x7d) - ARSENAL_AT, Vector2(100, 24)), HORIZONTAL_ALIGNMENT_LEFT, 2)
	var values := [
		str(int(port.get("provision_pool", 0))).pad_zeros(4), str(int(port.get("sailors", 0))).pad_zeros(4), NO_END, NO_END,
	]
	for column in values.size():
		HoldBoard.text(_arsenal, str(values[column]), Rect2(Vector2(ARSENAL_VALUES[column], 0x9f - 1) - ARSENAL_AT, Vector2(32, 16)), HORIZONTAL_ALIGNMENT_LEFT, 0)
	if index >= 0 and index < ARSENAL_ARROWS.size():
		HoldBoard.picture(_arsenal, Style.sheet_region("res://assets/ui/arrows.png", 0 if index < 4 else 1, Vector2i(17, 11), 4), ARSENAL_ARROWS[index])


func _leave_arsenal() -> void:
	_arsenal_wait = ARSENAL_LINGER


func _process(delta: float) -> void:
	if _arsenal_wait <= 0.0:
		return
	_arsenal_wait -= delta
	if _arsenal_wait <= 0.0 and _arsenal != null and is_instance_valid(_arsenal):
		_arsenal.queue_free()


func _scroll_goods(world: World, fleet: Dictionary, delta: int) -> void:
	_goods_first = maxi(0, _goods_first + delta)
	update_hold(world, fleet)


func _small_arrow(sheet: String, plain: int, lit: int, at: Vector2, frame_size: Vector2, action: Callable, columns: int) -> TextureButton:
	var button := TextureButton.new()
	var size := Vector2i(frame_size)
	button.texture_normal = Style.sheet_region(sheet, plain, size, columns)
	if lit >= 0:
		button.texture_hover = Style.sheet_region(sheet, lit, size, columns)
	else:
		button.texture_hover = Style.sheet_region(sheet.replace(".png", "_lit.png"), plain, size, columns)
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.ignore_texture_size = true
	button.stretch_mode = TextureButton.STRETCH_SCALE
	button.position = at
	button.size = frame_size
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(action)
	return button


func _hold_arrow(frame: int, at: Vector2, fleet_id: String, field: String, side_sign: int) -> TextureButton:
	var button := TextureButton.new()
	# GCOMMS chunk 5 frame 12 or 13 plain, chunk 6 under the mouse: arrows.png is
	# bright up, bright down, dull up, dull down, 17 x 11.
	var index := 0 if frame == 12 else 1
	button.texture_normal = Style.sheet_region("res://assets/ui/arrows.png", index + 2, Vector2i(17, 11), 4)
	button.texture_hover = Style.sheet_region("res://assets/ui/arrows.png", index, Vector2i(17, 11), 4)
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.ignore_texture_size = true
	button.stretch_mode = TextureButton.STRETCH_SCALE
	button.position = at
	button.size = Vector2(17, 11)
	button.focus_mode = Control.FOCUS_NONE
	button.tooltip_text = Style.stock_hint(field, side_sign > 0)
	var column := 0
	for place in HOLD_COLUMNS.size():
		if str(HOLD_COLUMNS[place][1]) == field:
			column = place
	# Seen on the real game: the cannons are changed ship by ship, never for a whole fleet.
	if field == "guns" and selected_ship < 0:
		button.disabled = true
		Style.engrave(button)
		return button
	button.mouse_entered.connect(show_arsenal.bind(column if side_sign > 0 else column + 4))
	button.mouse_exited.connect(_leave_arsenal)
	var timer := Timer.new()
	timer.wait_time = HOLD_REPEAT
	button.add_child(timer)
	var held := [0]
	timer.timeout.connect(func() -> void:
		held[0] += 1
		var step: int = 1 if held[0] <= 6 else held[0]
		_fit_step(fleet_id, field, side_sign * step))
	button.button_down.connect(func() -> void:
		held[0] = 0
		_fit_step(fleet_id, field, side_sign)
		timer.start())
	button.button_up.connect(timer.stop)
	return button


## The hold's arrows change the marked ship on the ship board, the fleet otherwise.
func _fit_step(fleet_id: String, field: String, delta: int) -> void:
	if selected_ship >= 0:
		fit_ship.emit(fleet_id, selected_ship, field, delta)
	else:
		fit_fleet.emit(fleet_id, field, delta)


func _gauge(parent: Control, at: Vector2, fill: int, colors: Array) -> void:
	for line in 4:
		var empty := ColorRect.new()
		empty.color = GAUGE_EMPTY[line]
		empty.position = at + Vector2(-1, line)
		empty.size = Vector2(GAUGE_WIDTH + 2, 1)
		empty.mouse_filter = Control.MOUSE_FILTER_IGNORE
		parent.add_child(empty)
		if fill <= 0:
			continue
		var full := ColorRect.new()
		full.color = colors[line]
		full.position = at + Vector2(0, line)
		full.size = Vector2(fill, 1)
		full.mouse_filter = Control.MOUSE_FILTER_IGNORE
		parent.add_child(full)


# GCOMMS frames are 24 x 24; the arrow pair uses chunk 5 and 6 (17 x 11) like the harbor card.
## An arrow's action that first sounds the step (`stepped`, 0xc6f70).
func _step(action: Callable) -> Callable:
	return func() -> void:
		stepped.emit()
		action.call()


func _board_button(frame: int, at: Vector2, tip: String, action: Callable, frame_size: Vector2) -> TextureButton:
	var button := TextureButton.new()
	if frame_size == Vector2(24, 24):
		button.texture_normal = Style.gcomms_icon(frame, false)
		button.texture_hover = Style.gcomms_icon(frame, true)
	else:
		var index := 0 if frame == 12 else 1
		button.texture_normal = Style.sheet_region("res://assets/ui/arrows.png", index + 2, Vector2i(17, 11), 4)
		button.texture_hover = Style.sheet_region("res://assets/ui/arrows.png", index, Vector2i(17, 11), 4)
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.ignore_texture_size = true
	button.stretch_mode = TextureButton.STRETCH_SCALE
	button.position = at
	button.size = frame_size
	button.tooltip_text = tip
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(action)
	return button


func _fleet_icon(slot: int, fleet_id: String, fleet_name: String) -> void:
	# Fetched again for the look now on ("Grafikk" may have been switched since _ready; art() keeps
	# them, so this costs nothing).
	_fleet_sheet = Style.art("res://assets/harbor/fleets.png")
	_fleet_lit = Style.art("res://assets/harbor/fleets_lit.png")
	if _fleet_sheet == null:
		return
	var cell := AtlasTexture.new()
	cell.atlas = _fleet_sheet
	cell.region = Rect2(slot * FLEET_ICON_SIZE.x, 0, FLEET_ICON_SIZE.x, FLEET_ICON_SIZE.y)
	var lit_cell := AtlasTexture.new()
	lit_cell.atlas = _fleet_lit if _fleet_lit != null else _fleet_sheet
	lit_cell.region = cell.region
	var plain: Texture2D = cell
	var lit: Texture2D = lit_cell
	var button := TextureButton.new()
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.texture_normal = lit if fleet_id == selected_fleet else plain
	button.texture_hover = lit
	button.ignore_texture_size = true
	button.stretch_mode = TextureButton.STRETCH_SCALE
	button.focus_mode = Control.FOCUS_NONE
	button.position = FLEET_ICONS[slot]
	button.size = FLEET_ICON_SIZE
	if picture_mode():
		button.position = PICTURE_FLEETS[slot]
		button.size = Vector2(20, 18)
		button.self_modulate.a = 0.0
		if bare_picture() and ResourceLoader.exists(FLEET_GROUP):
			plain = Style.art(FLEET_GROUP)
			lit = Style.art(FLEET_GROUP_LIT)
			button.texture_normal = lit if fleet_id == selected_fleet else plain
			button.texture_hover = lit
			button.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
			button.size = FLEET_GROUP_SIZE
			button.self_modulate.a = 1.0
			button.material = _storm_material
	button.tooltip_text = fleet_name
	button.set_meta("fleet_id", fleet_id)
	if fleet_id == selected_fleet:
		_blink(button, plain, lit)
	button.pressed.connect(choose_fleet_icon.bind(fleet_id))
	_fit.add_child(button)


## 1.3 0xc6db0: a fleet's icon chooses the fleet (click 0xc6e4b). The chosen fleet's icon again
## unmarks its marked ship (0xc6e3d), or with none marked lets the fleet go (0xc6e2d) and shows
## the yard (the handbook).
func choose_fleet_icon(fleet_id: String) -> void:
	Voices.ui()
	if fleet_id == selected_fleet and selected_ship >= 0:
		mark_ship(selected_ship)
		return
	fleet_chosen.emit("" if fleet_id == selected_fleet else fleet_id)


## Every lit widget blinks (Style.blink).
func _blink(button: TextureButton, plain: Texture2D, lit: Texture2D) -> void:
	Style.blink(button, func(on: bool) -> void: button.texture_normal = lit if on else plain)


## A right click here opens the port's page, or its part: the moored hulls and the yard give the
## shipyard's, the fort its own (seen on the real game).
## The book's topic and pick for a right click here: a fleet's ship opens its fleet, the yard and
## the fort their port's pages, anything else the port.
func info_target(port_id: String) -> Array:
	var hovered := get_viewport().gui_get_hovered_control()
	if hovered != null and hovered.has_meta("fleet_id") and hovered.is_visible_in_tree():
		return ["fleets", str(hovered.get_meta("fleet_id"))]
	return ["ports", port_id + info_part()]


func info_part() -> String:
	var at := _fit.get_local_mouse_position()
	if Rect2(191, 173, 104, 68).has_point(at):
		return ":fort"
	if Rect2(MOORING_ORIGIN, Vector2(200, 130)).has_point(at) or Rect2(yard_origin(), Vector2(200, 98)).has_point(at):
		return ":yard"
	return ""


func _moor(ship_type: String, origin: Vector2, tip: String, fleet_id: String, ship_index: int, marked_now := false, damage := 0) -> void:
	# In the mooring the side-on hulls for sale; the chosen fleet has GSHIPS' big ones.
	var plain: Texture2D = Style.harbor_ship(ship_type, false) if fleet_id == "" else Style.fleet_ship(ship_type, false, damage)
	var marked: Texture2D = Style.harbor_ship(ship_type, true) if fleet_id == "" else Style.fleet_ship(ship_type, true, damage)
	if plain == null:
		return
	var button := TextureButton.new()
	button.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	button.texture_normal = marked if marked_now else plain
	button.texture_hover = marked
	button.texture_pressed = marked
	button.ignore_texture_size = true
	button.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_CENTERED
	button.focus_mode = Control.FOCUS_NONE
	button.size = plain.get_size()
	button.position = origin
	button.tooltip_text = tip
	# The 3D harbor's name for the ship under this button (HarborScene.picture_box).
	button.set_meta("part", "moor:" + ship_type if fleet_id == "" else "fleet:%d" % ship_index)
	var pictured := picture_mode() and fleet_id == "" and _hull_slot.has(ship_index)
	var at := Rect2(origin, button.size)
	if pictured:
		# One of the picture's ship places: the button lies on it, unseen. Over the bare picture the
		# hull is drawn there in 3D; over the full one the picture's own ship is it.
		var on: Rect2 = PICTURE_SHIPS[int(_hull_slot[ship_index])]
		button.position = on.position
		button.size = on.size
		button.self_modulate.a = 0.0
		at = on
	if pictured and not bare_picture():
		pass
	elif GraphicsOptions.scenes:
		# The 3D ship under the button is lit instead of the sprite (decision 8).
		var part := str(button.get_meta("part"))
		button.self_modulate.a = 0.0
		_scene_ships.append([part, ship_type, at, marked_now])
		if marked_now:
			Style.blink(button, func(on: bool) -> void:
				if scene != null:
					scene.light(part, on))
		else:
			button.mouse_entered.connect(func() -> void:
				if scene != null:
					scene.light(part, true))
			button.mouse_exited.connect(func() -> void:
				if scene != null:
					scene.light(part, false))
	# FUN_000cf380 marks the ship through FUN_000e3cc0, which sets the blink byte too.
	elif marked_now:
		_blink(button, plain, marked)
	if fleet_id == "":
		button.pressed.connect(ship_clicked.emit.bind(ship_type))
	else:
		# 1.3 0xcd090: marking a ship clicks (0xcd1fe), and so does letting the marked one go (0xcd192).
		button.pressed.connect(func() -> void:
			Voices.ui()
			mark_ship(ship_index))
	# Seen in DOSBox 2026-11-17: a right click on a hull for sale opens the book on the port's yard,
	# on a ship of the player's fleet the book on that fleet (Game._input, info_target).
	if fleet_id != "":
		button.set_meta("fleet_id", fleet_id)
	_fit.add_child(button)


## FUN_000cf4e0: a click marks the ship, and a click on the marked ship unmarks it and
## brings the fleet board back.
## 1.3 0xcd240 (Game._start_sweep): while the sweep runs only the ship it has come to is lit
## (0xccf30; the marks put aside, 0xcce50), and the board stays as it is, as the sweep's loop runs
## no board's redraw. -1 ends it and the marked ship is lit again (0xcd3ba).
var swept_ship := -1


func sweep_light(ship_index: int) -> void:
	swept_ship = ship_index
	_signature = ""
	if _world != null and _stage != null and _stage.is_visible_in_tree():
		refresh(_world, _port_id)


func mark_ship(ship_index: int) -> void:
	selected_ship = -1 if ship_index == selected_ship else ship_index
	_signature = ""
	if _world != null:
		refresh(_world, _port_id)


func _layout() -> void:
	if _picture == null or _stage == null:
		return
	var area := Rect2(0, BAR_HEIGHT, _stage.size.x, maxf(1.0, _stage.size.y - BAR_HEIGHT))
	var factor := minf(area.size.x / PICTURE_SIZE.x, area.size.y / PICTURE_SIZE.y)
	var size := PICTURE_SIZE * factor
	var origin := area.position + (area.size - size) * 0.5
	_picture.position = origin
	_picture.size = size
	SideWings.place(_picture, _wings)
	if _fit != null:
		_fit.position = origin
		_fit.scale = Vector2(factor, factor)
		Style.spread_exits(_fit, _stage.size)
	if _overlay != null:
		_overlay.position = origin
		_overlay.scale = Vector2(factor, factor)
	if _ships != null:
		_ships.position = origin + Vector2(16.0 * factor, size.y - 90.0)
	_fit_view()


func _fit_view() -> void:
	if _view == null:
		return
	var pixels := Vector2(get_window().size) if get_window() != null else _stage.size
	pixels = pixels.max(Vector2.ONE)
	_viewport.size = Vector2i(pixels)
	_view.position = Vector2.ZERO
	_view.size = pixels
	_view.scale = _stage.size / pixels
	if scene != null:
		scene.fit(_stage.size)


## The 3D harbor for this refresh, or the picture again when the switch is off.
func _dress_scene(world: World, port: Dictionary, letter: String) -> void:
	if not GraphicsOptions.scenes:
		_picture.visible = true
		if _ny_picture:
			_ny_picture = false
			_picture_key = picture_path(world, port)
			var classic = Style.art(_picture_key)
			if classic is Texture2D:
				_picture.texture = classic
				_layout()
		# And ny's painted fort and yard off the classic picture.
		_show_patches("", "")
		if _lit_rect != null:
			_lit_rect.visible = false
		_show_wings(false)
		if _view != null:
			_view.queue_free()
			_view = null
			_viewport = null
			scene = null
			_scene_key = ""
		return
	var pictured := picture_mode()
	_picture.visible = pictured
	if pictured:
		var backdrop := BACKDROP_BARE if bare_picture() else BACKDROP
		_picture.texture = Style.art(storm_paths()[0] if _storm_material != null else backdrop)
		_ny_picture = true
	_show_wings(pictured and bare_picture())
	var key := ("picture|" if pictured else "") + str(port.get("id", "")) + "|" + HarborScene.land_key(HarborScene.climate_for(world.chart_id, port), HarborScene.stage_for(port), bool(port.get("has_shipyard", false)), str(port.get("owner", "")))
	if scene == null or key != _scene_key:
		if _view == null:
			_view = SubViewportContainer.new()
			_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
			_viewport = SubViewport.new()
			_viewport.own_world_3d = true
			_viewport.msaa_3d = Viewport.MSAA_4X
			_view.add_child(_viewport)
			_stage.add_child(_view)
			_stage.move_child(_view, _picture.get_index() + 1)
		if scene != null:
			scene.queue_free()
		scene = HarborScene.new()
		scene.picture_mode = pictured
		scene.bare_mode = bare_picture()
		scene.painted = painted_buildings()
		_viewport.transparent_bg = pictured
		scene.build(world, port)
		_viewport.add_child(scene)
		_scene_key = key
		_fit_view()
	if scene.weather != letter:
		scene.set_weather(letter)
	var look := fort_look(port)
	scene.show_fort(int(look[0]), str(look[1]), int(look[2]), film_seconds("hfanim%d" % fort_picture_of(port)))
	scene.work_seconds = film_seconds("hyard%s" % letter)
	var building := World.yard_busy(port)
	var yard_state := "none" if not bool(port.get("has_shipyard", false)) else ("work" if building else "idle")
	scene.show_yard(yard_state)
	_show_patches(fort_patch(look, port) if pictured else "", yard_state if pictured and yard_state != "work" else "")
	var moored := []
	var fleet := []
	for entry in _scene_ships:
		(moored if str(entry[0]).begins_with("moor:") else fleet).append(entry)
	scene.show_moored(moored)
	scene.show_fleet(fleet)
	for entry in _scene_ships:
		if bool(entry[3]):
			scene.light(str(entry[0]), true)


## A film's length in seconds (one pass round, FilmStrip.loop_seconds), so the 3D harbor keeps the 2D films' time.
static var _film_seconds: Dictionary = {}
static func film_seconds(film: String) -> float:
	if not _film_seconds.has(film):
		var strip := FilmStrip.new()
		_film_seconds[film] = strip.loop_seconds() if strip.open(film) else 4.0
	return float(_film_seconds[film])


## The fort as the 2D harbor picks its picture (FUN_00045910, FUN_00045c70): [places, state, damage
## stage], the state "standing", "building" (scaffolding: an order or a repair), "ruin" or "none".
## The fort's and the yard's painted patches over the picture ("" for none of either).
var _patches := {}


func _show_patches(fort: String, yard: String) -> void:
	_patch_names = {"fort": fort, "yard": yard}
	for pair in [["fort", fort], ["yard", yard]]:
		var rect: TextureRect = _patches.get(pair[0])
		var name := str(pair[1])
		if not painted_buildings() or name == "":
			if rect != null:
				rect.visible = false
			continue
		if rect == null:
			rect = TextureRect.new()
			rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
			rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			rect.stretch_mode = TextureRect.STRETCH_SCALE
			rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
			rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
			_picture.add_child(rect)
			_patches[pair[0]] = rect
		var look := patch_look(str(pair[0]), name)
		rect.texture = Style.art(look[0])
		rect.material = look[1]
		rect.visible = true


## The patches shown now, by building ("" the picture's own paint).
var _patch_names := {"fort": "", "yard": ""}
## The lit patch over a building under the mouse.
var _lit_rect: TextureRect


## A painted building under the mouse lit as the ships are (HarborScene.light): its patch's "_lit"
## twin, a quarter brighter with a warm rim inside its outline (tools/comfyui, 2026-11-20).
func _light_patch(kind: String, on: bool) -> void:
	if not painted_buildings():
		return
	if _lit_rect == null:
		_lit_rect = TextureRect.new()
		_lit_rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		_lit_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		_lit_rect.stretch_mode = TextureRect.STRETCH_SCALE
		_lit_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_lit_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		_picture.add_child(_lit_rect)
	_lit_rect.visible = false
	if not on:
		return
	var look := ["", null]
	match kind:
		"fort":
			var name := str(_patch_names.get("fort", ""))
			if name != "none" and name != "":
				look = patch_look("fort", name + "_lit")
		"market":
			look = ["res://assets/harbor/ny/kontor_lit.png", _storm_material]
		"shipyard":
			var name := str(_patch_names.get("yard", ""))
			if name != "none":
				look = patch_look("yard", (name if name != "" else "work") + "_lit")
	if look[0] != "" and ResourceLoader.exists(look[0]):
		_lit_rect.texture = Style.art(look[0])
		_lit_rect.material = look[1]
		_lit_rect.visible = true


static func fort_look(port: Dictionary) -> Array:
	var damage := int(port.get("fort_damage", 0))
	var level := int(port.get("fort_level", 1))
	if Balance.fort_standing(damage) and level <= 0:
		return [1, "building" if int(port.get("fort_ordered", 0)) > 0 else "none", 0]
	if not Balance.fort_standing(damage):
		return [level, "ruin", 0]
	if int(port.get("fort_ordered", level)) > level or bool(port.get("fort_repairing", false)):
		return [level, "building", _damage_stage(damage)]
	return [level, "standing", _damage_stage(damage)]


## HFORT chunk 0's frame by the damage (FUN_00045910): 0 below 20, 1 below 35 ... 5 from 80.
static func _damage_stage(damage: int) -> int:
	for index in FORT_DAMAGE_STEPS.size():
		if damage < FORT_DAMAGE_STEPS[index]:
			return index
	return FORT_DAMAGE_STEPS.size()

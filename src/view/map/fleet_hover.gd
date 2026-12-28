extends Control

## FUN_0009ea70's fleet branch: a fleet under the mouse in the route input. PPANEL frame 7 with
## the name at +20, +29 (FUN_000b7a70), the flag at +187, +35 (FUN_000b85e0) and the hold at
## +0, +50 (FUN_000b17c0, full only for the nation's own fleet). It only shows; clicks go through.

const PANEL_SIZE := Vector2(234, 246)
const PANEL_LEFT := 48.0
const PANEL_RIGHT := 368.0
const PANEL_TOP := 74.0
const NAME_AT := Rect2(20, 29, 160, 18)
const FLAG_AT := Vector2(187, 35)
const FLAG_SMALL := Vector2i(20, 15)
const HOLD_AT := Vector2(0, 50)

var fleet_id := ""


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = PANEL_SIZE


func show_fleet(world: World, owner_key: String, fleet: Dictionary, own: bool) -> void:
	fleet_id = str(fleet.get("id", ""))
	for child in get_children():
		remove_child(child)
		child.queue_free()
	_picture(Style.art("res://assets/map/harbor_panel.png"), Vector2.ZERO)
	_picture(Style.art("res://assets/map/fleet_hold.png"), HOLD_AT)
	_picture(Style.sheet_region(Balance.flag_sheet("_small"), Balance.fleet_flag_frame(owner_key, fleet), FLAG_SMALL, 12), FLAG_AT)
	HoldBoard.text(self, str(fleet.get("name", "Fleet")), NAME_AT, HORIZONTAL_ALIGNMENT_LEFT)
	HoldBoard.fill(self, world, fleet, HOLD_AT, own)


## The battle's ship board (BMENUX "i"), seen on the real game (2026-11-09, Flåte I off Dublin):
## the same panel with the ship's order as its title ([Ankern] "Kast anker"), the hull on the
## plank and the hold and gauges of the one ship. A fort shows its fort board.
func show_unit(world: World, owner_key: String, title: String, ship: Dictionary, port: Dictionary) -> void:
	fleet_id = ""
	for child in get_children():
		remove_child(child)
		child.queue_free()
	_picture(Style.art("res://assets/map/harbor_panel.png"), Vector2.ZERO)
	_picture(Style.sheet_region(Balance.flag_sheet("_small"), Balance.flag_frame(owner_key), FLAG_SMALL, 12), FLAG_AT)
	# Measured on the real board: the title in face 2, the hold two pixels lower than on the chart.
	HoldBoard.text(self, title, NAME_AT, HORIZONTAL_ALIGNMENT_LEFT, 2)
	var hold_at := HOLD_AT + Vector2(0, 2)
	if ship.is_empty():
		HoldBoard.fort(self, world, port, hold_at + Vector2(0, 20))
		return
	var spec: Dictionary = world.ships.get(str(ship.get("type", "")), {})
	HoldBoard.fill_ship(self, world, ship, hold_at, str(spec.get("name", ship.get("type", ""))))


func _picture(texture: Texture2D, at: Vector2) -> void:
	var picture := TextureRect.new()
	picture.texture = texture
	picture.texture_filter = TEXTURE_FILTER_NEAREST
	picture.position = at
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(picture)

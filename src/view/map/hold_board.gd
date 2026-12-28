class_name HoldBoard
extends RefCounted

## FUN_000b17c0, the fleet's hold as a board: GSECT frame 1 with the order plank, the four
## columns, the goods as an amount only (the handbook: not which goods) and five gauges. A foreign
## fleet (argument 0) shows only the first four gauges.

const Harbor := preload("res://src/view/port/harbor.gd")


## The five gauges of FUN_000b17c0, each a share of 67 pixels. Speed is FUN_0010c4f0 over ten times
## FUN_000d52f0, the cap (first ship's sail / 2 + 12, held to 6..16). Load is FUN_000d5db0 in percent,
## red once not one more load fits (FUN_000b3d80, FUN_000d6180). Damage is the ships' mean
## (FUN_000d5780), leaks over the fleet's limit (FUN_000b4560), repair the best rate over 24
## (FUN_0012d530).
static func rows(world: World, fleet: Dictionary) -> Array:
	var ships: Array = fleet.get("ships", [])
	var damage := 0
	var leaks := 0
	var leak_room := 0
	var repair := 0
	var port := world.port_by_id(str(fleet.get("port_id", "")))
	for ship in ships:
		var spec: Dictionary = world.ships.get(str(ship.get("type", "")), {})
		damage += int(ship.get("damage", 0))
		leaks += int(ship.get("leaks", 0))
		leak_room += int(spec.get("leak_max", 0))
		repair = maxi(repair, world.repair_rate(ship, port))
	var cap := 12
	if not ships.is_empty():
		cap = clampi((int(ships[0].get("sail", 0)) >> 1) + 12, 6, 16)
	var full := not ships.is_empty() and world.free_cargo(fleet) < 1
	return [
		["Speed", world.calm_pace(fleet) / cap, Harbor.GAUGE_GREEN],
		["Load", world.load_percent(fleet) / 100.0, Harbor.GAUGE_RED if full else Harbor.GAUGE_GREEN],
		["Damage", float(damage) / maxi(1, ships.size()) / 100.0, Harbor.GAUGE_RED],
		["Leaks", 0.0 if leak_room <= 0 else float(leaks) / leak_room, Harbor.GAUGE_RED],
		["Repair", repair / 24.0, Harbor.GAUGE_GREEN],
	]


## plank, when given, stands on the order plank instead of the fleet's order: the battle's ship
## board shows the hull there (seen on the real game, 2026-11-09).
static func fill(panel: Control, world: World, fleet: Dictionary, at: Vector2, own: bool, plank := "") -> void:
	if own:
		var task_index := clampi(int(fleet.get("task", fleet.get("role", 0))), 0, Harbor.TASK_NAMES.size() - 1)
		var task := GameText.text("MAIN", str(Harbor.TASK_KEYS[task_index]))
		if task == "":
			task = str(Harbor.TASK_NAMES[task_index])
		if plank != "":
			task = plank
		text(panel, task, Rect2(at + Harbor.TASK_FIELD.position, Harbor.TASK_FIELD.size), HORIZONTAL_ALIGNMENT_CENTER, 0)
		var totals := {"provisions": 0, "crew": 0, "shot": 0, "guns": 0}
		for ship in fleet.get("ships", []):
			for key in totals.keys():
				totals[key] = int(totals[key]) + int(ship.get(key, 0))
		for column in Harbor.HOLD_COLUMNS:
			var x := float(column[0])
			var field := str(column[1])
			var shown := int(totals[field])
			if field == "provisions":
				shown /= maxi(1, int(totals["crew"]))
			picture(panel, Style.armory_icon(int(Harbor.HOLD_ICONS[field])), at + Vector2(x, Harbor.HOLD_LINE))
			text(panel, str(shown).pad_zeros(int(Harbor.HOLD_DIGITS[field])), Rect2(at + Vector2(x - 2 + float(Harbor.HOLD_VALUE_SHIFT[field]), Harbor.HOLD_LINE - 16), Vector2(28, 16)), HORIZONTAL_ALIGNMENT_CENTER, hold_font(world, fleet, field, totals))
			# On the chart the column arrows stay on the board, dull (the hold can change only in port).
			var edge := x + float(column[2])
			Style.engrave(picture(panel, Style.sheet_region("res://assets/ui/arrows.png", 2, Vector2i(17, 11), 4), at + Vector2(edge, Harbor.HOLD_LINE - 23)))
			Style.engrave(picture(panel, Style.sheet_region("res://assets/ui/arrows.png", 3, Vector2i(17, 11), 4), at + Vector2(edge, Harbor.HOLD_LINE + 26)))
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
		var side := "res://assets/ui/gcomms_side.png"
		Style.engrave(picture(panel, Style.sheet_region(side, 8, Vector2i(11, 17), 10), at + Harbor.GOODS_ORIGIN + Harbor.GOODS_DEC))
		Style.engrave(picture(panel, Style.sheet_region(side, 9, Vector2i(11, 17), 10), at + Harbor.GOODS_ORIGIN + Harbor.GOODS_INC))
		for slot in 2:
			var spot := at + Harbor.GOODS_ORIGIN + Vector2(Harbor.GOODS_STEP * slot, 0)
			text(panel, str(loaded[slot][1] if slot < loaded.size() else 0).pad_zeros(2), Rect2(spot - Vector2(0, 16), Vector2(24, 16)), HORIZONTAL_ALIGNMENT_CENTER, Harbor.HOLD_VALUE_FONT)
			if slot < loaded.size():
				var good := str(loaded[slot][0])
				picture(panel, Style.object_icon(Missions.kind_frame(str(aboard.get("kind", "")))) if good == "" else Style.good_icon(int(world.goods[good].get("frame", 0))), spot)
	else:
		# FUN_000b40d0: a fleet of another nation reads "fremde Flotte".
		text(panel, "Foreign fleet", Rect2(at + Harbor.TASK_FIELD.position, Harbor.TASK_FIELD.size), HORIZONTAL_ALIGNMENT_CENTER, 1)
	var gauges := rows(world, fleet)
	for index in gauges.size() if own else gauges.size() - 1:
		var row: Array = gauges[index]
		var y: float = Harbor.GAUGE_ROWS[index]
		text(panel, str(row[0]), Rect2(at + Vector2(Harbor.GAUGE_X, y - 2), Vector2(Harbor.GAUGE_WIDTH + 20, 18)), HORIZONTAL_ALIGNMENT_LEFT)
		gauge(panel, at + Vector2(Harbor.GAUGE_X + 1, y + 19), clampi(roundi(float(row[1]) * Harbor.GAUGE_WIDTH), 0, int(Harbor.GAUGE_WIDTH)), row[2])


## The battle's ship board (seen on the real game, 2026-11-09): GSECT frame 0 with its own column
## arrows, the hull on the plank, the stores, crew, shot and guns 2, 3, 3 and 2 digits wide in the
## plain face, the two cargo slots without their side arrows, and the five gauges of the one ship.
const SHIP_DIGITS := {"provisions": 2, "crew": 3, "shot": 3, "guns": 2}


static func fill_ship(panel: Control, world: World, ship: Dictionary, at: Vector2, plank: String) -> void:
	picture(panel, Style.art("res://assets/map/fleet_hold_own.png"), at)
	text(panel, plank, Rect2(at + Harbor.TASK_FIELD.position, Harbor.TASK_FIELD.size), HORIZONTAL_ALIGNMENT_CENTER, 0)
	var crew := int(ship.get("crew", 0))
	var values := {"provisions": int(ship.get("provisions", 0)) / maxi(1, crew), "crew": crew, "shot": int(ship.get("shot", 0)), "guns": int(ship.get("guns", 0))}
	for column in Harbor.HOLD_COLUMNS:
		var x := float(column[0])
		var field := str(column[1])
		picture(panel, Style.armory_icon(int(Harbor.HOLD_ICONS[field])), at + Vector2(x, Harbor.HOLD_LINE))
		# Seen on the real boards: a figure is red (face 9) at 0 only; the battle's 77 men stayed plain.
		var shown := int(values[field])
		text(panel, str(shown).pad_zeros(int(SHIP_DIGITS[field])), Rect2(at + Vector2(x - 2, Harbor.HOLD_LINE - 16), Vector2(28, 16)), HORIZONTAL_ALIGNMENT_CENTER, 9 if shown <= 0 else Harbor.HOLD_VALUE_FONT)
	var fleet := {"id": "", "ships": [ship], "port_id": ""}
	var loaded: Array = []
	for good_id in world.goods.keys():
		var amount := world.cargo_amount(fleet, str(good_id))
		if amount > 0:
			loaded.append([str(good_id), amount])
	for slot in 2:
		var spot := at + Harbor.GOODS_ORIGIN + Vector2(Harbor.GOODS_STEP * slot, 0)
		text(panel, str(loaded[slot][1] if slot < loaded.size() else 0).pad_zeros(2), Rect2(spot - Vector2(0, 16), Vector2(24, 16)), HORIZONTAL_ALIGNMENT_CENTER, Harbor.HOLD_VALUE_FONT)
		if slot < loaded.size():
			picture(panel, Style.good_icon(int(world.goods[str(loaded[slot][0])].get("frame", 0))), spot)
	var gauges := rows(world, fleet)
	for index in gauges.size():
		var row: Array = gauges[index]
		var y: float = Harbor.GAUGE_ROWS[index]
		text(panel, str(row[0]), Rect2(at + Vector2(Harbor.GAUGE_X, y - 2), Vector2(Harbor.GAUGE_WIDTH + 20, 18)), HORIZONTAL_ALIGNMENT_LEFT)
		gauge(panel, at + Vector2(Harbor.GAUGE_X + 1, y + 19), clampi(roundi(float(row[1]) * Harbor.GAUGE_WIDTH), 0, int(Harbor.GAUGE_WIDTH)), row[2])


## FUN_000b48f0 with nothing to change: the fort board on the chart and before a battle, its
## arrows greyed, as on the real ones.
static func fort(parent: Control, world: World, port: Dictionary, at: Vector2) -> void:
	var frame := Vector2i(17, 11)
	var art := TextureRect.new()
	art.texture = Style.art("res://assets/battle/fort_hold.png")
	art.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	art.position = at
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(art)
	var level := int(port.get("fort_level", 0))
	var damage := int(port.get("fort_damage", 0))
	var repairing := bool(port.get("fort_repairing", false))
	text(parent, GameText.text("MAIN", "Ausbaustufe"), Rect2(at + Vector2(15, 3), Vector2(90, 18)), HORIZONTAL_ALIGNMENT_LEFT)
	text(parent, str(level), Rect2(at + Vector2(90, 3), Vector2(36, 18)), HORIZONTAL_ALIGNMENT_RIGHT)
	text(parent, "+%d" % (int(port.get("fort_ordered", level)) - level), Rect2(at + Vector2(138, 3), Vector2(40, 18)))
	text(parent, Balance.coin(Balance.fort_expand_price(int(port.get("price_byte", 0)), world.price_word)), Rect2(at + Vector2(120, 29), Vector2(70, 18)), HORIZONTAL_ALIGNMENT_RIGHT)
	# FUN_000b5e30: under the price a month for each place ordered, or [Ausbaustop] while a damaged
	# fort is not being repaired, since nothing is built then.
	var waiting := int(port.get("fort_ordered", level)) - level
	if waiting > 0:
		var stopped := int(port.get("fort_damage", 0)) > 0 and Planner.fort_counts(port) and not bool(port.get("fort_repairing", false))
		var line := GameText.text("MAIN", "Ausbaustop") if stopped else "%d %s" % [waiting, GameText.text("MAIN", "Monat" if waiting == 1 else "Monate")]
		text(parent, line, Rect2(at + Vector2(136, 46), Vector2(90, 18)), HORIZONTAL_ALIGNMENT_LEFT)
	# GICONS sailors 0, the shot pile 6 + gun type, the cannon with its dots 2 + gun type.
	var gun_type := int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE))
	for column in [[38, "fort_garrison", 0], [68, "fort_shot", 6 + gun_type], [99, "fort_cannons", 2 + gun_type]]:
		text(parent, str(int(port.get(column[1], 0))), Rect2(at + Vector2(int(column[0]) - 15, 78), Vector2(30, 18)))
		picture(parent, Style.armory_icon(int(column[2])), at + Vector2(int(column[0]) - 12, 93))
	for column in [38, 68, 99]:
		Style.engrave(picture(parent, Style.sheet_region("res://assets/ui/arrows.png", 2, frame, 4), at + Vector2(column - 8, 71)))
		Style.engrave(picture(parent, Style.sheet_region("res://assets/ui/arrows.png", 3, frame, 4), at + Vector2(column - 8, 121)))
	for y in [5, 100]:
		Style.engrave(picture(parent, Style.sheet_region("res://assets/ui/arrows.png", 2, frame, 4), at + Vector2(186, y)))
		Style.engrave(picture(parent, Style.sheet_region("res://assets/ui/arrows.png", 3, frame, 4), at + Vector2(186, y + 11)))
	# The bar in the art, x 17..124 on rows 155..158, is full and green: the real board runs red
	# by the damage over the empty gauge.
	var hurt := roundi(108.0 * clampf(damage / 100.0, 0.0, 1.0))
	for line in 4:
		for part in [[Harbor.GAUGE_HURT[line], 16, hurt], [Harbor.GAUGE_EMPTY[line], 16 + hurt, 110 - hurt]]:
			var bar := ColorRect.new()
			bar.color = part[0]
			bar.position = at + Vector2(int(part[1]), 155 + line)
			bar.size = Vector2(int(part[2]), 1)
			bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
			parent.add_child(bar)
	text(parent, GameText.text("MAIN", "Reparatur"), Rect2(at + Vector2(136, 74), Vector2(90, 18)), HORIZONTAL_ALIGNMENT_LEFT)
	text(parent, GameText.text("MAIN", "ja" if repairing else "nein"), Rect2(at + Vector2(142, 98), Vector2(40, 18)))
	# Seen on the real game: nothing stands there on an undamaged fort.
	if damage > 0:
		text(parent, Balance.coin(Planner.repair_price(world, port, 100)), Rect2(at + Vector2(136, 124), Vector2(90, 18)), HORIZONTAL_ALIGNMENT_LEFT)
	if repairing:
		var months := Planner.repair_months(port)
		text(parent, "%d %s" % [months, GameText.text("MAIN", "Monat" if months == 1 else "Monate")], Rect2(at + Vector2(136, 141), Vector2(90, 18)), HORIZONTAL_ALIGNMENT_LEFT)
	text(parent, GameText.text("MAIN", "Schaeden"), Rect2(at + Vector2(16, 132), Vector2(70, 18)), HORIZONTAL_ALIGNMENT_LEFT)
	text(parent, "%d%%" % damage, Rect2(at + Vector2(90, 132), Vector2(36, 18)), HORIZONTAL_ALIGNMENT_RIGHT)


## FUN_000af470 and FUN_000af860: font 9, the red, for men too few to sail, and for stores that
## do not last (Balance.stores_last: none, or under chop(TimeFact x 4) weeks, 1.3's 0x14b70), or
## fewer weeks than the route needs at the fleet's speed (FUN_0010bfa0). A fleet with no men is
## not short of food.
static func hold_font(world: World, fleet: Dictionary, field: String, totals: Dictionary) -> int:
	var short := false
	if field == "crew":
		short = not (fleet.get("ships", []) as Array).all(func(ship: Dictionary) -> bool: return world.ship_well_manned(ship))
	elif field == "shot":
		# FUN_000d4650: fewer shot than cannons.
		short = int(totals["shot"]) < int(totals["guns"])
	elif field == "provisions":
		var food := int(totals["provisions"])
		var men := int(totals["crew"])
		short = not Balance.stores_last(food, men)
		var speed := int(world.fleet_speed(fleet)) if not (fleet.get("ships", []) as Array).is_empty() else 0
		if not short and men >= 1 and speed >= 1:
			short = food / men < world.route_ticks(fleet) / speed
	return 9 if short else Harbor.HOLD_VALUE_FONT


static func picture(parent: Control, texture: Texture2D, at: Vector2) -> TextureRect:
	var art := TextureRect.new()
	art.texture = texture
	art.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	art.position = at
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(art)
	return art


static func text(parent: Control, line: String, rect: Rect2, align := HORIZONTAL_ALIGNMENT_CENTER, font := 0) -> Label:
	var label := Label.new()
	label.text = line
	label.position = rect.position
	label.size = rect.size
	label.horizontal_alignment = align
	label.clip_text = true
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(label, font)
	parent.add_child(label)
	return label


static func gauge(parent: Control, at: Vector2, fill_width: int, colors: Array) -> void:
	for line in 4:
		var empty := ColorRect.new()
		empty.color = Harbor.GAUGE_EMPTY[line]
		# The art's gauge is green and two pixels wider than the bar.
		empty.position = at + Vector2(-1, line)
		empty.size = Vector2(Harbor.GAUGE_WIDTH + 2, 1)
		empty.mouse_filter = Control.MOUSE_FILTER_IGNORE
		parent.add_child(empty)
		if fill_width <= 0:
			continue
		var full := ColorRect.new()
		full.color = colors[line]
		full.position = at + Vector2(0, line)
		full.size = Vector2(fill_width, 1)
		full.mouse_filter = Control.MOUSE_FILTER_IGNORE
		parent.add_child(full)

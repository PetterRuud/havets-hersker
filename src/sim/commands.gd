class_name Commands
extends RefCounted

## Ordered mutations. Views enqueue these; only World.apply changes the state.

## A fleet's or a ship's name: 15 letters (1.3 0x6f570, ECX 0xf at 0x6f7bf and 0x6f87d).
const NAME_MAX := 15

## The inner classes by name, for commands that travel over the network (notes/multiplayer.md).
static var _kinds: Dictionary = {}


static func kinds() -> Dictionary:
	if _kinds.is_empty():
		var map: Dictionary = (load("res://src/sim/commands.gd") as GDScript).get_script_constant_map()
		for name in map.keys():
			if map[name] is GDScript:
				_kinds[name] = map[name]
	return _kinds


## A command as plain data: its class name and its fields. RPCs carry no Objects.
static func to_wire(command: Object) -> Dictionary:
	var kind := ""
	var map := kinds()
	for name in map.keys():
		if command.get_script() == map[name]:
			kind = str(name)
			break
	var fields := {}
	for property in command.get_property_list():
		if int(property["usage"]) & PROPERTY_USAGE_SCRIPT_VARIABLE:
			fields[property["name"]] = command.get(property["name"])
	return {"kind": kind, "fields": fields}


## The command back from plain data, or null when the kind is unknown or a field is not the
## command's own or not of its type: what arrives from a peer is not trusted.
static func from_wire(data: Variant) -> Object:
	if not data is Dictionary or not (data as Dictionary).get("kind", null) is String or not (data as Dictionary).get("fields", null) is Dictionary:
		return null
	var map := kinds()
	if not map.has(data["kind"]):
		return null
	var command: Object = (map[data["kind"]] as GDScript).new()
	var own := {}
	for property in command.get_property_list():
		if int(property["usage"]) & PROPERTY_USAGE_SCRIPT_VARIABLE:
			own[property["name"]] = int(property["type"])
	for key in (data["fields"] as Dictionary).keys():
		var value: Variant = data["fields"][key]
		if not own.has(key):
			return null
		var want: int = own[key]
		if want != TYPE_NIL and typeof(value) != want:
			# A whole number may arrive where a float is kept.
			if want == TYPE_FLOAT and typeof(value) == TYPE_INT:
				value = float(value)
			else:
				return null
		command.set(key, value)
	return command


## What a host does with a command from a peer: rebuilt from plain data and applied to its own
## world, which each command checks against. "" when it was applied, else the refusal to send back.
static func apply_wire(world: World, data: Variant) -> String:
	var command := from_wire(data)
	if command == null:
		return GameText.ui("That command is not known.")
	# A battle's command names its side, which only the battle's judge sets (BattleHost.order).
	if command is BattleOrder or command is BattleAuto or command is BattleTruce or command is BattleGuard:
		return GameText.ui("That order cannot be given.")
	return str(command.apply(world))


## The kontor opens (1.3 0x1176b0): a new visit, its prices fixed now and its ledger empty
## (World.open_kontor). The fort's kontor has no fleet.
class OpenKontor:
	extends RefCounted
	var port_id: String
	var fleet_id: String

	func _init(p_port: String = "", p_fleet: String = "") -> void:
		port_id = p_port
		fleet_id = p_fleet

	func apply(world: World) -> String:
		if world.port_by_id(port_id).is_empty():
			return GameText.ui("Unknown port.")
		if fleet_id != "" and str(world.fleet_by_id(fleet_id).get("port_id", "")) != port_id:
			return GameText.ui("No ship of yours is in this port.")
		world.open_kontor(port_id, fleet_id)
		return ""


## 1.3's fleet holder (vtable 0x1741d8): with no ship marked, a goods put (0x11bdf0) or take
## (0x11be50) that moved anything pools the fleet's goods and deals them again (0xebb70,
## FleetAI.share_cargo). A marked ship's holder (0x118410) puts and takes in place (#57).
static func _share_goods(world: World, fleet: Dictionary, ship: int) -> void:
	if ship < 0:
		FleetAI.share_cargo(world, fleet)


class BuyGood:
	extends RefCounted
	var fleet_id: String
	var port_id: String
	var good_id: String
	var amount: int
	## Whose kontor: the town, the player's own, or a trade partner's (handbook 6.4).
	var seller: String
	## The kontor's marked ship, or -1 for the fleet.
	var ship := -1

	func _init(p_fleet: String = "", p_port: String = "", p_good: String = "", p_amount: int = 0, p_seller: String = "neutral") -> void:
		fleet_id = p_fleet
		port_id = p_port
		good_id = p_good
		amount = p_amount
		seller = p_seller

	func apply(world: World) -> String:
		if amount <= 0:
			return GameText.ui("Choose how much to buy.")
		var port: Dictionary = world.port_by_id(port_id)
		if port.is_empty():
			return GameText.ui("Unknown port.")
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or str(fleet.get("port_id", "")) != port_id:
			return GameText.ui("No ship of yours is in this port.")
		if good_id not in port["produces"]:
			return GameText.ui("This market does not sell that good.")
		if seller not in ["neutral", "player"] and not Diplomacy.has(world, "player", "trade", seller):
			return GameText.ui("We have no trade treaty with them.")
		var stock := world.stock(port, seller, good_id)
		if amount > stock:
			return GameText.ui("The warehouse does not hold that much.")
		var hold := world.ship_view(fleet, ship)
		# The holder's can-put (0x11bd40): a ship takes a good in its cell for it or a free one.
		if amount > world.goods_room(hold, good_id):
			return GameText.ui("The hold has no room for that.")
		# The visit's price (0x396828), set by the world when the kontor opened.
		var price := world.visit_price(port_id, fleet_id, good_id, seller)
		var cost := price * amount
		if cost > world.gold:
			return GameText.ui("You do not have enough capital to buy these goods.")
		# A visit not yet open here opens now, before the stock moves, at the price just asked.
		var visit := world.visit_for(port_id, fleet_id)
		world.pay("goods", cost)
		world.log_trade("bought", good_id + "|" + seller, amount, cost)
		world.pay_seller(seller, cost)
		world.set_stock(port, seller, good_id, stock - amount)
		world.add_cargo(hold, good_id, amount)
		Commands._share_goods(world, fleet, ship)
		# 1.3 0x1176b0's ledger (0x396858): unless the seller is the buyer, the amount is noted
		# for the visit, so that only this visit's purchase goes back.
		if seller != "player":
			World.ledger_add(visit["bought"], "%s|%s" % [seller, good_id], amount, cost)
		return ""


## Undoes a purchase made in this visit to the kontor: the goods go back into the
## warehouse at the price they were bought for (handbook 6.4, "rückgängig"). Into the player's
## own kontor (seller "player") it stores them, with no price and no limit but the hold.
class ReturnGood:
	extends RefCounted
	var fleet_id: String
	var port_id: String
	var good_id: String
	var amount: int
	var seller: String
	var ship := -1

	func _init(p_fleet: String = "", p_port: String = "", p_good: String = "", p_amount: int = 0, p_seller: String = "neutral") -> void:
		fleet_id = p_fleet
		port_id = p_port
		good_id = p_good
		amount = p_amount
		seller = p_seller

	func apply(world: World) -> String:
		var port: Dictionary = world.port_by_id(port_id)
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if port.is_empty() or fleet.is_empty():
			return GameText.ui("No ship of yours is in this port.")
		if str(fleet.get("port_id", "")) != port_id:
			return GameText.ui("No ship of yours is in this port.")
		# FUN_00077800: for another seller the amount is held to the visit's ledger, and the
		# goods go back at what they cost.
		var price := 0
		var key := "%s|%s" % [seller, good_id]
		if seller != "player":
			var held: Array = (world.visit_here(port_id, fleet_id).get("bought", {}) as Dictionary).get(key, [0, 0])
			if amount > int(held[0]):
				return GameText.ui("That much was not bought on this visit.")
			price = World.ledger_unit(int(held[0]), int(held[1]), false)
		var hold := world.ship_view(fleet, ship)
		if amount <= 0 or amount > world.cargo_amount(hold, good_id):
			return GameText.ui("That much is not in the hold.")
		# FUN_00077800: a stock holds only the port's two products, up to 999 (FUN_000d1500).
		if good_id not in (port.get("produces", []) as Array).slice(0, 2):
			return GameText.ui("This kontor keeps only the port's own goods.")
		if world.stock(port, seller, good_id) + amount > Balance.STOCK_MAX:
			return GameText.ui("The kontor has no room for that.")
		world.remove_cargo(hold, good_id, amount)
		Commands._share_goods(world, fleet, ship)
		world.pay("goods", -price * amount)
		world.log_trade("bought", good_id + "|" + seller, -amount, -price * amount)
		world.pay_seller(seller, -price * amount)
		world.set_stock(port, seller, good_id, world.stock(port, seller, good_id) + amount)
		if seller != "player":
			World.ledger_take(world.visit_here(port_id, fleet_id)["bought"], key, amount, false)
		return ""


## Undoes a sale made in this visit: the goods come back aboard at what the sale paid, the
## visit's ledger (World.kontor_visit) holding the amount and the price.
class BuyBack:
	extends RefCounted
	var fleet_id: String
	var port_id: String
	var good_id: String
	var amount: int

	func _init(p_fleet: String = "", p_port: String = "", p_good: String = "", p_amount: int = 0) -> void:
		fleet_id = p_fleet
		port_id = p_port
		good_id = p_good
		amount = p_amount

	func apply(world: World) -> String:
		var port: Dictionary = world.port_by_id(port_id)
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if port.is_empty() or fleet.is_empty() or str(fleet.get("port_id", "")) != port_id:
			return GameText.ui("No ship of yours is in this port.")
		var held: Array = (world.visit_here(port_id, fleet_id).get("sold", {}) as Dictionary).get(good_id, [0, 0])
		if amount <= 0 or amount > int(held[0]):
			return GameText.ui("That much was not sold on this visit.")
		if amount > world.goods_room(fleet, good_id):
			return GameText.ui("The hold has no room for that.")
		var price := World.ledger_unit(int(held[0]), int(held[1]), true)
		if price * amount > world.gold:
			return GameText.ui("Not enough gold.")
		world.earn("goods_sale", -price * amount)
		world.log_trade("sold", good_id + "|" + str(port.get("owner", "neutral")), -amount, -price * amount)
		world.add_cargo(fleet, good_id, amount)
		Commands._share_goods(world, fleet, -1)
		World.ledger_take(world.visit_here(port_id, fleet_id)["sold"], good_id, amount, true)
		return ""


## The kontor's armory row (Zeughaus): provisions, crew, shot and cannons bought onto the
## fleet's ships, first ship first, or a negative amount handed back from the last ship,
## through FitShip and its prices, pools and hold. moved says how much went. For the whole
## fleet the original then deals the stock out again (1.3 0x118fd0 adds and 0x1190a0 takes,
## kinds 1 stores, 2 crew, 3 shot, through 0x11bb00..0x11bd2d: ship by ship, then the deal with
## an empty pool, read 2026-12-18); what no ship takes back is paid back and returned.
class ArmoryTrade:
	extends RefCounted
	var fleet_id: String
	var field: String
	var amount: int
	var moved := 0
	## The kontor's chosen ship, or -1 for the whole fleet.
	var ship_index := -1

	func _init(p_fleet: String = "", p_field: String = "", p_amount: int = 0, p_ship: int = -1) -> void:
		fleet_id = p_fleet
		field = p_field
		amount = p_amount
		ship_index = p_ship

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty():
			return GameText.ui("No ship of yours is in this port.")
		var ships: Array = fleet["ships"]
		var order: Array = range(ships.size()) if amount > 0 else range(ships.size() - 1, -1, -1)
		if ship_index >= 0 and ship_index < ships.size():
			order = [ship_index]
		# Seen on the real game: an arrow moves a week's food, so for every ship its own crew's.
		if field == "provisions":
			var errors := ""
			var any := false
			var manned: Array = order.filter(func(index: int) -> bool: return int(ships[index].get("crew", 0)) > 0)
			for index in (manned if not manned.is_empty() else order.slice(0, 1)):
				var before_food := int(ships[index].get("provisions", 0))
				var refused := str(FitShip.new(fleet_id, index, field, amount).apply(world))
				any = any or int(ships[index].get("provisions", 0)) != before_food
				errors = refused if refused != "" else errors
			moved = absi(amount) if any else 0
			if any:
				_redeal(world, fleet)
			return "" if any else (errors if errors != "" else "Nothing to move.")
		var left := absi(amount)
		var last := ""
		for index in order:
			var step := left
			while step > 0 and left > 0:
				var ship: Dictionary = ships[index]
				var before := int(ship.get(field, 0))
				var err := str(FitShip.new(fleet_id, index, field, step if amount > 0 else -step).apply(world))
				var changed := absi(int(ship.get(field, 0)) - before)
				if err == "" and changed > 0:
					left -= changed
					step = left
				else:
					last = err
					step >>= 1
			if left <= 0:
				break
		moved = absi(amount) - left
		if moved == 0:
			return last if last != "" else "Nothing to move."
		_redeal(world, fleet)
		return ""

	func _redeal(world: World, fleet: Dictionary) -> void:
		if ship_index >= 0 or field not in ["provisions", "crew", "shot"]:
			return
		var lost := FleetAI.spread(world, fleet["ships"], field)
		if lost <= 0:
			return
		var price: int = {"provisions": Balance.PROVISION_PRICE, "crew": Balance.SAILOR_PRICE, "shot": Balance.SHOT_PRICE}[field]
		world.pay("first_wages" if field == "crew" else "equipment", -lost * price)
		var port := world.port_by_id(str(fleet.get("port_id", "")))
		var pool_key: String = {"provisions": "provision_pool", "crew": "sailors"}.get(field, "")
		if pool_key != "" and port.has(pool_key):
			port[pool_key] = int(port[pool_key]) + lost


## Moves a mission object from the kontor onto the fleet. FUN_00088720.
class PutBackMission:
	extends RefCounted
	var fleet_id: String

	func _init(p_fleet: String = "") -> void:
		fleet_id = p_fleet

	func apply(world: World) -> String:
		return world.missions.put_back(world, fleet_id)


class PickUpMission:
	extends RefCounted
	var fleet_id: String
	var ship_index: int

	func _init(p_fleet: String = "", p_ship := -1) -> void:
		fleet_id = p_fleet
		ship_index = p_ship

	func apply(world: World) -> String:
		return world.missions.pick_up(world, fleet_id, ship_index)


class SellGood:
	extends RefCounted
	var ship := -1
	var fleet_id: String
	var port_id: String
	var good_id: String
	var amount: int

	func _init(p_fleet: String = "", p_port: String = "", p_good: String = "", p_amount: int = 0) -> void:
		fleet_id = p_fleet
		port_id = p_port
		good_id = p_good
		amount = p_amount

	func apply(world: World) -> String:
		if amount <= 0:
			return GameText.ui("Choose how much to sell.")
		var port: Dictionary = world.port_by_id(port_id)
		if port.is_empty():
			return GameText.ui("Unknown port.")
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or str(fleet.get("port_id", "")) != port_id:
			return GameText.ui("No ship of yours is in this port.")
		var hold := world.ship_view(fleet, ship)
		var held := world.cargo_amount(hold, good_id)
		if amount > held:
			return GameText.ui("That much is not in the hold.")
		var price := world.unit_sell_price(port, good_id)
		# FUN_001145a0 gives the port's own products no price.
		if price <= 0:
			return GameText.ui("This market does not buy that good.")
		var visit := world.visit_for(port_id, fleet_id)
		world.remove_cargo(hold, good_id, amount)
		Commands._share_goods(world, fleet, ship)
		world.earn("goods_sale", price * amount)
		world.log_trade("sold", good_id + "|" + str(port.get("owner", "neutral")), amount, price * amount)
		# Noted for the visit, so the back arrow can buy it back (BuyBack).
		World.ledger_add(visit["sold"], good_id, amount, price * amount)
		return ""


## The kontor's Market takes chests (1.3 0x1171c0 for item 0x14 of kind 1, 0x117344..0x117425):
## the cell of the marked ship, or of the fleet's first that holds one, goes into the Market's slot,
## and count x 10000 is paid and booked as [Einnahmen Schatz]. The Market's take refuses item 0x14
## (0x1175d1), so the sale cannot be undone; the chests stand in the Market's cell for the visit.
## The Market's can-put (0x117050) also takes an object of another kind whose nation (+2) is not the
## kontor's (+0xc7): another seat's, such as a capture's object on its prey. Its put returns 1 at
## 0x117445 having kept and paid nothing, so that object is gone (issue #55).
class SellChests:
	extends RefCounted
	var fleet_id: String
	var port_id: String
	var ship := -1

	func _init(p_fleet: String = "", p_port: String = "", p_ship := -1) -> void:
		fleet_id = p_fleet
		port_id = p_port
		ship = p_ship

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if world.port_by_id(port_id).is_empty() or fleet.is_empty() or str(fleet.get("port_id", "")) != port_id:
			return GameText.ui("No ship of yours is in this port.")
		if not Missions.market_takes(Missions.shown_object(fleet, ship)):
			return GameText.ui("That much is not in the hold.")
		var visit := world.visit_for(port_id, fleet_id)
		var cell := Missions.take_object(fleet, ship)
		if str(cell["kind"]) != "schatz":
			return ""
		var count := int(cell["count"])
		# The slot +0x64 is written over by each put (0x11735f..0x117383).
		visit["object_sold"] = cell
		world.earn_treasure(count * Balance.CHEST_WORTH)
		return ""


class SailToPort:
	extends RefCounted
	var fleet_id: String
	var dest_id: String

	func _init(p_fleet: String = "", p_dest: String = "") -> void:
		fleet_id = p_fleet
		dest_id = p_dest

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty():
			return GameText.ui("Unknown fleet.")
		if str(fleet.get("port_id", "")) == "":
			return GameText.ui("That fleet is already at sea.")
		if str(fleet.get("port_id", "")) == dest_id:
			return GameText.ui("The fleet is already in that port.")
		# Seen on the real game: a hull without its crew takes a route but never leaves the port.
		if world.unmanned(fleet):
			return ""
		var lane: Dictionary = world.lane_between(str(fleet["port_id"]), dest_id)
		if lane.is_empty():
			return GameText.ui("No sea lane runs that way.")
		fleet["dest_id"] = dest_id
		FleetAI.mark_leaving(fleet)
		# 1.3 0xf4e6d: a course set by hand leaves the fleet bound to no port (+0x254).
		fleet.erase("sell_id")
		fleet.erase("mark_id")
		fleet["lane"] = (lane["points"] as Array).duplicate(true)
		fleet["wind"] = float(lane["wind"])
		fleet["segment"] = 0
		fleet["segment_progress"] = 0.0
		fleet["port_id"] = ""
		return ""


class PlanCourse:
	extends RefCounted
	var fleet_id: String
	var points: Array
	var dest_id: String
	var wind: float

	var fixed: bool

	func _init(p_fleet: String = "", p_points: Array = [], p_dest: String = "", p_wind: float = 1.0, p_fixed: bool = true) -> void:
		fleet_id = p_fleet
		points = p_points
		dest_id = p_dest
		wind = p_wind
		fixed = p_fixed

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty():
			return GameText.ui("Unknown fleet.")
		if points.size() < 2:
			return GameText.ui("That course is too short.")
		# 0xf6c59: RouteSetzen is off for a lone escort ship in port (0x9c0a0).
		if Missions.lone_escort(fleet):
			return GameText.ui("The escort ship cannot sail alone from port.")
		if dest_id != "" and dest_id == str(fleet.get("port_id", "")):
			return GameText.ui("The fleet is already in that port.")
		var anchors: Array = []
		for point in points:
			anchors.append(point)
		var sailed := world.follow_water(anchors)
		var course: Array = sailed["points"]
		if course.size() < 2:
			return GameText.ui("The sea does not reach that far.")
		var used_wind := wind
		if float(sailed["wind"]) >= 0.0:
			used_wind = float(sailed["wind"])
		fleet["order"] = {
			"points": course,
			"anchors": anchors,
			"dest_id": dest_id,
			"wind": used_wind,
			"fixed": fixed,
		}
		return ""


class ClearCourse:
	extends RefCounted
	var fleet_id: String

	func _init(p_fleet: String = "") -> void:
		fleet_id = p_fleet

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty():
			return GameText.ui("Unknown fleet.")
		fleet["order"] = {}
		return ""


## FUN_000a3210, Ankern: the route is cleared and the fleet stops where it is.
## The order plank of a fleet (FlottenAuftrag). A new order starts afresh, without the old one's
## patrol post or target.
class SetFleetTask:
	extends RefCounted
	var fleet_id: String
	var delta: int
	var count: int

	func _init(p_fleet: String = "", p_delta: int = 0, p_count: int = 1) -> void:
		fleet_id = p_fleet
		delta = p_delta
		count = p_count

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or count < 1:
			return GameText.ui("Unknown fleet.")
		# 0x23ca6 and 0x23dbf: the arrows are off for a lone escort ship in port (0x9c0a0).
		if Missions.lone_escort(fleet):
			return "Nothing to change."
		fleet["task"] = clampi(int(fleet.get("task", 0)) + delta, 0, count - 1)
		# Handbook 2, 4.3: pirates can be sent out only from the middle level on.
		if int(fleet["task"]) == FleetAI.ORDER_PIRACY and not FleetAI.pirates_active(world):
			fleet["task"] = int(fleet["task"]) + delta
		for key in ["patrol_at", "patrol_seen", "declined", "waiting", "sell_id", "mark_id"]:
			fleet.erase(key)
		return ""


## Puts a route on a fleet, or takes it off with an empty one.
class SetRoute:
	extends RefCounted
	var fleet_id: String
	var order: Dictionary

	func _init(p_fleet: String = "", p_order: Dictionary = {}) -> void:
		fleet_id = p_fleet
		order = p_order

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty():
			return GameText.ui("Unknown fleet.")
		fleet["order"] = order
		return ""


class DropAnchor:
	extends RefCounted
	var fleet_id: String

	func _init(p_fleet: String = "") -> void:
		fleet_id = p_fleet

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty():
			return GameText.ui("Unknown fleet.")
		var at := world.fleet_position(fleet)
		fleet["order"] = {}
		if str(fleet.get("port_id", "")) == "":
			fleet["anchor"] = at
			fleet["lane"] = []
			fleet["segment"] = 0
			fleet["segment_progress"] = 0.0
			fleet["dest_id"] = ""
		return ""


## 0xa3210 near a harbor: the fleet stops and goes in where it lies, with no route to sail. The
## port's rules are the arrival's: closed, full or a fee too high leave it outside with the news.
class EnterHarbor:
	extends RefCounted
	var fleet_id: String
	var port_id: String

	func _init(p_fleet: String = "", p_port: String = "") -> void:
		fleet_id = p_fleet
		port_id = p_port

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or world.port_by_id(port_id).is_empty():
			return GameText.ui("Unknown fleet.")
		# Only the harbor on the fleet's own point, at sea (World.port_near_fleet, 1.3 0xf4de0).
		if world.port_near_fleet(fleet) != port_id:
			return GameText.ui("The fleet is not at that harbor.")
		fleet["order"] = {}
		fleet["anchor"] = world.fleet_position(fleet)
		fleet["lane"] = []
		fleet["dest_id"] = port_id
		world.arrive_now(fleet, true)
		return ""


class OrderHull:
	extends RefCounted
	var port_id: String
	var ship_type: String

	func _init(p_port: String = "", p_type: String = "") -> void:
		port_id = p_port
		ship_type = p_type

	## 1.3 0xc8ed0, the yard board's row: orders the hull or cancels its order
	## (World.toggle_hull_order), only in the nation's own port.
	func apply(world: World) -> String:
		if str(world.port_by_id(port_id).get("owner", "")) != "player":
			return GameText.ui("That yard is not yours.")
		return world.toggle_hull_order(port_id, ship_type)


class BuyShip:
	extends RefCounted
	var fleet_id: String
	var port_id: String
	var ship_type: String

	func _init(p_fleet: String = "", p_port: String = "", p_type: String = "") -> void:
		fleet_id = p_fleet
		port_id = p_port
		ship_type = p_type

	func apply(world: World) -> String:
		if not world.hull_ready(port_id, ship_type):
			return GameText.ui("That hull is not finished.")
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or str(fleet.get("port_id", "")) != port_id:
			return GameText.ui("Bring a fleet into the port first.")
		if (fleet["ships"] as Array).size() >= 10:
			return "mess12"
		var spec: Dictionary = world.ships.get(ship_type, {})
		if spec.is_empty():
			return GameText.ui("Unknown ship.")
		var price := world.hull_price(ship_type, port_id)
		if price > world.gold:
			return "mess11"
		world.pay("ships", price)
		world.log_trade("ships_bought", ship_type, 1, price)
		var bought := {"type": ship_type, "cargo": {}}
		world.name_ship(bought, "player")
		world.prepare_ship(bought)
		# Seen on the real game: a bought hull comes with nobody and nothing aboard.
		bought["crew"] = 0
		bought["provisions"] = 0
		(fleet["ships"] as Array).append(bought)
		world.clear_hull(port_id, ship_type)
		return ""


class FoundFleet:
	extends RefCounted
	var port_id: String
	var ship_type: String

	func _init(p_port: String = "", p_type: String = "") -> void:
		port_id = p_port
		ship_type = p_type

	func apply(world: World) -> String:
		if not world.hull_ready(port_id, ship_type):
			return GameText.ui("That hull is not finished.")
		var port: Dictionary = world.port_by_id(port_id)
		if port.is_empty():
			return GameText.ui("Unknown port.")
		var spec: Dictionary = world.ships.get(ship_type, {})
		if spec.is_empty():
			return GameText.ui("Unknown ship.")
		if world.fleets.size() >= FleetAI.MAX_FLEETS:
			return "mess20"
		var price := world.hull_price(ship_type, port_id)
		if price > world.gold:
			return "mess11"
		var color := "red"
		if not world.fleets.is_empty():
			color = str(world.fleets[0].get("color", "red"))
		var fleet_id := world.next_fleet_id()
		var _number := int(fleet_id.trim_prefix("fleet-"))
		world.pay("ships", price)
		world.log_trade("ships_bought", ship_type, 1, price)
		var bought := {"type": ship_type, "cargo": {}}
		world.name_ship(bought, "player")
		world.prepare_ship(bought)
		# Seen on the real game: a bought hull comes with nobody and nothing aboard.
		bought["crew"] = 0
		bought["provisions"] = 0
		world.clear_hull(port_id, ship_type)
		var named := world.next_fleet_said()
		world.fleets.append({
			"id": fleet_id,
			"name": world.say(named),
			"name_said": named,
			"color": color,
			"port_id": port_id,
			"dest_id": "",
			"lane": [],
			"wind": 1.0,
			"segment": 0,
			"segment_progress": 0.0,
			"order": {},
			"ships": [bought],
		})
		return ""


## FUN_001276f0: a yard in the player's own port, for FUN_000d2390's price. Its five hull bytes
## start empty.
class BuyYard:
	extends RefCounted
	var port_id: String

	func _init(p_port: String = "") -> void:
		port_id = p_port

	func apply(world: World) -> String:
		var port: Dictionary = world.port_by_id(port_id)
		if port.is_empty() or str(port.get("owner", "")) != "player" or bool(port.get("has_shipyard", false)):
			return GameText.ui("No shipyard can be bought here.")
		var price := Planner.yard_price(world, port)
		if price > world.gold:
			return "mess10"
		world.pay("yard", price)
		port["has_shipyard"] = true
		port["yard_work"] = {}
		port.erase("yard_held")
		return ""


class BuildFactory:
	extends RefCounted
	var port_id: String
	var plot_index: int
	var good_id: String

	func _init(p_port: String = "", p_plot: int = -1, p_good: String = "") -> void:
		port_id = p_port
		plot_index = p_plot
		good_id = p_good

	func apply(world: World) -> String:
		var port: Dictionary = world.port_by_id(port_id)
		if port.is_empty():
			return GameText.ui("Unknown port.")
		if good_id not in port["produces"]:
			return GameText.ui("This town does not make that good.")
		var plots: Array = port["plots"]
		if plot_index < 0 or plot_index >= plots.size():
			return GameText.ui("That clearing is not in this town.")
		if str(plots[plot_index]) != "":
			return GameText.ui("That clearing is already built on.")
		var good: Dictionary = world.goods.get(good_id, {})
		if good.is_empty():
			return GameText.ui("Unknown good.")
		var cost := world.build_cost(port_id, good_id)
		if cost > world.gold:
			return "mess17"
		world.pay("production_buy", cost)
		world.log_trade("built", good_id, 1, cost)
		plots[plot_index] = good_id
		var owners: Array = port.get("plot_owners", [])
		if plot_index < owners.size():
			owners[plot_index] = "player"
		var ruins: Array = port.get("plot_ruins", [])
		if plot_index < ruins.size():
			ruins[plot_index] = ""
		return ""


class BurnFactory:
	extends RefCounted
	var port_id: String
	var plot_index: int

	func _init(p_port: String = "", p_plot: int = -1) -> void:
		port_id = p_port
		plot_index = p_plot

	func apply(world: World) -> String:
		var port: Dictionary = world.port_by_id(port_id)
		if port.is_empty():
			return GameText.ui("Unknown port.")
		var plots: Array = port["plots"]
		if plot_index < 0 or plot_index >= plots.size():
			return GameText.ui("That clearing is not in this town.")
		if str(plots[plot_index]) == "":
			return GameText.ui("Nothing stands on that clearing.")
		if not world.may_burn(port, plot_index):
			return GameText.ui("Only the site's owner or the owner of the port can burn a factory.")
		var ruins: Array = port.get("plot_ruins", [])
		if plot_index < ruins.size():
			ruins[plot_index] = str(plots[plot_index])
		plots[plot_index] = ""
		var owners: Array = port.get("plot_owners", [])
		if plot_index < owners.size():
			# FUN_00081dd0: burning another nation's site is resented.
			var site_owner := str(owners[plot_index])
			if site_owner != "" and site_owner != "player":
				world.resent(site_owner, "player")
			owners[plot_index] = ""
		return ""


class SetTimeScale:
	extends RefCounted
	var paused: bool
	var run_speed: int

	func _init(p_paused: bool = true, p_speed: int = -1) -> void:
		paused = p_paused
		run_speed = p_speed

	func apply(world: World) -> String:
		world.paused = paused
		if run_speed >= 0 and run_speed <= Balance.SLOWEST_SPEED:
			world.run_speed = run_speed
		return ""


class SetHarborFee:
	extends RefCounted
	var port_id: String
	var delta: int

	func _init(p_port: String = "", p_delta: int = 0) -> void:
		port_id = p_port
		delta = p_delta

	func apply(world: World) -> String:
		var port: Dictionary = world.port_by_id(port_id)
		if port.is_empty():
			return GameText.ui("Unknown port.")
		if str(port.get("owner", "")) != "player":
			return ""
		var raw := int(port.get("harbor_fee", 0)) + delta
		var steps := clampi(int(round(float(raw) / Balance.HARBOR_FEE_STEP)), 0, Balance.HARBOR_FEE_STEPS)
		port["harbor_fee"] = steps * Balance.HARBOR_FEE_STEP
		return ""


class SetHarborClosed:
	extends RefCounted
	var port_id: String
	var closed: bool

	func _init(p_port: String = "", p_closed: bool = false) -> void:
		port_id = p_port
		closed = p_closed

	func apply(world: World) -> String:
		var port: Dictionary = world.port_by_id(port_id)
		if port.is_empty():
			return GameText.ui("Unknown port.")
		if str(port.get("owner", "")) != "player":
			return ""
		if closed:
			world.close_port(port)
		else:
			world.open_port(port)
		return ""


class AutoFit:
	extends RefCounted
	var fleet_id: String
	## -1 fits every ship; the ship board's Ausruesten2 fits only its ship.
	var ship_index: int

	func _init(p_fleet: String = "", p_index: int = -1) -> void:
		fleet_id = p_fleet
		ship_index = p_index

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or str(fleet.get("port_id", "")) == "":
			return GameText.ui("Fit the ships out in a harbor.")
		var port := world.port_by_id(str(fleet["port_id"]))
		var fitted: Array = fleet["ships"]
		if ship_index >= 0:
			if ship_index >= fitted.size():
				return GameText.ui("That ship is not in the fleet.")
			fitted = [fitted[ship_index]]
		# FUN_00127160 for a human nation's ship: shot to 25 a cannon (at most 999); crew
		# to cannons x (men per gun + 1) + the minimum, held to 3 x the minimum and then to
		# the minimum + 30, both up to the maximum; provisions to TimeFact x 20 weeks for that crew.
		for ship in fitted:
			if not ship.has("crew"):
				world.prepare_ship(ship)
			var hull := str(ship.get("type", ""))
			var gun_type := int(ship.get("gun_type", 1))
			var guns := int(ship.get("guns", 0))
			var rounds := mini(guns * 25, 999) - int(ship.get("shot", 0))
			while rounds > 0:
				if rounds * Balance.SHOT_PRICE <= world.gold and _fits(ship, 0, 0, rounds):
					world.pay("equipment", rounds * Balance.SHOT_PRICE)
					ship["shot"] = int(ship.get("shot", 0)) + rounds
					break
				rounds -= 1
			var low := Balance.crew_floor(hull)
			var high := Balance.crew_limit(hull, int(ship.get("sail", 0)))
			var want := guns * (Balance.gun_crew(gun_type) + 1) + low
			want = clampi(clampi(want, mini(3 * low, high), high), mini(low + 30, high), high)
			var hire := mini(want - int(ship.get("crew", 0)), int(port.get("sailors", want)))
			while hire > 0:
				if hire * Balance.SAILOR_PRICE <= world.gold and _fits(ship, hire, 0, 0):
					port["sailors"] = int(port.get("sailors", hire)) - hire
					world.pay("first_wages", hire * Balance.SAILOR_PRICE)
					ship["crew"] = int(ship.get("crew", 0)) + hire
					break
				hire -= 1
			# FUN_000d3fe0 gives the whole weeks aboard. 0x127bd2: FUN_00127b60 asks for the weeks
			# short for the crew, at most what the port holds, and takes a week's less at a time
			# while the gold or the hold (FUN_000d4020) will not have it.
			var hands := maxi(1, int(ship.get("crew", 0)))
			var weeks := mini(int(ship.get("provisions", 0)) / hands, 99)
			# 0xea185 in 1.3: TimeFact x 20 weeks, 10 on Østersjøen.
			var target := Balance.timed(FleetAI.STORE_WEEKS)
			if weeks >= target:
				continue
			var food := mini((target - weeks) * hands, int(port.get("provision_pool", (target - weeks) * hands)))
			while food > 0:
				if food * Balance.PROVISION_PRICE <= world.gold and _fits(ship, 0, food, 0):
					port["provision_pool"] = int(port.get("provision_pool", food)) - food
					world.pay("equipment", food * Balance.PROVISION_PRICE)
					ship["provisions"] = int(ship.get("provisions", 0)) + food
					break
				food = food - hands if food > hands else food - 1
		return ""

	## FUN_000d4020 and its fellows: more aboard only while the hold can take it.
	func _fits(ship: Dictionary, men: int, food: int, rounds: int) -> bool:
		var goods := 0
		for amount in (ship.get("cargo", {}) as Dictionary).values():
			goods += int(amount)
		var used := Balance.fitting_tons(int(ship.get("crew", 0)) + men, int(ship.get("provisions", 0)) + food, int(ship.get("guns", 0)), int(ship.get("gun_type", 1)), int(ship.get("shot", 0)) + rounds, goods)
		return used <= Balance.hold_tons(str(ship.get("type", "")), int(ship.get("sail", 0)))


class MountGun:
	extends RefCounted
	var fleet_id: String
	var ship_index: int

	func _init(p_fleet: String = "", p_index: int = 0) -> void:
		fleet_id = p_fleet
		ship_index = p_index

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or str(fleet.get("port_id", "")) == "":
			return GameText.ui("Mount guns in a harbor.")
		var ships: Array = fleet["ships"]
		if ship_index < 0 or ship_index >= ships.size():
			return GameText.ui("That ship is not in the fleet.")
		var ship: Dictionary = ships[ship_index]
		var spec: Dictionary = world.ships.get(str(ship.get("type", "")), {})
		if int(ship.get("guns", 0)) >= int(spec.get("gun_max", 0)):
			return GameText.ui("That ship has no gunport left.")
		var price := Balance.gun_price(int(ship.get("gun_type", 1)))
		if price > world.gold:
			return GameText.ui("Not enough gold.")
		world.pay("equipment", price)
		ship["guns"] = int(ship.get("guns", 0)) + 1
		return ""


class SellShip:
	extends RefCounted
	var fleet_id: String
	var ship_index: int

	func _init(p_fleet: String = "", p_index: int = 0) -> void:
		fleet_id = p_fleet
		ship_index = p_index

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or str(fleet.get("port_id", "")) == "":
			return GameText.ui("Sell the ship in a harbor.")
		var ships: Array = fleet["ships"]
		if ship_index < 0 or ship_index >= ships.size():
			return GameText.ui("That ship is not in the fleet.")
		var ship: Dictionary = ships[ship_index]
		var port := world.port_by_id(str(fleet["port_id"]))
		# FUN_00126f30: the hold goes to the market, then the guns, stores and men are sold off.
		for good_id in (ship.get("cargo", {}) as Dictionary).keys():
			var sale := SellGood.new(fleet_id, str(port.get("id", "")), str(good_id), int(ship["cargo"][good_id]))
			sale.ship = ship_index
			sale.apply(world)
		if ship.has("crew"):
			for field in ["guns", "shot", "provisions", "crew"]:
				FitShip.new(fleet_id, ship_index, field, -int(ship.get(field, 0))).apply(world)
		world.earn("ships_sale", world.ship_sale_price(ship, port))
		world.log_trade("ships_sold", str(ship.get("type", "")), 1, world.ship_sale_price(ship, port))
		# A sound, new hull goes back on the yard's list, when the yard has none of that type.
		var hull := str(ship.get("type", ""))
		if int(ship.get("damage", 0)) < 10 and int(ship.get("leaks", 0)) == 0 and int(ship.get("sail", -1)) == world.tech and bool(port.get("has_shipyard", false)) and not world.hull_ready(str(port.get("id", "")), hull):
			(port["yard_work"] as Dictionary)[hull] = 1
		ships.remove_at(ship_index)
		if ships.is_empty():
			world.fleets.erase(fleet)
		return ""


## 1.3 0x6f830: a ship of the fleet (record +0x23 in use) renamed through the name box; under two
## letters [KurzerName] (0x6f89b, 0x168ab3) and the old name stays (0x146d0 writes it).
class RenameShip:
	extends RefCounted
	var fleet_id: String
	var ship_index: int
	var ship_name: String

	func _init(p_fleet: String = "", p_index: int = -1, p_name: String = "") -> void:
		fleet_id = p_fleet
		ship_index = p_index
		ship_name = p_name

	func apply(world: World) -> String:
		# world.fleets holds the fleets of the nation playing.
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty():
			return GameText.ui("Unknown fleet.")
		var ships: Array = fleet.get("ships", [])
		if ship_index < 0 or ship_index >= ships.size():
			return GameText.ui("Unknown ship.")
		var trimmed := ship_name.strip_edges()
		if trimmed.length() < 2:
			return "KurzerName"
		(ships[ship_index] as Dictionary)["name"] = trimmed.left(NAME_MAX)
		(ships[ship_index] as Dictionary).erase("name_said")
		return ""


class RenameFleet:
	extends RefCounted
	var fleet_id: String
	var fleet_name: String

	func _init(p_fleet: String = "", p_name: String = "") -> void:
		fleet_id = p_fleet
		fleet_name = p_name

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty():
			return GameText.ui("Unknown fleet.")
		# 1.3 0x6f799: the prize fleet (+0x24b) keeps its name.
		if fleet_id == world.prize_fleet_id:
			return GameText.ui("The prize fleet keeps its name.")
		var trimmed := fleet_name.strip_edges()
		# [KurzerName] (0x6f7dd, 0xbb96f): at least two letters.
		if trimmed.length() < 2:
			return "KurzerName"
		# The name box holds 15 letters (0x6f7bf).
		fleet["name"] = trimmed.left(NAME_MAX)
		# The rename (0x6f830) writes the name, not the slot, so the chart's letter key still opens
		# the fleet (World.fleet_letter, 0xc2703).
		var letter := World.fleet_letter(fleet)
		if letter >= 0:
			fleet["letter"] = letter
		# A name the player gave stays as typed in every language.
		fleet.erase("name_said")
		return ""


## The harbor's hold arrows with no ship marked (1.3 0xc7740..0xc7cc1 send them to 0xea930,
## 0xeab00, 0xeacd0, 0xeaf40, 0xeb180 and 0xeb340; 1.0 FUN_00127c90..FUN_001286d0; read
## 2026-12-18). The whole fleet buys and sells through the deals:
## - A rise is held to what the port and the gold allow and dealt over the ships (deal_stock,
##   deal_crew); only what the ships took is paid for and taken from the port's pool. Stores come
##   by the week for the fleet's men (at least one), crew by the man at 25.
## - A cut takes the fleet's whole stock, holds back the amount (stores: the weeks times the men,
##   or 1000 with no men) and deals the rest out again. What held back and what found no ship is
##   sold at the same price, and men and stores go back to the port's pools.
## - A held shot arrow steps by the fleet's shot / 100 times the count, held to 5..100
##   (0xc7b51, 0xc7c5c); the other arrows step by the count.
## A short purse names mess4, mess6 or mess14 as the board does.
class FleetFit:
	extends RefCounted
	var fleet_id: String
	var field: String
	var count: int

	func _init(p_fleet: String = "", p_field: String = "", p_count: int = 0) -> void:
		fleet_id = p_fleet
		field = p_field
		count = p_count

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or str(fleet.get("port_id", "")) == "":
			return GameText.ui("Fit the ship out in a harbor.")
		if count == 0 or field not in ["provisions", "crew", "shot"]:
			return GameText.ui("That is not fitted here.")
		var port := world.port_by_id(str(fleet["port_id"]))
		var ships: Array = fleet["ships"]
		for ship: Dictionary in ships:
			if not ship.has("crew"):
				world.prepare_ship(ship)
		var places: Array = ships.slice(0, FleetAI.SHIPS_PER_FLEET)
		var held := 0
		var men := 0
		for ship: Dictionary in places:
			held += int(ship.get(field, 0))
			men += int(ship.get("crew", 0))
		# 0x15420: the fleet's men, held to 0..9999.
		men = clampi(men, 0, 9999)
		var step := absi(count)
		if field == "shot" and step > 1:
			step = clampi(held / 100 * step, 5, 100)
		var price: int = {"provisions": Balance.PROVISION_PRICE, "crew": Balance.SAILOR_PRICE, "shot": Balance.SHOT_PRICE}[field]
		var pool_key: String = {"provisions": "provision_pool", "crew": "sailors"}.get(field, "")
		var deal := func(amount: int) -> int:
			return FleetAI.deal_crew(world, ships, amount) if field == "crew" else FleetAI.deal_stock(world, ships, field, amount)
		if count > 0:
			var amount := maxi(1, men) * step if field == "provisions" else step
			if pool_key != "" and port.has(pool_key):
				amount = clampi(amount, 0, int(port[pool_key]))
			amount = clampi(amount, 0, world.gold / price)
			if amount <= 0:
				if world.gold < price:
					return str({"provisions": "mess4", "crew": "mess6", "shot": "mess14"}[field])
				return GameText.ui("No sailors for hire here." if field == "crew" else "No provisions for sale here.")
			var taken: int = amount - int(deal.call(amount))
			if taken <= 0:
				return GameText.ui("The hold cannot take that.")
			world.pay("first_wages" if field == "crew" else "equipment", taken * price)
			if pool_key != "" and port.has(pool_key):
				port[pool_key] = int(port[pool_key]) - taken
			return ""
		if held <= 0:
			return GameText.ui("Nothing to move.")
		for ship: Dictionary in places:
			ship[field] = 0
		var sold := clampi(step * (men if men > 0 else 1000) if field == "provisions" else step, 0, held)
		var back := clampi(held - sold, 0, held)
		var lost: int = int(deal.call(back)) if back > 0 else 0
		sold += lost
		if sold > 0:
			world.pay("first_wages" if field == "crew" else "equipment", -sold * price)
			if pool_key != "" and port.has(pool_key):
				port[pool_key] = int(port[pool_key]) + sold
		return ""


class FitShip:
	extends RefCounted
	var fleet_id: String
	var ship_index: int
	var field: String
	var delta: int

	func _init(p_fleet: String = "", p_index: int = 0, p_field: String = "", p_delta: int = 0) -> void:
		fleet_id = p_fleet
		ship_index = p_index
		field = p_field
		delta = p_delta

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or str(fleet.get("port_id", "")) == "":
			return GameText.ui("Fit the ship out in a harbor.")
		var port := world.port_by_id(str(fleet["port_id"]))
		var ships: Array = fleet["ships"]
		if ship_index < 0 or ship_index >= ships.size():
			return GameText.ui("That ship is not in the fleet.")
		var ship: Dictionary = ships[ship_index]
		if not ship.has("crew"):
			world.prepare_ship(ship)
		var hull := str(ship.get("type", ""))
		var sail := int(ship.get("sail", 0))
		var crew := int(ship.get("crew", 0))
		var provisions := int(ship.get("provisions", 0))
		var guns := int(ship.get("guns", 0))
		var gun_type := int(ship.get("gun_type", 1))
		var shot := int(ship.get("shot", 0))
		var cost := 0
		match field:
			"crew":
				var next := clampi(crew + delta, 0, mini(Balance.crew_limit(hull, sail), Balance.OUTFIT_MAX))
				# FUN_00127f70 hires no more than the port's sailors; a dismissed man goes back.
				next = mini(next, crew + int(port.get("sailors", next - crew)))
				if delta > 0 and next == crew and int(port.get("sailors", 1)) <= 0:
					return GameText.ui("No sailors for hire here.")
				cost = (next - crew) * Balance.SAILOR_PRICE
				crew = next
			"guns":
				var next := clampi(guns + delta, 0, Balance.gun_ports(hull, sail))
				cost = (next - guns) * Balance.gun_price(gun_type)
				guns = next
			"gun_type":
				# Kanonengroesse1 (FUN_0004b330): the type steps and wraps within the four. The
				# guns are sold (FUN_001289c0) and FUN_00128840 buys back as many as the gold
				# and the hold allow.
				var next := posmod(gun_type - 1 + signi(delta), 4) + 1
				var refund := guns * Balance.gun_price(gun_type)
				var price := Balance.gun_price(next)
				var loads := 0
				for amount in (ship.get("cargo", {}) as Dictionary).values():
					loads += int(amount)
				var rebuy := guns
				while rebuy > 0 and (rebuy * price > world.gold + refund or Balance.fitting_tons(crew, provisions, rebuy, next, shot, loads) > Balance.hold_tons(hull, sail)):
					rebuy -= 1
				cost = rebuy * price - refund
				guns = rebuy
				gun_type = next
			"shot":
				var next := clampi(shot + delta, 0, Balance.OUTFIT_MAX)
				cost = (next - shot) * Balance.SHOT_PRICE
				shot = next
			"provisions":
				# Seen on the real game: an arrow moves a week's food for the crew. FUN_00127b60 takes
				# it from the port's stock and comes down to what the gold and the hold allow.
				var next := clampi(provisions + delta * maxi(1, crew), 0, Balance.OUTFIT_MAX)
				next = mini(next, provisions + int(port.get("provision_pool", next - provisions)))
				if delta > 0 and next == provisions and int(port.get("provision_pool", 1)) <= 0:
					return GameText.ui("No provisions for sale here.")
				if delta > 0:
					var aboard := 0
					for amount in (ship.get("cargo", {}) as Dictionary).values():
						aboard += int(amount)
					while next > provisions and ((next - provisions) * Balance.PROVISION_PRICE > world.gold or Balance.fitting_tons(crew, next, guns, gun_type, shot, aboard) > Balance.hold_tons(hull, sail)):
						next -= 1
					if next == provisions:
						return "mess4" if world.gold < Balance.PROVISION_PRICE else GameText.ui("The hold cannot take that.")
				cost = (next - provisions) * Balance.PROVISION_PRICE
				provisions = next
			_:
				return GameText.ui("That is not fitted here.")
		if cost > world.gold:
			return str({"crew": "mess6", "provisions": "mess4", "shot": "mess14", "guns": "mess15"}.get(field, "mess15"))
		var goods := 0
		for amount in (ship.get("cargo", {}) as Dictionary).values():
			goods += int(amount)
		var used := Balance.fitting_tons(crew, provisions, guns, gun_type, shot, goods)
		var before := Balance.fitting_tons(int(ship.get("crew", 0)), int(ship.get("provisions", 0)), int(ship.get("guns", 0)), int(ship.get("gun_type", 1)), int(ship.get("shot", 0)), goods)
		# Only what adds weight is refused: selling from a full or overfull hold always goes.
		if used > Balance.hold_tons(hull, sail) and used > before:
			return GameText.ui("The hold cannot take that.")
		world.pay("first_wages" if field == "crew" else "equipment", cost)
		if port.has("sailors"):
			port["sailors"] = int(port["sailors"]) - (crew - int(ship.get("crew", 0)))
		if port.has("provision_pool"):
			port["provision_pool"] = int(port["provision_pool"]) - (provisions - int(ship.get("provisions", 0)))
		ship["crew"] = crew
		ship["provisions"] = provisions
		ship["guns"] = guns
		ship["gun_type"] = gun_type
		ship["shot"] = shot
		return ""


class AdjustFort:
	extends RefCounted
	var port_id: String
	var action: String
	var delta: int

	func _init(p_port: String = "", p_action: String = "", p_delta: int = 0) -> void:
		port_id = p_port
		action = p_action
		delta = p_delta

	func apply(world: World) -> String:
		var port: Dictionary = world.port_by_id(port_id)
		if port.is_empty():
			return GameText.ui("Unknown port.")
		if str(port.get("owner", "")) != "player":
			return GameText.ui("That fort is not yours.")
		var step := 1 if delta > 0 else -1
		if delta == 0:
			return ""
		var level := int(port.get("fort_level", 1))
		var ordered := int(port.get("fort_ordered", level))
		var garrison := int(port.get("fort_garrison", 0))
		var cannons := int(port.get("fort_cannons", level))
		var shot := int(port.get("fort_shot", 0))
		var gun_type := int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE))
		# FUN_00127780, the expansion order, has no ruin test: a ruin or an empty site orders places.
		if action != "expand" and (int(port.get("fort_level", 1)) <= 0 or not Balance.fort_standing(int(port.get("fort_damage", 0)))):
			return GameText.ui("The fort is a ruin.")
		if action == "repair":
			if step > 0:
				return "" if FortAI.start_repair(world, "player", port) else "mess16"
			# FUN_00127910: stopping pays the repair price back for the damage left.
			if bool(port.get("fort_repairing", false)):
				world.earn("repair_refund", Planner.repair_price(world, port, 100))
				port["fort_repairing"] = false
			return ""
		match action:
			"garrison":
				if step > 0 and garrison >= Balance.FORT_GARRISON_MAX:
					return GameText.ui("The garrison is full.")
				if step < 0 and garrison <= 0:
					return GameText.ui("The garrison is empty.")
				# FUN_00128120 hires the garrison from the port's sailors; FUN_001283b0 returns them.
				if step > 0 and int(port.get("sailors", 1)) <= 0:
					return GameText.ui("No sailors for hire here.")
				var cost := step * Balance.FORT_GARRISON_PRICE
				if cost > world.gold:
					return "mess6"
				world.pay("first_wages", cost)
				if port.has("sailors"):
					port["sailors"] = int(port["sailors"]) - step
				port["fort_garrison"] = garrison + step
			"cannons":
				if step > 0 and cannons >= level:
					return GameText.ui("The fort has no place for another cannon.")
				if step < 0 and cannons <= 0:
					return GameText.ui("There are no cannons to sell.")
				var cost := step * Balance.fort_gun_price(gun_type)
				if cost > world.gold:
					return "mess15"
				world.pay("equipment", cost)
				port["fort_cannons"] = cannons + step
			"shot":
				if step > 0 and shot >= Balance.FORT_SHOT_MAX:
					return GameText.ui("The shot lockers are full.")
				if step < 0 and shot <= 0:
					return GameText.ui("There is no shot to sell.")
				var cost := step * Balance.FORT_SHOT_PRICE
				if cost > world.gold:
					return "mess14"
				world.pay("equipment", cost)
				port["fort_shot"] = shot + step
			"gun_type":
				# Kanonengroesse2 (FUN_0004b330): the type steps and wraps within the four;
				# every cannon is sold (FUN_00128a50) and as many as the gold allows are bought
				# back at the new type's price (FUN_00128900).
				var next := posmod(gun_type + step, 4)
				var refund := cannons * Balance.fort_gun_price(gun_type)
				var price := Balance.fort_gun_price(next)
				var rebuy := mini(cannons, int((world.gold + refund) / price)) if price > 0 else cannons
				world.pay("equipment", rebuy * price - refund)
				port["fort_gun_type"] = next
				port["fort_cannons"] = rebuy
			"expand":
				# FUN_00127780 orders the next cannon place. FUN_00127800 cancels and refunds.
				var price := Balance.fort_expand_price(int(port.get("price_byte", 0)), world.price_word)
				if step > 0:
					if ordered >= Balance.fort_cap(world.tech):
						return "mess8"
					if price > world.gold:
						return "mess9"
					world.pay("fort", price)
					port["fort_ordered"] = ordered + 1
					# FUN_0004d450 (`0x4d51f`..`0x4d537`): an order on a ruin clears it at once
					# (FUN_000d1250), so the new fort's scaffolding shows with damage 0.
					World.fort_fall_step(port)
				else:
					# FUN_00127800 takes back one place at a time (mess7 past the last).
					if ordered <= level:
						return "mess7"
					world.earn("expansion", price)
					port["fort_ordered"] = ordered - 1
			_:
				return ""
		return ""


## Ausruesten3, FUN_001275d0 for your own fort: cannons for every built place, shot up
## to 100 a cannon (at most 999), and a garrison of cannons x (men per gun + 3), held to
## 45..800, hired from the port's sailors. Each buys as much as the gold allows.
class FortAutoFit:
	extends RefCounted
	var port_id: String

	func _init(p_port: String = "") -> void:
		port_id = p_port

	func apply(world: World) -> String:
		var port: Dictionary = world.port_by_id(port_id)
		if port.is_empty() or str(port.get("owner", "")) != "player":
			return GameText.ui("That fort is not yours.")
		if not Balance.fort_standing(int(port.get("fort_damage", 0))):
			return GameText.ui("The fort is a ruin.")
		var bought := false
		var level := int(port.get("fort_level", 1))
		var gun_type := int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE))
		var gun_price := Balance.fort_gun_price(gun_type)
		var cannons := int(port.get("fort_cannons", 0))
		var guns := mini(maxi(0, level - cannons), int(world.gold / gun_price) if gun_price > 0 else 0)
		if guns > 0:
			world.pay("equipment", guns * gun_price)
			cannons += guns
			port["fort_cannons"] = cannons
			bought = true
		var shot := int(port.get("fort_shot", 0))
		var shells := mini(maxi(0, mini(cannons * 100, 999) - shot), world.gold / maxi(1, Balance.FORT_SHOT_PRICE))
		if shells > 0:
			world.pay("equipment", shells * Balance.FORT_SHOT_PRICE)
			port["fort_shot"] = shot + shells
			bought = true
		var men := Balance.FORT_MEN_PER_GUN[clampi(gun_type, 0, Balance.FORT_MEN_PER_GUN.size() - 1)]
		var garrison := int(port.get("fort_garrison", 0))
		var hire := maxi(0, clampi(cannons * (men + 3), 45, 800) - garrison)
		hire = mini(mini(hire, int(port.get("sailors", hire))), int(world.gold / Balance.FORT_GARRISON_PRICE))
		if hire > 0:
			world.pay("first_wages", hire * Balance.FORT_GARRISON_PRICE)
			port["fort_garrison"] = garrison + hire
			if port.has("sailors"):
				port["sailors"] = int(port["sailors"]) - hire
			bought = true
		return "" if bought else "The fort is already fitted out."


## FUN_00127a20, FestungAbreissen: in your own standing fort, the garrison goes back to
## the sailors for hire at 25 each, the cannons and shot are sold, the unfinished
## expansion is refunded at the current price, and FUN_000d12b0 leaves a ruin
## (damage 99, nothing ordered, no cannons, shot or garrison).
class DemolishFort:
	extends RefCounted
	var port_id: String

	func _init(p_port: String = "") -> void:
		port_id = p_port

	func apply(world: World) -> String:
		var port: Dictionary = world.port_by_id(port_id)
		if port.is_empty():
			return GameText.ui("Unknown port.")
		if str(port.get("owner", "")) != "player":
			return GameText.ui("That fort is not yours.")
		if not Balance.fort_standing(int(port.get("fort_damage", 0))):
			return GameText.ui("The fort is already a ruin.")
		var level := int(port.get("fort_level", 1))
		var garrison := int(port.get("fort_garrison", 0))
		var gun_type := int(port.get("fort_gun_type", Balance.FORT_GUN_TYPE))
		var refund := garrison * Balance.FORT_GARRISON_PRICE
		refund += int(port.get("fort_cannons", 0)) * Balance.fort_gun_price(gun_type)
		refund += int(port.get("fort_shot", 0)) * Balance.FORT_SHOT_PRICE
		refund += maxi(0, int(port.get("fort_ordered", level)) - level) * Balance.fort_expand_price(int(port.get("price_byte", 0)), world.price_word)
		world.earn("expansion", refund)
		if port.has("sailors"):
			port["sailors"] = clampi(int(port["sailors"]) + garrison, 0, Balance.POOL_MAX)
		port["fort_garrison"] = 0
		port["fort_cannons"] = 0
		port["fort_shot"] = 0
		# FUN_000d12b0: the order goes to 0 with the rest, so the ruin is not built back.
		port["fort_ordered"] = 0
		port["fort_damage"] = Balance.FORT_RUIN_DAMAGE
		return ""


## Matrosen2, Proviant2 and Kanonenkugeln on the fleet board (FUN_000d0160, FUN_000d0280,
## FUN_000d01f0; 1.3 0xcd900..0xcd9bd): every ship's crew, provisions or shot is pooled and dealt
## back by the fleet's own deals (FleetAI.deal_crew, deal_stock): the men to the least crew, then
## by guns; the shot by guns; the stores by men. A wreck gives in but takes only in the last pass,
## and what no ship takes is lost. The remake had dealt the crew a man at a time, the stores and
## shot in one pass, and kept what was left on the first ship (read again 2026-12-18).
class SpreadFleet:
	extends RefCounted
	var fleet_id: String
	var field: String

	func _init(p_fleet: String = "", p_field: String = "") -> void:
		fleet_id = p_fleet
		field = p_field

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or (str(fleet.get("port_id", "")) == "" and world.prize_fleet_id == ""):
			return GameText.ui("Spread the stores in a harbor.")
		if field not in ["crew", "provisions", "shot"]:
			return GameText.ui("That cannot be spread.")
		var ships: Array = fleet["ships"]
		for ship in ships:
			if not ship.has("crew"):
				world.prepare_ship(ship)
		if ships.size() < 2:
			return GameText.ui("One ship has nothing to share.")
		# 1.3 0xcd924, 0xcd964, 0xcd9a4: the fleet's own deals with no pool (FleetAI.spread).
		FleetAI.spread(world, ships, field)
		return ""

	func _takes(ship: Dictionary, what: String, amount: int) -> bool:
		var hull := str(ship.get("type", ""))
		var goods := 0
		for loaded in (ship.get("cargo", {}) as Dictionary).values():
			goods += int(loaded)
		var crew := int(ship.get("crew", 0)) + (amount if what == "crew" else 0)
		var provisions := int(ship.get("provisions", 0)) + (amount if what == "provisions" else 0)
		var shot := int(ship.get("shot", 0)) + (amount if what == "shot" else 0)
		if what == "crew" and crew > Balance.crew_limit(hull, int(ship.get("sail", 0))):
			return false
		if shot > Balance.OUTFIT_MAX or provisions > Balance.OUTFIT_MAX:
			return false
		return Balance.fitting_tons(crew, provisions, int(ship.get("guns", 0)), int(ship.get("gun_type", 1)), shot, goods) <= Balance.hold_tons(hull, int(ship.get("sail", 0)))


## The fleet transfer screen (handbook 4.3). Flottenwechsel moves the marked ship to the
## other side's fleet; with "new fleet" on that side it founds a fleet, which is how a
## fleet is split. The last ship of a fleet takes the fleet with it.
class MoveShip:
	extends RefCounted
	var from_fleet: String
	var ship_index: int
	var to_fleet: String

	func _init(p_from: String = "", p_index: int = 0, p_to: String = "") -> void:
		from_fleet = p_from
		ship_index = p_index
		to_fleet = p_to

	func apply(world: World) -> String:
		var source: Dictionary = world.fleet_by_id(from_fleet)
		if source.is_empty() or ship_index < 0 or ship_index >= (source["ships"] as Array).size():
			return GameText.ui("Choose a ship first.")
		var port_id := str(source.get("port_id", ""))
		# mess3 (0x9501a), in a prize fleet.
		if str(source.get("id", "")) == world.prize_fleet_id and int(source["ships"][ship_index].get("damage", 0)) == 100:
			return "mess3"
		var target: Dictionary = world.fleet_by_id(to_fleet)
		if to_fleet == from_fleet:
			return GameText.ui("The ship is already in that fleet.")
		# 1.3 0xacf40 lists the nation's fleets at the fleet's place (World.same_place, 0x9b600), in a
		# harbor or at sea, the prize too (it lies at the winner's place), and then its free records
		# as "ny flåte": a fleet is founded at sea as in a berth (World.room_for_fleet).
		if target.is_empty():
			var refused := world.room_for_fleet(source)
			if refused != "":
				return refused
		elif str(target.get("port_id", "")) != port_id:
			return GameText.ui("Both fleets must lie in the same harbor.")
		elif not world.same_place(target, source):
			return GameText.ui("Both fleets must lie at one place.")
		if (target.get("ships", []) as Array).size() >= 10:
			return GameText.ui("A fleet can hold ten ships.")
		if target.is_empty():
			var fleet_id := world.next_fleet_id()
			# 0x9b660: the free record takes the fleet's place (its point, and berthed or not) with
			# no route (+0x1cd, +0x1cc cleared).
			var named := world.next_fleet_said()
			target = {
				"id": fleet_id,
				"name": world.say(named),
				"name_said": named,
				"color": str(source.get("color", "red")),
				"port_id": port_id,
				"anchor": world.fleet_position(source),
				"dest_id": "",
				"lane": [],
				"wind": 1.0,
				"segment": 0,
				"segment_progress": 0.0,
				"order": {},
				"ships": [],
			}
			if bool(source.get("at_gate", false)):
				target["at_gate"] = true
			# 1.3 0xad037..0xad05d: the new record is reset (0x15060 clears the met tables +0x1e7)
			# and 0x9b660 copies the place, so neither fleet has met the other: at sea the lookout
			# (World.look_out, 0xa8b8c) tells of the two as own fleets in sight unless
			# EigeneFlotten holds it back.
			target["met"] = {}
			world.fleets.append(target)
			to_fleet = fleet_id
		var ship: Dictionary = source["ships"][ship_index]
		(source["ships"] as Array).remove_at(ship_index)
		ship.erase("slot")
		(target["ships"] as Array).append(ship)
		if (source["ships"] as Array).is_empty() and str(source["id"]) != world.prize_fleet_id:
			world.fleets.erase(source)
		return ""


## Schiffstausch: the two marked ships change fleets.
class SwapShips:
	extends RefCounted
	var fleet_a: String
	var index_a: int
	var fleet_b: String
	var index_b: int

	func _init(p_a: String = "", p_ia: int = 0, p_b: String = "", p_ib: int = 0) -> void:
		fleet_a = p_a
		index_a = p_ia
		fleet_b = p_b
		index_b = p_ib

	func apply(world: World) -> String:
		var a: Dictionary = world.fleet_by_id(fleet_a)
		var b: Dictionary = world.fleet_by_id(fleet_b)
		if a.is_empty() or b.is_empty() or fleet_a == fleet_b:
			return GameText.ui("Mark a ship on each side.")
		if index_a < 0 or index_a >= (a["ships"] as Array).size() or index_b < 0 or index_b >= (b["ships"] as Array).size():
			return GameText.ui("Mark a ship on each side.")
		# As MoveShip: two fleets of the transfer's list, at one place (World.same_place, 0x9b600).
		if str(a.get("port_id", "")) != str(b.get("port_id", "")):
			return GameText.ui("Both fleets must lie in the same harbor.")
		if not world.same_place(a, b):
			return GameText.ui("Both fleets must lie at one place.")
		var ship_a: Dictionary = a["ships"][index_a]
		var ship_b: Dictionary = b["ships"][index_b]
		var slot_a: Variant = ship_a.get("slot", -1)
		ship_a["slot"] = ship_b.get("slot", -1)
		ship_b["slot"] = slot_a
		a["ships"][index_a] = ship_b
		b["ships"][index_b] = ship_a
		return ""


## Schiffversenken: only an empty ship can be sunk, and what it carries is lost.
class SinkShip:
	extends RefCounted
	var fleet_id: String
	var ship_index: int

	func _init(p_fleet: String = "", p_index: int = 0) -> void:
		fleet_id = p_fleet
		ship_index = p_index

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or ship_index < 0 or ship_index >= (fleet["ships"] as Array).size():
			return GameText.ui("Choose a ship first.")
		if int(fleet["ships"][ship_index].get("crew", 0)) > 0:
			return GameText.ui("The crew must leave the ship first.")
		(fleet["ships"] as Array).remove_at(ship_index)
		if (fleet["ships"] as Array).is_empty() and str(fleet["id"]) != world.prize_fleet_id:
			world.fleets.erase(fleet)
		return ""


## 1.3 0xaf045..0xaf059: closing the transfer screen scraps every ship at damage 99 or more in
## both its fleets (0xdb580 with 99). The prize's close does the same (ClosePrize). What is left
## on the clipboard is lost (handbook 4.3).
class CloseTransfer:
	extends RefCounted
	var left_id: String
	var right_id: String

	func _init(p_left: String = "", p_right: String = "") -> void:
		left_id = p_left
		right_id = p_right

	func apply(world: World) -> String:
		if world.prize_fleet_id != "":
			return GameText.ui("Finish the fleet transfer first.")
		world.drop_clipboard()
		for fleet_id in [left_id, right_id]:
			var fleet: Dictionary = world.fleet_by_id(fleet_id)
			if fleet_id != "" and fleet_id != world.prize_fleet_id and fleet in world.fleets:
				BattleOutcome.scrap_wrecks(world, fleet)
		return ""


## The treasure's board has closed (1.3 0x78410): its chests go on the transfer's clipboard
## (World.open_treasure) and the transfer opens.
class OpenTreasure:
	extends RefCounted
	var fleet_id: String
	var find: String

	func _init(p_fleet: String = "", p_find: String = "") -> void:
		fleet_id = p_fleet
		find = p_find

	func apply(world: World) -> String:
		if not world.open_treasure(world.fleet_by_id(fleet_id), find):
			return GameText.ui("There is nothing to load here.")
		return ""


## The prize transfer closes (0x2a0a8): what the player left under "Prise" goes back to the
## beaten fleet (BattleOutcome.close_prize), and the clipboard is lost.
class ClosePrize:
	extends RefCounted

	func apply(world: World) -> String:
		if world.prize_fleet_id == "":
			return GameText.ui("There is no prize to share out.")
		world.drop_clipboard()
		BattleOutcome.close_prize(world)
		return ""


## Waren_verladen: one good or store between a fleet or ship and the clipboard (World.clipboard).
## A positive amount loads from the clipboard, no more than it holds; a negative one unloads into
## it. The clipboard holds to one place (World.place_of). It returns through moved the amount
## that went.
class MoveLoad:
	extends RefCounted
	var fleet_id: String
	var ship_index: int
	var item: String
	var amount: int
	var moved := 0

	func _init(p_fleet: String = "", p_index: int = -1, p_item: String = "", p_amount: int = 0) -> void:
		fleet_id = p_fleet
		ship_index = p_index
		item = p_item
		amount = p_amount

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty():
			return GameText.ui("Choose a fleet first.")
		var place := world.place_of(fleet)
		if not world.clipboard.is_empty() and world.clipboard_place != place:
			return GameText.ui("The clipboard is at another place.")
		if amount == 0:
			return "Nothing to move."
		# Item 0x14, the object cell: it moves whole, off the marked ship or the fleet's first that
		# holds one (0x11c150) and onto the marked ship or the first that takes it (0x11c0e0). The
		# clipboard holds one cell (0xa5d20).
		if item == "mission":
			if amount < 0:
				if not world.clipboard_object.is_empty():
					return "Nothing to move."
				# 0xaa94f and 0xaad53: the object button is off while the cell shown is kind 0 or
				# 15 (the escort's, which stays on its fluyt).
				if str(Missions.shown_object(fleet, ship_index).get("kind", "")) == Missions.ESCORT_OBJECT:
					return "Nothing to move."
				var cell := Missions.take_object(fleet, ship_index)
				if cell.is_empty():
					return "Nothing to move."
				world.clipboard_object = cell
				world.clipboard["mission"] = int(cell["count"])
				world.clipboard_place = place
				moved = int(cell["count"])
				return ""
			if world.clipboard_object.is_empty():
				return "Nothing to move."
			if not Missions.put_object(fleet, ship_index, world.clipboard_object):
				return GameText.ui("There is no room for that.")
			moved = int(world.clipboard_object.get("count", 1))
			world.clipboard_object = {}
			world.clipboard.erase("mission")
			world.clipboard_place = place if not world.clipboard.is_empty() else ""
			return ""
		var ships: Array = fleet["ships"]
		var targets: Array = ships if ship_index < 0 else ([ships[ship_index]] if ship_index >= 0 and ship_index < ships.size() else [])
		if targets.is_empty():
			return GameText.ui("Choose a ship first.")
		var store := item in ["provisions", "crew", "shot"]
		if not store and not world.goods.has(item):
			return "Nothing to move."
		# Loading takes no more than the clipboard holds.
		var left := absi(amount) if amount < 0 else mini(amount, int(world.clipboard.get(item, 0)))
		if left <= 0:
			return "Nothing to move."
		var asked := left
		var order := targets if amount > 0 else targets.duplicate()
		if amount < 0:
			order.reverse()
		for ship in order:
			if left <= 0:
				break
			if store:
				var held := int(ship.get(item, 0))
				var step := mini(left, held) if amount < 0 else left
				while step > 0 and amount > 0 and not SpreadFleet.new()._takes(ship, item, step):
					step >>= 1
				if step <= 0:
					continue
				ship[item] = held + (step if amount > 0 else -step)
				left -= step
			else:
				var cargo: Dictionary = ship["cargo"]
				var held := int(cargo.get(item, 0))
				if amount < 0:
					var taken := mini(left, held)
					if taken <= 0:
						continue
					if held - taken == 0:
						cargo.erase(item)
					else:
						cargo[item] = held - taken
					left -= taken
				else:
					# The ship's put 0x11b7f0: into the cell for the good or a free one (#53).
					var put := mini(world.ship_good_room(ship, item), left)
					if put <= 0:
						continue
					cargo[item] = held + put
					left -= put
		moved = asked - left
		if moved == 0:
			return "Nothing to move." if amount < 0 else "There is no room for that."
		if not store:
			Commands._share_goods(world, fleet, ship_index)
		var on_clip := int(world.clipboard.get(item, 0)) + (moved if amount < 0 else -moved)
		if on_clip > 0:
			world.clipboard[item] = on_clip
		else:
			world.clipboard.erase(item)
		world.clipboard_place = place if not world.clipboard.is_empty() else ""
		return ""


class SetCaptain:
	extends RefCounted
	var captain_name: String

	func _init(p_name: String = "") -> void:
		captain_name = p_name

	func apply(world: World) -> String:
		var trimmed := captain_name.strip_edges()
		if trimmed == "":
			return GameText.ui("The captain needs a name.")
		# [KurzerName] (1.3 0x6f8f0 through the name box 0x6f570): at least two letters, else the
		# old name stays.
		if trimmed.length() < 2:
			return "KurzerName"
		# 15 letters, as the bar's field (0x6f7bf) and the menu's row hold (owner's choice, #3).
		world.captain = trimmed.left(NAME_MAX)
		return ""


## The in-game start menu's nation row (1.3 0xe0080, applied by 0xdf700): a human's nation goes to
## the computer, while another human stays at the table (0x94870 above 1, 0xe00dc). A parked human
## leaves at once; the human in the chair leaves as the menu's Continue is taken
## (World.leave_chair): the rest of the round is the computer's, and the next human sits down. Given
## while the rounds are open, the chair is given away at the hand-over (World.take_seat). Not in an online game: the other machines' seats are theirs. Only the host
## gives away the seat of a player who is away (issue #4), by its own menu: the link judges it
## (NetLink.give_away) and the game calls `give` itself, never from the wire.
class LeaveSeat:
	extends RefCounted
	var nation: int

	func _init(p_nation: int = -1) -> void:
		nation = p_nation

	func apply(world: World) -> String:
		if not Seats.remote.is_empty():
			return GameText.ui("Players cannot be changed in an online game.")
		return give(world, nation)

	static func give(world: World, nation: int) -> String:
		var seated := false
		for each in world.seats:
			seated = seated or int(each) == nation
		if not seated:
			return GameText.ui("That nation is not played by a person.")
		if nation == world.seat_leaving:
			return ""
		var leaving := 0
		for each in world.seats:
			if int(each) == world.seat_leaving:
				leaving = 1
		if world.seats.size() - leaving <= 1:
			return GameText.ui("The last player cannot leave.")
		if nation == world.human_nation:
			world.seat_leaving = nation
			return ""
		var owner: String = Balance.NATION_IDS[nation]
		Seats.drop_parked(world, owner)
		Seats.to_computer(world, owner)
		return ""


## The in-game start menu's name field of a human (1.3 0xe0110, taken by 0x161b0 into +0x3062,
## 15 letters): the captain of the chair, or a parked human's. The view asks for two letters
## ([KurzerName]); Save and Continue take what is typed as it stands (0xe0e7f..0xe0ebb).
class NameCaptain:
	extends RefCounted
	var nation: int
	var captain_name: String

	func _init(p_nation: int = -1, p_name: String = "") -> void:
		nation = p_nation
		captain_name = p_name

	func apply(world: World) -> String:
		if not Seats.remote.is_empty():
			return GameText.ui("Players cannot be changed in an online game.")
		var typed := captain_name.strip_edges().left(NAME_MAX)
		if typed == "":
			return GameText.ui("The captain needs a name.")
		if nation == world.human_nation:
			world.captain = typed
			return ""
		var owner: String = Balance.NATION_IDS[nation] if nation >= 0 and nation < 4 else ""
		if not Seats.parked(world, owner):
			return GameText.ui("That nation is not played by a person.")
		var entry: Dictionary = world.nations[owner]
		entry["captain"] = typed
		var packed: Dictionary = entry.get("seat", {})
		if not packed.is_empty():
			packed["captain"] = typed
		return ""


## InHafen at the gate (World.dock): a fleet that has reached the port goes in.
class DockFleet:
	extends RefCounted
	var fleet_id: String

	func _init(p_fleet: String = "") -> void:
		fleet_id = p_fleet

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or not bool(fleet.get("at_gate", false)):
			return GameText.ui("That fleet is not at a harbor's gate.")
		world.dock(fleet)
		return ""


## Angriff on a fleet the lookout shows: the battle waits behind its box (world.pending_battles).
class AttackFleet:
	extends RefCounted
	var fleet_id: String
	var target_id: String
	var target_owner: String
	var target_name: String

	func _init(p_fleet: String = "", p_target: String = "", p_owner: String = "", p_name: String = "") -> void:
		fleet_id = p_fleet
		target_id = p_target
		target_owner = p_owner
		target_name = p_name

	func apply(world: World) -> String:
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if fleet.is_empty() or (fleet.get("ships", []) as Array).is_empty():
			return GameText.ui("Choose a fleet first.")
		# What the fleet card's lookout lists (World.in_sight); Angriff is lit only on a foe.
		var target: Dictionary = {}
		for seen in world.in_sight(fleet):
			if seen.has("fleet") and str(seen["owner"]) == target_owner and str(seen["fleet"].get("id", "")) == target_id and bool(seen["hostile"]):
				target = seen["fleet"]
		if target.is_empty():
			return GameText.ui("That fleet is not in sight.")
		world.drop_passage_news(fleet)
		var entry := {"owner": "player", "fleet": fleet, "target": target, "target_owner": target_owner}
		world.pending_battles.append(entry)
		world.reports.push_front({"title": "Battle", "body": GameText.ui("We attack %s!") % target_name, "battle": entry})
		return ""


## The player's attack on a port (FUN_00026390 from 0xa2fc3): the fleet lies at the port or
## within reach of its water point; from the port's own point it fights at sea, not from its berth.
class AttackPort:
	extends RefCounted
	const REACH := 24.0
	var fleet_id: String
	var port_id: String

	func _init(p_fleet: String = "", p_port: String = "") -> void:
		fleet_id = p_fleet
		port_id = p_port

	func apply(world: World) -> String:
		var port: Dictionary = world.port_by_id(port_id)
		var fleet: Dictionary = world.fleet_by_id(fleet_id)
		if port.is_empty() or str(port.get("owner", "")) == "player":
			return GameText.ui("Unknown port.")
		var water := Vector2(port.get("water", port.get("map", Vector2.ZERO)))
		if fleet.is_empty() or (fleet.get("ships", []) as Array).is_empty() or (str(fleet.get("port_id", "")) != port_id and world.fleet_position(fleet).distance_to(water) > REACH):
			return GameText.ui("The fleet is too far from that port.")
		if bool(fleet.get("at_gate", false)):
			fleet.erase("at_gate")
			fleet["port_id"] = ""
		world.drop_passage_news(fleet)
		var entry := {"owner": "player", "fleet": fleet, "port": port}
		world.pending_battles.append(entry)
		world.reports.push_front({"title": "Battle", "body": GameText.ui("We attack %s!") % str(port.get("name", "the port")), "battle": entry})
		return ""


## A treaty symbol (FUN_000ac890 / FUN_000ac800 / FUN_000ac920): with the treaty in force the
## click queues its cancellation or takes it back; without, it queues the offer or takes it back.
class ToggleTreaty:
	extends RefCounted
	var partner: String
	var kind: String

	func _init(p_partner: String = "", p_kind: String = "") -> void:
		partner = p_partner
		kind = p_kind

	func apply(world: World) -> String:
		if not world.nations.has(partner) or kind not in Diplomacy.KINDS:
			return GameText.ui("There is no such treaty.")
		var cancel := Diplomacy.has(world, "player", kind, partner)
		for item in world.treaty_inbox:
			if item["from"] == "player" and item["to"] == partner and item["kind"] == kind and bool(item["cancel"]) == cancel:
				world.treaty_inbox.erase(item)
				return ""
		Diplomacy.send(world, "player", partner, kind, cancel)
		return ""


## The answer to a treaty offer in the box.
class AnswerTreaty:
	extends RefCounted
	var from: String
	var kind: String
	var yes: bool

	func _init(p_from: String = "", p_kind: String = "", p_yes: bool = false) -> void:
		from = p_from
		kind = p_kind
		yes = p_yes

	func apply(world: World) -> String:
		if not world.nations.has(from) or kind not in Diplomacy.KINDS:
			return GameText.ui("There is no such treaty.")
		# Only an offer the box put to this human (World.treaty_offers), once.
		var at := world.treaty_offers.find_custom(func(offer: Dictionary) -> bool: return str(offer.get("from", "")) == from and str(offer.get("kind", "")) == kind)
		if at < 0:
			return GameText.ui("No such offer is waiting.")
		world.treaty_offers.remove_at(at)
		Diplomacy.answer(world, from, kind, yes)
		return ""


## The mission board's MissionJa (FUN_0009d8e0): the offered order is taken on.
class AcceptMission:
	extends RefCounted

	func apply(world: World) -> String:
		if world.missions.phase != "offered":
			return GameText.ui("No mission is offered.")
		world.missions.accept(world)
		return ""


## The mission symbol's click (1.3 0xc05c6) asks 0x9bff0 first, and the board's opening (0x9c8c1)
## asks 0xef280 again: a standing offer that no longer holds lapses, unsaid (Missions.lapse_offer).
class CheckOffer:
	extends RefCounted

	func apply(world: World) -> String:
		world.missions.lapse_offer(world)
		return ""


## MissionNein: the offered order is turned down, at no cost.
class RefuseMission:
	extends RefCounted

	func apply(world: World) -> String:
		if world.missions.phase != "offered":
			return GameText.ui("No mission is offered.")
		world.missions.refuse(world)
		return ""


## MissionStop (FUN_00088940): the running order is given up, with its penalty.
class StopMission:
	extends RefCounted

	func apply(world: World) -> String:
		if world.missions.phase != "active":
			return GameText.ui("No mission is running.")
		world.missions.stop(world)
		return ""


## The letter of a finished order is closed, and the next can be offered.
class DismissMission:
	extends RefCounted

	func apply(world: World) -> String:
		if world.missions.phase not in ["success", "failed"]:
			return GameText.ui("No mission has ended.")
		world.missions.dismiss()
		return ""


## The treaty board's tick: the protections are paid (0xad844).
class PayProtections:
	extends RefCounted
	var amounts: Dictionary

	func _init(p_amounts: Dictionary = {}) -> void:
		amounts = p_amounts

	func apply(world: World) -> String:
		var clean := {}
		for partner in amounts.keys():
			if world.nations.has(partner) and typeof(amounts[partner]) == TYPE_INT and int(amounts[partner]) > 0:
				clean[partner] = int(amounts[partner])
		Diplomacy.pay_protections(world, clean)
		return ""


## The book's wealth pages work the wealth out afresh into the month's record (1.3 0x18d60), which
## the standings, the give-up test and the richest and poorest read later in the month (#11). The
## goal's first tab under the wealth goal (0x132cfd, 0x132f6b) and Nasjonalbalanse's first two tabs
## (0x134e83) do every country in play; the finances (0x1339cc) the viewer's own.
class KeepWealth:
	extends RefCounted
	var all_four: bool

	func _init(p_all_four: bool = false) -> void:
		all_four = p_all_four

	func apply(world: World) -> String:
		if not all_four:
			world.keep_wealth("player")
			return ""
		for number in 4:
			var owner := Balance.owner_for(number)
			if Planner.in_play(world, owner):
				world.keep_wealth(owner)
		return ""


## A message option on the options board (Meldungen): some of them change what the rules post.
class SetOption:
	extends RefCounted
	var key: String
	var on: bool

	func _init(p_key: String = "", p_on: bool = false) -> void:
		key = p_key
		on = p_on

	func apply(world: World) -> String:
		if not world.options.has(key):
			return GameText.ui("There is no such option.")
		world.options[key] = on
		return ""


# --- The battle's orders (notes/multiplayer.md, step 5) -----------------------------------------
# The sea battle view gives its orders as these. Each acts on the battle on the screen
# (World.live_battle) and checks it: the battle is running, the ship is on the side giving the order
# and still in the fight, the order is one the view gives. `side` is never taken from the wire: the
# view fills in the half it shows, and online the host (BattleHost) the side of the player who sent it.

## Why a side's order cannot be given to a unit, or "".
static func battle_problem(battle: BattleSim, side: int, unit: int) -> String:
	if battle == null or battle.result != -1:
		return GameText.ui("No battle is being fought.")
	if side != 0 and side != 1:
		return GameText.ui("You have no side in this battle.")
	if unit < 0 or unit >= battle.units.size():
		return GameText.ui("There is no such ship.")
	if int(battle.units[unit]["side"]) != side:
		return GameText.ui("That ship is not yours.")
	if battle.out_of_fight(battle.units[unit]):
		return GameText.ui("That ship is out of the fight.")
	return ""


## The order as the view gives it, built afresh from what was sent: a known kind, targets and
## friends on the field (a target on the other side and in the fight), cells on the field. {} when
## it is none of these.
static func battle_order(battle: BattleSim, side: int, unit: int, order: Dictionary) -> Dictionary:
	var kind: Variant = order.get("kind", "")
	if not kind is String or kind not in BattleOrder.KINDS:
		return {}
	var fort := bool(battle.units[unit]["fort"])
	# A fort only fires (BattleSim._obey); the view gives the ships' orders to ships alone.
	if fort and kind in ["move", "flee", "board", "ram"]:
		return {}
	match kind:
		"attack", "board", "ram":
			var target: Variant = order.get("target", -1)
			if typeof(target) != TYPE_INT or target < 0 or target >= battle.units.size() or target == unit:
				return {}
			if int(battle.units[target]["side"]) == side or battle.out_of_fight(battle.units[target]):
				return {}
			if kind != "attack" and bool(battle.units[target]["fort"]):
				return {}
			return {"kind": kind, "target": target}
		"guard":
			var friend: Variant = order.get("friend", -1)
			if typeof(friend) != TYPE_INT or friend < 0 or friend >= battle.units.size() or int(battle.units[friend]["side"]) != side:
				return {}
			return {"kind": kind, "friend": friend}
		"move":
			var cells: Variant = order.get("cells", [])
			if not cells is Array or (cells as Array).is_empty() or (cells as Array).size() > BattleOrder.CELLS_MAX:
				return {}
			var clean: Array = []
			for cell in cells:
				if typeof(cell) != TYPE_INT or cell < 0 or cell >= BattleSim.COLS * BattleSim.ROWS:
					return {}
				clean.append(cell)
			return {"kind": kind, "cells": clean}
	return {"kind": kind}


## A ship's order (the battle menu's symbols, `SeaBattle._act`). With `add` (ROUTE) the cells go after
## a course already sailed, as the view's route does. `calls` is false for the other ships of one
## order that calls the controllers only once (BattleSim.wake).
class BattleOrder:
	extends RefCounted
	const KINDS: Array[String] = ["move", "attack", "board", "ram", "guard", "hold", "flee"]
	## Waypoints a course may hold: more than the view's route could ever lay.
	const CELLS_MAX := 32
	var side := -1
	var unit := -1
	var order: Dictionary = {}
	var add := false
	var calls := true

	func _init(p_unit: int = -1, p_order: Dictionary = {}, p_add: bool = false, p_calls: bool = true) -> void:
		unit = p_unit
		order = p_order
		add = p_add
		calls = p_calls

	func apply(world: World) -> String:
		return on(world.live_battle)

	func on(battle: BattleSim, _world: World = null) -> String:
		var problem := Commands.battle_problem(battle, side, unit)
		if problem != "":
			return problem
		var clean := Commands.battle_order(battle, side, unit, order)
		if clean.is_empty():
			return GameText.ui("That order cannot be given.")
		# 1.3 0x5342d, 0x53505, 0x536dd, ... 0x55087: each order from the shown loop's menu raises
		# the controllers' call +0x9e766 (BattleSim.wake); the controllers' own orders do not.
		if calls:
			battle.wake += 1
		# 0x538e5..0x538eb: the sword is only for a unit with shot; one without keeps the order it
		# had. The controllers' own attacks have no such test.
		if str(clean["kind"]) == "attack" and battle.shot_left(battle.units[unit]) <= 0:
			return ""
		var sailing: Dictionary = battle.units[unit]["order"]
		if add and str(clean["kind"]) == "move" and str(sailing.get("kind", "")) == "move":
			var cells: Array = sailing.get("cells", [])
			if cells.size() + (clean["cells"] as Array).size() > CELLS_MAX:
				return GameText.ui("That order cannot be given.")
			cells.append_array(clean["cells"])
			sailing["cells"] = cells
			return ""
		battle.command(unit, clean)
		return ""


## The Computerkampf switch on the panel (FUN_00020e80 steers the side while it is on).
class BattleAuto:
	extends RefCounted
	var side := -1
	var cpu := false

	func _init(p_cpu: bool = false) -> void:
		cpu = p_cpu

	func apply(world: World) -> String:
		return on(world.live_battle)

	func on(battle: BattleSim, _world: World = null) -> String:
		if battle == null or battle.result != -1:
			return GameText.ui("No battle is being fought.")
		if side != 0 and side != 1:
			return GameText.ui("You have no side in this battle.")
		if cpu and not bool(battle.auto_sides[side]):
			battle.control_soon()
		battle.auto_sides[side] = cpu
		return ""


## The white flag over the wind rose: the side's offer of a truce (both together end the fight).
class BattleTruce:
	extends RefCounted
	var side := -1
	var raised := false

	func _init(p_raised: bool = false) -> void:
		raised = p_raised

	func apply(world: World) -> String:
		return on(world.live_battle)

	func on(battle: BattleSim, _world: World = null) -> String:
		if battle == null or battle.result != -1:
			return GameText.ui("No battle is being fought.")
		if side != 0 and side != 1:
			return GameText.ui("You have no side in this battle.")
		battle.truce[side] = raised
		return ""


## FUN_0002dcb0: the human holding a port chooses who defends it before the fight starts, a fleet
## lying there or the fort ("" here). Without `take` the choice is only shown on the field.
class BattleGuard:
	extends RefCounted
	var side := -1
	var fleet_id := ""
	var take := false

	func _init(p_fleet: String = "", p_take: bool = false) -> void:
		fleet_id = p_fleet
		take = p_take

	func apply(world: World) -> String:
		return on(world.live_battle, world)

	func on(battle: BattleSim, world: World = null) -> String:
		if battle == null or battle.result != -1:
			return GameText.ui("No battle is being fought.")
		if side != 1 or battle.port.is_empty() or battle.guard_chosen or battle.clock != 0:
			return GameText.ui("There is no defender to choose.")
		var guard := {}
		if fleet_id != "":
			for fleet: Dictionary in FleetAI.port_guards(battle.world if world == null else world, battle.port, battle.defender):
				if str(fleet.get("id", "")) == fleet_id:
					guard = fleet
			if guard.is_empty():
				return GameText.ui("That fleet cannot defend the port.")
		if not take:
			battle.set_defender(guard)
			return ""
		battle.guard_chosen = true
		if guard.is_empty() or world == null or battle.entry.is_empty():
			battle.set_defender(guard)
		else:
			world.defend_port(battle.entry, battle, guard)
		return ""

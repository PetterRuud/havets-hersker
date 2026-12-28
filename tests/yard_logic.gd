extends SceneTree

## It needs nothing of the original's.

func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	# The test campaign has no other nation, so the world goal would end the game at the human's
	# round end (1.3 0x8f200 at 0x8f671), before the month turns.
	world.goal = Balance.GOAL_PORTS
	world.goal_ports = 999
	var port: Dictionary = world.ports[0]
	port["has_shipyard"] = true
	port["yard_work"] = world._yard_work(true)
	# Below 5000 people a pass is the table's 5 points (FUN_0012bfa0).
	port["population"] = 4999
	var id := str(port["id"])
	if not world.hull_ready(id, "brig"):
		print("FAIL brig not for sale")
		quit(1)
		return
	if world.order_hull(id, "brig") == "":
		print("FAIL ordered a finished brig")
		quit(1)
		return
	if world.order_hull(id, "corvette") != "":
		print("FAIL order")
		quit(1)
		return
	if int(port["yard_work"]["corvette"]) != 140:
		print("FAIL work ", port["yard_work"]["corvette"])
		quit(1)
		return
	for _i in 28:
		world.advance_yards()
	if int(port["yard_work"]["corvette"]) != 1:
		print("FAIL finish ", port["yard_work"]["corvette"])
		quit(1)
		return
	if not world.hull_ready(id, "corvette"):
		print("FAIL not for sale")
		quit(1)
		return
	# FUN_000aa910 works every yard on five cursor steps a round, five points each.
	if world.order_hull(id, "frigate") != "":
		print("FAIL order frigate")
		quit(1)
		return
	world.step_in_round = 1
	for _day in Balance.ROUND_STEPS - 1:
		world.tick_step()
	if int(port["yard_work"]["frigate"]) != 180:
		print("FAIL the yard worked before the month ended ", port["yard_work"]["frigate"])
		quit(1)
		return
	world.tick_step()
	# The people move first (FUN_0012c840), so a pass works by the new number.
	if int(port["yard_work"]["frigate"]) != 180 - 5 * Balance.yard_pass_work(int(port["population"])):
		print("FAIL a month of yard work ", port["yard_work"]["frigate"])
		quit(1)
		return
	# Portsmouth's 10100 people add two points a pass; the cap is 12.
	if Balance.yard_pass_work(10100) != 7 or Balance.yard_pass_work(50000) != 12:
		print("FAIL population pass ", Balance.yard_pass_work(10100), " ", Balance.yard_pass_work(50000))
		quit(1)
		return
	# FUN_0012c190 caps: sailors population / 20 + 200 but no more than half, provisions 5 * population + 5000.
	if Balance.sailor_cap(10100) != 705 or Balance.sailor_cap(300) != 150 or Balance.provision_cap(10100) != 55500:
		print("FAIL pool caps")
		quit(1)
		return
	# The pools only grow, stay under their caps, and wait for the first month.
	world.price_word = 0
	port["sailors"] = 0
	port["provision_pool"] = 0
	world.refill_pools()
	if int(port["sailors"]) != 0 or int(port["provision_pool"]) != 0:
		print("FAIL pools grew before the first month")
		quit(1)
		return
	world.price_word = 1
	port["population"] = 10100
	for _pass in 200:
		world.refill_pools()
	var sailors := int(port["sailors"])
	var food := int(port["provision_pool"])
	if sailors < 20 or sailors > 705 + 200 or food < 200 or food > 55500 + 2000:
		print("FAIL pools ", sailors, " ", food)
		quit(1)
		return
	# FUN_0012c190: a yard with nothing in work starts the next unbuilt hull itself.
	for hull in Balance.YARD_HULLS:
		port["yard_work"][hull] = 1 if hull == "brig" else 0
	world.advance_yards()
	var started := 0
	for hull in Balance.YARD_HULLS:
		if int(port["yard_work"][hull]) > 1:
			started += 1
	if started != 1:
		print("FAIL idle yard started %d hulls" % started)
		quit(1)
		return
	# FUN_0012c0e0's months: left = total - total x clamp(done%, 1, 100) / 100, then left / share >> 2,
	# held to 1..left, and 0 with no share.
	var Market := preload("res://src/view/port/market.gd")
	for case in [[100, 100, 5, 4], [50, 20, 6, 1], [200, 150, 4, 9], [100, 60, 0, 0]]:
		if Market.yard_months(case[0], case[1], case[2]) != case[3]:
			print("FAIL yard months %s gave %d" % [case, Market.yard_months(case[0], case[1], case[2])])
			quit(1)
			return
	# 1.3 0xc8ed0: the row cancels an ordered hull's order (0x13520), which keeps its work and gives
	# no gold back; the pass works only ordered hulls (0x13610); the row orders it again (0x13540);
	# a finished hull's row does nothing.
	for hull in Balance.YARD_HULLS:
		port["yard_work"][hull] = 1
	port["yard_work"]["frigate"] = 150
	port.erase("yard_held")
	port["owner"] = "player"
	var gold := world.gold
	if Commands.OrderHull.new(id, "frigate").apply(world) != "" or World.hull_ordered(port, "frigate") or int(port["yard_work"]["frigate"]) != 150 or world.gold != gold:
		print("FAIL cancel ", port["yard_work"]["frigate"], " ", port.get("yard_held"))
		quit(1)
		return
	if World.yard_busy(port):
		print("FAIL a yard with its only hull cancelled is at work")
		quit(1)
		return
	if Commands.OrderHull.new(id, "brig").apply(world) == "" or int(port["yard_work"]["brig"]) != 1:
		print("FAIL a finished hull's row did something")
		quit(1)
		return
	# With nothing ordered the pass orders the first unfinished hull itself (0x973ba): here the
	# cancelled frigate, which goes on from where it stood.
	world.advance_yards()
	if not World.hull_ordered(port, "frigate") or int(port["yard_work"]["frigate"]) >= 150:
		print("FAIL the idle yard did not take up the cancelled hull ", port["yard_work"]["frigate"])
		quit(1)
		return
	# A cancelled hull waits while another is ordered.
	port["yard_work"]["brig"] = 0
	if Commands.OrderHull.new(id, "frigate").apply(world) != "" or Commands.OrderHull.new(id, "brig").apply(world) != "" or not World.hull_ordered(port, "brig"):
		print("FAIL cancel and order ", port["yard_work"], " ", port.get("yard_held"))
		quit(1)
		return
	var frigate := int(port["yard_work"]["frigate"])
	var brig := int(port["yard_work"]["brig"])
	world.advance_yards()
	if int(port["yard_work"]["frigate"]) != frigate or int(port["yard_work"]["brig"]) >= brig:
		print("FAIL a cancelled hull was worked ", port["yard_work"])
		quit(1)
		return
	if Commands.OrderHull.new(id, "frigate").apply(world) != "" or not World.hull_ordered(port, "frigate"):
		print("FAIL order again")
		quit(1)
		return
	# Only in the nation's own port.
	port["owner"] = "england" if world.nations.has("england") else "neutral"
	if Commands.OrderHull.new(id, "frigate").apply(world) == "":
		print("FAIL ordered in a port not ours")
		quit(1)
		return
	# 1.3 0x13660 (issue #28): the computer's order cancels every hull's order first, so its yard
	# works one hull at a time; a hull in work is ordered again, a finished one leaves none ordered.
	port["yard_work"]["frigate"] = 100
	port["yard_work"]["brig"] = 50
	port["yard_work"]["corvette"] = 0
	port["yard_held"] = {}
	if world.order_hull(id, "corvette") != "" or not World.hull_ordered(port, "corvette") or World.hull_ordered(port, "frigate") or World.hull_ordered(port, "brig") or int(port["yard_work"]["frigate"]) != 100:
		print("FAIL the computer's order left others ordered ", port["yard_work"], " ", port.get("yard_held"))
		quit(1)
		return
	if world.order_hull(id, "brig") != "" or not World.hull_ordered(port, "brig") or World.hull_ordered(port, "corvette") or int(port["yard_work"]["brig"]) != 50:
		print("FAIL the computer's order of a hull in work ", port["yard_work"], " ", port.get("yard_held"))
		quit(1)
		return
	port["yard_work"]["galleon"] = 1
	if world.order_hull(id, "galleon") == "" or Balance.YARD_HULLS.any(func(hull: String) -> bool: return World.hull_ordered(port, hull)):
		print("FAIL the computer's order of a finished hull ", port["yard_work"], " ", port.get("yard_held"))
		quit(1)
		return
	print("YARD OK")
	quit(0)

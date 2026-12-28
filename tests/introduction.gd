extends SceneTree

## The introduction in the help (issue #88) says what the new game it follows really holds: England on
## Østersjøen as the start menu's board has it. Its figures are walked through here with other seeds.

const HOME := "london"
const AIM := "stettin"

var failed := []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _initialize() -> void:
	var said := {}
	for language in GameText.LANGUAGES:
		GameText.language = language
		said[language] = str(HelpBoard.book()["pages"][HelpBoard.FOLLOWED])
	GameText.language = "no"
	var least := 1 << 30
	var most := 0
	for number in 12:
		var world := _new_game(number * 7919 + 5)
		_start(world, said)
		var cost := world.build_cost(HOME, "weapons")
		least = mini(least, cost)
		most = maxi(most, cost)
		_trade(world, said)
	_check(least >= 11500 and most <= 30500, "a weapon workshop costs %d to %d" % [least, most])
	var made := 0
	for good: Dictionary in HelpChart.of("world11")["goods"]:
		if int(good["frame"]) == 11:
			made = int(good["output"]) * HelpChart.YEARS_OWN_GOODS
	_check(made == 30, "it makes %d loads in ten years" % made)
	for error in failed:
		printerr("introduction: ", error)
	print("introduction: %s" % ("ok" if failed.is_empty() else "%d failed" % failed.size()))
	quit(0 if failed.is_empty() else 1)


func _new_game(number: int) -> World:
	var menu: Control = preload("res://src/view/ui/start_menu.gd").new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string(HelpChart.CHARTS))["maps"]
	menu.open(charts, false)
	var settings: Dictionary = menu.settings.duplicate(true)
	menu.free()
	settings["seed"] = number
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	world.new_game(charts[int(settings["map"])], settings)
	return world


## The figure as the page writes it, in each language.
func _says(said: Dictionary, figure: int, what: String) -> void:
	for language: String in said:
		_check(str(said[language]).contains(Balance.format_gold(figure)), "%s: %s is %s, which the page does not say" % [language, what, Balance.format_gold(figure)])


func _start(world: World, said: Dictionary) -> void:
	_check(world.chart_name == World.chart_title(HelpChart.of("world11")), "the board's chart is %s" % world.chart_name)
	_check(str(world.port_by_id(HOME).get("owner", "")) == "player" and world.difficulty == 0, "London is %s's, level %d" % [world.port_by_id(HOME).get("owner", ""), world.difficulty])
	_says(said, world.gold, "the purse")
	var port := world.port_by_id(HOME)
	# Weapons and grain, hemp and iron.
	var frames: Array = (port["produces"] + port["demands"].slice(0, 2)).map(func(good: String) -> int: return int(world.goods[good]["frame"]))
	_check(frames == [11, 10, 7, 3], "London makes and wants %s" % [frames])
	for other: Dictionary in world.ports:
		_check(world.port_known(str(other["id"])), "%s is not known" % other["id"])
	var ready := world.ships.keys().filter(func(hull: String) -> bool: return world.hull_ready(HOME, hull))
	_check(ready.size() == 5, "%d ships at the quay" % ready.size())
	_says(said, world.hull_price("fluyt", HOME), "the fluyt")
	var worth := func(hull: String) -> float: return float(world.ships[hull]["cargo"]) / world.hull_price(hull, HOME)
	for hull: String in ready:
		_check(worth.call(hull) <= worth.call("fluyt"), "%s carries more for the money" % hull)
	_check(not FleetAI.pirates_active(world), "there are pirates")
	var wanting := world.ports.filter(func(other: Dictionary) -> bool: return "weapons" in (other["demands"] as Array).slice(0, 2))
	_check(wanting.size() <= 4 and wanting.any(func(other: Dictionary) -> bool: return str(other["id"]) == AIM), "%d ports want weapons" % wanting.size())


func _trade(world: World, said: Dictionary) -> void:
	Commands.FoundFleet.new(HOME, "fluyt").apply(world)
	var fleet: Dictionary = world.fleets[0]
	var id := str(fleet["id"])
	_check(int(fleet.get("task", 0)) == 0, "a new fleet has the task %s" % fleet.get("task"))
	var before := world.gold
	Commands.AutoFit.new(id).apply(world)
	_says(said, before - world.gold, "fitting out")
	var ship: Dictionary = fleet["ships"][0]
	_check(int(ship["crew"]) == 40 and int(ship["provisions"]) == 400, "%s men, %s food" % [ship["crew"], ship["provisions"]])
	Commands.OpenKontor.new(HOME, id).apply(world)
	before = world.gold
	var loads := 0
	while Commands.BuyGood.new(id, HOME, "weapons", 1).apply(world) == "":
		loads += 1
	var paid := before - world.gold
	_check(loads == 4 and absi(paid - 38000) < 1000, "%d weapons for %d" % [loads, paid])
	_check(world.gold > 30500, "%d is too little for the workshop" % world.gold)
	var lane: Dictionary = world.lane_between(HOME, AIM)
	Commands.PlanCourse.new(id, lane["points"], AIM, float(lane.get("wind", 1.0)), true).apply(world)
	world.apply_orders()
	var from := _day(world)
	for _step in 400:
		world.tick_step()
		while world.rounds_open:
			world.run_rounds()
		world.reports.clear()
		if str(fleet.get("port_id", "")) == AIM:
			break
	_check(str(fleet.get("port_id", "")) == AIM and bool(fleet.get("at_gate", false)), "the fleet is at %s, at the gate %s" % [fleet.get("port_id", ""), fleet.get("at_gate", false)])
	var weeks := (_day(world) - from) / 7.0
	_check(weeks > 2.0 and weeks < 6.0, "the voyage took %.1f weeks" % weeks)
	_check(int(ship["provisions"]) >= 100, "%s food is left" % ship["provisions"])
	Commands.DockFleet.new(id).apply(world)
	Commands.OpenKontor.new(AIM, id).apply(world)
	before = world.gold
	Commands.SellGood.new(id, AIM, "weapons", loads).apply(world)
	_check(absi(world.gold - before - 45000) < 2500, "the weapons sold for %d" % (world.gold - before))


func _day(world: World) -> float:
	return (world.calendar_rounds + world.step_in_round / float(Balance.ROUND_STEPS)) * Balance.time_fact * 30.4

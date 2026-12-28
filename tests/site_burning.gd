extends SceneTree

## FUN_00010380 and the table at 0x21282c.

var failed := 0


func _initialize() -> void:
	_table()
	_nation()
	_pirates()
	print("site_burning: ", "OK" if failed == 0 else "%d failed" % failed)
	quit(1 if failed > 0 else 0)


func _expect(condition: bool, text: String) -> void:
	if not condition:
		failed += 1
		print("FAILED: ", text)


func _world() -> World:
	var world := World.new()
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.new_game(charts[0], {"seed": 1540, "level": 0})
	world.reports.clear()
	for port in world.ports:
		port["owner"] = "neutral"
		for index in (port["plots"] as Array).size():
			port["plots"][index] = ""
			port["plot_owners"][index] = ""
			port["plot_ruins"][index] = ""
	return world


func _site(world: World, port: Dictionary, plot: int, builder: String) -> void:
	port["plots"][plot] = str(world.goods.keys()[0])
	port["plot_owners"][plot] = builder


func _table() -> void:
	var world := _world()
	var france := Balance.owner_for(1)
	var spain := Balance.owner_for(2)
	world.resent(france, spain)
	_expect(world.resentment_of(france, spain) == 10 and world.resentment_of(spain, france) == 0, "row wronged, column aggressor")
	_expect(world.most_wronged() == "", "under 20 names nobody")
	world.resent(france, spain)
	_expect(world.most_wronged() == france and world.worst_foe(france) == spain, "20 names the most wronged")
	world._cool_resentment()
	_expect(world.resentment_of(france, spain) == 19, "a month takes off 1")
	var battle := BattleSim.setup(world, {"ships": []}, spain, {"ships": []}, france, {})
	_expect(battle != null and world.resentment_of(france, spain) == 29, "a battle adds 10 for the defender")


func _nation() -> void:
	var world := _world()
	var france := Balance.owner_for(1)
	var home: Dictionary = world.ports[0]
	var small: Dictionary = world.ports[1]
	home["owner"] = france
	small["owner"] = france
	_site(world, home, 0, "player")
	_site(world, home, 1, "player")
	_site(world, small, 0, "player")
	ProductionAI.burn_sites(world, france)
	_expect(str(home["plots"][0]) != "", "no grudge, no burning")
	world.resent(france, "player")
	Diplomacy._mark(world, france, "peace", "player", true)
	ProductionAI.burn_sites(world, france)
	_expect(str(home["plots"][0]) != "", "peace protects the sites")
	Diplomacy._mark(world, france, "peace", "player", false)
	ProductionAI.burn_sites(world, france)
	_expect(str(home["plots"][0]) == "" and str(home["plots"][1]) == "" and str(small["plots"][0]) != "", "the dearest port within the difference burns")
	_expect(str(home["plot_ruins"][0]) != "" and str(home["plot_owners"][0]) == "", "it leaves ruins")
	_expect(world.resentment_of("player", france) == 10, "the victim resents it")
	var heard := false
	for report in world.reports:
		var body: Variant = World.kept(report, "body")
		heard = heard or (body is Array and body[0] == "news" and body[1] == "Prodkill")
	_expect(heard, "[Prodkill]")
	world = _world()
	home = world.ports[0]
	home["owner"] = france
	var far: Dictionary = world.ports[1]
	far["owner"] = "player"
	_site(world, home, 0, "player")
	_site(world, far, 0, france)
	_site(world, far, 1, france)
	world.resent(france, "player")
	ProductionAI.burn_sites(world, france)
	_expect(str(home["plots"][0]) != "", "not while its own sites there are worth more")


func _pirates() -> void:
	var world := _world()
	var den: Dictionary = world.ports[0]
	den["owner"] = Planner.PIRATES
	_site(world, den, 0, "player")
	ProductionAI.burn_sites(world, Planner.PIRATES)
	_expect(str(den["plots"][0]) == "", "the pirates burn all they find")

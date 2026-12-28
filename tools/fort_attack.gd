extends SceneTree

## A computer port attack, over a number of seeds:
## - "dublin": ten ships like save 2's Flåte A (2698 men, 430 cannons) against Dublin's fort
##   (225 men, 999 shot, 15 cannons), computer against computer, so fought unseen on level 8.
## - "seen": the same fight as watched in DOSBox on 2026-12-18: the attacker is the human
##   ("player") under Computerkampf, so the fight is shown, on Dublin's own level 9 (Østersjøen),
##   with the fort's cell 58 on land and the attackers on 278, 324, 348, ….
## - "james": four pirate ships (54 guns, about 500 men) against Fort James (3 guns, 154 men,
##   256 shot), computer against computer, as logged from seed 3.
## - "james13": the original's own first attack on Fort James, from the 10-year trace's saves
##   (.shots/dosbox/hist10 m35, month 25): the pirates' three ships as the save holds them (gun
##   type 0, morale 3, their stores) against the fort's 3 type-2 guns, 562 shot and 119 men. By
##   the next save (m36, month 26) the original's fort has 499 shot and 91 men and the pirates'
##   fleet is empty, none of its three names left in the save. The fort's places (+0x136, the
##   save's byte 201 after the port's name) are 3, read 2026-12-20 (#15).
## For each fight: the result, the clock, how near the ships came to the fort (closest and
## where each opened fire on it, by BattleSim.gap, the distance the chase measures), how far
## inside its own opening reach each came, ships out, and the fort's damage and garrison after.
## Flåte A's gun types are the save's (original 2: R 2285, opening reach 169; 1: 135; the fluyt's
## 0: 96). Fort James's pirates are a guess at the original's own: type 1 (reach 135).
## Run: Godot --headless --path . -s tools/fort_attack.gd [-- dublin|seen|james|james13] [trials]
## [passes a tick: the unseen loop's, or for "seen" the shown loop's at level 9 (0: 2 units a pass)]

const FIGHTS := {
	"dublin": {
		"chart": 0, "port": 0, "owner": "england",
		"fort": {"fort_level": 15, "fort_garrison": 225, "fort_cannons": 15, "fort_shot": 999},
		# Flåte A as save 2 (oldgame-no/HAVETS/GAMES/2.SAV) holds it: hull, crew, guns, the
		# remake's gun type (the original's + 1) and shot.
		"ships": [
			["galleon", 377, 52, 3, 986], ["galleon", 333, 49, 3, 930], ["galleon", 309, 50, 3, 949],
			["galleon", 211, 50, 2, 949], ["galleon", 271, 50, 3, 948], ["fluyt", 45, 12, 1, 288],
			["galleon", 373, 49, 3, 929], ["frigate", 236, 40, 2, 758], ["galleon", 383, 50, 3, 933],
			["corvette", 160, 28, 2, 508],
		],
	},
	"james13": {
		"chart": 0, "port": -1, "port_name": "Fort James", "owner": "pirates",
		"fort": {"fort_level": 3, "fort_gun_type": 2, "fort_garrison": 119, "fort_cannons": 3, "fort_shot": 562},
		# hull, crew, guns, the remake's gun type, shot, stores, morale (m35's Charleston,
		# Antoinette and Saint Marie).
		"ships": [
			["corvette", 114, 14, 1, 350, 861, 3], ["frigate", 174, 20, 1, 500, 2835, 3],
			["brig", 56, 6, 1, 150, 571, 3],
		],
	},
	"james": {
		"chart": 0, "port": 0, "owner": "pirates",
		"fort": {"fort_level": 6, "fort_garrison": 154, "fort_cannons": 3, "fort_shot": 256},
		"ships": [
			["corvette", 140, 14, 2, 350], ["brig", 90, 10, 2, 250], ["frigate", 170, 20, 2, 500],
			["brig", 100, 10, 2, 250],
		],
	},
}


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var which := str(args[0]) if args.size() > 0 else "dublin"
	var trials := int(args[1]) if args.size() > 1 else 10
	# Passes of the loop for each BIOS tick, the machine's: unseen BattleSim.UNSEEN_PASSES; for
	# "seen" BattleSim.seen_passes at level 9, the game's SHOWN_PASSES, where 0 is the fixed pass of
	# 2 units.
	var passes := int(args[2]) if args.size() > 2 else (BattleSim.SHOWN_PASSES if which == "seen" else BattleSim.UNSEEN_PASSES)
	var setup: Dictionary = FIGHTS["dublin" if which == "seen" else which].duplicate(true)
	if which == "seen":
		setup["chart"] = 10
		setup["port"] = -1
		setup["owner"] = "player"
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var wins := 0
	# Sums over the trials: ships out, the fort's damage, garrison and shot after, the clock.
	var sums := [0, 0, 0, 0, 0]
	var closest_all: Array = []
	var opened_all: Array = []
	for trial in trials:
		var world := World.new()
		world.load_campaign("res://src/data/campaign.json")
		world.apply_chart(charts[int(setup["chart"])])
		seed(trial + 101)
		world.rng.seed = trial + 101
		var port: Dictionary = world.ports[int(setup["port"])] if int(setup["port"]) >= 0 else {}
		if port.is_empty():
			for each: Dictionary in world.ports:
				if str(each.get("name", "")) == str(setup.get("port_name", "Dublin")):
					port = each
		port["owner"] = "spain"
		for key in setup["fort"]:
			port[key] = setup["fort"][key]
		port["fort_damage"] = 0
		port["fort_morale"] = 0
		var ships: Array = []
		for row in setup["ships"]:
			var stores := int(row[5]) if row.size() > 5 else 3000
			var spirit := int(row[6]) if row.size() > 6 else 0
			ships.append({"type": row[0], "name": "S%d" % ships.size(), "crew": row[1], "guns": row[2], "gun_type": row[3], "shot": row[4], "provisions": stores, "morale": spirit, "damage": 0, "leaks": 0, "sail": 0})
		var battle := BattleSim.setup(world, {"ships": ships}, str(setup["owner"]), {}, "spain", port)
		# Computerkampf on both sides; setup leaves auto_sides set.
		battle.kraken_battle = false
		if which == "seen":
			battle.seen_passes = passes
		elif "unseen_passes" in battle:
			battle.unseen_passes = passes
		var fort := -1
		for index in battle.units.size():
			if bool(battle.units[index]["fort"]):
				fort = index
		if trial == 0:
			print("%s: level %d, fort cell %d, unseen %s, wind %d" % [which, int(battle.level.get("level", 0)), battle.cell_at(battle.units[fort]["pos"]), battle.unseen, battle.wind])
		var closest: Array = []
		var opened: Array = []
		for unit in battle.units:
			closest.append(INF)
			opened.append(-1)
		var seen := 0
		for step in 400000:
			battle.tick()
			for index in battle.units.size():
				if index == fort:
					continue
				var unit: Dictionary = battle.units[index]
				if battle.out_of_fight(unit):
					continue
				closest[index] = minf(closest[index], battle.gap(unit, battle.units[fort]))
			while seen < battle.events.size():
				var event: Dictionary = battle.events[seen]
				seen += 1
				if str(event.get("kind", "")) == "fire" and int(event["target"]) == fort and int(opened[int(event["shooter"])]) < 0:
					opened[int(event["shooter"])] = battle.gap({"pos": event["from"]}, battle.units[fort])
			if battle.result != -1:
				break
		var out := 0
		var near: Array = []
		var fired_at: Array = []
		for index in battle.units.size():
			if index == fort:
				continue
			if battle.out_of_fight(battle.units[index]):
				out += 1
			near.append(roundi(closest[index]))
			if int(opened[index]) >= 0:
				fired_at.append(opened[index])
		near.sort()
		fired_at.sort()
		if battle.result == BattleSim.ATTACKER_WON:
			wins += 1
		for which_sum in 5:
			sums[which_sum] += [out, int(port.get("fort_damage", 0)), int(port.get("fort_garrison", 0)), int(port.get("fort_shot", 0)), battle.clock][which_sum]
		closest_all.append_array(near)
		opened_all.append_array(fired_at)
		print("%s seed %d: result %d at clock %d, ships out %d/%d, fort damage %d garrison %d shot %d; closest %s; opened fire on the fort at %s; beyond the reach %s" % [
			which, trial + 101, battle.result, battle.clock, out, ships.size(), int(port.get("fort_damage", 0)),
			int(port.get("fort_garrison", 0)), int(port.get("fort_shot", 0)), near, fired_at, _beyond(battle, fort, closest)])
	closest_all.sort()
	opened_all.sort()
	print("%s: attacker won %d of %d; closest median %s; opened fire median %s (of %d ships that fired on the fort)" % [
		which, wins, trials, _median(closest_all), _median(opened_all), opened_all.size()])
	print("%s, %d passes a tick: means of %d: ships out %.1f, fort damage %.1f, garrison %.1f, shot %.1f, clock %.0f" % [
		which, passes, trials, sums[0] / float(trials), sums[1] / float(trials), sums[2] / float(trials), sums[3] / float(trials), sums[4] / float(trials)])
	quit(0)


## How far inside its own opening reach each ship came (reach less closest), by ship.
func _beyond(battle: BattleSim, fort: int, closest: Array) -> Array:
	var out: Array = []
	for index in battle.units.size():
		if index != fort:
			out.append(battle.open_reach(battle.units[index]) - roundi(closest[index]))
	return out


func _median(values: Array) -> String:
	if values.is_empty():
		return "-"
	return str(values[values.size() / 2])

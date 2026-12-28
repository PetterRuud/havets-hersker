extends SceneTree

# The computers' rounds run a slice a frame (World.run_rounds with a time budget), and a step of a
# nation's fleets stops at the slice's end and goes on from the next fleet. Split that finely the
# game must come out the same as run whole: the same gold, fleets and positions.
func _initialize() -> void:
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var whole := _play(charts, 0)
	var sliced := _play(charts, 1)
	var failed := []
	if whole != sliced:
		var a: Array = whole.split("\n")
		var b: Array = sliced.split("\n")
		for i in mini(a.size(), b.size()):
			if a[i] != b[i]:
				failed.append("first difference: %s / %s" % [a[i], b[i]])
				break
	if whole.count("\n") < 6:
		failed.append("too little was played to compare")
	print("ROUND SLICES " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


func _play(charts: Array, budget: int) -> String:
	var w := World.new()
	w.new_game(charts[10], {"map": 10, "year": 1500, "seed": 7, "level": 2})
	w.battle_screens = false
	w.spread_rounds = true
	for r in 6:
		while not w.rounds_open:
			w.tick_step()
		while w.rounds_open:
			w.run_rounds(budget)
		w.reports.clear()
	var lines := []
	for owner in ["france", "spain", "portugal"]:
		var n: Dictionary = w.nations[owner]
		lines.append("%s gold %d" % [owner, int(n["gold"])])
		for f in FleetAI.nation_fleets(n):
			lines.append("  %s %s %s %s %d" % [f.get("id"), f.get("port_id", ""), f.get("dest_id", ""), str(f.get("segment", "")), (f.get("ships", []) as Array).size()])
	return "\n".join(lines)

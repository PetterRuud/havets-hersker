extends SceneTree

# The battle map's path search (1.0 FUN_000229a0, 1.3 0xa4b60) and FUN_0003c6d0's choice
# between the way past the ships and the way through them.
# It needs nothing of the original's.
func _initialize() -> void:
	var failed := []
	var battle := BattleSim.new()
	var cells: Array = []
	for row in BattleSim.ROWS:
		for col in BattleSim.COLS:
			var edge := row == 0 or col == 0 or row == BattleSim.ROWS - 1 or col == BattleSim.COLS - 1
			cells.append(4 if edge else BattleSim.SEA)
	battle.level = {"cells": cells}
	battle.units = []
	var from := _cell(5, 3)
	var goal := _cell(5, 8)

	# Calm: the straight run along the row.
	var path := battle._search(0, from, goal, true)
	if path != [_cell(5, 4), _cell(5, 5), _cell(5, 6), _cell(5, 7), goal]:
		failed.append("calm: %s" % [_rc(path)])

	# Wind 2 makes a step to the right (direction 2) cost 1000: the way zigzags up and down.
	battle.wind = 2
	path = battle._search(0, from, goal, true)
	if path.is_empty() or int(path[-1]) != goal:
		failed.append("wind: no way %s" % [_rc(path)])
	var last := from
	for cell in path:
		if int(cell) == last + 1:
			failed.append("wind: a step straight into the wind at %s" % [_rc([cell])])
		last = int(cell)
	battle.wind = 0

	# A wall across column 6 with a gap at row 9: the way goes round through the gap.
	for row in range(1, BattleSim.ROWS - 1):
		if row != 9:
			cells[_cell(row, 6)] = 1
	path = battle._search(0, from, goal, true)
	if not path.has(_cell(9, 6)):
		failed.append("wall: not through the gap %s" % [_rc(path)])
	for row in range(1, BattleSim.ROWS - 1):
		cells[_cell(row, 6)] = BattleSim.SEA

	# A ship in the way: the marked search goes round it, and FUN_0003c6d0 keeps that way, as it
	# is not more than twice as long.
	battle.units = [
		{"pos": BattleSim.cell_center(from), "state": BattleSim.FIGHTING},
		{"pos": BattleSim.cell_center(_cell(5, 6)), "state": BattleSim.FIGHTING},
	]
	path = battle._path(0, from, goal, true)
	if path.has(_cell(5, 6)) or path.is_empty() or int(path[-1]) != goal:
		failed.append("ship: not round it %s" % [_rc(path)])
	# Next to a ship as the goal: the way ends beside it.
	path = battle._path(0, from, _cell(5, 6), false)
	if path.is_empty() or path.has(_cell(5, 6)) or not BattleSim.neighbours(_cell(5, 6)).has(int(path[-1])):
		failed.append("beside: %s" % [_rc(path)])

	if failed.is_empty():
		print("BATTLE PATH OK")
	else:
		print("BATTLE PATH FAIL ", failed)
	quit(0 if failed.is_empty() else 1)


func _cell(row: int, col: int) -> int:
	return row * BattleSim.COLS + col


func _rc(path: Array) -> Array:
	var out := []
	for cell in path:
		out.append(Vector2i(int(cell) / BattleSim.COLS, int(cell) % BattleSim.COLS))
	return out

extends SceneTree

## Issue #66: the harbor of "Grafikk: ny" shows the fort in the original's seven sizes. The picture is
## HFORT(places / 2, held to 1..7) by FUN_00045910, in its six damage frames, in scaffolding or in ruins (its
## last damage frame, burning), and HFORT0's building site where the first place is ordered.

const HarborView := preload("res://src/view/port/harbor.gd")
## Places to HFORT's number.
const SIZE_OF := {1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 3, 7: 3, 8: 4, 9: 4, 10: 5, 11: 5, 12: 6, 13: 6, 14: 7, 15: 7, 20: 7}
## Damage to the frame: each frame's first and last value.
const STATE_OF := {0: 0, 19: 0, 20: 1, 34: 1, 35: 2, 49: 2, 50: 3, 64: 3, 65: 4, 79: 4, 80: 5, 98: 5, 99: 5}

var failed: Array = []


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed.append(what)


func _initialize() -> void:
	var was_scenes := GraphicsOptions.scenes
	GraphicsOptions.scenes = true
	var game = load("res://src/view/game.tscn").instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	game._start_menu.settings.merge({"map": 0, "year": 1540, "seed": 1540}, true)
	game._start_menu.fresh = true
	game._start_menu.new_game.emit(game._start_menu.settings.duplicate(true))
	game._start_menu.click(Vector2(100, 228))
	for _i in 6:
		await process_frame
	var world: World = game.world
	var port: Dictionary = world.port_by_id(game.current_port_id)
	game._show_harbor(game.current_port_id)
	for level: int in SIZE_OF:
		for damage: int in STATE_OF:
			port.merge({"fort_level": level, "fort_ordered": level, "fort_damage": damage, "fort_repairing": false}, true)
			_shown(game, "%d/%d" % [SIZE_OF[level], STATE_OF[damage]], "%d places, damage %d" % [level, damage])
			_check((game.harbor._fit.get_node_or_null("Fire") != null) == (damage >= 99), "%d places, damage %d: the fire" % [level, damage])
		port.merge({"fort_ordered": level + 1, "fort_damage": 0}, true)
		_shown(game, "%d/building" % SIZE_OF[level], "%d places, one ordered" % level)
		port.merge({"fort_ordered": level, "fort_damage": 40, "fort_repairing": true}, true)
		_shown(game, "%d/building" % SIZE_OF[level], "%d places under repair" % level)
	port.merge({"fort_level": 0, "fort_ordered": 2, "fort_damage": 0, "fort_repairing": false}, true)
	_shown(game, "0/building", "a first place ordered")
	port["fort_ordered"] = 0
	_shown(game, "none", "no fort")
	GraphicsOptions.scenes = was_scenes
	print("FORT SIZES " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


## The harbor drawn again has the fort's part under its button, and lights it under the mouse.
func _shown(game: Node, state: String, when: String) -> void:
	var harbor = game.harbor
	harbor._signature = ""
	harbor.refresh(game.world, game.current_port_id)
	var forts: Array = harbor._fit.find_children("*", "HarborPart", true, false).filter(func(part: HarborPart) -> bool: return str(part.get_meta("part")).begins_with("fort/"))
	if state == "none":
		_check(forts.is_empty(), "%s shows a fort" % when)
		return
	var shown := forts.map(func(part: HarborPart) -> String: return str(part.get_meta("part")).trim_prefix("fort/"))
	_check(shown == [state], "%s shows %s, not %s" % [when, shown, state])
	if shown != [state]:
		return
	var part: HarborPart = forts[0]
	var button := part.get_parent() as TextureButton
	_check(button.self_modulate.a == 0.0 and button.position == HarborView.FORT_ORIGIN and button.size == Vector2(HarborView.FORT_SIZE), "%s: the button is not the original's, unseen" % when)
	_check(Rect2(part.global_position, part.size * part.get_global_transform().get_scale()).intersects(button.get_global_rect()), "%s: the fort is not at its button" % when)
	button.mouse_entered.emit()
	_check(part.lit, "%s does not light up" % when)
	button.mouse_exited.emit()
	_check(not part.lit, "%s stays lit" % when)

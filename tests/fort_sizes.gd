extends SceneTree

## Issue #66: the painted harbor of "Grafikk: ny" shows the fort in the original's seven sizes. The
## picture is HFORT(places / 2, held to 1..7) by FUN_00045910, in its six damage frames, in scaffolding
## or in ruins, and HFORT0's building site where the first place is ordered; each with its lit twin.

const HarborView := preload("res://src/view/port/harbor.gd")
## Places to HFORT's number.
const SIZE_OF := {1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 3, 7: 3, 8: 4, 9: 4, 10: 5, 11: 5, 12: 6, 13: 6, 14: 7, 15: 7, 20: 7}
## Damage to the state's name: each frame's first and last value.
const STATE_OF := {0: "intact", 19: "intact", 20: "stage1", 34: "stage1", 35: "stage2", 49: "stage2", 50: "stage3", 64: "stage3", 65: "stage4", 79: "stage4", 80: "stage5", 98: "stage5", 99: "ruin"}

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
	_check(HarborView.painted_buildings(), "the painted buildings are not there")
	for level: int in SIZE_OF:
		for damage: int in STATE_OF:
			port.merge({"fort_level": level, "fort_ordered": level, "fort_damage": damage, "fort_repairing": false}, true)
			_shown(game, "%d/%s" % [SIZE_OF[level], STATE_OF[damage]], "%d places, damage %d" % [level, damage])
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


## The harbor drawn again lays the patch over the picture, and lights its twin under the mouse.
func _shown(game: Node, patch: String, when: String) -> void:
	var harbor = game.harbor
	harbor._signature = ""
	harbor.refresh(game.world, game.current_port_id)
	var path: String = HarborView.PAINTED % ["fort", patch]
	_check(ResourceLoader.exists(path), "%s is not there" % path)
	var rect: TextureRect = harbor._patches.get("fort")
	_check(rect != null and rect.visible and rect.texture == Style.art(path), "%s does not show %s" % [when, patch])
	harbor._light_patch("fort", true)
	var twin: String = HarborView.PAINTED % ["fort", patch + "_lit"]
	if patch == "none":
		_check(not harbor._lit_rect.visible, "an empty site lights up")
	else:
		_check(ResourceLoader.exists(twin) and harbor._lit_rect.visible and harbor._lit_rect.texture == Style.art(twin), "%s does not light %s" % [when, twin])
	harbor._light_patch("fort", false)

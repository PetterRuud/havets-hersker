extends SceneTree

## The ships in the harbor of "Grafikk: ny" fly the flag of their owner, the one the boards show (Balance.flag_sheet
## and flag_frame): the hulls for sale the port's owner's, the chosen fleet the player's, on every
## chart's set of flags, and after another country has taken the chair.
## A part of the cloth that is the field's colour, by the set and the country.
const FIELDS := {
	"": [Color(0.85, 0.85, 0.83), Color(0.12, 0.12, 0.6), Color(0.72, 0.03, 0.03), Color(0.72, 0.03, 0.03)],
	"_n": [Color(0.85, 0.85, 0.83), Color(0.08, 0.35, 0.65), Color(0.72, 0.03, 0.08), Color(0.75, 0.1, 0.07)],
}
const FIELD_AT := Vector2(0.2, 0.03)


func _initialize() -> void:
	var failed := []
	await process_frame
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
	var harbor = game.harbor
	var port_id: String = game.current_port_id
	world.port_by_id(port_id).merge({"has_shipyard": true, "yard_work": {"brig": 1}}, true)
	var ship := {"type": "galleon", "crew": 40, "guns": 2, "gun_type": 1, "shot": 17, "morale": 0, "provisions": 400, "leaks": 0, "damage": 0, "cargo": {}, "sail": 0}
	world.fleets.append({"id": "fleet-1", "name": "A", "color": Color.WHITE, "port_id": port_id, "dest_id": "", "lane": [], "wind": 1.0, "segment": 0, "segment_progress": 0.0, "order": {}, "ships": [ship]})
	harbor.selected_fleet = "fleet-1"
	var was := [Balance.flag_set, Balance.player_nation]
	for flags: String in ["", "_n", "_x"]:
		Balance.flag_set = flags
		var seen := {}
		for nation in 4:
			Balance.player_nation = nation
			var abroad := Balance.owner_for((nation + 1) % 4)
			for holder: String in ["player", abroad, "neutral"]:
				world.port_by_id(port_id)["owner"] = holder
				harbor._signature = ""
				harbor.refresh(world, port_id)
				for each: Array in [["hull/brig", holder], ["fleet/galleon", "player"]]:
					var got := _sheet_and_frame(harbor, each[0])
					var due := [Balance.flag_sheet("_small"), Balance.flag_frame(each[1])]
					if got != due:
						failed.append("%s of %s, %d in the chair: %s, not %s" % [each[0], each[1], nation, got, due])
			var picture := HarborPart.flag_picture(Balance.flag_sheet("_small"), nation).get_image()
			seen[picture.get_data().hex_encode().hash()] = true
			if FIELDS.has(flags):
				var field := picture.get_pixelv(Vector2i(FIELD_AT * Vector2(picture.get_size())))
				var due: Color = FIELDS[flags][nation]
				if maxf(maxf(absf(field.r - due.r), absf(field.g - due.g)), absf(field.b - due.b)) > 0.15:
					failed.append("flag %d of set '%s' is %s, not %s" % [nation, flags, field, due])
		if seen.size() != 4:
			failed.append("set '%s' has %d flags" % [flags, seen.size()])
	Balance.flag_set = was[0]
	Balance.player_nation = was[1]
	print("SHIP FLAGS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)


## Which flag a ship of the harbor flies.
func _sheet_and_frame(harbor: Node, part: String) -> Array:
	for node: Node in harbor._fit.find_children("*", "HarborPart", true, false):
		if str(node.get_meta("part")) == part:
			return node.get_node("Flag").get_meta("flag") if node.has_node("Flag") else []
	return []

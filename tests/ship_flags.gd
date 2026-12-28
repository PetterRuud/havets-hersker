extends SceneTree

## The 3D ships of the harbor fly the flag of their owner, the one the boards show (Balance.flag_sheet
## and flag_frame): the hulls for sale the port's owner's, the chosen fleet the player's, on every
## chart's set of flags, and after another country has taken the chair.
const PLACE := Rect2(118, 297, 44, 77)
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
	var was := [Balance.flag_set, Balance.player_nation]
	for flags: String in ["", "_n", "_x"]:
		Balance.flag_set = flags
		var seen := {}
		for nation in 4:
			Balance.player_nation = nation
			var abroad := Balance.owner_for((nation + 1) % 4)
			for holder: String in ["player", abroad, "neutral"]:
				var scene := HarborScene.new()
				scene.picture_mode = true
				scene.holder = holder
				root.add_child(scene)
				scene.show_moored([["moor:brig", "brig", PLACE]])
				scene.show_fleet([["fleet:0", "galleon", PLACE]])
				for each: Array in [["moor:brig", holder], ["fleet:0", "player"]]:
					var got := _sheet_and_frame(scene, each[0])
					var due := [Balance.flag_sheet("_small"), Balance.flag_frame(each[1])]
					if got != due:
						failed.append("%s of %s, %d in the chair: %s, not %s" % [each[0], each[1], nation, got, due])
				scene.light("fleet:0", true)
				if _sheet_and_frame(scene, "fleet:0")[1] != nation:
					failed.append("lit, another flag")
				scene.free()
			var picture := HarborScene.flag_picture(Balance.flag_sheet("_small"), nation).get_image()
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


## Which flag of HarborScene's a ship flies.
func _sheet_and_frame(scene: HarborScene, part: String) -> Array:
	var flag := (scene._parts[part] as Node).get_node("Flag") as MeshInstance3D
	for key: String in HarborScene._flag_materials:
		if flag.material_override in HarborScene._flag_materials[key]:
			return [key.get_slice("|", 0), int(key.get_slice("|", 1))]
	return []

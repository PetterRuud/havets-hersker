extends SceneTree

## Makes the pack the game shows the original from (src/original/), from a copy of version 1.3.
##   godot --headless --path . -s tools/import_original.gd [-- <the copy>]
## Without one it reads oldgame-no/CD. The pack is user://original/original.pck, which the game loads only where
## assets/ does not hold the decoded files (original_files.gd).

const COPY := "res://oldgame-no/CD"


func _initialize() -> void:
	var given := OS.get_cmdline_user_args()
	quit(OriginalPrepare.run(given[0] if not given.is_empty() else ProjectSettings.globalize_path(COPY)))

extends SceneTree

## Tells tools/run_tests.sh whether the original's files are here, decoded or from an import.


func _initialize() -> void:
	print("ORIGINAL ", "READY" if OriginalPack.is_ready() else "MISSING")
	quit()

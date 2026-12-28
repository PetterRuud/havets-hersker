extends Node

## Autoload, the first of them: puts what was made from the player's copy (OriginalImport) under the
## paths the game asks for, before anything asks. A checkout or a build that still holds the decoded
## files uses those, so an old import never covers them.


func _init() -> void:
	if not FileAccess.file_exists(OriginalPack.DECODED) and FileAccess.file_exists(OriginalPack.file()):
		ProjectSettings.load_resource_pack(OriginalPack.file())

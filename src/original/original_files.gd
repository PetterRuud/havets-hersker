extends Node

## Autoload, the first of them: puts what was made from the player's copy (OriginalImport) under the
## paths the game asks for, before anything asks. A checkout or a build that still holds the decoded
## files uses those, so an old import never covers them. Where another copy is to take the old one's place
## (Start.SETUP), the first screen loads what is made.


func _init() -> void:
	if not OS.get_cmdline_user_args().has("--setup"):
		OriginalPack.load_made()

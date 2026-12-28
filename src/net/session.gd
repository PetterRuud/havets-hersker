class_name Session
extends RefCounted

## Where the view's commands go (notes/multiplayer.md). The view never applies a command
## itself: it submits it here and gets "" or a refusal back.
## The command is applied to the world on this machine at once: alone, in hot seat, and online,
## where the world is passed to the machine whose player has the turn (Game._hand_over).

var world: World


func _init(p_world: World = null) -> void:
	world = p_world


## Applies the command, or hands it on. Returns "" or the refusal.
func submit(command: Object) -> String:
	if world == null:
		return GameText.ui("No game is running.")
	var refused := str(command.apply(world))
	# 1.3's chart pass runs between any two of the player's actions (0x9d1a0 → 0x9bc80): an order's
	# carried object that no ship bears any more fails the order (issue #64).
	world.missions.check_object(world)
	return refused


## True when this machine runs the rules: the clock, the computers and the month's end.
func runs_rules() -> bool:
	return true

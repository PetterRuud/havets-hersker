extends SceneTree

# notes/multiplayer.md, step 1: every command goes to plain data and back unchanged, and
# what a peer sends that is not a command's own is refused.
# It needs nothing of the original's.
func _initialize() -> void:
	var failed := []
	var kinds := Commands.kinds()
	if kinds.size() < 38:
		failed.append("only %d kinds" % kinds.size())
	for name in kinds.keys():
		var command: Object = (kinds[name] as GDScript).new()
		# Fill each field with something other than its default.
		for property in command.get_property_list():
			if not int(property["usage"]) & PROPERTY_USAGE_SCRIPT_VARIABLE:
				continue
			var value: Variant = command.get(property["name"])
			match typeof(value):
				TYPE_STRING: command.set(property["name"], "x-" + str(property["name"]))
				TYPE_INT: command.set(property["name"], 7)
				TYPE_FLOAT: command.set(property["name"], 2.5)
				TYPE_BOOL: command.set(property["name"], not value)
				TYPE_ARRAY: command.set(property["name"], [Vector2(1, 2), 3])
				TYPE_DICTIONARY: command.set(property["name"], {"kind": "move", "n": 4})
		var wire := Commands.to_wire(command)
		if str(wire["kind"]) != str(name):
			failed.append("%s named %s" % [name, wire["kind"]])
			continue
		# Through the bytes an RPC would carry.
		var back: Object = Commands.from_wire(bytes_to_var(var_to_bytes(wire)))
		if back == null or back.get_script() != kinds[name] or Commands.to_wire(back) != wire:
			failed.append("%s did not come back" % name)
	if Commands.from_wire({"kind": "Nothing", "fields": {}}) != null:
		failed.append("an unknown kind was taken")
	if Commands.from_wire({"kind": "BuyGood", "fields": {"amount": "lots"}}) != null:
		failed.append("a wrong type was taken")
	if Commands.from_wire({"kind": "BuyGood", "fields": {"gold": 5}}) != null:
		failed.append("a foreign field was taken")
	if Commands.from_wire("BuyGood") != null:
		failed.append("a string was taken")
	print("COMMAND WIRE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

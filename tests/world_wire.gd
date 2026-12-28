extends SceneTree

# notes/multiplayer.md, step 1: a world sent as bytes arrives the same and plays on, a second
# sending applies over the first, and bytes that are not a world are refused.
func _initialize() -> void:
	var failed := []
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	var host := World.new()
	host.new_game(charts[0], {"map": 0, "year": 1540, "seed": 11, "level": 2})
	for step in 3 * Balance.ROUND_STEPS:
		host.tick_step()
	var bytes := SaveGame.to_bytes(host)
	if bytes.size() > 64 * 1024:
		failed.append("%d bytes" % bytes.size())
	var client := World.new()
	var err := SaveGame.apply_bytes(client, charts, bytes)
	if err != "":
		failed.append("apply: %s" % err)
	elif SaveGame.state_of(client) != SaveGame.state_of(host):
		failed.append("the world changed on the way")
	# The host plays on; the next sending lands on the client's world in place.
	for step in Balance.ROUND_STEPS:
		host.tick_step()
	err = SaveGame.apply_bytes(client, charts, SaveGame.to_bytes(host))
	if err != "" or SaveGame.state_of(client) != SaveGame.state_of(host):
		failed.append("the second sending differs: %s" % err)
	# The client's copy can run on its own (it never needs to, but nothing in it is broken).
	for step in 8:
		client.tick_step()
	var before := SaveGame.state_of(client)
	for junk in [PackedByteArray(), "nonsense".to_utf8_buffer(), var_to_bytes({"version": 99}).compress(FileAccess.COMPRESSION_DEFLATE), var_to_bytes([1, 2]).compress(FileAccess.COMPRESSION_DEFLATE)]:
		if SaveGame.apply_bytes(client, charts, junk) == "":
			failed.append("junk was taken")
	if SaveGame.state_of(client) != before:
		failed.append("junk changed the world")
	print("WORLD WIRE " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

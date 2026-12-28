extends SceneTree

func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	var charts: Array = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/worlds.json"))["maps"]
	world.apply_chart(charts[0])
	var failed := []
	# The map's owner byte: Portsmouth is England (the player), Cadiz Spain, Nantes France.
	var owners := {}
	for port in world.ports:
		owners[str(port["name"])] = str(port["owner"])
	if owners.get("Portsmouth", "") != "player" or owners.get("Cadiz", "") != "spain" or owners.get("Nantes", "") != "france":
		failed.append("owners %s %s %s" % [owners.get("Portsmouth"), owners.get("Cadiz"), owners.get("Nantes")])
	# Three computer nations with 100000 each.
	if world.nations.size() != 3 or int(world.nations["spain"]["gold"]) != 100000:
		failed.append("nations %s" % str(world.nations.keys()))
	# Flags (FUN_000b83c0): a country in play its own frame, out of play + 4; neutral 10.
	if Balance.flag_frame("player") != 0 or Balance.flag_frame("spain") != 2 or Balance.flag_frame("spain", false) != 6 or Balance.flag_frame("neutral") != 10:
		failed.append("flags")
	# The computer nations bank a score each month too.
	world.update_rank()
	if int(world.nations["spain"]["score_bank"]) <= 0:
		failed.append("nation score")
	# FUN_0012c540: the port bytes stay in 0..99.
	for _i in 50:
		world.drift_port_bytes()
	for port in world.ports:
		if int(port["price_byte"]) < 0 or int(port["price_byte"]) > 99:
			failed.append("drift out of range")
			break
	print("NATIONS " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

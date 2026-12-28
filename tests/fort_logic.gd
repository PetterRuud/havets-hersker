extends SceneTree

## It needs nothing of the original's.

func _initialize() -> void:
	var world := World.new()
	world.load_campaign("res://src/data/campaign.json")
	if world.gold != 100000:
		print("FAIL gold ", world.gold)
		quit(1)
		return
	var port: Dictionary = {}
	for entry in world.ports:
		if int(entry.get("fort_level", 1)) < Balance.fort_cap(0):
			port = entry
			break
	if port.is_empty():
		print("FAIL no fort under the cap")
		quit(1)
		return
	var level := int(port["fort_level"])
	if int(port["fort_cannons"]) != level:
		print("FAIL cannons ", port["fort_cannons"])
		quit(1)
		return
	if Balance.goods_price(800, 0) != 800 or Balance.goods_price(800, 400) != 1400:
		print("FAIL goods ", Balance.goods_price(800, 0), " ", Balance.goods_price(800, 400))
		quit(1)
		return
	if Balance.ship_price(5000, 0) != 5000:
		print("FAIL ship ", Balance.ship_price(5000, 0))
		quit(1)
		return
	if Balance.fort_expand_price(0) != 30000:
		print("FAIL price ", Balance.fort_expand_price(0))
		quit(1)
		return
	var id := str(port["id"])
	var err := Commands.AdjustFort.new(id, "garrison", 1).apply(world)
	if err != "" or world.gold != 99975 or int(port["fort_garrison"]) != 1:
		print("FAIL garrison ", err, " ", world.gold, " ", port["fort_garrison"])
		quit(1)
		return
	err = Commands.AdjustFort.new(id, "shot", 1).apply(world)
	if err != "" or world.gold != 99974 or int(port["fort_shot"]) != 1:
		print("FAIL shot ", err, " ", world.gold)
		quit(1)
		return
	err = Commands.AdjustFort.new(id, "cannons", 1).apply(world)
	if err != "The fort has no place for another cannon." or int(port["fort_cannons"]) != level:
		print("FAIL cannon cap ", err)
		quit(1)
		return
	# FUN_000d1370 with the port's byte +0x14 (FUN_00149e00 gives a nation's port 20).
	var step := Balance.fort_expand_price(int(port.get("price_byte", 0)), world.price_word)
	err = Commands.AdjustFort.new(id, "expand", 1).apply(world)
	if err != "" or world.gold != 99974 - step or int(port["fort_ordered"]) != level + 1:
		print("FAIL expand ", err, " ", world.gold, " ", port["fort_ordered"])
		quit(1)
		return
	if int(port["fort_level"]) != level:
		print("FAIL level moved")
		quit(1)
		return
	err = Commands.AdjustFort.new(id, "expand", -1).apply(world)
	if err != "" or world.gold != 99974 or int(port["fort_ordered"]) != level:
		print("FAIL cancel ", err, " ", world.gold, " ", port["fort_ordered"])
		quit(1)
		return
	err = Commands.AdjustFort.new(id, "expand", 1).apply(world)
	# FUN_0012c5d0 fits the fort out after the new place while the gold passes 20000
	# (FUN_001275d0), so the new place gets its cannon at the armory price.
	var before_fit := 99974 - step
	world.advance_fort_construction()
	if err != "" or world.gold > before_fit or int(port["fort_cannons"]) < level + 1 or int(port["fort_level"]) != level + 1 or int(port["fort_ordered"]) != level + 1:
		print("FAIL build ", err, " ", world.gold, " ", port["fort_level"], " ", port["fort_ordered"])
		quit(1)
		return
	# The fit-out already filled the new place, so another cannon has no room.
	var gold_after := world.gold
	err = Commands.AdjustFort.new(id, "cannons", 1).apply(world)
	if err == "" or int(port["fort_cannons"]) != level + 1 or world.gold != gold_after:
		print("FAIL new cannon ", err, " ", world.gold, " ", port["fort_cannons"])
		quit(1)
		return
	print("FORT OK")
	quit(0)

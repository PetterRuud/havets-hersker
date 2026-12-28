extends SceneTree

## Style.prefetch: upscaled pictures decode on worker threads ahead of use, and art() gives the same
## picture whether it was decoded ahead, still decoding, or not asked for before. Skipped where the
## pictures have not been upscaled: neither assets_hd/ nor the player's machine has them (OriginalSharp).


func _initialize() -> void:
	var failed := []
	Style.use_hd = true
	var ahead := "res://assets/dialogs/question.png"
	var waited := "res://assets/dialogs/warning.png"
	var plain := "res://assets/dialogs/confirm.png"
	for path in [ahead, waited, plain]:
		if not FileAccess.file_exists(Style.hd_file(path)):
			print("PREFETCH SKIPPED: no upscaled ", path)
			quit()
			return
	Style.prefetch([ahead, waited])
	if Style.decoding() != 2:
		failed.append("not queued: %d" % Style.decoding())
	Style.prefetch([ahead])
	if Style.decoding() != 2:
		failed.append("queued twice")
	# One collected by the frame's settle, one asked for at once, one never queued.
	var guard := 0
	while Style.decoding() > 1 and guard < 500:
		guard += 1
		OS.delay_msec(5)
		Style.settle(1)
	var held := Style.art(waited)
	if Style.decoding() != 0:
		failed.append("art() left its decode pending")
	for path in [ahead, waited, plain]:
		var texture := Style.art(path)
		var small: Texture2D = load(path)
		if not texture is CanvasTexture or texture.get_size() != small.get_size():
			failed.append("%s came back %s, not %s" % [path, texture.get_size() if texture != null else null, small.get_size()])
	if Style.art(waited) != held:
		failed.append("not kept")
	Style.prefetch([ahead])
	if Style.decoding() != 0:
		failed.append("a held picture queued again")
	Style.prefetch_folders(["treaty"])
	if Style.decoding() == 0:
		failed.append("folder not queued")
	Style.settle(-1)
	if Style.decoding() != 0:
		failed.append("settle(-1) left %d" % Style.decoding())
	# "Grafikk: ny": what is decoded ahead is the redrawn sheet the look draws, not the upscaled
	# picture it would never show (those stayed decoded and uncollected, 628 MB of them at the start
	# menu, before 2026-12-15), and a switch of the look while a decode is under way leaves nothing.
	var was := GraphicsOptions.scenes
	GraphicsOptions.scenes = true
	var redrawn := "res://assets/dialogs/ships.png"
	var switched := "res://assets/dialogs/fort_board.png"
	var key := Style._key(redrawn)
	if not key.begins_with(Style.NY_KEY) or not FileAccess.file_exists(Style.hd_file(redrawn)):
		failed.append("%s has no redrawn sheet over an upscaled one: %s" % [redrawn, key])
	Style.prefetch([redrawn, switched])
	if Style.decoding() != 2 or not Style._pending.has(key) or Style._pending.has(Style.hd_file(redrawn)):
		failed.append("ny queued %s" % [Style._pending.keys()])
	var sheet := Style.art(redrawn)
	if not sheet is CanvasTexture or sheet.get_size() != (load(redrawn) as Texture2D).get_size() or Style._art[key] != sheet:
		failed.append("ny picture decoded ahead came back %s" % [sheet])
	GraphicsOptions.scenes = false
	Style.settle(-1)
	if Style.decoding() != 0 or not Style._decoded.is_empty():
		failed.append("a switch of the look left %d decoding, %d decoded" % [Style.decoding(), Style._decoded.size()])
	if Style.art(switched) == Style._art.get(Style.NY_KEY + Style.ny_file(switched)) or Style.art(redrawn) == sheet:
		failed.append("the classic look drew a redrawn sheet")
	# A large plain picture (a town's rendered view) is loaded ahead as the engine loads it, and stays
	# the engine's own texture; a small one is left to load().
	GraphicsOptions.scenes = true
	var view := "res://assets/town/ny/views/view01.jpg"
	Style.prefetch([view, "res://assets/ui/font/body.png", "res://assets/none.png"])
	if Style.decoding() != 1 or not Style._pending.has(view):
		failed.append("plain queued %s" % [Style._pending.keys()])
	Style.settle(-1)
	if Style.decoding() != 0 or not Style.art(view) is CompressedTexture2D or Style.art(view) != load(view):
		failed.append("the view loaded ahead is %s" % [Style.art(view)])
	Style.prefetch_folders(["map"])
	if not Style._pending.has(Style.NY_KEY + "res://assets/map/ny/x4/mission_pictures.jpg"):
		failed.append("a folder's redrawn sheet without an upscaled twin is not queued")
	Style.settle(-1)
	if Style.decoding() != 0 or not Style._decoded.is_empty():
		failed.append("the folder left %d decoding, %d decoded" % [Style.decoding(), Style._decoded.size()])
	# A board the budget let go comes back when its folder is asked for again (Game._show_chart).
	var mission := Style.NY_KEY + "res://assets/map/ny/x4/mission_pictures.jpg"
	for _call in 200:
		if Style._art.has(mission):
			Style._drop_art("")
	if Style._art.has(mission) or Style.decoding() != 0:
		failed.append("the mission pictures were not let go")
	Style.prefetch_folders(["map"])
	if not Style._pending.has(mission):
		failed.append("a board let go is not queued again with its folder")
	Style.settle(-1)
	if not Style._art.has(mission) or Style.decoding() != 0:
		failed.append("the board did not come back")
	Style.prefetch_folders(["map"])
	if Style.decoding() != 0:
		failed.append("a folder held whole queued %d again" % Style.decoding())
	GraphicsOptions.scenes = was
	print("PREFETCH " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

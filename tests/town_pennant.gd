extends SceneTree

## The pennant the town puts on a free lot, and over a ruin, once a build button is pressed (FUN_00082390,
## Plots.FLAG_FRAME): the classic look draws the lot sheet's frame 60, "Grafikk: ny" its own
## (tools/comfyui/town/pennant.py) at the cell's size, and over a rendered view the ruin's pennant stays
## on its lot where a free lot's stands.


func _initialize() -> void:
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	game._start_menu.board_open = true
	game._start_menu._accept()
	for _i in 6:
		await process_frame
	var w: World = game.world
	var failed: Array = []
	# A port whose town has two free lots, one of them a ruin.
	var port: Dictionary = {}
	for p in w.ports:
		if (p["plots"] as Array).count("") >= 2 and not (p["produces"] as Array).is_empty():
			port = p
			break
	if port.is_empty():
		print("TOWN PENNANT FAIL no town with two free lots")
		quit(1)
		return
	var id := str(port["id"])
	var lots: Array = port["plots"]
	var free := lots.find("")
	var ruined := lots.find("", free + 1)
	var ruins: Array = []
	ruins.resize(lots.size())
	ruins.fill("")
	ruins[ruined] = str(port["produces"][0])
	port["plot_ruins"] = ruins
	var plots: Node = game.plots
	plots.set_active(true)
	plots.selected_good = str(port["produces"][0])
	var scene: Array = plots._scene_slots(int(port.get("town", -1)))
	for look in [false, true]:
		GraphicsOptions.scenes = look
		plots.refresh(w, id)
		await process_frame
		var name := "ny" if look else "classic"
		var buttons := {}
		for child in plots._slots.get_children():
			if child is TextureButton and not child.is_queued_for_deletion() and child.has_meta("plot_index"):
				buttons[int(child.get_meta("plot_index"))] = child
		var lot: TextureButton = buttons.get(free)
		var ruin: TextureButton = buttons.get(ruined)
		if lot == null or ruin == null:
			failed.append("%s: no button for the free lot or the ruin" % name)
			continue
		var flag: TextureRect = null
		for child in ruin.get_children():
			if child is TextureRect:
				flag = child
		if flag == null:
			failed.append("%s: no pennant over the ruin" % name)
			continue
		for texture in [lot.texture_normal, flag.texture]:
			if look:
				if texture.get_meta(Style.ART_PATH, "") != plots.PENNANT or texture.get_size() != plots.SLOT_SIZE:
					failed.append("ny: the pennant is %s at %s" % [texture, texture.get_size()])
			elif not (texture is AtlasTexture and (texture as AtlasTexture).region.position.x == plots.FLAG_FRAME * plots.SLOT_SIZE.x):
				failed.append("classic: the pennant is not the sheet's frame 60 (%s)" % texture)
		# The ruin's pennant stands on its lot, as a free lot's does.
		var spot: Vector2 = plots._lot_spot(port, ruined, scene)
		if not (ruin.position + flag.position).is_equal_approx(spot):
			failed.append("%s: the ruin's pennant stands at %s, its lot at %s" % [name, ruin.position + flag.position, spot])
	GraphicsOptions.scenes = false
	plots.set_active(false)
	print("TOWN PENNANT " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

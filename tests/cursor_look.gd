extends SceneTree

## The pointers follow "Grafikk": in ny Style.cursor_image takes the redrawn sheets (assets/ui/ny/x4/,
## four times the pixels) and the game makes its cursor again when the look is switched mid-game,
## with the frame and hotspot unchanged; back in classic the original's pointer returns.

func _initialize() -> void:
	var failed: Array = []
	GraphicsOptions.scenes = false
	var classic := Style.cursor_image(Style.CURSOR_ARROW)
	var classic_lot := Style.cursor_image(Style.CURSOR_LOT + 1)
	GraphicsOptions.scenes = true
	var ny := Style.cursor_image(Style.CURSOR_ARROW)
	var ny_lot := Style.cursor_image(Style.CURSOR_LOT + 1)
	if ny.get_size() != Vector2i(32, 32) * Style.NY_SHEET_SCALE:
		failed.append("ny arrow %s" % ny.get_size())
	if ny_lot.get_size() != Style.CURSOR_LOT_SIZE * Style.NY_SHEET_SCALE:
		failed.append("ny lot %s" % ny_lot.get_size())
	var small := ny.duplicate() as Image
	small.resize(classic.get_width(), classic.get_height(), Image.INTERPOLATE_LANCZOS)
	if small.get_data() == classic.get_data():
		failed.append("the ny arrow is the classic one")
	# The battle's second pointer goes through art(), so it is drawn from the same ny sheet.
	var region := Style.cursor_region(Style.CURSOR_RED)
	if region.get_size() != Vector2(32, 32) or not region.atlas is CanvasTexture:
		failed.append("battle pointer %s %s" % [region.get_size(), region.atlas.get_class()])
	GraphicsOptions.scenes = false
	if Style.cursor_image(Style.CURSOR_ARROW).get_data() != classic.get_data():
		failed.append("classic arrow not back")
	if Style.cursor_image(Style.CURSOR_LOT + 1).get_data() != classic_lot.get_data():
		failed.append("classic lot not back")

	# In the game: the drawn pointer (the editor's Game tab) changes with the look at once.
	var game: Node = (load("res://src/view/game.tscn") as PackedScene).instantiate()
	root.add_child(game)
	for _i in 4:
		await process_frame
	game._draw_pointer()
	game._shown_cursor = -1
	await process_frame
	await process_frame
	var before: Image = game._pointer.texture.get_image()
	var hotspot: Vector2 = game._pointer_hotspot
	GraphicsOptions.scenes = true
	await process_frame
	await process_frame
	var after: Image = game._pointer.texture.get_image()
	if not game._cursor_ny or after.get_data() == before.get_data():
		failed.append("the pointer kept the classic look after the switch")
	if game._shown_cursor != Style.CURSOR_ARROW or not game._pointer_hotspot.is_equal_approx(hotspot):
		failed.append("frame %d or hotspot %s changed" % [game._shown_cursor, game._pointer_hotspot])
	if game._pointer.texture_filter != CanvasItem.TEXTURE_FILTER_LINEAR:
		failed.append("the smooth ny pointer is drawn nearest")
	GraphicsOptions.scenes = false
	await process_frame
	await process_frame
	if game._cursor_ny or game._pointer.texture.get_image().get_data() != before.get_data():
		failed.append("the pointer did not go back to classic")
	print("CURSOR LOOK " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

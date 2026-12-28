extends SceneTree

## Style.art: an upscaled picture reports the original's size, in whole and through a sheet, so the
## 640 x 480 layout stands; a picture with none comes back as it was. Skipped where the pictures have not
## been upscaled: neither assets_hd/ nor the player's machine has them (OriginalSharp).

const PANEL := "res://assets/map/fleet_panel.png"
const TOPICS := "res://assets/info/topics.png"


func _initialize() -> void:
	for path: String in [PANEL, TOPICS, "res://assets/ui/cursors.png"]:
		if not FileAccess.file_exists(Style.hd_file(path)):
			print("HD ART SKIPPED: no upscaled ", path)
			quit()
			return
	Style.use_hd = true
	var failed: Array = []
	var plain: Texture2D = load(PANEL)
	var big := Style.art(PANEL)
	if not big is CanvasTexture or big.get_size() != plain.get_size():
		failed.append("panel %s %s" % [big.get_class(), big.get_size()])
	var region := Style.sheet_region(TOPICS, 3, Vector2i(400, 370), 7)
	if region.get_size() != Vector2(400, 370) or not region.atlas is CanvasTexture:
		failed.append("sheet %s" % region.get_size())
	var cursor := Style.cursor_image(Style.CURSOR_DOOR)
	if cursor.get_size() != Vector2i(32, 32) * Style.HD_SCALE:
		failed.append("cursor %s" % cursor.get_size())
	var untouched := Style.art("res://assets/icon.png")
	if untouched is CanvasTexture:
		failed.append("no upscale, but a CanvasTexture")
	Style.use_hd = false
	print("HD ART " + ("OK" if failed.is_empty() else "FAIL " + ", ".join(failed)))
	quit(0 if failed.is_empty() else 1)

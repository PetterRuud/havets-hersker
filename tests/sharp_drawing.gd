extends SceneTree

## The drawing of the sharp pictures (PictureSharpener) on this computer's graphics card, with pictures of
## "Grafikk: ny" made small, once by each recipe. A card or a driver that draws them wrong shows here before a
## player sees it: .github/workflows/release.yml runs this on Direct3D 12 and on Vulkan. It needs a window:
##   Godot --path . -s tests/sharp_drawing.gd [-- <a folder to keep the pictures in>]
## It needs nothing of the original's.

## How far a picture's colours may drift, of 1, as the mean over all its pixels.
const DRIFT := 0.02
## And how far each pixel may be from the picture it was made small from, as a mean: 0.01 to 0.06 on an M1 Pro.
const APART := 0.08
const PICTURES := {
	"board": "res://assets/map/ny/x4/finance_panel.png",
	"picture": "res://assets/menu/ny/x4/board.png",
	"chart": "res://assets/map/ny/x4/mission_panel.png",
	"sprite": "res://assets/battle/ny/x4/ships_0.webp",
	"icon": "res://assets/ui/ny/x4/goods.png",
}
const LONGEST := 1600

var _failed: Array[String] = []


func _initialize() -> void:
	var device := RenderingServer.get_rendering_device()
	if device == null:
		print("SHARP DRAWING SKIPPED: no graphics card without a window")
		quit()
		return
	var sharpener := PictureSharpener.create()
	if sharpener == null:
		print("SHARP DRAWING FAIL\n  no sharpener with a graphics card")
		quit(1)
		return
	var folder := OS.get_cmdline_user_args()
	for kind: String in PictureSharpener.RECIPES:
		var meant := Style.imported_image(PICTURES[kind])
		meant.convert(Image.FORMAT_RGBA8)
		meant = meant.get_region(Rect2i(Vector2i.ZERO, meant.get_size().min(Vector2i(LONGEST, LONGEST)) / 4 * 4))
		var small: Image = meant.duplicate()
		small.resize(meant.get_width() / 4, meant.get_height() / 4, Image.INTERPOLATE_TRILINEAR)
		var began := Time.get_ticks_msec()
		var big := sharpener.sharpen(small, kind)
		if big == null or big.get_size() != meant.get_size():
			_failed.append("%s is not made" % kind)
			continue
		var off := drift(small, big)
		var from := apart(meant, big)
		print("%s: %s in %d ms, drifts by %.4f, %.4f from the picture itself" % [kind, big.get_size(), Time.get_ticks_msec() - began, off, from])
		if not folder.is_empty():
			big.save_png(folder[0].path_join(kind + ".png"))
		if absf(off) >= DRIFT:
			_failed.append("%s drifts by %.3f" % [kind, off])
		if from >= APART:
			_failed.append("%s is %.3f from the picture itself" % [kind, from])
	sharpener.free_all()
	var card := "%s, %s" % [device.get_device_name(), RenderingServer.get_current_rendering_driver_name()]
	print("SHARP DRAWING OK: " + card if _failed.is_empty() else "SHARP DRAWING FAIL: %s\n  %s" % [card, "\n  ".join(_failed)])
	quit(0 if _failed.is_empty() else 1)


## The mean of what the larger picture's colours are above the small one's.
static func drift(small: Image, big: Image) -> float:
	var again: Image = big.duplicate()
	again.resize(small.get_width(), small.get_height(), Image.INTERPOLATE_TRILINEAR)
	return _mean(small, again, func(by: float) -> float: return by)


## The mean of how far each pixel is from the one it should be.
static func apart(meant: Image, made: Image) -> float:
	return _mean(meant, made, absf)


static func _mean(meant: Image, made: Image, how: Callable) -> float:
	var sum := 0.0
	var seen := 0
	for y in range(0, meant.get_height(), 3):
		for x in range(0, meant.get_width(), 3):
			var was := meant.get_pixel(x, y)
			if was.a < 1.0:
				continue
			var now := made.get_pixel(x, y)
			seen += 1
			sum += how.call((now.r + now.g + now.b - was.r - was.g - was.b) / 3.0)
	return sum / maxi(seen, 1)

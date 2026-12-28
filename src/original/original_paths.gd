@tool
class_name OriginalPaths
extends RefCounted

## Which files of the project are the original's: what the import makes, and what else was made straight
## from the disc or the printed pages. None of them is in git (.gitignore has the same rule) or in an
## export (addons/without_original); the player's own copy gives them. tests/original_paths.gd holds the
## three together.

## Everything here is the original's, but for NY's folders and OWN.
const ART: Array[String] = ["assets/", "assets_hd/"]
## "Grafikk: ny", drawn and rendered for the remake.
const NY := "/ny/"
const OWN: Array[String] = ["assets/icon.", "assets/fonts/", "assets/models/", "assets_hd/font/", "assets_hd/video/ny/"]
const OTHERS: Array[String] = [
	"src/data/battle_levels.json", "src/data/battle_places.json", "src/data/battle_speech.json", "src/data/chronicle.json",
	"src/data/credits.json", "src/data/credits_", "src/data/help.json", "src/data/help_", "src/data/missions.json", "src/data/music.json", "src/data/ship_names.json", "src/data/towns.json",
	"src/data/worlds.json", "src/data/text/no.json", "src/data/text/sv.json", "src/data/text/da.json", "src/data/text/fi.json",
	"tools/comfyui/crops/factory_", "tools/comfyui/refs/src_fort_", "tools/make_instructions.py", "extras/",
]


static func is_original(path: String) -> bool:
	path = path.trim_prefix("res://")
	for start in OTHERS:
		if path.begins_with(start):
			return true
	for start in OWN:
		if path.begins_with(start):
			return false
	for start in ART:
		if path.begins_with(start):
			return not path.contains(NY)
	return false
